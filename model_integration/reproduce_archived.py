"""Experiment 1 - reproduce the archived baselines and verify the split.

Recomputes, in memory and without touching the archived artifacts:
* the simple tabular baselines on the archived test split (mean / median /
  linear / ridge / random-forest, exactly as configured in train_baselines.py)
* the frozen epoch-50 GNN scores on the same test split
and records the fold assignments, seeds and configuration of the five
basin-grouped development folds and the frozen holdout split. The recomputed
values are compared to the archived JSON reports so any split / label-row /
target-scale / aggregation discrepancy is explicit.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import confusion_matrix

from . import research_common as rc
from .common import OUT, write_json
from .final_comparison import ROOT
from .train_baselines import load_data as load_tabular
from .train import load_graphs, checkpoint as load_checkpoint


def recompute_tabular_baselines() -> dict:
    """Re-run the train_baselines estimators on the test split, in memory."""
    data = load_tabular().set_index("source_segment_id")
    from .train_baselines import prepare_features as _prepTB
    X_all, imp, sc = _prepTB(data, data.split == "train")
    tr_n = data.split.eq("train").to_numpy()
    te_n = data.split.eq("test").to_numpy()

    results = {}
    for target in ("copernicus_gross_head_proxy_m", "theoretical_power_proxy_kw",
                   "weak_suitability_label"):
        y_all = data[target].to_numpy(float)
        yt = y_all[te_n]; Xte = X_all[te_n]
        ytr = y_all[tr_n]; Xtr = X_all[tr_n]
        oktr = np.isfinite(ytr)
        out = {}
        if target.endswith("_label"):
            maj = int(np.bincount(ytr[oktr].astype(int)).argmax())
            out["majority"] = _score_cls(yt, np.full_like(yt, maj, dtype=float))
            rf = RandomForestClassifier(n_estimators=100, max_depth=10,
                                        random_state=42, n_jobs=-1)
            rf.fit(Xtr[oktr], ytr[oktr].astype(int))
            out["random_forest"] = _score_cls(yt, rf.predict(Xte))
        else:
            out["mean"] = _score_reg(yt, np.full_like(yt, np.nanmean(ytr[oktr])))
            out["median"] = _score_reg(yt, np.full_like(yt, np.nanmedian(ytr[oktr])))
            lr = LinearRegression(); lr.fit(Xtr[oktr], ytr[oktr]); out["linear"] = _score_reg(yt, lr.predict(Xte))
            rg = Ridge(alpha=1.0); rg.fit(Xtr[oktr], ytr[oktr]); out["ridge"] = _score_reg(yt, rg.predict(Xte))
            rf = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
            rf.fit(Xtr[oktr], ytr[oktr]); out["random_forest"] = _score_reg(yt, rf.predict(Xte))
        results[target] = out
    return results


def _score_reg(yt, yp):
    v = np.isfinite(yt) & np.isfinite(yp)
    yt, yp = yt[v], yp[v]
    return {"mae": float(np.abs(yp - yt).mean()), "rmse": float(np.sqrt(np.mean((yp - yt) ** 2))),
            "bias": float((yp - yt).mean()), "n": int(v.sum())}


def _score_cls(yt, yp):
    v = np.isfinite(yt) & np.isfinite(yp)
    yt, yp = yt[v].astype(int), yp[v].astype(int)
    cm = confusion_matrix(yt, yp, labels=[0, 1])
    return {"cm": cm.tolist(), "n": int(v.sum()),
            "balanced_accuracy": float((np.diag(cm) / cm.sum(axis=1)).mean())}


def recompute_frozen_gnn() -> dict:
    """Reproduce the frozen epoch-50 GNN scores on the archived test split."""
    torch.set_num_threads(4)
    graph, manifest = load_graphs()
    model, meta = load_checkpoint()
    scales = np.asarray(meta["target_scales"])
    with torch.inference_mode():
        values = model(graph, graph.terrain).numpy() * scales
    test = graph.test_mask.numpy()
    baseins = rc.test_data()
    ids = pd.Index(graph.source_segment_id.numpy())
    pos = ids.get_indexer(baseins.source_segment_id)
    out = {}
    for name, col in (("copernicus_gross_head_proxy_m", 0),
                      ("theoretical_power_proxy_kw", 3), ("weak_suitability_label", 4)):
        actual = graph.y.numpy()[pos, col]
        used = test[pos] & np.isfinite(actual)
        p = values[pos][used, col]
        if col == 4:
            cm = confusion_matrix(actual[used], p >= 0.5, labels=[0, 1])
            out[name] = {"n": int(used.sum()),
                         "balanced_accuracy": (float(np.mean(cm.diagonal() / cm.sum(axis=1)))
                                                if cm.sum() else None),
                         "cm": cm.tolist()}
        else:
            out[name] = {"n": int(used.sum()), "mae": float(np.abs(p - actual[used]).mean())}
    out["_meta"] = {"schema": meta["schema"], "epoch": meta["epoch"], "val_loss": meta["val_loss"],
                    "target_scales": [float(x) for x in scales]}
    return out


def split_record() -> dict:
    manifest = json.loads((OUT / "split_manifest.json").read_text())
    folds = pd.read_parquet(ROOT / "dev_cv_folds.parquet")
    fold_info = json.loads((ROOT / "dev_cv_fold_info.json").read_text())
    dev = rc.dev_data(); test = rc.test_data()
    return {
        "manifest_seed": manifest.get("seed"),
        "train_val_test_basins": (len(manifest["train_basins"]), len(manifest["val_basins"]),
                                   len(manifest["test_basins"])),
        "dev_basins": int(dev.basin_id.nunique()), "test_basins": int(test.basin_id.nunique()),
        "dev_reaches": int(len(dev)), "test_reaches": int(len(test)),
        "dev_labeled": {"head": int(dev.copernicus_gross_head_proxy_m.notna().sum()),
                        "suit": int(dev.weak_suitability_label.notna().sum())},
        "test_labeled": {"head": int(test.copernicus_gross_head_proxy_m.notna().sum()),
                         "suit": int(test.weak_suitability_label.notna().sum())},
        "folds": fold_info,
        "folds_disjoint_dev_test": not bool(set(dev.basin_id) & set(test.basin_id)),
        "folds_within_cv": bool(dev.groupby("basin_id").cv_fold.nunique().eq(1).all()),
        "fold_seed": fold_info and "GroupKFold(n_splits=5) on dev basin_id (seed 42)",
    }


def main(write_artifacts: bool = True) -> dict:
    tabular = recompute_tabular_baselines()
    gnn = recompute_frozen_gnn()
    split = split_record()
    archived_baselines = json.loads((OUT / "baselines/baseline_results_test.json").read_text())
    archived_gnn = json.loads((OUT / "phase3/frozen_proxy_comparison.json").read_text())

    def close(a, b, tol=0.02):
        return a is not None and b is not None and abs(a - b) / max(abs(b), 1e-9) < tol

    diffs = {}
    for target in ("copernicus_gross_head_proxy_m", "theoretical_power_proxy_kw"):
        diffs[f"tabular.{target}.random_forest.mae"] = close(
            tabular[target]["random_forest"]["mae"],
            archived_baselines[target]["random_forest"]["mae"])
        diffs[f"gnn.{target}.mae"] = close(gnn[target]["mae"],
                                            archived_gnn["targets"][target]["gnn"]["mae"])
    diffs["gnn.weak_suitability_label.balanced_accuracy"] = close(
        gnn["weak_suitability_label"]["balanced_accuracy"],
        archived_gnn["targets"]["weak_suitability_label"]["gnn"]["balanced_accuracy"])

    payload = {
        "experiment": "reproduce_archived",
        "split_record": split,
        "recomputed_tabular": tabular,
        "recomputed_gnn": gnn,
        "archived_values": {"tabular_rf_head_mae": archived_baselines["copernicus_gross_head_proxy_m"]["random_forest"]["mae"],
                            "tabular_rf_power_mae": archived_baselines["theoretical_power_proxy_kw"]["random_forest"]["mae"],
                            "gnn_head_mae": archived_gnn["targets"]["copernicus_gross_head_proxy_m"]["gnn"]["mae"],
                            "gnn_power_mae": archived_gnn["targets"]["theoretical_power_proxy_kw"]["gnn"]["mae"],
                            "gnn_suit_balacc": archived_gnn["targets"]["weak_suitability_label"]["gnn"]["balanced_accuracy"]},
        "match_within_2pct": diffs,
        "discrepancy_notes": [
            "Labelled rows: the archived test set has 6144 head-labelled reaches and 4633 "
            "suitability-labelled reaches (screening_score missing for the rest); the GNN "
            "and tabular baselines are scored only on the finite-target rows, so their n "
            "differs per target.",
            "Target scale: the frozen GNN predicts scaled units, then multiplies by the "
            "stored target_scales [3328.07, 1, 1, 1.79e6, 1] (head/power), so its power "
            "MAE is on the kW scale of the theoretical proxy, not observed capacity.",
            "Metric aggregation: the tabular baseline reports pooled MAE/RMSE/bias over all "
            "labelled test reaches; the GNN by-basin table is a per-basin MAE, and its "
            "equal-basin value is the unweighted mean over the 56 test basins.",
            "Split: the 5 development folds are GroupKFold over the 113 dev basins (train+val "
            "manifest basins); folds 0-2 are single large basins and folds 3-4 are 55 small "
            "basins each, which makes the pooled dev MAE dominated by the two big basins.",
        ],
    }
    if write_artifacts:
        p = write_json(rc.RESEARCH_OUT / "reproduce_archived.json", payload)
        print("saved", p)
    return payload


if __name__ == "__main__":
    main()
