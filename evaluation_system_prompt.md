# AI Prompt: Build the Hydropower Feasibility Platform (Next.js + Leaflet.js + FastAPI)

Copy everything below the line into your AI coding tool as the task prompt.

---

## Prompt

You are building the full-stack web platform for a multimodal GIS-based hydropower feasibility assessment system for Nepal. This replaces the Streamlit/Folium presentation layer originally proposed — the **frontend is Next.js with Leaflet.js for mapping**, and the **backend is FastAPI (Python)** serving the DEM super-resolution, river GNN, multimodal fusion, and evaluation modules as REST endpoints.

### 1. Tech stack

**Frontend:**
- Next.js 14+ (App Router), TypeScript
- `react-leaflet` + `leaflet` (import `leaflet/dist/leaflet.css` globally; Leaflet must be dynamically imported with `ssr: false` since it depends on `window`)
- Tailwind CSS for styling
- `leaflet.markercluster` for candidate-site clustering, `leaflet-draw` for user-drawn AOI (area of interest) selection
- Zustand or React Context for global state (selected site, active layers, filter/threshold settings)
- Recharts or Chart.js for metric cards / score breakdowns
- Axios or native `fetch` with a typed API client (generate types from the FastAPI OpenAPI schema if possible)

**Backend:**
- FastAPI, Python 3.11+
- Existing pipeline modules: DEM SR (EDSR-CBAM), river GNN (GraphSAGE), multimodal fusion, MCDA/AHP scoring, evaluation metrics module
- PostgreSQL/PostGIS for spatial storage, Redis for caching GEE calls and inference results
- JWT auth (RBAC: viewer / analyst / admin roles)
- Serve raster tiles (DEM, slope, land cover overlays) as XYZ/TMS tiles or Cloud-Optimized GeoTIFF (COG) via `titiler` so Leaflet can consume them directly as tile layers
- Serve vector layers (river network, candidate sites, watershed boundaries) as GeoJSON

### 2. Required pages / layout

**Global layout:**
- **Navbar** (top, fixed): app logo/name, project region selector (Terai / Hills / High Mountains / Himalaya / All Nepal), user auth state (login/avatar/logout), a global search box (search by coordinates, place name, or river name — geocode via Nominatim or a local gazetteer), and a "Run Analysis" primary action button.
- **Sidebar** (left, collapsible): navigation between views — Dashboard/Map, Candidate Sites (ranked list), DEM Comparison, River Network, Evaluation Reports, Data Sources, Settings. Sidebar also hosts contextual controls for whichever view is active (see below).

**Main map view (default landing page):**
- Full-height Leaflet map as the primary canvas.
- Layer control (Leaflet's built-in `L.control.layers` or a custom Tailwind panel in the sidebar) toggling:
  - Base layers: OSM, satellite (Esri World Imagery or Sentinel-2 via GEE tile proxy)
  - DEM layer (30 m Copernicus, reconstructed 12.5 m SR output, and hillshade) — as raster tile overlays with opacity slider
  - River network (HydroSHEDS) — vector polyline layer, styled by stream order (line weight scales with order)
  - Watershed/basin boundaries — vector polygon layer
  - Candidate hydropower sites — marker cluster, color-coded by feasibility score (e.g., red→green gradient), each marker opens a popup/side-panel with score breakdown
  - Protected/environmentally sensitive zones — polygon overlay, semi-transparent red hatch
- AOI drawing tool (`leaflet-draw`) so a user can draw a polygon or drop a pin and trigger "Run Analysis" for that area, which calls the FastAPI inference endpoint and streams results back onto the map as they complete.
- Legend control (custom Leaflet control) showing the active color scale for whichever layer is focused.
- Click-to-inspect: clicking any point on the map fetches elevation, slope, nearest river segment, and (if available) precomputed feasibility score via a backend endpoint, shown in a floating info panel.

**Candidate Sites view:**
- Sortable/filterable table (sort by suitability score, head, discharge, distance to grid) synced with the map — selecting a row pans/zooms the map to that site and highlights its marker.
- Filter sidebar controls: score threshold slider, terrain region filter, min/max head, min drainage area.
- Export button: CSV and PDF report per site (matches proposal's "PDF/CSV export for engineering reports").

**DEM Comparison view:**
- Side-by-side or swipe (`leaflet-side-by-side`) comparison of 30 m Copernicus vs. reconstructed 12.5 m SR DEM for a selected tile.
- Metric cards (from the evaluation module) showing MAE, RMSE, R², slope error, aspect error for the selected tile.

**Evaluation Reports view:**
- Renders the JSON/Markdown report produced by the evaluation module (DEM SR accuracy, hydrological preservation, GEE validation, GNN embedding quality, ranking metrics, spatial stratification by terrain region) as charts + tables, matching the metric groups and thresholds defined in the proposal's Section 6 evaluation framework.
- Baseline comparison table (Logistic Regression / Random Forest / XGBoost / MLP / DEM-only CNN / River-only GNN / early fusion / late fusion / proposed model), sortable by any metric column.

**Settings view:**
- MCDA/AHP criteria weight sliders (technical/environmental/economic/social) with live re-ranking preview.
- Data source status panel (GEE connection status, HydroSHEDS version, last DEM ingestion date).

### 3. Required FastAPI endpoints (minimum set)

- `POST /api/v1/analysis/run` — accepts AOI (GeoJSON polygon or point + radius), triggers full pipeline (SR → feature extraction → GNN → fusion → MCDA), returns job ID; long-running, so support polling via `GET /api/v1/analysis/{job_id}/status` and result retrieval via `GET /api/v1/analysis/{job_id}/result`.
- `GET /api/v1/sites` — list candidate sites with filters (region, score range, pagination).
- `GET /api/v1/sites/{site_id}` — full detail + score breakdown for one site.
- `GET /api/v1/tiles/dem/{z}/{x}/{y}.png` (or COG/titiler-backed) — DEM raster tiles (30 m and reconstructed 12.5 m as separate tile sets).
- `GET /api/v1/rivers` — river network as GeoJSON, filterable by bounding box.
- `GET /api/v1/watersheds` — basin boundaries as GeoJSON.
- `GET /api/v1/inspect?lat=&lon=` — point query returning elevation, slope, nearest river reach, precomputed score if available.
- `GET /api/v1/evaluation/report` — latest evaluation metrics JSON (all groups from the metrics module).
- `GET /api/v1/evaluation/baselines` — baseline comparison table.
- `POST /api/v1/auth/login`, `GET /api/v1/auth/me` — JWT auth.
- `GET /api/v1/export/{site_id}.pdf`, `GET /api/v1/export/sites.csv` — report exports.

All endpoints documented via FastAPI's auto-generated OpenAPI/Swagger UI at `/docs`.

### 4. Technical constraints

- Leaflet must never be imported at module top-level in a Server Component — wrap the map in a Client Component (`"use client"`) and dynamically import with `next/dynamic` + `{ ssr: false }`.
- Serve large rasters as tiles (COG + titiler or a custom XYZ tile endpoint), never as one giant GeoTIFF fetched client-side.
- GeoJSON responses for rivers/watersheds must support bbox filtering so the frontend only requests what's in the current map viewport (`GET /api/v1/rivers?bbox=minx,miny,maxx,maxy`).
- CORS configured on FastAPI for the Next.js dev/prod origins.
- All map color scales (feasibility score, slope, elevation) must be defined once in a shared config (e.g., `lib/colorScales.ts`) and reused across map legend, table, and chart components so they stay visually consistent.
- Loading and error states required for every async map layer (skeleton/spinner while tiles or GeoJSON load, toast on failure).
- Responsive layout: sidebar collapses to a drawer on mobile; map remains usable full-screen.

### 5. Deliverables

1. Next.js app scaffold with the layout, navbar, sidebar, and all five views wired to real (or mocked, if backend isn't ready yet) API calls.
2. FastAPI app scaffold with all endpoints above, OpenAPI docs, and stub/mock responses where the ML pipeline isn't yet integrated, clearly marked with `TODO: wire to <module>`.
3. Shared TypeScript types generated or hand-written from the API schema.
4. A working Leaflet map with at least: base layer switcher, DEM tile overlay, river GeoJSON overlay, candidate-site marker cluster with popups, and AOI draw tool — as the first vertical slice to prove the stack works end-to-end before building out the other views.

Build this now, starting with the Next.js layout (navbar + sidebar + map shell) and the FastAPI skeleton with mock data, then wire the map layers one at a time.
