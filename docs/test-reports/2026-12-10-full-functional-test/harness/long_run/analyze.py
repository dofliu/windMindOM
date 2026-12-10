"""長跑結束後分析：資料完整、電網保護電驛、運維閉環、外部助理、資源。"""
import json, re, sqlite3, sys, statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, "/workspace/windMindOM/modules/monitoring"); sys.path.insert(0, "/workspace/windMindOM")
import os
from common import LR, DATA, load_state
DATA = Path(os.environ.get("LR2_DATA", DATA))
OUT = os.environ.get("LR2_OUT", str(LR / "analysis.json"))
from server.storage import Storage
from server.live_archive import LiveArchive
from server.live_history import LiveHistory

GRID_CODES = {481, 482, 475, 476, 489, 465, 21}
TAGS = ["WTUR_TurSt", "WTUR_TotPwrAt", "WCNV_VtgMsCnvGd1", "WCNV_CnvGdFrq", "WGDC_Rly27St", "WGDC_Rly59St",
        "WGDC_Rly81St", "WGDC_Rly51St", "WGDC_Rly51Trv", "WGDC_RlyTripCnt", "WCNV_CurMsCnvGd1", "WCNV_CnvBrkClsd"]
P = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
st = load_state(); t0 = P(st["t0"])
db = next((DATA / "farms").glob("*/wind_farm.db"))
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True); con.row_factory = sqlite3.Row
storage = Storage(str(db)); hist = LiveHistory(storage, LiveArchive.for_storage(storage))
R = {}

# ── 讀值 ──
turbines = [r[0] for r in con.execute("select distinct turbine_id from turbine_data order by 1")]
readings = {}
for tid in turbines:
    rows, after = [], 0
    while True:
        batch = hist.readings(tid, TAGS, after_id=after, limit=20000)
        if not batch: break
        rows.extend(batch); after = batch[-1].id
    readings[tid] = rows
gaps = {}
for tid, rows in readings.items():
    ts = [P(r.timestamp) for r in rows]
    d = Counter(round((b - a).total_seconds()) for a, b in zip(ts, ts[1:]))
    gaps[tid] = {"n": len(rows), "first": rows[0].timestamp, "last": rows[-1].timestamp,
                 "intervals": dict(d.most_common(6)), "dup_ts": len(ts) - len(set(ts)),
                 "backwards": sum(1 for a, b in zip(ts, ts[1:]) if b <= a),
                 "gaps_over_10s": [(a.isoformat(), (b - a).total_seconds()) for a, b in zip(ts, ts[1:])
                                   if (b - a).total_seconds() > 10.5][:20]}
R["readings"] = gaps
idx = {t: {n: i for i, n in enumerate(TAGS)} for t in turbines}
col = lambda r, n: r.values[TAGS.index(n)]

def state_at(tid, when):
    """當時（或之前最近一筆）的 TurSt 與功率。"""
    rows = readings[tid]; lo, hi = 0, len(rows) - 1; best = None
    while lo <= hi:
        m = (lo + hi) // 2
        if P(rows[m].timestamp) <= when: best = m; lo = m + 1
        else: hi = m - 1
    if best is None: return None, None
    return int(col(rows[best], "WTUR_TurSt")), float(col(rows[best], "WTUR_TotPwrAt"))

# 電驛內部 tag
relay = {}
for tid, rows in readings.items():
    trv = [col(r, "WGDC_Rly51Trv") for r in rows]
    relay[tid] = {"max_51_travel": max(trv), "51_picked": sum(1 for r in rows if col(r, "WGDC_Rly51St") > 0),
                  "27_operated_rows": sum(1 for r in rows if col(r, "WGDC_Rly27St") == 2),
                  "81_operated_rows": sum(1 for r in rows if col(r, "WGDC_Rly81St") == 2),
                  "59_operated_rows": sum(1 for r in rows if col(r, "WGDC_Rly59St") == 2),
                  "trip_count_last": col(rows[-1], "WGDC_RlyTripCnt"),
                  "max_current_A": max(col(r, "WCNV_CurMsCnvGd1") for r in rows)}
R["relay_tags"] = relay

# ── 事件 ──
ev = [dict(r) for r in con.execute("select * from history_events order by id")]
for e in ev: e["payload"] = json.loads(e["payload_json"] or "{}")
plc = [e for e in ev if e["source"] == "plc"]
R["plc_kinds"] = Counter(e["payload"].get("kind") for e in plc)
trips = [e for e in plc if e["payload"].get("kind") == "trip"]
R["trip_codes"] = Counter(e["payload"].get("code") for e in trips)
R["alarm_codes"] = Counter(e["payload"].get("code") for e in plc if e["payload"].get("kind") == "alarm_raised")
R["event_sources"] = Counter(f'{e["source"]}/{e["event_type"]}' for e in ev)
states = [e for e in ev if e["source"] == "simulator" and "fromState" in e["payload"]]
R["state_changes"] = len(states)
# 同一台機組 10 分鐘內狀態轉換超過 8 次＝來回跳
flap = []
by_t = defaultdict(list)
for e in states: by_t[e["turbine_id"]].append(P(e["timestamp"]))
for tid, ts in by_t.items():
    for i in range(len(ts) - 8):
        if (ts[i + 8] - ts[i]).total_seconds() <= 600:
            flap.append((tid, ts[i].isoformat())); break
R["flapping_turbines"] = flap
# 重複的事件（同機組同時間同內容）
sig = Counter((e["turbine_id"], e["timestamp"], e["title"], e["payload_json"]) for e in ev if e["source"] in ("plc", "simulator"))
R["duplicate_events"] = sum(n - 1 for n in sig.values() if n > 1)

# ── 風場事件（由不對外的故障紀錄重建：每台機組一筆 → 依種類＋開始時間合併）──
recs = [dict(r) for r in con.execute("select * from fault_records order by id")]
fe_recs = [r for r in recs if r["origin"] == "farm_event"]
_fe = {}
for r in fe_recs:
    k = (r["scenario_id"], r["onset_ts"])
    end = r["cleared_ts"]
    d = (P(end) - P(r["onset_ts"])).total_seconds() if end else 0.0
    cur = _fe.setdefault(k, {"kind": r["scenario_id"], "start": r["onset_ts"], "duration_s": d, "magnitude": 0.0, "turbines": 0})
    cur["duration_s"] = max(cur["duration_s"], d); cur["turbines"] += 1
fev = sorted(_fe.values(), key=lambda x: x["start"])
R["farm_event_list"] = fev
R["farm_events_seen"] = len(fev)
R["farm_event_records"] = Counter(r["scenario_id"] for r in fe_recs)
grid = []
for x in fev:
    if not x["kind"].startswith("grid"): continue
    s = P(x["start"]); e_ = s + timedelta(seconds=x["duration_s"])
    row = {"kind": x["kind"], "start": x["start"], "duration_s": round(x["duration_s"], 1),
           "magnitude": round(x["magnitude"], 3), "turbines": {}}
    for tid in turbines:
        stt, pw = state_at(tid, s - timedelta(seconds=1))
        tr = [t for t in trips if t["turbine_id"] == tid and s <= P(t["timestamp"]) <= e_ + timedelta(seconds=60)
              and t["payload"].get("code") in GRID_CODES]
        info = {"state": stt, "power": round(pw or 0), "trip": [t["payload"]["code"] for t in tr]}
        if tr:
            first = P(tr[0]["timestamp"]); info["delay_s"] = (first - s).total_seconds()
            back = next((P(r.timestamp) for r in readings[tid] if P(r.timestamp) > e_ and col(r, "WTUR_TurSt") == 6), None)
            info["back_to_production_min"] = round((back - e_).total_seconds() / 60, 1) if back else None
        row["turbines"][tid] = info
    grid.append(row)
R["grid_events"] = grid
windows = [(P(x["start"]), P(x["start"]) + timedelta(seconds=x["duration_s"] + 120)) for x in fev if x["kind"].startswith("grid")]
R["grid_trips_outside_events"] = [(t["turbine_id"], t["timestamp"], t["payload"].get("code")) for t in trips
                                  if t["payload"].get("code") in GRID_CODES - {21}
                                  and not any(a <= P(t["timestamp"]) <= b for a, b in windows)]
R["grid_trips_while_not_connected"] = [(row["start"], tid, i["state"], i["trip"]) for row in grid
                                       for tid, i in row["turbines"].items() if i["trip"] and i["state"] not in (4, 5, 6, 8)]

# ── 故障紀錄、工單、準備卡、可用率 ──
R["fault_records"] = [{k: r[k] for k in ("turbine_id", "scenario_id", "origin", "onset_ts", "trip_ts", "trip_code",
                                          "cleared_ts", "cleared_by")} for r in recs if r["origin"] != "farm_event"]
wos = [dict(r) for r in con.execute("select * from wmom_work_orders order by rowid")]
R["work_orders_created_backwards"] = [(a["business_key"], a["created_at"], b["business_key"], b["created_at"])
                                      for a, b in zip(wos, wos[1:]) if P(b["created_at"]) < P(a["created_at"])]
R["work_orders"] = {"n": len(wos), "by_type": Counter(w["type"] for w in wos), "by_status": Counter(w["status"] for w in wos),
                    "by_code": Counter(w["source_alarm_code"] for w in wos)}
R["work_order_list"] = [{k: w.get(k) for k in ("business_key", "turbine_id", "type", "status", "source_alarm_code",
                                               "created_at", "started_at", "finished_at")} for w in wos]
R["briefings"] = Counter(r["kind"] for r in con.execute("select kind from briefing_cards"))
av = con.execute("select sum(producing_s), sum(ready_s), sum(planned_s), sum(unplanned_s), sum(energy_kwh), "
                 "sum(lost_planned_kwh), sum(lost_unplanned_kwh) from availability_hourly").fetchone()
tot = sum(av[:4]) or 1
R["availability"] = {"time": round((av[0] + av[1]) / tot, 4), "energy": round(av[4] / (av[4] + av[5] + av[6]), 4),
                     "planned_h": round(av[2] / 3600, 1), "unplanned_h": round(av[3] / 3600, 1), "energy_mwh": round(av[4] / 1000, 1)}
R["unplanned_by_turbine_h"] = {r[0]: round(r[1] / 3600, 1) for r in con.execute(
    "select turbine_id, sum(unplanned_s) from availability_hourly group by 1 order by 2 desc limit 6")}
R["archive_days"] = sorted(p.name for p in (db.parent / "live_archive").rglob("*.parquet"))
R["aggregates"] = {t: tuple(con.execute(f"select count(*), count(distinct turbine_id||timestamp), max(timestamp) from {t}").fetchone())
                   for t in ("turbine_data_1m", "turbine_data_10m")}

# ── 伺服器 log、監看、外部助理 ──
logs = {}
for p in sorted(LR.glob("server_*.log")):
    txt = p.read_text(errors="replace")
    logs[p.name] = {"errors": len(re.findall(r"Traceback|\bERROR\b|Exception", txt)),
                    "warnings": len(re.findall(r"Warning|WARNING", txt)),
                    "status_5xx": len(re.findall(r'" 5\d\d ', txt))}
R["logs"] = logs
mon = [json.loads(l) for l in open(LR / "monitor.jsonl")]
seg = defaultdict(list)
for m in mon:
    if m.get("rss_mb"): seg[m["segment"]].append(m["rss_mb"])
R["rss_mb"] = {s: (round(min(v)), round(statistics.median(v)), round(max(v))) for s, v in seg.items()}
R["db_mb_max"] = round(max(m.get("db_mb", 0) for m in mon)); R["wal_mb_max"] = round(max(m.get("wal_mb", 0) for m in mon))
R["wal_mb_last"] = round(mon[-1].get("wal_mb", 0)); R["archive_mb_last"] = round(mon[-1].get("archive_mb", 0))
ae = [json.loads(l) for l in open(LR / "assist_events.jsonl")]
akey = Counter((e["turbine_id"], e["ts"], e.get("event_type"), e.get("alarm_code"), e.get("to_state")) for e in ae)
R["assistant"] = {"events": len(ae), "dup": sum(n - 1 for n in akey.values() if n > 1),
                  "work_orders": len({json.loads(l)["business_key"] for l in open(LR / "assist_work_orders.jsonl")}),
                  "briefings": sum(1 for _ in open(LR / "assist_briefings.jsonl")),
                  "errors": sum(1 for _ in open(LR / "assist_errors.jsonl"))}
blob = (LR / "assist_events.jsonl").read_text() + (LR / "assist_briefings.jsonl").read_text() + (LR / "assist_work_orders.jsonl").read_text()
from simulator.physics.fault_engine import FAULT_SCENARIOS
leaks = [s for s in list(FAULT_SCENARIOS) + ["grid_voltage_dip", "grid_frequency_excursion", "rapid_wind_direction_change",
                                             "WGDC_Rly", "ground_truth", "scenario"] if s in blob]
R["assistant"]["leaks"] = leaks
# 外部 API 的事件流：DB 依對外端點同一條路重建，和助理收到的逐筆比對（多重集合）
from server.storage import is_observable_event
from server import scenario_pack as sp
expected, cur = [], 0
while True:
    batch = storage.live_events(after_id=cur, limit=5000)
    if not batch: break
    for e in batch:
        cur = e["id"]
        if is_observable_event(e):
            pe = sp.pack_event(e)
            if pe is not None: expected.append(json.dumps(pe, sort_keys=True))
# 對外 API 的事件多一個 "type": "event"；只比兩邊都涵蓋的時間（助理最後一次輪詢之後、伺服器停之前的那幾筆不算）
def _norm(d):
    d = dict(d); d.pop("type", None); return json.dumps(d, sort_keys=True)
exp_objs = [json.loads(x) for x in expected]
got_objs = [json.loads(l) for l in open(LR / "assist_events.jsonl")]
cut = min(max(e["ts"] for e in exp_objs), max(e["ts"] for e in got_objs))
R["assistant"]["compare_until"] = cut
R["assistant"]["db_events_after_cut"] = sum(1 for e in exp_objs if e["ts"] > cut)
ce = Counter(_norm(e) for e in exp_objs if e["ts"] <= cut)
cg = Counter(_norm(e) for e in got_objs if e["ts"] <= cut)
R["assistant"]["expected_events"] = sum(ce.values())
R["assistant"]["missing_vs_db"] = sum((ce - cg).values())
R["assistant"]["extra_vs_db"] = sum((cg - ce).values())
R["assistant"]["missing_samples"] = list((ce - cg).elements())[:5]
db_keys = {w["business_key"] for w in wos}
got_keys = {json.loads(l)["business_key"] for l in open(LR / "assist_work_orders.jsonl")}
R["assistant"]["work_orders_missing"] = sorted(db_keys - got_keys)
R["assistant"]["work_orders_extra"] = sorted(got_keys - db_keys)
R["assistant"]["briefings_in_db"] = con.execute("select count(*) from briefing_cards").fetchone()[0]

# 完工之後馬上又跳機（修了沒用的迴圈）：完工事件之後 120 秒內同一台機組的跳機
ev_all = con.execute("select timestamp, turbine_id, source, event_type, title, payload_json from history_events "
                     "where session_id in (select id from sessions where kind='live') or session_id is null order by id").fetchall() \
    if con.execute("select count(*) from pragma_table_info('sessions') where name='kind'").fetchone()[0] else \
    con.execute("select timestamp, turbine_id, source, event_type, title, payload_json from history_events order by id").fetchall()
finished, trips_by_t = [], {}
for ts, tid, src, et, title, pj in ev_all:
    if src == "workflow" and (title or "").startswith("Work finished"):
        pl = json.loads(pj or "{}"); finished.append((ts, tid, pl.get("repaired") or [], (title or "").split(": ")[-1]))
    elif src == "plc" and '"kind": "trip"' in (pj or ""):
        trips_by_t.setdefault(tid, []).append(ts)
loops = {}
for ts, tid, rep, bk in finished:
    t0 = P(ts)
    nxt = [x for x in trips_by_t.get(tid, []) if 0 <= (P(x) - t0).total_seconds() <= 120]
    if nxt:
        d = loops.setdefault(tid, {"n": 0, "with_repair": 0, "first": ts, "last": ts, "work_orders": []})
        d["n"] += 1; d["with_repair"] += bool(rep); d["last"] = ts; d["work_orders"].append(bk)
R["retrip_after_finish"] = loops
R["work_orders_by_turbine"] = dict(Counter(w["turbine_id"] for w in wos).most_common())

# ── 這一輪多的檢查 ──
last_ts = max(P(rows[-1].timestamp) for rows in readings.values())
sn = con.execute("select count(*), min(timestamp), max(timestamp) from turbine_snapshots").fetchone()
R["snapshots"] = {"n": sn[0], "min": sn[1], "max": sn[2],
                  "oldest_age_days": round((last_ts - P(sn[1])).total_seconds() / 86400, 2) if sn[1] else None}
hot_min = min(con.execute("select min(timestamp) from turbine_data where turbine_id=?", (t,)).fetchone()[0] for t in turbines)
R["hot_store"] = {"oldest": hot_min, "age_days": round((last_ts - P(hot_min)).total_seconds() / 86400, 2),
                  "rows": con.execute("select count(*) from turbine_data").fetchone()[0]}
try:
    R["farm_settings_keys"] = [r[0] for r in con.execute("select key from farm_settings")]
except Exception as e:
    R["farm_settings_keys"] = repr(e)
R["time_scale_by_segment"] = {}
for m in mon:
    if m.get("time_scale") is not None:
        R["time_scale_by_segment"].setdefault(str(m["segment"]), [])
        v = R["time_scale_by_segment"][str(m["segment"])]
        if not v or v[-1] != m["time_scale"]: v.append(m["time_scale"])
R["backfill_rate"] = {"median": round(statistics.median([m["backfill_rate"] for m in mon if m.get("backfill_active") and m.get("backfill_rate")]), 1),
                      "min": round(min(m["backfill_rate"] for m in mon if m.get("backfill_active") and m.get("backfill_rate")), 1),
                      "max": round(max(m["backfill_rate"] for m in mon if m.get("backfill_active") and m.get("backfill_rate")), 1)}
R["span"] = {"first": min(rows[0].timestamp for rows in readings.values()), "last": last_ts.isoformat(),
             "days": round((last_ts - min(P(rows[0].timestamp) for rows in readings.values())).total_seconds() / 86400, 2)}
R["readings_total"] = sum(len(v) for v in readings.values())
R["wo_table_counts"] = {t: con.execute(f"select count(*) from {t}").fetchone()[0] for t in
                        [r[0] for r in con.execute("select name from sqlite_master where type='table' and name like 'wmom_%'")]}
R["quick_check"] = con.execute("pragma quick_check").fetchone()[0]
# 各資料表佔多少空間（dbstat 沒編進來時只給列數）
try:
    R["table_mb"] = {n: round(b / 1048576, 1) for n, b in con.execute(
        "select name, sum(pgsize) from dbstat group by name order by 2 desc limit 14")}
except Exception as e:
    R["table_mb"] = repr(e)
R["table_rows"] = {}
for (t,) in con.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'").fetchall():
    try:
        R["table_rows"][t] = con.execute(f"select count(*) from \"{t}\"").fetchone()[0]
    except Exception:
        pass
R["page"] = {"page_size": con.execute("pragma page_size").fetchone()[0],
             "page_count": con.execute("pragma page_count").fetchone()[0],
             "freelist": con.execute("pragma freelist_count").fetchone()[0]}
for name in ("backup_at_backfill.out",):
    p = LR / name
    if p.exists(): R[name] = p.read_text()[:1500]
R["phases"] = (LR / "phases.log").read_text().splitlines()
json.dump(R, open(OUT, "w"), indent=1, default=str, ensure_ascii=False)
print("written", OUT)
