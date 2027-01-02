"""研究台的指令：檢查題目卡、重跑一次實驗（WMOM-20270102-01）。

平常用畫面就好；這裡給換電腦、換引擎版本、或拿到別人的紀錄時用。不用開伺服器。

範例：
  python tools/research.py check               # 兩關檢查：條件相同時差 0、和公布值差 0.5 % 以內
  python tools/research.py rerun 實驗.json      # 照畫面上「下載紀錄」的檔案再算一次，比對數字一不一樣
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def check() -> int:
    """跑每張卡的兩關檢查；全部通過是 0。"""
    from modules.research.cards import CARDS

    good = True
    for card in CARDS.values():
        print(f"{card.name_zh}（約半分鐘）", flush=True)
        results, versions = card.check()
        for row in results:
            good = good and bool(row["passed"])
            print(f"  {'通過' if row['passed'] else '沒過'}  {row['name_zh']}：{row['worst_pct']:.4f} %"
                  f"（上限 {row['limit_pct']} %）")
        print("  引擎：" + "；".join("、".join(f"{k} {v}" for k, v in parts.items()) for parts in versions.values()))
    return 0 if good else 1


def rerun(path: Path) -> int:
    """照一份紀錄再算一次；數字一樣是 0、不一樣是 1。"""
    from modules.research.cards import CARDS
    from modules.research.service import SAME_RESULT
    from modules.research.store import largest_difference

    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("card") not in CARDS or not record.get("result"):
        print("這個檔案不是研究台的紀錄，或那一次沒有算完", file=sys.stderr)
        return 2
    result, versions = CARDS[record["card"]].compute(record["inputs"])
    before = {key: value for key, value in record["result"].items() if key != "same_as"}
    same_shape, gap = largest_difference(before, result)
    if same_shape and gap <= SAME_RESULT:
        print(f"數字一樣（最大相對差 {gap:.1e}）")
        return 0
    print(f"數字不一樣，最大相對差 {gap:.2e}")
    for engine, parts in versions.items():
        old = (record.get("versions") or {}).get(engine)
        print(f"  {engine}：這裡 {parts}；紀錄 {old}" if old != parts else f"  {engine}：版本相同")
    return 1


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 進入點；回傳 exit code。"""
    from modules.research.runner import EngineError

    parser = argparse.ArgumentParser(description="研究台：檢查題目卡、重跑實驗")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="兩關檢查")
    again = commands.add_parser("rerun", help="照一份下載的紀錄再算一次")
    again.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        return check() if args.command == "check" else rerun(args.file)
    except EngineError as exc:
        print(exc, file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError) as exc:
        print(f"讀不了這個檔案：{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    from run import _load_dotenv  # 和伺服器讀同一份 .env（已經設的環境變數優先）

    _load_dotenv()
    raise SystemExit(main())
