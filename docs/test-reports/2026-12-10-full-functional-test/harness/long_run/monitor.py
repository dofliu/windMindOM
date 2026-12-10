"""每 30 秒記一次：記憶體、DB / WAL / 歸檔大小、風場時鐘、回填進度；每 5 分鐘另外數事件快照。"""
import json, os, sqlite3, time
from common import *

f = open(LR / "monitor.jsonl", "a")
n = 0
while not (LR / "STOP").exists():
    s = load_state(); rec = {"t": time.time(), "segment": s.get("segment")}
    try:
        with open(f"/proc/{s['pid']}/status") as st:
            rec["rss_mb"] = next(int(l.split()[1]) for l in st if l.startswith("VmRSS")) / 1024
    except Exception:
        rec["rss_mb"] = None
    dbs = list((DATA / "farms").glob("*/wind_farm.db")) if (DATA / "farms").exists() else []
    if dbs:
        db = dbs[0]
        rec["db_mb"] = db.stat().st_size / 2**20
        wal = db.with_name(db.name + "-wal")
        rec["wal_mb"] = wal.stat().st_size / 2**20 if wal.exists() else 0
        arch = db.parent / "live_archive"
        rec["archive_mb"] = sum(p.stat().st_size for p in arch.rglob("*") if p.is_file()) / 2**20 if arch.exists() else 0
        rec["archive_files"] = sum(1 for p in arch.rglob("*.parquet")) if arch.exists() else 0
        if n % 10 == 0:
            try:
                con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
                rec["snapshots"], rec["snap_min"], rec["snap_max"] = con.execute(
                    "select count(*), min(timestamp), max(timestamp) from turbine_snapshots").fetchone()
                con.close()
            except Exception as e:
                rec["snap_err"] = repr(e)[:120]
    try:
        rec["clock"] = farm_clock()
        bf = admin("GET", "/api/operations/backfill")
        rec["backfill_active"], rec["backfill_rate"] = bf["active"], bf["rate"]
        rec["time_scale"] = admin("GET", "/api/config/simulation/time-scale")["time_scale"]
        fe = admin("GET", "/api/operations/farm-events")
        rec["farm_events_generated"] = fe["generated"]
        rec["faults_generated"] = admin("GET", "/api/operations/fault-generator")["generated"]
    except Exception as e:
        rec["err"] = repr(e)[:200]
    f.write(json.dumps(rec) + "\n"); f.flush()
    n += 1
    time.sleep(30)
