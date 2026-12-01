"""Acquire only required DEM tiles and nine explicitly modeled flow series."""
import json
import pandas as pd
from nepal_data.acquire import Acquisition, RAW, DATA, ROOT

def main():
    a=Acquisition()
    for lat,lon in json.loads((DATA/'processed/dem_tiles.json').read_text()):
        name=f'Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM'
        url=f'https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif'
        try:a.download(f'dem/{name}.tif',url,'Copernicus DEM license (free GLO-30); attribution required','AWS 2021 release; DSM 2011-2015 plus infill')
        except Exception as e:
            a.state['blocked'].append({'url':url,'reason':str(e)});a.save();print('UNAVAILABLE',name,str(e),flush=True)
    anchors=pd.read_csv(DATA/'processed/basin_anchors.csv')
    stations=pd.read_csv(DATA/'processed/dhm_station_metadata.csv').set_index('station_id')
    for row in anchors.itertuples():
        st=stations.loc[row.station_id]
        url=f'https://flood-api.open-meteo.com/v1/flood?latitude={st.latitude}&longitude={st.longitude}&start_date=2000-01-01&end_date=2020-12-31&daily=river_discharge&models=consolidated_v4&timezone=GMT'
        try:a.small(f'flow/{row.basin_id}.json',url,'CC BY 4.0 data; free hosted API noncommercial usage','GloFAS v4 consolidated via Open-Meteo; model grid not station observation')
        except Exception as e:
            a.state['blocked'].append({'url':url,'reason':str(e)});a.save();print('UNAVAILABLE FLOW',row.basin_id,str(e),flush=True)
    for key,url in [('dhm/water_quality.html','https://dhm.gov.np/hydrology/water-quality'),('dhm/sediment.html','https://www.dhm.gov.np/hydrology/sediment'),('dhm/procurement.pdf','https://www.dhm.gov.np/uploads/dhm/downloads/Hydrological_Data_Procurement_Process.pdf'),('copernicus_dem/license.html','https://registry.opendata.aws/copernicus-dem/'),('flow/api_documentation.html','https://open-meteo.com/en/docs/flood-api')]:
        try:a.small(key,url,'Publisher public documentation; source-specific terms')
        except Exception as e:a.state['blocked'].append({'url':url,'reason':str(e)});a.save()
    src=ROOT/'research/dataset_discovery/samples/glohydrores.csv'
    a.record('reused/glohydrores.csv',src,'Phase 1 verified acquisition; see research/dataset_discovery/DATASET_SOURCES.md','CC BY 4.0','GloHydroRes Phase 1 snapshot',reused_without_transfer=True)
    print('TOTAL TRANSFER',a.state['transfer_bytes'])

if __name__=='__main__':main()
