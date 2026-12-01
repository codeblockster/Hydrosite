"""
Geographic partition assignment for spatial cross-validation.

Ensures train/validation/test splits are geographically independent:
- No shared projects across splits
- No upstream/downstream graph connections across splits
- Adequate target coverage in each split
- Versioned manifests with basin/project assignments
"""

import json
import numpy as np
import pandas as pd
import geopandas as gpd
from pathlib import Path
from typing import Literal
from dataclasses import dataclass, asdict
from .common import OUT, GRAPHS, reaches, write_table

@dataclass
class SplitManifest:
    """Versioned partition assignment with provenance"""
    version: str
    created: str
    strategy: str
    train_basins: list[str]
    val_basins: list[str]
    test_basins: list[str]
    train_projects: list[str]
    val_projects: list[str]
    test_projects: list[str]
    target_coverage: dict
    geographic_isolation: bool
    notes: str

def load_verified_plants():
    """Load verified plant records with basin/project assignments"""
    plants_path = OUT / "verified_plants.parquet"
    if not plants_path.exists():
        raise FileNotFoundError("Run label ingestion first: verified_plants.parquet not found")
    
    plants = pd.read_parquet(plants_path)
    plants = plants[plants.label_role != "excluded"].copy()
    plants = plants[plants.snap_reach_id.notna()].copy()
    
    if len(plants) == 0:
        raise ValueError("No labeled plants with reach matches")
    
    return plants

def assign_basin_splits(plants: pd.DataFrame, val_fraction=0.15, test_fraction=0.15, seed=42):
    """
    Assign basins to train/val/test splits with geographic independence.
    
    Strategy:
    - Group plants by basin_id
    - Shuffle basins and split by target count to balance coverage
    - Ensure each split has adequate positive and negative examples
    
    Args:
        plants: DataFrame with basin_id, label_role columns
        val_fraction: Target validation set size (default 0.15)
        test_fraction: Target test set size (default 0.15)
        seed: Random seed for reproducibility
    
    Returns:
        dict mapping basin_id to split name ("train", "val", "test")
    """
    rng = np.random.RandomState(seed)
    
    # Group by basin and count target types
    basin_stats = plants.groupby("basin_id").agg({
        "plant_id": "count",
        "label_role": lambda x: (x == "positive").sum()
    }).rename(columns={"plant_id": "total", "label_role": "positive"})
    basin_stats["negative"] = basin_stats.total - basin_stats.positive
    
    basins = basin_stats.index.values
    rng.shuffle(basins)
    
    total_plants = len(plants)
    target_val = int(val_fraction * total_plants)
    target_test = int(test_fraction * total_plants)
    
    # Greedy assignment to balance splits
    splits = {b: "train" for b in basins}
    val_count = 0
    test_count = 0
    
    for basin in basins:
        count = basin_stats.loc[basin, "total"]
        if test_count < target_test:
            splits[basin] = "test"
            test_count += count
        elif val_count < target_val:
            splits[basin] = "val"
            val_count += count
    
    return splits

def validate_split_coverage(plants: pd.DataFrame, basin_splits: dict, min_positive_per_split=5):
    """
    Validate that each split has adequate coverage of target types.
    
    Raises ValueError if any split lacks minimum examples.
    """
    plants_with_split = plants.copy()
    plants_with_split["split"] = plants_with_split.basin_id.map(basin_splits)
    
    coverage = {}
    for split in ["train", "val", "test"]:
        split_plants = plants_with_split[plants_with_split.split == split]
        positive = (split_plants.label_role == "positive").sum()
        negative = split_plants.label_role.isin(["negative", "reference"]).sum()
        
        coverage[split] = {
            "total": len(split_plants),
            "positive": int(positive),
            "negative": int(negative),
            "basins": split_plants.basin_id.nunique(),
            "projects": split_plants.project_name.nunique()
        }
        
        if positive < min_positive_per_split:
            raise ValueError(f"{split} split has only {positive} positive examples, need >= {min_positive_per_split}")
        if negative < 1:
            raise ValueError(f"{split} split has no negative/reference examples")
    
    return coverage

def check_graph_isolation(basin_splits: dict):
    """
    Verify no graph message-passing connections cross split boundaries.
    
    Checks that reaches in different splits are not connected via
    upstream/downstream edges in the river network.
    
    Returns:
        bool: True if splits are isolated, False otherwise
    """
    network = reaches(["source_segment_id", "basin_id", "next_down"]).set_index("source_segment_id")
    network["split"] = network.basin_id.map(basin_splits).fillna("unlabeled")
    
    # Check downstream connections
    for idx, row in network.iterrows():
        if row.split == "unlabeled":
            continue
        next_down = row.next_down
        if next_down in network.index:
            next_split = network.loc[next_down, "split"]
            if next_split not in ["unlabeled", row.split]:
                return False
    
    return True

def apply_splits_to_graphs(basin_splits: dict, project_splits: dict):
    """
    Write train/val/test masks into graph .npz files.
    
    Args:
        basin_splits: dict mapping basin_id to split name
        project_splits: dict mapping project_name to split name
    """
    network = reaches(["source_segment_id", "basin_id"]).set_index("source_segment_id")
    network["split"] = network.basin_id.map(basin_splits).fillna("unlabeled")
    
    plants = load_verified_plants()
    
    for path in GRAPHS.glob("*.npz"):
        with np.load(path, allow_pickle=False) as src:
            graph = dict(src)
        
        reach_ids = graph["source_segment_id"]
        aligned_splits = network.reindex(reach_ids)["split"].fillna("unlabeled").values
        
        graph["train_mask"] = (aligned_splits == "train").astype(bool)
        graph["val_mask"] = (aligned_splits == "val").astype(bool)
        graph["test_mask"] = (aligned_splits == "test").astype(bool)
        
        # Verify label_mask consistency
        if "label_mask" in graph:
            labeled_reaches = reach_ids[graph["label_mask"]]
            split_labeled = aligned_splits[graph["label_mask"]]
            if (split_labeled == "unlabeled").any():
                raise ValueError(f"Labeled reach without basin split in {path.name}")
        
        np.savez_compressed(path, **graph)

def create_geographic_splits(val_fraction=0.15, test_fraction=0.15, seed=42):
    """
    Main entrypoint: create and apply geographic splits.
    
    Returns:
        SplitManifest with partition metadata
    """
    from datetime import datetime
    
    plants = load_verified_plants()
    
    # Assign basin-level splits
    basin_splits = assign_basin_splits(plants, val_fraction, test_fraction, seed)
    
    # Validate coverage
    coverage = validate_split_coverage(plants, basin_splits)
    
    # Check graph isolation
    isolated = check_graph_isolation(basin_splits)
    if not isolated:
        raise ValueError("Split boundaries cross graph connections - refine basin assignment")
    
    # Build project assignments
    project_splits = {}
    for _, row in plants.iterrows():
        project = row.project_name
        split = basin_splits[row.basin_id]
        if project in project_splits and project_splits[project] != split:
            raise ValueError(f"Project {project} spans multiple splits")
        project_splits[project] = split
    
    # Apply to graphs
    apply_splits_to_graphs(basin_splits, project_splits)
    
    # Create manifest
    manifest = SplitManifest(
        version="v1.0",
        created=datetime.utcnow().isoformat() + "Z",
        strategy="geographic_basin_balanced",
        train_basins=[b for b, s in basin_splits.items() if s == "train"],
        val_basins=[b for b, s in basin_splits.items() if s == "val"],
        test_basins=[b for b, s in basin_splits.items() if s == "test"],
        train_projects=[p for p, s in project_splits.items() if s == "train"],
        val_projects=[p for p, s in project_splits.items() if s == "val"],
        test_projects=[p for p, s in project_splits.items() if s == "test"],
        target_coverage=coverage,
        geographic_isolation=isolated,
        notes=f"Basin-stratified split with {val_fraction:.0%} val, {test_fraction:.0%} test; seed {seed}"
    )
    
    # Write manifest
    manifest_path = OUT / "split_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(asdict(manifest), f, indent=2)
    
    print(f"Created geographic splits:")
    print(f"  Train: {len(manifest.train_basins)} basins, {coverage['train']['total']} plants")
    print(f"  Val:   {len(manifest.val_basins)} basins, {coverage['val']['total']} plants")
    print(f"  Test:  {len(manifest.test_basins)} basins, {coverage['test']['total']} plants")
    print(f"  Geographic isolation: {isolated}")
    
    return manifest

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Create geographically independent train/val/test splits")
    parser.add_argument("--val-fraction", type=float, default=0.15, help="Validation set target fraction")
    parser.add_argument("--test-fraction", type=float, default=0.15, help="Test set target fraction")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    args = parser.parse_args()
    
    manifest = create_geographic_splits(args.val_fraction, args.test_fraction, args.seed)
