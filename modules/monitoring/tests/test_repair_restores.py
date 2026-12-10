"""故障修好時補回耗掉的物理狀態（WMOM-20261210-13）。

長跑實測：變頻器冷卻故障（O 型環洩漏）把冷卻水漏到見底，工單完工只停止洩漏、沒有任何地方補水
（``CoolingSystem.refill_coolant`` 寫好了沒有人呼叫），流量停在額定的 5 %，機組每次重啟發電幾秒就再跳
439 / 021。現在故障從機組拿掉的那一步（不論哪一條清除路徑），引擎在物理之前呼叫
``TurbinePhysicsModel.restore_after_repair``，補回 ``REPAIR_RESTORES`` 列的東西。

1. 會漏冷卻水的故障一定列在 ``REPAIR_RESTORES``（新增漏液的故障忘了列會被擋）。
2. 補回不抽亂數、只補該補的。
3. 引擎：工單 / API 清單一故障、全部清除、情境開頭清故障都會補；沒漏液的故障清掉不動冷卻水；存檔在
   清除與下一步之間也一樣。
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

import pytest  # noqa: E402

from simulator.engine import WindFarmSimulator  # noqa: E402
from simulator.physics.fault_engine import FAULT_SCENARIOS  # noqa: E402
from simulator.physics.turbine_physics import REPAIR_RESTORES, TurbinePhysicsModel  # noqa: E402

T0 = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
LEAK = "converter_cooling_fault"
_RNG_NAMES = ("_rng", "_aux_rng", "_rtd_rng", "_ext_rng", "_grid_rng")


def _rng_states(model: TurbinePhysicsModel) -> Dict[str, object]:
    return {name: getattr(model, name).get_state() for name in _RNG_NAMES}


def _same_rng(a: Dict[str, object], b: Dict[str, object]) -> bool:
    for name in _RNG_NAMES:
        ka, kb = a[name], b[name]
        assert isinstance(ka, tuple) and isinstance(kb, tuple)
        if ka[0] != kb[0] or list(ka[1]) != list(kb[1]) or ka[2:] != kb[2:]:
            return False
    return True


# ── 1. 清單 ──────────────────────────────────────────────────────────────


def test_restore_list_names_real_scenarios() -> None:
    assert set(REPAIR_RESTORES) <= set(FAULT_SCENARIOS)
    assert all(items and set(items) <= {"coolant"} for items in REPAIR_RESTORES.values())


@pytest.mark.parametrize("scenario_id", sorted(FAULT_SCENARIOS))
def test_every_fault_that_leaks_coolant_is_refilled_on_repair(scenario_id: str) -> None:
    """會讓冷卻水一直漏的故障（滿嚴重度的 ``coolant_leak_lph`` > 0）修好時一定要補水。"""
    model = TurbinePhysicsModel(seed=3)
    model.active_faults = [{"scenario_id": scenario_id, "severity": 1.0, "instance_id": 1}]
    leaks = float(model._get_fault_physics()["coolant_leak_lph"]) > 0.0  # type: ignore[arg-type]  # 字典值是 float
    assert leaks == ("coolant" in REPAIR_RESTORES.get(scenario_id, ())), (
        f"{scenario_id}：漏液={leaks}，REPAIR_RESTORES={REPAIR_RESTORES.get(scenario_id)}")


# ── 2. 模型 ──────────────────────────────────────────────────────────────


def test_restore_refills_without_drawing_random_numbers() -> None:
    model = TurbinePhysicsModel(seed=11)
    for i in range(20):
        model.step(wind_speed=10.0, wind_direction=180.0, ambient_temp=15.0, dt=1.0)
    water = model.cooling.water_loop
    water._coolant_level_pct = 4.0
    before = _rng_states(model)
    assert model.restore_after_repair([LEAK]) == ["coolant"]
    assert water.coolant_level_pct == 100.0
    assert _same_rng(before, _rng_states(model)), "補水不得抽亂數（已校準的輸出不可變）"


def test_restore_ignores_faults_that_use_nothing_up() -> None:
    model = TurbinePhysicsModel(seed=11)
    water = model.cooling.water_loop
    water._coolant_level_pct = 40.0
    assert model.restore_after_repair(["bearing_wear", "converter_cooling_pump_wear", "no_such_fault"]) == []
    assert water.coolant_level_pct == 40.0


# ── 3. 引擎 ──────────────────────────────────────────────────────────────


def _sim() -> WindFarmSimulator:
    sim = WindFarmSimulator(turbine_count=3)
    sim._running = True
    sim.wind_model.set_override(wind_speed=10.0, wind_direction=180.0, ambient_temp=15.0)
    return sim


class _Clock:
    def __init__(self, sim: WindFarmSimulator) -> None:
        self.sim, self.i = sim, 0

    def step(self, n: int = 1) -> List[Dict]:
        out: List[Dict] = []
        for _ in range(n):
            self.i += 1
            out = self.sim._run_one_step(T0 + timedelta(seconds=self.i), 1.0)
        return out


def _leaking(sim: WindFarmSimulator, clock: _Clock, tid: str = "WT002") -> None:
    """注入冷卻故障、跑一下，冷卻水設成漏了好幾個小時的樣子。"""
    clock.step(30)
    assert sim.fault_engine.inject(LEAK, tid, severity_rate=0.0, initial_severity=1.0)
    clock.step(5)
    sim.turbines[tid].cooling.water_loop._coolant_level_pct = 12.0
    clock.step(1)


def _level(sim: WindFarmSimulator, tid: str = "WT002") -> float:
    return sim.turbines[tid].cooling.water_loop.coolant_level_pct


def test_clearing_one_fault_refills_on_the_next_step() -> None:
    """工單完工（``OmLoop._finish``）與 ``/api/faults/clear`` 帶機組都是 ``fault_engine.clear(機組, 情境)``。"""
    sim = _sim()
    clock = _Clock(sim)
    _leaking(sim, clock)
    low = _level(sim)
    assert low < 12.0
    clock.step(30)
    assert _level(sim) < low, "故障還在：繼續漏"
    sim.fault_engine.clear(turbine_id="WT002", scenario_id=LEAK)
    clock.step(1)
    assert _level(sim) == 100.0
    assert _level(sim, "WT001") == 100.0 and _level(sim, "WT003") == 100.0
    clock.step(60)
    assert _level(sim) == 100.0, "修好之後不再漏"


def test_clearing_everything_and_a_clean_scenario_start_refill_too() -> None:
    sim = _sim()
    clock = _Clock(sim)
    _leaking(sim, clock)
    sim.fault_engine.clear()          # /api/faults/clear 不帶機組
    clock.step(1)
    assert _level(sim) == 100.0

    _leaking(sim, clock, "WT003")
    sim.start_clean_scenario()        # 命名情境 / 測試計畫的開頭
    clock.step(1)
    assert _level(sim, "WT003") == 100.0


def test_clearing_a_fault_that_leaks_nothing_leaves_the_coolant_alone() -> None:
    sim = _sim()
    clock = _Clock(sim)
    clock.step(30)
    model = sim.turbines["WT001"]
    model.cooling.water_loop._coolant_level_pct = 60.0
    assert sim.fault_engine.inject("bearing_wear", "WT001", severity_rate=0.0, initial_severity=0.5)
    clock.step(10)
    sim.fault_engine.clear(turbine_id="WT001", scenario_id="bearing_wear")
    clock.step(5)
    assert _level(sim, "WT001") == 60.0


def test_a_checkpoint_between_the_repair_and_the_next_step_still_refills() -> None:
    """上一步給機組的故障清單跟著狀態存檔：存檔撞在清除與下一步之間，續跑時一樣會補。"""
    sim = _sim()
    clock = _Clock(sim)
    _leaking(sim, clock)
    sim.fault_engine.clear(turbine_id="WT002", scenario_id=LEAK)
    blob = sim.checkpoint_state()
    resumed = _sim()
    resumed.restore_state(blob)
    resumed_clock = _Clock(resumed)
    resumed_clock.i = clock.i
    resumed_clock.step(1)
    assert _level(resumed) == 100.0
