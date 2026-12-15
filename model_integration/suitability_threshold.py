"""Experiment 3 - improve the weak-suitability classification.

The archived pipeline used the estimator's class prediction (prob >= 0.5) with no
threshold tuning and no BCE objective. Here we:

* measure the current model at the fixed 0.5 threshold,
* choose a threshold that maximises *equal-basin* balanced accuracy on the
  out-of-fold development scores (basins are eligible only when they contain both
  classes, matching the existing evaluation rules),
* compare threshold tuning alone against a binary-cross-entropy objective on
  logits (a logistic model trained with the same OOF-fold structure), with and
  without class weights computed from the training fold,
* keep the selected threshold fixed for the archived holdout.

The archived gradient-boosting (GB8) scores are reused on the same rows so every
new result is comparable to the archived result.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, roc_auc_score,
                            confusion_matrix, balanced_accuracy_score,
                            precision_score, recall_score)

from . import research_common as rc
from .final_comparison import ROOT, FINAL
from .experiment_B import FEATURES_8, prepare_features as _prep8
from .research_common import SUIT, KOSHI, RESEARCH_OUT, write_report

INNER = 4            # reuse the 4 remaining basin-grouped folds for inner OOF


def eligible_basins(labels: np.ndarray, basins: np.ndarray) -> np.ndarray:
    """Basins that contain BOTH classes among their labeled rows (existing rule)."""
    df = pd.DataFrame({"b": basins, "y": labels})
    df = df[df.y.notna()]
    nunique = df.groupby("b").y.nunique()
    return nunique.index[nunique.values > 1].to_numpy()


def equal_basin_balacc(scores: np.ndarray, labels: np.ndarray, basins: np.ndarray,
                       thr: float) -> float:
    df = pd.DataFrame({"b": basins, "y": labels, "s": scores})
    df = df[df.y.notna()]
    df["p"] = (df.s >= thr).astype(int)
    elig = set(eligible_basins(df.y.values, df.b.values))
    per = []
    for b, grp in df[df.b.isin(elig)].groupby("b"):
        per.append(balanced_accuracy_score(grp.y, grp.p))
    return float(np.mean(per)) if per else float("nan")


def classification_metrics(scores: np.ndarray, labels: np.ndarray, basins: np.ndarray,
                           thr: float, target: str) -> dict:
    df = pd.DataFrame({"b": basins, "y": labels, "s": scores})
    df = df[df.y.notna()]
    y, s, p, b = df.y.values, df.s.values, (df.s >= thr).astype(int).values, df.b.values
    tp = int(((y == 1) & (p == 1)).sum()); tn = int(((y == 0) & (p == 0)).sum())
    fp = int(((y == 0) & (p == 1)).sum()); fn = int(((y == 1) & (p == 0)).sum())
    ap = average_precision_score(y, s) if len(np.unique(y)) > 1 else None
    auc = roc_auc_score(y, s) if len(np.unique(y)) > 1 else None
    return {
        "target": target, "threshold": float(thr), "n": int(len(y)),
        "balanced_accuracy": float(balanced_accuracy_score(y, p)),
        "positive_recall": float(recall_score(y, p, zero_division=0)),
        "positive_precision": float(precision_score(y, p, zero_division=0)),
        "pr_auc": None if ap is None else float(ap),
        "roc_auc": None if auc is None else float(auc),
        "confusion_matrix": [[tn, fp], [fn, tp]],
        "equal_basin_balanced_accuracy": equal_basin_balacc(s, y, b, thr),
        "without_koshi_balanced_accuracy": float(
            balanced_accuracy_score(y[b != KOSHI], p[b != KOSHI])) if (b != KOSHI).any() else None,
    }


def sweep_threshold(scores: np.ndarray, labels: np.ndarray, basins: np.ndarray) -> dict:
    """Pick the threshold maximising equal-basin balanced accuracy on OOF dev."""
    df = pd.DataFrame({"b": basins, "y": labels, "s": scores})
    df = df[df.y.notna()]
    qs = np.quantile(df.s, np.linspace(0.05, 0.95, 19))
    best, best_t = -1.0, 0.5
    for t in np.unique(np.concatenate([qs, [0.5]])):
        m = equal_basin_balacc(df.s.values, df.y.values, df.b.values, t)
        if m > best + 1e-9:
            best, best_t = m, float(t)
    return {"threshold": best_t, "equal_basin_balanced_accuracy": best}


def logreg_oof(dev: pd.DataFrame, class_weight=None):
    """Out-of-fold logistic (BCE-on-logits) suitability scores, OOF-fold structure."""
    feat = FEATURES_8
    dev = dev.copy()
    oof = np.full(len(dev), np.nan)
    weights_log = []
    for fold in sorted(dev.cv_fold.unique()):
        val = dev.cv_fold == fold
        tr = dev.cv_fold != fold
        val_pos = np.where(val.to_numpy())[0]
        X, imp, sc = _prep8(dev[tr], feat)
        y = dev[tr][SUIT].to_numpy(dtype=float)
        ok = np.isfinite(y)
        model = LogisticRegression(max_iter=2000, class_weight=class_weight)
        model.fit(X[ok], y[ok].astype(int))
        if class_weight == "balanced":
            wpos = int((y[ok] == 1).sum())
            weights_log.append(len(y[ok]) / (2 * wpos))  # sklearn balanced positive weight
        xv = _prep8(dev[val], feat, fit_imputer=imp, fit_scaler=sc)[0]
        yv = dev[val][SUIT].to_numpy(dtype=float)
        okv = np.isfinite(yv)
        oof[val_pos[okv]] = model.predict_proba(xv[okv])[:, 1]
    return oof, (float(np.mean(weights_log)) if weights_log else None)


def logreg_all(dev: pd.DataFrame, class_weight=None):
    """Fit on the whole development set for holdout scoring."""
    feat = FEATURES_8
    X, imp, sc = _prep8(dev, feat)
    y = dev[SUIT].to_numpy(dtype=float)
    ok = np.isfinite(y)
    model = LogisticRegression(max_iter=2000, class_weight=class_weight)
    model.fit(X[ok], y[ok].astype(int))
    return model, imp, sc


def logreg_all(dev: pd.DataFrame, class_weight=None):
    """Fit on the whole development set for holdout scoring."""
    feat = FEATURES_8
    X, imp, sc = _prep8(dev, feat)
    y = dev[SUIT].to_numpy(dtype=float)
    ok = np.isfinite(y)
    model = LogisticRegression(max_iter=2000, class_weight=class_weight)
    model.fit(X[ok], y[ok].astype(int))
    return model, imp, sc


def main(write_artifacts: bool = True) -> dict:
    dev_oof = pd.read_parquet(FINAL / "dev_predictions.parquet")
    test_oof = pd.read_parquet(FINAL / "test_predictions.parquet")
    dev_data = rc.dev_data()
    test_data = rc.test_data()

    results = {}

    # 1) current archived models at fixed 0.5 (GB8 is the selected archive model)
    for model in ("GB8", "RF8"):
        sub = dev_oof[dev_oof.model == model]
        results[f"{model}@0.5_dev"] = classification_metrics(
            sub[SUIT + "_score"].to_numpy(float), sub[SUIT].to_numpy(float),
            sub.basin_id.to_numpy(), 0.5, SUIT)

    # 2) threshold tuning on OOF dev for GB8 and RF8
    tuned = {}
    for model in ("GB8", "RF8"):
        sub = dev_oof[dev_oof.model == model]
        sweep = sweep_threshold(sub[SUIT + "_score"].to_numpy(float),
                                sub[SUIT].to_numpy(float), sub.basin_id.to_numpy())
        tuned[model] = sweep
        results[f"{model}@tuned_dev"] = classification_metrics(
            sub[SUIT + "_score"].to_numpy(float), sub[SUIT].to_numpy(float),
            sub.basin_id.to_numpy(), sweep["threshold"], SUIT)

    # 3) BCE objective on logits (logistic) with / without class weights, OOF dev
    oof_bce, w_no = logreg_oof(dev_data, class_weight=None)
    oof_bce_w, w_yes = logreg_oof(dev_data, class_weight="balanced")
    sweep_bce = sweep_threshold(oof_bce, dev_data[SUIT].to_numpy(float), dev_data.basin_id.to_numpy())
    sweep_bce_w = sweep_threshold(oof_bce_w, dev_data[SUIT].to_numpy(float), dev_data.basin_id.to_numpy())
    results["logreg_BCE@tuned_dev"] = classification_metrics(
        oof_bce, dev_data[SUIT].to_numpy(float), dev_data.basin_id.to_numpy(), sweep_bce["threshold"], SUIT)
    results["logreg_BCE_classweight@tuned_dev"] = classification_metrics(
        oof_bce_w, dev_data[SUIT].to_numpy(float), dev_data.basin_id.to_numpy(), sweep_bce_w["threshold"], SUIT)

    results["class_weight_from_trainfold"] = {
        "no_weights_effective": w_no, "balanced_effective_pos_weight": w_yes,
        "note": "balanced weight = n/(2*n_pos) applied to the positive class, fit per outer fold"}

    # 4) frozen holdout with the thresholds chosen on dev
    holdout = {}
    for model in ("GB8", "RF8"):
        sub = test_oof[test_oof.model == model]
        holdout[f"{model}@tuned_test"] = classification_metrics(
            sub[SUIT + "_score"].to_numpy(float), sub[SUIT].to_numpy(float),
            sub.basin_id.to_numpy(), tuned[model]["threshold"], SUIT)
        holdout[f"{model}@0.5_test"] = classification_metrics(
            sub[SUIT + "_score"].to_numpy(float), sub[SUIT].to_numpy(float),
            sub.basin_id.to_numpy(), 0.5, SUIT)

    for tag, cw, thr in (("logreg_BCE", None, sweep_bce["threshold"]),
                         ("logreg_BCE_classweight", "balanced", sweep_bce_w["threshold"])):
        model, imp, sc = logreg_all(dev_data, class_weight=cw)
        X, _, _ = _prep8(test_data, FEATURES_8, fit_imputer=imp, fit_scaler=sc)
        y = test_data[SUIT].to_numpy(float)
        ok = np.isfinite(y)
        pred = np.full(len(test_data), np.nan)
        pred[ok] = model.predict_proba(X[ok])[:, 1]
        holdout[f"{tag}@tuned_test"] = classification_metrics(
            pred, y, test_data.basin_id.to_numpy(), thr, SUIT)

    archived_gb_test = classification_metrics(
        test_oof[test_oof.model == "GB8"][SUIT + "_score"].to_numpy(float),
        test_oof[test_oof.model == "GB8"][SUIT].to_numpy(float),
        test_oof[test_oof.model == "GB8"].basin_id.to_numpy(), 0.5, SUIT)
    payload = {
        "experiment": "suitability_threshold",
        "dev_tuning_thresholds": tuned,
        "bce_thresholds": {"logreg_BCE": sweep_bce["threshold"],
                           "logreg_BCE_classweight": sweep_bce_w["threshold"]},
        "dev_results": results,
        "holdout_results": holdout,
        "archived_gb_0p5_test": archived_gb_test,
        "selection_rule": ("Threshold chosen to maximise equal-basin balanced accuracy on "
                           "out-of-fold development scores; eligible basins contain both "
                           "classes; threshold is fixed for the archived holdout."),
    }
    if write_artifacts:
        p = write_report("suitability_threshold.json", payload)
        print("saved", p)
    return payload


if __name__ == "__main__":
    main()
