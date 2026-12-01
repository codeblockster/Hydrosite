from pydantic import BaseModel, Field
class ModelStatus(BaseModel):
    trained:bool
    independently_validated:bool
    labels:int
    supervised_targets:int
    observed_discharge_records:int
    tier_counts:dict[str,int]
    graph_schema:dict=Field(alias="schema")
