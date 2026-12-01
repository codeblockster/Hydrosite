import json
from model_integration.common import OUT
from nepal_data.glofas_match import diagnose


def test_native_grid_diagnostics_preserve_manual_gate():
    diagnose()
    rows = json.loads((OUT / "glofas_grid_diagnostic.json").read_text())["basins"]
    assert len(rows) == 9
    for row in rows:
        lon, lat = row["native_trace_lonlat"][0]
        assert abs(lat - row["grid_latitude"]) < .001
        assert abs(lon - row["grid_longitude"]) < .001
        assert row["native_upstream_area_km2"] > 0
        assert row["usable_for_basin_prediction"] is False
    koshi = next(row for row in rows if row["basin_id"] == "HS-KOSHI")
    assert koshi["native_to_gauge_area_ratio"] < .01
    assert koshi["match_confidence"] == "rejected"
