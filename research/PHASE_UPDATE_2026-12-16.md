# HydroSite AI validation update

16 December 2026 · Supplement to the revised project report

## 1. Gauge observations

The supplied DFL files contain 4,349 daily flows in m³/s from 2016 through 2019. The station IDs and declared units match the expected format. No duplicate station days, negative flows, nonfinite observations or spikes exceeding ten times the rolling seven-day median were detected. All 142 available monthly averages agree with daily aggregation within 0.49%. These summaries share a source with the daily files. Source authenticity, station history, regulation and permissions for redistribution still need confirmation.

| Station | HydroRIVERS reach | Distance (m) | Days | Mean | Q40 | Q95 | HydroRIVERS mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| 240 Karnali Asaraghat | 40733069 | 70.2 | 1,461 | 535.13 | 366.0 | 115.0 | 531.87 |
| 420 Kaligandaki Kotagaun | 40806005 | 5.2 | 1,461 | 414.20 | 239.0 | 89.5 | 516.25 |
| 439.35 Marsyangdi Bhakundebesi | 40776632 | 68.1 | 1,427 | 125.04 | 86.1 | 28.8 | 131.62 |

Q40 and Q95 are the linearly interpolated 60th and 5th percentiles of available flows. Station 439.35 lacks 26–28 July 2016 and all July 2017. No values were filled. Missing monsoon days can bias the estimates. The four-year window provides a preliminary flow duration curve only. The seasonal file groups June–September and the remaining months within each calendar year.

Nearest-reach screening used local UTM distance, a 500 m limit, the same basin and a maximum 10% upstream-area difference. All three matches were within 1.11% by area. The largest difference between the long-term HydroRIVERS mean and available gauge mean was +102.06 m³/s at station 420. The periods differ. GloFAS series in these basins are anchored at stations 280 and 450. Daily NSE, RMSE, MAE, seasonal errors and low-flow bias require time-aligned flow series at the three actual sites.

## 2. Engineering references

All 211 entries are preliminary and lack intake coordinates. The two Kali Gandaki A entries share the same 144 MW capacity. Resolve the 141 versus 142 m³/s design-flow discrepancy before consolidation. Two Seti Khola HPP records have different capacities, 3.5 and 25 MW. Check project identity before merging. All four remain in the review file. Obtain surveyed layouts, head definitions, operating data and independently reviewed suitability examples.

## 3. Learning and evaluation

The archived forward pass covered 169 graphs, 22,450 reaches and 21,169 rows with at least one proxy label. Strict evaluation found 38 shared level-12 catchments, including six spanning all three partitions. The original scores remain exploratory. The proposed assignment has 14,314 training, 4,938 validation and 3,198 test rows, with no shared level-12 catchments. These previously used sites cannot provide a fresh independent test. Refit from scratch for a revised proxy experiment and reserve genuinely new sites for independent evaluation.

Reviewed plant targets now have separate graph, manifest and checkpoint paths. References cannot count as negative examples. No new model was fitted or published.

## 4. Terrain

The corrected comparison uses routed, signed endpoint differences for both DEMs. It excludes incomplete endpoints and uncertain orientation. Across 6,006 paired reaches the median absolute difference was 1.38 m. Of these, 1,784 triggered a review rule for differences above 5 m, relative differences above 20% where the absolute Copernicus drop exceeded 1 m, or opposite signs. FABDEM derives from Copernicus. Independent control and the original EDSR code, georeferenced arrays and checkpoint remain unavailable. These measurements cannot establish super-resolution accuracy.

## 5. Application

Data status now shows preliminary gauge summaries and a CSV download. The existing screening model and publication restrictions remain in place. Engineering exports, operational deployment, performance and usability evidence remain outstanding.

## 6. Reproduction and remaining evidence

Run from the repository root in the project environment.

```powershell
python -m nepal_data.gauge_audit Bishal
python -m model_integration.splits --plan-proxy
python -m model_integration.train --dry-run
```

The [audit directory](../data/nepal/processed/gauge_audit/) contains source hashes in daily.parquet, station and monthly summaries, missing dates, seasonal statistics, flow duration curves, plant review rows and the separate terrain endpoint comparison. The [proposed partition](../data/nepal/processed/phase3/proposed_proxy_split.csv) preserves the archived assignments. Running nepal_data.compare_dem_reaches regenerates the endpoint comparison and also replaces the standard terrain comparison outputs.

The historical preservation check expects 56,320 bytes for RiverGraph/hdx_gatv2_hydropower.py. The initial Git version and current checkout have 57,124 bytes. Reconcile this against the original archive before claiming file preservation. The formal filing date and student identifier still require author confirmation. Final presentation and feasibility claims remain pending independent evidence.
