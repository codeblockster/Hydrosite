# Implementing an HDX SHP Dataset for Hydropower Feasibility

## 1. Overview

For a hydropower-feasibility project, the HDX `.shp` file should not be treated as an image that is directly fed into a neural network. It is better to use it as the vector representation of the river network, convert that network into a graph, and combine the resulting graph features with DEM-derived terrain information.

A suitable overall pipeline is:

```text
HDX River SHP
      |
      v
Clean / Reproject
      |
      v
River Network Graph
G = (V, E)
      |
      +----------------------+
      |                      |
      v                      v
Node/edge features     River connectivity
      |                      |
      +----------+-----------+
                 |
                 v
             River GNN
              (GATv2)
                 |
                 v
          River-aware features
                 |
                 |
DEM --> Terrain features ------+
                                |
                                v
                         Multimodal Fusion
                                |
                                v
                       Prediction / DEM
                       Reconstruction
                                |
                                v
                    Hydropower Feasibility
```

The Nepal HDX waterways dataset is an OpenStreetMap-derived vector dataset. Depending on the resource, attributes can include fields such as `name`, `waterway`, `width`, and `source`.

---

## 2. Load the HDX Shapefile

If the downloaded HDX archive contains:

```text
nepal_waterways/
    waterways.shp
    waterways.shx
    waterways.dbf
    waterways.prj
```

it can be loaded using GeoPandas:

```python
import geopandas as gpd

rivers = gpd.read_file("data/hdx/waterways.shp")

print(rivers.head())
print(rivers.columns)
print(rivers.crs)
print(rivers.geometry.geom_type.value_counts())
```

The first step should be to inspect the available attributes rather than assuming the schema.

---

## 3. Reproject the River Data

For distance, length, and spatial calculations, use a projected CRS suitable for Nepal instead of performing calculations directly in latitude/longitude.

For example:

```python
rivers = rivers.to_crs("EPSG:32645")
```

Then calculate river-segment length:

```python
rivers["length_m"] = rivers.geometry.length
```

The resulting `length_m` is expressed in metres.

The exact CRS should ultimately be selected based on the geographic extent of the study area and the spatial reference of the other datasets.

---

## 4. Filter the HDX Waterways

The HDX waterways data may contain different types of water features. Inspect the `waterway` attribute first:

```python
print(rivers["waterway"].value_counts())
```

For hydropower analysis, it may initially be useful to focus on major rivers and streams:

```python
rivers = rivers[
    rivers["waterway"].isin(["river", "stream"])
].copy()
```

However, this filter should only be applied after inspecting the actual HDX dataset because the available values may differ.

---

## 5. Convert the SHP into a Graph

This is the step that makes the HDX data useful for a Graph Neural Network.

Represent the river network as:

\[
G=(V,E)
\]

where:

- \(V\) represents river reaches or river segments.
- \(E\) represents connectivity between river reaches.

A useful representation is to make each meaningful river segment a node:

```text
                Reach 4
                   |
                   v
Reach 1 ------> Reach 2 ------> Reach 5
                   |
                   v
                Reach 3
```

Thus:

\[
V=\{v_1,v_2,v_3,v_4,v_5\}
\]

and edges represent upstream/downstream connectivity.

For this application, representing each river segment as a node is generally more meaningful than creating a node for every coordinate vertex in the shapefile.

---

## 6. Extract DEM Information for Each River Segment

The most important integration is between the HDX river network and the DEM.

For every river segment, sample the DEM and calculate terrain-related features.

For example:

```text
HDX river segment
       |
       v
DEM sampling
       |
       v
Elevation:
  upstream = 1850 m
  downstream = 1760 m

Elevation drop = 90 m
Length = 4.2 km
Slope = 0.021
```

Possible node features include:

\[
X_v =
[
z_{mean},
z_{min},
z_{max},
slope,
aspect,
curvature,
flowacc,
drainagearea,
length,
width
]
\]

where:

- \(z_{mean}\) = mean elevation
- \(z_{min}\) = minimum elevation
- \(z_{max}\) = maximum elevation
- `slope` = terrain or river slope
- `flowacc` = flow accumulation
- `drainagearea` = contributing area
- `length` = river-segment length
- `width` = mapped river width, when available

Additional remote-sensing features such as PALSAR-derived variables can also be included if they are part of the final architecture.

---

## 7. Use a Directed River Graph

Rivers have a natural direction:

\[
\text{upstream} \rightarrow \text{downstream}
\]

Therefore, the graph should ideally preserve this direction:

```text
A ------> B
```

rather than treating the connection only as an undirected relationship.

This allows the model to learn upstream/downstream relationships. River-network GNN research, such as HydroNets, demonstrates the value of explicitly incorporating river-network structure into hydrological modeling.

---

## 8. Recommended GNN Model: GATv2

For this project, **GATv2 (Graph Attention Network v2)** is a strong primary choice.

The main reason is that different upstream reaches should not necessarily have the same influence on a target river segment.

Conceptually:

```text
               Reach A
                  |
                  v
Reach B ------> Target <------ Reach C
                  |
                  v
               Reach D
```

GATv2 learns attention coefficients such as:

\[
\alpha_{uv}
\]

for different neighboring river segments.

For example, the learned relative importance could conceptually look like:

```text
Reach A -> 0.15
Reach B -> 0.52
Reach C -> 0.25
Reach D -> 0.08
```

This is more flexible than a basic GCN that applies a more uniform aggregation strategy.

---

## 9. Recommended Overall Architecture

For the multimodal hydropower-feasibility project, a suitable architecture is:

```text
             +-----------------+
             |   DEM / Raster  |
             +--------+--------+
                      |
                      v
               Terrain Encoder
                      |
                      +-------------+
                                    |
                                    v
                              Feature Fusion
                                    ^
                                    |
HDX SHP -> River Graph -> GATv2 ----+
                                    ^
                                    |
PALSAR -----------------------------+
                                    |
                                    v
                             Prediction Head
                                    |
                                    v
                           Hydropower Analysis
```

If the primary research objective is high-resolution DEM reconstruction, the architecture can instead be:

```text
Copernicus GLO-30
       |
       +----------> Raster Encoder ----+
                                       |
PALSAR 12.5 m -------------------------+
                                       v
                                Feature Fusion
                                       ^
                                       |
HDX SHP -> River Graph -> GATv2 -------+
                                       |
                                       v
                                   Decoder
                                       |
                                       v
                            Reconstructed 12.5 m DEM
                                       |
                                       v
                            Hydropower Feasibility
```

---

## 10. Where the HDX SHP Enters the Neural Network

The HDX SHP should not normally be passed directly into a CNN:

```text
SHP -> CNN
```

Instead:

```text
HDX SHP
   |
   v
River geometries
   |
   v
River segmentation
   |
   v
Graph construction
   |
   +-- Nodes
   +-- Edges
   +-- Attributes
          |
          v
        GATv2
          |
          v
   River embeddings
          |
          v
   Multimodal fusion
```

The SHP therefore acts primarily as the source of river geometry and network topology.

---

## 11. Recommended Python Technology Stack

A practical implementation can use:

| Library | Main purpose |
|---|---|
| GeoPandas | Reading and processing SHP data |
| Shapely | Geometry operations |
| Rasterio | Reading and sampling DEM rasters |
| NumPy | Numerical processing |
| PyTorch | Deep learning |
| PyTorch Geometric | Graph Neural Networks |
| NetworkX | Graph construction and debugging |

Example graph construction:

```python
import geopandas as gpd
import torch
from torch_geometric.data import Data

# 1. Load HDX
rivers = gpd.read_file("data/hdx/waterways.shp")

# 2. Project
rivers = rivers.to_crs("EPSG:32645")

# 3. Extract river features
rivers["length_m"] = rivers.geometry.length

# 4. DEM features are extracted separately using rasterio
#    e.g., elevation, slope, flow accumulation, etc.

# 5. Construct graph
x = torch.tensor(node_features, dtype=torch.float)

edge_index = torch.tensor(
    edges,
    dtype=torch.long
).t().contiguous()

graph = Data(
    x=x,
    edge_index=edge_index
)
```

A basic GATv2 implementation could be:

```python
import torch
from torch_geometric.nn import GATv2Conv

class RiverGAT(torch.nn.Module):

    def __init__(self, in_channels, hidden_channels):
        super().__init__()

        self.gat1 = GATv2Conv(
            in_channels,
            hidden_channels,
            heads=4
        )

        self.gat2 = GATv2Conv(
            hidden_channels * 4,
            hidden_channels,
            heads=1
        )

    def forward(self, x, edge_index):

        x = self.gat1(x, edge_index)
        x = torch.relu(x)

        x = self.gat2(x, edge_index)

        return x
```

---

## 12. Important Data Interpretation

The HDX dataset should not be considered ground truth for elevation, discharge, or hydropower potential.

A suitable division of roles is:

| Dataset / Component | Role |
|---|---|
| HDX SHP | River geometry and topology |
| Copernicus GLO-30 | Base DEM / terrain |
| PALSAR 12.5 m | Additional elevation/terrain information |
| HMA 8 m DEM | High-resolution reference/validation where available |
| River graph | Spatial connectivity |
| GATv2 | Learn river-network relationships |
| Multimodal fusion | Combine terrain and river information |
| DEM decoder | Reconstruct/predict target DEM, if that is the objective |
| Hydropower equations | Estimate head/power using terrain and hydrological variables |

The HDX waterways data is primarily a mapped waterways dataset, so it should be used as structured geographic information rather than as an elevation or hydropower label source.

---

## 13. Hydropower Calculation After the Model

Once the terrain/elevation information has been obtained, the gross hydraulic head can be estimated as:

\[
H = Z_{upstream}-Z_{downstream}
\]

Then hydropower can be estimated using:

\[
P=\eta\rho gQH
\]

where:

- \(P\) = power
- \(\eta\) = overall efficiency
- \(\rho\) = water density
- \(g\) = gravitational acceleration
- \(Q\) = discharge
- \(H\) = hydraulic head

The HDX river network helps identify suitable river reaches, while the DEM provides the elevation component. Discharge must come from an appropriate hydrological source or modeling approach rather than being assumed from the SHP file.

---

## 14. Recommended Implementation Sequence# Implementing an HDX SHP Dataset for Hydropower Feasibility

## 1. Overview

For a hydropower-feasibility project, the HDX `.shp` file should not be treated as an image that is directly fed into a neural network. It is better to use it as the vector representation of the river network, convert that network into a graph, and combine the resulting graph features with DEM-derived terrain information.

A suitable overall pipeline is:

```text
HDX River SHP
      |
      v
Clean / Reproject
      |
      v
River Network Graph
G = (V, E)
      |
      +----------------------+
      |                      |
      v                      v
Node/edge features     River connectivity
      |                      |
      +----------+-----------+
                 |
                 v
             River GNN
              (GATv2)
                 |
                 v
          River-aware features
                 |
                 |
DEM --> Terrain features ------+
                                |
                                v
                         Multimodal Fusion
                                |
                                v
                       Prediction / DEM
                       Reconstruction
                                |
                                v
                    Hydropower Feasibility
```

The Nepal HDX waterways dataset is an OpenStreetMap-derived vector dataset. Depending on the resource, attributes can include fields such as `name`, `waterway`, `width`, and `source`.

---

## 2. Load the HDX Shapefile

If the downloaded HDX archive contains:

```text
nepal_waterways/
    waterways.shp
    waterways.shx
    waterways.dbf
    waterways.prj
```

it can be loaded using GeoPandas:

```python
import geopandas as gpd

rivers = gpd.read_file("data/hdx/waterways.shp")

print(rivers.head())
print(rivers.columns)
print(rivers.crs)
print(rivers.geometry.geom_type.value_counts())
```

The first step should be to inspect the available attributes rather than assuming the schema.

---

## 3. Reproject the River Data

For distance, length, and spatial calculations, use a projected CRS suitable for Nepal instead of performing calculations directly in latitude/longitude.

For example:

```python
rivers = rivers.to_crs("EPSG:32645")
```

Then calculate river-segment length:

```python
rivers["length_m"] = rivers.geometry.length
```

The resulting `length_m` is expressed in metres.

The exact CRS should ultimately be selected based on the geographic extent of the study area and the spatial reference of the other datasets.

---

## 4. Filter the HDX Waterways

The HDX waterways data may contain different types of water features. Inspect the `waterway` attribute first:

```python
print(rivers["waterway"].value_counts())
```

For hydropower analysis, it may initially be useful to focus on major rivers and streams:

```python
rivers = rivers[
    rivers["waterway"].isin(["river", "stream"])
].copy()
```

However, this filter should only be applied after inspecting the actual HDX dataset because the available values may differ.

---

## 5. Convert the SHP into a Graph

This is the step that makes the HDX data useful for a Graph Neural Network.

Represent the river network as:

\[
G=(V,E)
\]

where:

- \(V\) represents river reaches or river segments.
- \(E\) represents connectivity between river reaches.

A useful representation is to make each meaningful river segment a node:

```text
                Reach 4
                   |
                   v
Reach 1 ------> Reach 2 ------> Reach 5
                   |
                   v
                Reach 3
```

Thus:

\[
V=\{v_1,v_2,v_3,v_4,v_5\}
\]

and edges represent upstream/downstream connectivity.

For this application, representing each river segment as a node is generally more meaningful than creating a node for every coordinate vertex in the shapefile.

---

## 6. Extract DEM Information for Each River Segment

The most important integration is between the HDX river network and the DEM.

For every river segment, sample the DEM and calculate terrain-related features.

For example:

```text
HDX river segment
       |
       v
DEM sampling
       |
       v
Elevation:
  upstream = 1850 m
  downstream = 1760 m

Elevation drop = 90 m
Length = 4.2 km
Slope = 0.021
```

Possible node features include:

\[
X_v =
[
z_{mean},
z_{min},
z_{max},
slope,
aspect,
curvature,
flowacc,
drainagearea,
length,
width
]
\]

where:

- \(z_{mean}\) = mean elevation
- \(z_{min}\) = minimum elevation
- \(z_{max}\) = maximum elevation
- `slope` = terrain or river slope
- `flowacc` = flow accumulation
- `drainagearea` = contributing area
- `length` = river-segment length
- `width` = mapped river width, when available

Additional remote-sensing features such as PALSAR-derived variables can also be included if they are part of the final architecture.

---

## 7. Use a Directed River Graph

Rivers have a natural direction:

\[
\text{upstream} \rightarrow \text{downstream}
\]

Therefore, the graph should ideally preserve this direction:

```text
A ------> B
```

rather than treating the connection only as an undirected relationship.

This allows the model to learn upstream/downstream relationships. River-network GNN research, such as HydroNets, demonstrates the value of explicitly incorporating river-network structure into hydrological modeling.

---

## 8. Recommended GNN Model: GATv2

For this project, **GATv2 (Graph Attention Network v2)** is a strong primary choice.

The main reason is that different upstream reaches should not necessarily have the same influence on a target river segment.

Conceptually:

```text
               Reach A
                  |
                  v
Reach B ------> Target <------ Reach C
                  |
                  v
               Reach D
```

GATv2 learns attention coefficients such as:

\[
\alpha_{uv}
\]

for different neighboring river segments.

For example, the learned relative importance could conceptually look like:

```text
Reach A -> 0.15
Reach B -> 0.52
Reach C -> 0.25
Reach D -> 0.08
```

This is more flexible than a basic GCN that applies a more uniform aggregation strategy.

---

## 9. Recommended Overall Architecture

For the multimodal hydropower-feasibility project, a suitable architecture is:

```text
             +-----------------+
             |   DEM / Raster  |
             +--------+--------+
                      |
                      v
               Terrain Encoder
                      |
                      +-------------+
                                    |
                                    v
                              Feature Fusion
                                    ^
                                    |
HDX SHP -> River Graph -> GATv2 ----+
                                    ^
                                    |
PALSAR -----------------------------+
                                    |
                                    v
                             Prediction Head
                                    |
                                    v
                           Hydropower Analysis
```

If the primary research objective is high-resolution DEM reconstruction, the architecture can instead be:

```text
Copernicus GLO-30
       |
       +----------> Raster Encoder ----+
                                       |
PALSAR 12.5 m -------------------------+
                                       v
                                Feature Fusion
                                       ^
                                       |
HDX SHP -> River Graph -> GATv2 -------+
                                       |
                                       v
                                   Decoder
                                       |
                                       v
                            Reconstructed 12.5 m DEM
                                       |
                                       v
                            Hydropower Feasibility
```

---

## 10. Where the HDX SHP Enters the Neural Network

The HDX SHP should not normally be passed directly into a CNN:

```text
SHP -> CNN
```

Instead:

```text
HDX SHP
   |
   v
River geometries
   |
   v
River segmentation
   |
   v
Graph construction
   |
   +-- Nodes
   +-- Edges
   +-- Attributes
          |
          v
        GATv2
          |
          v
   River embeddings
          |
          v
   Multimodal fusion
```

The SHP therefore acts primarily as the source of river geometry and network topology.

---

## 11. Recommended Python Technology Stack

A practical implementation can use:

| Library | Main purpose |
|---|---|
| GeoPandas | Reading and processing SHP data |
| Shapely | Geometry operations |
| Rasterio | Reading and sampling DEM rasters |
| NumPy | Numerical processing |
| PyTorch | Deep learning |
| PyTorch Geometric | Graph Neural Networks |
| NetworkX | Graph construction and debugging |

Example graph construction:

```python
import geopandas as gpd
import torch
from torch_geometric.data import Data

# 1. Load HDX
rivers = gpd.read_file("data/hdx/waterways.shp")

# 2. Project
rivers = rivers.to_crs("EPSG:32645")

# 3. Extract river features
rivers["length_m"] = rivers.geometry.length

# 4. DEM features are extracted separately using rasterio
#    e.g., elevation, slope, flow accumulation, etc.

# 5. Construct graph
x = torch.tensor(node_features, dtype=torch.float)

edge_index = torch.tensor(
    edges,
    dtype=torch.long
).t().contiguous()

graph = Data(
    x=x,
    edge_index=edge_index
)
```

A basic GATv2 implementation could be:

```python
import torch
from torch_geometric.nn import GATv2Conv

class RiverGAT(torch.nn.Module):

    def __init__(self, in_channels, hidden_channels):
        super().__init__()

        self.gat1 = GATv2Conv(
            in_channels,
            hidden_channels,
            heads=4
        )

        self.gat2 = GATv2Conv(
            hidden_channels * 4,
            hidden_channels,
            heads=1
        )

    def forward(self, x, edge_index):

        x = self.gat1(x, edge_index)
        x = torch.relu(x)

        x = self.gat2(x, edge_index)

        return x
```

---

## 12. Important Data Interpretation

The HDX dataset should not be considered ground truth for elevation, discharge, or hydropower potential.

A suitable division of roles is:

| Dataset / Component | Role |
|---|---|
| HDX SHP | River geometry and topology |
| Copernicus GLO-30 | Base DEM / terrain |
| PALSAR 12.5 m | Additional elevation/terrain information |
| HMA 8 m DEM | High-resolution reference/validation where available |
| River graph | Spatial connectivity |
| GATv2 | Learn river-network relationships |
| Multimodal fusion | Combine terrain and river information |
| DEM decoder | Reconstruct/predict target DEM, if that is the objective |
| Hydropower equations | Estimate head/power using terrain and hydrological variables |

The HDX waterways data is primarily a mapped waterways dataset, so it should be used as structured geographic information rather than as an elevation or hydropower label source.

---

## 13. Hydropower Calculation After the Model

Once the terrain/elevation information has been obtained, the gross hydraulic head can be estimated as:

\[
H = Z_{upstream}-Z_{downstream}
\]

Then hydropower can be estimated using:

\[
P=\eta\rho gQH
\]

where:

- \(P\) = power
- \(\eta\) = overall efficiency
- \(\rho\) = water density
- \(g\) = gravitational acceleration
- \(Q\) = discharge
- \(H\) = hydraulic head

The HDX river network helps identify suitable river reaches, while the DEM provides the elevation component. Discharge must come from an appropriate hydrological source or modeling approach rather than being assumed from the SHP file.

---

## 14. Recommended Implementation Sequence

For the thesis implementation, the safest sequence is:# Implementing an HDX SHP Dataset for Hydropower Feasibility

## 1. Overview

For a hydropower-feasibility project, the HDX `.shp` file should not be treated as an image that is directly fed into a neural network. It is better to use it as the vector representation of the river network, convert that network into a graph, and combine the resulting graph features with DEM-derived terrain information.

A suitable overall pipeline is:

```text
HDX River SHP
      |
      v
Clean / Reproject
      |
      v
River Network Graph
G = (V, E)
      |
      +----------------------+
      |                      |
      v                      v
Node/edge features     River connectivity
      |                      |
      +----------+-----------+
                 |
                 v
             River GNN
              (GATv2)
                 |
                 v
          River-aware features
                 |
                 |
DEM --> Terrain features ------+
                                |
                                v
                         Multimodal Fusion
                                |
                                v
                       Prediction / DEM
                       Reconstruction
                                |
                                v
                    Hydropower Feasibility
```

The Nepal HDX waterways dataset is an OpenStreetMap-derived vector dataset. Depending on the resource, attributes can include fields such as `name`, `waterway`, `width`, and `source`.

---

## 2. Load the HDX Shapefile

If the downloaded HDX archive contains:

```text
nepal_waterways/
    waterways.shp
    waterways.shx
    waterways.dbf
    waterways.prj
```

it can be loaded using GeoPandas:

```python
import geopandas as gpd

rivers = gpd.read_file("data/hdx/waterways.shp")

print(rivers.head())
print(rivers.columns)
print(rivers.crs)
print(rivers.geometry.geom_type.value_counts())
```

The first step should be to inspect the available attributes rather than assuming the schema.

---

## 3. Reproject the River Data

For distance, length, and spatial calculations, use a projected CRS suitable for Nepal instead of performing calculations directly in latitude/longitude.

For example:

```python
rivers = rivers.to_crs("EPSG:32645")
```

Then calculate river-segment length:

```python
rivers["length_m"] = rivers.geometry.length
```

The resulting `length_m` is expressed in metres.

The exact CRS should ultimately be selected based on the geographic extent of the study area and the spatial reference of the other datasets.

---

## 4. Filter the HDX Waterways

The HDX waterways data may contain different types of water features. Inspect the `waterway` attribute first:

```python
print(rivers["waterway"].value_counts())
```

For hydropower analysis, it may initially be useful to focus on major rivers and streams:

```python
rivers = rivers[
    rivers["waterway"].isin(["river", "stream"])
].copy()
```

However, this filter should only be applied after inspecting the actual HDX dataset because the available values may differ.

---

## 5. Convert the SHP into a Graph

This is the step that makes the HDX data useful for a Graph Neural Network.

Represent the river network as:

\[
G=(V,E)
\]

where:

- \(V\) represents river reaches or river segments.
- \(E\) represents connectivity between river reaches.

A useful representation is to make each meaningful river segment a node:

```text
                Reach 4
                   |
                   v
Reach 1 ------> Reach 2 ------> Reach 5
                   |
                   v
                Reach 3
```

Thus:

\[
V=\{v_1,v_2,v_3,v_4,v_5\}
\]

and edges represent upstream/downstream connectivity.

For this application, representing each river segment as a node is generally more meaningful than creating a node for every coordinate vertex in the shapefile.

---

## 6. Extract DEM Information for Each River Segment

The most important integration is between the HDX river network and the DEM.

For every river segment, sample the DEM and calculate terrain-related features.

For example:

```text
HDX river segment
       |
       v
DEM sampling
       |
       v
Elevation:
  upstream = 1850 m
  downstream = 1760 m

Elevation drop = 90 m
Length = 4.2 km
Slope = 0.021
```

Possible node features include:

\[
X_v =
[
z_{mean},
z_{min},
z_{max},
slope,
aspect,
curvature,
flowacc,
drainagearea,
length,
width
]
\]

where:

- \(z_{mean}\) = mean elevation
- \(z_{min}\) = minimum elevation
- \(z_{max}\) = maximum elevation
- `slope` = terrain or river slope
- `flowacc` = flow accumulation
- `drainagearea` = contributing area
- `length` = river-segment length
- `width` = mapped river width, when available

Additional remote-sensing features such as PALSAR-derived variables can also be included if they are part of the final architecture.

---

## 7. Use a Directed River Graph

Rivers have a natural direction:

\[
\text{upstream} \rightarrow \text{downstream}
\]

Therefore, the graph should ideally preserve this direction:

```text
A ------> B
```

rather than treating the connection only as an undirected relationship.

This allows the model to learn upstream/downstream relationships. River-network GNN research, such as HydroNets, demonstrates the value of explicitly incorporating river-network structure into hydrological modeling.

---

## 8. Recommended GNN Model: GATv2

For this project, **GATv2 (Graph Attention Network v2)** is a strong primary choice.

The main reason is that different upstream reaches should not necessarily have the same influence on a target river segment.

Conceptually:

```text
               Reach A
                  |
                  v
Reach B ------> Target <------ Reach C
                  |
                  v
               Reach D
```

GATv2 learns attention coefficients such as:

\[
\alpha_{uv}
\]

for different neighboring river segments.

For example, the learned relative importance could conceptually look like:

```text
Reach A -> 0.15
Reach B -> 0.52
Reach C -> 0.25
Reach D -> 0.08
```

This is more flexible than a basic GCN that applies a more uniform aggregation strategy.

---

## 9. Recommended Overall Architecture

For the multimodal hydropower-feasibility project, a suitable architecture is:

```text
             +-----------------+
             |   DEM / Raster  |
             +--------+--------+
                      |
                      v
               Terrain Encoder
                      |
                      +-------------+
                                    |
                                    v
                              Feature Fusion
                                    ^
                                    |
HDX SHP -> River Graph -> GATv2 ----+
                                    ^
                                    |
PALSAR -----------------------------+
                                    |
                                    v
                             Prediction Head
                                    |
                                    v
                           Hydropower Analysis
```

If the primary research objective is high-resolution DEM reconstruction, the architecture can instead be:

```text
Copernicus GLO-30
       |
       +----------> Raster Encoder ----+
                                       |
PALSAR 12.5 m -------------------------+
                                       v
                                Feature Fusion
                                       ^
                                       |
HDX SHP -> River Graph -> GATv2 -------+
                                       |
                                       v
                                   Decoder
                                       |
                                       v
                            Reconstructed 12.5 m DEM
                                       |
                                       v
                            Hydropower Feasibility
```

---

## 10. Where the HDX SHP Enters the Neural Network

The HDX SHP should not normally be passed directly into a CNN:

```text
SHP -> CNN
```

Instead:

```text
HDX SHP
   |
   v
River geometries
   |
   v
River segmentation
   |
   v
Graph construction
   |
   +-- Nodes
   +-- Edges
   +-- Attributes
          |
          v
        GATv2
          |
          v
   River embeddings
          |
          v
   Multimodal fusion
```

The SHP therefore acts primarily as the source of river geometry and network topology.

---

## 11. Recommended Python Technology Stack

A practical implementation can use:

| Library | Main purpose |
|---|---|
| GeoPandas | Reading and processing SHP data |
| Shapely | Geometry operations |
| Rasterio | Reading and sampling DEM rasters |
| NumPy | Numerical processing |
| PyTorch | Deep learning |
| PyTorch Geometric | Graph Neural Networks |
| NetworkX | Graph construction and debugging |

Example graph construction:

```python
import geopandas as gpd
import torch
from torch_geometric.data import Data

# 1. Load HDX
rivers = gpd.read_file("data/hdx/waterways.shp")

# 2. Project
rivers = rivers.to_crs("EPSG:32645")

# 3. Extract river features
rivers["length_m"] = rivers.geometry.length

# 4. DEM features are extracted separately using rasterio
#    e.g., elevation, slope, flow accumulation, etc.

# 5. Construct graph
x = torch.tensor(node_features, dtype=torch.float)

edge_index = torch.tensor(
    edges,
    dtype=torch.long
).t().contiguous()

graph = Data(
    x=x,
    edge_index=edge_index
)
```

A basic GATv2 implementation could be:

```python
import torch
from torch_geometric.nn import GATv2Conv

class RiverGAT(torch.nn.Module):

    def __init__(self, in_channels, hidden_channels):
        super().__init__()

        self.gat1 = GATv2Conv(
            in_channels,
            hidden_channels,
            heads=4
        )

        self.gat2 = GATv2Conv(
            hidden_channels * 4,
            hidden_channels,
            heads=1
        )

    def forward(self, x, edge_index):

        x = self.gat1(x, edge_index)
        x = torch.relu(x)

        x = self.gat2(x, edge_index)

        return x
```

---

## 12. Important Data Interpretation

The HDX dataset should not be considered ground truth for elevation, discharge, or hydropower potential.

A suitable division of roles is:

| Dataset / Component | Role |
|---|---|
| HDX SHP | River geometry and topology |
| Copernicus GLO-30 | Base DEM / terrain |
| PALSAR 12.5 m | Additional elevation/terrain information |
| HMA 8 m DEM | High-resolution reference/validation where available |
| River graph | Spatial connectivity |
| GATv2 | Learn river-network relationships |
| Multimodal fusion | Combine terrain and river information |
| DEM decoder | Reconstruct/predict target DEM, if that is the objective |
| Hydropower equations | Estimate head/power using terrain and hydrological variables |

The HDX waterways data is primarily a mapped waterways dataset, so it should be used as structured geographic information rather than as an elevation or hydropower label source.

---

## 13. Hydropower Calculation After the Model

Once the terrain/elevation information has been obtained, the gross hydraulic head can be estimated as:

\[
H = Z_{upstream}-Z_{downstream}
\]

Then hydropower can be estimated using:

\[
P=\eta\rho gQH
\]

where:

- \(P\) = power
- \(\eta\) = overall efficiency
- \(\rho\) = water density
- \(g\) = gravitational acceleration
- \(Q\) = discharge
- \(H\) = hydraulic head

The HDX river network helps identify suitable river reaches, while the DEM provides the elevation component. Discharge must come from an appropriate hydrological source or modeling approach rather than being assumed from the SHP file.

---

## 14. Recommended Implementation Sequence

For the thesis implementation, the safest sequence is:
# Implementing an HDX SHP Dataset for Hydropower Feasibility

## 1. Overview

For a hydropower-feasibility project, the HDX `.shp` file should not be treated as an image that is directly fed into a neural network. It is better to use it as the vector representation of the river network, convert that network into a graph, and combine the resulting graph features with DEM-derived terrain information.

A suitable overall pipeline is:

```text
HDX River SHP
      |
      v
Clean / Reproject
      |
      v
River Network Graph
G = (V, E)
      |
      +----------------------+
      |                      |
      v                      v
Node/edge features     River connectivity
      |                      |
      +----------+-----------+
                 |
                 v
             River GNN
              (GATv2)
                 |
                 v
          River-aware features
                 |
                 |
DEM --> Terrain features ------+
                                |
                                v
                         Multimodal Fusion
                                |
                                v
                       Prediction / DEM
                       Reconstruction
                                |
                                v
                    Hydropower Feasibility
```

The Nepal HDX waterways dataset is an OpenStreetMap-derived vector dataset. Depending on the resource, attributes can include fields such as `name`, `waterway`, `width`, and `source`.

---

## 2. Load the HDX Shapefile

If the downloaded HDX archive contains:

```text
nepal_waterways/
    waterways.shp
    waterways.shx
    waterways.dbf
    waterways.prj
```

it can be loaded using GeoPandas:

```python
import geopandas as gpd

rivers = gpd.read_file("data/hdx/waterways.shp")

print(rivers.head())
print(rivers.columns)
print(rivers.crs)
print(rivers.geometry.geom_type.value_counts())
```

The first step should be to inspect the available attributes rather than assuming the schema.

---

## 3. Reproject the River Data

For distance, length, and spatial calculations, use a projected CRS suitable for Nepal instead of performing calculations directly in latitude/longitude.

For example:

```python
rivers = rivers.to_crs("EPSG:32645")
```

Then calculate river-segment length:

```python
rivers["length_m"] = rivers.geometry.length
```

The resulting `length_m` is expressed in metres.

The exact CRS should ultimately be selected based on the geographic extent of the study area and the spatial reference of the other datasets.

---

## 4. Filter the HDX Waterways

The HDX waterways data may contain different types of water features. Inspect the `waterway` attribute first:

```python
print(rivers["waterway"].value_counts())
```

For hydropower analysis, it may initially be useful to focus on major rivers and streams:

```python
rivers = rivers[
    rivers["waterway"].isin(["river", "stream"])
].copy()
```

However, this filter should only be applied after inspecting the actual HDX dataset because the available values may differ.

---

## 5. Convert the SHP into a Graph

This is the step that makes the HDX data useful for a Graph Neural Network.

Represent the river network as:

\[
G=(V,E)
\]

where:

- \(V\) represents river reaches or river segments.
- \(E\) represents connectivity between river reaches.

A useful representation is to make each meaningful river segment a node:

```text
                Reach 4
                   |
                   v
Reach 1 ------> Reach 2 ------> Reach 5
                   |
                   v
                Reach 3
```

Thus:

\[
V=\{v_1,v_2,v_3,v_4,v_5\}
\]

and edges represent upstream/downstream connectivity.

For this application, representing each river segment as a node is generally more meaningful than creating a node for every coordinate vertex in the shapefile.

---

## 6. Extract DEM Information for Each River Segment

The most important integration is between the HDX river network and the DEM.

For every river segment, sample the DEM and calculate terrain-related features.

For example:

```text
HDX river segment
       |
       v
DEM sampling
       |
       v
Elevation:
  upstream = 1850 m
  downstream = 1760 m

Elevation drop = 90 m
Length = 4.2 km
Slope = 0.021
```

Possible node features include:

\[
X_v =
[
z_{mean},
z_{min},
z_{max},
slope,
aspect,
curvature,
flowacc,
drainagearea,
length,
width
]
\]

where:

- \(z_{mean}\) = mean elevation
- \(z_{min}\) = minimum elevation
- \(z_{max}\) = maximum elevation
- `slope` = terrain or river slope
- `flowacc` = flow accumulation
- `drainagearea` = contributing area
- `length` = river-segment length
- `width` = mapped river width, when available

Additional remote-sensing features such as PALSAR-derived variables can also be included if they are part of the final architecture.

---

## 7. Use a Directed River Graph

Rivers have a natural direction:

\[
\text{upstream} \rightarrow \text{downstream}
\]

Therefore, the graph should ideally preserve this direction:

```text
A ------> B
```

rather than treating the connection only as an undirected relationship.

This allows the model to learn upstream/downstream relationships. River-network GNN research, such as HydroNets, demonstrates the value of explicitly incorporating river-network structure into hydrological modeling.

---

## 8. Recommended GNN Model: GATv2

For this project, **GATv2 (Graph Attention Network v2)** is a strong primary choice.

The main reason is that different upstream reaches should not necessarily have the same influence on a target river segment.

Conceptually:

```text
               Reach A
                  |
                  v
Reach B ------> Target <------ Reach C
                  |
                  v
               Reach D
```

GATv2 learns attention coefficients such as:

\[
\alpha_{uv}
\]

for different neighboring river segments.

For example, the learned relative importance could conceptually look like:

```text
Reach A -> 0.15
Reach B -> 0.52
Reach C -> 0.25
Reach D -> 0.08
```

This is more flexible than a basic GCN that applies a more uniform aggregation strategy.

---

## 9. Recommended Overall Architecture

For the multimodal hydropower-feasibility project, a suitable architecture is:

```text
             +-----------------+
             |   DEM / Raster  |
             +--------+--------+
                      |
                      v
               Terrain Encoder
                      |
                      +-------------+
                                    |
                                    v
                              Feature Fusion
                                    ^
                                    |
HDX SHP -> River Graph -> GATv2 ----+
                                    ^
                                    |
PALSAR -----------------------------+
                                    |
                                    v
                             Prediction Head
                                    |
                                    v
                           Hydropower Analysis
```

If the primary research objective is high-resolution DEM reconstruction, the architecture can instead be:

```text
Copernicus GLO-30
       |
       +----------> Raster Encoder ----+
                                       |
PALSAR 12.5 m -------------------------+
                                       v
                                Feature Fusion
                                       ^
                                       |
HDX SHP -> River Graph -> GATv2 -------+
                                       |
                                       v
                                   Decoder
                                       |
                                       v
                            Reconstructed 12.5 m DEM
                                       |
                                       v
                            Hydropower Feasibility
```

---

## 10. Where the HDX SHP Enters the Neural Network

The HDX SHP should not normally be passed directly into a CNN:

```text
SHP -> CNN
```

Instead:

```text
HDX SHP
   |
   v
River geometries
   |
   v
River segmentation
   |
   v
Graph construction
   |
   +-- Nodes
   +-- Edges
   +-- Attributes
          |
          v
        GATv2
          |
          v
   River embeddings
          |
          v
   Multimodal fusion
```

The SHP therefore acts primarily as the source of river geometry and network topology.

---

## 11. Recommended Python Technology Stack

A practical implementation can use:

| Library | Main purpose |
|---|---|
| GeoPandas | Reading and processing SHP data |
| Shapely | Geometry operations |
| Rasterio | Reading and sampling DEM rasters |
| NumPy | Numerical processing |
| PyTorch | Deep learning |
| PyTorch Geometric | Graph Neural Networks |
| NetworkX | Graph construction and debugging |

Example graph construction:

```python
import geopandas as gpd
import torch
from torch_geometric.data import Data

# 1. Load HDX
rivers = gpd.read_file("data/hdx/waterways.shp")

# 2. Project
rivers = rivers.to_crs("EPSG:32645")

# 3. Extract river features
rivers["length_m"] = rivers.geometry.length

# 4. DEM features are extracted separately using rasterio
#    e.g., elevation, slope, flow accumulation, etc.

# 5. Construct graph
x = torch.tensor(node_features, dtype=torch.float)

edge_index = torch.tensor(
    edges,
    dtype=torch.long
).t().contiguous()

graph = Data(
    x=x,
    edge_index=edge_index
)
```

A basic GATv2 implementation could be:

```python
import torch
from torch_geometric.nn import GATv2Conv

class RiverGAT(torch.nn.Module):

    def __init__(self, in_channels, hidden_channels):
        super().__init__()

        self.gat1 = GATv2Conv(
            in_channels,
            hidden_channels,
            heads=4
        )

        self.gat2 = GATv2Conv(
            hidden_channels * 4,
            hidden_channels,
            heads=1
        )

    def forward(self, x, edge_index):

        x = self.gat1(x, edge_index)
        x = torch.relu(x)

        x = self.gat2(x, edge_index)

        return x
```

---

## 12. Important Data Interpretation

The HDX dataset should not be considered ground truth for elevation, discharge, or hydropower potential.

A suitable division of roles is:

| Dataset / Component | Role |
|---|---|
| HDX SHP | River geometry and topology |
| Copernicus GLO-30 | Base DEM / terrain |
| PALSAR 12.5 m | Additional elevation/terrain information |
| HMA 8 m DEM | High-resolution reference/validation where available |
| River graph | Spatial connectivity |
| GATv2 | Learn river-network relationships |
| Multimodal fusion | Combine terrain and river information |
| DEM decoder | Reconstruct/predict target DEM, if that is the objective |
| Hydropower equations | Estimate head/power using terrain and hydrological variables |

The HDX waterways data is primarily a mapped waterways dataset, so it should be used as structured geographic information rather than as an elevation or hydropower label source.

---

## 13. Hydropower Calculation After the Model

Once the terrain/elevation information has been obtained, the gross hydraulic head can be estimated as:

\[
H = Z_{upstream}-Z_{downstream}
\]

Then hydropower can be estimated using:

\[
P=\eta\rho gQH
\]

where:

- \(P\) = power
- \(\eta\) = overall efficiency
- \(\rho\) = water density
- \(g\) = gravitational acceleration
- \(Q\) = discharge
- \(H\) = hydraulic head

The HDX river network helps identify suitable river reaches, while the DEM provides the elevation component. Discharge must come from an appropriate hydrological source or modeling approach rather than being assumed from the SHP file.

---

## 14. Recommended Implementation Sequence

For the thesis implementation, the safest sequence is:

1. Download and inspect the HDX waterways SHP.
2. Verify its CRS, geometry types, and attribute fields.# Implementing an HDX SHP Dataset for Hydropower Feasibility

## 1. Overview

For a hydropower-feasibility project, the HDX `.shp` file should not be treated as an image that is directly fed into a neural network. It is better to use it as the vector representation of the river network, convert that network into a graph, and combine the resulting graph features with DEM-derived terrain information.

A suitable overall pipeline is:

```text
HDX River SHP
      |
      v
Clean / Reproject
      |
      v
River Network Graph
G = (V, E)
      |
      +----------------------+
      |                      |
      v                      v
Node/edge features     River connectivity
      |                      |
      +----------+-----------+
                 |
                 v
             River GNN
              (GATv2)
                 |
                 v
          River-aware features
                 |
                 |
DEM --> Terrain features ------+
                                |
                                v
                         Multimodal Fusion
                                |
                                v
                       Prediction / DEM
                       Reconstruction
                                |
                                v
                    Hydropower Feasibility
```

The Nepal HDX waterways dataset is an OpenStreetMap-derived vector dataset. Depending on the resource, attributes can include fields such as `name`, `waterway`, `width`, and `source`.

---

## 2. Load the HDX Shapefile

If the downloaded HDX archive contains:

```text
nepal_waterways/
    waterways.shp
    waterways.shx
    waterways.dbf
    waterways.prj
```

it can be loaded using GeoPandas:

```python
import geopandas as gpd

rivers = gpd.read_file("data/hdx/waterways.shp")

print(rivers.head())
print(rivers.columns)
print(rivers.crs)
print(rivers.geometry.geom_type.value_counts())
```

The first step should be to inspect the available attributes rather than assuming the schema.

---

## 3. Reproject the River Data

For distance, length, and spatial calculations, use a projected CRS suitable for Nepal instead of performing calculations directly in latitude/longitude.

For example:

```python
rivers = rivers.to_crs("EPSG:32645")
```

Then calculate river-segment length:

```python
rivers["length_m"] = rivers.geometry.length
```

The resulting `length_m` is expressed in metres.

The exact CRS should ultimately be selected based on the geographic extent of the study area and the spatial reference of the other datasets.

---

## 4. Filter the HDX Waterways

The HDX waterways data may contain different types of water features. Inspect the `waterway` attribute first:

```python
print(rivers["waterway"].value_counts())
```

For hydropower analysis, it may initially be useful to focus on major rivers and streams:

```python
rivers = rivers[
    rivers["waterway"].isin(["river", "stream"])
].copy()
```

However, this filter should only be applied after inspecting the actual HDX dataset because the available values may differ.

---

## 5. Convert the SHP into a Graph

This is the step that makes the HDX data useful for a Graph Neural Network.

Represent the river network as:

\[
G=(V,E)
\]

where:

- \(V\) represents river reaches or river segments.
- \(E\) represents connectivity between river reaches.

A useful representation is to make each meaningful river segment a node:

```text
                Reach 4
                   |
                   v
Reach 1 ------> Reach 2 ------> Reach 5
                   |
                   v
                Reach 3
```

Thus:

\[
V=\{v_1,v_2,v_3,v_4,v_5\}
\]

and edges represent upstream/downstream connectivity.

For this application, representing each river segment as a node is generally more meaningful than creating a node for every coordinate vertex in the shapefile.

---

## 6. Extract DEM Information for Each River Segment

The most important integration is between the HDX river network and the DEM.

For every river segment, sample the DEM and calculate terrain-related features.

For example:

```text
HDX river segment
       |
       v
DEM sampling
       |
       v
Elevation:
  upstream = 1850 m
  downstream = 1760 m

Elevation drop = 90 m
Length = 4.2 km
Slope = 0.021
```

Possible node features include:

\[
X_v =
[
z_{mean},
z_{min},
z_{max},
slope,
aspect,
curvature,
flowacc,
drainagearea,
length,
width
]
\]

where:

- \(z_{mean}\) = mean elevation
- \(z_{min}\) = minimum elevation
- \(z_{max}\) = maximum elevation
- `slope` = terrain or river slope
- `flowacc` = flow accumulation
- `drainagearea` = contributing area
- `length` = river-segment length
- `width` = mapped river width, when available

Additional remote-sensing features such as PALSAR-derived variables can also be included if they are part of the final architecture.

---

## 7. Use a Directed River Graph

Rivers have a natural direction:

\[
\text{upstream} \rightarrow \text{downstream}
\]

Therefore, the graph should ideally preserve this direction:

```text
A ------> B
```

rather than treating the connection only as an undirected relationship.

This allows the model to learn upstream/downstream relationships. River-network GNN research, such as HydroNets, demonstrates the value of explicitly incorporating river-network structure into hydrological modeling.

---

## 8. Recommended GNN Model: GATv2

For this project, **GATv2 (Graph Attention Network v2)** is a strong primary choice.

The main reason is that different upstream reaches should not necessarily have the same influence on a target river segment.

Conceptually:

```text
               Reach A
                  |
                  v
Reach B ------> Target <------ Reach C
                  |
                  v
               Reach D
```

GATv2 learns attention coefficients such as:

\[
\alpha_{uv}
\]

for different neighboring river segments.

For example, the learned relative importance could conceptually look like:

```text
Reach A -> 0.15
Reach B -> 0.52
Reach C -> 0.25
Reach D -> 0.08
```

This is more flexible than a basic GCN that applies a more uniform aggregation strategy.

---

## 9. Recommended Overall Architecture

For the multimodal hydropower-feasibility project, a suitable architecture is:

```text
             +-----------------+
             |   DEM / Raster  |
             +--------+--------+
                      |
                      v
               Terrain Encoder
                      |
                      +-------------+
                                    |
                                    v
                              Feature Fusion
                                    ^
                                    |
HDX SHP -> River Graph -> GATv2 ----+
                                    ^
                                    |
PALSAR -----------------------------+
                                    |
                                    v
                             Prediction Head
                                    |
                                    v
                           Hydropower Analysis
```

If the primary research objective is high-resolution DEM reconstruction, the architecture can instead be:

```text
Copernicus GLO-30
       |
       +----------> Raster Encoder ----+
                                       |
PALSAR 12.5 m -------------------------+
                                       v
                                Feature Fusion
                                       ^
                                       |
HDX SHP -> River Graph -> GATv2 -------+
                                       |
                                       v
                                   Decoder
                                       |
                                       v
                            Reconstructed 12.5 m DEM
                                       |
                                       v
                            Hydropower Feasibility
```

---

## 10. Where the HDX SHP Enters the Neural Network

The HDX SHP should not normally be passed directly into a CNN:

```text
SHP -> CNN
```

Instead:

```text
HDX SHP
   |
   v
River geometries
   |
   v
River segmentation
   |
   v
Graph construction
   |
   +-- Nodes
   +-- Edges
   +-- Attributes
          |
          v
        GATv2
          |
          v
   River embeddings
          |
          v
   Multimodal fusion
```

The SHP therefore acts primarily as the source of river geometry and network topology.

---

## 11. Recommended Python Technology Stack

A practical implementation can use:

| Library | Main purpose |
|---|---|
| GeoPandas | Reading and processing SHP data |
| Shapely | Geometry operations |
| Rasterio | Reading and sampling DEM rasters |
| NumPy | Numerical processing |
| PyTorch | Deep learning |
| PyTorch Geometric | Graph Neural Networks |
| NetworkX | Graph construction and debugging |

Example graph construction:

```python
import geopandas as gpd
import torch
from torch_geometric.data import Data

# 1. Load HDX
rivers = gpd.read_file("data/hdx/waterways.shp")

# 2. Project
rivers = rivers.to_crs("EPSG:32645")

# 3. Extract river features
rivers["length_m"] = rivers.geometry.length

# 4. DEM features are extracted separately using rasterio
#    e.g., elevation, slope, flow accumulation, etc.

# 5. Construct graph
x = torch.tensor(node_features, dtype=torch.float)

edge_index = torch.tensor(
    edges,
    dtype=torch.long
).t().contiguous()

graph = Data(
    x=x,
    edge_index=edge_index
)
```

A basic GATv2 implementation could be:

```python
import torch
from torch_geometric.nn import GATv2Conv

class RiverGAT(torch.nn.Module):

    def __init__(self, in_channels, hidden_channels):
        super().__init__()

        self.gat1 = GATv2Conv(
            in_channels,
            hidden_channels,
            heads=4
        )

        self.gat2 = GATv2Conv(
            hidden_channels * 4,
            hidden_channels,
            heads=1
        )

    def forward(self, x, edge_index):

        x = self.gat1(x, edge_index)
        x = torch.relu(x)

        x = self.gat2(x, edge_index)

        return x
```

---

## 12. Important Data Interpretation

The HDX dataset should not be considered ground truth for elevation, discharge, or hydropower potential.

A suitable division of roles is:

| Dataset / Component | Role |
|---|---|
| HDX SHP | River geometry and topology |
| Copernicus GLO-30 | Base DEM / terrain |
| PALSAR 12.5 m | Additional elevation/terrain information |
| HMA 8 m DEM | High-resolution reference/validation where available |
| River graph | Spatial connectivity |
| GATv2 | Learn river-network relationships |
| Multimodal fusion | Combine terrain and river information |
| DEM decoder | Reconstruct/predict target DEM, if that is the objective |
| Hydropower equations | Estimate head/power using terrain and hydrological variables |

The HDX waterways data is primarily a mapped waterways dataset, so it should be used as structured geographic information rather than as an elevation or hydropower label source.

---

## 13. Hydropower Calculation After the Model

Once the terrain/elevation information has been obtained, the gross hydraulic head can be estimated as:

\[
H = Z_{upstream}-Z_{downstream}
\]

Then hydropower can be estimated using:

\[
P=\eta\rho gQH
\]

where:

- \(P\) = power
- \(\eta\) = overall efficiency
- \(\rho\) = water density
- \(g\) = gravitational acceleration
- \(Q\) = discharge
- \(H\) = hydraulic head

The HDX river network helps identify suitable river reaches, while the DEM provides the elevation component. Discharge must come from an appropriate hydrological source or modeling approach rather than being assumed from the SHP file.

---

## 14. Recommended Implementation Sequence

For the thesis implementation, the safest sequence is:

1. Download and inspect the HDX waterways SHP.
2. Verify its CRS, geometry types, and attribute fields.
3. Reproject the river network into a suitable projected CRS.
4. Clean and filter the waterways.
5. Split the river network into meaningful river reaches.
6. Determine upstream/downstream connectivity.
7. Construct the directed graph \(G=(V,E)\).
8. Extract DEM and remote-sensing features for every river reach.
9. Create node and edge feature matrices.
10. Train and evaluate a GATv2 model.
11. Fuse the GNN embeddings with raster-based terrain features.
12. Predict or reconstruct the target DEM/product.
13. Derive elevation head from the resulting terrain.
14. Combine head with discharge and efficiency assumptions/data.
15. Generate the final hydropower-feasibility map.

## Final Recommendation

For your project, the most defensible architecture is:

**HDX SHP → River Graph → GATv2 → River Embeddings → Multimodal Fusion with DEM/PALSAR → Prediction/DEM Reconstruction → Hydropower Feasibility**

The key idea is that **HDX supplies the river network structure, while the DEM and remote-sensing datasets supply the physical terrain information**. GATv2 is then used because it can learn that different connected river reaches can have different levels of influence.

Before training the model, validate the graph construction carefully. A technically sophisticated GNN will still perform poorly if the SHP geometries are disconnected incorrectly, river direction is wrong, or DEM samples are not correctly matched to the corresponding river reaches.

3. Reproject the river network into a suitable projected CRS.
4. Clean and filter the waterways.
5. Split the river network into meaningful river reaches.
6. Determine upstream/downstream connectivity.
7. Construct the directed graph \(G=(V,E)\).
8. Extract DEM and remote-sensing features for every river reach.
9. Create node and edge feature matrices.
10. Train and evaluate a GATv2 model.
11. Fuse the GNN embeddings with raster-based terrain features.
12. Predict or reconstruct the target DEM/product.
13. Derive elevation head from the resulting terrain.
14. Combine head with discharge and efficiency assumptions/data.
15. Generate the final hydropower-feasibility map.

## Final Recommendation

For your project, the most defensible architecture is:

**HDX SHP → River Graph → GATv2 → River Embeddings → Multimodal Fusion with DEM/PALSAR → Prediction/DEM Reconstruction → Hydropower Feasibility**

The key idea is that **HDX supplies the river network structure, while the DEM and remote-sensing datasets supply the physical terrain information**. GATv2 is then used because it can learn that different connected river reaches can have different levels of influence.

Before training the model, validate the graph construction carefully. A technically sophisticated GNN will still perform poorly if the SHP geometries are disconnected incorrectly, river direction is wrong, or DEM samples are not correctly matched to the corresponding river reaches.

1. Download and inspect the HDX waterways SHP.
2. Verify its CRS, geometry types, and attribute fields.
3. Reproject the river network into a suitable projected CRS.
4. Clean and filter the waterways.
5. Split the river network into meaningful river reaches.
6. Determine upstream/downstream connectivity.
7. Construct the directed graph \(G=(V,E)\).
8. Extract DEM and remote-sensing features for every river reach.
9. Create node and edge feature matrices.
10. Train and evaluate a GATv2 model.
11. Fuse the GNN embeddings with raster-based terrain features.
12. Predict or reconstruct the target DEM/product.
13. Derive elevation head from the resulting terrain.
14. Combine head with discharge and efficiency assumptions/data.
15. Generate the final hydropower-feasibility map.

## Final Recommendation

For your project, the most defensible architecture is:

**HDX SHP → River Graph → GATv2 → River Embeddings → Multimodal Fusion with DEM/PALSAR → Prediction/DEM Reconstruction → Hydropower Feasibility**

The key idea is that **HDX supplies the river network structure, while the DEM and remote-sensing datasets supply the physical terrain information**. GATv2 is then used because it can learn that different connected river reaches can have different levels of influence.

Before training the model, validate the graph construction carefully. A technically sophisticated GNN will still perform poorly if the SHP geometries are disconnected incorrectly, river direction is wrong, or DEM samples are not correctly matched to the corresponding river reaches.


1. Download and inspect the HDX waterways SHP.
2. Verify its CRS, geometry types, and attribute fields.
3. Reproject the river network into a suitable projected CRS.
4. Clean and filter the waterways.
5. Split the river network into meaningful river reaches.
6. Determine upstream/downstream connectivity.
7. Construct the directed graph \(G=(V,E)\).
8. Extract DEM and remote-sensing features for every river reach.
9. Create node and edge feature matrices.
10. Train and evaluate a GATv2 model.
11. Fuse the GNN embeddings with raster-based terrain features.
12. Predict or reconstruct the target DEM/product.
13. Derive elevation head from the resulting terrain.
14. Combine head with discharge and efficiency assumptions/data.
15. Generate the final hydropower-feasibility map.

## Final Recommendation

For your project, the most defensible architecture is:

**HDX SHP → River Graph → GATv2 → River Embeddings → Multimodal Fusion with DEM/PALSAR → Prediction/DEM Reconstruction → Hydropower Feasibility**

The key idea is that **HDX supplies the river network structure, while the DEM and remote-sensing datasets supply the physical terrain information**. GATv2 is then used because it can learn that different connected river reaches can have different levels of influence.

Before training the model, validate the graph construction carefully. A technically sophisticated GNN will still perform poorly if the SHP geometries are disconnected incorrectly, river direction is wrong, or DEM samples are not correctly matched to the corresponding river reaches.


For the thesis implementation, the safest sequence is:

1. Download and inspect the HDX waterways SHP.
2. Verify its CRS, geometry types, and attribute fields.
3. Reproject the river network into a suitable projected CRS.
4. Clean and filter the waterways.
5. Split the river network into meaningful river reaches.
6. Determine upstream/downstream connectivity.
7. Construct the directed graph \(G=(V,E)\).
8. Extract DEM and remote-sensing features for every river reach.
9. Create node and edge feature matrices.
10. Train and evaluate a GATv2 model.
11. Fuse the GNN embeddings with raster-based terrain features.
12. Predict or reconstruct the target DEM/product.
13. Derive elevation head from the resulting terrain.
14. Combine head with discharge and efficiency assumptions/data.
15. Generate the final hydropower-feasibility map.

## Final Recommendation

For your project, the most defensible architecture is:

**HDX SHP → River Graph → GATv2 → River Embeddings → Multimodal Fusion with DEM/PALSAR → Prediction/DEM Reconstruction → Hydropower Feasibility**

The key idea is that **HDX supplies the river network structure, while the DEM and remote-sensing datasets supply the physical terrain information**. GATv2 is then used because it can learn that different connected river reaches can have different levels of influence.

Before training the model, validate the graph construction carefully. A technically sophisticated GNN will still perform poorly if the SHP geometries are disconnected incorrectly, river direction is wrong, or DEM samples are not correctly matched to the corresponding river reaches.
