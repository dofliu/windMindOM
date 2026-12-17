"""歷史回填（WMOM-20261126-02）：新風場先補出一段歷史，再接著即時運轉。

回填走的就是 Live 迴圈：時鐘從過去起跑、全速補到現在，讀值、事件、工單、故障紀錄都和即時運轉一樣產生、依時間
順序寫進去。

1. 模擬器：每步照樣是 ``time_step``（不加大步長——天氣狀態是每次取值走一步）；落後超過 ``MAX_CATCH_UP_S``
   也不跳；補的期間不看時間倍率；追上現在就結束；回填的狀態跟著存檔
2. broker：起點不早於已經存下的東西（Live 的歷史不往回）；還原了存檔就不回填；回填中重啟接著補、不重寫
3. 保留期：資料時鐘每往前一天也跑一次（回填讓資料時鐘跑得比實際時間快）
4. 端點：只給主管；天數的範圍；實際資料（OPC）不能回填；回填中不能設時間倍率
"""

from __future__ import annotations

import asyncio
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, List

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

import pytest
from fastapi import HTTPException

from server.data_broker import DataBroker
from server.farm_registry import FarmRegistry
from server.models import DataSourceConfig, DataSourceMode, SimulationConfig
from simulator.engine import BackfillState, WindFarmSimulator
from simulator.time_utils import parse_iso, utc_now

UTC = timezone.utc


def _wait(condition: Callable[[], bool], timeout: float = 60.0) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError("等不到條件成立")
        time.sleep(0.02)


def _recording_sim(turbines: int = 2) -> tuple:
    sim = WindFarmSimulator(turbine_count=turbines)
    times: List[datetime] = []
    sim.on_data(lambda rows: times.append(parse_iso(str(rows[0]["timestamp"]))))
    return sim, times


# ── 1. 模擬器 ─────────────────────────────────────────────────────────────


def test_begin_backfill_needs_a_stopped_loop_and_never_goes_back() -> None:
    sim = WindFarmSimulator(turbine_count=1)
    start = datetime(2026, 3, 1, 0, 0, 0, 500000, tzinfo=UTC)
    sim.begin_backfill(start)
    assert sim.sim_clock == start.replace(microsecond=0) and sim.backfilling
    assert sim.backfill == BackfillState(start=start.replace(microsecond=0))
    with pytest.raises(ValueError):
        sim.begin_backfill(start - timedelta(hours=1))   # Live 的歷史不往回
    sim.start(time_step=1.0)
    try:
        with pytest.raises(RuntimeError):
            sim.begin_backfill(utc_now())
    finally:
        sim.stop()


def test_a_backfill_catches_up_one_step_at_a_time_then_runs_live() -> None:
    """每步 1 秒、一步不漏地補到現在；追上之後照常即時運轉（存檔裡記下結束的時刻）。"""
    sim, times = _recording_sim()
    start = utc_now().replace(microsecond=0) - timedelta(seconds=90)
    sim.begin_backfill(start)
    sim.start(time_step=1.0)
    try:
        _wait(lambda: not sim.backfilling)
        finished = sim.backfill.finished_at  # type: ignore[union-attr]
        _wait(lambda: len(times) >= 2 and times[-1] > finished)   # 之後接著即時跑
    finally:
        sim.stop()
    assert times[0] == start + timedelta(seconds=1)
    assert all(b - a == timedelta(seconds=1) for a, b in zip(times, times[1:])), "每步剛好 1 秒、沒有跳"
    assert finished is not None and abs((finished - utc_now()).total_seconds()) < 5


def test_a_backfill_longer_than_the_catch_up_limit_does_not_jump() -> None:
    """一般的補跑落後超過 ``MAX_CATCH_UP_S`` 會跳到現在、留下缺口；回填不跳。"""
    plain, plain_times = _recording_sim()
    plain.MAX_CATCH_UP_S = 20.0
    plain._sim_clock = utc_now().replace(microsecond=0) - timedelta(seconds=60)
    plain.start(time_step=1.0)
    try:
        _wait(lambda: len(plain_times) >= 1)
    finally:
        plain.stop()
    assert plain_times[0] > utc_now() - timedelta(seconds=10), "對照：一般的補跑跳到現在"

    filled, filled_times = _recording_sim()
    filled.MAX_CATCH_UP_S = 20.0
    start = utc_now().replace(microsecond=0) - timedelta(seconds=60)
    filled.begin_backfill(start)
    filled.wind_model.time_scale = 50.0          # 補的期間不看時間倍率：照樣一步 1 秒、全速補
    filled.start(time_step=1.0)
    try:
        _wait(lambda: not filled.backfilling)
    finally:
        filled.stop()
    assert filled_times[0] == start + timedelta(seconds=1)
    assert all(b - a == timedelta(seconds=1) for a, b in zip(filled_times, filled_times[1:]))


def test_the_backfill_state_is_part_of_the_checkpoint() -> None:
    original = WindFarmSimulator(turbine_count=2)
    original.begin_backfill(datetime(2026, 3, 1, tzinfo=UTC))
    restored = WindFarmSimulator(turbine_count=2)
    restored.restore_state(original.checkpoint_state())
    assert restored.backfilling and restored.backfill == original.backfill
    assert restored.sim_clock == datetime(2026, 3, 1, tzinfo=UTC)


# ── 2. broker ─────────────────────────────────────────────────────────────


def _broker(tmp_path: Path, checkpoint: bool = False) -> DataBroker:
    broker = DataBroker(farm_registry=FarmRegistry(data_dir=tmp_path))
    broker.checkpoint_enabled = checkpoint
    return broker


def _start(broker: DataBroker, backfill_days: float = 0.0, fresh: bool = False) -> None:
    broker.start(DataSourceConfig(mode=DataSourceMode.SIMULATION), SimulationConfig(turbineCount=2, timeStep=1.0),
                 run_loop=True, fresh=fresh, backfill_days=backfill_days)


def _stamps(broker: DataBroker, turbine: str = "WT001") -> List[datetime]:
    rows = broker.live_history.readings(turbine, ["WTUR_TotPwrAt"], limit=100000)
    return [parse_iso(row.timestamp) for row in rows]


def test_a_new_farm_is_backfilled_in_time_order_then_runs_live(tmp_path: Path) -> None:
    """2 分鐘的回填：讀值從起點起每 10 秒一筆、依時間順序（寫入順序＝時間順序，游標依寫入順序）。"""
    broker = _broker(tmp_path)
    before = utc_now()
    _start(broker, backfill_days=120 / 86400)
    sim = broker.simulator
    assert sim is not None and sim.backfill is not None
    start = sim.backfill.start
    assert start.timestamp() % broker.WRITE_INTERVAL_S == 0, "起點對齊寫入的時段"
    assert timedelta(seconds=110) <= before - start <= timedelta(seconds=130)
    assert broker.backfill_status()["note"] is None, "沒有還原存檔：不寫「接著回填」"
    try:
        _wait(lambda: not sim.backfilling)
        status = broker.backfill_status()
        assert status["active"] is False and status["running"] is False
        assert status["finished_at"] is not None and status["note"] is None
        _wait(lambda: _stamps(broker)[-1] > parse_iso(str(status["finished_at"])))   # 之後照常寫
    finally:
        broker.stop()
    stamps = _stamps(broker)
    # 第一步是起點後 1 秒；之後每個 10 秒時段的第一步寫一筆（和即時運轉同一套）
    assert stamps[0] == start + timedelta(seconds=1) and stamps[1] == start + timedelta(seconds=10)
    gaps = {(b - a).total_seconds() for a, b in zip(stamps[1:], stamps[2:])}
    assert gaps == {10.0}, f"每 10 秒一筆、沒有缺口也沒有重複：{sorted(gaps)}"


def test_the_backfill_never_starts_before_stored_data(tmp_path: Path) -> None:
    """已經有讀值到現在的風場：起點被已存的資料擋住，沒有回填（Live 的歷史不往回）。"""
    first = _broker(tmp_path)
    _start(first)
    try:
        _wait(lambda: bool(_stamps(first)))
    finally:
        first.stop()
    second = _broker(tmp_path)
    _start(second, backfill_days=1.0)
    try:
        assert second.simulator is not None and not second.simulator.backfilling
        assert second.backfill_status()["note"] == "已存的資料已經到現在，沒有回填"
    finally:
        second.stop()


def test_a_restored_farm_is_not_backfilled(tmp_path: Path) -> None:
    first = _broker(tmp_path, checkpoint=True)
    _start(first)
    try:
        _wait(lambda: bool(_stamps(first)))
    finally:
        first.stop()
    second = _broker(tmp_path, checkpoint=True)
    _start(second, backfill_days=1.0)
    try:
        assert second.live_restored and second.simulator is not None and not second.simulator.backfilling
        assert "還原了存檔" in str(second.backfill_status()["note"])
    finally:
        second.stop()


def test_a_restart_during_the_backfill_carries_on_without_rewriting(tmp_path: Path) -> None:
    """回填中伺服器重啟（開了續跑）：接著補，存檔點之後已經寫過的那段不再寫一次。"""
    first = _broker(tmp_path, checkpoint=True)
    _start(first, backfill_days=1.0)
    sim = first.simulator
    assert sim is not None and sim.backfilling
    start = sim.backfill.start  # type: ignore[union-attr]
    try:
        _wait(lambda: len(_stamps(first)) >= 30)
        sim._checkpoint_requested = True        # 存一次檔，之後再寫一段才「被強制關閉」
        written = len(_stamps(first))
        _wait(lambda: len(_stamps(first)) >= written + 30)
    finally:
        # 模擬強制關閉：之後不再存檔（Live 迴圈的定期存檔、停止來源時的那一次都不寫）
        sim._checkpoint_sink = None
        first.checkpoint_enabled = False
        first.stop()
    before = _stamps(first)
    second = _broker(tmp_path, checkpoint=True)
    _start(second)
    try:
        assert second.live_restored and second.simulator is not None and second.simulator.backfilling
        assert second.simulator.backfill.start == start  # type: ignore[union-attr]
        # 說明和狀態一致（WMOM-20261210-14）：還在補，不是「沒有回填」
        status = second.backfill_status()
        assert status["active"] is True
        assert "沒有回填" not in str(status["note"])
        _wait(lambda: len(_stamps(second)) >= len(before) + 30)
    finally:
        second.stop()
    stamps = _stamps(second)
    assert stamps[:len(before)] == before
    assert len(set(stamps)) == len(stamps), "重跑段沒有再寫一次"
    assert all(b > a for a, b in zip(stamps, stamps[1:])), "時間只往前"


def _interrupted_backfill(tmp_path: Path, seconds: int) -> datetime:
    """起一段 ``seconds`` 秒的回填、補到一半存檔後「強制關閉」；回傳回填的起點。"""
    first = _broker(tmp_path, checkpoint=True)
    _start(first, backfill_days=seconds / 86400)
    sim = first.simulator
    assert sim is not None and sim.backfilling and sim.backfill is not None
    start = sim.backfill.start
    try:
        _wait(lambda: len(_stamps(first)) >= 5)
        assert sim.backfilling, "這個測試要的前提：存檔時還沒補完"
        sim._checkpoint_requested = True
        _wait(lambda: not sim._checkpoint_requested)
    finally:
        sim._checkpoint_sink = None
        first.checkpoint_enabled = False
        first.stop()
    return start


@pytest.mark.parametrize("configured_days", [0.0, 1.0], ids=["沒設回填天數", "設了回填天數"])
def test_the_note_after_a_restart_during_the_backfill_says_it_carries_on(tmp_path: Path,
                                                                         configured_days: float) -> None:
    """回填中重啟（WMOM-20261210-14）：說明寫「接著回填」，不是「沒有回填」；補完之後不顯示。

    以前設了 ``WMOM_BACKFILL_DAYS`` 的伺服器回填中重啟，``note`` 是「還原了存檔：…沒有回填」，同一份回應的
    ``active`` 卻是 true、``rate`` / ``eta_s`` 也在走；補完之後那句話還留著。
    """
    start = _interrupted_backfill(tmp_path, seconds=3600)
    second = _broker(tmp_path, checkpoint=True)
    _start(second, backfill_days=configured_days)   # 還差將近 1 小時：下面讀狀態時還在補
    sim = second.simulator
    try:
        assert second.live_restored and sim is not None and sim.backfilling
        status = second.backfill_status()
        assert status["active"] is True
        assert status["note"] == f"還原了存檔：接著回填（從 {start.isoformat(timespec='microseconds')} 補到現在）"
        assert "沒有回填" not in str(status["note"])
        _wait(lambda: not sim.backfilling, timeout=180.0)
        done = second.backfill_status()
        assert done["active"] is False and done["finished_at"] is not None
        assert done["note"] is None, "補完之後不再顯示"
    finally:
        second.stop()


def test_a_fresh_start_after_an_interrupted_backfill_has_no_carry_on_note(tmp_path: Path) -> None:
    """選擇從頭開始：沒有還原存檔，說明不寫「接著回填」。"""
    _interrupted_backfill(tmp_path, seconds=3600)
    second = _broker(tmp_path, checkpoint=True)
    _start(second, fresh=True)
    try:
        assert not second.live_restored
        assert second.backfill_status()["note"] is None
    finally:
        second.stop()


def test_a_measured_wind_series_is_applied_before_the_first_step(tmp_path: Path) -> None:
    """回填時套用實測風況（``absolute``）：起跑前就套用，第一步就照實測的風；事件記在回填的起點。"""
    from simulator.wind_series import MeasuredWindPlayback, parse_csv

    begin = utc_now().replace(second=0, microsecond=0) - timedelta(hours=2)
    lines = ["timestamp,wind_speed,wind_direction,ambient_temp,ti"]
    lines += [f"{(begin + timedelta(minutes=10 * i)).isoformat()},4.2,200,15,0.08" for i in range(20)]
    playback = MeasuredWindPlayback(series=parse_csv("\n".join(lines), timezone_name="UTC"), series_id=3,
                                    name="test", alignment="absolute", at_end="hold")
    broker = _broker(tmp_path)
    broker.start(DataSourceConfig(mode=DataSourceMode.SIMULATION), SimulationConfig(turbineCount=2, timeStep=1.0),
                 run_loop=True, backfill_days=60 / 86400, measured_wind=playback)
    sim = broker.simulator
    assert sim is not None
    try:
        _wait(lambda: not sim.backfilling)
        assert sim.wind_model.get_status()["mode"] == "measured"
    finally:
        broker.stop()
    (event,) = [e for e in broker.storage.query_events(limit=100) if e["title"] == "Wind config updated: measured series"]
    assert parse_iso(event["timestamp"]) == sim.backfill.start  # type: ignore[union-attr]
    rows = broker.live_history.readings("WT001", ["WMET_WSpeedNac"], limit=100)
    assert rows and all(abs(row.values[0] - 4.2) < 2.5 for row in rows), "第一筆就照實測的 4.2 m/s（加上紊流）"


def test_the_farm_spec_is_applied_before_the_loop_starts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """機組規格在 Live 迴圈起跑前套上（code review）：回填一起跑就是全速，起跑後才套的話前面那段用的是預設規格。"""
    from simulator.physics.turbine_physics import TurbineSpec

    spec = TurbineSpec(rated_power_kw=1800.0)
    seen: List[bool] = []
    original = WindFarmSimulator.start

    def start(self: WindFarmSimulator, time_step: float = 1.0) -> None:
        seen.append(all(model.spec == spec for model in self.turbines.values()))
        original(self, time_step)

    monkeypatch.setattr(WindFarmSimulator, "start", start)
    broker = _broker(tmp_path)
    broker.start(DataSourceConfig(mode=DataSourceMode.SIMULATION), SimulationConfig(turbineCount=2, timeStep=1.0),
                 run_loop=True, backfill_days=60 / 86400, turbine_spec=spec)
    broker.stop()
    assert seen == [True]


def test_measured_wind_is_not_applied_when_no_backfill_starts(tmp_path: Path) -> None:
    """要回填卻沒有回填（已存的資料已經到現在）：實測風況不套用，原因寫出來。"""
    from simulator.wind_series import MeasuredWindPlayback, parse_csv

    first = _broker(tmp_path)
    _start(first)
    try:
        _wait(lambda: bool(_stamps(first)))
    finally:
        first.stop()
    begin = utc_now().replace(second=0, microsecond=0)
    lines = ["timestamp,wind_speed,wind_direction,ambient_temp,ti",
             *[f"{(begin + timedelta(minutes=10 * i)).isoformat()},4.2,200,15,0.08" for i in range(5)]]
    playback = MeasuredWindPlayback(series=parse_csv("\n".join(lines), timezone_name="UTC"), alignment="absolute")
    second = _broker(tmp_path)
    second.start(DataSourceConfig(mode=DataSourceMode.SIMULATION), SimulationConfig(turbineCount=2, timeStep=1.0),
                 run_loop=True, backfill_days=1.0, measured_wind=playback)
    try:
        assert second.simulator is not None and second.simulator.wind_model.get_status()["mode"] != "measured"
        status = second.backfill_status()
        assert status["note"] == "已存的資料已經到現在，沒有回填；實測風況沒有套用"
        assert status["max_days"] == second.archive_days
    finally:
        second.stop()


# ── 3. 保留期也看資料時鐘 ─────────────────────────────────────────────────


def test_retention_runs_every_data_clock_day_as_well_as_every_real_hour() -> None:
    day = datetime(2026, 3, 1, tzinfo=UTC)
    assert DataBroker._retention_due(3601, None, None), "每實際小時一次（照舊）"
    assert not DataBroker._retention_due(600, day + timedelta(hours=23), day)
    assert DataBroker._retention_due(600, day + timedelta(days=1), day), "資料時鐘往前一天"
    assert not DataBroker._retention_due(600, day + timedelta(days=2), None), "還沒記過上次的資料時鐘"


# ── 4. 端點 ───────────────────────────────────────────────────────────────


def test_backfill_endpoints_are_supervisor_only_and_check_the_request(monkeypatch: pytest.MonkeyPatch,
                                                                    tmp_path: Path) -> None:
    from modules.auth.dependencies import require_roles
    from server.routers import operations

    for path in ("/api/operations/backfill",):
        routes = [r for r in operations.router.routes if getattr(r, "path", None) == path]
        assert {m for r in routes for m in r.methods} == {"GET", "POST"}  # type: ignore[attr-defined]
        for route in routes:
            names = {getattr(dep.dependency, "__qualname__", "") for dep in route.dependencies}  # type: ignore[attr-defined]
            assert any("require_roles" in name for name in names), "永遠強制的主管"
    assert require_roles is not None

    broker = _broker(tmp_path)
    monkeypatch.setattr(operations, "get_broker", lambda: broker)
    for days, status in (("x", 422), (0, 422), (-1, 422), (broker.archive_days + 1, 422)):
        with pytest.raises(HTTPException) as caught:
            asyncio.run(operations.start_backfill({"days": days}))
        assert caught.value.status_code == status
    broker._source_kind = "live"
    with pytest.raises(HTTPException) as caught:
        asyncio.run(operations.start_backfill({"days": 1}))
    assert caught.value.status_code == 409, "接實際資料時不能回填"
    with pytest.raises(HTTPException) as caught:
        asyncio.run(operations.start_backfill({"days": 1, "wind_series_id": 999}))
    assert caught.value.status_code == 409, "（還是接實際資料：先擋）"
    broker._source_kind = None
    with pytest.raises(HTTPException) as caught:
        asyncio.run(operations.start_backfill({"days": 1, "wind_series_id": 999}))
    assert caught.value.status_code == 404, "沒有這份實測風況序列"
    assert asyncio.run(operations.backfill_status())["active"] is False


def test_time_scale_cannot_be_changed_while_backfilling(monkeypatch: pytest.MonkeyPatch) -> None:
    from server.routers import config

    class _Broker:
        simulator = WindFarmSimulator(turbine_count=1)

    _Broker.simulator.begin_backfill(datetime(2026, 3, 1, tzinfo=UTC))
    monkeypatch.setattr(config, "get_broker", lambda: _Broker())
    with pytest.raises(HTTPException) as caught:
        asyncio.run(config.set_time_scale({"time_scale": 10}))
    assert caught.value.status_code == 409
    assert _Broker.simulator.time_scale == 1.0
