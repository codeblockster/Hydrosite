@echo off
setlocal
pushd "%~dp0.." || exit /b 1
set "port=8000"
if exist "frontend\.env.development.local" (
    for /f "tokens=1,2 delims==" %%A in (frontend\.env.development.local) do (
        if "%%A"=="HYDROSITE_API_ORIGIN" if not defined HYDROSITE_API_ORIGIN set "HYDROSITE_API_ORIGIN=%%B"
    )
)
if defined HYDROSITE_API_ORIGIN for /f "tokens=3 delims=:/" %%P in ("%HYDROSITE_API_ORIGIN%") do set "port=%%P"
if not "%~1"=="" set "port=%~1"
".venv-data\Scripts\python.exe" -m uvicorn backend.app.main:app --host 127.0.0.1 --port "%port%" --reload --reload-dir backend\app --reload-dir model_integration
set "result=%errorlevel%"
popd
exit /b %result%
