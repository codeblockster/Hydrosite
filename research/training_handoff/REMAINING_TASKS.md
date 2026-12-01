# Remaining tasks and acceptance evidence

## FABDEM gate

Selected FABDEM tiles are now available for limited Arun/Koshi comparison. Run `python -m nepal_data.validate_fabdem` after extraction completes. Compare co-registered values and reach endpoint drops against Copernicus and any independent reference, reporting bias by land cover/slope and coverage. Keep FABDEM out of training targets until this comparison and licensing review pass.

## Latest gate disposition

1. Plant ingestion implemented for 211 preliminary source records. Deduplicate projects, verify intake/tailrace coordinates, reconcile head/flow definitions and independently review targets before promoting records. An original World Bank PDF is stored under raw/project_documents. 141 versus 142 m3/s rated-flow discrepancy remains unresolved.
2. Daily observations externally blocked: user-authorized ICIMOD registration/download, DHM procurement, or a licensed daily gauge file is needed. No credentials requested or terms accepted on the user's behalf. GHSA monthly data cannot fulfill Q40.
3. Sentinel midpoint suitability implemented: 913 covered, 593 clear-class, 296 snow. Still need corridor/patch-level masks, additional seasons/sites, reflectance offsets, independent terrain/width labels and geographic partitions.
4. OSM/WorldCover feature table implemented. Still need layout-level distances, explicit nationwide coverage expansion, road usability/grid capacity validation, corridor land-cover fractions and reviewed integration into application scoring.
5. Fix label schema migration before training: current writer emits five targets and object-dtype target_names, while model/loader/scaling assumes three numeric targets and allow_pickle=False. Filter every target by review status, rather than merely counting reviewed examples globally. Do not count references as suitability-negative examples.

## Updated acquisition state

GHSA is now downloaded and its Nepal subset extracted. Preliminary checks identify 244 monthly observed-volume records across four stations, plus 21 annual records. Next inspect station identities, agency mapping, QC group, missing-day adjustment, water-year/calendar conversion, units and overlap with global-model calibration records. Do not equate 75,480 monthly rows with that many observations: most are contextual/model fields or missing flow. Daily observed discharge, reviewed plant targets and adequate independent evaluation groups remain missing.

OSM raw extract and roads/power-lines/place derivatives now exist. Sentinel B03/B04/B08/SCL pilot pixels and one WorldCover tile now exist. Do not repeat these downloads; verify manifest hashes and resume only missing files. Previous rows describing catalog-only access are superseded for these assets, but coverage expansion and scientific validation remain incomplete.

Immediate preparation priorities:
1. Inspect GHSA archive contents and Nepal station metadata; distinguish observations, modeled/derived variables, and periods before ingesting any discharge. Consult `reference_flow_acquisition.json` for actual download status.
2. Review pilot scene footprint against candidate rivers; snow cover is about 40%, so select additional scenes by valid river-corridor coverage, season and snow/cloud masks. Acquire only needed windows and respect remaining 5 GB transfer budget.
3. Obtain reflectance scale/offset from product metadata, resample SCL with nearest-neighbor, reject clouds/shadows/snow/nodata, and align patches. Do not compute NDWI from uncorrected digital numbers.
4. Join OSM proximity features using a suitable metric CRS and record completeness limitations. Place points are not population counts; OSM power lines do not establish substation/interconnection capacity.
5. Clip WorldCover to Nepal/site areas and validate class codes. Its 2021 vintage is not a current protected-area boundary or exclusion policy.
6. Keep the Karnali CSV outside discharge ingestion: it contains stage/rainfall and restrictive licensing, not verified flow. Seek licensed daily gauge records and original engineering references.
7. Continue verified plant/head/design-flow collection, label review, independent partitions, constraint and population data preparation. None is solved merely by downloading imagery.

Priority P0 blocks credible training. P1 completes preparation/application behavior. P2 follows independently validated training. Items below remain incomplete unless explicitly identified as existing.

| Priority / task | Inputs and dependencies | Required output / acceptance |
|---|---|---|
| P0: requirement traceability | HydroSite.tex and active application | Enumerate every R.x subrequirement, objective and expected output with code evidence, acceptance test and complete/partial/blocked status; do not count unused legacy code |
| P0: partial reference contract | DoED, GloHydroRes and original project documents | Nullable engineering quantities; per-field provenance, head definition, review status and uncertainty; preserve references without making labels; test missing fields and conflicting sources |
| P0: independent targets | Reviewed project records and suitability rubric | Separate installed capacity, theoretical power, generation, suitability and terrain targets with independent evidence; exclude duplicate projects; never label unbuilt sites negative by default |
| P0: measured discharge | Authorized DHM or other independently verified observations | Source/version/station/datum metadata, duplicate/day/unit/QC checks, record completeness and seasonal coverage; actual series, not station lists; access may require user/institutional procurement |
| P0: flow validation | Observations plus existing GloFAS native-grid diagnostics | Review drainage matching, upstream areas and regulation; validate seasonal/low-flow errors and Q40 on held-out periods; quarantine failed series |
| P0: spatial partitions | Verified project IDs, catchments, imagery footprints, graph neighborhoods | Versioned per-target train/validation/test assignments with nonoverlapping projects and geographic context; enough independent groups and target coverage; no arbitrary row-count guarantee |
| P1: Sentinel-2 pixels | Acquired pilot catalog, license review and bounded asset access | Windowed bands and SCL, cloud/shadow/nodata masks, reflectance scale/offset handling, aligned terrain, acquisition lineage; measure valid pixels, then expand based on verified site coverage |
| P0 for CV: reviewed imagery references | Terrain labels and independent measured river widths | Reviewed labels with dates and sources, spatially independent test examples; assess width target by river width/resolution; catalog scenes alone do not meet this gate |
| P1: constraints and access | WorldCover catalog, OSM, NEA, protected-area and hazard sources | Actual rasters/vectors, CRS/date/license/coverage checks, roads/grid distances, source uncertainty and reviewed exclusion rules; unknown must stay unknown |
| P1: terrain references | Independent elevation control and existing GLO-30 | Datum/co-registration/vegetation checks and reference uncertainty; reject dependent products as independent truth; postpone any learned correction to training stage |
| P1: candidate layouts | Routed reaches, terrain profiles and site references | Explicit intake–powerhouse pairs, length/drop constraints, orientation checks and valid gross/net head; test reversals, negative head, missing coverage and conflicting references |
| P1: hydrological physics | Validated design flow and layouts | Integrate tested physics helpers, environmental-flow deductions and documented efficiency/loss assumptions; energy only with supported temporal flow and operation data |
| P1: screening and costs | Reviewed five-component inputs and cost evidence | Document normalization/weights, missingness and sensitivity; cost currency/year/ranges; distinguish baseline ranking from feasibility |
| P1: UI and reports | Existing Next.js/API and validated physical outputs | Coordinate entry, comparison, uncertainty/provenance, PDF/CSV with consistent units and versions; no missing-as-zero behavior; no framework migration |
| P1: reproducible preparation | All accepted inputs | Versioned feature/target schemas, preprocessing recipes, quarantine ledger, checksum manifest, tests and source-to-feature lineage; fit scalers only later on training partitions |
| P1: proposal accuracy | Requirements matrix and implementation evidence | Correct Next.js/backend and data/model descriptions while preserving unmet objectives; reconcile Random Forest baseline versus optional multimodal research architecture |
| P2: train/evaluate | Scientific readiness review and new authorization to train | Baselines before fusion, geographic validation, model cards and honest metrics; F1 0.88 and width 15% are targets, not promised outcomes |
| P2: deploy and benchmark | Validated checkpoint/export | API/UI schema compatibility, publication gate, fallback, report consistency; measure cold/cached analysis 60 s, inference 1 s, rendering 3 s separately |

## Required ordering

Resolve target semantics and reference ingestion before assigning labels. Establish geographic partitions before patch augmentation or learned preprocessing. Acquire imagery for verified site coverage rather than indiscriminately downloading Nepal. Complete integrity and scientific readiness review, then stop before the first fit/calibration/optimization operation and update the handoff.

## Evidence currently available

Existing geometry/terrain data and baseline visualization are useful partial implementations. `readiness.json` confirms current graph integrity and absent labels/observations. `source_discovery.json` proves catalog access only. Neither demonstrates independent predictive accuracy or complete nationwide constraints.
