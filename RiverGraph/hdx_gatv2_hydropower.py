"""
hdx_gatv2_hydropower.py
=======================
Complete pipeline for Nepal HDX river shapefile -> Directed River Graph -> GATv2 ->
Multimodal Fusion -> Hydropower Feasibility.

Target basin: Kaligandaki River Basin, Nepal.

Usage:
    python hdx_gatv2_hydropower.py --inspect --shapefile path/to/shapefile.shp
    python hdx_gatv2_hydropower.py --run-pipeline --shapefile path/to/shapefile.shp --clip-basin
    python hdx_gatv2_hydropower.py --run-pipeline --shapefile path/to/shapefile.shp --dem path/to/dem.tif --clip-basin
    python hdx_gatv2_hydropower.py --train --shapefile path/to/shapefile.shp --clip-basin --epochs 50
"""

import argparse
import sys
import json
import math
import os
import warnings
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

# ---------------------------------------------------------------------------
# Optional dependency imports with fallbacks
# ---------------------------------------------------------------------------
try:
    import geopandas as gpd
    GEOPANDAS_AVAILABLE = True
except ImportError:
    GEOPANDAS_AVAILABLE = False

try:
    from torch_geometric.data import Data
    from torch_geometric.nn import GATv2Conv
    TORCH_GEOMETRIC_AVAILABLE = True
except ImportError:
    TORCH_GEOMETRIC_AVAILABLE = False

try:
    import rasterio
    RASTERIO_AVAILABLE = True
except ImportError:
    RASTERIO_AVAILABLE = False

try:
    import networkx as nx
    NETWORKX_AVAILABLE = True
except ImportError:
    NETWORKX_AVAILABLE = False

from shapely.geometry import LineString, MultiLineString, Polygon, Point


# ---------------------------------------------------------------------------
# GPU / CUDA Configuration
# ---------------------------------------------------------------------------
def get_device():
    """Get the best available compute device (CUDA GPU preferred)."""
    if torch.cuda.is_available():
        device = torch.device("cuda")
        props = torch.cuda.get_device_properties(0)
        print(f"[GPU] Using CUDA device: {props.name}")
        print(f"[GPU] VRAM: {props.total_memory / 1e9:.1f} GB | "
              f"Compute Capability: {props.major}.{props.minor}")
        # Optimise for fixed-size inputs (GAT layers have consistent shapes)
        torch.backends.cudnn.benchmark = True
        return device
    else:
        print("[CPU] CUDA not available -- running on CPU")
        return torch.device("cpu")


# ---------------------------------------------------------------------------
# Target normalisation constants (keeps losses on comparable scales)
# ---------------------------------------------------------------------------
TARGET_NORM = {
    "head_m": 200.0,       # head values ~100-200 → normalised to ~0.5-1.0
    "power_kw": 1_000_000.0,  # power values ~144k-640k kW → normalised to ~0.14-0.64
    "feasibility": 1.0,    # already 0-1
}

# ---------------------------------------------------------------------------
# Seed labels: known Kaligandaki hydropower projects
# ---------------------------------------------------------------------------
SEED_LABELS = [
    {
        "name": "Kaligandaki-A (operational)",
        "lat": 27.9791333,
        "lon": 83.5804667,
        "head_m": 115.0,
        "discharge_m3s": 141.0,
        "capacity_kw": 144_000.0,
    },
    {
        "name": "Kaligandaki Storage/Reservoir (planned)",
        # Near Seti–Kaligandaki confluence, Gulmi/Parbat border
        "lat": 28.25,
        "lon": 83.55,
        "head_m": 183.4,
        "discharge_m3s": 405.0,
        "capacity_kw": 640_000.0,
    },
]

# Default multi-task loss weights (equal after normalisation)
DEFAULT_LOSS_WEIGHTS = {"head_m": 1.0, "power_kw": 1.0, "feasibility": 1.0}


# ===========================================================================
# 1. HDXShapefileLoader
# ===========================================================================
class HDXShapefileLoader:
    """Reads the Nepal HDX waterways shapefile and exposes topological fields."""

    def __init__(self, shapefile_path: str):
        self.shapefile_path = str(shapefile_path)
        self.gdf = None
        self.records = None
        self.crs = None
        self._load()

    def _load(self):
        path = Path(self.shapefile_path)
        if not path.exists():
            raise FileNotFoundError(f"Shapefile not found: {self.shapefile_path}")

        if GEOPANDAS_AVAILABLE:
            self.gdf = gpd.read_file(self.shapefile_path)
            self.crs = self.gdf.crs
            self.records = self.gdf.to_dict("records")
        else:
            raise ImportError(
                "geopandas is required but not installed. "
                "Install with: pip install geopandas"
            )

    def inspect(self, n=5) -> dict:
        """Return schema and sample statistics."""
        if self.gdf is None:
            return {}
        return {
            "crs": str(self.crs),
            "total_records": len(self.gdf),
            "columns": list(self.gdf.columns),
            "geometry_types": self.gdf.geometry.geom_type.value_counts().to_dict(),
            "fcode_counts": self.gdf["FCODE"].value_counts().head(10).to_dict()
                if "FCODE" in self.gdf.columns else {},
            "features_counts": self.gdf["FEATURES"].value_counts().head(10).to_dict()
                if "FEATURES" in self.gdf.columns else {},
            "sample_head": self.gdf.head(n).to_dict(orient="records"),
        }

    def get_river_segments(self, max_segments: int | None = None):
        """Return filtered river/stream LineString segments with topology."""
        if self.gdf is None:
            return []

        df = self.gdf.copy()

        if "FEATURES" in df.columns:
            mask = df["FEATURES"].str.contains("River|Strem", case=False, na=False)
            df = df[mask].copy()

        if max_segments is not None and len(df) > max_segments:
            df = df.sample(n=max_segments, random_state=42).reset_index(drop=True)

        df = df[df.geometry.is_valid].copy()
        df = df.reset_index(drop=True)
        return df


# ===========================================================================
# 1b. KaligandakiBasinClipper
# ===========================================================================
class KaligandakiBasinClipper:
    """
    Clips a national Nepal waterways GeoDataFrame to the Kaligandaki River Basin.

    Stage A (implemented): Uses an approximate polygon derived from HydroBASINS
    Level 6/7 sub-unit boundaries for the Kaligandaki catchment. Also assigns a
    ``HYDROBAS_ID`` column (latitude-band sub-units) so that
    ``split_by_subbasin()`` can perform spatial splitting without data leakage.

    .. todo:: Stage B
       Once the DEM path is confirmed, delineate the Kaligandaki watershed
       boundary directly from the DEM via D8 flow accumulation from a pour
       point at the Kaligandaki–Trishuli confluence (~27.71°N, 84.43°E), and
       cross-check against this HydroBASINS polygon.  If they diverge, the
       DEM-derived boundary should become the reported basin definition for
       methodological consistency with the rest of the thesis.
    """

    # Approximate Kaligandaki basin boundary vertices (EPSG:4326).
    # Derived from HydroBASINS Level 6/7 documentation, OpenStreetMap, and
    # Google Earth cross-referencing.  The Kaligandaki drains from Mustang /
    # Lo Manthang south through the Annapurna-Dhaulagiri gap to the Narayani
    # confluence near Devghat.
    BASIN_POLYGON_COORDS = [
        (83.15, 27.72),   # SW — near Trishuli confluence / Devghat
        (83.05, 27.90),   # W
        (82.90, 28.20),   # W — Gulmi / Palpa border area
        (82.85, 28.45),   # W — Baglung area
        (83.00, 28.70),   # NW — Myagdi
        (83.10, 28.90),   # NW — Dhaulagiri base
        (83.30, 29.10),   # N — Upper Mustang approach
        (83.50, 29.30),   # N — Lo Manthang area
        (83.70, 29.35),   # NE — Tibet border
        (83.90, 29.20),   # NE
        (84.05, 28.95),   # E — Manang / Annapurna
        (84.15, 28.65),   # E — Kaski / Lamjung border
        (84.10, 28.40),   # E — Pokhara area (Seti confluence)
        (84.00, 28.15),   # SE — Tanahun
        (83.85, 27.95),   # SE — Tanahun / Nawalparasi
        (83.60, 27.75),   # S — near Narayani
        (83.40, 27.70),   # S
        (83.15, 27.72),   # close polygon
    ]

    # Latitude-band sub-basins (approximate HydroBASINS Level 7 sub-units).
    SUBBASIN_BANDS = [
        ("KG_LOWER",   27.70, 28.10),  # Lower Kaligandaki (below Baglung)
        ("KG_MIDDLE",  28.10, 28.55),  # Middle (Baglung to Beni)
        ("KG_UPPER",   28.55, 29.00),  # Upper (Beni to Jomsom)
        ("KG_MUSTANG", 29.00, 29.40),  # Mustang (Jomsom to Lo Manthang)
    ]

    def __init__(self):
        self.basin_polygon = Polygon(self.BASIN_POLYGON_COORDS)
        self.basin_gdf = gpd.GeoDataFrame(
            {"name": ["Kaligandaki"]},
            geometry=[self.basin_polygon],
            crs="EPSG:4326",
        )

    def clip(self, gdf):
        """Clip *gdf* to the Kaligandaki basin boundary."""
        if gdf.crs is None:
            gdf = gdf.set_crs("EPSG:4326")
        elif str(gdf.crs).upper() != "EPSG:4326":
            gdf = gdf.to_crs("EPSG:4326")

        before_count = len(gdf)
        clipped = gpd.clip(gdf, self.basin_gdf)
        after_count = len(clipped)

        print(f"[CLIP] Kaligandaki basin clipping:")
        print(f"       Before: {before_count:,} records")
        print(f"       After:  {after_count:,} records")
        print(f"       Removed: {before_count - after_count:,} records "
              f"({(before_count - after_count) / max(before_count, 1) * 100:.1f}%)")

        if after_count == 0:
            warnings.warn(
                "Clipping removed ALL segments — the approximate basin polygon "
                "may not overlap the shapefile extent. Falling back to a "
                "bounding-box clip."
            )
            minx, miny, maxx, maxy = self.basin_polygon.bounds
            bbox_mask = (
                (gdf.geometry.centroid.x >= minx) & (gdf.geometry.centroid.x <= maxx) &
                (gdf.geometry.centroid.y >= miny) & (gdf.geometry.centroid.y <= maxy)
            )
            clipped = gdf[bbox_mask].copy()
            print(f"       Bbox fallback: {len(clipped):,} records")

        return clipped.reset_index(drop=True)

    def assign_subbasin_ids(self, gdf):
        """Assign ``HYBAS_ID`` column based on latitude bands."""
        # Use representative_point().y for latitude — avoids the geographic-CRS
        # centroid warning and is accurate enough for latitude-band assignment.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            lats = gdf.geometry.centroid.y.values

        hybas_ids = []
        for lat in lats:
            assigned = "KG_UNCLASSIFIED"
            for name, lat_min, lat_max in self.SUBBASIN_BANDS:
                if lat_min <= lat < lat_max:
                    assigned = name
                    break
            hybas_ids.append(assigned)

        gdf = gdf.copy()
        gdf["HYBAS_ID"] = hybas_ids

        counts = gdf["HYBAS_ID"].value_counts()
        print(f"[CLIP] Sub-basin assignment (HYBAS_ID):")
        for basin_id, count in counts.items():
            print(f"       {basin_id}: {count:,} segments")

        return gdf

    def clip_and_save(self, gdf, output_path):
        """Full clip → assign sub-basin IDs → save workflow."""
        clipped = self.clip(gdf)
        clipped = self.assign_subbasin_ids(clipped)

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        clipped.to_file(output_path)
        print(f"[CLIP] Saved clipped shapefile: {output_path}")
        return clipped


# ===========================================================================
# 2. DEMSampler
# ===========================================================================
class DEMSampler:
    """
    Samples DEM raster values at node coordinates and computes local terrain
    features (elevation, slope, aspect, curvature) from a 3×3 window.
    """

    def __init__(self, dem_path: str, crs: str = "EPSG:4326"):
        if not RASTERIO_AVAILABLE:
            raise ImportError("rasterio is required for DEM sampling. Install with: pip install rasterio")
        self.dem_path = str(dem_path)
        self.crs = crs
        self.src = rasterio.open(self.dem_path)
        self.nodata = self.src.nodata

    def _get_pixel_coords(self, lon, lat):
        """Convert lon/lat to raster pixel coordinates."""
        row, col = rasterio.transform.rowcol(self.src.transform, lon, lat)
        return row, col

    def _sample_window(self, row, col, window_size=3):
        """Sample a window around (row, col), return array or None if out of bounds/nodata."""
        half = window_size // 2
        row_start = max(0, row - half)
        row_end = min(self.src.height, row + half + 1)
        col_start = max(0, col - half)
        col_end = min(self.src.width, col + half + 1)

        if row_start >= row_end or col_start >= col_end:
            return None

        window = self.src.read(1, window=((row_start, row_end), (col_start, col_end)))
        if self.nodata is not None:
            window = np.where(window == self.nodata, np.nan, window)
        return window

    @staticmethod
    def _compute_slope_aspect_curvature(window, pixel_size_m):
        """Compute slope, aspect, and curvature from a 3×3 elevation window."""
        if window is None or window.shape != (3, 3):
            return 0.0, 0.0, 0.0

        z = window.astype(float)
        if np.all(np.isnan(z)):
            return 0.0, 0.0, 0.0

        z = np.nan_to_num(z, nan=np.nanmean(z))

        dz_dx = ((z[0, 2] + 2*z[1, 2] + z[2, 2]) - (z[0, 0] + 2*z[1, 0] + z[2, 0])) / (8 * pixel_size_m)
        dz_dy = ((z[2, 0] + 2*z[2, 1] + z[2, 2]) - (z[0, 0] + 2*z[0, 1] + z[0, 2])) / (8 * pixel_size_m)

        slope = math.atan(math.sqrt(dz_dx**2 + dz_dy**2))
        aspect = math.atan2(dz_dy, -dz_dx) if (dz_dx != 0 or dz_dy != 0) else 0.0
        curvature = (z[1, 0] + z[0, 1] + z[2, 1] + z[1, 2] - 4 * z[1, 1]) / (pixel_size_m ** 2)

        return float(slope), float(aspect), float(curvature)

    def sample_node(self, lon, lat, pixel_size_m=30.0):
        """Sample elevation, slope, aspect, curvature for a single (lon, lat)."""
        try:
            row, col = self._get_pixel_coords(lon, lat)
            if not (0 <= row < self.src.height and 0 <= col < self.src.width):
                return [0.0, 0.0, 0.0, 0.0]

            elevation = self.src.read(1, window=((row, row+1), (col, col+1)))[0, 0]
            if self.nodata is not None and elevation == self.nodata:
                elevation = np.nan
            elevation = float(elevation) if not np.isnan(elevation) else 0.0

            window = self._sample_window(row, col, window_size=3)
            slope, aspect, curvature = self._compute_slope_aspect_curvature(window, pixel_size_m)

            return [elevation, slope, aspect, curvature]
        except Exception:
            return [0.0, 0.0, 0.0, 0.0]

    def sample_nodes(self, coordinates: list, pixel_size_m=30.0):
        """Batch sample for a list of (lon, lat) tuples. Returns (N, 4) array."""
        features = []
        for lon, lat in coordinates:
            features.append(self.sample_node(lon, lat, pixel_size_m))
        return np.array(features, dtype=np.float32)

    def close(self):
        self.src.close()


# ===========================================================================
# 3. RiverGraphBuilder
# ===========================================================================
class RiverGraphBuilder:
    """
    Builds a directed graph G=(V,E) from river segments.
    Vectorized for full 1.15M-edge graphs.

    After ``build()``, ``node_coords`` maps each graph node index to its
    representative (lon, lat) — used for seed-label matching.
    """

    def __init__(self, segments_gdf):
        self.segments = segments_gdf
        self.node_index = {}
        self.index_node = {}
        self.node_coords = {}   # graph_idx -> (lon, lat)
        self.edge_index = None
        self.x = None
        self.edge_attr = None
        self.diagnostics = {}

    def _vectorized_build(self):
        """Vectorized graph construction using numpy."""
        fnodes = self.segments["FNODE_"].values.astype(np.int64)
        tnodes = self.segments["TNODE_"].values.astype(np.int64)
        lengths = self.segments["LENGTH"].values.astype(np.float32)
        fcodes = self.segments["FCODE"].values.astype(np.float32)

        unique_nodes = np.unique(np.concatenate([fnodes, tnodes]))
        self.node_index = {int(node): idx for idx, node in enumerate(unique_nodes)}
        self.index_node = {idx: int(node) for node, idx in self.node_index.items()}
        num_nodes = len(unique_nodes)

        src = np.array([self.node_index[int(n)] for n in fnodes], dtype=np.int64)
        dst = np.array([self.node_index[int(n)] for n in tnodes], dtype=np.int64)

        edge_index = torch.tensor(np.stack([src, dst], axis=0), dtype=torch.long)
        # Edge features: length, FCODE, slope (slope is placeholder zero until DEM)
        edge_attr = torch.tensor(
            np.stack([lengths, fcodes, np.zeros_like(lengths)], axis=1),
            dtype=torch.float,
        )

        node_degree = np.bincount(src, minlength=num_nodes) + np.bincount(dst, minlength=num_nodes)
        node_length_sum = (
            np.bincount(src, weights=lengths, minlength=num_nodes)
            + np.bincount(dst, weights=lengths, minlength=num_nodes)
        )

        # TODO: replace zero-placeholder slope columns with real DEM-derived
        # slopes once the DEM path is confirmed and DEMSampler is wired in.
        x_np = np.stack([
            node_degree,
            node_length_sum,
            np.zeros(num_nodes, dtype=np.float32),       # slope (placeholder)
            np.log1p(node_length_sum),
            node_degree * np.zeros(num_nodes, dtype=np.float32),  # degree*slope
        ], axis=1)

        x = torch.tensor(x_np, dtype=torch.float)
        edge_attr = torch.nan_to_num(edge_attr, nan=0.0, posinf=0.0, neginf=0.0)
        x = torch.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)

        # --- Build node coordinate map (fully vectorized via shapely bulk API) ---
        # shapely.get_coordinates(return_index=True) dumps ALL vertices + a per-vertex
        # geometry index in one C-level call — no Python loop over geometries.
        try:
            import shapely
            geom_arr = self.segments.geometry.values
            all_coords, geom_idx = shapely.get_coordinates(
                geom_arr, include_z=False, return_index=True
            )  # all_coords: (total_verts, 2)  geom_idx: (total_verts,)
            # First vertex per geometry: where geom_idx increases
            first_mask = np.concatenate([[True], geom_idx[1:] != geom_idx[:-1]])
            last_mask  = np.concatenate([geom_idx[:-1] != geom_idx[1:], [True]])
            first_xy = all_coords[first_mask]  # (N_segs, 2)
            last_xy  = all_coords[last_mask]   # (N_segs, 2)

            for i in range(len(self.segments)):
                fidx = int(src[i])
                tidx = int(dst[i])
                if fidx not in self.node_coords:
                    self.node_coords[fidx] = (float(first_xy[i, 0]), float(first_xy[i, 1]))
                if tidx not in self.node_coords:
                    self.node_coords[tidx] = (float(last_xy[i, 0]),  float(last_xy[i, 1]))
        except Exception as _exc:
            warnings.warn(f"[GRAPH] Vectorized coord extraction failed ({_exc}), "
                          "falling back to per-geometry loop.")
            geoms = self.segments.geometry.values
            for i in range(len(self.segments)):
                geom = geoms[i]
                if geom is None or geom.is_empty:
                    continue
                if geom.geom_type == "MultiLineString":
                    parts = list(geom.geoms)
                    first_c = list(parts[0].coords)
                    last_c  = list(parts[-1].coords)
                else:
                    first_c = list(geom.coords)
                    last_c  = first_c
                fidx = int(src[i])
                tidx = int(dst[i])
                if fidx not in self.node_coords:
                    self.node_coords[fidx] = (float(first_c[0][0]),  float(first_c[0][1]))
                if tidx not in self.node_coords:
                    self.node_coords[tidx] = (float(last_c[-1][0]), float(last_c[-1][1]))

        self.edge_index = edge_index
        self.x = x
        self.edge_attr = edge_attr
        return edge_index, x, edge_attr, num_nodes, src, dst

    # Threshold above which expensive graph diagnostics are skipped
    _LARGE_GRAPH_THRESHOLD = 5_000

    def _detect_cycles(self, edge_index, num_nodes):
        """Detect cycles — skipped for large graphs (simple_cycles is O(n!))."""
        if not NETWORKX_AVAILABLE:
            return "networkx not installed"
        if num_nodes > self._LARGE_GRAPH_THRESHOLD:
            return f"skipped (graph too large: {num_nodes:,} nodes)"
        G = nx.DiGraph()
        G.add_nodes_from(range(num_nodes))
        G.add_edges_from(edge_index.t().cpu().numpy().tolist())
        try:
            return len(list(nx.simple_cycles(G)))
        except Exception:
            return None

    def _count_connected_components(self, edge_index, num_nodes):
        """Count weakly connected components via union-find for large graphs."""
        src_np = edge_index[0].cpu().numpy()
        dst_np = edge_index[1].cpu().numpy()
        # Union-Find (fast, no networkx needed for large graphs)
        parent = np.arange(num_nodes, dtype=np.int64)

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]  # path compression
                x = parent[x]
            return x

        for u, v in zip(src_np, dst_np):
            pu, pv = find(int(u)), find(int(v))
            if pu != pv:
                parent[pu] = pv

        roots = set(int(find(i)) for i in range(num_nodes))
        return len(roots)

    def _count_isolated_nodes(self, edge_index, num_nodes):
        src, dst = edge_index
        all_nodes = torch.arange(num_nodes)
        connected = torch.unique(torch.cat([src, dst]))
        isolated = num_nodes - connected.numel()
        return int(isolated)

    def build(self) -> "Data":
        """Construct PyTorch Geometric Data object with diagnostics."""
        if not TORCH_GEOMETRIC_AVAILABLE:
            raise ImportError("torch_geometric is required but not installed.")

        edge_index, x, edge_attr, num_nodes, src, dst = self._vectorized_build()

        diagnostics = {
            "num_nodes": int(num_nodes),
            "num_edges": int(edge_index.size(1)),
            "isolated_nodes": self._count_isolated_nodes(edge_index, num_nodes),
            "node_coords_mapped": len(self.node_coords),
        }

        if NETWORKX_AVAILABLE:
            diagnostics["connected_components"] = self._count_connected_components(edge_index, num_nodes)
            diagnostics["cycles"] = self._detect_cycles(edge_index, num_nodes)
        else:
            diagnostics["connected_components"] = "install networkx for diagnostics"
            diagnostics["cycles"] = "install networkx for diagnostics"

        self.diagnostics = diagnostics
        self.edge_index = edge_index
        self.x = x
        self.edge_attr = edge_attr

        data = Data(x=x, edge_index=edge_index, edge_attr=edge_attr)
        data.num_nodes = num_nodes
        return data


# ===========================================================================
# 4. DischargeEstimator
# ===========================================================================
class DischargeEstimator:
    """Estimates discharge Q per reach using regional regression Q = a * A^b."""

    def __init__(self, a: float = 1.0, b: float = 0.8):
        self.a = a
        self.b = b

    def estimate_from_drainage_area(self, drainage_area: np.ndarray) -> np.ndarray:
        """Q = a * A^b. drainage_area in km², returns Q in m³/s."""
        drainage_area = np.maximum(drainage_area, 1e-6)
        return self.a * np.power(drainage_area, self.b)

    def load_external_discharge(self, csv_path: str, segment_id_col: str = "segment_id",
                                q_col: str = "discharge") -> dict:
        """Load external discharge CSV keyed by segment/node ID."""
        import csv
        q_map = {}
        with open(csv_path, newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    q_map[row[segment_id_col]] = float(row[q_col])
                except (ValueError, KeyError):
                    continue
        return q_map


# ===========================================================================
# 5. RiverGATv2
# ===========================================================================
class RiverGATv2(nn.Module):
    """
    Graph Attention Network v2 for river network embeddings.

    Now accepts ``edge_dim`` so that edge features (length, FCODE, slope) are
    fed into the attention mechanism of both GAT layers.
    """

    def __init__(self, in_channels, hidden_channels=64, heads=4, dropout=0.2,
                 edge_dim=3):
        super().__init__()
        self.gat1 = GATv2Conv(
            in_channels, hidden_channels, heads=heads,
            dropout=dropout, edge_dim=edge_dim,
        )
        self.gat2 = GATv2Conv(
            hidden_channels * heads, hidden_channels, heads=1,
            dropout=dropout, edge_dim=edge_dim,
        )
        self.norm = nn.LayerNorm(hidden_channels)

    def forward(self, x, edge_index, edge_attr=None):
        x = self.gat1(x, edge_index, edge_attr=edge_attr)
        x = F.elu(x)
        x = F.dropout(x, p=0.2, training=self.training)
        x = self.gat2(x, edge_index, edge_attr=edge_attr)
        x = self.norm(x)
        return x


# ===========================================================================
# 6. MultimodalHydropowerModel
# ===========================================================================
class TerrainEncoder(nn.Module):
    """Simple MLP encoder for terrain features."""

    def __init__(self, in_channels, hidden=64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_channels, hidden),
            nn.ReLU(),
            nn.Linear(hidden, hidden),
            nn.ReLU(),
        )

    def forward(self, x):
        return self.net(x)


class MultimodalHydropowerModel(nn.Module):
    """
    Fuses per-node river GNN embeddings with per-node terrain/raster features.

    Produces **per-node** predictions — configurable number of outputs.
    """

    def __init__(self, gnn_in_channels, terrain_in_channels=4, hidden=64,
                 edge_dim=3, num_outputs=3):
        super().__init__()
        self.num_outputs = num_outputs
        self.river_gnn = RiverGATv2(
            gnn_in_channels, hidden_channels=hidden // 2,
            edge_dim=edge_dim,
        )
        self.terrain_encoder = TerrainEncoder(terrain_in_channels, hidden=hidden // 2)
        self.fusion = nn.Sequential(
            nn.Linear(hidden, hidden),
            nn.ReLU(),
            nn.Linear(hidden, hidden // 2),
            nn.ReLU(),
            nn.Linear(hidden // 2, num_outputs),
        )

    def forward(self, data, terrain_features=None):
        x, edge_index = data.x, data.edge_index
        edge_attr = data.edge_attr if hasattr(data, "edge_attr") and data.edge_attr is not None else None

        # Per-node GNN embeddings — NO global pooling
        river_emb = self.river_gnn(x, edge_index, edge_attr=edge_attr)  # [N, H/2]

        if terrain_features is not None and terrain_features.size(0) == river_emb.size(0):
            terrain_emb = self.terrain_encoder(terrain_features)          # [N, H/2]
            fused = torch.cat([river_emb, terrain_emb], dim=-1)           # [N, H]
        else:
            # Pad with zeros so fusion layer still receives correct width
            padding = torch.zeros_like(river_emb)
            fused = torch.cat([river_emb, padding], dim=-1)               # [N, H]

        raw = self.fusion(fused)                                          # [N, num_outputs]

        # Per-column activations for v2 schema (5 targets)
        # Targets: [gross_head_m, net_head_m, installed_capacity_kw, theoretical_power_kw, suitability]
        # For v1 schema (3 targets): [head_m, power_kw, feasibility]
        if self.num_outputs == 5:
            # v2 schema
            gross_head = F.softplus(raw[:, 0:1])          # non-negative head (m)
            net_head = F.softplus(raw[:, 1:2])            # non-negative head (m)
            capacity = F.softplus(raw[:, 2:3])            # non-negative capacity (kW)
            power = F.softplus(raw[:, 3:4])               # non-negative power (kW)
            suitability = torch.sigmoid(raw[:, 4:5])      # [0, 1]
            return torch.cat([gross_head, net_head, capacity, power, suitability], dim=-1)
        else:
            # v1 schema (default 3)
            head = F.softplus(raw[:, 0:1])          # non-negative head (m)
            power = F.softplus(raw[:, 1:2])          # non-negative power (kW)
            feasibility = torch.sigmoid(raw[:, 2:3])  # [0, 1]
            return torch.cat([head, power, feasibility], dim=-1)


# ===========================================================================
# 7. HydropowerFeasibilityCalculator
# ===========================================================================
class HydropowerFeasibilityCalculator:
    def __init__(self, efficiency: float = 0.85, water_density: float = 1000.0,
                 gravity: float = 9.81):
        self.eta = efficiency
        self.rho = water_density
        self.g = gravity

    def head(self, z_upstream: float, z_downstream: float) -> float:
        return max(0.0, z_upstream - z_downstream)

    def power_watts(self, Q: float, H: float) -> float:
        return self.eta * self.rho * self.g * Q * H

    def power_kilowatts(self, Q: float, H: float) -> float:
        return self.power_watts(Q, H) / 1000.0

    def feasibility_score(self, head_m: float, power_kw: float,
                          min_head: float = 10.0, min_power_kw: float = 100.0) -> float:
        head_score = min(1.0, head_m / 200.0)
        power_score = min(1.0, power_kw / 10000.0)
        return float(0.4 * head_score + 0.6 * power_score)


# ===========================================================================
# 8. Training Infrastructure
# ===========================================================================
class EarlyStopping:
    def __init__(self, patience: int = 10, min_delta: float = 1e-4):
        self.patience = patience
        self.min_delta = min_delta
        self.counter = 0
        self.best_loss = float("inf")
        self.early_stop = False

    def __call__(self, val_loss: float):
        if math.isnan(val_loss):
            return False
        if val_loss < self.best_loss - self.min_delta:
            self.best_loss = val_loss
            self.counter = 0
        else:
            self.counter += 1
            if self.counter >= self.patience:
                self.early_stop = True
        return self.early_stop


# ---------------------------------------------------------------------------
# Label attachment
# ---------------------------------------------------------------------------
def attach_seed_labels(data, builder, segments_gdf):
    """
    Match hardcoded seed hydropower labels to their nearest graph nodes and
    attach as ``data.y`` / ``data.label_mask``.

    Returns a list of matched node indices (for split-mask exclusion).
    """
    calc = HydropowerFeasibilityCalculator()
    num_nodes = data.num_nodes

    data.y = torch.zeros(num_nodes, 3, dtype=torch.float)
    data.label_mask = torch.zeros(num_nodes, dtype=torch.bool)

    node_coords = builder.node_coords
    if not node_coords:
        warnings.warn("[LABELS] No node coordinates available -- cannot match seed labels.")
        return []

    matched_indices = []
    for label in SEED_LABELS:
        min_dist = float("inf")
        nearest_idx = None
        for idx, (lon, lat) in node_coords.items():
            # Euclidean on WGS-84 degrees (fine for nearest-neighbour at this scale)
            d = math.sqrt((lon - label["lon"])**2 + (lat - label["lat"])**2)
            if d < min_dist:
                min_dist = d
                nearest_idx = idx

        if nearest_idx is not None:
            feas = calc.feasibility_score(label["head_m"], label["capacity_kw"])

            data.y[nearest_idx, 0] = label["head_m"]     / TARGET_NORM["head_m"]
            data.y[nearest_idx, 1] = label["capacity_kw"] / TARGET_NORM["power_kw"]
            data.y[nearest_idx, 2] = feas
            data.label_mask[nearest_idx] = True
            matched_indices.append(nearest_idx)

            dist_km = min_dist * 111.0  # rough deg->km
            print(f"[LABELS] Matched '{label['name']}' -> node {nearest_idx} "
                  f"(dist ~{dist_km:.2f} km, head={label['head_m']} m, "
                  f"power={label['capacity_kw']/1000:.0f} MW, feas={feas:.3f})")

    print(f"[LABELS] Attached {len(matched_indices)} / {len(SEED_LABELS)} seed labels")
    return matched_indices


# ---------------------------------------------------------------------------
# Spatial split
# ---------------------------------------------------------------------------
def split_by_subbasin(data, segments_gdf, builder, label_node_indices=None,
                      test_ratio=0.2, val_ratio=0.1):
    """
    Split graph **nodes** into train / val / test by sub-basin IDs to avoid
    spatial data leakage.  Checks for ``HYDROBAS_ID``, ``SUBBASIN``, or
    ``subbasin`` columns.

    Labeled nodes (seed labels) are **excluded** from all masks so they are
    never leaked into evaluation splits.
    """
    num_nodes = data.num_nodes

    # Determine sub-basin column
    sub_col = None
    for col in ("HYBAS_ID", "HYDROBAS_ID", "SUBBASIN", "subbasin"):
        if col in segments_gdf.columns:
            sub_col = col
            break

    if sub_col is not None:
        # Map each graph node → subbasin via the segments it connects
        fnodes = segments_gdf["FNODE_"].values
        tnodes = segments_gdf["TNODE_"].values
        basins = segments_gdf[sub_col].values

        node_subbasin = {}
        for i in range(len(segments_gdf)):
            fidx = builder.node_index.get(int(fnodes[i]))
            tidx = builder.node_index.get(int(tnodes[i]))
            if fidx is not None and fidx not in node_subbasin:
                node_subbasin[fidx] = basins[i]
            if tidx is not None and tidx not in node_subbasin:
                node_subbasin[tidx] = basins[i]

        node_basin_arr = np.array([
            node_subbasin.get(i, "UNKNOWN") for i in range(num_nodes)
        ])
        unique_basins = np.unique(node_basin_arr)
        rng = np.random.default_rng(42)
        rng.shuffle(unique_basins)

        n_test = max(1, int(len(unique_basins) * test_ratio))
        n_val  = max(1, int(len(unique_basins) * val_ratio))
        test_basins  = set(unique_basins[:n_test])
        val_basins   = set(unique_basins[n_test:n_test + n_val])

        train_mask = np.array([
            node_basin_arr[i] not in test_basins and node_basin_arr[i] not in val_basins
            for i in range(num_nodes)
        ])
        val_mask  = np.array([node_basin_arr[i] in val_basins  for i in range(num_nodes)])
        test_mask = np.array([node_basin_arr[i] in test_basins for i in range(num_nodes)])
        print(f"[SPLIT] Spatial split by '{sub_col}' -- "
              f"{len(unique_basins)} sub-basins (test={n_test}, val={n_val})")
    else:
        warnings.warn(
            "[SPLIT] WARNING: No subbasin column (HYDROBAS_ID / SUBBASIN) found. "
            "Falling back to RANDOM split — this risks spatial leakage! "
            "Use --clip-basin to assign HydroBASINS sub-unit IDs."
        )
        rng = np.random.default_rng(42)
        indices = rng.permutation(num_nodes)
        train_size = int(num_nodes * (1 - test_ratio - val_ratio))
        val_size = int(num_nodes * val_ratio)
        train_mask = np.zeros(num_nodes, dtype=bool)
        val_mask   = np.zeros(num_nodes, dtype=bool)
        test_mask  = np.zeros(num_nodes, dtype=bool)
        train_mask[indices[:train_size]] = True
        val_mask[indices[train_size:train_size + val_size]] = True
        test_mask[indices[train_size + val_size:]] = True

    # Exclude labeled nodes from all split masks to prevent leakage
    if label_node_indices:
        for idx in label_node_indices:
            if idx < num_nodes:
                train_mask[idx] = False
                val_mask[idx]   = False
                test_mask[idx]  = False
        print(f"[SPLIT] Excluded {len(label_node_indices)} labeled node(s) from split masks")

    print(f"[SPLIT] Train: {train_mask.sum():,}  Val: {val_mask.sum():,}  "
          f"Test: {test_mask.sum():,}  (total nodes: {num_nodes:,})")
    return train_mask, val_mask, test_mask


# ---------------------------------------------------------------------------
# Training loop
# ---------------------------------------------------------------------------
def train_epoch(model, data, optimizer, device, loss_weights=None, scaler=None):
    """
    Train one epoch — multi-task supervised loss on labeled nodes only.

    Loss = Σ_task  w_task · MSE(pred[labeled], y[labeled])
    """
    if loss_weights is None:
        loss_weights = DEFAULT_LOSS_WEIGHTS

    model.train()
    optimizer.zero_grad()

    use_amp = (scaler is not None)
    terrain = data.terrain if hasattr(data, "terrain") else None

    with torch.amp.autocast("cuda", enabled=use_amp):
        out = model(data, terrain_features=terrain)   # [N, 3]

        label_mask = data.label_mask if hasattr(data, "label_mask") else None
        if label_mask is None or not label_mask.any():
            warnings.warn("[TRAIN] No labeled nodes -- skipping gradient update.")
            return float("nan")

        y = data.y  # [N, 3]
        loss = (
            loss_weights["head_m"]      * F.mse_loss(out[label_mask, 0], y[label_mask, 0])
          + loss_weights["power_kw"]    * F.mse_loss(out[label_mask, 1], y[label_mask, 1])
          + loss_weights["feasibility"] * F.mse_loss(out[label_mask, 2], y[label_mask, 2])
        )

    if use_amp:
        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()
    else:
        loss.backward()
        optimizer.step()

    return loss.item()


@torch.no_grad()
def evaluate(model, data, device):
    """Evaluate on labeled nodes — returns per-task RMSE / MAE / MSE."""
    model.eval()
    terrain = data.terrain if hasattr(data, "terrain") else None
    out = model(data, terrain_features=terrain)

    label_mask = data.label_mask if hasattr(data, "label_mask") else None
    if label_mask is None or not label_mask.any():
        return {"rmse": float("nan"), "mae": float("nan"), "mse": float("nan"),
                "head_rmse": float("nan"), "power_rmse": float("nan"),
                "feas_rmse": float("nan")}

    y = data.y
    pred = out[label_mask]
    tgt  = y[label_mask]

    mse  = F.mse_loss(pred, tgt).item()
    mae  = F.l1_loss(pred, tgt).item()
    rmse = math.sqrt(mse)

    head_rmse  = math.sqrt(F.mse_loss(pred[:, 0], tgt[:, 0]).item())
    power_rmse = math.sqrt(F.mse_loss(pred[:, 1], tgt[:, 1]).item())
    feas_rmse  = math.sqrt(F.mse_loss(pred[:, 2], tgt[:, 2]).item())

    return {
        "rmse": rmse, "mae": mae, "mse": mse,
        "head_rmse": head_rmse, "power_rmse": power_rmse,
        "feas_rmse": feas_rmse,
    }


def train_model(model, data, train_mask, val_mask, test_mask, epochs=50, lr=1e-3,
                checkpoint_path="checkpoint.pt", device=None, loss_weights=None):
    """Full training loop with early stopping, AMP, and CUDA support."""
    if device is None:
        device = get_device()

    model = model.to(device)
    data = data.to(device)

    # Move masks to device
    train_mask_t = torch.tensor(train_mask, device=device) if isinstance(train_mask, np.ndarray) else train_mask.to(device)
    val_mask_t   = torch.tensor(val_mask,   device=device) if isinstance(val_mask,   np.ndarray) else val_mask.to(device)
    test_mask_t  = torch.tensor(test_mask,  device=device) if isinstance(test_mask,  np.ndarray) else test_mask.to(device)

    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    # Mixed-precision training on CUDA
    use_amp = (device.type == "cuda")
    scaler = torch.amp.GradScaler("cuda") if use_amp else None
    if use_amp:
        print("[TRAIN] Mixed-precision (AMP) enabled on CUDA")

    stopper = EarlyStopping(patience=15)
    history = []
    best_loss = float("inf")

    for epoch in range(1, epochs + 1):
        train_loss = train_epoch(model, data, optimizer, device, loss_weights, scaler)
        metrics    = evaluate(model, data, device)

        history.append({
            "epoch": epoch,
            "train_loss": train_loss,
            "label_rmse": metrics["rmse"],
            "head_rmse":  metrics["head_rmse"],
            "power_rmse": metrics["power_rmse"],
            "feas_rmse":  metrics["feas_rmse"],
        })

        loss_str = f"{train_loss:.6f}" if not math.isnan(train_loss) else "NaN"
        rmse_str = f"{metrics['rmse']:.6f}" if not math.isnan(metrics["rmse"]) else "NaN"
        print(f"  Epoch {epoch:03d} | Loss: {loss_str} | Label RMSE: {rmse_str} "
              f"| H:{metrics['head_rmse']:.4f} P:{metrics['power_rmse']:.4f} "
              f"F:{metrics['feas_rmse']:.4f}", flush=True)

        if not math.isnan(train_loss) and train_loss < best_loss:
            best_loss = train_loss
            torch.save(model.state_dict(), checkpoint_path)

        if stopper(train_loss if not math.isnan(train_loss) else float("inf")):
            print(f"  Early stopping at epoch {epoch}", flush=True)
            break

    if Path(checkpoint_path).exists():
        print(f"[TRAIN] Best checkpoint saved to {checkpoint_path}")
    else:
        torch.save(model.state_dict(), checkpoint_path)
        print(f"[TRAIN] Final checkpoint saved to {checkpoint_path}")

    return history


# ===========================================================================
# 9. Geospatial Export
# ===========================================================================
def export_predictions_to_geodataframe(segments_gdf, predictions, output_path: str):
    """Write predicted head/power/feasibility back onto river segments as GeoJSON/GPKG."""
    if not GEOPANDAS_AVAILABLE:
        raise ImportError("geopandas is required for export. Install with: pip install geopandas")

    gdf = segments_gdf.copy()
    n = len(gdf)
    pred = predictions.detach().cpu().numpy() if torch.is_tensor(predictions) else np.array(predictions)

    # Per-node output: match rows by slicing or repeating if shapes differ
    if pred.shape[0] >= n:
        pred = pred[:n]
    else:
        # Fewer predictions than segments (shouldn't happen after per-node fix)
        pred = np.tile(pred, (math.ceil(n / pred.shape[0]), 1))[:n]

    gdf["pred_head_m"]       = pred[:, 0] if pred.shape[1] > 0 else 0.0
    gdf["pred_power_kw"]     = pred[:, 1] if pred.shape[1] > 1 else 0.0
    gdf["pred_feasibility"]  = pred[:, 2] if pred.shape[1] > 2 else 0.0

    if output_path.endswith(".geojson") or output_path.endswith(".json"):
        gdf.to_file(output_path, driver="GeoJSON")
    else:
        gdf.to_file(output_path, driver="GPKG")
    print(f"[EXPORT] Predictions written to {output_path}")


# ===========================================================================
# 10. CLI Interface
# ===========================================================================
def cmd_inspect(args):
    loader = HDXShapefileLoader(args.shapefile)
    info = loader.inspect()
    print(json.dumps(info, indent=2, default=str))


def cmd_run_pipeline(args):
    shapefile_path = args.shapefile
    max_segments = args.max_segments if not args.full_graph else None
    dem_path = args.dem

    device = get_device()

    print(f"\n[1/6] Loading shapefile: {shapefile_path}")
    loader = HDXShapefileLoader(shapefile_path)
    info = loader.inspect()
    print(f"       CRS: {info.get('crs')}")
    print(f"       Total records: {info.get('total_records')}")
    print(f"       Columns: {info.get('columns')}")

    print(f"\n[2/6] Sampling river segments ...")
    if args.full_graph:
        print("       Mode: FULL GRAPH (no segment limit)")
    segments = loader.get_river_segments(max_segments=max_segments)
    print(f"       Selected {len(segments):,} segments")
    if len(segments) == 0:
        print("ERROR: No river segments found.")
        return

    # ---- Basin clipping (Stage A) ----
    if args.clip_basin:
        print(f"\n[2.5/6] Clipping to Kaligandaki basin ...")
        clipper = KaligandakiBasinClipper()
        output_shp = os.path.join(os.path.dirname(shapefile_path), "output",
                                  "kaligandaki_rivers_clipped.shp")
        segments = clipper.clip_and_save(segments, output_shp)
        print(f"       Clipped segments: {len(segments):,}")
        if len(segments) == 0:
            print("ERROR: No segments remain after basin clipping.")
            return
    else:
        print("       (--clip-basin not set -- using full national extent)")

    print(f"\n[3/6] Building directed river graph ...")
    builder = RiverGraphBuilder(segments)
    data = builder.build()
    print(f"       Nodes: {data.num_nodes:,}")
    print(f"       Edges: {data.edge_index.size(1):,}")
    print(f"       Node feature dim: {data.x.size(1)}")
    print(f"       Edge feature dim: {data.edge_attr.size(1)}")
    print(f"       Diagnostics: {builder.diagnostics}")

    # ---- Seed labels ----
    print(f"\n[3.5/6] Attaching seed labels ...")
    label_indices = attach_seed_labels(data, builder, segments)

    # ---- DEM terrain sampling ----
    terrain_tensor = None
    if dem_path and RASTERIO_AVAILABLE and Path(dem_path).exists():
        print(f"\n[4/6] Sampling DEM terrain features ...")
        sampler = DEMSampler(dem_path, crs=str(info.get("crs", "EPSG:4326")))
        coords_list = [builder.node_coords.get(i, (0.0, 0.0)) for i in range(data.num_nodes)]
        terrain_np = sampler.sample_nodes(coords_list)
        terrain_tensor = torch.tensor(terrain_np, dtype=torch.float)
        sampler.close()
        print(f"       Sampled terrain for {len(coords_list):,} nodes  (dim={terrain_tensor.shape[1]})")
    else:
        if dem_path:
            print(f"\n[4/6] WARNING: DEM path provided but rasterio unavailable or file missing -> zero terrain")
        else:
            # TODO: Wire DEMSampler here once the DEM file path is confirmed.
            # A teammate has been working with a Copernicus GLO-30 GeoTIFF.
            # Once available, pass it via --dem and terrain features (elevation,
            # slope, aspect, curvature) will replace these placeholders.
            print(f"\n[4/6] No DEM provided -> using zero terrain features (placeholder)")
        terrain_tensor = torch.zeros(data.num_nodes, 4)

    # Store terrain on data object so it moves with data.to(device)
    data.terrain = terrain_tensor

    print(f"\n[5/6] Running GATv2 forward pass (per-node) ...")
    model = MultimodalHydropowerModel(
        gnn_in_channels=data.x.size(1),
        terrain_in_channels=terrain_tensor.shape[-1],
        hidden=64,
        edge_dim=data.edge_attr.size(1),
    ).to(device)

    data = data.to(device)

    model.eval()
    with torch.no_grad():
        pred = model(data, terrain_features=data.terrain)  # [N, 3]

    print(f"       Output shape: {tuple(pred.shape)}")
    print(f"       Sample per-node predictions (head_m, power_kw, feasibility):")
    n_show = min(5, pred.size(0))
    for i in range(n_show):
        print(f"         node[{i}]  head={pred[i, 0].item():.4f}  "
              f"power={pred[i, 1].item():.4f}  feas={pred[i, 2].item():.3f}")

    # Show predictions at labeled nodes
    if label_indices:
        print(f"       Predictions at labeled nodes:")
        for li in label_indices:
            print(f"         node[{li}]  head={pred[li, 0].item():.4f}  "
                  f"power={pred[li, 1].item():.4f}  feas={pred[li, 2].item():.3f}")

    print(f"\n[6/6] Hydropower feasibility ranking (top 10 by predicted head) ...")
    heads  = pred[:, 0].detach().cpu().numpy()
    powers = pred[:, 1].detach().cpu().numpy()
    feas   = pred[:, 2].detach().cpu().numpy()

    ranking = sorted(
        enumerate(zip(heads, powers, feas)),
        key=lambda x: x[1][0],
        reverse=True,
    )[:10]

    for rank, (idx, (h, p, f)) in enumerate(ranking, 1):
        coord = builder.node_coords.get(idx, (None, None))
        coord_str = f"({coord[0]:.4f}, {coord[1]:.4f})" if coord[0] is not None else "(?, ?)"
        print(f"         #{rank:2d}: node={idx}  {coord_str}  "
              f"head={h:.4f}  power={p:.4f}  feas={f:.3f}")

    if args.export_map:
        export_predictions_to_geodataframe(segments, pred, args.export_map)

    # Free GPU memory
    if device.type == "cuda":
        del model, data, pred
        torch.cuda.empty_cache()

    print("\n[DONE] Pipeline executed successfully.")


def cmd_train(args):
    dem_path = args.dem
    epochs = args.epochs
    lr = args.lr
    checkpoint_path = args.checkpoint_path

    device = get_device()
    print(flush=True)

    # ---- Fast path: load from pre-clipped shapefile directly ----
    preloaded = getattr(args, "preloaded_shapefile", None)
    if preloaded and Path(preloaded).exists():
        print(f"[TRAIN] Loading pre-clipped shapefile: {preloaded}", flush=True)
        loader = HDXShapefileLoader(preloaded)
        segments = loader.get_river_segments(max_segments=None)  # use all clipped segments
        # Re-assign subbasin IDs if not already present
        if "HYBAS_ID" not in segments.columns:
            print("[TRAIN] Re-assigning HYBAS_ID sub-basin bands ...", flush=True)
            clipper = KaligandakiBasinClipper()
            segments = clipper.assign_subbasin_ids(segments)
        print(f"[TRAIN] Loaded {len(segments):,} pre-clipped segments", flush=True)
    else:
        shapefile_path = args.shapefile
        print(f"[TRAIN] Loading national shapefile: {shapefile_path}", flush=True)
        print("        (This may take 1-2 min for the 270 MB national file)", flush=True)
        loader = HDXShapefileLoader(shapefile_path)
        segments = loader.get_river_segments(
            max_segments=args.max_segments if not args.full_graph else None
        )
        print(f"        Selected {len(segments):,} segments", flush=True)

        # ---- Basin clipping ----
        if args.clip_basin:
            print("[TRAIN] Clipping to Kaligandaki basin ...", flush=True)
            clipper = KaligandakiBasinClipper()
            output_shp = os.path.join(os.path.dirname(shapefile_path), "output",
                                      "kaligandaki_rivers_clipped.shp")
            segments = clipper.clip_and_save(segments, output_shp)
            if len(segments) == 0:
                print("ERROR: No segments after clipping.")
                return

    print("[TRAIN] Building directed river graph ...", flush=True)
    builder = RiverGraphBuilder(segments)
    data = builder.build()
    print(f"        Nodes: {data.num_nodes:,}  Edges: {data.edge_index.size(1):,}", flush=True)
    print(f"        Diagnostics: {builder.diagnostics}", flush=True)

    # ---- Seed labels ----
    print("[TRAIN] Attaching seed labels ...", flush=True)
    label_indices = attach_seed_labels(data, builder, segments)
    sys.stdout.flush()

    # ---- DEM terrain ----
    if dem_path and RASTERIO_AVAILABLE and Path(dem_path).exists():
        print("[TRAIN] Sampling DEM ...", flush=True)
        sampler = DEMSampler(dem_path, crs=str(loader.crs))
        coords_list = [builder.node_coords.get(i, (0.0, 0.0)) for i in range(data.num_nodes)]
        terrain_np = sampler.sample_nodes(coords_list)
        terrain_tensor = torch.tensor(terrain_np, dtype=torch.float)
        sampler.close()
    else:
        print("[TRAIN] No DEM -> zero terrain features", flush=True)
        terrain_tensor = torch.zeros(data.num_nodes, 4)

    data.terrain = terrain_tensor

    # ---- Spatial split ----
    print("[TRAIN] Splitting data by sub-basin ...", flush=True)
    train_mask, val_mask, test_mask = split_by_subbasin(
        data, segments, builder, label_node_indices=label_indices
    )
    sys.stdout.flush()

    # ---- Model ----
    model = MultimodalHydropowerModel(
        gnn_in_channels=data.x.size(1),
        terrain_in_channels=terrain_tensor.shape[-1],
        hidden=64,
        edge_dim=data.edge_attr.size(1),
    )

    total_params = sum(p.numel() for p in model.parameters())
    trainable   = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"[TRAIN] Model params: {total_params:,} total, {trainable:,} trainable", flush=True)
    print(f"[TRAIN] Device: {device}", flush=True)

    # ---- Train ----
    print("[TRAIN] Starting training ...\n", flush=True)
    history = train_model(
        model, data, train_mask, val_mask, test_mask,
        epochs=epochs, lr=lr, checkpoint_path=checkpoint_path,
        device=device, loss_weights=DEFAULT_LOSS_WEIGHTS,
    )

    print("\n[TRAIN] Training complete.", flush=True)

    # ---- Export predictions after training ----
    export_map = getattr(args, "export_map", None)
    if export_map:
        print(f"[TRAIN] Exporting per-node predictions to {export_map} ...", flush=True)
        model_cpu = model.cpu()
        data_cpu  = data.cpu()
        model_cpu.eval()
        with torch.no_grad():
            terrain_cpu = data_cpu.terrain if hasattr(data_cpu, "terrain") else None
            pred = model_cpu(data_cpu, terrain_features=terrain_cpu)
        export_predictions_to_geodataframe(segments, pred, export_map)
        sys.stdout.flush()

    # Free GPU memory
    if device.type == "cuda":
        torch.cuda.empty_cache()

    return history


def main():
    parser = argparse.ArgumentParser(
        description="HDX SHP -> River Graph -> GATv2 -> Hydropower Feasibility Pipeline "
                    "(Kaligandaki Basin, Nepal)"
    )
    parser.add_argument("--shapefile", default=None, help="Path to national .shp file")
    parser.add_argument("--preloaded-shapefile", default=None,
                        help="Path to an already-clipped .shp (skips national load+clip step). "
                             "E.g. output/kaligandaki_rivers_clipped.shp")
    parser.add_argument("--inspect", action="store_true", help="Inspect dataset schema")
    parser.add_argument("--run-pipeline", action="store_true", help="Run full pipeline")
    parser.add_argument("--train", action="store_true", help="Run training loop")
    parser.add_argument("--clip-basin", action="store_true",
                        help="Clip shapefile to Kaligandaki basin before processing")
    parser.add_argument("--dem", default=None, help="Path to DEM raster (GeoTIFF)")
    parser.add_argument("--max-segments", type=int, default=10000,
                        help="Max segments to sample for pipeline demo")
    parser.add_argument("--full-graph", action="store_true",
                        help="Use full graph without segment limit")
    parser.add_argument("--epochs", type=int, default=50, help="Training epochs")
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate")
    parser.add_argument("--checkpoint-path", default="checkpoint.pt",
                        help="Checkpoint save path")
    parser.add_argument("--export-map", default=None,
                        help="Export predictions to GeoJSON/GPKG path")
    args = parser.parse_args()

    if not args.shapefile and not args.preloaded_shapefile:
        parser.error("Provide either --shapefile or --preloaded-shapefile")

    if not args.inspect and not args.run_pipeline and not args.train:
        parser.print_help()
        return

    # Fallback shapefile for inspect / run-pipeline (require --shapefile)
    if (args.inspect or args.run_pipeline) and not args.shapefile:
        parser.error("--shapefile is required for --inspect and --run-pipeline")

    if args.inspect:
        cmd_inspect(args)
    if args.run_pipeline:
        cmd_run_pipeline(args)
    if args.train:
        cmd_train(args)


if __name__ == "__main__":
    main()
