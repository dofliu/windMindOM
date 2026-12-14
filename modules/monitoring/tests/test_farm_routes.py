"""風場管理的路由（WMOM-20261210-07 / -03）。

``POST /api/farms/{farm_id}/export`` 每次都 500（``storage.query_history`` 沒帶 ``turbine_id``），前端從沒
呼叫過；要修好得同時處理分層儲存、情境讀值、帶故障情境的事件與記憶體，另有專門的路（備份工具、歷史匯出、
對外 API），所以拿掉。這裡確認它真的不在了：請求回 404（不是 500——沒處理的例外會讓 uvicorn 關掉
keep-alive 連線），其他風場端點照舊。

-03：``farm_id`` 是 ``farms/`` 底下的資料夾名稱，建立 / 複製風場時只收合法的 ID（400），不在資料夾外建檔。
其他帶 ``farm_id`` 的端點（workflow、成本帳本、月報）只收登錄過的風場，見 ``tests/test_farm_id_must_be_registered.py``。
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

from typing import Iterator, Tuple  # noqa: E402

import pytest  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.routing import APIRoute  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from server.farm_registry import FarmRegistry  # noqa: E402
from server.routers import farms as farms_ep  # noqa: E402


def _farm_routes() -> set[tuple[str, str]]:
    """風場 router 上的（方法, 路徑）。"""
    return {
        (method, route.path)
        for route in farms_ep.router.routes
        if isinstance(route, APIRoute)
        for method in route.methods
    }


def test_the_farm_export_endpoint_is_gone() -> None:
    routes = _farm_routes()
    assert not any(path.endswith("/export") for _, path in routes), routes
    # 其他風場端點照舊（拿掉匯出時順手清 import，不能連帶拿掉別的）
    assert {
        ("GET", "/api/farms"),
        ("GET", "/api/farms/active"),
        ("GET", "/api/farms/{farm_id}"),
        ("POST", "/api/farms"),
        ("PATCH", "/api/farms/{farm_id}"),
        ("DELETE", "/api/farms/{farm_id}"),
        ("POST", "/api/farms/{farm_id}/activate"),
        ("POST", "/api/farms/{farm_id}/clone"),
    } <= routes


class _Farm:
    def to_dict(self) -> dict:
        return {"farm_id": "default_z72_2mw"}


class _Registry:
    """登錄裡有這座風場、資料庫檔也在——舊的匯出端點在這個情況下 500。"""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path

    def get_farm(self, farm_id: str) -> _Farm:
        return _Farm()

    def get_farm_db_path(self, farm_id: str) -> Path:
        return self._db_path

    def get_active_farm_id(self) -> str:
        return "default_z72_2mw"


def test_a_request_to_the_old_export_path_is_a_plain_404(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "false")
    db_path = tmp_path / "wind_farm.db"
    db_path.touch()
    monkeypatch.setattr(farms_ep, "_get_registry", lambda: _Registry(db_path))
    app = FastAPI()
    app.include_router(farms_ep.router)
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post("/api/farms/default_z72_2mw/export", json={})
    assert response.status_code == 404


@pytest.fixture
def farm_client(tmp_path: Path, monkeypatch) -> Iterator[Tuple[TestClient, FarmRegistry, Path]]:
    """真的 ``FarmRegistry``（暫存資料夾），登錄裡有一座 ``ft_farm``。"""
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "false")
    data_dir = tmp_path / "data"
    registry = FarmRegistry(data_dir)
    registry.create_farm(farm_id="ft_farm", name="FT farm")
    monkeypatch.setattr(farms_ep, "_get_registry", lambda: registry)
    app = FastAPI()
    app.include_router(farms_ep.router)
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, registry, tmp_path


def _all_files(root: Path) -> set:
    return {str(p.relative_to(root)) for p in root.rglob("*") if not p.name.startswith("farms.db")}


@pytest.mark.parametrize("farm_id", ["../evil", "..", "a/b", "a.b", "x" * 65])
def test_a_new_farm_id_must_be_a_slug(farm_client, farm_id: str) -> None:
    """WMOM-20261210-03：``farm_id`` 是 ``farms/`` 底下的資料夾名稱，建立 / 複製都只收合法的 ID。"""
    client, registry, root = farm_client
    before = _all_files(root)
    created = client.post("/api/farms", json={"name": "x", "farm_id": farm_id})
    cloned = client.post("/api/farms/ft_farm/clone", json={"new_name": "x", "new_farm_id": farm_id})
    assert created.status_code == 400, created.text
    assert cloned.status_code == 400, cloned.text
    assert _all_files(root) == before
    assert [farm.farm_id for farm in registry.list_farms()] == ["ft_farm"]


def test_a_farm_id_made_from_the_name_is_accepted(farm_client) -> None:
    client, registry, _ = farm_client
    response = client.post("/api/farms", json={"name": "測試 風場"})
    assert response.status_code == 200, response.text
    assert response.json()["farm"]["farm_id"] == "測試_風場"
    cloned = client.post("/api/farms/ft_farm/clone", json={"new_name": "Copy", "new_farm_id": "ft-copy_2"})
    assert cloned.status_code == 200, cloned.text
    assert registry.get_farm("ft-copy_2") is not None


def test_the_server_app_has_no_farm_export_route() -> None:
    from server import app as app_module

    # 新版 FastAPI 的 ``app.routes`` 把 include 進來的 router 包成一個物件、不攤平，看 OpenAPI 的路徑
    paths = set(app_module.app.openapi()["paths"])
    assert "/api/farms/{farm_id}/export" not in paths
    assert "/api/farms/{farm_id}/clone" in paths
