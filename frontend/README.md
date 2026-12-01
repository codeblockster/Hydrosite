# HydroSite river atlas
From the repository root, use the existing Python 3.12 data environment:
```powershell
.\.venv-data\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv-data\Scripts\python.exe -m model_integration.baseline
.\.venv-data\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
In another terminal run `npm.cmd ci --prefix frontend` and `npm.cmd run dev --prefix frontend`. Open http://localhost:3000. The Next.js rewrite proxies /api/v1 to the API. Set HYDROSITE_API_ORIGIN before building for a different host. Basemap tiles require internet access. The river and basin features come from local files. Restart the API after rebuilding data to refresh its spatial indexes.
