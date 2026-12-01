# Nepal multi-basin data pipeline

This package supplies a national research foundation alongside the original CLI. It does not replace or modify the original model, its training code, or Phase 1 research. Run commands from the HydroSite AI project root.

```powershell
py -3.12 -m venv .venv-data
.\.venv-data\Scripts\python.exe -m pip install -r nepal_data/requirements.txt
.\.venv-data\Scripts\python.exe -m nepal_data.acquire
.\.venv-data\Scripts\python.exe -m nepal_data.build
.\.venv-data\Scripts\python.exe -m nepal_data.acquire_supplements
.\.venv-data\Scripts\python.exe -m nepal_data.process
.\.venv-data\Scripts\python.exe -m nepal_data.doed
.\.venv-data\Scripts\python.exe -m nepal_data.model_adapter --smoke
.\.venv-data\Scripts\python.exe -m unittest nepal_data.test_pipeline -v
.\.venv-data\Scripts\python.exe -m nepal_data.report
```

Acquisition reuses files only after SHA-256 verification. Regional ZIP members are selected by HTTP byte ranges; the global RiverATLAS ZIP is never downloaded. Transfers stop before a 2 GB file or 5 GB session total. The persistent acquisition manifest records actual HTTP body bytes plus a conservative initial reconnaissance allowance. Failed optional acquisitions are recorded. Resume by running the acquisition step again; HTTP ranges resume large partial files. Do not run two acquisition processes simultaneously against the same manifest. A failed initial required source stops the build rather than supplying invented data.

## Outputs

`data/nepal/raw` preserves original files and compressed ZIP members. `acquisition_manifest.json` records sources, versions, licenses, sizes, SHA-256, ranges, CRC and access failures. `data/nepal/processed` contains:

| File | Meaning |
|---|---|
| reaches.parquet | Full source reach geometry, Nepal flag, upstream context, original attributes, terrain, missingness and quality flags |
| nepal_reaches.gpkg | Nepal-intersecting full reaches for GIS; geometry is not clipped at the border |
| routing.parquet | Source `HYRIV_ID` to `NEXT_DOWN`, including external boundary edges |
| hydrobasins_l06/08/12.parquet | Source hydrological polygons and identifiers |
| catchments_assigned.parquet | Unique L12 display ownership, L06/L08 parents, ambiguity flags |
| basin_catchment_relationships.csv | All reach-group to source-catchment associations, including ambiguity |
| basins.gpkg | Approximate L12 aggregates for display; not official named basin boundaries |
| basin_inventory.csv | 9 named systems plus other outlet groups; readiness and missingness |
| basin_anchors.csv | Official station anchors, chosen reaches, source areas and snap distances |
| riveratlas_attributes.parquet | All original RiverATLAS fields for the selected network, without undocumented unit conversion |
| stations.parquet | DHM station metadata; no discharge observations |
| modeled_daily_flow.parquet | Daily model-grid samples, not gauge records or verified basin flows |
| modeled_flow_summary.csv | Period, completeness, units, unverified spatial match and wrong-river diagnostics |
| hydropower_references.parquet | GloHydroRes Nepal references; not suitability labels |
| doed_operating_references.parquet | Operating-register records with licence-area boxes; not precise plant coordinates |
| doed_basin_relationships.csv | Potential basin intersections; a licence can touch multiple basins |
| graphs/*.npz | Stable reach-as-node graphs, missingness channels, empty label/split masks |

## Scientific contract

`source_segment_id` is HydroRIVERS `HYRIV_ID`; `segment_id` adds the internal `HYRIV-` namespace. `sub_basin_id` is authoritative `HYBAS_L12`. `HS-*` names and other outlet IDs are internal, reproducible associations. All selected reaches retain their Asia routing IDs. Upstream context crosses Nepal's administrative boundary. Native polygons at levels 6, 8 and 12 remain separate: never add their areas together.

Named systems are determined from DHM anchor coordinates, a distance-and-drainage-area match, and routing to the last Nepal-intersecting mainstem reach. These are scientifically auditable working units, not a claim that the government endorsed the derived boundaries. Individual river names are null where absent. Catchments shared by several border outlet groups have one display owner based on the largest upstream-area reach; the full many-to-many relationship is preserved. Small groups without an independent L12 polygon are Tier C. Areas use EPSG:6933; gauge distances use EPSG:32645. National-border disputes are inherited from the boundary source, not adjudicated here.

Terrain uses the downloaded GLO-30 DSM in EPSG:4326, EGM2008 height reference. Twenty-one equally spaced line-fraction samples give approximate min/max/mean/std, not catchment elevation extrema. Pixel sampling honors actual tile bounds and nodata. Signed endpoint drop is not hydraulic head. Negative drops and uncertain terminal orientations remain flagged. No elevation super-resolution is implemented.

HydroRIVERS mean discharge and RiverATLAS environmental attributes are modeled or compiled source attributes. The daily GloFAS v4 samples are retrieved through Open-Meteo using `models=consolidated_v4` for 2000-2020. They remain unusable for basin predictions until the model drainage network is matched to the intended river. A mean-flow ratio outside 0.2-5 relative to the matched HydroRIVERS reach flags a suspected wrong grid river; agreement does not validate a match. Never spread one grid series across all basin reaches. The raw model output and returned coordinates remain available for diagnosis.

DHM's 2024 station-location list provides metadata, not discharge measurements. Seven anchor publication periods were visually transcribed from its July 2025 published-stations list (whose filename says 2023); periods do not prove daily completeness. Source station elevations conflict in places and are not used as terrain ground truth. Procurement requirements remain separate. No private credentials, payment or requests to other people were used.

RiverATLAS includes forest, land cover, protected-area proportion, road density, population, geology and other attributes. Preserve their source names, scaling and vintage; consult the downloaded catalog before using a field. These compiled catchment summaries do not establish current project-level legal exclusions, road access routes, transmission connection availability, geology safety, environmental flows or water rights. No legally definitive suitability filter is applied.

## GATv2 integration

The adapter imports the existing `MultimodalHydropowerModel` architecture and feeds one river reach per node. It carries 8 graph channels, 8 terrain channels and 3 edge channels, with explicit masks for numeric placeholders. NPZ files can be read with `allow_pickle=False`. Source IDs are exported in the same sorted order as tensors. Legacy checkpoint weights are incompatible because features and node semantics changed.

The forward smoke test uses random weights and checks shape and finite outputs only; it publishes no suitability scores. All targets are NaN and train/validation/test/label masks are false. Training requires independently reviewed labels and disjoint spatial/temporal holdouts. Export requires a validated schema declaration, exact row counts and checkpoint target scales. Physical-unit scaling is explicit; no slicing or tiling predictions to fit river counts is permitted. Neither the declared validation flag nor a shape test establishes scientific validity by itself; a real checkpoint must have an independently reviewed evaluation record.

Tier B supports visualization, network experiments and provisional terrain/mean-flow exploration. It does not support bankable hydropower ranking. Tier C identifies missing independent boundary/terrain evidence. No basin is Tier A for validated hydropower prediction; no targets are fabricated. Before training: obtain licensed measured discharge with QC, verify intake/tailrace geometry and head/design-flow provenance, establish negative/reference label semantics, and evaluate held-out basins without leakage.
