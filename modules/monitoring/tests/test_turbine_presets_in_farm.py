"""非 Z72 的機型參數組要在風場裡跑得起來（WMOM-20261202-01，DEC-20261202-02 的階段 0）。

修正前，前端選得到的 `vestas_v90_3mw` / `sg_8mw` / `goldwind_2.5mw` 建成風場後不會發電，有兩個原因：

- 風場的電網模型固定是 Z72 的 60 Hz / 3500 V，額定 690 V 的機型一併網就被判成過電壓（475＋021）；
- 伺服器套用機型參數只走 ``update_spec``，它沒有跟著換電氣模型的視在功率上限（還是 Z72 的 2.3 MVA），
  3 MW 以上的機型變頻器過熱、跳 420 → 437＋021。

既有的機型測試（``test_plc_integration.py``）用該機型直接建構單台機組、不經過風場的電網，兩個都沒抓到。

1. 每組參數在風場引擎裡健康運轉：發電、沒有 PLC 事件、電壓在額定值附近
2. 風場電網的額定值跟著機型；profile / 風場事件 / 狀態都相對於它；換額定值不抽亂數
3. ``update_spec`` 和直接用該機型建構的機組一樣健康；Z72 重套同樣的規格輸出逐位元不變
4. 機型參數組的名稱由比對得到；session 記實際的機型；建模擬器的每一條路都用這座風場存的規格
5. 即時模擬在跑時換規格：機組與電網在同一步的開頭一起換
"""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

import pytest

from server.data_broker import DataBroker
from server.farm_registry import FarmRegistry
from server.models import DataSourceConfig, DataSourceMode, SimulationConfig
from server.routers import config as config_ep
from simulator.engine import WindFarmSimulator
from simulator.grid_model import GridEnvironmentModel
from simulator.physics.turbine_physics import (TURBINE_PRESETS, Z72_PLC_SETPOINT_FIELDS, TurbinePhysicsModel,
                                               TurbineSpec, preset_name_of, session_model_name)

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
DT = 5.0
PRODUCING = 6
OTHER_PRESETS = ["vestas_v90_3mw", "sg_8mw", "goldwind_2.5mw"]


def _drive(sim: WindFarmSimulator, hours: float) -> Tuple[List[Tuple[str, int]], List[float]]:
    """推進風場，回傳（PLC 事件, 每分鐘各機組的電網電壓〔標么值〕）。"""
    events: List[Tuple[str, int]] = []
    volts: List[float] = []
    for step in range(1, int(hours * 3600 / DT) + 1):
        sim._run_one_step(T0 + timedelta(seconds=step * DT), DT)
        for model in sim.turbines.values():
            events += [(e.kind, e.code) for e in model.plc.drain_events() if e.kind != "info"]
            if step % 12 == 0:
                volts.append(model._grid_voltage_ref / model.spec.nominal_voltage)
    return events, volts


# ── 1. 風場引擎裡健康運轉 ─────────────────────────────────────────────────


@pytest.mark.parametrize("preset", sorted(TURBINE_PRESETS))
def test_every_preset_produces_in_the_farm_engine(preset: str) -> None:
    spec = TURBINE_PRESETS[preset]
    sim = WindFarmSimulator(turbine_count=3)
    sim.apply_turbine_spec(spec)
    sim.wind_model.set_override(wind_speed=12.0, wind_direction=180.0, ambient_temp=30.0)
    events, volts = _drive(sim, hours=1.5)
    assert events == [], f"{preset}：健康機組不該有 PLC 事件"
    assert [model.tur_state for model in sim.turbines.values()] == [PRODUCING] * 3
    assert (sim.grid_model.base_frequency_hz, sim.grid_model.base_voltage_v) == (
        spec.grid_frequency_nominal, spec.nominal_voltage)
    # 電壓的個體差與波動依額定電壓的比例：每個機型都在額定值的 ±1.5% 內（不縮放的話 690 V 的機型到 ±3.5%，
    # 健康機組就進電壓降載）
    assert 0.985 < min(volts) and max(volts) < 1.015, (preset, min(volts), max(volts))


# ── 2. 電網的額定值 ───────────────────────────────────────────────────────


def test_grid_nominal_follows_the_spec_and_everything_is_relative_to_it() -> None:
    grid = GridEnvironmentModel(seed=1)
    assert (grid.base_frequency_hz, grid.base_voltage_v) == (60.0, 3500.0)
    grid.set_profile("undervoltage")
    before = grid._rng.get_state()[1].copy()
    grid.set_nominal(50.0, 690.0)
    assert (grid._rng.get_state()[1] == before).all(), "換額定值不抽亂數"
    status = grid.get_status()
    assert (status["nominal_frequency_hz"], status["nominal_voltage_v"]) == (50.0, 690.0)
    # 作用中的具名 profile 依新的額定值重算
    assert status["override_frequency_hz"] == 50.0 and status["override_voltage_v"] == pytest.approx(690.0 * 0.91)
    assert abs(grid.get_voltage(T0) - 690.0 * 0.91) < 5.0
    grid.set_profile("auto")
    assert abs(grid.get_frequency(T0) - 50.0) < 0.2 and abs(grid.get_voltage(T0) - 690.0) < 690.0 * 0.01
    # 手動覆寫是使用者給的絕對值：換額定值不動它
    grid.set_override(frequency_hz=49.5, voltage_v=700.0)
    grid.set_nominal(60.0, 3500.0)
    assert (grid.get_status()["override_frequency_hz"], grid.get_status()["override_voltage_v"]) == (49.5, 700.0)
    # 同樣的額定值：什麼都不做（Z72 的風場）
    grid.set_profile("low_freq")
    grid.set_nominal(60.0, 3500.0)
    assert grid.get_status()["override_frequency_hz"] == pytest.approx(59.2)


def test_named_profiles_keep_their_z72_values_exactly() -> None:
    """profile 改成由「相對額定值的偏移 / 倍數」算：在 Z72 的 60 Hz / 3500 V 要和原本寫死的值逐位元相同。"""
    expected = {
        "nominal": (60.0, 3500.0), "low_freq": (60.0 - 0.8, 3500.0), "high_freq": (60.0 + 0.8, 3500.0),
        "undervoltage": (60.0, 3500.0 * 0.91), "overvoltage": (60.0, 3500.0 * 1.07),
        "weak_grid": (60.0 - 0.4, 3500.0 * 0.95),
    }
    assert set(GridEnvironmentModel._PROFILES) == set(expected)
    for name, values in expected.items():
        grid = GridEnvironmentModel(seed=1)
        grid.set_profile(name)
        status = grid.get_status()
        assert (status["override_frequency_hz"], status["override_voltage_v"]) == values, name


def test_changing_the_nominal_during_recovery_keeps_the_ramp() -> None:
    """recovery 的斜坡依額定值的比例算、起點不重設：換額定值之後接著同一條斜坡。"""
    grid = GridEnvironmentModel(seed=1)
    grid.set_profile("recovery")
    assert grid.get_voltage(T0) == pytest.approx(3500.0 * 0.90, rel=0.01)
    grid.set_nominal(50.0, 690.0)
    halfway = T0 + timedelta(seconds=60)
    assert grid.get_voltage(halfway) == pytest.approx(690.0 * 0.95, rel=0.01)
    assert grid.get_frequency(halfway) == pytest.approx(49.5, abs=0.15)
    assert grid.get_voltage(T0 + timedelta(seconds=300)) == pytest.approx(690.0, rel=0.01)


@pytest.mark.parametrize("preset", ["sg_8mw", "vestas_v90_3mw"])
def test_a_voltage_dip_trips_a_690_v_farm_like_a_z72_farm(preset: str) -> None:
    """風場事件以電網的額定值為基準（× 0.6）：690 V 的風場照樣欠壓跳機，不是因為「比 3500 V 低」。"""
    sim = WindFarmSimulator(turbine_count=2)
    sim.apply_turbine_spec(TURBINE_PRESETS[preset])
    sim.wind_model.set_override(wind_speed=12.0, wind_direction=180.0, ambient_temp=20.0)
    sim._bulk_running = True     # 批次路徑：事件覆寫由呼叫端管
    assert _drive(sim, hours=0.25)[0] == []
    grid = sim.grid_model
    grid.apply_event_override(None, grid.base_voltage_v * 0.6)
    events: List[Tuple[str, int]] = []
    for step in range(200, 240):
        sim._run_one_step(T0 + timedelta(seconds=step * DT), DT)
        for model in sim.turbines.values():
            events += [(e.kind, e.code) for e in model.plc.drain_events() if e.kind == "trip"]
    assert {code for _, code in events} & {481, 482}, events


# ── 3. update_spec 與建構 ─────────────────────────────────────────────────


@pytest.mark.parametrize("preset", OTHER_PRESETS)
def test_update_spec_carries_every_spec_dependent_sub_model(preset: str) -> None:
    """伺服器套用機型參數只走 ``update_spec``：依機型參數定的子模型都要跟著換，和直接用該機型建構的一樣。"""
    spec = TURBINE_PRESETS[preset]
    built = TurbinePhysicsModel(spec=spec, seed=3)
    changed = TurbinePhysicsModel(seed=3)
    changed.update_spec(spec)
    assert changed.electrical.spec.apparent_power_max_mva == built.electrical.spec.apparent_power_max_mva
    assert (changed.fatigue._rated_power_kw, changed.fatigue._rotor_diameter, changed.fatigue._rotor_area,
            changed.fatigue._hub_height) == (
        built.fatigue._rated_power_kw, built.fatigue._rotor_diameter, built.fatigue._rotor_area,
        built.fatigue._hub_height) == (spec.rated_power_kw, spec.rotor_diameter, built.fatigue._rotor_area,
                                       spec.hub_height)
    assert changed.vib_spectral._is_geared == built.vib_spectral._is_geared == (spec.gear_ratio > 1.0)
    assert (changed.vib_spectral._gear_mesh_amp > 0) == (spec.gear_ratio > 1.0)
    events = []
    for _ in range(int(1.5 * 3600 / DT)):
        changed.step(wind_speed=12.0, wind_direction=180.0, ambient_temp=30.0, dt=DT)
        events += [(e.kind, e.code) for e in changed.plc.drain_events() if e.kind != "info"]
    assert events == [] and changed.tur_state == PRODUCING


def test_reapplying_the_z72_spec_leaves_the_output_bit_identical() -> None:
    """Z72 的倍數都是 1.0、子模型只改數值不重建：重套同樣的規格（rebuild）前後，同一步的讀值逐位元相同。"""
    def run(reapply: bool) -> List[Dict[str, object]]:
        sim = WindFarmSimulator(turbine_count=2)
        if reapply:
            sim.apply_turbine_spec(TurbineSpec(), rebuild=True)
        rows: List[Dict[str, object]] = []
        for step in range(1, 241):
            rows.extend(sim._run_one_step(T0 + timedelta(seconds=step * DT), DT))
        return rows

    assert run(True) == run(False)
    assert TurbinePhysicsModel(seed=1)._volt_scale() == 1.0
    # 規格相同時不重套（還原出來的機組：update_spec 會重建 PLC 保護層、清掉鎖存）
    sim = WindFarmSimulator(turbine_count=2)
    plcs = [model.plc for model in sim.turbines.values()]
    sim.apply_turbine_spec(TurbineSpec())
    assert [model.plc for model in sim.turbines.values()] == plcs
    sim.apply_turbine_spec(TurbineSpec(), rebuild=True)
    assert all(model.plc is not old for model, old in zip(sim.turbines.values(), plcs))


def test_switching_a_direct_drive_turbine_to_geared_and_back() -> None:
    model = TurbinePhysicsModel(seed=5)
    state = model.vib_spectral._rng.get_state()[1].copy()
    model.update_spec(TURBINE_PRESETS["vestas_v90_3mw"])
    amp = model.vib_spectral._gear_mesh_amp
    assert 0.8 <= amp <= 1.25 and (model.vib_spectral._rng.get_state()[1] == state).all(), "不動這個模型的亂數"
    model.update_spec(TURBINE_PRESETS["vestas_v90_3mw"])
    assert model.vib_spectral._gear_mesh_amp == amp, "已經有齒輪箱：個體差不重抽"
    model.update_spec(TurbineSpec())
    assert model.vib_spectral._gear_mesh_amp == 0.0 and not model.vib_spectral._is_geared


# ── 4. 機型名稱、session、切換風場 ────────────────────────────────────────


def test_preset_name_is_recovered_from_the_stored_spec() -> None:
    for name, spec in TURBINE_PRESETS.items():
        assert preset_name_of(spec) == name
        stored = json.loads(json.dumps(spec.to_dict()))        # 風場存的是展開後的參數（JSON）
        assert preset_name_of(TurbineSpec.from_farm_dict(stored)) == name
        # PLC 設定值存進風場時不保留：執行期改了設定值，名稱在「剛改完」和「存過再載入」要一樣
        assert "gen_bearing_alarm" in Z72_PLC_SETPOINT_FIELDS
        tuned = TurbineSpec.from_dict({**spec.to_dict(), "gen_bearing_alarm": spec.gen_bearing_alarm - 5.0})
        assert tuned != spec
        assert preset_name_of(tuned) == name == preset_name_of(TurbineSpec.from_farm_dict(tuned.to_dict()))
    custom = TurbineSpec.from_dict({**TurbineSpec().to_dict(), "rated_power_kw": 2100.0})
    assert preset_name_of(custom) is None and session_model_name(custom) == "Custom"
    assert session_model_name(TurbineSpec()) == "Z72-2000-MV"
    assert session_model_name(TURBINE_PRESETS["sg_8mw"]) == "sg_8mw"


def test_switching_farms_applies_the_spec_before_the_loop_and_records_the_model(tmp_path: Path) -> None:
    registry = FarmRegistry(data_dir=tmp_path)
    registry.create_farm("z72", "Z72 farm", turbine_count=2)
    registry.create_farm("offshore", "8 MW farm", turbine_count=2, turbine_spec=TURBINE_PRESETS["sg_8mw"].to_dict())
    registry.set_active_farm("z72")
    broker = DataBroker(farm_registry=registry)
    broker.start(DataSourceConfig(mode=DataSourceMode.SIMULATION), run_loop=False)
    try:
        session = next(s for s in broker.storage.get_sessions() if s["id"] == broker._session_id)
        assert (session["model_name"], session["rated_power_kw"]) == ("Z72-2000-MV", 2000)
        assert broker.simulator.grid_model.base_voltage_v == 3500.0

        assert broker.switch_farm("offshore")
        sim = broker.simulator
        assert all(preset_name_of(model.spec) == "sg_8mw" for model in sim.turbines.values())
        assert (sim.grid_model.base_frequency_hz, sim.grid_model.base_voltage_v) == (50.0, 690.0)
        assert all(model.electrical.spec.apparent_power_max_mva == pytest.approx(9.2) for model in sim.turbines.values())
        session = next(s for s in broker.storage.get_sessions() if s["id"] == broker._session_id)
        assert (session["model_name"], session["rated_power_kw"]) == ("sg_8mw", 8000)

        # 建模擬器的其他路（改機組數量、重選模擬來源）沒有帶規格：一樣用這座風場存的，不會悄悄變回 Z72
        broker.switch_mode(DataSourceConfig(mode=DataSourceMode.SIMULATION), SimulationConfig(turbineCount=3),
                           run_loop=False)
        sim = broker.simulator
        assert len(sim.turbines) == 3 and all(preset_name_of(m.spec) == "sg_8mw" for m in sim.turbines.values())
        assert (sim.grid_model.base_frequency_hz, sim.grid_model.base_voltage_v) == (50.0, 690.0)
        session = next(s for s in broker.storage.get_sessions() if s["id"] == broker._session_id)
        assert session["model_name"] == "sg_8mw"
    finally:
        broker.stop()


def test_changing_the_spec_from_the_api_moves_the_grid_too(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    registry = FarmRegistry(data_dir=tmp_path)
    registry.create_farm("z72", "Z72 farm", turbine_count=2)
    registry.set_active_farm("z72")
    broker = DataBroker(farm_registry=registry)
    broker.start(DataSourceConfig(mode=DataSourceMode.SIMULATION), run_loop=False)
    monkeypatch.setattr(config_ep, "get_broker", lambda: broker)
    try:
        body = asyncio.run(config_ep.set_turbine_spec({"preset": "goldwind_2.5mw"}))
        assert body["spec"]["rated_power_kw"] == 2500
        status = asyncio.run(config_ep.get_grid_status())
        assert (status["nominal_frequency_hz"], status["nominal_voltage_v"]) == (50.0, 690.0)
        session = next(s for s in broker.storage.get_sessions() if s["id"] == body["session_id"])
        assert session["model_name"] == "goldwind_2.5mw"
        # 只改一個欄位（不是參數組）：自訂
        body = asyncio.run(config_ep.set_turbine_spec({"curtailment_kw": 1500}))
        session = next(s for s in broker.storage.get_sessions() if s["id"] == body["session_id"])
        assert session["model_name"] == "Custom"
    finally:
        broker.stop()


# ── 5. 即時模擬在跑時換規格 ───────────────────────────────────────────────


def test_a_spec_change_while_live_is_applied_at_the_next_step_boundary() -> None:
    """機組的額定電壓與電網的額定值要在同一步換：分開換的話，中間那一步機組會看到另一個機型的電網電壓。"""
    sim = WindFarmSimulator(turbine_count=2)
    sim.wind_model.set_override(wind_speed=12.0, wind_direction=180.0, ambient_temp=20.0)
    assert _drive(sim, hours=0.2)[0] == []
    sim._running = True                                   # 視同 Live 迴圈在跑（測試自己一步一步推）
    spec = TURBINE_PRESETS["goldwind_2.5mw"]
    sim.apply_turbine_spec(spec, rebuild=True)
    # 還沒到下一步：機組與電網都還是原本的
    assert all(preset_name_of(m.spec) == "z72_2mw" for m in sim.turbines.values())
    assert sim.grid_model.base_voltage_v == 3500.0
    events: List[Tuple[str, int]] = []
    for step in range(200, 500):
        sim._run_one_step(T0 + timedelta(seconds=step * DT), DT)
        for model in sim.turbines.values():
            assert model._grid_voltage_ref / model.spec.nominal_voltage == pytest.approx(1.0, abs=0.02)
            events += [(e.kind, e.code) for e in model.plc.drain_events() if e.kind == "trip"]
    assert all(preset_name_of(m.spec) == "goldwind_2.5mw" for m in sim.turbines.values())
    assert (sim.grid_model.base_frequency_hz, sim.grid_model.base_voltage_v) == (50.0, 690.0)
    assert not [code for _, code in events if code in (475, 481, 482, 489)], events
    assert sim._pending_spec is None
