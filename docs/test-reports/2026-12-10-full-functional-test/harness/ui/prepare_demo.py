"""還原測試的檢查＋示範前置：等伺服器起來、核對還原出來的內容、把時間倍率調回 1、建示範帳號、挑示範機組。
python prepare_demo.py  → 寫 restore_check.json"""
import json, os, sqlite3, subprocess, sys, time, urllib.request
from pathlib import Path
S = Path("/tmp/claude-0/s/495216176644/scratchpad"); D = S / "full2/demo"; BASE = "http://127.0.0.1:8205"
ENV = dict(l.split("=", 1) for l in (D / "env.txt").read_text().splitlines() if "=" in l)

def call(method, path, body=None, tok=None, key=None):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    if key: h["X-API-Key"] = key
    req = urllib.request.Request(BASE + path, method=method, headers=h, data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        try: return e.code, json.loads(t)
        except Exception: return e.code, t

t0 = time.time()
while True:
    try:
        st, h = call("GET", "/api/health"); 
        if st == 200: break
    except Exception: pass
    if time.time() - t0 > 180: sys.exit("server did not come up")
    time.sleep(1)
R = {"up_seconds": round(time.time() - t0, 1), "health": h}
st, lg = call("POST", "/api/auth/login", {"username": "admin", "password": os.environ["DEMO_ADMIN_PW"]}); tok = lg["access_token"]
R["login_status"] = st
st, sim = call("GET", "/api/config/simulation/time-scale", tok=tok); R["simulation"] = sim
st, bf = call("GET", "/api/operations/backfill", tok=tok); R["backfill"] = bf
ts = (sim or {}).get("time_scale")
if ts and float(ts) != 1.0 and not (bf or {}).get("active"):
    R["time_scale_reset"] = call("POST", "/api/config/simulation/time-scale", {"time_scale": 1.0}, tok=tok)
farm = h.get("activeFarmId"); R["farm"] = farm
st, wos = call("GET", f"/api/workflow/work-orders?farm_id={farm}&limit=200", tok=tok)
items = wos.get("items", []) if isinstance(wos, dict) else []
R["work_orders"] = {"n": len(items), "by_status": {}}
for w in items: R["work_orders"]["by_status"][w["status"]] = R["work_orders"]["by_status"].get(w["status"], 0) + 1
st, trs = call("GET", "/api/turbines", tok=tok); trs = trs if isinstance(trs, list) else trs.get("turbines", [])
R["turbines"] = [{k: t.get(k) for k in ("turbineId", "status", "powerOutput", "windSpeed")} for t in trs]
st, av = call("GET", "/api/operations/availability", tok=tok); R["availability_status"] = st
st, fin = call("GET", "/api/operations/finance", tok=tok); R["finance"] = {k: fin.get(k) for k in ("start", "end")} if isinstance(fin, dict) else fin
st, fr = call("GET", "/api/operations/fault-records?limit=500", tok=tok); R["fault_records"] = len(next((v for v in fr.values() if isinstance(v, list)), [])) if isinstance(fr, dict) else len(fr)
for name in ("crew", "fault-generator", "inspection-plan", "farm-events", "alarm-orders"):
    st, c = call("GET", f"/api/operations/{name}", tok=tok); R["cfg_" + name] = (c.get("config") or c).get("enabled") if isinstance(c, dict) else c
# 資料庫裡的東西
db = sqlite3.connect(f"file:{ENV['FARM_DATA_DIR']}/farms/{farm}/wind_farm.db?mode=ro", uri=True)
R["db"] = {"turbine_data": db.execute("select count(*), min(timestamp), max(timestamp) from turbine_data where turbine_id='WT001'").fetchone(),
           "events": db.execute("select count(*) from history_events").fetchone()[0],
           "briefings": db.execute("select count(*) from briefing_cards").fetchone()[0]}
arch = Path(ENV["FARM_DATA_DIR"]) / "farms" / farm / "live_archive"
R["archive_files"] = sorted(p.name for p in arch.rglob("*.parquet"))  # 日檔在 live_archive/raw/
# 示範帳號
out = subprocess.run([sys.executable, "tools/manage_users.py", "list"], cwd="/workspace/windMindOM", env={**os.environ, **ENV}, capture_output=True, text=True).stdout
R["users_before"] = out.strip().splitlines()
for u, name, role, pw in (("wang", "王組長", "leader", os.environ["DEMO_LEADER_PW"]), ("chen", "陳工程師", "employee", os.environ["DEMO_ENGINEER_PW"])):
    if u not in out:
        r = subprocess.run([sys.executable, "tools/manage_users.py", "create", u, "--name", name, "--role", role, "--password-stdin"],
                           cwd="/workspace/windMindOM", env={**os.environ, **ENV}, input=pw + "\n", capture_output=True, text=True)
        R.setdefault("created", []).append([u, r.returncode, (r.stdout + r.stderr).strip()[-200:]])
# 挑示範機組：發電中、沒有未結案工單、沒有作用中的故障
open_t = {w["turbine_id"] for w in items if w["status"] not in ("closed", "cancelled")}
st, af = call("GET", "/api/faults/active", tok=tok); faulty = {f["turbine_id"] for f in (af or [])}
cands = [t for t in trs if t["status"] in ("OPERATING", "RUNNING", "NORMAL", "PRODUCING") or (t.get("powerOutput") or 0) > 0.2]
cands = [t for t in cands if t["turbineId"] not in open_t and t["turbineId"] not in faulty]
cands.sort(key=lambda t: -(t.get("powerOutput") or 0))
R["open_turbines"] = sorted(open_t); R["faulty_turbines"] = sorted(faulty)
R["demo_turbine"] = cands[0]["turbineId"] if cands else None
json.dump(R, open(D / "restore_check.json", "w"), indent=1, ensure_ascii=False, default=str)
print(json.dumps({k: R[k] for k in ("up_seconds", "farm", "simulation", "backfill", "work_orders", "db", "archive_files", "users_before", "created", "open_turbines", "faulty_turbines", "demo_turbine") if k in R}, ensure_ascii=False, default=str)[:3000])
