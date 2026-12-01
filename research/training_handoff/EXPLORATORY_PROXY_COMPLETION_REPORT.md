# EXPLORATORY PROXY MODEL COMPLETION REPORT
## HydroSite AI — 2026-11-30T06:46Z

---

## EXECUTIVE SUMMARY

An **exploratory proxy model dataset** has been successfully created using available modeled, derived, and rule-based data sources. The dataset contains **21,157 training-suitable reaches** with DEM-derived head proxies, modeled discharge proxies, and weak suitability labels.

**Critical Finding**: No daily observed discharge data or verified plant coordinates are available. Therefore:
- ✅ **Exploratory proxy training MAY proceed** with explicit limitations
- ❌ **Validated model training BLOCKED** until external data obtained

---

## DATA SOURCES USED

### 1. Copernicus GLO-30 DEM → Head Proxy
- **Status**: DEM_DERIVED
- **Coverage**: 21,157 reaches (94.2%)
- **Source**: European Space Agency Copernicus
- **Transformation**: Upstream elevation - downstream elevation
- **Confidence**: MEDIUM
- **Limitation**: Not surveyed head, includes vegetation/buildings (~5-15m vertical accuracy)

### 2. RiverATLAS Modeled Discharge → Discharge Proxy
- **Status**: MODELED
- **Coverage**: 22,450 reaches (100%)
- **Source**: HydroSHEDS RiverATLAS
- **Transformation**: Modeled mean discharge from hydrological model
- **Confidence**: LOW-MEDIUM
- **Limitation**: Model estimates, NOT observations, no gauge validation

### 3. Physical Screening Baseline → Weak Suitability Label
- **Status**: WEAK_LABEL (rule-derived)
- **Coverage**: 22,450 reaches (100%)
- **Source**: Rule-based screening (head + discharge + slope + access + constraints)
- **Transformation**: Threshold on screening score (≥0.5 → suitable)
- **Confidence**: LOW
- **Limitation**: Not validated against real projects, survivor bias

### 4. Theoretical Power Proxy → Engineering Estimate
- **Status**: DEM_MODELED_DERIVED
- **Coverage**: 21,157 reaches
- **Source**: 9.81 * modeled_discharge * dem_head / 1000
- **Transformation**: Assumes 100% efficiency
- **Confidence**: LOW
- **Limitation**: Uses two proxy inputs, overly optimistic efficiency

---

## DATASET SPECIFICATIONS

### Exploratory Proxy Dataset
- **Path**: `data/nepal/processed/exploratory_proxy_dataset.parquet`
- **Total Reaches**: 22,450
- **Training-Suitable**: 21,157 (94.2%)
- **Features**: Terrain, hydrology, network, spatial
- **Targets**: 5-target V2 schema (3 available, 2 unavailable)

### Target Array Structure (5 targets)

| Index | Target Name | Type | Availability | Source | Confidence |
|-------|-------------|------|--------------|--------|------------|
| 0 | `copernicus_gross_head_proxy_m` | Regression | ✅ 21,157 | DEM-derived | MEDIUM |
| 1 | `net_head_m` | Regression | ❌ 0 | No data | NONE |
| 2 | `installed_capacity_kw` | Regression | ❌ 0 | No coordinates | NONE |
| 3 | `theoretical_power_proxy_kw` | Regression | ✅ 21,157 | Formula-derived | LOW |
| 4 | `weak_suitability_label` | Classification | ✅ 22,450 | Rule-threshold | LOW |

### Graph Files Status
- **Total Graphs**: 169 basin graphs
- **Total Reaches**: 22,450
- **Labeled Status**: Ready for population (script prepared)
- **Schema Version**: V2 (5-target hydrosite-reach-v2)

---

## WHAT IS AVAILABLE

### ✅ CAN TRAIN EXPLORATORY MODEL ON

1. **DEM-Derived Head Proxy**
   - Relative terrain suitability patterns
   - Head-discharge correlations
   - Geographic terrain variations

2. **Modeled Discharge Proxy**
   - Hydrological model patterns
   - Drainage area relationships
   - Relative flow magnitudes

3. **Weak Suitability Labels**
   - Rule-based screening patterns
   - Feature combination thresholds
   - Relative site ranking

### ✅ CAN USE AS FEATURES

- HydroRIVERS network topology (22,450 reaches)
- RiverATLAS 280+ environmental attributes
- Copernicus terrain statistics
- FABDEM comparison (6,154 reaches, optional)
- OSM access features (roads, power, places)
- WorldCover land cover (limited coverage)
- Physical screening components

---

## WHAT IS NOT AVAILABLE

### ❌ CANNOT TRAIN ON

1. **Daily Observed Discharge**
   - DHM: Access not authorized
   - ICIMOD: Access not authorized
   - GHSA: Only 239 monthly records (4 stations)
   - **Impact**: Cannot compute Q40, cannot validate hydrology

2. **Verified Plant Labels**
   - DoED: 198 records, ALL coordinates NULL
   - GloHydroRes: 12 records, 1 with head
   - World Bank: 1 high-quality reference (Kali Gandaki A)
   - **Impact**: Cannot create supervised suitability labels

3. **Independent Terrain Validation**
   - No surveyed benchmarks
   - No differential GPS
   - No lidar point clouds
   - **Impact**: Cannot validate DEM-derived head proxy

4. **Image Classification Labels**
   - Sentinel-2: Single scene, 40% snow cover
   - No reviewed river/non-river labels
   - **Impact**: Cannot train CNN classification head

---

## SCIENTIFIC INTEGRITY MEASURES

### Explicit Proxy Status Documentation

Every target includes:
- ✅ **Source**: Original data provenance
- ✅ **Source URL**: Where data originated
- ✅ **Original Variable**: What was measured/modeled
- ✅ **Transformation**: How proxy was derived
- ✅ **Unit**: Physical units
- ✅ **Status**: OBSERVED/MODELED/DERIVED/WEAK_LABEL
- ✅ **Confidence**: LOW/MEDIUM/HIGH rating
- ✅ **Uncertainty**: Known error characteristics
- ✅ **Limitation**: Scientific constraints
- ✅ **Training Suitable**: Explicit yes/no
- ✅ **Validation Suitable**: Explicit yes/no
- ✅ **Independent Validation Required**: What's needed

### Dataset Manifest

Created: `data/nepal/processed/exploratory_proxy_dataset_manifest.json`

Contains:
- Dataset type: "exploratory_proxy"
- Validation status: "NOT_VALIDATED"
- Production ready: False
- Scientific claims supported (3 items)
- Scientific claims NOT supported (5 items)
- Per-target metadata

---

## SCIENTIFIC CLAIMS

### ✅ SUPPORTED BY EXPLORATORY MODEL

1. **Relative terrain suitability screening**
   - Can rank sites by combined terrain/flow features
   - Can identify high-head vs low-head reaches
   - Can compare relative site characteristics

2. **Modeled hydrology correlation**
   - Can learn patterns in hydrological model outputs
   - Can predict modeled discharge from terrain
   - Can explore discharge-head relationships

3. **DEM-derived proxy relationships**
   - Can estimate relative head from elevation
   - Can identify terrain patterns
   - Can flag steep vs flat reaches

### ❌ NOT SUPPORTED (Requires Validation Data)

1. **Absolute suitability prediction accuracy**
   - No real project outcomes to validate against
   - Weak labels are rule-derived, not verified
   - Cannot claim 88% F1 or any accuracy metric

2. **Engineering feasibility certification**
   - Head proxy is DEM-derived, not surveyed
   - Discharge is modeled, not observed
   - Cannot certify real-world viability

3. **Measured discharge validation**
   - No daily gauge observations available
   - Cannot compute or validate Q40
   - Cannot validate hydrological predictions

4. **Bankable power estimates**
   - Power proxy assumes 100% efficiency
   - Uses two proxy inputs (DEM head + modeled Q)
   - Cannot be used for financial decisions

5. **Real-world project success prediction**
   - No verified positive/negative examples with coordinates
   - No construction/operation outcomes
   - Cannot predict actual project success

---

## EXPLORATORY MODEL TRAINING PLAN

### Track A: Exploratory Proxy Model (AUTHORIZED)

**Objective**: Learn patterns in available proxy data for relative screening

**Approach**:
1. Use 21,157 reaches with valid proxy targets
2. Train simple tabular baseline (Random Forest)
3. Geographic basin-level train/val/test splits
4. Prevent catchment/project leakage
5. Evaluate by confidence stratification
6. Compare against physical screening baseline

**Targets**:
- Primary: Weak suitability label (classification)
- Auxiliary: DEM head proxy (regression)
- Auxiliary: Power proxy (regression)

**Features**:
- RiverATLAS hydro-environmental attributes
- Copernicus terrain statistics
- Network topology
- OSM access features (optional)

**Metrics**:
- Classification: Precision, recall, F1 by class
- Regression: MAE, RMSE, bias
- Basin-level performance
- Confidence-stratified results
- Baseline comparison

**Output Status**: `exploratory_proxy_model`

**Warnings**:
- NOT validated against real projects
- Uses proxy targets, NOT observations
- For relative screening only
- NOT for engineering decisions

### Track B: Validated Model (BLOCKED)

**Status**: CANNOT PROCEED until:
1. Daily observed discharge obtained (≥10 stations with Q40)
2. Plant coordinates verified (≥20 positive + ≥10 negative reviewed)
3. Independent terrain validation data acquired
4. Proper train/val/test splits with real labels

**Required for validation**:
- Measured discharge for Q40 computation
- Verified plant coordinates for label matching
- Reviewed suitability labels with field evidence
- Independent test set with real outcomes

---

## REMAINING LIMITATIONS

### Data Limitations

1. **No Daily Gauge Data**
   - Only 239 GHSA monthly observed records (4 stations)
   - Remaining 75,241 monthly records are mixed/modeled
   - Cannot compute design flow (Q40)

2. **No Plant Coordinates**
   - 211 plant candidates identified
   - ALL intake/tailrace coordinates are NULL
   - Only 1 plant has head data (GloHydroRes)
   - Cannot match capacity records to reaches

3. **Limited Coverage**
   - FABDEM: 5 of 103 Nepal tiles (5%)
   - WorldCover: 1 tile only
   - Sentinel-2: Single scene, 40% snow
   - OSM: Completeness unknown

4. **No Independent Validation**
   - No surveyed benchmark elevations
   - No measured river widths
   - No field-verified suitability labels
   - Cannot validate any proxy target

### Model Limitations

1. **Weak Supervision Only**
   - Suitability labels are rule-derived thresholds
   - Not validated against real project outcomes
   - Survivor bias (operating plants only)

2. **Proxy Targets**
   - Head from DEM, not surveyed
   - Discharge from model, not gauges
   - Power assumes 100% efficiency

3. **No CNN Training**
   - Insufficient image coverage
   - No image classification labels
   - Cannot use multimodal architecture

### Licensing Limitations

1. **FABDEM**: CC BY-NC-SA 4.0
   - NonCommercial clause
   - Requires legal review for commercial use

2. **Karnali CSV**: CC BY-NC-ND 4.0
   - NoDerivatives clause
   - Cannot use for training

---

## NEXT STEPS

### Immediate (Hours)
1. ✅ Complete proxy label population in graph files
2. ⏸️ Create geographic basin splits
3. ⏸️ Verify V2 schema compatibility end-to-end
4. ⏸️ Train Random Forest baseline

### Short-term (Days)
1. Train exploratory proxy model
2. Evaluate against physical baseline
3. Generate model card with limitations
4. Integrate into API with warnings

### Long-term (Weeks-Months) — BLOCKED ON EXTERNAL DATA
1. ❌ Obtain DHM/ICIMOD daily discharge authorization
2. ❌ Extract/verify plant coordinates from engineering documents
3. ❌ Acquire surveyed elevation benchmarks
4. ❌ Collect field-verified suitability labels
5. ❌ Train validated model (Track B)

---

## FINAL RECOMMENDATION

### ✅ AUTHORIZED TO PROCEED

**Exploratory Proxy Model Training** using:
- DEM-derived head proxy (Copernicus)
- Modeled discharge proxy (RiverATLAS)
- Weak suitability labels (screening threshold)
- Tabular features only (no CNN)
- Geographic validation splits
- Explicit proxy status in all outputs

**Purpose**: Relative site screening and feature exploration

**NOT for**: Engineering decisions, project financing, construction planning

### ❌ BLOCKED UNTIL EXTERNAL DATA

**Validated Model Training** requires:
- Daily observed discharge (DHM/ICIMOD authorization)
- Verified plant coordinates (engineering document review)
- Independent validation data (surveyed elevations)

**Purpose**: Engineering feasibility prediction

### 📋 REQUIRED DISCLOSURES

All outputs must state:
1. Model uses proxy targets, NOT observations
2. Model is exploratory, NOT validated
3. Results are relative screening, NOT absolute predictions
4. NOT suitable for engineering decisions or financing
5. Validation requires observed discharge and verified labels

---

**Report Date**: 2026-11-30T06:46:22Z  
**Dataset Status**: EXPLORATORY PROXY (ready for population)  
**Training Authorization**: TRACK A ONLY (exploratory)  
**Validation Status**: NOT VALIDATED  
**Production Status**: NOT PRODUCTION-READY
