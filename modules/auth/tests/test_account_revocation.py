"""停用、重設密碼之後，之前發出的 token 馬上失效（WMOM-20261210-04）。

完整功能測試發現：帳號停用之後，停用前登入拿到的 token 還能用到過期（12 小時）。鎖住：

1. 伺服器登記了查帳號的方式時（``accounts.set_account_lookup``），每次驗 token 都查帳號——
   ``get_current_actor``（``/api/auth/me``、``require_role`` / ``require_roles``）、``resolve_actor_id``、
   ``resolve_actor_id_optional`` 都是：帳號不存在、停用、角色改了、登入版本對不上 → 401；查帳號出錯 → 503。
2. 停用、恢復與重設密碼讓登入版本加一（``update_account`` 的 ``end_sessions``，在資料庫裡加），恢復帳號不會
   讓舊的 token 又能用（包括這個欄位之前就停用的帳號）；重新登入拿到的 token 帶新的版本、可以用。
3. 資料庫裡的版本只往上：拿較早讀出的帳號寫回去不會把版本改回去。
4. 之前建的帳號資料庫（沒有 ``token_version`` 欄）開檔時補上，已有的帳號是 0；之前發出、沒有 ``ver`` 的 token
   當作 0——升級不用叫每個人重新登入。
5. 沒有登記時（自己建 app 的測試與工具）照舊只驗簽章與到期時間。
"""

from __future__ import annotations

import importlib
import json
import secrets
import sqlite3
import sys
import time
from dataclasses import replace
from pathlib import Path
from typing import Dict, Optional

import pytest
from fastapi import Depends, FastAPI, Request
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from modules.auth import accounts  # noqa: E402
from modules.auth import tokens  # noqa: E402
from modules.auth.dependencies import (  # noqa: E402
    require_role,
    require_roles,
    resolve_actor_id,
    resolve_actor_id_optional,
)
from modules.auth.passwords import hash_password  # noqa: E402
from modules.auth.repository import SqlUserStore  # noqa: E402
from modules.auth.roles import Role  # noqa: E402
from modules.auth.routers import router as auth_api  # noqa: E402
from modules.auth.users import AuthUser, InMemoryUserStore, with_sessions_ended  # noqa: E402

# ``modules.auth.routers`` 匯出的 ``router`` 蓋掉了同名的子模組：用 import_module 拿模組本身
auth_router_module = importlib.import_module("modules.auth.routers.auth_router")

_PW = secrets.token_urlsafe(12)
_NEW_PW = secrets.token_urlsafe(12)


@pytest.fixture(autouse=True)
def _env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    monkeypatch.delenv("WMOM_DEV_MODE", raising=False)


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SqlUserStore:
    """伺服器的帳號資料庫（暫存檔），登錄成登入與查帳號用的那一個——和伺服器 lifespan 的接法一樣。"""
    db = SqlUserStore(f"sqlite:///{tmp_path}/auth.db")
    for username, role in (("alice", Role.EMPLOYEE), ("bob", Role.LEADER), ("owner", Role.ADMIN)):
        db.add(AuthUser(f"id-{username}", username, username.title(), role, hash_password(_PW)))
    monkeypatch.setattr(auth_router_module, "_store", db)
    monkeypatch.setattr(accounts, "_lookup", auth_router_module.find_user)
    return db


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(auth_api)

    @app.get("/leader-area", dependencies=[Depends(require_role(Role.LEADER, Role.SUPERVISOR))])
    def leader_area() -> Dict[str, bool]:
        return {"ok": True}

    @app.get("/admin-area", dependencies=[Depends(require_roles(Role.ADMIN))])
    def admin_area() -> Dict[str, bool]:
        return {"ok": True}

    @app.post("/echo-actor")
    def echo_actor(request: Request) -> Dict[str, str]:
        return {"actor_id": resolve_actor_id(request, None)}

    @app.post("/echo-optional")
    def echo_optional(request: Request) -> Dict[str, Optional[str]]:
        return {"actor_id": resolve_actor_id_optional(request, None)}

    return TestClient(app)


def _login(client: TestClient, username: str, password: str = _PW) -> str:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return str(response.json()["access_token"])


def _bearer(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _deactivate(db: SqlUserStore, username: str) -> None:
    """和 ``tools/manage_users.py deactivate`` 一樣。"""
    assert db.update_account(username, is_active=False, end_sessions=True) is not None


def _activate(db: SqlUserStore, username: str) -> None:
    """和 ``tools/manage_users.py activate`` 一樣：恢復也讓登入版本加一。"""
    assert db.update_account(username, is_active=True, end_sessions=True) is not None


def _legacy_token(subject: str, role: str) -> str:
    """這次改動之前發出的 token：沒有 ``ver``。"""
    issued = int(time.time())
    payload = {"sub": subject, "role": role, "name": "Legacy", "iat": issued, "exp": issued + 3600}
    segments = [
        tokens._b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode()),
        tokens._b64url_encode(json.dumps(payload, separators=(",", ":")).encode()),
    ]
    signing_input = ".".join(segments).encode("ascii")
    return ".".join([*segments, tokens._sign(signing_input, tokens._get_secret())])


# ── 1. 停用：每一條驗 token 的路都拒絕 ─────────────────────────────────────────


def test_issue_repro_deactivated_account_token_stops_working_everywhere(store: SqlUserStore) -> None:
    """issue 的重現：bob 登入、被停用，停用前的 token 以前還能用 12 小時。現在每一條路都 401。"""
    client = _client()
    token = _login(client, "bob")
    assert client.get("/api/auth/me", headers=_bearer(token)).status_code == 200
    assert client.get("/leader-area", headers=_bearer(token)).status_code == 200
    assert client.post("/echo-actor", headers=_bearer(token)).json() == {"actor_id": "id-bob"}

    _deactivate(store, "bob")

    for method, path in (("GET", "/api/auth/me"), ("GET", "/leader-area"),
                         ("POST", "/echo-actor"), ("POST", "/echo-optional")):
        response = client.request(method, path, headers=_bearer(token))
        assert response.status_code == 401, (path, response.text)
        assert response.json()["detail"] == accounts.ACCOUNT_DISABLED, path
        assert response.headers.get("www-authenticate") == "Bearer", path


def test_always_enforced_endpoints_reject_a_deactivated_admin(store: SqlUserStore) -> None:
    client = _client()
    token = _login(client, "owner")
    assert client.get("/admin-area", headers=_bearer(token)).status_code == 200
    assert client.get("/api/auth/users", headers=_bearer(token)).status_code == 200
    _deactivate(store, "owner")
    assert client.get("/admin-area", headers=_bearer(token)).status_code == 401
    assert client.get("/api/auth/users", headers=_bearer(token)).status_code == 401


def test_other_accounts_are_not_affected(store: SqlUserStore) -> None:
    client = _client()
    alice = _login(client, "alice")
    bob = _login(client, "bob")
    _deactivate(store, "bob")
    assert client.get("/api/auth/me", headers=_bearer(alice)).status_code == 200
    assert client.get("/api/auth/me", headers=_bearer(bob)).status_code == 401


def test_deactivated_account_cannot_log_in_again(store: SqlUserStore) -> None:
    client = _client()
    _deactivate(store, "bob")
    assert client.post("/api/auth/login", json={"username": "bob", "password": _PW}).status_code == 401


# ── 2. 恢復、重設密碼、角色 ──────────────────────────────────────────────────


def test_reactivating_does_not_revive_old_tokens(store: SqlUserStore) -> None:
    client = _client()
    old = _login(client, "bob")
    _deactivate(store, "bob")
    _activate(store, "bob")

    response = client.get("/api/auth/me", headers=_bearer(old))
    assert response.status_code == 401
    assert response.json()["detail"] == accounts.SESSION_ENDED
    fresh = _login(client, "bob")
    assert tokens.decode_access_token(fresh)["ver"] == 2, "停用、恢復各加一"
    assert client.get("/api/auth/me", headers=_bearer(fresh)).json()["id"] == "id-bob"


def test_password_reset_ends_existing_sessions(store: SqlUserStore) -> None:
    client = _client()
    old = _login(client, "alice")
    store.update_account("alice", password_hash=hash_password(_NEW_PW), end_sessions=True)  # set-password

    response = client.get("/api/auth/me", headers=_bearer(old))
    assert response.status_code == 401 and response.json()["detail"] == accounts.SESSION_ENDED
    assert client.post("/api/auth/login", json={"username": "alice", "password": _PW}).status_code == 401
    fresh = _login(client, "alice", _NEW_PW)
    assert client.get("/api/auth/me", headers=_bearer(fresh)).status_code == 200


def test_role_change_requires_a_new_login(store: SqlUserStore) -> None:
    """舊的 token 帶著舊的角色：員工升主管、主管降員工都要重新登入，權限才對得上。"""
    client = _client()
    old = _login(client, "bob")
    user = store.get_by_username("bob")
    assert user is not None
    store.add(replace(user, role=Role.EMPLOYEE))

    response = client.get("/leader-area", headers=_bearer(old))
    assert response.status_code == 401 and response.json()["detail"] == accounts.ROLE_CHANGED
    fresh = _login(client, "bob")
    assert client.get("/api/auth/me", headers=_bearer(fresh)).json()["role"] == "employee"
    assert client.get("/leader-area", headers=_bearer(fresh)).status_code == 403


def test_token_for_an_unknown_account_is_rejected(store: SqlUserStore) -> None:
    """簽章對、但帳號不在這個資料庫（例如換了帳號資料庫、同一把 JWT 金鑰）。"""
    token = tokens.create_access_token(subject="id-ghost", role="admin", name="Ghost")
    response = _client().get("/api/auth/me", headers=_bearer(token))
    assert response.status_code == 401 and response.json()["detail"] == accounts.ACCOUNT_GONE


# ── 3. 查帳號出錯：503，不叫人重新登入 ─────────────────────────────────────────


def test_lookup_failure_is_503_not_401(store: SqlUserStore, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client()
    token = _login(client, "bob")

    def broken(_user_id: str) -> Optional[AuthUser]:
        raise RuntimeError("database is locked")

    monkeypatch.setattr(accounts, "_lookup", broken)
    for method, path in (("GET", "/api/auth/me"), ("GET", "/leader-area"), ("POST", "/echo-actor"),
                         ("POST", "/echo-optional")):
        response = client.request(method, path, headers=_bearer(token))
        assert response.status_code == 503, (path, response.text)
        assert "database is locked" not in response.text, "內部的錯誤訊息不給出去"


# ── 4. 版本只往上、之前的資料庫與 token ─────────────────────────────────────────


def test_version_never_goes_back(store: SqlUserStore, tmp_path: Path) -> None:
    """兩個 store 開同一個資料庫（伺服器與 manage_users.py）：拿停用前讀出的帳號寫回去，版本不會回到 0。"""
    stale = store.get_by_username("bob")
    other = SqlUserStore(f"sqlite:///{tmp_path}/auth.db")
    bob = other.get_by_username("bob")
    assert stale is not None and bob is not None
    other.add(with_sessions_ended(replace(bob, is_active=False)))
    store.add(replace(stale, name="Bob Renamed"))  # 較早讀出的那一份，版本還是 0
    after = store.get_by_username("bob")
    assert after is not None and after.token_version == 1 and after.name == "Bob Renamed"


def test_old_auth_database_gets_the_column(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """之前建的帳號資料庫沒有 ``token_version``：開檔時補上，已有的帳號是 0，舊的 token 照樣能用。"""
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as conn:  # 這次改動之前 SqlUserStore 建的表（SQLAlchemy 產生的 DDL）
        conn.execute("CREATE TABLE auth_users (id VARCHAR(64) NOT NULL, username VARCHAR(128) NOT NULL, "
                     "name VARCHAR(256) NOT NULL, role VARCHAR(32) NOT NULL, password_hash VARCHAR(512) NOT NULL, "
                     "is_active BOOLEAN NOT NULL, PRIMARY KEY (id))")
        conn.execute("CREATE UNIQUE INDEX ix_auth_users_username ON auth_users (username)")
        conn.execute("INSERT INTO auth_users VALUES ('id-old', 'old', 'Old', 'leader', ?, 1)",
                     (hash_password(_PW),))
    db = SqlUserStore(f"sqlite:///{path}")
    SqlUserStore(f"sqlite:///{path}")  # 再開一次（伺服器與工具都開過）不會出錯
    user = db.get_by_id("id-old")
    assert user is not None and user.token_version == 0 and user.is_active
    assert db.authenticate("old", _PW) is not None
    monkeypatch.setattr(accounts, "_lookup", db.get_by_id)
    accounts.check_token_payload(tokens.decode_access_token(_legacy_token("id-old", "leader")))
    db.add(with_sessions_ended(replace(user, is_active=False)))
    after = db.get_by_id("id-old")
    assert after is not None and after.token_version == 1
    with pytest.raises(accounts.AccountError):
        accounts.check_token_payload(tokens.decode_access_token(_legacy_token("id-old", "leader")))
    with sqlite3.connect(path) as conn:
        columns = [row[1] for row in conn.execute("PRAGMA table_info(auth_users)")]
    assert columns.count("token_version") == 1


def test_reactivating_an_account_disabled_before_the_upgrade_does_not_revive_its_tokens(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """這個欄位之前就停用的帳號：版本還是 0，停用前發的 token 沒有 ``ver``（當作 0）。恢復時不加版本的話，
    那些還沒到期的 token 又對得上（2026-12-13 程式審查）。"""
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as conn:  # 這次改動之前的表；帳號在那時候就停用了
        conn.execute("CREATE TABLE auth_users (id VARCHAR(64) NOT NULL, username VARCHAR(128) NOT NULL, "
                     "name VARCHAR(256) NOT NULL, role VARCHAR(32) NOT NULL, password_hash VARCHAR(512) NOT NULL, "
                     "is_active BOOLEAN NOT NULL, PRIMARY KEY (id))")
        conn.execute("CREATE UNIQUE INDEX ix_auth_users_username ON auth_users (username)")
        conn.execute("INSERT INTO auth_users VALUES ('id-old', 'old', 'Old', 'leader', ?, 0)",
                     (hash_password(_PW),))
    db = SqlUserStore(f"sqlite:///{path}")
    monkeypatch.setattr(accounts, "_lookup", db.get_by_id)
    legacy = tokens.decode_access_token(_legacy_token("id-old", "leader"))
    with pytest.raises(accounts.AccountError, match="停用"):
        accounts.check_token_payload(legacy)
    _activate(db, "old")
    with pytest.raises(accounts.AccountError) as exc_info:
        accounts.check_token_payload(legacy)
    assert str(exc_info.value) == accounts.SESSION_ENDED
    user = db.get_by_id("id-old")
    assert user is not None and user.is_active and user.token_version == 1


def test_in_memory_store_updates_only_the_given_fields() -> None:
    user = AuthUser("id-m", "mem", "Mem", Role.TREASURY, "hash", token_version=3)
    memory = InMemoryUserStore([user])
    stopped = memory.update_account("MEM", is_active=False, end_sessions=True)
    assert stopped == replace(user, is_active=False, token_version=4)
    renamed = memory.update_account("mem", password_hash="hash-2")
    assert renamed == replace(user, is_active=False, token_version=4, password_hash="hash-2")
    assert memory.get_by_id("id-m") == renamed
    assert memory.update_account("nobody", is_active=True) is None


def test_legacy_token_without_version_still_works_until_the_account_changes(store: SqlUserStore) -> None:
    """升級時不用叫每個人重新登入：之前發出、沒有 ``ver`` 的 token 當作 0；停用之後一樣失效。"""
    client = _client()
    legacy = _legacy_token("id-bob", "leader")
    assert client.get("/api/auth/me", headers=_bearer(legacy)).status_code == 200
    _deactivate(store, "bob")
    assert client.get("/api/auth/me", headers=_bearer(legacy)).status_code == 401


@pytest.mark.parametrize("claim", ["1", 1.0, True, None, [1]], ids=["string", "float", "bool", "null", "list"])
def test_version_claim_of_the_wrong_type_never_matches(claim: object, monkeypatch: pytest.MonkeyPatch) -> None:
    """``True == 1``、``1.0 == 1``：型別不對的 ``ver`` 不能剛好等於帳號的版本。"""
    assert accounts.token_version({"ver": claim}) is None

    def lookup(_user_id: str) -> Optional[AuthUser]:
        return AuthUser("id-x", "x", "X", Role.EMPLOYEE, "hash", token_version=1)

    monkeypatch.setattr(accounts, "_lookup", lookup)
    with pytest.raises(accounts.AccountError):
        accounts.check_token_payload({"sub": "id-x", "role": "employee", "ver": claim})
    accounts.check_token_payload({"sub": "id-x", "role": "employee", "ver": 1})


def test_missing_version_claim_counts_as_zero() -> None:
    assert accounts.token_version({}) == 0
    assert accounts.token_version({"ver": 3}) == 3


# ── 5. 沒有登記查帳號的方式：照舊 ──────────────────────────────────────────────


def test_without_a_registered_lookup_only_signature_and_expiry_are_checked(store: SqlUserStore,
                                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client()
    token = _login(client, "bob")
    _deactivate(store, "bob")
    monkeypatch.setattr(accounts, "_lookup", None)
    assert client.get("/api/auth/me", headers=_bearer(token)).status_code == 200


def test_in_memory_store_finds_users_by_id() -> None:
    user = AuthUser("id-m", "mem", "Mem", Role.TREASURY, "hash")
    memory = InMemoryUserStore([user])
    assert memory.get_by_id("id-m") == user
    assert memory.get_by_id("id-none") is None


def test_with_sessions_ended_only_bumps_the_version() -> None:
    user = AuthUser("id-v", "v", "V", Role.LEADER, "hash", token_version=4)
    bumped = with_sessions_ended(user)
    assert bumped.token_version == 5
    assert replace(bumped, token_version=4) == user


def test_login_token_carries_the_account_version(store: SqlUserStore) -> None:
    client = _client()
    assert tokens.decode_access_token(_login(client, "alice"))["ver"] == 0
    user = store.get_by_username("alice")
    assert user is not None
    store.add(with_sessions_ended(with_sessions_ended(user)))
    assert tokens.decode_access_token(_login(client, "alice"))["ver"] == 2
