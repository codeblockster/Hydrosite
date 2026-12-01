# EXPLORATORY PROXY MODEL: CURRENT STATUS
## HydroSite AI — 2026-11-30T06:44Z

---

## PHASE COMPLETION STATUS

| Phase | Status | Progress |
|-------|--------|----------|
| ✅ Phase 1: Data Inventory | COMPLETE | All sources catalogued |
| ✅ Phase 2: Discharge Alternatives | COMPLETE | Modeled discharge proxy identified |
| ⏸️ Phase 3: Plant References | PARTIAL | 211 candidates, 0 with coordinates |
| ✅ Phase 4: Proxy Target Definitions | COMPLETE | 6 targets defined with metadata |
| ✅ Phase 5: FABDEM Integration | COMPLETE | Comparison complete, optional features |
| ⏸️ Phase 6: Sentinel-2/Land Cover | PENDING | Coverage limited, no image labels |
| ⏸️ Phase 7: OSM/Spatial Features | PENDING | Available but not integrated |
| 🔄 Phase 8: Training Tracks | IN PROGRESS | Building Track A (exploratory) |
| ⏸️ Phase 9: Schema Compatibility | PENDING | V2 schema ready, needs verification |
| ⏸️ Phase 10: Safe Training | BLOCKED | Awaiting label population completion |
| ⏸️ Phase 11: Application Integration | PENDING | After training |
| ⏸️ Phase 12: Documentation | IN PROGRESS | This document |

---

## AVAILABLE DATA SOURCES

### ✅ SUITABLE FOR EXPLORATORY PROXY TRAINING

#### Terrain Data
- **Copernicus GLO-30 DEM**: 28 tiles, ~30m resolution, observed DSM
  - **Use**: DEM-derived gross head proxy
  - **Confidence**: MEDIUM (5-15m vertical accuracy)
  - **Limitation**: Includes vegetation/buildings, not surveyed head

- **FABDEM V1-2**: 5 tiles (Arun/Koshi only), modeled bare-earth
  - **Use**: Optional comparison only
  - **Confidence**: LOW (derived from Copernicus, no independent validation)
  - **Limitation**: Limited coverage, CC BY-NC-SA license

#### Hydrology Data
- **GloFAS Modeled Discharge**: Global 0.05° grid
  - **Use**: Modeled discharge proxy
  - **Confidence**: LOW-MEDIUM (hydrological model, not observations)
  - **Limitation**: Model output, coarse resolution, no gauge validation

- **RiverATLAS Discharge**: 22,450 reaches with modeled mean flow
  - **Use**: Modeled discharge proxy (already integrated)
  - **Confidence**: LOW-MEDIUM
  - **Limitation**: Modeled estimates, not observations

- **GHSA Monthly Flow**: 85 stations, 75,480 monthly records
  - **Use**: Monthly volume proxy (auxiliary feature)
  - **Confidence**: MIXED (239 observed records across 4 stations, rest modeled)
  - **Limitation**: Cannot compute daily Q40, sparse observations

#### Engineering References
- **DoED Plant Records**: 198 operating plants
  - **Use**: UNAVAILABLE (no coordinates to match to reaches)
  - **Status**: All intake/tailrace coordinates NULL
  - **Limitation**: Administrative capacity only, cannot create training labels

- **GloHydroRes**: 12 Nepal plants
  - **Use**: UNAVAILABLE (insufficient data)
  - **Status**: Only 1 of 12 has head data
  - **Limitation**: Small sample, cannot match to reaches

- **World Bank Kali Gandaki A**: 1 high-quality reference
  - **Use**: Single validation example
  - **Status**: 144 MW, 115m net head, 141-142 m³/s discharge
  - **Limitation**: Only 1 plant

#### Spatial Features
- **OSM Nepal Extract**: 617,628 roads, 626 power lines, 21,686 places
  - **Use**: Access/infrastructure features
  - **Confidence**: VARIABLE (crowdsourced, completeness unknown)

- **WorldCover 2021**: 1 tile, 10m resolution
  - **Use**: Land-cover features
  - **Limitation**: Single tile coverage

- **Sentinel-2 Pilot**: Tile 45RVM, B03/B04/B08/SCL
  - **Use**: LIMITED (40.4% snow/ice, single scene, no image labels)
  - **Limitation**: Cannot train CNN without labels

#### Network & Baseline
- **HydroRIVERS/RiverATLAS**: 22,450 reaches, 280+ attributes
  - **Use**: Graph structure + hydrological features
  - **Confidence**: HIGH (network topology)

- **Physical Screening Baseline**: 22,450 reaches with rule-based scores
  - **Use**: Baseline comparison, weak supervision proxy
  - **Confidence**: BASELINE (not ML-trained, not validated)

---

## EXPLORATORY PROXY DATASET

### Dataset Created
- **Path**: `data/nepal/processed/exploratory_proxy_dataset.parquet`
- **Total Reaches**: 22,450
- **Training-Suitable**: 21,157 (94.2%)
- **Status**: Built, ready for label population

### Proxy Targets Defined (5-Target V2 Schema)

| Index | Target Name | Type | Status | Source | Confidence |
|-------|-------------|------|--------|--------|------------|
| 0 | `copernicus_gross_head_proxy_m` | DEM_DERIVED | ✅ Available | Copernicus elevation difference | MEDIUM |
| 1 | `net_head_m` | UNAVAILABLE | ❌ Not available | No hydraulic loss data | NONE |
| 2 | `installed_capacity_kw` | UNAVAILABLE | ❌ Not available | No plant coordinates | NONE |
| 3 | `theoretical_power_proxy_kw` | DEM_MODELED_DERIVED | ✅ Available | 9.81 * Q_modeled * H_dem / 1000 | LOW |
| 4 | `weak_suitability_label` | WEAK_LABEL | ✅ Available | Screening score threshold | LOW |

### Target Metadata
Each target includes:
- **Source**: Data provenance
- **Source URL**: Original data location
- **Original Variable**: What was measured/modeled
- **Transformation**: How proxy was derived
- **Unit**: Physical units
- **Status**: OBSERVED/MODELED/DERIVED/WEAK_LABEL
- **Confidence**: LOW/MEDIUM/HIGH
- **Uncertainty**: Known error characteristics
- **Limitation**: Scientific constraints
- **Training Suitable**: Yes/No
- **Validation Suitable**: Yes/No
- **Independent Validation Required**: What's needed

---

## CURRENT BLOCKERS

### Critical (Prevent Validated Model)
1. ❌ **No Daily Observed Discharge**
   - DHM access not authorized
   - ICIMOD access not authorized  
   - Cannot compute Q40, cannot validate hydrology

2. ❌ **No Verified Plant Coordinates**
   - 211 candidates exist, ALL coordinates NULL
   - Cannot match capacity records to reaches
   - Cannot create suitability labels

3. ❌ **No Independent Terrain Validation**
   - No surveyed benchmarks
   - Cannot validate DEM-derived head proxy

4. ❌ **No Image Labels**
   - Cannot train CNN classification head
   - Sentinel-2 coverage limited (40% snow)

### Non-Critical (Allow Exploratory Model)
- ⚠️ Limited FABDEM coverage (5 of 103 tiles)
- ⚠️ Sparse GHSA observed records (239 of 75,480 rows)
- ⚠️ Small plant reference sample (12 GloHydroRes)

---

## EXPLORATORY PROXY MODEL PLAN

### Track A: Exploratory Training (PROCEEDING)

**Targets**:
1. DEM-derived head proxy (Copernicus)
2. Modeled discharge proxy (RiverATLAS)
3. Weak suitability label (screening threshold)

**Approach**:
- Use available proxy targets with explicit metadata
- Train simple tabular baseline (Random Forest)
- Geographic basin-level splits
- Evaluate by confidence stratification
- Report as EXPLORATORY, NOT VALIDATED

**Scientific Claims Supported**:
- Relative terrain suitability screening
- Modeled hydrology correlation patterns
- DEM-derived proxy relationships

**Scientific Claims NOT Supported**:
- ❌ Absolute suitability prediction accuracy
- ❌ Engineering feasibility certification
- ❌ Measured discharge validation
- ❌ Bankable power estimates
- ❌ Real-world project success prediction

### Track B: Validated Model (BLOCKED)

**Status**: BLOCKED until:
- Daily observed discharge obtained (≥10 stations with Q40)
- Plant coordinates verified (≥20 positive + ≥10 negative)
- Independent validation data acquired

---

## NEXT IMMEDIATE ACTIONS

### 1. Complete Label Population (IN PROGRESS)
- ✅ Proxy dataset built
- 🔄 Populating graph .npz files with targets
- ⏸️ Verify target masks and schema compatibility

### 2. Geographic Splits
- Freeze basin-level train/val/test partitions
- Prevent project/catchment leakage
- Ensure target coverage per split

### 3. Baseline Training
- Train Random Forest on tabular features
- Use only reaches with valid proxy targets
- Report confidence-stratified metrics

### 4. Schema Verification
- Confirm V2 (5-target) compatibility
- Test model adapter, train, infer modules
- Verify checkpoint metadata

### 5. Application Integration
- Add `exploratory_proxy_model` status
- Display warnings in API/UI
- Keep physical baseline as fallback

---

## REQUIRED DOCUMENTATION

### After Training
- ✅ `DATA_INVENTORY_COMPLETE.md` (complete)
- ✅ `EXPLORATORY_PROXY_TARGET_DEFINITIONS.json` (complete)
- ⏸️ `EXPLORATORY_PROXY_MODEL_CARD.md` (pending training)
- ⏸️ `VALIDATED_MODEL_GATE.md` (blocked)

### Dataset Manifest
- Source for each target
- Confidence for each target
- Limitation for each target
- Validation status: NOT_VALIDATED
- Production ready: False

---

## FINAL DECISION RULES

### ✅ MAY PROCEED WITH
- Exploratory proxy model training
- DEM-derived head proxy as target
- Modeled discharge proxy as target
- Weak screening label as supervision
- Tabular baseline comparison
- Geographic validation splits

### ❌ MUST NOT CLAIM
- Validated suitability prediction
- Engineering accuracy
- Measured discharge correlation
- Bankable feasibility
- Production-ready recommendations

### 🔄 IN PROGRESS
- Populating proxy labels in graph files
- Verifying schema compatibility
- Preparing baseline training

---

**Status Report Date**: 2026-11-30T06:44:48Z  
**Phase**: 8 of 12 (Training Tracks)  
**Track A Status**: Building exploratory proxy dataset  
**Track B Status**: BLOCKED (external data required)  
**Training Authorization**: EXPLORATORY ONLY
