"""長跑測試（第二輪，2026-12-10）共用：路徑、HTTP、登入。"""
import json, os, time, urllib.request, urllib.error
from pathlib import Path

LR = Path(__file__).resolve().parent
REPO = Path("/workspace/windMindOM")
DATA = LR / "data"
PORT = 8199
BASE = f"http://127.0.0.1:{PORT}"
ADMIN = ("admin", os.environ["DEMO_ADMIN_PW"])
STATE = LR / "state.json"

# 照 deploys/long_term.env.example：正式模式、強制登入、自動啟動、續跑、同一個服務提供前端
ENV = {
    "BACKEND_PORT": str(PORT), "BACKEND_HOST": "127.0.0.1", "MODBUS_PORT": "5099",
    "FARM_DATA_DIR": str(DATA), "DB_PATH": str(DATA / "wind_farm_data.db"),
    "WMOM_AUTH_DB_URL": f"sqlite:///{DATA / 'wmom_auth.db'}",
    "WMOM_FRONTEND_DIST": "frontend/dist",
    "WMOM_DEV_MODE": "false", "WMOM_AUTH_ENFORCE": "true",
    "WMOM_JWT_SECRET": os.environ["DEMO_JWT_SECRET"],
    "WMOM_ADMIN_USER": ADMIN[0], "WMOM_ADMIN_PASSWORD": ADMIN[1],
    "WMOM_AUTOSTART_SOURCE": "simulation", "WMOM_LIVE_RESUME": "true",
    "WMOM_BACKFILL_DAYS": "8",
    "WMOM_RAW_RETENTION_DAYS": "183", "WMOM_RAW_HOT_DAYS": "3",
    "WMOM_FAULT_GENERATOR": "true", "WMOM_FARM_EVENTS": "true",
    "WMOM_CREW": "true", "WMOM_INSPECTION_PLAN": "true",
    "PYTHONUNBUFFERED": "1",
}

_token = {"t": None, "at": 0.0}


def http(method, path, body=None, token=None, key=None, timeout=30):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    if key:
        req.add_header("X-API-Key", key)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        return json.loads(raw) if raw else None


def token(force=False):
    if force or _token["t"] is None or time.time() - _token["at"] > 600:
        r = http("POST", "/api/auth/login", {"username": ADMIN[0], "password": ADMIN[1]})
        _token["t"], _token["at"] = r["access_token"], time.time()
    return _token["t"]


def admin(method, path, body=None, timeout=30):
    try:
        return http(method, path, body, token=token(), timeout=timeout)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return http(method, path, body, token=token(force=True), timeout=timeout)
        raise


def load_state():
    for _ in range(50):
        try:
            return json.loads(STATE.read_text()) if STATE.exists() else {}
        except json.JSONDecodeError:
            time.sleep(0.1)
    raise RuntimeError("state.json unreadable")


def save_state(**kw):
    s = load_state(); s.update(kw)
    tmp = STATE.with_name(f"state.{os.getpid()}.tmp"); tmp.write_text(json.dumps(s, indent=1)); os.replace(tmp, STATE)


def farm_clock():
    """風場時鐘（自動定檢計畫的端點會回 clock）。"""
    return admin("GET", "/api/operations/inspection-plan").get("clock")
