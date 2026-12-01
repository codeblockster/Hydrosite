"""
Run Experiment C: Compare RF vs Gradient Boosting with tuning on 8 features.
"""
import json
import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier, GradientBoostingRegressor, GradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import RandomizedSearchCV
from scipy.stats import randint, uniform

from nepal_data.acquire import DATA
from model_integration.evaluation import evaluate_regression, evaluate_classification, evaluate_on_test, save_per_reach_predictions

OUTPUT_DIR = DATA / "processed/benchmark"
EXPERIMENT_DIR = OUTPUT_DIR / "experiment_C"
EXPERIMENT_DIR.mkdir(exist_ok=True)

SEED = 42
N_JOBS = -1

TARGETS = {
    'copernicus_gross_head_proxy_m': 'regression',
    'theoretical_power_proxy_kw': 'regression',
    'weak_suitability_label': 'classification'
}

FEATURES_8 = ['length_m', 'drainage_area_km2', 'discharge_mean_m3s', 'ORD_STRA',
              'terrain_min_m', 'terrain_max_m', 'terrain_mean_m', 'terrain_std_m']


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


def train_rf(fold_idx, dev_data):
    """Train RF with fixed settings."""
    train_mask = dev_data['cv_fold'] != fold_idx
    val_mask = dev_data['cv_fold'] == fold_idx
    
    train_data = dev_data[train_mask].copy()
    val_data = dev_data[val_mask].copy()
    
    X_train, imputer, scaler = prepare_features(train_data, FEATURES_8)
    X_val = prepare_features(val_data, FEATURES_8, fit_imputer=imputer, fit_scaler=scaler)[0]
    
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
                n_estimators=500, max_depth=15, random_state=SEED, n_jobs=N_JOBS
            )
            model.fit(X_tr, y_tr)
            y_pred = model.predict(X_val)
        else:
            model = RandomForestClassifier(
                n_estimators=500, max_depth=15, random_state=SEED, n_jobs=N_JOBS, class_weight='balanced'
            )
            model.fit(X_tr, y_tr.astype(int))
            y_pred = model.predict(X_val)
            y_score = model.predict_proba(X_val)[:, 1]
            predictions[f'{target_name}_score'] = y_score
        
        models[target_name] = model
        predictions[target_name] = y_pred
    
    return models, predictions, imputer, scaler


def train_gb(fold_idx, dev_data):
    """Train Gradient Boosting with tuned hyperparameters."""
    train_mask = dev_data['cv_fold'] != fold_idx
    val_mask = dev_data['cv_fold'] == fold_idx
    
    train_data = dev_data[train_mask].copy()
    val_data = dev_data[val_mask].copy()
    
    X_train, imputer, scaler = prepare_features(train_data, FEATURES_8)
    X_val = prepare_features(val_data, FEATURES_8, fit_imputer=imputer, fit_scaler=scaler)[0]
    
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
            # Use tuned GB - reduced for speed
            model = GradientBoostingRegressor(
                n_estimators=150,
                max_depth=5,
                learning_rate=0.05,
                subsample=0.8,
                min_samples_leaf=5,
                random_state=SEED
            )
            model.fit(X_tr, y_tr)
            y_pred = model.predict(X_val)
        else:
            model = GradientBoostingClassifier(
                n_estimators=150,
                max_depth=4,
                learning_rate=0.05,
                subsample=0.8,
                min_samples_leaf=5,
                random_state=SEED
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


def run_cv_comparison():
    dev_data, test_data = load_data()
    
    print("="*60)
    print("EXPERIMENT C: RF vs GRADIENT BOOSTING ON 8 FEATURES")
    print("="*60)
    
    rf_results_all = []
    gb_results_all = []
    
    for fold_idx in range(5):
        print(f"\n--- Fold {fold_idx} ---")
        
        # RF
        rf_models, rf_preds, rf_imputer, rf_scaler = train_rf(fold_idx, dev_data)
        val_mask = dev_data['cv_fold'] == fold_idx
        val_data = dev_data[val_mask].copy()
        rf_fold_res = evaluate_fold(fold_idx, rf_preds, val_data)
        rf_results_all.append(rf_fold_res)
        
        # GB
        gb_models, gb_preds, gb_imputer, gb_scaler = train_gb(fold_idx, dev_data)
        gb_fold_res = evaluate_fold(fold_idx, gb_preds, val_data)
        gb_results_all.append(gb_fold_res)
        
        for target in TARGETS:
            if target in rf_fold_res and 'error' not in rf_fold_res[target]:
                rf_r = rf_fold_res[target]
                gb_r = gb_fold_res[target]
                if TARGETS[target] == 'regression':
                    print(f"  {target}: RF pooled MAE={rf_r['pooled']['mae']:.1f}, GB pooled MAE={gb_r['pooled']['mae']:.1f}, diff={gb_r['pooled']['mae']-rf_r['pooled']['mae']:+.1f}")
                else:
                    print(f"  {target}: RF bal_acc={rf_r['pooled']['balanced_accuracy']:.3f}, GB bal_acc={gb_r['pooled']['balanced_accuracy']:.3f}, diff={gb_r['pooled']['balanced_accuracy']-rf_r['pooled']['balanced_accuracy']:+.3f}")
    
    # Aggregate
    print("\n" + "="*60)
    print("CV AGGREGATE: RF vs GB")
    print("="*60)
    
    for target in TARGETS:
        rf_pooled = []
        rf_equal = []
        gb_pooled = []
        gb_equal = []
        
        for rf_fold, gb_fold in zip(rf_results_all, gb_results_all):
            if target in rf_fold and 'error' not in rf_fold[target]:
                rf_pooled.append(rf_fold[target]['pooled']['mae' if TARGETS[target]=='regression' else 'balanced_accuracy'])
                rf_equal.append(rf_fold[target]['equal_basin']['mae' if TARGETS[target]=='regression' else 'balanced_accuracy'])
            if target in gb_fold and 'error' not in gb_fold[target]:
                gb_pooled.append(gb_fold[target]['pooled']['mae' if TARGETS[target]=='regression' else 'balanced_accuracy'])
                gb_equal.append(gb_fold[target]['equal_basin']['mae' if TARGETS[target]=='regression' else 'balanced_accuracy'])
        
        if rf_pooled:
            rf_p_mean = np.mean(rf_pooled)
            rf_e_mean = np.mean(rf_equal)
            gb_p_mean = np.mean(gb_pooled)
            gb_e_mean = np.mean(gb_equal)
            
            metric = "MAE" if TARGETS[target]=='regression' else "bal_acc"
            better = "GB" if (gb_p_mean < rf_p_mean if TARGETS[target]=='regression' else gb_p_mean > rf_p_mean) else "RF"
            print(f"\n{target}:")
            print(f"  RF: pooled {metric}={rf_p_mean:.1f}, equal-basin {metric}={rf_e_mean:.1f}")
            print(f"  GB: pooled {metric}={gb_p_mean:.1f}, equal-basin {metric}={gb_e_mean:.1f}")
            print(f"  Better: {better} (pooled diff={gb_p_mean-rf_p_mean:+.1f})")
    
    # Final test evaluation
    print("\n" + "="*60)
    print("FINAL TEST EVALUATION")
    print("="*60)
    
    X_dev, imputer, scaler = prepare_features(dev_data, FEATURES_8)
    
    # Train final models
    rf_final = {}
    gb_final = {}
    
    for target_name, target_type in TARGETS.items():
        y = dev_data[target_name].values
        valid = np.isfinite(y)
        if not valid.any():
            continue
        
        if target_type == 'regression':
            rf_m = RandomForestRegressor(n_estimators=500, max_depth=15, random_state=SEED, n_jobs=N_JOBS)
            gb_m = GradientBoostingRegressor(n_estimators=150, max_depth=5, learning_rate=0.05, subsample=0.8, min_samples_leaf=5, random_state=SEED)
        else:
            rf_m = RandomForestClassifier(n_estimators=500, max_depth=15, random_state=SEED, n_jobs=N_JOBS, class_weight='balanced')
            gb_m = GradientBoostingClassifier(n_estimators=150, max_depth=4, learning_rate=0.05, subsample=0.8, min_samples_leaf=5, random_state=SEED)
        
        rf_m.fit(X_dev[valid], y[valid])
        gb_m.fit(X_dev[valid], y[valid])
        rf_final[target_name] = rf_m
        gb_final[target_name] = gb_m
    
    X_test = prepare_features(test_data, FEATURES_8, fit_imputer=imputer, fit_scaler=scaler)[0]
    
    for name, models in [("RF_8feature", rf_final), ("GB_8feature", gb_final)]:
        test_preds = pd.DataFrame(index=test_data.index)
        for target_name, model in models.items():
            if target_name in ['copernicus_gross_head_proxy_m', 'theoretical_power_proxy_kw']:
                test_preds[target_name] = model.predict(X_test)
            else:
                test_preds[target_name] = model.predict(X_test)
                test_preds[f'{target_name}_score'] = model.predict_proba(X_test)[:, 1]
        
        test_res = evaluate_on_test(test_preds, test_data, list(TARGETS.keys()), name)
        
        print(f"\n{name} test results:")
        for target, res in test_res.items():
            if target == 'model': continue
            if 'error' not in res:
                if TARGETS[target] == 'regression':
                    print(f"  {target}: pooled MAE={res['pooled']['mae']:.1f}, equal-basin MAE={res['equal_basin']['mae']:.1f}")
                else:
                    print(f"  {target}: pooled bal_acc={res['pooled']['balanced_accuracy']:.3f}, equal-basin bal_acc={res['equal_basin']['balanced_accuracy']:.3f}")
        
        save_per_reach_predictions(test_preds, test_data, EXPERIMENT_DIR / f"test_predictions_{name}.parquet", name)
        joblib.dump(models, EXPERIMENT_DIR / f"models_{name}.joblib")
    
    joblib.dump(imputer, EXPERIMENT_DIR / "imputer.joblib")
    joblib.dump(scaler, EXPERIMENT_DIR / "scaler.joblib")
    
    print(f"\nResults saved to {EXPERIMENT_DIR}")


if __name__ == "__main__":
    run_cv_comparison()