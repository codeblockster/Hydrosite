from pathlib import Path
import geopandas as g, shapely as sh, json, rasterio, torch
D=Path(__file__).resolve().parent
a=g.read_file('data/nepal/raw/hydrobasins/hybas_as_lev12_v1c.shp',bbox=(84,26,91,32))
ids={4120863950}
while True:
 new=ids|set(a.loc[a.NEXT_DOWN.isin(ids),'HYBAS_ID'])
 if new==ids:break
 ids=new
a=a[a.HYBAS_ID.isin(ids)]
full=a.geometry.union_all()
nepal=full.intersection(g.read_file('data/nepal/raw/boundary/nepal.geojson').to_crs(4326).geometry.union_all())
def save(key,geom):
 print(key,geom.geom_type,geom.bounds,geom.is_valid,g.GeoSeries([geom],crs=4326).to_crs(6933).area.iloc[0]/1e6)
 g.GeoDataFrame(dict(name=[key]),geometry=[geom],crs=4326).to_file(D/(key+'.geojson'))
save('arun-full',full)
save('arun-nepal',nepal)
print(len(ids),a.SUB_AREA.sum())
c=torch.load('research/kali/heldout_model/edsr.pt',weights_only=True,map_location='cpu')
cover=[]
for p in Path('data/nepal/raw/dem').glob('*.tif'):
 with rasterio.open(p) as f:
  if nepal.intersects(sh.box(*f.bounds)):
   print(p.name,c['tiles'].get(p.name));cover.append(sh.box(*f.bounds))
print(nepal.difference(sh.union_all(cover)).area)
