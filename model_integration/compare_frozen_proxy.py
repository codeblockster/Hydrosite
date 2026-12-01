"""Compare the saved v2 checkpoint with archived baseline metrics, without fitting."""
import hashlib
import json

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import confusion_matrix

from .common import CHECKPOINT, OUT, write_json
from .train import checkpoint, load_graphs
from .train_baselines import load_data


TARGETS = {
    "copernicus_gross_head_proxy_m": 0,
    "theoretical_power_proxy_kw": 3,
    "weak_suitability_label": 4,
}


def summarize(y, prediction, classification):
    if classification:
        cm = (confusion_matrix(y, prediction >= 0.5, labels=[0, 1])
              if len(y) else np.zeros((2, 2), dtype=int))
        support = cm.sum(axis=1)
        score = float((cm.diagonal() / support).mean()) if support.all() else None
        return dict(n=len(y), balanced_accuracy=score, cm=cm.tolist())
    return dict(n=len(y), mae=float(np.abs(prediction - y).mean()) if len(y) else None)


def compare():
    torch.set_num_threads(4)
    baseline_path = OUT / "baselines/baseline_results_test.json"
    baselines = json.loads(baseline_path.read_text())
    data, manifest = load_graphs()
    model, meta = checkpoint()
    for split in ("train_basins", "val_basins", "test_basins"):
        if set(meta[split]) != set(manifest[split]):
            raise ValueError(f"Checkpoint and current manifest disagree on {split}")
    if meta["schema"] != "hydrosite-reach-v2":
        raise ValueError("This comparison requires a v2 checkpoint")
    ids = pd.Index(data.source_segment_id.numpy())
    if not ids.is_unique:
        raise ValueError("Duplicate graph reach IDs")
    tabular = load_data().set_index("source_segment_id")
    if not tabular.index.is_unique:
        raise ValueError("Duplicate baseline reach IDs")
    if not ids.difference(tabular.index).empty or not tabular.index.difference(ids).empty:
        raise ValueError("Graph and baseline reach IDs differ")
    tabular = tabular.loc[ids]
    basin = np.asarray(data.basin_id)[data.batch.numpy()]
    np.testing.assert_array_equal(basin, tabular.basin_id)
    edges = data.edge_index.numpy()
    np.testing.assert_array_equal(basin[edges[0]], basin[edges[1]])
    test = data.test_mask.numpy()
    test_rows = tabular.split.eq("test").to_numpy()
    np.testing.assert_array_equal(test_rows, np.isin(basin, manifest["test_basins"]))
    with torch.inference_mode():
        pred = model(data, data.terrain).numpy() * np.asarray(meta["target_scales"])
    targets = {}
    for name, column in TARGETS.items():
        actual = data.y[:, column].numpy()
        used = test & np.isfinite(actual)
        reference = tabular[name].to_numpy(dtype=float)
        np.testing.assert_array_equal(used, test_rows & np.isfinite(reference))
        np.testing.assert_allclose(actual[used], reference[used], rtol=1e-5)
        if not np.isfinite(pred[used, column]).all():
            raise ValueError(f"Nonfinite predictions for {name}")
        if any(result["n"] != used.sum() for result in baselines[name].values()):
            raise ValueError(f"Archived baseline count differs for {name}")
        def score(mask):
            return summarize(actual[mask], pred[mask, column], column == 4)
        targets[name] = dict(gnn=score(used), archived_baselines=baselines[name],
                             gnn_by_basin={b: score(used & (basin == b))
                                           for b in manifest["test_basins"]})
    files = [CHECKPOINT, OUT / "split_manifest.json", baseline_path]
    report = dict(schema=meta["schema"], epoch=meta["epoch"], val_loss=meta["val_loss"],
                  target_scales=meta["target_scales"], test_basins=len(manifest["test_basins"]),
                  test_reaches=int(test_rows.sum()), labeled_test_reaches=int(test.sum()),
                  sha256={p.relative_to(OUT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in files}, targets=targets)
    write_json(OUT / "phase3/frozen_proxy_comparison.json", report)
    return report


if __name__ == "__main__":
    for target, result in compare()["targets"].items():
        print(target, result["gnn"])
