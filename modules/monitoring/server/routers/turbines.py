import asyncio
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from modules.auth.dependencies import require_authenticated, require_role, resolve_actor_when_enforced
from modules.auth.roles import Role
from typing import Dict, Literal, Optional, List
from datetime import timedelta
from server.models import TurbineReading, FarmStatus
from server.answer_access import (
    hide_answers, sees_answers, visible_events, visible_history_rows, visible_tags)
from simulator.time_utils import iso_utc, utc_now

router = APIRouter(prefix="/api/turbines", tags=["turbines"])


def get_broker():
    """Return the shared DataBroker instance from the main app module."""
    from server.app import broker
    return broker


@router.get(
    "",
    response_model=List[TurbineReading],
    # WMOM-20260716-05h-2：監控檢視＝任何登入者。enforce=false 放行。
    dependencies=[Depends(require_authenticated())],
)
async def list_turbines(request: Request):
    """List all turbines with latest data.

    強制登入時答案只給主管與管理員（WMOM-20261210-02 / -16）：其他角色的 ``activeFaults`` 是 null、
    ``scadaTags`` 沒有模擬器內部量、疲勞損傷的欄位是 null（``answer_access.hide_answers``）。
    """
    turbines = get_broker().get_all_turbines()
    if sees_answers(resolve_actor_when_enforced(request)):
        return turbines
    return hide_answers(turbines)


@router.get(
    "/farm-status",
    response_model=FarmStatus,
    # WMOM-20260716-05h-2：監控檢視＝任何登入者。enforce=false 放行。
    dependencies=[Depends(require_authenticated())],
)
async def farm_status():
    """Get farm-level KPIs."""
    return get_broker().get_farm_status()


def trend_bucket_seconds(seconds: int, points: int) -> int:
    """長時間趨勢一個點代表幾秒：12 小時以內用 1 分鐘表（整數分鐘），更長的用 10 分鐘表（10 分鐘的整數倍）。

    Args:
        seconds: 時間範圍的秒數。
        points: 希望的點數。

    Returns:
        時段的秒數（點數不會超過 ``points``）。
    """
    unit = 60 if seconds <= 43200 else 600
    return max(unit, -(-seconds // (points * unit)) * unit)


@router.get(
    "/farm-trend",
    # WMOM-20260716-05h-2：監控檢視＝任何登入者。enforce=false 放行。
    dependencies=[Depends(require_authenticated())],
)
async def farm_trend(
    # 不認得的 range 回 422（WMOM-20261210-06：以前默默退回 5 分鐘）
    time_range: Literal["5m", "1h", "6h", "12h", "1d", "7d"] = Query(
        "5m", alias="range", description="Time range: 5m, 1h, 6h, 12h, 1d, 7d"),
    points: int = Query(150, ge=10, le=500, description="Target data points"),
):
    """Get farm-wide aggregated trend data (total power, avg wind speed).

    For short ranges (5m, 1h): uses in-memory simulator buffer.
    For longer ranges (6h, 12h, 1d, 7d): 讀 1 分鐘 / 10 分鐘彙整表（即時風場）；讀之前先把彙整補到現在，
    最新的一點只差還沒收齊的那個時段。
    """
    broker = get_broker()

    range_map = {"5m": 300, "1h": 3600, "6h": 21600, "12h": 43200, "1d": 86400, "7d": 604800}
    seconds = range_map[time_range]

    # Short ranges: use in-memory buffer (fast)
    if seconds <= 3600 and broker.simulator:
        all_ids = broker.turbine_ids
        if not all_ids:
            return {"range": time_range, "count": 0, "data": []}

        limit = min(seconds, 3600)
        ref_history = broker.simulator.get_history(all_ids[0], limit=limit)
        if not ref_history:
            return {"range": time_range, "count": 0, "data": []}

        # Gather all turbines' histories
        all_histories = {}
        for tid in all_ids:
            all_histories[tid] = broker.simulator.get_history(tid, limit=limit)

        # Build aggregated series with downsampling
        ref_len = len(ref_history)
        step = max(1, ref_len // points)
        series = []
        for i in range(0, ref_len, step):
            ts = ref_history[i].get("timestamp", "")
            total_power = 0.0
            total_wind = 0.0
            count = 0
            for tid in all_ids:
                h = all_histories.get(tid, [])
                if i < len(h):
                    scada = h[i].get("scada", {})
                    pw = scada.get("WTUR_TotPwrAt")
                    ws = scada.get("WMET_WSpeedNac")
                    if pw is not None:
                        total_power += pw / 1_000  # kW -> MW
                    if ws is not None:
                        total_wind += ws
                    count += 1
            series.append({
                "timestamp": ts,
                "totalPower": round(total_power, 2),
                "avgWindSpeed": round(total_wind / max(count, 1), 1),
            })

        return {"range": time_range, "count": len(series), "data": series}

    # 長時間範圍：讀彙整表（WMOM-20261203-01）。視窗依風場的資料時鐘，不看實際時間——回填、時間倍率、
    # 伺服器停過之後兩者對不上。每個點＝各機組在那個時段的平均功率相加
    farm_clock = getattr(broker, "farm_clock", lambda: None)()
    clock = farm_clock or utc_now()
    bucket_seconds = trend_bucket_seconds(seconds, points)
    storage = broker.storage

    def read() -> list:
        # 先把彙整補到現在（很便宜：每台機組只看上次之後的讀值）。maintenance 每分鐘才彙整一次，時間倍率大時
        # 一分鐘是好幾個模擬小時，不補的話圖的右邊會缺一段。補不成不影響讀已經有的
        try:
            storage.run_downsampling(farm_clock)
        except Exception as exc:  # noqa: BLE001
            print(f"[farm-trend] 彙整沒有補上：{exc!r}")
        # 起點往下對齊到時段的邊界：第一個點是完整的一段
        start = storage._bucket_floor(clock - timedelta(seconds=seconds), bucket_seconds)
        return storage.aggregate_trend(start, clock, bucket_seconds)

    rows = await asyncio.to_thread(read)
    series = [{"timestamp": row["timestamp"],
               "totalPower": round(row["total_power_mw"], 2),
               "avgWindSpeed": round(row["avg_wind_speed"], 1)} for row in rows]

    return {"range": time_range, "count": len(series), "data": series}


@router.get(
    "/{turbine_id}",
    response_model=TurbineReading,
    # WMOM-20260716-05h-2：監控檢視＝任何登入者。enforce=false 放行。
    dependencies=[Depends(require_authenticated())],
)
async def get_turbine(turbine_id: str, request: Request):
    """Get single turbine current data（答案的規則同 ``list_turbines``）."""
    reading = get_broker().get_turbine(turbine_id)
    if not reading:
        raise HTTPException(status_code=404, detail=f"Turbine {turbine_id} not found")
    if sees_answers(resolve_actor_when_enforced(request)):
        return reading
    return hide_answers([reading])[0]


@router.get(
    "/{turbine_id}/history",
    # WMOM-20260716-05h-2：監控檢視＝任何登入者。enforce=false 放行。
    dependencies=[Depends(require_authenticated())],
)
async def get_turbine_history(
    turbine_id: str,
    request: Request,
    start: Optional[str] = Query(None, description="ISO datetime start"),
    end: Optional[str] = Query(None, description="ISO datetime end"),
    limit: int = Query(500, ge=1, le=10000),
):
    """Get turbine historical data (from SQLite).

    只有即時風場的讀值與事件（不含情境，WMOM-20261210-08）；這座風場沒有的機組 404（WMOM-20261210-06）。

    強制登入時答案只給主管與管理員（WMOM-20261210-16）：其他角色的讀值沒有模擬器內部量，事件只有可觀測的
    （PLC 事件與運轉狀態轉換；「Fault injected」、故障生命週期、修了哪些故障都不在裡面）。
    """
    broker = get_broker()
    if not broker.knows_turbine(turbine_id):
        raise HTTPException(404, f"Turbine {turbine_id} not found")
    rows = broker.get_history(turbine_id, start, end, limit)
    if sees_answers(resolve_actor_when_enforced(request)):
        events = broker.get_history_events(turbine_id, start, end, min(limit, 1000))
    else:
        rows = visible_history_rows(rows)
        events = visible_events(broker.get_history_events(
            turbine_id, start, end, min(limit, 1000), observable_only=True))
    return {"turbineId": turbine_id, "count": len(rows), "data": rows, "events": events}


# 疲勞警報事件的 payload 用中文記部位（data_broker 的 ``_record_fatigue_alarm_events``）
_FATIGUE_COMPONENTS: Dict[str, str] = {"塔架": "tower", "葉片": "blade"}


def fatigue_alarm_history(events: List[dict], turbine_id: str) -> List[Dict[str, object]]:
    """歷史事件 → 這台機組的疲勞警報等級變化（新的在前）。

    Args:
        events: ``get_history_events(..., event_type="fatigue")`` 的結果（含風場層事件）。
        turbine_id: 機組 ID。

    Returns:
        每筆：時間、部位（``tower`` / ``blade``）、前後等級（0–4）、當時的 RUL（小時；沒有估計值是 None）。
        payload 不完整的事件略過。
    """
    out: List[Dict[str, object]] = []
    for event in events:
        payload = event.get("payload")
        if event.get("turbine_id") != turbine_id or not isinstance(payload, dict):
            continue
        component = _FATIGUE_COMPONENTS.get(str(payload.get("component")))
        from_level, to_level, rul = payload.get("fromLevel"), payload.get("toLevel"), payload.get("rulHours")
        if component is None or not isinstance(from_level, int) or not isinstance(to_level, int):
            continue
        has_rul = isinstance(rul, (int, float)) and not isinstance(rul, bool) and rul >= 0
        out.append({
            "timestamp": event.get("timestamp"),
            "component": component,
            "fromLevel": from_level,
            "toLevel": to_level,
            "rulHours": float(rul) if has_rul else None,
        })
    return out


@router.get(
    "/{turbine_id}/fatigue-alarms",
    # 疲勞警報是模擬器內部量（真實 Z72 沒有、會透露劣化程度）：只給主管與管理員（WMOM-20261210-16），
    # 不進對外 API。不強制登入時放行。
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def get_fatigue_alarm_history(
    turbine_id: str,
    limit: int = Query(20, ge=1, le=200),
):
    """這台機組的疲勞警報等級變化紀錄（新的在前；WMOM-20260505-25 的觸發時間軸）。

    這座風場沒有的機組 404（和歷史查詢一樣，WMOM-20261210-06）。
    """
    broker = get_broker()
    if not broker.knows_turbine(turbine_id):
        raise HTTPException(404, f"Turbine {turbine_id} not found")
    events = await asyncio.to_thread(
        broker.get_history_events, turbine_id, None, None, limit, None, None, "fatigue")
    return {"turbineId": turbine_id, "events": fatigue_alarm_history(events, turbine_id)}


@router.get(
    "/{turbine_id}/trend",
    # WMOM-20260716-05h-2：監控檢視＝任何登入者。enforce=false 放行。
    dependencies=[Depends(require_authenticated())],
)
async def get_turbine_trend(
    turbine_id: str,
    request: Request,
    tags: str = Query("WTUR_TotPwrAt,WMET_WSpeedNac", description="Comma-separated SCADA tag IDs"),
    limit: int = Query(120, ge=1, le=3600, description="Max data points"),
):
    """Get in-memory trend data for specific SCADA tags.

    Returns time-series arrays for each requested tag from the simulator's
    in-memory history buffer (up to 3600 points at 1Hz = 1 hour).
    Ideal for real-time trend charts.

    Example: /api/turbines/WT001/trend?tags=WTUR_TotPwrAt,WGEN_GnBrgTmp1,WNAC_VibMsNacXDir&limit=120

    強制登入時模擬器內部量只給主管與管理員（WMOM-20261210-16）：其他角色要的 tag 裡有內部量就略過
    （回傳的 ``tags`` 是實際給的那些）。
    """
    b = get_broker()
    if not b.simulator:
        raise HTTPException(400, "Simulator not running")

    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    if not sees_answers(resolve_actor_when_enforced(request)):
        tag_list = visible_tags(tag_list)
    history = b.simulator.get_history(turbine_id, limit=limit)

    if not history:
        raise HTTPException(404, f"No history for {turbine_id}")

    # Build time-series: [{timestamp, tag1, tag2, ...}, ...]
    series = []
    for point in history:
        scada = point.get("scada", {})
        ts = point.get("timestamp", "")
        entry = {"timestamp": ts}
        for tag in tag_list:
            entry[tag] = scada.get(tag)
        series.append(entry)

    return {
        "turbineId": turbine_id,
        "tags": tag_list,
        "count": len(series),
        "data": series,
    }
