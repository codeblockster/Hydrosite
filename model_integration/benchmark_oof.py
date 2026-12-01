"""Recreate the missing development-fold predictions, using the original configurations."""
import pandas as pd
from . import experiment_B as forest
from .experiment_C import train_gb
from .common import write_table

ROOT = forest.OUTPUT_DIR
FINAL = ROOT / "final"
HEAD, POWER, SUIT = forest.TARGETS
KEYS = ["source_segment_id", "basin_id", "split", HEAD, POWER, SUIT]


def frame(data, predictions, model):
    out = data[KEYS].copy()
    for target in forest.TARGETS:
        if target in predictions:
            out[target + "_pred"] = predictions[target]
    if SUIT + "_score" in predictions:
        out[SUIT + "_score"] = predictions[SUIT + "_score"]
    out["model"] = model
    return out


def main():
    dev = pd.read_parquet(ROOT / "dev_data.parquet")
    test = pd.read_parquet(ROOT / "test_data.parquet", columns=KEYS[:2])
    assert dev.source_segment_id.is_unique and test.source_segment_id.is_unique
    assert not set(dev.basin_id).intersection(test.basin_id)
    assert not set(dev.source_segment_id).intersection(test.source_segment_id)
    assert dev.groupby("basin_id").cv_fold.nunique().eq(1).all()
    assert set(dev.cv_fold) == set(range(5))
    parts = []
    for fold in range(5):
        rows = dev.loc[dev.cv_fold == fold]
        for name in ["RF4", "RF8", "GB8"]:
            print(f"Scoring development fold {fold}, {name}", flush=True)
            if name == "GB8":
                _, predictions, _, _ = train_gb(fold, dev)
            else:
                features = forest.FEATURES_4 if name == "RF4" else forest.FEATURES_8
                _, predictions, _, _ = forest.train_fold(fold, dev, features)
            parts.append(frame(rows, predictions, name).assign(cv_fold=fold))
    write_table(FINAL / "dev_predictions.parquet", pd.concat(parts, ignore_index=True))


if __name__ == "__main__":
    main()
