# Candidate evidence cards

Checked 2026-11-29. VERIFIED means supported by retrieved metadata/documentation or a stated sample; it does not imply local accuracy. INFERRED marks research judgment. UNKNOWN means unestablished. All 19 candidates lack at least one requested attribute, so fully verified count is zero. URLs identify original publishers or authorized official distributions.

## D01 — HydroATLAS v1 / RiverATLAS

Component score: 79.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: HydroSHEDS / McGill-led team, Linke et al. |
| landing page | VERIFIED: https://www.hydrosheds.org/hydroatlas |
| download or api | VERIFIED: https://api.figshare.com/v2/articles/9890531 |
| geographic coverage | VERIFIED: Global river network |
| temporal coverage | VERIFIED: Static v1; contributing datasets have different epochs |
| spatial resolution | VERIFIED: HydroRIVERS derived from 15 arc-second hydrography |
| temporal resolution | VERIFIED: Static attributes; no daily flow series |
| update frequency | VERIFIED: Versioned release; no live observations |
| format | VERIFIED: Shapefile, geodatabase |
| crs | INFERRED: WGS84; confirm downloaded .prj |
| units | VERIFIED: Attribute-specific, e.g. modeled natural discharge m3/s |
| observations | VERIFIED: About 8.5 million reaches globally; Nepal subset not counted |
| features | VERIFIED: HydroRIVERS routing/IDs plus hydrology, terrain, climate, land use, soils and human-pressure attributes |
| target labels | VERIFIED: No observed head/power/feasibility target; discharge attributes are estimates |
| missingness | UNKNOWN: No vector records sampled |
| methodology | VERIFIED: Harmonized existing global products; WaterGAP-based natural discharge |
| quality control | VERIFIED: Published methods/technical catalog; local validation not performed |
| documentation | VERIFIED: https://data.hydrosheds.org/file/technical-documentation/HydroATLAS_TechDoc_v10.pdf |
| license | VERIFIED: CC BY 4.0 |
| redistribution | VERIFIED: Permitted with attribution under CC BY 4.0 |
| commercial use | VERIFIED: Permitted under CC BY 4.0 |
| authentication | VERIFIED: Metadata API public, unauthenticated sample succeeded |
| download size | VERIFIED: Pinned Figshare RiverATLAS SHP ZIP: 2,418,581,202 bytes; website headline differs |
| processing difficulty | INFERRED: Medium-high: subset large archive and adapt graph |
| scientific relevance | INFERRED: Best single feature foundation; not a complete solution |

Scores are INFERRED judgments:

- relevance 9/10: Routed hydropower feature foundation
- feature_coverage 7/10: Many covariates but no project targets
- quality 8/10: Documented global compilation, not local truth
- geography 9/10: Nepal inside domain
- resolution 6/10: Coarse river support and mixed epochs
- integration 7/10: Vector adapter and large archive
- access_license 9/10: CC BY 4.0 verified
- documentation 9/10: Technical docs, paper and metadata API

## D02 — Copernicus DEM GLO-30

Component score: 78.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: European Union/ESA; DLR and Airbus source elevation |
| landing page | VERIFIED: https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM |
| download or api | VERIFIED: https://registry.opendata.aws/copernicus-dem/ |
| geographic coverage | VERIFIED: Global product; N28E083 tile range-read succeeded |
| temporal coverage | VERIFIED: Main TanDEM-X acquisition 2011–2015; infill dates vary |
| spatial resolution | VERIFIED: GLO-30 nominal 30 m; sampled tile 3600 x 3600 |
| temporal resolution | VERIFIED: Static elevation mosaic |
| update frequency | VERIFIED: Release-based; AWS mirror is 2021 release, not current CDSE release |
| format | VERIFIED: GeoTIFF/COG; sampled single-band float32 |
| crs | VERIFIED: WGS84 geographic; EGM2008 vertical per handbook |
| units | VERIFIED: Elevation metres |
| observations | VERIFIED: 12,960,000 cells in sampled tile header; pixel values not decoded |
| features | VERIFIED: Elevation and companion quality/edit/filling information |
| target labels | VERIFIED: Elevation estimates; not independent high-resolution truth |
| missingness | UNKNOWN: Nodata and valid-pixel fraction not measured |
| methodology | VERIFIED: Radar-derived edited digital surface model with infill |
| quality control | VERIFIED: Product handbook and validation report; global accuracy is not local guarantee |
| documentation | VERIFIED: https://dataspace.copernicus.eu/sites/default/files/media/files/2024-06/geo1988-copernicusdem-spe-002_producthandbook_i5.0.pdf |
| license | VERIFIED: Copernicus DEM free license with source/modified-product notices |
| redistribution | VERIFIED: Distribution requires prescribed attribution notices; retain license |
| commercial use | INFERRED: Use under free license; review exact release agreement for deployment |
| authentication | VERIFIED: AWS tile header accessed without account; CDSE uses registration |
| download size | VERIFIED: Only 16,384-byte header retrieved; full tile not downloaded |
| processing difficulty | INFERRED: Medium: masks, metric derivatives, vertical alignment |
| scientific relevance | INFERRED: Best immediate terrain addition; canopy/buildings, radar errors and narrow gorges matter |

Scores are INFERRED judgments:

- relevance 9/10: Essential terrain input
- feature_coverage 5/10: Terrain only, lacks Q and labels
- quality 8/10: Documented DSM quality/masks
- geography 9/10: Study tile confirmed
- resolution 8/10: 30 m helps screening, not engineering design
- integration 8/10: GeoTIFF fits --dem after sampler fixes
- access_license 9/10: Free license with required notices
- documentation 9/10: Official handbook and tile access verified

## D03 — HydroRIVERS v1

Component score: 76.0/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: HydroSHEDS / WWF and partners |
| landing page | VERIFIED: https://www.hydrosheds.org/products/hydrorivers |
| download or api | VERIFIED: Asia SHP link on official landing page |
| geographic coverage | VERIFIED: Global |
| temporal coverage | VERIFIED: Static v1 |
| spatial resolution | VERIFIED: 15 arc-second source; reaches with area >=10 km2 and/or mean Q >=0.1 m3/s |
| temporal resolution | VERIFIED: Static; long-term Q estimate |
| update frequency | INFERRED: Versioned, not continuous |
| format | VERIFIED: SHP/GDB |
| crs | INFERRED: WGS84; confirm .prj |
| units | VERIFIED: Length km; mean discharge m3/s |
| observations | VERIFIED: About 8.5 million reaches globally |
| features | VERIFIED: Reach geometry, length, order, downstream connectivity, mean Q and basin association |
| target labels | VERIFIED: No project head/capacity/feasibility labels |
| missingness | UNKNOWN: Not established in this audit |
| methodology | VERIFIED: Vectorized HydroSHEDS drainage network |
| quality control | VERIFIED: Technical documentation and Lehner & Grill 2013 methods |
| documentation | VERIFIED: https://data.hydrosheds.org/file/technical-documentation/HydroRIVERS_TechDoc_v10.pdf |
| license | VERIFIED: HydroSHEDS license; scientific, educational, commercial use |
| redistribution | UNKNOWN: Custom redistribution clauses must be reviewed before delivery |
| commercial use | VERIFIED: Permitted subject to HydroSHEDS terms |
| authentication | INFERRED: Official direct download links; payload not downloaded |
| download size | VERIFIED: Asia SHP listed 91 MB |
| processing difficulty | INFERRED: Medium: endpoint adapter and routing audit |
| scientific relevance | INFERRED: Lean network fallback; duplicate of RiverATLAS geometry, not independent validation |

Scores are INFERRED judgments:

- relevance 9/10: Direct routed network
- feature_coverage 5/10: Geometry and limited attributes
- quality 8/10: Published global hydrography
- geography 9/10: Nepal covered
- resolution 6/10: Small channels and diversion layouts unresolved
- integration 8/10: Smaller vector archive
- access_license 8/10: Scientific/commercial use under custom terms
- documentation 9/10: Stable technical documentation

## D04 — HydroBASINS v1

Component score: 69.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: HydroSHEDS / WWF and partners |
| landing page | VERIFIED: https://www.hydrosheds.org/products/hydrobasins |
| download or api | VERIFIED: Asia standard continental/level downloads on landing page |
| geographic coverage | VERIFIED: Global excluding Antarctica |
| temporal coverage | VERIFIED: Static v1 |
| spatial resolution | VERIFIED: 15 arc-second source; 12 nested levels |
| temporal resolution | VERIFIED: Static |
| update frequency | INFERRED: Versioned |
| format | VERIFIED: Shapefile polygons and ancillary pour points |
| crs | INFERRED: WGS84; confirm .prj |
| units | VERIFIED: Area km2; IDs categorical |
| observations | VERIFIED: About 1 million finest-level polygons globally |
| features | VERIFIED: Nested boundaries, Pfafstetter code, routing, area |
| target labels | VERIFIED: No ML outcome targets |
| missingness | UNKNOWN: Not established in this audit |
| methodology | VERIFIED: HydroSHEDS delineation and hierarchical partitioning |
| quality control | VERIFIED: Published delineation methods; local watershed check needed |
| documentation | VERIFIED: Technical documentation linked from official page |
| license | VERIFIED: HydroSHEDS custom license |
| redistribution | UNKNOWN: Review specific agreement |
| commercial use | VERIFIED: Scientific, educational and commercial uses permitted subject to terms |
| authentication | INFERRED: Direct links, no data downloaded |
| download size | UNKNOWN: Not established in this audit |
| processing difficulty | INFERRED: Low-medium: dissolve upstream polygons and cross-check outlet |
| scientific relevance | INFERRED: Required split/boundary aid; not a substitute for site terrain |

Scores are INFERRED judgments:

- relevance 8/10: Replaces invented basin groups
- feature_coverage 3/10: Boundaries only
- quality 8/10: Published hierarchical delineation
- geography 9/10: Nepal covered
- resolution 6/10: 15 arc-second source misses fine divides
- integration 8/10: Simple polygon joins
- access_license 8/10: Custom license terms
- documentation 9/10: Well documented hierarchy

## D05 — MERIT Hydro v1.0.1

Component score: 72.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: Dai Yamazaki and collaborators |
| landing page | VERIFIED: https://global-hydrodynamics.github.io/MERIT_Hydro/ |
| download or api | VERIFIED: Registration and password-protected download linked on official page |
| geographic coverage | VERIFIED: 90N–60S |
| temporal coverage | VERIFIED: v1.0.1 released 2019-06-10; source epochs mixed |
| spatial resolution | VERIFIED: 3 arc-second (~90 m); 5-degree tiles |
| temporal resolution | VERIFIED: Static |
| update frequency | VERIFIED: Versioned release |
| format | VERIFIED: GeoTIFF |
| crs | VERIFIED: WGS84; elevation EGM96 |
| units | VERIFIED: Elevation m; upstream area km2; width m |
| observations | VERIFIED: 6000 x 6000 pixels per tile |
| features | VERIFIED: dir, elv, upa, upg, wth, hnd |
| target labels | VERIFIED: No observed discharge or plant outcomes |
| missingness | UNKNOWN: Not established in this audit |
| methodology | VERIFIED: MERIT DEM and water-mask-based routing |
| quality control | VERIFIED: Published drainage-area comparisons; bifurcations/tunnels are limitations |
| documentation | VERIFIED: https://doi.org/10.1029/2019WR024873 |
| license | VERIFIED: Choice of CC BY-NC 4.0 or ODbL 1.0 |
| redistribution | VERIFIED: Selected license governs derivatives; author requests no whole original-data rehosting without permission |
| commercial use | VERIFIED: ODbL option permits commercial use with obligations; CC BY-NC does not |
| authentication | VERIFIED: Registration/password documented; not obtained |
| download size | UNKNOWN: Not established in this audit |
| processing difficulty | INFERRED: Medium-high |
| scientific relevance | INFERRED: Routing check; conditioned elevation not independent physical head truth |

Scores are INFERRED judgments:

- relevance 8/10: Flow-routing corroboration
- feature_coverage 6/10: Area/direction/terrain, no Q targets
- quality 8/10: Peer-reviewed conditioned hydrography
- geography 9/10: Nepal in domain
- resolution 6/10: 90 m insufficient for local head
- integration 6/10: Raster routing integration
- access_license 6/10: Dual license obligations and registration
- documentation 9/10: Variables and limitations documented

## D06 — DHM Nepal hydrological observations

Component score: 79.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: Nepal Department of Hydrology and Meteorology |
| landing page | VERIFIED: https://www.dhm.gov.np/ |
| download or api | VERIFIED: https://www.dhm.gov.np/uploads/dhm/downloads/Hydrological_Data_Procurement_Process.pdf |
| geographic coverage | VERIFIED: Nepal; station 420 Kali Gandaki at Kotagaun |
| temporal coverage | VERIFIED: Published list gives station 420: 1964–2019; actual delivered completeness unknown |
| spatial resolution | VERIFIED: Gauge points; station 420 coordinates 27.74787N 84.33601E |
| temporal resolution | INFERRED: Request daily mean discharge; delivered schema not inspected |
| update frequency | UNKNOWN: Station/product dependent |
| format | UNKNOWN: Actual delivery format to be agreed |
| crs | VERIFIED: Published station metadata in lat/lon; datum to confirm |
| units | INFERRED: Request m3/s and rating-curve units explicitly |
| observations | UNKNOWN: No flow records obtained |
| features | VERIFIED: Published station IDs, locations and drainage areas; requested flow/QC not acquired |
| target labels | INFERRED: Observed Q can calibrate/evaluate hydrology; cannot label feasibility |
| missingness | UNKNOWN: Actual daily series absent |
| methodology | INFERRED: Gauge and rating-curve discharge; request station-specific methods |
| quality control | UNKNOWN: QC flags/rating uncertainty not acquired |
| documentation | VERIFIED: https://dhm.gov.np/uploads/dhm/downloads/Published_Station_List_2019_Final1.pdf |
| license | UNKNOWN: Procurement-specific agreement required |
| redistribution | UNKNOWN: Do not assume permitted |
| commercial use | UNKNOWN: Request explicitly |
| authentication | VERIFIED: Formal request and institutional documents; cost quotation procedure |
| download size | UNKNOWN: Not quoted |
| processing difficulty | INFERRED: High acquisition effort, moderate table processing |
| scientific relevance | INFERRED: Best scientific flow anchor; procurement is a blocker, not replaced by simulated truth |

Scores are INFERRED judgments:

- relevance 10/10: Essential observed-flow evidence
- feature_coverage 6/10: Q and station metadata, not all targets
- quality 9/10: Agency observations subject to rating/QC error
- geography 10/10: Kaligandaki station confirmed
- resolution 9/10: Long history, daily series must be procured
- integration 5/10: Request and station alignment needed
- access_license 3/10: Costs and reuse agreement unresolved
- documentation 7/10: Station/procurement documents available

## D07 — CEMS GloFAS historical discharge

Component score: 73.0/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: Copernicus CEMS / EC-JRC / ECMWF |
| landing page | VERIFIED: https://ewds.climate.copernicus.eu/datasets/cems-glofas-historical?tab=overview |
| download or api | VERIFIED: https://ewds.climate.copernicus.eu/how-to-api |
| geographic coverage | VERIFIED: Global except Antarctica |
| temporal coverage | VERIFIED: Catalog: 1979 to near real time for v4/v5 |
| spatial resolution | VERIFIED: 0.05 degree |
| temporal resolution | VERIFIED: Daily |
| update frequency | VERIFIED: Intermediate daily; consolidated monthly |
| format | VERIFIED: GRIB2 and NetCDF4; sample via Open-Meteo JSON |
| crs | VERIFIED: Regular geographic grid |
| units | VERIFIED: Q m3/s; upstream area m2 |
| observations | VERIFIED: 7 daily modeled values sampled via secondary access, not direct EWDS |
| features | VERIFIED: River discharge, snow, soil wetness, runoff; auxiliary upstream area |
| target labels | VERIFIED: Modeled Q, never independent observed truth |
| missingness | VERIFIED: 0/7 missing in one January 2020 sample; unrepresentative of archive |
| methodology | VERIFIED: LISFLOOD driven by ERA5 |
| quality control | VERIFIED: Operational documentation; no Nepal skill measured here |
| documentation | VERIFIED: https://confluence.ecmwf.int/spaces/CEMS/pages/242067380/Auxiliary+Data |
| license | VERIFIED: CEMS-FLOODS datasets licence named in EWDS |
| redistribution | UNKNOWN: Exact current terms not fully inspected |
| commercial use | UNKNOWN: Confirm current CEMS-FLOODS agreement |
| authentication | VERIFIED: EWDS account, token and accepted terms needed for original API; metadata public |
| download size | INFERRED: Subset-dependent; 7-day JSON sample 403 bytes |
| processing difficulty | INFERRED: Medium-high: routed grid matching and calibration |
| scientific relevance | INFERRED: Best provisional flow product, conditional on gauges; version documentation conflicts require pinning |

Scores are INFERRED judgments:

- relevance 9/10: Long flow series for preliminary screening
- feature_coverage 5/10: Q plus hydrology, no observed site labels
- quality 7/10: Hydrological simulation with local bias
- geography 9/10: Nepal domain coverage
- resolution 7/10: 5 km daily misses tributaries
- integration 6/10: EWDS extraction and routing match
- access_license 7/10: Account/license acceptance required
- documentation 9/10: Current catalog and version documentation

## D08 — GloHydroRes v2 record / vs1 CSV

Component score: 72.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: Jignesh Shah et al., Utrecht University; Zenodo |
| landing page | VERIFIED: https://zenodo.org/records/14526360 |
| download or api | VERIFIED: https://zenodo.org/records/14526360/files/GloHydroRes_vs1.csv?download=1 |
| geographic coverage | VERIFIED: 128 countries advertised; 12 Nepal records parsed |
| temporal coverage | VERIFIED: 2024-12-19 release; mixed plant commissioning years |
| spatial resolution | VERIFIED: Plant/dam points, not reach measurements |
| temporal resolution | VERIFIED: Static registry |
| update frequency | UNKNOWN: No regular update schedule established |
| format | VERIFIED: CSV/XLSX |
| crs | INFERRED: Geographic lat/lon; formal datum not established |
| units | VERIFIED: capacity_mw, head_m, dam_height_m; reservoir units in names |
| observations | VERIFIED: 7,778 unique IDs parsed versus 7,775 advertised; 29 fields; 12 Nepal rows |
| features | VERIFIED: Plant type, capacity, coordinates, head, dam/reservoir attributes and per-field sources |
| target labels | VERIFIED: Reported head/capacity available; no independent feasibility or Q |
| missingness | VERIFIED: Nepal: head 1/12 missing; capacity/coordinates 0/12; dam height 7/12; reservoir name 12/12 |
| methodology | VERIFIED: Compilation/integration of existing open inventories and sources |
| quality control | INFERRED: Provenance aids review, but each training label needs primary verification |
| documentation | VERIFIED: https://zenodo.org/records/14526360/files/README.txt?download=1 |
| license | VERIFIED: CC BY 4.0 |
| redistribution | VERIFIED: With attribution under CC BY 4.0 |
| commercial use | VERIFIED: CC BY 4.0 permits; preserve attribution and field provenance |
| authentication | VERIFIED: None for successful CSV request |
| download size | VERIFIED: 2,121,028 bytes retrieved |
| processing difficulty | INFERRED: Low parsing; high label review effort |
| scientific relevance | INFERRED: Best obtainable small label seed, insufficient for robust GAT training |

Scores are INFERRED judgments:

- relevance 9/10: Actual head/capacity seed labels
- feature_coverage 6/10: No discharge or feasibility target
- quality 6/10: Mixed secondary field sources
- geography 7/10: Only 12 Nepal plants
- resolution 6/10: Plant points lack full hydraulic layouts
- integration 8/10: Small CSV maps readily
- access_license 9/10: CC BY 4.0 and successful download
- documentation 7/10: README and provenance columns; count discrepancy

## D09 — DoED project registers and primary project reports

Component score: 73.0/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: Department of Electricity Development, Nepal; project documents from operators/government |
| landing page | VERIFIED: https://www.doed.gov.np/pages/gonunderstudy/ |
| download or api | VERIFIED: Public HTML tables and linked government reports; no stable dataset API verified |
| geographic coverage | VERIFIED: Nepal |
| temporal coverage | VERIFIED: Under-study page dated 2026-10-15 |
| spatial resolution | VERIFIED: Project coordinate ranges |
| temporal resolution | VERIFIED: Administrative snapshots |
| update frequency | UNKNOWN: No guaranteed schedule |
| format | VERIFIED: HTML/PDF |
| crs | UNKNOWN: DMS coordinates provided, datum unspecified |
| units | VERIFIED: Capacity MW; DMS coordinate bounds |
| observations | UNKNOWN: All operating/project tables not enumerated |
| features | VERIFIED: Name, river, capacity, coordinate ranges, administrative status |
| target labels | VERIFIED: Planned capacity is not observed power; no feasibility ground truth |
| missingness | UNKNOWN: Full inventory not parsed |
| methodology | VERIFIED: Administrative project register |
| quality control | INFERRED: Reconcile status/date/design revisions with as-built reports |
| documentation | VERIFIED: https://openjicareport.jica.go.jp/pdf/12387999_02.pdf |
| license | UNKNOWN: Open redistribution license not found |
| redistribution | UNKNOWN: Not established in this audit |
| commercial use | UNKNOWN: Not established in this audit |
| authentication | VERIFIED: Viewed page without account |
| download size | UNKNOWN: Report-dependent |
| processing difficulty | INFERRED: High curation; unit and coordinate normalization |
| scientific relevance | INFERRED: Primary verification route for plant labels; storage 640 MW confirmed but head not verified |

Scores are INFERRED judgments:

- relevance 9/10: Project status and capacity verification
- feature_coverage 6/10: Some technical attributes require separate reports
- quality 8/10: Government record, planned values not outcomes
- geography 10/10: Nepal-specific
- resolution 6/10: Project areas not exact intakes
- integration 5/10: HTML/PDF manual curation
- access_license 4/10: Public viewing not open data license
- documentation 7/10: Dated tables but fragmented documentation

## D10 — HMA 8-meter DEM Mosaics v1

Component score: 64.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: David Shean / NASA NSIDC DAAC |
| landing page | VERIFIED: https://nsidc.org/data/hma_dem8m_mos/versions/1 |
| download or api | VERIFIED: https://cmr.earthdata.nasa.gov/search/granules.json?short_name=HMA_DEM8m_MOS&version=1&bounding_box=83,28,84,29&page_size=2 |
| geographic coverage | VERIFIED: Discontinuous HMA glacier/snow regions, 26–46N 67–103E bounding extent |
| temporal coverage | VERIFIED: 2002-01-28 to 2016-11-24 |
| spatial resolution | VERIFIED: 8 m |
| temporal resolution | VERIFIED: Varies by imagery |
| update frequency | VERIFIED: Static v1 |
| format | VERIFIED: GeoTIFF; PNG browse |
| crs | UNKNOWN: Landing page WGS84 does not establish each raster projection or vertical datum; inspect files/guide |
| units | VERIFIED: Elevation metres |
| observations | VERIFIED: CMR returned tiles 673 and 640 for limited query; not a complete tile count |
| features | VERIFIED: Stereo elevation mosaics |
| target labels | INFERRED: Potential reference elevation after independence/quality checks |
| missingness | UNKNOWN: No pixel masks/validity measured |
| methodology | VERIFIED: Very-high-resolution commercial optical stereo imagery |
| quality control | INFERRED: Need stable-terrain co-registration and cloud/snow checks |
| documentation | VERIFIED: User guide linked on landing page |
| license | UNKNOWN: Citation required; full redistribution/commercial terms not verified |
| redistribution | UNKNOWN: Not established in this audit |
| commercial use | UNKNOWN: Not established in this audit |
| authentication | VERIFIED: Earthdata Login required for raster access; CMR metadata public |
| download size | VERIFIED: Two granule metadata sizes: 17.903 and 79.7043 MB; data not retrieved |
| processing difficulty | INFERRED: High |
| scientific relevance | INFERRED: Conditional reference; reject basin-wide coverage claims until mask audit |

Scores are INFERRED judgments:

- relevance 7/10: Potential independent SR reference
- feature_coverage 4/10: Elevation only
- quality 8/10: Stereo-derived, terrain artifacts remain
- geography 6/10: Two intersecting tiles, not basin completeness
- resolution 9/10: 8 m reference but old/mixed epochs
- integration 5/10: Datum/coregistration/masks needed
- access_license 6/10: Earthdata login; complete reuse terms unresolved
- documentation 8/10: Official guide and CMR metadata

## D11 — NASADEM HGT v001

Component score: 68.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: NASA JPL / LP DAAC |
| landing page | VERIFIED: https://doi.org/10.5067/MEaSUREs/NASADEM/NASADEM_HGT.001 |
| download or api | VERIFIED: CMR API; see samples/nasadem_granules.json |
| geographic coverage | VERIFIED: Near-global SRTM region including Nepal |
| temporal coverage | VERIFIED: Main SRTM acquisition February 2000 |
| spatial resolution | VERIFIED: 1 arc-second |
| temporal resolution | VERIFIED: Static |
| update frequency | VERIFIED: Versioned v001 |
| format | VERIFIED: HGT elevation product; inspect downloaded package representation |
| crs | INFERRED: WGS84 geographic, EGM96 heights; verify metadata before fusion |
| units | VERIFIED: Elevation metres |
| observations | VERIFIED: 2 CMR granules returned in test query |
| features | VERIFIED: Height, source/count information, water mask |
| target labels | VERIFIED: No head/power/feasibility labels |
| missingness | UNKNOWN: No pixels decoded |
| methodology | VERIFIED: SRTM reprocessing with auxiliary data/void improvement |
| quality control | VERIFIED: Published processing; local validation absent |
| documentation | VERIFIED: https://developers.google.com/earth-engine/datasets/catalog/NASA_NASADEM_HGT_001 |
| license | VERIFIED: NASA-produced data reuse permitted under NASA data guidance |
| redistribution | INFERRED: Follow NASA acknowledgment/data guidance |
| commercial use | INFERRED: NASA reuse policy applies; preserve source acknowledgment |
| authentication | VERIFIED: CMR public; Earthdata data access route |
| download size | UNKNOWN: Subset-dependent |
| processing difficulty | INFERRED: Medium |
| scientific relevance | INFERRED: Alternative terrain, not independent of SRTM-based routing or RTC DEM |

Scores are INFERRED judgments:

- relevance 7/10: Terrain fallback and sensitivity check
- feature_coverage 4/10: Elevation/masks only
- quality 8/10: Reprocessed SRTM, not survey truth
- geography 9/10: Nepal granules confirmed
- resolution 7/10: 30 m and 2000 epoch
- integration 7/10: Raster adapter similar to GLO-30
- access_license 8/10: NASA reuse guidance, authentication for downloads
- documentation 8/10: DOI and CMR metadata

## D12 — ALOS PALSAR radiometrically terrain-corrected imagery

Component score: 46.0/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: JAXA / ASF DAAC |
| landing page | VERIFIED: https://docs.asf.alaska.edu/datasets/palsar/ |
| download or api | VERIFIED: ASF Search/Vertex access linked in documentation |
| geographic coverage | UNKNOWN: Exact Kaligandaki RTC scenes not verified |
| temporal coverage | VERIFIED: ALOS-1 2006–2011 mission |
| spatial resolution | VERIFIED: High-resolution RTC pixel spacing 12.5 m |
| temporal resolution | INFERRED: Scene acquisition dates |
| update frequency | INFERRED: Archive |
| format | VERIFIED: Floating-point GeoTIFF SAR power; ancillary DEM |
| crs | VERIFIED: UTM geocoded RTC |
| units | VERIFIED: Backscatter power, not terrain metres; ancillary DEM separate |
| observations | UNKNOWN: Not established in this audit |
| features | VERIFIED: Terrain-corrected SAR and ancillary layers |
| target labels | VERIFIED: UNSUITABLE as independent 12.5 m elevation truth; source DEMs include SRTM/NED |
| missingness | UNKNOWN: Not established in this audit |
| methodology | VERIFIED: Terrain correction of L1.1 SAR using existing DEM |
| quality control | INFERRED: Need shadow/layover/speckle masks |
| documentation | VERIFIED: https://www.earthdata.nasa.gov/s3fs-public/2024-10/ASF-SAR-ALOS-PALSAR-RTC-User-Guide.pdf |
| license | UNKNOWN: Exact selected product terms not verified |
| redistribution | UNKNOWN: Not established in this audit |
| commercial use | UNKNOWN: Not established in this audit |
| authentication | INFERRED: Earthdata/ASF access; not exercised |
| download size | UNKNOWN: Not established in this audit |
| processing difficulty | INFERRED: High for optional multimodal encoder |
| scientific relevance | INFERRED: Optional backscatter only; not the reference DEM promised in repository plans |

Scores are INFERRED judgments:

- relevance 4/10: Optional predictor, fails proposed DEM label role
- feature_coverage 2/10: SAR intensity not new elevation
- quality 7/10: Documented correction chain
- geography 5/10: Nepal RTC footprint not verified
- resolution 6/10: 12.5 m pixels do not imply DEM accuracy
- integration 4/10: New image encoder needed
- access_license 5/10: Access/footprints/terms need confirmation
- documentation 8/10: ASF explicitly explains source DEMs

## D13 — CHIRPS v3

Component score: 60.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: UCSB Climate Hazards Center with USGS collaborators |
| landing page | VERIFIED: https://www.chc.ucsb.edu/data/chirps3 |
| download or api | VERIFIED: https://data.chc.ucsb.edu/products/CHIRPS/v3.0/ |
| geographic coverage | VERIFIED: Land, 60N–60S |
| temporal coverage | VERIFIED: 1981 to near present |
| spatial resolution | VERIFIED: 0.05 degree |
| temporal resolution | VERIFIED: Sampled README: pentadal through annual; daily product choice needs separate verification |
| update frequency | VERIFIED: Preliminary after pentads; final monthly |
| format | VERIFIED: NetCDF, GeoTIFF, BIL and browse PNG |
| crs | INFERRED: Geographic regular grid; verify raster metadata |
| units | INFERRED: Precipitation mm per accumulation period; verify each product |
| observations | UNKNOWN: Not established in this audit |
| features | VERIFIED: Gridded precipitation |
| target labels | VERIFIED: Not discharge or feasibility |
| missingness | UNKNOWN: No pixel time series sampled |
| methodology | VERIFIED: Thermal-infrared estimates blended with stations |
| quality control | INFERRED: Validate local orographic/snow bias against independent gauges |
| documentation | VERIFIED: https://data.chc.ucsb.edu/products/CHIRPS/v3.0/README-CHIRPSv3.0.txt |
| license | VERIFIED: CHC states CHIRPS public domain; v3 paper metadata also mentions CC BY 4.0 |
| redistribution | INFERRED: Retain attribution and archive selected release terms; reconcile mixed wording |
| commercial use | INFERRED: Public-domain statement supports reuse; archive release rights |
| authentication | VERIFIED: README retrieved without account |
| download size | VERIFIED: README 7,585 bytes; raster volume not measured |
| processing difficulty | INFERRED: Medium |
| scientific relevance | INFERRED: Forcing/cross-check, not a replacement for Q observations; v2 production ends after Dec 2026 |

Scores are INFERRED judgments:

- relevance 6/10: Hydrological forcing context
- feature_coverage 3/10: Rainfall only
- quality 7/10: Gauge/satellite blend with mountain bias
- geography 9/10: Nepal within 60N–60S
- resolution 6/10: 0.05 degree and pentad/monthly adequate context
- integration 6/10: Catchment aggregation required
- access_license 8/10: Public data portal; product attribution retained
- documentation 8/10: README sampled, v2 transition documented

## D14 — ERA5-Land hourly

Component score: 62.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: ECMWF / Copernicus Climate Change Service |
| landing page | VERIFIED: https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land |
| download or api | VERIFIED: CDS download/API; point time-series sibling supports CSV/NetCDF |
| geographic coverage | VERIFIED: Global |
| temporal coverage | VERIFIED: 1950 to present |
| spatial resolution | VERIFIED: 0.1 degree distributed, 9 km native |
| temporal resolution | VERIFIED: Hourly |
| update frequency | VERIFIED: Daily |
| format | VERIFIED: GRIB main archive; point time-series product NetCDF/CSV |
| crs | VERIFIED: Regular latitude-longitude |
| units | VERIFIED: Temperature K; precipitation accumulation m; variable-specific snow/soil units |
| observations | UNKNOWN: Not established in this audit |
| features | VERIFIED: Temperature, precipitation, snow, soil, land-surface variables |
| target labels | VERIFIED: No observed reach discharge or project suitability |
| missingness | UNKNOWN: No values sampled |
| methodology | VERIFIED: Offline land-model replay forced by ERA5 |
| quality control | VERIFIED: Official uncertainty caveats; local skill not tested |
| documentation | VERIFIED: https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land-timeseries |
| license | VERIFIED: CC-BY licence named by current catalog |
| redistribution | INFERRED: Attribution and applicable catalog terms |
| commercial use | INFERRED: CC-BY permits with terms |
| authentication | VERIFIED: CDS login and accepted license |
| download size | UNKNOWN: Subset-dependent |
| processing difficulty | INFERRED: Medium-high |
| scientific relevance | INFERRED: Useful forcing; shares ERA5 lineage with GloFAS, so not independent validation |

Scores are INFERRED judgments:

- relevance 6/10: Climate/snow forcing
- feature_coverage 4/10: Several drivers but not channel Q
- quality 8/10: Physically consistent reanalysis, not local observations
- geography 9/10: Global Nepal coverage
- resolution 5/10: 9 km native cannot resolve steep gradients
- integration 5/10: Accumulation/time conversion needed
- access_license 8/10: CC-BY named; account acceptance needed
- documentation 9/10: Maintained official catalog

## D15 — ESA WorldCover 2021 v200

Component score: 65.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: ESA WorldCover consortium |
| landing page | VERIFIED: https://esa-worldcover.org/en/data-access |
| download or api | VERIFIED: https://github.com/ESA-WorldCover/esa-worldcover-datasets |
| geographic coverage | VERIFIED: Global land |
| temporal coverage | VERIFIED: 2021; 2020 is different algorithm version |
| spatial resolution | VERIFIED: 10 m |
| temporal resolution | VERIFIED: Annual map snapshot |
| update frequency | VERIFIED: Separate 2020/2021 releases; no live update verified |
| format | VERIFIED: GeoTIFF |
| crs | INFERRED: WGS84; confirm tile |
| units | VERIFIED: Land-cover category codes |
| observations | UNKNOWN: Not established in this audit |
| features | VERIFIED: Land-cover classes; annual composites separate products |
| target labels | VERIFIED: Land-cover labels only, not feasibility |
| missingness | UNKNOWN: No tile sampled |
| methodology | VERIFIED: Sentinel-1/2-derived classification |
| quality control | VERIFIED: Product user manual/validation documentation |
| documentation | VERIFIED: https://worldcover2021.esa.int/data/docs/WorldCover_PUM_V2.0.pdf |
| license | VERIFIED: CC BY 4.0 |
| redistribution | VERIFIED: Attribution required |
| commercial use | VERIFIED: Allowed under CC BY 4.0 |
| authentication | INFERRED: Official download channels vary; not sampled |
| download size | UNKNOWN: Selected tile size not verified |
| processing difficulty | INFERRED: Low-medium; nearest/mode resampling |
| scientific relevance | INFERRED: Supports screening criteria, never legal protected status or site suitability truth |

Scores are INFERRED judgments:

- relevance 6/10: Land-cover constraints and stratification
- feature_coverage 3/10: No engineering targets
- quality 8/10: Validated classification, errors local
- geography 9/10: Global Nepal coverage
- resolution 8/10: 10 m but 2021 snapshot
- integration 7/10: Categorical raster straightforward
- access_license 9/10: CC BY 4.0
- documentation 8/10: Official manual and source repository

## D16 — OpenStreetMap Nepal extract

Component score: 59.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: OSM contributors; Geofabrik distribution |
| landing page | VERIFIED: https://download.geofabrik.de/asia/nepal.html |
| download or api | VERIFIED: https://download.geofabrik.de/asia/nepal/ |
| geographic coverage | VERIFIED: Nepal extract; upstream transboundary areas need additional coverage |
| temporal coverage | VERIFIED: Dated snapshots; current extent file retrieved |
| spatial resolution | VERIFIED: Vector features; no uniform map resolution |
| temporal resolution | VERIFIED: Snapshot/edit history |
| update frequency | VERIFIED: Dated daily extracts listed |
| format | VERIFIED: PBF, SHP/GPKG extracts |
| crs | VERIFIED: Geographic coordinates; metric distances require projection |
| units | VERIFIED: Tag-specific, geometry lon/lat |
| observations | UNKNOWN: Not established in this audit |
| features | VERIFIED: Roads, rivers and mapped infrastructure; power tags require full PBF where absent in free SHP |
| target labels | VERIFIED: No reliable head/discharge/feasibility target |
| missingness | UNKNOWN: Feature completeness not evaluated; boundary sample is not feature data |
| methodology | VERIFIED: Collaborative mapping |
| quality control | INFERRED: Cross-check NEA grid and imagery; omission is not absence |
| documentation | VERIFIED: https://www.openstreetmap.org/copyright |
| license | VERIFIED: ODbL 1.0 |
| redistribution | VERIFIED: Attribution/share-alike database obligations |
| commercial use | VERIFIED: Permitted subject to ODbL |
| authentication | VERIFIED: Extent file accessible without account |
| download size | VERIFIED: Listing around 396 MB PBF / 1 GB SHP; only 7,424-byte extent downloaded |
| processing difficulty | INFERRED: Medium |
| scientific relevance | INFERRED: Optional infrastructure proxy; proximity is not available interconnection capacity |

Scores are INFERRED judgments:

- relevance 6/10: Access/grid/waterway context
- feature_coverage 4/10: Road/power tags but no engineering capacity
- quality 5/10: Volunteer completeness varies
- geography 9/10: Nepal extract exists
- resolution 6/10: Detailed geometry, unknown local accuracy
- integration 6/10: PBF filtering and tag handling
- access_license 8/10: ODbL obligations
- documentation 8/10: Documented extract and license

## D17 — Protected Planet protected/conserved areas

Component score: 59.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: UNEP-WCMC / IUCN |
| landing page | VERIFIED: https://www.protectedplanet.net/en/legal |
| download or api | VERIFIED: Protected Planet country/data download portal, terms required |
| geographic coverage | VERIFIED: Global database; Nepal subset not downloaded |
| temporal coverage | UNKNOWN: Selected release date not pinned |
| spatial resolution | VERIFIED: Polygons and points; variable boundary precision |
| temporal resolution | INFERRED: Dated database snapshot |
| update frequency | UNKNOWN: Current release schedule not confirmed |
| format | INFERRED: Vector country download; confirm selected release |
| crs | UNKNOWN: Not established in this audit |
| units | INFERRED: Area/geometry and categorical designation |
| observations | UNKNOWN: Not established in this audit |
| features | VERIFIED: Protected/conserved site designation and boundaries/points |
| target labels | VERIFIED: Not feasibility labels; designation requires local interpretation |
| missingness | UNKNOWN: Nepal completeness/point-only records not measured |
| methodology | VERIFIED: Protected-area records compiled from data holders |
| quality control | INFERRED: Cross-check DNPWC/NTNC official boundaries and gazettes |
| documentation | VERIFIED: https://www.protectedplanet.net/en/legal |
| license | VERIFIED: Restricted terms, current legal page uses WDPCA name; older WDPA references exist |
| redistribution | VERIFIED: Prohibits redistributing database in whole/part through downloadable maps/services under standard terms |
| commercial use | VERIFIED: Standard access does not grant unrestricted commercial reuse |
| authentication | UNKNOWN: Country download not attempted |
| download size | UNKNOWN: Not established in this audit |
| processing difficulty | INFERRED: Medium, with licensing gate |
| scientific relevance | INFERRED: Conditional screening overlay; do not bundle into commercial platform without suitable rights |

Scores are INFERRED judgments:

- relevance 7/10: Important environmental screening
- feature_coverage 3/10: Designation only
- quality 8/10: Authoritative compilation, not exhaustive legal determination
- geography 8/10: Nepal site completeness untested
- resolution 6/10: Boundary quality varies
- integration 5/10: Country vector overlay
- access_license 2/10: Commercial/redistribution restrictions
- documentation 8/10: Published terms and manual

## D18 — SoilGrids

Component score: 54.0/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: ISRIC – World Soil Information |
| landing page | VERIFIED: https://isric.org/explore/soilgrids/ |
| download or api | VERIFIED: SoilGrids portal/download services linked from official page |
| geographic coverage | VERIFIED: Global |
| temporal coverage | UNKNOWN: Profile dates mixed; no selected release pinned |
| spatial resolution | VERIFIED: 250 m |
| temporal resolution | VERIFIED: Static predicted properties, not soil time series |
| update frequency | UNKNOWN: Not established in this audit |
| format | INFERRED: Raster services/downloads; select documented GeoTIFF products |
| crs | UNKNOWN: Check chosen delivery grid |
| units | UNKNOWN: Property-specific scale factors must be verified before ingest |
| observations | UNKNOWN: Not established in this audit |
| features | VERIFIED: Texture, carbon, density, pH and other soil properties at six depth intervals; quantile uncertainty |
| target labels | VERIFIED: Not hydropower targets; not geotechnical ground truth |
| missingness | UNKNOWN: No local samples |
| methodology | VERIFIED: ML predictions from WoSIS profiles and environmental covariates |
| quality control | VERIFIED: Prediction intervals supplied; local accuracy untested |
| documentation | VERIFIED: https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html |
| license | VERIFIED: CC BY 4.0 |
| redistribution | VERIFIED: Attribution required |
| commercial use | VERIFIED: Allowed under CC BY 4.0 |
| authentication | UNKNOWN: Selected download service not tested |
| download size | UNKNOWN: Not established in this audit |
| processing difficulty | INFERRED: Medium |
| scientific relevance | INFERRED: Optional basin-model predictor; cannot certify foundations or landslide safety |

Scores are INFERRED judgments:

- relevance 4/10: Optional rainfall-runoff/erosion context
- feature_coverage 3/10: Soil properties only
- quality 7/10: ML estimates with uncertainty
- geography 9/10: Global
- resolution 5/10: 250 m coarse for site geology
- integration 5/10: Depth/unit harmonization
- access_license 9/10: CC BY 4.0
- documentation 8/10: Official FAQ and uncertainty documentation

## D19 — Nepal Watercourses - Rivers (local HDX Survey Department layer)

Component score: 61.5/100. **UNSUITABLE: does not meet all essential hydropower requirements**

| Attribute | Evidence |
|---|---|
| publisher | VERIFIED: Survey Department, Nepal; hosted by HDX |
| landing page | VERIFIED: https://data.humdata.org/dataset/248e54c6-f113-4bd3-8083-a5d4a9eb5f79 |
| download or api | VERIFIED: https://data.humdata.org/api/3/action/package_show?id=248e54c6-f113-4bd3-8083-a5d4a9eb5f79 |
| geographic coverage | VERIFIED: Nepal; line tributaries plus companion polygon resource |
| temporal coverage | VERIFIED: Resource last modified 2015-11-24; survey epoch unresolved |
| spatial resolution | VERIFIED: Metadata map scale 1:25000/50000, not a pixel resolution |
| temporal resolution | VERIFIED: Static mapping |
| update frequency | UNKNOWN: No guaranteed updates |
| format | VERIFIED: SHP/DBF/PRJ; both local ZIP archives inventoried |
| crs | VERIFIED: WGS84 geographic .prj |
| units | INFERRED: LENGTH probably legacy projected metres; recompute rather than assume |
| observations | VERIFIED: 1,150,184 DBF rows; clipped output 84,870 |
| features | VERIFIED: FNODE_, TNODE_, LPOLY_, RPOLY_, LENGTH, HYDRO_LN_, HYDRO_LN_I, FCODE, FEATURES |
| target labels | VERIFIED: None of elevation, discharge, head, capacity or feasibility |
| missingness | VERIFIED: First 10000 national rows: 1 blank FEATURES; clipped sample includes 278 banks and 111 body arcs |
| methodology | VERIFIED: Survey Department cartographic layer; source XML contains projection lineage |
| quality control | UNKNOWN: Hydrological orientation/ID uniqueness not verified; self-loops observed |
| documentation | VERIFIED: Local .shp.xml and samples/hdx_metadata.json |
| license | VERIFIED: HDX Other; local XML limits purpose, transfer and publication |
| redistribution | UNKNOWN: Treat as blocked pending rights clarification |
| commercial use | UNKNOWN: Not established; no OSM license applies |
| authentication | VERIFIED: Metadata API accessed publicly; archives already local |
| download size | VERIFIED: HDX lists line ZIP 183985545 bytes; polygon ZIP 65282854 bytes |
| processing difficulty | INFERRED: Low schema change, high topology/rights remediation |
| scientific relevance | INFERRED: Minimal-code geometry option only if topology and rights resolved |

Scores are INFERRED judgments:

- relevance 8/10: Existing local river geometry
- feature_coverage 4/10: No elevation/Q/target labels
- quality 5/10: Old mapping with mixed bank/body arcs
- geography 8/10: Nepal only; main-river polygons needed
- resolution 6/10: 1:25k/50k map scale, dates uncertain
- integration 9/10: Exact current schema
- access_license 2/10: Other license and restrictive XML
- documentation 4/10: Conflicting XML and old parser report
