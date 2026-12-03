"""WAL 檔不跟著大量刪除長大、長大了也會縮回來（WMOM-20261126-11）。

72 小時長跑：強制關閉後重啟，保留期一次刪掉一天多的熱層讀值，WAL 長到 932 MB（DB 檔 1.07 GB）之後就一直是
那個大小。兩個原因、兩個修法：

1. SQLite 不會自己把 WAL 截短 → 每條 connection 設 ``journal_size_limit``，WAL 從頭重用時截到上限以內。
2. 保留期的刪除是逐台機組各一個大交易 → 改成分批：每個交易每台機組各刪最舊的幾列、全部機組一起往前走。
   交易短（Live 的寫入不必等）、同一批頁面只寫一次、WAL 在交易之間有機會從頭重用。

這裡測：
- 每條 connection 都帶著上限；大交易之後 WAL 會縮回來（沒有上限就不會——對照組）。強制關閉留下來的 WAL 不必
  另外處理：開檔時 ``_init_db`` 那條 connection 關閉，SQLite 就把它 checkpoint 完、刪掉了。
- 分批刪除：每個交易不超過上限、各機組一起往前；刪的是同一批列（情境的、id 太大的、時間範圍外的不動）；
  同一刻有好幾列時不漏；一批出錯時 rollback、不佔著寫入鎖；刪不掉的列不會讓它停不下來；刪除中即時風場
  照樣寫得進去；整個保留期跑一遍，查得到的歷史不變。
- 刪掉一大段讀值，WAL 遠小於刪掉的量。

WAL 大小的斷言用的是 SQLite 的預設值（4 KB 的頁、滿 1000 頁自動 checkpoint）；改了這兩個設定要跟著調。
"""

from __future__ import annotations

import sqlite3
import sys
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

import pytest

from server import sqlite_utils
from server.sqlite_utils import WAL_SIZE_LIMIT_BYTES, open_sqlite
from server.storage import Storage
from simulator.engine import WindFarmSimulator
from simulator.time_utils import iso_utc

T0 = datetime(2026, 11, 1, tzinfo=timezone.utc)
STEP = timedelta(seconds=10)
MB = 1024 * 1024


@pytest.fixture(scope="module")
def sample() -> List[dict]:
    """三台機組一步的真實讀值（每列約 4 KB，和即時風場寫進去的一樣大）。"""
    return WindFarmSimulator(turbine_count=3)._run_one_step(T0, 10.0)


def _rows(sample: List[dict], steps: int, start: datetime = T0, turbines: int = 3) -> List[dict]:
    """把一步的讀值複製成 ``steps`` 步（每 10 秒一步）。"""
    rows = []
    for k in range(steps):
        stamp = iso_utc(start + k * STEP)
        for reading in sample[:turbines]:
            row = dict(reading)
            row["timestamp"] = stamp
            rows.append(row)
    return rows


def _fill(storage: Storage, sample: List[dict], steps: int, start: datetime = T0, turbines: int = 3,
          chunk: int = 300) -> int:
    """寫進 ``steps`` 步的 Live 讀值（分幾個交易寫，像即時風場那樣）；回傳 session id。"""
    live = storage.create_session(data_source="simulation", turbine_count=turbines)
    rows = _rows(sample, steps, start, turbines)
    for i in range(0, len(rows), chunk):
        storage.store_readings(rows[i:i + chunk], live)
    return live


def _wal(storage: Storage) -> int:
    return storage.wal_size_bytes()


def _count(storage: Storage, where: str = "1=1", params: Tuple = ()) -> int:
    return int(storage._get_conn().execute(f"SELECT COUNT(*) FROM turbine_data WHERE {where}", params).fetchone()[0])


# ── WAL 的大小上限 ───────────────────────────────────────────────────────────


def test_every_connection_carries_the_wal_size_limit(tmp_path) -> None:
    """上限只對設定它的那條 connection 有效：每條都要有（截短發生在把 WAL 從頭重用的那條）。"""
    assert WAL_SIZE_LIMIT_BYTES == 64 * MB
    conn = open_sqlite(tmp_path / "plain.db")
    assert conn.execute("PRAGMA journal_size_limit").fetchone()[0] == WAL_SIZE_LIMIT_BYTES
    conn.close()

    storage = Storage(db_path=str(tmp_path / "farm.db"))
    seen: List[int] = []
    worker = threading.Thread(   # 別的執行緒拿到的是另一條 connection
        target=lambda: seen.append(storage._get_conn().execute("PRAGMA journal_size_limit").fetchone()[0]))
    worker.start()
    worker.join()
    assert seen == [WAL_SIZE_LIMIT_BYTES]
    assert storage._get_conn().execute("PRAGMA journal_size_limit").fetchone()[0] == WAL_SIZE_LIMIT_BYTES


def test_the_workflow_connections_to_the_farm_database_carry_it_too(tmp_path) -> None:
    """工單、庫存、成本帳本開的是同一個風場 DB 檔、另一組 connection（SQLAlchemy）：把 WAL 從頭重用的可能是它們。"""
    from modules.workflow.repository import work_order_repository as workflow_db

    assert workflow_db.WAL_SIZE_LIMIT_BYTES == WAL_SIZE_LIMIT_BYTES, "workflow 不 import monitoring，值要一樣"
    path = tmp_path / "farm.db"
    Storage(db_path=str(path))
    engine = workflow_db._get_engine(str(path))
    try:
        with engine.connect() as conn:
            assert conn.exec_driver_sql("PRAGMA journal_size_limit").scalar() == WAL_SIZE_LIMIT_BYTES
            assert conn.exec_driver_sql("PRAGMA journal_mode").scalar() == "wal"
    finally:
        with workflow_db._ENGINE_LOCK:
            workflow_db._ENGINE_CACHE.pop(str(path.resolve()), None)
        engine.dispose()


@pytest.mark.parametrize("limit, shrinks", [(256 * 1024, True), (-1, False)])
def test_the_wal_shrinks_back_after_a_large_transaction(tmp_path, monkeypatch, sample, limit: int,
                                                        shrinks: bool) -> None:
    """一個大交易讓 WAL 長大；之後的小寫入把 WAL 從頭重用時，有上限就截短、沒有上限（-1）就停在那個大小。"""
    monkeypatch.setattr(sqlite_utils, "WAL_SIZE_LIMIT_BYTES", limit)
    storage = Storage(db_path=str(tmp_path / "farm.db"))
    live = storage.create_session(data_source="simulation", turbine_count=3)
    storage.store_readings(_rows(sample, 700), live)          # 一個交易 2100 列，約 9 MB
    grown = _wal(storage)
    assert grown > 6 * MB, "前提：這個交易夠大（超過自動 checkpoint 的 1000 頁）"

    later = T0 + 700 * STEP
    for k in range(3):                                        # 即時風場接著寫的小批次
        storage.store_readings(_rows(sample, 1, later + k * STEP), live)
    if shrinks:
        assert _wal(storage) <= limit, "WAL 從頭重用時截到上限以內"
    else:
        assert _wal(storage) >= grown, "沒有上限：SQLite 不會自己截短（原本的行為）"
    assert _count(storage) == 2100 + 9, "截短不丟資料"


def test_storage_stats_report_the_wal_size(tmp_path, sample) -> None:
    """WAL 可以和 DB 一樣大，只看 DB 檔看不出來：統計另外列它。"""
    storage = Storage(db_path=str(tmp_path / "farm.db"))
    _fill(storage, sample, 60)
    stats = storage.get_db_stats()
    assert stats["wal_size_mb"] == round(_wal(storage) / MB, 1) and stats["wal_size_mb"] > 0
    gone = Storage(db_path=str(tmp_path / "farm.db"))
    gone._db_path = str(tmp_path / "nowhere.db")
    assert gone.wal_size_bytes() == 0, "沒有 WAL 檔"


# ── 分批刪除 ─────────────────────────────────────────────────────────────────


def _watch_batches(storage: Storage) -> Callable[[], List[Dict[str, int]]]:
    """記下這條 connection 每個交易各刪了每台機組幾列。

    每個交易開始（``BEGIN``）前，從另一條 connection 數各機組還剩幾列（看得到的是已經 commit 的）；相鄰兩次
    的差就是那個交易刪的。不解析帶參數的 SQL——trace callback 給的是不是展開後的文字，各版 Python 不一樣。

    Returns:
        呼叫它結束觀察，回傳每個有刪到列的交易 ``{機組: 刪了幾列}``。
    """
    conn = storage._get_conn()
    reader = open_sqlite(storage.db_path)
    seen: List[Dict[str, int]] = []

    def count() -> None:
        seen.append({str(row[0]): int(row[1]) for row in reader.execute(
            "SELECT turbine_id, COUNT(*) FROM turbine_data GROUP BY turbine_id").fetchall()})

    def on_statement(sql: str) -> None:
        if sql.strip().upper().startswith("BEGIN"):
            count()

    conn.set_trace_callback(on_statement)

    def finish() -> List[Dict[str, int]]:
        conn.set_trace_callback(None)
        count()
        reader.close()
        batches = [{tid: before[tid] - after.get(tid, 0) for tid in before} for before, after in zip(seen, seen[1:])]
        return [batch for batch in batches if any(batch.values())]

    return finish


def test_archived_readings_are_deleted_in_short_transactions(tmp_path, monkeypatch, sample) -> None:
    """每個交易不超過上限，而且每台機組各刪一樣多——全部機組一起往前走，不是一台刪完再刪下一台。"""
    storage = Storage(db_path=str(tmp_path / "farm.db"))
    _fill(storage, sample, 400)
    monkeypatch.setattr(Storage, "LIVE_DELETE_BATCH_ROWS", 90)            # 三台：每個交易每台 30 列
    finish = _watch_batches(storage)
    upper = iso_utc(T0 + 400 * STEP)
    max_id = _count(storage)

    assert storage.delete_archived_live_readings([(iso_utc(T0), upper, max_id)]) == 1200
    batches = finish()
    each = dict.fromkeys(("WT001", "WT002", "WT003"), 30)
    assert batches == [each] * 13 + [dict.fromkeys(each, 10)], "400 列 ÷ 30＝13 個滿的交易＋最後 10 列"
    assert _count(storage) == 0 and not storage._get_conn().in_transaction


def test_batches_follow_time_so_each_page_is_rewritten_once(tmp_path, monkeypatch, sample) -> None:
    """一個交易刪的是各機組**同一段時間**的列（它們交錯排在同一批頁面上）：第一個交易之後，最舊的那段全沒了。"""
    storage = Storage(db_path=str(tmp_path / "farm.db"))
    _fill(storage, sample, 100)
    monkeypatch.setattr(Storage, "LIVE_DELETE_BATCH_ROWS", 60)            # 每個交易每台 20 列
    left: List[Tuple[int, Optional[str]]] = []
    conn = storage._get_conn()
    reader = open_sqlite(storage.db_path)                                 # 另一條 connection：看得到已 commit 的

    def on_statement(sql: str) -> None:
        if sql.strip().upper().startswith("BEGIN") and len(left) < 3:
            row = reader.execute("SELECT COUNT(*), MIN(timestamp) FROM turbine_data").fetchone()
            left.append((int(row[0]), row[1]))

    conn.set_trace_callback(on_statement)
    storage.delete_live_readings_before(iso_utc(T0 + 100 * STEP))
    conn.set_trace_callback(None)
    reader.close()
    # 每個交易開始前看到的：300 列 → 240 列（三台各少最舊的 20 步）→ 180 列
    assert left == [(300, iso_utc(T0)), (240, iso_utc(T0 + 20 * STEP)), (180, iso_utc(T0 + 40 * STEP))]


def test_batched_delete_removes_exactly_the_same_rows(tmp_path, monkeypatch, sample) -> None:
    """分批不改變刪哪些列：情境的、id 比日檔最大 id 大的（後來才寫進來）、時間範圍外的都留著。"""
    storage = Storage(db_path=str(tmp_path / "farm.db"))
    live = _fill(storage, sample, 50)                                     # id 1–150：T0 起 50 步
    scenario = storage.create_session(data_source="simulation", turbine_count=3, config={"kind": "scenario"})
    storage.store_readings(_rows(sample, 50), scenario)                   # 同一段時間、同樣的機組：情境的讀值
    archived_through = _count(storage, "session_id = ?", (live,))         # 日檔收到 id 150 為止
    storage.store_readings(_rows(sample, 5, T0 + 10 * STEP), live)        # 後來才補寫進這一段的 15 列
    storage.store_readings(_rows(sample, 10, T0 + 50 * STEP), live)       # 範圍之後的 30 列
    monkeypatch.setattr(Storage, "LIVE_DELETE_BATCH_ROWS", 7)             # 每台一次 2 列：很多批

    lower, upper = iso_utc(T0 + 5 * STEP), iso_utc(T0 + 50 * STEP)
    assert storage.delete_archived_live_readings([(lower, upper, archived_through)]) == 45 * 3
    assert _count(storage, "session_id = ?", (scenario,)) == 150, "情境的讀值不動"
    assert _count(storage, "session_id = ? AND timestamp < ?", (live, lower)) == 15, "範圍之前的不動"
    assert _count(storage, "session_id = ? AND timestamp >= ?", (live, upper)) == 30, "範圍之後的不動"
    late = _count(storage, "session_id = ? AND timestamp >= ? AND timestamp < ?", (live, lower, upper))
    assert late == 15, "還沒進日檔的列（id 比日檔的最大 id 大）留著"
    assert storage.delete_archived_live_readings([(lower, upper, archived_through)]) == 0, "再跑一次沒有東西可刪"

    # 超過總保留期的：不管有沒有歸檔都刪，情境的仍然不動
    assert storage.delete_live_readings_before(upper) == 15 + 15
    assert _count(storage, "session_id = ?", (live,)) == 30 and _count(storage, "session_id = ?", (scenario,)) == 150
    assert storage.delete_archived_live_readings([]) == 0


def test_rows_sharing_a_timestamp_are_not_skipped_at_a_batch_boundary(tmp_path, monkeypatch, sample) -> None:
    """同一台機組同一刻有好幾列（重跑段、手動補寫）而且剛好跨過一批的邊界：下一批從那一刻接著找，不漏。"""
    storage = Storage(db_path=str(tmp_path / "farm.db"))
    live = storage.create_session(data_source="simulation", turbine_count=1)
    stamps = [T0, T0, T0, T0 + STEP, T0 + STEP, T0 + STEP, T0 + STEP, T0 + 2 * STEP]
    for stamp in stamps:
        storage.store_readings(_rows(sample, 1, stamp, turbines=1), live)
    monkeypatch.setattr(Storage, "LIVE_DELETE_BATCH_ROWS", 2)             # 一台：一次 2 列，邊界落在同一刻中間
    assert storage.delete_live_readings_before(iso_utc(T0 + 2 * STEP)) == 7
    assert [row[0] for row in storage._get_conn().execute("SELECT timestamp FROM turbine_data")] == [
        iso_utc(T0 + 2 * STEP)]


def test_a_farm_with_more_turbines_than_the_batch_still_makes_progress(tmp_path, monkeypatch, sample) -> None:
    """機組比一批的列數還多：每台至少刪一列，不會卡住。"""
    storage = Storage(db_path=str(tmp_path / "farm.db"))
    _fill(storage, sample, 6)
    monkeypatch.setattr(Storage, "LIVE_DELETE_BATCH_ROWS", 1)
    assert storage.delete_live_readings_before(iso_utc(T0 + 4 * STEP)) == 12
    assert _count(storage) == 6
    empty = Storage(db_path=str(tmp_path / "empty.db"))
    assert empty.delete_live_readings_before(iso_utc(T0)) == 0, "沒有讀值的 DB"


def test_a_failed_batch_is_rolled_back_and_frees_the_write_lock(tmp_path, monkeypatch, sample) -> None:
    """刪到一半出錯：那一批 rollback（已經 commit 的批次不受影響），而且不留著開到一半的交易佔住寫入鎖。"""
    storage = Storage(db_path=str(tmp_path / "farm.db"))
    live = _fill(storage, sample, 30)
    conn = storage._get_conn()
    # 第 16 步（id 46–48）的列刪不掉：前面 15 步分三批刪完，第四批出錯
    conn.execute("CREATE TRIGGER stuck BEFORE DELETE ON turbine_data WHEN old.id = 47 "
                 "BEGIN SELECT RAISE(ABORT, 'disk I/O error (test)'); END")
    conn.commit()
    monkeypatch.setattr(Storage, "LIVE_DELETE_BATCH_ROWS", 15)            # 每個交易每台 5 列
    with pytest.raises(sqlite3.DatabaseError, match="disk I/O error"):
        storage.delete_live_readings_before(iso_utc(T0 + 30 * STEP))
    assert not conn.in_transaction
    assert _count(storage) == 90 - 45, "前三批（15 步）已經刪掉；出錯的那一批整批沒刪"
    assert _count(storage, "timestamp < ?", (iso_utc(T0 + 15 * STEP),)) == 0

    # 別的 connection 馬上寫得進去（沒有被擋到 busy_timeout）
    errors: List[BaseException] = []

    def write() -> None:
        try:
            other = sqlite3.connect(storage.db_path, timeout=0.2)
            other.execute("PRAGMA busy_timeout=200")
            other.execute("UPDATE sessions SET turbine_count = 3 WHERE id = ?", (live,))
            other.commit()
            other.close()
        except BaseException as exc:  # noqa: BLE001  測試：把別的執行緒的錯帶回來
            errors.append(exc)

    worker = threading.Thread(target=write)
    worker.start()
    worker.join()
    assert errors == []


def test_rows_that_cannot_be_deleted_do_not_stall_the_loop(tmp_path, monkeypatch, sample) -> None:
    """找得到卻刪不掉的列（這裡用 trigger 擋；實際上可能是別人先刪了）：回報真的刪掉的列數，而且會結束。"""
    storage = Storage(db_path=str(tmp_path / "farm.db"))
    _fill(storage, sample, 20)
    conn = storage._get_conn()
    conn.execute("CREATE TRIGGER keep BEFORE DELETE ON turbine_data WHEN old.turbine_id = 'WT002' "
                 "BEGIN SELECT RAISE(IGNORE); END")
    conn.commit()
    monkeypatch.setattr(Storage, "LIVE_DELETE_BATCH_ROWS", 9)             # 每台一次 3 列：WT002 每一批都是滿的
    assert storage.delete_live_readings_before(iso_utc(T0 + 20 * STEP)) == 40
    assert _count(storage, "turbine_id = 'WT002'") == 20 and _count(storage) == 20


def test_archived_days_with_nothing_left_cost_no_write_transaction(tmp_path, monkeypatch, sample) -> None:
    """半年的日檔、SQLite 裡只剩最後一天有列：前面每一段只是查一下索引，不開寫入的交易。"""
    storage = Storage(db_path=str(tmp_path / "farm.db"))
    last = T0 + timedelta(days=182)
    _fill(storage, sample, 12, start=last)
    ranges = [(iso_utc(T0 + timedelta(days=d)), iso_utc(T0 + timedelta(days=d + 1)), 10_000) for d in range(183)]
    monkeypatch.setattr(Storage, "LIVE_DELETE_BATCH_ROWS", 30)
    finish = _watch_batches(storage)
    assert storage.delete_archived_live_readings(ranges) == 36
    assert [sum(batch.values()) for batch in finish()] == [30, 6]
    assert _count(storage) == 0


def test_a_database_with_naive_timestamps_is_trimmed_the_same_way(tmp_path, monkeypatch) -> None:
    """還沒轉成 UTC 的舊 DB（維護工具用 ``migrate_timestamps=False`` 開）：照字串比，和原本一樣。"""
    from simulator.time_utils import utc_now

    storage = Storage(db_path=str(tmp_path / "legacy.db"), migrate_timestamps=False)
    conn = storage._get_conn()
    recent = (utc_now() - timedelta(hours=2)).replace(tzinfo=None)
    rows = [(f"2020-03-0{1 + k % 5}T08:00:{k:02d}", "WT001" if k % 2 else "WT002") for k in range(40)]
    rows += [((recent + timedelta(seconds=k)).isoformat(), "WT001") for k in range(6)]
    conn.executemany("INSERT INTO turbine_data (timestamp, turbine_id) VALUES (?, ?)", rows)
    conn.commit()
    monkeypatch.setattr(Storage, "LIVE_DELETE_BATCH_ROWS", 8)
    assert storage.run_cleanup(raw_retention_days=3)["deleted_raw"] == 40
    assert _count(storage) == 6


def test_live_writes_go_through_while_a_long_stretch_is_deleted(tmp_path, monkeypatch, sample) -> None:
    """刪除進行中，即時風場照樣寫得進去；它補寫進那一段的列（id 比日檔的最大 id 大）不會被一起刪掉。"""
    storage = Storage(db_path=str(tmp_path / "farm.db"))
    live = _fill(storage, sample, 600)                                    # 1800 列
    max_id = _count(storage)
    monkeypatch.setattr(Storage, "LIVE_DELETE_BATCH_ROWS", 60)            # 30 個交易
    started, stop = threading.Event(), threading.Event()
    written: List[int] = []
    errors: List[BaseException] = []

    def keep_writing() -> None:
        try:
            k = 0
            while not stop.is_set() and k < 400:
                inside = T0 + (k % 600) * STEP                            # 落在要刪的那一段裡
                storage.store_readings(_rows(sample, 1, inside) + _rows(sample, 1, T0 + (600 + k) * STEP), live)
                written.append(6)
                started.set()
                k += 1
        except BaseException as exc:  # noqa: BLE001  測試：把別的執行緒的錯帶回來
            errors.append(exc)
            started.set()

    writer = threading.Thread(target=keep_writing)
    writer.start()
    assert started.wait(10)
    deleted = storage.delete_archived_live_readings([(iso_utc(T0), iso_utc(T0 + 600 * STEP), max_id)])
    stop.set()
    writer.join(30)
    assert errors == [] and not writer.is_alive()
    assert deleted == 1800, "日檔裡的那 1800 列全刪了"
    assert _count(storage) == sum(written), "這段時間寫進來的一列都沒少"
    assert _count(storage, "id <= ?", (max_id,)) == 0


def test_retention_end_to_end_with_small_batches(tmp_path, monkeypatch) -> None:
    """整個保留期（歸檔 → 記界線 → 分批刪）：查得到的歷史不變，SQLite 只留界線之後的。"""
    from server.data_broker import DataBroker
    from server.farm_registry import FarmRegistry
    from server.live_history import LiveHistory

    storage = Storage(db_path=str(tmp_path / "wind_farm.db"))
    live = storage.create_session(data_source="simulation", turbine_count=2)
    sim = WindFarmSimulator(turbine_count=2)
    start, step = datetime(2026, 1, 1, 23, 30, tzinfo=timezone.utc), timedelta(minutes=10)
    for i in range(3 + 144 + 4):                                          # 1/1 尾、1/2 整天、1/3 頭
        storage.store_readings(sim._run_one_step(start + i * step, 600.0), live)
    broker = DataBroker(farm_registry=FarmRegistry(data_dir=tmp_path / "registry"))
    broker.storage = storage
    broker.raw_hot_days, broker.archive_days = 1, 183

    def history() -> List[Tuple[int, str]]:
        reader = LiveHistory(storage, broker.live_archive)
        return [(int(r.id), r.timestamp) for r in reader.readings("WT001", (), limit=5000)]

    before = history()
    assert len(before) == 151
    monkeypatch.setattr(Storage, "LIVE_DELETE_BATCH_ROWS", 4)             # 每個交易每台 2 列
    finish = _watch_batches(storage)
    result = broker.run_retention()
    batches = finish()
    boundary = iso_utc(datetime(2026, 1, 2, 0, 30, tzinfo=timezone.utc))
    assert result["raw_delete_before"] == boundary and "error" not in result
    assert result["cleanup"]["deleted_raw"] == 12 and [sum(b.values()) for b in batches] == [4, 2, 4, 2]
    assert _count(storage, "timestamp < ?", (boundary,)) == 0 and _count(storage) == 302 - 12
    assert history() == before, "刪掉的那一段改從日檔拿，內容不變"
    assert broker.run_retention()["cleanup"]["deleted_raw"] == 0


def test_cleanup_without_the_archive_deletes_raw_readings_in_batches(tmp_path, monkeypatch, sample) -> None:
    """不分層時（``archive_days`` ≤ 0）``run_cleanup`` 刪超過保留天數的讀值：一樣分批、情境的不動。"""
    from simulator.time_utils import utc_now

    storage = Storage(db_path=str(tmp_path / "farm.db"))
    old = utc_now() - timedelta(days=10)
    live = _fill(storage, sample, 40, start=old)
    scenario = storage.create_session(data_source="simulation", turbine_count=3, config={"kind": "scenario"})
    storage.store_readings(_rows(sample, 5, old), scenario)
    storage.store_readings(_rows(sample, 4, utc_now() - timedelta(hours=1)), live)
    monkeypatch.setattr(Storage, "LIVE_DELETE_BATCH_ROWS", 30)
    finish = _watch_batches(storage)
    result = storage.run_cleanup(raw_retention_days=3)
    assert result["deleted_raw"] == 120
    assert [sum(batch.values()) for batch in finish()] == [30, 30, 30, 30]
    assert _count(storage, "session_id = ?", (live,)) == 12 and _count(storage, "session_id = ?", (scenario,)) == 15
    assert storage.run_cleanup(raw_retention_days=3, raw_tiered=True)["deleted_raw"] == 0, "分層時這裡不動 raw"


def test_trimming_a_long_stretch_keeps_the_wal_far_below_what_was_deleted(tmp_path, sample) -> None:
    """刪掉約 60 MB 的讀值（預設的批次大小）：WAL 只有一兩批的大小——一個大交易的話 WAL 會和刪掉的量一樣大。

    一批 2000 列約 8 MB；WAL 在交易之間從頭重用，所以它的大小跟著一批走、不跟著刪掉的總量走
    （各版 SQLite 從頭重用的時機差一點：3.53 量到 5.7 MB，CI 的版本 8.5 MB）。
    """
    storage = Storage(db_path=str(tmp_path / "farm.db"))
    _fill(storage, sample, 5000)                                          # 15000 列
    conn = storage._get_conn()
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    size_before = Path(storage.db_path).stat().st_size
    assert size_before > 50 * MB and _wal(storage) == 0

    assert storage.delete_live_readings_before(iso_utc(T0 + 5000 * STEP)) == 15000
    assert _wal(storage) < size_before / 3, f"WAL {_wal(storage) / MB:.1f} MB，DB {size_before / MB:.1f} MB"
    assert _count(storage) == 0
