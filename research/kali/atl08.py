from pathlib import Path
import h5py, numpy as np, pandas as pd, shapely, json,sys
D=Path(__file__).parent
root=Path(sys.argv[1])
area=shapely.from_geojson((D/'boundary.geojson').read_text())
shapely.prepare(area)
audit=[]; records=[]
for path in sorted(root.glob('*.h5')):
    try:
        with h5py.File(path) as f:
            for b in ['gt1l','gt1r','gt2l','gt2r','gt3l','gt3r']:
                try:
                    a=f[b+'/land_segments']
                    cols={k:a[k][:] for k in a if k!='terrain'}
                    cols.update({k:a['terrain/'+k][:] for k in a['terrain']})
                    x,y,z=[cols[k] for k in ('longitude_20m','latitude_20m','h_te_best_fit_20m')]
                    inside=shapely.contains_xy(area,x,y)
                    ok=inside&(cols['subset_te_flag']==1)&(z>0)&(z<9000)
                    for k,v in [('segment_snowcover',1),('segment_watermask',0),('msw_flag',0),('cloud_flag_atm',0)]:
                        ok &= (cols[k]==v)[:,None]
                    u=cols['h_te_uncertainty']
                    ok &= ((u>=0)&(u<=2)&(cols['n_te_photons']>=5))[:,None]
                    i,j=np.where(ok)
                    if len(i):
                        records.append(pd.DataFrame(dict(source=path.name,beam=b,row=i,sub=j,lon=x[i,j],lat=y[i,j],ellipsoid_m=z[i,j],uncertainty=u[i],terrain_flag=cols['terrain_flg'][i],cover=cols['segment_landcover'][i])))
                    audit.append([path.name,b,len(x),inside.sum(),len(i),''])
                except Exception as e:audit.append([path.name,b,0,0,0,str(e)])
    except Exception as e:audit.append([path.name,'file',0,0,0,str(e)])
a=pd.DataFrame(audit,columns=['file','beam','segments','inside20','kept20','error'])
a.to_csv(D/'atl08_audit.csv',index=False)
print(a.sum(numeric_only=True),a.error.value_counts().head(),a.file.nunique(),flush=True)
if records:
    p=pd.concat(records,ignore_index=True)
    p.to_parquet(D/'atl08_screened.parquet')
    print(p.source.nunique(),p.terrain_flag.value_counts())
