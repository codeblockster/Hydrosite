"""
Evaluation framework for exploratory hydropower screening benchmark.
Computes pooled and equal-basin metrics for regression and classification.
"""
import json
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.metrics import (
    mean_absolute_error, mean_squared_error,
    balanced_accuracy_score, accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, average_precision_score
)
from typing import Dict, List, Optional, Tuple


def evaluate_regression(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    basins: np.ndarray,
    target_name: str
) -> Dict:
    """
    Evaluate regression with pooled and equal-basin metrics.
    
    Args:
        y_true: True values
        y_pred: Predicted values
        basins: Basin ID for each sample
        target_name: Name of target for reporting
    
    Returns:
        Dict with pooled and equal-basin metrics
    """
    # Valid samples (both true and pred finite)
    valid = np.isfinite(y_true) & np.isfinite(y_pred)
    
    if not valid.any():
        return {'error': 'No valid samples'}
    
    yt = y_true[valid]
    yp = y_pred[valid]
    bs = basins[valid]
    
    # Pooled metrics
    pooled_mae = float(mean_absolute_error(yt, yp))
    pooled_rmse = float(np.sqrt(mean_squared_error(yt, yp)))
    pooled_bias = float(np.mean(yp - yt))
    pooled_n = int(valid.sum())
    
    # Equal-basin metrics
    unique_basins = np.unique(bs)
    basin_maes = []
    basin_rmses = []
    basin_biases = []
    basin_counts = []
    
    for basin in unique_basins:
        bm = bs == basin
        if bm.sum() > 0:
            basin_maes.append(mean_absolute_error(yt[bm], yp[bm]))
            basin_rmses.append(np.sqrt(mean_squared_error(yt[bm], yp[bm])))
            basin_biases.append(np.mean(yp[bm] - yt[bm]))
            basin_counts.append(int(bm.sum()))
    
    equal_basin_mae = float(np.mean(basin_maes)) if basin_maes else np.nan
    equal_basin_rmse = float(np.mean(basin_rmses)) if basin_rmses else np.nan
    equal_basin_bias = float(np.mean(basin_biases)) if basin_biases else np.nan
    
    return {
        'target': target_name,
        'pooled': {
            'mae': pooled_mae,
            'rmse': pooled_rmse,
            'bias': pooled_bias,
            'n': pooled_n
        },
        'equal_basin': {
            'mae': equal_basin_mae,
            'rmse': equal_basin_rmse,
            'bias': equal_basin_bias,
            'n_basins': len(basin_maes),
            'basin_maes': basin_maes,
            'basin_counts': basin_counts
        }
    }


def evaluate_classification(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_score: Optional[np.ndarray],
    basins: np.ndarray,
    target_name: str,
    threshold: float = 0.5
) -> Dict:
    """
    Evaluate classification with balanced accuracy, recall, precision, etc.
    
    Args:
        y_true: True labels (0/1, NaN for missing)
        y_pred: Predicted labels (0/1)
        y_score: Predicted scores/probabilities (for AP)
        basins: Basin ID for each sample
        target_name: Name of target
        threshold: Decision threshold
    
    Returns:
        Dict with metrics
    """
    # Valid samples (true is finite)
    valid = np.isfinite(y_true)
    
    if not valid.any():
        return {'error': 'No valid samples'}
    
    yt = y_true[valid].astype(int)
    yp = y_pred[valid].astype(int)
    bs = basins[valid]
    
    # Pooled metrics
    bal_acc = balanced_accuracy_score(yt, yp)
    acc = accuracy_score(yt, yp)
    prec = precision_score(yt, yp, zero_division=0)
    rec = recall_score(yt, yp, zero_division=0)
    f1 = f1_score(yt, yp, zero_division=0)
    cm = confusion_matrix(yt, yp).tolist()
    pooled_n = int(valid.sum())
    
    # Average precision (if scores provided)
    ap = None
    if y_score is not None:
        ys = y_score[valid]
        if np.isfinite(ys).all() and len(np.unique(yt)) > 1:
            ap = float(average_precision_score(yt, ys))
    
    # Positive class prevalence
    pos_prev = float(yt.mean())
    
    # Equal-basin balanced accuracy
    unique_basins = np.unique(bs)
    basin_bal_accs = []
    basin_recalls = []
    basin_precisions = []
    basin_counts = []
    basins_with_both_classes = 0
    
    for basin in unique_basins:
        bm = bs == basin
        if bm.sum() > 0:
            ytb = yt[bm]
            ypb = yp[bm]
            if len(np.unique(ytb)) > 1:  # Both classes present
                basins_with_both_classes += 1
                basin_bal_accs.append(balanced_accuracy_score(ytb, ypb))
                basin_recalls.append(recall_score(ytb, ypb, zero_division=0))
                basin_precisions.append(precision_score(ytb, ypb, zero_division=0))
            basin_counts.append(int(bm.sum()))
    
    equal_basin_bal_acc = float(np.mean(basin_bal_accs)) if basin_bal_accs else np.nan
    equal_basin_recall = float(np.mean(basin_recalls)) if basin_recalls else np.nan
    equal_basin_precision = float(np.mean(basin_precisions)) if basin_precisions else np.nan
    
    return {
        'target': target_name,
        'pooled': {
            'balanced_accuracy': float(bal_acc),
            'accuracy': float(acc),
            'precision': float(prec),
            'recall': float(rec),
            'f1': float(f1),
            'confusion_matrix': cm,
            'average_precision': ap,
            'positive_prevalence': pos_prev,
            'n': pooled_n
        },
        'equal_basin': {
            'balanced_accuracy': equal_basin_bal_acc,
            'recall': equal_basin_recall,
            'precision': equal_basin_precision,
            'n_basins_with_both_classes': basins_with_both_classes,
            'total_basins': len(unique_basins)
        }
    }


def evaluate_on_test(
    predictions_df: pd.DataFrame,
    test_data: pd.DataFrame,
    target_cols: List[str],
    model_name: str
) -> Dict:
    """Evaluate predictions on held-out test set."""
    results = {}
    
    for target in target_cols:
        y_true = test_data[target].values
        y_pred = predictions_df[target].values
        basins = test_data['basin_id'].values
        
        if target == 'weak_suitability_label':
            # Classification
            # Need score column for AP
            score_col = f"{target}_score" if f"{target}_score" in predictions_df.columns else None
            y_score = predictions_df[score_col].values if score_col else None
            results[target] = evaluate_classification(y_true, y_pred, y_score, basins, target)
        else:
            # Regression
            results[target] = evaluate_regression(y_true, y_pred, basins, target)
    
    results['model'] = model_name
    return results


def save_per_reach_predictions(
    predictions_df: pd.DataFrame,
    test_data: pd.DataFrame,
    output_path: Path,
    model_name: str
):
    """Save per-reach predictions with all metadata."""
    # Merge predictions with test data metadata
    output_cols = [
        'source_segment_id', 'basin_id', 'split',
        'copernicus_gross_head_proxy_m', 'theoretical_power_proxy_kw', 'weak_suitability_label'
    ]
    
    output = test_data[output_cols].copy()
    
    # Add predictions
    for col in ['copernicus_gross_head_proxy_m', 'theoretical_power_proxy_kw', 'weak_suitability_label']:
        pred_col = col
        if pred_col in predictions_df.columns:
            output[f'{col}_pred'] = predictions_df[pred_col].values
        # Also add score for suitability
        if col == 'weak_suitability_label' and f'{col}_score' in predictions_df.columns:
            output[f'{col}_score'] = predictions_df[f'{col}_score'].values
    
    output['model'] = model_name
    output.to_parquet(output_path, index=False)
    print(f"Saved per-reach predictions: {output_path}")


if __name__ == "__main__":
    # Quick test
    print("Evaluation framework loaded successfully")