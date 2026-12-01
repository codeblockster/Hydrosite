import pytest
from model_integration.physics import power_kw, net_head_m, exceedance_flow


def test_known_power_and_losses():
    assert net_head_m(100, 10) == 90
    assert power_kw(10, 90, .85) == pytest.approx(7502.08725)


def test_exceedance_direction():
    assert exceedance_flow([0, 10, 20, 30, 40, 50]) == pytest.approx(30)
    assert exceedance_flow([0, 50], 1) == 0


@pytest.mark.parametrize("q,h,e", [(float("nan"), 1, .85), (1,-1,.85), (1,1,1.1)])
def test_invalid_physics(q,h,e):
    with pytest.raises(ValueError):
        power_kw(q,h,e)


def test_bad_flow_and_head():
    with pytest.raises(ValueError):
        exceedance_flow([])
    with pytest.raises(ValueError):
        net_head_m(10, 11)
