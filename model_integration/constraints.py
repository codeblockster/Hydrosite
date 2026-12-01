"""Load reviewed exclusion geometries. Raw generic infrastructure needs a reviewed rule first."""
import geopandas as gpd
import pandas as pd
from .common import OUT, atomic, inventory, write_table

class ConstraintLayer:
    name: str
    source_url: str
    license="Verify source release and usage terms on acquisition"
    geometry_type="Polygon/MultiPolygon"
    def load(self,raw_path):
        data=gpd.read_file(raw_path)
        if data.crs is None or data.empty or not data.geom_type.isin(["Polygon","MultiPolygon"]).all():
            raise ValueError("Supply georeferenced polygon constraints")
        if "reviewed_exclusion" not in data or not pd.api.types.is_bool_dtype(data.reviewed_exclusion) or data.reviewed_exclusion.isna().any():
            raise ValueError("A reviewed boolean exclusion decision is required")
        self.geometry=data.loc[data.reviewed_exclusion].geometry
        return data
    def apply(self,reaches_gdf):
        if not hasattr(self,"geometry"):
            raise ValueError(f"Load a reviewed {self.name} layer first")
        return reaches_gdf.intersects(self.geometry.to_crs(reaches_gdf.crs).union_all())

class ProtectedAreas(ConstraintLayer):
    # TODO: obtain reviewed boundaries from DNPWC or WDPA
    name,source_url="protected_areas","https://dnpwc.gov.np/"
class TransmissionNetwork(ConstraintLayer):
    # TODO: obtain topology and approved setbacks from NEA
    name,source_url="transmission","https://nea.org.np/"
class WaterRights(ConstraintLayer):
    # TODO: obtain allocation registers from WECS
    name,source_url="water_rights","https://wecs.gov.np/"
class EnvironmentalFlows(ConstraintLayer):
    # TODO: obtain reach-specific minimum flows from DoED
    name,source_url="environmental_flows","https://doed.gov.np/"
class SiteGeology(ConstraintLayer):
    # TODO: obtain reviewed hazard maps from DMG
    name,source_url="site_geology","https://dmgnepal.gov.np/"
class LandCover(ConstraintLayer):
    # TODO: obtain ESA WorldCover classifications and reviewed exclusion policy
    name,source_url="land_cover","https://esa-worldcover.org/en/data-access"

def compute_constraint_flags(reaches_parquet,constraint_layers):
    if not constraint_layers: return pd.DataFrame()
    r=gpd.read_parquet(reaches_parquet)
    flags=r[["source_segment_id","basin_id"]].copy()
    for layer in constraint_layers:
        flags[layer.name]=layer.apply(r)
    constrained=flags[[layer.name for layer in constraint_layers]].any(axis=1)
    counts=flags.loc[constrained & r.in_nepal].groupby("basin_id").size()
    inv=inventory()
    inv["constrained_reach_count"]=inv.basin_id.map(counts).fillna(0).astype(int)
    write_table(OUT/"constraint_flags.parquet",flags)
    with atomic(OUT/"basin_inventory.csv") as path: inv.to_csv(path,index=False)
    return flags

if __name__=="__main__":
    print("Supply reviewed constraint layers to compute_constraint_flags().")
