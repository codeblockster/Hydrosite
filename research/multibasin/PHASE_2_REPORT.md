# HydroSite AI Phase 2: acquired multi-basin research foundation

Snapshot: 29 November 2026. The request attachment ends in section 6.2 at `hyd`; this implementation covers the supplied scope and documents unresolved evidence rather than inventing the missing continuation.

## Delivered and validated

The pipeline contains **18,315 Nepal-intersecting reaches**, **4,135 additional upstream-context reaches**, nine named systems and 160 other outlet groups. All source IDs and directed downstream links are preserved. All 28 required DSM tiles are readable and every one of the 21 samples per local reach has valid elevation coverage. Total recorded transfer including the reconnaissance allowance is **1.935 GB**, below 5 GB; the largest acquired file is 1.952 GB, below 2 GB. Original application files and Phase 1 artifacts are preserved.

| Basin | Nepal reaches | Cross-border context | Nepal area* km² | DSM samples | GHR references | DoED box intersections | Tier |
|---|---:|---:|---:|---:|---:|---:|---|
| Babai | 283 | 0 | 3,476.0 | 100.0% | 0 | 0 | B |
| Bagmati | 444 | 0 | 3,609.2 | 100.0% | 1 | 4 | B |
| Gandaki/Narayani | 5,326 | 560 | 32,022.8 | 100.0% | 7 | 84 | B |
| Kamala | 214 | 0 | 2,069.7 | 100.0% | 0 | 0 | B |
| Kankai | 211 | 0 | 1,422.9 | 100.0% | 0 | 17 | B |
| Karnali | 4,694 | 213 | 42,944.5 | 100.0% | 0 | 10 | B |
| Koshi | 3,724 | 2,196 | 27,704.5 | 100.0% | 3 | 76 | B |
| Mahakali | 688 | 1,109 | 5,216.6 | 100.0% | 0 | 5 | B |
| West Rapti | 701 | 0 | 6,489.3 | 100.0% | 0 | 1 | B |

*Areas are non-overlapping display ownership of HydroBASINS level-12 units intersected with the selected Nepal boundary. They are not official government named-basin totals. DoED counts are licence-box intersections, so a box can appear in two systems; do not sum them as unique plants. Full and Nepal-only area, source IDs, sample elevation ranges, station coverage and other systems are in `BASIN_INVENTORY.csv`.

## Basin definitions and readiness

Official DHM coordinates and catchment areas anchor the nine names. Gauge matches are 24-243 m from source reaches and agree with source upstream areas within 10%. Routing determines the selected mainstem outlet; reverse traversal retains upstream drainage across borders. HydroBASINS levels 6, 8 and 12 retain official IDs and Pfafstetter hierarchy. HS identifiers and the named-system association are internal. Individual reach and tributary names remain unknown where absent in the source.

Level-12 polygons are coarser than some border outlet groups. 47 source units associate with more than one group; one owner is selected for map/area accounting while all associations remain available. There are 103 Tier B groups and 66 Tier C groups. Tier B means prototype visualization/network/terrain support, with limited hydrology/labels. Tier C includes groups without independent source-scale polygons. No system is Tier A for validated hydropower prediction. No group is classified D because each has authentic river geography; that does not imply complete catchment or observation coverage.

## Acquired sources and actual evidence

- geoBoundaries Nepal ADM0: administrative footprint; CC BY 4.0; exact source snapshot and checksum in manifest.
- HydroRIVERS v1.0 Asia: geometry, routing, length, area, Strahler order and modeled mean flow. HydroSHEDS product license, not a blanket open redistribution claim.
- HydroBASINS v1c Asia levels 6/8/12: source polygons extracted and CRC checked without downloading the whole regional ZIP.
- RiverATLAS v1.0 Asia: 281 environmental attributes plus network fields, matched to all 22,450 selected reaches. Exact Asia members of the global archive were extracted by ranges and verified. CC BY 4.0. Catalog and source fields retain scaling/vintage information.
- Copernicus GLO-30 AWS release: 28 original COG tiles, about 30 m, DSM, EPSG:4326 / EGM2008. Required attribution and source license remain applicable. No higher-resolution measured DEM or super-resolution output is claimed.
- DHM: 190 official station-location records; seven manually verified published-data periods from the July 2025 list. No measured discharge series was obtained. Procurement instructions are retained separately.
- GloFAS v4 via Open-Meteo: nine model-grid samples for 2000-2020, 69,039 daily values, units m³/s, no null daily values. All are spatially unvalidated and excluded from basin prediction. Four have strong wrong-grid-river diagnostics: Babai, Gandaki/Narayani, Karnali and Mahakali. These are authentic returned model data, **not verified basin discharge records**. Do not use their summaries for site design.
- GloHydroRes: twelve Nepal references reused from Phase 1; eleven have reported head. Provenance varies and intake positions/current operational status remain unverified.
- DoED: 198 operating-register records from the October 15, 2026 page, with licence boxes and capacity; separate government-studied and generation-licence-application source tables. Applications are not construction status. Boxes are not plant/intake coordinates; no supervised labels are created.

RiverATLAS supplies actual compiled forest, land-cover, protected-area proportion, population, road-density, geology and related environmental data. These coarse/vintage-mixed summaries support exploration, not legal exclusion or engineering constraints. No up-to-date transmission-line topology, water-rights allocation, environmental-flow rule, site geology/hazard assessment or authoritative current protected-area boundary was integrated. WorldCover and other higher-detail layers remain supplementary candidates; no download is claimed for them.

## Validation and limitations

Checks cover SHA-256/size, ZIP member CRC, readable vectors and rasters, complete attribute joins, stable unique IDs, upstream context, acyclic source routing, same-system downstream continuity, hierarchy joins, DEM coverage, honest null targets, modeled-series dates/units, gauge matches, original-file preservation and adapter mapping/scaling guards. Machine-readable results are in `QUALITY_REPORT.json`; test output is in `TEST_RESULTS.txt`. The complete graph passed an untrained forward check through the existing GATv2 architecture with shape [22450, 3] and finite values. This is an integration check, not an accuracy result.

There are 1,288 local reaches with negative DSM endpoint drop; these are retained and flagged, not forced to positive head. 169 local terminal reaches lack a downstream geometry for orientation verification. Twenty-one line samples yield approximate river-corridor elevation statistics, not true basin altitude extrema. Source network resolution misses small streams; no centimetre-scale survey or engineering head is inferred. Transboundary terrain is sampled only where needed Nepal tiles also cover it; missing context terrain has explicit masks.

The legacy audit reconfirms hardcoded labels around lines 91 onward, use of the same label mask for training/evaluation near 930-967, unused split masks near 995, output slicing/tiling near 1064 and absent inverse target scaling near 1066, and new untrained inference construction near 1161. Its DEM sampler also lacks CRS transformation. The proposed web platform and DEM super-resolution system are not implemented. These legacy behaviors were preserved for reproducibility; the separate national adapter avoids their data contracts and blocks unsupported prediction export. Do not run the legacy training pipeline as if these scientific defects were repaired there.

## Reproduction and next evidence

See `nepal_data/README.md` for ordered commands, schema, assumptions and licensing. `data/nepal/acquisition_manifest.json` is the source-of-truth acquisition log. `data/nepal/processed/graphs/schema.json` specifies model features. `environment.json` records actual installed versions. Re-run acquisition to resume partial downloads; keep one acquisition process per manifest. Processed hashes are in `OUTPUT_MANIFEST.json`.

The next research gate is measured discharge acquisition and QC, correct GloFAS drainage-cell matching, verified project intake/tailrace/head/design-flow records, independent label semantics and held-out basin evaluation. No automatic contact, purchase, auth bypass, trained accuracy claim, candidate ranking or bankable feasibility result is included.

## Primary source links

[HydroRIVERS](https://www.hydrosheds.org/products/hydrorivers), [HydroBASINS](https://www.hydrosheds.org/products/hydrobasins), [HydroATLAS and attribution](https://www.hydrosheds.org/hydroatlas), [Copernicus DEM distribution](https://registry.opendata.aws/copernicus-dem/), [DHM station locations](https://www.dhm.gov.np/uploads/dhm/downloads/Updated_Location_and_Catchment_Area_of_Hydrological_Stations.pdf), [DHM published-data availability](https://dhm.gov.np/uploads/dhm/downloads/Updated_Published_Station_List_2023.pdf), [Open-Meteo flood documentation](https://open-meteo.com/en/docs/flood-api), [official API model enumeration](https://github.com/open-meteo/open-meteo/blob/main/openapi/flood.yml), [DoED operating register](https://doed.gov.np/pages/powerplantsmorethan1/). Exact raw download URLs and versions are in the manifest.
