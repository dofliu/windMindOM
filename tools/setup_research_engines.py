"""安裝研究台的尾流引擎（PyWake、FLORIS），各在自己的 Python 環境（WMOM-20270102-01）。

在跑伺服器的那台電腦、專案資料夾裡執行，要連外網；兩個合計約 1 GB。伺服器不必停，裝好之後重新整理畫面就有。
裝在 ``.research_engines/``（或環境變數 / ``.env`` 的 ``WMOM_RESEARCH_ENGINES``）。

範例：
  python tools/setup_research_engines.py             # 裝還沒裝的
  python tools/setup_research_engines.py --reinstall # 整個重裝（換版本、環境壞掉時）
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import venv
from pathlib import Path
from typing import List, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def install(engine: str, reinstall: bool) -> None:
    """裝一個引擎並試跑；失敗時丟例外。

    Args:
        engine: ``pywake`` 或 ``floris``。
        reinstall: 清掉舊的環境重裝。
    """
    from modules.research import runner

    home = runner.engines_home() / engine
    if reinstall or runner.engine_python(engine) is None:
        print(f"建立 {engine} 的環境：{home}", flush=True)
        venv.create(home, with_pip=True, clear=True)
    python = runner.engine_python(engine)
    assert python is not None
    requirements = runner.ENGINE_DIR / f"requirements-{engine}.txt"
    subprocess.run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", str(requirements)],
                   check=True)
    os.utime(home / "pyvenv.cfg")  # 正在跑的伺服器看它的時間決定要不要重讀版本
    versions = runner.engine_versions(engine) or {}
    print(f"{engine} 可以用了：" + "、".join(f"{name} {version}" for name, version in versions.items()), flush=True)


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 進入點；回傳 exit code（0 成功、1 有引擎沒裝成）。"""
    from modules.research import runner

    parser = argparse.ArgumentParser(description="安裝研究台的尾流引擎（PyWake、FLORIS）")
    parser.add_argument("--reinstall", action="store_true", help="清掉舊的環境重裝")
    args = parser.parse_args(argv)
    failed = []
    for engine in runner.ENGINES:
        try:
            install(engine, args.reinstall)
        except (subprocess.CalledProcessError, OSError, runner.EngineError) as exc:
            failed.append(engine)
            print(f"{engine} 沒裝成：{exc}", file=sys.stderr)
    if failed:
        print("常見原因：連不到外網，或 Python 版本太新還沒有對應的套件。修好後再執行一次即可。", file=sys.stderr)
        return 1
    print("接著可以執行 python tools/research.py check，確認算出來的和公布值一樣（約半分鐘）。")
    return 0


if __name__ == "__main__":
    from run import _load_dotenv  # 和伺服器讀同一份 .env（已經設的環境變數優先）

    _load_dotenv()
    raise SystemExit(main())
