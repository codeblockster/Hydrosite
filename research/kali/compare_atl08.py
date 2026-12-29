from research.kali.evaluate import D, evaluate, pd, np, rasterio, map_coordinates
p=pd.read_parquet(D/'atl08_screened.parquet')
with rasterio.open(D/'geoid.tif') as f:
    x,y=~f.transform*(p.lon.to_numpy(dtype=float),p.lat.to_numpy(dtype=float))
    p['geoid_m']=map_coordinates(f.read(1),[y-.5,x-.5],order=1,mode='constant',cval=np.nan)
p['height_m']=p.ellipsoid_m-p.geoid_m
p['id']=p.index
p['datum']='EGM2008'
a,s=evaluate(p)
a.to_csv(D/'atl08_matches.csv',index=False)
s.to_csv(D/'atl08_metrics.csv',index=False)
print(s[s.group=='all'])
for k,b in a.groupby('terrain_flag'):
 print(k,len(b),b.source.nunique(),b.height_m.min(),b.height_m.max(),b[['original','bicubic','edsr']].sub(b.height_m,axis=0).abs().mean())
print(a[['height_m','original','geoid_m']].describe())
strict=a[a.terrain_flag==0]
rows=[]
for method in ['original','bicubic','edsr']:
    err=strict[method].astype(float)-strict.height_m
    rows.append([method,len(err),err.abs().mean(),np.sqrt((err**2).mean()),err.mean()])
result=pd.DataFrame(rows,columns=['method','n','mae_m','rmse_m','bias_m'])
result.to_csv(D/'atl08_strict.csv',index=False)
print(result)
