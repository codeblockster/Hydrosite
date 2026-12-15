from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import ORIGINS
from .routers import basins, candidates, health, inspect, model, rivers
from .services import data_loader, spatial


@asynccontextmanager
async def lifespan(app):
    try:
        yield
    finally:
        for load in (data_loader.basins, data_loader.rivers, spatial.projected):
            load.cache_clear()
        data_loader.artifact_cache.clear()


app = FastAPI(title="HydroSite AI", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=ORIGINS, allow_methods=["GET"], allow_headers=["*"]
)
for module in (basins, rivers, inspect, model, candidates, health):
    app.include_router(module.router, prefix="/api/v1")

# TODO: Phase 4 - JWT/RBAC requires deployment identity policy.
# TODO: Phase 4 - raster tiles require a reviewed raster delivery plan.
# TODO: Phase 4 - engineering PDF/CSV exports require validated outputs.
# TODO: Phase 4 - automated agency contact requires explicit authorization.
