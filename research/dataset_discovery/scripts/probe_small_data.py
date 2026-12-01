"""Additional bounded sample probes; <=3 MiB per source, standard library only."""
import csv, io, json, pathlib, struct, urllib.request, urllib.error, hashlib
OUT=pathlib.Path(__file__).resolve().parents[1]/'samples'
results={}
def fetch(name,url,cap=3*1024*1024,headers=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers=headers or {}),timeout=30) as r:
            data=r.read(cap+1)
            if len(data)>cap: raise ValueError('response exceeds cap')
            results[name]={'url':url,'status':r.status,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
        (OUT/name).write_bytes(data)
        return data
    except Exception as e:
        results[name]={'url':url,'error':str(e)}

raw=fetch('glofas_sample_default.json','https://flood-api.open-meteo.com/v1/flood?latitude=27.74787&longitude=84.33601&start_date=2020-01-01&end_date=2020-01-07&daily=river_discharge&timezone=GMT')
if raw:
    d=json.loads(raw); q=d['daily']['river_discharge']
    results['glofas_sample_default.json'].update(rows=len(q),missing=sum(x is None for x in q),units=d['daily_units'],latitude=d['latitude'],longitude=d['longitude'],values=q,dates=d['daily']['time'],note='Provider default: not version-pinned; simulation, not gauge truth')
raw=fetch('glohydrores.csv','https://zenodo.org/records/14526360/files/GloHydroRes_vs1.csv?download=1')
if raw:
    s=raw.decode('utf-8-sig'); reader=csv.DictReader(io.StringIO(s)); rows=list(reader)
    nepal=[r for r in rows if any(v and v.strip().lower()=='nepal' for v in r.values())]
    results['glohydrores.csv'].update(rows=len(rows),columns=reader.fieldnames,nepal_rows=len(nepal),nepal_missing={k:sum(not r.get(k) or r[k].lower() in ('nan','na','null') for r in nepal) for k in reader.fieldnames},nepal_sample=nepal[:2])
    (OUT/'glohydrores_nepal.json').write_text(json.dumps(nepal,indent=2),encoding='utf8')
raw=fetch('cop_dem_header.bin','https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N28_00_E083_00_DEM/Copernicus_DSM_COG_10_N28_00_E083_00_DEM.tif',cap=16384,headers={'Range':'bytes=0-16383'})
if raw:
    order='<' if raw[:2]==b'II' else '>'; magic=struct.unpack_from(order+'H',raw,2)[0]
    tags={}
    if magic==42:
        offset=struct.unpack_from(order+'I',raw,4)[0]; n=struct.unpack_from(order+'H',raw,offset)[0]
        for i in range(n):
            tag,typ,count,val=struct.unpack_from(order+'HHII',raw,offset+2+12*i)
            if tag in (256,257,258,259,277,339): tags[str(tag)]={'type':typ,'count':count,'value_or_offset':val}
    results['cop_dem_header.bin'].update(tiff_magic=magic,tags=tags,note='Header parsed only; no raster pixels decoded')
(OUT/'small_data_results.json').write_text(json.dumps(results,indent=2),encoding='utf8')
print(json.dumps(results,indent=2))
