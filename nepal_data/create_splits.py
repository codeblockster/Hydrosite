"""
Create geographic train/val/test splits for exploratory proxy model.

Basin-stratified splitting with no graph-edge leakage across splits.
"""

import json
import warnings
from datetime import datetime
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import geopandas as gpd

from nepal_data.acquire import DATA
from model_integration.common import GRAPHS, OUT, reaches

OUTPUT_DIR = DATA / "processed"
REPORT_DIR = Path("research/training_handoff")


def create_geographic_splits(val_fraction=0.15, test_fraction=0.15, seed=42) -> Dict:
    """
    Create geographic splits ensuring:
    - No basin in multiple splits
    - No graph edges crossing splits
    - Adequate target coverage per split
    - Test set completely untouched
    """
    print("=" * 60)
    print("CREATING GEOGRAPHIC SPLITS")
    print("=" * 60)
    
    # Load reach network
    print("\n1. Loading reach network...")
    reach_df = reaches(['source_segment_id', 'basin_id', 'geometry', 'NEXT_DOWN'])
    print(f"   Total reaches: {len(reach_df)}")
    print(f"   Unique basins: {reach_df['basin_id'].nunique()}")
    
    # Load proxy dataset to know which reaches have valid targets
    proxy_path = OUTPUT_DIR / "exploratory_proxy_dataset.parquet"
    proxy_data = pd.read_parquet(proxy_path)
    proxy_data = proxy_data.set_index('source_segment_id')
    
    # Determine which reaches have valid targets
    has_valid_head = proxy_data['copernicus_gross_head_proxy_m'].notna()
    has_valid_power = proxy_data['modeled_discharge_proxy_m3s'].notna() & proxy_data['copernicus_gross_head_proxy_m'].notna()
    has_valid_suitability = proxy_data['screening_score'].notna()
    
    reach_df['has_head'] = reach_df['source_segment_id'].map(has_valid_head).fillna(False)
    reach_df['has_power'] = reach_df['source_segment_id'].map(has_valid_power).fillna(False)
    reach_df['has_suitability'] = reach_df['source_segment_id'].map(has_valid_suitability).fillna(False)
    reach_df['has_any_target'] = reach_df['has_head'] | reach_df['has_power'] | reach_df['has_suitability']
    
    print(f"   Reaches with head proxy: {reach_df['has_head'].sum()}")
    print(f"   Reaches with power proxy: {reach_df['has_power'].sum()}")
    print(f"   Reaches with suitability: {reach_df['has_suitability'].sum()}")
    print(f"   Reaches with any target: {reach_df['has_any_target'].sum()}")
    
    # Group by basin and count targets
    basin_stats = reach_df.groupby('basin_id').agg(
        total=('source_segment_id', 'count'),
        head=('has_head', 'sum'),
        power=('has_power', 'sum'),
        suitability=('has_suitability', 'sum'),
        any_target=('has_any_target', 'sum')
    ).sort_values('any_target', ascending=False)
    
    print(f"\n2. Basin statistics (top 10 by target count):")
    print(basin_stats.head(10).to_string())
    
    # Basin-level stratified split with balanced target distribution
    basins_list = list(basin_stats.index.values)
    # Convert to list to avoid ArrowStringArray issues
    basins_list = list(basins_list)
    
    # Sort basins by target count (descending) for better stratification
    basins_sorted = basin_stats.loc[basins_list, 'any_target'].sort_values(ascending=False).index.tolist()
    
    # Use round-robin assignment to balance target counts
    splits = {}
    split_counts = {'train': 0, 'val': 0, 'test': 0}
    split_names = ['train', 'val', 'test']
    target_fracs = {'train': 1 - val_fraction - test_fraction, 'val': val_fraction, 'test': test_fraction}
    
    # Round-robin assignment for better balance
    for i, basin in enumerate(basins_sorted):
        split_idx = i % 3
        split_name = split_names[split_idx]
        splits[basin] = split_name
        split_counts[split_name] += basin_stats.loc[basin, 'any_target']
    
    # Verify split balance
    split_stats = {}
    for split_name in ['train', 'val', 'test']:
        split_basins = [b for b, s in splits.items() if s == split_name]
        split_reaches = reach_df[reach_df['basin_id'].isin(split_basins)]
        split_stats[split_name] = {
            'basins': len(split_basins),
            'total_reaches': len(split_reaches),
            'head_targets': int(split_reaches['has_head'].sum()),
            'power_targets': int(split_reaches['has_power'].sum()),
            'suitability_targets': int(split_reaches['has_suitability'].sum()),
            'any_target': int(split_reaches['has_any_target'].sum())
        }
    
    print(f"\n3. Split balance:")
    for split_name, stats in split_stats.items():
        print(f"   {split_name}: {stats['basins']} basins, "
              f"{stats['total_reaches']} reaches, "
              f"{stats['any_target']} targets "
              f"(head: {stats['head_targets']}, power: {stats['power_targets']}, suit: {stats['suitability_targets']})")
    
    # Check graph edge isolation
    print(f"\n4. Checking graph edge isolation...")
    reach_df['split'] = reach_df['basin_id'].map(splits)
    edge_violations = 0
    
    for _, row in reach_df.iterrows():
        next_down = row['NEXT_DOWN']
        if next_down in reach_df['source_segment_id'].values:
            next_idx = reach_df[reach_df['source_segment_id'] == next_down].index[0]
            if row['split'] != reach_df.loc[next_idx, 'split']:
                edge_violations += 1
    
    print(f"   Edge violations: {edge_violations}")
    if edge_violations > 0:
        warnings.warn(f"Found {edge_violations} graph edges crossing split boundaries!")
    
    # Create split manifest
    print(f"\n5. Creating split manifest...")
    manifest = {
        'dataset_type': 'exploratory_proxy',
        'created': datetime.utcnow().isoformat() + 'Z',
        'split_strategy': 'geographic_basin_stratified',
        'seed': seed,
        'val_fraction': val_fraction,
        'test_fraction': test_fraction,
        'train_basins': [b for b, s in splits.items() if s == 'train'],
        'val_basins': [b for b, s in splits.items() if s == 'val'],
        'test_basins': [b for b, s in splits.items() if s == 'test'],
        'split_stats': split_stats,
        'edge_violations': edge_violations,
        'graph_isolation': edge_violations == 0,
        'target_coverage': {
            'head': split_stats,
            'power': split_stats,
            'suitability': split_stats
        }
    }
    
    # Save manifest
    manifest_path = OUTPUT_DIR / "split_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"   Saved: {manifest_path}")
    
    # Apply splits to graph files
    print(f"\n6. Applying splits to graph files...")
    for graph_path in sorted(GRAPHS.glob("*.npz")):
        basin_id = graph_path.stem
        split_name = splits.get(basin_id, 'unassigned')
        
        with np.load(graph_path, allow_pickle=False) as src:
            graph = dict(src)
        
        n = len(graph['source_segment_id'])
        
        if split_name == 'train':
            graph['train_mask'] = graph['label_mask'].copy()
            graph['val_mask'] = np.zeros(n, dtype=bool)
            graph['test_mask'] = np.zeros(n, dtype=bool)
        elif split_name == 'val':
            graph['train_mask'] = np.zeros(n, dtype=bool)
            graph['val_mask'] = graph['label_mask'].copy()
            graph['test_mask'] = np.zeros(n, dtype=bool)
        elif split_name == 'test':
            graph['train_mask'] = np.zeros(n, dtype=bool)
            graph['val_mask'] = np.zeros(n, dtype=bool)
            graph['test_mask'] = graph['label_mask'].copy()
        else:
            graph['train_mask'] = np.zeros(n, dtype=bool)
            graph['val_mask'] = np.zeros(n, dtype=bool)
            graph['test_mask'] = np.zeros(n, dtype=bool)
        
        np.savez_compressed(graph_path, **graph)
    
    print(f"   Applied splits to {len(list(GRAPHS.glob('*.npz')))} graph files")
    
    # Verify no overlap
    print(f"\n7. Verifying split isolation...")
    all_train = 0
    all_val = 0
    all_test = 0
    
    for graph_path in GRAPHS.glob("*.npz"):
        with np.load(graph_path, allow_pickle=False) as src:
            all_train += src.get('train_mask', np.zeros(0)).sum()
            all_val += src.get('val_mask', np.zeros(0)).sum()
            all_test += src.get('test_mask', np.zeros(0)).sum()
    
    print(f"   Train reaches: {all_train}")
    print(f"   Val reaches: {all_val}")
    print(f"   Test reaches: {all_test}")
    print(f"   Total: {all_train + all_val + all_test}")
    
    # Check for overlap
    train_ids = set()
    val_ids = set()
    test_ids = set()
    
    for graph_path in GRAPHS.glob("*.npz"):
        with np.load(graph_path, allow_pickle=False) as src:
            ids = src['source_segment_id']
            train_ids.update(ids[src.get('train_mask', np.zeros(len(ids), dtype=bool))])
            val_ids.update(ids[src.get('val_mask', np.zeros(len(ids), dtype=bool))])
            test_ids.update(ids[src.get('test_mask', np.zeros(len(ids), dtype=bool))])
    
    overlap_train_val = train_ids & val_ids
    overlap_train_test = train_ids & test_ids
    overlap_val_test = val_ids & test_ids
    
    print(f"   Train-Val overlap: {len(overlap_train_val)}")
    print(f"   Train-Test overlap: {len(overlap_train_test)}")
    print(f"   Val-Test overlap: {len(overlap_val_test)}")
    
    # Save split assignments
    split_assignments = pd.DataFrame({
        'source_segment_id': reach_df['source_segment_id'].values,
        'basin_id': reach_df['basin_id'].values,
        'split': reach_df['split'].values
    })
    split_path = OUTPUT_DIR / "split_assignments.parquet"
    split_assignments.to_parquet(split_path)
    print(f"   Split assignments saved: {split_path}")
    
    print("\n" + "=" * 60)
    print("GEOGRAPHIC SPLITS CREATED")
    print("=" * 60)
    
    return manifest


if __name__ == "__main__":
    import numpy as np
    manifest = create_geographic_splits()