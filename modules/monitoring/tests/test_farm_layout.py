"""尾流照這座風場的座標與機型的轉子直徑算（WMOM-20261223-02）。

修正前，``layout`` 存得下座標但沒有人讀，尾流一律照內建的兩排排列（500 m × 350 m）；換機型時尾流的轉子直徑也留在
Z72 的 70.65 m。

1. ``layout`` 的格式、檢查與經緯度換算
2. 尾流、陣風、紊流團照座標：方位正確（誰在誰的下風處）；沒有座標的 Z72 風場和原本逐位元相同；抽亂數的次數不跟著變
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
from typing import Callable, Dict, Iterator, List, Optional, Sequence, Tuple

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
from simulator.time_utils import parse_iso, utc_now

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


@pytest.mark.parametrize("lat, lon", [(20.0, 125.0), (-41.0, 174.0), (57.0, -3.0), (0.0, 0.0), (10.0, 180.0)])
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
    ({"positions": [{"lat": 20.0}]}, "第 1 筆要有 lat 和 lon"),
    ({"positions": [{"lat": 20.0, "lon": 125.0}, {"x_m": 0, "y_m": 0}]}, "第 2 筆要有 lat 和 lon"),
    ({"positions": [{"x_m": 0, "y_m": 0, "name": "A1"}]}, "第 1 筆要有 x_m 和 y_m，另外只能有 turbine_id"),
    ({"positions": [{"x_m": "0", "y_m": 0}]}, "x_m 必須是數字"),
    ({"positions": [{"x_m": True, "y_m": 0}]}, "x_m 必須是數字"),
    ({"positions": [{"x_m": None, "y_m": 0}]}, "x_m 必須是數字"),
    ({"positions": [{"x_m": float("nan"), "y_m": 0}]}, "x_m 必須是數字"),
    ({"positions": [{"x_m": 10 ** 400, "y_m": 0}]}, "x_m 必須是數字"),
    ({"positions": [{"x_m": 1e9, "y_m": 0}]}, "x_m 必須在"),
    ({"positions": [{"lat": 125.0, "lon": 20.0}]}, "lat 必須在"),
    ({"positions": [{"lat": 20.0, "lon": 181.0}]}, "lon 必須在"),
    ({"positions": [{"lat": 90.0000001, "lon": 0.0}]}, "在 −90 到 90 之間（收到 90.0000001）"),   # 看得出超過
    ({"positions": [{"turbine_id": "WT001", "x_m": 0, "y_m": 0}, {"x_m": 500, "y_m": 0}]}, "WT001 到 WT002 各一筆"),
    ({"positions": [{"turbine_id": "WT001", "x_m": 0, "y_m": 0},
                    {"turbine_id": "WT001", "x_m": 500, "y_m": 0}]}, "WT001 到 WT002 各一筆"),
    ({"positions": [{"turbine_id": 1, "x_m": 0, "y_m": 0}]}, "WT001 到 WT001 各一筆"),
    ({"positions": [{"x_m": 0, "y_m": 0}, {"x_m": 0, "y_m": MAX_FARM_EXTENT_M + 1}]}, "WT001 和 WT002 相距 50.001 km"),
    ({"positions": [{"lat": 20.0, "lon": 125.0}, {"lat": 20.0, "lon": 12.0}]}, "一座風場最多 50 km"),
    ({"positions": [{"lat": 20.0, "lon": 125.0}, {"lat": -20.0, "lon": -55.0}]}, "一座風場最多 50 km"),   # 地球另一面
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


@pytest.mark.parametrize("points", [
    [(5.0, 5.0)],                                                          # 一台
    [(400.0 * i, 0.0) for i in range(MAX_TURBINES)],                       # 上限
    [(200_000.0, 2_650_000.0), (200_400.0, 2_650_000.0)],                  # 平面座標的數字（TWD97 的北距兩百多萬）
], ids=["one", "hundred", "projected"])
def test_layouts_at_the_edges_are_accepted(points: List[Tuple[float, float]]) -> None:
    layout = parse_layout(_metres(points))
    assert layout is not None and _xy(layout.positions) == points
    check_layout_fits(layout, len(points), Z72_D)


def test_turbines_must_be_a_rotor_diameter_apart() -> None:
    layout = parse_layout(_metres([(0, 0), (2000, 0), (2000, 90)]))
    assert layout is not None
    check_layout_fits(layout, 3, 90.0)
    with pytest.raises(InputError, match=r"WT002 和 WT003 只相距 90\.0 m，比轉子直徑 90\.1 m"):
        check_layout_fits(layout, 3, 90.1)
    with pytest.raises(InputError, match=r"只相距 89\.9 m，比轉子直徑 90 m"):   # 不會寫成「相距 90 m，比 90 m 還近」
        check_spacing(_positions([(0.0, 0.0), (89.96, 0.0)]), 90.0)
    with pytest.raises(InputError, match="有 3 筆，這座風場有 14 台.*請另建一座"):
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
    layout = parse_layout({"positions": [{"lat": 20.0, "lon": 125.0},
                                         {"lat": 20.0 + d_lat, "lon": 125.0 + d_lon}]})
    assert layout is not None
    deficits = _mean_deficits(WindFarmSimulator(turbine_count=2, positions=layout.positions), wind_from)
    assert deficits[in_wake] > 0.1 and deficits[1 - in_wake] == 0.0


def test_a_wind_across_the_row_leaves_everyone_in_free_stream() -> None:
    sim = WindFarmSimulator(turbine_count=3, positions=_positions(ROW))
    assert _mean_deficits(sim, 0.0).max() < 0.02
    along = _mean_deficits(sim, 270.0)
    assert along[0] == 0.0 and 0.15 < along[1] < along[2]


def test_gusts_reach_turbines_in_the_order_of_their_positions() -> None:
    sim = WindFarmSimulator(turbine_count=3, positions=_positions([(800.0, 0.0), (0.0, 0.0), (400.0, 0.0)]))
    gust = WindEvent(event_type="gust", origin_time=0.0, speed_delta=3.0, direction_delta=0.0, duration=10.0,
                     propagation_speed=8.0, propagation_direction=270.0, rise_time=2.0, fall_time=2.0)
    assert list(sim._per_turbine_wind._propagation._compute_delays(gust)) == pytest.approx([100.0, 0.0, 50.0])


def test_turbulence_pockets_follow_the_coordinates() -> None:
    """紊流團只影響附近的機組；自然出現的也落在這座風場的機組旁邊（中心在某一台的 ±250 m 內）。"""
    apart = [(20_000.0, 0.0), (0.0, 20_000.0), (-20_000.0, 0.0)]   # 都離內建排列很遠
    field = PerTurbineWind(3, seed=7)
    field.set_arrangement(_positions(apart), Z72_D)
    field.add_pocket(TurbulencePocket(20_000.0, 0.0, 200.0, 2.0, 0.0, 0.5, 1e6, 1.0))
    field.step(9.0, 270.0, 0.1, 1.0)
    assert [round(field.get_local_ti_multiplier(i), 6) for i in range(3)] == [2.0, 1.0, 1.0]
    centres = set()
    for _ in range(600):
        field.step(12.0, 270.0, 0.1, 5.0)
        centres.update((pocket.center_x, pocket.center_y) for pocket in field._pockets[1:])
    assert len(centres) >= 3
    assert all(any(abs(cx - x) <= 250.0 and abs(cy - y) <= 250.0 for x, y in apart) for cx, cy in centres)


def _random_states(field: PerTurbineWind) -> List[bytes]:
    """每條亂數串流現在抽到哪裡。"""
    streams = [field._rng, field._pocket_rng, field._meander_rng, field._propagation._rng,
               *(generator._rng for generator in field._turb_gens)]
    return [pickle.dumps(stream.get_state()) for stream in streams]


def test_a_new_arrangement_keeps_what_is_under_way_and_the_random_draws() -> None:
    """換位置與直徑只換幾何：進行中的陣風、紊流團、尾流的擺動照舊；之後抽亂數的次數不跟著位置或直徑變——不然換了
    座標，同一個種子的風場從那一刻起整個不一樣。"""
    moved, still = (PerTurbineWind(3, seed=7, positions=_positions(ROW)) for _ in range(2))
    for field in (moved, still):
        for _ in range(60):
            field.step(9.0, 270.0, 0.1, 1.0)
        field.add_event(WindEvent("gust", 55.0, 3.0, 0.0, 60.0, 10.0, 270.0, 2.0, 5.0))
        field.add_pocket(TurbulencePocket(0.0, 0.0, 200.0, 1.5, 55.0, 10.0, 60.0, 15.0))
    moved.set_arrangement(_positions([(0.0, 0.0), (900.0, 300.0), (-20_000.0, 9000.0)]), 167.0)
    assert moved._propagation._active_events == still._propagation._active_events != []
    assert moved._propagation._sim_time == still._propagation._sim_time == 60.0
    assert moved._pockets == still._pockets != []
    assert list(moved._meander_angles) == list(still._meander_angles)
    kinds, pockets = set(), 0
    for _ in range(3000):
        for field in (moved, still):
            field.step(9.0, 270.0, 0.1, 5.0)
        kinds.update(event.event_type for event in still._propagation._active_events)
        pockets = max(pockets, len(still._pockets))
    assert kinds == {"gust", "ramp", "direction_shift"} and pockets, "測試前提：每一種都自然出現過"
    assert _random_states(moved) == _random_states(still)


def test_the_z72_arrangement_is_the_one_the_sample_packs_were_made_with() -> None:
    """兩排、一排裡 500 m、第二排錯開 250 m、排距 350 m。改了它，沒有座標的風場全部跟著變、範例資料包要重建。"""
    front = [(500.0 * i, 0.0) for i in range(7)]
    assert _xy(builtin_farm_layout(14, Z72_D)) == front + [(x + 250.0, 350.0) for x, _ in front]
    assert _xy(builtin_farm_layout(5, Z72_D)) == [(0.0, 0.0), (500.0, 0.0), (1000.0, 0.0), (250.0, 350.0),
                                                  (750.0, 350.0)]


def _wait_until(done: Callable[[], bool], timeout_s: float = 10.0) -> None:
    """等 Live 執行緒做到某件事。"""
    deadline = time.monotonic() + timeout_s
    while not done():
        assert time.monotonic() < deadline, "等太久"
        time.sleep(0.01)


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


@pytest.mark.parametrize("preset, limit", [("z72_2mw", 80.0), ("sg_8mw", 80.0 * 167.0 / 70.65)])
def test_the_wake_offset_tags_are_limited_in_rotor_diameters(preset: str, limit: float) -> None:
    """側向位移是在 3 倍轉子直徑處算的：上限固定 80 m 的話，大轉子的值會被切掉。"""
    model = TurbinePhysicsModel(TURBINE_PRESETS[preset])
    out = model.step(8.0, 270.0, 25.0, 1.0, wake_meander_offset_m=1000.0, wake_yaw_deflection_m=-1000.0)
    assert (out["WMET_WakeMndr"], out["WMET_WakeDefl"]) == pytest.approx((limit, -limit), abs=0.5)   # 含感測器雜訊


def test_changing_only_the_rotor_diameter_is_enough() -> None:
    sim = WindFarmSimulator(turbine_count=3, positions=_positions(ROW))
    sim.apply_turbine_spec(TurbineSpec.from_dict({**TurbineSpec().to_dict(), "rotor_diameter": 82.0}))
    assert _used(sim) == (ROW, 82.0)


def test_a_type_change_while_live_waits_for_the_next_step(monkeypatch: pytest.MonkeyPatch) -> None:
    """尾流的位置與直徑只在 Live 執行緒、一步的開頭換，不會在算到一半時被 API 執行緒改掉。"""
    sim = WindFarmSimulator(turbine_count=3)
    before, new = _used(sim), TURBINE_PRESETS["vestas_v90_3mw"]
    first = next(iter(sim.turbines.values()))
    update, asked_meanwhile = first.update_spec, []

    def update_spec(spec: TurbineSpec) -> None:
        asked_meanwhile.append(sim.turbine_spec)   # 正在逐台換的時候，API 執行緒問現在是什麼機型
        update(spec)

    monkeypatch.setattr(first, "update_spec", update_spec)
    sim._running = True   # 視同 Live 迴圈在跑（測試自己一步一步推）
    sim.apply_turbine_spec(new, rebuild=True)
    assert _used(sim) == before and sim.turbine_spec == new
    sim._run_one_step(T0, 1.0)
    assert _used(sim) == (_xy(builtin_farm_layout(3, 90.0)), 90.0)
    assert asked_meanwhile == [new] and sim._pending_spec is None and sim.turbine_spec == new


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
    registry.create_farm("site", "Site", turbine_count=3, layout=_layout(ROW),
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


def _layout(points: List[Tuple[float, float]]) -> Dict[str, object]:
    """存進風場設定的寫法。"""
    layout = parse_layout(_metres(points))
    assert layout is not None
    return layout.stored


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
    """``/api/config/datasource`` 起即時模擬時不帶機組數：伺服器剛啟動時以前是 14 台，三台的風場會變 14 台、座標也用不上。"""
    registry.create_farm("site", "Site", turbine_count=3, layout=_layout(ROW))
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
    assert _session(broker)["config"]["positions_m"] is None, "記的是實際用的排列，不是存著的座標"


def test_a_restart_uses_coordinates_stored_after_the_count_was_changed(broker: DataBroker,
                                                                       registry: FarmRegistry) -> None:
    """沒有座標時在設定頁改過台數、之後才存座標：下一次啟動照座標的台數，不沿用改過的。"""
    registry.update_farm("site", layout={})
    broker.switch_mode(SIMULATION, SimulationConfig(turbineCount=2), run_loop=False)
    registry.update_farm("site", layout=_layout(ROW))
    broker.switch_mode(SIMULATION, run_loop=False)
    assert broker.simulator is not None and _used(broker.simulator) == (ROW, 90.0)


@pytest.mark.parametrize("count", [0, -3])
def test_a_farm_with_an_old_bad_turbine_count_can_still_be_viewed(registry: FarmRegistry, count: int) -> None:
    """以前建風場不檢查機組數：台數不能用的風場，它的情境照樣調得出來。"""
    registry.create_farm("old", "Old", turbine_count=count)
    registry.set_active_farm("old")
    b = DataBroker(farm_registry=registry)
    b.select_view_only()
    assert (b.source_kind, b.active_farm_id) == ("view", "old")


def test_switching_the_farm_does_not_carry_the_wind_settings_over(broker: DataBroker) -> None:
    broker.switch_mode(SIMULATION, SimulationConfig(turbineCount=3, turbulenceIntensity=0.3), run_loop=False)
    assert broker.simulator is not None and broker.simulator.wind_model.turbulence_intensity == 0.3
    assert broker.switch_farm("plain")
    default = SimulationConfig().turbulenceIntensity
    assert broker.simulator.wind_model.turbulence_intensity == default
    assert _session(broker)["config"]["turbulenceIntensity"] == default


def test_choosing_the_live_simulation_uses_the_coordinates(broker: DataBroker, registry: FarmRegistry,
                                                           monkeypatch: pytest.MonkeyPatch) -> None:
    """使用者實際走的路：選「即時模擬」、「產生情境」與開機自動啟動都經 ``activate_simulation``。"""
    from server import app as app_module

    broker.stop()
    monkeypatch.setattr(app_module, "broker", broker)
    monkeypatch.setattr(app_module, "farm_registry", registry)
    for run_loop in (True, False):
        app_module.activate_simulation(run_loop=run_loop)
        assert broker.simulator is not None and _used(broker.simulator) == (ROW, 90.0)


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
    registry.update_farm("site", layout=_layout(ROW[:2]))
    second = start()
    try:
        assert second.live_restored is True, "測試前提：真的還原了存檔"
        assert second.simulator is not None and _used(second.simulator) == (ROW[:2], Z72_D)

        # 沒有存機型的風場在運轉中換過機型、再重啟：session 記的要是真的在跑的那一組
        second.simulator.apply_turbine_spec(TURBINE_PRESETS["sg_8mw"], rebuild=True)
        _wait_until(lambda: _used(second.simulator)[1] == 167.0)   # Live 迴圈在下一步的開頭套用
    finally:
        second.stop()
    third = start()
    try:
        assert third.live_restored is True and third.simulator is not None
        session = _session(third)
        assert (ROW[:2], session["rotor_diameter_m"]) == _used(third.simulator)
        assert session["rated_power_kw"] == third.simulator.turbine_spec.rated_power_kw
    finally:
        third.stop()


# ── 6. 風場的端點 ─────────────────────────────────────────────────────────────


def _app_on(broker: DataBroker, registry: FarmRegistry, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "false")
    monkeypatch.setattr(config_ep, "get_broker", lambda: broker)
    monkeypatch.setattr(farms_ep, "_get_broker", lambda: broker)
    monkeypatch.setattr(farms_ep, "_get_registry", lambda: registry)
    app = FastAPI()
    app.include_router(config_ep.router)
    app.include_router(farms_ep.router)
    return TestClient(app)


@pytest.fixture
def client(broker: DataBroker, registry: FarmRegistry, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    return _app_on(broker, registry, monkeypatch)


DEGREES = {"positions": [{"lat": 20.0, "lon": 125.0}, {"lat": 20.0, "lon": 125.01}]}


def test_a_farm_can_be_created_with_coordinates(client: TestClient, registry: FarmRegistry) -> None:
    body = {"name": "Two", "farm_id": "two", "preset": "z72_2mw", "layout": DEGREES}
    created = client.post("/api/farms", json=body)
    assert created.status_code == 200, created.text
    farm = created.json()["farm"]
    assert farm["turbine_count"] == 2, "沒給機組數＝座標的筆數"
    assert farm["layout"]["positions"][1] == {"turbine_id": "WT002", "lat": 20.0, "lon": 125.01}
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
    ({"positions": []}, "不認得的欄位：'positions'"),   # 少包一層 layout：以前建得成，座標不見了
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
    (_metres(ROW), "不認得的欄位：'positions'"),        # 以前回「updated」、什麼都沒存
    ({"turbine_count": 4}, "turbine_count 不能改（這座風場是 3）"),
    ({"farm_id": "other"}, "farm_id 不能改（這座風場是 site）"),
])
def test_bad_changes_to_a_farm_leave_it_as_it_was(client: TestClient, registry: FarmRegistry,
                                                  change: Dict[str, object], message: str) -> None:
    before = registry.get_farm("site")
    refused = client.patch("/api/farms/site", json={"name": "Renamed", **change})
    assert refused.status_code == 400 and message in refused.json()["detail"], refused.text
    assert registry.get_farm("site") == before


def test_a_patch_stores_the_checked_form(client: TestClient, registry: FarmRegistry) -> None:
    """和建風場存同一種內容：依機組編號排好、每筆都有 ``turbine_id``。``GET`` 回的內容改一改可以原樣送回來。"""
    farm = client.get("/api/farms/site").json()
    items = [{"turbine_id": f"WT00{i}", "x_m": 500 * i, "y_m": 0} for i in (3, 1, 2)]
    patched = client.patch("/api/farms/site", json={**farm, "layout": {"positions": items}})
    assert patched.status_code == 200, patched.text
    expected = _layout([(500.0, 0.0), (1000.0, 0.0), (1500.0, 0.0)])
    assert patched.json()["farm"]["layout"] == registry.get_farm("site").layout == expected
    assert client.get("/api/farms/site").json() == {**farm, "layout": expected}, "其他的都沒變"


def test_editing_a_farm_whose_coordinates_do_not_fit(client: TestClient, registry: FarmRegistry) -> None:
    """改名字不重新檢查以前存的座標；一次拿掉座標並換大機型也可以。"""
    registry.update_farm("site", layout=_layout([(0, 0), (80, 0), (900, 0)]))   # V90 放不下
    assert client.patch("/api/farms/site", json={"name": "Renamed"}).status_code == 200
    big = {**TurbineSpec().to_dict(), "rotor_diameter": 390.0}
    assert client.patch("/api/farms/site", json={"layout": {}, "turbine_spec": big}).status_code == 200
    assert registry.get_farm("site").layout == {}


def test_a_new_farm_can_start_with_a_history_on_its_coordinates(client: TestClient, broker: DataBroker) -> None:
    """啟用風場就開始運轉，有了資料就不能再往前補：新風場要歷史，在啟用時一起給。"""
    assert client.post("/api/farms", json={"name": "New", "farm_id": "new", "layout": DEGREES}).status_code == 200
    for body, message in (({"backfill_days": -1}, "backfill_days"), ({"backfill_days": "7"}, "backfill_days"),
                          ({"backfill_days": broker.backfill_max_days + 1}, "backfill_days"),
                          ({"days": 7}, "不認得的欄位：'days'")):
        refused = client.post("/api/farms/new/activate", json=body)
        assert refused.status_code == 400 and message in refused.json()["detail"], refused.text
        assert broker.active_farm_id == "site", "什麼都沒換"

    status = client.post("/api/farms/new/activate", json={"backfill_days": 0.5}).json()["backfill"]
    assert status["active"] is True and status["note"] is None
    assert utc_now() - parse_iso(status["start"]) == pytest.approx(timedelta(days=0.5), abs=timedelta(minutes=2))
    assert broker.simulator is not None and len(broker.simulator.farm_positions or ()) == 2

    # 沒給天數＝照舊直接開始；已經在運轉的風場補不了，回應說明原因
    assert "backfill" not in client.post("/api/farms/plain/activate").json()
    _wait_until(lambda: bool(broker.latest_stored_readings()))
    status = client.post("/api/farms/plain/activate", json={"backfill_days": 1}).json()["backfill"]
    assert status["active"] is False and "沒有回填" in str(status["note"])


def test_a_new_type_must_fit_the_stored_coordinates(client: TestClient, registry: FarmRegistry) -> None:
    """只換機型時和存的座標對；一起給時和新的座標對；沒有座標（或存的讀不懂）時不檢查。"""
    big = {**TurbineSpec().to_dict(), "rotor_diameter": 390.0}
    registry.update_farm("site", layout=_layout([(0, 0), (380, 0), (900, 0)]))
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


# ── 7. 模擬參數與機型的端點 ───────────────────────────────────────────────────


@pytest.fixture
def idle(registry: FarmRegistry) -> Iterator[DataBroker]:
    """伺服器剛開、還沒選資料來源；登錄裡啟用中的是有座標的三台風場。"""
    registry.create_farm("site", "Site", turbine_count=3, layout=_layout(ROW))
    registry.set_active_farm("site")
    b = DataBroker(farm_registry=registry)
    try:
        yield b
    finally:
        b.stop()


@pytest.mark.parametrize("body, status, running", [
    ({"baseWindSpeed": 9.0}, 200, 3),     # 沒給機組數＝這座風場的台數；以前是 14 台，座標也用不上
    ({"turbineCount": 5}, 409, None),     # 有座標的風場機組數固定
], ids=["wind only", "another count"])
def test_the_first_request_after_a_server_start_follows_the_farm(
        idle: DataBroker, registry: FarmRegistry, monkeypatch: pytest.MonkeyPatch, body: Dict[str, float],
        status: int, running: Optional[int]) -> None:
    answer = _app_on(idle, registry, monkeypatch).post("/api/config/simulation", json=body)
    assert answer.status_code == status, answer.text
    assert (len(idle.simulator.turbines) if idle.simulator else None) == running
    if idle.simulator is not None:
        assert _used(idle.simulator) == (ROW, Z72_D) and _wind(idle)[0] == 9.0


@pytest.mark.parametrize("count", [2, 5])
def test_the_turbine_count_of_a_farm_with_coordinates_is_fixed(client: TestClient, broker: DataBroker,
                                                               registry: FarmRegistry, count: int) -> None:
    broker._source_kind = "simulation"   # fixture 沒起 Live 迴圈；端點只在即時模擬收這個設定
    before = broker.simulator
    refused = client.post("/api/config/simulation", json={"turbineCount": count, "baseWindSpeed": 9.0})
    assert refused.status_code == 409 and "設了 3 台機組的座標" in refused.json()["detail"]
    assert broker.simulator is before

    # 存的座標用不上（檢查之前存的）時，風場照沒有座標的規則：機組數可以改
    registry.update_farm("site", layout=_metres([*ROW, (1200.0, 0.0)]))
    assert client.post("/api/config/simulation", json={"turbineCount": count}).status_code == 200
    assert broker.simulator is not None and len(broker.simulator.turbines) == count


def _wind(b: DataBroker) -> Tuple[Optional[float], float]:
    """手動設定的風速（None＝自動風況）與湍流強度。"""
    assert b.simulator is not None
    status = b.simulator.wind_model.get_status()
    return status["override_wind_speed"], status["turbulence_intensity"]


def test_settings_left_out_of_a_request_stay_as_they_are(client: TestClient, broker: DataBroker) -> None:
    """設定頁只送改過的欄位。以前：沒帶機組數就當成 14 台重建；只改湍流也把自動風況換成固定的 10 m/s；改機組數時
    一起給的風速只出現在回應裡，風場照自動的風跑。"""
    assert broker.switch_farm("plain")
    before, default = broker.simulator, SimulationConfig().turbulenceIntensity

    def save(**body: float) -> Tuple[int, Optional[float], bool]:
        answer = client.post("/api/config/simulation", json=body)
        assert answer.status_code == 200, answer.text
        assert broker.simulator is not None and len(broker.simulator.turbines) == answer.json()["turbineCount"]
        return answer.json()["turbineCount"], answer.json()["baseWindSpeed"], answer.json()["restarted"]

    assert save(turbulenceIntensity=0.2) == (3, None, False) and _wind(broker) == (None, 0.2)
    assert save(baseWindSpeed=8.5) == (3, 8.5, False) and _wind(broker) == (8.5, 0.2)
    assert broker.simulator is before, "只改風況不重建"
    assert save(turbineCount=5) == (5, 8.5, True) and _wind(broker) == (8.5, 0.2)
    assert save(baseWindSpeed=9.0) == (5, 9.0, False), "照正在跑的台數，不是登錄的 3 台"
    assert save(turbineCount=4, baseWindSpeed=21.0, turbulenceIntensity=0.05, timeStep=2.0) == (4, 21.0, True)
    assert _wind(broker) == (21.0, 0.05)
    assert save(turbineCount=3) == (3, 21.0, True)
    assert _wind(broker) == (21.0, 0.05) and broker.live_time_step == 2.0

    assert broker.switch_farm("site") and broker.switch_farm("plain")
    assert save(turbineCount=4) == (4, None, True) and _wind(broker) == (None, default), "自動風況也照舊"


def test_new_coordinates_do_not_block_a_wind_change_of_the_running_farm(client: TestClient, broker: DataBroker) -> None:
    """座標下一次啟動才生效：正在跑的台數和新座標不同時，只改風速（不帶機組數）照樣套用。"""
    assert broker.switch_farm("plain")
    assert client.post("/api/config/simulation", json={"turbineCount": 5}).status_code == 200   # 沒有座標：可以改
    assert client.patch("/api/farms/plain", json={"layout": _metres(ROW)}).status_code == 200
    running = broker.simulator
    changed = client.post("/api/config/simulation", json={"baseWindSpeed": 9.0})
    assert changed.status_code == 200 and changed.json()["turbineCount"] == 5, changed.text
    assert broker.simulator is running and _wind(broker)[0] == 9.0
    # 要改台數時照新的座標：別的數字擋下，座標的台數會重建
    assert client.post("/api/config/simulation", json={"turbineCount": 4}).status_code == 409
    assert client.post("/api/config/simulation", json={"turbineCount": 3}).json()["restarted"] is True
    assert broker.simulator is not None and _used(broker.simulator) == (ROW, Z72_D)


def test_the_api_docs_do_not_promise_defaults(client: TestClient) -> None:
    """沒給的欄位維持現在的；產生的 API 文件不能寫「預設 14 台」。"""
    fields = client.get("/openapi.json").json()["components"]["schemas"]["SimulationConfigRequest"]["properties"]
    assert "turbineCount" in fields and not any("default" in field for field in fields.values())


def test_a_type_that_does_not_fit_is_refused_while_running(client: TestClient, broker: DataBroker,
                                                           registry: FarmRegistry) -> None:
    registry.update_farm("site", layout=_layout([(0, 0), (120, 0), (900, 0)]))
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

    # 這次沒用上座標（起了別的台數）：不拿那份座標來擋
    broker.switch_mode(SIMULATION, SimulationConfig(turbineCount=2), run_loop=False)
    assert client.post("/api/config/turbine-spec", json={"preset": "sg_8mw"}).status_code == 200
    assert _session(broker)["config"]["positions_m"] is None


def test_a_type_change_counts_before_the_next_step(registry: FarmRegistry, monkeypatch: pytest.MonkeyPatch) -> None:
    """換機型由 Live 迴圈在下一步套用；在那之前，讀回的規格、再改一個欄位、產生情境都要以新的機型為準。"""
    registry.create_farm("two", "Two", turbine_count=2)
    registry.set_active_farm("two")
    b = DataBroker(farm_registry=registry)
    b.start(SIMULATION, SimulationConfig(turbineCount=2, timeStep=30.0), run_loop=True)   # 一步之後睡 30 秒
    client = _app_on(b, registry, monkeypatch)
    try:
        _wait_until(lambda: bool(b.latest_stored_readings()))
        assert client.post("/api/config/turbine-spec", json={"preset": "sg_8mw"}).status_code == 200
        assert b.simulator is not None and b.simulator._pending_spec is not None, "測試前提：還沒輪到下一步"
        assert client.get("/api/config/turbine-spec").json()["rated_power_kw"] == 8000
        assert client.post("/api/config/turbine-spec", json={"rotor_diameter": 160.0}).status_code == 200
        body = {"name": "batch", "duration_hours": 0.02, "time_step": 10}
        made = client.post("/api/config/simulation/generate-bulk", json=body)
        scenario = b.storage.get_scenario(made.json()["scenario_id"])
        assert (scenario["rated_power_kw"], scenario["rotor_diameter_m"]) == (8000.0, 160.0)
        assert _used(b.simulator)[1] == 160.0
    finally:
        b.stop()


# 受測端看得到的情境說明只有這些：加欄位要先想過會不會透露座標這類風場設定
PACK_MANIFEST_FIELDS = {
    "contract_version", "pack_id", "turbine_model", "turbines", "sim_start", "sim_end", "sample_period_s",
    "stats_window_s", "stats_convention", "duration_hours", "site_timezone", "wind_profile", "rated_power_kw",
    "ground_truth_included", "generator", "reproducibility", "counts", "files", "exported_at"}


def test_scenarios_record_the_arrangement_but_blind_packs_do_not_show_it(client: TestClient,
                                                                         broker: DataBroker, tmp_path: Path) -> None:
    from server.replay import ScenarioReplay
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
    manifest = json.loads((tmp_path / "pack" / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest) == PACK_MANIFEST_FIELDS
    described = ScenarioReplay(broker.storage, scenario["id"]).describe()
    assert described and described == {key: manifest.get(key) for key in described}, "回放的說明只有 manifest 的欄位"
