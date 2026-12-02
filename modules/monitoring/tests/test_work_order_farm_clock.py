"""工單的時間用風場時鐘：即時風場這一側（WMOM-20261129-01，DEC-20261202-04）。

風場時鐘和實際時間可以差很多（歷史回填、時間倍率、伺服器停過）。工單原本記實際時間——回填期間開的工單都標在
回填的那幾個小時，和事件、準備卡對不上。工單模組那一側的行為在 ``modules/workflow/tests/test_farm_clock.py``。

1. 運維閉環自動開的單、人在畫面上做的操作、模擬維修班：時間都是風場時鐘
2. ``DataBroker.farm_clock``：即時模擬在跑＝模擬時鐘；沒在跑（批次中）＝最後一筆 Live 讀值的時間；真實 SCADA、
   沒有資料＝None（實際時間）
3. 伺服器的接線：只給啟用中的風場；給外部的工單時間也是風場時鐘
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

import pytest

from modules.workflow import clock, hooks
from modules.workflow.domain import WorkOrderStatus, WorkOrderType
from modules.workflow.repository import work_order_repository as wo_repo
from server import briefing
from server.crew import CrewConfig
from server.data_broker import DataBroker
from server.farm_registry import FarmRegistry
from simulator.time_utils import parse_iso

from .test_om_loop import FARM, T0, WIRE_BREAK, Farm

UTC = timezone.utc


@pytest.fixture
def farm(tmp_path: Path) -> Iterator[Farm]:
    f = Farm(tmp_path, turbines=3)
    try:
        yield f
    finally:
        hooks.clear_work_order_listeners()
        wo_repo.clear_engine_cache_for_test()


def _farm_time(farm: Farm) -> datetime:
    moment = farm.broker.live_clock()
    assert moment is not None
    return moment


def _far_from_real_time(moment: datetime) -> bool:
    return abs((datetime.now(tz=UTC) - moment).total_seconds()) > 86400


# ── 1. 工單的時間 ─────────────────────────────────────────────────────────


def test_orders_opened_by_the_loop_and_worked_by_people_use_the_farm_clock(farm: Farm) -> None:
    farm.drive(5)
    farm.inject(WIRE_BREAK, "WT001")
    farm.drive(30)
    (order,) = farm.orders()
    # 自動開的單：建立時間是跳機那一步的風場時鐘（2026-01-01 剛過午夜），不是實際的現在
    assert T0 < order.created_at <= _farm_time(farm) and _far_from_real_time(order.created_at)
    assert order.business_key.split("-")[2] == "202601"
    events = [e for e in farm.broker.storage.live_events(limit=500) if e.get("source") == "plc"]
    trip_at = min(parse_iso(str(e["timestamp"])) for e in events)
    assert abs((order.created_at - trip_at).total_seconds()) <= 1.0, "工單和它的跳機事件在同一個時鐘上"

    # 人派工、開工、完工：每一步是當下的風場時鐘
    farm.drive(600)
    started = farm.start(order)
    t_start = _farm_time(farm)
    farm.drive(1800)
    finished = farm.finish(started)
    assert started.dispatched_at == started.started_at == t_start
    assert finished.finished_at == _farm_time(farm)
    assert finished.finished_at - finished.started_at == timedelta(seconds=1800)
    assert order.created_at < started.started_at < finished.finished_at

    # 給外部的工單（對外 API、準備卡）帶的也是這些時間
    public = briefing.public_work_order(farm.repo.get(order.id))
    assert parse_iso(str(public["created_at"])) == order.created_at
    assert parse_iso(str(public["started_at"])) == t_start


def test_the_simulated_crew_stamps_farm_time_too(farm: Farm) -> None:
    farm.loop.crew.configure(CrewConfig.from_dict(
        {"enabled": True, "response_minutes": 10, "repair_minutes": 20, "inspection_minutes": 15}))
    farm.drive_slow(30)
    farm.inject(WIRE_BREAK, "WT001")
    farm.drive_slow(260)
    (order,) = farm.orders()
    assert order.status is WorkOrderStatus.CLOSED
    stamps = [order.created_at, order.dispatched_at, order.started_at, order.finished_at, order.closed_at]
    assert all(stamp is not None and _far_from_real_time(stamp) for stamp in stamps)
    assert stamps == sorted(stamps) and stamps[-1] <= _farm_time(farm)
    # 維修班的反應時間與工期是風場時鐘上的 10 分鐘與 20 分鐘（寫入歷史的間隔是 10 秒）
    assert timedelta(minutes=10) <= order.started_at - order.created_at <= timedelta(minutes=11)
    assert timedelta(minutes=20) <= order.finished_at - order.started_at <= timedelta(minutes=21)


# ── 2. 風場時鐘的來源 ─────────────────────────────────────────────────────


def test_farm_clock_follows_the_simulation_and_freezes_when_it_is_not_running(farm: Farm) -> None:
    farm.drive_slow(12)
    broker = farm.broker
    assert broker.farm_clock() == broker.live_clock() == T0 + timedelta(seconds=120)

    # 即時模擬暫停（批次中）：風場的時間沒有往前走，停在最後一筆寫進歷史的 Live 讀值
    sim = broker.simulator
    assert sim is not None
    sim._bulk_running = True
    try:
        assert broker.live_clock() is None
        frozen = broker.farm_clock()
        assert frozen is not None and T0 < frozen <= T0 + timedelta(seconds=120)
        first = farm.repo.create(farm_id=FARM, turbine_id="WT002", type=WorkOrderType.CORRECTIVE, title="x",
                                 description="")
        second = farm.repo.create(farm_id=FARM, turbine_id="WT003", type=WorkOrderType.CORRECTIVE, title="x",
                                  description="")
        assert first.created_at == second.created_at == frozen
    finally:
        sim._bulk_running = False
    # 繼續跑之後開的單排在後面：依建立時間翻頁的外部系統不會漏
    farm.drive_slow(3)
    later = farm.repo.create(farm_id=FARM, turbine_id="WT001", type=WorkOrderType.CORRECTIVE, title="x",
                             description="")
    assert later.created_at == _farm_time(farm) > second.created_at
    page = farm.repo.list_forward(farm_id=FARM, after=(second.created_at, second.business_key))
    assert [o.business_key for o in page] == [later.business_key]

    # 真實 SCADA：實際時間
    broker._source_kind = "live"
    assert broker.farm_clock() is None
    broker._source_kind = "simulation"


def test_a_farm_without_live_data_has_no_farm_clock(tmp_path: Path) -> None:
    registry = FarmRegistry(data_dir=tmp_path)
    registry.create_farm("empty", "Empty farm", turbine_count=2)
    registry.set_active_farm("empty")
    broker = DataBroker(farm_registry=registry)
    broker._init_farm_storage()
    assert broker.live_clock() is None and broker.farm_clock() is None


# ── 3. 伺服器的接線 ───────────────────────────────────────────────────────


def test_the_server_gives_the_farm_clock_to_the_active_farm_only(farm: Farm, monkeypatch) -> None:
    from server import app as server_app

    monkeypatch.setattr(server_app, "broker", farm.broker)
    farm.drive(30)
    assert server_app._farm_clock_for_workflow(FARM) == _farm_time(farm)
    assert server_app._farm_clock_for_workflow("other-farm") is None
    # 接上之後，別座風場的工單照實際時間
    clock.set_farm_clock(server_app._farm_clock_for_workflow)
    other = farm.repo.create(farm_id="other-farm", turbine_id="WT001", type=WorkOrderType.CORRECTIVE, title="x",
                             description="")
    mine = farm.repo.create(farm_id=FARM, turbine_id="WT001", type=WorkOrderType.CORRECTIVE, title="x", description="")
    assert not _far_from_real_time(other.created_at) and mine.created_at == _farm_time(farm)


def test_past_orders_at_the_same_moment_are_split_by_their_key(farm: Farm) -> None:
    """風場時鐘停著時連續開的工單建立時間相同：準備卡的「以前的工單」只列編號在前面的，後開的不算以前。"""
    farm.drive_slow(6)
    sim = farm.broker.simulator
    assert sim is not None
    sim._bulk_running = True
    try:
        orders = [farm.repo.create(farm_id=FARM, turbine_id="WT001", type=WorkOrderType.CORRECTIVE, title="x",
                                   description="", source_alarm_code=code) for code in ("240", "262", "228")]
    finally:
        sim._bulk_running = False
    first, second, third = orders
    assert first.created_at == second.created_at == third.created_at

    def past(order) -> list:
        return [o.business_key for o in briefing.past_orders(farm.repo, FARM, ["WT001"], order,
                                                             before=order.created_at)]

    assert past(first) == []
    assert past(second) == [first.business_key]
    assert past(third) == [second.business_key, first.business_key], "新的在前"


def test_the_farm_clock_registration_does_not_leak_between_tests() -> None:
    """``conftest.py`` 在每個測試後取消登記：上一個測試的風場收掉了，這裡的工單不該拿到它的時間。

    要和這個檔案前面的測試一起跑才有意義（它們的 ``Farm`` 都登記了時鐘）；單獨跑時預設就是沒有登記。
    """
    assert clock.get_farm_clock() is None
