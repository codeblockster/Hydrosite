"""Acquire a bounded actual Sentinel-2 pilot; never train or invent labels."""
import json
import requests
import rasterio
from nepal_data.acquire import Acquisition, RAW, ROOT
from model_integration.common import write_json


def main():
    a = Acquisition()
    catalog = json.loads((RAW/'training_discovery/sentinel_catalog.json').read_text())
    item = min(catalog['features'], key=lambda x: x['properties'].get('eo:cloud_cover',100))
    report = {'item': item['id'], 'scope': 'One pilot scene; not nationwide training coverage', 'assets': []}
    for band in ['B03','B04','B08','SCL']:
        asset = item['assets'][band]
        url = asset['href']
        try:
            signed = requests.get('https://planetarycomputer.microsoft.com/api/sas/v1/sign', params={'href':url}, timeout=30)
            signed.raise_for_status()
            key = f"sentinel2_pilot/{item['id']}_{band}.tif"
            path = a.download(key,signed.json()['href'],'Copernicus Sentinel data; see source collection terms',item['id'])
            # Preserve stable provenance rather than expiring access tokens.
            a.state['files'][key]['url'] = url
            a.save()
            with rasterio.open(path) as src:
                sample = src.read(1,out_shape=(256,256),masked=True)
                report['assets'].append({'band':band,'path':str(path.relative_to(ROOT)),
                    'crs':str(src.crs),'shape':[src.height,src.width],'resolution':list(src.res),
                    'sample_valid_fraction':float(sample.count()/sample.size),
                    'source_band_metadata':asset.get('raster:bands',[])})
        except Exception as exc:
            report['assets'].append({'band':band,'error':str(exc).split('?')[0]})
        write_json(ROOT/'research/training_handoff/asset_acquisition.json',report)
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
