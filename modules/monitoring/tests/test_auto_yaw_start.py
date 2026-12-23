"""自動偏航從 PRE-PRODUCTION 起就開（WMOM-20261220-01）。

手冊（docs/__Z72UserManual.pdf）：

- §6.8.1.1（p.39–40）：PRE-PRODUCTION「the yaw control is switched to AUTO YAW」；進 START PRODUCTION 要
  「Auto yaw active」「Yaw angle OK」。p.61：「When the rotor is aligned upwind, the Start Production state
  is entered」。
- p.46「Yaw auto」：開始對風要 5 秒平均風速 ≥ 3.5 m/s、60 秒平均 ≥ 3.0 m/s、偏差（延遲過的風向標）超出
  ±15°；偏差在 ±2° 內停（Appendix D：SDVw5sWndVnEn 3.5、SDVw60sWndVnEn 3）。

以前只在發電（6）時偏航：起動時機艙沒對準也照樣併網，偏差要等發電 60 秒後才開始修；DEC-20261220-01 之後
風小時在 START PRODUCTION 等，等的時候風向轉了也不動。現在：

1. PRE-PRODUCTION / START PRODUCTION / PRODUCTION 都是自動偏航
2. 偏差超出死區時 PRE-PRODUCTION 先對風、對準了才進 START PRODUCTION；偏差在死區內的起動和以前一樣快
3. 風速不夠（5 秒平均 < 3.5 m/s 或 60 秒平均 < 3.0 m/s）時不開始轉；已經在轉的轉到對準為止；卡在
   PRE-PRODUCTION 等風夠開始轉也算等風（風場總覽算待機）
4. 還沒起動（SHUTDOWN / STANDBY）時不偏航
5. 批次子步（dt 5 s）一樣：起動時先對風、健康機組沒有 PLC 事件
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, List, Tuple

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

from simulator.engine import WindFarmSimulator
from simulator.physics.turbine_physics import TurbinePhysicsModel
from simulator.physics.yaw_model import YawModel

SHUTDOWN, STANDBY, PRE_PRODUCTION, START_PRODUCTION, PRODUCING, NORMAL_STOP = 1, 2, 4, 5, 6, 9
NACELLE = 270.0        # 機組建構時的機艙方向（YawModel 的預設）
GOOD_WIND = 6.0
LOW_WIND = 2.0
T0 = datetime(2026, 3, 1, tzinfo=timezone.utc)


def _err(direction: float, model: TurbinePhysicsModel) -> float:
    d = (direction - model.yaw.yaw_angle) % 360
    return d - 360 if d > 180 else d


def _step(model: TurbinePhysicsModel, wind: float, direction: float) -> None:
    model.step(wind_speed=wind, wind_direction=direction, ambient_temp=20.0, dt=1.0)


def _run(model: TurbinePhysicsModel, wind: Callable[[int], float], direction: float,
         seconds: int) -> List[Tuple[int, int, int, float]]:
    """跑 ``seconds`` 秒（dt 1 s），回傳狀態轉換（第幾秒、前、後、當下的偏差）。"""
    out: List[Tuple[int, int, int, float]] = []
    prev = model.tur_state
    for i in range(seconds):
        _step(model, wind(i), direction)
        if model.tur_state != prev:
            out.append((i, prev, model.tur_state, _err(direction, model)))
            prev = model.tur_state
    return out


def _non_info_events(model: TurbinePhysicsModel) -> list:
    return [e for e in model.plc.drain_events() if e.kind != "info"]


def test_pre_production_aligns_before_start_production() -> None:
    """風向和機艙差 90°：在 PRE-PRODUCTION 先對風，對準了才進 START PRODUCTION，併網時已經對準。

    以前約 14 秒就併網、偏 90° 發電，發電 60 秒後才開始轉。"""
    model = TurbinePhysicsModel(seed=3)
    direction = (NACELLE + 90.0) % 360
    transitions = _run(model, lambda i: GOOD_WIND, direction, 900)
    states = [(a, b) for _, a, b, _ in transitions]
    assert states == [(SHUTDOWN, STANDBY), (STANDBY, PRE_PRODUCTION), (PRE_PRODUCTION, START_PRODUCTION),
                      (START_PRODUCTION, PRODUCING)]
    t4 = transitions[1][0]
    t5, _, _, err_at_5 = transitions[2]
    _, _, _, err_at_6 = transitions[3]
    # 延時（延遲過的風向標）60 s＋轉 90°（最快 0.9°/s）——等了一段才進 START PRODUCTION
    assert t5 - t4 >= 60 + 90 / 0.9
    # 偏航模型進死區 30 秒後就停（post_hold_time，從進 ±15° 算起；發電中也一樣），停的時候約差 4°
    assert abs(err_at_5) <= 5.0
    assert abs(err_at_6) <= 5.0
    assert _non_info_events(model) == []                      # 對風的時間在偏航逾時（223）之內


def test_start_up_inside_the_dead_band_is_as_fast_as_before() -> None:
    """偏差在死區內（10°）：「Yaw angle OK」一開始就成立，PRE-PRODUCTION 照舊 3 秒就進 START PRODUCTION。"""
    model = TurbinePhysicsModel(seed=3)
    direction = NACELLE + 10.0
    transitions = _run(model, lambda i: GOOD_WIND, direction, 300)
    t4 = next(i for i, _, b, _ in transitions if b == PRE_PRODUCTION)
    t5 = next(i for i, _, b, _ in transitions if b == START_PRODUCTION)
    assert t5 - t4 == 3
    assert any(b == PRODUCING for _, _, b, _ in transitions)
    assert model.yaw.yaw_angle == NACELLE                     # 死區內不轉


def test_waiting_for_wind_does_not_start_yawing_until_the_wind_is_enough() -> None:
    """等風（START PRODUCTION）時風向轉了 60°：風小（2 m/s）與剛過切入（3.2 m/s，5 秒平均 < 3.5）時不開始轉；
    風來了 5 秒平均一過 3.5 m/s 就轉——延時在等風時已經累積，不用再等 60 秒。"""
    model = TurbinePhysicsModel(seed=5)
    _run(model, lambda i: GOOD_WIND, NACELLE, 300)
    assert model.tur_state == PRODUCING
    _run(model, lambda i: LOW_WIND, NACELLE, 60)
    assert model.tur_state == START_PRODUCTION and model.waiting_for_wind

    veered = (NACELLE + 60.0) % 360
    _run(model, lambda i: LOW_WIND, veered, 600)
    assert model.yaw.yaw_angle == NACELLE                     # 風太小：不開始轉
    _run(model, lambda i: 3.2, veered, 600)
    assert model.yaw.yaw_angle == NACELLE                     # 過了切入但 5 秒平均還不到 3.5 m/s

    moved_at = None
    for i in range(120):
        _step(model, GOOD_WIND, veered)
        if model.yaw.yaw_angle != NACELLE:
            moved_at = i
            break
    assert moved_at is not None and moved_at <= 10
    assert _non_info_events(model) == []


def test_pre_production_blocked_by_wind_too_low_to_yaw_counts_as_waiting_for_wind() -> None:
    """進了 PRE-PRODUCTION、偏差 90°，風降到 3.2 m/s（過切入、5 秒平均 < 3.5）：要對風但不能開始轉，停在
    PRE-PRODUCTION——這也是等風（風場總覽算待機），不是一直在起動；風來了就對風、起動，併網時清掉。"""
    model = TurbinePhysicsModel(seed=4)
    direction = (NACELLE + 90.0) % 360
    for _ in range(600):
        _step(model, GOOD_WIND, direction)
        if model.tur_state == PRE_PRODUCTION:
            break
    assert model.tur_state == PRE_PRODUCTION and not model.waiting_for_wind

    _run(model, lambda i: 3.2, direction, 600)
    assert model.tur_state == PRE_PRODUCTION
    assert model.yaw.yaw_angle == NACELLE                     # 風不夠開始轉
    assert model.waiting_for_wind

    transitions = _run(model, lambda i: GOOD_WIND, direction, 600)
    assert [(a, b) for _, a, b, _ in transitions] == [(PRE_PRODUCTION, START_PRODUCTION),
                                                      (START_PRODUCTION, PRODUCING)]
    assert abs(transitions[0][3]) <= 5.0                      # 對準了才進 START PRODUCTION
    assert not model.waiting_for_wind                         # 併網時清
    assert _non_info_events(model) == []


def test_unwinding_in_pre_production_is_not_waiting_for_wind() -> None:
    """在 PRE-PRODUCTION 解纜（不看風速、機艙在轉）：風在 3.2 m/s 也不算等風；解完、風來了照樣對風起動。"""
    model = TurbinePhysicsModel(seed=6)
    direction = NACELLE + 5.0                                 # 死區內：起動不必對風，只看解纜
    for _ in range(600):
        _step(model, GOOD_WIND, direction)
        if model.tur_state == PRE_PRODUCTION:
            break
    assert model.tur_state == PRE_PRODUCTION
    model.yaw.cable_windup = 2.5                              # 超過 2 圈：下一步開始解纜

    _step(model, 3.2, direction)
    assert model.yaw.is_unwinding
    while model.yaw.is_unwinding:
        _step(model, 3.2, direction)
        assert model.tur_state == PRE_PRODUCTION              # 機艙在轉，「Yaw angle OK」不成立
        assert not model.waiting_for_wind
    assert abs(model.yaw.cable_windup) < 0.3

    transitions = _run(model, lambda i: GOOD_WIND, direction, 900)
    assert [(a, b) for _, a, b, _ in transitions] == [(PRE_PRODUCTION, START_PRODUCTION),
                                                      (START_PRODUCTION, PRODUCING)]
    assert _non_info_events(model) == []


def test_operator_stop_while_aligning_then_start_aligns_again() -> None:
    """PRE-PRODUCTION 對風到一半操作員停機：照樣正常停機、機艙停在原地；再下起動命令，重新對風、對準了才起動。"""
    model = TurbinePhysicsModel(seed=7)
    direction = (NACELLE + 90.0) % 360
    for _ in range(900):
        _step(model, GOOD_WIND, direction)
        if model.tur_state == PRE_PRODUCTION and model.yaw.is_yawing and abs(_err(direction, model)) < 60.0:
            break
    assert model.tur_state == PRE_PRODUCTION and model.yaw.is_yawing

    model.cmd_stop()
    transitions = _run(model, lambda i: GOOD_WIND, direction, 120)
    assert [(a, b) for _, a, b, _ in transitions] == [(PRE_PRODUCTION, NORMAL_STOP), (NORMAL_STOP, SHUTDOWN)]
    parked = model.yaw.yaw_angle
    _run(model, lambda i: GOOD_WIND, direction, 300)
    assert model.tur_state == SHUTDOWN and model.yaw.yaw_angle == parked   # 停機時不對風
    assert abs(_err(direction, model)) > model.yaw.dead_band

    model.cmd_start()                                         # 操作員起動：SHUTDOWN 直接進 PRE-PRODUCTION
    transitions = _run(model, lambda i: GOOD_WIND, direction, 900)
    assert [(a, b) for _, a, b, _ in transitions] == [(SHUTDOWN, PRE_PRODUCTION),
                                                      (PRE_PRODUCTION, START_PRODUCTION),
                                                      (START_PRODUCTION, PRODUCING)]
    t4, t5 = transitions[0][0], transitions[1][0]
    assert t5 - t4 >= 60                                      # 延時重新算
    assert abs(transitions[1][3]) <= 5.0
    assert _non_info_events(model) == []                      # 偏航逾時（223）跟著停機重來


@pytest.mark.parametrize("dt", [1.0, 5.0])
@pytest.mark.parametrize("offset", [90.0, 180.0])
@pytest.mark.parametrize("wind", [12.0, 18.0])
def test_strong_wind_start_up_far_off_the_wind(wind: float, offset: float, dt: float) -> None:
    """額定以上的風、機艙偏 90° / 180°：PRE-PRODUCTION 對風的幾分鐘轉子不轉起來（葉片還在 76°、機艙沒對準），
    對準後照常起動；沒有 PLC 事件、不超速。轉速模型不看葉片角度，不擋的話轉子在 4 就空轉到額定轉速。"""
    sim = WindFarmSimulator(turbine_count=2)
    direction = (NACELLE + offset) % 360
    sim.wind_model.set_override(wind_speed=wind, wind_direction=direction, ambient_temp=15.0)
    max_in_4 = {tid: 0.0 for tid in sim.turbines}
    max_rpm = {tid: 0.0 for tid in sim.turbines}
    first_6 = {}
    for i in range(int(900 / dt)):
        sim._run_one_step(T0 + timedelta(seconds=i * dt), dt)
        for tid, m in sim.turbines.items():
            max_rpm[tid] = max(max_rpm[tid], m.rotor_speed)
            if m.tur_state == PRE_PRODUCTION:
                max_in_4[tid] = max(max_in_4[tid], m.rotor_speed)
            if m.tur_state == PRODUCING and tid not in first_6:
                first_6[tid] = i * dt
    assert set(first_6) == set(sim.turbines)
    for tid, m in sim.turbines.items():
        assert first_6[tid] >= 60 + offset / 0.9, tid         # 先對風
        assert max_in_4[tid] < 0.5, (tid, max_in_4[tid])
        assert max_rpm[tid] < m.spec.overspeed_software_rpm, (tid, max_rpm[tid])
        assert [e for e in m.plc.drain_events() if e.kind != "info"] == []


def test_yawing_in_progress_finishes_when_the_wind_drops() -> None:
    """已經在轉的不因風變小而停（手冊的停止條件只有對準）：和風一直夠的那一份逐步相同。"""
    dropped = YawModel(seed=1)
    steady = YawModel(seed=1)
    dropped.yaw_angle = steady.yaw_angle = 0.0
    for _ in range(70):
        dropped.step(40.0, auto_yaw=True, dt=1.0, wind_ok=True)
        steady.step(40.0, auto_yaw=True, dt=1.0, wind_ok=True)
    assert dropped.yaw_angle > 0.0                            # 已經開始轉
    for _ in range(300):
        assert (dropped.step(40.0, auto_yaw=True, dt=1.0, wind_ok=False)
                == steady.step(40.0, auto_yaw=True, dt=1.0, wind_ok=True))
    assert abs(40.0 - dropped.yaw_angle) <= dropped.dead_band
    assert dropped.angle_ok


def test_yaw_model_does_not_start_without_enough_wind() -> None:
    """``wind_ok=False``：偏差再大、延時再久都不開始轉；煞車壓力照樣每步抽一次雜訊（亂數序列不變）。"""
    a = YawModel(seed=9)
    b = YawModel(seed=9)
    a.yaw_angle = b.yaw_angle = 0.0
    for _ in range(300):
        out_a = a.step(90.0, auto_yaw=True, dt=1.0, wind_ok=False)
        b.step(90.0, auto_yaw=False, dt=1.0)
    assert a.yaw_angle == 0.0 and out_a["is_yawing"] == 0.0
    assert not a.angle_ok
    assert a._rng.randint(1 << 30) == b._rng.randint(1 << 30)  # 兩條路抽的亂數一樣多


def test_no_auto_yaw_before_start() -> None:
    """SHUTDOWN / STANDBY 不偏航（START 命令之後才是自動偏航）。"""
    model = TurbinePhysicsModel(seed=8)
    off = (NACELLE + 90.0) % 360
    _run(model, lambda i: LOW_WIND, off, 600)
    assert model.tur_state == SHUTDOWN
    # 3.4 m/s：過了切入、進 STANDBY，但到不了起動要的「切入＋0.6 m/s 持續 10 秒」
    _run(model, lambda i: 3.4, off, 600)
    assert model.tur_state == STANDBY
    assert model.yaw.yaw_angle == NACELLE


def test_farm_batch_substep_aligns_at_start_up() -> None:
    """風場引擎在批次子步（dt 5 s）：風向和機艙差 90°，每台都先對風再併網、沒有 PLC 事件。"""
    sim = WindFarmSimulator(turbine_count=3)
    direction = (NACELLE + 90.0) % 360
    sim.wind_model.set_override(wind_speed=GOOD_WIND, wind_direction=direction, ambient_temp=15.0)
    first_6 = {}
    dt = 5.0
    for i in range(int(1800 / dt)):
        sim._run_one_step(T0 + timedelta(seconds=i * dt), dt)
        for tid, m in sim.turbines.items():
            if m.tur_state == PRODUCING and tid not in first_6:
                first_6[tid] = (i * dt, abs(_err(direction, m)))
    assert set(first_6) == set(sim.turbines)
    for tid, (t, err) in first_6.items():
        assert t >= 60 + 90 / 0.9, tid                       # 先對風
        assert err <= 15.0, (tid, err)                       # 併網時對準（風向有 ±3° 的雜訊）
    for m in sim.turbines.values():
        assert [e for e in m.plc.drain_events() if e.kind != "info"] == []
