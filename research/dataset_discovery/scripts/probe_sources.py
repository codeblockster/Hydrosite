"""Bounded unauthenticated metadata/sample probes. No packages or credentials required.
Run from any directory. At most 2 MiB per endpoint; never retrieves bulk archives.
"""
import concurrent.futures, datetime, hashlib, json, pathlib, urllib.request

OUT=pathlib.Path(__file__).resolve().parents[1]/'samples'
OUT.mkdir(parents=True,exist_ok=True)
URLS={
 'hdx_metadata':'https://data.humdata.org/api/3/action/package_show?id=248e54c6-f113-4bd3-8083-a5d4a9eb5f79',
 'hydroatlas_metadata':'https://api.figshare.com/v2/articles/9890531',
 'hma_granules':'https://cmr.earthdata.nasa.gov/search/granules.json?short_name=HMA_DEM8m_MOS&version=1&bounding_box=83,28,84,29&page_size=2',
 'nasadem_granules':'https://cmr.earthdata.nasa.gov/search/granules.json?short_name=NASADEM_HGT&bounding_box=83,28,84,29&page_size=2',
 'cop_dem_catalog':'https://copernicus-dem-30m.s3.amazonaws.com/?list-type=2&prefix=Copernicus_DSM_COG_10_N28_00_E083_00_DEM&max-keys=3',
 'glofas_catalog':'https://ewds.climate.copernicus.eu/api/catalogue/v1/collections/cems-glofas-historical',
 'glofas_sample_via_openmeteo':'https://flood-api.open-meteo.com/v1/flood?latitude=27.74787&longitude=84.33601&start_date=2020-01-01&end_date=2020-01-07&daily=river_discharge&models=glofas_v4',
 'chirps3_readme':'https://data.chc.ucsb.edu/products/CHIRPS/v3.0/README-CHIRPSv3.0.txt',
 'osm_nepal_extent':'https://download.geofabrik.de/asia/nepal.poly',
}

def probe(pair):
    key,url=pair; info={'url':url,'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'HydroSite-Dataset-Research/1.0'})
        with urllib.request.urlopen(req,timeout=25) as r:
            raw=r.read(2*1024*1024+1)
            if len(raw)>2*1024*1024: raise ValueError('response exceeds 2 MiB research cap')
            info.update(status=r.status,content_type=r.headers.get('Content-Type'),bytes=len(raw),final_url=r.url,sha256=hashlib.sha256(raw).hexdigest())
        suffix='.json' if raw.lstrip()[:1] in (b'{',b'[') else '.txt'
        (OUT/(key+suffix)).write_bytes(raw)
        if suffix=='.json':
            data=json.loads(raw); info['keys']=list(data)[:30]
            if 'feed' in data: info['granules_returned']=len(data['feed'].get('entry',[]))
            if 'daily' in data:
                values=data['daily']['river_discharge']; info.update(sample_rows=len(values),missing_count=sum(v is None for v in values),units=data.get('daily_units'),returned_latitude=data.get('latitude'),returned_longitude=data.get('longitude'),sample_values=values)
    except Exception as e: info['error']=str(e)
    return key,info

with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    results=dict(pool.map(probe,URLS.items()))
(OUT/'probe_results.json').write_text(json.dumps(results,indent=2),encoding='utf8')
print(json.dumps(results,indent=2))
