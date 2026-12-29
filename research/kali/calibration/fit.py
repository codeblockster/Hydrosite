"""Spatially cross-fitted ATL08 calibration. Run after extract.py."""
from pathlib import Path
import json, numpy as np,pandas as pd,rasterio
from scipy.ndimage import map_coordinates
from sklearn.linear_model import HuberRegressor
D=Path(__file__).resolve().parent
p=pd.read_parquet(D/'points.parquet')
audit=[]
def count(name):
    audit.append([name,len(p),int(p.height.between(3000,9000).sum())])
for label,condition in [('terrain photons and plausible fit','flag==1 and 0<z<9000'),('snow free','segment_snowcover==1'),('dry land','segment_watermask==0'),('clear scattering','msw_flag==0'),('clear cloud','cloud_flag_atm==0'),('photon count','5<=n_te_photons<100000'),('valid uncertainty','0<=h_te_uncertainty<1e10')]:
    p=p.query(condition)
    count(label)
for lim in [20,10,5,2]:
    q=p[p.h_te_uncertainty<=lim]
    audit.append([f'uncertainty <= {lim}',len(q),int((q.height>=3000).sum())])
pd.DataFrame(audit,columns=['stage','total','at_least_3000m']).to_csv(D/'filter_counts.csv',index=False)
p=p[p.h_te_uncertainty<=20].copy()
def coords(t):
    x,y=~t*(p.lon.to_numpy(dtype=float),p.lat.to_numpy(dtype=float))
    return np.array([y-.5,x-.5])
def sample(a,xy):
    return map_coordinates(a,xy,order=1,mode='constant',cval=np.nan)
for key in ['bicubic','edsr']:
    with rasterio.open(D.parent/(key+'.tif')) as f:
        a=f.read(1)
        a[a==-9999]=np.nan
        xy=coords(f.transform)
        p[key]=sample(a,xy)
        profile=f.profile
        t=f.transform
    if key=='bicubic':del a
# Features on the EDSR grid. All variables are available without satellite observations.
from terrain_features import features
# Bilinear feature sampling makes predicted heights reproducible from the saved raster.
row,col=np.floor(xy).astype(int)
fy,fx=xy-[row,col]
X=0
for i in [0,1]:
    for j in [0,1]:
        patch=a[row[:,None,None]+i+np.arange(-1,2)[None,:,None],col[:,None,None]+j+np.arange(-1,2)[None,None,:]]
        X=X+np.column_stack([v.ravel() for v in features(patch.transpose(1,2,0))])*((fy if i else 1-fy)*(fx if j else 1-fx))[:,None]
valid=np.isfinite(X).all(1)&np.isfinite(p.bicubic)&np.isfinite(p.edsr)
p=p[valid].reset_index(drop=True)
X=X[valid]
edges=np.linspace(27.72,29.334,6)
p['fold']=np.digitize(p.lat,edges[1:-1])
p['corrected']=np.nan
np.save(D/'features.npy',X)
models=[]
for fold,(lo,hi) in enumerate(zip(edges,edges[1:])):
    test=p.fold==fold
    train=(p.lat<lo-.015)|(p.lat>hi+.015)
    assert not set(p.loc[test,'source']+'_'+p.loc[test,'beam']+'_'+p.loc[test,'row'].astype(str)) & set(p.loc[train,'source']+'_'+p.loc[train,'beam']+'_'+p.loc[train,'row'].astype(str))
    w=1/(1+(p.h_te_uncertainty[train].values/10)**2)
    m=HuberRegressor(alpha=10,max_iter=500).fit(X[train],(p.height-p.edsr)[train],sample_weight=w)
    p.loc[test,'corrected']=p.edsr[test]+m.predict(X[test])
    models.append(dict(south=lo,north=hi,train=int(train.sum()),test=int(test.sum()),coef=m.coef_.tolist(),intercept=float(m.intercept_)))
(D/'models.json').write_text(json.dumps(models,indent=2))
p.to_parquet(D/'predictions.parquet',index=False)
scores=[]
def report(name,q):
    if not len(q):return
    for key in ['bicubic','edsr','corrected']:
        err=(q[key].astype(float)-q.height)
        scores.append([name,key,len(q),q.groupby(['source','beam','row']).ngroups,err.abs().mean(),np.sqrt((err**2).mean()),err.mean(),err.abs().median()])
for lim in [2,5,10,20]:
    q=p[p.h_te_uncertainty<=lim]
    report(str(lim),q)
    report(str(lim)+'_high',q[q.height>=3000])
    report(str(lim)+'_flag0',q[q.terrain_flg==0])
    report(str(lim)+'_high_flag0',q[(q.terrain_flg==0)&(q.height>=3000)])
    for f,b in q.groupby('fold'):report(str(lim)+'_fold'+str(f),b)
scores=pd.DataFrame(scores,columns=['screen','method','n','segments','mae','rmse','bias','median_abs'])
scores.to_csv(D/'scores.csv',index=False)
print(scores[scores.screen.isin(['2_flag0','10','10_high','10_flag0','20'])].round(3).to_string(index=False),flush=True)



