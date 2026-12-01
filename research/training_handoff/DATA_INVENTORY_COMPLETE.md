# HydroSite AI Data Inventory — 2026-11-30T06:42Z
## Phase 1: Complete Source Assessment

---

## A. TERRAIN DATA

### 1. Copernicus GLO-30 DEM

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/raw/dem/Copernicus_DSM_COG_10_N*.tif` |
| **Format** | GeoTIFF (COG) |
| **Coverage** | 28 tiles covering Nepal |
| **Resolution** | ~30m (1 arc-second) |
| **CRS** | EPSG:4326, EGM96 geoid |
| **License** | Open (Copernicus) |
| **Source** | European Space Agency Copernicus Programme |
| **Status** | ✅ **OBSERVED** (satellite-derived surface elevation) |
| **Variables** | Digital Surface Model (vegetation-inclusive) |
| **Training Use** | ✅ Suitable as terrain feature |
| **Validation Use** | ⚠️ Limited (no independent local ground truth) |
| **Limitations** | Includes vegetation/buildings, ~5-10m vertical accuracy typical |

### 2. FABDEM V1-2

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/raw/fabdem/N27E085_FABDEM_V1-2.tif` (5 tiles) |
| **Format** | GeoTIFF |
| **Coverage** | Arun/Koshi region only (5 of 103 Nepal tiles) |
| **Resolution** | ~30m (1 arc-second) |
| **CRS** | EPSG:4326, EGM96 geoid |
| **License** | ⚠️ **CC BY-NC-SA 4.0** (NonCommercial) |
| **Source** | https://doi.org/10.5523/bris.s5hqmjcdj8yo2ibzi9b4ew3sn |
| **Status** | ⚠️ **MODELED** (ML-derived from Copernicus) |
| **Variables** | Bare-earth elevation estimate |
| **Training Use** | ⚠️ Optional comparison only, NOT independent |
| **Validation Use** | ❌ Cannot validate Copernicus (derived from it) |
| **Limitations** | Derived product, no independent validation, commercial use restricted, limited coverage |

---

## B. HYDROLOGY DATA

### 3. GloFAS Modeled Discharge

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/raw/glofas_static/` (grid files) |
| **Format** | NetCDF |
| **Coverage** | Global 0.05° grid, Nepal subset available |
| **Temporal** | Model-dependent (reanalysis period) |
| **License** | ECMWF open data |
| **Source** | Copernicus Emergency Management Service |
| **Status** | ⚠️ **MODELED** (hydrological model output, NOT observations) |
| **Variables** | Modeled river discharge (m³/s), upstream area |
| **Training Use** | ⚠️ Suitable as **modeled discharge proxy** |
| **Validation Use** | ❌ Cannot validate against observations |
| **Limitations** | Model estimates, not gauge measurements, coarse resolution |

### 4. GHSA Monthly/Annual Flow

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/processed/ghsa_nepal_mon.parquet` |
| **Format** | Parquet |
| **Coverage** | 103 Nepal stations, 75,480 monthly rows |
| **Temporal** | Water years (mixed periods) |
| **License** | CC BY 4.0 |
| **Source** | https://zenodo.org/records/15258773 |
| **Status** | ⚠️ **MIXED** (some observed, mostly modeled) |
| **Variables** | `flow_mcm_obs` (observed volume MCM/month), `flow_mcm_tot` (total incl. modeled) |
| **Observed Records** | 244 monthly + 21 annual with `flow_mcm_obs > 0` (4 stations only) |
| **Training Use** | ⚠️ Suitable as **monthly volume proxy** (NOT daily Q40) |
| **Validation Use** | ⚠️ Limited (monthly aggregates, sparse observations) |
| **Limitations** | Cannot compute daily Q40, sparse observed records, mixed modeled/observed |

### 5. Modeled Daily Flow (Existing)

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/processed/modeled_daily_flow.parquet` |
| **Format** | Parquet |
| **Coverage** | Multiple Nepal stations |
| **Temporal** | Daily time series |
| **Source** | Pre-existing model estimates |
| **Status** | ⚠️ **MODELED** (source model unknown) |
| **Variables** | `discharge_m3s` (modeled daily discharge) |
| **Training Use** | ⚠️ Suitable as **modeled discharge proxy** |
| **Validation Use** | ❌ Model output, not observations |
| **Limitations** | Unknown source model, no validation against observations |

### 6. Karnali Reference CSV

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/raw/reference_flow/Karnali_Data_NHESS.csv` |
| **Format** | CSV |
| **Coverage** | Karnali basin |
| **Temporal** | Hourly data |
| **License** | ⚠️ **CC BY-NC-ND 4.0** (restrictive) |
| **Source** | Zenodo 263295 |
| **Status** | ⚠️ **OBSERVED** but NOT discharge |
| **Variables** | Water level (m), rainfall (mm) |
| **Training Use** | ❌ NOT discharge data |
| **Validation Use** | ❌ Stage/rainfall only |
| **Limitations** | Water level, not discharge; restrictive license prohibits derivatives |

---

## C. ENGINEERING REFERENCES

### 7. DoED Plant References

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/processed/plant_reference_candidates.parquet` |
| **Format** | Parquet |
| **Coverage** | 198 DoED records (Nepal-wide) |
| **Source** | https://doed.gov.np/ |
| **Status** | ⚠️ **PUBLISHED** (administrative records, NOT measured) |
| **Variables** | `installed_capacity_mw`, operating status |
| **Coordinates** | ❌ **ALL NULL** (no intake/tailrace coordinates) |
| **Head** | ❌ **ALL NULL** (`gross_head_m`, `net_head_m`) |
| **Training Use** | ⚠️ Capacity reference only (NOT suitability labels) |
| **Validation Use** | ❌ Insufficient data for validation |
| **Limitations** | No coordinates, no head, administrative capacity only, preliminary review status |

### 8. GloHydroRes

| Field | Value |
|-------|-------|
| **Path** | Included in `plant_reference_candidates.parquet` |
| **Format** | Parquet |
| **Coverage** | 12 Nepal plants |
| **License** | CC BY 4.0 |
| **Source** | https://zenodo.org/records/14526360 |
| **Status** | ⚠️ **PUBLISHED** (compiled secondary sources) |
| **Variables** | `head_m` (1 of 12), `capacity_mw` (12 of 12) |
| **Training Use** | ⚠️ Limited engineering reference |
| **Validation Use** | ⚠️ Very small sample (12 plants) |
| **Limitations** | Mixed source quality, small sample, mostly missing head |

### 9. World Bank Kali Gandaki A

| Field | Value |
|-------|-------|
| **Path** | Included in `plant_reference_candidates.parquet` |
| **Format** | Parquet |
| **Coverage** | 1 plant (Kali Gandaki A) |
| **Source** | World Bank project documents |
| **Status** | ✅ **PUBLISHED** engineering reference |
| **Variables** | 144 MW capacity, 115m net head, 141-142 m³/s discharge (discrepancy) |
| **Training Use** | ✅ High-quality reference |
| **Validation Use** | ✅ Single verified example |
| **Limitations** | Only 1 plant, discharge value has 141 vs 142 m³/s discrepancy |

---

## D. SPATIAL DATA

### 10. OSM Nepal Extract

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/processed/osm_roads.parquet`, `osm_power_lines.parquet`, `osm_places.parquet` |
| **Format** | Parquet (from PBF) |
| **Coverage** | Nepal-wide (snapshot 2026-11-01) |
| **License** | ODbL |
| **Source** | Geofabrik |
| **Status** | ✅ **CROWDSOURCED** (community-mapped) |
| **Variables** | 617,628 roads, 626 power lines, 21,686 places |
| **Training Use** | ✅ Suitable as access/infrastructure features |
| **Validation Use** | ⚠️ Completeness unknown |
| **Limitations** | Crowd-sourced, variable completeness, power lines ≠ grid capacity |

### 11. WorldCover 2021

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/raw/landcover/ESA_WorldCover_10m_2021_v200_N27E087_Map.tif` |
| **Format** | GeoTIFF |
| **Coverage** | 1 tile only (N27E087) |
| **Resolution** | 10m |
| **License** | CC BY 4.0 |
| **Source** | ESA WorldCover |
| **Status** | ⚠️ **MODELED** (satellite-derived classification) |
| **Variables** | 11 land-cover classes |
| **Training Use** | ✅ Suitable as land-cover feature |
| **Validation Use** | ⚠️ Limited (1 tile, 2021 vintage) |
| **Limitations** | Single tile coverage, 2021 vintage, not legal exclusion boundaries |

### 12. Sentinel-2 Imagery

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/raw/sentinel2_pilot/S2C_*.tif` |
| **Format** | GeoTIFF |
| **Coverage** | Tile 45RVM (2025-11-22), single scene |
| **Bands** | B03 (green), B04 (red), B08 (NIR), SCL (scene classification) |
| **Resolution** | 10m (bands), 20m (SCL) |
| **License** | Open (Copernicus) |
| **Source** | Sentinel-2C |
| **Status** | ✅ **OBSERVED** (satellite imagery) |
| **Variables** | Surface reflectance, scene classification |
| **Training Use** | ⚠️ Limited (40.4% snow/ice, single scene) |
| **Validation Use** | ❌ Insufficient coverage |
| **Limitations** | Single scene, high snow cover, no image labels, pilot coverage only |

---

## E. RIVER NETWORK

### 13. HydroRIVERS / RiverATLAS

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/processed/reaches.parquet` |
| **Format** | Parquet |
| **Coverage** | 22,450 reaches (Nepal) |
| **License** | HydroSHEDS custom (open for non-commercial) |
| **Source** | https://hydrosheds.org/ |
| **Status** | ✅ **DERIVED** (from multiple sources) |
| **Variables** | 280+ hydro-environmental attributes |
| **Training Use** | ✅ Suitable as graph structure + features |
| **Validation Use** | ✅ Network topology |
| **Limitations** | Derived drainage areas, modeled attributes, no measured discharge |

### 14. HydroBASINS

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/processed/basins.gpkg` |
| **Format** | GeoPackage |
| **Coverage** | Nepal watersheds (levels 6, 8, 12) |
| **License** | HydroSHEDS custom |
| **Source** | https://hydrosheds.org/ |
| **Status** | ✅ **DERIVED** (watershed delineation) |
| **Variables** | Basin polygons, hierarchical levels |
| **Training Use** | ✅ Suitable for geographic partitioning |
| **Validation Use** | ✅ Spatial splits |
| **Limitations** | Modeled watershed boundaries |

---

## F. EXISTING BASELINES

### 15. Physical Screening Baseline

| Field | Value |
|-------|-------|
| **Path** | `data/nepal/processed/baseline_screening.parquet` |
| **Format** | Parquet |
| **Coverage** | 22,450 reaches |
| **Status** | ✅ **DERIVED** (rule-based screening) |
| **Variables** | Five-component physical screening scores |
| **Training Use** | ✅ Baseline comparison |
| **Validation Use** | ✅ Existing production baseline |
| **Limitations** | Rule-based, not ML-trained |

---

## SUMMARY: DATA AVAILABILITY

### ✅ SUITABLE FOR EXPLORATORY PROXY TRAINING

| Data Type | Source | Status | Use Case |
|-----------|--------|--------|----------|
| **Terrain** | Copernicus GLO-30 | Observed (DSM) | DEM-derived head proxy |
| **Network** | HydroRIVERS/ATLAS | Derived | Graph structure + features |
| **Hydrology** | GloFAS | Modeled | Modeled discharge proxy |
| **Hydrology** | GHSA monthly | Mixed | Monthly volume proxy |
| **Hydrology** | Existing modeled flow | Modeled | Discharge proxy |
| **Engineering** | DoED capacity | Published | Capacity reference (weak) |
| **Engineering** | GloHydroRes | Published | Small reference set |
| **Spatial** | OSM | Crowdsourced | Access features |
| **Spatial** | WorldCover | Modeled | Land-cover features |
| **Baseline** | Physical screening | Derived | Comparison baseline |

### ❌ UNAVAILABLE / INSUFFICIENT

| Data Type | Status | Impact |
|-----------|--------|--------|
| **Daily observed discharge** | ❌ NOT AVAILABLE | Cannot compute Q40, cannot validate hydrology |
| **Reviewed plant labels** | ❌ NOT AVAILABLE | No verified suitability labels, no coordinates |
| **Independent terrain truth** | ❌ NOT AVAILABLE | Cannot validate FABDEM |
| **Image labels** | ❌ NOT AVAILABLE | Cannot train CNN classification |
| **Surveyed head** | ❌ NOT AVAILABLE | Cannot validate DEM-derived head |

---

## RECOMMENDATION

**Proceed with Track A: Exploratory Proxy Model** using:

1. **Target 1**: `copernicus_gross_head_proxy_m` (DEM-derived)
2. **Target 2**: `modeled_discharge_proxy_m3s` (GloFAS or existing modeled flow)
3. **Target 3**: `published_capacity_reference_kw` (DoED/GloHydroRes where available)
4. **Target 4**: `physical_screening_baseline` (rule-based suitability proxy)

**Block Track B: Validated Model** until:
- Daily observed discharge obtained
- Plant coordinates and head verified
- Independent validation data acquired

**Next Phase**: Create proxy target definitions with explicit source, transformation, uncertainty, and confidence metadata.

---

**Inventory Date**: 2026-11-30T06:42Z  
**Status**: Phase 1 Complete — Proceeding to Phase 2 (Discharge Alternatives)
