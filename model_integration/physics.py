"""Deterministic calculations; caller must establish input provenance/validity."""
import numpy as np


def power_kw(discharge_m3s, net_head_m, efficiency):
    values = np.asarray([discharge_m3s, net_head_m, efficiency], dtype=float)
    if not np.isfinite(values).all() or min(values[:2]) < 0 or not 0 < efficiency <= 1:
        raise ValueError("Require finite nonnegative flow/head and efficiency in (0,1]")
    return float(1000 * 9.80665 * discharge_m3s * net_head_m * efficiency / 1000)


def net_head_m(gross_head_m, loss_m):
    if not np.isfinite([gross_head_m, loss_m]).all() or not 0 <= loss_m <= gross_head_m:
        raise ValueError("Require finite head with 0 <= losses <= gross head")
    return float(gross_head_m - loss_m)


def exceedance_flow(values, exceedance=0.4):
    """Empirical flow quantile from caller-supplied QC-accepted observations.

    No assertion of record sufficiency, seasonality or site transfer is made.
    Q40 corresponds to the 60th percentile, not the 40th percentile.
    """
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or not values.size or not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Supply a nonempty 1D array of finite nonnegative observations")
    if not np.isfinite(exceedance) or not 0 <= exceedance <= 1:
        raise ValueError("Exceedance must be between zero and one")
    return float(np.quantile(values, 1 - exceedance, method="linear"))
