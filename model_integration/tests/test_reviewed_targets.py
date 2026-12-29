import numpy as np
import pandas as pd
import pytest
from model_integration import label_pipeline as labels


def test_references_and_preliminary_records(tmp_path, monkeypatch):
    monkeypatch.setattr(labels, "WORK", tmp_path)
    monkeypatch.setattr(labels, "GRAPHS", tmp_path)
    rows = []
    for i, role in enumerate(["positive", "negative", "reference", "positive"]):
        rows.append(dict(plant_id=str(i), project_name=str(i), source_document="fixture",
            verified_by="fixture", verification_date="2026-12-01", operating_status="unknown",
            review_status="preliminary" if i == 3 else "reviewed", label_role=role,
            suitability_label=None, snap_reach_id=i, snap_distance_m=10, basin_id="a",
            intake_lat=28, intake_lon=84, tailrace_lat=27, tailrace_lon=84,
            installed_capacity_mw=5., gross_head_m=50., net_head_m=45., theoretical_power_mw=None))
    file = tmp_path / "plants.parquet"
    pd.DataFrame(rows).to_parquet(file)
    monkeypatch.setattr(labels, "reaches", lambda _: pd.DataFrame(
        {"source_segment_id": range(4), "basin_id": "a"}))
    np.savez(tmp_path / "a.npz", source_segment_id=np.arange(4))
    with pytest.raises(ValueError, match="reviewed negative"):
        labels.create_supervised_labels(file, 1, 2)
    labels.create_supervised_labels(file, 1, 1)
    with np.load(tmp_path / "labeled/a.npz", allow_pickle=False) as graph:
        assert graph["target_names"][-1] == "suitability"
        np.testing.assert_equal(graph["y"][:, 4], [1, 0, np.nan, np.nan])
        assert graph["y"][2, 2] == 5000
        assert np.isnan(graph["y"][3]).all()
