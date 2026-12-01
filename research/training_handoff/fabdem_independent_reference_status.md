# FABDEM Independent Reference Status

## Task 7: Independent Reference Check

**Date**: 2026-11-30T06:16Z

---

## Search Results

A comprehensive search of the HydroSite AI repository was conducted for independent terrain reference data that could validate FABDEM or Copernicus GLO-30 accuracy.

### Searched Sources

1. **HMA 8m DEM**: Not found in repository
2. **ICESat-2 elevation points**: Not found in repository
3. **Surveyed benchmarks**: Not found in repository
4. **Lidar data**: Not found in repository
5. **Published engineering elevation data**: Partial data exists but insufficient

### Available Engineering References

The repository contains **211 preliminary plant reference candidates** from:
- DoED operating plants (198 records)
- GloHydroRes (12 records)
- World Bank documents (1 record)

However, these records currently have:
- **No intake/tailrace coordinates** (all None)
- **No gross head values** (all None)
- **Review status = "preliminary"** (not independently verified)

The engineering references exist as capacity/power data but **lack the precise elevation measurements required for DEM validation**.

---

## Independent Reference Gate Status: **BLOCKED**

### Finding

**Absolute FABDEM accuracy cannot be established locally** without independent reference elevations.

### Implications

1. **Cannot determine which DEM is more accurate**
   - FABDEM shows systematic negative bias (mean: -5.6m to -13.4m)
   - This is **expected** for bare-earth correction (removes vegetation/buildings)
   - Cannot confirm this represents true ground without survey data

2. **Cannot validate engineering head estimates**
   - Gross head calculations depend on accurate endpoint elevations
   - Disagreements between DEMs (3,877 reaches flagged) cannot be resolved
   - Both DEMs remain plausible without ground truth

3. **Cannot approve FABDEM for production use**
   - Comparative diagnostics available (FABDEM vs Copernicus)
   - Relative differences documented
   - Absolute accuracy unknown

---

## Recommendations

### Use Only Comparative Diagnostics

**Permitted analyses**:
- Document relative differences between FABDEM and Copernicus
- Identify reaches with material disagreements (>5m or >20% difference)
- Flag areas with potential vegetation/building bias
- Stratify differences by elevation, slope, and land cover

**Prohibited claims**:
- ❌ "FABDEM is more accurate than Copernicus"
- ❌ "FABDEM improves head estimates"
- ❌ "Use FABDEM for engineering design"
- ❌ "FABDEM corrects Copernicus errors"

### Acceptable Use Cases

FABDEM may be used as:

1. **Comparison terrain source** to assess vegetation/building bias magnitude
2. **Uncertainty indicator** where DEMs disagree materially
3. **Bare-earth proxy** for land-cover stratified analysis
4. **Optional feature** marked as experimental and not production-ready

### Required for Production Approval

To approve FABDEM for production model features or engineering calculations:

1. **Obtain independent reference data**:
   - Surveyed benchmarks with known elevations
   - Differential GPS measurements at project sites
   - Engineering drawings with verified elevations
   - ICESat-2 or lidar point clouds

2. **Validate against references**:
   - Calculate FABDEM vs reference MAE/RMSE
   - Calculate Copernicus vs reference MAE/RMSE
   - Compare which DEM has lower error
   - Quantify accuracy by terrain type

3. **Document validation results**:
   - Independent validation report
   - Error statistics by elevation/slope/land cover
   - Confidence intervals
   - Limitations and uncertainty

4. **Obtain user approval**:
   - Review validation results
   - Approve for specific use cases
   - Accept licensing restrictions (CC BY-NC-SA 4.0)

---

## Current Status Summary

| Requirement | Status | Notes |
|-------------|--------|-------|
| Independent reference data | ❌ NOT AVAILABLE | No survey data in repository |
| Absolute accuracy validation | ❌ BLOCKED | Cannot proceed without references |
| Comparative analysis | ✅ COMPLETE | FABDEM vs Copernicus documented |
| Production approval | ❌ BLOCKED | Accuracy unknown, license restricted |

---

## Conclusion

**FABDEM accuracy cannot be established locally.** 

The comparison between FABDEM and Copernicus documents relative differences (mean: -5.6m to -13.4m, suggesting vegetation removal). Without independent reference elevations, neither DEM can be validated for absolute accuracy.

**Recommendation**: Keep existing Copernicus-based features unchanged. Use FABDEM only as an optional comparison or uncertainty indicator, clearly marked as experimental and not independently validated.

---

**Report prepared**: 2026-11-30T06:16Z  
**Independent reference gate**: BLOCKED  
**Production approval**: NOT GRANTED
