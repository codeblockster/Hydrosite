"""
Populate graph .npz files with exploratory proxy targets.

Creates labeled graph files using DEM-derived head proxy and rule-based
screening as weak supervision signals.

STRICT CONSTRAINTS:
- NO observed discharge fabrication
- NO plant coordinate invention  
- NO validated suitability claims
- Explicit proxy status metadata
- Clear source/confidence documentation
"""

import json
import warnings
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd

from nepal_data.acquire import DATA
from model_integration.common import GRAPHS, OUT, atomic
from model_integration.proxy_labels import (
    compute_theoretical_power_kw,
    compute_weak_suitability_label,
    TARGET_NAMES_V2,
    TARGET_TYPES_V2,
    TARGET_UNITS_V2,
    AVAILABLE_MASK_V2,
)

OUTPUT_DIR = DATA / "processed"
REPORT_DIR = Path("research/training_handoff")


def populate_proxy_labels():
    """
    Populate graph .npz files with exploratory proxy targets.
    
    Uses:
    - Copernicus DEM-derived head proxy (NOT surveyed head)
    - RiverATLAS modeled discharge (NOT observed)
    - Physical screening baseline (rule-based, NOT validated)
    
    Creates weak supervision for exploratory training only.
    """
    print("=" * 60)
    print("POPULATING PROXY LABELS IN GRAPH FILES")
    print("=" * 60)
    
    # Load proxy dataset
    print("\n1. Loading exploratory proxy dataset...")
    proxy_path = OUTPUT_DIR / "exploratory_proxy_dataset.parquet"
    if not proxy_path.exists():
        raise FileNotFoundError(f"Run build_proxy_dataset.py first: {proxy_path}")
    
    proxy_data = pd.read_parquet(proxy_path)
    print(f"   Loaded {len(proxy_data)} reaches")
    print(f"   Training-suitable: {proxy_data['training_suitable'].sum()}")
    
    # Set proxy data index
    proxy_data = proxy_data.set_index('source_segment_id')
    
    # Load reach network for validation
    reach_df = pd.read_parquet(OUTPUT_DIR / "reaches.parquet", columns=['source_segment_id', 'basin_id'])
    reach_df = reach_df.set_index('source_segment_id')
    
    # Verify alignment
    common_ids = proxy_data.index.intersection(reach_df.index)
    print(f"   Common reach IDs: {len(common_ids)}")
    
    if len(common_ids) < len(proxy_data) * 0.95:
        warnings.warn(f"Only {len(common_ids)/len(proxy_data):.1%} reaches matched")
    
    # Process each graph file
    print("\n2. Processing graph files...")
    graph_files = sorted(GRAPHS.glob("*.npz"))
    
    if not graph_files:
        raise FileNotFoundError(f"No graph files found in {GRAPHS}")
    
    processed_count = 0
    labeled_reaches_total = 0
    
    for graph_path in graph_files:
        basin_id = graph_path.stem
        
        # Load existing graph
        with np.load(graph_path, allow_pickle=False) as src:
            graph = dict(src)
        
        # Get reach IDs for this graph
        reach_ids = graph['source_segment_id']
        n_reaches = len(reach_ids)
        
        # Align proxy data
        aligned = proxy_data.reindex(reach_ids)
        
        # Create 5-target array (v2 schema)
        # [gross_head_m, net_head_m, installed_capacity_kw, theoretical_power_kw, suitability]
        targets = np.full((n_reaches, 5), np.nan, dtype='float32')
        
        # Target 0: Copernicus gross head proxy
        head_proxy = aligned['copernicus_gross_head_proxy_m'].fillna(np.nan).values
        targets[:, 0] = head_proxy
        
        # Target 1: Net head (unavailable - leave as NaN)
        # Cannot estimate without hydraulic loss data
        
        # Target 2: Installed capacity (unavailable - leave as NaN)
        # No plant coordinates to match capacity records
        
        # Target 3: Theoretical power proxy
        # Compute from head proxy and discharge proxy where both available
        discharge_proxy = aligned['modeled_discharge_proxy_m3s'].fillna(np.nan).values
        
        # P = 9.81 * Q * H (in kW, using shared formula)
        power_proxy = compute_theoretical_power_kw(discharge_proxy, head_proxy)
        targets[:, 3] = power_proxy
        
        # Target 4: Weak suitability proxy from screening score
        if 'screening_score' in aligned.columns:
            screening = aligned['screening_score'].fillna(np.nan).values
            # Convert using shared definition (threshold=0.5, missing->NaN)
            weak_label = compute_weak_suitability_label(screening)
            targets[:, 4] = weak_label
        
        # Create label mask (at least one target available)
        label_mask = np.isfinite(targets).any(axis=1)
        labeled_count = int(label_mask.sum())
        labeled_reaches_total += labeled_count
        
        # Update graph with proxy targets
        graph['y'] = targets
        graph['label_mask'] = label_mask
        
        # Initialize split masks (will be populated by spatial splits)
        for key in ('train_mask', 'val_mask', 'test_mask'):
            if key not in graph:
                graph[key] = np.zeros_like(label_mask)
        
        # Add metadata arrays (string arrays for provenance)
        graph['target_names'] = np.array([
            'copernicus_gross_head_proxy_m',
            'net_head_m',  # Unavailable
            'installed_capacity_kw',  # Unavailable  
            'theoretical_power_proxy_kw',
            'weak_suitability_label'
        ], dtype='U64')
        
        graph['target_types'] = np.array([
            'DEM_DERIVED',
            'UNAVAILABLE',
            'UNAVAILABLE',
            'DEM_MODELED_DERIVED',
            'WEAK_LABEL'
        ], dtype='U32')
        
        graph['target_confidence'] = np.array([
            'MEDIUM',
            'NONE',
            'NONE',
            'LOW',
            'LOW'
        ], dtype='U16')
        
        # Save updated graph
        with atomic(GRAPHS / graph_path.name) as tmp:
            np.savez_compressed(tmp, **graph)
        
        processed_count += 1
        
        if processed_count <= 5 or processed_count % 20 == 0:
            print(f"   Processed {basin_id}: {labeled_count}/{n_reaches} labeled reaches")
    
    print(f"\n3. Summary:")
    print(f"   Graphs processed: {processed_count}")
    print(f"   Total labeled reaches: {labeled_reaches_total}")
    print(f"   Average labels per graph: {labeled_reaches_total / processed_count:.1f}")
    
    # Create dataset manifest
    manifest = {
        "dataset_type": "exploratory_proxy",
        "created": pd.Timestamp.utcnow().isoformat() + "Z",
        "graphs_processed": processed_count,
        "labeled_reaches": int(labeled_reaches_total),
        "targets": [
            {
                "index": 0,
                "name": "copernicus_gross_head_proxy_m",
                "type": "DEM_DERIVED",
                "status": "Available",
                "source": "Copernicus GLO-30 DEM",
                "confidence": "MEDIUM",
                "limitation": "Not surveyed head, includes vegetation/buildings"
            },
            {
                "index": 1,
                "name": "net_head_m",
                "type": "UNAVAILABLE",
                "status": "Not available",
                "reason": "No hydraulic loss data"
            },
            {
                "index": 2,
                "name": "installed_capacity_kw",
                "type": "UNAVAILABLE",
                "status": "Not available",
                "reason": "No plant coordinates to match capacity records"
            },
            {
                "index": 3,
                "name": "theoretical_power_proxy_kw",
                "type": "DEM_MODELED_DERIVED",
                "status": "Available",
                "source": "9.81 * modeled_discharge * dem_head (rho*g*Q*H)",
                "confidence": "LOW",
                "limitation": "Assumes 100% efficiency, uses modeled discharge and DEM head"
            },
            {
                "index": 4,
                "name": "weak_suitability_label",
                "type": "WEAK_LABEL",
                "status": "Available",
                "source": "Physical screening baseline (rule-based)",
                "confidence": "LOW",
                "limitation": "Not validated against real projects, threshold-based"
            }
        ],
        "validation_status": "NOT_VALIDATED",
        "production_ready": False,
        "scientific_claims_supported": [
            "Relative terrain suitability screening",
            "Modeled hydrology correlation",
            "DEM-derived head proxy relationships"
        ],
        "scientific_claims_NOT_supported": [
            "Absolute suitability prediction accuracy",
            "Engineering feasibility certification",
            "Measured discharge validation",
            "Bankable power estimates",
            "Real-world project outcomes"
        ]
    }
    
    # Save manifest
    manifest_path = OUTPUT_DIR / "exploratory_proxy_dataset_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\n4. Manifest saved: {manifest_path}")
    print("=" * 60)
    print("PROXY LABEL POPULATION COMPLETE")
    print("=" * 60)
    
    return manifest


if __name__ == "__main__":
    populate_proxy_labels()
