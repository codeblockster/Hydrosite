# Pre-training progress — 2026-11-30

## FABDEM investigation

FABDEM V1-2 is a global 30 m bare-earth terrain product derived from Copernicus GLO-30 using machine-learning corrections. The official link service returned the 10° package `N20E080-N30E090_FABDEM_V1-2.zip` (2.13 GB), so the full package was not downloaded. Selected 1° members for the Arun/Koshi pilot are being extracted under `data/nepal/raw/fabdem/` from the University of Bristol source. Validation output is `fabdem_validation.json`.

FABDEM is suitable as a limited comparison terrain source, especially for testing canopy/building bias. It is not independent of Copernicus, not surveyed hydraulic head, and cannot establish local endpoint accuracy without reference elevations. FABDEM is listed as CC BY-NC-SA 4.0 by the provider ecosystem; verify commercial-use terms before deployment. It must not replace existing terrain targets or be treated as a new supervised label source.

## Four data gates: latest implementation

- `nepal_data.prepare_data_gates` now creates 211 preliminary schema-valid plant references (198 DoED, 12 GloHydroRes, one original World Bank project document) in `plant_reference_candidates.parquet`. These are source records, not 211 unique independently verified plants. No graph labels or verified-plant table were manufactured. Unknown gross/net head and intake roles remain null. Kali Gandaki A has documented 144 MW, 115 m net head, 142 m3/s rated flow with a noted 141/142 source discrepancy.
- `reach_spatial_features.parquet` contains 22,450 unique reach IDs with metric OSM road/power-line/place distances from reach midpoints, WorldCover midpoint class and coverage mask, and native SCL midpoint class/clear mask. This is a feature-store integration, not a changed frontend screening formula.
- WorldCover covers 2,706 reach midpoints. Sentinel covers 913, of which 593 have SCL 4/5/6 and 296 snow/ice. Unknown/outside coverage remains null. Whole-scene low cloud cover is insufficient; this pilot is accepted only for covered clear-point exploration, not as a representative CV training set.
- Daily-discharge access rechecked: ICIMOD RDS describes registration (https://rds.icimod.org/about); DHM requires data procurement; GRDC portal returned 403. No authorized credentials or daily file were supplied. No observed daily data was fabricated from monthly GHSA or Karnali stage.
- The current schema file has been edited outside this session to allow partial references. Preserved it. Identified five-target label output versus three-target model incompatibility and object-dtype target_names; do not run label generation until schema migration is reviewed.

Reproduce: `.\.venv-data\Scripts\python.exe -m nepal_data.prepare_data_gates`. See `data_gates.json`. Field distances are reach-midpoint approximations in EPSG:32645, not surveyed intake access or grid-connection feasibility.

## Acquisition continuation (supersedes earlier metadata-only status)

GHSA download is now complete: 784,336,796 bytes, archive CRC passed. `prepare_ghsa.py` extracted metadata for 103 Nepal stations, 75,480 monthly rows and 6,290 annual rows. Only 244 monthly and 21 annual rows have nonnegative reported observed-flow volume with positive available-day counts, across four stations. These are preliminary presence checks, not full QC acceptance. Outputs: `ghsa_nepal_stations.parquet`, `ghsa_nepal_mon.parquet`, `ghsa_nepal_ann.parquet`. Preserve native MCM/month and MCM/year; daily Q40 cannot be reconstructed from these summaries. See `ghsa_validation.json`.

All blocks of the four spectral/SCL rasters and WorldCover raster were read successfully (`asset_validation.json`). Integration/physics tests: 17 passed. No model trained. Earlier zero-observation statements refer to the daily-discharge ingestion table; new GHSA monthly observation summaries exist separately and have not been promoted to daily observations or supervised plant labels.

Actual assets now downloaded:
- Geofabrik Nepal OSM snapshot 2026-11-01: 414,790,287 bytes. Parsed into 617,628 roads, 626 power lines and 21,686 place points in `data/nepal/processed/osm_*.parquet`; all selected geometries valid, EPSG:4326. These are crowdsourced features, not an authoritative grid-capacity dataset. See `osm_validation.json`.
- Sentinel-2C scene 2025-11-22, tile 45RVM: B03 (286,914,709 bytes), B04 (288,538,338), B08 (289,071,961), SCL (1,718,523). These are actual raster pixels under `data/nepal/raw/sentinel2_pilot/`, with 10 m spectral bands and 20 m SCL. Pilot only, not nationwide imagery. Scene snow/ice metadata is 40.423611%; low cloud cover alone was an inadequate scene-selection criterion. Do not promote this scene as representative river training data. Scale/offset and per-site coverage need review before spectral indices.
- ESA WorldCover 2021 v200 N27E087: 88,835,880-byte GeoTIFF under `data/nepal/raw/landcover/`, covering 87–90 E and 27–30 N. Actual 36,000-square classification raster, not nationwide coverage. See `landcover_validation.json`.
- Karnali research CSV, Zenodo 263295: 1,439,148 bytes, 51,888 hourly rows. The paper identifies water level and rainfall; this is NOT discharge in m3/s. Retain as a separate reference and review CC BY-NC-ND 4.0 permissions before training/derivatives.

Acquisition scripts: `acquire_training_assets`, `acquire_landcover`, `acquire_reference_flow`; OSM extraction: `prepare_osm`; full raster-block validation: `validate_training_assets` (all under `nepal_data`). Source URLs, versions, hashes and transfer accounting remain in the acquisition manifest. Reports under this directory distinguish downloads from eligibility.

Additional researched sources: Zenodo 15258773 GHSA (CC BY 4.0, 784,336,796-byte archive, station/variable semantics require inspection); Zenodo 15785960 HMADD (5.3 GB discharge-estimate file exceeds current 2 GB file limit and is not gauge truth); Zenodo 22812212 Arun DHM observations (restricted access). Do not infer observation access from a catalog listing.

Status: PARTIAL PREPARATION; NOT TRAINING READY. No model fitting was performed.
This is a checkpoint of actual work, not a claim that all independent preparation is complete.

## Work completed this session

- Inspected proposal objectives, existing acquisition code, label ingestion, split assignment, training and discharge QC contracts.
- Added `nepal_data/training_readiness.py`: hashes registered raw files, checks graph IDs/features/targets, counts observations and verified records, records graph hashes and current splits. It never promotes a dataset automatically.
- Ran the audit: 169 graphs, 22,450 unique reaches, zero labeled rows, zero finite targets, zero observed discharge rows, zero verified plant rows. No checked graph errors; all registered source checksums match. See `readiness.json`.
- Added bounded, cached source discovery using the existing 5 GB total/2 GB file acquisition limits. Acquired ten Sentinel-2 catalog items for an Arun/Koshi pilot, WorldCover collection metadata and the Geofabrik Nepal catalog page. Exact URLs, checksums and acquisition times are in `data/nepal/acquisition_manifest.json`; scope is in `source_discovery.json`. No satellite or WorldCover raster pixels were acquired by this step.
- Rechecked DHM public access information: https://dhm.gov.np/pages/data and https://www.dhm.gov.np/citizen-charter describe request-based hydrological data access. No request, payment or account action was performed.
- Added tested deterministic net-head, power and exceedance-flow helpers in `model_integration/physics.py`. Inputs must already have appropriate provenance. These helpers are not yet wired into site analysis and do not establish discharge record sufficiency.
- Existing integration/API suite: 11 passed. New physics suite: 6 passed. Only dependency deprecation warnings observed.

## Reproduce from project root (PowerShell)

```powershell
.\.venv-data\Scripts\python.exe -m nepal_data.discover_training_sources
.\.venv-data\Scripts\python.exe -m nepal_data.training_readiness
.\.venv-data\Scripts\python.exe -m pytest model_integration/tests backend/tests -q
```

The discovery command may contact public catalogs and updates the acquisition manifest. The readiness command writes only its report. Neither trains a model. The audit is an integrity inventory, not a scientific certification.

## Current application and known limitations

Next.js and the backend API remain in place. Map scores remain the existing physical screening baseline. No new API shape, imagery inference, site layout, report-export workflow or trained checkpoint was introduced in this session. HydroSite.tex has not yet been revised.

Existing `VerifiedPlant` requires complete head, flow and coordinates, preventing partial reference ingestion. Its 20-positive/10-negative-or-reference threshold is not a scientific adequacy criterion. Existing graph targets mix head, installed capacity and suitability; capacity must not silently become theoretical power. These issues need repair before label generation.

There is no Git repository at the project root, so a Git diff/status could not be used to establish a clean baseline. Existing files were preserved except for normal acquisition-manifest updates. Do not infer where or when legacy weights were trained from file presence alone.

## Pause boundary

No training is authorized within this preparation stage. Further data preparation remains possible; this checkpoint does not mean accessible sources have been exhausted. Resume those tasks before invoking the training handoff prompt. Essential observations and independent labels remain unavailable locally.
