"""Storage cleanup retention test for #WMOM-20260505-01.

驗證 `Storage.run_cleanup` 會清掉超過 retention 的：
- turbine_data（raw, 預設 3 天）
- turbine_data_1m（1 分鐘 aggregate, 預設 90 天）
- turbine_snapshots（預設 7 天 — ★ WMOM-01 修補的主要目標）

回歸：snapshots_retention_days=0 → 不清（保留 legacy 行為，方便特殊調試需求）。
"""

from __future__ import annotations

import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "modules" / "monitoring"))


@pytest.fixture
def storage(tmp_path):
    """Fresh Storage on temp DB."""
    from server.storage import Storage

    db_path = str(tmp_path / "test_cleanup.db")
    s = Storage(db_path=db_path)
    yield s


def _seed_snapshot(storage, age_days: float, turbine_id: str = "WT001",
                   event_ref: str = "stop:WT001:7:2026-01-01T00:00:00"):
    """直接寫 snapshot row（繞過 store_snapshot 的時間戳簽名）以控制 timestamp。"""
    ts = (datetime.now() - timedelta(days=age_days)).isoformat()
    conn = storage._get_conn()
    conn.execute(
        """INSERT INTO turbine_snapshots
           (timestamp, turbine_id, session_id, event_ref, wind_speed, power_output, rotor_speed, scada_json)
           VALUES (?, ?, NULL, ?, 7.5, 1500.0, 12.5, '{}')""",
        (ts, turbine_id, event_ref),
    )
    conn.commit()


def _seed_raw(storage, age_days: float, turbine_id: str = "WT001"):
    """只塞 cleanup test 所需的最小欄位 — 不適合用於 aggregation test
    （rotor_speed / blade_angle / temperature 等留 NULL 會讓 AVG() 跳過 rows）。"""
    ts = (datetime.now() - timedelta(days=age_days)).isoformat()
    conn = storage._get_conn()
    conn.execute(
        """INSERT INTO turbine_data
           (timestamp, turbine_id, session_id, status, tur_state, wind_speed, power_output)
           VALUES (?, ?, NULL, 'OPERATING', 6, 7.5, 1500.0)""",
        (ts, turbine_id),
    )
    conn.commit()


def _seed_agg_1m(storage, age_days: float, turbine_id: str = "WT001"):
    ts = (datetime.now() - timedelta(days=age_days)).isoformat()
    conn = storage._get_conn()
    conn.execute(
        """INSERT INTO turbine_data_1m
           (timestamp, turbine_id, session_id, power_output_avg, sample_count)
           VALUES (?, ?, NULL, 1500.0, 6)""",
        (ts, turbine_id),
    )
    conn.commit()


# ─────────────────────────────────────────────────────────────────────────


def test_cleanup_removes_old_snapshots(storage):
    """老 snapshot (8 天前) 在 retention=7 應被清，新的 (1 天前) 不動。"""
    _seed_snapshot(storage, age_days=8.0, event_ref="stop:WT001:7:old")
    _seed_snapshot(storage, age_days=1.0, event_ref="stop:WT001:7:recent")

    result = storage.run_cleanup(snapshots_retention_days=7)

    assert result["deleted_snapshots"] == 1
    conn = storage._get_conn()
    rows = conn.execute("SELECT event_ref FROM turbine_snapshots").fetchall()
    refs = [r[0] for r in rows]
    assert "stop:WT001:7:recent" in refs
    assert "stop:WT001:7:old" not in refs


def test_cleanup_snapshots_default_7_days(storage):
    """預設 snapshots_retention_days=7 — 不傳參數行為。"""
    _seed_snapshot(storage, age_days=10.0, event_ref="stop:old")
    _seed_snapshot(storage, age_days=2.0, event_ref="stop:recent")

    result = storage.run_cleanup()  # 全 default

    assert result["deleted_snapshots"] == 1


def test_cleanup_snapshots_zero_retention_keeps_all(storage):
    """snapshots_retention_days=0 → 不清（legacy 行為）。"""
    _seed_snapshot(storage, age_days=100.0, event_ref="stop:ancient")
    _seed_snapshot(storage, age_days=1.0, event_ref="stop:recent")

    result = storage.run_cleanup(snapshots_retention_days=0)

    assert result["deleted_snapshots"] == 0
    count = storage._get_conn().execute(
        "SELECT COUNT(*) FROM turbine_snapshots"
    ).fetchone()[0]
    assert count == 2


def test_cleanup_returns_three_counters(storage):
    """run_cleanup 返回 dict 含 deleted_raw / deleted_1m / deleted_snapshots 三個 key。"""
    _seed_raw(storage, age_days=4.0)              # > 3 day → 清
    _seed_raw(storage, age_days=1.0)              # 留
    _seed_agg_1m(storage, age_days=100.0)         # > 90 day → 清
    _seed_agg_1m(storage, age_days=30.0)          # 留
    _seed_snapshot(storage, age_days=10.0)        # > 7 day → 清
    _seed_snapshot(storage, age_days=2.0)         # 留

    result = storage.run_cleanup()

    assert result == {"deleted_raw": 1, "deleted_1m": 1, "deleted_snapshots": 1}


def test_cleanup_no_op_when_all_recent(storage):
    """全部資料都新 → 0 row 被刪。"""
    _seed_raw(storage, age_days=0.5)
    _seed_agg_1m(storage, age_days=10.0)
    _seed_snapshot(storage, age_days=2.0)

    result = storage.run_cleanup()

    assert result == {"deleted_raw": 0, "deleted_1m": 0, "deleted_snapshots": 0}


def test_cleanup_handles_empty_db(storage):
    """空 DB cleanup 不應 raise，全 0。"""
    result = storage.run_cleanup()
    assert result == {"deleted_raw": 0, "deleted_1m": 0, "deleted_snapshots": 0}


def _seed_snapshot_at(storage, moment: datetime, event_ref: str) -> None:
    """在指定的時間（tz-aware，存成 ``iso_utc`` 的格式，和即時模擬寫的一樣）寫一列快照。"""
    from simulator.time_utils import iso_utc

    conn = storage._get_conn()
    conn.execute(
        """INSERT INTO turbine_snapshots
           (timestamp, turbine_id, session_id, event_ref, wind_speed, power_output, rotor_speed, scada_json)
           VALUES (?, 'WT001', NULL, ?, 7.5, 1500.0, 12.5, '{}')""",
        (iso_utc(moment), event_ref),
    )
    conn.commit()


def _snapshot_refs(storage) -> set:
    return {r[0] for r in storage._get_conn().execute("SELECT event_ref FROM turbine_snapshots")}


def test_snapshot_retention_follows_the_data_clock(storage):
    """快照從資料時鐘往回算 7 天（WMOM-20261207-01）。

    長跑測試（時間倍率 200）：風場時鐘跑在實際時間前面兩天多，快照的時間戳都比「實際的今天 − 7 天」新，
    用實際時間算就一列都不刪——3 個模擬天累積了 19 萬列。反過來，回填出來的快照時間戳在過去，用實際時間算
    會一寫進來就被刪。
    """
    from datetime import timezone

    real_now = datetime.now(timezone.utc)
    # 風場時鐘在實際時間 30 天之後（加速跑過）：8 天前的快照過期、1 天前的留著
    ahead = real_now + timedelta(days=30)
    _seed_snapshot_at(storage, ahead - timedelta(days=8), "stop:ahead:old")
    _seed_snapshot_at(storage, ahead - timedelta(days=1), "stop:ahead:recent")
    result = storage.run_cleanup(snapshots_retention_days=7, aggregate_clock=ahead)
    assert result["deleted_snapshots"] == 1
    assert _snapshot_refs(storage) == {"stop:ahead:recent"}


def test_backfilled_snapshots_are_kept_while_the_data_clock_is_near_them(storage):
    """回填：資料時鐘在一年前，那時剛寫的快照不能因為「離實際的今天超過 7 天」被刪。"""
    from datetime import timezone

    past = datetime.now(timezone.utc) - timedelta(days=400)
    _seed_snapshot_at(storage, past - timedelta(days=1), "stop:backfill:recent")
    _seed_snapshot_at(storage, past - timedelta(days=9), "stop:backfill:old")
    result = storage.run_cleanup(snapshots_retention_days=7, aggregate_clock=past)
    assert result["deleted_snapshots"] == 1
    assert _snapshot_refs(storage) == {"stop:backfill:recent"}
