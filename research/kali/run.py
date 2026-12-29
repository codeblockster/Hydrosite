"""Run from repository root with python -m research.kali.run."""
from pathlib import Path
import numpy as np, pandas as pd, rasterio as rio, torch
from scipy.ndimage import map_coordinates, minimum_filter
from model_integration.edsr import EDSR, DEVICE, cubic, F

d=Path('research/kali')
checkpoint=torch.load(d/'heldout_model/edsr.pt',weights_only=True,map_location='cpu')
assert not set(checkpoint['tiles']).intersection((d/'exclude.txt').read_text().splitlines())
net=EDSR()
net.load_state_dict(checkpoint['weights'])
net.to(DEVICE).eval()
with rio.open(d/'context.tif') as src:
    z=src.read(1)
    profile=src.profile
    t=src.transform
with rio.open(d/'original.tif') as src: mask=src.read(1)!=-9999
assert minimum_filter((z!=-9999).astype('uint8'),size=45)[mask].all()
h,w=z.shape
z[z==-9999]=0
dy,dx=np.gradient(z,30.8,27.2)
slope=np.degrees(np.arctan(np.hypot(dx,dy)))
del dx,dy
stats=[]
def score(name,err,group='all'):
    e=err.astype('float64')
    if e.size:stats.append([name,group,e.size,np.mean(abs(e)),np.sqrt(np.mean(e**2)),e.mean()])
def bands(name,err,valid):
    score(name,err[valid])
    for kind,arr,limits in [('slope_deg',slope,[0,10,20,30,45,91]),('elevation_m',z,[-100,1000,2000,3000,4000,5000,9000])]:
        for lo,hi in zip(limits,limits[1:]):
            score(name,err[valid&(arr>=lo)&(arr<hi)],f'{kind} [{lo},{hi})')
import geopandas as g
r=g.read_parquet(d/'rivers.parquet')
flags=pd.read_parquet('data/nepal/processed/reaches.parquet',columns=['source_segment_id','geometry_reversed_for_sampling','orientation_unverified'])
r=r.merge(flags,on='source_segment_id',validate='1:1')
r=r[~r.orientation_unverified].copy()
ends=np.array([[line.coords[0],line.coords[-1]][::(-1 if rev else 1)] for line,rev in zip(r.geometry,r.geometry_reversed_for_sampling)])
def drops(arr,transform):
    c,y=~transform*(ends[:,:,0],ends[:,:,1])
    a=map_coordinates(arr,[y-.5,c-.5],order=1,mode='constant',cval=np.nan)
    return a[:,0]-a[:,1]
r['original']=drops(np.where(mask,z,np.nan),t)
@torch.no_grad()
def predict(x):
    out=np.empty((2,2*x.shape[0],2*x.shape[1]),'float32')
    for i in range(0,len(x),512):
        for j in range(0,x.shape[1],512):
            a,b=max(i-16,0),max(j-16,0)
            patch=torch.as_tensor(x[a:i+528,b:j+528],device=DEVICE)[None,None]
            result=torch.cat([cubic(patch),net(patch)],1)[0].cpu().numpy()
            dest=out[:,2*i:2*i+1024,2*j:2*j+1024]
            y,x0=2*(i-a),2*(j-b)
            dest[:]=result[:,y:y+dest.shape[1],x0:x0+dest.shape[2]]
    return out
low=F.avg_pool2d(torch.from_numpy(z)[None,None],2)[0,0].numpy()
valid=mask.copy()
valid[:24]=valid[-24:]=False
valid[:,:24]=valid[:,-24:]=False
for key,a in zip(['nearest','bicubic','edsr'],[low.repeat(2,0).repeat(2,1),*predict(low)]):
    full=np.full_like(z,np.nan)
    full[:len(a),:a.shape[1]]=a
    bands('reconstruction_'+key,full-z,valid)
    r['reconstruction_'+key]=drops(np.where(valid,full,np.nan),t)
    score('drop_reconstruction_'+key,(r['reconstruction_'+key]-r.original).dropna().values)
print('Reconstruction complete',flush=True)
t2=t*rio.Affine.scale(.5)
from rasterio.features import geometry_mask
fine=geometry_mask(g.read_file(d/'boundary.geojson').geometry,(2*h,2*w),t2,invert=True)
profile.update(width=2*w,height=2*h,transform=t2,compress='deflate',predictor=3)
for key,a in zip(['bicubic','edsr'],predict(z)):
    a[~fine]=np.nan
    r[key]=drops(a,t2)
    score('drop_change_vs_original_'+key,(r[key]-r.original).dropna().values)
    a[~fine]=-9999
    with rio.open(d/(key+'.tif'),'w',**profile) as dst:
        dst.write(a,1)
        dst.update_tags(vertical_datum='EGM2008',method=key,independent_validation='pending',AREA_OR_POINT='Point')
    print(key,flush=True)
r['up_lon'],r['up_lat'],r['down_lon'],r['down_lat']=ends.reshape(-1,4).T
r.drop(columns='geometry').to_csv(d/'reach_drops.csv',index=False)
pd.DataFrame(stats,columns=['method','band','n','mae_m','rmse_m','bias_m']).to_csv(d/'metrics.csv',index=False)
print([s for s in stats if s[1]=='all'])
