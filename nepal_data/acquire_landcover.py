"""Download actual WorldCover pilot pixels with stable source provenance."""
import json
import requests
import rasterio
from nepal_data.acquire import Acquisition, ROOT
from model_integration.common import write_json


def main():
    a=Acquisition()
    url='https://planetarycomputer.microsoft.com/api/stac/v1/collections/esa-worldcover/items/ESA_WorldCover_10m_2021_v200_N27E087'
    metadata=a.small('landcover/worldcover_item.json',url,'CC BY 4.0','WorldCover 2021 v200')
    item=json.loads(metadata.read_text())
    href=item['assets']['map']['href']
    response=requests.get('https://planetarycomputer.microsoft.com/api/sas/v1/sign',params={'href':href},timeout=30)
    response.raise_for_status()
    key='landcover/ESA_WorldCover_10m_2021_v200_N27E087_Map.tif'
    path=a.download(key,response.json()['href'],'CC BY 4.0; ESA WorldCover 2021','2021 v200')
    a.state['files'][key]['url']=href
    a.save()
    with rasterio.open(path) as src:
        array=src.read(1,out_shape=(512,512),masked=True)
        report={'path':str(path.relative_to(ROOT)),'crs':str(src.crs),'bounds':list(src.bounds),
                'shape':[src.height,src.width],'sample_valid_fraction':float(array.count()/array.size),
                'scope':'One 3-degree landcover tile; not nationwide; 2021 vintage'}
    write_json(ROOT/'research/training_handoff/landcover_validation.json',report)
    print(report)


if __name__=='__main__':main()
