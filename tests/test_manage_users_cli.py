"""``tools/manage_users.py``：登入帳號的管理 CLI（WMOM-20261207-02）。"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
for _path in (PROJECT_ROOT, PROJECT_ROOT / "tools"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import manage_users as cli  # noqa: E402
from modules.auth.repository import SqlUserStore  # noqa: E402
from modules.auth.roles import Role  # noqa: E402


@pytest.fixture()
def auth_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db = tmp_path / "auth.db"
    monkeypatch.setenv("WMOM_AUTH_DB_URL", f"sqlite:///{db}")
    monkeypatch.delenv("WMOM_DEV_MODE", raising=False)
    monkeypatch.delenv("WMOM_ADMIN_USER", raising=False)
    monkeypatch.delenv("WMOM_ADMIN_PASSWORD", raising=False)
    return db


def _stdin(monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO(text))


def test_create_then_the_server_store_can_log_in(auth_db: Path, monkeypatch, capsys) -> None:
    _stdin(monkeypatch, "correct horse\n")
    assert cli.main(["create", "Wang", "--name", "王小明", "--role", "supervisor", "--password-stdin"]) == 0
    server = SqlUserStore(f"sqlite:///{auth_db}")  # 伺服器那個程序開的 store
    user = server.authenticate("wang", "correct horse")
    assert user is not None and user.role is Role.SUPERVISOR and user.name == "王小明"
    assert b"correct horse" not in auth_db.read_bytes(), "只存雜湊"
    assert cli.main(["list"]) == 0 and "wang" in capsys.readouterr().out
    _stdin(monkeypatch, "another pass\n")
    assert cli.main(["create", "wang", "--name", "x", "--role", "employee", "--password-stdin"]) == 1


def test_reset_password_and_deactivate(auth_db: Path, monkeypatch) -> None:
    _stdin(monkeypatch, "first-pass\n")
    assert cli.main(["create", "lee", "--name", "Lee", "--role", "admin", "--password-stdin"]) == 0
    _stdin(monkeypatch, "second-pass\n")
    assert cli.main(["set-password", "lee", "--password-stdin"]) == 0
    server = SqlUserStore(f"sqlite:///{auth_db}")
    assert server.authenticate("lee", "first-pass") is None
    before = server.get_by_username("lee")
    assert server.authenticate("lee", "second-pass") is not None
    assert cli.main(["deactivate", "lee"]) == 0
    assert server.authenticate("lee", "second-pass") is None
    assert cli.main(["activate", "lee"]) == 0
    after = server.authenticate("lee", "second-pass")
    assert after is not None and before is not None and after.id == before.id, "ID 不變：簽核與工單的紀錄還對得上"


def test_bad_input(auth_db: Path, monkeypatch, capsys) -> None:
    _stdin(monkeypatch, "short\n")
    assert cli.main(["create", "a", "--name", "A", "--role", "employee", "--password-stdin"]) == 2
    assert cli.main(["set-password", "nobody", "--password-stdin"]) == 1
    assert cli.main(["deactivate", "nobody"]) == 1
    with pytest.raises(SystemExit):
        cli.main(["create", "a", "--name", "A", "--role", "boss"])
    answers = iter(["password-1", "password-2"])
    monkeypatch.setattr(cli.getpass, "getpass", lambda prompt="": next(answers))
    assert cli.main(["create", "b", "--name", "B", "--role", "employee"]) == 2, "兩次不同"
    assert "不同" in capsys.readouterr().err
    assert cli.main(["list"]) == 0 and "沒有帳號" in capsys.readouterr().out


def test_the_admin_from_the_settings_is_created_first(auth_db: Path, monkeypatch, capsys) -> None:
    """伺服器第一次有人登入前先建別的帳號：.env 的 admin 照樣建立（伺服器只在資料庫是空的時才建）。"""
    monkeypatch.setenv("WMOM_ADMIN_USER", "admin")
    monkeypatch.setenv("WMOM_ADMIN_PASSWORD", "first-admin-pass")
    _stdin(monkeypatch, "wang-pass-123\n")
    assert cli.main(["create", "wang", "--name", "王", "--role", "employee", "--password-stdin"]) == 0
    assert "建立管理員 admin" in capsys.readouterr().out
    server = SqlUserStore(f"sqlite:///{auth_db}")
    admin = server.authenticate("admin", "first-admin-pass")
    assert admin is not None and admin.role is Role.ADMIN
    assert server.authenticate("wang", "wang-pass-123") is not None
    assert cli.main(["list"]) == 0 and "建立管理員" not in capsys.readouterr().out, "只在資料庫是空的時候"


def test_deactivate_and_password_reset_end_the_sessions_on_the_running_server(auth_db: Path, monkeypatch) -> None:
    """WMOM-20261210-04：伺服器開著、這支在另一個程序停用 / 重設密碼——停用前 / 重設前發的 token 下一個請求就失效，
    恢復帳號也不會讓它們又能用。伺服器那邊開的是另一個 store 物件（同一個資料庫），沒有快取。"""
    import secrets

    from modules.auth import accounts
    from modules.auth.tokens import create_access_token, decode_access_token

    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    _stdin(monkeypatch, "first-pass\n")
    assert cli.main(["create", "chen", "--name", "陳", "--role", "leader", "--password-stdin"]) == 0
    server = SqlUserStore(f"sqlite:///{auth_db}")
    monkeypatch.setattr(accounts, "_lookup", server.get_by_id)

    def login(password: str) -> dict:
        user = server.authenticate("chen", password)
        assert user is not None
        token = create_access_token(subject=user.id, role=user.role.value, name=user.name,
                                    version=user.token_version)  # 同 /api/auth/login
        return decode_access_token(token)

    before = login("first-pass")
    accounts.check_token_payload(before)
    assert cli.main(["deactivate", "chen"]) == 0
    with pytest.raises(accounts.AccountError, match="停用"):
        accounts.check_token_payload(before)
    assert cli.main(["activate", "chen"]) == 0
    with pytest.raises(accounts.AccountError):
        accounts.check_token_payload(before)
    second = login("first-pass")
    accounts.check_token_payload(second)

    _stdin(monkeypatch, "second-pass\n")
    assert cli.main(["set-password", "chen", "--password-stdin"]) == 0
    with pytest.raises(accounts.AccountError):
        accounts.check_token_payload(second)
    third = login("second-pass")
    accounts.check_token_payload(third)
    assert [before["ver"], second["ver"], third["ver"]] == [0, 1, 2]
