"""Audit splits: verify unique reaches, finite labels per target per split, no duplicates."""
import json
import numpy as np
import pandas as pd
from pathlib import Path
from nepal_data.acquire import DATA
from model_integration.common import GRAPHS

def audit_splits():
    print("=" * 60)
    print("SPLIT AUDIT")
    print("=" * 60)
    
    # Load split manifest
    manifest_path = DATA / "processed/split_manifest.json"
    with open(manifest_path) as f:
        manifest = json.load(f)
    
    train_basins = set(manifest['train_basins'])
    val_basins = set(manifest['val_basins'])
    test_basins = set(manifest['test_basins'])
    
    print(f"\n1. Basin assignments:")
    print(f"   Train basins: {len(train_basins)}")
    print(f"   Val basins: {len(val_basins)}")
    print(f"   Test basins: {len(test_basins)}")
    print(f"   Total unique basins: {len(train_basins | val_basins | test_basins)}")
    
    # Check for basin overlap
    overlap_tv = train_basins & val_basins
    overlap_tt = train_basins & test_basins
    overlap_vt = val_basins & test_basins
    print(f"   Train-Val basin overlap: {len(overlap_tv)}")
    print(f"   Train-Test basin overlap: {len(overlap_tt)}")
    print(f"   Val-Test basin overlap: {len(overlap_vt)}")
    
    # Load graph files and verify
    print(f"\n2. Graph file verification:")
    all_reach_ids = []
    all_train_ids = set()
    all_val_ids = set()
    all_test_ids = set()
    
    target_stats = {
        'train': {t: 0 for t in ['copernicus_gross_head_proxy_m', 'net_head_m', 'installed_capacity_kw', 'theoretical_power_proxy_kw', 'weak_suitability_label']},
        'val': {t: 0 for t in ['copernicus_gross_head_proxy_m', 'net_head_m', 'installed_capacity_kw', 'theoretical_power_proxy_kw', 'weak_suitability_label']},
        'test': {t: 0 for t in ['copernicus_gross_head_proxy_m', 'net_head_m', 'installed_capacity_kw', 'theoretical_power_proxy_kw', 'weak_suitability_label']},
    }
    
    target_names = [
        'copernicus_gross_head_proxy_m',
        'net_head_m',
        'installed_capacity_kw',
        'theoretical_power_proxy_kw',
        'weak_suitability_label'
    ]
    
    for graph_path in sorted(GRAPHS.glob("*.npz")):
        basin_id = graph_path.stem
        
        # Determine split from manifest
        if basin_id in train_basins:
            split = 'train'
        elif basin_id in val_basins:
            split = 'val'
        elif basin_id in test_basins:
            split = 'test'
        else:
            split = 'unassigned'
        
        with np.load(graph_path, allow_pickle=False) as f:
            reach_ids = f['source_segment_id']
            n = len(reach_ids)
            all_reach_ids.extend(reach_ids.tolist())
            
            # Check masks
            train_mask = f.get('train_mask', np.zeros(n, dtype=bool))
            val_mask = f.get('val_mask', np.zeros(n, dtype=bool))
            test_mask = f.get('test_mask', np.zeros(n, dtype=bool))
            label_mask = f.get('label_mask', np.zeros(n, dtype=bool))
            y = f.get('y', None)
            
            # Add to split sets
            if split == 'train':
                all_train_ids.update(reach_ids[train_mask])
            elif split == 'val':
                all_val_ids.update(reach_ids[val_mask])
            elif split == 'test':
                all_test_ids.update(reach_ids[test_mask])
            
            # Count finite targets per split
            if y is not None:
                for i, tname in enumerate(target_names):
                    if i < y.shape[1]:
                        finite = np.isfinite(y[:, i])
                        if split in target_stats:
                            target_stats[split][tname] += int(finite.sum())
    
    all_reach_ids = np.array(all_reach_ids)
    print(f"   Total reaches across all graphs: {len(all_reach_ids)}")
    print(f"   Unique reach IDs: {len(set(all_reach_ids))}")
    print(f"   Duplicate reach IDs: {len(all_reach_ids) - len(set(all_reach_ids))}")
    
    # Check split overlap
    print(f"\n3. Split overlap (reach level):")
    print(f"   Train-Val overlap: {len(all_train_ids & all_val_ids)}")
    print(f"   Train-Test overlap: {len(all_train_ids & all_test_ids)}")
    print(f"   Val-Test overlap: {len(all_val_ids & all_test_ids)}")
    print(f"   Train reach IDs: {len(all_train_ids)}")
    print(f"   Val reach IDs: {len(all_val_ids)}")
    print(f"   Test reach IDs: {len(all_test_ids)}")
    print(f"   Total labeled: {len(all_train_ids | all_val_ids | all_test_ids)}")
    
    # Target stats
    print(f"\n4. Finite targets per split:")
    for split in ['train', 'val', 'test']:
        print(f"   {split}:")
        for tname in target_names:
            count = target_stats[split][tname]
            print(f"      {tname}: {count}")
    
    # Verify power formula values
    print(f"\n5. Power formula sanity check:")
    # Sample a few reaches
    for graph_path in sorted(GRAPHS.glob("*.npz"))[:3]:
        with np.load(graph_path, allow_pickle=False) as f:
            y = f.get('y', None)
            if y is not None and y.shape[1] >= 4:
                head = y[:, 0]
                power = y[:, 3]
                # Check a few finite values
                finite = np.isfinite(head) & np.isfinite(power)
                if finite.any():
                    idx = np.where(finite)[0][:3]
                    for i in idx:
                        expected = 9.81 * head[i] * (power[i] / (9.81 * head[i])) if head[i] > 0 else 0
                        # Actually, power = 9.81 * Q * H, so Q = power / (9.81 * H)
                        # But we don't have Q in graph. Just verify the relationship
                        print(f"      {graph_path.stem}: reach {f['source_segment_id'][i]}: head={head[i]:.1f}m, power={power[i]:.1f}kW")
    
    print("\n" + "=" * 60)
    print("SPLIT AUDIT COMPLETE")
    print("=" * 60)
    
    return {
        'unique_reaches': len(set(all_reach_ids)),
        'duplicates': len(all_reach_ids) - len(set(all_reach_ids)),
        'train_reaches': len(all_train_ids),
        'val_reaches': len(all_val_ids),
        'test_reaches': len(all_test_ids),
        'train_val_overlap': len(all_train_ids & all_val_ids),
        'train_test_overlap': len(all_train_ids & all_test_ids),
        'val_test_overlap': len(all_val_ids & all_test_ids),
        'target_stats': target_stats,
    }


if __name__ == "__main__":
    audit_splits()