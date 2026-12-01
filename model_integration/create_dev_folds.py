"""
Create basin-grouped CV folds within development data (train + val basins).
Test basins remain completely fixed and untouched.
"""
import json
import numpy as np
import pandas as pd
from pathlib import Path
from nepal_data.acquire import DATA
from sklearn.model_selection import GroupKFold

OUTPUT_DIR = DATA / "processed/benchmark"
OUTPUT_DIR.mkdir(exist_ok=True)

SPLIT_MANIFEST = DATA / "processed/split_manifest.json"
PROXY_PATH = DATA / "processed/exploratory_proxy_dataset.parquet"
REACHES_PATH = DATA / "processed/reaches.parquet"
SPLIT_ASSIGNMENTS = DATA / "processed/split_assignments.parquet"

N_FOLDS = 5
SEED = 42


def create_dev_folds():
    """Create basin-grouped CV folds for development data (train + val)."""
    print("=" * 60)
    print("CREATING BASIN-GROUPED CV FOLDS FOR DEVELOPMENT DATA")
    print("=" * 60)
    
    # Load manifest
    with open(SPLIT_MANIFEST) as f:
        manifest = json.load(f)
    
    train_basins = set(manifest['train_basins'])
    val_basins = set(manifest['val_basins'])
    test_basins = set(manifest['test_basins'])
    dev_basins = train_basins | val_basins
    
    print(f"Train basins: {len(train_basins)}")
    print(f"Val basins: {len(val_basins)}")
    print(f"Dev basins (train+val): {len(dev_basins)}")
    print(f"Test basins (fixed): {len(test_basins)}")
    
    # Load data
    proxy = pd.read_parquet(PROXY_PATH)
    reaches = pd.read_parquet(REACHES_PATH)
    splits = pd.read_parquet(SPLIT_ASSIGNMENTS)
    
    # Merge
    data = proxy.merge(reaches[['source_segment_id', 'basin_id', 'length_m', 'drainage_area_km2', 'discharge_mean_m3s', 'ORD_STRA', 'terrain_min_m', 'terrain_max_m', 'terrain_mean_m', 'terrain_std_m']], on='source_segment_id', how='left', suffixes=('_proxy', '_reach'))
    data = data.merge(splits[['source_segment_id', 'split']], on='source_segment_id', how='left')
    
    # Check columns after merge
    print(f"Columns after merge: {list(data.columns)}")
    print(f"Has basin_id: {'basin_id' in data.columns}")
    if 'basin_id_proxy' in data.columns:
        print(f"Has basin_id_proxy: True")
        data['basin_id'] = data['basin_id_proxy']
    elif 'basin_id_reach' in data.columns:
        print(f"Has basin_id_reach: True")
        data['basin_id'] = data['basin_id_reach']
    
    print(f"Final basin_id sample: {data['basin_id'].head()}")
    
    # Filter to development basins only
    dev_data = data[data['basin_id'].isin(dev_basins)].copy()
    test_data = data[data['basin_id'].isin(test_basins)].copy()
    
    print(f"\nDev reaches: {len(dev_data)}")
    print(f"Test reaches: {len(test_data)}")
    
    # Derive targets using shared formulas
    from model_integration.proxy_labels import compute_theoretical_power_kw, compute_weak_suitability_label
    dev_data['theoretical_power_proxy_kw'] = compute_theoretical_power_kw(
        dev_data['modeled_discharge_proxy_m3s'].values,
        dev_data['copernicus_gross_head_proxy_m'].values
    )
    dev_data['weak_suitability_label'] = compute_weak_suitability_label(
        dev_data['screening_score'].values
    )
    
    test_data['theoretical_power_proxy_kw'] = compute_theoretical_power_kw(
        test_data['modeled_discharge_proxy_m3s'].values,
        test_data['copernicus_gross_head_proxy_m'].values
    )
    test_data['weak_suitability_label'] = compute_weak_suitability_label(
        test_data['screening_score'].values
    )
    
    # Features
    FEATURES_4 = ['length_m', 'drainage_area_km2', 'discharge_mean_m3s', 'ORD_STRA']
    TERRAIN_FEATURES = ['terrain_min_m', 'terrain_max_m', 'terrain_mean_m', 'terrain_std_m']
    
    # Prepare features
    X_dev = dev_data[FEATURES_4].copy()
    X_dev = X_dev.replace([np.inf, -np.inf], np.nan)
    
    X_test = test_data[FEATURES_4].copy()
    X_test = X_test.replace([np.inf, -np.inf], np.nan)
    
    # Basin groups for GroupKFold
    groups = dev_data['basin_id'].values
    
    # Create folds
    gkf = GroupKFold(n_splits=N_FOLDS)
    fold_assignments = np.full(len(dev_data), -1, dtype=int)
    
    for fold_idx, (train_idx, val_idx) in enumerate(gkf.split(X_dev, groups=groups)):
        fold_assignments[val_idx] = fold_idx
    
    # Save fold assignments
    dev_data['cv_fold'] = fold_assignments
    fold_info = []
    
    for fold_idx in range(N_FOLDS):
        fold_mask = fold_assignments == fold_idx
        fold_basins = dev_data.loc[fold_mask, 'basin_id'].unique()
        fold_reaches = fold_mask.sum()
        fold_info.append({
            'fold': int(fold_idx),
            'basins': fold_basins.tolist(),
            'n_basins': len(fold_basins),
            'n_reaches': int(fold_reaches)
        })
        print(f"  Fold {fold_idx}: {len(fold_basins)} basins, {fold_reaches} reaches")
    
    # Save fold assignments
    fold_df = dev_data[['source_segment_id', 'basin_id', 'cv_fold']].copy()
    fold_path = OUTPUT_DIR / "dev_cv_folds.parquet"
    fold_df.to_parquet(fold_path, index=False)
    print(f"\nSaved fold assignments: {fold_path}")
    
    # Save fold info
    with open(OUTPUT_DIR / "dev_cv_fold_info.json", "w") as f:
        json.dump(fold_info, f, indent=2)
    
    # Save dev and test data for experiments
    dev_data.to_parquet(OUTPUT_DIR / "dev_data.parquet", index=False)
    test_data.to_parquet(OUTPUT_DIR / "test_data.parquet", index=False)
    
    print(f"\nDev data saved: {OUTPUT_DIR / 'dev_data.parquet'}")
    print(f"Test data saved: {OUTPUT_DIR / 'test_data.parquet'}")
    
    return dev_data, test_data, FEATURES_4, TERRAIN_FEATURES, fold_assignments


if __name__ == "__main__":
    create_dev_folds()