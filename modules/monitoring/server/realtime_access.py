"""即時資料的登入與檢視範圍：``/ws/realtime`` 與目前讀值的 REST（WMOM-20261210-02）。

強制登入（``WMOM_AUTH_ENFORCE=true``）時，``/ws/realtime`` 和 ``GET /api/turbines`` 同一個規則：要登入的
token，沒有或無效就拒絕——送一則 ``{"type": "error", "code": 4401, "message": ...}`` 再以 4401 關閉
（和 ``/ws/replay`` 同一個樣子）。token 的帶法：

- 連上之後的第一則訊息 ``{"type": "auth", "token": "<JWT>"}``（瀏覽器：瀏覽器的 WebSocket 不能設標頭）；
- 或 ``Authorization: Bearer <JWT>`` 標頭（不是瀏覽器的程式），有標頭就不等第一則訊息。

**不放在網址的查詢參數**：uvicorn 每接受一條 WebSocket 連線，就把含查詢字串的路徑寫進 log（INFO），
登入的 token 會留在伺服器的 log 裡、每次重連再寫一次。``/ws/replay`` 用查詢參數帶的是回放 token——只能連
一個回放、可以撤銷；登入的 token 能打所有 API，不能這樣帶。

讀值裡的 ``activeFaults``（故障情境、注入時間、嚴重度——就是答案）只給主管與管理員（``FAULT_VIEW_ROLES``），
其他角色收到的是 ``null``；``/ws/realtime``、``GET /api/turbines``、``GET /api/turbines/{id}``、
``GET /api/export/snapshot`` 同一套（``hide_active_faults``），列出注入中故障的 ``GET /api/faults/active``
只給主管。連線期間 token 到期就以 4401 關閉（REST 到期也要重新登入）。

token 的帳號（WMOM-20261210-04，``modules/auth/accounts.py``）：連上時和 REST 一樣查帳號——停用、角色改了、
重設過密碼就拒絕；連線期間每 ``ACCOUNT_RECHECK_S`` 秒再查一次，帳號不能用了就以 4401 關閉。帳號資料庫讀不到時
連上的那一刻以 1011 關閉（前端過一下自己重連，不叫人重新登入），連線期間讀不到就先不動、下一次再查。

不強制登入（開發、教室裡的示範）時照舊：不用 token、什麼都看得到；前端照樣送的 ``auth`` 訊息由連線的接收
迴圈丟掉。
"""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Optional, Sequence

from fastapi import WebSocket, WebSocketDisconnect

from modules.auth import accounts
from modules.auth.dependencies import Actor, is_auth_enforced
from modules.auth.roles import Role
from modules.auth.tokens import TokenError, decode_access_token
from shared.dev_mode import is_dev_mode_enabled

try:
    from .models import TurbineReading
except ImportError:  # sys.path 注入模式（modules/monitoring 在 sys.path）
    from server.models import TurbineReading  # type: ignore[no-redef]

# 等第一則訊息（auth）最多幾秒；前端一連上就送，超過就當作沒有帶 token
REALTIME_AUTH_TIMEOUT_S: float = 5.0
# 沒登入 / token 無效 / 到期的關閉碼（和 /ws/replay 的 token 無效同一個碼）
UNAUTHORIZED_CLOSE_CODE: int = 4401
# auth 訊息的長度上限（JWT 幾百個字；比這長的不解析）
MAX_AUTH_MESSAGE_CHARS: int = 16 * 1024
# 看得到 activeFaults 的角色：會注入 / 清除故障的人（主管）與管理員
FAULT_VIEW_ROLES: FrozenSet[Role] = frozenset({Role.SUPERVISOR, Role.ADMIN})
# 連線期間多久再查一次帳號還能不能用（WMOM-20261210-04）：停用之後最多這麼久就斷
ACCOUNT_RECHECK_S: float = 15.0
# 帳號資料庫讀不到時的關閉碼（伺服器內部錯誤；前端照一般的斷線重連，不叫人重新登入）
UNAVAILABLE_CLOSE_CODE: int = 1011

NEED_LOGIN = ('需要登入：連上之後第一則訊息送 {"type": "auth", "token": "<登入的 token>"}，'
              '或帶 Authorization: Bearer 標頭')
LOGIN_EXPIRED = "登入已過期，請重新登入"


class RealtimeAuthError(Exception):
    """這條連線不能收即時資料（沒有 token、token 無效或到期、帳號不能用了）；訊息會送給連線的一方。"""


class RealtimeUnavailable(Exception):
    """現在決定不了這條連線能不能收（帳號資料庫讀不到）；以 1011 關閉，前端稍後重連。"""


@dataclass(frozen=True)
class RealtimeViewer:
    """一條即時資料連線看得到什麼。

    Attributes:
        sees_faults: 收不收得到 ``activeFaults``。
        expires_at: token 到期的時間（epoch 秒）；None＝不會到期（不強制登入、開發模式的身分）。
        subject: token 的帳號 id；None＝沒有 token（不強制登入、開發模式的身分），不再查帳號。
        role: token 的角色（再查帳號時比對）。
        token_version: token 的登入版本（``accounts.token_version``）。
    """

    sees_faults: bool
    expires_at: Optional[float] = None
    subject: Optional[str] = None
    role: Optional[str] = None
    token_version: Optional[int] = None

    def expired(self, now: Optional[float] = None) -> bool:
        """token 到期了沒（規則和 ``decode_access_token`` 一樣：現在 ≥ exp 就到期）。

        Args:
            now: 現在的時間（epoch 秒）；預設 ``time.time()``。

        Returns:
            到期了就是 True；沒有到期時間的永遠是 False。
        """
        if self.expires_at is None:
            return False
        return (time.time() if now is None else now) >= self.expires_at


# 不強制登入時的連線：什麼都看得到、不會到期
OPEN_VIEWER = RealtimeViewer(sees_faults=True)


def sees_active_faults(actor: Optional[Actor]) -> bool:
    """這個身分看不看得到 ``activeFaults``。

    Args:
        actor: 已驗證的身分；None＝沒有強制登入（``resolve_actor_when_enforced`` 的回傳），什麼都看得到。

    Returns:
        主管、管理員或沒有強制登入時是 True。
    """
    return actor is None or actor.role in FAULT_VIEW_ROLES


def hide_active_faults(readings: Sequence[TurbineReading]) -> List[TurbineReading]:
    """拿掉讀值裡的 ``activeFaults``（給看不到故障情境的角色）。

    Args:
        readings: 目前的讀值。

    Returns:
        ``activeFaults`` 是 None 的副本；其他欄位不變（原本的物件不改）。
    """
    return [reading.model_copy(update={"activeFaults": None}) for reading in readings]


def viewer_from_token(token: Optional[str]) -> RealtimeViewer:
    """強制登入時：token → 這條連線看得到什麼。

    規則同 ``get_current_actor``：沒有 token 時，開發模式（``WMOM_DEV_MODE``）用開發用的身分（管理員），
    否則拒絕；token 無效或過期一律拒絕（開發模式也一樣）。

    Args:
        token: 登入的 token；None＝沒有帶。

    Returns:
        依 token 的角色決定 ``sees_faults``，``expires_at`` 是 token 的 ``exp``；帶著帳號 id、角色與登入版本，
        連線期間再查帳號用。

    Raises:
        RealtimeAuthError: 沒有 token（不是開發模式）、token 無效或過期、角色無法解析、帳號不能用了。
        RealtimeUnavailable: 帳號資料庫讀不到。
    """
    if token is None:
        if is_dev_mode_enabled():
            return RealtimeViewer(sees_faults=True)
        raise RealtimeAuthError(NEED_LOGIN)
    try:
        payload = decode_access_token(token)
    except TokenError as exc:
        raise RealtimeAuthError(f"token 無效：{exc}") from exc
    try:
        role = Role(payload["role"])
    except (KeyError, ValueError) as exc:
        raise RealtimeAuthError("token 的角色無法解析") from exc
    try:
        accounts.check_token_payload(payload)
    except accounts.AccountError as exc:
        raise RealtimeAuthError(str(exc)) from exc
    except accounts.AccountUnavailable as exc:
        raise RealtimeUnavailable(str(exc)) from exc
    exp = payload.get("exp")
    return RealtimeViewer(sees_faults=role in FAULT_VIEW_ROLES,
                          expires_at=float(exp) if isinstance(exp, int) else None,
                          subject=str(payload.get("sub", "")), role=role.value,
                          token_version=accounts.token_version(payload))


def account_still_valid(viewer: RealtimeViewer) -> Optional[str]:
    """連線期間再查一次帳號（會查資料庫：在事件迴圈裡要放到執行緒跑）。

    Args:
        viewer: 這條連線看得到什麼。

    Returns:
        帳號不能用了的原因；還能用、沒有帳號（不強制登入、開發模式的身分）或資料庫讀不到（下一次再查）是 None。
    """
    if viewer.subject is None:
        return None
    try:
        accounts.check_account(viewer.subject, viewer.role or "", viewer.token_version)
    except accounts.AccountError as exc:
        return str(exc)
    except accounts.AccountUnavailable:
        return None
    return None


def _bearer(header: str) -> Optional[str]:
    """``Authorization: Bearer <token>`` → token；不是這個格式回 None。"""
    prefix = "Bearer "
    if header.startswith(prefix):
        return header[len(prefix):].strip() or None
    return None


async def _first_message_token(ws: WebSocket, timeout_s: float) -> Optional[str]:
    """等第一則訊息，是 ``{"type": "auth", "token": "..."}`` 就回 token。

    逾時、二進位訊息、太長、不是 JSON、不是 auth 訊息都回 None（當作沒有帶 token）。

    Raises:
        WebSocketDisconnect: 等的時候對方關了。
    """
    try:
        message = await asyncio.wait_for(ws.receive(), timeout=timeout_s)
    except asyncio.TimeoutError:
        return None
    if message.get("type") == "websocket.disconnect":
        raise WebSocketDisconnect(int(message.get("code") or 1000))
    text = message.get("text")
    if not isinstance(text, str) or len(text) > MAX_AUTH_MESSAGE_CHARS:
        return None
    try:
        body = json.loads(text)
    except ValueError:
        return None
    if not isinstance(body, dict) or body.get("type") != "auth":
        return None
    token = body.get("token")
    if not isinstance(token, str):
        return None
    return token.strip() or None


async def authenticate(ws: WebSocket, timeout_s: Optional[float] = None) -> RealtimeViewer:
    """已 accept 的 ``/ws/realtime`` 連線：決定它看得到什麼。

    不強制登入 → ``OPEN_VIEWER``，不等任何訊息。強制登入 → 先看 ``Authorization`` 標頭，沒有就等第一則訊息
    （最多 ``timeout_s`` 秒），再交給 ``viewer_from_token``。

    Args:
        ws: 已 accept 的連線。
        timeout_s: 等 auth 訊息最多幾秒；None＝``REALTIME_AUTH_TIMEOUT_S``（呼叫當下讀）。

    Returns:
        這條連線看得到什麼。

    Raises:
        RealtimeAuthError: 不能收即時資料。
        RealtimeUnavailable: 帳號資料庫讀不到。
        WebSocketDisconnect: 等 auth 訊息的時候對方關了。
    """
    if not is_auth_enforced():
        return OPEN_VIEWER
    token = _bearer(ws.headers.get("authorization", ""))
    if token is None:
        token = await _first_message_token(ws, REALTIME_AUTH_TIMEOUT_S if timeout_s is None else timeout_s)
    # 查帳號會讀資料庫：不在事件迴圈裡等
    return await asyncio.to_thread(viewer_from_token, token)


async def _close_with(ws: WebSocket, code: int, reason: str) -> None:
    """送一則 ``{"type": "error", "code": code, "message": reason}``，再以 ``code`` 關閉。"""
    try:
        await ws.send_text(json.dumps({"type": "error", "code": code, "message": reason}, ensure_ascii=False))
        await ws.close(code=code)
    except (RuntimeError, WebSocketDisconnect):  # 對方先關了
        pass


async def reject(ws: WebSocket, reason: str) -> None:
    """送一則錯誤訊息，再以 4401 關閉（和 ``/ws/replay`` 拒絕連線同一個樣子）。

    Args:
        ws: 已 accept 的連線。
        reason: 給連線一方看的原因。
    """
    await _close_with(ws, UNAUTHORIZED_CLOSE_CODE, reason)


async def close_unavailable(ws: WebSocket, reason: str) -> None:
    """帳號資料庫讀不到：送一則錯誤訊息，再以 1011 關閉（前端照一般的斷線重連，不叫人重新登入）。

    Args:
        ws: 已 accept 的連線。
        reason: 給連線一方看的原因。
    """
    await _close_with(ws, UNAVAILABLE_CLOSE_CODE, reason)


class RealtimeHub:
    """``/ws/realtime`` 開著的連線與各自看得到什麼；把同一批讀值依檢視範圍送出去。

    只在 asyncio 事件迴圈裡用（連線的 handler 與廣播迴圈），不跨執行緒、不必上鎖。
    """

    def __init__(self) -> None:
        self._clients: Dict[WebSocket, RealtimeViewer] = {}
        # 每條有帳號的連線下一次再查帳號的時間（epoch 秒，WMOM-20261210-04）
        self._account_check_at: Dict[WebSocket, float] = {}

    def __len__(self) -> int:
        return len(self._clients)

    def __contains__(self, ws: object) -> bool:
        return ws in self._clients

    def add(self, ws: WebSocket, viewer: RealtimeViewer, now: Optional[float] = None) -> None:
        """登記一條通過檢查的連線。

        Args:
            ws: 連線。
            viewer: 它看得到什麼。
            now: 現在的時間（epoch 秒；排下一次查帳號的時間）；預設 ``time.time()``。
        """
        self._clients[ws] = viewer
        if viewer.subject is not None:
            self._account_check_at[ws] = (time.time() if now is None else now) + ACCOUNT_RECHECK_S

    def discard(self, ws: WebSocket) -> None:
        """拿掉一條連線（沒有登記過也沒關係）。"""
        self._clients.pop(ws, None)
        self._account_check_at.pop(ws, None)

    def clear(self) -> None:
        """拿掉全部連線（測試用）。"""
        self._clients.clear()
        self._account_check_at.clear()

    async def _account_revoked(self, ws: WebSocket, viewer: RealtimeViewer, now: float) -> Optional[str]:
        """到了就再查一次這條連線的帳號；不能用了回原因（查資料庫在執行緒裡跑）。"""
        due = self._account_check_at.get(ws)
        if due is None or now < due:
            return None
        self._account_check_at[ws] = now + ACCOUNT_RECHECK_S
        if accounts.get_account_lookup() is None:
            return None
        return await asyncio.to_thread(account_still_valid, viewer)

    async def broadcast(self, readings: Sequence[TurbineReading], now: Optional[float] = None) -> None:
        """把讀值送給每一條連線：看不到故障情境的收到 ``activeFaults`` 是 null 的版本。

        token 到期、帳號不能用了（每 ``ACCOUNT_RECHECK_S`` 秒查一次）的連線以 4401 關閉、不再送；送不出去的
        連線拿掉。兩種版本都只在有人要時才序列化一次。

        Args:
            readings: 目前的讀值。
            now: 判定 token 到期與排查帳號用的現在時間（epoch 秒）；預設 ``time.time()``。
        """
        current = time.time() if now is None else now
        payloads: Dict[bool, str] = {}

        def payload(sees_faults: bool) -> str:
            if sees_faults not in payloads:
                rows = readings if sees_faults else hide_active_faults(readings)
                payloads[sees_faults] = json.dumps([row.model_dump(mode="json") for row in rows], default=str)
            return payloads[sees_faults]

        # 送的時候會讓出事件迴圈（其他連線可能進來或斷線）：走訪的是當下的副本
        for ws, viewer in list(self._clients.items()):
            if viewer.expired(current):
                self.discard(ws)
                await reject(ws, LOGIN_EXPIRED)
                continue
            revoked = await self._account_revoked(ws, viewer, current)
            if revoked is not None:
                self.discard(ws)
                await reject(ws, revoked)
                continue
            if ws not in self._clients:  # 查帳號的時候斷線了
                continue
            try:
                await ws.send_text(payload(viewer.sees_faults))
            except Exception:  # 連線已經斷了（各種傳輸層的錯誤），之後不再送
                self.discard(ws)
