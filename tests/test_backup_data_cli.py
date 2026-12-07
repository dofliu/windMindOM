"""``tools/backup_data.py``：長期運轉資料的備份（WMOM-20261207-02）。"""

from __future__ import annotations

import json
import sqlite3
import sys
import threading
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
for _path in (PROJECT_ROOT, PROJECT_ROOT / "tools"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import backup_data as cli  # noqa: E402


def _db(path: Path, rows: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("CREATE TABLE IF NOT EXISTS t (id INTEGER PRIMARY KEY, v TEXT)")
    con.executemany("INSERT INTO t (v) VALUES (?)", [(f"row{i}",) for i in range(rows)])
    con.commit()
    con.close()


def _count(path: Path) -> int:
    con = sqlite3.connect(path)
    try:
        return int(con.execute("SELECT count(*) FROM t").fetchone()[0])
    finally:
        con.close()


@pytest.fixture()
def server_data(tmp_path: Path) -> Path:
    """一個伺服器資料夾的樣子：風場登錄、一座風場的 DB、歸檔日檔、存檔。"""
    data = tmp_path / "data"
    _db(data / "farms.db", 3)
    farm = data / "farms" / "default"
    _db(farm / "wind_farm.db", 50)
    archive = farm / "live_archive"
    archive.mkdir(parents=True)
    (archive / "2026-12-05.parquet").write_bytes(b"day5" * 100)
    (archive / "2026-12-06.parquet").write_bytes(b"day6" * 100)
    (archive / "index.json").write_text("{}", encoding="utf-8")
    (archive / "2026-12-07.parquet.tmp").write_bytes(b"half")
    (farm / "live_checkpoint.pkl").write_bytes(b"state")
    _db(tmp_path / "auth.db", 2)
    return data


def test_backup_takes_every_database_the_archive_and_the_checkpoint(server_data: Path, tmp_path: Path) -> None:
    dest = tmp_path / "backup"
    report = cli.backup(server_data, tmp_path / "auth.db", dest)
    assert _count(dest / "data" / "farms" / "default" / "wind_farm.db") == 50
    assert _count(dest / "data" / "farms.db") == 3 and _count(dest / "wmom_auth.db") == 2
    archive = dest / "data" / "farms" / "default" / "live_archive"
    assert sorted(p.name for p in archive.iterdir()) == ["2026-12-05.parquet", "2026-12-06.parquet", "index.json"], \
        "寫到一半的暫存檔不備"
    assert (dest / "data" / "farms" / "default" / "live_checkpoint.pkl").read_bytes() == b"state"
    manifest = json.loads((dest / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["databases"] == report.databases and "wmom_auth.db" in manifest["databases"]


def test_a_second_backup_to_the_same_place_copies_only_new_days(server_data: Path, tmp_path: Path) -> None:
    dest = tmp_path / "backup"
    cli.backup(server_data, None, dest)
    (server_data / "farms" / "default" / "live_archive" / "2026-12-07.parquet").write_bytes(b"day7" * 100)
    report = cli.backup(server_data, None, dest)
    assert [Path(p).name for p in report.skipped] == ["2026-12-05.parquet", "2026-12-06.parquet"]
    assert any(p.endswith("2026-12-07.parquet") for p in report.copied)


def test_backup_is_consistent_while_the_server_keeps_writing(server_data: Path, tmp_path: Path) -> None:
    """伺服器寫入中備份：備份是完整的 SQLite 檔，列數落在寫入前後之間。"""
    db = server_data / "farms" / "default" / "wind_farm.db"
    stop = threading.Event()

    def writer() -> None:
        con = sqlite3.connect(db, timeout=30)
        while not stop.is_set():
            con.execute("INSERT INTO t (v) VALUES ('live')")
            con.commit()
        con.close()

    thread = threading.Thread(target=writer)
    thread.start()
    try:
        cli.backup(server_data, None, tmp_path / "backup")
    finally:
        stop.set()
        thread.join()
    copied = tmp_path / "backup" / "data" / "farms" / "default" / "wind_farm.db"
    con = sqlite3.connect(copied)
    assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    con.close()
    assert 50 <= _count(copied) <= _count(db)


def test_dry_run_writes_nothing_and_the_destination_cannot_be_inside_the_data(server_data: Path,
                                                                               tmp_path: Path) -> None:
    report = cli.backup(server_data, tmp_path / "missing_auth.db", tmp_path / "backup", dry_run=True)
    assert not (tmp_path / "backup").exists()
    assert report.missing == [str(tmp_path / "missing_auth.db")]
    with pytest.raises(ValueError):
        cli.backup(server_data, None, server_data / "backup")
    assert cli.main(["--dest", str(tmp_path / "b"), "--data-dir", str(tmp_path / "nope")]) == 1


def test_locations_follow_the_server_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("FARM_DATA_DIR", str(tmp_path / "farmdata"))
    monkeypatch.setenv("WMOM_AUTH_DB_URL", f"sqlite:///{tmp_path / 'a.db'}")
    assert cli.data_dir_from_env() == tmp_path / "farmdata" and cli.auth_db_from_env() == tmp_path / "a.db"
    monkeypatch.setenv("WMOM_AUTH_DB_URL", "postgresql://db/auth")
    assert cli.auth_db_from_env() is None
    monkeypatch.delenv("FARM_DATA_DIR")
    assert cli.data_dir_from_env() == cli.DEFAULT_DATA_DIR


def test_an_auth_db_inside_the_data_folder_is_backed_up_once(server_data: Path, tmp_path: Path) -> None:
    """部署範本把帳號資料庫放在資料夾裡：跟著資料夾備一份，最上層不再多一份。"""
    _db(server_data / "wmom_auth.db", 4)
    report = cli.backup(server_data, server_data / "wmom_auth.db", tmp_path / "backup")
    assert _count(tmp_path / "backup" / "data" / "wmom_auth.db") == 4
    assert not (tmp_path / "backup" / "wmom_auth.db").exists()
    assert report.databases.count("data/wmom_auth.db") == 1 and "wmom_auth.db" not in report.databases


def test_a_large_database_finishes_while_writes_never_stop(tmp_path: Path) -> None:
    """比一段（16 MB）大的 DB、寫入不停：要備得完（分段複製時每被寫一次就從頭來，永遠備不完）。"""
    data = tmp_path / "data"
    db = data / "farms" / "big" / "wind_farm.db"
    db.parent.mkdir(parents=True)
    con = sqlite3.connect(db)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v BLOB)")
    con.executemany("INSERT INTO t (v) VALUES (?)", [(b"x" * 4000,) for _ in range(6000)])  # 約 24 MB
    con.commit()
    con.close()
    stop = threading.Event()

    def writer() -> None:
        live = sqlite3.connect(db, timeout=30)
        while not stop.is_set():
            live.execute("INSERT INTO t (v) VALUES (x'00')")
            live.commit()
            stop.wait(0.005)
        live.close()

    done = threading.Event()
    errors: list = []

    def run_backup() -> None:
        try:
            cli.backup(data, None, tmp_path / "backup")
        except Exception as exc:  # noqa: BLE001  交給主執行緒判斷
            errors.append(exc)
        finally:
            done.set()

    threads = [threading.Thread(target=writer), threading.Thread(target=run_backup, daemon=True)]
    for thread in threads:
        thread.start()
    try:
        assert done.wait(15), "寫入不停時備份一直重來、做不完（分段複製：這個大小要 30 秒，2 GB 永遠備不完）"
    finally:
        stop.set()
        threads[0].join()
    assert not errors
    assert _count(tmp_path / "backup" / "data" / "farms" / "big" / "wind_farm.db") >= 6000


def test_the_checkpoint_is_copied_right_before_its_farm_database(server_data: Path, tmp_path: Path,
                                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    """存檔要比那座風場的 DB 舊、而且只舊一點：複製存檔之後緊接著備那個 DB。"""
    order: list = []
    real_copy, real_backup = cli.shutil.copy2, cli._sqlite_backup
    monkeypatch.setattr(cli.shutil, "copy2", lambda src, dst: (order.append(Path(src).name), real_copy(src, dst)))
    monkeypatch.setattr(cli, "_sqlite_backup", lambda src, dst: (order.append(Path(src).name), real_backup(src, dst)))
    cli.backup(server_data, None, tmp_path / "backup")
    at = order.index(cli.CHECKPOINT_FILENAME)
    assert order[at + 1] == "wind_farm.db"


def test_auth_db_location_from_the_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_DB_URL", "sqlite:///C:/windMindOM-data/wmom_auth.db")
    assert cli.auth_db_from_env() == Path("C:/windMindOM-data/wmom_auth.db")
    monkeypatch.setenv("WMOM_AUTH_DB_URL", "sqlite:////var/lib/windmindom/wmom_auth.db?timeout=30")
    assert cli.auth_db_from_env() == Path("/var/lib/windmindom/wmom_auth.db")
    monkeypatch.setenv("WMOM_AUTH_DB_URL", "sqlite:///:memory:")
    assert cli.auth_db_from_env() is None
