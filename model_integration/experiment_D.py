"""
Run Experiment D: Missing-input scenario - predict head from Q-only, compute power.
Compare with direct power regression on same reaches.
"""
import json
import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

from nepal_data.acquire import DATA
from model_integration.evaluation import evaluate_regression, evaluate_classification, evaluate_on_test, save_per_reach_predictions
from model_integration.proxy_labels import compute_theoretical_power_kw

OUTPUT_DIR = DATA / "processed/benchmark"
EXPERIMENT_DIR = OUTPUT_DIR / "experiment_D"
EXPERIMENT_DIR.mkdir(exist_ok=True)

SEED = 42
N_ESTIMATORS = 500
MAX_DEPTH = 15
N_JOBS = -1

# Q-only features (exclude any that directly encode head/elevation)
Q_FEATURES = ['length_m', 'drainage_area_km2', 'discharge_mean_m3s', 'ORD_STRA']
# Features that could reconstruct head (to be withheld)
HEAD_RELATED = ['terrain_min_m', 'terrain_max_m', 'terrain_mean_m', 'terrain_std_m']


def load_data():
    dev_data = pd.read_parquet(OUTPUT_DIR / "dev_data.parquet")
    test_data = pd.read_parquet(OUTPUT_DIR / "test_data.parquet")
    return dev_data, test_data


def prepare_features(data, feature_cols, fit_imputer=None, fit_scaler=None):
    X = data[feature_cols].copy()
    X = X.replace([np.inf, -np.inf], np.nan)
    
    if fit_imputer is None:
        imputer = SimpleImputer(strategy='median')
        imputer.fit(X)
    else:
        imputer = fit_imputer
    
    X_imputed = imputer.transform(X)
    
    if fit_scaler is None:
        scaler = StandardScaler()
        scaler.fit(X_imputed)
    else:
        scaler = fit_scaler
    
    X_scaled = scaler.transform(X_imputed)
    return X_scaled, imputer, scaler


def train_fold(fold_idx, dev_data):
    train_mask = dev_data['cv_fold'] != fold_idx
    val_mask = dev_data['cv_fold'] == fold_idx
    
    train_data = dev_data[train_mask].copy()
    val_data = dev_data[val_mask].copy()
    
    # Q-only features for head prediction
    X_train, imputer, scaler = prepare_features(train_data, Q_FEATURES)
    X_val = prepare_features(val_data, Q_FEATURES, fit_imputer=imputer, fit_scaler=scaler)[0]
    
    models = {}
    predictions = {}
    
    # 1. Predict head from Q-only features
    y_head_train = train_data['copernicus_gross_head_proxy_m'].values
    train_valid = np.isfinite(y_head_train)
    if train_valid.any():
        model_head = RandomForestRegressor(n_estimators=N_ESTIMATORS, max_depth=MAX_DEPTH, random_state=SEED, n_jobs=N_JOBS)
        model_head.fit(X_train[train_valid], y_head_train[train_valid])
        head_pred = model_head.predict(X_val)
        models['head_from_q'] = model_head
        predictions['head_from_q'] = head_pred
    else:
        head_pred = np.full(len(val_data), np.nan)
    
    # 2. Compute power from Q * predicted head (physical formula)
    q_val = val_data['modeled_discharge_proxy_m3s'].values
    power_from_q_pred = compute_theoretical_power_kw(q_val, head_pred)
    predictions['power_from_q_head'] = power_from_q_pred
    
    # 3. Direct power regression on Q-only features (no head input)
    y_power_train = train_data['theoretical_power_proxy_kw'].values
    power_train_valid = np.isfinite(y_power_train)
    if power_train_valid.any():
        model_power = RandomForestRegressor(n_estimators=N_ESTIMATORS, max_depth=MAX_DEPTH, random_state=SEED, n_jobs=N_JOBS)
        model_power.fit(X_train[power_train_valid], y_power_train[power_train_valid])
        power_direct_pred = model_power.predict(X_val)
        models['power_direct_q'] = model_power
        predictions['power_direct_q'] = power_direct_pred
    
    # 4. Direct power regression on full 8 features (reference)
    X_train_full, imputer_full, scaler_full = prepare_features(train_data, Q_FEATURES + HEAD_RELATED)
    X_val_full = prepare_features(val_data, Q_FEATURES + HEAD_RELATED, fit_imputer=imputer_full, fit_scaler=scaler_full)[0]
    
    y_power_train_full = train_data['theoretical_power_proxy_kw'].values
    if power_train_valid.any():
        model_power_full = RandomForestRegressor(n_estimators=N_ESTIMATORS, max_depth=MAX_DEPTH, random_state=SEED, n_jobs=N_JOBS)
        model_power_full.fit(X_train_full[power_train_valid], y_power_train_full[power_train_valid])
        power_full_pred = model_power_full.predict(X_val_full)
        models['power_full'] = model_power_full
        predictions['power_full'] = power_full_pred
    
    return models, predictions, imputer, scaler


def evaluate_fold(fold_idx, predictions, val_data):
    results = {}
    basins = val_data['basin_id'].values
    
    # True targets
    head_true = val_data['copernicus_gross_head_proxy_m'].values
    power_true = val_data['theoretical_power_proxy_kw'].values
    
    # Head from Q-only
    if 'head_from_q' in predictions:
        results['head_from_q'] = evaluate_regression(head_true, predictions['head_from_q'], basins, 'head_from_q')
    
    # Power from Q * predicted head
    if 'power_from_q_head' in predictions:
        results['power_from_q_head'] = evaluate_regression(power_true, predictions['power_from_q_head'], basins, 'power_from_q_head')
    
    # Direct power on Q-only
    if 'power_direct_q' in predictions:
        results['power_direct_q'] = evaluate_regression(power_true, predictions['power_direct_q'], basins, 'power_direct_q')
    
    # Direct power on full features
    if 'power_full' in predictions:
        results['power_full'] = evaluate_regression(power_true, predictions['power_full'], basins, 'power_full')
    
    return results


def run_cv():
    dev_data, test_data = load_data()
    
    print("="*60)
    print("EXPERIMENT D: MISSING-INPUT SCENARIO (Q-ONLY HEAD PREDICTION)")
    print("="*60)
    
    all_fold_results = []
    
    for fold_idx in range(5):
        print(f"\n--- Fold {fold_idx} ---")
        models, predictions, imputer, scaler = train_fold(fold_idx, dev_data)
        
        val_mask = dev_data['cv_fold'] == fold_idx
        val_data = dev_data[val_mask].copy()
        fold_results = evaluate_fold(fold_idx, predictions, val_data)
        all_fold_results.append(fold_results)
        
        for target, res in fold_results.items():
            if 'error' not in res:
                print(f"  {target}: pooled MAE={res['pooled']['mae']:.1f}, equal-basin MAE={res['equal_basin']['mae']:.1f}")
    
    # Aggregate
    print("\n" + "="*60)
    print("CV AGGREGATE")
    print("="*60)
    
    target_names = ['head_from_q', 'power_from_q_head', 'power_direct_q', 'power_full']
    for target in target_names:
        pooled_maes = []
        equal_basin_maes = []
        for fold_res in all_fold_results:
            if target in fold_res and 'error' not in fold_res[target]:
                pooled_maes.append(fold_res[target]['pooled']['mae'])
                equal_basin_maes.append(fold_res[target]['equal_basin']['mae'])
        
        if pooled_maes:
            print(f"\n{target}:")
            print(f"  pooled MAE: {np.mean(pooled_maes):.1f}±{np.std(pooled_maes):.1f}")
            print(f"  equal-basin MAE: {np.mean(equal_basin_maes):.1f}±{np.std(equal_basin_maes):.1f}")
    
    # Final test evaluation
    print("\n" + "="*60)
    print("TEST SET EVALUATION")
    print("="*60)
    
    # Train final models on all dev data
    X_dev, imputer, scaler = prepare_features(dev_data, Q_FEATURES)
    
    # Head from Q
    y_head = dev_data['copernicus_gross_head_proxy_m'].values
    head_valid = np.isfinite(y_head)
    model_head = RandomForestRegressor(n_estimators=N_ESTIMATORS, max_depth=MAX_DEPTH, random_state=SEED, n_jobs=N_JOBS)
    model_head.fit(X_dev[head_valid], y_head[head_valid])
    
    # Direct power Q-only
    y_power = dev_data['theoretical_power_proxy_kw'].values
    power_valid = np.isfinite(y_power)
    model_power_q = RandomForestRegressor(n_estimators=N_ESTIMATORS, max_depth=MAX_DEPTH, random_state=SEED, n_jobs=N_JOBS)
    model_power_q.fit(X_dev[power_valid], y_power[power_valid])
    
    # Full features
    X_dev_full, imputer_full, scaler_full = prepare_features(dev_data, Q_FEATURES + HEAD_RELATED)
    model_power_full = RandomForestRegressor(n_estimators=N_ESTIMATORS, max_depth=MAX_DEPTH, random_state=SEED, n_jobs=N_JOBS)
    model_power_full.fit(X_dev_full[power_valid], y_power[power_valid])
    
    # Test predictions
    X_test = prepare_features(test_data, Q_FEATURES, fit_imputer=imputer, fit_scaler=scaler)[0]
    X_test_full = prepare_features(test_data, Q_FEATURES + HEAD_RELATED, fit_imputer=imputer_full, fit_scaler=scaler_full)[0]
    
    head_pred_test = model_head.predict(X_test)
    power_from_q_head_test = compute_theoretical_power_kw(test_data['modeled_discharge_proxy_m3s'].values, head_pred_test)
    power_direct_q_test = model_power_q.predict(X_test)
    power_full_test = model_power_full.predict(X_test_full)
    
    test_predictions = pd.DataFrame({
        'head_from_q': head_pred_test,
        'power_from_q_head': power_from_q_head_test,
        'power_direct_q': power_direct_q_test,
        'power_full': power_full_test
    }, index=test_data.index)
    
    # Evaluate
    results = {}
    basins = test_data['basin_id'].values
    head_true = test_data['copernicus_gross_head_proxy_m'].values
    power_true = test_data['theoretical_power_proxy_kw'].values
    
    for target, preds in test_predictions.items():
        if target == 'head_from_q':
            results[target] = evaluate_regression(head_true, preds, basins, target)
        else:
            results[target] = evaluate_regression(power_true, preds, basins, target)
    
    print("\n" + "="*60)
    print("TEST SET RESULTS")
    print("="*60)
    
    for target, res in results.items():
        if 'error' not in res:
            print(f"\n{target}:")
            print(f"  pooled MAE: {res['pooled']['mae']:.1f}")
            print(f"  equal-basin MAE: {res['equal_basin']['mae']:.1f}")
            print(f"  bias: {res['pooled']['bias']:.1f}")
    
    # Save per-reach predictions
    export = test_data[['source_segment_id', 'basin_id', 'split', 'copernicus_gross_head_proxy_m',
                        'theoretical_power_proxy_kw', 'weak_suitability_label']].join(test_predictions)
    export.assign(model="missing_input_scenario").to_parquet(
        EXPERIMENT_DIR / "test_predictions.parquet", index=False)
    
    # Save models
    joblib.dump({'head': model_head, 'power_q': model_power_q, 'power_full': model_power_full}, EXPERIMENT_DIR / "models.joblib")
    joblib.dump(imputer, EXPERIMENT_DIR / "imputer_q.joblib")
    joblib.dump(scaler, EXPERIMENT_DIR / "scaler_q.joblib")
    joblib.dump(imputer_full, EXPERIMENT_DIR / "imputer_full.joblib")
    joblib.dump(scaler_full, EXPERIMENT_DIR / "scaler_full.joblib")
    
    with open(EXPERIMENT_DIR / "results.json", "w") as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\nResults saved to {EXPERIMENT_DIR}")
    return results


if __name__ == "__main__":
    run_cv()
