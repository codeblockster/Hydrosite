import json

from fastapi import APIRouter, Query

from ..config import LIMITATIONS
from ..schemas.candidate import Candidate
from ..services.data_loader import predictions, rivers

router = APIRouter()


@router.get("/candidates", response_model=list[Candidate], response_model_exclude_unset=True)
def candidates(
    basin_id: str | None = None,
    min_score: float = Query(0, ge=0, le=1),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
):
    reaches = rivers()[["source_segment_id", "tier", "basin_id", "screening_score"]]
    if basin_id:
        reaches = reaches[reaches.basin_id == basin_id]

    scores = predictions()
    score_column = "screening_score"
    if scores is not None:
        reaches = reaches.merge(scores, on="source_segment_id", validate="one_to_one")
        score_column = "suitability" if "suitability" in scores else "feasibility"

    rows = reaches[reaches[score_column] >= min_score].iloc[offset : offset + limit]
    return [
        dict(**record, data_limitations=LIMITATIONS, is_ml_prediction=scores is not None)
        for record in json.loads(rows.to_json(orient="records"))
    ]
