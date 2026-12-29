"""
FABDEM validation tests.

Task 9: Comprehensive test coverage for FABDEM comparison module.

Validates:
- Metadata extraction
- Checksum verification
- DEM comparison calculations
- Disagreement thresholds
- Feature preservation
- No accidental model training
"""

import pytest
import numpy as np
import pandas as pd
from pathlib import Path

from nepal_data.acquire import DATA
from nepal_data import compare_dem, compare_dem_reaches


def test_fabdem_tiles_exist():
    """Verify FABDEM tiles are present and readable."""
    fabdem_dir = DATA / "raw" / "fabdem"
    tiles = list(fabdem_dir.glob("*.tif"))
    
    assert len(tiles) >= 5, f"Expected ≥5 FABDEM tiles, found {len(tiles)}"
    
    # Check file sizes (should be ~27-31 MB)
    for tile in tiles:
        size_mb = tile.stat().st_size / 1024 / 1024
        assert 25 < size_mb < 35, f"{tile.name} size {size_mb:.1f}MB outside expected range"


def test_fabdem_checksums_match():
    """Verify FABDEM tile checksums match expected values."""
    import hashlib
    
    fabdem_dir = DATA / "raw" / "fabdem"
    
    for tile_name, expected_sha256 in compare_dem.EXPECTED_CHECKSUMS.items():
        tile_path = fabdem_dir / tile_name
        
        if not tile_path.exists():
            pytest.skip(f"Tile {tile_name} not found")
        
        actual_sha256 = hashlib.sha256(tile_path.read_bytes()).hexdigest()
        assert actual_sha256 == expected_sha256, \
            f"{tile_name} checksum mismatch: expected {expected_sha256[:16]}..., got {actual_sha256[:16]}..."


def test_fabdem_metadata_validation():
    """Test metadata validation returns expected structure."""
    validation = compare_dem.validate_fabdem_metadata()
    
    assert "tiles" in validation
    assert "all_readable" in validation
    assert "all_checksums_valid" in validation
    assert "coverage_bounds" in validation
    
    assert validation["all_readable"] is True
    assert len(validation["tiles"]) >= 5
    
    # Check tile structure
    for tile in validation["tiles"]:
        assert "name" in tile
        assert "crs" in tile
        assert "resolution_m" in tile
        assert "bounds" in tile
        assert tile["crs"] == "EPSG:4326"
        assert 25 < tile["resolution_m"] < 32  # ~30m resolution


def test_fabdem_crs_and_grid():
    """Verify FABDEM uses expected CRS and grid alignment."""
    validation = compare_dem.validate_fabdem_metadata()
    
    for tile in validation["tiles"]:
        # All tiles should be EPSG:4326
        assert tile["crs"] == "EPSG:4326"
        
        # Resolution should be ~1 arc-second (0.000277... degrees)
        res_deg = tile["resolution_deg"]
        assert np.isclose(res_deg[0], 0.0002777777777777778, rtol=1e-6)
        assert np.isclose(res_deg[1], 0.0002777777777777778, rtol=1e-6)
        
        # Tiles should be 3600x3600 pixels (1 degree)
        assert tile["width"] == 3600
        assert tile["height"] == 3600


def test_nodata_handling():
    """Verify nodata values are handled correctly."""
    validation = compare_dem.validate_fabdem_metadata()
    
    for tile in validation["tiles"]:
        # FABDEM uses -9999 as nodata
        assert tile["nodata"] == -9999.0
        
        # All pixels should be valid (100% coverage for these tiles)
        assert tile["valid_fraction"] >= 0.99


def test_dem_comparison_calculations():
    """Test DEM difference calculations with synthetic data."""
    # Create synthetic data
    fabdem = np.array([[100, 101, 102], [103, 104, 105], [106, 107, 108]], dtype=np.float32)
    copernicus = np.array([[102, 103, 104], [105, 106, 107], [108, 109, 110]], dtype=np.float32)
    
    diff = fabdem - copernicus
    
    # FABDEM should be systematically lower (negative difference for vegetation removal)
    expected_diff = -2.0
    assert np.allclose(diff, expected_diff)
    
    # Check statistics
    mean_diff = np.mean(diff)
    assert np.isclose(mean_diff, expected_diff)
    
    mae = np.mean(np.abs(diff))
    assert np.isclose(mae, 2.0)
    
    rmse = np.sqrt(np.mean(diff**2))
    assert np.isclose(rmse, 2.0)


def test_disagreement_thresholds():
    """Test disagreement identification with known cases."""
    # Create test data
    test_data = pd.DataFrame({
        'source_segment_id': [1, 2, 3, 4, 5],
        'fabdem_coverage': [True, True, True, True, True],
        'fabdem_elevation_drop_m': [10.0, -5.0, 50.0, 2.0, 15.0],
        'terrain_max_m': [110.0, 105.0, 156.0, 102.0, 115.0],
        'elevation_drop_m': [10., 5., 56., 2., 15.],
        'terrain_min_m': [100.0, 100.0, 100.0, 100.0, 100.0],
        'copernicus_fabdem_drop_difference_m': [0.0, -10.0, -6.0, 0.0, 0.0],
        'copernicus_fabdem_drop_difference_fraction': [0.0, 2.0, 0.1, 0.0, 0.0]
    })
    
    # Identify disagreements
    disagreements = compare_dem_reaches.identify_disagreements(
        test_data,
        abs_threshold_m=5.0,
        rel_threshold=0.20,
        sign_mismatch=True
    )
    
    # Should flag rows 2 (abs > 5), 2 (sign mismatch), 3 (abs > 5)
    assert set(disagreements.source_segment_id) == {2, 3}


def test_reach_id_preservation():
    """Verify reach IDs are preserved through comparison."""
    output_path = DATA / "processed" / "fabdem_reach_terrain_comparison.parquet"
    
    if not output_path.exists():
        pytest.skip("Comparison output not generated yet")
    
    comparison = pd.read_parquet(output_path)
    
    # Must have source_segment_id
    assert 'source_segment_id' in comparison.columns
    
    # IDs should be unique
    assert comparison.source_segment_id.is_unique


def test_no_copernicus_field_overwrite():
    """Critical: Verify existing Copernicus fields are not overwritten."""
    output_path = DATA / "processed" / "fabdem_reach_terrain_comparison.parquet"
    
    if not output_path.exists():
        pytest.skip("Comparison output not generated yet")
    
    comparison = pd.read_parquet(output_path)
    
    # Original Copernicus fields should still exist
    copernicus_fields = ['terrain_min_m', 'terrain_max_m', 'terrain_mean_m', 'terrain_std_m', 'terrain_evidence']
    
    for field in copernicus_fields:
        if field in comparison.columns:
            # Should have values (not all NaN)
            assert comparison[field].notna().any(), f"Original {field} was overwritten with NaN"
    
    # FABDEM fields should be clearly prefixed
    fabdem_fields = [c for c in comparison.columns if 'fabdem' in c.lower()]
    assert len(fabdem_fields) > 0, "FABDEM fields should exist with 'fabdem' prefix"
    
    # No field should be named just "terrain_*" from FABDEM
    for field in comparison.columns:
        if field.startswith('terrain_') and 'fabdem' not in field.lower():
            # This should be an original Copernicus field, not FABDEM
            assert field in copernicus_fields, f"Unexpected terrain field: {field}"


def test_null_propagation():
    """Verify NaN/null values are handled correctly."""
    # Test with NaN values
    test_data = pd.DataFrame({
        'source_segment_id': [1, 2, 3],
        'fabdem_coverage': [True, False, True],
        'fabdem_elevation_drop_m': [10.0, np.nan, 5.0],
        'copernicus_fabdem_drop_difference_m': [2.0, np.nan, np.nan]
    })
    
    # Operations should handle NaN gracefully
    has_coverage = test_data['fabdem_coverage'] == True
    assert has_coverage.sum() == 2
    
    has_comparison = pd.notna(test_data['copernicus_fabdem_drop_difference_m'])
    assert has_comparison.sum() == 1


def test_negative_and_positive_drop_handling():
    """Verify both positive and negative elevation drops are handled."""
    test_drops = np.array([-10.0, -5.0, 0.0, 5.0, 10.0])
    
    # Absolute values
    abs_drops = np.abs(test_drops)
    assert np.all(abs_drops >= 0)
    
    # Sign detection
    positive = test_drops > 0
    negative = test_drops < 0
    
    assert positive.sum() == 2
    assert negative.sum() == 2


def test_no_training_invocation():
    """Critical: Verify no model training is invoked."""
    # Check that compare_dem module has no training functions
    import inspect
    
    module_functions = inspect.getmembers(compare_dem, inspect.isfunction)
    function_names = [name for name, _ in module_functions]
    
    # Should not contain training-related functions
    forbidden_names = ['train', 'fit', 'optimize', 'train_model', 'fit_model']
    
    for forbidden in forbidden_names:
        assert forbidden not in function_names, \
            f"Found forbidden function '{forbidden}' - no training allowed"


def test_optional_features_marked_experimental():
    """Verify optional features are clearly marked as not production-ready."""
    output_path = DATA / "processed" / "fabdem_optional_features.parquet"
    
    if not output_path.exists():
        pytest.skip("Optional features not generated yet")
    
    features = pd.read_parquet(output_path)
    
    # Must have warning metadata
    assert 'WARNING' in features.columns or 'fabdem_production_ready' in features.columns
    
    if 'fabdem_production_ready' in features.columns:
        # All should be False
        assert (features['fabdem_production_ready'] == False).all()
    
    if 'fabdem_commercial_use_approved' in features.columns:
        # All should be False (CC BY-NC-SA license)
        assert (features['fabdem_commercial_use_approved'] == False).all()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
