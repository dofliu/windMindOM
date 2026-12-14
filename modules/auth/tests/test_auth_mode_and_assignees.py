"""``GET /api/auth/mode`` 與 ``GET /api/auth/assignees``（WMOM-20261210-05）。

前端開網頁時先問 ``/mode``：要登入的話先只顯示登入頁、登入之前不送其他 API（以前登入前就送了 6 個請求，
都是 401）。``/assignees`` 給建立工單與派工時選人（以前要填技師的 UUID）：只列啟用中的員工與組長，和建立
工單同一個角色限制（員工、組長、主管；派工是組長、主管，包含在內）。

帳號名稱與密碼都在執行期產生（原始碼裡沒有帳密的字面值）。
"""

from __future__ import annotations

import secrets
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from modules.auth.passwords import hash_password  # noqa: E402
from modules.auth.roles import Role  # noqa: E402
from modules.auth.routers import router as auth_router  # noqa: E402
from modules.auth.routers.auth_router import ASSIGNABLE_ROLES, set_user_store  # noqa: E402
from modules.auth.tokens import create_access_token  # noqa: E402
from modules.auth.users import AuthUser, InMemoryUserStore  # noqa: E402

_HASH = hash_password(secrets.token_urlsafe(12))


def _user(name: str, role: Role, *, active: bool = True) -> AuthUser:
    return AuthUser(
        id=f"id-{secrets.token_hex(4)}",
        username="u" + secrets.token_hex(4),
        name=name,
        role=role,
        password_hash=_HASH,
        is_active=active,
    )


@pytest.fixture(autouse=True)
def _setup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.delenv("WMOM_DEV_MODE", raising=False)
    monkeypatch.delenv("WMOM_AUTH_ENFORCE", raising=False)
    set_user_store(InMemoryUserStore())


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(auth_router)
    return TestClient(app)


def _headers(role: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=f'{role}-1', role=role, name=role)}"}


# ── /mode ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("value", "expected"),
    [("true", True), ("1", True), ("on", True), ("false", False), ("", False), (None, False)],
)
def test_mode_reports_whether_login_is_required(
    monkeypatch: pytest.MonkeyPatch, value: str | None, expected: bool
) -> None:
    if value is None:
        monkeypatch.delenv("WMOM_AUTH_ENFORCE", raising=False)
    else:
        monkeypatch.setenv("WMOM_AUTH_ENFORCE", value)
    response = _client().get("/api/auth/mode")
    assert response.status_code == 200
    assert response.json() == {"login_required": expected}


def test_mode_needs_no_login_and_tells_nothing_else(monkeypatch: pytest.MonkeyPatch) -> None:
    """強制登入時也不用 token 就查得到；只回 ``login_required``（不回報開發模式等其他設定）。"""
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    monkeypatch.setenv("WMOM_DEV_MODE", "true")
    response = _client().get("/api/auth/mode")
    assert response.status_code == 200
    assert response.json() == {"login_required": True}


def test_mode_ignores_a_bad_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """帶了過期 / 壞掉的 token 也照樣回答（前端還留著舊 token 時，開網頁先問的就是這個）。"""
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    response = _client().get("/api/auth/mode", headers={"Authorization": "Bearer not-a-token"})
    assert response.status_code == 200
    assert response.json() == {"login_required": True}


# ── /assignees ──────────────────────────────────────────────────────────────


def test_assignees_lists_active_employees_and_leaders_only() -> None:
    employee_b = _user("Bea", Role.EMPLOYEE)
    employee_a = _user("Ann", Role.EMPLOYEE)
    leader = _user("Abe", Role.LEADER)
    store = InMemoryUserStore(
        [
            employee_b,
            employee_a,
            leader,
            _user("Old", Role.EMPLOYEE, active=False),
            _user("Sue", Role.SUPERVISOR),
            _user("Tom", Role.TREASURY),
            _user("Ada", Role.ADMIN),
        ]
    )
    set_user_store(store)
    response = _client().get("/api/auth/assignees")
    assert response.status_code == 200
    body = response.json()
    # 員工在前（依名字），組長在後；停用的、主管、總務、管理員不列
    assert [row["id"] for row in body] == [employee_a.id, employee_b.id, leader.id]
    assert body[0] == {"id": employee_a.id, "name": "Ann", "role": "employee"}
    # 不給登入用的帳號名稱
    assert all(set(row) == {"id", "name", "role"} for row in body)


def test_assignable_roles_are_the_field_roles() -> None:
    assert ASSIGNABLE_ROLES == {Role.EMPLOYEE, Role.LEADER}


def test_assignees_is_empty_without_field_accounts() -> None:
    set_user_store(InMemoryUserStore([_user("Sue", Role.SUPERVISOR)]))
    response = _client().get("/api/auth/assignees")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    ("role", "status"),
    [("employee", 200), ("leader", 200), ("supervisor", 200), ("admin", 200), ("treasury", 403)],
)
def test_assignees_has_the_create_work_order_role_gate_when_login_is_required(
    monkeypatch: pytest.MonkeyPatch, role: str, status: int
) -> None:
    """和建立工單同一個限制：員工、組長、主管、管理員；總務 403。"""
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    set_user_store(InMemoryUserStore([_user("Ann", Role.EMPLOYEE)]))
    response = _client().get("/api/auth/assignees", headers=_headers(role))
    assert response.status_code == status
    if status == 200:
        assert [row["name"] for row in response.json()] == ["Ann"]


def test_assignees_needs_login_when_login_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    assert _client().get("/api/auth/assignees").status_code == 401


def test_assignees_is_open_when_login_is_not_required() -> None:
    """不強制登入時放行（建立工單與派工也是）。"""
    set_user_store(InMemoryUserStore([_user("Ann", Role.EMPLOYEE)]))
    response = _client().get("/api/auth/assignees")
    assert response.status_code == 200
    assert [row["name"] for row in response.json()] == ["Ann"]


@pytest.mark.parametrize("role", ["employee", "leader", "supervisor", "treasury", "admin"])
def test_assignees_and_creating_a_work_order_have_the_same_role_gate(
    monkeypatch: pytest.MonkeyPatch, role: str
) -> None:
    """看得到可派工的人＝可以建立工單的人（建單時就能指派）：兩邊的角色限制一起改。

    建立工單送空的請求體：角色不符是 403（角色檢查先做），通過角色檢查才是 422（請求體不對）。
    """
    from modules.workflow.routers.work_order_router import router as work_order_router

    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    app = FastAPI()
    app.include_router(auth_router)
    app.include_router(work_order_router)
    client = TestClient(app)
    listed = client.get("/api/auth/assignees", headers=_headers(role)).status_code
    created = client.post("/api/workflow/work-orders", json={}, headers=_headers(role)).status_code
    assert created in (403, 422)
    assert (listed == 200) == (created == 422)
