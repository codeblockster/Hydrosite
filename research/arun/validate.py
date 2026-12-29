from pathlib import Path
import h5py,numpy as np,pandas as pd,shapely,sys,rasterio
from scipy.ndimage import map_coordinates
D=Path(__file__).resolve().parent
area=shapely.from_geojson((D/'arun-nepal.geojson').read_text())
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
if not parts: raise SystemExit('No overlapping Arun data found')
p=pd.concat(parts,ignore_index=True)
with rasterio.open(D/'geoid.tif') as f:
 x,y=~f.transform*(p.lon.to_numpy(dtype=float),p.lat.to_numpy(dtype=float))
 p['height']=p.z-map_coordinates(f.read(1),[y-.5,x-.5],order=1,mode='constant',cval=np.nan)
p.to_parquet(D/'points.parquet',index=False)


p=p.query('flag==1 and 0<z<9000 and segment_snowcover==1 and segment_watermask==0 and msw_flag==0 and cloud_flag_atm==0 and 5<=n_te_photons<100000 and 0<=h_te_uncertainty<=20').copy()
with rasterio.open(D/'arun_comparison.tif') as f:
 x,y=~f.transform*(p.lon.to_numpy(dtype=float),p.lat.to_numpy(dtype=float))
 for i,key in enumerate(f.descriptions,1):
  z=f.read(i)
  z[z==-9999]=np.nan
  p[key]=map_coordinates(z,[y-.5,x-.5],order=1,mode='constant',cval=np.nan)
p=p.dropna(subset=['height','bicubic','edsr','tapered'])
if p.empty:raise SystemExit('No valid screened points')
p.to_parquet(D/'matched.parquet',index=False)
rows=[]
for lim in [2,5,10,20]:
 for zone,b in [('all',p),('east',p[p.lon>=87.01])]:
  q=b[b.h_te_uncertainty<=lim]
  for band,g in [('all',q),('high',q[q.height>=3000]),('low',q[q.height<3000]),('flag0',q[q.terrain_flg==0])]:
   if g.empty:continue
   for key in ['bicubic','edsr','tapered']:
    e=g[key].astype(float)-g.height
    rows.append([lim,zone,band,key,len(e),g.groupby(['source','beam','row']).ngroups,e.abs().mean(),np.sqrt((e**2).mean()),e.mean()])
pd.DataFrame(rows,columns=['limit','zone','band','method','n','segments','mae','rmse','bias']).to_csv(D/'atl08_results.csv',index=False)
