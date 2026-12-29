from pydantic import BaseModel, Field

class FlowComparison(BaseModel):
    nse: float
    bias_pct: float
    modeled_q40: float
    modeled_q95: float

class GaugeSummary(BaseModel):
    station_id: float
    name: str
    reach_id: int
    days: int
    missing_days: int
    q40_m3s: float
    q95_m3s: float
    glofas: FlowComparison | None = None

class ModelStatus(BaseModel):
    trained:bool
    independently_validated:bool
    labels:int
    supervised_targets:int
    observed_discharge_records:int
    gauge_audit:list[GaugeSummary] = Field(default_factory=list)
    tier_counts:dict[str,int]
    graph_schema:dict=Field(alias="schema")
