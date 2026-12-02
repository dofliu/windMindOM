"""持續的警報開工單（WMOM-20261126-10，DEC-20261202-06）。

A 級警報不會讓機組停機：運維閉環原本只對跳機與 A039 開單，長跑時定子溫度感測器漂移的警報 264 響了兩天半
沒有人修。現在同一個警報在過去 24 小時內成立的時間累計超過設定的時數（預設 4 小時）、現在還成立、那台機組
又沒有未結案的工單時，開一張一般優先的故障維修工單。

1. 成立了多久：由可觀測的 PLC 事件算（一直響著的、反覆響的、起點之前就成立的）
2. 持續的警報開一張工單；沒到時數不開；工單只寫看得到的東西；有出發前準備卡
3. 完工修好，警報解除，不再開；模擬維修班照樣接手
4. 那台機組有未結案的工單時不開；結案之後才開。警報的工單還沒有人接手就跳機：撤掉它、改開跳機的工單
5. 同一個警報碼 24 小時內開過就不再開；過了才再開
6. 只算 A 級警報（不含 A039）；一台機組一次一張，挑成立最久的
7. 關掉、即時模擬沒在跑：不開
8. 設定：檢查、存在風場 DB、端點只給主管
"""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterator, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from modules.workflow import hooks
from modules.workflow.domain import Priority, WorkOrderStatus, WorkOrderType
from modules.workflow.repository import work_order_repository as wo_repo
from server import om_loop
from server.om_loop import AlarmOrderConfig, alarm_active_seconds
from server.routers import operations as ops
from server.storage import is_observable_event
from simulator.time_utils import iso_utc

from .test_om_loop import BOSS, FARM, T0, WIRE_BREAK, Farm

UTC = timezone.utc
DRIFT = "stator_temp_sensor_drift"     # 定子溫度感測器漂移：讀值偏高，警報 264（140 °C）、跳機 244（150 °C）
# 風速 11 m/s、氣溫 25 °C 時 WT001 的定子約 58–62 °C；漂移量＝嚴重度 × 100 °C。0.84 讓讀值落在 142–146 °C：
# 警報一直成立（低於 137 °C 才解除）、到不了跳機
DRIFT_SEVERITY = 0.84
HOUR = 360                             # drive_slow 一步 10 秒


@pytest.fixture
def farm(tmp_path: Path) -> Iterator[Farm]:
    f = Farm(tmp_path, turbines=3)
    sim = f.broker.simulator
    assert sim is not None
    sim.wind_model.set_override(wind_speed=11.0, wind_direction=180.0, ambient_temp=25.0)
    f.loop.alarm_orders = AlarmOrderConfig(enabled=True, hours=1.0)   # 測試用 1 小時（預設 4 小時）
    try:
        yield f
    finally:
        hooks.clear_work_order_listeners()
        wo_repo.clear_engine_cache_for_test()


def _drift(farm: Farm, turbine_id: str = "WT001") -> None:
    sim = farm.broker.simulator
    assert sim is not None
    assert sim.fault_engine.inject(DRIFT, turbine_id, severity_rate=0.05, initial_severity=DRIFT_SEVERITY,
                                   max_severity=DRIFT_SEVERITY)


@pytest.fixture
def ringing(farm: Farm) -> Farm:
    """WT001 的警報 264 剛開始響（還沒到開單的時數），機組照常發電。"""
    farm.drive_slow(120)
    _drift(farm)
    farm.drive_slow(30)
    assert farm.model().plc.active_codes() == {264: "A"} and farm.model().tur_state == 6, (
        "測試前提：漂移讓定子溫度 1 的讀值落在警報（140 °C）與跳機（150 °C）之間。熱模型或漂移量改了的話，"
        "調 DRIFT_SEVERITY 或固定的風速 / 氣溫")
    assert farm.orders() == []
    return farm


def _now(farm: Farm) -> datetime:
    moment = farm.broker.live_clock()
    assert moment is not None
    return moment


# ── 1. 成立了多久 ────────────────────────────────────────────────────────────


def test_active_time_is_counted_from_the_alarm_events() -> None:
    start, now = T0, T0 + timedelta(hours=24)

    def at(hours: float) -> datetime:
        return start + timedelta(hours=hours)

    # 這段時間沒有任何事件：起點之前就成立、一直沒解除
    assert alarm_active_seconds([], start, now) == 24 * 3600
    # 20 小時前成立，一直響到現在
    assert alarm_active_seconds([(at(4), True)], start, now) == 20 * 3600
    # 起點時成立著、第 2 小時解除、第 23 小時又成立
    assert alarm_active_seconds([(at(2), False), (at(23), True)], start, now) == 3 * 3600
    # 反覆響：每小時響 20 分鐘，最後一次還沒解除
    flapping = [(at(h + m), kind) for h in range(24) for m, kind in ((0.0, True), (1 / 3, False))][:-1]
    assert alarm_active_seconds(flapping, start, now) == pytest.approx(23 * 1200 + 3600)
    # 連續兩筆成立（中間的解除事件沒記到）：不重複算；時間在範圍外的夾回範圍內
    assert alarm_active_seconds([(at(10), True), (at(12), True)], start, now) == 14 * 3600
    assert alarm_active_seconds([(at(-5), True)], start, now) == 24 * 3600
    assert alarm_active_seconds([(at(30), True)], start, now) == 0


def test_spans_read_only_this_turbines_alarm_events(farm: Farm) -> None:
    """讀的是歷史裡的 PLC 事件：別台機組、別的碼、跳機、閉環自己的事件都不算；事件多到要分頁也一樣。"""
    farm.drive_slow(3)
    broker = farm.broker
    now = T0 + timedelta(hours=30)
    since = now - timedelta(hours=24)

    def plc(turbine: str, kind: str, code: int, hours: float, **extra: object) -> None:
        broker.storage.record_event(
            event_type="fault", source="plc", title=f"{kind} {code}", turbine_id=turbine,
            payload={"kind": kind, "code": code, "level": "A", "text": f"text {code}", "eventId": f"A_{code}",
                     **extra},
            timestamp=iso_utc(T0 + timedelta(hours=hours)), session_id=broker._session_id)

    plc("WT001", "alarm_raised", 264, 2.0)              # 起點（第 6 小時）之前成立……
    plc("WT001", "alarm_cleared", 264, 10.0)            # ……第 10 小時解除：算 4 小時
    plc("WT001", "alarm_raised", 264, 27.0, value=141.2, setpoint=140.0)   # 又成立到現在：3 小時
    plc("WT001", "alarm_raised", 265, 29.0)
    plc("WT002", "alarm_raised", 264, 7.0)              # 別台機組
    plc("WT001", "trip", 264, 8.0)                      # 不是警報的成立 / 解除
    plc("WT001", "alarm_raised", 420, 8.0)              # 沒問到的碼
    broker.storage.record_event(event_type="maintenance", source="workflow", title="x", turbine_id="WT001",
                                payload={"kind": "alarm_cleared", "code": 264},
                                timestamp=iso_utc(T0 + timedelta(hours=28)), session_id=broker._session_id)

    spans = farm.loop._alarm_spans("WT001", [264, 265, 273], since, now)
    assert spans[264].seconds == 7 * 3600 and spans[265].seconds == 3600
    assert spans[264].last_raised == T0 + timedelta(hours=27)
    assert (spans[264].value, spans[264].setpoint, spans[264].text, spans[264].event_id) == (
        141.2, 140.0, "text 264", "A_264")
    # 273 現在成立、這段時間沒有任何事件：整段都成立著
    assert spans[273].seconds == 24 * 3600 and spans[273].last_raised is None and spans[273].text is None

    # 一頁裝不下時接著讀
    old = om_loop._ALARM_EVENT_PAGE
    om_loop._ALARM_EVENT_PAGE = 2
    try:
        assert farm.loop._alarm_spans("WT001", [264], since, now)[264].seconds == 7 * 3600
    finally:
        om_loop._ALARM_EVENT_PAGE = old


# ── 2. 持續的警報開一張工單 ──────────────────────────────────────────────────


def test_a_standing_alarm_opens_one_normal_corrective_order(ringing: Farm) -> None:
    farm = ringing
    farm.drive_slow(HOUR - 60)          # 響了 55 分鐘：還沒到
    assert farm.orders() == [] and farm.model().plc.active_codes() == {264: "A"}
    farm.drive_slow(HOUR // 2)          # 過了一小時，下一次檢查（每 10 分鐘）就開
    (order,) = farm.orders()
    assert (order.type, order.status, order.priority, order.source_alarm_code, order.created_by) == (
        WorkOrderType.CORRECTIVE, WorkOrderStatus.DRAFT, Priority.NORMAL, "264", None)
    assert order.turbine_id == "WT001" and "A_264" in order.title and "警報持續" in order.title
    assert "過去 24 小時內成立 1." in order.description and "訊號值" in order.description
    # 開單的時刻是風場時鐘；警報沒有讓機組停下來，開單也沒有
    assert T0 + timedelta(hours=1) < order.created_at <= _now(farm)
    assert farm.model().tur_state == 6 and not farm.model().service_mode

    # 工單開著的時候不再開第二張；別台機組沒有警報、沒有工單
    farm.drive_slow(2 * HOUR)
    assert [o.business_key for o in farm.orders()] == [order.business_key]
    (note,) = [e for e in farm.broker.storage.query_events(limit=200) if e["source"] == "workflow"]
    assert note["title"] == f"Work order opened: {order.business_key}"
    assert note["payload"]["reason"] == "standing_alarm" and note["payload"]["alarmCode"] == 264
    assert not is_observable_event(note)


def test_the_order_and_its_card_carry_only_what_can_be_observed(ringing: Farm) -> None:
    farm = ringing
    farm.drive_slow(HOUR + 60)
    (order,) = farm.orders()
    text = (order.title + order.description).lower()
    for leak in (DRIFT, "drift", "sensor", "scenario", "inject", "漂移", "感測器", "注入", "情境", "故障情境"):
        assert leak not in text, leak
    # 故障維修工單：建單就有出發前準備卡（故障出勤卡），以這個警報碼為題
    farm.drive_slow(3)
    farm.loop.wait_briefings()
    stored = farm.broker.storage.get_briefing(str(order.id))
    assert stored is not None and stored["kind"] == "fault_dispatch"
    assert stored["card"]["work_order"]["source_alarm_code"] == 264


# ── 3. 完工修好 ──────────────────────────────────────────────────────────────


def test_finishing_the_order_repairs_the_fault_and_the_alarm_stops(ringing: Farm) -> None:
    farm = ringing
    farm.drive_slow(HOUR + 60)
    (order,) = farm.orders()
    started = farm.start(order)
    farm.drive_slow(30)
    assert farm.model().service_mode, "開工：機組進維修模式"
    farm.finish(started)
    assert farm.faults() == [], "帶 264 的工單修掉預期會送出 264 的故障"
    farm.repo.transition(order.id, "approve_all")
    farm.until_producing()
    farm.drive_slow(3 * HOUR)
    assert farm.model().plc.active_codes() == {} and len(farm.orders()) == 1
    # 不對外的故障紀錄記得是哪張工單修的
    (case,) = farm.broker.fault_records.cases()
    assert case["fault_id"] == DRIFT and case["cleared_by"] == f"work_order:{order.business_key}"


def test_the_simulated_crew_takes_the_order_like_any_other(ringing: Farm) -> None:
    """沒有人處理時，模擬維修班照樣接手：開工（機組進維修模式）、完工修好、結案；警報不再響。"""
    from server.crew import CrewConfig

    farm = ringing
    farm.loop.crew.configure(CrewConfig.from_dict(
        {"enabled": True, "response_minutes": 10, "repair_minutes": 20, "inspection_minutes": 15}))
    farm.drive_slow(2 * HOUR)
    (order,) = farm.orders()
    assert order.source_alarm_code == "264" and order.status is WorkOrderStatus.CLOSED
    assert timedelta(minutes=10) <= order.started_at - order.created_at <= timedelta(minutes=12)
    assert farm.faults() == []
    farm.until_producing()
    farm.drive_slow(HOUR)
    assert farm.model().plc.active_codes() == {} and len(farm.orders()) == 1
    # 修的那半小時算非計畫停機
    availability = farm.loop.availability(T0, _now(farm))
    (row,) = [r for r in availability["turbines"] if r["turbine_id"] == "WT001"]
    assert 0.3 <= row["unplanned_downtime_hours"] <= 0.6 and row["planned_downtime_hours"] == 0


# ── 4. 已有未結案的工單 ──────────────────────────────────────────────────────


def test_no_alarm_order_while_the_turbine_has_an_open_order(ringing: Farm) -> None:
    farm = ringing
    inspection = farm.repo.create(farm_id=FARM, turbine_id="WTG-01", type=WorkOrderType.INSPECTION,
                                  title="半年定檢", description="")
    farm.drive_slow(2 * HOUR)
    assert [o.business_key for o in farm.orders()] == [inspection.business_key], "定檢還開著：不另開"
    farm.repo.transition(inspection.id, "cancel", actor_id=BOSS, cancel_reason="改期")
    farm.drive_slow(HOUR // 4)
    orders = farm.orders()
    assert len(orders) == 2 and orders[-1].source_alarm_code == "264", "定檢撤掉、警報還在：下一次檢查就開"


def test_a_trip_replaces_an_alarm_order_nobody_has_taken(ringing: Farm) -> None:
    """警報的工單還在已開單、機組就跳機了：撤掉它，改開跳機的工單——一次停機還是一張，但以跳機為準。"""
    farm = ringing
    farm.drive_slow(HOUR + 60)
    (alarm_order,) = farm.orders()
    farm.inject(WIRE_BREAK)                      # 另一個故障：幾秒內鎖存跳機 242
    farm.drive(60)
    assert farm.model().maintenance_lock
    alarm_order, trip_order = farm.orders()
    assert alarm_order.status is WorkOrderStatus.CANCELLED
    assert alarm_order.cancel_reason == "機組跳機，改由跳機的工單處理（T_242）"
    assert (trip_order.source_alarm_code, trip_order.status) == ("242", WorkOrderStatus.DRAFT)
    assert "T_242" in trip_order.title and "警報持續" not in trip_order.title
    notes = [e["title"] for e in farm.broker.storage.query_events(limit=200) if e["source"] == "workflow"]
    assert f"Work order superseded: {alarm_order.business_key}" in notes

    # 跳機的工單修掉斷線；264 還在響——被取代的那張不算「處理過」，下一次檢查就再開
    farm.finish(farm.start(trip_order))
    farm.repo.transition(trip_order.id, "approve_all")
    assert farm.faults() == [DRIFT]
    farm.until_producing()
    farm.drive_slow(HOUR // 2)
    assert farm.model().plc.active_codes() == {264: "A"}
    assert [(o.source_alarm_code, o.status) for o in farm.orders()] == [
        ("264", WorkOrderStatus.CANCELLED), ("242", WorkOrderStatus.CLOSED), ("264", WorkOrderStatus.DRAFT)]


def test_a_trip_leaves_alarm_orders_that_someone_took_and_orders_people_opened(ringing: Farm) -> None:
    farm = ringing
    farm.drive_slow(HOUR + 60)
    (alarm_order,) = farm.orders()
    farm.repo.transition(alarm_order.id, "dispatch", actor_id=BOSS, assignee_id=BOSS)   # 有人派了工
    farm.inject(WIRE_BREAK)
    farm.drive(60)
    (order,) = farm.orders()
    assert order.status is WorkOrderStatus.DISPATCHED and farm.model().maintenance_lock, "照舊：不另開跳機的工單"

    # 人開的故障維修工單（帶 A 級的警報碼、還在已開單）也不撤
    farm.repo.transition(order.id, "cancel", actor_id=BOSS, cancel_reason="x")
    manual = farm.repo.create(farm_id=FARM, turbine_id="WTG-02", type=WorkOrderType.CORRECTIVE, title="定子溫度偏高",
                              description="警報持續成立，系統自動開單。（人抄的）", source_alarm_code="264",
                              created_by=BOSS)
    farm.inject(WIRE_BREAK, "WT002")
    farm.drive(60)
    assert farm.model("WT002").maintenance_lock
    assert farm.repo.get(manual.id).status is WorkOrderStatus.DRAFT
    assert [o.turbine_id for o in farm.orders() if o.source_alarm_code == "242"] == []


# ── 5. 同一個警報碼一天最多一張 ──────────────────────────────────────────────


def test_the_same_alarm_is_not_reopened_within_the_window(ringing: Farm, monkeypatch) -> None:
    """工單結案之後同一個警報又響（沒修到、環境造成的、或新的故障）：往回看的那段時間裡開過就不再開。"""
    monkeypatch.setattr(om_loop, "ALARM_WINDOW_S", 3 * 3600.0)     # 測試把 24 小時縮成 3 小時
    farm = ringing
    farm.drive_slow(HOUR + 60)
    (first,) = farm.orders()
    farm.finish(farm.start(first))
    farm.repo.transition(first.id, "approve_all")
    finished_at = _now(farm)
    _drift(farm)                                                   # 同一個警報又響
    farm.until_producing()
    farm.drive_slow(2 * HOUR)
    assert farm.model().plc.active_codes() == {264: "A"}
    assert len(farm.orders()) == 1, "又響了一個多小時，但三小時內才處理過：不開"
    farm.drive_slow(HOUR + HOUR // 2)
    orders = farm.orders()
    assert len(orders) == 2 and orders[-1].source_alarm_code == "264"
    assert orders[-1].created_at - finished_at >= timedelta(hours=3)


def test_recent_orders_count_per_turbine_under_either_name(farm: Farm, monkeypatch) -> None:
    """「24 小時內開過」是每台機組各自算的；人用畫面上的名稱（WTG-01）開的也算。"""
    farm.drive_slow(3)
    for turbine in ("WT001", "WT002"):
        monkeypatch.setattr(farm.model(turbine).plc, "active_codes", lambda: {264: "A"})
    handled = farm.repo.create(farm_id=FARM, turbine_id="WTG-01", type=WorkOrderType.CORRECTIVE, title="定子溫度",
                               description="", source_alarm_code="264", created_by=BOSS)
    farm.repo.transition(handled.id, "cancel", actor_id=BOSS, cancel_reason="看過了，環境溫度高")
    farm.loop._last_alarm_check = None
    opened = farm.loop.ensure_alarm_work_orders(_now(farm))
    assert [(o.turbine_id, o.source_alarm_code) for o in opened] == [("WT002", "264")]


# ── 6. 哪些警報算 ────────────────────────────────────────────────────────────


def test_only_level_a_alarms_count_and_the_longest_one_is_picked(farm: Farm, monkeypatch) -> None:
    farm.drive_slow(3)
    model = farm.model()
    active: Dict[int, str] = {}
    monkeypatch.setattr(model.plc, "active_codes", lambda: dict(active))
    now = _now(farm)

    def raised(code: int, hours_ago: float) -> None:
        farm.broker.storage.record_event(
            event_type="fault", source="plc", title=f"Alarm: A_{code}", turbine_id="WT001",
            payload={"kind": "alarm_raised", "code": code, "level": "A", "text": f"text {code}",
                     "eventId": f"A_{code}", "value": 1.0, "setpoint": 0.5},
            timestamp=iso_utc(now - timedelta(hours=hours_ago)), session_id=farm.broker._session_id)

    def check() -> List[Optional[str]]:
        farm.loop._last_alarm_check = None
        return [o.source_alarm_code for o in farm.loop.ensure_alarm_work_orders(_now(farm))]

    # 跳機（T1 / T2）走跳機開單那條路，A039 也是：這裡不算，連歷史都不查
    for code in (242, 326, 39):
        raised(code, 5.0)
    active.update({242: "T1", 326: "T2", 39: "A"})
    assert check() == [] and farm.orders() == []

    # 兩個 A 級警報都到了時數：一次只開一張，挑成立最久的
    raised(273, 3.0)
    raised(420, 2.0)
    raised(417, 0.5)                    # 還沒到
    active.clear()
    active.update({273: "A", 420: "A", 417: "A"})
    assert check() == ["273"]
    (order,) = farm.orders()
    assert "A_273 text 273" in order.title and "成立 3.0 小時" in order.description
    assert "訊號值 1.0、設定值 0.5" in order.description
    assert check() == [], "那張還開著"
    # 結案之後輪到下一個；273 一天內開過，不再開
    farm.repo.transition(order.id, "cancel", actor_id=BOSS, cancel_reason="x")
    assert check() == ["420"]
    farm.repo.transition(farm.orders()[-1].id, "cancel", actor_id=BOSS, cancel_reason="x")
    assert check() == [], "273、420 都開過了，417 還沒到時數"


def test_an_alarm_older_than_the_window_is_described_without_a_start_time(farm: Farm, monkeypatch) -> None:
    """警報在往回看的那段時間之前就成立、一直沒解除：這段時間沒有它的事件，文字取警報目錄的。"""
    farm.drive_slow(3)
    monkeypatch.setattr(farm.model().plc, "active_codes", lambda: {264: "A"})
    farm.loop._last_alarm_check = None
    (order,) = farm.loop.ensure_alarm_work_orders(_now(farm))
    assert "A_264 Generator stator temperature 1 high" in order.title
    assert "成立 24.0 小時，這段時間沒有解除過" in order.description and "訊號值" not in order.description


# ── 7. 關掉、即時模擬沒在跑 ──────────────────────────────────────────────────


def test_nothing_opens_when_it_is_off_or_the_live_simulation_is_not_running(ringing: Farm) -> None:
    farm = ringing
    farm.loop.alarm_orders = AlarmOrderConfig(enabled=False, hours=1.0)
    farm.drive_slow(2 * HOUR)
    assert farm.orders() == [] and farm.model().plc.active_codes() == {264: "A"}

    farm.loop.alarm_orders = AlarmOrderConfig(enabled=True, hours=1.0)
    sim = farm.broker.simulator
    assert sim is not None
    sim._bulk_running = True                   # 產生情境的批次正在用模擬器
    try:
        farm.loop._last_alarm_check = None
        assert farm.loop.ensure_alarm_work_orders(T0 + timedelta(hours=9)) == []
    finally:
        sim._bulk_running = False
    farm.loop.enabled = False                  # 閉環沒開
    farm.loop._last_alarm_check = None
    assert farm.loop.ensure_alarm_work_orders(_now(farm)) == [] and farm.orders() == []

    farm.loop.enabled = True
    farm.drive_slow(HOUR // 4)
    assert [o.source_alarm_code for o in farm.orders()] == ["264"], "對照：打開之後下一次檢查就開"


def test_checks_run_at_most_every_ten_minutes_of_farm_time(farm: Farm, monkeypatch) -> None:
    farm.drive_slow(3)
    calls: List[datetime] = []
    monkeypatch.setattr(farm.model().plc, "active_codes", lambda: {264: "A"})
    monkeypatch.setattr(farm.loop, "_open_alarm_order",
                        lambda farm_id, turbine_id, alarms, clock, hours: calls.append(clock))
    start = _now(farm)
    farm.drive_slow(HOUR)
    assert 6 <= len(calls) <= 7 and calls[0] >= start
    assert all(b - a >= timedelta(seconds=om_loop.ALARM_CHECK_INTERVAL_S) for a, b in zip(calls, calls[1:]))
    # 開單出錯不能讓即時模擬停下來
    def broken(*_args: object) -> None:
        raise RuntimeError("database is locked")

    monkeypatch.setattr(farm.loop, "_open_alarm_order", broken)
    farm.drive_slow(HOUR // 3)
    assert farm.model().tur_state == 6


# ── 8. 設定 ──────────────────────────────────────────────────────────────────


def test_config_validation() -> None:
    assert AlarmOrderConfig().to_dict() == {"enabled": True, "hours": 4.0}
    assert AlarmOrderConfig.from_dict({"hours": 8}).to_dict() == {"enabled": True, "hours": 8.0}
    assert AlarmOrderConfig.from_dict({"enabled": False, "hours": 24}).enabled is False
    for bad in ({"hours": 0}, {"hours": -1}, {"hours": 24.5}, {"hours": "4"}, {"hours": True},
                {"hours": float("nan")}, {"enabled": "yes"}, {"window_hours": 12}):
        with pytest.raises(ValueError):
            AlarmOrderConfig.from_dict(bad)


def test_settings_endpoint_saves_to_the_farm_and_is_for_supervisors(farm: Farm, monkeypatch) -> None:
    monkeypatch.setattr(ops, "get_broker", lambda: farm.broker)
    monkeypatch.delenv("WMOM_AUTH_ENFORCE", raising=False)
    farm.drive_slow(3)
    assert asyncio.run(ops.alarm_order_settings()) == {"config": {"enabled": True, "hours": 1.0},
                                                       "window_hours": 24.0}
    body = asyncio.run(ops.set_alarm_order_settings({"enabled": True, "hours": 6}))
    assert body["config"] == {"enabled": True, "hours": 6.0} and farm.loop.alarm_orders.hours == 6.0
    # 存在風場 DB：即時模擬重新啟動時拿得回來
    farm.loop.alarm_orders = AlarmOrderConfig()
    farm.broker.apply_live_settings()
    assert farm.loop.alarm_orders.to_dict() == {"enabled": True, "hours": 6.0}
    for bad in ({"hours": 0}, {"enabled": 1}, {"minutes": 30}):
        with pytest.raises(HTTPException) as caught:
            asyncio.run(ops.set_alarm_order_settings(bad))
        assert caught.value.status_code == 422
    assert farm.loop.alarm_orders.hours == 6.0, "不合格的設定沒有套用"
    # 沒存過的風場：預設開、4 小時；存的設定壞了也用預設
    farm.broker.storage._get_conn().execute("DELETE FROM farm_settings")
    farm.broker.storage._get_conn().commit()
    farm.broker.apply_live_settings()
    assert farm.loop.alarm_orders.to_dict() == {"enabled": True, "hours": 4.0}
    farm.broker.storage.set_setting(farm.broker.SETTING_ALARM_ORDERS, {"hours": "soon"})
    farm.broker.apply_live_settings()
    assert farm.loop.alarm_orders.to_dict() == {"enabled": True, "hours": 4.0}

    # 閉環沒開：沒有這個設定可以改
    farm.loop.enabled = False
    with pytest.raises(HTTPException) as caught:
        asyncio.run(ops.alarm_order_settings())
    assert caught.value.status_code == 409
    # 只給主管（伺服器沒開強制登入也一樣）
    app = FastAPI()
    app.include_router(ops.router)
    client = TestClient(app)
    assert client.get("/api/operations/alarm-orders").status_code in (401, 403)
    assert client.put("/api/operations/alarm-orders", json={}).status_code in (401, 403)
