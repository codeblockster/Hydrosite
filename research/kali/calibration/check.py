from pathlib import Path
import numpy as np,pandas as pd,rasterio
from sklearn.linear_model import HuberRegressor
from threadpoolctl import threadpool_limits
D=Path(__file__).resolve().parent
p=pd.read_parquet(D/'final_predictions.parquet')
X=np.load(D/'features.npy')
edges=[82.87,83.2,83.52,83.84,84.16,84.45]
p['eastwest']=np.nan
with threadpool_limits(2):
 for lo,hi in zip(edges,edges[1:]):
    tr=(p.lon<lo-.02)|(p.lon>hi+.02)
    te=(p.lon>=lo)&(p.lon<hi)
    m=HuberRegressor(alpha=10,max_iter=500).fit(X[tr],(p.height-p.edsr)[tr],sample_weight=1/(1+(p.h_te_uncertainty[tr].values/10)**2))
    p.loc[te,'eastwest']=p.edsr[te]+np.clip((3000-p.edsr[te])/750,0,1)*m.predict(X[te])
assert p.eastwest.notna().all()
p.to_parquet(D/'final_predictions.parquet',index=False)
for q in [p.query('h_te_uncertainty<=10'),p.query('h_te_uncertainty<=10 and height>=3000')]:
 e=q.eastwest-q.height
 print(len(q),e.abs().mean(),np.sqrt((e**2).mean()),e.mean())
with rasterio.open(D/'experimental.tif') as f,rasterio.open(D.parent/'edsr.tif') as g:
 assert f.transform==g.transform and f.shape==g.shape and f.crs==g.crs
 n=0
 for _,win in f.block_windows(1):
    a,b=f.read(1,window=win),g.read(1,window=win)
    assert np.array_equal(a==f.nodata,b==g.nodata) and np.isfinite(a).all()
    assert (a[b>=3000]==b[b>=3000]).all()
    n+=np.count_nonzero(a!=b)
 print('changed cells',n)
