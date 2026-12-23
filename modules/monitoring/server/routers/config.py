import asyncio
import math
from datetime import datetime
from typing import List, Optional, Set

from fastapi import APIRouter, HTTPException, Depends
from modules.auth.dependencies import require_authenticated, require_role
from modules.auth.roles import Role
from server import batch_state
from server.batch_state import reject_during_batch
from server.farm_layout import check_spacing, positions_record
from server.input_checks import (InputError, check_bulk_duration_and_step, check_grid_override, check_spec,
                                 check_spec_fields, check_time_scale)
from server.models import (DataSourceConfig, SimulationConfigRequest, DataSourceMode, WindOverrideRequest,
                           GridOverrideRequest, WindSeriesApplyRequest, WindSeriesImportRequest)
from simulator.bulk_events import BulkEvent
from simulator.farm_events import FARM_EVENT_KINDS, FarmEvent
from simulator.ground_truth import GroundTruthRecorder
from simulator.physics.fault_engine import FAULT_SCENARIOS, TestPlanStep
from simulator.time_utils import iso_utc

router = APIRouter(prefix="/api/config", tags=["config"])


def get_broker():
    """Return the shared DataBroker instance from the application."""
    from server.app import broker
    return broker


def _parse_fault_schedule(raw: List[dict], valid_turbine_ids: Set[str]) -> List[TestPlanStep]:
    """把 API body 的 ``fault_schedule`` 轉成排序好且驗證過的 ``TestPlanStep`` 清單。

    Scenario 模式（DEC-20260718-01）用：讓使用者定義「在某 sim-time 對某機組注入某故障」。
    每筆接受（dict）：
      - ``scenario_id``（必填，須在 ``FAULT_SCENARIOS``）
      - ``turbine_id``（必填，須為現有機組）
      - ``at_hour`` 或 ``offset_seconds``（擇一；注入的 sim-time 位移，預設 0）
      - ``severity_rate``（選填，預設 0.0002 ≈ 18 小時到滿）
      - ``initial_severity``（選填，預設 0.0）
      - ``max_severity``（選填，預設 1.0；(0, 1] 且不小於 initial_severity——< 1 時故障停在那裡不再惡化，
        出「早期徵兆」題，WMOM-20261021-08-d）
      - ``description``（選填）

    Args:
        raw: API body 的 fault_schedule 原始清單。
        valid_turbine_ids: 目前 simulator 的機組 ID 集合，用於驗證 turbine_id。

    Returns:
        依 ``offset_seconds`` 升冪排序的 ``TestPlanStep`` 清單（空清單代表無排程）。

    Raises:
        HTTPException: raw 非陣列 / 某筆非物件 / 數值欄位格式錯誤 / 負位移時 400；
            未知情境 / 未知機組時 404。
    """
    if not isinstance(raw, list):
        raise HTTPException(400, "fault_schedule 必須是陣列")

    steps: List[TestPlanStep] = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            raise HTTPException(400, f"fault_schedule[{i}] 必須是物件")

        scenario_id = item.get("scenario_id")
        turbine_id = item.get("turbine_id")
        if scenario_id not in FAULT_SCENARIOS:
            raise HTTPException(
                404,
                f"fault_schedule[{i}]: 未知故障情境 {scenario_id!r}；可用：{sorted(FAULT_SCENARIOS)}",
            )
        if turbine_id not in valid_turbine_ids:
            raise HTTPException(404, f"fault_schedule[{i}]: 未知機組 {turbine_id!r}")

        # 數值欄位一律經 float()；畸形輸入（字串/None/list）→ 乾淨 400 而非未預期 500。
        try:
            # offset：優先 offset_seconds（秒），其次 at_hour（小時 × 3600）。
            if "offset_seconds" in item:
                offset = float(item["offset_seconds"])
            else:
                offset = float(item.get("at_hour", 0.0)) * 3600.0
            severity_rate = float(item.get("severity_rate", 0.0002))
            initial_severity = float(item.get("initial_severity", 0.0))
            max_severity = float(item.get("max_severity", 1.0))
            if not all(math.isfinite(v) for v in (offset, severity_rate, initial_severity, max_severity)):
                raise ValueError("non-finite")
        except (TypeError, ValueError):
            raise HTTPException(400, f"fault_schedule[{i}]: 數值欄位格式錯誤（offset/at_hour/severity_rate/initial_severity/max_severity 須為數字）")

        if offset < 0:
            raise HTTPException(400, f"fault_schedule[{i}]: offset 不可為負")
        if not 0.0 < max_severity <= 1.0 or max_severity < min(1.0, initial_severity):
            raise HTTPException(400, f"fault_schedule[{i}]: max_severity 須在 (0, 1] 且不小於 initial_severity")

        steps.append(TestPlanStep(
            offset_seconds=offset,
            scenario_id=scenario_id,
            turbine_id=turbine_id,
            severity_rate=severity_rate,
            initial_severity=initial_severity,
            max_severity=max_severity,
            description=str(item.get("description", "")),
        ))

    return sorted(steps, key=lambda s: s.offset_seconds)


# 風場事件排程的上限（WMOM-20261021-08-b）：筆數、單一事件最長持續秒數
MAX_FARM_EVENTS = 50
MAX_FARM_EVENT_DURATION_S = 86400.0


def _parse_farm_events(raw: List[dict]) -> List[FarmEvent]:
    """把 API body 的 ``farm_events`` 轉成驗證過的 ``FarmEvent`` 清單（WMOM-20261021-08-b）。

    每筆接受（dict）：
      - ``kind``（必填，須在 ``FARM_EVENT_KINDS``：``grid_voltage_dip`` / ``grid_frequency_excursion`` /
        ``rapid_wind_direction_change``）
      - ``at_hour`` 或 ``offset_seconds``（擇一；相對批次起點，預設 0）
      - ``duration_s`` 或 ``duration_minutes``（擇一，必填；> 0、≤ ``MAX_FARM_EVENT_DURATION_S``）
      - ``magnitude``（必填；單位與範圍見 ``FarmEventKind``：電壓 p.u.、頻率偏移 Hz、風向擺動振幅度）

    Args:
        raw: API body 的 farm_events 原始清單。

    Returns:
        依開始時間排序的事件。

    Raises:
        HTTPException: 格式錯誤、數值不是有限數、超出範圍時 400；未知事件種類 404。
    """
    if not isinstance(raw, list):
        raise HTTPException(400, "farm_events 必須是陣列")
    if len(raw) > MAX_FARM_EVENTS:
        raise HTTPException(400, f"farm_events 最多 {MAX_FARM_EVENTS} 筆")
    events: List[FarmEvent] = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            raise HTTPException(400, f"farm_events[{i}] 必須是物件")
        kind_id = item.get("kind")
        kind = FARM_EVENT_KINDS.get(kind_id) if isinstance(kind_id, str) else None
        if kind is None:
            raise HTTPException(404, f"farm_events[{i}]: 未知事件種類 {kind_id!r}；可用：{sorted(FARM_EVENT_KINDS)}")
        if "magnitude" not in item or ("duration_s" not in item and "duration_minutes" not in item):
            raise HTTPException(400, f"farm_events[{i}]: 必須給 magnitude 與 duration_s（或 duration_minutes）")
        try:
            values = [item.get("offset_seconds"), item.get("at_hour"), item.get("duration_s"),
                      item.get("duration_minutes"), item["magnitude"]]
            if any(isinstance(v, bool) for v in values):
                raise TypeError("bool")
            offset = (float(item["offset_seconds"]) if "offset_seconds" in item
                      else float(item.get("at_hour", 0.0)) * 3600.0)
            duration = (float(item["duration_s"]) if "duration_s" in item
                        else float(item["duration_minutes"]) * 60.0)
            magnitude = float(item["magnitude"])
        except (TypeError, ValueError):
            raise HTTPException(400, f"farm_events[{i}]: 數值欄位格式錯誤（offset/at_hour/duration/magnitude 須為數字）")
        if not all(math.isfinite(v) for v in (offset, duration, magnitude)):
            raise HTTPException(400, f"farm_events[{i}]: 數值必須是有限數")
        if offset < 0:
            raise HTTPException(400, f"farm_events[{i}]: offset 不可為負")
        if not 0 < duration <= MAX_FARM_EVENT_DURATION_S:
            raise HTTPException(400, f"farm_events[{i}]: duration 必須大於 0、不超過 {MAX_FARM_EVENT_DURATION_S:.0f} 秒")
        lo, hi = kind.magnitude_range
        if not lo <= magnitude <= hi:
            raise HTTPException(400, f"farm_events[{i}]: {kind.id} 的 magnitude 必須在 {lo}–{hi}（{kind.magnitude_unit}）")
        events.append(FarmEvent(kind=kind.id, offset_seconds=offset, duration_s=duration, magnitude=magnitude))
    return sorted(events, key=lambda e: e.offset_seconds)


@router.get(
    "",
    # WMOM-20260716-05h-2：檢視＝任何登入者
    dependencies=[Depends(require_authenticated())],
)
async def get_config():
    """Get current data source configuration."""
    b = get_broker()
    return {
        "mode": b.mode.value,
        "turbineCount": len(b.turbine_ids),
        "isRunning": b.simulator.is_running if b.simulator else False,
    }


@router.post(
    "/datasource",
    # WMOM-20260716-05h-2：設定變更＝主管
    dependencies=[Depends(reject_during_batch), Depends(require_role(Role.SUPERVISOR))],
)
async def set_datasource(config: DataSourceConfig):
    """Switch data source mode (simulation / opc_da)."""
    b = get_broker()
    b.switch_mode(config)
    return {"status": "ok", "mode": b.mode.value}


@router.post(
    "/simulation",
    # WMOM-20260716-05h-2：設定變更＝主管
    dependencies=[Depends(reject_during_batch), Depends(require_role(Role.SUPERVISOR))],
)
async def set_simulation(config: SimulationConfigRequest):
    """Update simulation parameters. Only restarts if turbine count changed.

    機組數 1–100、風速 0–50 m/s、湍流強度 0–0.5，範圍外回 422（WMOM-20261210-06：以前 ``turbineCount=-1`` 回 500、
    即時模擬停掉）。沒給的欄位維持現在的，改機組數重建風場時也是；風場還沒在跑時是這座風場的機組數、自動風況、
    預設的湍流。風場設了機組座標時機組數由座標決定，改成別的數字回 409、什麼都不改（WMOM-20261223-02）。

    回應的 ``baseWindSpeed`` 是現在手動設定的風速（null＝自動風況）。
    """
    b = get_broker()

    # Must-fix（WMOM-20260720-04 (3)）：definitive fix——前端 #146 的來源 gate 只能 best-effort
    # （設定頁 ≤5s 輪詢窗蓋不到「編輯到一半來源被切走」的空隙）。active source 非即時模擬
    # （view/live/scenario）時，本端點若照舊往下跑會落到 switch_mode(SIMULATION)，悄悄把
    # live 斷線、或打斷情境調閱／產生情境的凍結資料集語意。改為直接拒絕，要求使用者先在
    # 「選擇資料來源」切回即時模擬再調整參數。
    if b.source_kind not in (None, "simulation"):
        raise HTTPException(
            409,
            f"目前來源為 {b.source_kind}，非即時模擬中，不可在此調整模擬參數"
            "（會悄悄切換資料來源）。請先到「選擇資料來源」切回即時模擬。",
        )

    given = config.model_fields_set
    wind = b.simulator.wind_model if b.simulator is not None and b.simulator.is_running else None
    layout = b.active_farm_layout()
    if "turbineCount" not in given:
        # 設定頁只改風況時不帶機組數。以前沒帶就當成 14 台：13 台的風場改個風速，整座風場重建成 14 台
        count = len(b.turbine_ids) if wind is not None else b.farm_turbine_count()
        config = config.model_copy(update={"turbineCount": count})
    elif layout is not None and config.turbineCount != len(layout.positions):
        raise HTTPException(
            409,
            f"這座風場設了 {len(layout.positions)} 台機組的座標，機組數不能改成 {config.turbineCount}。"
            "要不同台數的風場，請另建一座。",
        )
    wind_speed: Optional[float]   # 手動設定的風速；None＝自動風況
    if "baseWindSpeed" in given:
        wind_speed = config.baseWindSpeed
    else:
        wind_speed = wind.get_status()["override_wind_speed"] if wind is not None else None

    # Only restart if turbine count actually changed
    if wind is not None and config.turbineCount == len(b.turbine_ids):
        if "baseWindSpeed" in given:
            # WMOM-20260718-01 fix：base wind speed 之前在此被丟掉（只套 turbulence），導致 Settings 改風速對
            # 跑著的 sim 完全無反應。改用 wind override，讓「改風速 → farm 基準風速改變 → 發電對應」成立（各機組仍由
            # turbulence / wake 在此基準上變化）。返回自動日變風況請用 Wind Control 的 `auto` profile
            # （/api/config/wind/clear）。沒給風速就不碰：以前只改湍流也把自動風況換成固定的 10 m/s
            wind.set_override(wind_speed=wind_speed)
        if "turbulenceIntensity" in given:
            wind.turbulence_intensity = config.turbulenceIntensity
        return {"status": "ok", "turbineCount": config.turbineCount, "baseWindSpeed": wind_speed,
                "restarted": False}

    # Turbine count changed — full restart required。沒給的照現在的；重建出來的風場本來是自動風況、預設的湍流
    if wind is not None:
        now = {"turbulenceIntensity": wind.turbulence_intensity, "timeStep": b.live_time_step}
        config = config.model_copy(update={key: value for key, value in now.items() if key not in given})
    if wind_speed is not None:
        config = config.model_copy(update={"baseWindSpeed": wind_speed})
    b.switch_mode(DataSourceConfig(mode=DataSourceMode.SIMULATION), config)
    if wind_speed is not None and b.simulator is not None:
        # 以前這裡沒有再套一次：回應說改成 12 m/s，風場實際照自動的風跑
        b.simulator.wind_model.set_override(wind_speed=wind_speed)
    return {"status": "ok", "turbineCount": config.turbineCount, "baseWindSpeed": wind_speed, "restarted": True}


@router.get(
    "/wind",
    # 風況設定是模擬器的旋鈕（誰設了哪個風況、播哪份實測序列、天氣模型的內部狀態），和電網設定一樣只給
    # 主管與管理員（WMOM-20261210-16；風本身量得到——在讀值裡）。enforce 關時放行。
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def get_wind_status():
    """Get current wind model status (auto/manual, override values)."""
    b = get_broker()
    if not b.simulator:
        raise HTTPException(400, "Simulator not running")
    return b.simulator.wind_model.get_status()


@router.post(
    "/wind",
    # WMOM-20260716-05h-2：設定變更＝主管
    dependencies=[Depends(reject_during_batch), Depends(require_role(Role.SUPERVISOR))],
)
async def set_wind(req: WindOverrideRequest):
    """Set wind conditions manually, or activate a profile.

    Profiles: calm, moderate, rated, strong, storm, gusty, ramp_up, ramp_down, auto
    Or set individual values: windSpeed, windDirection, ambientTemp, turbulence
    """
    from wind_model import PROFILE_NAMES

    if req.profile is not None and req.profile not in PROFILE_NAMES:  # WMOM-20261210-06：以前不認得的也收
        raise HTTPException(422, f"不認得的風況 profile：{req.profile}（可用：{', '.join(PROFILE_NAMES)}）")
    b = get_broker()
    if not b.simulator:
        raise HTTPException(400, "Simulator not running")

    wm = b.simulator.wind_model
    b.close_open_events("wind", source="config")
    if req.profile:
        wm.set_profile(req.profile)
        if req.profile == "auto":
            wm.clear_measured()   # 回到模型的風況：實測序列也停（WMOM-20261125-07）
    else:
        wm.set_override(
            wind_speed=req.windSpeed,
            wind_direction=req.windDirection,
            ambient_temp=req.ambientTemp,
            turbulence=req.turbulence,
        )
    b.record_event(
        event_type="wind",
        source="config",
        title=f"Wind config updated{f': {req.profile}' if req.profile else ''}",
        detail="Wind profile or override changed",
        payload=req.model_dump(),
    )
    return wm.get_status()


@router.post(
    "/wind/clear",
    # WMOM-20260716-05h-2：設定變更＝主管
    dependencies=[Depends(reject_during_batch), Depends(require_role(Role.SUPERVISOR))],
)
async def clear_wind():
    """Return to automatic daily pattern wind model."""
    b = get_broker()
    if not b.simulator:
        raise HTTPException(400, "Simulator not running")
    b.simulator.wind_model.clear_override()
    b.simulator.wind_model.clear_measured()   # 實測序列也停（WMOM-20261125-07）
    b.close_open_events("wind", source="config")
    b.record_event(
        event_type="wind",
        source="config",
        title="Wind config cleared",
        detail="Returned wind model to auto mode",
        payload={"mode": "auto"},
    )
    return {"status": "ok", "mode": "auto"}


def _farm_timezone(b) -> str:
    """目前風場的時區：模擬器的、否則風場設定的、都沒有就是台北。"""
    if b.simulator is not None:
        return b.simulator.wind_model.site_timezone_name
    try:
        farm = b.farm_registry.get_farm(b._active_farm_id) if b._active_farm_id else None
    except Exception:  # noqa: BLE001  讀不到就用預設
        farm = None
    return str(getattr(farm, "timezone", None) or "Asia/Taipei")


def _applied_wind_profile(status: dict) -> Optional[str]:
    """情境記下的「實際套用的風況」：profile 名稱；自動為 ``auto``；依實測序列為 None。"""
    if status.get("profile"):
        return status["profile"]
    return None if status.get("measured") else "auto"


# ── 實測風況序列（WMOM-20261125-07）─────────────────────────────────────


@router.post(
    "/wind/series",
    # 設定＝主管；只寫資料庫、不動模擬器，批次期間也可以匯入
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def import_wind_series(req: WindSeriesImportRequest):
    """匯入一份實測風況序列（CSV），存在目前風場的資料庫。匯入不會套用，要套用另外呼叫 ``/apply``。

    欄位自動辨識常見的欄名（``timestamp`` / ``wind_speed`` / ``wind_direction`` / ``ambient_temp`` /
    ``turbulence_intensity`` 或 ``wind_speed_std`` / ``humidity`` / ``pressure_hpa`` 等），也可以用 ``columns``
    指定。沒有時區的時間視為風場時區。給了量測高度時，風速以冪次律換算到輪轂高度。
    """
    from simulator.wind_series import WindSeriesError, parse_csv

    b = get_broker()
    if b.storage is None:
        raise HTTPException(400, "目前沒有啟用的風場")
    sim = b.simulator
    timezone = req.timezone or _farm_timezone(b)
    hub = req.hubHeightM
    if hub is None and req.heightM is not None and sim is not None and sim.turbines:
        # 各機組輪轂高度不同時取第一台（同一座風場通常是同一型）
        hub = float(sim.turbine_spec.hub_height)
    if req.heightM is not None and hub is None:
        raise HTTPException(422, "給了量測高度，但不知道輪轂高度：請給 hubHeightM，或先啟動即時模擬")
    try:
        series = await asyncio.to_thread(
            parse_csv, req.csv, columns=req.columns, timezone_name=timezone, height_m=req.heightM,
            hub_height_m=hub, shear_exponent=req.shearExponent, max_gap_minutes=req.maxGapMinutes)
    except WindSeriesError as exc:
        raise HTTPException(422, str(exc)) from exc
    summary = {**series.summary, "height_m": req.heightM, "hub_height_m": hub}
    series_id = b.storage.add_wind_series(req.name.strip(), summary, series.to_npz())
    return {"id": series_id, "name": req.name.strip(), "summary": summary}


@router.get(
    "/wind/series",
    # 序列名稱是自訂文字（不進資料包 / 對外 API），清單和風況設定一樣只給主管（WMOM-20261210-16）
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def list_wind_series():
    """目前風場匯入過的實測風況序列（不含資料）。"""
    b = get_broker()
    if b.storage is None:
        return {"series": []}
    return {"series": b.storage.list_wind_series()}


@router.delete(
    "/wind/series/{series_id}",
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def delete_wind_series(series_id: int):
    """刪掉一份序列。正在播的不受影響（風況模型手上有自己的一份），停掉之後就不能再套用。"""
    b = get_broker()
    if b.storage is None or not b.storage.delete_wind_series(series_id):
        raise HTTPException(404, "找不到這份序列")
    return {"status": "ok", "id": series_id}


@router.post(
    "/wind/series/{series_id}/apply",
    dependencies=[Depends(reject_during_batch), Depends(require_role(Role.SUPERVISOR))],
)
async def apply_wind_series(series_id: int, req: WindSeriesApplyRequest):
    """讓風場改依這份實測序列運轉（下一步開始、從當時的風速漸變過去）。

    手動的風況設定（``/wind`` 的覆寫或 profile）優先於實測序列；``/wind/clear`` 或 profile ``auto`` 會一併停掉
    實測序列，回到模型的風況。
    """
    from simulator.wind_series import MeasuredWindPlayback, MeasuredWindSeries, WindSeriesError

    b = get_broker()
    if not b.simulator or b.storage is None:
        raise HTTPException(400, "Simulator not running")
    stored = b.storage.get_wind_series(series_id)
    if stored is None:
        raise HTTPException(404, "找不到這份序列")
    series = await asyncio.to_thread(MeasuredWindSeries.from_npz, stored["data"], stored["summary"])
    try:
        playback = MeasuredWindPlayback(series=series, series_id=series_id, name=stored["name"],
                                        alignment=req.alignment, at_end=req.atEnd,
                                        start_offset_s=req.startOffsetHours * 3600.0)
    except WindSeriesError as exc:
        raise HTTPException(422, str(exc)) from exc
    wm = b.simulator.wind_model
    b.close_open_events("wind", source="config")
    wm.set_measured(playback)
    b.record_event(
        event_type="wind",
        source="config",
        title="Wind config updated: measured series",
        detail="Wind follows an imported measured series",
        payload={"series_id": series_id, "alignment": req.alignment, "at_end": req.atEnd,
                 "start_offset_hours": req.startOffsetHours},
    )
    return wm.get_status()


@router.get(
    "/simulation/time-scale",
    # WMOM-20260716-05h-2：檢視＝任何登入者
    dependencies=[Depends(require_authenticated())],
)
async def get_time_scale():
    """Get current simulation time scale."""
    b = get_broker()
    if not b.simulator:
        raise HTTPException(400, "Simulator not running")
    return {"time_scale": b.simulator.time_scale}


@router.post(
    "/simulation/time-scale",
    # WMOM-20260716-05h-2：設定變更＝主管
    dependencies=[Depends(reject_during_batch), Depends(require_role(Role.SUPERVISOR))],
)
async def set_time_scale(body: dict):
    """Set simulation time acceleration factor.

    time_scale=1: real-time
    time_scale=60: 1 minute of simulation per second
    time_scale=3600: 1 hour of simulation per second
    """
    try:  # WMOM-20261210-06：以前沒給時當作 1（{} 把倍率重設成 1）、不是數字時 500
        scale = check_time_scale(body)
    except InputError as exc:
        raise HTTPException(400, str(exc)) from exc
    b = get_broker()
    if not b.simulator:
        raise HTTPException(400, "Simulator not running")
    if b.simulator.backfilling:
        # 回填是全速補跑、不看時間倍率（WMOM-20261126-02）：補完再設
        raise HTTPException(409, "歷史回填中，回填結束後才能設定時間倍率")
    b.simulator.time_scale = float(scale)
    return {"time_scale": b.simulator.time_scale}


@router.post(
    "/simulation/generate-bulk",
    # WMOM-20260716-05h-2：設定變更＝主管
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def generate_bulk(body: dict):
    """Generate bulk historical data at maximum speed（背景執行緒，見 ``_generate_bulk``）。

    批次在背景執行緒跑，不卡 event loop：生成期間 WS 回放、OPC UA、查詢照常運作；同時只允許一個批次，
    生成期間會改到模擬器的請求回 409（``server.batch_state``，WMOM-20261022-01、DEC-20261022-05）。
    """
    return await asyncio.to_thread(_generate_bulk, body)


def _generate_bulk(body: dict) -> dict:
    """Generate bulk historical data at maximum speed.

    Parameters:
      duration_hours: hours of simulated data (e.g. 720 for 30 days)
      time_step: physics step in seconds (default 10, use 60 for faster)
      fault_schedule: 選填。Scenario 模式的故障排程（DEC-20260718-01）。每筆
        ``{scenario_id, turbine_id, at_hour|offset_seconds, severity_rate?, initial_severity?, max_severity?}``
        於指定 sim-time 注入，讓批次資料集包含該故障的發展（見 ``_parse_fault_schedule``）。
      farm_events: 選填。風場層級事件排程（電網擾動、風向快速變化，WMOM-20261021-08-b），見
        ``_parse_farm_events``；標準答案把它們造成的警報 / 跳機標成 nuisance case，排程只存在情境設定與答案，
        不進給受測端的資料。
      wind_profile: 選填。風況標籤（風況本身以 ``POST /api/config/wind`` 套用）；情境另記生成時實際套用的
        profile（``wind_profile_applied``），資料包 / 回放輸出的是後者。
      name: 選填。情境名稱（存成可調閱的專屬情境 session）。

    The data is written to SQLite via the normal storage pipeline.
    This runs in a worker thread and may take minutes for large durations.

    本呼叫與 Live 背景迴圈共用同一個 simulator instance，故批次全程以
    ``DataBroker.pause_live_for_batch()`` **暫停 Live 自由跑迴圈**（結束後恢復）。否則
    ``generate_bulk`` 同步跑在 request thread，會與 Live 背景 thread 併發呼叫同一批
    ``model.step()`` / ``fault_engine.step()``（``engine._lock`` 只保護 ``latest_data``、不含
    ``model.step()`` 本身）並同時寫同一 SQLite → Windows 上實測撞 ``database is locked``。
    暫停期間才 ``fault_engine.clear()``（帶 ``fault_schedule`` 或 ``name`` 時求乾淨情境）＋ 生成 ＋ 收尾寫入，
    確保無第二個 writer。資料落地另以專屬 ``session_id`` 隔離（見 ``name`` 參數）。
    註：姊妹端點 ``faults.py::run_test_plan`` 亦共用 ``pause_live_for_batch``。
    """
    try:  # WMOM-20261210-06：time_step=0 以前除以零回 500，duration_hours ≤ 0 回 200 卻什麼都沒產生
        duration, step = check_bulk_duration_and_step(body)
    except InputError as exc:
        raise HTTPException(400, str(exc)) from exc
    with batch_state.batch_slot("產生情境"):
        return _generate_bulk_in_slot(body, duration, step)


def _generate_bulk_in_slot(body: dict, duration: float, step: float) -> dict:
    """``_generate_bulk`` 佔到批次位子後的本體（時長與步長已檢查過）。"""
    b = get_broker()
    if not b.simulator:
        raise HTTPException(400, "Simulator not running")

    # Scenario 模式：選填故障排程（WMOM-20260718-03, DEC-20260718-01）。
    schedule = _parse_fault_schedule(
        body.get("fault_schedule") or [],
        set(b.simulator.turbines.keys()),
    )
    farm_events = _parse_farm_events(body.get("farm_events") or [])
    # 情境保存（DEC-20260718-01 #4）：帶 name 時把這批資料寫進一個「專屬情境 session」，
    # 與 Live/其他歷史隔離、事後可 list / load / delete；不帶 name 則沿用舊行為（寫進當前
    # active session、融進歷史）——保留 FaultInjectionPanel/快速批次的既有用法。
    scenario_name = body.get("name")
    scenario_name = scenario_name.strip() if isinstance(scenario_name, str) else ""
    # 風況 profile 只是標籤（前端先以 POST /api/config/wind 套用再帶同名）；資料包 / 回放輸出的是生成時實際套用的
    # profile（wind_profile_applied），標籤與實際不符時不會寫錯。非字串會讓資料包 / 回放讀不出，擋下
    wind_profile = body.get("wind_profile")
    if wind_profile is not None and not isinstance(wind_profile, str):
        raise HTTPException(400, "wind_profile 必須是風況 profile 名稱（字串）")

    if scenario_name:
        # 把當下機型的額定功率釘進情境 session——情境是凍結資料集，容量因數的分母應反映「生成當時的
        # 機型」而非日後查詢時 simulator 的 spec（見 scenarios.py A0 摘要）。取不到則留 None，由摘要端點兜底預設。
        # 剛換、還沒輪到 Live 下一步套的機型也算：這個批次就是用它跑的（WMOM-20261223-02）。轉子直徑與機組座標
        # （尾流照它們算）一樣記生成當時的
        _spec = b.simulator.turbine_spec if b.simulator.turbines else None
        scenario_rated_kw: Optional[float] = getattr(_spec, "rated_power_kw", None)
        scenario_id: Optional[int] = b.storage.create_session(
            data_source="simulation",  # 情境資料一律模擬產生；情境判別靠 config.kind
            turbine_count=len(b.simulator.turbines),
            rated_power_kw=scenario_rated_kw,
            rotor_diameter_m=getattr(_spec, "rotor_diameter", None),
            config={
                "kind": b.storage.SCENARIO_KIND,
                "name": scenario_name,
                "wind_profile": wind_profile,
                # 生成時實際套用的風況（手動風速 / 自動為 manual / auto）：資料包 / 回放輸出這個，不信標籤。
                # 依實測序列時是 None（合約：不在 profile 清單裡的為 null；序列名稱是自訂文字，不進資料包）
                "wind_profile_applied": _applied_wind_profile(b.simulator.wind_model.get_status()),
                # 日夜 / 季節循環所用的風場時區：情境可重現的必要資訊（WMOM-20261021-11）
                "site_timezone": b.simulator.wind_model.site_timezone_name,
                # 尾流用的機組座標（WMOM-20261223-02；None＝內建排列）。只給主管看，資料包 / 回放不輸出
                "positions_m": positions_record(b.simulator.farm_positions),
                # 本情境的事件帶 session_id（WMOM-20261021-04）：調閱 / 摘要以 session 隔離，
                # 不再靠模擬時間窗比對（舊情境沒有此鍵 → 退回時間窗）
                "events_session_isolated": True,
                "duration_hours": duration,
                "time_step": step,
                "fault_schedule": [
                    {
                        "scenario_id": s.scenario_id,
                        "turbine_id": s.turbine_id,
                        "offset_seconds": s.offset_seconds,
                        "severity_rate": s.severity_rate,
                    }
                    for s in schedule
                ],
                # 出題端的情境設定（標準答案另有 farm_events）；不進資料包 manifest（盲測）
                "farm_events": [
                    {"kind": e.kind, "offset_seconds": e.offset_seconds, "duration_s": e.duration_s,
                     "magnitude": e.magnitude}
                    for e in farm_events
                ],
            },
        )
        session_id = scenario_id
    else:
        scenario_id = None
        session_id = b._session_id

    # 情境的標準答案（WMOM-20261021-04）：與可觀測事件分開存，只有命名情境才有
    recorder = GroundTruthRecorder(list(b.simulator.turbines)) if scenario_id is not None else None

    injected_count = 0  # 實際注入數（offset 超過批次總長者不會注入 → 不計入）
    sim_window: dict = {"start": None, "end": None}  # 情境的模擬時間窗（供調閱設範圍）

    def store_cb(readings: List[dict]) -> None:
        """Persist generated bulk readings to storage（情境模式寫進專屬 session）。"""
        for r in readings:
            ts = r.get("timestamp")
            if ts:  # ISO 字串可字典序比較
                if sim_window["start"] is None or ts < sim_window["start"]:
                    sim_window["start"] = ts
                if sim_window["end"] is None or ts > sim_window["end"]:
                    sim_window["end"] = ts
        b.storage.store_readings(readings, session_id)

    def on_inject(fstep: TestPlanStep, sim_time: datetime) -> None:
        """把排定故障寫成事件（用注入的**模擬時間戳**），讓事件標記與資料時間軸對齊、可追溯。"""
        nonlocal injected_count
        injected_count += 1
        # 注入時間戳早於本 step 的首筆 reading（on_inject 在物理子步推進「前」觸發），
        # 故 offset=0 的事件會落在首筆 reading 前一個 time_step。把注入時間也納入 sim_window
        # 下界，否則調閱時 `timestamp >= sim_start` 會把「情境一開始就注入」的故障事件排除掉。
        inj_ts = iso_utc(sim_time)
        if sim_window["start"] is None or inj_ts < sim_window["start"]:
            sim_window["start"] = inj_ts
        if recorder is not None:
            recorder.on_fault_injected(fstep, sim_time)
        # 注入 / 跳機標記（source="scenario"）是給操作端看的情境標記，含故障 ID——不屬於可觀測事件
        # （匯出給外部 RAG 時排除，見 storage.is_observable_event）
        b.record_event(
            event_type="fault",
            source="scenario",
            title=f"Scenario fault: {fstep.scenario_id} on {fstep.turbine_id}",
            turbine_id=fstep.turbine_id,
            detail=fstep.description or f"Scheduled {fstep.scenario_id} @ {fstep.offset_seconds / 3600:.1f}h",
            timestamp=iso_utc(sim_time),
            session_id=session_id,
            payload={
                "scenarioId": fstep.scenario_id,
                "turbineId": fstep.turbine_id,
                "offsetSeconds": fstep.offset_seconds,
                "severityRate": fstep.severity_rate,
                "initialSeverity": fstep.initial_severity,
                # 本情境的跳機由 PLC 判定並另存 trip 事件（on_trip）；情境掛載據此判定 FAULT，
                # 不再用嚴重度公式近似（WMOM-20261021-03-b）
                "tripEvents": True,
            },
        )

    def on_trip(turbine_id: str, fault_scenario_id: str, trip_code: int, sim_time: datetime) -> None:
        """PLC 以故障預期碼跳機 → 記一筆 trip 事件（模擬時間戳），供情境掛載判定 FAULT 狀態。"""
        if recorder is not None:
            recorder.on_fault_tripped(turbine_id, fault_scenario_id, trip_code, sim_time)
        b.record_event(
            event_type="fault",
            source="scenario",
            title=f"Scenario fault trip: {fault_scenario_id} on {turbine_id} (event {trip_code})",
            turbine_id=turbine_id,
            detail=f"{fault_scenario_id} tripped {turbine_id} via PLC event {trip_code}",
            timestamp=iso_utc(sim_time),
            session_id=session_id,
            payload={
                "kind": "trip",
                "scenarioId": fault_scenario_id,
                "turbineId": turbine_id,
                "tripCode": trip_code,
            },
        )

    def on_farm_event(event: FarmEvent, start: datetime, end: datetime) -> None:
        """風場事件開始：交給標準答案；事件時刻也納入情境時間窗下界（offset 0 的事件早於第一筆讀值，同 on_inject）。"""
        start_ts = iso_utc(start)
        if sim_window["start"] is None or start_ts < sim_window["start"]:
            sim_window["start"] = start_ts
        if recorder is not None:
            recorder.on_farm_event(event, start, end)

    def on_events(events: List[BulkEvent]) -> None:
        """批次的可觀測事件（PLC 警報 / 跳機、狀態轉換，模擬時間戳）→ history_events（WMOM-20261021-04）。"""
        b.record_bulk_events(events, session_id)
        if recorder is not None:
            recorder.on_events(events)

    # 批次生成前先停 Live 自由跑迴圈，全程（清故障 + 生成 + 收尾寫入）Live 都停著，離開 context
    # 才恢復。否則 live thread 會與批次「同時 step 同一組物理模型」（race）並「同時寫同一 SQLite」
    # → Windows 上實測 generate-bulk 撞 ``database is locked``。停 / 恢復集中在
    # DataBroker.pause_live_for_batch（faults.py::run_test_plan 共用同一套，避免漏套）。
    sim = b.simulator
    with b.pause_live_for_batch():
        if schedule or farm_events or scenario_id is not None:
            # 乾淨情境：清掉殘留的 runtime 故障，讓資料集只含本情境排定者。挪到「停 Live 之後」，
            # 避免 clear() 與 Live 的 fault_engine.step() 併發動同一組非 lock 保護的物理狀態。
            # 命名情境即使沒有排程也要清（WMOM-20261021-04 code review）：否則 Live 殘留的故障會出現在
            # 資料裡，標準答案卻把那台機組列為健康；Live 殘留的 PLC 狀態同理（WMOM-20261022-01）
            sim.start_clean_scenario()
        try:
            total = sim.generate_bulk(
                duration_hours=duration,
                time_step=step,
                callback=store_cb,
                fault_schedule=schedule or None,
                on_fault_injected=on_inject if schedule else None,
                on_fault_tripped=on_trip if schedule else None,
                on_events=on_events,
                farm_events=farm_events or None,
                on_farm_event=on_farm_event if farm_events else None,
            )
            if scenario_id is not None and recorder is not None:
                # 標準答案另存一張表（盲測：情境詮釋資料 / 事件都不含根因）
                b.storage.save_ground_truth(scenario_id, recorder.build(
                    scenario_id=scenario_id,
                    scenario_name=scenario_name,
                    site_timezone=sim.wind_model.site_timezone_name,
                    sim_start=sim_window["start"],
                    sim_end=sim_window["end"],
                    final_faults=sim.fault_engine.active_faults,
                ))
                # 回填統計 + 模擬時間窗並結束情境 session。趁 Live 仍停時寫（避免與恢復的 live 搶鎖）。
                b.storage.update_session_config(scenario_id, {
                    "status": "ok",
                    "total_readings": total,
                    "faults_injected": injected_count,
                    "sim_start": sim_window["start"],
                    "sim_end": sim_window["end"],
                })
                b.storage.end_session(scenario_id)
        except Exception:
            # 生成中途失敗（如物理發散）也必須收尾情境 session，否則它會卡在 ended_at IS NULL、
            # 被 get_active_session 誤認成 Live、並以殘破項目出現在 list_scenarios。
            if scenario_id is not None:
                b.storage.update_session_config(scenario_id, {"status": "error"})
                b.storage.end_session(scenario_id)
            raise
        # 批次結束時的故障狀態要在這裡取：離開這個區塊之後，即時模擬的狀態會被還原（WMOM-20261125-03-b）
        final_fault_status = sim.fault_engine.get_fault_status() if schedule else []

    stats = b.storage.get_db_stats()
    return {
        "status": "ok",
        "scenario_id": scenario_id,
        "duration_hours": duration,
        "time_step": step,
        "total_readings": total,
        "faults_injected": injected_count,
        "farm_events_scheduled": len(farm_events),
        "final_fault_status": final_fault_status,
        "storage_stats": stats,
    }


@router.get(
    "/grid",
    # 電網的 profile / 覆寫 / 風場事件的覆寫＝誰排了什麼干擾（答案）：只給主管與管理員（WMOM-20261210-16）。
    # 電網電壓與頻率的讀值在機組的 tag 裡，每個登入者都看得到。不強制登入時放行。
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def get_grid_status():
    """Return current grid model status including mode, profile, and overrides."""
    b = get_broker()
    if not b.simulator:
        raise HTTPException(400, "Simulator not running")
    return b.simulator.grid_model.get_status()


@router.post(
    "/grid",
    # WMOM-20260716-05h-2：設定變更＝主管
    dependencies=[Depends(reject_during_batch), Depends(require_role(Role.SUPERVISOR))],
)
async def set_grid(req: GridOverrideRequest):
    """Apply grid profile or manual frequency/voltage override."""
    b = get_broker()
    if not b.simulator:
        raise HTTPException(400, "Simulator not running")

    gm = b.simulator.grid_model
    # WMOM-20261210-06：profile 只收認得的；手動值相對於額定值（跟著機型）檢查
    if req.profile is not None and req.profile not in gm.PROFILE_NAMES:
        raise HTTPException(422, f"不認得的電網 profile：{req.profile}（可用：{', '.join(gm.PROFILE_NAMES)}）")
    if not req.profile:
        try:
            check_grid_override(req.frequencyHz, req.voltageV, gm.base_frequency_hz, gm.base_voltage_v)
        except InputError as exc:
            raise HTTPException(422, str(exc)) from exc
    b.close_open_events("grid", source="config")
    if req.profile:
        gm.set_profile(req.profile)
    else:
        gm.set_override(req.frequencyHz, req.voltageV)
    b.record_event(
        event_type="grid",
        source="config",
        title=f"Grid config updated{f': {req.profile}' if req.profile else ''}",
        detail="Grid profile or override changed",
        payload=req.model_dump(),
    )
    return gm.get_status()


@router.post(
    "/grid/clear",
    # WMOM-20260716-05h-2：設定變更＝主管
    dependencies=[Depends(reject_during_batch), Depends(require_role(Role.SUPERVISOR))],
)
async def clear_grid():
    """Clear grid overrides and return to auto mode."""
    b = get_broker()
    if not b.simulator:
        raise HTTPException(400, "Simulator not running")
    b.simulator.grid_model.clear_override()
    b.close_open_events("grid", source="config")
    b.record_event(
        event_type="grid",
        source="config",
        title="Grid config cleared",
        detail="Returned grid model to auto mode",
        payload={"mode": "auto"},
    )
    return {"status": "ok", "mode": "auto"}


# ─── Turbine Specification ─────────────────────────────────────────────

# ─── Storage & Session Info ───────────────────────────────────────────

@router.get(
    "/storage/stats",
    # WMOM-20260716-05h-2：檢視＝任何登入者
    dependencies=[Depends(require_authenticated())],
)
async def get_storage_stats():
    """Get database storage statistics (row counts, size)."""
    b = get_broker()
    stats = b.storage.get_db_stats()
    stats["write_interval_s"] = b.WRITE_INTERVAL_S
    # 原始讀值總共留幾天（含每日歸檔）、其中留在 SQLite 的天數（WMOM-20261125-03-c）
    stats["raw_retention_days"] = b.raw_retention_days
    stats["raw_hot_days"] = b.raw_hot_days
    stats["agg_1m_retention_days"] = b.AGG_1M_RETENTION_DAYS
    stats["archive"] = b.live_archive.summary()
    return stats


@router.get(
    "/sessions",
    # session 的設定裡有情境的故障排程（答案）：只給主管與管理員（WMOM-20261210-16）。不強制登入時放行。
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def list_sessions():
    """List recent sessions."""
    b = get_broker()
    sessions = b.storage.get_sessions(limit=20)
    active = b.storage.get_active_session()
    return {"active_session_id": active["id"] if active else None, "sessions": sessions}


@router.post(
    "/storage/maintenance",
    # WMOM-20260716-05h-2：儲存清理＝系統管理員（破壞性）
    dependencies=[Depends(reject_during_batch), Depends(require_role(Role.ADMIN))],
)
async def run_maintenance():
    """Manually trigger downsampling and cleanup."""
    b = get_broker()
    # 即時風場的彙整表，依資料時鐘；要查好幾次資料庫，不佔住事件迴圈
    await asyncio.to_thread(lambda: b.storage.run_downsampling(b._retention_clock(b.storage)))
    # 歸檔過完的日子、清掉已歸檔又超過熱資料天數的讀值、刪最舊的日檔（WMOM-20261125-03-c）；
    # 歸檔一天要讀寫幾百 MB，放到背景執行緒，不佔住事件迴圈
    retention = await asyncio.to_thread(b.run_retention)
    stats = b.storage.get_db_stats()
    return {"cleanup": retention["cleanup"], "retention": retention, "archive": b.live_archive.summary(),
            "stats": stats}


# ─── Turbine Specification ─────────────────────────────────────────────

@router.get(
    "/turbine-spec",
    # WMOM-20260716-05h-2：檢視＝任何登入者
    dependencies=[Depends(require_authenticated())],
)
async def get_turbine_spec():
    """Get current turbine specification."""
    b = get_broker()
    if not b.simulator or not b.simulator.turbines:
        raise HTTPException(400, "Simulator not running")
    return b.simulator.turbine_spec.to_dict()   # all turbines share the same spec


@router.post(
    "/turbine-spec",
    # WMOM-20260716-05h-2：設定變更＝主管
    dependencies=[Depends(reject_during_batch), Depends(require_role(Role.SUPERVISOR))],
)
async def set_turbine_spec(spec_dict: dict):
    """Update turbine specifications for all turbines.

    Accepts partial updates — only provided fields are changed.
    Example: {"rated_power_kw": 3000, "cut_in_speed": 4.0, "curtailment_kw": 2000}

    Or use a preset: {"preset": "vestas_v90_3mw"}
    Available presets: z72_2mw, vestas_v90_3mw, sg_8mw, goldwind_2.5mw

    The farm grid's nominal voltage / frequency follow the spec (WMOM-20261202-01).

    欄位依 ``TurbineSpec`` 的名稱與型別檢查、有物理上下限的欄位檢查範圍，合併之後要 切入 < 額定 < 切出 風速；
    不通過回 400、什麼都不改（WMOM-20261210-06：以前 ``"rated_power_kw": "x"`` 也收，模擬器之後在 Live 執行緒
    出錯）。值是 null 的欄位不改。
    """
    b = get_broker()
    if not b.simulator:
        raise HTTPException(400, "Simulator not running")

    from simulator.physics import TurbineSpec, TURBINE_PRESETS
    from simulator.physics.turbine_physics import session_model_name

    # Check for preset
    preset_name = spec_dict.pop("preset", None)
    if preset_name:
        if preset_name not in TURBINE_PRESETS:
            raise HTTPException(404, f"Unknown preset: {preset_name}. Available: {list(TURBINE_PRESETS.keys())}")
        new_spec = TURBINE_PRESETS[preset_name]
    else:
        # Get current spec and merge updates（剛換、還沒套上的那一組也算：接著再改一個欄位時不能蓋掉它）
        current = b.simulator.turbine_spec.to_dict()
        try:
            current.update(check_spec_fields(spec_dict, partial=True))
            new_spec = TurbineSpec.from_dict(current)
            check_spec(new_spec)
        except InputError as exc:
            raise HTTPException(400, str(exc)) from exc
    try:  # 風場有座標時，這個機型的轉子要放得下（WMOM-20261223-02）
        check_spacing(b.simulator.farm_positions, new_spec.rotor_diameter)
    except InputError as exc:
        raise HTTPException(400, str(exc)) from exc

    # Apply to all turbines (and the farm grid's nominal voltage / frequency, and the wake's rotor diameter)
    b.simulator.apply_turbine_spec(new_spec, rebuild=True)

    # Create a new session to separate data from different turbine models
    if b._session_id is not None:
        b.storage.end_session(b._session_id)
    b._session_id = b.storage.create_session(
        data_source="simulation",
        turbine_count=len(b.turbine_ids),
        rated_power_kw=new_spec.rated_power_kw,
        # rotor_diameter_m 是別名：內建機型沒填、部分更新時還是舊的，記真的那一個
        rotor_diameter_m=new_spec.rotor_diameter,
        model_name=session_model_name(new_spec),
        # 時區和座標照啟動時那樣記：對外 API 的 /farm 從目前這個 session 讀時區，少了它換機型之後會變成 null
        config={**new_spec.to_dict(), "site_timezone": b.simulator.wind_model.site_timezone_name,
                "positions_m": positions_record(b.simulator.farm_positions)},
    )

    return {"status": "ok", "spec": new_spec.to_dict(), "session_id": b._session_id}


@router.get(
    "/turbine-spec/presets",
    # WMOM-20260716-05h-2：檢視＝任何登入者
    dependencies=[Depends(require_authenticated())],
)
async def list_turbine_presets():
    """List available turbine specification presets."""
    from simulator.physics import TURBINE_PRESETS
    return {
        name: spec.to_dict() for name, spec in TURBINE_PRESETS.items()
    }
