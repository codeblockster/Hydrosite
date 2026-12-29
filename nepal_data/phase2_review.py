"""Produce review tables only. No graph writes or inferred suitability labels."""
import hashlib
import pandas as pd
import geopandas as gpd
import numpy as np
from model_integration.common import OUT, ROOT, reaches
from nepal_data.acquire import RAW


def build():
    source = RAW / "phase2"
    inventory = source / "river_barrier_inventory"
    dest = OUT / "phase2"
    dest.mkdir(exist_ok=True)
    barrier = pd.read_csv(inventory/"Nepal_River_Barrier_Inventory.csv")
    shape = gpd.read_file(inventory/"Nepal_River_Barrier_Inventory.geojson").set_index("Barrier_ID")
    pts = shape.loc[barrier.Barrier_ID].geometry
    if not (np.allclose(pts.x,barrier.Longitude,rtol=0,atol=1e-5) and
            np.allclose(pts.y,barrier.Latitude,rtol=0,atol=1e-5)):
        raise ValueError("Barrier coordinates differ between sources")
    b = barrier.query("Type == 'HPP'").copy()
    reg = pd.read_parquet(OUT/"doed_operating_references.parquet").drop(columns="geometry")
    refs = pd.read_parquet(OUT/"plant_reference_candidates.parquet")
    book = pd.read_excel(next(inventory.glob("*.xlsx")))
    aliases = {"Seti Khola HPP_3.5":"Seti Khola HPP",
               "Rahughat Mangale":"Chimkhola Rahughat Mangale"}
    b["project_name"] = b.Name.replace(aliases)
    b["capacity_mw"] = b.Capacity_MW
    b = b.merge(book[["Project","Capacity (MW)","Lic No"]].rename(columns={
        "Project":"Name","Capacity (MW)":"Capacity_MW","Lic No":"june_licence"}),
        how="left",on=["Name","Capacity_MW"],validate="many_to_one",indicator="june_match")
    b = b.merge(reg,on=["project_name","capacity_mw"],how="left",validate="many_to_one")
    b["match"] = np.select([b.reference_id.notna() & b.Name.isin(aliases),
        b.reference_id.notna(), b.project_name.isin(reg.project_name)],
        ["alias_review","name_and_capacity","capacity_conflict"],default="unmatched")
    b["inside_licence_bounds"] = (b.Longitude.between(b.longitude_min,b.longitude_max) &
        b.Latitude.between(b.latitude_min,b.latitude_max)).where(b.reference_id.notna())
    network = reaches(["source_segment_id","geometry","basin_id","UPLAND_SKM"])
    points = gpd.GeoDataFrame(b,geometry=gpd.points_from_xy(b.Longitude,b.Latitude),crs=4326)
    # Keep ties for review. No claim that a nearby river is the correct channel.
    snaps = []
    for zone,group in points.groupby(points.Longitude.ge(84)):
        epsg = 32645 if zone else 32644
        snaps.append(gpd.sjoin_nearest(group.to_crs(epsg),network.to_crs(epsg),
                     how="left",distance_col="snap_m").drop(columns=["geometry","index_right"]))
    a = pd.concat([pd.DataFrame(s) for s in snaps]).sort_values(["Barrier_ID","source_segment_id"])
    a["tie"] = a.Barrier_ID.duplicated(False)
    a["area_ratio"] = a.UPLAND_SKM/a.Watershed_AreaKm2.replace(0,np.nan)
    a["spatial_screen"] = (a.snap_m.le(500) & a.area_ratio.between(.8,1.25) &
                           ~a.tie & a.inside_licence_bounds.eq(True))
    a["review_status"] = "preliminary"
    a["review_queue"] = np.select([
        a.match.eq("capacity_conflict"), a.match.eq("alias_review"),
        a.match.eq("unmatched") & a.june_match.eq("both"),
        a.match.eq("unmatched"), ~a.spatial_screen],
        ["resolve_capacity","check_alias","workbook_only","check_identity","check_location"],
        default="check_intake_and_tailrace")
    a["tailrace_lat"] = np.nan
    a["tailrace_lon"] = np.nan
    a["training_eligible"] = False
    a.to_csv(dest/"barrier_reaches.csv",index=False)
    a[["Barrier_ID","Name","Capacity_MW","reference_id","june_licence","Latitude","Longitude",
       "source_segment_id","snap_m","area_ratio","inside_licence_bounds","review_queue",
       "tailrace_lat","tailrace_lon","Project_Link","review_status","training_eligible"]].sort_values(
           ["review_queue","Name"]).to_csv(dest/"site_review.csv",index=False)
    # Keep source-only references and duplicate evidence visible.
    ids = b.dropna(subset=["reference_id"]).groupby("reference_id").Barrier_ID.apply(
        lambda v:"|".join(map(str,v)))
    refs["barrier_ids"] = refs.plant_id.map(ids)
    refs["training_eligible"] = False
    refs.to_csv(dest/"reference_review.csv",index=False)
    book.merge(reg[["project_name","capacity_mw","reference_id"]],
        left_on=["Project","Capacity (MW)"],right_on=["project_name","capacity_mw"],
        how="outer",indicator=True).to_csv(dest/"register_comparison.csv",index=False)
    evidence = pd.read_csv(ROOT/"research/phase2_evidence.csv")
    for i,row in evidence.iterrows():
        pdf, = source.rglob(row.pdf_prefix+"*.pdf")
        evidence.loc[i,"source"] = pdf.relative_to(ROOT).as_posix()
        evidence.loc[i,"sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
        matches = reg[(reg.project_name==row.project)&(reg.capacity_mw==row.capacity_mw)]
        if len(matches)==1:
            evidence.loc[i,"candidate_reference"] = matches.reference_id.iloc[0]
    evidence["review_status"] = "preliminary"
    evidence["training_eligible"] = False
    evidence.to_csv(dest/"engineering_review.csv",index=False)
    print(a.review_queue.value_counts())


if __name__ == "__main__":
    build()
