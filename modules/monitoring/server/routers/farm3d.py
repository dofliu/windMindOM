"""3D 入口的後端：提供匯入好的 3D 頁、給 3D 用的即時資料（WMOM-20261229-01，DEC-20261229-01）。

- ``GET  /api/farm3d/status``：頁面匯入了沒有、它的場址和目前的風場對不對得上。
- ``GET  /api/farm3d/live``：每台機組現在的樣子（風、轉速、葉片角、機艙方向、畫面上的狀態、成立中的警報碼）。
- ``POST /farm3d/pass``：用登入的 token 換一張看頁面檔案的通行證（cookie）——內嵌框載入檔案時帶不了
  Authorization 標頭。通行證跟著那次登入：帳號停用、重設密碼、登入到期之後就不能用。
- ``GET  /farm3d/{檔案}``：頁面的檔案，只有 ``page.json`` 列出來的。要和前端在同一個網址（同一個來源），前端
  才能操作內嵌框裡的頁面。

**狀態只用 PLC 看得到的東西決定**（:func:`scene_state`），每個角色看到的都一樣：不看讀值的 ``status`` 與
``activeFaults``（那兩個帶著故障情境的答案），所以同一個警報碼不管是真的故障還是干擾，畫面上長得一樣。
"""

from __future__ import annotations

import secrets
import threading
import time
from typing import Collection, Dict, List, Mapping, Optional, Tuple, TYPE_CHECKING

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse

from modules.auth.accounts import AccountError, AccountUnavailable, check_token_payload
from modules.auth.dependencies import is_auth_enforced, require_authenticated
from modules.auth.tokens import TokenError, decode_access_token
from server.farm3d_page import PAGE_NAME, Farm3DPage, load_page
from server.farm_layout import SAME_PLACE_M, FarmLayout, parse_layout, positions_record, same_layout
from server.input_checks import InputError
from server.scenario_pack import JsonValue, stop_reason
from shared.alarm_codes import find_alarm
from simulator.time_utils import iso_utc, site_timezone, to_site_naive

if TYPE_CHECKING:
    from server.data_broker import DataBroker
    from server.models import TurbineReading
    from simulator.physics.turbine_physics import TurbinePhysicsModel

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
_SHUTDOWN = 1
_STOPPED = frozenset({1, 7, 9})     # SHUTDOWN、緊急停機、正常停機；其他（2–5）是待機或起動中

_passes: Dict[str, Tuple[float, Optional[str]]] = {}   # 通行證 → (到期, 換它的登入 token)
_passes_lock = threading.Lock()


def get_broker() -> "DataBroker":
    """Return the shared DataBroker instance from the main app module."""
    from server.app import broker
    return broker


# ── 通行證 ────────────────────────────────────────────────────────────────────


def _issue_pass(login: Optional[str] = None) -> str:
    """發一張通行證（只存在這個伺服器的記憶體裡，重啟就要重新換）。

    Args:
        login: 換這張通行證的登入 token；開發模式沒有 token 時是 None。

    Returns:
        通行證。
    """
    now = time.monotonic()
    token = secrets.token_urlsafe(32)
    with _passes_lock:
        for old in [key for key, (until, _) in _passes.items() if until <= now]:
            del _passes[old]
        while len(_passes) >= _MAX_PASSES:
            del _passes[next(iter(_passes))]   # 最早發的先失效
        _passes[token] = (now + PASS_TTL_S, login)
    return token


def _pass_is_valid(token: Optional[str]) -> bool:
    """這張通行證還能不能用：沒過期，而且換它的那次登入還有效（和其他端點驗 token 同一套檢查）。

    Raises:
        HTTPException: 503，帳號資料庫讀不到。
    """
    if not token:
        return False
    with _passes_lock:
        until, login = _passes.get(token, (0.0, None))
    if until <= time.monotonic():
        return False
    if login is None:
        return True
    try:
        check_token_payload(decode_access_token(login))
    except (TokenError, AccountError):
        return False
    except AccountUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    return True


@router.post("/farm3d/pass", status_code=204, dependencies=[Depends(require_authenticated())])
def farm3d_pass(request: Request) -> Response:
    """換一張看 3D 頁檔案的通行證（不強制登入的伺服器不需要，照樣回 204）。"""
    response = Response(status_code=204)
    if is_auth_enforced():
        scheme, _, login = request.headers.get("authorization", "").partition(" ")
        given = _issue_pass(login.strip() if scheme.lower() == "bearer" and login else None)
        response.set_cookie(PASS_COOKIE, given, max_age=PASS_TTL_S, path="/farm3d", httponly=True,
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


def _site_layout(page: Optional[Farm3DPage]) -> Optional[FarmLayout]:
    """3D 頁場址的排列；沒有匯入、或座標不能用時是 None。"""
    if page is None:
        return None
    try:
        return parse_layout({"positions": [{"lat": lat, "lon": lon} for lat, lon in page.positions]})
    except InputError:
        return None


def _farm_is_the_site(broker: "DataBroker", page: Optional[Farm3DPage]) -> bool:
    """目前風場的座標是不是 3D 頁的那個場址（沒有匯入 3D 頁時不是）。"""
    return same_layout(_site_layout(page), broker.active_farm_layout())


@router.get("/api/farm3d/status", dependencies=[Depends(require_authenticated())])
def farm3d_status() -> Dict[str, JsonValue]:
    """3D 頁匯入了沒有、場址和目前的風場對不對得上。

    Returns:
        ``imported``（有匯入）、``outdated``（要用新版的匯入工具再匯入一次）、``imported_at``、``site_pack``（場址資料的
        檔名）、``turbine_count``、``positions``（場址座標，建立風場用）、``positions_m``（同一批座標換成公尺）與
        ``same_place_m``（差多少以內算同一個位置）——前端用來判斷研究台的一次計算是不是這個場址，和
        ``same_layout`` 同一個規則、``farm_matches``。
    """
    page = load_page()
    if page is None:
        return {"imported": False, "outdated": False, "imported_at": None, "site_pack": None, "turbine_count": 0,
                "positions": [], "positions_m": [], "same_place_m": SAME_PLACE_M, "farm_matches": False}
    site = _site_layout(page)
    return {"imported": True, "outdated": page.outdated, "imported_at": page.imported_at,
            "site_pack": page.site_pack, "turbine_count": len(page.positions),
            "positions": [{"lat": lat, "lon": lon} for lat, lon in page.positions],
            "positions_m": (positions_record(site.positions) or []) if site is not None else [],
            "same_place_m": SAME_PLACE_M,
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


def _stop_reason_now(model: "TurbinePhysicsModel", trips: Collection[int]) -> Optional[str]:
    """機組現在停著的原因；已經停好、原因也過去了就是 None。

    機組回報的是**最近一次**停機的原因，停好之後一直留著：強風過後接著沒有風，機組還停在 SHUTDOWN，原因仍是
    強風。所以停好的機組要那個原因現在還成立才算，不然就是在等風。

    Args:
        model: 機組。
        trips: 鎖存中的跳機碼。

    Returns:
        PLC 看得到的停機類別（``scenario_pack.stop_reason``），或 None。
    """
    control = model.get_control_status()
    reason = stop_reason(control["shutdown_cause"])
    if control["tur_state"] != _SHUTDOWN or trips:
        return reason
    holds = {
        "high_wind": model._storm_stop,        # 控制器的旗標：10 分鐘平均降到回切風速以下才放掉
        "grid": model.relays.grid_abnormal,
        "operator": control["operator_stop"],
    }
    return reason if reason is not None and holds.get(reason, False) else None


def _turbine_view(reading: "TurbineReading", lists: Mapping[str, List[int]],
                  model: Optional["TurbinePhysicsModel"]) -> Dict[str, JsonValue]:
    """一台機組給 3D 畫面的資料。"""
    alarms, trip1, trip2 = (list(lists.get(level, [])) for level in ("A", "T1", "T2"))
    service = bool((reading.scadaTags or {}).get("WSRV_SrvOn"))
    reason = _stop_reason_now(model, [*trip1, *trip2]) if model is not None else None
    direction, error = reading.windDirection, reading.yawError
    return {
        "turbine_id": reading.turbineId,
        "state": scene_state(reading.turState, service, reason, [*trip1, *trip2], alarms),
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

    只有即時模擬在跑時才有。``live`` 是 false 時（還沒選來源、正在產生情境、只調閱情境、接實際的 PLC——那條路
    還沒有現在的讀值）``turbines`` 是空的——畫面不能把別的東西當成現在的風場。

    Returns:
        ``live``、``source``（``simulation``）、``farm_id``、``farm_matches``（這座風場就在 3D 頁的場址）、
        ``time``（UTC）、``local_time``（風場當地時刻，沒有時區）、``turbines``。
    """
    broker = get_broker()
    farm_id, simulator = broker.active_farm_id, broker.simulator
    # 和讀值一起給：切換風場時，畫面才不會把別座風場的資料畫在這個場址上
    matches = _farm_is_the_site(broker, load_page())
    empty: Dict[str, JsonValue] = {"live": False, "source": None, "farm_id": farm_id, "farm_matches": matches,
                                   "time": None, "local_time": None, "turbines": []}

    def running() -> bool:
        return broker.source_kind == "simulation" and broker.live_clock() is not None

    if simulator is None or not running():
        return empty
    readings = broker.get_all_turbines()
    models = dict(simulator.turbines)
    turbines: List[JsonValue] = []
    for reading in readings:
        model = models.get(reading.turbineId)
        # 模擬執行緒同時在改清單；snapshot 只複製三個 list
        lists = model.plc.active_lists.snapshot() if model is not None else {}
        turbines.append(_turbine_view(reading, lists, model))
    if not readings or not running() or broker.simulator is not simulator or broker.active_farm_id != farm_id:
        return empty   # 讀到一半換了風場、或開始產生情境：這一次不算，下一次再讀
    moment = max(reading.timestamp for reading in readings)
    local = to_site_naive(moment, site_timezone(broker.active_farm_timezone()))
    return {"live": True, "source": "simulation", "farm_id": farm_id, "farm_matches": matches, "time": iso_utc(moment),
            "local_time": local.isoformat(timespec="seconds"), "turbines": turbines}
