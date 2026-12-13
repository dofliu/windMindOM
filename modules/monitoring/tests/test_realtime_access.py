"""即時資料的登入與檢視範圍（WMOM-20261210-02）。

完整功能測試發現：正式模式（``WMOM_AUTH_ENFORCE=true``）下不帶 token、帶亂寫的 token 連 ``/ws/realtime`` 都連得上，
每 2 秒收到完整讀值，裡面的 ``activeFaults`` 是故障情境與注入時間——答案。鎖住：

1. 強制登入時 ``/ws/realtime`` 要登入的 token（第一則訊息或 ``Authorization`` 標頭），沒有 / 無效 / 角色無法解析
   都送 ``{"type": "error", "code": 4401}`` 再以 4401 關閉；連線期間 token 到期也以 4401 關閉。
2. ``activeFaults`` 只給主管與管理員：WebSocket、``GET /api/turbines``、``/api/turbines/{id}``、
   ``/api/export/snapshot`` 對其他角色是 null；``GET /api/faults/active`` 只給主管。
3. 不強制登入時照舊：不用 token、什麼都看得到。
4. token 的帳號（WMOM-20261210-04）：停用、重設密碼、角色改了，連上時就拒絕；連線期間每 ``ACCOUNT_RECHECK_S``
   秒再查一次、不能用了以 4401 關閉。帳號資料庫讀不到時連上的那一刻以 1011 關閉，連線期間讀不到先不動。
"""

from __future__ import annotations

import asyncio
import importlib
import json
import secrets
import sys
import time
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterator, List, Optional

import anyio
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

from modules.auth import accounts  # noqa: E402
from modules.auth.passwords import hash_password  # noqa: E402
from modules.auth.repository import SqlUserStore  # noqa: E402
from modules.auth.roles import Role  # noqa: E402
from modules.auth.tokens import create_access_token  # noqa: E402
from modules.auth.users import AuthUser, with_sessions_ended  # noqa: E402
from server import app as app_module  # noqa: E402
from server import realtime_access as ra  # noqa: E402
from server.models import TurbineReading, TurbineStatus  # noqa: E402
from server.routers import export as export_ep  # noqa: E402
from server.routers import faults as faults_ep  # noqa: E402
from server.routers import turbines as turbines_ep  # noqa: E402

# ``modules.auth.routers`` 匯出的 ``router`` 蓋掉了同名的子模組：用 import_module 拿模組本身
auth_router_module = importlib.import_module("modules.auth.routers.auth_router")

FAULT = {"turbine_id": "WT001", "scenario_id": "converter_cooling_fault", "name_zh": "變頻器冷卻故障",
         "severity": 0.42, "phase": "developing", "started_at": "2026-12-10T00:00:00+00:00", "tripped": False}


@pytest.fixture(autouse=True)
def _env(monkeypatch) -> Iterator[None]:
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.delenv("WMOM_DEV_MODE", raising=False)
    monkeypatch.delenv("WMOM_AUTH_ENFORCE", raising=False)
    monkeypatch.setattr(ra, "REALTIME_AUTH_TIMEOUT_S", 0.3)
    app_module.ws_clients.clear()
    yield
    app_module.ws_clients.clear()


def _token(role: str, ttl_seconds: int = 3600) -> str:
    return create_access_token(subject="u1", role=role, name="U", ttl_seconds=ttl_seconds)


def _readings() -> List[TurbineReading]:
    ts = datetime(2026, 12, 10, tzinfo=timezone.utc)
    return [
        TurbineReading(turbineId="WT001", name="WT001", timestamp=ts, status=TurbineStatus.OPERATING,
                       powerOutput=1.2, activeFaults=[dict(FAULT)]),
        TurbineReading(turbineId="WT002", name="WT002", timestamp=ts, status=TurbineStatus.OPERATING,
                       powerOutput=1.1),
    ]


class _FakeBroker:
    """``get_all_turbines`` / ``get_turbine`` 回固定的讀值；``simulator`` 給 ``/api/faults/active`` 用。"""

    def __init__(self) -> None:
        self.simulator = self

    @property
    def fault_engine(self) -> "_FakeBroker":
        return self

    def get_fault_status(self) -> List[Dict[str, object]]:
        return [dict(FAULT)]

    def get_all_turbines(self) -> List[TurbineReading]:
        return _readings()

    def get_turbine(self, turbine_id: str) -> Optional[TurbineReading]:
        return next((r for r in _readings() if r.turbineId == turbine_id), None)


@pytest.fixture
def ws_client() -> TestClient:
    """只掛 ``/ws/realtime``（伺服器上的那個函式與連線登記表）。"""
    app = FastAPI()
    app.add_api_websocket_route("/ws/realtime", app_module.websocket_realtime)
    return TestClient(app)


@pytest.fixture
def rest_client(monkeypatch) -> TestClient:
    broker = _FakeBroker()
    for module in (turbines_ep, export_ep, faults_ep):
        monkeypatch.setattr(module, "get_broker", lambda: broker)
    app = FastAPI()
    app.include_router(turbines_ep.router)
    app.include_router(export_ep.router)
    app.include_router(faults_ep.router)
    return TestClient(app)


def _wait_registered(count: int = 1) -> None:
    """伺服器那邊通過檢查、登記好連線（和測試的執行緒不同步）。"""
    deadline = time.monotonic() + 3.0
    while len(app_module.ws_clients) < count:
        if time.monotonic() > deadline:
            raise AssertionError(f"{count} 條連線沒有登記（目前 {len(app_module.ws_clients)}）")
        time.sleep(0.01)


def _broadcast(ws, now: Optional[float] = None) -> None:
    """在伺服器的事件迴圈裡廣播一次（和 ``_ws_broadcast_loop`` 每 2 秒做的一樣）。"""
    ws.portal.call(app_module.ws_clients.broadcast, _readings(), now)


def _recv(ws, timeout_s: float = 5.0) -> Dict[str, object]:
    """伺服器送來的下一則 ASGI 訊息；``timeout_s`` 秒內沒有就失敗。

    Starlette 測試連線的 ``receive()`` 沒有逾時：伺服器該關連線卻沒關時（例如登入檢查被拿掉），測試會一直等。
    """
    async def _next() -> Dict[str, object]:
        with anyio.fail_after(timeout_s):
            return await ws._send_rx.receive()
    return ws.portal.call(_next)


def _recv_json(ws) -> object:
    message = _recv(ws)
    assert message["type"] == "websocket.send", message
    return json.loads(str(message["text"]))


def _expect_rejected(ws) -> Dict[str, object]:
    error = _recv_json(ws)
    closing = _recv(ws)
    assert closing["type"] == "websocket.close", closing
    assert closing["code"] == ra.UNAUTHORIZED_CLOSE_CODE == 4401
    assert isinstance(error, dict) and error["type"] == "error" and error["code"] == 4401
    return error


# ── 1. 強制登入時要 token ─────────────────────────────────────────────────────


def test_enforced_without_token_is_rejected(ws_client, monkeypatch) -> None:
    """issue 的重現：強制登入、不帶 token 連得上而且收得到資料。現在：送 error 再以 4401 關閉、沒登記。"""
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text("ping")  # 舊前端的第一則訊息
        error = _expect_rejected(ws)
    assert "需要登入" in str(error["message"])
    assert len(app_module.ws_clients) == 0


def test_enforced_silent_client_is_rejected_after_the_timeout(ws_client, monkeypatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    started = time.monotonic()
    with ws_client.websocket_connect("/ws/realtime") as ws:
        _expect_rejected(ws)
    assert time.monotonic() - started < 3.0
    assert len(app_module.ws_clients) == 0


@pytest.mark.parametrize("first_message", [
    json.dumps({"type": "auth", "token": "not-a-jwt"}),
    json.dumps({"type": "auth", "token": "a.b.c"}),
    json.dumps({"type": "auth"}),
    json.dumps({"type": "auth", "token": 123}),
    json.dumps(["auth", "x"]),
    "{not json",
    json.dumps({"type": "auth", "token": "x" * (ra.MAX_AUTH_MESSAGE_CHARS + 1)}),
], ids=["not-a-jwt", "bad-signature", "no-token", "token-not-string", "not-an-object", "not-json", "too-long"])
def test_enforced_bad_auth_message_is_rejected(ws_client, monkeypatch, first_message: str) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text(first_message)
        _expect_rejected(ws)
    assert len(app_module.ws_clients) == 0


def test_enforced_token_signed_with_another_secret_is_rejected(ws_client, monkeypatch) -> None:
    forged = _token("admin")
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text(json.dumps({"type": "auth", "token": forged}))
        error = _expect_rejected(ws)
    assert "token 無效" in str(error["message"])


def test_enforced_expired_token_is_rejected(ws_client, monkeypatch) -> None:
    expired = create_access_token(subject="u1", role="admin", name="U", ttl_seconds=60, now=time.time() - 3600)
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime", headers={"Authorization": f"Bearer {expired}"}) as ws:
        _expect_rejected(ws)


def test_invalid_token_is_rejected_even_in_dev_mode(ws_client, monkeypatch) -> None:
    """同 ``get_current_actor``：開發模式只在沒有 token 時用開發用的身分，帶了無效的 token 照樣拒絕。"""
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    monkeypatch.setenv("WMOM_DEV_MODE", "true")
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text(json.dumps({"type": "auth", "token": "garbage"}))
        _expect_rejected(ws)


def test_dev_mode_without_token_gets_the_dev_identity(ws_client, monkeypatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    monkeypatch.setenv("WMOM_DEV_MODE", "true")
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text("ping")
        _wait_registered()
        _broadcast(ws)
        rows = _recv_json(ws)
    assert rows[0]["activeFaults"] == [FAULT]


# ── 2. activeFaults 只給主管與管理員 ───────────────────────────────────────────


@pytest.mark.parametrize("role", ["employee", "leader", "treasury"])
def test_other_roles_receive_readings_without_active_faults(ws_client, monkeypatch, role: str) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text(json.dumps({"type": "auth", "token": _token(role)}))
        _wait_registered()
        _broadcast(ws)
        rows = _recv_json(ws)
    assert [row["turbineId"] for row in rows] == ["WT001", "WT002"]
    assert all(row["activeFaults"] is None for row in rows)
    assert "converter_cooling_fault" not in json.dumps(rows)
    assert rows[0]["powerOutput"] == 1.2  # 其他欄位照給


@pytest.mark.parametrize("role", ["supervisor", "admin"])
def test_supervisor_and_admin_receive_active_faults(ws_client, monkeypatch, role: str) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime", headers={"Authorization": f"Bearer {_token(role)}"}) as ws:
        _wait_registered()
        _broadcast(ws)
        rows = _recv_json(ws)
    assert rows[0]["activeFaults"] == [FAULT]


def test_each_connection_gets_its_own_view(ws_client, monkeypatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime") as staff, \
            ws_client.websocket_connect("/ws/realtime") as boss:
        staff.send_text(json.dumps({"type": "auth", "token": _token("employee")}))
        boss.send_text(json.dumps({"type": "auth", "token": _token("supervisor")}))
        _wait_registered(2)
        _broadcast(staff)
        staff_rows = _recv_json(staff)
        boss_rows = _recv_json(boss)
    assert staff_rows[0]["activeFaults"] is None
    assert boss_rows[0]["activeFaults"] == [FAULT]


def test_messages_after_auth_are_ignored(ws_client, monkeypatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text(json.dumps({"type": "auth", "token": _token("employee")}))
        _wait_registered()
        # 之後再送一次「主管」的 token 不會換掉這條連線的檢視範圍
        ws.send_text(json.dumps({"type": "auth", "token": _token("supervisor")}))
        ws.send_bytes(b"\x00\x01")
        ws.send_text("ping")
        _broadcast(ws)
        rows = _recv_json(ws)
    assert rows[0]["activeFaults"] is None


def test_connection_is_closed_when_the_token_expires(ws_client, monkeypatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text(json.dumps({"type": "auth", "token": _token("supervisor", ttl_seconds=600)}))
        _wait_registered()
        _broadcast(ws, now=time.time())
        assert _recv_json(ws)[0]["activeFaults"] == [FAULT]
        _broadcast(ws, now=time.time() + 601)
        error = _expect_rejected(ws)
    assert error["message"] == ra.LOGIN_EXPIRED
    assert len(app_module.ws_clients) == 0


def test_disconnect_unregisters_the_connection(ws_client, monkeypatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text(json.dumps({"type": "auth", "token": _token("employee")}))
        _wait_registered()
    deadline = time.monotonic() + 3.0
    while len(app_module.ws_clients):
        assert time.monotonic() < deadline, "斷線後沒有拿掉"
        time.sleep(0.01)


# ── 3. 不強制登入時照舊 ────────────────────────────────────────────────────────


def test_not_enforced_connects_without_token_and_sees_everything(ws_client) -> None:
    with ws_client.websocket_connect("/ws/realtime") as ws:
        _wait_registered()  # 不等任何訊息就登記
        _broadcast(ws)
        rows = _recv_json(ws)
    assert rows[0]["activeFaults"] == [FAULT]


def test_not_enforced_ignores_the_auth_message_of_the_new_frontend(ws_client) -> None:
    """前端有登入就送 auth 訊息；不強制登入時連員工的 token 也照舊什麼都看得到（和 REST 一樣不看身分）。"""
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text(json.dumps({"type": "auth", "token": _token("employee")}))
        _wait_registered()
        _broadcast(ws)
        rows = _recv_json(ws)
    assert rows[0]["activeFaults"] == [FAULT]


def test_token_never_needs_the_query_string(ws_client, monkeypatch) -> None:
    """登入的 token 不放在網址：uvicorn 會把含查詢字串的路徑寫進 log。網址帶 token 不算數。"""
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect(f"/ws/realtime?token={_token('admin')}") as ws:
        ws.send_text("ping")
        _expect_rejected(ws)


# ── REST：同一份讀值 ────────────────────────────────────────────────────────


@pytest.mark.parametrize("path", ["/api/turbines", "/api/turbines/WT001", "/api/export/snapshot"])
def test_rest_readings_hide_active_faults_from_other_roles(rest_client, monkeypatch, path: str) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")

    def faults_of(role: str) -> object:
        response = rest_client.get(path, headers={"Authorization": f"Bearer {_token(role)}"})
        assert response.status_code == 200
        body = response.json()
        rows = body["data"] if isinstance(body, dict) and "data" in body else body
        first = rows[0] if isinstance(rows, list) else rows
        return first["activeFaults"]

    assert faults_of("employee") is None
    assert faults_of("leader") is None
    assert faults_of("supervisor") == [FAULT]
    assert faults_of("admin") == [FAULT]


@pytest.mark.parametrize("path", ["/api/turbines", "/api/turbines/WT001", "/api/export/snapshot"])
def test_rest_readings_unchanged_when_not_enforced(rest_client, path: str) -> None:
    body = rest_client.get(path).json()
    rows = body["data"] if isinstance(body, dict) and "data" in body else body
    first = rows[0] if isinstance(rows, list) else rows
    assert first["activeFaults"] == [FAULT]


def test_active_faults_endpoint_is_for_supervisors(rest_client, monkeypatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    assert rest_client.get("/api/faults/active").status_code == 401
    for role in ("employee", "leader", "treasury"):
        response = rest_client.get("/api/faults/active", headers={"Authorization": f"Bearer {_token(role)}"})
        assert response.status_code == 403, role
    for role in ("supervisor", "admin"):
        response = rest_client.get("/api/faults/active", headers={"Authorization": f"Bearer {_token(role)}"})
        assert response.status_code == 200 and response.json() == [FAULT], role


def test_active_faults_endpoint_open_when_not_enforced(rest_client) -> None:
    assert rest_client.get("/api/faults/active").json() == [FAULT]


# ── 4. 帳號停用、重設密碼、角色改了（WMOM-20261210-04） ─────────────────────────


@pytest.fixture
def accounts_db(tmp_path: Path, monkeypatch) -> SqlUserStore:
    """伺服器的帳號資料庫，查帳號的方式登記好（和伺服器 lifespan 的接法一樣）。"""
    db = SqlUserStore(f"sqlite:///{tmp_path}/auth.db")
    db.add(AuthUser("id-boss", "boss", "Boss", Role.SUPERVISOR, hash_password(secrets.token_urlsafe(12))))
    db.add(AuthUser("id-staff", "staff", "Staff", Role.EMPLOYEE, hash_password(secrets.token_urlsafe(12))))
    monkeypatch.setattr(auth_router_module, "_store", db)
    monkeypatch.setattr(accounts, "_lookup", auth_router_module.find_user)
    return db


def _account_token(db: SqlUserStore, username: str) -> str:
    """和 ``/api/auth/login`` 發的一樣（帶帳號目前的登入版本）。"""
    user = db.get_by_username(username)
    assert user is not None
    return create_access_token(subject=user.id, role=user.role.value, name=user.name, version=user.token_version)


def _change(db: SqlUserStore, username: str, change: str) -> None:
    user = db.get_by_username(username)
    assert user is not None
    if change == "deactivate":  # tools/manage_users.py deactivate
        db.add(with_sessions_ended(replace(user, is_active=False)))
    elif change == "password-reset":  # tools/manage_users.py set-password
        db.add(with_sessions_ended(replace(user, password_hash=hash_password(secrets.token_urlsafe(12)))))
    else:
        db.add(replace(user, role=Role.EMPLOYEE))


_CHANGE_MESSAGE = {"deactivate": accounts.ACCOUNT_DISABLED, "password-reset": accounts.SESSION_ENDED,
                   "role-change": accounts.ROLE_CHANGED}


@pytest.mark.parametrize("change", list(_CHANGE_MESSAGE))
def test_account_that_can_no_longer_be_used_cannot_connect(ws_client, monkeypatch, accounts_db,
                                                           change: str) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    token = _account_token(accounts_db, "boss")
    _change(accounts_db, "boss", change)
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text(json.dumps({"type": "auth", "token": token}))
        error = _expect_rejected(ws)
    assert error["message"] == _CHANGE_MESSAGE[change]
    assert len(app_module.ws_clients) == 0


@pytest.mark.parametrize("change", list(_CHANGE_MESSAGE))
def test_connection_is_closed_at_the_next_account_check(ws_client, monkeypatch, accounts_db, change: str) -> None:
    """issue 的重現：停用之前連上的即時資料一直收得到。現在每 ACCOUNT_RECHECK_S 秒再查，帳號不能用了就關。"""
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text(json.dumps({"type": "auth", "token": _account_token(accounts_db, "boss")}))
        _wait_registered()
        first_check = time.time() + ra.ACCOUNT_RECHECK_S + 1
        _broadcast(ws, now=first_check)  # 查過、帳號還能用：照常收
        assert _recv_json(ws)[0]["activeFaults"] == [FAULT]
        _change(accounts_db, "boss", change)
        _broadcast(ws, now=first_check + ra.ACCOUNT_RECHECK_S)
        error = _expect_rejected(ws)
    assert error["message"] == _CHANGE_MESSAGE[change]
    assert len(app_module.ws_clients) == 0


def test_other_connections_keep_receiving_when_one_account_is_deactivated(ws_client, monkeypatch,
                                                                          accounts_db) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime") as boss, \
            ws_client.websocket_connect("/ws/realtime") as staff:
        boss.send_text(json.dumps({"type": "auth", "token": _account_token(accounts_db, "boss")}))
        staff.send_text(json.dumps({"type": "auth", "token": _account_token(accounts_db, "staff")}))
        _wait_registered(2)
        _change(accounts_db, "staff", "deactivate")
        _broadcast(boss, now=time.time() + ra.ACCOUNT_RECHECK_S + 1)
        assert _recv_json(boss)[0]["activeFaults"] == [FAULT]
        _expect_rejected(staff)
        assert len(app_module.ws_clients) == 1  # 主管那條還登記著（離開 with 之後兩條都會關）


def _expect_unavailable(ws) -> Dict[str, object]:
    error = _recv_json(ws)
    closing = _recv(ws)
    assert closing["type"] == "websocket.close", closing
    assert closing["code"] == ra.UNAVAILABLE_CLOSE_CODE == 1011
    assert isinstance(error, dict) and error["type"] == "error" and error["code"] == 1011
    return error


def _broken_lookup(_user_id: str) -> Optional[AuthUser]:
    raise RuntimeError("database is locked")


def test_account_database_unavailable_at_connect_closes_with_1011(ws_client, monkeypatch, accounts_db) -> None:
    """不是 token 的問題：不送 4401（前端會叫人重新登入），以 1011 關閉、前端照一般的斷線重連。"""
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    token = _account_token(accounts_db, "boss")
    monkeypatch.setattr(accounts, "_lookup", _broken_lookup)
    with ws_client.websocket_connect("/ws/realtime", headers={"Authorization": f"Bearer {token}"}) as ws:
        error = _expect_unavailable(ws)
    assert "database is locked" not in str(error["message"])
    assert len(app_module.ws_clients) == 0


def test_account_database_unavailable_while_connected_keeps_the_connection(ws_client, monkeypatch,
                                                                            accounts_db) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    with ws_client.websocket_connect("/ws/realtime") as ws:
        ws.send_text(json.dumps({"type": "auth", "token": _account_token(accounts_db, "boss")}))
        _wait_registered()
        monkeypatch.setattr(accounts, "_lookup", _broken_lookup)
        first_check = time.time() + ra.ACCOUNT_RECHECK_S + 1
        _broadcast(ws, now=first_check)  # 查不到：先不動
        assert _recv_json(ws)[0]["activeFaults"] == [FAULT]
        monkeypatch.setattr(accounts, "_lookup", auth_router_module.find_user)
        _change(accounts_db, "boss", "deactivate")
        _broadcast(ws, now=first_check + ra.ACCOUNT_RECHECK_S)  # 下一次查得到：關
        _expect_rejected(ws)


def test_connection_without_an_account_is_never_checked(ws_client, monkeypatch) -> None:
    """不強制登入時連線沒有帳號：不查帳號資料庫。"""
    calls: List[str] = []

    def lookup(user_id: str) -> Optional[AuthUser]:
        calls.append(user_id)
        return None

    monkeypatch.setattr(accounts, "_lookup", lookup)
    with ws_client.websocket_connect("/ws/realtime") as ws:
        _wait_registered()
        _broadcast(ws, now=time.time() + 100 * ra.ACCOUNT_RECHECK_S)
        assert _recv_json(ws)[0]["activeFaults"] == [FAULT]
    assert calls == []


def test_server_lifespan_registers_the_account_lookup(monkeypatch) -> None:
    """伺服器啟動時登記查帳號的方式（和登入同一個帳號資料庫），關閉時拿掉。"""

    class _Registry:
        def migrate_legacy_db(self, _path: Path) -> None:
            return None

        def ensure_default_farm(self) -> str:
            return "ft_farm"

    class _Broker:
        _om_loop = None
        simulator = None

        def stop(self) -> None:
            return None

    async def _idle() -> None:
        await asyncio.sleep(3600)

    monkeypatch.setattr(app_module, "farm_registry", _Registry())
    monkeypatch.setattr(app_module, "broker", _Broker())
    monkeypatch.setattr(app_module, "_apply_continuous_run_settings", lambda _farm_id: None)
    monkeypatch.setattr(app_module, "_ws_broadcast_loop", _idle)
    monkeypatch.setattr(accounts, "_lookup", None)
    monkeypatch.delenv("WMOM_OPCUA_ENABLE", raising=False)

    async def run() -> None:
        async with app_module.lifespan(app_module.app):
            assert accounts.get_account_lookup() is auth_router_module.find_user
        assert accounts.get_account_lookup() is None

    anyio.run(run)


# ── 單元 ──────────────────────────────────────────────────────────────────────


def test_hide_active_faults_does_not_touch_the_original() -> None:
    readings = _readings()
    hidden = ra.hide_active_faults(readings)
    assert [r.activeFaults for r in hidden] == [None, None]
    assert readings[0].activeFaults == [FAULT]
    assert hidden[0].model_dump(exclude={"activeFaults"}) == readings[0].model_dump(exclude={"activeFaults"})


def test_fault_view_roles_are_supervisor_and_admin() -> None:
    assert ra.FAULT_VIEW_ROLES == {ra.Role.SUPERVISOR, ra.Role.ADMIN}
    assert ra.sees_active_faults(None) is True


def test_viewer_expiry_follows_the_token() -> None:
    viewer = ra.viewer_from_token(_token("employee", ttl_seconds=100))
    assert viewer.sees_faults is False
    assert viewer.expires_at is not None
    assert not viewer.expired(viewer.expires_at - 1)
    assert viewer.expired(viewer.expires_at)
    assert not ra.OPEN_VIEWER.expired(1e12)
