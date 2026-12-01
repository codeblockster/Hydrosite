"""
Run Experiment B: Add Copernicus terrain features to the 4-feature RF.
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

OUTPUT_DIR = DATA / "processed/benchmark"
EXPERIMENT_DIR = OUTPUT_DIR / "experiment_B"
EXPERIMENT_DIR.mkdir(exist_ok=True)

SEED = 42
N_ESTIMATORS = 500
MAX_DEPTH = 15
N_JOBS = -1

TARGETS = {
    'copernicus_gross_head_proxy_m': 'regression',
    'theoretical_power_proxy_kw': 'regression',
    'weak_suitability_label': 'classification'
}

FEATURES_4 = ['length_m', 'drainage_area_km2', 'discharge_mean_m3s', 'ORD_STRA']
TERRAIN_FEATURES = ['terrain_min_m', 'terrain_max_m', 'terrain_mean_m', 'terrain_std_m']
FEATURES_8 = FEATURES_4 + TERRAIN_FEATURES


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


def train_fold(fold_idx, dev_data, feature_cols):
    train_mask = dev_data['cv_fold'] != fold_idx
    val_mask = dev_data['cv_fold'] == fold_idx
    
    train_data = dev_data[train_mask].copy()
    val_data = dev_data[val_mask].copy()
    
    X_train, imputer, scaler = prepare_features(train_data, feature_cols)
    X_val = prepare_features(val_data, feature_cols, fit_imputer=imputer, fit_scaler=scaler)[0]
    
    models = {}
    predictions = {}
    
    for target_name, target_type in TARGETS.items():
        y_train = train_data[target_name].values
        y_val = val_data[target_name].values
        
        train_valid = np.isfinite(y_train)
        if not train_valid.any():
            continue
        
        X_tr = X_train[train_valid]
        y_tr = y_train[train_valid]
        
        if target_type == 'regression':
            model = RandomForestRegressor(
                n_estimators=N_ESTIMATORS,
                max_depth=MAX_DEPTH,
                random_state=SEED,
                n_jobs=N_JOBS
            )
            model.fit(X_tr, y_tr)
            y_pred = model.predict(X_val)
        else:
            model = RandomForestClassifier(
                n_estimators=N_ESTIMATORS,
                max_depth=MAX_DEPTH,
                random_state=SEED,
                n_jobs=N_JOBS,
                class_weight='balanced'
            )
            model.fit(X_tr, y_tr.astype(int))
            y_pred = model.predict(X_val)
            y_score = model.predict_proba(X_val)[:, 1]
            predictions[f'{target_name}_score'] = y_score
        
        models[target_name] = model
        predictions[target_name] = y_pred
    
    return models, predictions, imputer, scaler


def evaluate_fold(fold_idx, predictions, val_data):
    results = {}
    for target_name, target_type in TARGETS.items():
        if target_name not in predictions:
            continue
        y_true = val_data[target_name].values
        y_pred = predictions[target_name]
        basins = val_data['basin_id'].values
        
        if target_type == 'regression':
            results[target_name] = evaluate_regression(y_true, y_pred, basins, target_name)
        else:
            y_score = predictions.get(f'{target_name}_score', None)
            results[target_name] = evaluate_classification(y_true, y_pred, y_score, basins, target_name)
    return results


def run_cv(feature_cols, feature_set_name):
    dev_data, test_data = load_data()
    
    print(f"\n{'='*60}")
    print(f"EXPERIMENT B: {feature_set_name} FEATURES ON DEV CV FOLDS")
    print(f"{'='*60}")
    print(f"Features ({len(feature_cols)}): {feature_cols}")
    
    all_fold_results = []
    fold_imputers = {}
    fold_scalers = {}
    
    for fold_idx in range(5):
        print(f"\n--- Fold {fold_idx} ---")
        models, predictions, imputer, scaler = train_fold(fold_idx, dev_data, feature_cols)
        fold_imputers[fold_idx] = imputer
        fold_scalers[fold_idx] = scaler
        
        val_mask = dev_data['cv_fold'] == fold_idx
        val_data = dev_data[val_mask].copy()
        fold_results = evaluate_fold(fold_idx, predictions, val_data)
        all_fold_results.append(fold_results)
        
        for target, res in fold_results.items():
            if 'error' not in res:
                if target in ['copernicus_gross_head_proxy_m', 'theoretical_power_proxy_kw']:
                    print(f"  {target}: pooled MAE={res['pooled']['mae']:.1f}, equal-basin MAE={res['equal_basin']['mae']:.1f}")
                else:
                    print(f"  {target}: pooled bal_acc={res['pooled']['balanced_accuracy']:.3f}, equal-basin bal_acc={res['equal_basin']['balanced_accuracy']:.3f}")
    
    # Aggregate
    cv_summary = {}
    for target in TARGETS:
        pooled_maes = []
        equal_basin_maes = []
        pooled_bal_accs = []
        equal_basin_bal_accs = []
        
        for fold_res in all_fold_results:
            if target in fold_res and 'error' not in fold_res[target]:
                res = fold_res[target]
                if TARGETS[target] == 'regression':
                    pooled_maes.append(res['pooled']['mae'])
                    equal_basin_maes.append(res['equal_basin']['mae'])
                else:
                    pooled_bal_accs.append(res['pooled']['balanced_accuracy'])
                    equal_basin_bal_accs.append(res['equal_basin']['balanced_accuracy'])
        
        if pooled_maes:
            cv_summary[target] = {
                'pooled_mae_mean': float(np.mean(pooled_maes)),
                'pooled_mae_std': float(np.std(pooled_maes)),
                'equal_basin_mae_mean': float(np.mean(equal_basin_maes)),
                'equal_basin_mae_std': float(np.std(equal_basin_maes)),
            }
        elif pooled_bal_accs:
            cv_summary[target] = {
                'pooled_bal_acc_mean': float(np.mean(pooled_bal_accs)),
                'pooled_bal_acc_std': float(np.std(pooled_bal_accs)),
                'equal_basin_bal_acc_mean': float(np.mean(equal_basin_bal_accs)),
                'equal_basin_bal_acc_std': float(np.std(equal_basin_bal_accs)),
            }
    
    return cv_summary, all_fold_results, fold_imputers, fold_scalers


def train_final_and_test(feature_cols, feature_set_name):
    dev_data, test_data = load_data()
    
    X_dev, imputer, scaler = prepare_features(dev_data, feature_cols)
    final_models = {}
    
    for target_name, target_type in TARGETS.items():
        y = dev_data[target_name].values
        valid = np.isfinite(y)
        
        if not valid.any():
            continue
        
        if target_type == 'regression':
            model = RandomForestRegressor(
                n_estimators=N_ESTIMATORS,
                max_depth=MAX_DEPTH,
                random_state=SEED,
                n_jobs=N_JOBS
            )
        else:
            model = RandomForestClassifier(
                n_estimators=N_ESTIMATORS,
                max_depth=MAX_DEPTH,
                random_state=SEED,
                n_jobs=N_JOBS,
                class_weight='balanced'
            )
        
        model.fit(X_dev[valid], y[valid])
        final_models[target_name] = model
    
    X_test = prepare_features(test_data, feature_cols, fit_imputer=imputer, fit_scaler=scaler)[0]
    
    test_predictions = pd.DataFrame(index=test_data.index)
    for target_name, model in final_models.items():
        if target_name in ['copernicus_gross_head_proxy_m', 'theoretical_power_proxy_kw']:
            test_predictions[target_name] = model.predict(X_test)
        else:
            test_predictions[target_name] = model.predict(X_test)
            test_predictions[f'{target_name}_score'] = model.predict_proba(X_test)[:, 1]
    
    test_results = evaluate_on_test(test_predictions, test_data, list(TARGETS.keys()), f"RF_{feature_set_name}")
    
    save_per_reach_predictions(test_predictions, test_data, EXPERIMENT_DIR / f"test_predictions_{feature_set_name}.parquet", f"RF_{feature_set_name}")
    
    joblib.dump(final_models, EXPERIMENT_DIR / f"models_{feature_set_name}.joblib")
    joblib.dump(imputer, EXPERIMENT_DIR / f"imputer_{feature_set_name}.joblib")
    joblib.dump(scaler, EXPERIMENT_DIR / f"scaler_{feature_set_name}.joblib")
    
    return test_results, test_predictions


if __name__ == "__main__":
    # Run CV for 4 features (baseline)
    print("Running 4-feature baseline CV...")
    cv_4, _, _, _ = run_cv(FEATURES_4, "4feature")
    
    # Run CV for 8 features (with terrain)
    print("\nRunning 8-feature (with terrain) CV...")
    cv_8, _, _, _ = run_cv(FEATURES_8, "8feature")
    
    # Compare CV results
    print("\n" + "="*60)
    print("CV COMPARISON: 4 vs 8 FEATURES")
    print("="*60)
    
    for target in TARGETS:
        if target in cv_4 and target in cv_8:
            if TARGETS[target] == 'regression':
                print(f"\n{target}:")
                print(f"  4-feature: pooled MAE={cv_4[target]['pooled_mae_mean']:.1f}±{cv_4[target]['pooled_mae_std']:.1f}, equal-basin MAE={cv_4[target]['equal_basin_mae_mean']:.1f}±{cv_4[target]['equal_basin_mae_std']:.1f}")
                print(f"  8-feature: pooled MAE={cv_8[target]['pooled_mae_mean']:.1f}±{cv_8[target]['pooled_mae_std']:.1f}, equal-basin MAE={cv_8[target]['equal_basin_mae_mean']:.1f}±{cv_8[target]['equal_basin_mae_std']:.1f}")
                delta = cv_8[target]['pooled_mae_mean'] - cv_4[target]['pooled_mae_mean']
                print(f"  Delta: {delta:+.1f} ({'improvement' if delta < 0 else 'worse'})")
            else:
                print(f"\n{target}:")
                print(f"  4-feature: pooled bal_acc={cv_4[target]['pooled_bal_acc_mean']:.3f}±{cv_4[target]['pooled_bal_acc_std']:.3f}")
                print(f"  8-feature: pooled bal_acc={cv_8[target]['pooled_bal_acc_mean']:.3f}±{cv_8[target]['pooled_bal_acc_std']:.3f}")
                delta = cv_8[target]['pooled_bal_acc_mean'] - cv_4[target]['pooled_bal_acc_mean']
                print(f"  Delta: {delta:+.3f} ({'improvement' if delta > 0 else 'worse'})")
    
    # Final test evaluation
    print("\n" + "="*60)
    print("TEST SET EVALUATION")
    print("="*60)
    
    test_4, pred_4 = train_final_and_test(FEATURES_4, "4feature")
    test_8, pred_8 = train_final_and_test(FEATURES_8, "8feature")
    
    print("\n4-feature test results:")
    for target, res in test_4.items():
        if target == 'model': continue
        if 'error' not in res:
            if TARGETS[target] == 'regression':
                print(f"  {target}: pooled MAE={res['pooled']['mae']:.1f}, equal-basin MAE={res['equal_basin']['mae']:.1f}")
            else:
                print(f"  {target}: pooled bal_acc={res['pooled']['balanced_accuracy']:.3f}, equal-basin bal_acc={res['equal_basin']['balanced_accuracy']:.3f}")
    
    print("\n8-feature test results:")
    for target, res in test_8.items():
        if target == 'model': continue
        if 'error' not in res:
            if TARGETS[target] == 'regression':
                print(f"  {target}: pooled MAE={res['pooled']['mae']:.1f}, equal-basin MAE={res['equal_basin']['mae']:.1f}")
            else:
                print(f"  {target}: pooled bal_acc={res['pooled']['balanced_accuracy']:.3f}, equal-basin bal_acc={res['equal_basin']['balanced_accuracy']:.3f}")
    
    # Save comparison
    comparison = {
        'cv_4feature': cv_4,
        'cv_8feature': cv_8,
        'test_4feature': test_4,
        'test_8feature': test_8
    }
    
    with open(EXPERIMENT_DIR / "comparison.json", "w") as f:
        json.dump(comparison, f, indent=2, default=str)
    
    print(f"\nResults saved to {EXPERIMENT_DIR}")