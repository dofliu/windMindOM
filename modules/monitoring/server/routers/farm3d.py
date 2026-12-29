"""3D 入口的後端：提供匯入好的 3D 頁、給 3D 用的即時資料（WMOM-20261229-01，DEC-20261229-01）。

- ``GET  /api/farm3d/status``：頁面匯入了沒有、它的場址和目前的風場對不對得上。
- ``GET  /api/farm3d/live``：每台機組現在的樣子（風、轉速、葉片角、機艙方向、畫面上的狀態、成立中的警報碼）。
- ``POST /farm3d/pass``：用登入的 token 換一張看頁面檔案的通行證（cookie）——內嵌框載入檔案時帶不了
  Authorization 標頭。3D 頁拿不到登入的 token。
- ``GET  /farm3d/{檔案}``：頁面的檔案，只有 ``page.json`` 列出來的。要和前端在同一個網址（同一個來源），前端
  才能操作內嵌框裡的頁面。

**狀態只用 PLC 看得到的東西決定**（:func:`scene_state`），每個角色看到的都一樣：不看讀值的 ``status`` 與
``activeFaults``（那兩個帶著故障情境的答案），所以同一個警報碼不管是真的故障還是干擾，畫面上長得一樣。
"""

from __future__ import annotations

import secrets
import threading
import time
from typing import Collection, Dict, List, Mapping, Optional, TYPE_CHECKING

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse

from modules.auth.dependencies import is_auth_enforced, require_authenticated
from server.farm3d_page import PAGE_NAME, Farm3DPage, load_page
from server.farm_layout import parse_layout, same_layout
from server.input_checks import InputError
from server.scenario_pack import JsonValue, stop_reason
from shared.alarm_codes import find_alarm
from simulator.time_utils import iso_utc, site_timezone, to_site_naive

if TYPE_CHECKING:
    from server.data_broker import DataBroker
    from server.models import TurbineReading

router = APIRouter(tags=["farm3d"])

PASS_COOKIE = "wmom_farm3d"
PASS_TTL_S = 3600          # 前端每次載入 3D 頁都換一張新的；一小時夠載完，也夠之後再抓資料檔
_MAX_PASSES = 1000

# 頁面不連外網、不能被別的網站嵌進去；程式與樣式寫在頁面裡（inline），流場計算用 blob 的 worker
_PAGE_POLICY = ("default-src 'self'; script-src 'self' 'unsafe-inline' blob:; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: blob:; media-src 'self' data: blob:; font-src 'self' data:; "
                "connect-src 'self' data: blob:; worker-src 'self' blob:; object-src 'none'; base-uri 'none'; "
                "form-action 'none'; frame-ancestors 'self'")
_MEDIA_TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                ".json": "application/json", ".txt": "text/plain; charset=utf-8", ".png": "image/png",
                ".jpg": "image/jpeg", ".webp": "image/webp"}

# 電網造成的跳機碼：低電壓 481 / 482、過電壓 475 / 476、頻率 489；21（變頻器要求跳機）會跟著別的碼一起出現，
# 單獨看不出是哪一邊的問題
_GRID_CODES = frozenset({475, 476, 481, 482, 489})
_CONVERTER_REQUEST = 21
_RESTART_BLOCKED = 39
_PRODUCING = 6
_STOPPED = frozenset({1, 7, 9})     # SHUTDOWN、緊急停機、正常停機；其他（2–5）是待機或起動中

_passes: Dict[str, float] = {}
_passes_lock = threading.Lock()


def get_broker() -> "DataBroker":
    """Return the shared DataBroker instance from the main app module."""
    from server.app import broker
    return broker


# ── 通行證 ────────────────────────────────────────────────────────────────────


def _issue_pass() -> str:
    """發一張通行證（只存在這個伺服器的記憶體裡，重啟就要重新換）。"""
    now = time.monotonic()
    token = secrets.token_urlsafe(32)
    with _passes_lock:
        for old in [key for key, until in _passes.items() if until <= now]:
            del _passes[old]
        while len(_passes) >= _MAX_PASSES:
            del _passes[next(iter(_passes))]   # 最早發的先失效
        _passes[token] = now + PASS_TTL_S
    return token


def _pass_is_valid(token: Optional[str]) -> bool:
    """這張通行證還能不能用。"""
    if not token:
        return False
    with _passes_lock:
        until = _passes.get(token)
    return until is not None and until > time.monotonic()


@router.post("/farm3d/pass", status_code=204, dependencies=[Depends(require_authenticated())])
def farm3d_pass(request: Request) -> Response:
    """換一張看 3D 頁檔案的通行證（不強制登入的伺服器不需要，照樣回 204）。"""
    response = Response(status_code=204)
    if is_auth_enforced():
        response.set_cookie(PASS_COOKIE, _issue_pass(), max_age=PASS_TTL_S, path="/farm3d", httponly=True,
                            samesite="strict", secure=request.url.scheme == "https")
    return response


@router.get("/farm3d/{name:path}")
def farm3d_file(name: str, request: Request) -> Response:
    """3D 頁的一個檔案。強制登入時要有通行證；沒有匯入、或不在 ``page.json`` 裡的檔案回 404。"""
    if is_auth_enforced() and not _pass_is_valid(request.cookies.get(PASS_COOKIE)):
        raise HTTPException(401, "需要登入（3D 頁的通行證沒有或過期了，請重新整理）")
    page = load_page()
    digest = page.files.get(name) if page is not None else None
    if page is None or digest is None:
        raise HTTPException(404, "Not Found")
    path = page.directory / name
    headers = {"ETag": f'"{digest}"', "Cache-Control": "private, no-cache", "X-Content-Type-Options": "nosniff"}
    if name == PAGE_NAME:
        headers["Content-Security-Policy"] = _PAGE_POLICY
    if request.headers.get("if-none-match") == headers["ETag"]:
        return Response(status_code=304, headers=headers)
    return FileResponse(path, media_type=_MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream"),
                        headers=headers)


# ── 狀態 ──────────────────────────────────────────────────────────────────────


def _farm_is_the_site(broker: "DataBroker", page: Farm3DPage) -> bool:
    """目前風場的座標是不是 3D 頁的那個場址。"""
    try:
        site = parse_layout({"positions": [{"lat": lat, "lon": lon} for lat, lon in page.positions]})
    except InputError:
        return False
    return same_layout(site, broker.active_farm_layout())


@router.get("/api/farm3d/status", dependencies=[Depends(require_authenticated())])
def farm3d_status() -> Dict[str, JsonValue]:
    """3D 頁匯入了沒有、場址和目前的風場對不對得上。

    Returns:
        ``imported``（有匯入）、``outdated``（要用新版的匯入工具再匯入一次）、``imported_at``、``site_pack``（場址資料的
        檔名）、``turbine_count``、``positions``（場址座標，建立風場用）、``farm_matches``。
    """
    page = load_page()
    if page is None:
        return {"imported": False, "outdated": False, "imported_at": None, "site_pack": None, "turbine_count": 0,
                "positions": [], "farm_matches": False}
    return {"imported": True, "outdated": page.outdated, "imported_at": page.imported_at,
            "site_pack": page.site_pack, "turbine_count": len(page.positions),
            "positions": [{"lat": lat, "lon": lon} for lat, lon in page.positions],
            "farm_matches": _farm_is_the_site(get_broker(), page)}


def scene_state(tur_state: int, in_service: bool, reason: Optional[str], trips: Collection[int],
                alarms: Collection[int]) -> str:
    """一台機組在 3D 畫面上的狀態，只由 PLC 看得到的東西決定。

    Args:
        tur_state: 運轉狀態碼（``WTUR_TurSt``）。
        in_service: 維修模式（``WSRV_SrvOn``）。
        reason: PLC 看得到的停機類別（``scenario_pack.stop_reason``）；不知道是 None。
        trips: 鎖存中的跳機碼（T1、T2）。
        alarms: 成立中的警報碼（A）。

    Returns:
        ``run`` 發電中、``alarm`` 發電中但有警報、``service`` 維修中、``trip`` 故障停機、``grid`` 電網造成的停機、
        ``storm`` 強風停機、``operator`` 操作員停機、``wait`` 等風或起動中。
    """
    if in_service:
        return "service"
    if tur_state == _PRODUCING:
        return "alarm" if alarms else "run"
    own = [code for code in trips if code not in _GRID_CODES and code != _CONVERTER_REQUEST]
    if own or _RESTART_BLOCKED in alarms:
        return "trip"
    if any(code in _GRID_CODES for code in trips):
        return "grid"
    stopped = tur_state in _STOPPED
    if stopped and reason == "grid":
        return "grid"
    if trips or (stopped and reason in ("plc_trip", "overspeed")):
        return "trip"
    if stopped and reason == "high_wind":
        return "storm"
    if stopped and reason == "operator":
        return "operator"
    return "wait"


def _codes(level: str, codes: Collection[int]) -> List[JsonValue]:
    """事件碼 → 畫面上用的 ``{code, level, text}``（文字是警報目錄的原文）。"""
    out: List[JsonValue] = []
    for code in codes:
        alarm = find_alarm(code)
        out.append({"code": code, "level": level, "text": alarm.text if alarm is not None else None})
    return out


def _turbine_view(reading: "TurbineReading", lists: Mapping[str, List[int]],
                  cause: Optional[str]) -> Dict[str, JsonValue]:
    """一台機組給 3D 畫面的資料。"""
    alarms, trip1, trip2 = (list(lists.get(level, [])) for level in ("A", "T1", "T2"))
    service = bool((reading.scadaTags or {}).get("WSRV_SrvOn"))
    direction, error = reading.windDirection, reading.yawError
    return {
        "turbine_id": reading.turbineId,
        "state": scene_state(reading.turState, service, stop_reason(cause), [*trip1, *trip2], alarms),
        "wind_m_s": reading.windSpeed,
        "wind_from_deg": direction,
        "power_mw": reading.powerOutput,
        "rotor_rpm": reading.rotorSpeed,
        "pitch_deg": reading.bladeAngle,
        # 風向標量的是風和機艙的夾角（風向 − 機艙方向）
        "heading_deg": None if direction is None or error is None else round((direction - error) % 360.0, 2),
        "codes": [*_codes("T2", trip2), *_codes("T1", trip1), *_codes("A", alarms)],
    }


@router.get("/api/farm3d/live", dependencies=[Depends(require_authenticated())])
def farm3d_live() -> Dict[str, JsonValue]:
    """3D 畫面要的即時資料：風場時刻與每台機組現在的樣子。

    即時模擬與實際資料（OPC）都給；事件碼只有即時模擬有。``live`` 是 false 時（還沒選來源、正在產生情境、
    只調閱情境）``turbines`` 是空的——畫面不能把別的東西當成現在的風場。

    Returns:
        ``live``、``source``（``simulation`` / ``live``）、``farm_id``、``time``（UTC）、``local_time``（風場當地時刻，
        沒有時區）、``turbines``。
    """
    broker = get_broker()
    empty: Dict[str, JsonValue] = {"live": False, "source": None, "farm_id": broker.active_farm_id, "time": None,
                                   "local_time": None, "turbines": []}
    kind = broker.source_kind
    if not (kind == "live" or (kind == "simulation" and broker.live_clock() is not None)):
        return empty
    readings = broker.get_all_turbines()
    if not readings:
        return empty
    simulator = broker.simulator if kind == "simulation" else None
    models = dict(simulator.turbines) if simulator is not None else {}
    turbines: List[JsonValue] = []
    for reading in readings:
        model = models.get(reading.turbineId)
        # 模擬執行緒同時在改清單；snapshot 只複製三個 list
        lists = model.plc.active_lists.snapshot() if model is not None else {}
        cause = model.get_control_status()["shutdown_cause"] if model is not None else None
        turbines.append(_turbine_view(reading, lists, cause))
    moment = max(reading.timestamp for reading in readings)
    local = to_site_naive(moment, site_timezone(broker.active_farm_timezone()))
    return {"live": True, "source": kind, "farm_id": broker.active_farm_id, "time": iso_utc(moment),
            "local_time": local.isoformat(timespec="seconds"), "turbines": turbines}
