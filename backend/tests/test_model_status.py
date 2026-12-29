def test_model_status(client):
    s=client.get("/api/v1/model/status").json()
    assert s["trained"] is True  # Exploratory proxy model is trained
    assert s["independently_validated"] is False  # But not independently validated
    assert s["labels"] > 0  # Proxy labels exist
    assert client.get("/api/v1/health").is_success


def test_status_refreshes_when_inputs_change(tmp_path, monkeypatch):
    import numpy as np
    import pandas as pd

    from backend.app.services import data_loader

    monkeypatch.setattr(data_loader, "OUT", tmp_path)
    monkeypatch.setattr(data_loader, "ROOT", tmp_path)
    monkeypatch.setattr(data_loader, "CHECKPOINT", tmp_path / "best.pt")
    graphs = tmp_path / "graphs"
    graphs.mkdir()
    (graphs / "schema.json").write_text("{}")
    quality = tmp_path / "research/multibasin/QUALITY_REPORT.json"
    quality.parent.mkdir(parents=True)
    quality.write_text('{"tier_counts": {}}')
    assert data_loader.status()["labels"] == 0
    np.savez(graphs / "test.npz", label_mask=[True, False])
    assert data_loader.status()["labels"] == 1
    observed = tmp_path / "observed_daily_discharge.parquet"
    pd.DataFrame({"qc_flag": ["accepted", "rejected"]}).to_parquet(observed)
    assert data_loader.status()["observed_discharge_records"] == 1
    observed.unlink()
    assert data_loader.status()["observed_discharge_records"] == 0
    (tmp_path / "gauge_audit").mkdir()
    pd.DataFrame({"days": [10, 12]}).to_csv(tmp_path / "gauge_audit/stations.csv", index=False)
    assert data_loader.status()["observed_discharge_records"] == 22
