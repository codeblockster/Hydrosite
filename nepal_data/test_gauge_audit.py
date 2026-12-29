import pandas as pd
import pytest

from nepal_data.discharge import qc_discharge
from nepal_data.gauge_audit import flow_stats, read_dfl


def test_dfl_decimal_station_and_units(tmp_path):
    path = tmp_path / "DFL_439.35.txt"
    body = "Daily Flow of Station: 439.35 in m3/s\n2016\n2017\n2018\n2019\n29/Feb/2016,32.5"
    path.write_text(body)
    daily = read_dfl(path)
    assert daily.station_id.item() == 439.35
    assert daily.date.item() == pd.Timestamp("2016-02-29")
    with pytest.raises(ValueError, match="duplicate"):
        qc_discharge(pd.concat([daily, daily]))
    path.write_text(body.replace("m3/s", "ppm"))
    with pytest.raises(ValueError, match="units"):
        read_dfl(path)


def test_exceedance_quantiles():
    result = flow_stats(pd.Series(range(101)))
    assert result["q40_m3s"] == 60
    assert result["q95_m3s"] == 5
