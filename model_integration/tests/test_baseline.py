import pandas as pd
from model_integration.common import OUT,inventory
def test_real_baseline_masks():
    b=pd.read_parquet(OUT/"baseline_screening.parquet")
    assert set(inventory().query("tier=='B'").basin_id)<=set(b.basin_id)
    bad=b.elevation_drop_m.lt(0)|b.is_orientation_unverified|b.dem_sample_fraction.lt(.95)
    assert b.loc[bad,"screening_score"].isna().all() and b.loc[bad,"is_head_uncertain"].all()
    assert b.screening_score.dropna().between(0,1).all() and b.screening_score.notna().any()
