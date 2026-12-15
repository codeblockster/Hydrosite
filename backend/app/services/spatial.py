import json
from functools import lru_cache

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point, box

from ..config import OUT
from .data_loader import rivers


def viewport(bounds, basin, order):
    reaches = rivers()
    part = reaches.iloc[reaches.sindex.query(box(*bounds), predicate="intersects")]
    if basin:
        part = part[part.basin_id == basin]
    return part[part.ORD_STRA >= order].sort_values(
        ["ORD_STRA", "source_segment_id"], ascending=[False, True]
    )


@lru_cache
def projected():
    return rivers().to_crs(32645)


def nearest(lat, lon):
    point = gpd.GeoSeries([Point(lon, lat)], crs=4326).to_crs(32645).iloc[0]
    match, distance = projected().sindex.nearest(
        point, return_all=False, return_distance=True
    )
    row = rivers().iloc[match[1, 0]]
    flags = None
    path = OUT / "constraint_flags.parquet"
    if path.exists():
        table = pd.read_parquet(path).set_index("source_segment_id")
        if row.source_segment_id in table.index:
            flags = json.loads(table.loc[row.source_segment_id].drop("basin_id").to_json())
    return row, float(distance[0]), flags
