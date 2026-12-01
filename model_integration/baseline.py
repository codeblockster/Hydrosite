import numpy as np
import pandas as pd
from .common import OUT, inventory, reaches, write_table

ATTRS = ["for_pc_cse","pac_pc_cse","rdd_mk_cav","ppd_pk_cav","lit_cl_cmj"]
def build():
    columns=["source_segment_id","basin_id","in_nepal","orientation_unverified","elevation_drop_m","dem_sample_fraction",
             "length_m","drainage_area_km2","discharge_mean_m3s","terrain_min_m","terrain_max_m","terrain_mean_m","terrain_std_m","geometry"]
    r=reaches(columns)
    atlas=pd.read_parquet(OUT/"riveratlas_attributes.parquet",columns=["HYRIV_ID",*ATTRS])
    r=r.merge(atlas,left_on="source_segment_id",right_on="HYRIV_ID",validate="one_to_one").merge(inventory()[["basin_id","tier"]],on="basin_id",validate="many_to_one")
    r["is_orientation_unverified"]=r.orientation_unverified
    r["is_head_uncertain"]=~(r.elevation_drop_m.gt(0)&r.dem_sample_fraction.ge(.95)&~r.orientation_unverified)
    r["uses_modeled_discharge"]=True
    r["NOT_A_FEASIBILITY_CLAIM"]=True
    r["gross_head_proxy_m"]=r.elevation_drop_m.mask(r.is_head_uncertain)
    ok=r.in_nepal & ~r.is_head_uncertain
    def percentile(col, ascending=True):
        return r.loc[ok,col].where(r.loc[ok,col]>=0).rank(pct=True,ascending=ascending)
    r["technical_score"]=(percentile("gross_head_proxy_m")+percentile("drainage_area_km2")+percentile("discharge_mean_m3s"))/3
    r["environmental_score"]=(percentile("for_pc_cse",False)+percentile("pac_pc_cse",False))/2
    # Population density indicates settlement proximity only indirectly.
    r["access_score"]=(percentile("rdd_mk_cav")+percentile("ppd_pk_cav"))/2
    r["screening_score"]=(r.technical_score+r.environmental_score+r.access_score)/3
    r["screening_rank"]=r.screening_score.rank(ascending=False,method="min").astype("Int64")
    write_table(OUT/"baseline_screening.parquet",r.drop(columns="geometry"))
    return r
if __name__=="__main__":
    build()
