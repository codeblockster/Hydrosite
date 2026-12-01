from functools import lru_cache
import geopandas as gpd
from shapely.geometry import box,Point
from .data_loader import rivers

def viewport(bounds,basin,order):
    r=rivers()
    part=r.iloc[r.sindex.query(box(*bounds),predicate="intersects")]
    if basin:part=part[part.basin_id==basin]
    return part[part.ORD_STRA>=order].sort_values(["ORD_STRA","source_segment_id"],ascending=[False,True])

@lru_cache
def projected(): return rivers().to_crs(32645)

def nearest(lat,lon):
    pt=gpd.GeoSeries([Point(lon,lat)],crs=4326).to_crs(32645).iloc[0]
    match,distance=projected().sindex.nearest(pt,return_all=False,return_distance=True)
    return rivers().iloc[match[1,0]],float(distance[0])
