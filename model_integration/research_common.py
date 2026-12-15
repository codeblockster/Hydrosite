"""Shared helpers for the controlled DEM / RiverGraph research runs.

These helpers intentionally reuse the existing training, evaluation and split
code (experiment_B feature pipeline, evaluation metrics, proxy definitions and
the frozen-GNN loader) and only add what the experiments need:
- a per-reach / GATv2 residual model built on the existing downstream edges
- a small GATv2 residual module
- pooled / equal-basin / per-basin / without-Koshi metrics in metres and kW
- a dedicated, non-overwriting research output directory

Nothing here rewrites archived checkpoints or reports.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch_geometric.data import Data, Batch
from torch_geometric.nn import GATv2Conv

from .common import OUT, GRAPHS, CHECKPOINT, write_json, write_table
from .experiment_B import FEATURES_8, prepare_features as _prep8
from .final_comparison import ROOT, FINAL
from .proxy_labels import compute_theoretical_power_kw
from .train import load_graphs, checkpoint as load_checkpoint

HEAD = "copernicus_gross_head_proxy_m"
POWER = "theoretical_power_proxy_kw"
SUIT = "weak_suitability_label"
GRAVITY = 9.81

# Research outputs live in a new directory so archived runs stay untouched.
RESEARCH_OUT = Path(__file__).resolve().parents[1] / "research" / "experiments"
RESEARCH_OUT.mkdir(parents=True, exist_ok=True)

SEEDS = [42, 7, 2026]          # fixed seeds, repeated for the main comparison
KOSHI = "HS-KOSHI"
DEV_FOLDS = list(range(5))     # the existing five basin-grouped development folds


def dev_data() -> pd.DataFrame:
    return pd.read_parquet(ROOT / "dev_data.parquet")


def test_data() -> pd.DataFrame:
    return pd.read_parquet(ROOT / "test_data.parquet")


def prep(data: pd.DataFrame, fit_imputer=None, fit_scaler=None):
    """Reuse the existing 8-feature (4 terrain) impute+scale pipeline."""
    return _prep8(data, FEATURES_8, fit_imputer=fit_imputer, fit_scaler=fit_scaler)


def rf8_features(data: pd.DataFrame):
    return prep(data)[0]


@dataclass
class VariantMetrics:
    model: str
    target: str
    pooled_mae: float
    equal_basin_mae: float
    without_koshi_mae: float
    per_basin: dict
    n: int


def regression_metrics(predicted: np.ndarray, actual: np.ndarray, basins: np.ndarray,
                       model: str, target: str) -> dict:
    """Pooled / equal-basin / without-Koshi / per-basin MAE + RMSE + bias."""
    valid = np.isfinite(actual) & np.isfinite(predicted)
    pred, true, bs = predicted[valid], actual[valid], basins[valid]
    if not len(pred):
        return {"model": model, "target": target, "n": 0, "pooled_mae": None}
    out = {
        "model": model, "target": target, "n": int(len(pred)),
        "pooled_mae": float(np.abs(pred - true).mean()),
        "pooled_rmse": float(np.sqrt(np.mean((pred - true) ** 2))),
        "pooled_bias": float((pred - true).mean()),
    }
    basin_mae, basin_rmse = {}, {}
    for b in np.unique(bs):
        m = bs == b
        basin_mae[str(b)] = float(np.abs(pred[m] - true[m]).mean())
        basin_rmse[str(b)] = float(np.sqrt(np.mean((pred[m] - true[m]) ** 2)))
    out["per_basin_mae"] = basin_mae
    out["per_basin_rmse"] = basin_rmse
    out["equal_basin_mae"] = float(np.mean(list(basin_mae.values())))
    out["without_koshi_mae"] = float(
        np.abs(pred[bs != KOSHI] - true[bs != KOSHI]).mean()) if (bs != KOSHI).any() else None
    return out


def direct_proxy(data: pd.DataFrame) -> dict:
    """Reference formulas. Head is literally the target's defining quantity."""
    head_direct = (data["terrain_max_m"] - data["terrain_min_m"]).to_numpy(dtype=float)
    q = data["modeled_discharge_proxy_m3s"].to_numpy(dtype=float)
    power_direct = compute_theoretical_power_kw(q, head_direct)
    return {"head": head_direct, "power": power_direct}


def rf8_baseline(train: pd.DataFrame, target: str, seed: int):
    """Fit the existing terrain-feature RF8 on one target. Returns (predict_fn, fit)."""
    from sklearn.ensemble import RandomForestRegressor

    X, imp, sc = _prep8(train, FEATURES_8)
    y = train[target].to_numpy(dtype=float)
    ok = np.isfinite(y)
    model = RandomForestRegressor(n_estimators=500, max_depth=15,
                                 random_state=seed, n_jobs=-1)
    model.fit(X[ok], y[ok])
    return lambda data: model.predict(_prep8(data, FEATURES_8,
                                             fit_imputer=imp, fit_scaler=sc)[0]), {
        "model": model, "imputer": imp, "scaler": sc}


class GATv2Residual(torch.nn.Module):
    """Small GATv2 residual model over the existing downstream (within-basin) edges.

    Predicts the residual (actual - baseline) for one target, reusing the node
    feature vector (8-d), terrain (8-d) and edge attributes from the .npz graphs.
    """

    def __init__(self, hidden: int = 32, heads: int = 4):
        super().__init__()
        h = hidden // 2
        self.gat1 = GATv2Conv(8 + h, h, heads=heads, edge_dim=3)
        self.gat2 = GATv2Conv(h * heads, h, heads=1, edge_dim=3)
        self.terrain = torch.nn.Sequential(
            torch.nn.Linear(8, h), torch.nn.ReLU(), torch.nn.Linear(h, h))
        self.fuse = torch.nn.Sequential(
            torch.nn.Linear(h, h), torch.nn.ReLU(), torch.nn.Linear(h, 1))

    def forward(self, batch: Data) -> torch.Tensor:
        x = batch.x
        terrain = getattr(batch, "terrain", None)
        if terrain is not None:
            t = self.terrain(terrain)
        else:
            t = torch.zeros_like(batch.x[:, :8])
        node = torch.cat([x, t], dim=-1)
        node = torch.relu(self.gat1(node, batch.edge_index, edge_attr=batch.edge_attr))
        node = torch.relu(self.gat2(node, batch.edge_index, edge_attr=batch.edge_attr))
        return self.fuse(node).squeeze(-1)


def _npz_batch(rows: pd.DataFrame) -> Batch:
    """Concatenate the .npz basin graphs for the basins present in *rows*.

    The per-basin reach count in the .npz equals the reach count in the
    dev/test benchmark data (verified), so every reach in *rows* is present
    exactly once across the returned batch. Basin graphs are loaded once and
    cached because the batch is assembled many times per run.
    """
    wanted = set(rows.basin_id)
    graphs = []
    for path in sorted(GRAPHS.glob("*.npz")):
        if path.stem not in wanted:
            continue
        d = _graph_cache(path.stem)
        graphs.append(d)
    return Batch.from_data_list(graphs)


_GRAPH_CACHE: dict = {}


def _graph_cache(basin: str) -> Data:
    if basin not in _GRAPH_CACHE:
        with np.load(GRAPHS / f"{basin}.npz", allow_pickle=False) as f:
            d = Data(**{k: torch.from_numpy(f[k]) for k in f.files
                        if f[k].dtype.kind not in ("U", "S", "O")})
        d.basin_id = basin
        _GRAPH_CACHE[basin] = d
    return _GRAPH_CACHE[basin]


def _align_to_rows(rows: pd.DataFrame, batch: Batch) -> tuple:
    """Map a batch-aligned vector back to the *rows* order via source_segment_id.

    Returns (lookup, valid) where ``lookup[i]`` is the rows position of the
    batch node ``i`` (-1 if absent) and ``valid`` marks matched batch nodes.
    """
    ids = batch.source_segment_id.numpy()
    lookup = {int(v): i for i, v in enumerate(rows.source_segment_id)}
    pos = np.fromiter((lookup.get(int(v), -1) for v in ids), dtype=int, count=len(ids))
    valid = pos >= 0
    return pos, valid


def train_gatv2_residual(train_rows: pd.DataFrame, residual: np.ndarray,
                        seed: int, epochs: int = 80, lr: float = 1e-3) -> GATv2Residual:
    """Fit a GATv2 residual on outer-train reaches (within-basin downstream edges).

    ``residual`` is aligned to ``train_rows``. The batch is aligned back to the
    rows; training uses only the rows with a finite residual.
    """
    torch.manual_seed(seed)
    model = GATv2Residual().cuda()
    optim = torch.optim.Adam(model.parameters(), lr=lr)
    batch = _npz_batch(train_rows)
    pos, valid = _align_to_rows(train_rows, batch)
    if not valid.all():
        raise ValueError("Batch reaches do not match train rows 1:1")
    target = torch.from_numpy(residual[valid]).cuda()
    batch = batch.cuda()
    loss_fn = torch.nn.L1Loss()
    for _ in range(epochs):
        optim.zero_grad()
        pred = model(batch)
        loss = loss_fn(pred, target)
        loss.backward()
        optim.step()
    return model


def predict_gatv2_residual(model: GATv2Residual, rows: pd.DataFrame) -> np.ndarray:
    """GATv2 residual prediction aligned to *rows* by source_segment_id."""
    model.eval()
    batch = _npz_batch(rows)
    pos, valid = _align_to_rows(rows, batch)
    batch = batch.cuda()
    with torch.inference_mode():
        out = model(batch).cpu().numpy()
    vals = np.full(len(rows), np.nan)
    vals[pos[valid]] = out[valid]
    return vals


def write_report(name: str, payload: dict) -> Path:
    path = RESEARCH_OUT / name
    write_json(path, payload)
    return path
