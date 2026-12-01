"""
Audit proxy dataset targets and explain the count discrepancy.

Proxy dataset: 21,169 labeled reaches
Readiness audit: 18,919 labeled graph rows
Total graph rows: 22,450
"""

import numpy as np
import pandas as pd
from pathlib import Path

from nepal_data.acquire import DATA

OUTPUT_DIR = DATA / "processed"


def audit_proxy_dataset():
    """Comprehensive audit of proxy dataset."""
    print("=" * 70)
    print("PROXY DATASET AUDIT")
    print("=" * 70)
    
    # Load proxy dataset
    proxy_path = OUTPUT_DIR / "exploratory_proxy_dataset.parquet"
    proxy_data = pd.read_parquet(proxy_path)
    
    print(f"\n1. PROXY DATASET SUMMARY")
    print(f"   Total reaches: {len(proxy_data)}")
    print(f"   Training-suitable: {proxy_data['training_suitable'].sum()}")
    print(f"   Training-suitable %: {proxy_data['training_suitable'].mean():.1%}")
    
    # Target columns in proxy dataset
    target_cols = [
        'copernicus_gross_head_proxy_m',
        'fabdem_elevation_drop_m',
        'copernicus_fabdem_drop_difference_m',
        'modeled_discharge_proxy_m3s',
        'screening_score',
        'copernicus_head_valid',
        'fabdem_head_valid',
        'training_suitable'
    ]
    
    for col in target_cols:
        if col in proxy_data.columns:
            finite = proxy_data[col].notna().sum()
            print(f"   {col}: {finite} finite, {len(proxy_data) - finite} missing")
        else:
            print(f"   {col}: NOT IN PROXY DATASET")
    
    # Load graph files and check labels
    print(f"\n2. GRAPH FILE LABEL AUDIT")
    from model_integration.common import GRAPHS
    
    total_graph_rows = 0
    total_labeled_rows = 0
    total_finite_targets = 0
    graphs_with_labels = 0
    
    graph_files = sorted(GRAPHS.glob("*.npz"))
    
    for graph_path in graph_files:
        basin_id = graph_path.stem
        with np.load(graph_path, allow_pickle=False) as src:
            n_rows = len(src['source_segment_id'])
            label_mask = src.get('label_mask', np.zeros(n_rows, dtype=bool))
            y = src.get('y', None)
            
            total_graph_rows += n_rows
            labeled = label_mask.sum()
            total_labeled_rows += labeled
            
            if y is not None:
                finite_per_target = np.isfinite(y).sum(axis=0)
                total_finite_targets += int(np.isfinite(y).any(axis=1).sum())
                
                if labeled > 0:
                    graphs_with_labels += 1
                    
                    # Check target ranges - handle NaN arrays safely
                    head_finite = y[:, 0][np.isfinite(y[:, 0])]
                    power_finite = y[:, 3][np.isfinite(y[:, 3])]
                    suit_finite = y[:, 4][np.isfinite(y[:, 4])]
                    
                    head_str = f"{head_finite.min():.1f}-{head_finite.max():.1f}m" if len(head_finite) > 0 else "no valid"
                    power_str = f"{power_finite.min():.1f}-{power_finite.max():.1f}kW" if len(power_finite) > 0 else "no valid"
                    suit_str = f"{int(suit_finite.min())}-{int(suit_finite.max())}" if len(suit_finite) > 0 else "no valid"
                    
                    print(f"   {basin_id}: {labeled}/{n_rows} labeled, "
                          f"head proxy: {head_str}, "
                          f"power: {power_str}, "
                          f"suitability: {suit_str}")
    
    print(f"\n3. SUMMARY")
    print(f"   Total graph rows: {total_graph_rows}")
    print(f"   Total labeled rows: {total_labeled_rows}")
    print(f"   Total finite targets: {total_finite_targets}")
    print(f"   Graphs with labels: {graphs_with_labels}/{len(graph_files)}")
    
    # Check discrepancy
    print(f"\n4. DISCREPANCY ANALYSIS")
    print(f"   Proxy dataset training-suitable: 21,157")
    print(f"   Graph labeled rows (label_mask=True): {total_labeled_rows}")
    print(f"   Difference: {21157 - total_labeled_rows}")
    
    # Check what's in label_mask vs training_suitable
    print(f"\n5. LABEL_MASK vs TRAINING_SUITABLE")
    # The label_mask might be more restrictive than training_suitable
    # Let's check one graph in detail
    graph_path = list(GRAPHS.glob("*.npz"))[2]  # HS-GANDAKI_NARAYANI
    with np.load(graph_path, allow_pickle=False) as src:
        reach_ids = src['source_segment_id']
        label_mask = src.get('label_mask', None)
        y = src.get('y', None)
        
        print(f"   {graph_path.stem}: {len(reach_ids)} reaches")
        if label_mask is not None:
            print(f"   label_mask True: {label_mask.sum()}")
            print(f"   label_mask False: {(~label_mask).sum()}")
        if y is not None:
            print(f"   y shape: {y.shape}")
            for i, name in enumerate(['head', 'net_head', 'capacity', 'power', 'suitability']):
                finite = np.isfinite(y[:, i]).sum()
                print(f"   Target {i} ({name}): {finite} finite")
    
    # Check proxy dataset for same reaches
    print(f"\n6. PROXY DATASET FOR SAME REACHES")
    proxy_subset = proxy_data[proxy_data['source_segment_id'].isin(reach_ids)]
    print(f"   Proxy reaches found: {len(proxy_subset)}")
    print(f"   Proxy training_suitable: {proxy_subset['training_suitable'].sum()}")
    print(f"   Proxy head proxy finite: {proxy_subset['copernicus_gross_head_proxy_m'].notna().sum()}")
    print(f"   Proxy discharge finite: {proxy_subset['modeled_discharge_proxy_m3s'].notna().sum()}")
    print(f"   Proxy screening_score finite: {proxy_subset['screening_score'].notna().sum()}")
    
    # Check where training_suitable=True but label_mask=False
    reach_ids_masked = reach_ids[~label_mask]
    proxy_masked = proxy_data[proxy_data['source_segment_id'].isin(reach_ids_masked)]
    print(f"\n   Reaches with label_mask=False: {len(reach_ids_masked)}")
    print(f"   Their training_suitable: {proxy_masked['training_suitable'].sum()}")
    print(f"   Their head proxy finite: {proxy_masked['copernicus_gross_head_proxy_m'].notna().sum()}")
    print(f"   Their discharge finite: {proxy_masked['modeled_discharge_proxy_m3s'].notna().sum()}")
    print(f"   Their screening_score finite: {proxy_masked['screening_score'].notna().sum()}")
    
    return {
        'total_graph_rows': total_graph_rows,
        'total_labeled_rows': total_labeled_rows,
        'total_finite_targets': total_finite_targets,
        'proxy_training_suitable': 21157
    }


if __name__ == "__main__":
    audit_proxy_dataset()