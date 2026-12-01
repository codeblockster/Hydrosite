"""
Shared proxy-label definitions for exploratory hydropower modeling.

This module provides the single source of truth for:
- Target names, types, units
- Proxy formulas with correct physics
- Label thresholds and missing-value handling
- Regression tests for verification
"""

from dataclasses import dataclass
from typing import Literal
import numpy as np


# Physical constants
GRAVITY = 9.81  # m/s^2
WATER_DENSITY = 1000.0  # kg/m^3


@dataclass(frozen=True)
class ProxyTarget:
    """Definition of a proxy target."""
    name: str
    target_type: Literal["regression", "classification"]
    unit: str
    description: str
    formula: str
    confidence: str
    limitations: str
    available: bool = True


# ──────────────────────────────────────────────────────────────────────────────
# V2 SCHEMA: 5 TARGETS
# ──────────────────────────────────────────────────────────────────────────────

PROXY_TARGETS_V2 = [
    ProxyTarget(
        name="copernicus_gross_head_proxy_m",
        target_type="regression",
        unit="m",
        description="Copernicus sampled reach elevation range",
        formula="terrain_max_m - terrain_min_m",
        confidence="medium",
        limitations="DEM vertical error ~3-5m; does not account for hydraulic losses; not validated against surveyed head",
        available=True,
    ),
    ProxyTarget(
        name="net_head_m",
        target_type="regression",
        unit="m",
        description="Net head after hydraulic losses (unavailable - proxy not computed)",
        formula="gross_head_m - penstock_losses - turbine_setting_losses",
        confidence="none",
        limitations="Requires hydraulic modeling (penstock losses, turbine setting) not available at reach scale",
        available=False,
    ),
    ProxyTarget(
        name="installed_capacity_kw",
        target_type="regression",
        unit="kW",
        description="Installed capacity (unavailable - proxy not computed)",
        formula="design_flow * net_head * efficiency * rho * g / 1000",
        confidence="none",
        limitations="Requires plant design data (turbine selection, flow duration curve) not available at reach scale",
        available=False,
    ),
    ProxyTarget(
        name="theoretical_power_proxy_kw",
        target_type="regression",
        unit="kW",
        description="Theoretical hydraulic power proxy: P = rho * g * Q * H",
        formula="9.81 * modeled_discharge_proxy_m3s * copernicus_gross_head_proxy_m",
        confidence="low",
        limitations="Assumes 100% efficiency, no hydraulic losses, modeled discharge from global reanalysis (not observed)",
        available=True,
    ),
    ProxyTarget(
        name="weak_suitability_label",
        target_type="classification",
        unit="unitless",
        description="Weak suitability label: screening_score >= 0.5 (missing = unlabeled)",
        formula="1 if screening_score >= 0.5 else 0 (NaN if screening_score is NaN)",
        confidence="low",
        limitations="Screening score combines technical/environmental/access scores from global datasets; no ground truth validation; threshold is arbitrary",
        available=True,
    ),
]

# Target order must match schema
TARGET_NAMES_V2 = [t.name for t in PROXY_TARGETS_V2]
TARGET_TYPES_V2 = [t.target_type for t in PROXY_TARGETS_V2]
TARGET_UNITS_V2 = [t.unit for t in PROXY_TARGETS_V2]
AVAILABLE_MASK_V2 = [t.available for t in PROXY_TARGETS_V2]

# ──────────────────────────────────────────────────────────────────────────────
# LABEL GENERATION FUNCTIONS
# ──────────────────────────────────────────────────────────────────────────────

def compute_theoretical_power_kw(discharge_m3s: np.ndarray, head_m: np.ndarray) -> np.ndarray:
    """
    Compute theoretical hydraulic power in kW.
    
    P[kW] = rho * g * Q[m³/s] * H[m] / 1000
         = 1000 * 9.81 * Q * H / 1000
         = 9.81 * Q * H
    
    Args:
        discharge_m3s: Modeled discharge in m³/s
        head_m: Gross head in m
    
    Returns:
        Power in kW (NaN where either input is NaN)
    """
    return GRAVITY * discharge_m3s * head_m


def compute_weak_suitability_label(screening_score: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    """
    Compute weak suitability label.
    
    Args:
        screening_score: Combined screening score [0, 1] (NaN for missing)
        threshold: Decision threshold (default 0.5)
    
    Returns:
        1.0 for suitable, 0.0 for not suitable, NaN for missing screening_score
    """
    result = np.full_like(screening_score, np.nan, dtype=float)
    valid = ~np.isnan(screening_score)
    result[valid] = (screening_score[valid] >= threshold).astype(float)
    return result


def generate_proxy_targets(
    discharge_m3s: np.ndarray,
    head_m: np.ndarray,
    screening_score: np.ndarray,
) -> dict[str, np.ndarray]:
    """
    Generate all available proxy targets using shared definitions.
    
    Args:
        discharge_m3s: Modeled discharge proxy (m³/s)
        head_m: Copernicus gross head proxy (m)
        screening_score: Screening score (0-1, NaN for missing)
    
    Returns:
        Dict of target_name -> array (NaN for unavailable/missing)
    """
    n = len(discharge_m3s)
    targets = {}
    
    # gross_head_m
    targets["copernicus_gross_head_proxy_m"] = head_m.astype(float)
    
    # net_head_m (unavailable)
    targets["net_head_m"] = np.full(n, np.nan)
    
    # installed_capacity_kw (unavailable)
    targets["installed_capacity_kw"] = np.full(n, np.nan)
    
    # theoretical_power_proxy_kw
    targets["theoretical_power_proxy_kw"] = compute_theoretical_power_kw(discharge_m3s, head_m)
    
    # weak_suitability_label
    targets["weak_suitability_label"] = compute_weak_suitability_label(screening_score)
    
    return targets


# ──────────────────────────────────────────────────────────────────────────────
# REGRESSION TESTS
# ──────────────────────────────────────────────────────────────────────────────

def test_power_formula():
    """Regression test: Q=1 m3/s, H=100 m -> 981 kW"""
    Q = np.array([1.0])
    H = np.array([100.0])
    P = compute_theoretical_power_kw(Q, H)
    assert np.isclose(P[0], 981.0), f"Expected 981 kW, got {P[0]}"
    print("OK Power formula test passed: 1 m3/s * 100 m = 981 kW")


def test_power_formula_edge_cases():
    """Test power formula with NaN inputs"""
    Q = np.array([1.0, np.nan, 2.0])
    H = np.array([100.0, 50.0, np.nan])
    P = compute_theoretical_power_kw(Q, H)
    assert np.isclose(P[0], 981.0)
    assert np.isnan(P[1])
    assert np.isnan(P[2])
    print("OK Power formula NaN handling test passed")


def test_suitability_threshold():
    """Regression test: screening_score >= 0.5 -> 1, < 0.5 -> 0, NaN -> NaN"""
    scores = np.array([0.6, 0.5, 0.4, np.nan])
    labels = compute_weak_suitability_label(scores)
    assert labels[0] == 1.0, "0.6 >= 0.5 should be 1"
    assert labels[1] == 1.0, "0.5 >= 0.5 should be 1"
    assert labels[2] == 0.0, "0.4 < 0.5 should be 0"
    assert np.isnan(labels[3]), "NaN should stay NaN"
    print("OK Suitability threshold test passed")


def test_suitability_missing_preserved():
    """Test that missing screening scores stay unlabeled (NaN)"""
    scores = np.array([np.nan, np.nan, 0.7])
    labels = compute_weak_suitability_label(scores)
    assert np.isnan(labels[0])
    assert np.isnan(labels[1])
    assert labels[2] == 1.0
    print("OK Missing screening scores preserved as NaN")


def run_all_tests():
    """Run all regression tests"""
    test_power_formula()
    test_power_formula_edge_cases()
    test_suitability_threshold()
    test_suitability_missing_preserved()
    print("\nAll regression tests passed!")


if __name__ == "__main__":
    run_all_tests()
