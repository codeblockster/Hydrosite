"""Join provenance-preserving attributes, sample DSM, and export basin products."""
import json, math
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from nepal_data.acquire import ROOT,RAW,DATA
OUT=DATA/'processed'

def sample_dem(points):
    result=np.full(len(points),np.nan); groups={}
    # Observed COG bounds are shifted half a cell west AND north of integer degrees.
    for i,(x,y) in enumerate(points):groups.setdefault((math.floor(y-0.5/3600),math.floor(x+0.5/3600)),[]).append(i)
    metadata=[]
    for (lat,lon),ids in groups.items():
        path=RAW/f'dem/Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM.tif'
        if not path.exists():continue
        with rasterio.open(path) as ds:
            assert ds.crs.to_epsg()==4326 and ds.count==1
            arr=ds.read(1,masked=True)
            rr,cc=rasterio.transform.rowcol(ds.transform,[points[i][0] for i in ids],[points[i][1] for i in ids])
            for i,row,col in zip(ids,rr,cc):
                if 0<=row<ds.height and 0<=col<ds.width and not np.ma.is_masked(arr[row,col]):result[i]=float(arr[row,col])
            metadata.append(dict(file=path.name,crs=str(ds.crs),width=ds.width,height=ds.height,resolution_degrees=list(ds.res),nodata=ds.nodata,bounds=list(ds.bounds)))
    (OUT/'dem_validation.json').write_text(json.dumps(metadata,indent=2))
    return result

def main():
    r=gpd.read_parquet(OUT/'reaches_base.parquet').sort_values('HYRIV_ID').reset_index(drop=True)
    atlas_path=OUT/'riveratlas_attributes.parquet'
    if not atlas_path.exists():
        atlas=gpd.read_file(RAW/'riveratlas/RiverATLAS_v10_as.shp',bbox=tuple(r.total_bounds))
        atlas=atlas[atlas.HYRIV_ID.isin(r.HYRIV_ID)];atlas.to_parquet(atlas_path,index=False)
    atlas=gpd.read_parquet(atlas_path);attrs=[c for c in atlas.columns if c not in r.columns]
    r=r.merge(atlas[['HYRIV_ID']+attrs],on='HYRIV_ID',how='left',validate='one_to_one')
    lookup=dict(zip(r.HYRIV_ID,r.geometry));points=[];flipped=[];ambiguous=[]
    for row in r.itertuples():
        geom=row.geometry;start=geom.interpolate(0);end=geom.interpolate(1,normalized=True);nxt=lookup.get(row.NEXT_DOWN)
        flip=False;uncertain=nxt is None
        if nxt is not None:
            d0=start.distance(nxt);d1=end.distance(nxt)
            flip=d0+1e-7<d1;uncertain=abs(d0-d1)<1e-7
        flipped.append(flip);ambiguous.append(uncertain)
        seq=[geom.interpolate(t,normalized=True) for t in np.linspace(0,1,21)]
        if flip:seq=seq[::-1]
        points.extend((p.x,p.y) for p in seq)
    z=sample_dem(points).reshape(len(r),21)
    r['geometry_reversed_for_sampling']=flipped;r['orientation_unverified']=ambiguous
    r['upstream_elevation_m']=z[:,0];r['downstream_elevation_m']=z[:,-1]
    r['elevation_drop_m']=z[:,0]-z[:,-1];r['slope']=r.elevation_drop_m/r.length_m
    r['dem_sample_fraction']=np.isfinite(z).mean(axis=1)
    for field,fn in [('terrain_min_m',np.nanmin),('terrain_max_m',np.nanmax),('terrain_mean_m',np.nanmean),('terrain_std_m',np.nanstd)]:
        ok=np.isfinite(z).any(axis=1);r[field]=np.nan;r.loc[ok,field]=fn(z[ok],axis=1)
    r['terrain_evidence']='Copernicus GLO-30 DSM; 21 equal-fraction line samples; EGM2008'
    r['negative_drop_flag']=r.elevation_drop_m<0
    r['suitability_validated']=False
    r.to_parquet(OUT/'reaches.parquet',index=False)
    r[r.in_nepal].to_file(OUT/'nepal_reaches.gpkg',layer='reaches',driver='GPKG')
    # Source level-12 polygons can contain several border outlet groups. Preserve relation,
    # and assign one display owner by largest upstream area to avoid double-counting.
    rel=r[['HYBAS_L12','basin_id']].drop_duplicates();rel.to_csv(OUT/'basin_catchment_relationships.csv',index=False)
    owner=r.sort_values('UPLAND_SKM').drop_duplicates('HYBAS_L12',keep='last')[['HYBAS_L12','basin_id']]
    b=gpd.read_parquet(OUT/'hydrobasins_l12.parquet').merge(owner,left_on='HYBAS_ID',right_on='HYBAS_L12',validate='one_to_one')
    b['multiple_systems_in_source_unit']=b.HYBAS_ID.isin(rel.HYBAS_L12.value_counts()[lambda v:v>1].index)
    for level in (6,8):
        parent=gpd.read_parquet(OUT/f'hydrobasins_l{level:02d}.parquet')
        assert parent.PFAF_ID.is_unique
        codes=dict(zip(parent.PFAF_ID,parent.HYBAS_ID))
        b[f'parent_hybas_l{level:02d}']=(b.PFAF_ID//(10**(12-level))).map(codes)
        assert b[f'parent_hybas_l{level:02d}'].notna().all()
    b.to_parquet(OUT/'catchments_assigned.parquet',index=False)
    dissolved=b[['basin_id','geometry']].dissolve('basin_id').reset_index()
    dissolved['boundary_status']='Approximate aggregation of source level-12 units; display ownership, not new official boundary'
    dissolved['full_area_km2']=dissolved.to_crs(6933).area/1e6
    country=gpd.read_file(RAW/'boundary/nepal.geojson').geometry.union_all()
    clipped=dissolved.copy();clipped.geometry=clipped.intersection(country)
    dissolved['nepal_area_km2']=clipped.to_crs(6933).area/1e6
    dissolved.to_file(OUT/'basins.gpkg',layer='basins',driver='GPKG')
    anchors=pd.read_csv(OUT/'basin_anchors.csv').set_index('basin_id')
    plants=pd.read_csv(ROOT/'research/dataset_discovery/samples/glohydrores.csv');plants=plants[plants.country.eq('Nepal')].copy()
    plants=gpd.GeoDataFrame(plants,geometry=gpd.points_from_xy(plants.plant_lon,plants.plant_lat),crs=4326)
    plants=gpd.sjoin(plants,dissolved[['basin_id','geometry']],how='left',predicate='intersects').drop(columns='index_right')
    plants['supervised_label_valid']=False;plants['status_verification']='Source inventory reference; current operating status and intake position unverified'
    plants.to_parquet(OUT/'hydropower_references.parquet',index=False)
    stations=pd.read_csv(OUT/'dhm_station_metadata.csv');stations=gpd.GeoDataFrame(stations,geometry=gpd.points_from_xy(stations.longitude,stations.latitude),crs=4326)
    stations=gpd.sjoin(stations,dissolved[['basin_id','geometry']],how='left',predicate='intersects').drop(columns='index_right')
    stations.to_parquet(OUT/'stations.parquet',index=False)
    flow=[];flow_stats=[]
    for path in (RAW/'flow').glob('HS-*.json'):
        obj=json.loads(path.read_text());daily=obj['daily'];key=next(k for k in daily if k.startswith('river_discharge'))
        f=pd.DataFrame({'date':daily['time'],'discharge_m3s':daily[key]});f['basin_id']=path.stem;f['kind']='modeled';f['grid_latitude']=obj['latitude'];f['grid_longitude']=obj['longitude'];f['source']='Open-Meteo GloFAS v4 consolidated';flow.append(f)
        q=f.discharge_m3s.dropna();anchor_id=int(anchors.loc[path.stem,'gauge_reach_id']);ref=float(r.loc[r.HYRIV_ID.eq(anchor_id),'DIS_AV_CMS'].iloc[0]);ratio=float(q.mean()/ref)
        flow_stats.append(dict(basin_id=path.stem,start=f.date.min(),end=f.date.max(),days=len(f),valid_days=len(q),mean_m3s=q.mean(),q95_exceedance_m3s=q.quantile(.05),q50_exceedance_m3s=q.quantile(.5),unit=obj['daily_units'][key],spatial_match_verified=False,usable_for_basin_prediction=False,hydrorivers_anchor_mean_m3s=ref,mean_ratio_to_hydrorivers=ratio,suspected_wrong_grid_river=ratio<.2 or ratio>5,quality_note='Unmatched model grid; cross-product mean ratio is a diagnostic only, not gauge validation'))
    if flow:pd.concat(flow,ignore_index=True).to_parquet(OUT/'modeled_daily_flow.parquet',index=False)
    pd.DataFrame(flow_stats).to_csv(OUT/'modeled_flow_summary.csv',index=False)
    inventories=[]
    for bid,group in r.groupby('basin_id'):
        local=group[group.in_nepal];area=dissolved[dissolved.basin_id.eq(bid)]
        terrain=float(local.dem_sample_fraction.mean());has_area=not area.empty
        inventories.append(dict(basin_id=bid,basin_name=anchors.loc[bid,'basin_name'] if bid in anchors.index else 'Other source outlet system',parent_system='Ganges routing system; see MAIN_RIV and MAIN_BAS source identifiers',source_main_river_ids=';'.join(map(str,sorted(group.MAIN_RIV.unique()))),source_subbasin_ids=';'.join(map(str,sorted(group.HYBAS_L12.unique()))),nepal_reaches=len(local),upstream_context_reaches=len(group)-len(local),full_area_km2=float(area.full_area_km2.iloc[0]) if has_area else None,nepal_area_km2=float(area.nepal_area_km2.iloc[0]) if has_area else None,sampled_min_elevation_m=float(local.terrain_min_m.min()),sampled_max_elevation_m=float(local.terrain_max_m.max()),dem_sample_coverage=terrain,plant_references=int(plants.basin_id.eq(bid).sum()),station_metadata_count=int(stations.basin_id.eq(bid).sum()),observed_discharge_records=0,modeled_daily_series=int(any(x['basin_id']==bid for x in flow_stats)),tier='B' if terrain>=.99 and has_area else 'C',visualization_ready=True,validated_prediction_ready=False,boundary_note='Non-overlapping display ownership of L12 catchments; smaller outlet groups may lack independent polygon',main_river_and_tributary_names='Anchor name only; individual reaches unnamed in source'))
    pd.DataFrame(inventories).to_csv(OUT/'basin_inventory.csv',index=False)
    print('PROCESSED',len(r),'reaches;',len(inventories),'outlet groups;',len(plants),'plant references;',len(stations),'station metadata rows; daily series',len(flow_stats),flush=True)

if __name__=='__main__':main()
