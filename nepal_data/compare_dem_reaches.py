"""
FABDEM reach-level terrain comparison and feature integration.

Tasks 4-6: Terrain derivative comparison, disagreement identification, and optional feature integration.

Strict rules enforced:
- No model training
- No supervised label generation
- No replacement of existing Copernicus features
- Preserve all existing terrain fields
- Add clearly prefixed FABDEM columns
- Keep comparison results separate
"""

import json
import warnings
from pathlib import Path
from typing import Dict, List, Tuple, Optional

import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.features import geometry_mask
from shapely.geometry import Point, LineString, mapping

from nepal_data.acquire import DATA

FABDEM_DIR = DATA / "raw" / "fabdem"
COPERNICUS_DIR = DATA / "raw" / "dem"
OUTPUT_DIR = DATA / "processed"
REPORT_DIR = Path("research/training_handoff")


def sample_dem_along_reach(reach_geom: LineString, dem_path: Path, 
                           num_samples: int = 20) -> Optional[np.ndarray]:
    """
    Sample DEM elevations along a reach LineString.
    
    Args:
        reach_geom: Shapely LineString geometry
        dem_path: Path to DEM raster
        num_samples: Number of points to sample along reach
    
    Returns:
        Array of elevation samples or None if outside coverage
    """
    try:
        with rasterio.open(dem_path) as src:
            # Check if reach intersects raster bounds
            reach_bounds = reach_geom.bounds
            if not (reach_bounds[0] < src.bounds.right and
                    reach_bounds[2] > src.bounds.left and
                    reach_bounds[1] < src.bounds.top and
                    reach_bounds[3] > src.bounds.bottom):
                return None
            
            # Sample points along reach
            distances = np.linspace(0, reach_geom.length, num_samples)
            points = [reach_geom.interpolate(d) for d in distances]
            
            # Sample elevations
            elevations = []
            for point in points:
                row, col = src.index(point.x, point.y)
                if 0 <= row < src.height and 0 <= col < src.width:
                    value = src.read(1, window=((row, row+1), (col, col+1)))[0, 0]
                    if src.nodata is None or value != src.nodata:
                        elevations.append(value)
                    else:
                        elevations.append(np.nan)
                else:
                    elevations.append(np.nan)
            
            return np.array(elevations)
    
    except Exception as e:
        warnings.warn(f"Error sampling DEM: {str(e)}")
        return None


def find_dem_tile_for_reach(reach_bounds: Tuple, dem_dir: Path, prefix: str = "Copernicus") -> Optional[Path]:
    """
    Find the DEM tile that contains a reach based on its bounds.
    
    Args:
        reach_bounds: (minx, miny, maxx, maxy) in EPSG:4326
        dem_dir: Directory containing DEM tiles
        prefix: Filename prefix to search for
    
    Returns:
        Path to matching DEM tile or None
    """
    minx, miny, maxx, maxy = reach_bounds
    
    # Calculate tile IDs (1-degree tiles)
    lat = int(np.floor(miny))
    lon = int(np.floor(minx))
    
    # Try different naming patterns
    patterns = [
        f"{prefix}*N{lat:02d}*E{lon:03d}*.tif",
        f"N{lat:02d}E{lon:03d}*.tif"
    ]
    
    for pattern in patterns:
        tiles = list(dem_dir.glob(pattern))
        if tiles:
            return tiles[0]
    
    return None


def compare_reach_terrain(reaches_path: Path = OUTPUT_DIR / "reaches.parquet") -> pd.DataFrame:
    """
    Task 4: Terrain derivative comparison at reach level.
    
    For each reach in FABDEM coverage:
    - Sample elevations from both DEMs
    - Calculate terrain statistics
    - Compare elevation drops
    - Identify disagreements
    
    Returns DataFrame with comparison results.
    """
    print("Loading reach network...")
    reaches = gpd.read_parquet(reaches_path)
    
    # Filter to reaches in FABDEM coverage area
    fabdem_bounds = (85.0, 27.0, 88.0, 29.0)  # Approximate
    reaches_in_coverage = reaches.cx[fabdem_bounds[0]:fabdem_bounds[2], 
                                     fabdem_bounds[1]:fabdem_bounds[3]].copy()
    
    print(f"Processing {len(reaches_in_coverage)} reaches in FABDEM coverage...")
    
    # Initialize result columns
    fabdem_columns = [
        'fabdem_coverage', 'fabdem_terrain_min_m', 'fabdem_terrain_max_m',
        'fabdem_terrain_mean_m', 'fabdem_terrain_std_m', 'fabdem_elevation_drop_m',
        'fabdem_head_valid', 'copernicus_fabdem_drop_difference_m',
        'copernicus_fabdem_drop_difference_fraction', 'fabdem_sample_count'
    ]
    
    for col in fabdem_columns:
        reaches_in_coverage[col] = np.nan if 'difference' in col or 'drop' in col else None
    
    reaches_in_coverage['fabdem_coverage'] = False
    reaches_in_coverage['fabdem_head_valid'] = False
    
    # Process each reach
    for idx, reach in reaches_in_coverage.iterrows():
        geom = reach.geometry
        
        if not isinstance(geom, LineString) or geom.is_empty:
            continue
        
        # Find DEM tiles
        reach_bounds = geom.bounds
        fabdem_tile = find_dem_tile_for_reach(reach_bounds, FABDEM_DIR, prefix="N")

        
        if fabdem_tile is None:
            continue
        
        # Sample FABDEM
        fabdem_elevs = sample_dem_along_reach(geom, fabdem_tile)
        
        if fabdem_elevs is None or len(fabdem_elevs) == 0:
            continue
        
        valid_fabdem = fabdem_elevs[np.isfinite(fabdem_elevs)]
        
        if len(valid_fabdem) < 2:
            continue
        
        reaches_in_coverage.at[idx, 'fabdem_coverage'] = True
        reaches_in_coverage.at[idx, 'fabdem_sample_count'] = len(valid_fabdem)
        reaches_in_coverage.at[idx, 'fabdem_terrain_min_m'] = float(np.min(valid_fabdem))
        reaches_in_coverage.at[idx, 'fabdem_terrain_max_m'] = float(np.max(valid_fabdem))
        reaches_in_coverage.at[idx, 'fabdem_terrain_mean_m'] = float(np.mean(valid_fabdem))
        reaches_in_coverage.at[idx, 'fabdem_terrain_std_m'] = float(np.std(valid_fabdem))
        
        # Only compare complete endpoints in the same routing direction.
        if reach.orientation_unverified or not np.isfinite(fabdem_elevs[[0, -1]]).all():
            continue
        if reach.geometry_reversed_for_sampling:
            fabdem_elevs = fabdem_elevs[::-1]
        fabdem_drop = float(fabdem_elevs[0] - fabdem_elevs[-1])
        reaches_in_coverage.at[idx, 'fabdem_elevation_drop_m'] = fabdem_drop
        reaches_in_coverage.at[idx, 'fabdem_head_valid'] = fabdem_drop > 0
        copernicus_drop = reach.elevation_drop_m
        if pd.notna(copernicus_drop):
            drop_diff = fabdem_drop - copernicus_drop
            reaches_in_coverage.at[idx, 'copernicus_fabdem_drop_difference_m'] = drop_diff

            if abs(copernicus_drop) > 1:  # Avoid division by near-zero
                drop_frac = drop_diff / abs(copernicus_drop)
                reaches_in_coverage.at[idx, 'copernicus_fabdem_drop_difference_fraction'] = drop_frac
    
    return reaches_in_coverage


def identify_disagreements(reaches_df: pd.DataFrame,
                          abs_threshold_m: float = 5.0,
                          rel_threshold: float = 0.20,
                          sign_mismatch: bool = True) -> pd.DataFrame:
    """
    Task 5: Identify material disagreements between DEMs.
    
    Flags reaches where:
    - Absolute drop difference > abs_threshold_m, OR
    - Relative drop difference > rel_threshold, OR
    - DEMs disagree on sign (one positive, one negative drop)
    
    Args:
        reaches_df: DataFrame with FABDEM and Copernicus terrain fields
        abs_threshold_m: Absolute difference threshold in meters
        rel_threshold: Relative difference threshold (fraction)
        sign_mismatch: Flag sign mismatches
    
    Returns:
        DataFrame of disagreement candidates for review
    """
    # Filter to reaches with both DEM coverages
    has_both = (
        reaches_df['fabdem_coverage'] == True
    ) & (
        pd.notna(reaches_df['copernicus_fabdem_drop_difference_m'])
    )
    
    candidates = reaches_df[has_both].copy()
    
    if len(candidates) == 0:
        warnings.warn("No reaches with both FABDEM and Copernicus coverage")
        return pd.DataFrame()
    
    # Flag disagreements
    candidates['disagreement_abs_threshold'] = (
        np.abs(candidates['copernicus_fabdem_drop_difference_m']) > abs_threshold_m
    )
    
    candidates['disagreement_rel_threshold'] = (
        np.abs(candidates['copernicus_fabdem_drop_difference_fraction']) > rel_threshold
    )
    
    if sign_mismatch:
        # Check for sign mismatch (one DEM positive drop, other negative)
        copernicus_drop = candidates['elevation_drop_m']
        fabdem_drop = candidates['fabdem_elevation_drop_m']
        
        candidates['disagreement_sign_mismatch'] = (
            ((copernicus_drop > 0) & (fabdem_drop < 0)) |
            ((copernicus_drop < 0) & (fabdem_drop > 0))
        )
    else:
        candidates['disagreement_sign_mismatch'] = False
    
    # Overall disagreement flag
    candidates['requires_review'] = (
        candidates['disagreement_abs_threshold'] |
        candidates['disagreement_rel_threshold'] |
        candidates['disagreement_sign_mismatch']
    )
    
    # Create review reason
    def review_reason(row):
        reasons = []
        if row['disagreement_abs_threshold']:
            reasons.append(f"abs_diff={row['copernicus_fabdem_drop_difference_m']:.1f}m")
        if row['disagreement_rel_threshold']:
            reasons.append(f"rel_diff={row['copernicus_fabdem_drop_difference_fraction']:.1%}")
        if row['disagreement_sign_mismatch']:
            reasons.append("sign_mismatch")
        return "; ".join(reasons) if reasons else None
    
    candidates['review_reason'] = candidates.apply(review_reason, axis=1)
    
    # Select review candidates
    review_df = candidates[candidates['requires_review']].copy()
    
    # Select relevant columns for review
    review_columns = [
        'source_segment_id', 'basin_id', 'geometry',
        'terrain_min_m', 'terrain_max_m', 'terrain_mean_m',
        'fabdem_terrain_min_m', 'fabdem_terrain_max_m', 'fabdem_terrain_mean_m',
        'elevation_drop_m', 'fabdem_elevation_drop_m', 'copernicus_fabdem_drop_difference_m',
        'copernicus_fabdem_drop_difference_fraction',
        'slope', 'ORD_STRA',
        'fabdem_coverage', 'fabdem_head_valid',
        'requires_review', 'review_reason'
    ]
    
    # Include only columns that exist
    available_columns = [c for c in review_columns if c in review_df.columns]
    review_df = review_df[available_columns]
    
    return review_df


def create_optional_features(reaches_df: pd.DataFrame) -> pd.DataFrame:
    """
    Task 6: Create optional FABDEM feature table (NOT for production use yet).
    
    Extracts FABDEM-specific features with provenance and coverage metadata.
    Does NOT replace existing Copernicus features.
    
    Returns:
        DataFrame with optional FABDEM features, clearly documented as experimental.
    """
    # Filter to reaches with FABDEM coverage
    fabdem_reaches = reaches_df[reaches_df['fabdem_coverage'] == True].copy()
    
    # Select FABDEM-specific columns
    feature_columns = [
        'source_segment_id',
        'fabdem_terrain_min_m',
        'fabdem_terrain_max_m',
        'fabdem_terrain_mean_m',
        'fabdem_terrain_std_m',
        'fabdem_elevation_drop_m',
        'fabdem_head_valid',
        'copernicus_fabdem_drop_difference_m',
        'copernicus_fabdem_drop_difference_fraction',
        'fabdem_sample_count',
        'fabdem_coverage'
    ]
    
    available_features = [c for c in feature_columns if c in fabdem_reaches.columns]
    optional_features = fabdem_reaches[available_features].copy()
    
    # Add provenance metadata
    optional_features['fabdem_version'] = "V1-2"
    optional_features['fabdem_source'] = "https://doi.org/10.5523/bris.s5hqmjcdj8yo2ibzi9b4ew3sn"
    optional_features['fabdem_derived_from'] = "Copernicus GLO-30"
    optional_features['fabdem_license'] = "CC BY-NC-SA 4.0"
    optional_features['fabdem_commercial_use_approved'] = False
    optional_features['fabdem_production_ready'] = False
    optional_features['terrain_uncertainty_flag'] = pd.notna(optional_features.get('copernicus_fabdem_drop_difference_m'))
    
    # Add warning metadata
    optional_features['WARNING'] = "FABDEM features are experimental and NOT approved for production use"
    
    return optional_features


def main():
    """Execute reach-level terrain comparison and disagreement identification."""
    print("="*60)
    print("FABDEM REACH-LEVEL TERRAIN COMPARISON")
    print("="*60)
    print()
    
    # Task 4: Reach-level terrain comparison
    print("Task 4: Comparing terrain derivatives at reach level...")
    reaches_comparison = compare_reach_terrain()
    endpoint_columns = ['source_segment_id', 'elevation_drop_m', 'fabdem_elevation_drop_m',
                        'copernicus_fabdem_drop_difference_m']
    (OUTPUT_DIR / 'gauge_audit').mkdir(exist_ok=True)
    reaches_comparison[endpoint_columns].dropna().to_csv(
        OUTPUT_DIR / 'gauge_audit' / 'terrain_endpoints.csv', index=False)
    
    # Save full comparison
    comparison_output = OUTPUT_DIR / "fabdem_reach_terrain_comparison.parquet"
    reaches_comparison.to_parquet(comparison_output)
    print(f"  Processed {len(reaches_comparison)} reaches")
    print(f"  FABDEM coverage: {reaches_comparison['fabdem_coverage'].sum()} reaches")
    print(f"  Results: {comparison_output}")
    print()
    
    # Task 5: Identify disagreements
    print("Task 5: Identifying material disagreements...")
    review_candidates = identify_disagreements(
        reaches_comparison,
        abs_threshold_m=5.0,
        rel_threshold=0.20,
        sign_mismatch=True
    )
    
    if len(review_candidates) > 0:
        review_output = OUTPUT_DIR / "fabdem_review_candidates.parquet"
        review_candidates.to_parquet(review_output)
        print(f"  Disagreements found: {len(review_candidates)}")
        print(f"  Review candidates: {review_output}")
    else:
        print("  No material disagreements found")
    print()
    
    # Task 6: Optional features
    print("Task 6: Creating optional FABDEM feature table...")
    optional_features = create_optional_features(reaches_comparison)
    
    features_output = OUTPUT_DIR / "fabdem_optional_features.parquet"
    optional_features.to_parquet(features_output)
    print(f"  Optional features: {len(optional_features)} reaches")
    print(f"  Results: {features_output}")
    print(f"  WARNING: NOT approved for production use")
    print()
    
    print("="*60)
    print("Reach-level comparison complete")
    print("="*60)


if __name__ == "__main__":
    main()
