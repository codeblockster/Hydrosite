# Phase 3 screening and validation

Run modules from the project root with the Python 3.12 data environment. Install `model_integration/requirements.txt` for the model and diagnostics. The [web application instructions](../frontend/README.md) cover the API and map.

```powershell
.\.venv-data\Scripts\python.exe -m nepal_data.glofas_static
.\.venv-data\Scripts\python.exe -m nepal_data.glofas_match
.\.venv-data\Scripts\python.exe -m model_integration.baseline
.\.venv-data\Scripts\python.exe -m model_integration.splits
.\.venv-data\Scripts\python.exe -m model_integration.train --dry-run
.\.venv-data\Scripts\python.exe -m model_integration.evaluate
.\.venv-data\Scripts\python.exe -m model_integration.infer --format parquet
```

The grid diagnostic reads the returned model-cell coordinates, follows the native drainage directions, compares the cell's upstream area with the gauge catchment, and records both native and HydroRIVERS evidence. Its confidence applies to matching only. The original Phase 2 mean-flow flags remain available for comparison. The static input releases and their checksums are in the acquisition manifest. [GloFAS auxiliary data](https://confluence.ecmwf.int/display/CEMS/Auxiliary+Data)

Use `python -m nepal_data.discharge PATH` for authorized daily measured data and `python -m model_integration.label_pipeline PATH --labels` for reviewed plant records. Each module documents its required fields. Label generation requires distinct reaches with at least 20 positives and 10 negatives or references. References can supply documented engineering quantities while their suitability targets remain missing. Labeled and split graphs are written under `data/nepal/processed/phase3`.

The baseline uses equal weights for technical, environmental, and access subscores. Population density is an indirect settlement-access proxy. The API exposes the physical screening result until an independently validated checkpoint and matching prediction export exist. Genuine held-out evaluation requires reviewed examples distributed across independent basin groups.
