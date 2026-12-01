"""Finalize Track A from keyed out-of-fold predictions and archived test estimators."""
import json

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from .benchmark_oof import ROOT, FINAL, HEAD, POWER, SUIT, KEYS
from .common import OUT, write_json, write_table
from .experiment_B import FEATURES_4, FEATURES_8
from .proxy_labels import compute_theoretical_power_kw

REPORT = OUT.parents[2] / "research/training_handoff/benchmark_final_report.json"


def extend_predictions(predictions, source):
    """D uses the same four-feature head estimate as A and applies the hydraulic formula."""
    base = predictions.loc[predictions.model == "RF4"].copy()
    source = source.set_index("source_segment_id").loc[base.source_segment_id]
    flow = source.modeled_discharge_proxy_m3s.to_numpy()
    derived = base[KEYS].copy()
    derived["model"] = "RF4_head_times_flow"
    derived[POWER + "_pred"] = compute_theoretical_power_kw(flow, base[HEAD + "_pred"].to_numpy())
    direct = base[KEYS].copy()
    direct["model"] = "direct_proxy"
    head = (source.terrain_max_m - source.terrain_min_m).to_numpy()
    direct[HEAD + "_pred"] = head
    direct[POWER + "_pred"] = compute_theoretical_power_kw(flow, head)
    np.testing.assert_allclose(head, direct[HEAD], equal_nan=True)
    np.testing.assert_allclose(direct[POWER + "_pred"], direct[POWER], equal_nan=True)
    if "cv_fold" in base:
        for extra in [derived, direct]:
            extra["cv_fold"] = base.cv_fold
    return pd.concat([predictions, derived, direct], ignore_index=True)


def summarize(group, target):
    labeled = group.loc[group[target].notna()]
    actual = labeled[target].to_numpy()
    predicted = labeled[target + "_pred"].to_numpy()
    if not np.isfinite(predicted).all():
        raise ValueError(f"Missing predictions for labeled {target} rows")
    result = {"n": len(actual)}
    if target != SUIT:
        result["mae"] = np.abs(actual - predicted).mean() if len(actual) else None
        return result
    positive = actual == 1
    tp = int((positive & (predicted == 1)).sum())
    tn = int((~positive & (predicted == 0)).sum())
    fp, fn = int((~positive).sum()) - tn, int(positive.sum()) - tp
    result.update(tp=tp, tn=tn, fp=fp, fn=fn, prevalence=positive.mean() if len(actual) else None,
                  recall=tp/(tp+fn) if tp+fn else None, precision=tp/(tp+fp) if tp+fp else None)
    result["balanced_accuracy"] = (tp/(tp+fn) + tn/(tn+fp))/2 if tp+fn and tn+fp else None
    if tp+fn and tn+fp:
        scores = labeled[SUIT + "_score"]
        result.update(ap=average_precision_score(actual, scores), auc=roc_auc_score(actual, scores))
    return result


def scores(predictions):
    records = []
    for model, rows in predictions.groupby("model"):
        assert rows.source_segment_id.is_unique
        for target in (HEAD, POWER, SUIT):
            if rows[target + "_pred"].isna().all():
                continue
            groups = [("pooled", rows), ("without_Koshi", rows.loc[rows.basin_id != "HS-KOSHI"])]
            groups.extend(rows.groupby("basin_id"))
            if "cv_fold" in rows:
                groups.extend((f"fold_{i}", part) for i, part in rows.groupby("cv_fold"))
            for region, group in groups:
                records.append(dict(model=model, target=target, region=region, **summarize(group, target)))
    return pd.DataFrame(records)


def comparison(table):
    per_basin = table[table.region.str.startswith("HS-")]
    results = {}
    for (target, model), regions in table.groupby(["target", "model"]):
        metric = "balanced_accuracy" if target == SUIT else "mae"
        basin = per_basin[per_basin.target.eq(target)].pivot(index="region", columns="model", values=metric)
        signed_gain = (basin[model] - basin.RF4).dropna() * (1 if target == SUIT else -1)
        pooled = regions.set_index("region")[metric]
        results.setdefault(target, {})[model] = dict(
            pooled=pooled["pooled"], equal_basin=basin[model].mean(),
            without_Koshi=pooled["without_Koshi"], contributing_basins=int(basin[model].count()),
            better_than_RF4=int((signed_gain > 1e-8).sum()), worse_than_RF4=int((signed_gain < -1e-8).sum()),
            tied_with_RF4=int((signed_gain.abs() <= 1e-8).sum()))
    return results


def load_test(test):
    parts = []
    for model, path in [("RF4", "experiment_A/test_predictions.parquet"),
                        ("RF8", "experiment_B/test_predictions_8feature.parquet"),
                        ("GB8", "experiment_C/test_predictions_GB_8feature.parquet")]:
        rows = pd.read_parquet(ROOT / path).set_index("source_segment_id")
        assert rows.index.is_unique and set(rows.index) == set(test.source_segment_id)
        rows = rows.loc[test.source_segment_id].reset_index()
        pd.testing.assert_frame_equal(rows[KEYS], test[KEYS].reset_index(drop=True), check_dtype=False)
        parts.append(rows.assign(model=model))
    return pd.concat(parts, ignore_index=True)


def frozen_gnn(test):
    import torch
    from .train import checkpoint, load_graphs

    torch.set_num_threads(4)
    graph, manifest = load_graphs()
    model, metadata = checkpoint()
    assert set(manifest["test_basins"]) == set(metadata["test_basins"]) == set(test.basin_id)
    with torch.inference_mode():
        values = model(graph, graph.terrain).numpy() * np.asarray(metadata["target_scales"])
    index = pd.Index(graph.source_segment_id.numpy())
    positions = index.get_indexer(test.source_segment_id)
    assert index.is_unique and (positions >= 0).all()
    rows = test[KEYS].copy()
    for target, col in [(HEAD, 0), (POWER, 3), (SUIT, 4)]:
        np.testing.assert_allclose(graph.y.numpy()[positions, col], rows[target], rtol=1e-5, equal_nan=True)
        output = values[positions, col]
        if target == SUIT:
            rows[SUIT + "_score"] = output
            output = (output >= 0.5).astype(int)
        rows[target + "_pred"] = output
    return rows.assign(model="frozen_GNN")


def main():
    dev = pd.read_parquet(ROOT / "dev_data.parquet")
    oof = extend_predictions(pd.read_parquet(FINAL / "dev_predictions.parquet"), dev)
    cv = scores(oof)
    development = comparison(cv)
    # Resolve all choices from development data before reading the final test predictions.
    selections = {}
    for target in (HEAD, POWER, SUIT):
        options = ["RF4", "RF8", "GB8"]
        ranking = {m: development[target][m]["equal_basin"] for m in options}
        selections[target] = (max if target == SUIT else min)(ranking, key=ranking.get)
    choices = dict(selection_metric="Equal-weight basin performance on out-of-fold predictions",
                   candidates=selections, features_4=FEATURES_4, features_8=FEATURES_8,
                   preprocessing="Training-fold median imputation and standardization",
                   classification="Archived estimator class prediction; no threshold tuning",
                   no_terrain_power=min(["RF4", "RF4_head_times_flow"],
                                        key=lambda m: development[POWER][m]["equal_basin"]))
    write_json(FINAL / "selection.json", choices)
    test = pd.read_parquet(ROOT / "test_data.parquet")
    evaluated = extend_predictions(load_test(test), test)
    evaluated = pd.concat([evaluated, frozen_gnn(test)], ignore_index=True)
    holdout = scores(evaluated)
    write_table(FINAL / "test_predictions.parquet", evaluated)
    write_table(FINAL / "development_all_predictions.parquet", oof)
    metrics = pd.concat([cv.assign(partition="development_oof"), holdout.assign(partition="test")])
    metrics["gain_vs_RF4"] = np.nan
    for target, part in metrics.groupby("target"):
        key = "balanced_accuracy" if target == SUIT else "mae"
        base = part[part.model == "RF4"].set_index(["partition", "region"])[key]
        diff = part[key].to_numpy() - base.reindex(pd.MultiIndex.from_frame(part[["partition","region"]])).to_numpy()
        metrics.loc[metrics.target == target, "gain_vs_RF4"] = diff * (1 if target == SUIT else -1)
    write_table(FINAL / "regional_metrics.parquet", metrics)
    write_json(REPORT, dict(selection=choices, development=development, test=comparison(holdout),
        evaluation_scope="Previously inspected 56-basin test set; exploratory proxy agreement only.",
        decision="Calculate head and power directly where their defining inputs exist. Use selected tabular classifiers only for exploratory rule reproduction. Four-feature results quantify simulated missing terrain.",
        missing_targets=["net_head_m", "installed_capacity_kw"],
        predictions="data/nepal/processed/benchmark/final"))


if __name__ == "__main__":
    main()
