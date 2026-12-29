import json

from fastapi import APIRouter, Query

from ..config import LIMITATIONS
from ..schemas.reach import ReachDetail
from ..services.data_loader import experimental_scores, EXPERIMENT_NOTE, predictions
from ..services.spatial import nearest

router = APIRouter()


@router.get("/inspect", response_model=ReachDetail, response_model_exclude_unset=True)
def inspect(lat: float = Query(ge=-90, le=90), lon: float = Query(ge=-180, le=180), experimental: bool = False):
    row, distance, flags = nearest(lat, lon)
    values = json.loads(row.drop("geometry").to_json())
    scores = predictions()
    has_prediction = scores is not None and row.source_segment_id in scores.index
    if has_prediction:
        values.update(json.loads(scores.loc[row.source_segment_id].to_json()))

    limitations = LIMITATIONS
    if experimental:
        preview = experimental_scores()
        if preview is not None and row.source_segment_id in preview.index:
            values.update(preview.loc[row.source_segment_id].to_dict())
            limitations = [*LIMITATIONS, EXPERIMENT_NOTE]
    return dict(
        **values,
        distance_m=distance,
        constraint_flags=flags,
        is_ml_prediction=has_prediction,
        data_limitations=limitations,
    )


@router.get("/sites/{reach_id}/profile")
def profile(reach_id: int):
    from fastapi import HTTPException
    from ..services.data_loader import artifact_cache
    scores = experimental_scores()
    _, current, profiles = artifact_cache.get("experimental", (None,None,None))
    if scores is None or current is not scores or profiles is None or reach_id not in scores.index:
        raise HTTPException(404, "No paired terrain samples for this reach")
    samples = profiles[scores.index.get_loc(reach_id)]
    return {"original": samples[:,0].tolist(), "edsr": samples[:,1].tolist()}


@router.get("/sites/{reach_id}/assessment.pdf")
def assessment(reach_id: int):
    from fastapi import Response
    from ..services.data_loader import rivers
    from ..services.site_pdf import render
    samples = profile(reach_id)
    row = experimental_scores().loc[reach_id]
    network = rivers()
    basin = network.loc[network.source_segment_id==reach_id,"basin_id"].iloc[0]
    return Response(render(reach_id,basin,row,samples),media_type="application/pdf",
                    headers={"Content-Disposition":f"attachment; filename=HydroSite-{reach_id}.pdf"})
