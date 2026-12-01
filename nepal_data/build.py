"""Build source-ID-preserving national and upstream-context reach datasets."""
from pathlib import Path
import json, re, math
from collections import defaultdict
import geopandas as gpd
import pandas as pd
import numpy as np
from shapely.geometry import Point, box
from nepal_data.acquire import ROOT, RAW, DATA

OUT=DATA/'processed'
ANCHORS={'Mahakali':178.,'Karnali':280.,'Gandaki_Narayani':450.,'Koshi':695.,'Bagmati':589.,'West_Rapti':375.,'Babai':289.95,'Kamala':595.5,'Kankai':795.}

def upstream(seed,reverse):
    found=set(); stack=list(seed)
    while stack:
        x=stack.pop()
        if x in found:continue
        found.add(x);stack.extend(reverse.get(x,[]))
    return found

def stations():
    rows=[]
    for line in (RAW/'dhm/updated_locations.txt').read_text(encoding='utf8').splitlines():
        m=re.match(r'^\s*(\d+)\s+(\d+(?:\.\d+)?)\s+(.+?)\s+(\d{2}\.\d+)\s+(\d{2}\.\d+)\s+([\d,.]+)\s+([\d,.]+)\s*$',line)
        if not m:continue
        no,station,description,lat,lon,ele,area=m.groups()
        rows.append(dict(station_id=float(station),description=description,latitude=float(lat),longitude=float(lon),elevation_m=float(ele.replace(',','')),drainage_area_km2=float(area.replace(',','')),metadata_source='DHM updated locations 2024-05-16',observed_discharge_acquired=False,observation_period_verified=False))
    s=pd.DataFrame(rows);assert len(s)>150 and s.station_id.is_unique
    s=s.merge(pd.read_csv(ROOT/'nepal_data/station_periods.csv'),on='station_id',how='left',validate='one_to_one')
    s['publication_period_verified']=s.published_from.notna()
    s['metadata_quality_note']='2024 station elevation conflicts with 2025 publication for some sites; use coordinates with snap audit, not station elevation as terrain truth'
    s.to_csv(OUT/'dhm_station_metadata.csv',index=False)
    return s.set_index('station_id')

def main():
    country=gpd.read_file(RAW/'boundary/nepal.geojson').to_crs(4326).geometry.union_all()
    r=gpd.read_file(next((RAW/'hydrorivers').rglob('*.shp'))).set_index('HYRIV_ID',drop=False)
    assert r.index.is_unique and r.crs.to_epsg()==4326
    local=set(r.loc[r.geometry.intersects(country),'HYRIV_ID'].astype(int))
    rev=defaultdict(list);down=r.NEXT_DOWN.astype(int).to_dict()
    for i,d in down.items():rev[d].append(i)
    context=upstream(local,rev)
    r=r.loc[sorted(context)].copy()
    r['in_nepal']=r.index.isin(local)
    metric=r.to_crs(32645);s=stations();assigned={};anchors=[]
    for name,sid in ANCHORS.items():
        st=s.loc[sid];pt=gpd.GeoSeries([Point(st.longitude,st.latitude)],crs=4326).to_crs(32645).iloc[0]
        distances=metric.geometry.distance(pt)
        candidate=r.loc[(distances<5000)&(r.UPLAND_SKM>st.drainage_area_km2*.5)&(r.UPLAND_SKM<st.drainage_area_km2*2)].copy()
        if candidate.empty:raise ValueError('No credible station match: '+name)
        score=distances.loc[candidate.index]/1000+abs(np.log(candidate.UPLAND_SKM/st.drainage_area_km2))
        start=int(score.idxmin());cur=start;path=[];seen=set()
        # Follow routing beyond gauge to the last Nepal reach; stop before leaving context.
        while cur in context and cur not in seen:
            seen.add(cur)
            if cur in local:path.append(cur)
            cur=down[cur]
        outlet=path[-1] if path else start
        members=upstream([outlet],rev)&context
        overlap=members&assigned.keys()
        if overlap:raise ValueError('Named basins overlap: '+name)
        bid='HS-'+name.upper();assigned.update({i:bid for i in members})
        anchors.append(dict(basin_id=bid,basin_name=name.replace('Gandaki_Narayani','Gandaki/Narayani').replace('_',' '),station_id=sid,gauge_reach_id=start,outlet_reach_id=outlet,snap_distance_m=float(distances.loc[start]),gauge_source_area_km2=float(st.drainage_area_km2),matched_reach_area_km2=float(r.loc[start,'UPLAND_SKM']),definition='Source-derived upstream network at last Nepal-intersecting mainstem reach; provisional name association'))
    # Every remaining local network receives a stable outlet-based internal ID.
    for start in sorted(local):
        if start in assigned:continue
        cur=start;seen=set();last=start
        while cur in context and cur not in seen and cur not in assigned:
            seen.add(cur)
            if cur in local:last=cur
            cur=down[cur]
        bid=assigned.get(cur,'HS-OTHER-'+str(last))
        members=upstream([last],rev)&context
        assigned.update({i:bid for i in members if i not in assigned})
    assert set(assigned)==context
    r['segment_id']='HYRIV-'+r.HYRIV_ID.astype(str)
    r['source_segment_id']=r.HYRIV_ID.astype('int64');r['basin_id']=[assigned[i] for i in r.index]
    r['sub_basin_id']=r.HYBAS_L12.astype('int64');r['river_name']=None
    r['length_m']=r.LENGTH_KM*1000;r['drainage_area_km2']=r.UPLAND_SKM
    r['discharge_mean_m3s']=r.DIS_AV_CMS;r['discharge_kind']='modeled long-term mean; HydroRIVERS v1.0'
    r['observed_discharge_m3s']=np.nan;r['hydraulic_head_m']=np.nan;r['installed_capacity_mw']=np.nan
    r['supervised_target_valid']=False
    r.to_parquet(OUT/'reaches_base.parquet',index=False)
    pd.DataFrame(anchors).to_csv(OUT/'basin_anchors.csv',index=False)
    pd.DataFrame([(i,down[i],assigned[i],down[i] in context) for i in sorted(context)],columns=['source_segment_id','next_down','basin_id','downstream_in_context']).to_parquet(OUT/'routing.parquet',index=False)
    for level in (6,8,12):
        b=gpd.read_file(RAW/f'hydrobasins/hybas_as_lev{level:02d}_v1c.shp')
        if level==12:b=b[b.HYBAS_ID.isin(r.HYBAS_L12)]
        else:b=b[b.intersects(r.geometry.union_all().envelope)]
        b.to_parquet(OUT/f'hydrobasins_l{level:02d}.parquet',index=False)
    tiles=[];bounds=r[r.in_nepal].total_bounds
    footprint=r[r.in_nepal].geometry.union_all()
    for lat in range(math.floor(bounds[1]),math.ceil(bounds[3])):
        for lon in range(math.floor(bounds[0]),math.ceil(bounds[2])):
            if box(lon,lat,lon+1,lat+1).intersects(footprint):tiles.append([lat,lon])
    (OUT/'dem_tiles.json').write_text(json.dumps(tiles))
    print(json.dumps({'local_reaches':len(local),'with_upstream_context':len(r),'systems':r.basin_id.nunique(),'dem_tiles':len(tiles),'anchors':anchors},indent=2))

if __name__=='__main__':main()
