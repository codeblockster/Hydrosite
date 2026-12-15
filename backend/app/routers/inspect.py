import json

from fastapi import APIRouter, Query

from ..config import LIMITATIONS
from ..schemas.reach import ReachDetail
from ..services.data_loader import predictions
from ..services.spatial import nearest

router = APIRouter()


@router.get("/inspect", response_model=ReachDetail, response_model_exclude_unset=True)
def inspect(lat: float = Query(ge=-90, le=90), lon: float = Query(ge=-180, le=180)):
    row, distance, flags = nearest(lat, lon)
    values = json.loads(row.drop("geometry").to_json())
    scores = predictions()
    has_prediction = scores is not None and row.source_segment_id in scores.index
    if has_prediction:
        values.update(json.loads(scores.loc[row.source_segment_id].to_json()))

    return dict(
        **values,
        distance_m=distance,
        constraint_flags=flags,
        is_ml_prediction=has_prediction,
        data_limitations=LIMITATIONS,
    )
