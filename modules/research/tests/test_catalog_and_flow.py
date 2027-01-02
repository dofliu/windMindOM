"""研究台的資料與風的展開（WMOM-20270102-01）。"""

from __future__ import annotations

import numpy as np
import pytest

from modules.research import catalog
from modules.research.flow import curve_power_kw, free_stream_kw, steady_flow, yearly_flow


def test_z72_curve_is_the_simulators_and_marked_as_an_assumption() -> None:
    from simulator.physics.power_curve import DEFAULT_Z72_POWER_CURVE
    from simulator.physics.turbine_physics import TurbineSpec

    z72 = catalog.get_turbine(catalog.Z72_TURBINE_ID)
    assert not z72.citable
    speeds, powers = zip(*DEFAULT_Z72_POWER_CURVE)
    at = np.arange(4.0, 25.0, 0.5)
    assert np.interp(at, z72.wind_speed, z72.power_kw) == pytest.approx(np.interp(at, speeds, powers))
    # 推力係數：wind_field.py 尾流用的同一條（額定前 0.82 − 0.015·|v − 8|，11 m/s 起隨風速平方下降）
    for v, ct in zip(z72.wind_speed, z72.ct):
        expected = 0.82 - 0.015 * abs(v - 8.0) if v < 11.0 else 0.82 * (11.0 / v) ** 2
        assert ct == pytest.approx(min(0.90, max(0.05, expected)), abs=0.002), v
    spec = TurbineSpec()
    assert (z72.rated_kw, z72.rotor_diameter_m) == (spec.rated_power_kw, spec.rotor_diameter)


def test_every_data_file_names_its_source() -> None:
    items = [*catalog.turbines().values(), *catalog.winds().values(), *catalog.reference_farms().values()]
    assert len(items) >= 8
    for item in items:
        assert item.source.text and item.name_zh and item.name_en, item.id
        assert item.source.url or item.id == catalog.Z72_TURBINE_ID, item.id
    assert [t.id for t in catalog.turbines().values() if not t.citable] == [catalog.Z72_TURBINE_ID]


def test_reference_data_is_complete_and_consistent() -> None:
    for turbine in catalog.turbines().values():
        assert len(turbine.wind_speed) == len(turbine.power_kw) == len(turbine.ct)
        assert list(turbine.wind_speed) == sorted(set(turbine.wind_speed))
        assert max(turbine.power_kw) == pytest.approx(turbine.rated_kw, rel=0.05)
        assert all(0 <= ct < 1 for ct in turbine.ct)
    for wind in catalog.winds().values():
        assert len(wind.sector_probability) == len(wind.weibull_a) == len(wind.weibull_k) == 12
        assert sum(wind.sector_probability) == pytest.approx(1.0, abs=1e-3)
    for farm in catalog.reference_farms().values():
        assert farm.turbine in catalog.turbines() and farm.wind in catalog.winds()
    assert {f.id: len(f.positions_m) for f in catalog.reference_farms().values()} == {
        "hornsrev1": 80, "iea740_regular": 74, "iea740_irregular": 74}


def test_server_farms_join_the_list_with_their_own_turbine(row_farm: "list[catalog.RegistryFarm]") -> None:
    farm = catalog.get_farm("farm:row")
    assert (farm.turbine, farm.wind, len(farm.positions_m)) == (catalog.Z72_TURBINE_ID, None, 3)
    row_farm[0] = catalog.RegistryFarm("row", "大機組", ((0.0, 0.0),), 5200.0, 127.0)
    assert catalog.get_farm("farm:row").turbine is None  # 沒有現成的曲線：使用者自己選


@pytest.mark.parametrize("step", [5.0, 2.0])
def test_a_year_is_nearly_all_of_the_time(step: float) -> None:
    flow = yearly_flow(catalog.get_wind("borssele"), step)
    assert flow.probability.shape == (360 / step, 22) and flow.probability.min() >= 0
    assert 0.85 < flow.probability.sum() < 1.0  # 少掉的是切入以下與切出以上


def test_step_hardly_changes_the_free_energy() -> None:
    turbine, wind = catalog.get_turbine("iea_10mw"), catalog.get_wind("borssele")
    fine, coarse = (free_stream_kw(turbine, yearly_flow(wind, step))[0] for step in (2.0, 5.0))
    assert coarse == pytest.approx(fine, rel=2e-3)


def test_steady_wind_wobbles_around_the_direction() -> None:
    still = steady_flow(270.0, 9.0, 0.1, 0.0)
    assert (still.wd, still.probability.tolist(), still.yearly) == ((270.0,), [[1.0]], False)
    flow = steady_flow(1.0, 9.0, 0.1, 5.0)
    assert flow.probability.sum() == pytest.approx(1.0)
    around = (np.array(flow.wd) + 180) % 360 - 180  # 跨過正北
    assert around.min() == pytest.approx(-9) and around.max() == pytest.approx(11)
    assert float((around * flow.probability[:, 0]).sum()) == pytest.approx(1.0)


def test_no_power_outside_the_curve() -> None:
    turbine = catalog.get_turbine("v80_2mw")
    assert curve_power_kw(turbine, (1.0, 30.0)).tolist() == [0.0, 0.0]
    total, by_direction = free_stream_kw(turbine, steady_flow(0.0, 30.0, 0.1, 5.0))
    assert total == 0.0 and len(by_direction) == 9
