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

Use `python -m nepal_data.gauge_audit Bishal` for the supplied 2016–2019 station bundle. The audit stays separate from training. Use `python -m nepal_data.discharge PATH` for authorized daily measured data in the standard table format.

Run `python -m model_integration.label_pipeline PATH --labels` for reviewed plants, followed by `python -m model_integration.splits`, `python -m model_integration.train --reviewed --dry-run` and, after fitting a reviewed model, `python -m model_integration.evaluate --reviewed`. Label generation requires distinct reaches with at least 20 reviewed positives and 10 reviewed negatives. Reviewed references can supply engineering quantities while their suitability targets remain missing. The reviewed manifest, split graphs and reviewed.pt checkpoint are isolated under `data/nepal/processed/phase3`.

The archived proxy partition shares 38 level-12 catchments across groups. Strict evaluation stops on that overlap. Use `python -m model_integration.splits --plan-proxy` to generate a separate proposed assignment for a fresh experiment. It does not change the archived graphs or refit any model.

The baseline uses equal weights for technical, environmental, and access subscores. Population density is an indirect settlement-access proxy. The API exposes the physical screening result until an independently validated checkpoint and matching prediction export exist. Genuine held-out evaluation requires reviewed examples distributed across independent basin groups.
