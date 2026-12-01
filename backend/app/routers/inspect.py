import json
import pandas as pd
from fastapi import APIRouter,Query
from ..config import LIMITATIONS,OUT
from ..schemas.reach import ReachDetail
from ..services.spatial import nearest
from ..services.data_loader import predictions
router=APIRouter()
@router.get("/inspect",response_model=ReachDetail)
def inspect(lat:float=Query(ge=-90,le=90),lon:float=Query(ge=-180,le=180)):
    row,distance=nearest(lat,lon)
    values=json.loads(row.drop("geometry").to_json())
    flags=None
    if (OUT/"constraint_flags.parquet").exists():
        table=pd.read_parquet(OUT/"constraint_flags.parquet").set_index("source_segment_id")
        flags=json.loads(table.loc[row.source_segment_id].drop("basin_id").to_json())
    pred=predictions()
    if pred is not None:
        values.update(json.loads(pred.set_index("source_segment_id").loc[row.source_segment_id,["head_m","power_kw","feasibility"]].to_json()))
    return dict(**values,distance_m=distance,constraint_flags=flags,is_ml_prediction=pred is not None,data_limitations=LIMITATIONS)
