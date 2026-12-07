"""備份長期運轉的資料（WMOM-20261207-02）：伺服器跑著也能備份。

備份的東西（都在伺服器的資料夾裡，見 docs/deploy/long_term_deployment.md）：

- 風場登錄 ``farms.db`` 與每座風場的 ``wind_farm.db``（讀值、事件、工單、故障紀錄、成本、設定）——用 SQLite 的
  線上備份（``sqlite3.Connection.backup``）一次複製完：伺服器照樣寫入（WAL 模式下讀不擋寫），備份是開始那一刻的
  完整快照，WAL 裡還沒併回主檔的也在。不分段複製——分段時來源每被寫一次就要從頭來，每 10 秒寫一次的風場 DB
  （熱資料約 2 GB）會永遠備不完。
- 每座風場的每日歸檔 ``live_archive/``（Parquet 日檔與索引）——日檔寫完就不再改（寫的時候先寫暫存檔再改名），
  照檔案複製；目的地已有同名、同大小的日檔就跳過，所以每天備到同一個資料夾只會多複製新的那幾天。
- 每座風場的即時模擬存檔 ``live_checkpoint.pkl``（有開 ``WMOM_LIVE_RESUME`` 才有）——在備那座風場的 DB 之前
  緊接著複製：存檔比 DB 舊不到一個存檔間隔（30 秒）加幾秒，還原後即時模擬從存檔那一刻接著跑，已經在 DB 裡的那一段
  重跑、去重（伺服器被強制關閉時本來就這樣；容許的範圍是 120 秒 × 時間倍率）。反過來（存檔比 DB 新）那幾秒的
  事件與工單會不見。
- 帳號與 API 金鑰的 ``wmom_auth.db``（``WMOM_AUTH_DB_URL``）。部署範本把它放在資料夾裡，跟著資料夾一起備；
  在資料夾外面時另外備到目的地的最上層。

位置和伺服器讀同一套設定：``FARM_DATA_DIR``、``WMOM_AUTH_DB_URL``，沒設時讀專案根目錄的 ``.env``（和
``run.py`` 一樣），再沒有就用預設（``modules/monitoring/data``、目前目錄的 ``wmom_auth.db``）。

範例：
  # 備到外接硬碟，每次一個新資料夾
  python tools/backup_data.py --dest E:/windMindOM-backup/2026-12-07

  # 只看會備哪些檔
  python tools/backup_data.py --dest E:/windMindOM-backup/test --dry-run

還原：停掉伺服器 → 把備份資料夾裡 ``data/`` 的內容放回 ``FARM_DATA_DIR``（最上層有 ``wmom_auth.db`` 時把它放回
``WMOM_AUTH_DB_URL`` 指的位置）→ 啟動。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = REPO_ROOT / "modules" / "monitoring" / "data"
ARCHIVE_DIRNAME = "live_archive"        # 同 server/live_archive.py 的 ARCHIVE_DIRNAME
CHECKPOINT_FILENAME = "live_checkpoint.pkl"  # 同 simulator/checkpoint.py 的 CHECKPOINT_FILENAME


@dataclass
class BackupReport:
    """這次備份做了什麼。

    Attributes:
        databases: 線上備份的 SQLite 檔（目的地的相對路徑）。
        copied: 複製的檔案。
        skipped: 目的地已經有、沒有再複製的歸檔日檔。
        missing: 設定指到、但找不到的檔案。
    """

    databases: List[str] = field(default_factory=list)
    copied: List[str] = field(default_factory=list)
    skipped: List[str] = field(default_factory=list)
    missing: List[str] = field(default_factory=list)


def data_dir_from_env() -> Path:
    """伺服器的資料夾（``FARM_DATA_DIR``，沒設是 ``modules/monitoring/data``）。"""
    raw = os.environ.get("FARM_DATA_DIR", "").strip()
    return Path(raw) if raw else DEFAULT_DATA_DIR


def auth_db_from_env() -> Optional[Path]:
    """帳號 DB 的檔案位置（``WMOM_AUTH_DB_URL``）；不是 SQLite 檔（例：PostgreSQL、``:memory:``）時回 None。"""
    from sqlalchemy.engine import make_url

    url = make_url(os.environ.get("WMOM_AUTH_DB_URL", "").strip() or "sqlite:///./wmom_auth.db")
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        return None
    return Path(url.database)


def _sqlite_backup(src: Path, dst: Path) -> None:
    """SQLite 線上備份：伺服器寫入中也是一致的快照（含 WAL 的內容）。"""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".partial")
    if tmp.exists():
        tmp.unlink()
    source = sqlite3.connect(f"{src.resolve().as_uri()}?mode=ro", uri=True, timeout=30.0)
    try:
        target = sqlite3.connect(str(tmp))
        try:
            source.backup(target, pages=-1)  # 一次複製完（見模組說明：分段會被持續的寫入一直打斷）
        finally:
            target.close()
    finally:
        source.close()
    os.replace(tmp, dst)


def _same_file(src: Path, dst: Path) -> bool:
    """目的地已經是同一份日檔（大小相同、時間不比來源舊；copy2 保留時間，FAT 類的磁碟時間精度 2 秒）。"""
    if not dst.exists():
        return False
    a, b = src.stat(), dst.stat()
    return a.st_size == b.st_size and b.st_mtime >= a.st_mtime - 2.0


def backup(data_dir: Path, auth_db: Optional[Path], dest: Path, dry_run: bool = False) -> BackupReport:
    """把資料夾與帳號 DB 備到 ``dest``。

    Args:
        data_dir: 伺服器的資料夾（``FARM_DATA_DIR``）。
        auth_db: 帳號 DB；None＝不備（不是 SQLite 檔）。
        dest: 目的地資料夾；底下會有 ``data/``（對應 ``data_dir``）、``manifest.json``，帳號資料庫在資料夾外面時
            還有 ``wmom_auth.db``。
        dry_run: 只列出、不寫。

    Returns:
        這次做了什麼。

    Raises:
        FileNotFoundError: 資料夾不存在。
        ValueError: 目的地在資料夾裡面。
    """
    if not data_dir.is_dir():
        raise FileNotFoundError(f"找不到伺服器的資料夾：{data_dir}（FARM_DATA_DIR）")
    if dest.resolve().is_relative_to(data_dir.resolve()):
        raise ValueError(f"備份的目的地不能在伺服器的資料夾裡：{dest}")
    report = BackupReport()
    out = dest / "data"
    # 每座風場：先複製存檔、緊接著備 DB（存檔要比 DB 舊、而且只舊一點，見模組說明）；最後才複製歸檔
    for src in sorted(data_dir.rglob("*.db")):
        rel = src.relative_to(data_dir)
        checkpoint = src.parent / CHECKPOINT_FILENAME
        if checkpoint.is_file():
            ck_rel = checkpoint.relative_to(data_dir)
            if str(Path("data") / ck_rel) not in report.copied:
                report.copied.append(str(Path("data") / ck_rel))
                if not dry_run:
                    (out / ck_rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(checkpoint, out / ck_rel)  # 伺服器先寫暫存檔再改名：複製到的一定完整
        report.databases.append(str(Path("data") / rel))
        if not dry_run:
            _sqlite_backup(src, out / rel)
    for src in sorted(data_dir.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(data_dir)
        if ARCHIVE_DIRNAME not in rel.parts:
            continue
        if src.name.endswith(".tmp"):
            continue  # 寫到一半的暫存檔
        target = out / rel
        # 日檔寫完就不再改：已經備過的跳過；索引每次都換
        if src.suffix == ".parquet" and _same_file(src, target):
            report.skipped.append(str(Path("data") / rel))
            continue
        report.copied.append(str(Path("data") / rel))
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
    if auth_db is not None and auth_db.resolve().is_relative_to(data_dir.resolve()):
        auth_db = None  # 帳號資料庫在資料夾裡（部署範本的放法）：上面已經備過了
    if auth_db is not None:
        if auth_db.exists():
            report.databases.append("wmom_auth.db")
            if not dry_run:
                _sqlite_backup(auth_db, dest / "wmom_auth.db")
        else:
            report.missing.append(str(auth_db))
    if not dry_run:
        manifest = {"created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "data_dir": str(data_dir), "auth_db": str(auth_db) if auth_db else None,
                    "databases": report.databases, "copied": report.copied, "skipped": report.skipped,
                    "missing": report.missing}
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 進入點。

    Args:
        argv: 命令列參數（測試用）；None＝``sys.argv``。

    Returns:
        exit code（0 成功、1 找不到資料夾或目的地不對）。
    """
    parser = argparse.ArgumentParser(description="備份 windMindOM 長期運轉的資料（伺服器跑著也可以）")
    parser.add_argument("--dest", required=True, type=Path, help="備份的目的地資料夾")
    parser.add_argument("--data-dir", type=Path, default=None, help="伺服器的資料夾；預設讀 FARM_DATA_DIR")
    parser.add_argument("--dry-run", action="store_true", help="只列出會備哪些檔")
    args = parser.parse_args(argv)
    data_dir = args.data_dir or data_dir_from_env()
    try:
        report = backup(data_dir, auth_db_from_env(), args.dest, dry_run=args.dry_run)
    except (FileNotFoundError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    verb = "會備份" if args.dry_run else "已備份"
    print(f"{verb} {len(report.databases)} 個資料庫、複製 {len(report.copied)} 個檔案"
          f"（已有、跳過 {len(report.skipped)} 個歸檔日檔）→ {args.dest}")
    for path in report.databases:
        print(f"  DB    {path}")
    for path in report.missing:
        print(f"  找不到 {path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(REPO_ROOT))
    from run import _load_dotenv  # 和伺服器讀同一份 .env（已經設的環境變數優先）

    _load_dotenv()
    sys.exit(main())
