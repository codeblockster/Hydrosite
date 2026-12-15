"""Experiment 2 - do downstream connections improve head & power estimates?

Compares, on the same reaches and features:
  * baseline      : the existing terrain-feature RF8 alone
  * +per_reach    : baseline + a per-reach residual model (no message passing)
  * +gatv2        : baseline + a GATv2 residual model using the existing
                    within-basin downstream (NEXT_DOWN) edges

Residual targets come from inner out-of-fold baseline predictions inside each
outer development fold, so the residual models never see the labels they are
later scored against. The baseline is refit on the whole outer-train fold for
validation inference, and the predicted residual is added to it.

Checkpoint selection uses the development equal-basin MAE; the winning variant
is frozen and scored on the archived 56-basin test split. The main comparison
is repeated across SEEDS fixed seeds.
"""
from __future__ import annotations

import json

import numpy as np
from sklearn.ensemble import RandomForestRegressor

from . import research_common as rc
from .research_common import (HEAD, POWER, DEV_FOLDS, SEEDS, KOSHI,
                             regression_metrics, rf8_baseline, direct_proxy,
                             train_gatv2_residual, predict_gatv2_residual,
                             RESEARCH_OUT, write_report)

VARIANTS = ["baseline", "+per_reach", "+gatv2"]
INNER_FOLDS = 4            # reuse the existing basin-grouped cv_folds for inner OOF
N_EST = 300
MAX_DEPTH = 12
GNN_EPOCHS = 100


def inner_oof_baseline(outer_train, target: str, seed: int):
    """Out-of-fold RF8 predictions for the outer-train rows, using the 4
    non-outer cv_folds as basin-grouped inner folds."""
    rows = outer_train.copy()
    oof = np.full(len(rows), np.nan)
    present = sorted(rows.cv_fold.unique())
    for fold in present:
        val = rows.cv_fold == fold
        tr = rows.cv_fold != fold
        predict, _ = rf8_baseline(rows[tr], target, seed)
        oof[val] = predict(rows[val])
    finite = np.isfinite(rows[target].to_numpy(dtype=float)) & np.isfinite(oof)
    residual = rows[target].to_numpy(dtype=float) - oof
    residual[~finite] = np.nan
    return oof, residual


def fit_per_reach_residual(outer_train, residual: np.ndarray,
                          seed: int, target: str):
    """Plain per-reach residual regressor (RF) with no message passing."""
    X, imp, sc = rc.prep(outer_train)
    y = residual.to_numpy() if hasattr(residual, "to_numpy") else residual
    ok = np.isfinite(y)
    model = RandomForestRegressor(n_estimators=N_EST, max_depth=MAX_DEPTH,
                                 random_state=seed, n_jobs=-1)
    model.fit(X[ok], y[ok])
    return lambda data: model.predict(rc.prep(data, fit_imputer=imp, fit_scaler=sc)[0])


def run_seed(seed: int, dev):
    """One seed: 5 outer folds with inner OOF residuals; accumulate dev OOF
    predictions and compute the equal-basin MAE over *all* development basins."""
    oof = {v: {t: {} for t in (HEAD, POWER)} for v in VARIANTS}
    for f in DEV_FOLDS:
        outer_train = dev[dev.cv_fold != f]
        outer_val = dev[dev.cv_fold == f]
        oof_h, res_h = inner_oof_baseline(outer_train, HEAD, seed)
        oof_p, res_p = inner_oof_baseline(outer_train, POWER, seed)
        pr_h = fit_per_reach_residual(outer_train, res_h, seed, HEAD)
        pr_p = fit_per_reach_residual(outer_train, res_p, seed, POWER)
        g_h = train_gatv2_residual(outer_train, res_h, seed, GNN_EPOCHS)
        g_p = train_gatv2_residual(outer_train, res_p, seed, GNN_EPOCHS)

        base_h, _ = rf8_baseline(outer_train, HEAD, seed)
        base_p, _ = rf8_baseline(outer_train, POWER, seed)
        bh, bp = base_h(outer_val), base_p(outer_val)
        gnh = predict_gatv2_residual(g_h, outer_val)
        gnp = predict_gatv2_residual(g_p, outer_val)
        sets = {
            "baseline": {HEAD: bh, POWER: bp},
            "+per_reach": {HEAD: bh + pr_h(outer_val), POWER: bp + pr_p(outer_val)},
            "+gatv2": {HEAD: bh + gnh, POWER: bp + gnp},
        }
        sids = outer_val.source_segment_id.to_numpy()
        for v in VARIANTS:
            for t in (HEAD, POWER):
                for sid, val in zip(sids, sets[v][t]):
                    oof[v][t][int(sid)] = float(val)
        print(f"  seed {seed} fold {f} done", flush=True)

    dev_rows = dev.set_index("source_segment_id")
    bs = dev_rows.basin_id.to_numpy()
    actual = {t: dev_rows[t].to_numpy(dtype=float) for t in (HEAD, POWER)}
    dev_metrics = {}
    for v in VARIANTS:
        dev_metrics[v] = {}
        for t in (HEAD, POWER):
            pred = np.array([oof[v][t].get(int(s), np.nan) for s in dev_rows.index])
            dev_metrics[v][t] = regression_metrics(pred, actual[t], bs, v, t)
    select = {v: {t: dev_metrics[v][t]["equal_basin_mae"] for t in (HEAD, POWER)}
             for v in VARIANTS}
    print(f"  seed {seed} dev eqb-head: " +
          " ".join(f"{v}={select[v][HEAD]:.2f}" for v in VARIANTS), flush=True)
    return select, dev_metrics


def edge_audit() -> dict:
    """Document that downstream edges never cross a fold / split boundary."""
    import pandas as pd
    from .common import OUT
    re = pd.read_parquet(OUT / "reaches.parquet",
                         columns=["source_segment_id", "basin_id", "NEXT_DOWN"])
    b = re.set_index("source_segment_id").basin_id
    nxt = re.dropna(subset=["NEXT_DOWN"])
    tb = nxt["NEXT_DOWN"].map(b)
    in_set = tb.notna()
    cross = int((nxt.loc[in_set, "basin_id"] != tb[in_set]).sum())
    # folds / split are whole-basin groups, so a within-basin edge cannot cross
    dev = rc.dev_data()
    fold_of_basin = dev.groupby("basin_id").cv_fold.first().to_dict()
    split_cross = 0
    for _, row in nxt.loc[in_set].iterrows():
        src_b, tgt_b = row.basin_id, row["NEXT_DOWN"]
        # tgt_basin via reaches
        tgt_basin = b.get(row["NEXT_DOWN"])
        if tgt_basin is None:
            continue
        if tgt_basin in fold_of_basin and src_b in fold_of_basin:
            if fold_of_basin[tgt_basin] != fold_of_basin[src_b]:
                split_cross += 1
    return {
        "total_next_down": int(len(nxt)),
        "next_down_within_reaches": int(in_set.sum()),
        "cross_basin_edges": cross,
        "cross_fold_dev_edges": split_cross,
        "handling": ("Downstream NEXT_DOWN edges connect reaches within one basin; "
                     "the .npz graphs keep only those edges, and each dev fold / "
                     "the archived test split is a disjoint whole-basin group, so no "
                     "edge crosses a fold or split boundary. Cross-reach NEXT_DOWN "
                     "targets absent from the reaches set are dropped, matching the "
                     "frozen GNN edge set."),
    }


def frozen_holdout(dev, test: "pd.DataFrame", seed: int,
                  winner: dict) -> dict:
    """Refit the winning variant on the whole dev set; score the archived test."""
    oof_h, res_h = inner_oof_baseline(dev, HEAD, seed)
    oof_p, res_p = inner_oof_baseline(dev, POWER, seed)
    out = {}
    bs = test.basin_id.to_numpy()
    actual = {HEAD: test[HEAD].to_numpy(dtype=float), POWER: test[POWER].to_numpy(dtype=float)}
    base_h, _ = rf8_baseline(dev, HEAD, seed)
    base_p, _ = rf8_baseline(dev, POWER, seed)
    bh, bp = base_h(test), base_p(test)
    if winner == "baseline":
        pred = {HEAD: bh, POWER: bp}
    else:
        pr_h = fit_per_reach_residual(dev, res_h, seed, HEAD)
        pr_p = fit_per_reach_residual(dev, res_p, seed, POWER)
        g_h = train_gatv2_residual(dev, res_h, seed, GNN_EPOCHS)
        g_p = train_gatv2_residual(dev, res_p, seed, GNN_EPOCHS)
        if winner == "+per_reach":
            pred = {HEAD: bh + pr_h(test), POWER: bp + pr_p(test)}
        else:
            pred = {HEAD: bh + predict_gatv2_residual(g_h, test),
                    POWER: bp + predict_gatv2_residual(g_p, test)}
    for t in (HEAD, POWER):
        out[t] = regression_metrics(pred[t], actual[t], bs, winner, t)
    return out


def main(write_artifacts: bool = True) -> dict:
    import pandas as pd
    dev = rc.dev_data()
    test = rc.test_data()
    audit = edge_audit()
    print("Edge audit:", json.dumps({k: audit[k] for k in
                                     ('total_next_down','cross_basin_edges','cross_fold_dev_edges')}), flush=True)

    per_seed_select = {}
    per_seed_dev = {}
    for seed in SEEDS:
        print(f"=== seed {seed} ===", flush=True)
        select, dev_metrics = run_seed(seed, dev)
        per_seed_select[seed] = select
        per_seed_dev[seed] = dev_metrics

    # pick the winner on dev per seed by head equal-basin MAE
    winners = {seed: min(VARIANTS, key=lambda v: sel[v][HEAD])
               for seed, sel in per_seed_select.items()}
    frozen = max(set(winners.values()), key=list(winners.values()).count)
    print("Per-seed winners:", winners, "frozen:", frozen, flush=True)

    cross_seed_dev = {v: {t: float(np.mean([per_seed_select[s][v][t] for s in SEEDS]))
                          for t in (HEAD, POWER)} for v in VARIANTS}
    representative_dev = per_seed_dev[SEEDS[0]]

    holdout = {}
    for seed in SEEDS:
        print(f"--- frozen holdout seed {seed} ({frozen}) ---", flush=True)
        holdout[seed] = frozen_holdout(dev, test, seed, frozen)

    ref = direct_proxy(test)
    ref_metrics = {
        "head_direct_mae": float(np.abs(ref["head"] - test[HEAD].to_numpy(float)).mean()),
        "power_direct_mae": float(np.abs(ref["power"] - test[POWER].to_numpy(float)).mean()),
    }

    payload = {
        "experiment": "downstream_residual",
        "seeds": SEEDS, "inner_folds": INNER_FOLDS, "gnn_epochs": GNN_EPOCHS,
        "variants": VARIANTS,
        "dev_selection_metric": "equal-basin MAE over all dev basins (out-of-fold)",
        "per_seed_dev_selection": {str(k): v for k, v in per_seed_select.items()},
        "cross_seed_dev_equal_basin_mae": cross_seed_dev,
        "dev_metrics_seed0": representative_dev,
        "winners": {str(k): v for k, v in winners.items()}, "frozen_variant": frozen,
        "holdout": {str(k): v for k, v in holdout.items()},
        "direct_proxy_reference": ref_metrics,
        "edge_audit": audit,
        "interpretation": ("The 4 terrain features include terrain_max_m and terrain_min_m, "
                           "so the input features already contain the two quantities that "
                           "define the gross-head target (max-min). The direct-proxy MAE is "
                           "therefore ~0 by construction and only quantifies recovering a "
                           "noisy formula, not independent accuracy against surveyed head."),
    }
    if write_artifacts:
        p = write_report("downstream_residual.json", payload)
        print("saved", p)
    return payload


if __name__ == "__main__":
    main()
