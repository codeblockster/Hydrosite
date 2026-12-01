import pandas as pd
from model_integration.common import OUT
from model_integration.label_pipeline import VerifiedPlant


def test_references_are_not_training_labels():
    data=pd.read_parquet(OUT/'plant_reference_candidates.parquet').astype(object)
    for row in data.where(data.notna(),None).to_dict('records'):
        record=VerifiedPlant.model_validate(row)
        assert record.label_role=='reference'
        assert record.review_status=='preliminary'
        assert record.snap_reach_id is None


def test_spatial_features_preserve_missing_coverage():
    data=pd.read_parquet(OUT/'reach_spatial_features.parquet')
    assert data.source_segment_id.is_unique
    assert data.loc[~data.worldcover_covered,'worldcover_2021_midpoint_class'].isna().all()
    assert not data.loc[data.sentinel_pilot_midpoint_scl.isna(),'sentinel_pilot_clear_midpoint'].any()
    for field in data.filter(like='_distance_m'):
        assert data[field].ge(0).all()
