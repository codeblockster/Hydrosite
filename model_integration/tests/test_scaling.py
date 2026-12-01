import numpy as np
from model_integration.train import target_scales

def test_training_unit_round_trip():
    """Test v2 schema target scaling (5 targets)."""
    # v2: [gross_head_m, net_head_m, capacity_kw, power_kw, suitability]
    physical = np.array([
        [120., 115., 100000., 95000., 1],
        [60., 55., 32500., 30000., 0]
    ], dtype="float32")
    
    scales = np.array(target_scales(physical, 'hydrosite-reach-v2'), dtype="float32")
    
    # Verify shape and classification unscaled
    assert scales.shape == (5,)
    assert scales[4] == 1.0  # suitability (classification) stays unscaled
    
    # Verify normalization
    normalized = physical / scales
    assert np.allclose(normalized[:, :4].max(axis=0), [1, 1, 1, 1], atol=.05)
    
    # Verify round-trip
    reconstructed = normalized * scales
    assert np.allclose(reconstructed, physical)

def test_v1_schema_scaling():
    """Test v1 schema target scaling (3 targets)."""
    # v1: [head_m, power_kw, feasibility]
    physical = np.array([[120., 100000., 1], [60., 32500., 0]], dtype="float32")
    
    scales = np.array(target_scales(physical, 'hydrosite-reach-v1'), dtype="float32")
    
    # Verify shape and classification unscaled
    assert scales.shape == (3,)
    assert scales[2] == 1.0  # feasibility (classification) stays unscaled
    
    # Verify round-trip
    np.testing.assert_allclose((physical / scales) * scales, physical, rtol=1e-6)
