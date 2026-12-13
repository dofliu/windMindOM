"""1 分鐘 / 10 分鐘彙整表（WMOM-20261126-08）與讀它的風場趨勢（WMOM-20261203-01）。

舊版依實際時間彙整、增量條件是「時間大於已彙整的最大時間」：時段沒收齊就先寫、之後又寫一次（72 小時長跑
裡 10 分鐘表每個時段都不只一列），模擬時鐘跑在實際時間前面時兩張表就不再更新；情境的讀值也混進來。
風場總覽的長時間趨勢直接掃原始讀值、把時段裡每一筆的功率相加，全場功率被放大成幾十倍。

1. 只彙整已收齊的時段，依資料時鐘（不看實際時間）；一台機組一個時段一列，重算是覆寫
2. 上次彙整時還沒寫完的讀值，下次補進去；之後才出現的機組照樣彙整
3. 只彙整即時風場：情境 session 的讀值不進來
4. 10 分鐘列由 1 分鐘列算（依樣本數加權）
5. 舊版的彙整表（沒有唯一索引）開檔時整張重建
6. 1 分鐘彙整的保留期看資料時鐘
7. 全場趨勢：各機組的平均功率相加；視窗依風場時鐘；6h / 12h / 1d / 7d 的時段
"""

from __future__ import annotations

import asyncio
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

import pytest

from server.routers import turbines as turbines_ep
from server.storage import Storage
from simulator.time_utils import iso_utc, utc_now

UTC = timezone.utc
# 風場時鐘在過去（歷史回填中），而且不是整點：離實際時間一年多
T0 = datetime(2025, 6, 1, 3, 0, 0, tzinfo=UTC)


def _reading(turbine_id: str, moment: datetime, power_mw: float = 1.5, wind: float = 9.0) -> dict:
    return {"turbine_id": turbine_id, "timestamp": iso_utc(moment), "total_power": power_mw * 1_000_000.0,
            "wind_speed": wind, "scada": {"WTUR_TurSt": 6}}


@pytest.fixture
def storage(tmp_path: Path) -> Storage:
    return Storage(db_path=str(tmp_path / "farm.db"))


def _fill(storage: Storage, start: datetime, seconds: int, turbines: List[str], session_id: Optional[int] = None,
          power_mw: float = 1.5, step: int = 10) -> None:
    """每 ``step`` 秒一批讀值，從 ``start`` 起共 ``seconds`` 秒（不含終點）。"""
    for offset in range(0, seconds, step):
        moment = start + timedelta(seconds=offset)
        storage.store_readings([_reading(tid, moment, power_mw) for tid in turbines], session_id)


def _rows(storage: Storage, table: str, turbine_id: str = "WT001") -> List[tuple]:
    return [tuple(row) for row in storage._get_conn().execute(
        f"SELECT timestamp, sample_count, power_output_avg FROM {table} WHERE turbine_id = ? ORDER BY timestamp",
        (turbine_id,)).fetchall()]


# ── 1. 已收齊的時段、資料時鐘、一個時段一列 ──────────────────────────────────


def test_only_complete_buckets_are_aggregated_and_reruns_do_not_duplicate(storage: Storage) -> None:
    live = storage.create_session(data_source="simulation", turbine_count=2)
    _fill(storage, T0, 150, ["WT001", "WT002"], live)          # 03:00:00 – 03:02:20
    assert storage.live_data_clock() == T0 + timedelta(seconds=140)

    # 資料時鐘在 03:02:20：第三分鐘還沒收齊，只彙整前兩分鐘
    assert storage.run_downsampling() == {"rows_1m": 4, "rows_10m": 0}
    assert _rows(storage, "turbine_data_1m") == [
        (iso_utc(T0), 6, 1.5), (iso_utc(T0 + timedelta(minutes=1)), 6, 1.5)]
    assert _rows(storage, "turbine_data_10m") == []

    # 再跑幾次：同一個時段是覆寫，不會多出列
    for _ in range(3):
        storage.run_downsampling()
    assert len(_rows(storage, "turbine_data_1m")) == 2

    # 讀值繼續進來：第三分鐘收齊了才出現；時間戳是時段的起點
    _fill(storage, T0 + timedelta(seconds=150), 60, ["WT001", "WT002"], live)
    storage.run_downsampling()
    assert [row[:2] for row in _rows(storage, "turbine_data_1m")] == [
        (iso_utc(T0 + timedelta(minutes=m)), 6) for m in range(3)]
    conn = storage._get_conn()
    for table in ("turbine_data_1m", "turbine_data_10m"):
        total, distinct = conn.execute(
            f"SELECT COUNT(*), COUNT(DISTINCT turbine_id || '|' || timestamp) FROM {table}").fetchone()
        assert total == distinct, f"{table}：一台機組一個時段只能有一列"


def test_the_data_clock_decides_not_the_wall_clock(storage: Storage) -> None:
    """資料在一年多前（歷史回填）或在未來（時間倍率跑在前面）都照資料自己的時間彙整。"""
    live = storage.create_session(data_source="simulation", turbine_count=1)
    _fill(storage, T0, 300, ["WT001"], live)
    storage.run_downsampling()
    assert len(_rows(storage, "turbine_data_1m")) == 4, "舊版以實際時間為準時這裡也有，但下面那段不會有"

    future = (utc_now() + timedelta(days=3)).replace(second=0, microsecond=0)
    _fill(storage, future, 300, ["WT001"], live)
    storage.run_downsampling()
    stamps = [row[0] for row in _rows(storage, "turbine_data_1m")]
    assert stamps[-1] == iso_utc(future + timedelta(minutes=3)) and len(stamps) == 4 + 1 + 4
    # 呼叫端給了資料時鐘（即時模擬的模擬時鐘）時以它為準：它之後的時段先不彙整
    other = Storage(db_path=str(Path(storage._db_path).with_name("other.db")))
    sid = other.create_session(data_source="simulation", turbine_count=1)
    _fill(other, T0, 600, ["WT001"], sid)
    other.run_downsampling(clock=T0 + timedelta(seconds=185))
    assert [row[0] for row in _rows(other, "turbine_data_1m")] == [iso_utc(T0), iso_utc(T0 + timedelta(minutes=1))]
    assert Storage(db_path=str(Path(storage._db_path).with_name("empty.db"))).run_downsampling() == {
        "rows_1m": 0, "rows_10m": 0}, "沒有讀值：沒有資料時鐘，什麼都不做"


# ── 2. 晚到的讀值、之後才出現的機組 ──────────────────────────────────────────


def test_rows_written_after_the_last_run_are_picked_up(storage: Storage) -> None:
    live = storage.create_session(data_source="simulation", turbine_count=2)
    _fill(storage, T0, 120, ["WT001"], live)
    # 第二分鐘只寫了 3 筆時就被彙整（呼叫端給的時鐘比已寫入的讀值超前）
    conn = storage._get_conn()
    conn.execute("DELETE FROM turbine_data WHERE timestamp >= ? AND timestamp < ?",
                 (iso_utc(T0 + timedelta(seconds=90)), iso_utc(T0 + timedelta(seconds=120))))
    conn.commit()
    storage.run_downsampling(clock=T0 + timedelta(seconds=131))
    assert [row[1] for row in _rows(storage, "turbine_data_1m")] == [6, 3]

    # 那三筆後來寫進去了，另一台機組也開始有讀值：下一次從最後彙整的那個時段重算
    _fill(storage, T0 + timedelta(seconds=90), 30, ["WT001"], live)
    _fill(storage, T0 + timedelta(seconds=120), 130, ["WT002"], live)
    storage.run_downsampling()
    assert [row[1] for row in _rows(storage, "turbine_data_1m")] == [6, 6]
    # WT002 寫到 03:04:00：03:03 那一分鐘要等資料時鐘過了 03:04:10 才算收齊
    assert [row[:2] for row in _rows(storage, "turbine_data_1m", "WT002")] == [(iso_utc(T0 + timedelta(minutes=2)), 6)]


def test_a_clock_that_goes_back_and_a_turbine_that_stops_writing(storage: Storage) -> None:
    live = storage.create_session(data_source="simulation", turbine_count=2)
    _fill(storage, T0, 120, ["WT001", "WT002"], live)                              # 兩台都寫到 03:01:50
    _fill(storage, T0 + timedelta(seconds=120), 480, ["WT001"], live, power_mw=1.0)   # 之後只剩 WT001，到 03:09:50
    storage.run_downsampling(clock=T0 + timedelta(minutes=10, seconds=15))
    before = {table: storage._get_conn().execute(f"SELECT * FROM {table} ORDER BY id").fetchall()
              for table in ("turbine_data_1m", "turbine_data_10m")}
    assert len(_rows(storage, "turbine_data_1m")) == 10 and len(_rows(storage, "turbine_data_1m", "WT002")) == 2
    assert [row[1] for row in _rows(storage, "turbine_data_10m", "WT002")] == [12], "停掉的那台只有它寫過的那兩分鐘"

    # 資料時鐘往回（資料清掉重來、呼叫端給了舊的時鐘）：已經彙整的列內容不變，也不出錯。
    # 停掉的那台每次會重算它最後一個時段（結果一樣）
    assert storage.run_downsampling(clock=T0 + timedelta(minutes=3)) == {"rows_1m": 1, "rows_10m": 0}
    assert storage.run_downsampling(clock=T0 - timedelta(days=1)) == {"rows_1m": 0, "rows_10m": 0}
    for table, rows in before.items():
        assert storage._get_conn().execute(f"SELECT * FROM {table} ORDER BY id").fetchall() == rows

    # 趨勢：WT002 停掉之後的時段只有一台機組的功率
    trend = storage.aggregate_trend(T0, T0 + timedelta(minutes=10), 60)
    assert [(p["total_power_mw"], p["turbines"]) for p in trend] == [(3.0, 2)] * 2 + [(1.0, 1)] * 8


# ── 3. 只彙整即時風場 ────────────────────────────────────────────────────────


def test_scenario_readings_stay_out_of_the_aggregates(storage: Storage) -> None:
    live = storage.create_session(data_source="simulation", turbine_count=1)
    scenario = storage.create_session(data_source="SIMULATION", turbine_count=1,
                                      config={"kind": storage.SCENARIO_KIND, "name": "題目"})
    _fill(storage, T0, 300, ["WT001"], live, power_mw=1.0)
    # 情境的時間和即時風場重疊、功率不同，還多一台即時風場沒有的機組；而且比 Live 晚寫入
    _fill(storage, T0, 3600, ["WT001", "WT009"], scenario, power_mw=2.0)
    storage.run_downsampling()
    rows = _rows(storage, "turbine_data_1m")
    assert [row[1:] for row in rows] == [(6, 1.0)] * 4, "只有 Live 的 4 個收齊的分鐘，功率是 Live 的"
    assert _rows(storage, "turbine_data_1m", "WT009") == []
    assert storage._get_conn().execute(
        "SELECT COUNT(*) FROM turbine_data_1m WHERE session_id IS NOT NULL").fetchone()[0] == 0


def test_a_scenario_dated_before_the_live_data_does_not_move_the_start(tmp_path: Path) -> None:
    """彙整表是空的時從這台機組最早的 **Live** 讀值開始：更早的情境讀值不算。沒有 kind 的舊 session 是 Live。"""
    storage = Storage(db_path=str(tmp_path / "s.db"))
    scenario = storage.create_session(data_source="SIMULATION", turbine_count=1,
                                      config={"kind": storage.SCENARIO_KIND, "name": "題目"})
    _fill(storage, T0 - timedelta(days=200), 600, ["WT001"], scenario, power_mw=2.0)
    plain = storage.create_session(data_source="simulation", turbine_count=1)            # config 沒有 kind
    _fill(storage, T0, 140, ["WT001"], plain, power_mw=1.0)                              # 寫到 03:02:10
    storage.store_readings([_reading("WT001", T0 + timedelta(seconds=65), 1.0)])         # session_id 是 NULL：也是 Live
    storage.run_downsampling()
    assert _rows(storage, "turbine_data_1m") == [(iso_utc(T0), 6, 1.0), (iso_utc(T0 + timedelta(minutes=1)), 7, 1.0)]


# ── 4. 10 分鐘列 ─────────────────────────────────────────────────────────────


def test_ten_minute_rows_are_weighted_by_samples(storage: Storage) -> None:
    live = storage.create_session(data_source="simulation", turbine_count=1)
    start = T0 + timedelta(minutes=10)                          # 03:10 起
    _fill(storage, start, 120, ["WT001"], live, power_mw=2.0)   # 兩分鐘 2.0 MW，每 10 秒一筆（12 筆）
    _fill(storage, start + timedelta(minutes=2), 480, ["WT001"], live, power_mw=0.5, step=60)   # 八分鐘 0.5 MW，每分鐘一筆
    _fill(storage, start + timedelta(minutes=10), 300, ["WT001"], live, power_mw=1.0)           # 03:20 起：還沒滿十分鐘
    storage.run_downsampling()
    assert _rows(storage, "turbine_data_10m") == [
        (iso_utc(start), 20, pytest.approx((12 * 2.0 + 8 * 0.5) / 20))], "依樣本數加權，不是十個分鐘平均的平均"
    row = storage._get_conn().execute(
        "SELECT power_output_max, power_output_min, wind_speed_avg, wind_speed_max FROM turbine_data_10m").fetchone()
    assert tuple(row) == (2.0, 0.5, 9.0, 9.0)
    # 03:20 那個十分鐘收齊之後才有第二列；再跑不重複
    _fill(storage, start + timedelta(minutes=15), 320, ["WT001"], live, power_mw=1.0)
    storage.run_downsampling()
    storage.run_downsampling()
    assert [row[:2] for row in _rows(storage, "turbine_data_10m")] == [
        (iso_utc(start), 20), (iso_utc(start + timedelta(minutes=10)), 60)]


# ── 5. 舊版的彙整表 ──────────────────────────────────────────────────────────


def test_legacy_aggregate_tables_are_rebuilt_on_open(tmp_path: Path) -> None:
    """舊版沒有 (機組, 時段) 的唯一索引、同一個時段好幾列：開檔時整張丟掉，由還在的讀值重新彙整。"""
    db = str(tmp_path / "old.db")
    storage = Storage(db_path=db)
    live = storage.create_session(data_source="simulation", turbine_count=1)
    _fill(storage, T0, 200, ["WT001"], live)
    conn = sqlite3.connect(db)
    for table, prefix in (("turbine_data_1m", "1m"), ("turbine_data_10m", "10m")):
        conn.execute(f"DROP INDEX idx_{prefix}_bucket")
        conn.execute(f"DROP INDEX idx_{prefix}_time")
        conn.execute(f"CREATE INDEX idx_{prefix}_turbine_time ON {table} (turbine_id, timestamp)")
        for samples in (5, 1):                                  # 舊版的樣子：同一個時段先 5 筆、後 1 筆
            conn.execute(f"INSERT INTO {table} (timestamp, turbine_id, sample_count) VALUES (?, 'WT001', ?)",
                         (iso_utc(T0), samples))
    conn.commit()
    conn.close()

    reopened = Storage(db_path=db)
    assert _rows(reopened, "turbine_data_1m") == [] and _rows(reopened, "turbine_data_10m") == []
    reopened.run_downsampling()
    assert [row[:2] for row in _rows(reopened, "turbine_data_1m")] == [
        (iso_utc(T0 + timedelta(minutes=m)), 6) for m in range(3)]
    indexes = {row[1] for row in reopened._get_conn().execute("PRAGMA index_list(turbine_data_1m)").fetchall()}
    assert {"idx_1m_bucket", "idx_1m_time"} <= indexes and "idx_1m_turbine_time" not in indexes

    # 新版的表再開一次不會被清掉
    again = Storage(db_path=db)
    assert len(_rows(again, "turbine_data_1m")) == 3
    with pytest.raises(sqlite3.IntegrityError):
        again._get_conn().execute("INSERT INTO turbine_data_1m (timestamp, turbine_id) VALUES (?, 'WT001')",
                                  (iso_utc(T0),))


def test_a_naive_timestamp_database_with_legacy_aggregates_opens_cleanly(tmp_path: Path) -> None:
    """更舊的 DB：時間戳還是 naive 的本地時間（``user_version`` 0），彙整表也是舊版。開檔先重建彙整表、
    再轉時間戳；轉好的讀值照常彙整。"""
    db = str(tmp_path / "ancient.db")
    Storage(db_path=db)
    conn = sqlite3.connect(db)
    for table, prefix in (("turbine_data_1m", "1m"), ("turbine_data_10m", "10m")):
        conn.execute(f"DROP INDEX idx_{prefix}_bucket")
        conn.execute(f"INSERT INTO {table} (timestamp, turbine_id, sample_count) VALUES ('2025-06-01T11:00:00', 'WT001', 5)")
        conn.execute(f"INSERT INTO {table} (timestamp, turbine_id, sample_count) VALUES ('2025-06-01T11:00:00', 'WT001', 1)")
    for second in range(0, 140, 10):                                                # 寫到 11:02:10
        conn.execute("INSERT INTO turbine_data (timestamp, turbine_id, power_output) VALUES (?, 'WT001', 1.5)",
                     (f"2025-06-01T11:{second // 60:02d}:{second % 60:02d}",))
    conn.execute("PRAGMA user_version = 0")
    conn.commit()
    conn.close()

    storage = Storage(db_path=db)
    assert _rows(storage, "turbine_data_1m") == [] and _rows(storage, "turbine_data_10m") == []
    stamps = [row[0] for row in storage._get_conn().execute(
        "SELECT timestamp FROM turbine_data ORDER BY timestamp").fetchall()]
    assert all(stamp.endswith("+00:00") for stamp in stamps), "naive 的時間戳轉成 UTC 了"
    storage.run_downsampling()
    rows = _rows(storage, "turbine_data_1m")
    assert [row[1:] for row in rows] == [(6, 1.5), (6, 1.5)] and rows[0][0] == stamps[0]


# ── 6. 保留期 ────────────────────────────────────────────────────────────────


def test_one_minute_retention_follows_the_data_clock(storage: Storage) -> None:
    live = storage.create_session(data_source="simulation", turbine_count=1)
    _fill(storage, T0, 200, ["WT001"], live)                    # 一年多前（回填出來的歷史）
    storage.run_downsampling()
    assert len(_rows(storage, "turbine_data_1m")) == 3
    # 資料時鐘就在這批資料旁邊：這些列才剛彙整出來，不能因為「離實際的今天超過 90 天」被刪掉
    result = storage.run_cleanup(raw_tiered=True, aggregate_clock=T0 + timedelta(hours=1))
    assert result["deleted_1m"] == 0 and len(_rows(storage, "turbine_data_1m")) == 3
    # 資料時鐘往前 91 天之後才過期
    result = storage.run_cleanup(raw_tiered=True, aggregate_clock=T0 + timedelta(days=91))
    assert result["deleted_1m"] == 3 and _rows(storage, "turbine_data_1m") == []


# ── 7. 全場趨勢 ──────────────────────────────────────────────────────────────


def test_trend_sums_the_turbines_average_power(storage: Storage) -> None:
    live = storage.create_session(data_source="simulation", turbine_count=3)
    start = T0 + timedelta(hours=1)                             # 04:00 起一小時
    for offset in range(0, 3600, 10):
        moment = start + timedelta(seconds=offset)
        storage.store_readings([_reading("WT001", moment, 1.5, 8.0), _reading("WT002", moment, 0.5, 10.0)], live)
        if offset >= 1800:                                      # 第三台後半小時才有資料
            storage.store_readings([_reading("WT003", moment, 2.0, 12.0)], live)
    storage.run_downsampling(clock=start + timedelta(hours=1, seconds=30))

    hourly = storage.aggregate_trend(start, start + timedelta(hours=1), 3600)
    assert hourly == [{"timestamp": iso_utc(start), "total_power_mw": pytest.approx(4.0),
                       "avg_wind_speed": pytest.approx((8.0 * 360 + 10.0 * 360 + 12.0 * 180) / 900), "turbines": 3}]
    ten = storage.aggregate_trend(start, start + timedelta(hours=1), 600)
    assert [(p["total_power_mw"], p["turbines"]) for p in ten] == [(2.0, 2)] * 3 + [(4.0, 3)] * 3
    five = storage.aggregate_trend(start, start + timedelta(minutes=10), 300)      # 不是 10 分鐘的整數倍：讀 1 分鐘表
    assert [(p["timestamp"], p["total_power_mw"]) for p in five] == [
        (iso_utc(start), 2.0), (iso_utc(start + timedelta(minutes=5)), 2.0)]
    assert storage.aggregate_trend(start - timedelta(days=1), start, 600) == []
    for bad in (0, 90, -60):
        with pytest.raises(ValueError):
            storage.aggregate_trend(start, start + timedelta(hours=1), bad)


def test_trend_bucket_sizes() -> None:
    sizes = {name: turbines_ep.trend_bucket_seconds(seconds, 150)
             for name, seconds in (("1h", 3600), ("6h", 21600), ("12h", 43200), ("1d", 86400), ("7d", 604800))}
    assert sizes == {"1h": 60, "6h": 180, "12h": 300, "1d": 600, "7d": 4200}
    assert all(seconds // size <= 150 for seconds, size in ((21600, 180), (43200, 300), (86400, 600), (604800, 4200)))
    assert turbines_ep.trend_bucket_seconds(604800, 500) == 1800 and turbines_ep.trend_bucket_seconds(86400, 10) == 9000


def test_farm_trend_reads_the_aggregates_on_the_farm_clock(storage: Storage, monkeypatch) -> None:
    """三台各 1.5 MW：全場是 4.5 MW。舊版把時段裡每一筆的功率相加，12 小時圖是 130 MW、一天圖是 260 MW。"""
    live = storage.create_session(data_source="simulation", turbine_count=3)
    clock = T0 + timedelta(hours=8)                              # 風場時鐘：一年多前的 11:00
    _fill(storage, clock - timedelta(hours=8), 8 * 3600, ["WT001", "WT002", "WT003"], live, step=30)
    storage.run_downsampling(clock=clock)

    class Broker:
        simulator = None

        def __init__(self) -> None:
            self.storage = storage

        @staticmethod
        def farm_clock() -> datetime:
            return clock

    monkeypatch.setattr(turbines_ep, "get_broker", lambda: Broker())

    def trend(name: str) -> dict:
        return asyncio.run(turbines_ep.farm_trend(time_range=name, points=150))

    six = trend("6h")
    assert six["range"] == "6h" and six["count"] == 120
    assert {p["totalPower"] for p in six["data"]} == {4.5} and {p["avgWindSpeed"] for p in six["data"]} == {9.0}
    assert six["data"][0]["timestamp"] == iso_utc(clock - timedelta(hours=6))
    assert six["data"][-1]["timestamp"] == iso_utc(clock - timedelta(minutes=3))
    # 一天圖讀 10 分鐘表：最後那個十分鐘剛結束、還沒彙整（要等一個寫入間隔），少一點
    for name, points in (("12h", 96), ("1d", 47), ("7d", 7)):
        result = trend(name)
        assert result["count"] == points, name
        assert {p["totalPower"] for p in result["data"]} == {4.5}, name
    # 沒有模擬器時短範圍也讀彙整表（不認得的範圍在 HTTP 層就回 422，WMOM-20261210-06，見 test_input_checks.py）
    assert trend("1h")["count"] == 59 and trend("5m")["count"] == 4, "最後一分鐘還沒彙整"

    # 沒有風場時鐘（真實 SCADA）時用實際時間：一年多前的資料不在視窗裡
    monkeypatch.setattr(Broker, "farm_clock", staticmethod(lambda: None))
    assert trend("1d") == {"range": "1d", "count": 0, "data": []}


def test_farm_trend_brings_the_aggregates_up_to_date_before_reading(storage: Storage, monkeypatch) -> None:
    """maintenance 每分鐘才彙整一次；時間倍率大時那是好幾個模擬小時。端點讀之前先補，圖的右邊才不會缺一段。"""
    live = storage.create_session(data_source="simulation", turbine_count=2)
    clock = T0 + timedelta(hours=2)
    _fill(storage, T0, 2 * 3600, ["WT001", "WT002"], live, step=30)
    assert _rows(storage, "turbine_data_1m") == [], "前提：還沒有人彙整過"

    class Broker:
        simulator = None

        def __init__(self) -> None:
            self.storage = storage

        @staticmethod
        def farm_clock() -> datetime:
            return clock

    monkeypatch.setattr(turbines_ep, "get_broker", lambda: Broker())
    result = asyncio.run(turbines_ep.farm_trend(time_range="6h", points=150))
    assert result["count"] == 40 and result["data"][-1]["timestamp"] == iso_utc(clock - timedelta(minutes=3))
    assert {p["totalPower"] for p in result["data"]} == {3.0}
    # 第一個點對齊時段的邊界（03:00），不是「現在往回剛好 6 小時」的那一秒
    assert result["data"][0]["timestamp"] == iso_utc(T0)

    # 彙整補不上（資料庫暫時鎖住）時照樣回已經有的
    def locked(clock: Optional[datetime] = None) -> None:
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(storage, "run_downsampling", locked)
    assert asyncio.run(turbines_ep.farm_trend(time_range="6h", points=150))["count"] == 40


def test_farm_trend_on_a_farm_without_data(tmp_path: Path, monkeypatch) -> None:
    from server.data_broker import DataBroker
    from server.farm_registry import FarmRegistry

    broker = DataBroker(farm_registry=FarmRegistry(data_dir=tmp_path))
    broker.storage = Storage(db_path=str(tmp_path / "new.db"))
    monkeypatch.setattr(turbines_ep, "get_broker", lambda: broker)
    assert broker.farm_clock() is None
    for name in ("6h", "1d", "7d"):
        assert asyncio.run(turbines_ep.farm_trend(time_range=name, points=150)) == {"range": name, "count": 0, "data": []}


# ── 8. 即時風場：維護排程帶模擬時鐘彙整，趨勢和原始讀值對得上 ────────────────


def test_live_farm_aggregates_match_the_raw_readings(tmp_path: Path, monkeypatch) -> None:
    from modules.workflow import hooks
    from modules.workflow.repository import work_order_repository as wo_repo

    from .test_om_loop import Farm

    farm = Farm(tmp_path, enabled=False, turbines=3)
    try:
        farm.drive_slow(400)                                    # 66 分鐘多，每 10 秒一筆
        broker = farm.broker
        clock = broker.live_clock()
        assert clock is not None and broker._retention_clock(broker.storage) == clock

        # maintenance 執行緒醒來一次：用模擬時鐘彙整（不是實際時間——這座風場的時鐘在 2026-01-01）
        calls: List[Optional[datetime]] = []
        original = broker.storage.run_downsampling
        monkeypatch.setattr(broker.storage, "run_downsampling",
                            lambda clock=None: calls.append(clock) or original(clock))
        monkeypatch.setattr(broker, "run_retention", lambda: {})
        waits = iter([False, True])
        monkeypatch.setattr(broker._maintenance_wake, "wait", lambda timeout: next(waits))
        broker._maintenance_running = True
        broker._maintenance_loop()
        assert calls == [clock] and broker.MAINTENANCE_INTERVAL_S == 60.0

        # 彙整出錯不能連保留期都不跑（讀值會一直堆在 SQLite）
        retained: List[bool] = []

        def failing(clock: Optional[datetime] = None) -> None:
            raise sqlite3.OperationalError("database is locked")

        with monkeypatch.context() as patched:
            patched.setattr(broker.storage, "run_downsampling", failing)
            patched.setattr(broker, "run_retention", lambda: retained.append(True) or {})
            waits = iter([False, True])
            patched.setattr(broker._maintenance_wake, "wait", lambda timeout: next(waits))
            broker._maintenance_running = True
            broker._maintenance_loop()
        assert retained == [True]

        conn = broker.storage._get_conn()
        per_turbine = dict(conn.execute(
            "SELECT turbine_id, COUNT(*) FROM turbine_data_1m GROUP BY turbine_id").fetchall())
        assert set(per_turbine) == {"WT001", "WT002", "WT003"} and set(per_turbine.values()) == {66}
        # 每分鐘 6 筆；第一分鐘少一筆（模擬從 00:00:10 開始寫）
        counts = [row[0] for row in conn.execute(
            "SELECT sample_count FROM turbine_data_1m WHERE turbine_id = 'WT001' ORDER BY timestamp").fetchall()]
        assert counts == [5] + [6] * 65
        assert conn.execute("SELECT COUNT(*) FROM turbine_data_10m").fetchone()[0] == 3 * 6

        # 趨勢的每一點＝那段時間各機組平均功率的和：拿原始讀值自己算一次來對
        monkeypatch.setattr(turbines_ep, "get_broker", lambda: broker)
        monkeypatch.setattr(broker, "simulator", None)          # 1h 也走彙整表（沒有記憶體裡的緩衝）
        monkeypatch.setattr(broker, "farm_clock", lambda: clock)
        trend = asyncio.run(turbines_ep.farm_trend(time_range="6h", points=150))
        assert trend["count"] == 22 and trend["data"][0]["timestamp"] == "2026-01-01T00:00:00.000000+00:00"
        point = trend["data"][10]                               # 00:30–00:33
        raw = conn.execute(
            "SELECT SUM(p) FROM (SELECT AVG(power_output) AS p FROM turbine_data "
            "WHERE timestamp >= '2026-01-01T00:30:00' AND timestamp < '2026-01-01T00:33:00' GROUP BY turbine_id)"
        ).fetchone()[0]
        assert point["timestamp"] == "2026-01-01T00:30:00.000000+00:00"
        assert point["totalPower"] == pytest.approx(raw, abs=0.006) and 0 < point["totalPower"] < 3 * 2.2
    finally:
        hooks.clear_work_order_listeners()
        wo_repo.clear_engine_cache_for_test()
