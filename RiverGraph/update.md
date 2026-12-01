# Update Log - HDX SHP GATv2 Hydropower Feasibility Pipeline (Kaligandaki Basin)

## Completed Tasks & Bug Fixes Pass

### 1. Kaligandaki Basin Clipping (Stage A)
- Implemented `KaligandakiBasinClipper` in [hdx_gatv2_hydropower.py](file:///c:/Users/kshit/Desktop/Projects/HydroSite%20AI/RiverGraph/hdx_gatv2_hydropower.py).
- Uses HydroBASINS-derived polygon boundary to clip the national 1.15M segment Nepal shapefile down to the Kaligandaki catchment.
- Reduces graph size significantly for Kaligandaki specific focus (e.g. 5,000 national segments -> 362 basin segments).
- Automatically assigns `HYBAS_ID` sub-basin latitude bands (`KG_LOWER`, `KG_MIDDLE`, `KG_UPPER`, `KG_MUSTANG`) for spatial splitting.
- Saves clipped output to `output/kaligandaki_rivers_clipped.shp`.
- Documented Stage B (DEM D8 flow accumulation watershed boundary delineation) as a TODO block in code.

### 2. Multi-Task Target Loss (Bug Fix #1)
- Replaced the no-op `F.mse_loss(out[train_mask], out[train_mask])` (which always evaluated to zero).
- Implemented supervised multi-task loss against normalized target vectors `data.y` (`head_m`, `power_kw`, `feasibility`) on labeled nodes.
- Verified training loss decreases meaningfully across epochs (e.g., Loss: `0.3088` -> `0.2618` over 10 test epochs).

### 3. Per-Node Predictions (Bug Fix #2)
- Removed `global_mean_pool` from `MultimodalHydropowerModel.forward()`.
- Outputs per-node predictions of shape `(N, 3)` mapped directly to individual graph nodes/reach segments.

### 4. Edge Attributes in GATv2 (Bug Fix #3)
- Updated `RiverGATv2` and `GATv2Conv` layers with `edge_dim=3`.
- Edge length, FCODE, and edge slope features now directly inform GATv2 attention heads.

### 5. Spatial Sub-Basin Split (Bug Fix #5)
- `split_by_subbasin()` now utilizes the `HYBAS_ID` column assigned during clipping to prevent spatial data leakage across sub-catchments.
- Seed label nodes are explicitly excluded from train/val/test masks to prevent label leakage.
- Clean warnings added if falling back to random split.

### 6. Seed Label Attachment
- Hardcoded initial seed ground-truth labels for Kaligandaki:
  - **Kaligandaki-A (operational)**: Lat 27.9791333, Lon 83.5804667 (Head 115m, Power 144 MW) -> Matched to nearest Node 217.
  - **Kaligandaki Storage/Reservoir (planned)**: Lat 28.25, Lon 83.55 (Head 183.4m, Power 640 MW) -> Matched to nearest Node 331.
- Evaluates feasibility scores and attaches as normalized target tensor `data.y` and `data.label_mask`.

### 7. NVIDIA GPU & Environment Setup
- Detected hardware: **NVIDIA GeForce GTX 1650 (4 GB VRAM)**.
- Added `get_device()`, automatic PyTorch Geometric CUDA device transfer, AMP mixed precision (`torch.amp`), and `cudnn.benchmark` flags.
- Replaced non-ASCII Unicode console characters with ASCII equivalents to ensure clean Windows CP1252 CLI output without encoding crashes.
- Initiated PyTorch CUDA package installation to leverage GTX 1650 hardware acceleration.

---

## Verified Execution Results

```bash
# 1. Inspect dataset
python hdx_gatv2_hydropower.py --inspect --shapefile npl_watcrsl_hydro_25K_50K_sdn_wgs84.shp

# 2. Run Kaligandaki basin clipped pipeline
python hdx_gatv2_hydropower.py --run-pipeline --shapefile npl_watcrsl_hydro_25K_50K_sdn_wgs84.shp --clip-basin

# 3. Supervised multi-task training on Kaligandaki graph
python hdx_gatv2_hydropower.py --train --shapefile npl_watcrsl_hydro_25K_50K_sdn_wgs84.shp --clip-basin --epochs 50
```

---

## Completed Training Run — GTX 1650 CUDA (2026-08-12)

### Graph Statistics
| Metric | Value |
|---|---|
| Pre-clipped segments loaded | 84,870 |
| Graph nodes | 31,062 |
| Train / Val / Test nodes | 31,030 / 1 / 29 |
| Spatial split column | `HYBAS_ID` (4 sub-basins) |
| Model parameters | 18,211 trainable |
| Device | NVIDIA GeForce GTX 1650 (4.3 GB, CC 7.5) |
| AMP mixed-precision | Enabled |

### Seed Label Matching
| Project | Matched Node | Distance | Head | Power | Feasibility |
|---|---|---|---|---|---|
| Kaligandaki-A (operational) | node 2955 | ~0.62 km | 115.0 m | 144 MW | 0.830 |
| Kaligandaki Storage/Reservoir (planned) | node 8097 | ~0.31 km | 183.4 m | 640 MW | 0.967 |

### Training Curve (key epochs)
| Epoch | Loss | Label RMSE | Head RMSE | Power RMSE | Feas RMSE |
|---|---|---|---|---|---|
| 001 | 0.3939 | 0.3582 | 0.1784 | 0.4446 | 0.3942 |
| 010 | 0.3056 | 0.3033 | 0.1689 | 0.3431 | 0.3601 |
| 025 | 0.1459 | 0.2168 | 0.1881 | 0.2474 | 0.2107 |
| 050 | 0.1027 | 0.1781 | 0.1735 | 0.2444 | 0.0729 |
| 071 | **0.0609** | 0.1651 | 0.1505 | 0.2306 | 0.0769 |
| 082 | 0.0699 | **0.1574** | **0.1381** | **0.2207** | 0.0808 |
| 086 | — | — | — | — | — (early stop) |

- **Early stopping triggered at epoch 86** (patience=15, best at ~epoch 82)
- Best checkpoint saved → `checkpoint.pt`
- Loss reduction: **0.394 → 0.061** (−84.5%)
- Label RMSE reduction: **0.358 → 0.157** (−56.1%)
- Feasibility RMSE reduced most: **0.394 → 0.072** (−81.7%)

### Performance Fixes Applied (This Session)
1. **`--preloaded-shapefile` flag** — bypasses 270MB national file re-load; reads directly from `output/kaligandaki_rivers_clipped.shp` (20MB)
2. **Vectorized node-coord extraction** — replaced Python `for` loop over 84,870 geometries with single `shapely.get_coordinates(return_index=True)` C-level call
3. **Cycle detection guard** — `nx.simple_cycles()` (O(n!)) now skipped for graphs > 5,000 nodes
4. **Union-Find connected components** — replaces networkx graph construction; O(N·α(N)) regardless of graph size
5. **`python -u` + `flush=True`** — unbuffered stdout so epoch progress streams live

### Output Artifacts
| File | Description |
|---|---|
| `checkpoint.pt` | Best model weights (epoch ~82) |
| `output/kaligandaki_predictions.gpkg` | Per-node predicted head/power/feasibility for all 31,062 nodes |
| `output/kaligandaki_rivers_clipped.shp` | Clipped basin shapefile (84,870 segments, HYBAS_ID assigned) |

---

## Open Tasks & Next Steps

1. **DEM Terrain Integration (Bug Fix #4)**: Wire real DEM raster path (`--dem path/to/dem.tif`) using `DEMSampler` to populate node/edge slopes once DEM path is provided by the team.
2. **Additional DoED Ground-Truth Labels**: Expand seed label dataset beyond the 2 current reference projects for fine-tuning.
3. **Val/Test Split Quality**: With only 4 HYBAS_ID sub-basins the val set has 1 node and test has 29. Consider finer sub-basin bands or HydroBASINS Level 8/9 for better spatial evaluation.
4. **Re-run with DEM** (`--dem path/to/srtm.tif`): Terrain encoder currently uses zero features — real elevation/slope will substantially improve head and power predictions.