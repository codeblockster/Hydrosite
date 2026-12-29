import json, math
from fastapi import APIRouter,HTTPException,Query
from ..schemas.reach import Collection
from ..services.spatial import viewport
from ..services.data_loader import experimental_scores
router=APIRouter()
@router.get("/rivers",response_model=Collection)
def rivers(experimental:bool=False,bbox:str|None=None,basin_id:str|None=None,strahler_min:int=Query(1,ge=1),limit:int=Query(2000,ge=1,le=3000)):
    try:
        west,south,east,north=map(float,(bbox or "").split(","))
        if not (-180<=west<east<=180 and -90<=south<north<=90):raise ValueError
    except ValueError:raise HTTPException(400,"Provide bbox=west,south,east,north")
    part=viewport((west,south,east,north),basin_id,strahler_min)
    features=part.head(limit)[["geometry","basin_id","source_segment_id","ORD_STRA"]]
    if experimental:
        preview=experimental_scores()
        if preview is not None:
            features=features.join(preview.filter(items=["proxy_score","experimental","edsr_score"]),on="source_segment_id")
    result=json.loads(features.to_json(drop_id=True))
    return dict(**result,truncated=len(part)>limit)
