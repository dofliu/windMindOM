"""舊資料庫的遷移不換掉已經有的風場（WMOM-20261207-01），也不把空的資料庫搬成風場（WMOM-20261210-11）。

長跑測試的 24 小時重啟：在程式目錄跑的測試建了預設位置的 ``wind_farm_data.db``（``DataBroker`` 一建立就開
預設路徑的 ``Storage``），伺服器重啟時把它遷移成 ``legacy`` 風場、還設成啟用中的風場，原本的即時模擬沒有接著跑。
遷移只給還沒有風場登錄的舊版升級用：登錄裡已經有風場時不動那個檔、不換啟用中的風場。

2026-12-10 完整功能測試碰到剩下的那一半：全新的資料夾（還沒有風場）第一次開機時，同一個空的 DB 被搬成
``legacy`` 風場並啟用，第一次開機看到的不是預設的 Z72 風場。舊資料庫裡沒有資料時不遷移。
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "modules" / "monitoring"))

from server.farm_registry import FarmRegistry  # noqa: E402


def _make_db(path: Path) -> None:
    """一個有讀值的舊資料庫（要升級的舊資料）。"""
    conn = sqlite3.connect(str(path))
    conn.execute("CREATE TABLE marker (x INTEGER)")
    conn.execute("CREATE TABLE turbine_data (id INTEGER PRIMARY KEY, turbine_id TEXT, timestamp TEXT)")
    conn.execute("INSERT INTO turbine_data (turbine_id, timestamp) VALUES ('WT001', '2026-01-01T00:00:00')")
    conn.commit()
    conn.close()


def _make_empty_db(path: Path) -> None:
    """沒設 ``DB_PATH`` 的測試或工具建的那種：真的 ``Storage`` 建出來的表格，沒有讀值。"""
    from server.storage import Storage

    Storage(str(path))


def test_a_stray_default_db_does_not_replace_the_active_farm(tmp_path: Path) -> None:
    """已經有風場：預設位置的 DB 留在原地，啟用中的風場不變。"""
    registry = FarmRegistry(data_dir=tmp_path / "data")
    active = registry.ensure_default_farm()
    stray = tmp_path / "wind_farm_data.db"
    _make_db(stray)

    assert registry.migrate_legacy_db(stray) is None
    assert stray.exists()
    assert registry.get_active_farm_id() == active
    assert [farm.farm_id for farm in registry.list_farms()] == [active]


def test_an_old_install_without_farms_is_still_migrated(tmp_path: Path) -> None:
    """還沒有風場登錄的舊版：照樣包成 legacy 風場並啟用。"""
    registry = FarmRegistry(data_dir=tmp_path / "data")
    old = tmp_path / "wind_farm_data.db"
    _make_db(old)

    assert registry.migrate_legacy_db(old) == "legacy"
    assert not old.exists()
    assert registry.get_active_farm_id() == "legacy"
    moved = registry.get_farm_db_path("legacy")
    conn = sqlite3.connect(str(moved))
    try:
        assert conn.execute("SELECT name FROM sqlite_master WHERE name = 'marker'").fetchone()
    finally:
        conn.close()
    # 第二次開機：已經遷移過，什麼都不做
    _make_db(old)
    assert registry.migrate_legacy_db(old) is None
    assert registry.get_active_farm_id() == "legacy"


# ─────────────────────────────────────────────────────────────────────────
# WMOM-20261210-11：空的舊資料庫不搬成風場
# ─────────────────────────────────────────────────────────────────────────


def test_an_empty_db_on_a_brand_new_data_dir_is_not_migrated(tmp_path: Path) -> None:
    """全新的資料夾＋測試留下的空 DB：不遷移，第一次開機是預設的 Z72 風場。"""
    registry = FarmRegistry(data_dir=tmp_path / "data")
    stray = tmp_path / "wind_farm_data.db"
    _make_empty_db(stray)

    assert registry.migrate_legacy_db(stray) is None

    assert stray.exists(), "空的 DB 留在原地（可以刪掉，但不是伺服器的事）"
    assert registry.list_farms() == []
    assert registry.get_active_farm_id() is None
    # 伺服器接著做的事：建預設風場
    assert registry.ensure_default_farm() == "default_z72_2mw"
    farm = registry.get_farm("default_z72_2mw")
    assert farm is not None and farm.turbine_spec, "預設風場帶 Z72 的機組規格，不是空的"


def test_the_seeded_rows_of_a_fresh_storage_do_not_count_as_data(tmp_path: Path) -> None:
    """``Storage`` 一建立就寫種子資料（技師名單）：那不算風場的資料。"""
    stray = tmp_path / "wind_farm_data.db"
    _make_empty_db(stray)
    conn = sqlite3.connect(str(stray))
    try:
        seeded = conn.execute("SELECT COUNT(*) FROM technicians").fetchone()[0]
    finally:
        conn.close()
    assert seeded > 0, "這個測試要的前提：新建的 DB 不是每張表都空的"

    assert FarmRegistry.legacy_db_has_data(stray) is False


@pytest.mark.parametrize(
    "table, insert",
    [
        ("turbine_data", "INSERT INTO turbine_data (turbine_id, timestamp, scada_json) VALUES ('WT001', '2026-01-01T00:00:00+00:00', '{}')"),
        ("history_events", "INSERT INTO history_events (timestamp, event_type, source, title) VALUES ('2026-01-01T00:00:00+00:00', 'state', 'simulator', 'x')"),
        ("turbine_data_10m", "INSERT INTO turbine_data_10m (turbine_id, timestamp) VALUES ('WT001', '2026-01-01T00:00:00+00:00')"),
        ("work_orders", "INSERT INTO work_orders (id, turbine_id, turbine_name, created_at, fault_description) VALUES ('WO-1', 1, 'WT001', '2026-01-01T00:00:00+00:00', 'x')"),
    ],
)
def test_a_db_with_any_farm_data_is_migrated(tmp_path: Path, table: str, insert: str) -> None:
    """有讀值、彙整、事件或工單的舊資料庫照樣遷移——只擋空的。"""
    registry = FarmRegistry(data_dir=tmp_path / "data")
    old = tmp_path / "wind_farm_data.db"
    _make_empty_db(old)
    conn = sqlite3.connect(str(old))
    try:
        conn.execute(insert)
        conn.commit()
    finally:
        conn.close()

    assert FarmRegistry.legacy_db_has_data(old) is True
    assert registry.migrate_legacy_db(old) == "legacy"
    assert registry.get_active_farm_id() == "legacy"


def test_a_file_that_is_not_a_database_is_left_alone(tmp_path: Path) -> None:
    """讀不出來的檔：不遷移、不動它、不丟例外。"""
    registry = FarmRegistry(data_dir=tmp_path / "data")
    broken = tmp_path / "wind_farm_data.db"
    broken.write_bytes(b"this is not a sqlite file" * 100)

    assert FarmRegistry.legacy_db_has_data(broken) is False
    assert registry.migrate_legacy_db(broken) is None
    assert broken.read_bytes().startswith(b"this is not a sqlite file")
    assert registry.list_farms() == []


def test_checking_does_not_change_the_legacy_db(tmp_path: Path) -> None:
    """檢查只讀：檔案的內容不變。"""
    stray = tmp_path / "wind_farm_data.db"
    _make_db(stray)
    before = stray.read_bytes()

    assert FarmRegistry.legacy_db_has_data(stray) is True

    assert stray.read_bytes() == before


# ─────────────────────────────────────────────────────────────────────────
# 審查的修正：說不準的不能當成空的（鎖住的、只有其他表有資料的、資料還在 -wal 裡的）
# ─────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO farm_settings (key, value_json, updated_at) VALUES ('crew', '{}', '2026-01-01T00:00:00+00:00')",
        "CREATE TABLE something_newer (x INTEGER); INSERT INTO something_newer VALUES (1)",
    ],
    ids=["farm_settings", "a table this version does not know"],
)
def test_any_other_table_with_a_row_counts_as_data(tmp_path: Path, statement: str) -> None:
    """沒有讀值、只有設定（或這一版不認得的表）有資料的舊資料庫：照樣遷移，不留在原地。"""
    registry = FarmRegistry(data_dir=tmp_path / "data")
    old = tmp_path / "wind_farm_data.db"
    _make_empty_db(old)
    conn = sqlite3.connect(str(old))
    try:
        conn.executescript(statement)
        conn.commit()
    finally:
        conn.close()

    assert FarmRegistry.legacy_db_state(old) == "data"
    assert registry.migrate_legacy_db(old) == "legacy"


def test_a_session_row_alone_is_not_data(tmp_path: Path) -> None:
    """只留下一次啟動的紀錄（沒有讀值、事件、工單）：沒有東西可升級。"""
    stray = tmp_path / "wind_farm_data.db"
    _make_empty_db(stray)
    conn = sqlite3.connect(str(stray))
    try:
        conn.execute("INSERT INTO sessions (started_at, data_source) VALUES ('2026-01-01T00:00:00+00:00', 'simulation')")
        conn.commit()
    finally:
        conn.close()

    assert FarmRegistry.legacy_db_state(stray) == "empty"


def test_the_states_of_an_empty_and_an_unreadable_file(tmp_path: Path) -> None:
    empty, broken = tmp_path / "empty.db", tmp_path / "broken.db"
    _make_empty_db(empty)
    broken.write_bytes(b"this is not a sqlite file" * 100)

    assert FarmRegistry.legacy_db_state(empty) == "empty"
    assert FarmRegistry.legacy_db_state(broken) == "unreadable"


def test_a_locked_db_is_not_mistaken_for_an_empty_one(tmp_path: Path, monkeypatch, capsys) -> None:
    """別的程式一直鎖著舊資料庫：看不出有沒有資料——不是「空的」，照舊遷移（不悄悄跳過）。

    跳過的話預設風場會被建出來，登錄裡有了風場，以後開機就不再遷移：人的資料永遠留在舊位置。
    """
    monkeypatch.setattr(FarmRegistry, "LEGACY_BUSY_TIMEOUT_S", 0.2)
    registry = FarmRegistry(data_dir=tmp_path / "data")
    old = tmp_path / "wind_farm_data.db"
    _make_db(old)
    holder = sqlite3.connect(str(old), isolation_level=None)
    holder.execute("BEGIN EXCLUSIVE")
    try:
        assert FarmRegistry.legacy_db_state(old) == "busy"
        assert FarmRegistry.legacy_db_has_data(old) is False, "（has_data 只在確定有資料時是 True）"

        assert registry.migrate_legacy_db(old) == "legacy"
    finally:
        holder.execute("ROLLBACK")
        holder.close()

    assert "被別的程式鎖住" in capsys.readouterr().out
    assert registry.get_active_farm_id() == "legacy"
    moved = sqlite3.connect(str(registry.get_farm_db_path("legacy")))
    try:
        assert moved.execute("SELECT COUNT(*) FROM turbine_data").fetchone()[0] == 1
    finally:
        moved.close()


def _crashed_wal_db(path: Path) -> None:
    """沒有正常關閉的舊伺服器留下的樣子：WAL 模式，讀值只在 ``-wal`` 裡（主檔裡還沒有）。"""
    import shutil

    live = path.with_name("live.db")
    conn = sqlite3.connect(str(live))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA wal_autocheckpoint=0")
    conn.execute("CREATE TABLE turbine_data (id INTEGER PRIMARY KEY, turbine_id TEXT, timestamp TEXT)")
    conn.commit()
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.execute("INSERT INTO turbine_data (turbine_id, timestamp) VALUES ('WT001', '2026-01-01T00:00:00')")
    conn.commit()
    # 連線還開著時複製主檔與 -wal＝行程被強制結束當下磁碟上的樣子
    shutil.copy(str(live), str(path))
    shutil.copy(str(live) + "-wal", str(path) + "-wal")
    conn.close()


def test_readings_still_in_the_wal_are_seen_and_move_with_the_db(tmp_path: Path) -> None:
    registry = FarmRegistry(data_dir=tmp_path / "data")
    old = tmp_path / "wind_farm_data.db"
    _crashed_wal_db(old)
    main_only = sqlite3.connect(f"file:{old}?mode=ro&immutable=1", uri=True)   # immutable：不看 -wal
    try:
        assert main_only.execute("SELECT COUNT(*) FROM turbine_data").fetchone()[0] == 0, "前提：主檔裡還沒有那一筆"
    finally:
        main_only.close()

    assert FarmRegistry.legacy_db_state(old) == "data"
    assert registry.migrate_legacy_db(old) == "legacy"

    assert not old.exists() and not Path(str(old) + "-wal").exists(), "-wal 留在舊位置"
    moved = sqlite3.connect(str(registry.get_farm_db_path("legacy")))
    try:
        assert moved.execute("SELECT COUNT(*) FROM turbine_data").fetchone()[0] == 1, "-wal 裡的那一筆沒有跟著搬"
    finally:
        moved.close()
