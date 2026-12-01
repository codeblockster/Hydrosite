# Actual feasibility tests and remaining verification

Date: 2026-11-29. Tests used existing Python standard library only. No packages were installed, no application functionality was changed, no credentials or checkpoints were loaded, and no large raster/vector archive was downloaded. The largest new data file is a 2,121,028-byte open plant registry; all other new remote payloads are small metadata, a 16 KB raster header or a seven-day JSON sample.

## Local dataset checks

Reproduce: `python research/dataset_discovery/scripts/inspect_local.py` from the project directory (the script resolves its own root). Results: `local_validation.json`.

| Test | Observed result | What it establishes / does not establish |
|---|---|---|
| National DBF binary header and first 10,000 records | 1,150,184 declared rows; nine typed fields; numeric IDs/length/FCODE and text FEATURES | Existing schema can be parsed; no full-record quality or topology guarantee |
| National missingness | 1/10,000 FEATURES blank (0.01%); 0 blanks in other sampled fields | Old fallback report's absent LENGTH/FCODE is contradicted by direct parsing |
| National topology hints | 7 self-loops; 0 sampled rows with a zero endpoint | Self-loop count is a QC flag, not proof of invalid natural routing; IDs/direction still unaudited |
| Clipped DBF | 84,870 rows; 10,000 sampled with 0 blanks; 4 self-loops | Valid parse; sample not random |
| Clipped feature classes | 9,611 flow lines, 278 bank arcs, 111 body arcs | Current name filter retains non-centerline cartography |
| SHP headers / PRJ | Polyline type and WGS84 bounds available | No full geometry validation or coordinate-to-ID clustering performed |
| Local ZIP inventory | Line and companion polygon archives exist | Contents inventoried without bulk extraction; polygon geometries not parsed |
| GeoPackage read-only SQLite | 84,870 output rows; original fields plus pred_head_m/pred_power_kw/pred_feasibility | Output is segment-row geometry, not an independently verified per-node map |
| Metadata XML and HDX API | Survey Department source; `Other` license; restrictive XML and some inconsistent built-up-area text | Provenance mismatch with OSM narrative; rights unresolved |
| Application runtime | This interpreter lacks NumPy, GeoPandas, Rasterio and PyShp | Application/model tests not run; training accuracy was not reproduced |

## Remote metadata tests

Reproduce: `python research/dataset_discovery/scripts/probe_sources.py`. Each request has a 2 MiB response cap; raw responses and request metadata are in `samples/`, with SHA256 and UTC retrieval time in `samples/probe_results.json`.

| Source | Result | Interpretation |
|---|---|---|
| HDX CKAN API | HTTP 200, 7,691 bytes; two resources; line ZIP size 183,985,545, polygon ZIP 65,282,854 bytes | Metadata access works despite browser-page failure; no remote ZIP downloaded |
| HydroATLAS Figshare API | HTTP 200, 7,212 bytes; CC BY 4.0; file download URLs and sizes parsed | RiverATLAS SHP ZIP pinned size 2,418,581,202 bytes differs from headline page size; manifest takes precedence for this version |
| HMA CMR query | HTTP 200, two returned granules for bbox 83,28,84,29 | Tiles 673 and 640 have metadata size 17.903 and 79.7043 MB; result is capped to two, not a coverage census; no raster pixels downloaded |
| NASADEM CMR query | HTTP 200, two granules | Collection has intersecting metadata; valid-pixel coverage and vertical units not validated from rasters |
| Copernicus AWS catalog | HTTP 200 XML, three keys under N28E083 prefix | Returned entries are auxiliary files; a separate actual DEM range request tested the raster |
| GloFAS EWDS catalog | HTTP 200 JSON, 5,611 bytes | Public catalog accessible; authenticated data download not tested |
| CHIRPS v3 README | HTTP 200, 7,585 bytes | Native scale/time/format metadata verified; no rainfall observations sampled |
| Geofabrik Nepal extent | HTTP 200, 7,424-byte polygon text | Extract boundary access only; not an OSM feature sample |

## Small data and raster-header tests

Reproduce: `python research/dataset_discovery/scripts/probe_small_data.py`. Results: `samples/small_data_results.json`. Responses are capped at 3 MiB (16 KiB for the range read).

**GloFAS through Open-Meteo:** the first request using `models=glofas_v4` returned HTTP 400. This invalid selector was retained in the first probe log, not treated as dataset unavailability. A second request using documented default behavior succeeded for 2020-01-01 through 2020-01-07 at requested 27.74787N, 84.33601E. It returned a different grid center, 27.725006N, 84.32501E, with seven finite numeric Q values and zero missing values: 39.83, 38.26, 54.85, 90.41, 104.2, 98.54, 91.04 m³/s. Dates are ISO strings; timezone GMT preserves model-day interpretation. This establishes parsing and a sample modeled flow response, **not correct river assignment, local accuracy, archive completeness, or a pinned original GloFAS release**. Direct EWDS and this secondary access route are not equivalent provenance. Open-Meteo's service/commercial conditions must be reviewed separately before deployment.

**Copernicus GLO-30:** HTTP 206 delivered bytes 0–16383 of the actual N28E083 DEM. The TIFF header parsed as little-endian classic TIFF, 3,600 × 3,600, one band, 32-bit floating point, deflate compression. No pixel values were decoded and no missingness/slope/elevation statistics were calculated. This is a raster format/access check, not full GIS compatibility validation. The header fragment is intentionally incomplete and should not be opened as a complete DEM.

**GloHydroRes:** original Zenodo CSV downloaded successfully despite a web-tool 429 on an earlier attempt. UTF-8 CSV parsing found **7,778 unique plant IDs and 29 columns**, versus 7,775 advertised in the landing description. The discrepancy is recorded and unresolved. Twelve rows have country Nepal; all have parseable capacity and coordinates, and 11 have nonblank head. Missingness: head 8.33%, dam height 58.33%, reservoir name 100%; no missing capacity/plant latitude/longitude in this subset. Data types arrive as strings and need explicit numeric/date conversion. Year is a commissioning attribute, not a flow timestamp. No discharge/efficiency/independent feasibility column exists.

Kali Gandaki's row reports 144 MW, 115 m head, and a point at 27.976N, 83.568E; the code seed uses a different point. Neither point was proved to be an intake or tailwater position. Several head references are secondary sites, one is Wikipedia, and at least one refers to an operator. Therefore, eleven available values are not eleven fully verified primary labels. `glohydrores_nepal.json` preserves the reviewed subset, and the CSV includes the original field-level sources. Attribute the sample to Shah et al. / GloHydroRes, Zenodo record 14526360, CC BY 4.0.

## Compatibility conclusion

Actual local vector schema parsing and remote JSON/CSV parsing succeeded. Raster-container parsing succeeded. The seven modeled Q values and eleven Nepal head values demonstrate possible adapters, but they do not provide enough independent supervision for this GNN or validate the physical meaning of its outputs. No model training, GIS reprojection, pixel decoding, basin delineation or end-to-end inference was claimed.

## Unperformed checks and blockers

No RiverATLAS/HydroRIVERS/HydroBASINS feature payloads were downloaded; schema details beyond documentation remain to be checked on the selected release. No DHM gauge series, rating curves, HMA pixels, PALSAR scenes, climate raster, WorldCover tile, OSM feature extract, SoilGrids tile or protected-area polygon was sampled. Their candidate cards state these gaps.

Next checks: validate all graph IDs against endpoint coordinates; compare true catchment extent; request DHM records and rights; verify GloHydroRes primary head/layout sources; pin GloFAS version and matching ancillary grids; decode DEM masks and measure nodata; inspect HMA tile CRS/vertical references and valid footprint; audit licensed boundaries/constraints; then run end-to-end tests after the application defects are fixed.

Scripts use remote endpoints that can change. Reruns may differ; compare archived hashes rather than assuming identical current responses. Existing evidence is dated, and no endpoint is represented as permanently available.

## Research artifact verification

`scripts/validate_artifacts.py` passed: all eight requested artifacts exist; 19 CSV rows match the evidence registry; every weighted score recalculates correctly; evidence fields have explicit status prefixes; all research scripts parse; the 12 Nepal plant coordinates/capacities and 11 available heads parse numerically; seven modeled Q values are finite and nonnegative. Fourteen original text-file hashes and all 28 original file sizes remained unchanged. Binary contents were not independently rehashed, and this check is not an application test. Machine-readable result: `artifact_validation.json`.
