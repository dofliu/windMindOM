"""登入的 token 對應的帳號還能不能用（WMOM-20261210-04）。

token 是簽過的、12 小時有效；以前只驗簽章與到期時間，帳號停用之後，停用前拿到的 token 還能用到過期。現在每次
驗 token（REST 的 ``get_current_actor`` 等、``/ws/realtime`` 連上時與連線期間）都查一次帳號：

- 帳號要存在、有效（``is_active``）；
- 角色要和 token 裡的一樣（角色改了要重新登入，不然舊的 token 帶著舊的權限）；
- 登入版本要對得上：token 的 ``ver`` ＝帳號的 ``token_version``。停用、恢復、重設密碼時版本加一
  （``UserStore.update_account`` 的 ``end_sessions``，在資料庫裡加），之前發出的 token 全部失效。恢復也加：
  這個欄位之前就停用的帳號版本還是 0，停用前發的 token（沒有 ``ver``，當作 0）不會因為恢復帳號又能用。

查帳號的方式由伺服器在啟動時登記（``set_account_lookup``，``modules/monitoring/server/app.py`` 的
lifespan，用登入用的同一個帳號資料庫）；沒有登記時不查（只驗簽章與到期——自己建 app 的測試與工具）。
不另外快取：用 id 查一筆帳號很便宜，停用馬上生效；``tools/manage_users.py`` 在另一個行程改資料庫，下一個請求
就看得到。
"""

from __future__ import annotations

import logging
from typing import Callable, Mapping, Optional

from .users import AuthUser

_log = logging.getLogger(__name__)

AccountLookup = Callable[[str], Optional[AuthUser]]

_lookup: Optional[AccountLookup] = None


class AccountError(Exception):
    """token 的帳號不能用了（不存在、停用、角色改了、登入版本對不上）；訊息給使用者看。"""


class AccountUnavailable(Exception):
    """查不到帳號資料庫（例外）；不是使用者的問題，稍後再試。"""


ACCOUNT_GONE = "帳號不存在，請重新登入"
ACCOUNT_DISABLED = "帳號已停用"
ROLE_CHANGED = "帳號的角色改了，請重新登入"
SESSION_ENDED = "這次登入已經失效（帳號停用過或重設過密碼），請重新登入"


def set_account_lookup(lookup: Optional[AccountLookup]) -> None:
    """登記查帳號的方式（伺服器啟動時）；None＝不查。

    Args:
        lookup: 依 id 取帳號（``UserStore.get_by_id``），找不到回 None。
    """
    global _lookup
    _lookup = lookup


def get_account_lookup() -> Optional[AccountLookup]:
    """目前登記的查帳號方式；沒有登記是 None。"""
    return _lookup


def token_version(payload: Mapping[str, object]) -> Optional[int]:
    """token 的登入版本：沒有 ``ver``（這個欄位之前發的）是 0；不是整數回 None（一定對不上）。

    Args:
        payload: 驗過簽章的 token 內容。

    Returns:
        版本；格式不對是 None。
    """
    version = payload.get("ver", 0)
    if isinstance(version, bool) or not isinstance(version, int):
        return None
    return version


def check_account(subject: str, role: str, version: Optional[int]) -> None:
    """token 的帳號還能不能用。

    Args:
        subject: token 的 ``sub``（帳號 id）。
        role: token 的 ``role``。
        version: token 的登入版本（:func:`token_version`）。

    Raises:
        AccountError: 帳號不存在、停用、角色改了或登入版本對不上。
        AccountUnavailable: 查帳號時出錯。
    """
    lookup = _lookup
    if lookup is None:
        return
    try:
        user = lookup(subject)
    except Exception as exc:  # 資料庫鎖住、檔案不見等；不是 token 的問題
        _log.warning("Account lookup failed for %s: %s", subject, exc)
        raise AccountUnavailable("帳號資料庫暫時讀不到，請稍後再試") from exc
    if user is None:
        raise AccountError(ACCOUNT_GONE)
    if not user.is_active:
        raise AccountError(ACCOUNT_DISABLED)
    if user.role.value != role:
        raise AccountError(ROLE_CHANGED)
    if version != user.token_version:
        raise AccountError(SESSION_ENDED)


def check_token_payload(payload: Mapping[str, object]) -> None:
    """:func:`check_account` 的 token 版：從驗過簽章的內容取 ``sub`` / ``role`` / ``ver``。

    Args:
        payload: ``decode_access_token`` 的回傳。

    Raises:
        AccountError: 帳號不能用了。
        AccountUnavailable: 查帳號時出錯。
    """
    check_account(str(payload.get("sub", "")), str(payload.get("role", "")), token_version(payload))
