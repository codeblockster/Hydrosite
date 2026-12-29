"""Evaluate quality-screened WGS84 longitude/latitude and EGM2008 heights only."""
from pathlib import Path
import pandas as pd
import numpy as np
import rasterio
from scipy.ndimage import map_coordinates
D=Path(__file__).resolve().parent
def sample(p):
    for name in ['original','bicubic','edsr']:
        with rasterio.open(D/(name+'.tif')) as f:
            x,y=~f.transform*(p.lon.to_numpy(),p.lat.to_numpy())
            z=f.read(1,masked=True).filled(np.nan)
            def at(a):
                return map_coordinates(a,[y-.5,x-.5],order=1,mode='constant',cval=np.nan)
            p[name]=at(z)
            if name=='original':
                dy,dx=np.gradient(z,30.8,27.2)
                p['slope_deg']=at(np.degrees(np.arctan(np.hypot(dx,dy))))
            del z
    return p
def evaluate(p):
    if not p.datum.eq('EGM2008').all() or not p.id.is_unique:
        raise ValueError('Expected unique control IDs and EGM2008 heights in metres')
    p=sample(p).replace([np.inf,-np.inf],np.nan).dropna(subset=['original','bicubic','edsr','height_m','slope_deg'])
    if p.empty: raise ValueError('No common valid control points')
    rows=[]
    for method in ['original','bicubic','edsr']:
        e=p[method]-p.height_m
        def record(group,x):
            if len(x):rows.append([method,str(group),len(x),x.abs().mean(),np.sqrt((x*x).mean()),x.mean()])
        record('all',e)
        for col,bins in [('height_m',[-np.inf,1000,2000,3000,4000,5000,np.inf]),('slope_deg',[0,10,20,30,45,91])]:
            for band,x in e.groupby(pd.cut(p[col],bins,right=False),observed=True):
                record(col+' '+str(band),x)
        if {'reach_id','endpoint'}<=set(p):
            pairs=p.assign(error=e).dropna(subset=['reach_id']).pivot(index='reach_id',columns='endpoint',values='error')
            if {'up','down'}<=set(pairs): record('reach_drop',(pairs.up-pairs.down).dropna())
    return p,pd.DataFrame(rows,columns=['method','group','n','mae_m','rmse_m','bias_m'])
if __name__=='__main__':
    p,s=evaluate(pd.read_csv(D/'controls.csv'))
    p.to_csv(D/'matched_controls.csv',index=False)
    s.to_csv(D/'independent_metrics.csv',index=False)
    print(s)
