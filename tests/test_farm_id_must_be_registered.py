"""帶 ``farm_id`` 的端點只收登錄過的風場（WMOM-20261210-03）。

``FarmRegistry.get_farm_db_path`` 只是把 ``farm_id`` 接在 ``farms/`` 後面、從不回 None，所以
``shared.farm_registry_provider.resolve_farm_db_path`` 的 404 那一支走不到：

1. 不存在的 ``farm_id`` 在 workflow、成本帳本、月報共 16 個端點回 500（開 SQLite 檔失敗）；
2. ``farm_id=..`` 回 200，並在 ``FARM_DATA_DIR`` 底下（``farms/`` 外面）建出 ``wind_farm.db``。

這裡用真的 ``FarmRegistry``（指到暫存資料夾）與真的 router（不注入 repository）重現 2026-12-10 完整功能
測試的 N-05 / N-06：全部回 404、資料夾裡不多出任何檔；登錄過的風場照常 200。
"""

from __future__ import annotations

import importlib
import uuid
from pathlib import Path
from typing import Iterator

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from modules.monitoring.server.farm_registry import (
    FarmIdConflict,
    FarmRegistry,
    farm_id_problem,
    is_safe_farm_dir_name,
    is_valid_farm_id,
)
from shared import farm_registry_provider

# 套件的 ``__init__`` 把 ``inventory_router`` 等名稱給了 APIRouter 物件，要拿模組本身（工廠是模組的全域變數）
cost_ledger_router = importlib.import_module("modules.cost.routers.cost_ledger_router")
reporting_router = importlib.import_module("modules.reporting.routers.reporting_router")
approval_router = importlib.import_module("modules.workflow.routers.approval_router")
day_work_form_router = importlib.import_module("modules.workflow.routers.day_work_form_router")
inspection_router = importlib.import_module("modules.workflow.routers.inspection_router")
inventory_router = importlib.import_module("modules.workflow.routers.inventory_router")
material_request_router = importlib.import_module("modules.workflow.routers.material_request_router")
work_order_router = importlib.import_module("modules.workflow.routers.work_order_router")

FARM = "ft_farm"
GHOST = "no-such-farm"
X = str(uuid.UUID(int=1))

# 2026-12-10 測試的 N-05：對不存在的 farm_id 回 500 的 GET 端點
GHOST_GETS = [
    "/api/workflow/work-orders",
    "/api/workflow/inventory",
    "/api/workflow/material-requests",
    "/api/workflow/warehouses",
    "/api/workflow/day-work-forms",
    "/api/workflow/inspection-schedules",
    f"/api/workflow/work-orders/{X}",
    f"/api/workflow/inventory/{X}",
    f"/api/workflow/inventory/{X}/adjustments",
    f"/api/workflow/material-requests/{X}",
    f"/api/workflow/day-work-forms/{X}",
    f"/api/workflow/inspection-schedules/{X}",
    "/api/cost/ledger",
    "/api/cost/ledger/summary",
]

# N-06：會跳出風場資料夾的值
ESCAPING_IDS = ["..", ".", "../farms/" + FARM, "a/b", "a\\b", "C:x", ""]


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """登錄裡有一座風場 ``ft_farm`` 的資料夾；所有 router 走預設的 repository 工廠。"""
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "false")
    registry = FarmRegistry(tmp_path)
    registry.create_farm(farm_id=FARM, name="FT farm")
    monkeypatch.setattr(farm_registry_provider, "_FARM_REGISTRY", registry)
    for module, name in [
        (work_order_router, "_repository_factory"),
        (inventory_router, "_inventory_factory"),
        (material_request_router, "_mr_factory"),
        (material_request_router, "_signoff_factory_for_mr"),
        (approval_router, "_signoff_factory"),
        (approval_router, "_work_order_factory_for_approval"),
        (day_work_form_router, "_repo_factory"),
        (inspection_router, "_inspection_factory"),
        (inspection_router, "_work_order_factory"),
        (cost_ledger_router, "_ledger_factory"),
        (reporting_router, "_ledger_factory"),
        (reporting_router, "_wo_factory"),
    ]:
        monkeypatch.setattr(module, name, None)
    yield tmp_path


@pytest.fixture
def client(data_dir: Path) -> Iterator[TestClient]:
    app = FastAPI()
    for module in (
        work_order_router,
        inventory_router,
        material_request_router,
        approval_router,
        day_work_form_router,
        inspection_router,
        cost_ledger_router,
        reporting_router,
    ):
        app.include_router(module.router)
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


def _files(root: Path) -> set[str]:
    """資料夾裡的檔案與子資料夾；登錄自己的 ``farms.db``（WAL 的 ``-wal`` / ``-shm`` 會隨連線開關出現又消失）不算。"""
    return {str(p.relative_to(root)) for p in root.rglob("*") if not p.name.startswith("farms.db")}


# ── 端點 ─────────────────────────────────────────────────────────────────────


def test_unknown_farm_is_404_on_every_farm_endpoint(client: TestClient, data_dir: Path) -> None:
    before = _files(data_dir)
    wrong = []
    for path in GHOST_GETS:
        response = client.get(path, params={"farm_id": GHOST})
        if response.status_code != 404 or "Farm not found" not in response.text:
            wrong.append(f"GET {path} → {response.status_code} {response.text[:80]}")
    work_order = {"farm_id": GHOST, "turbine_id": "WTG-13", "type": "corrective",
                  "title": "t", "description": "d"}
    response = client.post("/api/workflow/work-orders", json=work_order)
    if response.status_code != 404:
        wrong.append(f"POST /api/workflow/work-orders → {response.status_code} {response.text[:80]}")
    response = client.post("/api/reporting/monthly",
                           params={"farm_id": GHOST, "year": 2026, "month": 12, "format": "json"})
    if response.status_code != 404:
        wrong.append(f"POST /api/reporting/monthly → {response.status_code} {response.text[:80]}")
    assert not wrong, wrong
    assert _files(data_dir) == before, "不存在的風場不得建出資料夾或資料庫檔"


@pytest.mark.parametrize("farm_id", [f for f in ESCAPING_IDS if f])
def test_farm_id_cannot_leave_the_farm_folder(client: TestClient, data_dir: Path, farm_id: str) -> None:
    before = _files(data_dir)
    response = client.get("/api/workflow/warehouses", params={"farm_id": farm_id})
    assert response.status_code == 404, response.text
    assert _files(data_dir) == before
    assert not (data_dir / "wind_farm.db").exists()


def test_a_registered_farm_still_works(client: TestClient, data_dir: Path) -> None:
    for path in GHOST_GETS[:6] + ["/api/cost/ledger", "/api/cost/ledger/summary"]:
        response = client.get(path, params={"farm_id": FARM})
        assert response.status_code == 200, f"{path} → {response.status_code} {response.text[:120]}"
    response = client.post("/api/reporting/monthly",
                           params={"farm_id": FARM, "year": 2026, "month": 12, "format": "json"})
    assert response.status_code == 200, response.text[:200]
    assert (data_dir / "farms" / FARM / "wind_farm.db").exists()


# ── shared.resolve_farm_db_path ─────────────────────────────────────────────


def test_resolve_checks_the_registry_before_building_a_path(data_dir: Path) -> None:
    assert farm_registry_provider.resolve_farm_db_path(FARM) == str(data_dir / "farms" / FARM / "wind_farm.db")
    for farm_id in [GHOST] + ESCAPING_IDS:
        with pytest.raises(HTTPException) as exc_info:
            farm_registry_provider.resolve_farm_db_path(farm_id)
        assert exc_info.value.status_code == 404
    assert not (data_dir / "farms" / GHOST).exists()


def test_a_registered_id_that_is_not_a_folder_name_is_404(data_dir: Path) -> None:
    """這個檢查之前登錄的怪 ID（直接寫進登錄）：組不出路徑也是 404，不是 500。"""
    registry = farm_registry_provider.get_farm_registry()
    conn = registry._get_conn()
    conn.execute(
        "INSERT INTO farms (farm_id, name, created_at) VALUES (?, ?, ?)",
        ("../evil", "evil", "2026-12-13T00:00:00.000000+00:00"),
    )
    conn.commit()
    conn.close()
    with pytest.raises(HTTPException) as exc_info:
        farm_registry_provider.resolve_farm_db_path("../evil")
    assert exc_info.value.status_code == 404


# ── FarmRegistry ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize("farm_id", ["default_z72_2mw", "ft_farm_b", "farm-2", "台中港曲風場", "a" * 64])
def test_valid_farm_ids(farm_id: str) -> None:
    assert is_valid_farm_id(farm_id)
    assert is_safe_farm_dir_name(farm_id)


@pytest.mark.parametrize("farm_id", ["", ".", "..", "a/b", "a\\b", "a.b", "a b", "C:x", "a" * 65, None, 5])
def test_invalid_farm_ids(farm_id: object) -> None:
    assert not is_valid_farm_id(farm_id)


@pytest.mark.parametrize("farm_id", ["CON", "con", "Nul", "aux", "PRN", "COM1", "com9", "LPT0", "COM²", "lpt³"])
def test_windows_device_names_are_not_farm_ids(farm_id: str) -> None:
    """Windows 的裝置名稱（不分大小寫）當成資料夾名稱時指到的是裝置：新風場不能用。"""
    assert not is_valid_farm_id(farm_id)
    assert "reserved device name" in (farm_id_problem(farm_id) or "")


@pytest.mark.parametrize("farm_id", ["console", "com10", "lpt", "nul_farm", "aux-2", "con1"])
def test_names_that_only_start_like_a_device_are_fine(farm_id: str) -> None:
    assert is_valid_farm_id(farm_id)


def test_create_farm_rejects_an_id_that_differs_only_in_case(tmp_path: Path) -> None:
    """Windows / macOS 預設的檔案系統不分大小寫：``Alpha`` 和 ``alpha`` 是同一個資料夾、同一個 DB。"""
    registry = FarmRegistry(tmp_path / "data")
    registry.create_farm(farm_id="Alpha", name="A")
    before = _files(tmp_path)
    for farm_id in ("alpha", "ALPHA", "Alpha"):
        with pytest.raises(FarmIdConflict) as exc_info:
            registry.create_farm(farm_id=farm_id, name="B")
        assert exc_info.value.existing_farm_id == "Alpha"
    with pytest.raises(FarmIdConflict):
        registry.clone_farm("Alpha", "aLPHA", "copy")
    assert _files(tmp_path) == before
    assert [farm.farm_id for farm in registry.list_farms()] == ["Alpha"]
    assert registry.find_farm_id("ALPHA") == "Alpha"
    assert registry.find_farm_id("beta") is None


@pytest.mark.parametrize("farm_id", ["", ".", "..", "a/b", "a\\b", "C:x", "nul\x00", None])
def test_names_that_are_not_one_folder(farm_id: object) -> None:
    assert not is_safe_farm_dir_name(farm_id)


def test_older_ids_with_dots_or_spaces_still_resolve(tmp_path: Path) -> None:
    registry = FarmRegistry(tmp_path)
    assert registry.get_farm_db_path("farm.v2") == tmp_path / "farms" / "farm.v2" / "wind_farm.db"
    assert registry.get_farm_dir("my farm") == tmp_path / "farms" / "my farm"


@pytest.mark.parametrize("farm_id", ["..", "../evil", "a/b", "a.b", ""])
def test_create_farm_rejects_ids_that_are_not_slugs(tmp_path: Path, farm_id: str) -> None:
    registry = FarmRegistry(tmp_path / "data")
    before = _files(tmp_path)
    with pytest.raises(ValueError):
        registry.create_farm(farm_id=farm_id, name="x")
    assert _files(tmp_path) == before
    assert registry.list_farms() == []


@pytest.mark.parametrize("farm_id", ["..", "a/b", "C:x"])
def test_paths_are_never_built_from_escaping_ids(tmp_path: Path, farm_id: str) -> None:
    registry = FarmRegistry(tmp_path)
    with pytest.raises(ValueError):
        registry.get_farm_dir(farm_id)
    with pytest.raises(ValueError):
        registry.get_farm_db_path(farm_id)


def test_deleting_a_farm_with_an_escaping_id_leaves_folders_alone(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    registry = FarmRegistry(data_dir)
    outside = data_dir / "evil"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep")
    conn = registry._get_conn()
    conn.execute(
        "INSERT INTO farms (farm_id, name, created_at) VALUES (?, ?, ?)",
        ("../evil", "evil", "2026-12-13T00:00:00.000000+00:00"),
    )
    conn.commit()
    conn.close()
    assert registry.delete_farm("../evil") is True
    assert registry.get_farm("../evil") is None
    assert (outside / "keep.txt").read_text() == "keep"
