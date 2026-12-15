import os
from unittest.mock import Mock

import pandas as pd
import pytest

from backend.app.services import data_loader, spatial
from model_integration import train
from nepal_data.model_adapter import SCHEMA, SCHEMA_V1, export_physical_predictions


@pytest.mark.parametrize(
    "schema, outputs",
    [(SCHEMA_V1, [20, 400, 0.8]), (SCHEMA, [20, 15, 300, 400, 0.8])],
)
def test_prediction_routes(client, tmp_path, monkeypatch, schema, outputs):
    url = "/api/v1/inspect?lat=28.5&lon=84.0"
    segment = spatial.nearest(28.5, 84.0)[0].source_segment_id
    model = tmp_path / "best.pt"
    model.touch()
    monkeypatch.setattr(data_loader, "CHECKPOINT", model)
    monkeypatch.setattr(data_loader, "OUT", tmp_path)
    monkeypatch.setattr(spatial, "OUT", tmp_path)
    metadata = dict(schema=schema, independently_validated=True, target_scales=[1] * len(outputs))
    checkpoint = Mock(return_value=(None, metadata))
    monkeypatch.setattr(train, "checkpoint", checkpoint)
    scores = export_physical_predictions(
        pd.DataFrame({"source_segment_id": [segment]}), [outputs], metadata
    )
    path = tmp_path / "predictions.parquet"
    scores.assign(is_ml_prediction=True, source="internal").to_parquet(path, index=False)
    row = client.get(url).json()
    assert row["is_ml_prediction"] is True
    candidates = client.get("/api/v1/candidates?min_score=0.8").json()
    assert len(candidates) == 1
    assert client.get("/api/v1/candidates?min_score=0.9").json() == []
    for record in (row, candidates[0]):
        assert "source" not in record
        for field, value in scores.iloc[0].items():
            assert record[field] == value
    checkpoint.assert_called_once_with(model)

    # An updated export can lack the selected reach.
    scores.assign(source_segment_id=-1, is_ml_prediction=True).to_parquet(path, index=False)
    pd.DataFrame([dict(source_segment_id=-1, basin_id="other", protected=True)]).to_parquet(
        tmp_path / "constraint_flags.parquet", index=False
    )
    result = client.get(url).json()
    assert result["is_ml_prediction"] is False
    assert result["constraint_flags"] is None
    assert "feasibility" not in result and "suitability" not in result


def test_prediction_artifact_changes(tmp_path, monkeypatch):
    model = tmp_path / "best.pt"
    path = tmp_path / "predictions.parquet"
    monkeypatch.setattr(data_loader, "CHECKPOINT", model)
    monkeypatch.setattr(data_loader, "OUT", tmp_path)
    metadata = dict(schema=SCHEMA_V1, independently_validated=False)
    checkpoint = Mock(return_value=(None, metadata))
    monkeypatch.setattr(train, "checkpoint", checkpoint)
    assert data_loader.predictions() is None
    model.touch()
    assert data_loader.predictions() is None
    scores = pd.DataFrame([dict(source_segment_id=1, head_m=2, power_kw=3, feasibility=.5)])
    scores.assign(is_ml_prediction=True).to_parquet(path, index=False)
    assert data_loader.predictions() is None
    metadata["independently_validated"] = True
    os.utime(model, (1, 1))
    assert data_loader.predictions() is not None
    scores.assign(is_ml_prediction=False).to_parquet(path, index=False)
    os.utime(path, (2, 2))
    assert data_loader.predictions() is None
    scores.assign(is_ml_prediction=True).to_parquet(path, index=False)
    os.utime(path, (3, 3))
    assert data_loader.predictions() is not None
    os.utime(model, (4, 4))
    assert data_loader.predictions() is None
