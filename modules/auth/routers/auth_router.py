"""auth FastAPI router：登入發 token + 查目前身分（DEC-20260716-01）。

掛載於主 app（``modules/monitoring/server/app.py``）的 ``/api/auth`` 前綴。
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status

from ..api_keys import ApiKey, get_api_key_store, issue_api_key
from ..dependencies import Actor, get_current_actor, is_auth_enforced, require_role, require_roles
from ..passwords import hash_password
from ..roles import Role
from ..schemas import (
    ActorInfo,
    ApiKeyCreated,
    ApiKeyInfo,
    AuthMode,
    CreateApiKeyRequest,
    CreateUserRequest,
    LoginRequest,
    TokenResponse,
    UserInfo,
)
from ..tokens import create_access_token
from ..users import AuthUser, UserStore, build_default_store

router = APIRouter(prefix="/api/auth", tags=["auth"])

#: 派工時可以選的角色：做現場工作的人（員工、組長）。主管、總務、管理員不列（WMOM-20261210-05）。
ASSIGNABLE_ROLES: frozenset[Role] = frozenset({Role.EMPLOYEE, Role.LEADER})

# 模組層 user store，lazy 建立（首次使用才建，避免 import 時就碰 DB/檔案系統）。
_store: UserStore | None = None


def _get_store() -> UserStore:
    """取得（或首次建立）user store。dev_mode → in-memory demo；prod → SqlUserStore。"""
    global _store
    if _store is None:
        _store = build_default_store()
    return _store


def set_user_store(store: UserStore) -> None:
    """覆寫模組層 user store（測試 / 注入 DB store 用）。"""
    global _store
    _store = store


def find_user(user_id: str) -> AuthUser | None:
    """依 id 取帳號：驗 token 時查帳號還能不能用（WMOM-20261210-04）。

    伺服器啟動時登記給 ``modules.auth.accounts.set_account_lookup``——和登入用同一個帳號資料庫。

    Args:
        user_id: 帳號 id（token 的 ``sub``）。

    Returns:
        帳號；沒有是 None。
    """
    return _get_store().get_by_id(user_id)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest) -> TokenResponse:
    """以帳密登入，成功回 JWT + 主體資訊；失敗 401。

    token 帶帳號目前的登入版本（``ver``）：停用或重設密碼後版本加一，這個 token 就失效（WMOM-20261210-04）。
    """
    user = _get_store().authenticate(payload.username, payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="帳號或密碼錯誤",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(subject=user.id, role=user.role.value, name=user.name,
                                version=user.token_version)
    return TokenResponse(
        access_token=token,
        actor=ActorInfo(id=user.id, name=user.name, role=user.role),
    )


@router.get("/me", response_model=ActorInfo)
def me(actor: Actor = Depends(get_current_actor)) -> ActorInfo:
    """回傳目前請求的已驗證身分（無 / 無效 token 依 dev_mode → fallback 或 401）。"""
    return ActorInfo(id=actor.id, name=actor.name, role=actor.role)


@router.get("/mode", response_model=AuthMode)
def auth_mode() -> AuthMode:
    """這台伺服器要不要登入（``WMOM_AUTH_ENFORCE``）。不用登入就能查。

    前端開網頁時先問：要登入的話先只顯示登入頁，登入之前不送其他 API（WMOM-20261210-05——以前登入前
    就送了 6 個請求，都是 401，第一次開網頁的登入框標題還是「連線階段已過期」）。只回這一個值，不回報
    開發模式等其他設定。
    """
    return AuthMode(login_required=is_auth_enforced())


@router.get(
    "/assignees",
    response_model=list[ActorInfo],
    # 會指派人的兩個地方：建立工單（員工、組長、主管）與派工（組長、主管），取兩者合起來＝和建立工單
    #（POST /api/workflow/work-orders）同一個限制，管理員全權；不強制登入時放行，和它們一樣
    dependencies=[Depends(require_role(Role.EMPLOYEE, Role.LEADER, Role.SUPERVISOR))],
)
def list_assignees() -> list[ActorInfo]:
    """建立工單與派工時可以選的人：啟用中的員工與組長帳號（WMOM-20261210-05，以前要填技師的 UUID）。

    只給 id、名字、角色——不給登入用的帳號名稱。員工在前、組長在後，同一種依名字排。

    Returns:
        可以被派工的帳號。
    """
    users = [user for user in _get_store().list_users() if user.is_active and user.role in ASSIGNABLE_ROLES]
    users.sort(key=lambda user: (user.role is not Role.EMPLOYEE, user.name, user.id))
    return [ActorInfo(id=user.id, name=user.name, role=user.role) for user in users]


def _to_user_info(user: AuthUser) -> UserInfo:
    return UserInfo(id=user.id, username=user.username, name=user.name, role=user.role, is_active=user.is_active)


@router.post("/users", response_model=UserInfo, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: CreateUserRequest,
    _actor: Actor = Depends(require_roles(Role.ADMIN)),
) -> UserInfo:
    """admin 建立使用者（WMOM-20260716-04）。username 重複回 409。"""
    store = _get_store()
    if store.get_by_username(payload.username) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="username 已存在")
    user = AuthUser(
        id=str(uuid4()),
        username=payload.username,
        name=payload.name,
        role=payload.role,
        password_hash=hash_password(payload.password),
    )
    store.add(user)
    return _to_user_info(user)


@router.get("/users", response_model=list[UserInfo])
def list_users(_actor: Actor = Depends(require_roles(Role.ADMIN))) -> list[UserInfo]:
    """admin 列出所有使用者（不含密碼雜湊）。"""
    return [_to_user_info(u) for u in _get_store().list_users()]


# ── 外部系統的 API 金鑰（WMOM-20261125-02）────────────────────────────────


def _to_api_key_info(key: ApiKey) -> ApiKeyInfo:
    return ApiKeyInfo(
        id=key.id,
        name=key.name,
        prefix=key.prefix,
        scope=key.scope,
        created_at=key.created_at,
        created_by=key.created_by,
        last_used_at=key.last_used_at,
        revoked_at=key.revoked_at,
    )


@router.post("/api-keys", response_model=ApiKeyCreated, status_code=status.HTTP_201_CREATED)
def create_api_key(
    payload: CreateApiKeyRequest,
    actor: Actor = Depends(require_roles(Role.ADMIN)),
) -> ApiKeyCreated:
    """admin 發一把外部系統的唯讀金鑰。金鑰只在這個回應出現一次，之後查不到。"""
    try:
        record, key = issue_api_key(get_api_key_store(), payload.name, created_by=actor.id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return ApiKeyCreated(**_to_api_key_info(record).model_dump(), key=key)


@router.get("/api-keys", response_model=list[ApiKeyInfo])
def list_api_keys(_actor: Actor = Depends(require_roles(Role.ADMIN))) -> list[ApiKeyInfo]:
    """admin 列出全部金鑰（含已撤銷的；不含金鑰與雜湊）。"""
    return [_to_api_key_info(k) for k in get_api_key_store().list_keys()]


@router.delete("/api-keys/{key_id}", response_model=ApiKeyInfo)
def revoke_api_key(key_id: str, _actor: Actor = Depends(require_roles(Role.ADMIN))) -> ApiKeyInfo:
    """admin 撤銷一把金鑰（立刻失效；紀錄保留）。不存在回 404。"""
    store = get_api_key_store()
    revoked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if not store.revoke(key_id, revoked_at):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API 金鑰不存在")
    for key in store.list_keys():
        if key.id == key_id:
            return _to_api_key_info(key)
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API 金鑰不存在")
