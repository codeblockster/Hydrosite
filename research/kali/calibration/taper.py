from terrain_features import features
from pathlib import Path
import numpy as np,pandas as pd,rasterio,joblib
from sklearn.linear_model import HuberRegressor
from threadpoolctl import threadpool_limits
D=Path(__file__).resolve().parent
p=pd.read_parquet(D/'heldout.parquet')
X=np.load(D/'features.npy')
def taper(z):
    return np.clip((3000-z)/750,0,1)
p['tapered']=p.edsr+taper(p.edsr)*(p.corrected-p.edsr)
p.to_parquet(D/'final_predictions.parquet',index=False)
s=pd.read_csv(D/'comparison.csv')
rows=[]
for lim in [2,5,10,20]:
 q=p[p.h_te_uncertainty<=lim]
 groups={'all':q,'high':q[q.height>=3000],'low':q[q.height<3000],'flag0':q[q.terrain_flg==0],'high_flag0':q[(q.height>=3000)&(q.terrain_flg==0)]}
 for f,b in q.groupby('fold'):groups['fold'+str(f)]=b
 for name,b in groups.items():
    if not len(b):continue
    e=b.tapered-b.height
    rows.append([lim,name,'tapered',len(b),b.groupby(['source','beam','row']).ngroups,e.abs().mean(),np.sqrt((e**2).mean()),e.mean()])
out=pd.DataFrame(rows,columns=s.columns)
pd.concat([s,out]).sort_values(['limit','group','method']).to_csv(D/'final_scores.csv',index=False)
print(out[(out.limit==10)|(out.group=='all')|(out.group=='flag0')].round(3).to_string(index=False),flush=True)
with threadpool_limits(2):
 m=HuberRegressor(alpha=10,max_iter=500).fit(X,p.height-p.edsr,sample_weight=1/(1+(p.h_te_uncertainty.values/10)**2))
joblib.dump(m,D/'all_data_huber.joblib')
with rasterio.open(D.parent/'edsr.tif') as src:
 profile=src.profile
 profile.update(compress='deflate',predictor=3)
 with rasterio.open(D/'experimental.tif','w',**profile) as dst:
    for y in range(0,src.height,256):
        n=min(src.height-y,256)
        win=rasterio.windows.Window(-1,y-1,src.width+2,n+2)
        z=src.read(1,window=win,boundless=True,fill_value=-9999)
        z[z==-9999]=np.nan
        mid=z[1:-1,1:-1]
        a=mid.copy()
        if np.any(mid<3000):
            change=np.full_like(mid,m.intercept_)
            for w,v in zip(m.coef_,features(z)):change+=w*v
            ok=np.isfinite(change)&(mid<3000)
            a[ok]+=change[ok]*taper(mid[ok])
        a[~np.isfinite(a)]=-9999
        dst.write(a,1,window=rasterio.windows.Window(0,y,src.width,n))
    dst.update_tags(vertical_datum='EGM2008',AREA_OR_POINT='Point',method='EDSR with tapered Huber ATL08 residual, all data refit',independent_validation='pending')

