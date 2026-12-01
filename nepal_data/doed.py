"""Preserve official register records; licence boxes are not plant point labels."""
import re,json,hashlib
import pandas as pd
import geopandas as gpd
from shapely.geometry import box
from lxml import html
from nepal_data.acquire import Acquisition,RAW,DATA

def dms(value):
    tokens=re.findall(r'\d+(?:\.\d+)?',value)
    if len(tokens)!=3:return None
    d,m,s=map(float,tokens)
    if m>=60 or s>=60:return None
    return d+m/60+s/3600

def main():
    a=Acquisition()
    p=a.small('doed/operating_over_1mw.html','https://doed.gov.np/pages/powerplantsmorethan1/','Public official register; redistribution terms unspecified','Updated October 15 2026')
    tree=html.fromstring(p.read_bytes());rows=[];rejected=[]
    for tr in tree.xpath('//table//tr')[1:]:
        cells=[' '.join(' '.join(c.itertext()).split()) for c in tr.xpath('./th|./td')]
        if len(cells)!=15 or not cells[0].isdigit():rejected.append(cells);continue
        lat0,lat1,lon0,lon1=[dms(x) for x in cells[9:13]]
        valid=all(x is not None for x in [lat0,lat1,lon0,lon1])
        valid=valid and 25<lat0<=lat1<32 and 79<lon0<=lon1<90
        uid=hashlib.sha256(('|'.join([cells[1],cells[4],cells[5]])).encode()).hexdigest()[:16]
        rows.append(dict(reference_id='DOED-OPERATING-'+uid,project_name=cells[1],capacity_mw=float(cells[2]),river_name=cells[3],license_number=cells[4],issue_date_bs=cells[5],validity_bs=cells[6],promoter=cells[7],district_source=cells[13],cod_bs=cells[14],status='operating register >1 MW',status_source_date='2026-10-15',source_url='https://doed.gov.np/pages/powerplantsmorethan1/',latitude_min=lat0,latitude_max=lat1,longitude_min=lon0,longitude_max=lon1,coordinate_role='licence area bounds, not intake or powerhouse',coordinate_valid=valid,hydraulic_head_m=None,design_discharge_m3s=None,supervised_label_valid=False,geometry=box(lon0,lat0,lon1,lat1) if valid else None))
    g=gpd.GeoDataFrame(rows,crs=4326);basins=gpd.read_file(DATA/'processed/basins.gpkg')
    # Keep all intersections; do not duplicate records in inventory counts.
    matches=gpd.sjoin(g[g.coordinate_valid][['reference_id','geometry']],basins[['basin_id','geometry']],predicate='intersects').drop(columns=['geometry','index_right'])
    matches.to_csv(DATA/'processed/doed_basin_relationships.csv',index=False)
    g.to_parquet(DATA/'processed/doed_operating_references.parquet',index=False)
    (DATA/'processed/doed_parse_audit.json').write_text(json.dumps({'records':len(g),'valid_boxes':int(g.coordinate_valid.sum()),'rejected_nondata_rows':rejected,'no_head_or_design_discharge_in_source':True},indent=2))
    inventory=pd.read_csv(DATA/'processed/basin_inventory.csv');counts=matches.groupby('basin_id').reference_id.nunique()
    inventory['doed_operating_licence_box_intersections']=inventory.basin_id.map(counts).fillna(0).astype(int)
    inventory.to_csv(DATA/'processed/basin_inventory.csv',index=False)
    # Other status records are retained verbatim until their differing schemas are reviewed.
    for key,url in [('government_studied','https://doed.gov.np/pages/gonunderstudy/'),('generation_license_applications','https://doed.gov.np/pages/appclhydro/')]:
        p=a.small('doed/'+key+'.html',url,'Public official register; redistribution terms unspecified')
        tables=[]
        for table in html.fromstring(p.read_bytes()).xpath('//table'):
            tables.append([[' '.join(' '.join(c.itertext()).split()) for c in tr.xpath('./th|./td')] for tr in table.xpath('.//tr')])
        (DATA/'processed'/('doed_'+key+'_source_tables.json')).write_text(json.dumps({'source':url,'status':key,'tables':tables,'normalized':False},ensure_ascii=False,indent=2),encoding='utf8')
    print('DOED',len(g),'operating records;',int(g.coordinate_valid.sum()),'valid licence boxes;',len(matches),'basin intersections')

if __name__=='__main__':main()
