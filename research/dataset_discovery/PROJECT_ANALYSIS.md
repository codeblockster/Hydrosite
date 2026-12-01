# HydroSite AI: repository investigation

Verification date: 2026-11-29 (Asia/Katmandu). Scope: the complete supplied workspace, excluding newly generated research. This is a research audit; application files and model weights were not modified or executed. `local_validation.json` inventories every original file, sizes, and hashes of text sources. No environment credentials were read. No AGENTS.md, dependency manifest, frontend, backend service, notebook, migrations, or test suite was found.

## Actual purpose and implementation

The implemented application is a Python command-line research prototype for river-network-based hydropower screening, focused on Nepal's Kaligandaki basin. It builds a graph from watercourse vectors and combines graph embeddings with four terrain features to predict three values per graph node: head, power, and a bounded heuristic score. It is a multi-output regression model followed by ranking, not a discharge forecast model, an engineering feasibility assessment, or a validated site classifier.

Primary objective, verified in source: predict/rank hydropower-related properties of river locations. Secondary objectives, documented but not implemented: DEM super-resolution, national Nepal screening, environmental/economic/social scoring, an interactive map, and engineering exports. Intended users are inferred to be thesis researchers and hydropower analysts; viewer/analyst/admin roles are proposed in `evaluation_system_prompt.md:26`. No user research or production specification was supplied.

Repository references below use original file line numbers. `P` means `RiverGraph/hdx_gatv2_hydropower.py`.

| Finding | Evidence | Status and consequence |
|---|---|---|
| Kaligandaki is the implemented target | P:6, P:203 | VERIFIED; national vectors are optionally clipped; no claim of validated all-Nepal performance |
| Input is a local shapefile | P:128–141, P:159 | VERIFIED; GeoPandas required despite older plans promising a binary fallback |
| Filtering accepts names containing River or Strem | P:167 | VERIFIED; bank/body lines also pass, not just flow centerlines |
| Basin is a hand-entered polygon | P:204–230 | VERIFIED; no downloaded HydroBASINS geometry is used, despite comments claiming derivation |
| Graph nodes are endpoint IDs; edges are vector rows | P:425–459 | VERIFIED; differs from documentation's proposal to make each reach a node |
| Node inputs have five columns | P:453 | VERIFIED: degree, summed LENGTH, zero slope, log1p summed LENGTH, degree times zero slope |
| Edge inputs have three columns | P:440 | VERIFIED: LENGTH, numeric FCODE, zero slope; category encoding is absent |
| Terrain features are elevation, slope, aspect, curvature | P:325–399 | VERIFIED: scalar MLP inputs, not a raster CNN |
| GATv2 uses two attention layers and edge attributes | P:623–650 | VERIFIED; fusion uses graph and terrain embeddings P:680–718 |
| Outputs use softplus, softplus, sigmoid | P:713–718 | VERIFIED; positive numerical output is not proof of physically valid power |
| Only two seed project labels | P:91–109; attachment P:774–818 | VERIFIED; operational and planned designs are mixed; label count can be smaller if both snap to one node |
| Feasibility is computed from head and capacity | P:740–744, P:804 | VERIFIED; not independently observed environmental/economic feasibility |
| Discharge helper is present but not connected to model execution | P:593–617; P:1086–1206 | VERIFIED; Q=a A^b defaults are uncalibrated, and no time series enters the model |
| Power equation helper exists | P:724–738 | VERIFIED; actual inference predicts power directly and does not enforce this equation |
| DEM can be supplied with --dem | P:1137–1155, P:1270–1279 | VERIFIED; no DEM exists in supplied workspace; zero terrain fallback |
| Current output is a ranking and optional vector export | P:1188–1206; P:1050–1073 | VERIFIED; rankings sort by predicted head rather than validated total suitability |
| Web architecture exists only as a prompt | evaluation_system_prompt.md:9–28, :66–80 | VERIFIED; FastAPI, Next.js, PostGIS, Redis, JWT, EDSR-CBAM, GraphSAGE, AHP are not implemented here |
| DEM reconstruction is a proposed alternative | RiverGraph/HDX_SHP_GATv2_Hydropower_Implementation(1).md:277–330, :455–474 | VERIFIED as a proposal, not runnable architecture |

## Scientific blockers that datasets alone cannot fix

1. **No held-out evaluation.** `split_by_subbasin` removes seed nodes from every split (P:895–901). `train_epoch` and `evaluate` instead both use `data.label_mask` (P:930–939 and :960–974). `train_model` creates device masks but never applies them (P:995–1017). Early stopping uses training loss. Reported label RMSE is resubstitution error on at most two examples, not generalization accuracy. Four latitude bands do not establish hydrological independence.
2. **Wrong output units after normalized training.** Targets divide head by 200 and capacity by 1,000,000 (P:806–808); export writes model values directly into `pred_head_m` and `pred_power_kw` (P:1066–1068). Inverse scaling is missing. A small decimal cannot be interpreted as physical metres/kW merely because of its column name.
3. **Node-to-segment mismatch.** Export slices or tiles node predictions to match segment row count (P:1059–1064). It does not join through node or reach IDs. Existing maps cannot be treated as correctly located predictions.
4. **Untrained inference path.** `cmd_run_pipeline` constructs a new model (P:1161–1172) and performs a forward pass without loading a checkpoint. `cmd_train` saves weights but does not restore the best checkpoint before export. Weight files were inventoried, not deserialized; provenance and reproducibility are unknown.
5. **Terrain sampling and units.** `DEMSampler._get_pixel_coords` passes lon/lat straight to the raster affine transform (P:329–332); its CRS argument is not used for transformation. Derivatives assume 30 m square cells (P:378) even when raster units are degrees or cell dimensions differ. Out-of-bounds, nodata, and exceptions become zeros (P:380–395). Supplying a raster alone does not make terrain processing correct. Edge/node slope placeholders remain zero even when the terrain tensor is populated.
6. **Topology is unverified.** FNODE_/TNODE_ encode cartographic arc endpoints, not proven hydrological flow direction or globally unique nodes. Clipping changes endpoints without rebuilding topology. Sampling national segments before clipping (P:1103–1115) breaks connected catchments. Node coordinates are taken from the first encounter of a reused ID (P:480–486). These require explicit topology and spatial consistency audits.
7. **Targets conflate different physical quantities.** Plant capacity is not natural reach potential; design net head is not DEM-derived gross river drop. Storage and run-of-river facilities require different operational assumptions. Project points need intake, powerhouse, conveyance route, status, and date—not unrestricted nearest-node snapping in degrees (P:796–810).
8. **Basin outlet is questionable.** The polygon's maximum longitude is 84.15 (P:204–222), while its own comment proposes an outlet near 84.43 (P:193). DHM station 420 at 84.33601 lies outside that longitude envelope. A true outlet and upstream watershed must be established before dataset extraction; do not treat the current clip as the catchment boundary.

## Local data evidence

Read-only standard-library parsing found 1,150,184 national DBF records, not the 1,150,183 in the old fallback inspection report. First record: FNODE_=49, TNODE_=2080, LENGTH=127.277735, FCODE=30120, FEATURES=`River/Strem Flow Line`. In the first 10,000 records, FEATURES has 1 missing value (0.01%); all other fields have zero blanks. There are 7 self-loops. These are bounded, sequential samples, not estimates of national quality.

The clipped DBF contains 84,870 rows. Its first 10,000 include 9,611 flow lines, 278 banks, and 111 river-body lines; 4 self-loops and zero blank fields were observed. The exported GeoPackage also has **84,870 geometry rows**, contrary to `RiverGraph/update.md:107` describing it as per-node output for 31,062 nodes. See `local_validation.json` and the reproducible inspector.

The `.prj` establishes WGS84 geographic coordinates. The XML (`RiverGraph/npl_watcrsl_hydro_25K_50K_sdn_wgs84.shp.xml:3`) records a transformation from Nepal Modified UTM, 1:25,000/1:50,000 scale, Survey Department provenance, and restrictive use/redistribution language. Some XML sections incorrectly describe built-up areas, so its content dates and individual statements need caution. HDX's live API confirms Survey Department as source and license **Other**. `RiverGraph/implement.md:47` and the corresponding implementation guide incorrectly call this file OSM-derived. The old fallback inspection's null/misaligned columns are not trustworthy evidence of the original file's schema.

`Dataset/metadata-...csv:3` describes the line resource as smaller tributaries and directs users to the companion polygon resource for major rivers. Both archives are local. No elevation, discharge, head, capacity, or independent feasibility labels are present in the river schema. Existing prediction outputs are generated artifacts, not ground truth. `pipeline_summary.json` and rankings include outputs inconsistent with current nonnegative activations; source/version linkage is unverified.

## Decision implied by investigation

The immediate minimum scientific system should be a transparent, uncertainty-aware **hydropower screening baseline** with validated topology, physical head and discharge estimates, and explicit constraints. Supervised GATv2 research must wait for a meaningful independently held-out label set. DEM super-resolution is a separate conditional research branch requiring independent high-resolution references. The existing code is useful scaffolding, not evidence that either research claim has been established.
