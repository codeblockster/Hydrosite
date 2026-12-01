"""Train simple baselines on exploratory proxy targets using shared definitions."""
import json
import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.linear_model import Ridge, LinearRegression
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.metrics import mean_absolute_error, mean_squared_error, accuracy_score, f1_score, balanced_accuracy_score, confusion_matrix
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from nepal_data.acquire import DATA
from model_integration.proxy_labels import (
    TARGET_NAMES_V2,
    TARGET_TYPES_V2,
    AVAILABLE_MASK_V2,
    compute_theoretical_power_kw,
    compute_weak_suitability_label,
)

PROXY_PATH = DATA / "processed/exploratory_proxy_dataset.parquet"
REACHES_PATH = DATA / "processed/reaches.parquet"
SPLIT_PATH = DATA / "processed/split_assignments.parquet"
OUTPUT_DIR = DATA / "processed/baselines"
OUTPUT_DIR.mkdir(exist_ok=True)

# Feature columns from reaches.parquet
FEATURES = [
    'length_m', 'drainage_area_km2', 'discharge_mean_m3s', 'ORD_STRA'
]

# Available targets for training (from shared definitions)
TRAIN_TARGETS = {
    'copernicus_gross_head_proxy_m': 'regression',
    'theoretical_power_proxy_kw': 'regression',
    'weak_suitability_label': 'classification'
}


def load_data():
    """Load proxy dataset, reaches features, and split assignments."""
    proxy = pd.read_parquet(PROXY_PATH)
    reaches = pd.read_parquet(REACHES_PATH)
    splits = pd.read_parquet(SPLIT_PATH)
    
    # Merge reaches features with proxy targets
    reaches_features = reaches[['source_segment_id'] + FEATURES].copy()
    data = proxy.merge(reaches_features, on='source_segment_id', how='left')
    data = data.merge(splits[['source_segment_id', 'split']], on='source_segment_id', how='left')
    
    # Derive theoretical power proxy using shared formula
    data['theoretical_power_proxy_kw'] = compute_theoretical_power_kw(
        data['modeled_discharge_proxy_m3s'].values,
        data['copernicus_gross_head_proxy_m'].values
    )
    
    # Derive weak suitability label using shared definition
    data['weak_suitability_label'] = compute_weak_suitability_label(
        data['screening_score'].values
    )
    
    return data


def prepare_features(data, train_mask):
    """Fit imputer and scaler on training data only."""
    X = data[FEATURES].copy()
    X = X.replace([np.inf, -np.inf], np.nan)
    
    train_mask_arr = train_mask.values if hasattr(train_mask, 'values') else train_mask
    
    # Fit imputer on train
    imputer = SimpleImputer(strategy='median')
    imputer.fit(X[train_mask_arr])
    X_imputed = imputer.transform(X)
    
    # Fit scaler on train
    scaler = StandardScaler()
    scaler.fit(X_imputed[train_mask_arr])
    X_scaled = scaler.transform(X_imputed)
    
    return X_scaled, imputer, scaler


def evaluate_regression(y_true, y_pred):
    """Evaluate regression on values (already filtered to test set)."""
    valid = ~np.isnan(y_true) & ~np.isnan(y_pred)
    if not valid.any():
        return {'mae': np.nan, 'rmse': np.nan, 'bias': np.nan, 'n': 0}
    
    yt = y_true[valid]
    yp = y_pred[valid]
    
    return {
        'mae': float(mean_absolute_error(yt, yp)),
        'rmse': float(np.sqrt(mean_squared_error(yt, yp))),
        'bias': float(np.mean(yp - yt)),
        'n': int(valid.sum())
    }


def evaluate_classification(y_true, y_pred):
    """Evaluate classification on values (already filtered to test set)."""
    valid = ~np.isnan(y_true) & ~np.isnan(y_pred)
    if not valid.any():
        return {'accuracy': np.nan, 'balanced_accuracy': np.nan, 'f1': np.nan, 'n': 0, 'cm': None}
    
    yt = y_true[valid].astype(int)
    yp = y_pred[valid].astype(int)
    
    return {
        'accuracy': float(accuracy_score(yt, yp)),
        'balanced_accuracy': float(balanced_accuracy_score(yt, yp)),
        'f1': float(f1_score(yt, yp, average='weighted')),
        'n': int(valid.sum()),
        'cm': confusion_matrix(yt, yp).tolist()
    }


def train_regression_baselines(X, y, train_mask, test_mask, target_name):
    """Train regression baselines for a target."""
    results = {}
    
    train_mask_arr = train_mask.values if hasattr(train_mask, 'values') else train_mask
    test_mask_arr = test_mask.values if hasattr(test_mask, 'values') else test_mask
    
    y_train = y[train_mask_arr]
    y_test = y[test_mask_arr]
    
    # Valid training samples
    train_valid = ~np.isnan(y_train)
    if not train_valid.any():
        return results
    
    X_train = X[train_mask_arr][train_valid]
    y_train_clean = y_train[train_valid]
    X_test = X[test_mask_arr]
    
    # 1. Mean baseline
    mean_pred = np.full_like(y_test, np.nanmean(y_train_clean))
    results['mean'] = evaluate_regression(y_test, mean_pred)
    
    # 2. Median baseline
    median_pred = np.full_like(y_test, np.nanmedian(y_train_clean))
    results['median'] = evaluate_regression(y_test, median_pred)
    
    # 3. Linear Regression
    lr = LinearRegression()
    lr.fit(X_train, y_train_clean)
    lr_pred = lr.predict(X_test)
    results['linear'] = evaluate_regression(y_test, lr_pred)
    
    # 4. Ridge Regression
    ridge = Ridge(alpha=1.0)
    ridge.fit(X_train, y_train_clean)
    ridge_pred = ridge.predict(X_test)
    results['ridge'] = evaluate_regression(y_test, ridge_pred)
    
    # 5. Random Forest
    rf = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train_clean)
    rf_pred = rf.predict(X_test)
    results['random_forest'] = evaluate_regression(y_test, rf_pred)
    
    return results


def train_classification_baselines(X, y, train_mask, test_mask, target_name):
    """Train classification baselines for a target."""
    results = {}
    
    train_mask_arr = train_mask.values if hasattr(train_mask, 'values') else train_mask
    test_mask_arr = test_mask.values if hasattr(test_mask, 'values') else test_mask
    
    y_train = y[train_mask_arr]
    y_test = y[test_mask_arr]
    
    # Valid training samples (excluding NaN)
    train_valid = ~np.isnan(y_train)
    if not train_valid.any():
        return results
    
    X_train = X[train_mask_arr][train_valid]
    y_train_clean = y_train[train_valid].astype(int)
    X_test = X[test_mask_arr]
    
    # 1. Majority class baseline
    majority = np.bincount(y_train_clean).argmax()
    maj_pred = np.full_like(y_test, majority, dtype=float)
    results['majority'] = evaluate_classification(y_test, maj_pred)
    
    # 2. Random Forest Classifier
    rf = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train_clean)
    rf_pred = rf.predict(X_test)
    results['random_forest'] = evaluate_classification(y_test, rf_pred)
    
    return results


def main():
    print("=" * 60)
    print("TRAINING EXPLORATORY PROXY BASELINES (TEST EVALUATION)")
    print("=" * 60)
    
    data = load_data()
    
    train_mask = data['split'] == 'train'
    val_mask = data['split'] == 'val'
    test_mask = data['split'] == 'test'
    
    print(f"Train: {train_mask.sum()}, Val: {val_mask.sum()}, Test: {test_mask.sum()}")
    
    # Prepare features (fit on train only)
    X, imputer, scaler = prepare_features(data, train_mask)
    
    all_results = {}
    
    for target_name, target_type in TRAIN_TARGETS.items():
        print(f"\n--- {target_name} ({target_type}) ---")
        
        y = data[target_name].values.astype(float)
        
        if target_type == 'regression':
            results = train_regression_baselines(X, y, train_mask, test_mask, target_name)
        else:
            results = train_classification_baselines(X, y, train_mask, test_mask, target_name)
        
        all_results[target_name] = results
        
        # Print best result on test
        if target_type == 'regression' and results:
            best = min(results.items(), key=lambda x: x[1]['mae'] if not np.isnan(x[1]['mae']) else float('inf'))
            print(f"  Best MAE (test): {best[0]} = {best[1]['mae']:.4f} (n={best[1]['n']})")
        elif results:
            best = max(results.items(), key=lambda x: x[1]['balanced_accuracy'] if not np.isnan(x[1]['balanced_accuracy']) else -1)
            print(f"  Best Balanced Acc (test): {best[0]} = {best[1]['balanced_accuracy']:.4f} (n={best[1]['n']})")
    
    # Save results
    output_path = OUTPUT_DIR / "baseline_results_test.json"
    with open(output_path, 'w') as f:
        json.dump(all_results, f, indent=2)
    print(f"\nTest results saved to {output_path}")
    
    # Also save imputer and scaler
    joblib.dump(imputer, OUTPUT_DIR / "feature_imputer.joblib")
    joblib.dump(scaler, OUTPUT_DIR / "feature_scaler.joblib")
    
    print("\n" + "=" * 60)
    print("BASELINE TEST EVALUATION COMPLETE")
    print("=" * 60)
    
    return all_results


if __name__ == "__main__":
    main()