from pathlib import Path
import geopandas as g
import numpy as np, rasterio as rio
from rasterio.merge import merge
from rasterio.features import geometry_mask
from shapely.geometry import box
D=Path('research/kali')
A=g.read_file('data/nepal/raw/hydrobasins/hybas_as_lev12_v1c.shp',bbox=(82,27,85,31))
ids={4120837890}
while True:
 nxt=ids|set(A.loc[A.NEXT_DOWN.isin(ids),'HYBAS_ID'])
 if ids==nxt:break
 ids=nxt
a=A[A.HYBAS_ID.isin(ids)]
geom=a.geometry.union_all()
print(len(ids),a.SUB_AREA.sum(),geom.bounds,geom.is_valid,flush=True)
g.GeoDataFrame({'outlet':[4120837890]},geometry=[geom],crs=4326).to_file(D/'boundary.geojson')
r=g.read_parquet('data/nepal/processed/reaches_base.parquet')
r=r[r.HYBAS_L12.isin(ids)]
r.to_parquet(D/'rivers.parquet')
tiles=[]
for p in sorted(Path('data/nepal/raw/dem').glob('Copernicus*.tif')):
 with rio.open(p) as f:
  if box(*f.bounds).intersects(geom):tiles.append(p)
print(len(r),tiles,flush=True)
(D/'exclude.txt').write_text('\n'.join(p.name for p in tiles))
x,y,X,Y=geom.bounds
bounds=((np.floor(x*3600)-24.5)/3600,(np.floor(y*3600)-24.5)/3600,(np.ceil(X*3600)+24.5)/3600,(np.ceil(Y*3600)+24.5)/3600)
z,t=merge(tiles,bounds=bounds,nodata=-9999,dtype='float32')
z=z[0]; mask=geometry_mask([geom],z.shape,t,invert=True)
print(z.shape,((z==-9999)&mask).sum(),mask.sum(),flush=True)
for key in ['context','original']:
 if key=='original': z[~mask]=-9999
 with rio.open(D/(key+'.tif'),'w',driver='GTiff',width=z.shape[1],height=z.shape[0],count=1,crs=4326,transform=t,nodata=-9999,dtype='float32',tiled=True,compress='deflate',predictor=3) as f:f.write(z,1);f.update_tags(AREA_OR_POINT='Point',vertical_datum='EGM2008')

