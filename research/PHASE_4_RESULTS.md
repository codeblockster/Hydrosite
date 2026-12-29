# Phase 4 | EDSR terrain sensitivity

## What improved

On four geographically reserved eastern tiles, the compact EDSR model reduced synthetic elevation RMSE by 21.1% relative to bicubic interpolation. Training used 21 tiles west of 86° E, validation used three tiles from 86° E and testing used four tiles from 87° E onward. Each tile supplied 160 randomly selected nonoverlapping 64 × 64 Copernicus windows. The input was a 2 × 2 block average. We scored central 24 × 24 interiors to exclude padding effects. Seed 42, Adam optimizer, initial learning rate 0.001, batch 64, three residual blocks, 16 channels, bicubic skip and pixel shuffle. Validation MAE selected epoch 75 of 80. This is a new compact implementation.

| Held-out reconstruction | MAE m | RMSE m | PSNR dB | SSIM |
|---|---:|---:|---:|---:|
| Nearest | 4.558 | 7.242 | 61.89 | 0.999334 |
| Bicubic | 1.474 | 2.263 | 71.99 | 0.999933 |
| EDSR | 1.184 | 1.787 | 74.04 | 0.999958 |

PSNR and 7 × 7 SSIM use a fixed 9,000 m elevation range. This broad range makes SSIM close to one. Prefer metre errors for interpretation.

For 2,103 complete eastern reaches with all 21 samples inside held-out tile interiors, the reference is the prediction from the original 30 m terrain. Recovering that prediction after artificial coarsening gives the following mean absolute discrepancies.

| Reconstruction | Endpoint drop m | Predicted head m | Theoretical power kW |
|---|---:|---:|---:|
| Bicubic | 2.69 | 1.69 | 646.52 |
| EDSR | 2.04 | 1.16 | 420.83 |

Only 189 of these reaches are also in the hydropower model test split. This is a terrain reconstruction check. It cannot establish real generation accuracy.

## Nationwide sensitivity

For each of the 18,315 reaches intersecting Nepal we recomputed elevation mean and standard deviation at the same 21 positions. We held the fitted Random Forest, gradient boosting classifier, modeled discharge and other attributes fixed. Replaying the original features reproduced the Phase 3A predictions. The enhanced run samples the relevant subpixel of a nominal 15 m grid estimated from 30 m inputs. It uses reflected padding near tile boundaries, flagged for 830 reaches. One illustrative GeoTIFF window is supplied. The full national comparison uses on-demand subpixel inference.

| Absolute change from original | Median head m | Median power kW | Mean power kW | Entered / exited positive class |
|---|---:|---:|---:|---:|
| Bicubic | 2.03 | 13.10 | 695.06 | 10 / 3 |
| EDSR | 1.84 | 12.01 | 635.54 | 8 / 3 |

The top 1% by absolute power change contributes 49% of the total absolute change. Reach 40821073 changes from 30.73 to 45.27 m of estimated terrain range at 1,800.754 m³/s, producing a 256.9 MW theoretical shift. Check this site before interpretation. The power equation uses 9.81 times mean flow times predicted range, with no hydraulic losses. The proxy threshold is 0.20. Rankings retain 98 of the original top 100. The review file includes the largest 1%, class changes and top-100 membership changes.

Independent higher-resolution elevation measurements and surveyed hydraulic head are unavailable. Preserve the original dashboard estimates pending verification. Neither surface elevation range nor a finer grid proves usable hydraulic head.

## Reproduction

Run these modules in order from the project root. The first command retrains and replaces the experimental checkpoint. Outputs are under data/nepal/processed/phase4.

1. python -m model_integration.edsr
2. python -m model_integration.terrain_comparison
3. python -m model_integration.terrain_report
