# Phase 3A experimental benchmark

The four saved models reproduced the held-out predictions on CPU within numeric tolerance. Results describe proxy emulation only. The application checkpoint was preserved.

## Data and method

The proposed split groups all 22,450 reaches by basin and shared level-12 catchment. No directed river edge crosses a partition. Previously explored locations are reused, so this is internal evaluation. There are 13,283 / 4,938 / 2,948 labeled regression rows and 10,690 / 4,355 / 1,815 weak labels in train / validation / test.

The three gauge series stay outside training. Inputs include RiverAtlas monthly flow extrema and annual runoff. Training-only medians and scaling are applied to log-transformed features. Elevation extrema, scores and endpoint slope are excluded. The models learn a correction to three times terrain standard deviation in log1p space to predict DEM elevation range. Theoretical power in kW equals 9.81 times modeled mean flow times predicted range. This is a derived proxy, with no turbine or loss model. Several inputs also drive the original weak screening rule. Strong scores therefore do not establish actual suitability or plant performance.

The new directed GATv2 uses a node encoder, a two-head attention layer and a local skip connection. Smooth L1 and binary cross-entropy losses ignore missing targets. Every five epochs validation loss was checked, with patience 150, minimum improvement 0.00001 and maximum 1,500. Width 32 stopped at 290 and retained epoch 140. Width 64 stopped at 340 and retained 190. Each classifier threshold maximizes validation balanced accuracy on a 0.01 grid.

## Results

| Model | Validation balanced accuracy | Test balanced accuracy | Test F1 | Test head MAE (m) | Test power MAE (kW) |
|---|---:|---:|---:|---:|---:|
| GATv2 32 | 95.43% | 96.80% | 0.981 | 18.81 | 1370 |
| GATv2 64 | 95.33% | 96.24% | 0.979 | 18.46 | 1444 |
| Random Forest | 93.68% | 91.56% | 0.953 | 18.56 | 1316 |
| Histogram gradient boosting | 95.78% | 94.00% | 0.969 | 18.39 | 1293 |

Validation selected boosting for classification and Random Forest for both regression metrics. Keep that selection despite changes in test ordering. The uncorrected terrain dispersion baseline had test head MAE 28.32 m. Comparing directly to the historical model is confounded by changed partitions and features. New engineering and suitability labels are required for independent validation.

## Reproduction

Run python -m model_integration.phase3a to refit and replace the experimental artifacts. Run python -m model_integration.verify_phase3a for replay only. Artifacts are in data/nepal/processed/phase3/phase3a. Preserve the split CSV, graph inputs, preprocessing file, selection JSON and model files together.
