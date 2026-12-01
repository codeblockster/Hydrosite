# Best dataset recommendation

Verified on 2026-11-29. **Use a complementary data stack; no single dataset satisfies HydroSite AI's essential requirements.** Start with a physical hydropower screening baseline, then test learned models only after labels and evaluation are repaired.

## Best individual foundation

**HydroATLAS v1 / RiverATLAS**, published by the HydroSHEDS/McGill-led team, is the best individual **feature foundation**: routed reaches and useful environmental attributes in a documented vector product, with CC BY 4.0 confirmed in its official Figshare metadata. Component compatibility score: **79.5/100**. It supports river-graph construction, catchment/context features, and a transparent preliminary screening workflow. [Official dataset](https://www.hydrosheds.org/hydroatlas).

It does **not** provide site-specific measured head, observed discharge time series, installed-capacity labels, or independent feasibility outcomes. Its river support is too coarse for final intake placement and its attributes have mixed source epochs. Required changes: map stable reach/downstream IDs into the existing endpoint graph deliberately, add terrain and flow, preserve units/provenance, and fix training/export defects. Its roughly 2.42 GB pinned SHP archive should be subset outside the repository; only metadata was retrieved during this audit. The user should not interpret this recommendation as a complete standalone dataset.

The best **small supervised-label seed** is instead [GloHydroRes](https://zenodo.org/records/14526360), at 72.5/100: the downloaded file has 12 Nepal plants and 11 nonmissing head entries. It still requires source review and does not support a scientifically credible complex model on its own.

## Best complementary combination

| Role | Preferred source | How it contributes |
|---|---|---|
| Routed network and context | RiverATLAS; HydroBASINS for nested basin polygons | Stable reach IDs and defensible basin groups; HydroRIVERS is an alternative, not an extra independent dataset |
| Terrain and candidate gross head | Copernicus GLO-30 with masks | Four terrain inputs and hydraulic endpoint elevations; survey verification needed |
| Observed hydrology | DHM discharge with station/QC/rating metadata | Calibration, dry-season flow and independent evaluation; requires procurement |
| Spatially continuous preliminary Q | Pinned GloFAS historical plus matching routing-area files | Provisional ungauged estimates and uncertainty analysis; calibrate using training gauges only |
| Project labels | Curated DoED/NEA/as-built/EIA records, initialized from GloHydroRes | Verified head definitions, capacity, design Q, plant type, operational status and layout |
| Environmental/access criteria | WorldCover, authoritative Nepal conservation/EIA records, OSM/NEA infrastructure | Dated constraints with explicit uncertainty and licensing |
| Optional SR validation | HMA 8 m and independent field elevation | Only where valid coverage and source independence are established |

Join by routed reach/basin IDs and geometry; identify gauge/pixel channels by drainage area and topology rather than distance alone. Convert MW to kW, area m² to km², rainfall totals to consistent periods, and geoid/ellipsoidal heights to a shared vertical reference. Preserve native support: resampling a 5 km flow grid to 30 m does not create 30 m discharge observations. Use a common historical flow/forcing window only after confirming records (1991–2020 is a proposed starting point); static terrain and project dates remain individually documented.

**Targets:** primary project documents supply reviewed head/capacity labels; gauges supply observed Q for hydrology, not head or suitability. HMA can supply conditional elevation references for SR. No selected dataset supplies an independent feasibility score. Define an expert rubric and collect labels, or describe feasibility as transparent multi-criteria screening. GloFAS/RiverATLAS estimates cannot silently become ground truth.

## Recommendations under different constraints

**Best no-data-purchase preliminary route:** RiverATLAS + GLO-30 + GloHydroRes; add GloFAS through documented access after accepting the applicable agreement, and WorldCover for context. Public metadata and sample access succeeded. This is a provisional screening stack, not a fully verified unrestricted commercial solution: the exact current GloFAS agreement and several contextual rights remain unresolved, while observed gauge data may cost money. The open spatial/plant components alone do not supply a defensible seasonal flow record.

**Most scientifically rigorous route:** the same topology/context stack plus licensed DHM observations, verified project intake/powerhouse/net-head records, field-surveyed elevations, local environmental/geotechnical constraints and truly independent spatial/temporal evaluation. Use HMA only after coverage and datum checks. This requires new data procurement/curation; no download-only solution removes those requirements.

**Fewest code changes:** retain the existing HDX schema and add GLO-30 using `--dem`, after fixing CRS/nodata/derivative handling, checking centerline topology and resolving the HDX rights. Add reviewed labels and Q integration. This preserves the most code but is not the recommended unrestricted foundation. A no-code raster drop-in would still leave invalid training evaluation, normalized-unit exports and incorrect node/segment joins.

## Three fallback paths

1. **Lean geometry-first:** HydroRIVERS Asia + HydroBASINS + GLO-30, with DHM/GloFAS and curated project labels. Prefer this when continental RiverATLAS downloads/attributes are excessive. It preserves routed geometry but requires deriving or joining additional features.
2. **Terrain sensitivity:** NASADEM in place of or alongside GLO-30, with identical flow/network/label inputs. Prefer it when GLO-30 has problematic local artifacts or to quantify terrain sensitivity; harmonize vertical datums and note different epochs/shared SRTM dependencies. MERIT can check routing, not independently certify head.
3. **Gauge access delayed:** use GloFAS and explicitly label results model-based preliminary screening; do not publish independent accuracy or engineering feasibility. Investigate GRDC station holdings as an alternative observational route, but Nepal-specific availability and permitted use remain unverified. Defer learned feasibility and SR claims if the corresponding independent labels are missing.

## Essential unresolved gaps

- No licensed daily DHM flow series or station rating/QC histories obtained.
- No comprehensive reviewed intake–powerhouse dataset, uniform gross/net head definitions, efficiency and environmental-release series.
- No independent suitability/outcome labels or representative rejected/unsuitable site set.
- Insufficient independent Nepal project labels for reliable GATv2 evaluation; unverified planned storage head/Q.
- No full-basin HMA valid-pixel/accuracy assessment or field reference survey.
- HDX redistribution/commercial rights, selected GloFAS terms, protected-area reuse and several project-table licenses need resolution.
- Grid capacity, costs, geology, hazard exposure, land/community constraints are not established by OSM proximity or global rasters.

The immediate implementation order is: define true basin → validate topology and rights → pilot GLO-30 terrain → acquire/validate Q → review project labels → fix masks/units/joins/checkpoint loading → evaluate physical and simple ML baselines → test GATv2/SR only if data support them. Details are in DATA_INTEGRATION_PLAN.md.
