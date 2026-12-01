import geopandas as gpd
import pandas as pd
from shapely.geometry import Point
from model_integration.common import OUT, reaches, write_json
from .glofas_static import RoutingGrid

def diagnose():
    grid = RoutingGrid()
    network = reaches(["source_segment_id","geometry","NEXT_DOWN","length_m","drainage_area_km2"]).set_index("source_segment_id").to_crs(32645)
    cells = pd.read_parquet(OUT/"modeled_daily_flow.parquet").groupby("basin_id")[["grid_latitude","grid_longitude"]].first()
    flows = pd.read_csv(OUT/"modeled_flow_summary.csv").set_index("basin_id")
    def route(start):
        route_distances = {}
        dist = 0.
        while start in network.index and start not in route_distances:
            route_distances[start] = dist
            row = network.loc[start]
            dist += row.length_m
            start = int(row.NEXT_DOWN)
        return route_distances
    report=[]
    for a in pd.read_csv(OUT/"basin_anchors.csv").itertuples():
        cell=cells.loc[a.basin_id]
        pt=gpd.GeoSeries([Point(cell.grid_longitude,cell.grid_latitude)],crs=4326).to_crs(32645).iloc[0]
        idx=network.sindex.nearest(pt,return_all=False)[1,0]
        nearest=int(network.index[idx])
        downstream=route(nearest)
        anchor_path=route(a.gauge_reach_id)
        distance=downstream.get(a.gauge_reach_id,anchor_path.get(nearest))
        area=network.iloc[idx].drainage_area_km2/a.gauge_source_area_km2
        ratio=flows.loc[a.basin_id,"mean_ratio_to_hydrorivers"]
        same=a.outlet_reach_id in downstream
        native=grid.trace(cell.grid_latitude,cell.grid_longitude,network.loc[a.outlet_reach_id,"geometry"])
        native_ratio=native["native_upstream_area_km2"]/a.gauge_source_area_km2
        confidence="rejected" if not same or not .2<=ratio<=5 else "low"
        if same and distance is not None and distance<10000 and .8<=area<=1.25 and .7<=ratio<=1.4:
            confidence="high"
        if not .5 <= native_ratio <= 2 or native["native_route_to_outlet_reach_distance_m"]>10000:
            confidence="rejected"
        elif confidence=="high" and not .8<=native_ratio<=1.25:
            confidence="low"
        report.append(dict(basin_id=a.basin_id,**cell.to_dict(),**native,native_to_gauge_area_ratio=native_ratio,nearest_reach_id=nearest,
            routed_to_outlet_id=int(next(reversed(downstream))),anchor_routing_distance_m=distance,
            upstream_area_ratio=area,mean_flow_ratio=ratio,match_confidence=confidence,usable_for_basin_prediction=False))
    write_json(OUT/"glofas_grid_diagnostic.json",dict(method="Trace native GloFAS v4 LDD to a sink or the regional window boundary. Compare native area, outlet proximity, nearest HydroRIVERS routing and modeled mean flow to gauge evidence. Reach associations are diagnostic.",source="https://confluence.ecmwf.int/display/CEMS/Auxiliary+Data",basins=report))

if __name__=="__main__":
    diagnose()
