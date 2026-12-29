# HydroSite river atlas
The dashboard uses the existing FastAPI data and model artifacts. The reference UI comes from Hydrosite (see Hydrosite-LICENSE.txt). Starting the app requires no training or regeneration. If another app uses port 3000, run `npm.cmd run dev --prefix frontend -- --port 3002` and open http://localhost:3002.

On Windows, run `.\start-api.cmd` from the `backend` directory or `.\backend\start-api.cmd` from the repository root. The launcher uses the project environment and reloads the API on code changes. It reads the port from `HYDROSITE_API_ORIGIN` in the shell or `frontend/.env.development.local`, defaulting to 8000. To specify a port directly, run `.\start-api.cmd 8001` from `backend`.

For manual setup from the repository root, use the existing Python 3.12 data environment:
```powershell
.\.venv-data\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv-data\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
In another terminal run `npm.cmd ci --prefix frontend` and `npm.cmd run dev --prefix frontend`. Open http://localhost:3000. The Next.js rewrite proxies /api/v1 to the API. Set HYDROSITE_API_ORIGIN before building for a different host. The atlas draws river and basin features from local files over CARTO Dark Matter or Positron tiles rendered with MapLibre GL JS. The basemap requires internet access and WebGL 2. Set NEXT_PUBLIC_MAP_API_KEY in frontend/.env.local to a browser-safe CARTO basemap key before starting or building the frontend. Without a key, MapLibre renders the local basin and river layers alone. Restart the API after rebuilding data to refresh its spatial indexes.

## If the inventory and model status fail

Check http://localhost:3000/api/v1/health. It should return `{"status":"ok"}`. Launch Uvicorn from the repository root so Python can import `model_integration`. Use the project's Python executable to load the installed API dependencies.

If port 8000 is occupied, set `HYDROSITE_API_ORIGIN=http://127.0.0.1:8001` in `frontend/.env.development.local` and restart Next.js to reload the rewrite. While this override is present, start the API on the matching port each time:

```powershell
.\.venv-data\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001
```
