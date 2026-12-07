"""舊資料庫的遷移不換掉已經有的風場（WMOM-20261207-01）。

長跑測試的 24 小時重啟：在程式目錄跑的測試建了預設位置的 ``wind_farm_data.db``（``DataBroker`` 一建立就開
預設路徑的 ``Storage``），伺服器重啟時把它遷移成 ``legacy`` 風場、還設成啟用中的風場，原本的即時模擬沒有接著跑。
遷移只給還沒有風場登錄的舊版升級用：登錄裡已經有風場時不動那個檔、不換啟用中的風場。
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "modules" / "monitoring"))

from server.farm_registry import FarmRegistry  # noqa: E402


def _make_db(path: Path) -> None:
    conn = sqlite3.connect(str(path))
    conn.execute("CREATE TABLE marker (x INTEGER)")
    conn.commit()
    conn.close()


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
