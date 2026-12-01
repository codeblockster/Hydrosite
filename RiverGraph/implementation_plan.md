# Implementation Plan - HDX SHP GATv2 Hydropower Feasibility Pipeline

Implementation of the complete vector river shapefile graph neural network pipeline described in [HDX_SHP_GATv2_Hydropower_Implementation(1).md](file:///c:/Users/kshit/Downloads/npl-watcrsl-hydro-25k-50k-sdn-wgs84-shp/HDX_SHP_GATv2_Hydropower_Implementation%281%29.md).

## User Review Required

> [!IMPORTANT]
> The dataset `npl_watcrsl_hydro_25K_50K_sdn_wgs84.shp` contains 1,150,184 records with explicit `FNODE_`, `TNODE_`, `LENGTH`, `FCODE`, and `FEATURES` columns. The implementation will leverage these topological attributes directly for fast directed graph construction ($G=(V,E)$).

> [!NOTE]
> The script will be designed to work both with optional full GIS packages (`geopandas`, `torch_geometric`, `rasterio`) and with a fallback mode using built-in binary SHP/DBF parsers and standard PyTorch/NumPy.

## Proposed Changes

### Hydropower Pipeline Implementation

#### [NEW] [hdx_gatv2_hydropower.py](file:///c:/Users/kshit/Downloads/npl-watcrsl-hydro-25k-50k-sdn-wgs84-shp/hdx_gatv2_hydropower.py)
A complete, executable Python module implementing:
1. **`HDXShapefileLoader`**: Reads shapefile geometries and DBF topological fields (`FNODE_`, `TNODE_`, `FEATURES`, `LENGTH`).
2. **`RiverGraphBuilder`**: Converts shapefile river reaches into a directed PyTorch graph data object with node/edge features.
3. **`RiverGATv2`**: Dynamic GATv2 PyTorch neural network model with multi-head spatial attention over upstream/downstream reaches.
4. **`MultimodalHydropowerModel`**: Fuses GNN river embeddings with DEM terrain raster features.
5. **`HydropowerFeasibilityCalculator`**: Calculates gross head $H = Z_{\text{upstream}} - Z_{\text{downstream}}$ and theoretical power $P = \eta \rho g Q H$.
6. **Command-line Interface (CLI)**: Allows running data extraction, graph building, model training/inference, and hydropower ranking.

---

## Verification Plan

### Automated Tests
- Execute `python hdx_gatv2_hydropower.py --inspect` to verify dataset topology parsing.
- Run `python hdx_gatv2_hydropower.py --run-pipeline` to verify graph generation, GATv2 model forward pass, and hydropower head calculation.

### Manual Verification
- Check generated output predictions and graph summary metrics.
