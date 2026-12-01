# Final Readiness Gate Report
## HydroSite AI Training Preparation — 2026-11-30T05:13Z

### Executive Summary

**Training Status**: NOT READY — 2 of 6 data gates blocked externally, schema migration complete, infrastructure validated.

**Critical Path**: External blockers (verified plant records + daily discharge) must be resolved before training authorization.

---

## Schema Migration Status: ✅ COMPLETE

### Changes Implemented

1. **Model Adapter** (`nepal_data/model_adapter.py`):
   - Updated to v2 schema: `hydrosite-reach-v2`
   - Added 5-target support: `[gross_head_m, net_head_m, installed_capacity_kw, theoretical_power_kw, suitability]`
   - Backward compatible with v1 (3-target) schema
   - Numeric-safe metadata (no object dtype)
   - Target-specific export with proper scaling

2. **Training Pipeline** (`model_integration/train.py`):
   - Schema-aware checkpoint validation
   - Configurable target count (3 or 5)
   - Target-specific scaling (classification unscaled)
   - Compatible with both v1 and v2

3. **Model Architecture** (`RiverGraph/hdx_gatv2_hydropower.py`):
   - Added `num_outputs` parameter to `MultimodalHydropowerModel`
   - Configurable final layer dimension (3 or 5 outputs)

4. **Label Pipeline** (`model_integration/label_pipeline.py`):
   - Nullable schema for partial references
   - Per-field provenance tracking
   - Separated target semantics (capacity ≠ power)
   - Review status filtering

5. **Test Coverage** (`model_integration/test_label_generation.py`):
   - Synthetic fixture tests passing
   - Schema validation tests
   - Target shape/dtype validation

**Acceptance**: ✅ Synthetic tests pass, real data blocked on external gates.

---

## Data Gate Status

### Gate 1: Verified Plant Records — 🔴 BLOCKED (External)

**Status**: 211 preliminary candidates exist, 0 reviewed records ready for training.

**Available Data**:
- 211 source records (DoED: 198, GloHydroRes: 12, World Bank: 1)
- Schema supports partial references with provenance
- Nullable fields for incomplete engineering data

**Blockers**:
- ❌ **All records marked "preliminary"** — no engineering review completed
- ❌ **No coordinates** — intake/tailrace all None, cannot snap to reaches
- ❌ **No gross_head_m** — head definition not reconciled
- ❌ **Cross-source duplicates** — not deduplicated across DoED/GloHydroRes
- ❌ **Source discrepancies** — Kali Gandaki A: 141 vs 142 m³/s unresolved

**Requirements for Gate Pass**:
- ≥20 reviewed positive plants with:
  - `review_status = "reviewed"`
  - Complete coordinates (intake/tailrace lat/lon)
  - Verified gross/net head with source
  - Snap to reaches within 2000m
  - Distributed across ≥3 independent basins
- ≥10 reviewed negative/reference plants
- Field-level provenance for all engineering quantities
- Deduplication across sources complete

**User Action Required**:
1. Engineering review of 211 candidates
2. Extract coordinates from DoED license bounds or project documents
3. Reconcile head definitions (gross vs net)
4. Resolve discharge discrepancies
5. Update `review_status` to "reviewed" for verified records

**Estimated Effort**: 2-5 days of expert engineering review

---

### Gate 2: Daily Discharge Observations — 🔴 BLOCKED (External)

**Status**: 0 daily observation rows, monthly data insufficient for Q40.

**Available Data**:
- GHSA monthly/annual: 244 monthly + 21 annual records (4 stations)
- Units: MCM/month and MCM/year
- Limitation: **Cannot compute Q40 from monthly aggregates**

**Access Blockers**:
- ❌ **ICIMOD RDS**: Requires user registration (not authorized by user)
- ❌ **DHM**: Requires procurement request (not initiated)
- ❌ **GRDC**: Portal returned 403 (access restricted)
- ❌ **Karnali CSV**: Stage/rainfall only, restrictive CC BY-NC-ND license

**Requirements for Gate Pass**:
- Licensed daily gauge data with:
  - Station metadata (ID, coordinates, datum)
  - Date range covering ≥10 years with <20% gaps
  - Quality control flags
  - Units validated (m³/s)
  - Temporal holdout for validation (≥2 years)
- Station-to-reach matching with drainage area validation
- Flow-duration curves and Q40 for ≥10 stations
- Nationwide coverage requires ≥50 stations across major basins

**User Action Required**:
1. Authorize ICIMOD RDS registration OR
2. Initiate DHM procurement request OR
3. Provide licensed daily gauge dataset with reuse permissions

**Estimated Effort**: 1-4 weeks (institutional procurement)

---

### Gate 3: Geographic Partitions — ⏸️ WAITING (Dependent on Gate 1)

**Status**: Infrastructure complete, cannot apply without plant coordinates.

**Infrastructure Ready**:
- `model_integration/spatial_splits.py` implemented
- Basin-stratified splitting algorithm
- Graph isolation validation
- Versioned manifest generation
- Minimum example requirements

**Blocker**: Gate 1 must pass first (need basin_id from coordinate snapping)

**Requirements for Gate Pass**:
- Train/val/test splits with:
  - No shared projects across splits
  - No graph edges crossing split boundaries
  - Adequate target coverage per split
  - Geographic independence validated
  - Temporal holdouts for discharge
- Versioned split manifest with provenance

**User Action Required**: Complete Gate 1, then run spatial splits

**Estimated Effort**: 2-3 hours after Gate 1 passes

---

### Gate 4: Sentinel-2 Imagery — ⚠️ PARTIAL (Pilot only)

**Status**: Pilot scene acquired, not training-ready.

**Available Data**:
- Tile 45RVM (2025-11-22): B03/B04/B08/SCL
- 913 reach midpoints inside footprint
- 593 clear-class midpoints (SCL 4/5/6)
- 296 snow/ice midpoints (40.4% scene coverage)

**Limitations**:
- ⚠️ Single scene, single season, limited geography
- ⚠️ 40% snow/ice — not representative training data
- ⚠️ Midpoint checks only, not corridor/patch masks
- ⚠️ No reflectance scale/offset applied
- ⚠️ No independent width labels for validation

**Requirements for Gate Pass**:
- Multi-scene coverage:
  - ≥3 scenes per verified plant site
  - Seasonal diversity (pre-monsoon, monsoon, post-monsoon)
  - Independent scenes for test basins
- Corridor-level masks (not just midpoints)
- Reflectance scaling and SCL masking applied
- Independent river width measurements for CV target validation
- Acquisition dates and provenance documented

**Next Steps**:
1. Extract reflectance offset from product metadata
2. Create corridor masks along river reaches
3. Acquire additional scenes covering verified sites
4. Obtain independent width measurements

**Estimated Effort**: 1-2 weeks for scene selection + processing

---

### Gate 5: Spatial Features — ✅ COMPLETE

**Status**: Feature integration complete with documented limitations.

**Available Data**:
- 22,450 reaches with OSM proximity:
  - 617,628 roads
  - 626 power lines
  - 21,686 place points
- 2,706 reaches with WorldCover land cover
- Metric CRS distances (EPSG:32645)
- Feature table: `reach_spatial_features.parquet`

**Documented Limitations**:
- Reach midpoint proxies (not layout-specific)
- OSM completeness unknown (crowdsourced)
- OSM power lines ≠ grid interconnection capacity
- WorldCover 2021 vintage (not current protected areas)
- No corridor land-cover fractions yet

**Validation**: ✅ One-to-one joins pass, missingness remains null, provenance exposed

---

### Gate 6: FABDEM Terrain Comparison — ⏸️ PENDING (Analysis)

**Status**: Downloaded, comparison analysis not yet performed.

**Available Data**:
- 5 tiles (Arun/Koshi region): N27E085, N27E086, N27E087, N28E085, N28E086
- FABDEM V1-2, 30m resolution, 100% valid coverage
- Total ~146 MB

**Purpose**:
- Compare against Copernicus GLO-30 for building/canopy bias
- Not independent survey data
- Not verified hydraulic head truth

**Requirements for Gate Pass**:
- Co-registration check against Copernicus
- Bias quantification by land cover class
- Elevation difference statistics
- Coverage validation for verified sites

**Next Steps**: Run comparison analysis script

**Estimated Effort**: 4-6 hours

---

## Training Readiness Summary

### Current Audit Results

```json
{
  "graphs": 169,
  "rows": 22450,
  "labeled_graph_rows": 0,
  "finite_target_values": 0,
  "observed_discharge_rows": 0,
  "verified_plant_rows": 0,
  "ready_for_training": false
}
```

### Gate Status Matrix

| Gate | Status | Blocker Type | Estimated Time |
|------|--------|--------------|----------------|
| 1. Verified Plants | 🔴 BLOCKED | External (user review) | 2-5 days |
| 2. Daily Discharge | 🔴 BLOCKED | External (procurement) | 1-4 weeks |
| 3. Geographic Splits | ⏸️ WAITING | Dependent on Gate 1 | 2-3 hours |
| 4. Sentinel-2 Imagery | ⚠️ PARTIAL | Internal + data expansion | 1-2 weeks |
| 5. Spatial Features | ✅ COMPLETE | — | Done |
| 6. FABDEM Comparison | ⏸️ PENDING | Internal analysis | 4-6 hours |

---

## Infrastructure Status: ✅ READY

### Completed Components

1. **Schema Migration**: ✅
   - v2 (5-target) schema implemented
   - Backward compatible with v1
   - Numeric-safe metadata
   - Tests passing

2. **Label Pipeline**: ✅
   - Nullable reference schema
   - Per-field provenance
   - Separated target semantics
   - Review status filtering

3. **Geographic Splits**: ✅
   - Basin-stratified algorithm
   - Graph isolation validation
   - Versioned manifest system

4. **Spatial Features**: ✅
   - OSM proximity integrated
   - WorldCover land cover integrated
   - Missingness flags documented

5. **Test Coverage**: ✅
   - 19/19 integration tests passing
   - Synthetic fixture tests passing
   - Schema validation tests passing

---

## Critical Path to Training Authorization

### Phase 1: External Data Acquisition (1-4 weeks)
**USER ACTION REQUIRED**

1. **Verified Plants** (Priority P0):
   - Engineering review of 211 candidates
   - Extract/verify coordinates
   - Reconcile engineering quantities
   - Mark ≥20 positive + ≥10 negative as "reviewed"

2. **Daily Discharge** (Priority P0):
   - Authorize ICIMOD/DHM access OR
   - Provide licensed gauge dataset

### Phase 2: Internal Preparation (3-5 days)
**Can proceed in parallel with Phase 1**

1. Apply geographic splits (2-3 hours) — after plant coordinates available
2. FABDEM comparison analysis (4-6 hours)
3. Sentinel-2 scene expansion (1-2 weeks)
4. Corridor mask generation (1-2 days)
5. Final feature validation (1 day)

### Phase 3: Readiness Gate (1 day)

1. Run final `training_readiness.py` audit
2. Validate all gates pass
3. Generate training authorization report
4. Document limitations and assumptions

### Phase 4: Training (After authorization)

1. Train tabular baselines (Random Forest, XGBoost)
2. Establish baseline metrics
3. Train multimodal CNN/MLP/GNN model
4. Geographic validation on held-out test set
5. Model card and uncertainty quantification

---

## Recommendations

### Immediate Actions

1. **User**: Prioritize verified plant record review — this is the critical path blocker
2. **User**: Initiate daily discharge procurement process
3. **System**: Complete FABDEM comparison analysis (can proceed independently)
4. **System**: Prepare Sentinel-2 scene selection criteria for verified sites

### Training Start Conditions

**DO NOT BEGIN TRAINING** until:

✅ Schema migration complete (DONE)  
✅ Infrastructure validated (DONE)  
❌ ≥20 reviewed plants with coordinates  
❌ ≥10 daily discharge stations with Q40  
❌ Geographic splits validated  
❌ Scientific readiness review passed  

**Estimated Earliest Training Start**: 2-5 weeks (dependent on external data acquisition)

---

## Files Created/Updated This Session

1. `nepal_data/model_adapter.py` — v2 schema with 5-target support
2. `model_integration/train.py` — Schema-aware training pipeline
3. `model_integration/label_pipeline.py` — Nullable reference schema
4. `model_integration/spatial_splits.py` — Geographic partition system
5. `model_integration/test_label_generation.py` — Synthetic fixture tests
6. `RiverGraph/hdx_gatv2_hydropower.py` — Configurable output dimension
7. `research/training_handoff/STATUS_REPORT.md` — Detailed status
8. `research/training_handoff/READINESS_GATE_REPORT.md` — This document

---

**Report Generated**: 2026-11-30T05:13:39Z  
**Next Review**: After plant record review and discharge acquisition  
**Contact**: Resume with updated plant/discharge data for Phase 2 preparation
