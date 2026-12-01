from fastapi import APIRouter
from ..schemas.basin import BasinCollection
from ..services.data_loader import basins
router=APIRouter()
router.get("/basins",response_model=BasinCollection)(basins)
