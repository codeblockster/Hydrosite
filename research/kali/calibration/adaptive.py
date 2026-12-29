"""Choose adjustments using buffered inner geographic folds only."""
from pathlib import Path
import numpy as np,pandas as pd,joblib
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import HuberRegressor
from threadpoolctl import threadpool_limits
D=Path(__file__).resolve().parent
p=pd.read_parquet(D/'predictions.parquet')
X=np.load(D/'features.npy')
edges=np.linspace(27.72,29.334,6)
def training(f):
    return (p.lat<edges[f]-.015)|(p.lat>edges[f+1]+.015)
def fit(train,test):
    y=p.height-p.edsr
    w=1/(1+(p.h_te_uncertainty[train].values/10)**2)
    models=[HuberRegressor(alpha=10,max_iter=500),HistGradientBoostingRegressor(loss='absolute_error',max_iter=75,max_leaf_nodes=12,min_samples_leaf=100,random_state=42,early_stopping=False)]
    out=[p.edsr[test].values]
    for model in models:
        model.fit(X[train],y[train],sample_weight=w)
        out.append(p.edsr[test].values+model.predict(X[test]))
    return np.column_stack(out),models
p['adaptive']=np.nan
log=[]
with threadpool_limits(2):
 for outer in range(5):
    train=training(outer)
    test=p.fold==outer
    inner=np.full((len(p),3),np.nan)
    for j in range(5):
        if j==outer:continue
        v=train&(p.fold==j)
        inner[v]=fit(train&training(j),v)[0]
    preds,models=fit(train,test)
    choices=[]
    for high in [False,True]:
        v=train&((p.edsr>=3000)==high)&(p.h_te_uncertainty<=10)
        errors=np.abs(inner[v]-p.height[v].values[:,None]).mean(axis=0)
        best=int(errors.argmin()) if errors.min()<.97*errors[0] else 0
        choices.append(best)
        log.append([outer,high,*errors,best])
    use=np.array(choices)[(p.edsr[test]>=3000).astype(int)]
    p.loc[test,'adaptive']=preds[np.arange(len(use)),use]
    joblib.dump((models,choices),D/f'fold{outer}.joblib')
assert p.adaptive.notna().all()
pd.DataFrame(log,columns=['fold','high','edsr','huber','trees','choice']).to_csv(D/'inner.csv',index=False)
p.to_parquet(D/'heldout.parquet',index=False)
scores=[]
for lim in [2,5,10,20]:
 q=p[p.h_te_uncertainty<=lim]
 groups={'all':q,'high':q[q.height>=3000],'low':q[q.height<3000],'flag0':q[q.terrain_flg==0],'high_flag0':q[(q.height>=3000)&(q.terrain_flg==0)]}
 for f,b in q.groupby('fold'):groups['fold'+str(f)]=b
 for name,b in groups.items():
    if not len(b):continue
    for key in ['bicubic','edsr','corrected','adaptive']:
        e=b[key].astype(float)-b.height
        scores.append([lim,name,key,len(b),b.groupby(['source','beam','row']).ngroups,e.abs().mean(),np.sqrt((e**2).mean()),e.mean()])
s=pd.DataFrame(scores,columns=['limit','group','method','n','segments','mae','rmse','bias'])
s.to_csv(D/'comparison.csv',index=False)
print(s[(s.limit==10)&s.method.isin(['bicubic','adaptive'])].round(4).to_string(index=False))
