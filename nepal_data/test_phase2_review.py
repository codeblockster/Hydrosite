"""Regression checks for the December Phase 2 source bundle."""
import pandas as pd
from nepal_data import phase2_review as review


def test_review_only(tmp_path, monkeypatch):
    real = review.OUT
    for name in ("plant_reference_candidates", "doed_operating_references"):
        pd.read_parquet(real/f"{name}.parquet").drop(columns="geometry", errors="ignore").assign(
            geometry=None).to_parquet(tmp_path/f"{name}.parquet")
    monkeypatch.setattr(review, "OUT", tmp_path)
    review.build()
    folder = tmp_path/"phase2"
    sites = pd.read_csv(folder/"site_review.csv")
    refs = pd.read_csv(folder/"reference_review.csv")
    evidence = pd.read_csv(folder/"engineering_review.csv")
    assert sites.Barrier_ID.nunique() == 174
    assert set(sites.reference_id.dropna()) <= set(refs.plant_id)
    assert sites.tailrace_lat.isna().all() and sites.tailrace_lon.isna().all()
    assert len(refs) == 211 and evidence.project.nunique() == 10
    for table in (sites, refs, evidence):
        assert not table.training_eligible.any()
    assert evidence.loc[evidence.project=="Hewa Khola A","candidate_reference"].isna().all()
    assert evidence.loc[evidence.project=="Super Budhigandaki","gross_head_m"].isna().all()
    assert evidence.loc[evidence.project=="Thuligad","design_discharge_m3s"].isna().all()
    assert sites.loc[sites.Name=="Likhu Khola 'A'","reference_id"].isna().all()
