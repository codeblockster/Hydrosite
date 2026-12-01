"""Read the GloFAS v4 routing grid over Nepal and its downstream outlets."""
import h5py
import numpy as np
from pyproj import Geod
from shapely.geometry import LineString, Point
from nepal_data.acquire import Acquisition, RAW

FILES = {
    "uparea": ("version=2&modificationDate=1668604690076", 86495717),
    "ldd": ("version=1&modificationDate=1669994937993", 21695538),
}

def acquire():
    acquisition = Acquisition()
    for variable, (query, size) in FILES.items():
        name = f"{variable}_glofas_v4_0.nc"
        url = f"https://confluence.ecmwf.int/download/attachments/242067380/{name}?{query}&api=v2"
        acquisition.download("glofas_static/"+name, url, "Copernicus CEMS auxiliary data; see publisher terms", "GloFAS v4.0", size)

def read_region(variable):
    path = RAW / "glofas_static" / f"{variable}_glofas_v4_0.nc"
    with h5py.File(path) as data:
        lat = data["latitude" if "latitude" in data else "lat"][:]
        lon = data["longitude" if "longitude" in data else "lon"][:]
        rows = np.flatnonzero((lat >= 24) & (lat <= 32))
        cols = np.flatnonzero((lon >= 78) & (lon <= 90))
        grid = data[variable][rows[0]:rows[-1]+1, cols[0]:cols[-1]+1]
        if variable == "uparea" and data[variable].attrs["units"] not in (b"m2","m2"):
            raise ValueError("Unexpected upstream area units")
    return lat[rows], lon[cols], grid

class RoutingGrid:
    def __init__(self):
        self.lat, self.lon, self.area = read_region("uparea")
        lat, lon, self.direction = read_region("ldd")
        if not (np.allclose(self.lat,lat) and np.allclose(self.lon,lon)):
            raise ValueError("Static grids differ")
        self.north = int(np.sign(self.lat[1]-self.lat[0]))
        self.east = int(np.sign(self.lon[1]-self.lon[0]))

    def trace(self, latitude, longitude, outlet_geometry):
        row = int(abs(self.lat-latitude).argmin())
        col = int(abs(self.lon-longitude).argmin())
        if max(abs(self.lat[row]-latitude),abs(self.lon[col]-longitude)) > .001:
            raise ValueError("Returned coordinate differs from native cell centre")
        upstream = float(self.area[row,col])/1e6
        if upstream <= 0:
            raise ValueError("No native upstream area for cell")
        path, seen = [], set()
        while 0 <= row < len(self.lat) and 0 <= col < len(self.lon):
            if (row,col) in seen:
                raise ValueError("Cycle in native routing grid")
            seen.add((row,col))
            path.append((float(self.lon[col]),float(self.lat[row])))
            code = int(self.direction[row,col])
            if code not in (1,2,3,4,6,7,8,9):
                break
            row += ((code-1)//3-1)*self.north
            col += ((code-1)%3-1)*self.east
        line = LineString(path) if len(path)>1 else Point(path[0])
        # Both geometries transformed into the same projected CRS for comparison.
        from pyproj import Transformer
        from shapely.ops import transform
        projected = transform(Transformer.from_crs(4326,32645,always_xy=True).transform,line)
        return dict(native_upstream_area_km2=upstream, native_trace_lonlat=path,
                    native_trace_length_km=abs(Geod(ellps="WGS84").geometry_length(line))/1000,
                    native_route_to_outlet_reach_distance_m=projected.distance(outlet_geometry))

if __name__ == "__main__":
    acquire()
