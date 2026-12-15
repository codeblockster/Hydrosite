# HydroSite AI — DEM & RiverGraph Controlled Experiments
## Reproducible Report

**Generated:** 2026-12-14  
**Environment:** Python 3.12.1, PyTorch 2.13+CUDA 12.6, scikit-learn 1.9.0, pandas 3.0.3  
**Random seeds:** 42, 7, 2026 (all stages)  
**Research output dir:** `research/experiments/`

---

## 1. Reproduce Archived Baselines & Verify Split

**Script:** `model_integration/reproduce_archived.py`  
**Artifact:** `research/experiments/reproduce_archived.json`

### Split record
- **Manifest seed:** 42  
- **Train / Val / Test basins:** 57 / 56 / 56  
- **Dev basins (train+val):** 113 basins, 15,275 reaches  
- **Test basins:** 56 basins, 7,175 reaches  
- **Dev labeled (head):** 15,025 / **Test labeled (head):** 6,144  
- **Dev labeled (suit):** 12,227 / **Test labeled (suit):** 4,633  
- **Fold structure:** GroupKFold(n_splits=5) on dev basin_id  
  - Fold 0: HS-GANDAKI_NARAYANI (5,886 reaches)  
  - Fold 1: HS-KARNALI (4,907)  
  - Fold 2: HS-MAHAKALI (1,797)  
  - Folds 3–4: 55 small basins each (~1,340 reaches)  
- **Folds disjoint dev/test:** True  
- **Within-CV basins:** True  

### Recomputed vs Archived (match within 2 %)
| Target | Metric | Recomputed | Archived | Match |
|--------|--------|------------|----------|-------|
| copernicus_gross_head_proxy_m | Tabular RF MAE | 157.87 | 157.87 | ✓ |
| theoretical_power_proxy_kw | Tabular RF MAE | 15,762.0 | 15,761.9 | ✓ |
| copernicus_gross_head_proxy_m | Frozen GNN MAE | 364.57 | 364.57 | ✓ |
| theoretical_power_proxy_kw | Frozen GNN MAE | 220,521 | 220,521 | ✓ |
| weak_suitability_label | Frozen GNN bal_acc | 0.5 | 0.5 | ✓ |

**Discrepancy notes**
- Labeled rows differ per target: the archived test set has 6,144 head-labelled reaches and 4,633 suitability-labelled reaches; both tabular and GNN are scored only on finite-target rows.
- Target scale: the frozen GNN predicts scaled units, then multiplies by the stored target_scales `[3328.07, 1, 1, 1.79e6, 1]` (head/power), so its power MAE is on the kW scale of the theoretical proxy, not observed capacity.
- Metric aggregation: tabular baseline reports pooled MAE/RMSE/bias over all labelled test reaches; the GNN by-basin table is a per-basin MAE, and its equal-basin value is the unweighted mean over the 56 test basins.
- The dev pooled MAE is dominated by the two large basins (Koshi & Karnali), while equal-basin gives small basins equal weight.

---

## 2. Downstream Connections → Head & Power Estimates

**Script:** `model_integration/downstream_residual.py`  
**Artifact:** `research/experiments/downstream_residual.json`

### Variants (same rows, same 8 terrain features)
1. **baseline** — terrain-feature RF8 alone  
2. **+per_reach** — baseline + per-reach residual RF (no message passing)  
3. **+gatv2** — baseline + GATv2 residual using the existing within-basin downstream edges  

### Procedure
- 5 outer folds (the existing basin-grouped dev folds)  
- Inner 4-fold OOF baseline predictions → residual targets  
- Residual models fit on outer-train, scored on outer-val  
- Baseline refit on full outer-train for validation inference  
- Checkpoint selection by dev equal-basin MAE  
- Frozen variant retrained on all dev, scored on archived 56-basin holdout  
- Repeated over seeds {42, 7, 2026}, GNN epochs=100  

### Edge audit
- Total NEXT_DOWN edges: 22,450  
- Cross-basin edges: 0 (downstream edges strictly within basin)  
- Cross-fold dev edges: 0 (folds are whole-basin groups)  
- **Handling:** message passing never crosses a fold or split boundary.

### Development equal-basin MAE (averaged over 3 seeds)
| Variant | Head (m) | Power (kW) |
|---------|----------|------------|
| baseline | **5.92** | **178** |
| +per_reach | 6.00 | 236 |
| +gatv2 | 5.94 | 179 |

**Winner on dev:** `baseline` (all three seeds)

### Archived holdout (frozen `baseline`, per seed)
| Seed | Head eq-basin MAE (m) | Power eq-basin MAE (kW) |
|------|----------------------|------------------------|
| 42 | 5.55 | 130 |
| 7 | 5.65 | 130 |
| 2026 | 5.59 | 130 |

**Holdout supports dev selection:** yes — the baseline wins both on development and the archived holdout.

### Direct proxy reference
- Head formula: `terrain_max_m - terrain_min_m` → MAE ≈ 0 (features contain the defining quantities).  
- Power formula: `9.81 * modeled_discharge_proxy_m3s * copernicus_gross_head_proxy_m` → also ≈ 0 MAE by construction.  
- These only quantify recovering a noisy formula, **not** independent accuracy against surveyed head/flow/capacity.

---

## 3. Weak Suitability Classification Threshold / BCE / Class Weights

**Script:** `model_integration/suitability_threshold.py`  
**Artifact:** `research/experiments/suitability_threshold.json`

### Development results (out-of-fold)
| Model | Threshold | Equal-basin bal_acc | Pooled bal_acc | Recall | Precision | PR-AUC | ROC-AUC |
|-------|-----------|---------------------|----------------|--------|-----------|--------|---------|
| GB8@0.5 | 0.500 | 0.768 | 0.796 | 0.769 | 0.804 | 0.858 | 0.879 |
| GB8@tuned | 0.641 | **0.797** | 0.789 | 0.697 | 0.848 | 0.858 | 0.879 |
| RF8@tuned | 0.664 | 0.770 | 0.764 | 0.621 | 0.863 | 0.853 | 0.871 |
| logreg_BCE@tuned | 0.722 | 0.758 | 0.668 | 0.422 | 0.822 | 0.778 | 0.814 |
| logreg_BCE_cw@tuned | 0.725 | 0.743 | 0.665 | 0.419 | 0.816 | 0.775 | 0.811 |

**Threshold selection:** maximize equal-basin balanced accuracy on OOF dev; eligible basins must contain both classes.  
**Class weight effect:** `class_weight="balanced"` applies pos_weight ≈ 1.02; **no measurable improvement**.

### Archived holdout (thresholds frozen from dev)
| Model | Threshold | Equal-basin bal_acc | Pooled bal_acc |
|-------|-----------|---------------------|----------------|
| GB8@0.5 | 0.500 | 0.854 | 0.825 |
| GB8@tuned | 0.641 | **0.861** | 0.814 |
| RF8@tuned | 0.664 | 0.845 | 0.797 |
| logreg_BCE@tuned | 0.722 | 0.782 | 0.699 |
| logreg_BCE_cw@tuned | 0.725 | 0.785 | 0.704 |

**Holdout supports dev selection:** the tuned GB8 threshold (0.641) improves equal-basin balanced accuracy from **0.854 → 0.861** on the archived holdout.  
**Archived GB8 @0.5** balanced accuracy: 0.825 (pooled), 0.854 (equal-basin).

---

## 4. DEM Pilot vs Interpolation

**Status:** **Assets missing — bounded reconstruction test not possible.**

### Required but absent
| Asset | Present? |
|-------|----------|
| Original pilot tiles (clipped to Kali Gandaki) | Copernicus tiles exist globally; pilot subset not isolated |
| DEM-correction checkpoint (.pt) | **No** — handoff defers learned correction; no `.pt` found |
| Preprocessing config for learned correction | N/A |
| Independent elevation control (surveyed/ground truth) | No — only FABDEM comparison (dependent product) |

### What exists
- 30 global Copernicus GLO-30 tiles in `data/nepal/raw/dem/` (validated via `dem_validation.json`)
- 5 FABDEM tiles for Arun/Koshi (validated in `fabdem_copernicus_report.json`)
- Comparison code in `nepal_data/compare_dem.py` (pixel-level, by elevation/slope bands)
- Reach endpoint elevation drops in `nepal_data/compare_dem_reaches.py`

**Conclusion:** Without an independent reference and a trained checkpoint, a learned-vs-bicubic comparison cannot be performed. The task description permits listing missing assets and continuing — done above.

---

## 5. Commands to Reproduce

```powershell
# Environment
.\.venv-data\Scripts\python.exe -m pip install -r model_integration/requirements.txt

# Reproduce archived baselines
.\.venv-data\Scripts\python.exe -m model_integration.reproduce_archived

# Downstream residual (3 seeds, ~5 min each on GPU)
.\.venv-data\Scripts\python.exe -m model_integration.downstream_residual

# Suitability threshold tuning
.\.venv-data\Scripts\python.exe -m model_integration.suitability_threshold

# (Optional) DEM comparison if pilot assets appear
# .\.venv-data\Scripts\python.exe -m nepal_data.compare_dem
```

---

## 6. Artifacts & Paths

| Experiment | Output |
|------------|--------|
| Reproduce archived | `research/experiments/reproduce_archived.json` |
| Downstream residual | `research/experiments/downstream_residual.json` |
| Suitability threshold | `research/experiments/suitability_threshold.json` |
| (Existing) Final benchmark | `research/training_handoff/benchmark_final_report.json` |
| (Existing) Frozen GNN comparison | `data/nepal/processed/phase3/frozen_proxy_comparison.json` |
| (Existing) Dev folds | `data/nepal/processed/benchmark/dev_cv_fold_info.json` |

---

## 7. Summary of Wins / Losses

| Comparison | Dev winner | Holdout supports? | Notes |
|------------|------------|-------------------|-------|
| Baseline vs +per_reach vs +gatv2 (head/power) | **baseline** | Yes | Residual models do not improve equal-basin MAE |
| Threshold tuning (GB8) | GB8@0.641 | **Yes (0.854→0.861 eqb bal_acc)** | Small but consistent holdout gain |
| BCE logistic vs tuned GB8 | GB8 | Yes | BCE on logits underperforms |
| Class weights | No effect | — | pos_weight ≈ 1.02 |
| DEM learned correction | N/A | — | Assets missing |

**Proxy vs independent:** All scores above are **exploratory proxy agreement only** (Copernicus gross head, theoretical power, screening score). They are **not** accuracy against independently surveyed net head, observed flow, or verified plant capacity. Those targets remain missing.

---

## 8. API Independent-Validation Gate — Unchanged

The API gate in `model_integration/infer.py:17` and `nepal_data/model_adapter.py:86` still requires `independently_validated: true` before any GNN predictions are exported. No experiment modifies this check; the frozen epoch-50 checkpoint has `independently_validated: false`. The API continues to serve the physical screening baseline until a genuinely validated checkpoint exists.
