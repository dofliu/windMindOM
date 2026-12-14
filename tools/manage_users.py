"""登入帳號的管理 CLI（WMOM-20261207-02，長期運轉的部署）。

直接操作帳號資料庫（不必登入）：建帳號、列出、重設密碼、停用 / 恢復。和 admin 端點
``POST /api/auth/users`` 用同一個資料庫；系統沒有改密碼的畫面與端點，忘記密碼就用這支重設。
請在伺服器那台機器、用與伺服器相同的 ``WMOM_AUTH_DB_URL`` 執行（環境變數沒設時讀專案根目錄的
``.env``，和 ``run.py`` 一樣）。伺服器不必重啟：改了馬上生效。停用與重設密碼會讓這個帳號已經登入的地方
全部要重新登入（帳號的登入版本加一，之前發出的 token 失效；即時資料的連線 15 秒內斷開，WMOM-20261210-04）；
恢復帳號不會讓停用前的 token 又能用。

範例：
  # 建帳號（會問兩次密碼；角色 employee / leader / supervisor / treasury / admin）
  python tools/manage_users.py create wang --name "王小明" --role supervisor

  # 列出帳號、重設密碼、停用 / 恢復
  python tools/manage_users.py list
  python tools/manage_users.py set-password wang
  python tools/manage_users.py deactivate wang
  python tools/manage_users.py activate wang

只在 production（``WMOM_DEV_MODE`` 不是 true）有意義：dev 模式的伺服器用記憶體裡的示範帳號，不讀這個資料庫。
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path
from typing import List, Optional
from uuid import uuid4

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from modules.auth.passwords import hash_password  # noqa: E402
from modules.auth.roles import Role  # noqa: E402
from modules.auth.users import AuthUser  # noqa: E402

MIN_PASSWORD_LENGTH = 8  # 同 modules/auth/schemas.py 的 CreateUserRequest
DEFAULT_AUTH_DB_URL = "sqlite:///./wmom_auth.db"  # 同 modules/auth/users.py


def _store():  # noqa: ANN202  回傳 SqlUserStore（lazy import：建立時才連資料庫）
    """開帳號資料庫；和伺服器一樣，資料庫是空的、又設了 ``WMOM_ADMIN_USER`` / ``WMOM_ADMIN_PASSWORD`` 就先建初始
    admin——否則在伺服器第一次有人登入之前先用這支建了別的帳號，資料庫就不是空的，admin 永遠不會被建立。"""
    from modules.auth.repository import SqlUserStore
    from modules.auth.users import bootstrap_admin_if_empty

    store = SqlUserStore(os.environ.get("WMOM_AUTH_DB_URL", "").strip() or DEFAULT_AUTH_DB_URL)
    if bootstrap_admin_if_empty(store):
        print(f"帳號資料庫是空的：先依 WMOM_ADMIN_USER 建立管理員 {os.environ.get('WMOM_ADMIN_USER', '').strip()}。")
    return store


def _read_password(from_stdin: bool) -> str:
    """讀新密碼：``--password-stdin`` 讀標準輸入的第一行，否則問兩次（不顯示）。

    Raises:
        ValueError: 兩次不同或太短。
    """
    if from_stdin:
        password = sys.stdin.readline().rstrip("\r\n")
    else:
        password = getpass.getpass("新密碼：")
        if getpass.getpass("再輸入一次：") != password:
            raise ValueError("兩次輸入的密碼不同")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"密碼至少 {MIN_PASSWORD_LENGTH} 個字")
    return password


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 進入點。

    Args:
        argv: 命令列參數（測試用）；None＝``sys.argv``。

    Returns:
        exit code（0 成功、1 帳號不存在或已存在、2 參數或密碼不對）。
    """
    parser = argparse.ArgumentParser(description="windMindOM 登入帳號的管理")
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create", help="建帳號")
    create.add_argument("username")
    create.add_argument("--name", required=True, help="顯示名稱")
    create.add_argument("--role", required=True, choices=[r.value for r in Role])
    create.add_argument("--password-stdin", action="store_true", help="從標準輸入讀密碼（給腳本用）")
    sub.add_parser("list", help="列出帳號")
    reset = sub.add_parser("set-password", help="重設密碼")
    reset.add_argument("username")
    reset.add_argument("--password-stdin", action="store_true", help="從標準輸入讀密碼（給腳本用）")
    for command, text in (("deactivate", "停用（不能登入，簽核與工單的紀錄留著）"), ("activate", "恢復")):
        sub.add_parser(command, help=text).add_argument("username")
    args = parser.parse_args(argv)

    if os.environ.get("WMOM_DEV_MODE", "").strip().lower() in ("1", "true", "yes", "on"):
        print("提醒：WMOM_DEV_MODE=true——dev 模式的伺服器用示範帳號，不讀這個資料庫。", file=sys.stderr)
    store = _store()
    if args.command == "list":
        users = store.list_users()
        if not users:
            print("沒有帳號。")
        for user in users:
            state = "有效" if user.is_active else "已停用"
            print(f"  {user.username:<16} {user.role.value:<10} {state:<4} {user.name}")
        return 0

    username = args.username.strip().lower()
    existing = store.get_by_username(username)
    if args.command == "create":
        if existing is not None:
            print(f"錯誤：帳號 {username} 已存在（要改密碼用 set-password）", file=sys.stderr)
            return 1
        try:
            password = _read_password(args.password_stdin)
        except ValueError as exc:
            print(f"錯誤：{exc}", file=sys.stderr)
            return 2
        store.add(AuthUser(id=str(uuid4()), username=username, name=args.name.strip() or username,
                           role=Role(args.role), password_hash=hash_password(password)))
        print(f"已建立帳號 {username}（{args.role}）。")
        return 0
    if existing is None:
        print(f"錯誤：找不到帳號 {username}", file=sys.stderr)
        return 1
    if args.command == "set-password":
        try:
            password = _read_password(args.password_stdin)
        except ValueError as exc:
            print(f"錯誤：{exc}", file=sys.stderr)
            return 2
        # 登入版本在資料庫裡加一（伺服器那邊同時改也不會少加），之前發出的 token 全部失效
        store.update_account(username, password_hash=hash_password(password), end_sessions=True)
        print(f"已重設 {username} 的密碼；這個帳號已經登入的地方要用新密碼重新登入。")
        return 0
    if args.command == "activate":
        # 恢復也加一：停用前發出、還沒到期的 token 不會因為恢復又能用（包括這個欄位之前就停用的帳號）
        store.update_account(username, is_active=True, end_sessions=True)
        print(f"已恢復帳號 {username}；要重新登入。")
        return 0
    store.update_account(username, is_active=False, end_sessions=True)
    print(f"已停用帳號 {username}；已經登入的地方馬上失效。")
    return 0


if __name__ == "__main__":
    from run import _load_dotenv  # 和伺服器讀同一份 .env 的 WMOM_AUTH_DB_URL（已經設的環境變數優先）

    _load_dotenv()
    sys.exit(main())
