"""
Exploratory Proxy Dataset Builder for HydroSite AI.

Creates a scientifically honest training dataset using available modeled,
derived, and published data sources. Each target is explicitly marked with:
- Source
- Transformation
- Confidence
- Limitation
- Suitability for training vs validation

STRICT RULES:
- No fabrication of observed discharge
- No invention of plant coordinates
- No fake suitability labels
- Explicit proxy status for all targets
- Clear separation of observed/modeled/derived/weak labels
"""

import json
import warnings
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import geopandas as gpd

from nepal_data.acquire import DATA

OUTPUT_DIR = DATA / "processed"
REPORT_DIR = Path("research/training_handoff")


def create_proxy_target_definitions() -> Dict:
    """
    Define all proxy targets with explicit metadata.
    
    Returns comprehensive target definition dictionary.
    """
    targets = {
        "metadata": {
            "created": datetime.utcnow().isoformat() + "Z",
            "dataset_type": "exploratory_proxy",
            "validation_status": "NOT_VALIDATED",
            "production_ready": False,
            "scientific_claims_supported": [
                "relative terrain suitability screening",
                "modeled hydrology correlation",
                "published capacity reference"
            ],
            "scientific_claims_unsupported": [
                "absolute suitability prediction",
                "measured discharge validation",
                "engineering feasibility certification",
                "bankable power estimates"
            ]
        },
        "targets": [
            {
                "name": "copernicus_gross_head_proxy_m",
                "type": "regression",
                "unit": "meters",
                "source": "Copernicus GLO-30 DEM",
                "source_url": "https://spacedata.copernicus.eu/",
                "original_variable": "Digital Surface Model elevation",
                "transformation": "terrain_max_m - terrain_min_m over the sampled reach",
                "status": "DEM_DERIVED",
                "confidence": "MEDIUM",
                "uncertainty": "5-15m typical vertical accuracy, includes vegetation/buildings",
                "limitation": "Surface relief depends on sampling, canopy and buildings; intake-to-tailrace head is unknown",
                "training_suitable": True,
                "validation_suitable": False,
                "independent_validation_required": "Surveyed benchmark elevations or engineering drawings"
            },
            {
                "name": "fabdem_gross_head_proxy_m",
                "type": "regression",
                "unit": "meters",
                "source": "FABDEM V1-2",
                "source_url": "https://doi.org/10.5523/bris.s5hqmjcdj8yo2ibzi9b4ew3sn",
                "original_variable": "Modeled bare-earth elevation",
                "transformation": "Upstream - downstream endpoint elevation (bare-earth corrected)",
                "status": "DEM_DERIVED_MODELED",
                "confidence": "LOW_TO_MEDIUM",
                "uncertainty": "Unknown without independent validation, derived from Copernicus",
                "limitation": "Limited coverage (5 tiles), ML-modeled correction, NOT independent of Copernicus, CC BY-NC-SA license",
                "training_suitable": False,  # Optional comparison only
                "validation_suitable": False,
                "independent_validation_required": "Independent survey data, not Copernicus-derived"
            },
            {
                "name": "modeled_discharge_proxy_m3s",
                "type": "regression",
                "unit": "cubic meters per second",
                "source": "GloFAS v4.0 or existing modeled flow",
                "source_url": "https://www.globalfloods.eu/",
                "original_variable": "Modeled river discharge from hydrological model",
                "transformation": "Grid point matched to reach, mean or Q40 computed from daily series",
                "status": "MODELED",
                "confidence": "LOW_TO_MEDIUM",
                "uncertainty": "Model error unknown without gauge validation",
                "limitation": "Hydrological model output not observations, coarse resolution, no local calibration",
                "training_suitable": True,
                "validation_suitable": False,
                "independent_validation_required": "Daily gauge observations for Q40 validation"
            },
            {
                "name": "published_capacity_kw",
                "type": "regression",
                "unit": "kilowatts",
                "source": "DoED operating plants, GloHydroRes",
                "source_url": "https://doed.gov.np/, https://zenodo.org/records/14526360",
                "original_variable": "Installed capacity (administrative records)",
                "transformation": "MW to kW conversion",
                "status": "PUBLISHED_REFERENCE",
                "confidence": "MEDIUM_TO_HIGH",
                "uncertainty": "Administrative records may not reflect as-built capacity",
                "limitation": "No coordinates (cannot snap to reaches), sparse coverage (211 plants), nameplate capacity not generation",
                "training_suitable": False,  # Cannot match to reaches without coordinates
                "validation_suitable": True,  # If coordinates were available
                "independent_validation_required": "Verified intake/tailrace coordinates"
            },
            {
                "name": "physical_screening_baseline",
                "type": "classification",
                "unit": "unitless score 0-1",
                "source": "Rule-based physical screening",
                "source_url": "Internal HydroSite AI baseline",
                "original_variable": "Five-component screening (head, discharge, slope, access, constraints)",
                "transformation": "Weighted combination of terrain and flow features",
                "status": "RULE_DERIVED",
                "confidence": "BASELINE",
                "uncertainty": "Rule thresholds not calibrated to actual projects",
                "limitation": "Not ML-trained, not validated against real outcomes",
                "training_suitable": True,  # Baseline comparison
                "validation_suitable": False,
                "independent_validation_required": "Verified suitability labels from reviewed projects"
            },
            {
                "name": "weak_suitability_label",
                "type": "classification",
                "unit": "binary 0/1",
                "source": "HydroSite physical screening baseline",
                "source_url": "Internal baseline_screening.parquet",
                "original_variable": "screening_score",
                "transformation": "screening_score >= 0.5, missing remains unlabeled",
                "status": "WEAK_LABEL",
                "confidence": "LOW",
                "uncertainty": "Threshold has no independent calibration against site feasibility",
                "limitation": "Replicates a screening rule using related input variables",
                "training_suitable": True,
                "validation_suitable": False,
                "independent_validation_required": "Reviewed positive/negative/reference examples with coordinates"
            }
        ]
    }
    
    targets["targets"].append(dict(
        name="theoretical_power_proxy_kw", unit="kW", source="RiverATLAS modeled discharge and Copernicus sampled relief",
        transformation="9.81 * modeled_discharge_proxy_m3s * copernicus_gross_head_proxy_m",
        confidence="LOW", limitation="Ideal hydraulic power at modeled flow; losses, availability and design flow unknown",
        training_suitable=True, validation_suitable=False))
    return targets


def build_exploratory_proxy_dataset() -> pd.DataFrame:
    """
    Build exploratory training dataset from available sources.
    
    Returns DataFrame with proxy targets and explicit metadata.
    """
    print("Building exploratory proxy dataset...")
    print("=" * 60)
    
    # Load reaches
    print("\n1. Loading reach network...")
    reaches = gpd.read_parquet(OUTPUT_DIR / "reaches.parquet")
    print(f"   Loaded {len(reaches)} reaches")
    
    # Initialize proxy dataset
    proxy_data = reaches[['source_segment_id', 'basin_id', 'geometry']].copy()
    
    # Add Copernicus-derived head proxy
    print("\n2. Computing Copernicus head proxy...")
    if all(c in reaches.columns for c in ['terrain_max_m', 'terrain_min_m']):
        proxy_data['copernicus_gross_head_proxy_m'] = reaches['terrain_max_m'] - reaches['terrain_min_m']
        proxy_data['copernicus_head_valid'] = proxy_data['copernicus_gross_head_proxy_m'] > 0
        
        valid_head = proxy_data['copernicus_head_valid'].sum()
        print(f"   Computed head proxy for {valid_head} reaches ({valid_head/len(proxy_data):.1%})")
    else:
        warnings.warn("Terrain elevation fields not found")
        proxy_data['copernicus_gross_head_proxy_m'] = np.nan
        proxy_data['copernicus_head_valid'] = False
    
    # Add FABDEM head proxy (optional comparison)
    print("\n3. Adding FABDEM head proxy (optional)...")
    fabdem_comp_path = OUTPUT_DIR / "fabdem_reach_terrain_comparison.parquet"
    if fabdem_comp_path.exists():
        fabdem_comp = pd.read_parquet(fabdem_comp_path)
        
        # Merge FABDEM fields
        fabdem_fields = ['source_segment_id', 'fabdem_elevation_drop_m', 'fabdem_head_valid',
                        'copernicus_fabdem_drop_difference_m', 'fabdem_coverage']
        available_fields = [f for f in fabdem_fields if f in fabdem_comp.columns]
        
        if len(available_fields) > 1:
            proxy_data = proxy_data.merge(
                fabdem_comp[available_fields],
                on='source_segment_id',
                how='left'
            )
            print(f"   Added FABDEM comparison for {proxy_data.fabdem_coverage.sum()} reaches")
    else:
        print("   FABDEM comparison not available")
    
    # Add modeled discharge proxy
    print("\n4. Adding modeled discharge proxy...")
    if 'discharge_mean_m3s' in reaches.columns:
        proxy_data['modeled_discharge_proxy_m3s'] = reaches['discharge_mean_m3s']
        proxy_data['discharge_proxy_source'] = 'RiverATLAS_modeled'
        
        valid_discharge = proxy_data['modeled_discharge_proxy_m3s'].notna().sum()
        print(f"   Added discharge proxy for {valid_discharge} reaches ({valid_discharge/len(proxy_data):.1%})")
    else:
        proxy_data['modeled_discharge_proxy_m3s'] = np.nan
        proxy_data['discharge_proxy_source'] = None
    
    # Add physical screening baseline
    print("\n5. Adding physical screening baseline...")
    baseline_path = OUTPUT_DIR / "baseline_screening.parquet"
    if baseline_path.exists():
        baseline = pd.read_parquet(baseline_path)
        
        # Find score columns
        score_cols = [c for c in baseline.columns if 'score' in c.lower()]
        if score_cols:
            merge_cols = ['source_segment_id'] + score_cols
            proxy_data = proxy_data.merge(
                baseline[merge_cols],
                on='source_segment_id',
                how='left'
            )
            print(f"   Added baseline screening scores: {score_cols}")
    
    # Add metadata columns
    print("\n6. Adding dataset metadata...")
    proxy_data['dataset_type'] = 'exploratory_proxy'
    proxy_data['validation_status'] = 'NOT_VALIDATED'
    proxy_data['training_suitable'] = (
        proxy_data['copernicus_head_valid'] &
        proxy_data['modeled_discharge_proxy_m3s'].notna()
    )
    
    suitable_count = proxy_data['training_suitable'].sum()
    print(f"   Training-suitable reaches: {suitable_count} ({suitable_count/len(proxy_data):.1%})")
    
    return proxy_data


def main():
    """Execute exploratory proxy dataset creation."""
    print("=" * 60)
    print("EXPLORATORY PROXY DATASET BUILDER")
    print("=" * 60)
    
    # Create target definitions
    target_defs = create_proxy_target_definitions()
    
    # Save target definitions
    target_def_path = REPORT_DIR / "EXPLORATORY_PROXY_TARGET_DEFINITIONS.json"
    target_def_path.parent.mkdir(parents=True, exist_ok=True)
    with open(target_def_path, "w") as f:
        json.dump(target_defs, f, indent=2)
    
    print(f"\nTarget definitions saved: {target_def_path}")
    print(f"Total targets defined: {len(target_defs['targets'])}")
    
    # Build dataset
    proxy_dataset = build_exploratory_proxy_dataset()
    
    # Save dataset
    output_path = OUTPUT_DIR / "exploratory_proxy_dataset.parquet"
    proxy_dataset.to_parquet(output_path)
    
    print("\n" + "=" * 60)
    print(f"Dataset saved: {output_path}")
    print(f"Total reaches: {len(proxy_dataset)}")
    print(f"Training-suitable: {proxy_dataset['training_suitable'].sum()}")
    print("=" * 60)
    
    return proxy_dataset


if __name__ == "__main__":
    main()
