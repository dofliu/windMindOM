"""設定類端點檢查輸入（WMOM-20261210-06）。

2026-12-10 完整功能測試（SIMCFG-01、SEC-04 / -05 / -06）找到設定類端點幾乎不檢查輸入：
``POST /api/config/simulation {"turbineCount": -1}`` 回 500、即時模擬停掉；批次的 ``time_step=0`` 回 500（除以零）、
``duration_hours ≤ 0`` 回 200 卻什麼都沒產生；風速 −5 / 1e9、機組規格的 ``rated_power_kw=-1`` 或 ``"x"``（之後模擬器在
Live 執行緒出錯）、新風場 ``turbine_count=-3``、故障 ``initialSeverity=9``、不認得的 profile 都回 200；``time-scale {}``
把倍率重設成 1；不存在的機組查歷史、注入 / 清除故障回 200；``farm-trend?range=bogus`` 默默退回 5 分鐘。鎖住：

1. 範圍外、型別不對、不是有限的數字：用 Pydantic 模型的端點 422，收 dict 的端點 400（和同一個端點原本的檢查一樣）。
2. 被拒絕時什麼都不改：即時模擬沒重建、批次沒佔位子、風況 / 電網 / 倍率 / 規格照舊、沒建風場、沒記事件。
3. 不存在的機組 404；只在歷史裡的機組（機組數改少之後拿掉的）照樣查得到。
4. 合法的值照常：每個認得的 profile 名稱都真的有作用、內建機型都在範圍內、null 的欄位不改。
"""

from __future__ import annotations

import dataclasses
import math
import sys
import typing
import warnings
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional

import pytest
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

from server import batch_state  # noqa: E402
from server.data_broker import DataBroker  # noqa: E402
from server.farm_registry import FarmRegistry  # noqa: E402
from server.input_checks import (MAX_BULK_STEPS, MAX_TURBINES, SPEC_VALUE_LIMIT, InputError,  # noqa: E402
                                 check_bulk_duration_and_step, check_spec, check_spec_fields, check_time_scale,
                                 check_turbine_count, is_number, shown, spec_bounds, validation_error_response)
from server.models import SimulationConfig, SimulationConfigRequest  # noqa: E402
from server.routers import config as config_ep  # noqa: E402
from server.routers import export as export_ep  # noqa: E402
from server.routers import farms as farms_ep  # noqa: E402
from server.routers import faults as faults_ep  # noqa: E402
from server.routers import turbines as turbines_ep  # noqa: E402
from server.storage import Storage  # noqa: E402
from simulator.engine import WindFarmSimulator  # noqa: E402
from simulator.grid_model import GridEnvironmentModel  # noqa: E402
from simulator.physics.fault_engine import FAULT_SCENARIOS, TEST_PLANS  # noqa: E402
from simulator.physics.turbine_physics import TURBINE_PRESETS, TurbineSpec  # noqa: E402
from wind_model import PROFILE_NAMES as WIND_PROFILE_NAMES  # noqa: E402
from wind_model import WindEnvironmentModel  # noqa: E402

SCENARIO = "hydraulic_leak"


class _Broker:
    """路由用到的 broker 表面：真的模擬器（沒有起跑 Live 迴圈）與 storage；事件與重建記在清單裡。

    ``knows_turbine`` / ``get_history`` / ``get_history_events`` 是真的 ``DataBroker`` 實作。
    """

    knows_turbine = DataBroker.knows_turbine
    get_history = DataBroker.get_history
    get_history_events = DataBroker.get_history_events

    def __init__(self, storage: Storage, simulator: Optional[WindFarmSimulator]) -> None:
        self.storage = storage
        self.simulator = simulator
        self.source_kind: Optional[str] = "simulation"
        self._session_id: Optional[int] = storage.create_session(data_source="simulation", turbine_count=3)
        self.events: List[Dict[str, object]] = []
        self.rebuilds: List[SimulationConfig] = []

    @property
    def turbine_ids(self) -> List[str]:
        return self.simulator.turbine_ids if self.simulator else []

    def record_event(self, **kwargs: object) -> None:
        self.events.append(kwargs)

    def close_open_events(self, event_type: str, source: Optional[str] = None, **_: object) -> None:
        self.events.append({"closed": event_type, "source": source})

    def switch_mode(self, ds_config: object, sim_config: SimulationConfig) -> None:
        self.rebuilds.append(sim_config)

    def active_farm_layout(self) -> None:
        """這座風場沒有設機組座標。"""


@pytest.fixture
def broker(tmp_path: Path) -> _Broker:
    return _Broker(Storage(db_path=str(tmp_path / "farm.db")), WindFarmSimulator(turbine_count=3))


@pytest.fixture
def registry(tmp_path: Path) -> FarmRegistry:
    data_dir = tmp_path / "registry"
    data_dir.mkdir()
    return FarmRegistry(data_dir=data_dir)


@pytest.fixture
def client(broker: _Broker, registry: FarmRegistry, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "false")
    for module in (config_ep, faults_ep, turbines_ep, export_ep):
        monkeypatch.setattr(module, "get_broker", lambda: broker)
    monkeypatch.setattr(farms_ep, "_get_registry", lambda: registry)
    app = FastAPI()
    app.add_exception_handler(RequestValidationError, validation_error_response)  # 和伺服器一樣
    for module in (config_ep, faults_ep, turbines_ep, export_ep, farms_ep):
        app.include_router(module.router)
    return TestClient(app)


def _post_raw(client: TestClient, path: str, raw: str) -> int:
    """送 Python 的 ``json`` 收得下、但不是有限數字的 JSON（``NaN`` / ``Infinity``）。"""
    return client.post(path, content=raw, headers={"Content-Type": "application/json"}).status_code


# ── 0. 422 的回應 ─────────────────────────────────────────────────────────────


def test_a_422_for_a_non_finite_input_can_be_sent(client: TestClient) -> None:
    """FastAPI 預設的 422 把輸入原樣放回 ``detail``，``NaN`` 編不成 JSON、伺服器回 500；改寫成字串。"""
    response = client.post("/api/config/wind", content='{"windSpeed": NaN, "turbulence": -Infinity}',
                           headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    inputs = {tuple(error["loc"]): error["input"] for error in response.json()["detail"]}
    assert inputs == {("body", "windSpeed"): "NaN", ("body", "turbulence"): "-Infinity"}


def test_other_422s_are_unchanged(client: TestClient) -> None:
    """其他的 422 和 FastAPI 預設的一樣。"""
    detail = client.post("/api/config/wind", json={"windSpeed": "fast"}).json()["detail"]
    assert [(error["loc"], error["input"], error["type"]) for error in detail] == [
        (["body", "windSpeed"], "fast", "float_parsing")]


def test_the_server_registers_the_422_handler() -> None:
    from server import app as app_module

    assert app_module.app.exception_handlers[RequestValidationError] is validation_error_response


def _specs(broker: _Broker) -> List[Dict[str, object]]:
    assert broker.simulator is not None
    return [model.spec.to_dict() for model in broker.simulator.turbines.values()]


# ── 1. 即時模擬的設定 ──────────────────────────────────────────────────────


@pytest.mark.parametrize("change", [
    {"turbineCount": -1}, {"turbineCount": 0}, {"turbineCount": MAX_TURBINES + 1}, {"turbineCount": "x"},
    {"turbineCount": 2.5}, {"baseWindSpeed": -5}, {"baseWindSpeed": 1e9}, {"turbulenceIntensity": 0.9},
    {"turbulenceIntensity": -0.1}, {"timeStep": 0},
])
def test_simulation_settings_out_of_range_are_422_and_nothing_is_rebuilt(
        client: TestClient, broker: _Broker, change: Dict[str, object]) -> None:
    """issue 的重現：``turbineCount=-1`` 以前回 500、即時模擬停掉。"""
    response = client.post("/api/config/simulation", json={"turbineCount": 3, **change})
    assert response.status_code == 422
    assert broker.rebuilds == []


@pytest.mark.parametrize("raw", ['{"turbineCount": 3, "baseWindSpeed": NaN}',
                                 '{"turbineCount": 3, "turbulenceIntensity": Infinity}'])
def test_simulation_settings_must_be_finite(client: TestClient, broker: _Broker, raw: str) -> None:
    assert _post_raw(client, "/api/config/simulation", raw) == 422
    assert broker.rebuilds == []


def test_simulation_settings_in_range_still_rebuild(client: TestClient, broker: _Broker) -> None:
    response = client.post("/api/config/simulation",
                           json={"turbineCount": MAX_TURBINES, "baseWindSpeed": 12.0, "turbulenceIntensity": 0.2})
    assert response.status_code == 200
    assert [config.turbineCount for config in broker.rebuilds] == [MAX_TURBINES]


def test_the_turbine_cap_is_only_on_the_request() -> None:
    """伺服器以風場的機組數建 ``SimulationConfig``：以前建的機組數較多的風場照樣啟動得了。"""
    assert SimulationConfig(turbineCount=MAX_TURBINES + 50).turbineCount == MAX_TURBINES + 50
    with pytest.raises(ValidationError):
        SimulationConfigRequest(turbineCount=MAX_TURBINES + 1)
    with pytest.raises(ValidationError):
        SimulationConfig(turbineCount=0)


# ── 2. 批次的時長與步長 ──────────────────────────────────────────────────────


@pytest.mark.parametrize("body", [
    {"time_step": 0}, {"time_step": 0.5}, {"time_step": -10}, {"time_step": 3601}, {"time_step": "x"},
    {"time_step": True}, {"time_step": None},
    {"duration_hours": 0}, {"duration_hours": -1}, {"duration_hours": 9000}, {"duration_hours": True},
    {"duration_hours": "24"},
    {"duration_hours": 8760, "time_step": 1},   # 一年、每秒一筆：總步數超過上限
])
def test_bulk_bad_duration_or_step_is_400_without_taking_the_batch_slot(
        client: TestClient, monkeypatch: pytest.MonkeyPatch, body: Dict[str, object]) -> None:
    """issue 的重現：``time_step=0`` 以前除以零回 500，``duration_hours ≤ 0`` 回 200、``scenario_id: null``。"""
    def _no_slot(*_: object, **__: object) -> None:
        raise AssertionError("輸入不對時不該佔批次位子")

    monkeypatch.setattr(batch_state, "batch_slot", _no_slot)
    response = client.post("/api/config/simulation/generate-bulk", json=body)
    assert response.status_code == 400, response.text


def _no_slot(*_: object, **__: object) -> None:
    raise AssertionError("輸入不對時不該佔批次位子")


@pytest.mark.parametrize("body", [
    {"time_step": 0}, {"time_step": -10}, {"time_step": 0.5}, {"time_step": 3601}, {"time_step": "x"},
    {"time_step": True}, {"time_step": None}, {"time_step": 10 ** 400},
])
def test_a_test_plan_with_a_bad_step_is_400_without_taking_the_batch_slot(
        client: TestClient, broker: _Broker, monkeypatch: pytest.MonkeyPatch, body: Dict[str, object]) -> None:
    """測試計畫和產生情境同一套檢查（程式審查找到）：``time_step=0`` 以前在停了即時模擬、清掉全場的故障之後才
    除以零回 500。"""
    assert broker.simulator is not None
    broker.simulator.fault_engine.inject(scenario_id=SCENARIO, turbine_id="WT001")
    monkeypatch.setattr(batch_state, "batch_slot", _no_slot)
    plan_id = sorted(TEST_PLANS)[0]
    response = client.post(f"/api/faults/test-plans/{plan_id}/run", json=body)
    assert response.status_code == 400, response.text
    assert len(response.text) < 400, "很長的輸入不原樣放回訊息"
    assert len(broker.simulator.fault_engine.active_faults) == 1, "沒有清掉全場的故障"


def test_an_unknown_test_plan_is_404_without_taking_the_batch_slot(
        client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(batch_state, "batch_slot", _no_slot)
    assert client.post("/api/faults/test-plans/no_such_plan/run", json={}).status_code == 404


def test_every_test_plan_passes_the_batch_checks_with_the_default_step() -> None:
    """內建的測試計畫用預設的 10 秒步長都在批次的上限之內（計畫改長時這裡會先擋）。"""
    for plan_id, plan in TEST_PLANS.items():
        assert check_bulk_duration_and_step({"duration_hours": plan["duration_hours"]})[0] == plan["duration_hours"], plan_id


def test_bulk_check_keeps_the_given_values() -> None:
    """情境設定與回應裡記的是使用者給的值（整數照樣是整數）；沒給是 24 小時、10 秒；上限剛好可以。"""
    assert check_bulk_duration_and_step({}) == (24, 10.0)
    duration, step = check_bulk_duration_and_step({"duration_hours": 6, "time_step": 60})
    assert (duration, step) == (6, 60) and isinstance(duration, int) and isinstance(step, int)
    assert check_bulk_duration_and_step({"duration_hours": 8760, "time_step": 10}) == (8760, 10)
    assert 8760 * 3600 / 10 == MAX_BULK_STEPS


# ── 3. 風況與電網 ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("body", [
    {"windSpeed": -5}, {"windSpeed": 1e9}, {"windDirection": 361}, {"windDirection": -1}, {"ambientTemp": -80},
    {"turbulence": 0.9}, {"profile": "hurricane"}, {"profile": ""},
])
def test_wind_out_of_range_or_unknown_profile_is_422_and_unchanged(
        client: TestClient, broker: _Broker, body: Dict[str, object]) -> None:
    assert broker.simulator is not None
    before = broker.simulator.wind_model.get_status()
    response = client.post("/api/config/wind", json=body)
    assert response.status_code == 422
    assert broker.simulator.wind_model.get_status() == before
    assert broker.events == []


@pytest.mark.parametrize("raw", ['{"windSpeed": NaN}', '{"windSpeed": Infinity}', '{"turbulence": -Infinity}'])
def test_wind_values_must_be_finite(client: TestClient, broker: _Broker, raw: str) -> None:
    assert _post_raw(client, "/api/config/wind", raw) == 422
    assert broker.events == []


@pytest.mark.parametrize("name", WIND_PROFILE_NAMES)
def test_every_wind_profile_name_is_accepted_and_takes_effect(
        client: TestClient, broker: _Broker, name: str) -> None:
    """``PROFILE_NAMES`` 和 ``set_profile`` 認得的一樣：名單裡的每個名稱都真的會改風況。"""
    assert broker.simulator is not None
    wind = broker.simulator.wind_model
    if name == "auto":
        wind.set_profile("storm")
    assert client.post("/api/config/wind", json={"profile": name}).status_code == 200
    assert wind.get_status()["profile"] == (None if name == "auto" else name)


def test_wind_profile_names_match_what_the_model_handles() -> None:
    """名單外的名稱 ``set_profile`` 什麼都不做（所以路由要擋）；名單內的都有作用。"""
    for name in WIND_PROFILE_NAMES:
        model = WindEnvironmentModel()
        model.set_profile("calm" if name == "auto" else "storm")
        model.set_profile(name)
        assert model.get_status()["profile"] == (None if name == "auto" else name), name
    model = WindEnvironmentModel()
    model.set_profile("hurricane")
    assert model.get_status()["profile"] is None


def test_custom_wind_in_range_is_applied(client: TestClient, broker: _Broker) -> None:
    assert broker.simulator is not None
    response = client.post("/api/config/wind", json={"windSpeed": 14.0, "windDirection": 360, "turbulence": 0.2})
    assert response.status_code == 200
    status = broker.simulator.wind_model.get_status()
    assert status["override_wind_speed"] == 14.0
    assert status["turbulence_intensity"] == pytest.approx(0.2)


def _grid_bodies(nominal_hz: float, nominal_v: float) -> List[Dict[str, object]]:
    return [
        {"profile": "blackout"}, {"profile": ""},
        {"frequencyHz": 0}, {"frequencyHz": -nominal_hz}, {"frequencyHz": nominal_hz * 1.5},
        {"frequencyHz": nominal_hz * 0.7}, {"voltageV": -1}, {"voltageV": nominal_v * 2.5}, {"voltageV": 1e9},
    ]


def test_grid_out_of_range_or_unknown_profile_is_422_and_unchanged(client: TestClient, broker: _Broker) -> None:
    """頻率在額定值 ±20 %、電壓 0 到額定值的 2 倍（額定值跟著機型）。"""
    assert broker.simulator is not None
    grid = broker.simulator.grid_model
    before = grid.get_status()
    for body in _grid_bodies(grid.base_frequency_hz, grid.base_voltage_v):
        response = client.post("/api/config/grid", json=body)
        assert response.status_code == 422, body
        assert grid.get_status() == before, body
    assert broker.events == []
    assert _post_raw(client, "/api/config/grid", '{"voltageV": NaN}') == 422


def test_grid_limits_follow_the_turbine_type(client: TestClient, broker: _Broker) -> None:
    """換成額定電壓不同的機型之後，電壓上限跟著變。"""
    assert broker.simulator is not None
    grid = broker.simulator.grid_model
    z72_volts = grid.base_voltage_v
    broker.simulator.apply_turbine_spec(TURBINE_PRESETS["vestas_v90_3mw"], rebuild=True)
    assert grid.base_voltage_v != z72_volts
    assert client.post("/api/config/grid", json={"voltageV": grid.base_voltage_v * 1.9}).status_code == 200
    assert client.post("/api/config/grid", json={"voltageV": grid.base_voltage_v * 2.1}).status_code == 422


def test_custom_grid_in_range_is_applied(client: TestClient, broker: _Broker) -> None:
    assert broker.simulator is not None
    grid = broker.simulator.grid_model
    frequency, voltage = grid.base_frequency_hz * 0.9, grid.base_voltage_v * 1.05
    response = client.post("/api/config/grid", json={"frequencyHz": frequency, "voltageV": voltage})
    assert response.status_code == 200
    assert (grid._override_frequency, grid._override_voltage) == (frequency, voltage)


@pytest.mark.parametrize("name", GridEnvironmentModel.PROFILE_NAMES)
def test_every_grid_profile_name_is_accepted_and_takes_effect(
        client: TestClient, broker: _Broker, name: str) -> None:
    assert broker.simulator is not None
    grid = broker.simulator.grid_model
    if name == "auto":
        grid.set_profile("weak_grid")
    assert client.post("/api/config/grid", json={"profile": name}).status_code == 200
    assert grid._active_profile == (None if name == "auto" else name)


# ── 4. 時間倍率 ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize("body", [
    {}, {"time_scale": "x"}, {"time_scale": 0}, {"time_scale": 0.5}, {"time_scale": 86401}, {"time_scale": True},
    {"time_scale": None},
])
def test_time_scale_bad_value_is_400_and_unchanged(
        client: TestClient, broker: _Broker, body: Dict[str, object]) -> None:
    """issue 的重現：``{}`` 以前把倍率重設成 1。"""
    assert broker.simulator is not None
    broker.simulator.time_scale = 60.0
    response = client.post("/api/config/simulation/time-scale", json=body)
    assert response.status_code == 400
    assert broker.simulator.time_scale == 60.0


@pytest.mark.parametrize("scale", [1, 200, 86400])
def test_time_scale_in_range_is_applied(client: TestClient, broker: _Broker, scale: int) -> None:
    assert broker.simulator is not None
    response = client.post("/api/config/simulation/time-scale", json={"time_scale": scale})
    assert response.status_code == 200
    assert broker.simulator.time_scale == float(scale)
    assert check_time_scale({"time_scale": scale}) == float(scale)


# ── 4b. 大到轉不成 float 的整數 ─────────────────────────────────────────────


HUGE = 10 ** 400  # JSON 的整數沒有大小限制；math.isfinite / float() 遇到它丟 OverflowError（以前回 500）


@pytest.mark.parametrize("path, body", [
    ("/api/config/simulation/generate-bulk", {"duration_hours": HUGE}),
    ("/api/config/simulation/generate-bulk", {"time_step": HUGE}),
    ("/api/config/simulation/time-scale", {"time_scale": HUGE}),
    ("/api/config/simulation/time-scale", {"time_scale": -HUGE}),
    ("/api/config/turbine-spec", {"rated_power_kw": HUGE}),
    ("/api/config/turbine-spec", {"generator_poles": HUGE}),
    ("/api/config/turbine-spec", {"pt100_valid_range_c": [-HUGE, 100]}),
    ("/api/config/turbine-spec", {"power_curve": [[3, 0], [HUGE, 100]]}),
    ("/api/farms", {"name": "Huge", "farm_id": "huge", "turbine_count": HUGE}),
    ("/api/farms", {"name": "Huge", "farm_id": "huge", "turbine_spec": {"hub_height": HUGE}}),
])
def test_huge_integers_are_400_not_500(
        client: TestClient, broker: _Broker, registry: FarmRegistry, monkeypatch: pytest.MonkeyPatch,
        path: str, body: Dict[str, object]) -> None:
    monkeypatch.setattr(batch_state, "batch_slot", _no_slot)
    assert broker.simulator is not None
    broker.simulator.time_scale = 60.0
    before = _specs(broker)
    response = client.post(path, json=body)
    assert response.status_code == 400, response.text
    assert len(response.text) < 400, "幾百位數的整數不原樣放回訊息"
    assert _specs(broker) == before and broker.simulator.time_scale == 60.0
    assert registry.get_farm("huge") is None


@pytest.mark.parametrize("path, body", [
    ("/api/config/wind", {"windSpeed": HUGE}),
    ("/api/config/grid", {"voltageV": HUGE}),
    ("/api/config/simulation", {"turbineCount": HUGE}),
    ("/api/faults/inject", {"scenarioId": SCENARIO, "turbineId": "WT001", "initialSeverity": HUGE}),
])
def test_huge_integers_on_validated_bodies_are_422(
        client: TestClient, broker: _Broker, path: str, body: Dict[str, object]) -> None:
    """用 Pydantic 模型的端點：422（不是 500），什麼都不改。"""
    assert broker.simulator is not None
    wind_before = broker.simulator.wind_model.get_status()
    response = client.post(path, json=body)
    assert response.status_code == 422, response.text
    assert broker.simulator.wind_model.get_status() == wind_before
    assert broker.simulator.fault_engine.active_faults == [] and broker.rebuilds == []


def test_number_and_message_helpers() -> None:
    assert is_number(1) and is_number(-2.5) and is_number(10 ** 300)
    for bad in (HUGE, -HUGE, math.inf, math.nan, True, "1", None, [1]):
        assert not is_number(bad), bad
    assert shown("x") == "'x'"
    assert len(shown(HUGE)) == 41 and shown(HUGE).endswith("…")


# ── 5. 機組規格 ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize("body", [
    {"rated_power_kw": -1}, {"rated_power_kw": 0}, {"rated_power_kw": "x"}, {"rated_power_kw": True},
    {"rated_power_kw": [1]}, {"no_such_field": 1}, {"cut_in_speed": 20.0}, {"cut_out_speed": 5.0},
    {"generator_poles": 2.5}, {"cp_max": 0.7}, {"gear_ratio": 0.5}, {"air_density": 0},
    {"pt100_valid_range_c": [50, 10]}, {"pt100_valid_range_c": "x"}, {"pt100_valid_range_c": [1, 2, 3]},
    {"power_curve": [[3, 0]]}, {"power_curve": [[5, 0], [4, 100]]}, {"power_curve": [[5, -1], [6, 100]]},
    {"curtailment_kw": -100},
])
def test_turbine_spec_bad_field_is_400_and_the_spec_is_unchanged(
        client: TestClient, broker: _Broker, body: Dict[str, object]) -> None:
    """issue 的重現：``rated_power_kw`` 是 −1 或 ``"x"`` 以前回 200，模擬器之後在 Live 執行緒出錯。"""
    before, session = _specs(broker), broker._session_id
    response = client.post("/api/config/turbine-spec", json=body)
    assert response.status_code == 400, body
    assert _specs(broker) == before
    assert broker._session_id == session


def test_turbine_spec_must_be_finite(client: TestClient, broker: _Broker) -> None:
    before = _specs(broker)
    assert _post_raw(client, "/api/config/turbine-spec", '{"rated_power_kw": NaN}') == 400
    assert _post_raw(client, "/api/config/turbine-spec", '{"hub_height": Infinity}') == 400
    assert _specs(broker) == before


def test_turbine_spec_null_fields_are_left_alone(client: TestClient, broker: _Broker) -> None:
    """設定頁的空白欄位送 null：那些欄位不改，有給的照套。"""
    rated = _specs(broker)[0]["rated_power_kw"]
    response = client.post("/api/config/turbine-spec",
                           json={"rated_power_kw": None, "curtailment_kw": 1500, "generator_poles": 60.0})
    assert response.status_code == 200
    for spec in _specs(broker):
        assert spec["rated_power_kw"] == rated
        assert spec["curtailment_kw"] == 1500
        assert spec["generator_poles"] == 60 and isinstance(spec["generator_poles"], int)


@pytest.mark.parametrize("name", sorted(TURBINE_PRESETS))
def test_every_preset_passes_the_spec_checks(name: str) -> None:
    """內建的機型參數組都在上下限之內（上下限放寬或收緊時，這裡會先擋）。"""
    spec = TURBINE_PRESETS[name].to_dict()
    cleaned = check_spec_fields(spec, partial=False)
    check_spec(TurbineSpec.from_dict(cleaned))
    assert TurbineSpec.from_dict(cleaned).to_dict() == spec


_SPEC_HINTS = typing.get_type_hints(TurbineSpec)
_NUMERIC_SPEC_FIELDS = [f.name for f in dataclasses.fields(TurbineSpec) if _SPEC_HINTS[f.name] in (float, int)]
_RANGE_SPEC_FIELDS = [f.name for f in dataclasses.fields(TurbineSpec)
                      if typing.get_origin(_SPEC_HINTS[f.name]) is tuple]


def _accepted_extremes(name: str) -> List[object]:
    """檢查放行的極端值：下限（不含時取剛好大一點的數）、上限，0 在範圍內時也試。"""
    low, low_open, high = spec_bounds(name)
    values = [math.nextafter(low, math.inf) if low_open else low, high]
    if low < 0 < high or (low == 0 and not low_open):
        values.append(0.0)
    if _SPEC_HINTS[name] is int:
        return [int(math.ceil(value)) if value > 0 else int(value) for value in values]
    return values


_EXTREME_CASES = [(name, value) for name in _NUMERIC_SPEC_FIELDS for value in _accepted_extremes(name)]
_EXTREME_CASES += [(name, value) for name in _RANGE_SPEC_FIELDS
                   for value in ([-SPEC_VALUE_LIMIT, SPEC_VALUE_LIMIT], [0.0, math.nextafter(0.0, 1.0)])]


def _nonfinite(value: object, path: str = "") -> List[str]:
    if isinstance(value, dict):
        return [bad for key, item in value.items() for bad in _nonfinite(item, f"{path}.{key}")]
    if isinstance(value, (list, tuple)):
        return [bad for index, item in enumerate(value) for bad in _nonfinite(item, f"{path}[{index}]")]
    return [path] if isinstance(value, float) and not math.isfinite(value) else []


def test_every_spec_value_the_checks_accept_runs_in_the_farm() -> None:
    """檢查放行的值，模擬器跑起來都不能出錯（程式審查找到：``rotor_speed_check_min_rpm`` 給負的，轉子停著時
    PLC 的轉速比對除以零；時間常數給 0 也是）。

    逐欄位把放行的極端值套進一台機組的風場（和 ``POST /api/config/turbine-spec`` 一樣：合併、檢查、
    ``apply_turbine_spec``），以批次的子步 5 秒跑 5 分鐘，低風速、額定附近、切出以上輪流。三種風速各 10 分鐘、
    每秒一步的版本在 2026-12-13 跑過（699 組，沒有出錯）。
    """
    started = datetime(2026, 1, 1, tzinfo=timezone.utc)
    failures = []
    runs = 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # 極端的參數會讓中間的 numpy 計算溢位；看的是輸出
        for index, (name, value) in enumerate(_EXTREME_CASES):
            try:
                cleaned = check_spec_fields({name: value}, partial=True)
                spec = TurbineSpec.from_dict({**TurbineSpec().to_dict(), **cleaned})
                check_spec(spec)
            except InputError:
                continue  # 和其他欄位的關係不成立（例如切入風速比額定高）：API 會擋
            simulator = WindFarmSimulator(turbine_count=1)
            simulator.apply_turbine_spec(spec, rebuild=True)
            wind = (4.0, 12.0, 30.0)[index % 3]
            simulator.wind_model.set_override(wind_speed=wind, wind_direction=200.0, ambient_temp=20.0)
            runs += 1
            try:
                for step in range(1, 61):
                    simulator._run_one_step(started + timedelta(seconds=5 * step), 5.0)
                    bad = _nonfinite(simulator.latest_data["WT001"])
                    if bad:
                        failures.append(f"{name}={value} @ {wind} m/s：第 {step} 步 {bad[:3]} 不是有限數字")
                        break
            except Exception as exc:  # noqa: BLE001  要列出每一組出錯的
                failures.append(f"{name}={value} @ {wind} m/s：{type(exc).__name__}: {exc}")
    assert failures == []
    assert runs > 150, "大部分的極端值都要真的跑過"


def test_every_numeric_spec_field_has_finite_bounds() -> None:
    for name in _NUMERIC_SPEC_FIELDS:
        low, _, high = spec_bounds(name)
        assert math.isfinite(low) and math.isfinite(high) and low < high, name
    with pytest.raises(InputError):
        check_spec_fields({"pt100_filter_tau_s": 0}, partial=True)
    with pytest.raises(InputError):
        check_spec_fields({"rotor_speed_check_min_rpm": -1}, partial=True)
    with pytest.raises(InputError):
        check_spec_fields({"tower_vibration_trip_mm_s": SPEC_VALUE_LIMIT * 2}, partial=True)


def test_spec_field_rules() -> None:
    """整份存的（建風場）None 只能給可以是 None 的欄位；不是 {欄位: 值} 的不收。"""
    assert check_spec_fields({"curtailment_kw": None}, partial=False) == {"curtailment_kw": None}
    assert check_spec_fields({"rated_power_kw": None}, partial=True) == {}
    with pytest.raises(InputError):
        check_spec_fields({"rated_power_kw": None}, partial=False)
    with pytest.raises(InputError):
        check_spec_fields(["rated_power_kw"], partial=True)  # type: ignore[arg-type]  # 故意給錯的型別
    with pytest.raises(InputError):
        check_spec(TurbineSpec(cut_in_speed=12.0, rated_speed=12.0))


# ── 6. 建風場 / 改風場 ────────────────────────────────────────────────────────


@pytest.mark.parametrize("count", [-3, 0, MAX_TURBINES + 1, "x", 2.5, True, None])
def test_create_farm_bad_turbine_count_is_400_and_no_farm(
        client: TestClient, registry: FarmRegistry, count: object) -> None:
    """issue 的重現：``turbine_count=-3`` 以前也建。"""
    response = client.post("/api/farms", json={"name": "Test farm", "farm_id": "test_farm", "turbine_count": count})
    assert response.status_code == 400
    assert registry.get_farm("test_farm") is None


@pytest.mark.parametrize("spec", [
    {"rated_power_kw": -1}, {"no_such_field": 1}, {"cut_in_speed": 30.0}, {"rated_power_kw": None}, "x", [1, 2],
])
def test_create_farm_bad_turbine_spec_is_400_and_no_farm(
        client: TestClient, registry: FarmRegistry, spec: object) -> None:
    response = client.post("/api/farms", json={"name": "Test farm", "farm_id": "test_farm", "turbine_spec": spec})
    assert response.status_code == 400
    assert registry.get_farm("test_farm") is None


def test_create_and_update_farm_with_a_good_spec(client: TestClient, registry: FarmRegistry) -> None:
    created = client.post("/api/farms", json={
        "name": "Test farm", "farm_id": "test_farm", "turbine_count": MAX_TURBINES,
        "turbine_spec": {"rated_power_kw": 3000, "pt100_valid_range_c": [-40, 200], "curtailment_kw": None}})
    assert created.status_code == 200, created.text
    farm = registry.get_farm("test_farm")
    assert farm is not None and farm.turbine_count == MAX_TURBINES
    assert farm.turbine_spec["rated_power_kw"] == 3000

    bad = client.patch("/api/farms/test_farm", json={"turbine_spec": {"rated_power_kw": "x"}})
    assert bad.status_code == 400
    farm = registry.get_farm("test_farm")
    assert farm is not None and farm.turbine_spec["rated_power_kw"] == 3000

    good = client.patch("/api/farms/test_farm", json={"turbine_spec": {"rated_power_kw": 2500}})
    assert good.status_code == 200, good.text
    farm = registry.get_farm("test_farm")
    assert farm is not None and farm.turbine_spec["rated_power_kw"] == 2500


def test_turbine_count_rules() -> None:
    assert check_turbine_count(14) == 14
    assert check_turbine_count(7.0) == 7
    for bad in (0, MAX_TURBINES + 1, 2.5, True, "14", None):
        with pytest.raises(InputError):
            check_turbine_count(bad)


# ── 7. 故障注入 / 清除 ────────────────────────────────────────────────────────


@pytest.mark.parametrize("change", [
    {"initialSeverity": 9}, {"initialSeverity": -1}, {"severityRate": 2}, {"severityRate": -0.1},
])
def test_fault_injection_out_of_range_is_422(client: TestClient, broker: _Broker, change: Dict[str, object]) -> None:
    """issue 的重現：``initialSeverity=9`` 以前也收。"""
    assert broker.simulator is not None
    response = client.post("/api/faults/inject", json={"scenarioId": SCENARIO, "turbineId": "WT001", **change})
    assert response.status_code == 422
    assert broker.simulator.fault_engine.active_faults == []
    assert broker.events == []


def test_fault_injection_on_an_unknown_turbine_is_404(client: TestClient, broker: _Broker) -> None:
    assert broker.simulator is not None
    response = client.post("/api/faults/inject", json={"scenarioId": SCENARIO, "turbineId": "WT999"})
    assert response.status_code == 404
    assert broker.simulator.fault_engine.active_faults == []
    assert broker.events == []
    assert client.post("/api/faults/inject",
                       json={"scenarioId": "no_such_fault", "turbineId": "WT001"}).status_code == 404


def test_fault_injection_in_range_still_works(client: TestClient, broker: _Broker) -> None:
    assert broker.simulator is not None
    response = client.post("/api/faults/inject",
                           json={"scenarioId": SCENARIO, "turbineId": "WT002", "initialSeverity": 1.0})
    assert response.status_code == 200
    assert [(f.turbine_id, f.scenario_id) for f in broker.simulator.fault_engine.active_faults] == [("WT002", SCENARIO)]


def test_clearing_faults_on_an_unknown_turbine_or_scenario_is_404(client: TestClient, broker: _Broker) -> None:
    assert broker.simulator is not None
    engine = broker.simulator.fault_engine
    engine.inject(scenario_id=SCENARIO, turbine_id="WT001")
    assert client.post("/api/faults/clear", json={"turbineId": "WT999"}).status_code == 404
    assert client.post("/api/faults/clear", json={"scenarioId": "no_such_fault"}).status_code == 404
    assert len(engine.active_faults) == 1
    assert broker.events == []
    assert client.post("/api/faults/clear", json={"turbineId": "WT001", "scenarioId": SCENARIO}).status_code == 200
    assert engine.active_faults == []
    assert client.post("/api/faults/clear", json={}).status_code == 200


def test_the_test_uses_a_real_scenario() -> None:
    assert SCENARIO in FAULT_SCENARIOS


# ── 8. 歷史查詢與匯出 ─────────────────────────────────────────────────────────


def _store_reading(storage: Storage, turbine_id: str) -> None:
    storage.store_readings([{
        "timestamp": "2026-12-10T08:00:00.000000+00:00", "turbine_id": turbine_id,
        "operational_state": "PRODUCING", "wind_speed": 8.0, "total_power": 1.0e6,
        "scada": {"WTUR_TurSt": 6, "WTUR_TotPwrAt": 1000.0}}])


@pytest.mark.parametrize("path", [
    "/api/turbines/WT999/history",
    "/api/export/history?turbine_id=WT999",
    "/api/export/history?turbine_id=WT999&format=csv",
    # 疲勞警報時間軸：2026-12-13 重跑完整功能測試的 TURB-05 時看到還是 200（預期寫 404、當時沒有斷言）
    "/api/turbines/WT999/fatigue-alarms",
])
def test_history_of_an_unknown_turbine_is_404(client: TestClient, path: str) -> None:
    """issue 的重現：以前回 200、空的資料（``/api/turbines/WT999`` 本來就 404）。"""
    assert client.get(path).status_code == 404


def test_history_of_a_turbine_only_in_storage_is_still_served(client: TestClient, broker: _Broker) -> None:
    """機組數改少之後拿掉的機組（模擬器裡沒有、歷史裡有），歷史照樣查得到。"""
    _store_reading(broker.storage, "WT010")
    body = client.get("/api/turbines/WT010/history").json()
    assert body["count"] == 1
    assert client.get("/api/export/history", params={"turbine_id": "WT010"}).status_code == 200
    assert client.get("/api/turbines/WT010/fatigue-alarms").json() == {"turbineId": "WT010", "events": []}


def test_history_of_a_running_turbine_without_rows_is_empty_not_404(client: TestClient) -> None:
    response = client.get("/api/turbines/WT002/history")
    assert response.status_code == 200
    assert response.json()["count"] == 0
    assert client.get("/api/turbines/WT002/fatigue-alarms").json() == {"turbineId": "WT002", "events": []}


def test_without_a_source_the_history_decides(tmp_path: Path) -> None:
    """伺服器剛啟動、還沒選資料來源：認不認得只看歷史裡有沒有它的讀值。"""
    broker = _Broker(Storage(db_path=str(tmp_path / "idle.db")), None)
    _store_reading(broker.storage, "WT001")
    assert broker.knows_turbine("WT001")
    assert not broker.knows_turbine("WT002")


# ── 9. 風場趨勢 ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize("value", ["bogus", "2h", ""])
def test_farm_trend_with_an_unknown_range_is_422(client: TestClient, value: str) -> None:
    """issue 的重現：``range=bogus`` 以前默默退回 5 分鐘。"""
    assert client.get("/api/turbines/farm-trend", params={"range": value}).status_code == 422
