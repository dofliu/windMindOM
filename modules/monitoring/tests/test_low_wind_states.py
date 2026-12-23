"""低風速時的運轉狀態（WMOM-20261207-03）。

手冊（docs/__Z72UserManual.pdf）的起停順序：

- §6.8.1.1（p.39–40）：STANDBY＝跳機都已清除，和風速無關；進 START PRODUCTION 要「Wind speed OK」。
- p.61–62：轉子轉不到 3.5 rpm（風 < 4 m/s）時「葉片留在起動位置，等風大到可以起動」；起動完成後
  「一直運轉到操作員停機或跳機」——沒有因為風小而停機的路。

以前的模擬器風速一低於切入就從 STANDBY 退回 SHUTDOWN、一高於切入又進 STANDBY，風在切入附近時每 1–2 秒
換一次狀態（2026-12-07 長跑：一分鐘 13 次）；發電中風小時跑整套正常停機（6 → 9 → 1）。現在：

1. STANDBY 風小時在原地等，不退回 SHUTDOWN
2. PRE-PRODUCTION / START PRODUCTION 風小時在原地等（葉片在起動位置 30°），不停機
3. 發電中風小時回到 START PRODUCTION 等風（6 → 5），不跑正常停機；狀態轉換帶停機原因 ``below_cut_in``
4. 風夠時的起動順序不變（1 → 2 → 4 → 5 → 6）；操作員停機照樣停在 SHUTDOWN
5. 風場引擎在批次子步（dt 5 s）、風況有紊流時，切入附近的狀態轉換次數不會再暴增
6. 等風的機組（``waiting_for_wind``）在風場總覽算待機，不算運轉中；``WTUR_TurSt`` 照舊是 4 / 5
"""

from __future__ import annotations

import math
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, List, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

import pytest

from server.data_broker import DataBroker, _sim_output_to_reading
from server.models import TurbineStatus
from server.scenario_pack import pack_event, stop_reason
from simulator.engine import WindFarmSimulator
from simulator.physics.turbine_physics import TurbinePhysicsModel

SHUTDOWN, STANDBY, PRE_PRODUCTION, START_PRODUCTION, PRODUCING, NORMAL_STOP = 1, 2, 4, 5, 6, 9
LOW_WIND = 2.0      # 低於切入（3 m/s）
GOOD_WIND = 6.0
T0 = datetime(2026, 3, 1, tzinfo=timezone.utc)


def _step(model: TurbinePhysicsModel, wind: float) -> None:
    model.step(wind_speed=wind, wind_direction=180.0, ambient_temp=20.0, dt=1.0)


def _run(model: TurbinePhysicsModel, wind: Callable[[int], float], seconds: int) -> List[Tuple[int, int]]:
    """跑 ``seconds`` 秒（dt 1 s），回傳依序發生的狀態轉換。"""
    transitions: List[Tuple[int, int]] = []
    prev = model.tur_state
    for i in range(seconds):
        _step(model, wind(i))
        if model.tur_state != prev:
            transitions.append((prev, model.tur_state))
            prev = model.tur_state
    return transitions


def _run_until(model: TurbinePhysicsModel, wind: float, state: int, limit_s: int = 600) -> None:
    for _ in range(limit_s):
        _step(model, wind)
        if model.tur_state == state:
            return
    raise AssertionError(f"前置條件：{limit_s} 秒內應進到狀態 {state}（現在 {model.tur_state}）")


def _non_info_events(model: TurbinePhysicsModel) -> list:
    return [e for e in model.plc.drain_events() if e.kind != "info"]


def test_standby_waits_for_wind_instead_of_returning_to_shutdown() -> None:
    """風在切入附近快速擺動（3.0 ± 0.5 m/s，8 秒一個週期）：進 STANDBY 一次之後就在那裡等。

    以前每次風速低於切入就退回 SHUTDOWN，這段 1 小時會有上千次 1 ↔ 2。"""
    model = TurbinePhysicsModel(seed=7)
    assert _run(model, lambda i: LOW_WIND, 60) == []           # 風一直低於切入：停在 SHUTDOWN
    assert model.tur_state == SHUTDOWN

    # 最高 3.5 m/s，到不了起動要的「切入＋0.6 m/s 持續 10 秒」，所以一直在 STANDBY 等
    transitions = _run(model, lambda i: 3.0 + 0.5 * math.sin(2 * math.pi * i / 8.0), 3600)
    assert transitions == [(SHUTDOWN, STANDBY)]
    assert _non_info_events(model) == []

    # 風一直很小也一樣在 STANDBY 等
    assert _run(model, lambda i: LOW_WIND, 1800) == []
    assert model.tur_state == STANDBY

    # 風來了照常起動
    _run_until(model, GOOD_WIND, PRODUCING)


def test_low_wind_in_pre_production_waits_there() -> None:
    """PRE-PRODUCTION 時風變小：在原地等（進 START PRODUCTION 要風速 OK），不停機；風來了接著起動。"""
    model = TurbinePhysicsModel(seed=11)
    _run_until(model, GOOD_WIND, PRE_PRODUCTION)
    assert not model.waiting_for_wind                  # 風夠時的起動不算等風
    assert _run(model, lambda i: LOW_WIND, 600) == []
    assert model.tur_state == PRE_PRODUCTION
    assert model.get_control_status()["stop_mode"] is None
    assert model.waiting_for_wind

    transitions = _run(model, lambda i: GOOD_WIND, 600)
    assert transitions[:2] == [(PRE_PRODUCTION, START_PRODUCTION), (START_PRODUCTION, PRODUCING)]
    assert _non_info_events(model) == []


def test_low_wind_in_start_production_keeps_blades_at_startup_position() -> None:
    """START PRODUCTION 時風變小：葉片留在起動位置（30°）等風（手冊 p.61–62），不停機。"""
    model = TurbinePhysicsModel(seed=3)
    # 機艙先對準風：差 90° 時 PRE-PRODUCTION 會先對風約 3 分鐘（WMOM-20261220-01），這段期間轉子已經被風
    # 帶著轉，一進 START PRODUCTION 就很快併網，等不到「起動到一半」
    model.yaw.yaw_angle = 180.0
    _run_until(model, GOOD_WIND, START_PRODUCTION)
    for _ in range(10):                     # 起動到一半（葉片已經往工作位置走）
        _step(model, GOOD_WIND)
    assert model.tur_state == START_PRODUCTION

    assert _run(model, lambda i: LOW_WIND, 1800) == []
    assert model.tur_state == START_PRODUCTION
    assert abs(model.pitch_angle - model.spec.pitch_startup) < 1.0
    assert model.rotor_speed < 3.5          # 風太小，轉不到葉片可以往工作位置走的轉速

    _run_until(model, GOOD_WIND, PRODUCING)
    assert _non_info_events(model) == []


def test_low_wind_in_production_returns_to_start_production_not_normal_stop() -> None:
    """發電中風變小：回到 START PRODUCTION 等風（6 → 5），不跑正常停機；停機原因是 ``below_cut_in``。"""
    model = TurbinePhysicsModel(seed=5)
    _run_until(model, GOOD_WIND, PRODUCING)
    for _ in range(300):
        _step(model, GOOD_WIND)
    assert model.tur_state == PRODUCING

    transitions = _run(model, lambda i: LOW_WIND, 1800)
    assert transitions == [(PRODUCING, START_PRODUCTION)]
    cause = model.get_control_status()["shutdown_cause"]
    assert cause == "below_cut_in"
    assert stop_reason(cause) == "low_wind"
    assert model.rotor_speed < 3.5
    assert abs(model.pitch_angle - model.spec.pitch_startup) < 1.0
    assert model.waiting_for_wind
    assert _non_info_events(model) == []

    _run_until(model, GOOD_WIND, PRODUCING)
    assert not model.waiting_for_wind


def test_wind_just_above_cut_in_keeps_waiting_at_the_startup_position() -> None:
    """風回到切入附近（3.1 m/s）但轉子轉不到併網轉速：留在 START PRODUCTION 等風（手冊 p.62），一直算等風，
    不會因為瞬間風速 ≥ 切入就變成「運轉中」；風再大一點就併網、不再算等風。"""
    model = TurbinePhysicsModel(seed=5)
    _run_until(model, GOOD_WIND, PRODUCING)
    _run(model, lambda i: LOW_WIND, 120)
    assert model.tur_state == START_PRODUCTION

    waiting = []
    for _ in range(1800):
        _step(model, 3.1)
        waiting.append(model.waiting_for_wind)
    assert model.tur_state == START_PRODUCTION
    assert model.rotor_speed < 6.0                       # 直驅：轉子 6 rpm 才併網
    assert all(waiting)

    _run_until(model, GOOD_WIND, PRODUCING)
    assert not model.waiting_for_wind
    assert _non_info_events(model) == []


def test_production_paused_transition_is_recorded_as_a_state_change() -> None:
    """6 → 5 記成「等風」的狀態轉換（不是起動），給外部的事件照樣是 ``state_change``、沒有停機原因。"""
    fields = DataBroker._state_transition_fields("WT001", PRODUCING, START_PRODUCTION, "below_cut_in")
    assert fields is not None
    assert fields["event_type"] == "state"
    assert fields["title"] == "Production paused: waiting for wind"
    # 從別的狀態進 START PRODUCTION 仍是起動
    start = DataBroker._state_transition_fields("WT001", PRE_PRODUCTION, START_PRODUCTION, None)
    assert start is not None and start["title"] == "Startup / restart transition"

    packed = pack_event({"timestamp": "2026-12-20T00:00:00.000000+00:00", "turbine_id": "WT001",
                         "source": "simulator", "payload": fields["payload"]})
    assert packed is not None
    assert (packed["event_type"], packed["from_state"], packed["to_state"]) == (
        "state_change", PRODUCING, START_PRODUCTION)
    assert packed["stop_reason"] is None    # 只有停機狀態（7、9）帶停機原因，和以前一樣


def test_start_up_at_normal_wind_is_unchanged() -> None:
    """風夠時的起動順序照舊：1 → 2 → 4 → 5 → 6，之後一直發電。"""
    model = TurbinePhysicsModel(seed=9)
    transitions = _run(model, lambda i: 8.0, 3600)
    assert transitions == [(SHUTDOWN, STANDBY), (STANDBY, PRE_PRODUCTION),
                           (PRE_PRODUCTION, START_PRODUCTION), (START_PRODUCTION, PRODUCING)]
    assert _non_info_events(model) == []


@pytest.mark.parametrize("hold", ["operator_stop", "service_mode"])
def test_holding_a_turbine_while_it_waits_for_wind_still_ends_in_shutdown(hold: str) -> None:
    """在 START PRODUCTION 等風時操作員停機 / 進維修模式：照樣跑正常停機、停在 SHUTDOWN 不動（停機狀態守則）。"""
    model = TurbinePhysicsModel(seed=13)
    _run_until(model, GOOD_WIND, PRODUCING)
    _run(model, lambda i: LOW_WIND, 120)
    assert model.tur_state == START_PRODUCTION and model.waiting_for_wind

    if hold == "operator_stop":
        model.cmd_stop()
    else:
        model.cmd_service(True)
    transitions = _run(model, lambda i: GOOD_WIND, 1800)
    assert transitions == [(START_PRODUCTION, NORMAL_STOP), (NORMAL_STOP, SHUTDOWN)]
    assert model.get_control_status()["shutdown_cause"] == "operator"
    assert not model.waiting_for_wind


def test_farm_near_cut_in_at_batch_substep_does_not_flap() -> None:
    """風場引擎、批次子步 dt 5 s、平均 3 m/s 的自動紊流：狀態轉換每台每小時不到 15 次、沒有 2 → 1、沒有正常停機。

    改之前同樣的設定每台每小時約 45 次（1 ↔ 2 約 33 次），另有兩次多的正常停機再起動；改之後約 7 次（含一開始的起動），其餘都是 5 ↔ 6。"""
    dt = 5.0
    hours = 2.0
    t0 = T0
    sim = WindFarmSimulator(turbine_count=3)
    sim.wind_model.set_override(wind_speed=3.0, wind_direction=180.0, ambient_temp=15.0)
    prev = {tid: m.tur_state for tid, m in sim.turbines.items()}
    pairs: Counter = Counter()
    for i in range(int(hours * 3600 / dt)):
        sim._run_one_step(t0 + timedelta(seconds=i * dt), dt)
        for tid, model in sim.turbines.items():
            if model.tur_state != prev[tid]:
                pairs[(prev[tid], model.tur_state)] += 1
                prev[tid] = model.tur_state
    per_turbine_hour = sum(pairs.values()) / (len(sim.turbines) * hours)
    assert per_turbine_hour < 15, pairs
    assert pairs[(STANDBY, SHUTDOWN)] == 0, pairs
    assert pairs[(PRODUCING, NORMAL_STOP)] == 0, pairs
    assert pairs[(PRODUCING, START_PRODUCTION)] > 0, pairs   # 風況真的有掉到切入以下
    for model in sim.turbines.values():
        assert _non_info_events(model) == []


def test_a_turbine_waiting_for_wind_counts_as_idle_in_the_farm_overview() -> None:
    """等風（START PRODUCTION、風太小）的機組：``WTUR_TurSt`` 是 5，但風場總覽算待機、不算運轉中（不發電）；
    真的在起動時（風夠）照舊算運轉中。"""
    t0 = T0
    sim = WindFarmSimulator(turbine_count=1)
    model = sim.turbines["WT001"]
    sim.wind_model.set_override(wind_speed=7.0, wind_direction=180.0, ambient_temp=15.0)
    step = 0
    starting_seen = False
    while model.tur_state != PRODUCING:
        output = sim._run_one_step(t0 + timedelta(seconds=step), 1.0)[0]
        if model.tur_state in (PRE_PRODUCTION, START_PRODUCTION):
            starting_seen = True
            assert output["operational_state"] == "STARTING"
            assert _sim_output_to_reading(output).status == TurbineStatus.OPERATING
        step += 1
        assert step < 900, "前置條件：機組應在 15 分鐘內併網發電"
    assert starting_seen

    sim.wind_model.set_override(wind_speed=1.0, wind_direction=180.0, ambient_temp=15.0)
    for _ in range(600):
        output = sim._run_one_step(t0 + timedelta(seconds=step), 1.0)[0]
        step += 1
    assert model.tur_state == START_PRODUCTION and model.waiting_for_wind
    assert output["scada"]["WTUR_TurSt"] == START_PRODUCTION
    assert output["operational_state"] == "IDLE"
    assert _sim_output_to_reading(output).status == TurbineStatus.IDLE

    # 狀態存檔還原之後旗標照樣在（Live 續跑用 pickle）
    import pickle
    restored = pickle.loads(pickle.dumps(model))
    assert restored.waiting_for_wind
    model.reset()
    assert not model.waiting_for_wind


def test_farm_near_cut_in_at_the_live_step_does_not_flap() -> None:
    """Live 的步長（dt 1 s）、平均 3.5 m/s 的自動紊流：6 → 5 看的是瞬間風速（和以前 6 → 9 同一個條件），一陣低於
    切入 − 0.3 m/s 的風就停止發電——確認這樣的來回在 Live 步長下也不多，而且沒有 2 → 1、沒有正常停機。

    改之前同樣的設定每台每小時約 14 次（1 ↔ 2 約 7 次，另有正常停機再起動），改之後約 5 次（含一開始的起動）。"""
    hours = 1.0
    sim = WindFarmSimulator(turbine_count=3)
    sim.wind_model.set_override(wind_speed=3.5, wind_direction=180.0, ambient_temp=15.0)
    prev = {tid: m.tur_state for tid, m in sim.turbines.items()}
    pairs: Counter = Counter()
    for i in range(int(hours * 3600)):
        sim._run_one_step(T0 + timedelta(seconds=i), 1.0)
        for tid, model in sim.turbines.items():
            if model.tur_state != prev[tid]:
                pairs[(prev[tid], model.tur_state)] += 1
                prev[tid] = model.tur_state
    assert sum(pairs.values()) / (len(sim.turbines) * hours) < 10, pairs
    assert pairs[(STANDBY, SHUTDOWN)] == 0, pairs
    assert pairs[(PRODUCING, NORMAL_STOP)] == 0, pairs
    for model in sim.turbines.values():
        assert _non_info_events(model) == []
