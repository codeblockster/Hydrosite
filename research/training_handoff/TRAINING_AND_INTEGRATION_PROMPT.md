# Prompt for the later training and integration agent

## FABDEM addition

FABDEM V1-2 selected 1° tiles may be used as a comparison terrain modality for the covered Arun/Koshi pilot. Read `fabdem_validation.json`, preserve the provider DOI/license, and compare only after co-registration and nodata/vertical-datum checks. FABDEM derives from Copernicus GLO-30, so it is not an independent ground-truth target. Do not train a DEM-correction model or replace Copernicus endpoint targets until independent elevation references support it.

## Required gate update

Read `data_gates.json`. Use `plant_reference_candidates.parquet` as a review queue only: 211 source records, possible duplicates, no approved graph labels. Do not promote its preliminary records by changing a flag without evidence. Use `reach_spatial_features.parquet` via a one-to-one source_segment_id join; distance fields describe reach midpoints, WorldCover coverage is limited, and clear SCL points do not certify entire image patches. Preserve missingness masks.

Before any label-generation call, resolve the five-output writer versus three-output architecture/scaler contract. Version the schema and all consumers together, avoid object arrays requiring pickle, and mask unreviewed fields individually. Reviewed-reference counts do not prove availability of negative suitability targets. Keep training paused while daily-data authorization, project-coordinate review and target reconciliation remain unresolved.

## Latest acquisition update — read before the historical context below

GHSA acquisition and Nepal extraction are complete. Read `ghsa_validation.json`; use `data/nepal/processed/ghsa_nepal_stations.parquet`, `ghsa_nepal_mon.parquet`, and `ghsa_nepal_ann.parquet`. There are 103 station metadata records, but only four stations have reported observed-flow volumes (244 monthly and 21 annual records passing basic presence/nonnegative checks). These summaries are NOT yet quality-approved labels. Preserve MCM/month and MCM/year and distinguish raw observed totals from totals adjusted for missing days. Do not synthesize daily flow or Q40 from monthly aggregates. Review water-year convention, station mapping, completeness and upstream regulation before any monthly calibration; calibration itself remains prohibited until training is authorized.

Actual OSM, Sentinel-2 pilot and WorldCover pixels now exist. The older statement that only catalog metadata exists is superseded for these assets. Read `asset_acquisition.json`, `asset_validation.json`, `osm_validation.json`, `landcover_validation.json` and `reference_flow_acquisition.json` plus the current acquisition manifest.

Use processed OSM roads (617,628), power lines (626) and places (21,686) as incomplete access features, not authoritative grid feasibility. The Sentinel-2 pilot is tile 45RVM on 2025-11-22, bands B03/B04/B08 and SCL. It has roughly 40% snow/ice and is not a nationally representative imagery training set. Check per-site spatial coverage, product reflectance offsets, cloud/shadow/snow masks and acquisition date before deriving indices or patches. WorldCover N27E087 covers only a pilot region and dates to 2021.

The Karnali CSV from Zenodo 263295 is stage/rainfall reference data, not discharge truth. Its license is CC BY-NC-ND 4.0. Never rename its Observed column to discharge_m3s. Inspect GHSA's native metadata and source definitions before using any Nepal series; a downloaded archive is not evidence of reviewed target availability. Continue preparation and stop before model fitting until independent target and evaluation gates pass. No training occurred during these acquisitions.

Work in `C:\Users\kshit\Desktop\Projects\HydroSite AI`. Preserve Next.js and the existing backend. Read repository instructions, HydroSite.tex, research/training_handoff/PROGRESS.md, REMAINING_TASKS.md, readiness.json, source_discovery.json, acquisition_manifest.json, and active model/API code.

IMPORTANT: This handoff is currently blocked. The current graph schema has zero targets, zero verified plant records and zero measured discharge records. The source discovery files contain catalog metadata, not a completed imagery training set. Do not train the current dataset or invent labels. Complete outstanding preparation first. Obtain a new explicit instruction to begin training after the preparation pause.

## Re-establish the actual contracts

Run `.\.venv-data\Scripts\python.exe -m nepal_data.training_readiness` and inspect artifacts, not just the report boolean. The report deliberately requires human scientific review rather than automatic promotion. Verify raw/processed hashes, target units and definitions, project identities and geographic splits. Current paths are data/nepal/processed/graphs, split_manifest.json and the optional phase3 directory. The current expected checkpoint is phase3/best.pt; do not overwrite incompatible artifacts.

Audit and fix label ingestion before use. Preserve partially known references with per-field provenance. Installed capacity is not theoretical power or measured generation. Gross head and net head must stay distinct. A deterministic capacity-band label based on power should use a threshold rule, not an ML accuracy claim. Suitability needs independent review and defensible negative examples. Replace arbitrary minimum counts with coverage/independence evidence and later learning curves.

## Training design after readiness and authorization

1. Version the target/feature schemas and dataset manifests. Separate suitability classification, engineering regressions and terrain classification. Use target-specific missing masks and report excluded cases.
2. Freeze geographically independent train/validation/test project groups before learned preprocessing. Keep all records, patches, repeated observations, connected context and overlapping catchments for a project within its group. Audit graph message passing across partitions. Use temporal holdouts for hydrology and avoid shared calibration observations in independent evaluation.
3. Inventory CPU, GPU/VRAM, RAM, disk and installed package versions. Start a bounded single-device smoke experiment after training authorization. Choose batch size from measured memory; record it. Do not promise hardware or performance not inspected.
4. Establish physics and simple statistical baselines. Compare Random Forest and appropriate tabular alternatives using training-only preprocessing and validation-only tuning. Keep final test data sealed. Record seeds, hyperparameters, dependencies, run logs and dataset hashes.
5. Train imagery/terrain encoders only with adequate reviewed labels and aligned masked patches. Build the satellite CNN, terrain CNN, physics MLP and river GNN fusion experiment only when each modality passes its data gate. Compare modality ablations and simpler baselines. Unavailable modalities must remain explicitly incomplete.
6. Select models using validation performance, then evaluate the frozen model once on the untouched test set. Report macro-F1/per-class recall/confusion matrix, regression MAE/RMSE/bias in physical units, hydrological seasonal/low-flow metrics, and width error against independent references. Bootstrap independent project/basin groups for intervals. Record calibration and uncertainty methods, fitted without test leakage.
7. Treat proposal thresholds as evaluated targets. A failed threshold must produce a documented failure, not changed labels/splits or fabricated metrics. Do not mark an untrained forward pass as trained accuracy.

## Checkpoint and publication contract

Save weights together with architecture/version, feature ordering, scalers/imputers, target definitions/scales, units, split IDs, source/data/code hashes, seeds, validation metrics, training status and evaluation artifact references. Use a new schema for incompatible changes. Never reuse RiverGraph weights solely because they load.

Require verified checkpoint metadata and matching exported predictions before model publication. A boolean independently_validated flag alone is insufficient evidence. Preserve one-to-one source/site IDs and inverse target transforms. Distinguish reach features from intake–powerhouse candidate IDs. Keep missing predictions null and retain physical baseline fallback.

## Next.js/API integration

Inspect backend/app/services/data_loader.py, backend/app/routers/model.py, model_integration/infer.py, and frontend/lib/types.ts. Extend contracts compatibly or version them. Expose output source, model/data version, units, uncertainty, coverage and limitations. Never set trained=true merely because a checkpoint exists. Display capacity bands, power and scores only where their input assumptions are satisfied. Unknown constraints must not appear safe.

Complete comparison and PDF/CSV exports with matching API/UI values, provenance, coordinates/layouts, dates, units, uncertainty and model status. Verify baseline behavior when a checkpoint is absent, incompatible or fails evaluation. Test invalid locations, missing modalities, failed external sources and stale prediction exports.

## Commands and final handoff

The existing preparation checks are:
```powershell
.\.venv-data\Scripts\python.exe -m nepal_data.training_readiness
.\.venv-data\Scripts\python.exe -m pytest model_integration/tests backend/tests -q
```

The existing `model_integration.train` CLI is a graph-only scaffold, not the full requested experiment. Inspect and revise it before running it; do not blindly execute its default 100 epochs. Add explicit reproducible configuration/commands for each chosen baseline and fusion experiment, and document the actual commands after implementation.

Deliver model cards, frozen split manifests, training logs, evaluated checkpoints, comparison/ablation results, API/export tests and cold/cached performance measurements. Update the proposal and progress matrix honestly. Report remaining data access dependencies and unmet targets rather than declaring the whole project complete from passing software tests.
