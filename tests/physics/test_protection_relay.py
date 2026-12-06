"""保護電驛協調模型（WMOM-20260505-27）：27 / 59 / 81 / 51 的單元測試、協調、接進機組之後的行為。

1. 反時限曲線對得上 IEC 60255-151 / IEEE C37.112 的公式值
2. 各電驛：延時、分段、復歸、動作時間與步長無關
3. 協調：主保護先動作；主保護失效時後備（51）接手；機組端與饋線端 51 之間留協調時間間隔
4. 三種電網事件（遠端故障、近端短路、頻率偏移）
5. 機組：電網電壓 / 頻率越限 → 電驛動作 → 停機 ＋ 真實的 ARU 事件碼；健康機組的電驛不始動
"""

from __future__ import annotations

import math
import pickle
from typing import List, Optional, Tuple

import pytest

from simulator.physics import TurbinePhysicsModel
from simulator.physics import protection_relay as pr
from simulator.physics.plc_protection import PROTECTION_TRIP_CODES, RELAY_TRIP_CODES
from simulator.physics.turbine_physics import TurbineSpec

SPEC = TurbineSpec()


# ── 1. 反時限曲線 ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("curve, multiple, expected_s", [
    ("iec_si", 2.0, 10.029),     # 0.14 / (2^0.02 − 1)
    ("iec_si", 10.0, 2.971),
    ("iec_vi", 2.0, 13.5),       # 13.5 / (2 − 1)
    ("iec_vi", 10.0, 1.5),
    ("iec_ei", 2.0, 26.667),     # 80 / (2² − 1)
    ("iec_ei", 10.0, 0.808),
    ("iec_lti", 2.0, 120.0),
    ("ieee_mi", 2.0, 3.803),     # 0.0515 / (2^0.02 − 1) + 0.114
    ("ieee_vi", 2.0, 7.028),     # 19.61 / 3 + 0.491
    ("ieee_ei", 2.0, 9.522),     # 28.2 / 3 + 0.1217
])
def test_inverse_time_curves_match_the_standard_formulas(curve: str, multiple: float, expected_s: float) -> None:
    assert pr.CURVES[curve].operate_time(multiple) == pytest.approx(expected_s, rel=1e-3)


def test_inverse_time_scales_with_the_time_multiplier_and_never_operates_below_pickup() -> None:
    curve = pr.CURVES["iec_vi"]
    assert curve.operate_time(4.0, tms=0.2) == pytest.approx(0.2 * curve.operate_time(4.0))
    assert math.isinf(curve.operate_time(1.0)) and math.isinf(curve.operate_time(0.5))
    # 倍數越大動作越快（反時限）
    times = [curve.operate_time(m) for m in (1.5, 2.0, 5.0, 10.0, 20.0)]
    assert times == sorted(times, reverse=True)


# ── 2. 各電驛 ─────────────────────────────────────────────────────────────────


def _first_trip(relay: pr.InverseTimeOvercurrentRelay, current: float, dt: float, limit_s: float = 200.0) -> Optional[float]:
    t = 0.0
    while t < limit_s:
        t += dt
        if relay.step(current, dt, t) is not None:
            return t
    return None


@pytest.mark.parametrize("dt", [0.01, 0.1, 1.0])
def test_overcurrent_relay_operates_at_the_curve_time_whatever_the_step(dt: float) -> None:
    relay = pr.InverseTimeOvercurrentRelay(pickup=1.25, curve=pr.CURVES["iec_vi"], tms=0.3)
    expected = relay.operate_time(2.5)             # M = 2 → 0.3 × 13.5 = 4.05 s
    assert expected == pytest.approx(4.05)
    tripped_at = _first_trip(relay, 2.5, dt)
    assert tripped_at is not None and expected - 1e-6 <= tripped_at <= expected + dt + 1e-6
    assert relay.trip_count == 1 and relay.status == pr.RELAY_OPERATED


def test_overcurrent_relay_integrates_a_varying_current() -> None:
    """一半時間 M = 2（4.05 s）、一半時間 M = 3（2.025 s）：行程各走一半 → 約 2.03 ＋ 1.01 = 3.04 s。"""
    relay = pr.InverseTimeOvercurrentRelay(pickup=1.0, curve=pr.CURVES["iec_vi"], tms=0.3)
    t, dt = 0.0, 0.005
    while relay.step(2.0 if relay.travel < 0.5 else 3.0, dt, t) is None:
        t += dt
        assert t < 10.0
    assert t == pytest.approx(0.5 * 4.05 + 0.5 * 2.025, abs=0.02)


def test_overcurrent_relay_resets_gradually_below_pickup() -> None:
    relay = pr.InverseTimeOvercurrentRelay(pickup=1.0, curve=pr.CURVES["iec_vi"], tms=0.3)
    for _ in range(200):                           # 2 s of M = 2 → 行程約 0.49
        relay.step(2.0, 0.01)
    travelled = relay.travel
    assert 0.45 < travelled < 0.55 and relay.status == pr.RELAY_PICKED_UP
    relay.step(0.0, 1.0)                           # 圓盤式復歸：TMS × tr = 14.2 s 才歸零
    assert 0.0 < relay.travel < travelled and relay.status == pr.RELAY_IDLE
    for _ in range(20):
        relay.step(0.0, 1.0)
    assert relay.travel == 0.0
    assert relay.trip_count == 0


def test_overcurrent_minimum_operate_time_caps_very_large_currents() -> None:
    relay = pr.InverseTimeOvercurrentRelay(pickup=1.0, curve=pr.CURVES["iec_ei"], tms=0.05, min_operate_s=0.1)
    assert relay.operate_time(50.0) == 0.1


def _run_definite(relay: pr.DefiniteTimeRelay, value: float, seconds: float, dt: float = 0.1) -> List[pr.RelayTrip]:
    trips = []
    for index in range(int(round(seconds / dt))):
        trip = relay.step(value, dt, (index + 1) * dt)
        if trip is not None:
            trips.append(trip)
    return trips


def test_undervoltage_relay_stages() -> None:
    relay = pr.UndervoltageRelay([(0.87, 4.5, pr.ACTION_NORMAL), (0.81, 1.4, pr.ACTION_EMERGENCY)])
    assert _run_definite(relay, 0.95, 20.0) == [] and relay.status == pr.RELAY_IDLE
    # 第 1 段：0.85 p.u. 持續 4.5 s
    trips = _run_definite(relay, 0.85, 4.6)
    assert [(t.function, t.stage, t.action) for t in trips] == [("27", 1, "normal")]
    assert trips[0].sim_time == pytest.approx(4.5) and trips[0].cause == "relay:27:1"
    relay.reset()
    # 第 2 段先到：0.70 p.u. 在 1.4 s 動作，第 1 段的計時一起歸零
    trips = _run_definite(relay, 0.70, 3.0)
    assert [(t.stage, t.action, round(t.sim_time, 6)) for t in trips] == [(2, "emergency", 1.4), (2, "emergency", 2.8)]
    assert relay.status == pr.RELAY_OPERATED
    # 電壓回來 → 狀態解除
    relay.step(1.0, 0.1)
    assert relay.status == pr.RELAY_IDLE


def test_definite_time_relay_does_not_operate_on_a_dip_shorter_than_the_delay() -> None:
    relay = pr.UndervoltageRelay([(0.87, 4.5, pr.ACTION_NORMAL), (0.81, 1.4, pr.ACTION_EMERGENCY)])
    assert _run_definite(relay, 0.5, 1.3) == []
    assert relay.status == pr.RELAY_PICKED_UP
    assert _run_definite(relay, 1.0, 1.0) == []
    assert _run_definite(relay, 0.5, 1.3) == [], "計時在電壓回來時歸零（預設立刻復歸）"


def test_overvoltage_relay_stages() -> None:
    relay = pr.OvervoltageRelay([(1.10, 4.5, pr.ACTION_NORMAL), (1.15, 1.4, pr.ACTION_EMERGENCY)])
    assert _run_definite(relay, 1.05, 20.0) == []
    assert [(t.stage, t.action) for t in _run_definite(relay, 1.12, 4.6)] == [(1, "normal")]
    relay.reset()
    assert [(t.stage, t.action) for t in _run_definite(relay, 1.20, 1.5)] == [(2, "emergency")]


def test_rocof_element() -> None:
    relay = pr.RocofElement(setpoint_hz_s=2.5, delay_s=0.5)
    # 1 Hz/s：不動作
    frequency = 60.0
    for index in range(100):
        frequency -= 1.0 * 0.01
        assert relay.step(frequency, 0.01, index * 0.01) is None
    assert relay.rocof_hz_s == pytest.approx(-1.0)
    relay.reset()
    # 4 Hz/s 持續 0.5 s → 動作
    frequency, trip, t = 60.0, None, 0.0
    relay.step(frequency, 0.01, 0.0)
    while trip is None and t < 2.0:
        t += 0.01
        frequency -= 4.0 * 0.01
        trip = relay.step(frequency, 0.01, t)
    assert trip is not None and trip.function == "81R" and t == pytest.approx(0.5, abs=0.011)
    assert trip.value == pytest.approx(-4.0)


def test_relay_set_is_picklable_and_resumes_identically() -> None:
    """即時模擬的狀態存檔：電驛的計時要原樣還原。"""
    relays = pr.ProtectionRelaySet()
    for index in range(10):
        relays.step_grid(0.85, 60.0, 0.1, index * 0.1)
        relays.step_current(1.6, 0.1, index * 0.1)
    restored = pickle.loads(pickle.dumps(relays))
    for index in range(10, 80):
        a = (relays.step_grid(0.85, 60.0, 0.1, index * 0.1), relays.step_current(1.6, 0.1, index * 0.1))
        b = (restored.step_grid(0.85, 60.0, 0.1, index * 0.1), restored.step_current(1.6, 0.1, index * 0.1))
        assert a == b
    assert relays.outputs() == restored.outputs() and relays.trip_count >= 1


# ── 3. 協調 ───────────────────────────────────────────────────────────────────


def test_turbine_and_feeder_overcurrent_relays_keep_a_coordination_margin() -> None:
    """同一個故障電流，機組端 51 先動作、饋線端 51B 至少晚 0.3 s（協調時間間隔）。"""
    relays = pr.ProtectionRelaySet()
    for current in (1.5, 2.0, 3.0, 5.0, 10.0, 20.0):
        own = relays.overcurrent.operate_time(current)
        backup = relays.backup_overcurrent.operate_time(current)
        assert backup - own >= 0.3, (current, own, backup)


def test_main_protection_clears_a_nearby_short_circuit_before_the_overcurrent_backup() -> None:
    """選擇性 1：主保護（27 第 2 段）先動作，機組解聯後電流消失、51 沒有動作。"""
    relays = pr.ProtectionRelaySet()
    result = pr.run_grid_event(relays, duration_s=15.0, event_start_s=1.0, **pr.nearby_short_circuit(depth_pu=0.15, start_s=1.0, current_pu=3.0))
    assert result.cleared_by is not None
    assert (result.cleared_by.function, result.cleared_by.stage) == ("27", 2)
    assert result.clearing_time_s == pytest.approx(1.4, abs=0.011)
    assert relays.overcurrent.trip_count == 0 and relays.backup_overcurrent.trip_count == 0
    assert relays.overcurrent.operate_time(3.0) > 1.4, "51 的動作時間要比主保護長，否則沒有選擇性"


def test_overcurrent_backup_takes_over_when_the_main_protection_fails() -> None:
    """選擇性 2：主保護失效 → 機組端 51 依反時限動作；它也失效 → 饋線端 51B 接手。"""
    relays = pr.ProtectionRelaySet()
    relays.main_enabled = False
    event = pr.nearby_short_circuit(depth_pu=0.15, start_s=1.0, current_pu=3.0)
    result = pr.run_grid_event(relays, duration_s=15.0, event_start_s=1.0, **event)
    assert result.cleared_by is not None and result.cleared_by.function == "51"
    assert result.clearing_time_s == pytest.approx(relays.overcurrent.operate_time(3.0), abs=0.02)

    relays = pr.ProtectionRelaySet()
    relays.main_enabled = False
    relays.overcurrent.pickup = math.inf           # 機組端 51 也失效
    result = pr.run_grid_event(relays, duration_s=15.0, event_start_s=1.0, **event)
    assert result.cleared_by is not None and result.cleared_by.function == "51B"
    assert result.clearing_time_s == pytest.approx(relays.backup_overcurrent.operate_time(3.0), abs=0.02)


# ── 4. 電網事件 ───────────────────────────────────────────────────────────────


def test_distant_fault_is_ridden_through() -> None:
    relays = pr.ProtectionRelaySet()
    result = pr.run_grid_event(relays, duration_s=10.0, event_start_s=1.0, **pr.distant_fault(depth_pu=0.85, start_s=1.0, clear_s=1.3))
    assert result.trips == () and result.cleared_by is None
    assert relays.outputs().trip_count == 0


def test_frequency_excursion_trips_on_the_severe_underfrequency_stage() -> None:
    """以 0.8 Hz/s 滑到 −1.6 Hz：1.75 s 後越過第 2 段（−1.4 Hz），再 1.4 s 動作；ROCOF 不到設定值。"""
    relays = pr.ProtectionRelaySet()
    result = pr.run_grid_event(relays, duration_s=15.0, event_start_s=1.0, **pr.frequency_excursion(deviation_hz=-1.6, start_s=1.0, ramp_hz_s=0.8))
    assert result.cleared_by is not None
    assert (result.cleared_by.function, result.cleared_by.stage, result.cleared_by.action) == ("81U", 2, "emergency")
    assert result.clearing_time_s == pytest.approx(1.75 + 1.4, abs=0.03)
    assert relays.rocof.trip_count == 0


def test_a_fast_frequency_collapse_trips_on_rocof_first() -> None:
    relays = pr.ProtectionRelaySet()
    result = pr.run_grid_event(relays, duration_s=5.0, event_start_s=1.0, **pr.frequency_excursion(deviation_hz=-3.0, start_s=1.0, ramp_hz_s=4.0))
    assert result.cleared_by is not None and result.cleared_by.function == "81R"
    assert result.clearing_time_s == pytest.approx(0.5, abs=0.02)


def test_overfrequency_and_normal_stage() -> None:
    relays = pr.ProtectionRelaySet()
    result = pr.run_grid_event(relays, duration_s=15.0, event_start_s=1.0, **pr.frequency_excursion(deviation_hz=1.2, start_s=1.0, ramp_hz_s=0.5))
    assert result.cleared_by is not None
    assert (result.cleared_by.function, result.cleared_by.stage, result.cleared_by.action) == ("81O", 1, "normal")


# ── 5. 設定值與事件碼 ─────────────────────────────────────────────────────────


def test_per_turbine_settings_follow_the_individual_margins() -> None:
    base = pr.RelaySettings.for_turbine()
    assert (base.uv_low_pu, base.uv_very_low_pu, base.ov_high_pu, base.ov_very_high_pu) == (0.87, 0.81, 1.10, 1.15)
    assert (base.stage1_delay_s, base.stage2_delay_s) == (4.5, 1.4)
    tight = pr.RelaySettings.for_turbine(hz_margin=0.1, volt_margin_pu=0.004, ride_through_scale=1.25)
    assert tight.uv_low_pu == pytest.approx(0.874) and tight.ov_high_pu == pytest.approx(1.096)
    assert tight.freq_dev_hz == pytest.approx(0.9) and tight.freq_severe_dev_hz == pytest.approx(1.3)
    assert tight.stage1_delay_s == pytest.approx(3.6) and tight.stage2_delay_s == pytest.approx(1.12)


def test_every_relay_operation_maps_to_a_real_event_code() -> None:
    from shared.alarm_codes import find_alarm

    functions = {("27", 1), ("27", 2), ("59", 1), ("59", 2), ("81U", 1), ("81U", 2), ("81O", 1), ("81O", 2),
                 ("81R", 1), ("51", 1), ("51B", 1)}
    assert set(RELAY_TRIP_CODES) == functions
    for code in RELAY_TRIP_CODES.values():
        alarm = find_alarm(code)
        assert alarm is not None and alarm.level == "T1", code
        assert code in PROTECTION_TRIP_CODES
    assert "Undervoltage ARU" in find_alarm(481).text and "very low" in find_alarm(482).text
    assert "Overvoltage ARU" in find_alarm(475).text and "very high" in find_alarm(476).text
    assert "Overcurrent ARU" in find_alarm(465).text and "frequency" in find_alarm(489).text.lower()


# ── 6. 接進機組 ───────────────────────────────────────────────────────────────


def _turbine(seed: int = 11) -> TurbinePhysicsModel:
    return TurbinePhysicsModel(SPEC, seed=seed)


def _produce(model: TurbinePhysicsModel, dt: float, seconds: float = 900.0) -> None:
    for _ in range(int(seconds / dt)):
        model.step(12.0, 270.0, 20.0, dt, grid_frequency_ref=60.0, grid_voltage_ref=SPEC.nominal_voltage)
    assert model.tur_state == 6, "機組應該在發電"


def _trip_codes(model: TurbinePhysicsModel) -> List[int]:
    return [event.code for event in model.plc.drain_events() if event.kind == "trip"]


def _disturb(model: TurbinePhysicsModel, dt: float, voltage_pu: float = 1.0, frequency: float = 60.0,
             seconds: float = 30.0) -> Tuple[Optional[float], List[int], List[int]]:
    """施加電網擾動；回傳（離開發電的時間, 跳機碼, 之後的機組狀態）。"""
    model.plc.drain_events()
    left_at: Optional[float] = None
    states: List[int] = []
    for index in range(int(seconds / dt)):
        model.step(12.0, 270.0, 20.0, dt, grid_frequency_ref=frequency,
                   grid_voltage_ref=SPEC.nominal_voltage * voltage_pu)
        states.append(model.tur_state)
        if left_at is None and model.tur_state != 6:
            left_at = (index + 1) * dt
    return left_at, _trip_codes(model), states


def test_healthy_turbine_relays_never_pick_up() -> None:
    model = _turbine()
    for _ in range(3600):
        model.step(12.0, 270.0, 20.0, 1.0)
        out = model.relays.outputs()
        assert (out.status_27, out.status_59, out.status_81, out.status_51) == (0, 0, 0, 0)
    assert model.tur_state == 6 and model.relays.trip_count == 0
    assert model.relays.overcurrent.travel == 0.0


@pytest.mark.parametrize("dt", [1.0, 5.0])
def test_undervoltage_stage_one_stops_the_turbine_with_event_481(dt: float) -> None:
    """0.84 p.u.：27 第 1 段（約 4.5 s，隨個體差）→ 正常停機、481 ＋ 021；步長 1 s 與 5 s 差不到一步。"""
    model = _turbine()
    _produce(model, dt)
    delay = model.relays.settings.stage1_delay_s
    left_at, codes, states = _disturb(model, dt, voltage_pu=0.84)
    # 電驛在延時到的那一步動作，機組狀態在下一步改變
    assert left_at is not None and delay <= left_at <= math.ceil(delay / dt) * dt + dt + 1e-6
    assert codes == [481, 21]
    assert 9 in states and 7 not in states
    assert model._shutdown_cause == "grid_protection"


@pytest.mark.parametrize("dt", [1.0, 5.0])
def test_deep_undervoltage_trips_on_event_482(dt: float) -> None:
    model = _turbine()
    _produce(model, dt)
    left_at, codes, states = _disturb(model, dt, voltage_pu=0.70)
    assert left_at is not None and left_at <= math.ceil(model.relays.settings.stage2_delay_s / dt) * dt + dt + 1e-6
    assert codes == [482, 21]
    assert 7 in states


def test_overvoltage_stages_map_to_475_and_476() -> None:
    model = _turbine()
    _produce(model, 1.0)
    # 1.13 p.u.：59 第 1 段（約 4.5 s）比穿越曲線的 HVRT band 1（5 s）先到
    _, codes, _ = _disturb(model, 1.0, voltage_pu=1.13)
    assert codes == [475, 21]
    model = _turbine()
    _produce(model, 1.0)
    _, codes, states = _disturb(model, 1.0, voltage_pu=1.25)
    assert codes[0] == 476 and 21 in codes and 7 in states


def test_frequency_out_of_bound_trips_on_event_489() -> None:
    model = _turbine()
    _produce(model, 1.0)
    left_at, codes, _ = _disturb(model, 1.0, frequency=58.2)
    assert left_at is not None and codes == [489, 21]


def test_a_stopped_turbine_waits_for_the_grid_instead_of_cycling() -> None:
    """電網異常持續：機組停一次就留在停機狀態，不在 SHUTDOWN 與 NORMAL STOP 之間來回；電網回來才重新起動。"""
    model = _turbine()
    _produce(model, 1.0)
    _, codes, states = _disturb(model, 1.0, voltage_pu=0.84, seconds=600.0)
    assert codes == [481, 21]
    stopped = states[states.index(1):] if 1 in states else []
    assert stopped and set(stopped) == {1}, "停好之後應該一直留在 SHUTDOWN"
    assert model.relays.grid_abnormal
    # 電網恢復 → 自動重啟、回到發電
    _, codes, states = _disturb(model, 1.0, seconds=300.0)
    assert not model.relays.grid_abnormal
    assert states[-1] == 6 and codes == []


def test_spec_update_keeps_the_relays_and_follows_the_nominal_frequency() -> None:
    from dataclasses import replace

    model = _turbine()
    relays = model.relays
    model.update_spec(replace(SPEC, grid_frequency_nominal=50.0))
    assert model.relays is relays and relays.nominal_frequency_hz == 50.0


def test_changing_the_nominal_frequency_is_not_a_rate_of_change() -> None:
    """換機型（60 → 50 Hz）時額定值那一跳不是頻率變化：81R 與 81U / 81O 都重新開始。"""
    relays = pr.ProtectionRelaySet(nominal_frequency_hz=60.0)
    for i in range(5):
        assert relays.step_grid(1.0, 60.0, 1.0, float(i)) is None
    relays.set_nominal_frequency(50.0)
    for i in range(5, 15):
        assert relays.step_grid(1.0, 50.0, 1.0, float(i)) is None
    assert relays.trip_count == 0 and not relays.grid_abnormal
    relays.set_nominal_frequency(50.0)   # 沒有變：什麼都不動
    assert relays.rocof._previous_hz == 50.0
