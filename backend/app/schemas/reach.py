from pydantic import BaseModel
class Collection(BaseModel):
    type: str
    features: list[dict]
    truncated: bool=False
class ReachDetail(BaseModel,extra="allow"):
    source_segment_id:int
    tier:str
    data_limitations:list[str]
    is_ml_prediction:bool
