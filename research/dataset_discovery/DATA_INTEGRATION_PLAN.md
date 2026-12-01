# Data integration plan

Design only; no application changes or dependency installations were made. Date: 2026-11-29.

## Ordered implementation

1. **Freeze evidence and define the output.** Archive code hash, source versions, retrieval URLs/checksums, license copies and variable dictionaries. Separate physical screening, project-capacity regression, and DEM reconstruction. Select a true Kaligandaki outlet using DHM station metadata and routed hydrography; delineate upstream drainage across national boundaries.
2. **Acquire a small pilot.** Start with a few connected reaches around a verified plant, one GLO-30 tile and matching basin polygons. Obtain RiverATLAS via the official Figshare API manifest, or the smaller HydroRIVERS Asia archive for geometry-first work. Full data acquisition is a later step; this research saved only small samples/metadata. Register for Earthdata/EWDS only when needed. Generate EWDS request code from the current download form, choose a fixed historical version and accept its terms; do not copy stale version-2 examples.
3. **Resolve licenses by source.** RiverATLAS has CC BY 4.0; preserve attribution. HDX `Other` plus local restrictive XML is unresolved for sharing/commercial reuse. Keep licensed data outside redistributable application bundles. Keep MERIT/OSM derivative database obligations separate and assess intended outputs. Protected Planet is not an unrestricted commercial web-map source. DHM permissions must specify derived outputs and redistribution.
4. **Build verified topology.** Use stable source reach IDs and downstream links. Keep a mapping `source_reach_id -> canonical_reach_id -> src_node_id,dst_node_id`. Validate reused endpoint IDs against coordinate clusters; remove cartographic banks/body boundaries from flow graphs. Rebuild clipped endpoints; retain upstream context; check cycles with linear-time DAG/SCC algorithms, duplicate geometries, confluences, isolated fragments and routing area. Compare with flow-direction rasters. Never infer flow direction solely from digitization order.
5. **Prepare terrain.** Retain raw DSM, filling/edit/error masks, horizontal/vertical datums and acquisition provenance. Co-register reference elevations on stable terrain; transform EGM96/EGM2008/ellipsoidal heights appropriately. Transform sample coordinates to the raster CRS. Compute derivatives using actual x/y metric spacing; do not pass projected rasters into the current sampler unchanged. Keep a hydrologically conditioned routing surface separate from the unconditioned surface used to estimate physical elevation differences.
6. **Build flow series.** Request DHM station 420 and upstream tributary stations with rating histories, QC, station moves, catchment areas and missing codes. Verify actual periods and rights; the published station listing is not the data. Join station to channel using location, drainage area, name and upstream topology. Extract a pinned GloFAS release with matching upstream-area/flow-direction ancillary files. Reject nearest pixels on a different tributary. Bias calibration uses training gauges/years only. Preserve observed and modeled Q in separate columns.
7. **Create candidate hydraulic layouts.** A candidate is an intake–powerhouse/conveyance pair, not an arbitrary graph node. Compute gross drop; model head losses separately to obtain net head. Compute usable flow as `max(0, natural_or_regulated_Q - environmental_release - other_committed_uses)` with documented design constraints. `P_kW = rho*g*eta*Q*H_net/1000`. Installed capacity caps generation; integrate kW over hours for energy. Storage requires an operational water-balance model. No universal environmental-flow percentage is assumed.
8. **Curate labels.** GloHydroRes offers a small seed registry with per-field sources, not final ground truth. Reconcile it with DoED, NEA, approved EIAs and as-built reports. Separate gross/net head, capacity/actual power, operational/planned status, intake/dam/powerhouse positions and dates. Review conflicting project versions. Do not turn unbuilt or absent projects into negative feasibility labels.
9. **Construct datasets and evaluation.** Build splits before scaling, imputation, bias correction, raster patch generation or hyperparameter selection. Group by project and genuinely independent catchment; reserve later flow years and an external basin. Keep held-out labels outside message-passing training; use disconnected evaluation graphs for an inductive claim, or explicitly document transductive access to unlabeled test features. Report task-specific label counts and uncertainties.
10. **Repair interfaces before training.** Apply train/validation/test AND task label masks; inverse-scale exports; restore best validation checkpoint; load it in inference; join predictions by canonical IDs. Wire Q and true slopes. Add validation for unknown CRS, nodata, missing units and unmatched labels. These are necessary future fixes, not changes made in this research.
11. **Compare baselines.** Test physical Q–H calculations, simple area-based Q regression calibrated on gauges, linear/tree models, terrain-only, river-only and fused models on identical splits. Proceed with GATv2 only when independent labels support the complexity. For SR compare nearest/bilinear/cubic interpolation and DEM-only models using identical withheld patches and stable-terrain masks.
12. **Publish provenance-aware outputs.** GeoPackage/GeoJSON and CSV carry canonical site/reach IDs, source versions, uncertainty, QC, model version and whether Q is observed or modeled. Proposed FastAPI endpoints can consume these tables later. PostGIS is optional now; it becomes useful for multi-user spatial queries, not a prerequisite for research.

## Storage and data flow

```text
External data root (outside source-control bulk data)
  raw/{provider}/{dataset}/{version}/       immutable files + license + SHA256
  interim/{study_area}/{processing_hash}/  CRS-aligned rasters, QC, topology
  curated/                                 reaches.gpkg, nodes.parquet,
                                           flow.nc, projects.parquet, masks/
  splits/{version}/                        basin/project/year manifests
  features/{version}/                      graph tensors and terrain tables
  models/{run_id}/                         config, scaler, weights, metrics
  products/{run_id}/                       candidate sites, uncertainty, provenance

Source data -> rights/version checks -> basin/routing QA -> terrain + Q + labels
            -> train-only feature fitting -> independent evaluation
            -> physical screening / validated model -> constraints -> map/export
```

## Field mapping to existing implementation

| Existing field / tensor | Source field | Original -> expected unit | Transform | Missing policy | Source and issue |
|---|---|---|---|---|---|
| geometry | river LineString | lon/lat -> lon/lat interchange | canonical IDs; project for distances | reject empty/invalid | RiverATLAS/HydroRIVERS; coarse centerlines require local review |
| FNODE_, TNODE_ | HYRIV_ID, NEXT_DOWN plus reach geometry | IDs -> endpoint IDs | these are **not** equivalent IDs: construct endpoint graph or redesign as reach-node graph | reject unresolved routing | HydroRIVERS/RiverATLAS adapter required |
| LENGTH | LENGTH_KM or measured geometry | km -> m | ×1000 or recompute projected length | reject missing; never zero | clipped lengths must be recomputed; local LENGTH unit only inferred from metadata |
| FCODE | local FCODE; external class/order | category -> encoded feature | retain class or add explicit categorical mapping | unknown category mask | no exact RiverATLAS FCODE equivalent; do not substitute stream order silently |
| HYBAS_ID | HYBAS_ID / HYBAS_L12 | source basin ID -> source basin ID | spatial/topological join, type-safe strings/int64 | reject unassigned split units | HydroBASINS; replace KG latitude bands |
| x[:,0] | graph degree | count -> count | recompute on validated graph | topology gate | derived, not externally measured |
| x[:,1], x[:,3] | incident reach lengths | m -> m/log1p(m) | sum then log; fit scaling on training set | no arbitrary zero | structural proxy, not drainage area |
| x[:,2], x[:,4], edge_attr[:,2] | terrain/river gradient | m/m -> documented dimensionless or radians | define gradient vs terrain angle consistently; populate placeholders | mask/reject unavailable | GLO-30; avoid mixing degree slope with radians |
| terrain[:,0] | DEM elevation | m EGM2008 -> m chosen datum | coordinate and geoid conversion as needed | propagate nodata | GLO-30; surface rather than guaranteed bare ground |
| terrain[:,1:4] | DEM-derived slope/aspect/curvature | radians/radians/1m -> same | metric derivatives; aspect circularity | valid-window mask | GLO-30; current hardcoded 30 m derivative wrong for arbitrary raster |
| drainage_area (helper only) | UPLAND_SKM / upa | km² -> km² | routed join | do not estimate from degree | RiverATLAS/MERIT; new model feature if desired |
| discharge (CSV helper only) | gauge Q / GloFAS discharge | m³/s -> m³/s | station/pixel routing match; time/QC table | no long-gap fill; retain modeled flag | DHM preferred; GloFAS is a simulation |
| y[:,0] head_m | verified head_m with head_type | m -> normalized m/200 | use task-specific mask and inverse transform | missing target masked | GloHydroRes + primary project documents; head definition must be resolved |
| y[:,1] power_kw | capacity_mw | MW -> kW/1e6 | ×1000 then /1e6 | missing target masked | installed capacity is a different target from instantaneous power |
| y[:,2] feasibility | no independent field located | none -> defined rubric/outcome | curate expert labels or keep score deterministic | no invented negatives | existing score derives from other targets, so not an independent task |
| constraints / distance to grid | land-cover code, protected geometry, roads/power tags | class/m -> class/m | nearest/mode for categories; distance in projected CRS | unknown rather than zero risk | WorldCover/OSM/authorities; no current backend fields |
| proposed SR target | HMA elevation + validity | m, 8 m spacing -> harmonized datum, 12.5 m target | area-aware aggregation, co-registration; split source strips first | mask gaps/cloud/snow | HMA only where supported; PALSAR RTC DEM cannot substitute |
```

## Spatial, temporal and uncertainty rules

Resample continuous elevation conservatively, test bilinear versus cubic effects on slopes, and retain native-resolution baselines. Use nearest neighbor or modal area fractions for classes. Do not interpolate flow-direction codes; recompute routing after changing grids. Do not bilinearly interpolate channel discharge across neighboring tributaries; route/match channels by drainage area. Aggregate precipitation/temperature over upstream catchments using area weighting; upsampling to 30 m creates no new climate observations.

Use a common historical window such as 1991–2020 only after confirming gauge availability. Static terrain and project labels have different dates; document them individually rather than pretending every input belongs to that window. Mask glacial/landslide or infrastructure changes where epochs disagree. Discharge uncertainty, head errors, efficiency and release assumptions should propagate to power intervals; because Q and H may be correlated, test joint uncertainty rather than assuming independent errors. Do not derive validation labels from the exact DEM/Q predictor products under test.

## Dependencies and acceptance

Future GIS processing: GeoPandas/Shapely/pyproj/Rasterio, NumPy, xarray with NetCDF/GRIB support as needed, and the existing PyTorch/PyG model stack. These are design dependencies, not installed by this audit. Version and license them before running. No application tests were run because this session's Python lacks NumPy, GeoPandas, Rasterio and PyShp; all research probes use the standard library.

Release gates: correct basin; verified centerline topology; licensed sources; nonmissing essential inputs; explicit target definitions; physical units restored; stable ID joins; independent labeled validation; uncertainty and limitations reported. Failure at a gate keeps outputs labeled exploratory rather than engineering feasibility.
