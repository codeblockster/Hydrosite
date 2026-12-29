import json

from fastapi import APIRouter, Query, HTTPException, Response

from ..config import LIMITATIONS
from ..schemas.candidate import Candidate
from ..services.data_loader import experimental_scores, EXPERIMENT_NOTE, predictions, rivers

router = APIRouter()


@router.get("/candidates", response_model=list[Candidate], response_model_exclude_unset=True)
def candidates(
    experimental: bool = False,
    edsr: bool = False,
    exclude_train: bool = False,
    basin_id: str | None = None,
    min_score: float = Query(0, ge=0, le=1),
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
):
    reaches = rivers()[["source_segment_id", "tier", "basin_id", "screening_score"]]
    if basin_id:
        reaches = reaches[reaches.basin_id == basin_id]

    if experimental:
        preview = experimental_scores()
        if preview is not None:
            rows = reaches.join(preview, on="source_segment_id", how="inner")
            if exclude_train:
                rows = rows[rows.split != "train"]
            use_edsr = edsr and "edsr_score" in preview
            rows = rows[rows["edsr_score" if use_edsr else "proxy_score"] >= min_score].sort_values("edsr_rank" if use_edsr else "nepal_rank").iloc[offset:offset+limit]
            return [dict(**record, data_limitations=[*LIMITATIONS, EXPERIMENT_NOTE], is_ml_prediction=False)
                    for record in rows.to_dict("records")]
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


@router.get("/candidates/experimental.csv")
def download(edsr: bool = False, exclude_train: bool = False, basin_id: str | None = None):
    scores = experimental_scores()
    if scores is None:
        raise HTTPException(404, "Experimental scores unavailable")
    rows = rivers()[["source_segment_id", "basin_id"]].join(scores,on="source_segment_id",how="inner")
    if basin_id:
        rows = rows[rows.basin_id == basin_id]
    if exclude_train:
        rows = rows[rows.split != "train"]
    return Response(rows.sort_values("edsr_rank" if edsr and "edsr_rank" in rows else "nepal_rank").to_csv(index=False),media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=hydrosite-experimental.csv"})
