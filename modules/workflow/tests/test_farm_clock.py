"""工單的時間用風場時鐘（WMOM-20261129-01，DEC-20261202-04）。

仿真風場有自己的時鐘（回填時在過去、加速時跑在前面、停過之後落在後面）。工單的建立 / 派工 / 開工 / 完工 / 結案
時間要和事件、讀值、準備卡、收支用同一個時鐘。workflow 不 import monitoring：伺服器登記時鐘的來源。

1. 沒有登記、別的風場、來源出錯：實際時間
2. 有風場時鐘：建立與每次狀態轉換的時間戳、事件紀錄、進度備註、業務編號的年月都用它；一次操作裡的時間戳
   是同一個時刻。當日工作表是人的工作日誌，照實際的日期
3. 時間不往回：新工單的建立時間不早於這座風場最後一張工單（對外 API 的游標靠它）；各階段的時間不早於上一階段
"""

from __future__ import annotations

import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterator, Optional
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

from modules.workflow import clock
from modules.workflow.domain import FollowupKind, WorkOrderType
from modules.workflow.repository import WorkOrderRepository, get_repository
from modules.workflow.repository.day_work_form_repository import DayWorkFormRepository
from modules.workflow.repository.orm_models import ProgressNoteORM, WorkOrderEventLogORM
from modules.workflow.repository.work_order_repository import clear_engine_cache_for_test

UTC = timezone.utc
FARM = "farm-a"
# 風場時鐘在過去（歷史回填中）：2025-11-30 23:50 UTC＝台北 12 月 1 日 07:50
FARM_T0 = datetime(2025, 11, 30, 23, 50, tzinfo=UTC)


class FakeFarm:
    """可以手動撥的風場時鐘；只有 ``FARM`` 這座風場有。"""

    def __init__(self) -> None:
        self.moment: Optional[datetime] = FARM_T0
        self.calls: Dict[str, int] = {}

    def __call__(self, farm_id: str) -> Optional[datetime]:
        self.calls[farm_id] = self.calls.get(farm_id, 0) + 1
        return self.moment if farm_id == FARM else None

    def advance(self, **delta: float) -> datetime:
        assert self.moment is not None
        self.moment += timedelta(**delta)
        return self.moment


@pytest.fixture
def repo(tmp_path: Path) -> Iterator[WorkOrderRepository]:
    clear_engine_cache_for_test()
    yield get_repository(str(tmp_path / "wind_farm.db"))
    clear_engine_cache_for_test()
    clock.set_farm_clock(None)


@pytest.fixture
def farm() -> Iterator[FakeFarm]:
    fake = FakeFarm()
    clock.set_farm_clock(fake)
    yield fake
    clock.set_farm_clock(None)


def _make(repo: WorkOrderRepository, farm_id: str = FARM, turbine_id: str = "WT001", **overrides):
    base = dict(farm_id=farm_id, turbine_id=turbine_id, type=WorkOrderType.CORRECTIVE, title="軸承過熱",
                description="主軸承溫度 75°C")
    base.update(overrides)
    return repo.create(**base)


def _is_now(moment: datetime) -> bool:
    return abs((datetime.now(tz=UTC) - moment).total_seconds()) < 30


# ── 1. 沒有風場時鐘：實際時間 ────────────────────────────────────────────────


def test_without_a_registered_clock_times_are_real(repo: WorkOrderRepository) -> None:
    assert clock.get_farm_clock() is None
    order = _make(repo)
    assert _is_now(order.created_at) and order.updated_at == order.created_at
    done = repo.transition(order.id, "dispatch", actor_id=uuid4(), assignee_id=uuid4())
    assert _is_now(done.dispatched_at)
    assert order.business_key.split("-")[2] == datetime.now(tz=UTC).strftime("%Y%m")


def test_other_farms_and_a_failing_clock_fall_back_to_real_time(repo: WorkOrderRepository, farm: FakeFarm) -> None:
    other = _make(repo, farm_id="farm-b")          # 這座風場沒有時鐘（不是作用中的仿真風場）
    assert _is_now(other.created_at) and farm.calls["farm-b"] >= 1

    def broken(_farm_id: str) -> Optional[datetime]:
        raise RuntimeError("clock is down")

    clock.set_farm_clock(broken)                    # 時鐘取不到：工單照樣建得了，用實際時間
    assert _is_now(_make(repo, turbine_id="WT002").created_at)
    clock.set_farm_clock(lambda _farm_id: FARM_T0.replace(tzinfo=None))   # 沒帶時區：當成 UTC
    assert clock.farm_now(FARM) == FARM_T0


# ── 2. 風場時鐘 ──────────────────────────────────────────────────────────────


def test_every_timestamp_of_a_work_order_is_on_the_farm_clock(repo: WorkOrderRepository, farm: FakeFarm) -> None:
    tech = uuid4()
    order = _make(repo, assignee_id=tech)
    assert order.created_at == order.updated_at == FARM_T0
    assert order.business_key.split("-")[2] == "202511", "業務編號的年月是建立時間（風場時鐘）的"

    dispatched = repo.transition(order.id, "dispatch", actor_id=tech)
    assert dispatched.dispatched_at == dispatched.updated_at == FARM_T0      # 風場時鐘沒走：同一個時刻
    started = repo.transition(order.id, "start_work", actor_id=tech)
    t_start = farm.moment
    noted_at = farm.advance(minutes=20)
    repo.transition(order.id, "update_progress", actor_id=tech, note="拆下軸承")
    t_finish = farm.advance(hours=2)
    finished = repo.transition(order.id, "finish", actor_id=tech, actual_hours=2.3,
                               followup_kind=FollowupKind.NONE, work_summary="完成")
    t_close = farm.advance(minutes=5)
    closed = repo.transition(order.id, "approve_all")

    assert started.started_at == t_start
    assert finished.finished_at == finished.updated_at == t_finish
    assert closed.closed_at == closed.updated_at == t_close
    assert (closed.created_at, closed.dispatched_at, closed.started_at, closed.finished_at) == (
        FARM_T0, FARM_T0, t_start, t_finish), "之前的階段不被後面的轉換改掉"
    assert (closed.finished_at - closed.started_at) == timedelta(hours=2, minutes=20), "工期是風場時鐘走的時間"

    with repo._sessionmaker() as sess:
        events = list(sess.execute(select(WorkOrderEventLogORM).where(
            WorkOrderEventLogORM.work_order_id == str(order.id)).order_by(WorkOrderEventLogORM.id)).scalars())
        notes = list(sess.execute(select(ProgressNoteORM)).scalars())
    stamps = [e.occurred_at.replace(tzinfo=UTC) for e in events]
    assert [e.event_type for e in events] == ["created", "dispatch", "start_work", "update_progress", "finish",
                                              "approve_all"]
    assert stamps == [FARM_T0, FARM_T0, t_start, noted_at, t_finish, t_close]
    assert notes[0].timestamp.replace(tzinfo=UTC) == noted_at
    assert not any(_is_now(stamp) for stamp in stamps)

    # 當日工作表是人的工作日誌，前端開的是實際「今天」的那一張：完工記在實際的今天，不是風場時鐘的那一天
    day_forms = DayWorkFormRepository(repo._engine)
    today = datetime.now(tz=UTC).astimezone(ZoneInfo("Asia/Taipei")).date()
    form = day_forms.get_by_date(farm_id=FARM, employee_id=tech, work_date=today)
    assert form is not None and [a.note for a in form.activities] == [order.business_key]
    assert day_forms.get_by_date(farm_id=FARM, employee_id=tech, work_date=date(2025, 12, 1)) is None


def test_each_operation_reads_the_clock_once(repo: WorkOrderRepository, farm: FakeFarm) -> None:
    """一次操作裡的時間戳是同一個時刻：風場時鐘在操作中間往前走也一樣。"""
    ticking = {"n": 0}

    def tick(farm_id: str) -> Optional[datetime]:
        ticking["n"] += 1
        return FARM_T0 + timedelta(seconds=ticking["n"])

    clock.set_farm_clock(tick)
    order = _make(repo, assignee_id=uuid4())
    assert order.created_at == order.updated_at and ticking["n"] == 1
    done = repo.transition(order.id, "dispatch", actor_id=uuid4())
    assert done.dispatched_at == done.updated_at and ticking["n"] == 2
    assert clock.now() != done.updated_at, "操作結束後不再釘住"


# ── 3. 時間不往回 ────────────────────────────────────────────────────────────


def test_a_new_work_order_is_never_created_before_the_latest_one(repo: WorkOrderRepository, farm: FakeFarm) -> None:
    """改用風場時鐘之前開的工單記的是實際時間，可能在風場時鐘前面：新工單的建立時間不早於它，
    拿著游標輪詢的外部系統才看得到新工單。"""
    clock.set_farm_clock(None)
    legacy = _make(repo, turbine_id="WT001")                     # 實際時間（比風場時鐘晚一年）
    clock.set_farm_clock(farm)
    assert legacy.created_at > FARM_T0
    cursor = (legacy.created_at, legacy.business_key)
    assert repo.list_forward(farm_id=FARM, after=cursor) == []

    first = _make(repo, turbine_id="WT002")
    second = _make(repo, turbine_id="WT003")
    assert first.created_at == second.created_at == legacy.created_at, "不早於最後一張；風場時鐘追上之前都是這個時刻"
    page = repo.list_forward(farm_id=FARM, after=cursor)
    assert [o.business_key for o in page] == [first.business_key, second.business_key]
    assert legacy.business_key < first.business_key < second.business_key, "同一個時刻以業務編號分先後"

    # 業務編號的年月跟著實際記下的建立時間（被往後推的那個時刻），不是風場時鐘的 2025-11：
    # 同一個建立時間一定同一個年月，游標在同一個時刻裡靠編號的流水號分先後
    assert first.business_key.split("-")[2] == legacy.business_key.split("-")[2] != "202511"
    # 一張一張翻也不漏、不重複
    one = repo.list_forward(farm_id=FARM, after=cursor, limit=1)
    two = repo.list_forward(farm_id=FARM, after=(one[0].created_at, one[0].business_key), limit=1)
    assert [o.business_key for o in one + two] == [first.business_key, second.business_key]
    assert repo.list_forward(farm_id=FARM, after=(two[0].created_at, two[0].business_key)) == []

    # 風場時鐘追過去之後照常
    farm.moment = legacy.created_at + timedelta(hours=1)
    later = _make(repo, turbine_id="WT004")
    assert later.created_at == farm.moment
    assert repo.list_forward(farm_id=FARM, after=(second.created_at, second.business_key)) == [later]


def test_stage_times_never_go_backwards(repo: WorkOrderRepository, farm: FakeFarm) -> None:
    order = _make(repo, assignee_id=uuid4())
    farm.advance(hours=1)
    dispatched = repo.transition(order.id, "dispatch", actor_id=uuid4())
    farm.moment = FARM_T0 - timedelta(days=3)                    # 風場時鐘被撥回去（資料清掉重來）
    started = repo.transition(order.id, "start_work", actor_id=uuid4())
    assert started.started_at == dispatched.dispatched_at == FARM_T0 + timedelta(hours=1)
    repo.set_signoff_chain_id(order.id, uuid4())
    assert repo.get(order.id).updated_at == started.updated_at


def test_existing_farm_databases_get_the_created_index(tmp_path: Path) -> None:
    """既有的 farm DB（表已經在）也補上依建立時間的索引：``create_all`` 不會替既有的表加索引。"""
    clear_engine_cache_for_test()
    try:
        repository = get_repository(str(tmp_path / "old.db"))
        with repository._engine.begin() as conn:
            conn.exec_driver_sql("DROP INDEX ix_work_orders_farm_created")
        clear_engine_cache_for_test()
        repository = get_repository(str(tmp_path / "old.db"))
        with repository._engine.connect() as conn:
            names = {row[1] for row in conn.exec_driver_sql("PRAGMA index_list(wmom_work_orders)").fetchall()}
        assert "ix_work_orders_farm_created" in names
    finally:
        clear_engine_cache_for_test()
