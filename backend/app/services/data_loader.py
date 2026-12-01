import json
from functools import lru_cache
import geopandas as gpd
import pandas as pd
from backend.app.config import OUT,ROOT,CHECKPOINT
from model_integration.common import inventory

@lru_cache
def basins():
    shapes=gpd.read_file(OUT/"basins.gpkg")[["basin_id","geometry"]]
    # Include inventory groups without independent polygons as null geometry.
    b=inventory()[["basin_id","basin_name","tier","nepal_reaches","nepal_area_km2"]].merge(shapes,how="left",on="basin_id")
    g=gpd.GeoDataFrame(b,geometry="geometry",crs=4326)
    g.geometry=g.geometry.simplify(.001,preserve_topology=True)
    return json.loads(g.to_json(drop_id=True))

@lru_cache
def rivers():
    cols=["source_segment_id","basin_id","ORD_STRA","drainage_area_km2","terrain_min_m","terrain_max_m","terrain_mean_m","terrain_std_m","dem_sample_fraction","for_pc_cse","pac_pc_cse","rdd_mk_cav","geometry"]
    r=gpd.read_file(OUT/"nepal_reaches.gpkg",columns=cols)
    b=pd.read_parquet(OUT/"baseline_screening.parquet",columns=["source_segment_id","screening_score","is_head_uncertain"])
    return r.merge(b,on="source_segment_id",validate="one_to_one").merge(inventory()[["basin_id","tier"]],on="basin_id",validate="many_to_one")

def status():
    schema=json.loads((OUT/"graphs/schema.json").read_text())
    quality=json.loads((ROOT/"research/multibasin/QUALITY_REPORT.json").read_text())
    trained=valid=False
    if CHECKPOINT.exists():
        from model_integration.train import checkpoint
        _,meta=checkpoint()
        trained=True
        valid=meta["independently_validated"] is True
    import numpy as np
    labels=0
    # Count labels from graph files (includes proxy labels)
    for path in (OUT/"graphs").glob("*.npz"):
        with np.load(path,allow_pickle=False) as graph: 
            labels+=int(graph["label_mask"].sum())
    observed=OUT/"observed_daily_discharge.parquet"
    count=int(pd.read_parquet(observed,columns=["qc_flag"]).qc_flag.eq("accepted").sum()) if observed.exists() else 0
    return dict(trained=trained,independently_validated=valid,labels=labels,supervised_targets=labels,schema=schema,observed_discharge_records=count,tier_counts=quality["tier_counts"])

def predictions():
    if not CHECKPOINT.exists() or not status()["independently_validated"]:return None
    path=OUT/"predictions.parquet"
    if not path.exists() or path.stat().st_mtime<CHECKPOINT.stat().st_mtime:return None
    df=pd.read_parquet(path)
    return df if df.is_ml_prediction.eq(True).all() else None
