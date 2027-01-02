import asyncio
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from datetime import datetime

    from modules.cost.services.failure_rates import FailureObservations
    from modules.research.catalog import RegistryFarm
    from modules.workflow.domain.work_order import WorkOrder, WorkOrderStatus
    from simulator.modbus_server import ModbusSimServer
    from simulator.wind_series import MeasuredWindPlayback

from server.models import DataSourceConfig, DataSourceMode, SimulationConfig
from server.farm_registry import FarmRegistry
from server.data_broker import DataBroker
from server import realtime_access
from simulator.time_utils import iso_utc

# Global instances
farm_registry = FarmRegistry()
broker = DataBroker(farm_registry=farm_registry)

# /ws/realtime 開著的連線與各自看得到什麼（強制登入時要 token、activeFaults 只給主管，WMOM-20261210-02）
ws_clients = realtime_access.RealtimeHub()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle: start simulator and Modbus on startup, clean up on shutdown."""
    # WMOM-20260510-01 Part A：啟動時 log dev mode warning（若 WMOM_DEV_MODE=true）。
    # helper 已用 logging.warning；額外 print 到 stdout 是為了確保 lifespan 階段
    # logging handler 尚未配齊時操作者仍看得到（雙保險 — 訊息字串一致，便於 log
    # aggregator dedupe）。
    from shared.dev_mode import log_dev_mode_warning_if_enabled
    _DEV_MODE_BANNER = (
        "[WARNING] WMOM_DEV_MODE active - separation-of-duties checks bypassed "
        "(dispatcher==assignee allowed, same actor may sign consecutive signoff levels). "
        "DO NOT use this build for production."
    )
    if log_dev_mode_warning_if_enabled():
        print(f"[Server] {_DEV_MODE_BANNER}")

    # Migrate legacy DB if it exists
    from pathlib import Path
    legacy_path = Path(__file__).parent.parent / "wind_farm_data.db"
    migrated = farm_registry.migrate_legacy_db(legacy_path)
    if migrated:
        print(f"[Server] Migrated legacy database to farm '{migrated}'")
    elif legacy_path.exists():
        # 已經有風場、那個檔裡沒有資料、或讀不出來：不遷移、不換啟用中的風場（見 migrate_legacy_db）
        if FarmRegistry.legacy_db_state(legacy_path) == "unreadable":
            print(f"[Server] 不遷移 {legacy_path}：讀不出來（不是 SQLite 資料庫，或已經損壞）")
        else:
            print(f"[Server] 不遷移 {legacy_path}：已經有風場，或它裡面沒有資料"
                  "（沒設 DB_PATH 的測試或工具建的；可以刪掉）")

    # Determine active farm (used when a source is later selected). WMOM-20260719-04：
    # 開機**不再自動啟動任何資料來源**——使用者登入後於「選擇資料來源」頁挑（實接/即時模擬/
    # 產生情境/調閱過去情境），選定才由 /api/source/select 呼叫 activate_* 啟動。這修掉
    # 「一進系統就自動以預設風場產生資料」。
    farm_id = farm_registry.ensure_default_farm()

    # 即時模擬的 Modbus TCP server（WMOM-20261210-09）：broker 在即時模擬起跑時建、每次停止來源時停（換來源、
    # 換風場、改機組數量都經過那兩個地方）。只在伺服器裡登記——自己建 broker 的測試與工具不開埠；
    # 要在自動啟動之前登記，開機就起的即時模擬才有 Modbus
    broker.modbus_factory = _make_modbus_server

    _apply_continuous_run_settings(farm_id)

    # 運維閉環的接線（WMOM-20261125-04）：工單的狀態改變通知到閉環；報表的可用率由運轉狀態紀錄提供
    from modules.reporting.routers.reporting_router import set_availability_provider, set_revenue_provider
    from modules.workflow.hooks import add_work_order_listener, remove_work_order_listener
    add_work_order_listener(_on_work_order)
    set_availability_provider(_availability_for_report)
    set_revenue_provider(_revenue_for_report)
    # 成本模組的故障率回饋讀本風場的維修紀錄（WMOM-20261127-07）
    from modules.cost.services import failure_rates as _failure_rates
    _failure_rates.set_observation_provider(_failure_observations_for_cost)
    # 工單的時間用風場時鐘（WMOM-20261129-01）
    from modules.workflow import clock as _workflow_clock
    _workflow_clock.set_farm_clock(_farm_clock_for_workflow)
    # 驗 token 時查帳號還能不能用：停用、重設密碼、改角色之後舊的 token 失效（WMOM-20261210-04）。
    # 和登入用同一個帳號資料庫；只在伺服器裡登記，自己建 app 的測試與工具照舊只驗簽章與到期時間
    from modules.auth import accounts as _accounts
    from modules.auth.routers.auth_router import find_user as _find_user
    _accounts.set_account_lookup(_find_user)
    # 研究台可以選這個伺服器裡有座標的風場（WMOM-20270102-01）
    from modules.research import catalog as _research_catalog
    _research_catalog.set_registry_farms(_farms_for_research)

    # Start WebSocket broadcast task（未選來源前 broker.get_all_turbines() 回空、不廣播）
    task = asyncio.create_task(_ws_broadcast_loop())

    # 選配：即時模擬的 OPC UA server（模仿 Bachmann Z72 tag，WMOM-20261021-07）；WMOM_OPCUA_ENABLE=true 才起，
    # 也才載入 asyncua（沒開就不影響啟動）
    from server.opcua_config import opcua_enabled
    opcua = None
    if opcua_enabled():
        from server.opcua_server import start_live_from_env
        opcua = await start_live_from_env(broker)
        if opcua is not None:
            print(f"[Server] OPC UA (live simulation): {opcua.server.endpoint}")

    yield

    # Shutdown：只收掉自己登記的東西（別人換過 provider 就不動），閉環關回去——同一個 process 之後再用到
    # 這個 broker 時不會還開著
    remove_work_order_listener(_on_work_order)
    from modules.reporting.routers import reporting_router as _reporting
    if _reporting._availability_provider is _availability_for_report:
        set_availability_provider(None)
    if _reporting._revenue_provider is _revenue_for_report:
        set_revenue_provider(None)
    if _failure_rates.get_observation_provider() is _failure_observations_for_cost:
        _failure_rates.set_observation_provider(None)
    if _workflow_clock.get_farm_clock() is _farm_clock_for_workflow:
        _workflow_clock.set_farm_clock(None)
    if _accounts.get_account_lookup() is _find_user:
        _accounts.set_account_lookup(None)
    _research_catalog.set_registry_farms(None)
    if broker._om_loop is not None:
        broker._om_loop.enabled = False
    task.cancel()
    try:
        if opcua is not None:
            await opcua.stop()
    finally:
        broker.stop()   # 連 Modbus 一起停（等埠放開）
        if broker.modbus_factory is _make_modbus_server:
            broker.modbus_factory = None
        print("[Server] Shutdown complete")


def _apply_continuous_run_settings(farm_id: str) -> None:
    """依環境變數設定持續運轉的仿真風場（WMOM-20261125-03-b；兩個都要明確開，預設都關）。

    - ``WMOM_LIVE_RESUME=true``：即時模擬的狀態定期存檔、啟動時還原（重啟前鎖存的跳機、疲勞、結垢都還在）。
    - ``WMOM_AUTOSTART_SOURCE=simulation``：開機就啟動即時模擬，不等人登入選來源。啟動失敗不讓伺服器起不來，
      留在未選來源的狀態。
    - ``WMOM_RAW_RETENTION_DAYS``（預設 183）：10 秒原始讀值總共留幾天，循環保存；超過熱資料天數的部分在
      每日 Parquet 歸檔裡。0＝不歸檔，只留熱資料天數（WMOM-20261125-03-c）。
    - ``WMOM_RAW_HOT_DAYS``（預設 3）：其中留在 SQLite 的最近幾天。
    - ``WMOM_LIVE_RETRIP``（預設開）：即時模擬裡跳過機的故障不鎖機組——PLC 的鎖存解除後機組自動重啟，故障還在就
      再跳一次，超過每小時上限才由 A039 封鎖等人處理（WMOM-20261125-06-a）。批次情境不受影響。
    - ``WMOM_FAULT_GENERATOR``（預設關）：風場還沒存過設定時，機率式故障產生器開不開（WMOM-20261125-06-b）。
    - ``WMOM_CREW``（預設關）：風場還沒存過設定時，模擬維修班開不開（WMOM-20261125-06-d）。
    - ``WMOM_INSPECTION_PLAN``（預設關）：風場還沒存過設定時，自動定檢計畫開不開（WMOM-20261127-03）。三者存過
      之後以 ``PUT /api/operations/fault-generator`` / ``/crew`` / ``/inspection-plan`` 存的設定為準。
    - ``WMOM_OM_LOOP``（預設開）：運維閉環——即時模擬的跳機自動開工單、工單開工讓機組進維修模式、完工修復
      機組、記運轉狀態供可用率計算（WMOM-20261125-04）。
    - ``WMOM_BACKFILL_DAYS``（預設 0）：自動啟動的即時模擬從頭開始時（沒有還原存檔），先補出這麼多天的歷史再接著
      即時運轉（WMOM-20261126-02）；還原了存檔就接著上次的狀態跑、不回填。

    Args:
        farm_id: 啟用中的風場（只用在啟動訊息）。
    """
    broker.checkpoint_enabled = _env_flag("WMOM_LIVE_RESUME")
    # 運維閉環預設開：跳機開單、工單完工修復、運轉狀態紀錄（WMOM-20261125-04）；WMOM_OM_LOOP=false 關掉
    om_loop_on = os.environ.get("WMOM_OM_LOOP", "true").strip().lower() not in ("false", "0", "no", "off")
    if om_loop_on or broker._om_loop is not None:
        broker.om_loop.enabled = om_loop_on
    # 跳過機的故障不鎖機組：鎖存解除後自動重啟、故障還在就再跳，超過每小時上限由 A039 封鎖（預設開）
    broker.live_retrip = os.environ.get("WMOM_LIVE_RETRIP", "true").strip().lower() not in ("false", "0", "no", "off")
    # 故障產生器 / 模擬維修班 / 自動定檢計畫：風場還沒存過設定時的預設（預設都關）。存過之後以風場的設定為準
    broker.default_live_settings = {
        "fault_generator": {"enabled": _env_flag("WMOM_FAULT_GENERATOR")},
        "farm_events": {"enabled": _env_flag("WMOM_FARM_EVENTS")},
        "crew": {"enabled": _env_flag("WMOM_CREW")},
        "inspection_plan": {"enabled": _env_flag("WMOM_INSPECTION_PLAN")},
    }
    broker.raw_hot_days = _env_days("WMOM_RAW_HOT_DAYS", broker.RAW_RETENTION_DAYS, minimum=1)
    broker.archive_days = _env_days("WMOM_RAW_RETENTION_DAYS", broker.ARCHIVE_RETENTION_DAYS, minimum=0)
    autostart = os.environ.get("WMOM_AUTOSTART_SOURCE", "").strip().lower()
    if autostart == "simulation":
        try:
            backfill_days = _env_days("WMOM_BACKFILL_DAYS", 0, minimum=0)
            if backfill_days > broker.backfill_max_days:
                # 補得更多也會被保留期刪掉
                print(f"[Server] Warning: WMOM_BACKFILL_DAYS={backfill_days} 超過原始讀值的保留天數，"
                      f"改成 {broker.backfill_max_days}")
                backfill_days = broker.backfill_max_days
            activate_simulation(run_loop=True, backfill_days=float(backfill_days))
            resumed = "resumed from checkpoint" if broker.live_restored else "fresh state"
            backfill = broker.simulator.backfill if broker.simulator is not None else None
            if backfill is not None and backfill.finished_at is None:
                resumed += f", backfilling from {iso_utc(backfill.start)}"
            print(f"[Server] Active farm: {farm_id} (autostart: live simulation, {resumed})")
            return
        except Exception as exc:  # noqa: BLE001  自動啟動失敗不能讓伺服器起不來
            print(f"[Server] Warning: 自動啟動即時模擬失敗（{exc!r}），等待選擇資料來源")
    elif autostart:
        print(f"[Server] Warning: WMOM_AUTOSTART_SOURCE={autostart!r} 不支援（只認 simulation），不自動啟動")
    print(f"[Server] Active farm: {farm_id} (idle — awaiting source selection)")


def _on_work_order(work_order: 'WorkOrder', action: str, from_status: 'Optional[WorkOrderStatus]') -> None:
    """工單掛鉤 → 目前 broker 的運維閉環（每次都重新取 ``broker``：測試會換掉它）。"""
    loop = broker._om_loop_if_enabled()
    if loop is not None:
        loop.on_work_order(work_order, action, from_status)


def _farm_clock_for_workflow(farm_id: str) -> 'Optional[datetime]':
    """工單的時間用風場時鐘（WMOM-20261129-01）：目前啟用中的風場回它的時鐘，其他風場回 None（＝實際時間）。

    Args:
        farm_id: 風場 ID。

    Returns:
        風場時鐘；不是啟用中的風場、或那座風場沒有時鐘（真實 SCADA、從來沒有 Live 讀值）時是 None。
    """
    if farm_id != broker._active_farm_id:
        return None
    return broker.farm_clock()


def _farms_for_research() -> 'list[RegistryFarm]':
    """研究台可以選的風場：登錄裡有座標的每一座（WMOM-20270102-01）。沒有座標的不列——內建排列不是真的風場。"""
    from modules.research.catalog import RegistryFarm
    from server.farm_layout import usable_layout
    from simulator.physics.turbine_physics import TurbineSpec

    found = []
    for farm in broker.farm_registry.list_farms():
        layout = usable_layout(farm.layout, farm.turbine_count)
        if layout is None:
            continue
        spec = TurbineSpec.from_farm_dict(farm.turbine_spec)
        found.append(RegistryFarm(farm.farm_id, farm.name, tuple((p.x, p.y) for p in layout.positions),
                                  spec.rated_power_kw, spec.rotor_diameter))
    return found


def _availability_for_report(farm_id: str, start: 'datetime', end: 'datetime') -> 'Optional[tuple[float, float]]':
    """報表的可用率：由運轉狀態紀錄計算（WMOM-20261125-04）。

    只算目前啟用中的風場；閉環沒開、別的風場、這段時間沒有紀錄時回 None（報表退回由工單工時推估）。

    Args:
        farm_id: 風場 ID。
        start: 期間起點。
        end: 期間終點。

    Returns:
        （時間可用率, 發電量可用率），或 None。
    """
    loop = broker._om_loop_if_enabled()
    if loop is None or farm_id != broker._active_farm_id:
        return None
    farm = loop.availability(start, end)["farm"]
    time_availability, energy_availability = farm["time_availability"], farm["energy_availability"]
    if time_availability is None or energy_availability is None:
        return None
    return float(time_availability), float(energy_availability)


def _revenue_for_report(farm_id: str, start: 'datetime', end: 'datetime') -> 'Optional[dict]':
    """報表的發電收入：運轉狀態紀錄 × 電價（WMOM-20260504-11）。條件同 ``_availability_for_report``。

    Args:
        farm_id: 風場 ID。
        start: 期間起點。
        end: 期間終點。

    Returns:
        ``{"currency", "kwh_price", "energy_kwh", "revenue", "lost_planned", "lost_unplanned", "fixed_costs",
        "work_order_labour"}``，或 None。``fixed_costs``＝這段時間的人員與設備固定成本（依紀錄的天數攤）；
        ``work_order_labour``＝帳本裡工單的人工分錄（已含在人員固定成本裡，報表不另算，WMOM-20261127-02）。
    """
    loop = broker._om_loop_if_enabled()
    if loop is None or farm_id != broker._active_farm_id:
        return None
    availability = loop.availability(start, end)
    farm = availability["farm"]
    if not farm.get("recorded_hours"):
        return None
    from modules.cost.repository.cost_ledger import CostLedgerCategory, CostLedgerSourceType
    from modules.cost.repository.cost_ledger_repository import get_cost_ledger_repository
    from modules.cost.services.simulation_costs import farm_rates, recorded_farm_days, revenue
    rates = farm_rates(farm_id, broker.farm_registry)
    fixed = loop.fixed_costs(farm_id, availability).for_days(recorded_farm_days(availability))
    labour = get_cost_ledger_repository(str(broker.storage.db_path)).summary_by_category(
        farm_id=farm_id, from_date=start, to_date=end,
        source_type=CostLedgerSourceType.WORK_ORDER).get(CostLedgerCategory.LABOUR, 0)
    return {"currency": rates.currency, "kwh_price": rates.kwh_price,
            "energy_kwh": float(farm.get("energy_kwh") or 0.0), **revenue(farm, rates),
            "fixed_costs": float(fixed["total"]), "work_order_labour": float(labour)}


def _failure_observations_for_cost(farm_id: str) -> 'Optional[FailureObservations]':
    """成本模組故障率回饋用的維修紀錄（WMOM-20261127-07）：正在運轉的仿真風場、從有紀錄到風場時鐘的現在。

    Args:
        farm_id: 風場 ID。

    Returns:
        ``failure_rates.FailureObservations``；不是啟用中的風場、閉環沒開或沒有運轉紀錄時是 None。
    """
    loop = broker._om_loop_if_enabled()
    if loop is None or farm_id != broker._active_farm_id:
        return None
    observations = loop.failure_observations(*loop.history_window())
    return observations if observations.turbine_years > 0 else None


def _env_days(name: str, default: int, minimum: int) -> int:
    """讀一個天數的環境變數；沒設用預設值，不是整數或小於下限就印警告、用預設值。

    Args:
        name: 環境變數名稱。
        default: 沒設或無效時的值。
        minimum: 允許的最小值。

    Returns:
        天數。
    """
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        value = minimum - 1
    if value < minimum or value > 36500:
        print(f"[Server] Warning: {name}={raw!r} 不是 {minimum} 到 36500 的整數，改用預設 {default}")
        return default
    return value


def _env_flag(name: str) -> bool:
    """環境變數是否為真（true / 1 / yes / on，大小寫不拘）。"""
    return os.environ.get(name, "").strip().lower() in ("true", "1", "yes", "on")


def _make_modbus_server(turbine_count: int) -> "ModbusSimServer":
    """建即時模擬的 Modbus TCP server（還沒起）；broker 在即時模擬起跑時呼叫（WMOM-20261210-09）。

    埠＝``MODBUS_PORT``（預設 5020），聽所有網路介面（docker-compose 把容器的 5020 對到主機）。建不起來
    （pymodbus 沒裝、版本不相容、``MODBUS_PORT`` 不是數字）由 broker 降級為沒有 Modbus，不擋即時模擬。
    """
    from simulator.modbus_server import ModbusSimServer
    return ModbusSimServer(port=int(os.environ.get("MODBUS_PORT", "5020")), turbine_count=turbine_count)


def activate_simulation(run_loop: bool = True, fresh: bool = False, backfill_days: float = 0.0,
                        measured_wind: Optional["MeasuredWindPlayback"] = None) -> None:
    """啟動模擬來源：起 simulator + 套風場 spec。由 ``/api/source/select`` 呼叫、可重入。

    ``fresh=True``：即使開了重啟續跑（``WMOM_LIVE_RESUME``）也不還原存檔，風場從頭開始（WMOM-20261125-03-b）。
    ``backfill_days``＞0：風場從頭開始時先補出這麼多天的歷史，再接著即時運轉（WMOM-20261126-02）；
    ``measured_wind``＝Live 起跑前就套用的實測風況序列。

    ``run_loop=True``（「即時模擬」）＝自由跑連續產資料；broker 同時起 Modbus TCP（給外部 client 讀即時值）。
    ``run_loop=False``（「產生情境」，DEC-20260720-01 PR B）＝只建 simulator 供批次生成、**不自由跑**、
    **不起 Modbus**（沒有連續即時值可讀）。source_kind 由 broker 依 run_loop 設為 simulation / scenario。
    Modbus 的起停都在 broker（``_start_modbus`` / ``_stop_modbus``，WMOM-20261210-09），這裡不碰。
    """
    farm_id = farm_registry.ensure_default_farm()
    farm = farm_registry.get_farm(farm_id)
    turbine_count = farm.turbine_count if farm else 14

    spec = None
    if farm and farm.turbine_spec:
        from simulator.physics.turbine_physics import TurbineSpec
        try:
            spec = TurbineSpec.from_farm_dict(farm.turbine_spec)
        except Exception as e:  # noqa: BLE001
            print(f"[Server] Warning: could not apply farm spec: {e}")

    # 機組規格在 Live 迴圈起跑前套上（broker 在建好模擬器、還原存檔之後才起跑）：起跑後才套的話，前面那幾步用的是
    # 預設規格，而且 update_spec 會和 Live 執行緒同時動同一台機組——回填一起跑就是全速，那段會有好幾分鐘
    broker.switch_mode(
        DataSourceConfig(mode=DataSourceMode.SIMULATION),
        SimulationConfig(turbineCount=turbine_count),
        run_loop=run_loop,
        fresh=fresh,
        backfill_days=backfill_days,
        measured_wind=measured_wind,
        turbine_spec=spec,
    )

    kind = "simulation (live free-run)" if run_loop else "scenario (batch, no free-run)"
    print(f"[Server] Simulation source active — {kind}, {turbine_count} turbines")


def activate_live(mode: DataSourceMode = DataSourceMode.OPC_DA) -> None:
    """啟動實際資料對接來源（OPC DA）。模擬器的 Modbus 由 broker 停掉。"""
    broker.switch_mode(DataSourceConfig(mode=mode))
    print(f"[Server] Live source active ({mode.value})")


app = FastAPI(
    title="Wind Farm Monitor API",
    description="Real-time wind farm monitoring with simulation and OPC DA support",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS：browser spec 禁止 `allow_origins=["*"]` 配 `allow_credentials=True` 同時生效
# （等於沒設），fix 為列舉 dev / docker localhost 來源。生產可從 env 讀。
import os as _os  # noqa: E402

_default_cors_origins = [
    "http://localhost:3100",   # Vite dev (本 repo 預設)
    "http://localhost:5173",   # Vite default
    "http://localhost:5179",   # legacy Vite (handoff doc 提的)
    "http://127.0.0.1:3100",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5179",
]
_env_cors = _os.environ.get("WMOM_CORS_ORIGINS", "").strip()
_cors_origins = (
    [o.strip() for o in _env_cors.split(",") if o.strip()]
    if _env_cors
    else _default_cors_origins
)

# methods / headers 明列（不用 ["*"]）——舊版 Starlette（< 0.19）不會把 ["*"] 展開成實際
# methods，導致 JSON POST 的 preflight（OPTIONS）在 method 檢查落空被判 400、被瀏覽器 CORS
# 擋下（GET 不觸發 preflight 故正常，只有 POST/PUT/PATCH 掛）。明列可跨 Starlette 版本穩定，
# 也是帶 credentials 時 CORS 的較安全寫法（利客戶現場部署，環境版本不一）。
CORS_ALLOW_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
# X-API-Key：對外唯讀 API（/api/ext/v1）的金鑰 header（WMOM-20261125-02）
CORS_ALLOW_HEADERS = ["Content-Type", "Authorization", "Accept", "Origin", "X-Requested-With", "X-API-Key"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=CORS_ALLOW_METHODS,
    allow_headers=CORS_ALLOW_HEADERS,
)

# 422 的回應：請求裡有 NaN / Infinity 時，FastAPI 預設的 422 編不成 JSON、變成 500（WMOM-20261210-06）
from fastapi.exceptions import RequestValidationError  # noqa: E402

from server.input_checks import validation_error_response  # noqa: E402

app.add_exception_handler(RequestValidationError, validation_error_response)

# Register routers (after app creation to avoid circular imports)
from server.routers.turbines import router as turbines_router  # noqa: E402
from server.routers.config import router as config_router  # noqa: E402
from server.routers.export import router as export_router  # noqa: E402
from server.routers.faults import router as faults_router  # noqa: E402
from server.routers.i18n import router as i18n_router  # noqa: E402
from server.routers.modbus import router as modbus_router  # noqa: E402
from server.routers.control import router as control_router  # noqa: E402
from server.routers.maintenance import router as maintenance_router  # noqa: E402
from server.routers.farms import router as farms_router  # noqa: E402
from server.routers.scenarios import router as scenarios_router  # noqa: E402
from server.routers.replay import router as replay_router  # noqa: E402
from server.routers.source import router as source_router  # noqa: E402
# WMOM-20261125-02：對外唯讀 API（外部系統以 API 金鑰取可觀測資料與警報）
from server.routers.external import router as external_router  # noqa: E402
from server.routers.operations import router as operations_router  # noqa: E402
# WMOM-20261229-01：3D 入口（匯入好的 3D 頁與它要的即時資料）
from server.routers.farm3d import router as farm3d_router  # noqa: E402

# WMOM-20260504-07 + -20260509-05: cost module routers (M2 cost API + ledger query)
from modules.cost.routers import (  # noqa: E402
    ledger_router as cost_ledger_router,
    router as cost_router,
)

# WMOM-20260504-17 / -18 / -20260509-03 / -04 / -20260505-22 / -20260505-21:
# workflow + approval + material_request + inventory + inspection_schedule + day_work_form
from modules.workflow.routers import (  # noqa: E402
    approval_router,
    day_work_form_router,
    inspection_router,
    inventory_router,
    material_request_router,
    router as workflow_router,
)

# WMOM-20260509-08: reporting router (monthly PDF + annual budget)
from modules.reporting.routers import router as reporting_router  # noqa: E402

# WMOM-20260603-01 (M5-6): knowledge router (警報 → RAG 手冊檢索)
from modules.knowledge.routers import router as knowledge_router  # noqa: E402

# WMOM-20270102-01：研究台（尾流等試算，引擎在自己的 Python 環境裡跑）
from modules.research.routers import router as research_router  # noqa: E402

# DEC-20260716-01 (M6-4): auth router（JWT 登入 + 目前身分）；非破壞式，既有 router 不受影響
from modules.auth.routers import router as auth_router  # noqa: E402

app.include_router(turbines_router)
app.include_router(config_router)
app.include_router(export_router)
app.include_router(faults_router)
app.include_router(i18n_router)
app.include_router(modbus_router)
app.include_router(control_router)
app.include_router(maintenance_router)
app.include_router(farms_router)
app.include_router(scenarios_router)
app.include_router(replay_router)
app.include_router(source_router)
app.include_router(external_router)
app.include_router(operations_router)
app.include_router(farm3d_router)
app.include_router(cost_router)
app.include_router(cost_ledger_router)
app.include_router(workflow_router)
app.include_router(approval_router)
app.include_router(material_request_router)
app.include_router(inventory_router)
app.include_router(inspection_router)
app.include_router(day_work_form_router)
app.include_router(reporting_router)
app.include_router(knowledge_router)
app.include_router(research_router)
app.include_router(auth_router)


@app.get("/api/health")
async def health():
    """Return system health status including data source mode and turbine count."""
    return {
        "status": "ok",
        "mode": broker.mode.value,
        "sourceActive": broker.source_active,
        "sourceKind": broker.source_kind,
        "turbineCount": len(broker.turbine_ids),
        "activeFarmId": broker.active_farm_id,
    }


@app.websocket("/ws/realtime")
async def websocket_realtime(ws: WebSocket):
    """即時資料的 WebSocket：每 2 秒收到全部機組目前的讀值（和 ``GET /api/turbines`` 同一份）。

    強制登入（``WMOM_AUTH_ENFORCE=true``）時要登入的 token：連上之後第一則訊息送
    ``{"type": "auth", "token": "<token>"}``，或帶 ``Authorization: Bearer`` 標頭；沒有或無效就送一則
    ``{"type": "error", "code": 4401}`` 再以 4401 關閉。``activeFaults`` 只給主管與管理員
    （``server/realtime_access.py``，WMOM-20261210-02）。之後收到的訊息一律丟掉。
    """
    await ws.accept()
    try:
        viewer = await realtime_access.authenticate(ws)
    except realtime_access.RealtimeAuthError as exc:
        await realtime_access.reject(ws, str(exc))
        return
    except realtime_access.RealtimeUnavailable as exc:  # 帳號資料庫讀不到（WMOM-20261210-04）
        await realtime_access.close_unavailable(ws, str(exc))
        return
    except WebSocketDisconnect:
        return
    ws_clients.add(ws, viewer)
    try:
        while True:
            # 連線保持開著；收到的訊息（前端的 ping、不強制登入時的 auth）丟掉
            message = await ws.receive()
            if message.get("type") == "websocket.disconnect":
                break
    except (WebSocketDisconnect, RuntimeError):  # RuntimeError：廣播那邊已經以 4401 關掉這條連線
        pass
    finally:
        ws_clients.discard(ws)


async def _ws_broadcast_loop():
    """每 2 秒把全部機組目前的讀值送給 ``/ws/realtime`` 的每一條連線（依各自的檢視範圍）。"""
    while True:
        await asyncio.sleep(2)
        if not len(ws_clients):
            continue

        turbines = broker.get_all_turbines()
        if not turbines:
            continue

        await ws_clients.broadcast(turbines)


def mount_frontend(application: FastAPI, dist_dir: Optional[str]) -> bool:
    """後端直接提供建好的前端網頁（WMOM-20261207-02，長期運轉的部署）。

    設 ``WMOM_FRONTEND_DIST``＝``frontend/dist``（``npm run build`` 的輸出）時，瀏覽器開
    ``http://<這台電腦>:8100/`` 就是前端，和 ``/api/``、``/ws/`` 同一個網址——不必另外裝 nginx。
    前端是單頁應用（畫面切換不改網址），``html=True`` 讓 ``/`` 回 ``index.html`` 就夠了。

    要在所有 API 路由之後呼叫：掛在 ``/`` 的靜態檔只接前面的路由都沒有對到的請求。``/api/``、``/ws/`` 底下
    沒有的路徑不交給靜態檔：HTTP 回和 FastAPI 一樣的 JSON 404（靜態檔對 POST 會回 405）、WebSocket 直接關閉。
    和不掛前端時唯一的差別：``/api/x/``（多一個結尾斜線）不再轉址到 ``/api/x``——目前沒有任何路由或前端的呼叫
    用到這個轉址。

    Args:
        application: FastAPI app。
        dist_dir: 前端的建置輸出資料夾（相對路徑以專案根目錄為準）；None 或空字串＝不提供前端
            （預設，前端另外跑）。

    Returns:
        有沒有掛上（資料夾裡要有 ``index.html``）。
    """
    if not dist_dir:
        return False
    from pathlib import Path

    from fastapi.responses import JSONResponse
    from fastapi.staticfiles import StaticFiles
    from starlette.types import Receive, Scope, Send
    from starlette.websockets import WebSocketClose

    class _FrontendFiles(StaticFiles):
        """前端的靜態檔；``/api/``、``/ws/`` 底下沒有對到路由的請求照 API 的樣子回 404。"""

        async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
            path = str(scope.get("path", ""))
            if scope["type"] == "websocket":
                await WebSocketClose()(scope, receive, send)
                return
            if path in ("/api", "/ws") or path.startswith(("/api/", "/ws/")):
                await JSONResponse({"detail": "Not Found"}, status_code=404)(scope, receive, send)
                return
            await super().__call__(scope, receive, send)

    dist = Path(dist_dir).expanduser()
    if not dist.is_absolute():
        dist = Path(__file__).resolve().parents[3] / dist  # 相對路徑以專案根目錄為準，不看啟動目錄
    dist = dist.resolve()
    if not (dist / "index.html").is_file():
        print(f"[frontend] WMOM_FRONTEND_DIST={dist_dir} 裡沒有 index.html，不提供前端"
              "（先在 frontend/ 執行 npm run build）")
        return False
    application.mount("/", _FrontendFiles(directory=str(dist), html=True), name="frontend")
    print(f"[frontend] 前端網頁由後端提供：{dist}")
    return True


# 放在檔案最後：所有路由都登記完了才掛
mount_frontend(app, os.environ.get("WMOM_FRONTEND_DIST", "").strip() or None)
