"""從長跑的分析結果與監看紀錄整理報告 §7 要用的數字（印出來給人看，也寫成 JSON）。

python3 lr_numbers.py <analysis.json> <lr2 資料夾> <out.json>
"""
import json
import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

A = json.load(open(sys.argv[1]))
LR = Path(sys.argv[2])
P = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
st = json.loads((LR / "state.json").read_text())
t0 = P(st["t0"])
mon = [json.loads(l) for l in open(LR / "monitor.jsonl")]
mon = [m for m in mon if m.get("clock")]
for m in mon:
    m["h"] = (P(m["clock"]) - t0).total_seconds() / 3600
phases = (LR / "phases.log").read_text().splitlines()
N = {}

# 讀值
rd = A["readings"]
N["turbines"] = len(rd)
N["readings_per_turbine"] = sorted({v["n"] for v in rd.values()})
N["readings_total"] = A["readings_total"]
iv = {}
for v in rd.values():
    for k, c in v["intervals"].items():
        iv[k] = iv.get(k, 0) + c
N["intervals"] = dict(sorted(iv.items(), key=lambda x: -x[1]))
N["dup_ts"] = sum(v["dup_ts"] for v in rd.values())
N["backwards"] = sum(v["backwards"] for v in rd.values())
N["gaps"] = sum(len(v["gaps_over_10s"]) for v in rd.values())
N["gap_samples"] = [g for v in rd.values() for g in v["gaps_over_10s"]][:10]
N["span"] = A["span"]
N["sim_hours"] = round((P(A["span"]["last"]) - t0).total_seconds() / 3600, 2)

# 時程：每一段開起來花多久
ups = []
for l in phases:
    m = re.match(r"(\S+) segment (\d+) up pid=\d+ in (\d+)s clock=(\S+) backfill_active=(\w+) time_scale=([\d.]+) \((.*)\)", l)
    if m:
        ups.append({"real": m[1], "segment": int(m[2]), "up_s": int(m[3]),
                    "h": round((P(m[4]) - t0).total_seconds() / 3600, 2), "backfill": m[5] == "True", "why": m[7]})
N["segments"] = ups

# 速度：回填（monitor 記的倍率）、倍率 200（風場時鐘 ÷ 實際時間，同一段裡相鄰兩筆）
N["backfill_rate"] = A["backfill_rate"]
r200 = []
for a, b in zip(mon, mon[1:]):
    if a["segment"] == b["segment"] and a.get("time_scale") == 200 and b.get("time_scale") == 200 and not a.get("backfill_active"):
        dt = b["t"] - a["t"]
        if dt > 0:
            r200.append(((P(b["clock"]) - P(a["clock"])).total_seconds()) / dt)
N["scale200_rate"] = {"median": round(statistics.median(r200), 1), "min": round(min(r200), 1), "max": round(max(r200), 1), "n": len(r200)} if r200 else None

# 資源
N["rss_mb"] = A["rss_mb"]
N["rss_max"] = max(v[2] for v in A["rss_mb"].values())
N["db_mb_max"] = A["db_mb_max"]
N["wal_mb_max"] = A["wal_mb_max"]
N["wal_mb_last"] = A["wal_mb_last"]
N["archive_mb_last"] = A["archive_mb_last"]
N["archive_days"] = A["archive_days"]
# 資料庫大小隨時間：每 24 模擬小時取一筆
by_day = {}
for m in mon:
    d = int(m["h"] // 24)
    by_day[d] = round(m.get("db_mb", 0))
N["db_mb_by_day"] = by_day
N["table_mb"] = A.get("table_mb")
N["page"] = A.get("page")
N["hot_store"] = A["hot_store"]
N["snapshots"] = A["snapshots"]
N["aggregates"] = A["aggregates"]

# 事件、工單
for k in ("plc_kinds", "trip_codes", "alarm_codes", "duplicate_events", "state_changes", "flapping_turbines",
          "farm_event_list", "farm_event_records", "grid_trips_outside_events", "grid_trips_while_not_connected",
          "work_orders", "work_orders_created_backwards", "briefings", "availability", "unplanned_by_turbine_h",
          "retrip_after_finish", "work_orders_by_turbine", "logs", "quick_check", "assistant"):
    N[k] = A.get(k)
fr = A["fault_records"]
N["faults"] = {"n": len(fr), "tripped": sum(1 for r in fr if r["trip_ts"]),
               "cleared_by_work_order": sum(1 for r in fr if (r["cleared_by"] or "").startswith("work_order")),
               "open": sum(1 for r in fr if not r["cleared_ts"]),
               "scenarios": sorted({r["scenario_id"] for r in fr})}
N["grid_events"] = [{"kind": g["kind"], "start": g["start"], "duration_s": g["duration_s"],
                     "tripped": {t: i["trip"] for t, i in g["turbines"].items() if i["trip"]},
                     "back_min": sorted({i.get("back_to_production_min") for i in g["turbines"].values() if i["trip"]} - {None})}
                    for g in A["grid_events"]]
N["notes"] = [l for l in phases if "NOTE" in l or "unplanned" in l]
# 助理的連線失敗：結束之前的（重新開機的那幾秒）與結束之後的（伺服器已經停了、助理還沒收到 STOP）
ended = st.get("ended_real")
errs = [json.loads(l) for l in open(LR / "assist_errors.jsonl")]
N["assistant_errors"] = {"before_end": sum(1 for e in errs if ended is None or e["t"] <= ended),
                         "after_end": sum(1 for e in errs if ended is not None and e["t"] > ended)}
json.dump(N, open(sys.argv[3], "w"), ensure_ascii=False, indent=1, default=str)
for k, v in N.items():
    s = json.dumps(v, ensure_ascii=False, default=str)
    print(f"{k}: {s[:600]}")
