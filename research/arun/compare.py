from pathlib import Path
import shapely as sh, rasterio as rio, numpy as np, torch, joblib,pandas as pd
from rasterio.merge import merge
from rasterio.features import geometry_mask
from scipy.ndimage import minimum_filter
from model_integration.edsr import EDSR,DEVICE,cubic,F
from research.kali.calibration.terrain_features import features
D=Path(__file__).resolve().parent
K=D.parent/'kali'
raw=Path('data/nepal/raw')
geom=sh.from_geojson((D/'arun-nepal.geojson').read_text())
c=torch.load(K/'heldout_model/edsr.pt',map_location='cpu',weights_only=True)
net=EDSR()
net.load_state_dict(c['weights'])
net.to(DEVICE).eval()
m=joblib.load(K/'calibration/all_data_huber.joblib')
x,y,X,Y=geom.bounds
bounds=(np.array([np.floor(x*3600)-48.5,np.floor(y*3600)-48.5,np.ceil(X*3600)+48.5,np.ceil(Y*3600)+48.5]))/3600
def mergegrid(folder):
 return merge(sorted((raw/folder).glob('*.tif')),bounds=tuple(bounds),nodata=-9999,dtype='float32')
z,t=mergegrid('dem')
fab,tf=mergegrid('fabdem')
assert t.almost_equals(tf)
z=z[0];fab=fab[0]
mask=geometry_mask([geom],z.shape,t,invert=True)
valid=mask & minimum_filter((z!=-9999).astype('uint8'),size=45).astype(bool)
print(mask.sum(),valid.sum(),flush=True)
z[z==-9999]=0
h,w=z.shape
fine=t*rio.Affine.scale(.5)
res=np.full((3,h,w),np.nan,dtype='float32')
keys=['bicubic','edsr','tapered']
with torch.no_grad(),rio.open(D/'arun_comparison.tif','w',driver='GTiff',count=3,height=h*2,width=w*2,transform=fine,crs=4326,tiled=True,dtype='float32',nodata=-9999,compress='deflate',predictor=3,num_threads=3) as dst:
 dst.descriptions=tuple(keys)
 dst.update_tags(vertical_datum='EGM2008',AREA_OR_POINT='Point')
 for i in range(0,h,512):
  for j in range(0,w,512):
   cut=valid[i:i+512,j:j+512]
   if not cut.any():continue
   r,s=cut.shape
   a,b=max(i-16,0),max(j-16,0)
   patch=torch.as_tensor(z[a:i+r+16,b:j+s+16],device=DEVICE)[None,None]
   u,v=torch.cat([cubic(patch),net(patch)],1)[0].cpu().numpy()
   corr=v.copy()
   mid=v[1:-1,1:-1]
   delta=np.full_like(mid,m.intercept_)
   for weight,f in zip(m.coef_,features(v)):delta+=weight*f
   corr[1:-1,1:-1]+=delta*np.clip((3000-mid)/750,0,1)
   yy,xx=2*(i-a),2*(j-b)
   out=np.stack([g[yy:yy+2*r,xx:xx+2*s] for g in [u,v,corr]])
   res[:,i:i+r,j:j+s]=out.reshape(3,r,2,s,2).mean(axis=(2,4))
   win=rio.windows.Window(2*j,2*i,2*s,2*r)
   ok=geometry_mask([geom],out.shape[1:],dst.window_transform(win),invert=True)&cut.repeat(2,0).repeat(2,1)
   out[:,~ok]=-9999
   dst.write(out,window=win)
rows=[]
for name,sel in [('Nepal overlap',valid),('EDSR test tiles',valid & ((t.c+(np.arange(w)+.5)*t.a)>=87))]:
 for band,where in [('all',True),('low',fab<3000),('high',fab>=3000)]:
  take=sel&(fab!=-9999)&np.isfinite(fab)&where
  for k,pred in zip(keys,res):
   e=pred[take].astype(float)-fab[take]
   assert np.isfinite(e).all()
   rows.append([name,band,k,len(e),abs(e).mean(),np.sqrt((e*e).mean()),e.mean()])
df=pd.DataFrame(rows,columns=['area','band','method','n','mae_m','rmse_m','bias_m'])
df.to_csv(D/'fabdem_agreement.csv',index=False)
print(df.round(4).to_string(index=False))

