"""用外部 API 金鑰扮演 RAG 助理：輪詢事件、工單、準備卡。"""
import json, os, time, urllib.error
from common import *

out = {n: open(LR / f"assist_{n}.jsonl", "a") for n in ("events", "work_orders", "briefings", "errors")}
CUR = LR / "assist_cursor.json"
st0 = json.loads(CUR.read_text()) if CUR.exists() else {}
ev_cursor, wo_cursor = st0.get("ev", 0), st0.get("wo")
seen_cards = {json.loads(l).get("business_key") for l in open(LR / "assist_briefings.jsonl")} if (LR / "assist_briefings.jsonl").exists() else set()
while not (LR / "STOP").exists():
    key = load_state().get("api_key")
    if not key:
        time.sleep(5); continue
    try:
        while True:
            r = http("GET", f"/api/ext/v1/events?after={ev_cursor}&limit=500", key=key)
            for e in r["events"]:
                out["events"].write(json.dumps(e) + "\n")
            ev_cursor = r["next_cursor"]
            if not r["has_more"]:
                break
        while True:
            q = f"/api/ext/v1/work-orders?limit=100" + (f"&after={wo_cursor}" if wo_cursor else "")
            r = http("GET", q, key=key)
            for w in r["work_orders"]:
                out["work_orders"].write(json.dumps(w) + "\n")
            if r["next_cursor"]:
                wo_cursor = r["next_cursor"]
            if not r["has_more"]:
                break
        open_wos = http("GET", "/api/ext/v1/work-orders?limit=200&open_only=true", key=key)["work_orders"]
        for w in open_wos:
            bk = w.get("business_key")
            if w.get("has_briefing") and bk not in seen_cards:
                card = http("GET", f"/api/ext/v1/work-orders/{bk}/briefing", key=key)
                out["briefings"].write(json.dumps(card) + "\n"); seen_cards.add(bk)
    except Exception as e:
        out["errors"].write(json.dumps({"t": time.time(), "err": repr(e)[:300]}) + "\n")
    for f in out.values():
        f.flush()
    tmp = CUR.with_suffix(".tmp"); tmp.write_text(json.dumps({"ev": ev_cursor, "wo": wo_cursor})); os.replace(tmp, CUR)
    time.sleep(5)
