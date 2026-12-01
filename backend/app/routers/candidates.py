import json
from fastapi import APIRouter,Query
from ..config import LIMITATIONS
from ..services.data_loader import predictions,rivers
from ..schemas.candidate import Candidate
router=APIRouter()
@router.get("/candidates",response_model=list[Candidate])
def candidates(basin_id:str|None=None,min_score:float=Query(0,ge=0,le=1),offset:int=Query(0,ge=0),limit:int=Query(100,ge=1,le=500)):
    r=rivers()[["source_segment_id","tier","basin_id","screening_score"]]
    pred=predictions()
    col="screening_score"
    if pred is not None:
        r=r.merge(pred[["source_segment_id","head_m","power_kw","feasibility"]],on="source_segment_id",validate="one_to_one")
        col="feasibility"
    if basin_id:r=r[r.basin_id==basin_id]
    rows=r[r[col]>=min_score].iloc[offset:offset+limit]
    return [dict(**record,data_limitations=LIMITATIONS,is_ml_prediction=pred is not None) for record in json.loads(rows.to_json(orient="records"))]
