import pytest
import numpy as np
import pandas as pd
from nepal_data.model_adapter import SCHEMA, SCHEMA_V1, NUM_TARGETS, export_physical_predictions

def test_validation_and_id_order():
    """Test v2 schema export with 5 targets."""
    ids = pd.DataFrame({"source_segment_id": [23, 11]})
    # v2 schema: 5 targets [gross_head_m, net_head_m, capacity_kw, power_kw, suitability]
    meta = dict(
        schema=SCHEMA,
        target_scales=[10, 100, 1000, 10000, 1],
        independently_validated=False
    )
    p = np.array([[1., 2., 3., 4., .7], [3., 4., 5., 6., .3]])
    
    # Should fail without validation flag
    with pytest.raises(ValueError):
        export_physical_predictions(ids, p, meta)
    
    # Should pass with validation flag
    meta["independently_validated"] = True
    result = ids.sort_values("source_segment_id").merge(
        export_physical_predictions(ids, p, meta),
        on="source_segment_id"
    )
    
    # Verify v2 columns exist
    assert "gross_head_m" in result.columns
    assert "net_head_m" in result.columns
    assert "installed_capacity_kw" in result.columns
    assert "theoretical_power_kw" in result.columns
    assert "suitability" in result.columns
    
    # Verify scaling applied correctly (sorted by segment ID)
    assert result.iloc[0].gross_head_m == 30  # 3 * 10
    assert result.iloc[0].net_head_m == 400   # 4 * 100
    assert result.iloc[1].gross_head_m == 10  # 1 * 10

def test_v1_schema_backward_compatibility():
    """Test v1 schema still works (3 targets)."""
    ids = pd.DataFrame({"source_segment_id": [23, 11]})
    meta = dict(
        schema=SCHEMA_V1,
        target_scales=[10, 100, 1],
        independently_validated=True
    )
    p = np.array([[1., 2., .7], [3., 4., .3]])
    
    result = ids.sort_values("source_segment_id").merge(
        export_physical_predictions(ids, p, meta),
        on="source_segment_id"
    )
    
    # Verify v1 columns
    assert "head_m" in result.columns
    assert "power_kw" in result.columns
    assert "feasibility" in result.columns
    assert result.iloc[0].head_m == 30  # 3 * 10
