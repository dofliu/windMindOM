"""實驗清單：每次計算一列，存在 ``research.db``（資料夾和風場資料同一個，``tools/backup_data.py`` 會一起備份）。

每一列都有完整的輸入（座標、曲線、風），所以別人照著重跑得到同樣的數字；參考資料之後改了也不影響舊的紀錄。
"""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Literal, Mapping, Optional, Tuple

Json = Dict[str, object]
Kind = Literal["run", "check"]
DB_NAME = "research.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,             -- run：一次實驗；check：題目卡的兩關檢查
    card TEXT NOT NULL,
    title TEXT NOT NULL,
    status TEXT NOT NULL,           -- queued / running / done / failed
    created_at TEXT NOT NULL,       -- UTC
    created_by TEXT,
    rerun_of INTEGER,
    inputs TEXT NOT NULL,
    result TEXT,
    versions TEXT,
    fingerprint TEXT,
    seconds REAL,
    error TEXT
);
CREATE INDEX IF NOT EXISTS runs_by_card ON runs (card, kind, id);
"""
_JSON_COLUMNS = ("inputs", "result", "versions")


def default_path() -> Path:
    """``<FARM_DATA_DIR>/research.db``；沒設時和風場資料同一個預設資料夾。"""
    folder = os.environ.get("FARM_DATA_DIR", "").strip()
    base = Path(folder) if folder else Path(__file__).resolve().parents[1] / "monitoring" / "data"
    return base / DB_NAME


class ResearchStore:
    """實驗清單的讀寫；每個動作自己開關連線，可以在不同執行緒用。"""

    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as conn, conn:
            conn.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def add(self, kind: Kind, card: str, title: str, inputs: Mapping[str, object], created_by: Optional[str] = None,
            rerun_of: Optional[int] = None) -> int:
        """登記一次計算（排隊中），回傳編號。"""
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with closing(self._connect()) as conn, conn:
            row = conn.execute(
                "INSERT INTO runs (kind, card, title, status, created_at, created_by, rerun_of, inputs) "
                "VALUES (?, ?, ?, 'queued', ?, ?, ?, ?)",
                (kind, card, title, now, created_by, rerun_of, json.dumps(inputs, ensure_ascii=False)))
            assert row.lastrowid is not None
            return row.lastrowid

    def start(self, run_id: int) -> bool:
        """開始算；這一筆已經不在（排隊時被刪掉）時是 False。"""
        with closing(self._connect()) as conn, conn:
            return conn.execute("UPDATE runs SET status = 'running' WHERE id = ?", (run_id,)).rowcount == 1

    def finish(self, run_id: int, result: Mapping[str, object], versions: Mapping[str, object], fingerprint: str,
               seconds: float) -> None:
        """算完了，寫下結果。"""
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "UPDATE runs SET status = 'done', result = ?, versions = ?, fingerprint = ?, seconds = ?, error = NULL "
                "WHERE id = ?", (json.dumps(result, ensure_ascii=False, allow_nan=False), json.dumps(versions),
                                 fingerprint, seconds, run_id))

    def fail(self, run_id: int, error: str) -> None:
        """沒算成，寫下原因。"""
        with closing(self._connect()) as conn, conn:
            conn.execute("UPDATE runs SET status = 'failed', error = ? WHERE id = ?", (error, run_id))

    def abandon_unfinished(self) -> int:
        """伺服器開機時：上次沒算完的不會再有人算，改成失敗。回傳幾筆。"""
        with closing(self._connect()) as conn, conn:
            return conn.execute(
                "UPDATE runs SET status = 'failed', error = '伺服器重新啟動，這一次沒有算完；按「重跑」再算一次' "
                "WHERE status IN ('queued', 'running')").rowcount

    def get(self, run_id: int) -> Optional[Json]:
        """一次計算的全部內容；沒有是 None。"""
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        return _decode(row) if row else None

    def list_runs(self, limit: int, before: Optional[int] = None) -> List[Json]:
        """實驗（不含檢查），新的在前；每筆是全部內容，要精簡由呼叫端挑。"""
        with closing(self._connect()) as conn:
            rows = conn.execute("SELECT * FROM runs WHERE kind = 'run' AND id < ? ORDER BY id DESC LIMIT ?",
                                (before if before is not None else 2 ** 62, limit)).fetchall()
        return [_decode(row) for row in rows]

    def last_check(self, card: str) -> Optional[Json]:
        """這張卡最近一次檢查。"""
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM runs WHERE kind = 'check' AND card = ? ORDER BY id DESC LIMIT 1",
                               (card,)).fetchone()
        return _decode(row) if row else None

    def delete(self, run_id: int) -> bool:
        """刪掉一次實驗（檢查不刪）；正在算的不刪。"""
        with closing(self._connect()) as conn, conn:
            return conn.execute("DELETE FROM runs WHERE id = ? AND kind = 'run' AND status != 'running'",
                                (run_id,)).rowcount == 1


def _decode(row: sqlite3.Row) -> Json:
    item: Json = dict(row)
    for key in _JSON_COLUMNS:
        item[key] = json.loads(row[key]) if row[key] else None
    return item


def largest_difference(first: object, second: object) -> Tuple[bool, float]:
    """兩份結果像不像：形狀相同嗎、數字的最大相對差。

    Returns:
        （形狀與文字都相同, 最大相對差）；形狀不同時差是無限大。
    """
    if isinstance(first, dict) and isinstance(second, dict):
        if first.keys() != second.keys():
            return False, float("inf")
        parts = [largest_difference(first[key], second[key]) for key in first]
    elif isinstance(first, list) and isinstance(second, list):
        if len(first) != len(second):
            return False, float("inf")
        parts = [largest_difference(a, b) for a, b in zip(first, second)]
    elif (isinstance(first, (int, float)) and isinstance(second, (int, float))
          and not isinstance(first, bool) and not isinstance(second, bool)):
        scale = max(abs(first), abs(second), 1.0)  # 接近 0 的數字看絕對差
        return True, abs(first - second) / scale
    else:
        return first == second, 0.0 if first == second else float("inf")
    return all(same for same, _ in parts), max((gap for _, gap in parts), default=0.0)
