"""後端直接提供前端網頁（WMOM-20261207-02，長期運轉的部署）。

``WMOM_FRONTEND_DIST`` 指到 ``npm run build`` 的輸出時，前端和 ``/api/``、``/ws/`` 同一個網址，
一台電腦只要跑一個服務。守住：API 與 WebSocket 照樣先對到、``/`` 回 ``index.html``、資料夾不對時不掛。
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "modules" / "monitoring"))

from fastapi import FastAPI, WebSocket  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from server.app import mount_frontend  # noqa: E402


def _dist(tmp_path: Path) -> Path:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>windMindOM</title>", encoding="utf-8")
    (dist / "assets" / "index-abc.js").write_text("console.log('ok')", encoding="utf-8")
    return dist


def _app() -> FastAPI:
    app = FastAPI()

    @app.get("/api/health")
    async def health() -> dict:
        return {"status": "ok"}

    @app.websocket("/ws/realtime")
    async def realtime(ws: WebSocket) -> None:
        await ws.accept()
        await ws.send_text("hello")
        await ws.close()

    return app


def test_the_frontend_shares_the_address_with_the_api(tmp_path: Path) -> None:
    app = _app()
    assert mount_frontend(app, str(_dist(tmp_path)))
    client = TestClient(app)
    assert client.get("/api/health").json() == {"status": "ok"}
    with client.websocket_connect("/ws/realtime") as ws:
        assert ws.receive_text() == "hello"
    page = client.get("/")
    assert page.status_code == 200 and "windMindOM" in page.text
    assert client.get("/assets/index-abc.js").status_code == 200
    missing = client.get("/api/no-such-endpoint")
    assert missing.status_code == 404 and missing.json() == {"detail": "Not Found"}, "沒有的 API 不回前端的頁面"
    assert client.post("/api/no-such-endpoint", json={}).status_code == 404, "照 API 的樣子回 404，不是靜態檔的 405"
    assert client.get("/ws/no-such-socket").status_code == 404


def test_an_unknown_websocket_is_closed_not_crashed(tmp_path: Path) -> None:
    """沒有的 WebSocket 路徑：直接關閉（靜態檔只會處理 HTTP，交給它會在伺服器端丟例外）。"""
    import pytest
    from starlette.websockets import WebSocketDisconnect

    app = _app()
    mount_frontend(app, str(_dist(tmp_path)))
    with pytest.raises(WebSocketDisconnect):
        with TestClient(app).websocket_connect("/ws/no-such-socket") as ws:
            ws.receive_text()


def test_nothing_is_mounted_without_a_built_frontend(tmp_path: Path) -> None:
    app = _app()
    assert not mount_frontend(app, None)
    assert not mount_frontend(app, "")
    empty = tmp_path / "empty"
    empty.mkdir()
    assert not mount_frontend(app, str(empty)), "沒有 index.html（還沒 npm run build）不掛"
    assert TestClient(app).get("/").status_code == 404


def test_a_relative_folder_is_taken_from_the_project_root(tmp_path: Path, monkeypatch) -> None:
    """相對路徑以專案根目錄為準，不看啟動目錄（服務的啟動目錄常常不是專案）。"""
    _dist(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert (PROJECT_ROOT / "frontend" / "index.html").is_file() and not (PROJECT_ROOT / "dist").exists()
    assert mount_frontend(_app(), "frontend"), "frontend/ 有 index.html：從專案根目錄找得到"
    assert not mount_frontend(_app(), "dist"), "啟動目錄下的 dist（有 index.html）不算"
