import pandas as pd
from model_integration.common import OUT
from model_integration.splits import assign

def test_shared_catchments_follow_owner():
    r=pd.read_parquet(OUT/"reaches.parquet",columns=["basin_id","HYBAS_L12"])
    owners=pd.read_parquet(OUT/"catchments_assigned.parquet",columns=["basin_id","HYBAS_ID"]).set_index("HYBAS_ID").basin_id
    assert (r.groupby("HYBAS_L12").basin_id.nunique()>1).sum()==47
    result=assign(r,owners,set(r.basin_id))
    split={b:k for k,g in result.items() for b in g}
    assert all(result.values()) and len(split)==r.basin_id.nunique()
    assert r.basin_id.map(split).eq(r.HYBAS_L12.map(owners).map(split)).all()
