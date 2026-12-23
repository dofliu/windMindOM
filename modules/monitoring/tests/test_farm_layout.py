"""尾流照這座風場的座標與機型的轉子直徑算（WMOM-20261223-02）。

修正前，``layout`` 存得下座標但沒有人讀，尾流一律照內建的兩排排列（500 m × 350 m）；換機型時尾流的轉子直徑也留在
Z72 的 70.65 m。

1. ``layout`` 的格式、檢查與經緯度換算
2. 尾流照座標：方位正確（誰在誰的下風處）；沒有座標的 Z72 風場和原本逐位元相同
3. 尾流的轉子直徑跟著機型（Live 在一步的開頭換）；沒有座標時內建排列一起放大
4. 還原存檔、批次之後都是現在的座標與機型，存檔裡舊的排列蓋不回來
5. broker：建模擬器的每一條路都用這座風場的座標；存的讀不懂或筆數不對時退回內建排列、照常啟動
6. 風場的端點：建立 / 修改 / 複製、啟用時先補歷史
7. 模擬參數與機型的端點：改機組數、只改風況、換機型；session 記下用的座標，盲測的資料包與回放沒有座標
"""

from __future__ import annotations

import json
import math
import pickle
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

import numpy as np
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.data_broker import DataBroker
from server.farm_layout import (MAX_FARM_EXTENT_M, check_layout_fits, check_spacing, parse_layout,
                                positions_record)
from server.farm_registry import FarmRegistry
from server.input_checks import MAX_TURBINES, InputError
from server.models import DataSourceConfig, DataSourceMode, SimulationConfig
from server.routers import config as config_ep
from server.routers import farms as farms_ep
from simulator.engine import WindFarmSimulator
from simulator.physics.turbine_physics import TURBINE_PRESETS, TurbinePhysicsModel, TurbineSpec, preset_name_of
from simulator.physics.wind_field import (BUILTIN_SPACING_M, REFERENCE_ROTOR_DIAMETER_M, PerTurbineWind,
                                          TurbinePosition, TurbulencePocket, WindEvent, builtin_farm_layout,
                                          default_farm_layout)

T0 = datetime(2026, 7, 1, 2, 0, tzinfo=timezone.utc)
Z72_D = TurbineSpec().rotor_diameter
SIMULATION = DataSourceConfig(mode=DataSourceMode.SIMULATION)

# 編的座標：三台排成一列、東西向，相距 400 m
ROW: List[Tuple[float, float]] = [(0.0, 0.0), (400.0, 0.0), (800.0, 0.0)]


def _metres(points: Sequence[Tuple[float, float]]) -> Dict[str, object]:
    return {"positions": [{"x_m": x, "y_m": y} for x, y in points]}


def _positions(points: Sequence[Tuple[float, float]]) -> List[TurbinePosition]:
    return [TurbinePosition(x=x, y=y) for x, y in points]


def _xy(positions: Sequence[TurbinePosition]) -> List[Tuple[float, float]]:
    return [(p.x, p.y) for p in positions]


def _used(sim: WindFarmSimulator) -> Tuple[List[Tuple[float, float]], float]:
    """模擬器的尾流現在用的位置與轉子直徑；陣風用的位置要一樣。"""
    field = sim._per_turbine_wind
    assert list(zip(field._propagation._x, field._propagation._y)) == _xy(field._positions)
    assert _xy(field._propagation._positions) == _xy(field._positions)
    assert field._meander_ref_distance_m == 3.0 * field._rotor_diameter
    return _xy(field._positions), field._rotor_diameter


def _mean_deficits(sim: WindFarmSimulator, direction: float, steps: int = 120) -> np.ndarray:
    """固定風向、10 m/s 跑一段，每台因尾流少掉的風速比例（平均）。機艙先對準風：偏航會把尾流推開。"""
    sim.wind_model.set_override(wind_speed=10.0, wind_direction=direction, turbulence=0.08)
    for model in sim.turbines.values():
        model.yaw.yaw_angle = direction
    total = np.zeros(len(sim.turbines))
    for step in range(1, steps + 1):
        sim._run_one_step(T0 + timedelta(seconds=step), 1.0)
        total += [sim._per_turbine_wind.get_wake_deficit(i) for i in range(len(total))]
    return total / steps


# ── 1. 格式與換算 ─────────────────────────────────────────────────────────────


def test_no_coordinates_means_none() -> None:
    assert parse_layout(None) is None and parse_layout({}) is None
    assert positions_record(None) is None
    check_layout_fits(None, 14, Z72_D)   # 沒有座標就沒有東西要對
    check_spacing(None, Z72_D)


def test_metres_are_used_as_given_and_stored_with_the_turbine_ids() -> None:
    layout = parse_layout(_metres(ROW))
    assert layout is not None and _xy(layout.positions) == ROW
    assert layout.stored == {"positions": [{"turbine_id": "WT001", "x_m": 0.0, "y_m": 0.0},
                                           {"turbine_id": "WT002", "x_m": 400.0, "y_m": 0.0},
                                           {"turbine_id": "WT003", "x_m": 800.0, "y_m": 0.0}]}
    assert parse_layout(layout.stored) == layout, "存的內容再讀一次是同一份"
    assert json.loads(json.dumps(layout.stored)) == layout.stored


def test_turbine_ids_decide_the_order() -> None:
    items = [{"turbine_id": "WT003", "x_m": 3, "y_m": 0}, {"turbine_id": "WT001", "x_m": 1, "y_m": 0},
             {"turbine_id": "WT002", "x_m": 2, "y_m": 0}]
    layout = parse_layout({"positions": items})
    assert layout is not None and [p.x for p in layout.positions] == [1.0, 2.0, 3.0]


def _arc(lat: float) -> Tuple[float, float]:
    """在這個緯度，經度 / 緯度各差 1 度是幾公尺（WGS84 的曲率半徑；和被測的地心座標換算是不同的算法）。"""
    a, e2 = 6_378_137.0, 0.00669437999014
    w = math.sqrt(1.0 - e2 * math.sin(math.radians(lat)) ** 2)
    return (math.radians(1.0) * a / w * math.cos(math.radians(lat)),
            math.radians(1.0) * a * (1.0 - e2) / w ** 3)


@pytest.mark.parametrize("lat, lon", [(24.0, 120.0), (-41.0, 174.0), (57.0, -3.0), (0.0, 0.0), (10.0, 180.0)])
def test_degrees_become_east_and_north_metres(lat: float, lon: float) -> None:
    """東是 +x、北是 +y，距離和用曲率半徑算的差不到萬分之五；跨過 180° 經線也一樣。"""
    east, north = _arc(lat)
    points = [(lat, lon), (lat, lon + 0.05), (lat + 0.05, lon)]
    layout = parse_layout({"positions": [
        {"lat": a, "lon": b if b <= 180 else b - 360} for a, b in points]})
    assert layout is not None
    base, to_east, to_north = layout.positions
    assert (to_east.x - base.x, to_east.y - base.y) == pytest.approx((0.05 * east, 0.0), abs=0.0005 * 0.05 * east)
    assert (to_north.x - base.x, to_north.y - base.y) == pytest.approx((0.0, 0.05 * north), abs=0.0005 * 0.05 * north)
    assert sum(p.x for p in layout.positions) == pytest.approx(0.0, abs=1e-6), "原點是風場中心"
    # 存的是原來的經緯度，不是換算後的公尺
    assert layout.stored["positions"][0] == {"turbine_id": "WT001", "lat": lat, "lon": lon}


@pytest.mark.parametrize("raw, message", [
    ([], "必須是物件"),
    ("grid", "必須是物件"),
    ({"rows": 2}, "只有 positions"),
    ({"positions": [{"x_m": 0, "y_m": 0}], "spacing": 5}, "只有 positions"),
    ({"positions": []}, "必須是清單"),
    ({"positions": {"WT001": [0, 0]}}, "必須是清單"),
    ({"positions": [{"x_m": i * 100, "y_m": 0} for i in range(MAX_TURBINES + 1)]}, "最多 100 筆"),
    ({"positions": [[0, 0]]}, "第 1 筆必須是物件"),
    ({"positions": [{"x_m": 0}]}, "第 1 筆要有 x_m 和 y_m"),
    ({"positions": [{}]}, "第 1 筆要有 x_m 和 y_m"),
    ({"positions": [{"lat": 24.0}]}, "第 1 筆要有 lat 和 lon"),
    ({"positions": [{"lat": 24.0, "lon": 120.0}, {"x_m": 0, "y_m": 0}]}, "第 2 筆要有 lat 和 lon"),
    ({"positions": [{"x_m": 0, "y_m": 0, "name": "A1"}]}, "第 1 筆要有 x_m 和 y_m，另外只能有 turbine_id"),
    ({"positions": [{"x_m": "0", "y_m": 0}]}, "x_m 必須是數字"),
    ({"positions": [{"x_m": True, "y_m": 0}]}, "x_m 必須是數字"),
    ({"positions": [{"x_m": None, "y_m": 0}]}, "x_m 必須是數字"),
    ({"positions": [{"x_m": float("nan"), "y_m": 0}]}, "x_m 必須是數字"),
    ({"positions": [{"x_m": 10 ** 400, "y_m": 0}]}, "x_m 必須是數字"),
    ({"positions": [{"x_m": 1e9, "y_m": 0}]}, "x_m 必須在"),
    ({"positions": [{"lat": 120.0, "lon": 24.0}]}, "lat 必須在"),
    ({"positions": [{"lat": 24.0, "lon": 181.0}]}, "lon 必須在"),
    ({"positions": [{"lat": 90.0000001, "lon": 0.0}]}, "在 −90 到 90 之間（收到 90.0000001）"),   # 看得出超過
    ({"positions": [{"turbine_id": "WT001", "x_m": 0, "y_m": 0}, {"x_m": 500, "y_m": 0}]}, "WT001 到 WT002 各一筆"),
    ({"positions": [{"turbine_id": "WT001", "x_m": 0, "y_m": 0},
                    {"turbine_id": "WT001", "x_m": 500, "y_m": 0}]}, "WT001 到 WT002 各一筆"),
    ({"positions": [{"turbine_id": 1, "x_m": 0, "y_m": 0}]}, "WT001 到 WT001 各一筆"),
    ({"positions": [{"x_m": 0, "y_m": 0}, {"x_m": 0, "y_m": MAX_FARM_EXTENT_M + 1}]}, "WT001 和 WT002 相距 50.001 km"),
    ({"positions": [{"lat": 24.0, "lon": 120.0}, {"lat": 24.0, "lon": 12.0}]}, "一座風場最多 50 km"),
    ({"positions": [{"lat": 24.0, "lon": 120.0}, {"lat": -24.0, "lon": -60.0}]}, "一座風場最多 50 km"),   # 地球另一面
])
def test_bad_layouts_are_refused_with_a_reason(raw: object, message: str) -> None:
    with pytest.raises(InputError, match=message):
        parse_layout(raw)


def test_error_messages_stay_short() -> None:
    for raw in ({"positions": [{"x_m": 10 ** 4000, "y_m": 0}]}, {"k" * 5000: 1}, "x" * 5000,
                {"positions": [{"k" * 5000: 1}]}):
        with pytest.raises(InputError) as exc:
            parse_layout(raw)
        assert len(str(exc.value)) < 300


def test_turbines_must_be_a_rotor_diameter_apart() -> None:
    layout = parse_layout(_metres([(0, 0), (2000, 0), (2000, 90)]))
    assert layout is not None
    check_layout_fits(layout, 3, 90.0)
    with pytest.raises(InputError, match=r"WT002 和 WT003 只相距 90\.0 m，比轉子直徑 90\.1 m"):
        check_layout_fits(layout, 3, 90.1)
    with pytest.raises(InputError, match="有 3 筆，這座風場有 14 台"):
        check_layout_fits(layout, 14, 70.0)
    check_spacing(layout.positions[:1], 400.0)   # 只有一台沒有間距


# ── 2. 尾流照座標 ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("second, wind_from, in_wake", [
    ((0.05, 0.0), 180.0, 1), ((0.05, 0.0), 0.0, 0),        # 第二台在北邊：南風時它在下風處，北風時換第一台
    ((0.0, 0.05), 270.0, 1), ((0.0, 0.05), 90.0, 0),       # 第二台在東邊：西風 / 東風
])
def test_the_downwind_turbine_is_the_one_in_the_wake(second: Tuple[float, float], wind_from: float,
                                                     in_wake: int) -> None:
    """從經緯度一路到尾流的方位：北就是北、東就是東。"""
    d_lat, d_lon = second[0] * 0.1, second[1] * 0.1   # 約 500 m
    layout = parse_layout({"positions": [{"lat": 24.0, "lon": 120.0},
                                         {"lat": 24.0 + d_lat, "lon": 120.0 + d_lon}]})
    assert layout is not None
    deficits = _mean_deficits(WindFarmSimulator(turbine_count=2, positions=layout.positions), wind_from)
    assert deficits[in_wake] > 0.1 and deficits[1 - in_wake] == 0.0


def test_a_wind_across_the_row_leaves_everyone_in_free_stream() -> None:
    sim = WindFarmSimulator(turbine_count=3, positions=_positions(ROW))
    assert _mean_deficits(sim, 0.0).max() < 0.02
    along = _mean_deficits(sim, 270.0)
    assert along[0] == 0.0 and 0.15 < along[1] < along[2]


def test_gusts_reach_turbines_in_the_order_of_their_positions() -> None:
    from simulator.physics.wind_field import WindEvent

    sim = WindFarmSimulator(turbine_count=3, positions=_positions([(800.0, 0.0), (0.0, 0.0), (400.0, 0.0)]))
    gust = WindEvent(event_type="gust", origin_time=0.0, speed_delta=3.0, direction_delta=0.0, duration=10.0,
                     propagation_speed=8.0, propagation_direction=270.0, rise_time=2.0, fall_time=2.0)
    assert list(sim._per_turbine_wind._propagation._compute_delays(gust)) == pytest.approx([100.0, 0.0, 50.0])


def _readings(sim: WindFarmSimulator, steps: int = 300) -> List[object]:
    return [sim._run_one_step(T0 + timedelta(seconds=step), 1.0) for step in range(1, steps + 1)]


def test_a_farm_without_coordinates_keeps_the_builtin_arrangement() -> None:
    """Z72 的內建排列一個位元都沒變；把同樣的位置寫成座標，讀值也逐位元相同（讀值只跟著位置與直徑走）。"""
    for count in range(1, MAX_TURBINES + 1):
        assert builtin_farm_layout(count, Z72_D) == default_farm_layout(count, 500.0)
    assert (BUILTIN_SPACING_M, REFERENCE_ROTOR_DIAMETER_M) == (500.0, Z72_D)

    plain = WindFarmSimulator(turbine_count=4)
    assert plain.farm_positions is None
    assert _used(plain) == (_xy(default_farm_layout(4)), Z72_D)
    explicit = WindFarmSimulator(turbine_count=4, positions=default_farm_layout(4))
    assert _readings(plain) == _readings(explicit)
    moved = WindFarmSimulator(turbine_count=4, positions=_positions([*ROW, (1200.0, 0.0)]))
    assert _readings(moved) != _readings(WindFarmSimulator(turbine_count=4)), "測試前提：位置會改變讀值"


def test_setting_the_same_arrangement_again_changes_nothing() -> None:
    once, again = (PerTurbineWind(3, seed=7, positions=_positions(ROW)) for _ in range(2))
    for step in range(400):
        again.set_arrangement(_positions(ROW), Z72_D)
        for field in (once, again):
            field.step(9.0, 270.0, 0.1, 1.0)
        assert [once.get_local_wind(9.0, i) for i in range(3)] == [again.get_local_wind(9.0, i) for i in range(3)], step


def test_the_number_of_positions_must_match() -> None:
    with pytest.raises(ValueError, match="機組位置有 3 筆，機組有 2 台"):
        WindFarmSimulator(turbine_count=2, positions=_positions(ROW))


# ── 3. 轉子直徑跟著機型 ───────────────────────────────────────────────────────


@pytest.mark.parametrize("preset", sorted(TURBINE_PRESETS))
def test_the_wake_uses_the_rotor_of_the_turbine_type(preset: str) -> None:
    spec = TURBINE_PRESETS[preset]
    sim = WindFarmSimulator(turbine_count=3, positions=_positions(ROW))
    sim.apply_turbine_spec(spec)
    assert _used(sim) == (ROW, spec.rotor_diameter), "座標照舊，直徑是這個機型的"

    plain = WindFarmSimulator(turbine_count=6)
    plain.apply_turbine_spec(spec)
    scale = spec.rotor_diameter / Z72_D
    positions, diameter = _used(plain)
    assert diameter == spec.rotor_diameter
    assert np.array(positions) == pytest.approx(np.array(_xy(default_farm_layout(6))) * scale)
    # 排列和轉子一起放大：尾流損失和 Z72 的內建排列一樣
    reference = PerTurbineWind(6, seed=3)
    scaled = PerTurbineWind(6, seed=3, positions=builtin_farm_layout(6, spec.rotor_diameter),
                            rotor_diameter=spec.rotor_diameter)
    for _ in range(50):
        for field in (reference, scaled):
            field.step(9.0, 268.0, 0.1, 1.0)
    assert reference._wake_deficits.max() > 0.1
    assert scaled._wake_deficits == pytest.approx(reference._wake_deficits, rel=1e-9)
    assert scaled._wake_added_ti == pytest.approx(reference._wake_added_ti, rel=1e-9)


def test_a_bigger_rotor_loses_more_at_the_same_site() -> None:
    small = WindFarmSimulator(turbine_count=3, positions=_positions(ROW))
    large = WindFarmSimulator(turbine_count=3, positions=_positions(ROW))
    large.apply_turbine_spec(TURBINE_PRESETS["sg_8mw"])
    assert _mean_deficits(large, 270.0)[1] > _mean_deficits(small, 270.0)[1] + 0.1


@pytest.mark.parametrize("points", [None, ROW], ids=["builtin", "coordinates"])
def test_every_accepted_rotor_diameter_runs_with_neighbours(points: Optional[List[Tuple[float, float]]]) -> None:
    """``test_input_checks`` 把規格的上下限套進風場跑，但只用一台機組——沒有鄰居就沒有尾流。這裡用三台跑轉子直徑的
    上下限（下限不含 0，取剛好大一點的數）。"""
    for diameter in (math.nextafter(0.0, 1.0), 1e-3, 400.0):
        sim = WindFarmSimulator(turbine_count=3, positions=None if points is None else _positions(points))
        sim.apply_turbine_spec(TurbineSpec.from_dict({**TurbineSpec().to_dict(), "rotor_diameter": diameter}))
        sim.wind_model.set_override(wind_speed=10.0, wind_direction=270.0, turbulence=0.08)
        with np.errstate(all="ignore"):   # 中間的計算可以溢位；看的是輸出
            for step in range(1, 61):
                readings = sim._run_one_step(T0 + timedelta(seconds=5 * step), 5.0)
                field = sim._per_turbine_wind
                assert np.isfinite([*field._wake_deficits, *field._wake_added_ti]).all(), (diameter, step)
                assert all(math.isfinite(field.get_local_wind(10.0, i)) for i in range(3)), (diameter, step)
                assert all(math.isfinite(v) for r in readings for v in r.values() if isinstance(v, float)), diameter


def test_changing_only_the_rotor_diameter_is_enough() -> None:
    sim = WindFarmSimulator(turbine_count=3, positions=_positions(ROW))
    sim.apply_turbine_spec(TurbineSpec.from_dict({**TurbineSpec().to_dict(), "rotor_diameter": 82.0}))
    assert _used(sim) == (ROW, 82.0)


def test_a_type_change_while_live_waits_for_the_next_step() -> None:
    """尾流的位置與直徑只在 Live 執行緒、一步的開頭換，不會在算到一半時被 API 執行緒改掉。"""
    sim = WindFarmSimulator(turbine_count=3)
    before = _used(sim)
    sim._running = True   # 視同 Live 迴圈在跑（測試自己一步一步推）
    sim.apply_turbine_spec(TURBINE_PRESETS["vestas_v90_3mw"], rebuild=True)
    assert _used(sim) == before
    sim._run_one_step(T0, 1.0)
    assert _used(sim) == (_xy(builtin_farm_layout(3, 90.0)), 90.0)


# ── 4. 還原與批次 ─────────────────────────────────────────────────────────────


def test_restoring_an_old_state_keeps_the_current_coordinates() -> None:
    """存檔裡的尾流模型帶著存檔當時的排列；座標之後改過、加上、或拿掉，都以現在的為準。"""
    old = WindFarmSimulator(turbine_count=3)
    _readings(old, 30)
    old_state = old.checkpoint_state()
    with_layout = WindFarmSimulator(turbine_count=3, positions=_positions(ROW))
    _readings(with_layout, 30)

    now = WindFarmSimulator(turbine_count=3, positions=_positions(ROW))
    now.restore_state(old_state)
    assert _used(now) == (ROW, Z72_D)
    moved = WindFarmSimulator(turbine_count=3, positions=_positions([(0, 0), (0, 900), (0, 1800)]))
    moved.restore_state(with_layout.checkpoint_state())
    assert _used(moved) == ([(0, 0), (0, 900), (0, 1800)], Z72_D)
    removed = WindFarmSimulator(turbine_count=3)
    removed.restore_state(with_layout.checkpoint_state())
    assert _used(removed) == (_xy(default_farm_layout(3)), Z72_D)


def test_restoring_the_same_farm_continues_bit_for_bit() -> None:
    sim = WindFarmSimulator(turbine_count=3, positions=_positions(ROW))
    sim.apply_turbine_spec(TURBINE_PRESETS["vestas_v90_3mw"])
    _readings(sim, 200)
    state = sim.checkpoint_state()
    restored = WindFarmSimulator(turbine_count=3, positions=_positions(ROW))
    restored.restore_state(state)
    assert _used(restored) == (ROW, 90.0), "轉子直徑跟著還原出來的機型"
    later = [T0 + timedelta(seconds=200 + step) for step in range(1, 301)]
    assert [sim._run_one_step(t, 1.0) for t in later] == [restored._run_one_step(t, 1.0) for t in later]


def test_a_type_change_just_before_a_batch_is_not_lost() -> None:
    """即時模擬在跑時要求換機型、下一步還沒到就產生情境：停下迴圈時就套用，批次後還原的狀態也是新機型。"""
    sim = WindFarmSimulator(turbine_count=2, positions=_positions(ROW[:2]))
    sim.start(time_step=30.0)   # 一步之後睡 30 秒：要求一定還沒輪到下一步
    try:
        while sim.sim_clock is None:
            pass
        sim.apply_turbine_spec(TURBINE_PRESETS["goldwind_2.5mw"], rebuild=True)
        assert sim.stop_live_loop()
        state = sim.checkpoint_state()
    finally:
        sim.stop()
    sim.generate_bulk(duration_hours=0.02, time_step=10.0)
    sim.restore_state(state)
    assert {preset_name_of(m.spec) for m in sim.turbines.values()} == {"goldwind_2.5mw"}
    assert _used(sim) == (ROW[:2], 121.0) and sim._pending_spec is None


# ── 5. broker ─────────────────────────────────────────────────────────────────


@pytest.fixture
def registry(tmp_path: Path) -> FarmRegistry:
    return FarmRegistry(data_dir=tmp_path)


@pytest.fixture
def broker(registry: FarmRegistry) -> Iterator[DataBroker]:
    """啟用中的風場是 ``site``：三台、有座標、V90。"""
    layout = parse_layout(_metres(ROW))
    assert layout is not None
    registry.create_farm("site", "Site", turbine_count=3, layout=layout.stored,
                         turbine_spec=TURBINE_PRESETS["vestas_v90_3mw"].to_dict())
    registry.create_farm("plain", "Plain", turbine_count=3)
    registry.set_active_farm("site")
    b = DataBroker(farm_registry=registry)
    b.start(SIMULATION, SimulationConfig(turbineCount=3), run_loop=False)
    try:
        yield b
    finally:
        b.stop()


def _session(b: DataBroker) -> Dict[str, object]:
    return next(s for s in b.storage.get_sessions() if s["id"] == b._session_id)


def test_the_broker_builds_the_farm_with_its_coordinates(broker: DataBroker) -> None:
    assert broker.simulator is not None and _used(broker.simulator) == (ROW, 90.0)
    session = _session(broker)
    assert session["rotor_diameter_m"] == 90.0
    assert session["config"]["positions_m"] == [[0.0, 0.0], [400.0, 0.0], [800.0, 0.0]]

    assert broker.switch_farm("plain")
    assert _used(broker.simulator) == (_xy(default_farm_layout(3)), Z72_D), "別座風場的座標不會留下來"
    assert (_session(broker)["rotor_diameter_m"], _session(broker)["config"]["positions_m"]) == (Z72_D, None)
    assert broker.switch_farm("site")
    assert _used(broker.simulator) == (ROW, 90.0)


def test_unusable_coordinates_never_stop_the_farm(broker: DataBroker, tmp_path: Path,
                                                  capsys: pytest.CaptureFixture[str]) -> None:
    """以前 ``layout`` 什麼都收：讀不懂、或筆數和機組數不同時照內建排列啟動，並印出原因。"""
    builtin = (_xy(builtin_farm_layout(3, 90.0)), 90.0)
    for stored, reason in (('{"rows": 2}', "只有 positions"), ('[1, 2]', "必須是物件"),
                           (json.dumps(_metres(ROW[:2])), "座標有 2 筆、機組有 3 台")):
        with sqlite3.connect(str(tmp_path / "farms.db")) as conn:
            conn.execute("UPDATE farms SET layout_json = ? WHERE farm_id = 'site'", (stored,))
        assert broker.switch_farm("site")
        assert broker.simulator is not None and _used(broker.simulator) == builtin, stored
        assert reason in capsys.readouterr().out
        assert _session(broker)["config"]["positions_m"] is None and broker.active_farm_layout() is None


def test_the_first_start_uses_the_farms_own_turbine_count(registry: FarmRegistry) -> None:
    """``/api/config/datasource`` 起即時模擬時不帶機組數：以前固定 14 台，三台的風場會變 14 台、座標也用不上。"""
    layout = parse_layout(_metres(ROW))
    assert layout is not None
    registry.create_farm("site", "Site", turbine_count=3, layout=layout.stored)
    registry.set_active_farm("site")
    for viewed_first in (False, True):
        b = DataBroker(farm_registry=registry)
        if viewed_first:
            b.select_view_only()
        b.switch_mode(SIMULATION, run_loop=False)
        try:
            assert b.simulator is not None and _used(b.simulator) == (ROW, Z72_D)
        finally:
            b.stop()


def test_starting_with_another_turbine_count_falls_back(broker: DataBroker, capsys: pytest.CaptureFixture[str]) -> None:
    broker.switch_mode(SIMULATION, SimulationConfig(turbineCount=2), run_loop=False)
    assert broker.simulator is not None and _used(broker.simulator) == (_xy(builtin_farm_layout(2, 90.0)), 90.0)
    assert "有 3 台機組的座標、這次起 2 台" in capsys.readouterr().out


def test_new_coordinates_survive_resuming_an_old_checkpoint(registry: FarmRegistry) -> None:
    """改了座標再重啟（開著續跑）：風場接著上次的狀態跑，尾流照新的座標。"""
    registry.create_farm("site", "Site", turbine_count=2)
    registry.set_active_farm("site")

    def start() -> DataBroker:
        b = DataBroker(farm_registry=registry)
        b.checkpoint_enabled = True
        b.start(SIMULATION, SimulationConfig(turbineCount=2), run_loop=True)
        return b

    first = start()
    first.stop()
    layout = parse_layout(_metres(ROW[:2]))
    assert layout is not None
    registry.update_farm("site", layout=layout.stored)
    second = start()
    try:
        assert second.live_restored is True, "測試前提：真的還原了存檔"
        assert second.simulator is not None and _used(second.simulator) == (ROW[:2], Z72_D)
    finally:
        second.stop()


# ── 6. 端點 ───────────────────────────────────────────────────────────────────


@pytest.fixture
def client(broker: DataBroker, registry: FarmRegistry, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "false")
    monkeypatch.setattr(config_ep, "get_broker", lambda: broker)
    monkeypatch.setattr(farms_ep, "_get_broker", lambda: broker)
    monkeypatch.setattr(farms_ep, "_get_registry", lambda: registry)
    app = FastAPI()
    app.include_router(config_ep.router)
    app.include_router(farms_ep.router)
    return TestClient(app)


DEGREES = {"positions": [{"lat": 24.0, "lon": 120.0}, {"lat": 24.0, "lon": 120.01}]}


def test_a_farm_can_be_created_with_coordinates(client: TestClient, registry: FarmRegistry) -> None:
    body = {"name": "Two", "farm_id": "two", "preset": "z72_2mw", "layout": DEGREES}
    created = client.post("/api/farms", json=body)
    assert created.status_code == 200, created.text
    farm = created.json()["farm"]
    assert farm["turbine_count"] == 2, "沒給機組數＝座標的筆數"
    assert farm["layout"]["positions"][1] == {"turbine_id": "WT002", "lat": 24.0, "lon": 120.01}
    assert client.get("/api/farms/two").json()["layout"] == farm["layout"] == registry.get_farm("two").layout
    assert client.post("/api/farms", json={**body, "farm_id": "same", "turbine_count": 2}).status_code == 200

    cloned = client.post("/api/farms/two/clone", json={"new_name": "Copy", "new_farm_id": "copy"}).json()["farm"]
    assert (cloned["layout"], cloned["turbine_count"]) == (farm["layout"], 2)
    plain = client.post("/api/farms", json={"name": "None", "farm_id": "none", "layout": {}}).json()["farm"]
    assert (plain["layout"], plain["turbine_count"]) == ({}, 14)


@pytest.mark.parametrize("change, message", [
    ({"turbine_count": 3}, "有 2 筆，這座風場有 3 台"),
    ({"layout": {"rows": 2}}, "只有 positions"),
    ({"layout": _metres([(0, 0), (100, 0)]), "preset": "sg_8mw"}, "比轉子直徑 167 m 還近"),
    ({"layout": _metres([(0, 0), (70, 0)])}, r"比轉子直徑 70.65 m 還近"),
    ({"layout": _metres([(0, 0), (100, 0)]), "turbine_spec": {"rotor_diameter": 120}}, "比轉子直徑 120 m 還近"),
])
def test_a_farm_with_bad_coordinates_is_not_created(client: TestClient, registry: FarmRegistry,
                                                    change: Dict[str, object], message: str) -> None:
    refused = client.post("/api/farms", json={"name": "Bad", "farm_id": "bad", "layout": DEGREES, **change})
    assert refused.status_code == 400 and message in refused.json()["detail"], refused.text
    assert registry.get_farm("bad") is None and not registry.get_farm_dir("bad").exists()


def test_new_coordinates_apply_when_the_farm_is_started_again(client: TestClient, broker: DataBroker) -> None:
    tighter = [(0.0, 0.0), (300.0, 0.0), (600.0, 0.0)]
    patched = client.patch("/api/farms/site", json={"layout": _metres(tighter)})
    assert patched.status_code == 200, patched.text
    assert broker.simulator is not None and _used(broker.simulator) == (ROW, 90.0), "正在跑的風場不動"
    assert client.post("/api/farms/site/activate").status_code == 200
    assert _used(broker.simulator) == (tighter, 90.0)

    # 其他欄位的修改不碰座標；{} 拿掉座標
    assert client.patch("/api/farms/site", json={"description": "x"}).json()["farm"]["layout"] != {}
    assert client.patch("/api/farms/site", json={"layout": None}).json()["farm"]["layout"] != {}
    assert client.patch("/api/farms/site", json={"layout": {}}).json()["farm"]["layout"] == {}
    assert client.post("/api/farms/site/activate").status_code == 200
    assert _used(broker.simulator) == (_xy(builtin_farm_layout(3, 90.0)), 90.0)


@pytest.mark.parametrize("change, message", [
    ({"layout": _metres(ROW[:2])}, "有 2 筆，這座風場有 3 台"),
    ({"layout": _metres([(0, 0), (80, 0), (900, 0)])}, "比轉子直徑 90 m 還近"),          # 存的機型是 V90
    ({"layout": [1]}, "必須是物件"),
    ({"turbine_spec": {**TurbineSpec().to_dict(), "rotor_diameter": 401}}, "rotor_diameter"),
])
def test_bad_changes_to_a_farm_leave_it_as_it_was(client: TestClient, registry: FarmRegistry,
                                                  change: Dict[str, object], message: str) -> None:
    before = registry.get_farm("site")
    refused = client.patch("/api/farms/site", json={"name": "Renamed", **change})
    assert refused.status_code == 400 and message in refused.json()["detail"], refused.text
    assert registry.get_farm("site") == before


def test_a_new_type_must_fit_the_stored_coordinates(client: TestClient, registry: FarmRegistry) -> None:
    """只換機型時和存的座標對；一起給時和新的座標對；沒有座標（或存的讀不懂）時不檢查。"""
    big = {**TurbineSpec().to_dict(), "rotor_diameter": 390.0}
    registry.update_farm("site", layout=parse_layout(_metres([(0, 0), (380, 0), (900, 0)])).stored)
    refused = client.patch("/api/farms/site", json={"turbine_spec": big})
    assert refused.status_code == 400 and "WT001 和 WT002 只相距 380.0 m" in refused.json()["detail"]
    assert client.patch("/api/farms/site", json={"turbine_spec": big, "layout": _metres(ROW)}).status_code == 200
    # 規格清空＝回到預設的 Z72
    assert client.patch("/api/farms/site", json={"turbine_spec": {}, "layout": _metres([(0, 0), (75, 0), (900, 0)])}
                        ).status_code == 200
    assert client.patch("/api/farms/plain", json={"turbine_spec": big}).status_code == 200
    registry.update_farm("plain", layout={"rows": 2})
    assert client.patch("/api/farms/plain", json={"turbine_spec": big}).status_code == 200
    assert client.patch("/api/farms/nowhere", json={"layout": {}}).status_code == 404


def test_the_turbine_count_of_a_farm_with_coordinates_is_fixed(client: TestClient, broker: DataBroker,
                                                               registry: FarmRegistry) -> None:
    broker._source_kind = "simulation"   # fixture 沒起 Live 迴圈；端點只在即時模擬收這個設定
    before = broker.simulator
    refused = client.post("/api/config/simulation", json={"turbineCount": 5, "baseWindSpeed": 9.0})
    assert refused.status_code == 409 and "設了 3 台機組的座標" in refused.json()["detail"]
    assert broker.simulator is before

    # 存的座標用不上（檢查之前存的）時，風場照沒有座標的規則：機組數可以改
    registry.update_farm("site", layout=_metres(ROW[:2]))
    assert client.post("/api/config/simulation", json={"turbineCount": 5}).status_code == 200
    assert broker.simulator is not None and len(broker.simulator.turbines) == 5


def test_changing_only_the_wind_keeps_the_turbine_count(client: TestClient, broker: DataBroker,
                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    """設定頁只改風速時不帶機組數：以前當成 14 台，風場會被重建成 14 台。"""
    broker._source_kind = "simulation"
    rebuilt: List[int] = []
    monkeypatch.setattr(broker, "switch_mode", lambda _, sim_config: rebuilt.append(sim_config.turbineCount))
    # 沒在跑：照這座風場的台數起
    assert client.post("/api/config/simulation", json={"baseWindSpeed": 9.0}).json()["turbineCount"] == 3
    broker.simulator = None
    assert client.post("/api/config/simulation", json={"baseWindSpeed": 9.0}).json()["turbineCount"] == 3
    assert rebuilt == [3, 3]


def test_changing_only_the_wind_of_a_running_farm_does_not_rebuild_it(registry: FarmRegistry,
                                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    registry.create_farm("five", "Five", turbine_count=2)
    registry.set_active_farm("five")
    b = DataBroker(farm_registry=registry)
    b.start(SIMULATION, SimulationConfig(turbineCount=2), run_loop=True)
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "false")
    monkeypatch.setattr(config_ep, "get_broker", lambda: b)
    app = FastAPI()
    app.include_router(config_ep.router)
    try:
        running = b.simulator
        answer = TestClient(app).post("/api/config/simulation", json={"baseWindSpeed": 8.5}).json()
        assert (answer["turbineCount"], answer["restarted"]) == (2, False)
        assert b.simulator is running and len(b.simulator.turbines) == 2
        assert b.simulator.wind_model.get_status()["override_wind_speed"] == 8.5
    finally:
        b.stop()


def test_a_type_that_does_not_fit_is_refused_while_running(client: TestClient, broker: DataBroker,
                                                           registry: FarmRegistry) -> None:
    registry.update_farm("site", layout=parse_layout(_metres([(0, 0), (120, 0), (900, 0)])).stored)
    broker.stop()
    broker.start(SIMULATION, SimulationConfig(turbineCount=3), run_loop=False)
    assert broker.simulator is not None
    session = broker._session_id
    refused = client.post("/api/config/turbine-spec", json={"preset": "sg_8mw"})
    assert refused.status_code == 400 and "WT001 和 WT002 只相距 120.0 m" in refused.json()["detail"]
    assert _used(broker.simulator)[1] == 90.0 and broker._session_id == session, "什麼都沒改"

    assert client.post("/api/config/turbine-spec", json={"rotor_diameter": 120.0}).status_code == 200, "剛好一個直徑"
    changed = client.post("/api/config/turbine-spec", json={"rotor_diameter": 110.0})
    assert changed.status_code == 200 and _used(broker.simulator)[1] == 110.0
    recorded = _session(broker)
    assert recorded["rotor_diameter_m"] == 110.0, "記的是真的直徑，不是別名欄位裡舊的那一個"
    assert recorded["config"]["positions_m"][1] == [120.0, 0.0]
    assert recorded["config"]["site_timezone"] == "Asia/Taipei"


def test_scenarios_record_the_arrangement_but_blind_packs_do_not_show_it(client: TestClient,
                                                                         broker: DataBroker, tmp_path: Path) -> None:
    from server.scenario_pack import export_scenario_pack

    body = {"name": "batch", "duration_hours": 0.2, "time_step": 10}
    made = client.post("/api/config/simulation/generate-bulk", json=body)
    assert made.status_code == 200, made.text
    scenario = broker.storage.get_scenario(made.json()["scenario_id"])
    assert scenario["config"]["positions_m"] == [[0.0, 0.0], [400.0, 0.0], [800.0, 0.0]]
    assert scenario["rotor_diameter_m"] == 90.0
    export_scenario_pack(broker.storage, scenario["id"], tmp_path / "pack")
    texts = [path.read_text(encoding="utf-8") for path in (tmp_path / "pack").glob("*.json*")]
    assert len(texts) >= 4 and not any("positions" in text or "layout" in text for text in texts)
