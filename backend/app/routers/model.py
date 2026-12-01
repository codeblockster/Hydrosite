from fastapi import APIRouter
from ..schemas.model_status import ModelStatus
from ..services.data_loader import status
router=APIRouter()
router.get("/model/status",response_model=ModelStatus)(status)
