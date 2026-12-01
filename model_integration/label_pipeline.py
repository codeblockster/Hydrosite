import argparse
from datetime import date
from typing import Literal
import geopandas as gpd
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field, FiniteFloat, field_validator
from .common import OUT, GRAPHS, WORK, atomic, reaches, write_table

class VerifiedPlant(BaseModel):
    """
    Engineering reference record with per-field provenance.
    Nullable fields support partial references; complete records enable supervised targets.
    """
    plant_id: str
    project_name: str
    
    # Coordinates - nullable for references without precise locations
    intake_lat: float | None = Field(None, ge=-90, le=90)
    intake_lon: float | None = Field(None, ge=-180, le=180)
    tailrace_lat: float | None = Field(None, ge=-90, le=90)
    tailrace_lon: float | None = Field(None, ge=-180, le=180)
    
    # Engineering quantities with provenance
    gross_head_m: FiniteFloat | None = Field(None, gt=0, description="Vertical elevation difference intake to tailrace")
    net_head_m: FiniteFloat | None = Field(None, gt=0, description="Head after hydraulic losses")
    design_discharge_m3s: FiniteFloat | None = Field(None, gt=0, description="Design flow rate")
    installed_capacity_mw: FiniteFloat | None = Field(None, ge=0, description="Nameplate generator capacity")
    theoretical_power_mw: FiniteFloat | None = Field(None, ge=0, description="9.81 * Q_design * H_net / 1000, if computed")
    
    # Per-field source tracking
    head_source: str | None = None
    discharge_source: str | None = None
    capacity_source: str | None = None
    coordinate_source: str | None = None
    
    # Plant metadata
    operating_status: str
    year_commissioned: int | None = None
    plant_type: str | None = Field(None, description="run-of-river, storage, pumped-storage, etc.")
    
    # Verification provenance
    source_document: str
    verification_date: date
    verified_by: str
    review_status: Literal["preliminary", "reviewed", "disputed"] = "preliminary"
    
    # Network matching
    snap_reach_id: int | None = None
    snap_distance_m: float | None = None
    basin_id: str | None = None
    
    # Target assignment
    label_role: Literal["positive", "negative", "reference", "excluded"]
    suitability_label: Literal["suitable", "unsuitable", "unknown"] | None = None
    exclusion_reason: str | None = None
    notes: str | None = None

    @field_validator("verified_by", "source_document", "project_name", "plant_id", "operating_status")
    @classmethod
    def required_text(cls, value):
        if not value or not value.strip():
            raise ValueError("Verification fields must be populated")
        return value.strip()
    
    def model_post_init(self, __context):
        """Validate consistency after construction"""
        # If theoretical power provided, verify it matches net head and discharge
        if self.theoretical_power_mw is not None:
            if self.net_head_m is None or self.design_discharge_m3s is None:
                raise ValueError("theoretical_power_mw requires net_head_m and design_discharge_m3s")
            expected = 9.81 * self.design_discharge_m3s * self.net_head_m / 1000
            if not 0.95 <= self.theoretical_power_mw / expected <= 1.05:
                raise ValueError(f"theoretical_power_mw {self.theoretical_power_mw} inconsistent with Q*H formula: {expected:.2f}")
        
        # Installed capacity should not exceed theoretical power significantly
        if self.installed_capacity_mw is not None and self.theoretical_power_mw is not None:
            if self.installed_capacity_mw > 1.2 * self.theoretical_power_mw:
                raise ValueError("installed_capacity_mw > 1.2 * theoretical_power_mw suggests data error")
        
        # Coordinates must be complete or all null
        coords = [self.intake_lat, self.intake_lon, self.tailrace_lat, self.tailrace_lon]
        if any(c is not None for c in coords) and not all(c is not None for c in coords):
            raise ValueError("Coordinates must be complete (all four) or all null")

def ingest_verified_plants(csv_path):
    """
    Ingest engineering references from CSV, snap to reaches when coordinates available.
    Preserves partial records; network matching requires complete coordinates.
    """
    data = pd.read_csv(csv_path, dtype={"plant_id": str}).astype(object)
    plants = pd.DataFrame([VerifiedPlant.model_validate(row).model_dump() for row in data.where(data.notna(), None).to_dict("records")])
    
    if plants.empty or plants.plant_id.duplicated().any():
        raise ValueError("Expected unique verified plant records")
    
    # Snap only records with complete coordinates
    has_coords = plants.intake_lat.notna() & plants.intake_lon.notna()
    if has_coords.any():
        network = reaches(["source_segment_id", "basin_id", "geometry"]).to_crs(32645)
        coords_subset = plants[has_coords].copy()
        points = gpd.GeoSeries(gpd.points_from_xy(coords_subset.intake_lon, coords_subset.intake_lat), crs=4326).to_crs(32645)
        pairs, dist = network.sindex.nearest(points, return_distance=True)
        
        if len(dist) != len(points) or (dist >= 2000).any():
            raise ValueError("Ambiguous intake match or distance >= 2000 m")
        
        match = network.iloc[pairs[1]].copy()
        match.index = coords_subset.index
        plants.loc[has_coords, "snap_reach_id"] = match.source_segment_id.values
        plants.loc[has_coords, "basin_id"] = match.basin_id.values
        plants.loc[has_coords, "snap_distance_m"] = dist
    
    write_table(OUT / "verified_plants.parquet", plants)
    return plants

def create_supervised_labels(verified_plants_path, min_positive=20, min_negative=10):
    """
    Generate graph targets from verified plants.
    
    Creates separate target columns:
    - gross_head_m: for head regression
    - net_head_m: for power calculations
    - installed_capacity_kw: nameplate capacity (converted to kW)
    - theoretical_power_kw: 9.81 * Q * H_net (converted to kW)
    - suitability: binary 0/1 for classification
    
    Args:
        verified_plants_path: Path to verified_plants.parquet
        min_positive: Minimum positive examples required (default 20)
        min_negative: Minimum negative/reference examples required (default 10)
    """
    p = pd.read_parquet(verified_plants_path)
    
    # Validate records
    for row in p.to_dict("records"):
        plant = VerifiedPlant.model_validate(row)
        if plant.snap_reach_id is not None:
            if plant.snap_distance_m is None or not 0 <= plant.snap_distance_m < 2000:
                raise ValueError(f"Invalid intake snap for {plant.plant_id}")
    
    # Filter to labeled records with reach matches
    p = p[p.label_role != "excluded"].copy()
    p = p[p.snap_reach_id.notna()].set_index("snap_reach_id")
    
    if not p.index.is_unique:
        raise ValueError("Multiple plants snapped to same reach - need layout disambiguation")
    
    # Count adequate examples by review status
    positive_count = ((p.label_role == "positive") & (p.review_status == "reviewed")).sum()
    negative_count = (p.label_role.isin(["negative", "reference"]) & (p.review_status == "reviewed")).sum()
    
    if positive_count < min_positive:
        raise ValueError(f"Need {min_positive} reviewed positive records, have {positive_count}")
    if negative_count < min_negative:
        raise ValueError(f"Need {min_negative} reviewed negative/reference records, have {negative_count}")
    
    # Validate reach/basin consistency
    network = reaches(["source_segment_id", "basin_id", "geometry"]).set_index("source_segment_id")
    if not p.index.isin(network.index).all():
        raise ValueError("Verified reach not in network")
    
    matched_basins = network.loc[p.index, "basin_id"]
    if not matched_basins.eq(p.basin_id).all():
        raise ValueError("Verified reach/basin mismatch")
    
    # Generate graph labels
    for path in GRAPHS.glob("*.npz"):
        with np.load(path, allow_pickle=False) as src:
            graph = dict(src)
        
        aligned = p.reindex(graph["source_segment_id"])
        n = len(graph["source_segment_id"])
        
        # Separate target arrays (5 targets)
        targets = np.full((n, 5), np.nan, dtype="float32")
        
        # Column 0: gross_head_m
        targets[:, 0] = aligned.gross_head_m.fillna(np.nan).values
        
        # Column 1: net_head_m
        targets[:, 1] = aligned.net_head_m.fillna(np.nan).values
        
        # Column 2: installed_capacity_kw
        targets[:, 2] = (1000 * aligned.installed_capacity_mw).fillna(np.nan).values
        
        # Column 3: theoretical_power_kw
        targets[:, 3] = (1000 * aligned.theoretical_power_mw).fillna(np.nan).values
        
        # Column 4: suitability (1=suitable, 0=unsuitable, nan=unknown/reference)
        suitability_map = {"suitable": 1.0, "unsuitable": 0.0, "unknown": np.nan}
        suitability_values = aligned.suitability_label.map(suitability_map).fillna(np.nan).values
        
        # Positive label_role implies suitable if suitability_label not set
        positive_mask = (aligned.label_role == "positive") & aligned.suitability_label.isna()
        suitability_values[positive_mask] = 1.0
        
        # Negative label_role implies unsuitable if suitability_label not set
        negative_mask = (aligned.label_role == "negative") & aligned.suitability_label.isna()
        suitability_values[negative_mask] = 0.0
        
        targets[:, 4] = suitability_values
        
        graph["y"] = targets
        graph["label_mask"] = np.isfinite(targets).any(axis=1)
        
        # Store provenance metadata
        graph["target_names"] = np.array(["gross_head_m", "net_head_m", "installed_capacity_kw", 
                                          "theoretical_power_kw", "suitability"], dtype=object)
        
        # Clear split masks - they must be assigned separately with geographic independence
        for key in ("train_mask", "val_mask", "test_mask"):
            graph[key] = np.zeros_like(graph["label_mask"])
        
        with atomic(WORK / "labeled" / path.name) as tmp:
            np.savez_compressed(tmp, **graph)
    
    (OUT / "split_manifest.json").unlink(missing_ok=True)
    print(f"Generated labels: {positive_count} positive, {negative_count} negative/reference")
    print(f"Targets: gross_head_m, net_head_m, installed_capacity_kw, theoretical_power_kw, suitability")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", nargs="?", help="Path to verified plants CSV")
    parser.add_argument("--labels", action="store_true", help="Generate graph labels from verified plants")
    parser.add_argument("--min-positive", type=int, default=20, help="Minimum reviewed positive examples")
    parser.add_argument("--min-negative", type=int, default=10, help="Minimum reviewed negative examples")
    args = parser.parse_args()
    
    if args.csv:
        ingest_verified_plants(args.csv)
    if args.labels:
        create_supervised_labels(OUT / "verified_plants.parquet", args.min_positive, args.min_negative)
