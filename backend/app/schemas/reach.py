from pydantic import BaseModel


class Collection(BaseModel):
    type: str
    features: list[dict]
    truncated: bool = False


class ReachDetail(BaseModel, extra="allow"):
    source_segment_id: int
    tier: str
    data_limitations: list[str]
    is_ml_prediction: bool
    basin_id: str | None = None
    screening_score: float | None = None
    ORD_STRA: int | None = None
    terrain_min_m: float | None = None
    terrain_max_m: float | None = None
    drainage_area_km2: float | None = None
    distance_m: float | None = None
    constraint_flags: dict | None = None

    # Keep distinct physical quantities under their exported names.
    head_m: float | None = None
    power_kw: float | None = None
    feasibility: float | None = None
    gross_head_m: float | None = None
    net_head_m: float | None = None
    installed_capacity_kw: float | None = None
    theoretical_power_kw: float | None = None
    suitability: float | None = None
