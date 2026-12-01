"""Prepare evidence-bearing references and spatial features without model fitting."""
import json
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.windows import Window
from nepal_data.acquire import ROOT, RAW
from model_integration.common import OUT, write_table, write_json, reaches
from model_integration.label_pipeline import VerifiedPlant


def references():
    records=[]
    def add(**kw):
        record=VerifiedPlant(**dict(verification_date='2026-11-30', verified_by='Automated source transcription; not engineering verification',
            review_status='preliminary',label_role='reference',suitability_label='unknown',**kw))
        records.append(record.model_dump())
    for r in pd.read_parquet(OUT/'doed_operating_references.parquet').to_dict('records'):
        add(plant_id=r['reference_id'],project_name=r['project_name'],installed_capacity_mw=r['capacity_mw'],
            capacity_source=r['source_url'],source_document=r['source_url'],operating_status=r['status'],
            notes='Licence bounds retained in original source table; not intake coordinates.')
    for r in pd.read_parquet(OUT/'hydropower_references.parquet').to_dict('records'):
        add(plant_id=r['ID'],project_name=r['name'],installed_capacity_mw=r['capacity_mw'],
            capacity_source='GloHydroRes / '+str(r['plant_source']), source_document='https://zenodo.org/records/14526360',
            operating_status='Unverified current status',notes='Source head has unspecified gross/net semantics; retained in original table, not assigned to either target. Plant/dam coordinates not verified intake/tailrace.')
    source='https://documents1.worldbank.org/curated/en/696121468775166489/pdf/ISDS0Print0P13012201201350074126414.pdf'
    add(plant_id='WB-KALIGANDAKI-A-2013',project_name='Kali Gandaki A',installed_capacity_mw=144,
        net_head_m=115,design_discharge_m3s=142,head_source=source,discharge_source=source,
        capacity_source=source,source_document=source,operating_status='Historical rehabilitation document',
        notes='Transcribed from section D. Rated flow, not Q40. Other World Bank/NEA accounts report 141 m3/s; reconcile before target approval. No intake/tailrace coordinates verified. May duplicate registry records.')
    plants=pd.DataFrame(records)
    # Deliberately separate from verified_plants: reviewed reference count must remain honest.
    write_table(OUT/'plant_reference_candidates.parquet',plants)
    return {'candidate_records':len(plants),'reviewed_records':0,'labels_created':0,
            'cross_source_duplicate_review_required':True}


def features():
    r=reaches(['source_segment_id','geometry']).to_crs(32645)
    points=gpd.GeoDataFrame({'source_segment_id':r.source_segment_id},geometry=r.geometry.interpolate(.5,normalized=True),crs=r.crs)
    result=pd.DataFrame({'source_segment_id':r.source_segment_id})
    for name in ['roads','power_lines','places']:
        source=gpd.read_parquet(OUT/f'osm_{name}.parquet').to_crs(r.crs)
        pairs,dist=source.sindex.nearest(points.geometry,return_distance=True,return_all=False)
        values=np.full(len(points),np.nan)
        values[pairs[0]]=dist
        result[f'osm_{name}_midpoint_distance_m']=values
    ll=points.to_crs(4326)
    path=next((RAW/'landcover').glob('*.tif'))
    with rasterio.open(path) as src:
        coords=[(p.x,p.y) for p in ll.geometry]
        inside=np.array([src.bounds.left<=x<src.bounds.right and src.bounds.bottom<y<=src.bounds.top for x,y in coords])
        values=np.full(len(points),np.nan)
        for i,sample in zip(np.flatnonzero(inside),src.sample([coords[i] for i in np.flatnonzero(inside)],masked=True)):
            if not np.ma.is_masked(sample[0]) and sample[0]!=0:values[i]=sample[0]
        result['worldcover_2021_midpoint_class']=values
        result['worldcover_covered']=np.isfinite(values)
    # SCL is categorical; sample in its native projection, never bilinear interpolate.
    with rasterio.open(next((RAW/'sentinel2_pilot').glob('*SCL.tif'))) as src:
        scene_points=points.to_crs(src.crs)
        coords=[(p.x,p.y) for p in scene_points.geometry]
        classes=np.full(len(points),np.nan)
        for i,(x,y) in enumerate(coords):
            if src.bounds.left<=x<src.bounds.right and src.bounds.bottom<y<=src.bounds.top:
                row,col=src.index(x,y)
                classes[i]=src.read(1,window=Window(col,row,1,1))[0,0]
        result['sentinel_pilot_midpoint_scl']=classes
        result['sentinel_pilot_clear_midpoint']=np.isin(classes,[4,5,6])
    write_table(OUT/'reach_spatial_features.parquet',result)
    return {'rows':len(result),'worldcover_covered':int(result.worldcover_covered.sum()),
            'sentinel_midpoints_inside':int(np.isfinite(classes).sum()),
            'sentinel_clear_midpoints':int(result.sentinel_pilot_clear_midpoint.sum()),
            'sentinel_snow_midpoints':int((classes==11).sum()),
            'limitations':'Reach midpoint proxies, not layout distances or corridor land-cover fractions. EPSG:32645 distances approximate across Nepal. OSM completeness unknown. Clear midpoint does not certify a clear patch.'}


if __name__=='__main__':
    report={'plant_references':references(),'spatial_features':features(),'training_executed':False}
    write_json(ROOT/'research/training_handoff/data_gates.json',report)
    print(json.dumps(report,indent=2))
