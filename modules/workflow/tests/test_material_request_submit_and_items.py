"""領料單：送簽被拒不留下簽核鏈；明細的料件要存在（WMOM-20261210-10）。

2026-12-10 完整功能測試找到的兩件事：

1. ``POST /api/workflow/material-requests/{id}/submit-for-approval`` 先建簽核鏈才做狀態轉換，
   送簽被拒（重複送簽 409、不存在的領料單 404）時鏈已經建好——員工層的待簽清單多出沒有主體、
   沒有人處理得掉的項目。
2. 明細的 ``item_id`` 不存在時照樣回 201，建出 sku / name 都是 null 的領料單。
"""

from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path
from typing import Iterator
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

from modules.workflow.domain import InvalidTransition  # noqa: E402
from modules.workflow.domain.inventory import MaterialRequestStatus, StockKind  # noqa: E402
from modules.workflow.repository import (  # noqa: E402
    MaterialRequestRepository,
    SignoffRepository,
    UnknownInventoryItem,
    WorkOrderRepository,
    get_inventory_repository,
    get_material_request_repository,
    get_repository,
    get_signoff_repository,
)
from modules.workflow.repository.orm_models import (  # noqa: E402
    SignoffChainORM,
    SignoffHistoryORM,
    SignoffStepORM,
)
from modules.workflow.repository.work_order_repository import (  # noqa: E402
    clear_engine_cache_for_test,
)
from modules.workflow.routers import (  # noqa: E402
    approval_router,
    material_request_router,
    router as workflow_router,
)
from modules.workflow.routers.approval_router import set_signoff_factories  # noqa: E402
from modules.workflow.routers.material_request_router import (  # noqa: E402
    set_material_request_factories,
)
from modules.workflow.routers.work_order_router import set_repository_factory  # noqa: E402

FARM = "changhua"


class _Farm:
    """一座測試用的風場：TestClient、資料庫路徑、一個有庫存的料件。"""

    def __init__(self, client: TestClient, db_path: str, item_id: UUID) -> None:
        self.client = client
        self.db_path = db_path
        self.item_id = item_id

    # ── 送請求 ──────────────────────────────────────────────────────

    def create(self, items: list[dict[str, object]] | None = None):
        body = {
            "farm_id": FARM,
            "requester_id": str(uuid4()),
            "items": items
            if items is not None
            else [{"item_id": str(self.item_id), "estimated_qty": 2, "stock_kind": "new"}],
        }
        return self.client.post("/api/workflow/material-requests", json=body)

    def submit(self, mr_id: object):
        return self.client.post(
            f"/api/workflow/material-requests/{mr_id}/submit-for-approval",
            params={"farm_id": FARM},
            json={"actor_id": str(uuid4())},
        )

    def pending(self, level: str = "employee") -> list[dict[str, object]]:
        resp = self.client.get(
            "/api/workflow/approvals/pending",
            params={"farm_id": FARM, "level": level},
        )
        assert resp.status_code == 200, resp.text
        return resp.json()["items"]

    def total_requests(self) -> int:
        resp = self.client.get("/api/workflow/material-requests", params={"farm_id": FARM})
        assert resp.status_code == 200, resp.text
        return resp.json()["total"]

    # ── 直接看資料庫 ────────────────────────────────────────────────

    def rows(self) -> dict[str, int]:
        """簽核鏈、各階、歷史紀錄各有幾列。"""
        repo = get_signoff_repository(self.db_path)
        with repo._sessionmaker() as sess:  # noqa: SLF001 — 測試直接數資料列
            return {
                "chains": sess.execute(select(func.count()).select_from(SignoffChainORM)).scalar_one(),
                "steps": sess.execute(select(func.count()).select_from(SignoffStepORM)).scalar_one(),
                "history": sess.execute(select(func.count()).select_from(SignoffHistoryORM)).scalar_one(),
            }


@pytest.fixture
def farm(tmp_path: Path) -> Iterator[_Farm]:
    clear_engine_cache_for_test()
    db_path = str(tmp_path / "wind_farm.db")

    def wo_factory(_farm_id: str) -> WorkOrderRepository:
        return get_repository(db_path)

    def sg_factory(_farm_id: str) -> SignoffRepository:
        return get_signoff_repository(db_path)

    def mr_factory(_farm_id: str) -> MaterialRequestRepository:
        return get_material_request_repository(db_path)

    set_repository_factory(wo_factory)
    set_signoff_factories(sg_factory, wo_factory, mr_factory)
    set_material_request_factories(mr_factory, sg_factory)

    app = FastAPI(title="material-request-submit-test")
    app.include_router(workflow_router)
    app.include_router(approval_router)
    app.include_router(material_request_router)

    inv_repo = get_inventory_repository(db_path)
    warehouse = inv_repo.create_warehouse(farm_id=FARM, name="W", is_default=True)
    item = inv_repo.create_item(
        sku="BRG-001",
        name="Generator bearing",
        description="Z72",
        unit="piece",
        farm_id=FARM,
        warehouse_id=warehouse.id,
        unit_cost=Decimal("450.00"),
        stock_new=10,
    )

    yield _Farm(TestClient(app), db_path, item.id)

    set_repository_factory(None)
    set_signoff_factories(None, None)
    set_material_request_factories(None, None)
    clear_engine_cache_for_test()


# ─────────────────────────────────────────────────────────────────────────
# 1. 送簽被拒不留下簽核鏈
# ─────────────────────────────────────────────────────────────────────────


def test_submitting_an_unknown_request_leaves_no_chain(farm: _Farm) -> None:
    """不存在的領料單送簽兩次：404，資料庫裡沒有鏈、待簽清單是空的。"""
    for _ in range(2):
        assert farm.submit(uuid4()).status_code == 404

    assert farm.rows() == {"chains": 0, "steps": 0, "history": 0}
    assert farm.pending() == []


def test_submitting_twice_leaves_one_chain(farm: _Farm) -> None:
    """重複送簽：第二、三次 409，仍然只有第一次建的那一條鏈。"""
    mr_id = farm.create().json()["id"]

    first = farm.submit(mr_id)
    assert first.status_code == 200, first.text
    chain_id = first.json()["signoff_chain_id"]
    after_first = farm.rows()
    assert after_first["chains"] == 1

    for _ in range(2):
        again = farm.submit(mr_id)
        assert again.status_code == 409, again.text

    assert farm.rows() == after_first
    pending = farm.pending()
    assert len(pending) == 1
    # 領料單指的還是第一條鏈
    detail = farm.client.get(f"/api/workflow/material-requests/{mr_id}", params={"farm_id": FARM})
    assert detail.json()["signoff_chain_id"] == chain_id
    assert detail.json()["status"] == "awaiting_approval"


def test_a_request_that_cannot_be_submitted_gets_no_chain(farm: _Farm) -> None:
    """已取消的領料單送簽：409，沒有鏈。"""
    mr_id = farm.create().json()["id"]
    cancelled = farm.client.post(
        f"/api/workflow/material-requests/{mr_id}/cancel",
        params={"farm_id": FARM},
        json={"actor_id": str(uuid4()), "cancel_reason": "不需要了"},
    )
    assert cancelled.status_code == 200, cancelled.text

    assert farm.submit(mr_id).status_code == 409
    assert farm.rows() == {"chains": 0, "steps": 0, "history": 0}
    assert farm.pending() == []


def test_losing_the_race_removes_the_chain_just_built(
    farm: _Farm, monkeypatch: pytest.MonkeyPatch
) -> None:
    """兩個請求同時送簽：後到的通過了事前檢查、建了鏈，狀態轉換才被拒——那條鏈要刪掉。

    用「事前檢查讀到的是舊的一份（還在 DRAFT）」重現：真正的轉換讀資料庫，已經是等簽核。
    """
    mr_id = farm.create().json()["id"]
    stale = get_material_request_repository(farm.db_path).get(UUID(mr_id))
    assert stale is not None and stale.status is MaterialRequestStatus.DRAFT

    assert farm.submit(mr_id).status_code == 200
    after_first = farm.rows()

    real_get = MaterialRequestRepository.get
    calls = {"n": 0}

    def stale_first(self: MaterialRequestRepository, request_id: UUID):
        calls["n"] += 1
        return stale if calls["n"] == 1 else real_get(self, request_id)

    monkeypatch.setattr(MaterialRequestRepository, "get", stale_first)

    lost = farm.submit(mr_id)

    assert lost.status_code == 409, lost.text
    assert calls["n"] == 1, "事前檢查應該只讀一次"
    monkeypatch.setattr(MaterialRequestRepository, "get", real_get)
    assert farm.rows() == after_first, "後到的那一次建的鏈沒有刪掉"
    assert len(farm.pending()) == 1


def test_a_failed_cleanup_does_not_hide_the_rejection(
    farm: _Farm, monkeypatch: pytest.MonkeyPatch
) -> None:
    """刪鏈失敗時照樣回 409（原本的錯誤），不變成 500。"""
    mr_id = farm.create().json()["id"]
    stale = get_material_request_repository(farm.db_path).get(UUID(mr_id))
    assert farm.submit(mr_id).status_code == 200

    real_get = MaterialRequestRepository.get
    calls = {"n": 0}

    def stale_first(self: MaterialRequestRepository, request_id: UUID):
        calls["n"] += 1
        return stale if calls["n"] == 1 else real_get(self, request_id)

    def broken_delete(self: SignoffRepository, chain_id: UUID) -> bool:
        raise RuntimeError("database is locked")

    monkeypatch.setattr(MaterialRequestRepository, "get", stale_first)
    monkeypatch.setattr(SignoffRepository, "delete_chain", broken_delete)

    assert farm.submit(mr_id).status_code == 409


def test_any_other_failure_in_the_transition_also_removes_the_chain(
    farm: _Farm, monkeypatch: pytest.MonkeyPatch
) -> None:
    """轉換出了別的錯（資料庫鎖住）：領料單還在 DRAFT，剛建的鏈不留；原本的錯誤照樣往外丟。"""
    mr_id = farm.create().json()["id"]

    def locked(self: MaterialRequestRepository, *args: object, **kwargs: object):
        raise RuntimeError("database is locked")

    monkeypatch.setattr(MaterialRequestRepository, "transition", locked)

    with pytest.raises(RuntimeError, match="database is locked"):
        farm.submit(mr_id)

    assert farm.rows() == {"chains": 0, "steps": 0, "history": 0}
    assert farm.pending() == []
    monkeypatch.undo()
    assert farm.submit(mr_id).status_code == 200, "之後照常可以送簽"
    assert len(farm.pending()) == 1


def test_a_failure_after_the_transition_was_written_keeps_the_chain(
    farm: _Farm, monkeypatch: pytest.MonkeyPatch
) -> None:
    """轉換已經寫進資料庫才出錯：領料單在等簽核，鏈要留著（不然這張單沒有鏈可簽）。"""
    mr_id = farm.create().json()["id"]
    real = MaterialRequestRepository.transition

    def written_then_fails(self: MaterialRequestRepository, *args: object, **kwargs: object):
        real(self, *args, **kwargs)
        raise RuntimeError("connection dropped")

    monkeypatch.setattr(MaterialRequestRepository, "transition", written_then_fails)

    with pytest.raises(RuntimeError, match="connection dropped"):
        farm.submit(mr_id)

    assert farm.rows()["chains"] == 1
    assert len(farm.pending()) == 1


def test_a_request_removed_before_the_transition_gets_404_and_no_chain(
    farm: _Farm, monkeypatch: pytest.MonkeyPatch
) -> None:
    """事前檢查之後領料單不見了（轉換時查無此單）：404，鏈刪掉。"""
    mr_id = farm.create().json()["id"]

    def gone(self: MaterialRequestRepository, request_id: UUID, action: str, **kwargs: object):
        raise LookupError(f"material_request {request_id} not found")

    monkeypatch.setattr(MaterialRequestRepository, "transition", gone)

    assert farm.submit(mr_id).status_code == 404
    assert farm.rows() == {"chains": 0, "steps": 0, "history": 0}


def test_the_precheck_does_not_change_the_request(
    farm: _Farm, monkeypatch: pytest.MonkeyPatch
) -> None:
    """事前檢查只在讀出來的那一份上走狀態機：鏈建不起來時領料單留在 DRAFT。"""
    mr_id = farm.create().json()["id"]

    def no_levels(self: SignoffRepository, **kwargs: object):
        raise ValueError("all levels disabled")

    monkeypatch.setattr(SignoffRepository, "create_chain_for_material_request", no_levels)

    assert farm.submit(mr_id).status_code == 422
    detail = farm.client.get(f"/api/workflow/material-requests/{mr_id}", params={"farm_id": FARM})
    assert detail.json()["status"] == "draft"
    assert detail.json()["submitted_at"] is None
    assert detail.json()["signoff_chain_id"] is None


def test_a_rejected_transition_still_maps_to_the_same_status_codes(
    farm: _Farm, monkeypatch: pytest.MonkeyPatch
) -> None:
    """轉換那一步的 guard 失敗（422）也刪鏈。"""
    mr_id = farm.create().json()["id"]

    def guard_fails(self: MaterialRequestRepository, request_id: UUID, action: str, **kwargs: object):
        raise InvalidTransition("submit_for_approval requires farm_id", reason="guard_failed")

    monkeypatch.setattr(MaterialRequestRepository, "transition", guard_fails)

    assert farm.submit(mr_id).status_code == 422
    assert farm.rows() == {"chains": 0, "steps": 0, "history": 0}


# ─────────────────────────────────────────────────────────────────────────
# 2. delete_chain
# ─────────────────────────────────────────────────────────────────────────


def test_delete_chain_removes_its_steps_and_history(farm: _Farm) -> None:
    repo = get_signoff_repository(farm.db_path)
    keep = repo.create_chain_for_material_request(material_request_id=uuid4(), farm_id=FARM)
    drop = repo.create_chain_for_material_request(material_request_id=uuid4(), farm_id=FARM)
    both = farm.rows()

    assert repo.delete_chain(drop.id) is True

    left = farm.rows()
    assert left["chains"] == 1
    assert left["steps"] == both["steps"] // 2
    assert left["history"] == both["history"] // 2
    assert repo.get_chain(drop.id) is None
    assert repo.get_chain(keep.id) is not None


def test_delete_chain_of_an_unknown_id_is_false(farm: _Farm) -> None:
    assert get_signoff_repository(farm.db_path).delete_chain(uuid4()) is False


@pytest.mark.parametrize("decision", ["approve", "reject"])
def test_delete_chain_keeps_a_chain_someone_has_signed(farm: _Farm, decision: str) -> None:
    """已經有人核准或退回過的鏈是紀錄：不刪（審查指出原本只寫在說明裡、程式沒有擋）。"""
    repo = get_signoff_repository(farm.db_path)
    chain = repo.create_chain_for_material_request(material_request_id=uuid4(), farm_id=FARM)
    first = repo.get_steps(chain.id)[0]
    if decision == "approve":
        repo.approve_step(first.id, actor_id=uuid4())
    else:
        repo.reject_step(first.id, actor_id=uuid4(), reason="數量不對")
    before = farm.rows()

    assert repo.delete_chain(chain.id) is False

    assert farm.rows() == before and repo.get_chain(chain.id) is not None


# ─────────────────────────────────────────────────────────────────────────
# 3. 明細的料件要存在
# ─────────────────────────────────────────────────────────────────────────


def test_a_line_with_an_unknown_item_is_rejected(farm: _Farm) -> None:
    unknown = str(uuid4())
    resp = farm.create([{"item_id": unknown, "estimated_qty": 1, "stock_kind": "new"}])

    assert resp.status_code == 422, resp.text
    assert unknown in resp.json()["detail"]
    assert farm.total_requests() == 0


def test_one_unknown_item_among_known_ones_creates_nothing(farm: _Farm) -> None:
    unknown = str(uuid4())
    resp = farm.create(
        [
            {"item_id": str(farm.item_id), "estimated_qty": 1, "stock_kind": "new"},
            {"item_id": unknown, "estimated_qty": 1, "stock_kind": "new"},
        ]
    )

    assert resp.status_code == 422, resp.text
    assert unknown in resp.json()["detail"]
    assert str(farm.item_id) not in resp.json()["detail"]
    assert farm.total_requests() == 0


def test_a_request_for_known_items_is_still_created(farm: _Farm) -> None:
    resp = farm.create()

    assert resp.status_code == 201, resp.text
    line = resp.json()["items"][0]
    assert line["sku"] == "BRG-001"
    assert line["name"] == "Generator bearing"
    assert farm.total_requests() == 1


def test_the_repository_names_every_missing_item(farm: _Farm) -> None:
    repo = get_material_request_repository(farm.db_path)
    missing = sorted([uuid4(), uuid4()], key=str)

    with pytest.raises(UnknownInventoryItem) as caught:
        repo.create(
            farm_id=FARM,
            requester_id=uuid4(),
            items=[
                (missing[1], 1, StockKind.NEW),
                (farm.item_id, 1, StockKind.NEW),
                (missing[0], 2, StockKind.NEW),
            ],
        )

    assert caught.value.item_ids == [str(m) for m in missing]
    _, total = repo.list(farm_id=FARM)
    assert total == 0


def test_the_next_request_number_is_not_used_up_by_a_rejected_one(farm: _Farm) -> None:
    """被擋下的建單不佔業務編號：下一張的編號接在上一張後面。"""
    first = farm.create().json()["business_key"]
    assert farm.create([{"item_id": str(uuid4()), "estimated_qty": 1, "stock_kind": "new"}]).status_code == 422
    second = farm.create().json()["business_key"]

    assert int(second.rsplit("-", 1)[1]) == int(first.rsplit("-", 1)[1]) + 1
