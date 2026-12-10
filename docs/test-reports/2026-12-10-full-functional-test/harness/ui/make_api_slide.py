"""示範影片「對外 API」那一頁用的真實輸出：在示範伺服器建一把 API 金鑰、實際呼叫三個端點。
python make_api_slide.py <WT0xx> → api_slide.json（[{cmd, out}]）、ext_samples.json（完整回應）"""
import json, os, sys, urllib.request
from pathlib import Path
D = Path("/tmp/claude-0/s/495216176644/scratchpad/full2/demo"); BASE = "http://127.0.0.1:8205"; TID = sys.argv[1]
def call(method, path, body=None, tok=None, key=None):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    if key: h["X-API-Key"] = key
    req = urllib.request.Request(BASE + path, method=method, headers=h, data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())
tok = call("POST", "/api/auth/login", {"username": "admin", "password": os.environ["DEMO_ADMIN_PW"]})["access_token"]
kf = D / "ext_key.txt"
if not kf.exists():
    k = call("POST", "/api/auth/api-keys", {"name": "demo-rag-assistant"}, tok=tok)
    kf.write_text(k.get("key") or k.get("api_key") or json.dumps(k))
key = kf.read_text().strip()
full = {}
full["status"] = call("GET", "/api/ext/v1/status", key=key)
ev = call("GET", f"/api/ext/v1/events?turbine_id={TID}&limit=500", key=key); full["events"] = ev
wo = call("GET", f"/api/ext/v1/work-orders?turbine_id={TID}&limit=100", key=key); full["work_orders"] = wo
evs = ev.get("events") or ev.get("items") or []
wos = wo.get("work_orders") or wo.get("items") or []
last_trip = [e for e in evs if e.get("alarm_code") == 229 and e.get("event_type") == "trip"][-1:] or evs[-1:]
last_wo = wos[-1:]
if last_wo:
    try: full["briefing"] = call("GET", f"/api/ext/v1/work-orders/{last_wo[0]['business_key']}/briefing", key=key)
    except Exception as e: full["briefing"] = repr(e)
short = lambda o, n=330: (lambda s: s if len(s) <= n else s[:n] + " …")(json.dumps(o, ensure_ascii=False))
api = [{"cmd": "/api/ext/v1/status", "out": short(full["status"], 300)},
       {"cmd": f"/api/ext/v1/events?turbine_id={TID}", "out": short(last_trip[0] if last_trip else evs, 330)},
       {"cmd": f"/api/ext/v1/work-orders?turbine_id={TID}", "out": short(last_wo[0] if last_wo else wos, 330)}]
json.dump(api, open(D / "api_slide.json", "w"), ensure_ascii=False, indent=1)
json.dump(full, open(D / "ext_samples.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(api, ensure_ascii=False, indent=1))
