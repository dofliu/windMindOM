"""啟動說明、一鍵啟動腳本與尾流測試程式（WMOM-20261224-01）。"""

from __future__ import annotations

import re
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from modules.auth.users import _DEMO_PASSWORD, _demo_users
from tools import wake_test

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "start_servers.ps1"

# 在 pwsh 裡換掉會動到系統的指令，再執行整支腳本：假裝 8100 被 PID 4242 佔用
_STUBS = """
function netstat { '  TCP    0.0.0.0:8100    0.0.0.0:0    LISTENING    4242'; '  TCP    [::]:8100    [::]:0    LISTENING    4242' }
function Get-Process { [pscustomobject]@{ ProcessName = 'python' } }
function Stop-Process { param($Id, [switch]$Force) Write-Output "STOPPED $Id" }
function Start-Process { Write-Output 'STARTED' }
function Start-Sleep { }
function Read-Host { 'ANSWER' }
"""


@pytest.mark.parametrize("document", ["README.md", "docs/STARTUP_GUIDE.md"])
def test_documented_demo_accounts_match_the_code(document: str) -> None:
    text = (REPO_ROOT / document).read_text(encoding="utf-8")
    rows = re.findall(r"\| `(\w+)` \| `(\w+)` \| ([A-Z]+)", text)
    assert rows == [(user.username, _DEMO_PASSWORD, user.role.name) for user in _demo_users()]


def test_start_script_can_be_read_by_windows_powershell() -> None:
    """Windows PowerShell 5.1 把沒有 BOM 的檔案當成系統編碼（Big5）讀，中文會變亂碼、甚至讀不懂腳本。"""
    assert SCRIPT.read_bytes().startswith(b"\xef\xbb\xbf")


def test_start_script_never_assigns_the_built_in_pid() -> None:
    """``$PID`` 是唯讀的內建變數：指定不進去，接著關掉的就是腳本自己的視窗。"""
    code = [line for line in SCRIPT.read_text(encoding="utf-8-sig").splitlines() if not line.strip().startswith("#")]
    assert not re.search(r"\$pid\b", "\n".join(code), re.IGNORECASE)


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="這台機器沒有 PowerShell")
@pytest.mark.parametrize("answer, stopped, started", [("y", 1, 2), ("n", 0, 0), ("", 0, 0)])
def test_start_script_asks_before_closing_the_program_on_the_port(answer: str, stopped: int, started: int,
                                                                  tmp_path: Path) -> None:
    command = _STUBS.replace("ANSWER", answer) + f"\n. '{SCRIPT}'"
    result = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", command], cwd=tmp_path,
                            capture_output=True, text=True, encoding="utf-8", timeout=120, check=False)
    assert result.stderr == ""
    assert result.stdout.count("STOPPED 4242") == stopped
    assert result.stdout.count("STOPPED") == stopped
    assert result.stdout.count("STARTED") == started


def test_wake_test_says_what_to_do_when_the_server_is_not_running(monkeypatch: pytest.MonkeyPatch) -> None:
    def refused(*_args: object, **_kwargs: object) -> None:
        raise urllib.error.URLError("refused")

    monkeypatch.setattr(urllib.request, "urlopen", refused)
    with pytest.raises(SystemExit, match="python run.py"):
        wake_test.call("http://localhost:8100", "GET", "/api/turbines")
