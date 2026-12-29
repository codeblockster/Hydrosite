from pathlib import Path
import h5py,numpy as np,pandas as pd,shapely,sys,rasterio
from scipy.ndimage import map_coordinates
D=Path(__file__).resolve().parent
area=shapely.from_geojson((D.parent/'boundary.geojson').read_text())
shapely.prepare(area)
parts=[]
for path in sorted(Path(sys.argv[1]).glob('*.h5')):
 with h5py.File(path) as f:
  for b in sorted(k for k in f if k.startswith('gt')):
   a=f[b+'/land_segments']
   x,y,z,flag=[a[k][:] for k in ['longitude_20m','latitude_20m','terrain/h_te_best_fit_20m','terrain/subset_te_flag']]
   i,j=np.where(shapely.contains_xy(area,x,y))
   if not len(i):continue
   cols={k.split('/')[-1]:a[k][:][i] for k in ['segment_snowcover','segment_watermask','msw_flag','cloud_flag_atm','terrain/h_te_uncertainty','terrain/n_te_photons','terrain_flg']}
   parts.append(pd.DataFrame(dict(source=path.name,beam=b,row=i,sub=j,lon=x[i,j],lat=y[i,j],z=z[i,j],flag=flag[i,j],**cols)))
p=pd.concat(parts,ignore_index=True)
with rasterio.open(D.parent/'geoid.tif') as f:
 x,y=~f.transform*(p.lon.to_numpy(dtype=float),p.lat.to_numpy(dtype=float))
 p['height']=p.z-map_coordinates(f.read(1),[y-.5,x-.5],order=1,mode='constant',cval=np.nan)
p.to_parquet(D/'points.parquet',index=False)

