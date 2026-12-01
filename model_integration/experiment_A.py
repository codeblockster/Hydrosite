"""
Run Experiment A: Reproduce 4-feature Random Forest on dev CV folds.
"""
import json
import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, balanced_accuracy_score

from nepal_data.acquire import DATA
from model_integration.evaluation import evaluate_regression, evaluate_classification

OUTPUT_DIR = DATA / "processed/benchmark"
EXPERIMENT_DIR = OUTPUT_DIR / "experiment_A"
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


def load_data():
    """Load dev and test data with fold assignments."""
    dev_data = pd.read_parquet(OUTPUT_DIR / "dev_data.parquet")
    test_data = pd.read_parquet(OUTPUT_DIR / "test_data.parquet")
    
    # cv_fold is already in dev_data
    return dev_data, test_data


def prepare_features(data, fit_imputer=None, fit_scaler=None):
    """Prepare features with imputation and scaling."""
    X = data[FEATURES_4].copy()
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
    """Train models on one fold."""
    train_mask = dev_data['cv_fold'] != fold_idx
    val_mask = dev_data['cv_fold'] == fold_idx
    
    train_data = dev_data[train_mask].copy()
    val_data = dev_data[val_mask].copy()
    
    # Prepare features (fit on train only)
    X_train, imputer, scaler = prepare_features(train_data)
    X_val = prepare_features(val_data, fit_imputer=imputer, fit_scaler=scaler)[0]
    
    models = {}
    predictions = {}
    
    for target_name, target_type in TARGETS.items():
        y_train = train_data[target_name].values
        y_val = val_data[target_name].values
        
        # Valid training samples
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
            # Classification - need to handle NaN in y_val
            val_valid = np.isfinite(y_val)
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
    """Evaluate predictions on validation fold."""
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


def run_cv():
    """Run cross-validation on dev data."""
    print("=" * 60)
    print("EXPERIMENT A: 4-FEATURE RANDOM FOREST ON DEV CV FOLDS")
    print("=" * 60)
    
    dev_data, test_data = load_data()
    
    # Check fold distribution
    print(f"\nDev data: {len(dev_data)} reaches")
    print(f"Folds: {sorted(dev_data['cv_fold'].unique())}")
    for fold in sorted(dev_data['cv_fold'].unique()):
        fold_data = dev_data[dev_data['cv_fold'] == fold]
        print(f"  Fold {fold}: {len(fold_data)} reaches, {fold_data['basin_id'].nunique()} basins")
    
    all_fold_results = []
    all_models = {}
    fold_imputers = {}
    fold_scalers = {}
    
    for fold_idx in range(5):
        print(f"\n--- Fold {fold_idx} ---")
        models, predictions, imputer, scaler = train_fold(fold_idx, dev_data)
        all_models[fold_idx] = models
        fold_imputers[fold_idx] = imputer
        fold_scalers[fold_idx] = scaler
        
        val_mask = dev_data['cv_fold'] == fold_idx
        val_data = dev_data[val_mask].copy()
        
        fold_results = evaluate_fold(fold_idx, predictions, val_data)
        all_fold_results.append(fold_results)
        
        # Print summary
        for target, res in fold_results.items():
            if 'error' not in res:
                if target in ['copernicus_gross_head_proxy_m', 'theoretical_power_proxy_kw']:
                    print(f"  {target}: pooled MAE={res['pooled']['mae']:.1f}, equal-basin MAE={res['equal_basin']['mae']:.1f}")
                else:
                    print(f"  {target}: pooled bal_acc={res['pooled']['balanced_accuracy']:.3f}, equal-basin bal_acc={res['equal_basin']['balanced_accuracy']:.3f}")
    
    # Aggregate CV results
    print("\n" + "=" * 60)
    print("CV AGGREGATE RESULTS")
    print("=" * 60)
    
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
            print(f"{target}: pooled MAE={cv_summary[target]['pooled_mae_mean']:.1f}±{cv_summary[target]['pooled_mae_std']:.1f}, equal-basin MAE={cv_summary[target]['equal_basin_mae_mean']:.1f}±{cv_summary[target]['equal_basin_mae_std']:.1f}")
        elif pooled_bal_accs:
            cv_summary[target] = {
                'pooled_bal_acc_mean': float(np.mean(pooled_bal_accs)),
                'pooled_bal_acc_std': float(np.std(pooled_bal_accs)),
                'equal_basin_bal_acc_mean': float(np.mean(equal_basin_bal_accs)),
                'equal_basin_bal_acc_std': float(np.std(equal_basin_bal_accs)),
            }
            print(f"{target}: pooled bal_acc={cv_summary[target]['pooled_bal_acc_mean']:.3f}±{cv_summary[target]['pooled_bal_acc_std']:.3f}, equal-basin bal_acc={cv_summary[target]['equal_basin_bal_acc_mean']:.3f}±{cv_summary[target]['equal_basin_bal_acc_std']:.3f}")
    
    # Save CV results
    cv_output = {
        'experiment': 'A_4feature_RF',
        'features': FEATURES_4,
        'n_estimators': N_ESTIMATORS,
        'max_depth': MAX_DEPTH,
        'seed': SEED,
        'fold_results': all_fold_results,
        'cv_summary': cv_summary
    }
    
    with open(EXPERIMENT_DIR / "cv_results.json", "w") as f:
        json.dump(cv_output, f, indent=2, default=str)
    
    # Train final model on all dev data for test evaluation
    print("\n" + "=" * 60)
    print("TRAINING FINAL MODEL ON ALL DEV DATA FOR TEST EVALUATION")
    print("=" * 60)
    
    X_dev, imputer, scaler = prepare_features(dev_data)
    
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
    
    # Evaluate on test set
    X_test = prepare_features(test_data, fit_imputer=imputer, fit_scaler=scaler)[0]
    
    test_predictions = pd.DataFrame(index=test_data.index)
    for target_name, model in final_models.items():
        if target_name in ['copernicus_gross_head_proxy_m', 'theoretical_power_proxy_kw']:
            test_predictions[target_name] = model.predict(X_test)
        else:
            test_predictions[target_name] = model.predict(X_test)
            test_predictions[f'{target_name}_score'] = model.predict_proba(X_test)[:, 1]
    
    # Save test predictions
    from model_integration.evaluation import evaluate_on_test, save_per_reach_predictions
    
    test_results = evaluate_on_test(test_predictions, test_data, list(TARGETS.keys()), "RF_4feature")
    
    print("\n" + "=" * 60)
    print("TEST SET RESULTS")
    print("=" * 60)
    
    for target, res in test_results.items():
        if target == 'model':
            continue
        if 'error' not in res:
            if TARGETS[target] == 'regression':
                print(f"{target}: pooled MAE={res['pooled']['mae']:.1f}, equal-basin MAE={res['equal_basin']['mae']:.1f}")
            else:
                print(f"{target}: pooled bal_acc={res['pooled']['balanced_accuracy']:.3f}, equal-basin bal_acc={res['equal_basin']['balanced_accuracy']:.3f}, pos_recall={res['pooled']['recall']:.3f}")
    
    # Save per-reach predictions
    save_per_reach_predictions(test_predictions, test_data, EXPERIMENT_DIR / "test_predictions.parquet", "RF_4feature")
    
    # Save final model artifacts
    joblib.dump(final_models, EXPERIMENT_DIR / "models.joblib")
    joblib.dump(imputer, EXPERIMENT_DIR / "imputer.joblib")
    joblib.dump(scaler, EXPERIMENT_DIR / "scaler.joblib")
    
    test_results['cv_summary'] = cv_summary
    with open(EXPERIMENT_DIR / "test_results.json", "w") as f:
        json.dump(test_results, f, indent=2, default=str)
    
    print(f"\nResults saved to {EXPERIMENT_DIR}")
    return test_results


if __name__ == "__main__":
    run_cv()