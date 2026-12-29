# Kali Gandaki ATL08 correction

All 356 local ATL08 V007 subsets were read. Heights are 20 m terrain fits minus the bilinearly sampled EGM2008 geoid. The uncertainty field describes the parent 100 m segment. The uncertainty limits are experimental choices. Heights above or equal to 3,000 m are classified as high using ATL08 orthometric elevation for reporting.

Among 808,024 plausible high-elevation fits with terrain photons, 532,629 survived snow screening and 339,288 survived the scattering check. After photon count and uncertainty validity checks, 336,569 remained. The minimum reported uncertainty was 2.394 m. A 2 m limit thus removes all of them. Limits of 5, 10 and 20 m retain 240, 5,745 and 24,322 respectively before raster matching. See filter_counts.csv. The terrain flag compares against a reference DEM so it is used only in sensitivity analyses. Applying it can select for agreement.

## Spatial comparison

Use five contiguous latitude bands from 27.72 to 29.334 degrees with a 0.015 degree exclusion buffer outside each test band. No parent segment spans train and test. EDSR previously excluded every intersecting pilot tile. Train on the other areas with uncertainty up to 20 m, weighted by 1/(1+(uncertainty/10)^2). Evaluate at common centers with complete raster neighborhoods. The primary 10 m screen has 19,249 observations from 4,290 parent segments. Scores are point-weighted and clustered. The 10 m limit expands coverage at the cost of noisier references.

| Method | MAE m | RMSE m | Bias m | High MAE m |
|---|---:|---:|---:|---:|
| Bicubic |3.103|6.287|2.427|3.178|
| Existing EDSR |3.061|6.250|2.384|3.167|
| Huber residual |2.606|5.605|0.932|3.308|
| Inner-fold selection |3.025|6.119|2.325|3.167|
| Tapered Huber |2.567|5.608|1.038|3.167|

Huber regression learns ATL08 minus EDSR from elevation, gradients, curvature and interactions. The inner comparison tests EDSR, Huber and absolute-loss boosted trees and requires a 3% MAE gain to adjust EDSR. It retained EDSR in all five high-elevation groups. After seeing the initial performance, I tested full Huber correction below 2,250 m decreasing linearly to zero at 3,000 m using predicted elevation. This design is exploratory. A second split into five longitude bands with a 0.02 degree buffer gave 2.549 m MAE and 5.588 m RMSE for the tapered model using the same observations.

Tapered MAE improved in all five latitude bands, but the central band still had 10.64 m MAE across 409 points. At high elevations with terrain_flg=0 the tapered result was 0.976 m versus 0.969 m bicubic. The high terrain advantage is inconclusive. On the original strict 550 points MAE was 1.209 versus 1.311 m. Coordinates are evaluated in double precision here. This accounts for small sampling differences from the earlier report. These are satellite comparisons, with no independent survey or river drop verification.

## Reproduction

Use the project data Python environment. Run extract.py with the downloaded directory as its argument, then fit.py, adaptive.py, taper.py and check.py in that order. Inputs include the existing geoid, basin outline and EDSR and bicubic GeoTIFFs in the parent directory. final_scores.csv uses corrected for untapered Huber and tapered for the recommended experimental variant. final_predictions.parquet contains held-out predictions. experimental.tif and all_data_huber.joblib are a separate refit on all 48,775 matched training candidates. The raster retains EDSR at edges without full neighborhoods. Cross-validation scores apply to held-out predictions, not to this refit. No production files were replaced.
