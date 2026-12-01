# HydroSite AI dataset discovery and scientific suitability

Date: 2026-11-29. Research order: repository investigation → requirements → targeted internet searches → primary metadata/license checks → bounded samples → scoring → integration design. **No single dataset satisfies the essential requirements.** Nineteen plausible products/source collections are scored; none is fully verified across every requested attribute. This is not a claim that none is usable: important metadata and several samples were verified, while local completeness, rights or independent target quality remain unresolved.

This report is accompanied by `CANDIDATE_EVIDENCE.md` and `candidate_evidence.json`, which are integral field-by-field evidence appendices. Every requested candidate attribute is explicitly VERIFIED, INFERRED or UNKNOWN. `DATASET_COMPARISON.csv` contains all eight scores, rationales, URLs, coverage, licensing, access, size and complexity fields. `DATASET_SOURCES.md` contains primary references and failed-access notes. Actual tests are separated in `DATASET_VALIDATION.md`.

## Project-specific conclusions

HydroSite AI needs connected river geometry, trustworthy basin definitions, physical elevation and flow, and independently sourced project/reference labels. Its current two-label GATv2 model cannot establish accuracy. The supplied map export also lacks a correct node-to-segment join and inverse target scaling. Those failures are independent of dataset selection and must be fixed before comparing models. See the file/line evidence in PROJECT_ANALYSIS.md.

The original HDX layer is local Survey Department cartography, not an OSM extract. Its line and polygon resources have different roles; a river-bank boundary is not automatically a channel centerline. Direct metadata retrieval confirmed the license identifier `hdx-other`; local XML contains restrictive use and transfer terms. It is therefore a conditional legacy input, not the recommended redistributable data foundation. [HDX metadata](https://data.humdata.org/api/3/action/package_show?id=248e54c6-f113-4bd3-8083-a5d4a9eb5f79).

## Search methodology and coverage

The seven requirement families below each received at least five distinct strategies: regional authoritative records, global alternatives, technical variable synonyms, original research, and documentation/access verification. Queries were executed, not merely proposed. `search_log.json` preserves 33 later-stage query strings; earlier direct searches and opened source pages are listed in the source ledger. Some searches returned irrelevant results; these were excluded, and third-party claims were used only to discover primary sources.

| Requirement | Five executed search strategies and examples | Outcome |
|---|---|---|
| R1 network/basin | Nepal watercourses/Survey Department provenance; river centerline topology in Kaligandaki; HydroRIVERS NEXT_DOWN Asia; HydroBASINS Pfafstetter boundaries; MERIT Hydro upstream area/routing plus HydroATLAS technical catalog | RiverATLAS/HydroRIVERS/HydroBASINS and MERIT retained; local layer sampled |
| R2 terrain | Copernicus GLO-30 handbook/masks; NASADEM HGT acquisition/CMR; Kaligandaki DEM accuracy studies; FABDEM terrain/rights; JAXA AW3D30/OpenTopography alternatives | GLO-30 and NASADEM retained; FABDEM primary timeout and license conflict unresolved |
| R3 flow | DHM procurement; station 420/Kotagaun daily streamflow; GRDC Nepal holdings; GloFAS historical/API/versions; Kaligandaki flow and environmental-flow studies | DHM observational route plus GloFAS provisional simulation; no gauge series acquired |
| R4 labels | DoED operating/under-study lists; NEA Kaligandaki head/discharge; storage project's 640 MW/183.4 m design; Zenodo/Figshare hydropower head/capacity datasets; JICA/government hydropower planning and original studies | GloHydroRes sampled; DoED primary status verified; independent feasibility labels absent |
| R5 forcings | CHIRPS version/resolution/rights; ERA5-Land catalog; Nepal multi-source precipitation studies; NASA POWER variable support; TerraClimate runoff/temporal scale | CHIRPS/ERA5-Land retained; rainfall/runoff never substituted for observed river Q |
| R6 constraints | Protected Planet terms/Nepal boundaries; DNPWC/NTNC authoritative maps; Geofabrik OSM extract; NEA transmission/grid map; MoFE Kaligandaki EIA/e-flow, with SoilGrids property/uncertainty search | Conditional environment/access layers; engineering/social/cost data gaps remain |
| R7 SR reference | NSIDC HMA 8 m extent; HMA guide/vertical reference; ASF PALSAR ancillary DEM; Nepal high-resolution LiDAR/OpenTopography search; independent DEM validation/ICESat-2 research | HMA metadata intersects test area; no complete validated reference mosaic; RTC DEM rejected as independent label |

Discovery included government sources, NASA Earthdata, Copernicus, HydroSHEDS, original Zenodo/Figshare records, GEE catalog references, research papers and original data-host documentation. Kaggle/UCI-style generic datasets were not forced into the comparison because the essential issue is local hydraulic labels and geography. Hugging Face FABDEM mirrors surfaced but did not resolve original licensing. NOAA/POWER meteorology and global monthly runoff are not substitutes for Nepal gauge flow. Soil and climate datasets remain optional unless a rainfall-runoff model is implemented.

## Scientific comparison of source roles

**Geometry and regional attributes.** RiverATLAS offers the broadest single feature foundation, including the HydroRIVERS network and environmental attributes, with CC BY 4.0 metadata verified through Figshare. HydroRIVERS is a smaller geometry-first alternative; adding it to RiverATLAS does not create independent information. HydroBASINS replaces invented latitude bands with real hierarchical units. MERIT provides a separate routing cross-check, but its conditioned elevations deliberately enforce drainage and should not be interpreted as surveyed hydraulic head. Small tributaries, diversions, tunnels, braided reaches and canyon geometry still need local review. [HydroATLAS](https://www.hydrosheds.org/hydroatlas), [MERIT Hydro](https://global-hydrodynamics.github.io/MERIT_Hydro/).

**Terrain.** GLO-30 is the best immediate addition to the actual four-feature terrain path. It is a surface model with vegetation/infrastructure and potentially heterogeneous infill, not guaranteed bare-earth terrain. A documented global vertical accuracy is not an error bound for a particular steep river gorge. NASADEM is a useful alternative/check with a different main acquisition epoch, but shared SRTM lineage creates dependencies with other products. Native grid spacing, horizontal co-registration and vertical reference all affect small head differences. Do not mistake interpolation to 12.5 m for new information. [Copernicus description](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM), [NASADEM catalog](https://developers.google.com/earth-engine/datasets/catalog/NASA_NASADEM_HGT_001).

**Discharge.** DHM is the preferred observational anchor. Station 420's published record period is 1964–2019, but that listing does not prove a complete, consistent or licensed daily series is immediately downloadable. The procurement process requires documents and a price quotation. GloFAS provides spatially complete modeled daily discharge; river alignment and drainage-area agreement must be checked before extracting it. A 5 km pixel cannot resolve every mountain tributary or intake. Never label modeled discharge as gauge truth. [DHM station listing](https://dhm.gov.np/uploads/dhm/downloads/Published_Station_List_2019_Final1.pdf), [DHM procurement](https://www.dhm.gov.np/uploads/dhm/downloads/Hydrological_Data_Procurement_Process.pdf), [GloFAS](https://ewds.climate.copernicus.eu/datasets/cems-glofas-historical?tab=overview).

**Project labels.** GloHydroRes gives a tractable initial head/capacity table and per-field provenance. Its Nepal subset has only 12 plants; existing successful plants are selection-biased, and some head sources are secondary web pages. National examples cannot be counted as Kaligandaki training samples without a basin join. DoED's current under-study table confirms a 640 MW storage scheme, but planned capacity does not establish observed generation or the hardcoded head/discharge. The World Bank document supports Kaligandaki A's 144 MW and 115 m net head but uses rated Q=142 m³/s, differing from the code's 141; preserve source and definition rather than silently reconciling them. [GloHydroRes](https://zenodo.org/records/14526360), [DoED](https://www.doed.gov.np/pages/gonunderstudy/), [World Bank engineering description](https://documents1.worldbank.org/curated/en/696121468775166489/pdf/ISDS0Print0P13012201201350074126414.pdf).

**Forcings and environmental features.** Rainfall and temperature can improve hydrology when used through a calibrated rainfall-runoff model; no such model exists here. Nepal precipitation comparisons support local evaluation rather than universal product preference. CHIRPS v3 should be considered for new ingestion because the publisher says v2 production ends after December 2026. Use WorldCover for land cover and OSM as an incompleteness-aware access/grid proxy. Protected-area designations, interconnection capacity, geotechnical conditions and community impacts require authoritative local evidence. SoilGrids is predicted soil context, not a foundation investigation. [CHIRPS](https://chc.ucsb.edu/data/chirps), [Nepal precipitation study](https://doi.org/10.1029/2024JD040759), [SoilGrids](https://isric.org/explore/soilgrids/).

**SR references.** HMA 8 m stereo mosaics are plausible independent elevation references only where acquisition footprints, valid pixels, terrain type and epochs support comparison. Two CMR records in a small test window do not establish full-basin coverage. ASF's PALSAR RTC DEM is derived from existing elevation sources, so using it as a supposedly independent high-resolution target would confound interpolation/source reuse with reconstruction skill. SAR backscatter can be an optional predictor if justified and tested. [HMA](https://nsidc.org/data/hma_dem8m_mos/versions/1), [ASF product documentation](https://docs.asf.alaska.edu/datasets/palsar/).

## Scoring and hard constraints

Scores are comparative judgments for **component contribution**, not model accuracy or unconditional suitability. All candidates are UNSUITABLE as stand-alone full-system datasets because none supplies every essential input/target. A high score never overrides missing local coverage, target definitions or unresolved rights. DHM ties RiverATLAS numerically because observed flow is scientifically crucial; it is not the easiest data source to obtain.

Weighted total = `2.5*relevance + 2*features + 1.5*quality + geography + resolution + integration + 0.5*access_license + 0.5*documentation`. Each input is 0–10; total is 0–100. Weights are exactly those requested: 25/20/15/10/10/10/5/5. Component quality rewards documented provenance, not guaranteed Nepal accuracy. Integration scores account for the actual CLI, missing dependencies and schema fixes. Rights uncertainty reduces access scores even when a webpage is public.

| Candidate | R | F | Q | G | S/T | I | A/L | D | /100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| RiverATLAS | 9 | 7 | 8 | 9 | 6 | 7 | 9 | 9 | 79.5 |
| DHM observations | 10 | 6 | 9 | 10 | 9 | 5 | 3 | 7 | 79.5 |
| GLO-30 | 9 | 5 | 8 | 9 | 8 | 8 | 9 | 9 | 78.5 |
| HydroRIVERS | 9 | 5 | 8 | 9 | 6 | 8 | 8 | 9 | 76.0 |
| GloFAS | 9 | 5 | 7 | 9 | 7 | 6 | 7 | 9 | 73.0 |
| DoED/project records | 9 | 6 | 8 | 10 | 6 | 5 | 4 | 7 | 73.0 |
| MERIT Hydro | 8 | 6 | 8 | 9 | 6 | 6 | 6 | 9 | 72.5 |
| GloHydroRes | 9 | 6 | 6 | 7 | 6 | 8 | 9 | 7 | 72.5 |
| HydroBASINS | 8 | 3 | 8 | 9 | 6 | 8 | 8 | 9 | 69.5 |
| NASADEM | 7 | 4 | 8 | 9 | 7 | 7 | 8 | 8 | 68.5 |
| WorldCover | 6 | 3 | 8 | 9 | 8 | 7 | 9 | 8 | 65.5 |
| HMA 8 m | 7 | 4 | 8 | 6 | 9 | 5 | 6 | 8 | 64.5 |
| ERA5-Land | 6 | 4 | 8 | 9 | 5 | 5 | 8 | 9 | 62.5 |
| Local HDX layer | 8 | 4 | 5 | 8 | 6 | 9 | 2 | 4 | 61.5 |
| CHIRPS v3 | 6 | 3 | 7 | 9 | 6 | 6 | 8 | 8 | 60.5 |
| OSM Nepal | 6 | 4 | 5 | 9 | 6 | 6 | 8 | 8 | 59.5 |
| Protected Planet | 7 | 3 | 8 | 8 | 6 | 5 | 2 | 8 | 59.5 |
| SoilGrids | 4 | 3 | 7 | 9 | 5 | 5 | 9 | 8 | 54.0 |
| PALSAR RTC | 4 | 2 | 7 | 5 | 6 | 4 | 5 | 8 | 46.0 |

Each individual criterion's rationale is recorded in the CSV and evidence cards. Numeric precision reflects the weighting arithmetic only. Small gaps are not meaningful empirical differences. The selected combination remains broadly the same under modest weight changes because its components meet different hard requirements, not because their scores add up. No summed score is used to disguise absent ground truth.

## Evaluation design and hidden dependencies

**Spatial and project splits:** keep all points, hydraulic structures, reaches and raster patches from one project/catchment together. Nearby nodes and overlapping patches are not independent samples; random splits can expose almost identical terrain, upstream flow conditions and project designs on both sides. A handful of latitude bands is not enough. Hold out hydrologically independent tributaries/basins, with buffers selected using measured spatial correlation and graph receptive fields. Preserve a genuinely external Nepal basin as a final test when label counts allow.

**Temporal splits:** calibrate flow/bias models on earlier years, validate on a later period, and test a final untouched period. Block wet/dry seasons appropriately; report drought, snowmelt and monsoon performance separately. Gauge relocation and rating changes need separate epochs. Never use future project status or post-test infrastructure updates to predict historical outcomes.

**Target leakage:** current feasibility is a deterministic function of head and capacity; a model matching it has learned a formula, not feasibility. If DEM-derived head is the label and the same elevations are predictors, report that as emulation of the DEM computation. Avoid using installed capacity or downstream aggregates of it to predict plant capacity. Do not train and evaluate on different records for the same plant or the same registry copied into another database.

**Shared products:** RiverATLAS contains HydroRIVERS geometry and HydroBASINS relationships; they are not independent tests. RiverATLAS long-term Q comes from a model. ERA5-Land and GloFAS share ERA5 forcing. NASADEM, some routing products and PALSAR ancillary DEMs share SRTM ancestry. HMA mosaics and strips from the same acquisitions must stay in one split. Audit Copernicus infill/source masks before claiming independence from a comparison DEM. GRDC/DHM observations may overlap calibration data used by global models; verify calibration station lists when claiming an independent discharge benchmark.

**Metrics:** head MAE/RMSE/bias in metres, by gross/net definition and terrain class; discharge KGE/NSE, seasonal bias, low-flow/exceedance error and flow-duration curves; power/energy errors in kW/kWh plus interval coverage; ranking NDCG/Spearman and top-k stability only when independent rank labels exist. Feasibility classification needs a defined outcome, class prevalence, precision/recall and calibration; no class-balance claim can be made without those labels. For SR use stable-terrain MAE/RMSE/NMAD, slope/aspect errors, drainage consistency, mask coverage and independent hydraulic endpoint errors. Bootstrap project/basin groups, not adjacent pixels, for uncertainty intervals.

Transfer learning is not automatically justified: a pretrained DEM or hydrology model must match variables, scale, physiography and licensing. Without sufficient independent Nepal labels, a physical baseline and simple calibrated regional model are more testable than GATv2. More unlabeled river rows do not create additional supervised outcomes.

## Open gates

Obtain licensed gauge time series, verified intake/tailwater geometry and head definitions, sufficient independent project labels, local constraints and actual HMA valid-pixel coverage. Resolve current GloFAS version/documentation discrepancies and license terms before production. No accuracy claim, engineering certification or fully unrestricted end-to-end dataset combination is established by this audit.
