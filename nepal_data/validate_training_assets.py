"""Read every raster block and report source-specific limitations."""
import json
import numpy as np
import pandas as pd
import rasterio
from nepal_data.acquire import RAW, ROOT
from model_integration.common import write_json


def main():
    report={'rasters':[], 'training_ready':False}
    paths=sorted((RAW/'sentinel2_pilot').glob('*.tif'))+sorted((RAW/'landcover').glob('*.tif'))
    for path in paths:
        counts={}
        with rasterio.open(path) as src:
            total=valid=0
            categorical='SCL' in path.name or 'WorldCover' in path.name
            for _,window in src.block_windows(1):
                values=src.read(1,window=window,masked=True)
                total+=values.size
                valid+=values.count()
                if categorical:
                    keys,n=np.unique(values.compressed(),return_counts=True)
                    for k,c in zip(keys,n):counts[str(int(k))]=counts.get(str(int(k)),0)+int(c)
            report['rasters'].append({'path':str(path.relative_to(ROOT)), 'pixels':total,
                'valid_by_raster_mask':int(valid),'classes':counts,'crs':str(src.crs),
                'all_blocks_read':True,'note':'Raster validity is not cloud/snow-free usability'})
        print(path.name,'readable',flush=True)
    flow=pd.read_csv(RAW/'reference_flow/Karnali_Data_NHESS.csv')
    report['karnali_reference']={'rows':len(flow),'nonmissing':flow.notna().sum().to_dict(),
        'use':'Water-level/rainfall reference; NOT discharge m3/s; do not ingest as observed discharge',
        'license':'CC BY-NC-ND 4.0; review permitted use before derivatives/training',
        'paper':'https://doi.org/10.5194/nhess-17-423-2017'}
    write_json(ROOT/'research/training_handoff/asset_validation.json',report)


if __name__=='__main__':main()
