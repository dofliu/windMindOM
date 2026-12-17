"""資料來源選擇（WMOM-20260719-04, DEC-20260719-01 #3）。

開機不再自動啟動來源；使用者登入後選定才啟動。本檔驗證：
1. broker 狀態機：fresh=未選、select_view_only=已選但不起來源、stop=清空。
2. /api/source 端點：status 反映狀態、select view/未知 mode、enforce 下需登入。

不觸發真 simulation/live 啟動（會起背景執行緒 + Modbus port）——那兩條只驗 broker 狀態轉移
與端點路由，實際 activate_* 於 app 整合層運行。
"""

from __future__ import annotations

import secrets
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

from server.data_broker import DataBroker  # noqa: E402
from server.farm_registry import FarmRegistry  # noqa: E402
from server.storage import Storage  # noqa: E402
from server.routers import source as source_module  # noqa: E402
from server.routers.source import router as source_router  # noqa: E402


@pytest.fixture
def broker(tmp_path):
    # FarmRegistry 隔離到 tmp（比照 test_farm_registry_is_offshore 慣例，不碰共用 data/farms.db）。
    # 不手動覆蓋 .storage——否則會遮蔽 select_view_only 的 storage re-point（Must-fix регресія）。
    return DataBroker(farm_registry=FarmRegistry(data_dir=tmp_path))


def test_view_only_reads_active_farm_scenarios(tmp_path):
    """Must-fix：開機後第一個動作就是「調閱過去情境」時，storage 必須指向 active farm 的 DB
    （而非 __init__ 預設的 legacy 路徑），否則已存在的情境 list 不出來——即 #4「情境調不回來」
    以新根因重現。"""
    reg = FarmRegistry(data_dir=tmp_path)
    farm_id = reg.ensure_default_farm()
    farm_db = str(reg.get_farm_db_path(farm_id))

    # 直接在 active farm 的 DB 塞一個情境
    farm_storage = Storage(db_path=farm_db)
    sid = farm_storage.create_session(
        data_source="simulation", turbine_count=3,
        config={"kind": Storage.SCENARIO_KIND, "name": "颱風接近測試"},
    )

    # 全新 broker，第一動作即調閱過去情境
    b = DataBroker(farm_registry=reg)
    b.select_view_only()

    assert b.storage._db_path == farm_db, "view 後 storage 必須指向 active farm DB（非 legacy 預設）"
    assert any(s["id"] == sid for s in b.storage.list_scenarios()), "已存在的情境必須調得回來"


# ─── broker 狀態機 ─────────────────────────────────────────────────────────

def test_fresh_broker_has_no_active_source(broker):
    """開機（未選）：source_active False、kind None → 前端會顯示選擇頁。"""
    assert broker.source_active is False
    assert broker.source_kind is None


def test_select_view_only_marks_active_without_starting_a_source(broker):
    """調閱過去情境：標記已選、但**不**起任何來源（simulator 保持 None、不產資料）。"""
    broker.select_view_only()
    assert broker.source_active is True
    assert broker.source_kind == "view"
    assert broker.simulator is None


def test_stop_clears_source_flags(broker):
    broker.select_view_only()
    broker.stop()
    assert broker.source_active is False
    assert broker.source_kind is None


# ─── 產生情境不自由跑（WMOM-20260720-07 / DEC-20260720-01 PR B）──────────────────

def test_start_scenario_mode_creates_simulator_without_freerun_loop(broker):
    """產生情境（run_loop=False）：建 simulator 供批次生成，但**不起自由跑迴圈**（不持續產資料）；
    source_kind=scenario。這是「情境＝凍結資料集」的核心——選了不會一直產新資料。"""
    from server.models import DataSourceConfig, DataSourceMode

    broker.start(DataSourceConfig(mode=DataSourceMode.SIMULATION), run_loop=False)
    try:
        assert broker.simulator is not None, "情境模式仍需 simulator 供批次生成"
        assert broker.simulator.is_running is False, "情境模式不該有自由跑迴圈"
        assert broker.source_kind == "scenario"
        assert broker.source_active is True
    finally:
        broker.stop()


def test_start_simulation_mode_runs_freerun_loop(broker):
    """即時模擬（run_loop=True，預設）：起自由跑迴圈、source_kind=simulation（與情境對照）。"""
    from server.models import DataSourceConfig, DataSourceMode

    broker.start(DataSourceConfig(mode=DataSourceMode.SIMULATION), run_loop=True)
    try:
        assert broker.simulator is not None and broker.simulator.is_running is True
        assert broker.source_kind == "simulation"
    finally:
        broker.stop()


def test_get_all_turbines_empty_in_scenario_before_first_generate(broker):
    """Must-fix（PR #147 review）：scenario 模式下 simulator 已建但**尚未跑過任何 step**時，
    engine 的 latest_data 是「每台機組→空 dict」佔位。get_all_turbines() 必須跳過空 output 回空清單，
    而非讓 _sim_output_to_reading({}) 把每台 turbine_id 都 fallback 成常數 'WT001'、回 N 筆重複假資料
    （會餵給 /api/turbines、farm-status、WS 廣播）。turbineCount=3 → 少了防線會回 3 筆假 WT001。"""
    from server.models import DataSourceConfig, DataSourceMode, SimulationConfig

    broker.start(
        DataSourceConfig(mode=DataSourceMode.SIMULATION),
        SimulationConfig(turbineCount=3),
        run_loop=False,
    )
    try:
        assert broker.simulator is not None and broker.simulator.is_running is False
        assert broker.get_all_turbines() == [], "尚未生成前不該回任何（更不該回重複假 WT001）資料"
        # 與 get_turbine() 既有 `if output:` 防線一致：單機查詢空 output 亦回 None。
        assert broker.get_turbine("WT001") is None
    finally:
        broker.stop()


def test_stop_returns_promptly_after_maintenance_started(broker):
    """Should-fix（PR #147 review）：maintenance thread 的週期睡眠改為可中斷（Event.wait）後，
    start() 過一次再 stop() 應近乎瞬間完成，而非固定卡到 join timeout（舊 time.sleep(300) 害每次
    切換來源的 stop() 都卡滿 5 秒）。門檻取 3 秒：舊 bug 精確 5.0s、修好後 ~0s，區隔充裕。"""
    import time as _t
    from server.models import DataSourceConfig, DataSourceMode

    broker.start(DataSourceConfig(mode=DataSourceMode.SIMULATION), run_loop=False)
    t0 = _t.time()
    broker.stop()
    elapsed = _t.time() - t0
    assert elapsed < 3.0, f"stop() 應近乎瞬間（maintenance 睡眠可中斷）；實測 {elapsed:.2f}s"


# ─── pause_live_for_batch（WMOM-20260720-01：批次期間暫停 Live 的共用 context）──────

def test_pause_live_for_batch_noop_without_simulator(broker):
    """view / idle（simulator 為 None）→ context 安全 no-op（yield False、不拋）。
    對應 generate-bulk 在無 simulator 時由端點自身回 400 的分支。"""
    assert broker.simulator is None
    with broker.pause_live_for_batch() as was:
        assert was is False


def test_pause_live_for_batch_stops_during_and_restores_after(broker):
    """有在跑的 Live simulator → 進 context 時 thread 停掉、離開 context 時恢復（新 thread）。
    這是 config.py/faults.py 批次端點賴以「批次全程無第二個 writer」的共用機制。"""
    from simulator.engine import WindFarmSimulator

    sim = WindFarmSimulator(turbine_count=1)
    broker.simulator = sim
    sim.start(time_step=0.02)
    assert sim.is_running and sim._thread.is_alive()

    with broker.pause_live_for_batch() as was:
        inside_alive = sim._thread.is_alive()
    assert was is True
    assert inside_alive is False, "context 內 Live thread 應已停（無並行 writer）"
    assert sim.is_running and sim._thread.is_alive(), "離開 context 應恢復 Live 自由跑"
    sim.stop()


# ─── 端點 ──────────────────────────────────────────────────────────────────

@pytest.fixture
def client(broker, monkeypatch):
    monkeypatch.setattr(source_module, "get_broker", lambda: broker)
    app = FastAPI()
    app.include_router(source_router)
    return TestClient(app)


def test_status_reports_idle_before_selection(client):
    r = client.get("/api/source/status")
    assert r.status_code == 200
    assert r.json()["active"] is False


def test_select_view_activates_view_only(client, broker):
    r = client.post("/api/source/select", json={"mode": "view"})
    assert r.status_code == 200
    body = r.json()
    assert body["active"] is True and body["kind"] == "view"
    assert broker.simulator is None
    assert client.get("/api/source/status").json() == {"active": True, "kind": "view", "mode": None}


def test_select_unknown_mode_returns_400(client):
    assert client.post("/api/source/select", json={"mode": "banana"}).status_code == 400


def test_select_scenario_activates_simulation_without_freerun(client, monkeypatch):
    """mode=scenario → activate_simulation(run_loop=False)（產生情境不自由跑）。"""
    called = {}
    monkeypatch.setattr(
        "server.app.activate_simulation",
        lambda run_loop=True: called.__setitem__("run_loop", run_loop),
    )
    r = client.post("/api/source/select", json={"mode": "scenario"})
    assert r.status_code == 200
    assert called.get("run_loop") is False


def test_select_simulation_activates_freerun(client, monkeypatch):
    """mode=simulation → activate_simulation(run_loop=True)（即時模擬自由跑；與 scenario 對照）。"""
    called = {}
    monkeypatch.setattr(
        "server.app.activate_simulation",
        lambda run_loop=True, fresh=False: called.update(run_loop=run_loop, fresh=fresh),
    )
    r = client.post("/api/source/select", json={"mode": "simulation"})
    assert r.status_code == 200
    assert called.get("run_loop") is True
    assert called.get("fresh") is False, "預設接著上次的風場狀態跑（有開重啟續跑時）"


def test_select_simulation_can_ask_for_a_fresh_farm(client, monkeypatch):
    """mode=simulation + fresh=true → 不還原存檔、風場從頭開始（WMOM-20261125-03-b）。"""
    called = {}
    monkeypatch.setattr(
        "server.app.activate_simulation",
        lambda run_loop=True, fresh=False: called.update(run_loop=run_loop, fresh=fresh),
    )
    r = client.post("/api/source/select", json={"mode": "simulation", "fresh": True})
    assert r.status_code == 200
    assert called == {"run_loop": True, "fresh": True}


def test_status_enforced_requires_auth(client, monkeypatch):
    """enforce 開 + 無 token → 401（來源選擇端點確實掛了 require_authenticated）。"""
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    assert client.get("/api/source/status").status_code == 401


def test_select_live_requires_supervisor(client, monkeypatch):
    """實際對接（live）比照 farm-activate 需 SUPERVISOR 以上——employee 被擋（在啟動前就 403）。"""
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    from modules.auth.tokens import create_access_token

    tok = create_access_token(subject="u1", role="employee", name="E")
    r = client.post(
        "/api/source/select",
        json={"mode": "live"},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert r.status_code == 403


def test_select_live_allows_supervisor(client, monkeypatch):
    """positive path：SUPERVISOR 通過角色閘門（activate_live 以 no-op mock，避免真 OPC 連線）。

    守住「角色判斷若被寫壞成連 SUPERVISOR 都擋，測試會抓到」——與 negative test 成對。
    """
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    monkeypatch.setattr("server.app.activate_live", lambda: None)
    from modules.auth.tokens import create_access_token

    tok = create_access_token(subject="u2", role="supervisor", name="S")
    r = client.post(
        "/api/source/select",
        json={"mode": "live"},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert r.status_code == 200


# ─── Modbus：broker 跟著即時模擬起停（WMOM-20260720-01、WMOM-20261210-09）──────────────
# 建不起來時降級、綁埠失敗、切換來源之後照常更新的情況用真的 Modbus client 驗，在 test_modbus_server.py。


class _FakeModbus:
    """``modbus_factory`` 回傳的 server：記下有沒有起、停。"""

    host = "127.0.0.1"
    port = 0
    error = None

    def __init__(self, turbine_count: int) -> None:
        self.turbine_count = turbine_count
        self.is_running = False

    def start(self) -> bool:
        self.is_running = True
        return True

    def stop(self) -> None:
        self.is_running = False


class _FakeFactory:
    def __init__(self) -> None:
        self.built: list = []

    def __call__(self, turbine_count: int) -> _FakeModbus:
        server = _FakeModbus(turbine_count)
        self.built.append(server)
        return server


@pytest.fixture
def app_broker(tmp_path, monkeypatch):
    """把 server.app 的 module-global broker/farm_registry 換成 tmp 隔離實例，讓
    activate_simulation（直接引用 module global，非經 get_broker()）能安全在測試中真跑其函式體。"""
    from server import app as app_module

    reg = FarmRegistry(data_dir=tmp_path)
    b = DataBroker(farm_registry=reg)
    monkeypatch.setattr(app_module, "broker", b)
    monkeypatch.setattr(app_module, "farm_registry", reg)
    try:
        yield app_module, b
    finally:
        b.stop()


def test_activate_simulation_scenario_skips_modbus(app_broker):
    """產生情境（run_loop=False）：不起 Modbus（情境沒有連續的即時值可供外部 Modbus client 讀），且
    source_kind=scenario、simulator 不自由跑。守住「拿掉 guard 讓 Modbus 永遠嘗試啟動」的 mutation。"""
    app_module, b = app_broker
    factory = _FakeFactory()
    b.modbus_factory = factory

    app_module.activate_simulation(run_loop=False)

    assert factory.built == [], "產生情境不該起 Modbus"
    assert b.source_kind == "scenario"
    assert b.simulator is not None and b.simulator.is_running is False
    assert b.simulator.modbus_server is None


def test_activate_simulation_freerun_starts_modbus(app_broker):
    """即時模擬（run_loop=True）：對照組——起 Modbus 一次（機組數＝風場的）、source_kind=simulation、
    simulator 自由跑。與 scenario test 成對，守住「guard 不會誤吞正常的 Modbus 啟動」。"""
    app_module, b = app_broker
    factory = _FakeFactory()
    b.modbus_factory = factory

    app_module.activate_simulation(run_loop=True)

    assert len(factory.built) == 1, "即時模擬應起 Modbus 一次"
    server = factory.built[0]
    assert server.is_running and b.simulator.modbus_server is server
    assert server.turbine_count == len(b.simulator.turbines)
    assert b.source_kind == "simulation"
    assert b.simulator is not None and b.simulator.is_running is True


@pytest.mark.parametrize("switch", ["view", "scenario", "live_again", "turbine_count", "farm"])
def test_every_source_switch_stops_the_old_modbus(app_broker, switch):
    """會換掉或拿掉模擬器的路都停掉舊的 server（WMOM-20261210-09：以前切到調閱過去情境不停，舊的一直佔著埠）；
    又是即時模擬的話起新的。"""
    from server.models import DataSourceConfig, DataSourceMode, SimulationConfig

    app_module, b = app_broker
    factory = _FakeFactory()
    b.modbus_factory = factory
    app_module.activate_simulation(run_loop=True)
    old = factory.built[0]

    if switch == "view":
        b.select_view_only()
    elif switch == "scenario":
        app_module.activate_simulation(run_loop=False)
    elif switch == "live_again":
        app_module.activate_simulation(run_loop=True)
    elif switch == "turbine_count":
        b.switch_mode(DataSourceConfig(mode=DataSourceMode.SIMULATION), SimulationConfig(turbineCount=2))
    else:
        b.farm_registry.create_farm(farm_id="other_farm", name="Other", turbine_count=2)
        assert b.switch_farm("other_farm")

    assert old.is_running is False, "舊的 Modbus server 沒有停"
    restarted = switch in ("live_again", "turbine_count", "farm")
    assert len(factory.built) == (2 if restarted else 1)
    if restarted:
        assert factory.built[1].is_running and b.simulator.modbus_server is factory.built[1]
        assert factory.built[1].turbine_count == len(b.simulator.turbines)


def test_starting_again_without_stop_replaces_the_server(broker):
    """沒經過 ``stop`` 直接再 ``start``：建新模擬器之前照樣停掉舊的 server（不然新的綁不到埠）。"""
    from server.models import DataSourceConfig, DataSourceMode

    factory = _FakeFactory()
    broker.modbus_factory = factory
    try:
        broker.start(DataSourceConfig(mode=DataSourceMode.SIMULATION), run_loop=True)
        broker.start(DataSourceConfig(mode=DataSourceMode.SIMULATION), run_loop=True)
        assert [server.is_running for server in factory.built] == [False, True]
        assert broker.simulator.modbus_server is factory.built[1]
    finally:
        broker.stop()
    assert factory.built[1].is_running is False


def test_make_modbus_server_uses_the_modbus_port(monkeypatch):
    """伺服器的 factory：埠＝``MODBUS_PORT``、聽所有介面（docker-compose 把容器的 5020 對到主機），還沒起。"""
    from server import app as app_module

    monkeypatch.setenv("MODBUS_PORT", "5099")
    server = app_module._make_modbus_server(3)
    assert (server.port, server.host, server.turbine_count, server.is_running) == (5099, "0.0.0.0", 3, False)


def test_server_lifespan_registers_the_modbus_factory_before_autostart(monkeypatch):
    """伺服器啟動時登記 Modbus 的 factory——在自動啟動即時模擬之前，開機就起的即時模擬才有 Modbus；關閉時拿掉。"""
    import asyncio

    import anyio

    from server import app as app_module

    class _Registry:
        def migrate_legacy_db(self, _path):
            return None

        def ensure_default_farm(self) -> str:
            return "ft_farm"

    class _Broker:
        _om_loop = None
        simulator = None
        modbus_factory = None

        def stop(self) -> None:
            return None

    seen_at_autostart = []

    async def _idle() -> None:
        await asyncio.sleep(3600)

    broker = _Broker()
    monkeypatch.setattr(app_module, "farm_registry", _Registry())
    monkeypatch.setattr(app_module, "broker", broker)
    monkeypatch.setattr(app_module, "_apply_continuous_run_settings",
                        lambda _farm_id: seen_at_autostart.append(broker.modbus_factory))
    monkeypatch.setattr(app_module, "_ws_broadcast_loop", _idle)
    monkeypatch.delenv("WMOM_OPCUA_ENABLE", raising=False)

    async def run() -> None:
        async with app_module.lifespan(app_module.app):
            assert broker.modbus_factory is app_module._make_modbus_server
        assert broker.modbus_factory is None

    anyio.run(run)
    assert seen_at_autostart == [app_module._make_modbus_server]


# ─── 持續運轉的設定：環境變數（WMOM-20261125-03-b）──────────────────────────────

@pytest.mark.parametrize("value,expected", [
    ("true", True), ("TRUE", True), (" 1 ", True), ("yes", True), ("on", True),
    ("", False), ("false", False), ("0", False), ("no", False), ("enabled", False),
])
def test_env_flag_values(monkeypatch, value, expected):
    from server import app as app_module
    monkeypatch.setenv("WMOM_TEST_FLAG", value)
    assert app_module._env_flag("WMOM_TEST_FLAG") is expected


def test_continuous_run_is_off_by_default(app_broker, monkeypatch):
    """兩個環境變數都沒設：不存檔、不自動啟動（開機仍等人選來源，WMOM-20260719-04 的行為不變）。"""
    app_module, b = app_broker
    monkeypatch.delenv("WMOM_LIVE_RESUME", raising=False)
    monkeypatch.delenv("WMOM_AUTOSTART_SOURCE", raising=False)
    b.checkpoint_enabled = True  # 確認真的被設回 False，而不是沿用舊值
    app_module._apply_continuous_run_settings("farm")
    assert b.checkpoint_enabled is False and b.source_active is False and b.simulator is None


def test_autostart_starts_the_live_simulation(app_broker, monkeypatch):
    app_module, b = app_broker
    monkeypatch.setenv("WMOM_LIVE_RESUME", "true")
    monkeypatch.setenv("WMOM_AUTOSTART_SOURCE", "Simulation")
    app_module._apply_continuous_run_settings("farm")
    assert b.checkpoint_enabled is True
    assert b.source_kind == "simulation" and b.simulator is not None and b.simulator.is_running
    assert b.simulator._checkpoint_sink is not None, "開了續跑：Live 迴圈會定期存檔"


def test_autostart_failure_leaves_the_server_idle(app_broker, monkeypatch, capsys):
    """自動啟動出錯（存檔、風場設定……）不能讓伺服器起不來：留在未選來源的狀態。"""
    app_module, b = app_broker
    monkeypatch.setenv("WMOM_AUTOSTART_SOURCE", "simulation")

    def boom(run_loop: bool = True, fresh: bool = False) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(app_module, "activate_simulation", boom)
    app_module._apply_continuous_run_settings("farm")
    out = capsys.readouterr().out
    assert "自動啟動即時模擬失敗" in out and "awaiting source selection" in out
    assert b.source_active is False


@pytest.mark.parametrize("hot,total,expected", [
    (None, None, (3, 183, 183)),      # 預設：SQLite 留 3 天、總共半年（DEC-20261125-01）
    ("7", "30", (7, 30, 30)),
    ("2", "0", (2, 0, 2)),            # 0＝不歸檔，只留熱資料天數
    ("10", "5", (10, 5, 10)),         # 總天數不會比熱資料天數短
    ("0", "-1", (3, 183, 183)),       # 超出範圍：用預設值
    ("abc", "1.5", (3, 183, 183)),
])
def test_retention_days_come_from_the_environment(app_broker, monkeypatch, capsys, hot, total, expected):
    """保留期可設定（WMOM-20261125-03-c）：熱資料天數與總天數；無效的值印警告、用預設值。"""
    app_module, b = app_broker
    monkeypatch.delenv("WMOM_AUTOSTART_SOURCE", raising=False)
    for name, value in (("WMOM_RAW_HOT_DAYS", hot), ("WMOM_RAW_RETENTION_DAYS", total)):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)
    app_module._apply_continuous_run_settings("farm")
    assert (b.raw_hot_days, b.archive_days, b.raw_retention_days) == expected
    warned = "改用預設" in capsys.readouterr().out
    assert warned is (hot in ("0", "abc"))


def test_storage_endpoints_report_and_run_retention(app_broker, monkeypatch):
    """管理端看得到保留期與歸檔的摘要；手動維護走 broker 的例行工作（歸檔、清理、循環保存）。"""
    import asyncio

    from server.routers import config as config_ep

    _, b = app_broker
    monkeypatch.setattr(config_ep, "get_broker", lambda: b)
    b.raw_hot_days, b.archive_days = 2, 90
    stats = asyncio.run(config_ep.get_storage_stats())
    assert (stats["raw_retention_days"], stats["raw_hot_days"]) == (90, 2)
    assert stats["archive"] == {"days": 0, "rows": 0, "bytes": 0, "first_day": None, "last_day": None,
                                "archived_through": None, "hot_from": None}
    calls = []
    monkeypatch.setattr(b, "run_retention", lambda: calls.append(1) or {
        "archived": ["2026-01-01"], "pruned": [], "raw_delete_before": None, "cleanup": {"deleted_raw": 0}})
    result = asyncio.run(config_ep.run_maintenance())
    assert calls == [1] and result["cleanup"] == {"deleted_raw": 0}, "cleanup 欄位照舊，前端不用改"
    assert result["retention"]["archived"] == ["2026-01-01"] and "archive" in result and "stats" in result


def test_unknown_autostart_value_is_ignored(app_broker, monkeypatch, capsys):
    app_module, b = app_broker
    monkeypatch.setenv("WMOM_AUTOSTART_SOURCE", "live")  # 實接不自動啟動（會對外握手）
    app_module._apply_continuous_run_settings("farm")
    assert b.source_active is False and "不支援" in capsys.readouterr().out


# ─── 切走 live 的角色檢查（WMOM-20260720-04 (2)）───────────────────────────────
# 起 live 需 SUPERVISOR，但切走 live（回 simulation/scenario/view）之前無角色檢查——
# 前端 #144 的二次確認只防手滑，不防任何登入者直接呼叫 API 斷現場連線。切走與起 live 對稱。

def test_switch_away_from_live_requires_supervisor(client, broker, monkeypatch):
    """目前來源是 live，employee 想切回 simulation → 403（在真的呼叫 activate_simulation 前就擋）。"""
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    broker._source_active = True
    broker._source_kind = "live"
    called = {"v": False}
    monkeypatch.setattr("server.app.activate_simulation", lambda run_loop=True, fresh=False: called.__setitem__("v", True))
    from modules.auth.tokens import create_access_token

    tok = create_access_token(subject="u3", role="employee", name="E")
    r = client.post(
        "/api/source/select",
        json={"mode": "simulation"},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert r.status_code == 403
    assert called["v"] is False, "被角色閘門擋下前不該真的切換來源"
    assert broker.source_kind == "live", "403 時來源不該被動到"


def test_switch_away_from_live_to_view_requires_supervisor(client, broker, monkeypatch):
    """切到 view（僅調閱過去情境）一樣算「切走 live」，同等敏感，同樣需 SUPERVISOR。"""
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    broker._source_active = True
    broker._source_kind = "live"
    from modules.auth.tokens import create_access_token

    tok = create_access_token(subject="u4", role="employee", name="E")
    r = client.post(
        "/api/source/select",
        json={"mode": "view"},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert r.status_code == 403
    assert broker.source_kind == "live"


def test_switch_away_from_live_allows_supervisor(client, broker, monkeypatch):
    """positive path：SUPERVISOR 切走 live 應成功——守住「角色判斷被寫壞成連 SUPERVISOR 都擋」。"""
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    broker._source_active = True
    broker._source_kind = "live"
    monkeypatch.setattr("server.app.activate_simulation", lambda run_loop=True, fresh=False: None)
    from modules.auth.tokens import create_access_token

    tok = create_access_token(subject="u5", role="supervisor", name="S")
    r = client.post(
        "/api/source/select",
        json={"mode": "simulation"},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert r.status_code == 200


def test_switch_between_non_live_sources_does_not_require_supervisor(client, broker, monkeypatch):
    """對照組：目前不是 live 時選即時模擬，一般登入者即可——不該被「切走 live」的檢查誤擋。

    （原本切到 view；WMOM-20261210-16 起 view / scenario 是情境庫的入口、只給主管，見下面的測試。）
    """
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    called = {}
    monkeypatch.setattr(
        "server.app.activate_simulation",
        lambda run_loop=True, fresh=False: called.update(run_loop=run_loop, fresh=fresh),
    )
    broker._source_active = True
    broker._source_kind = "view"
    from modules.auth.tokens import create_access_token

    tok = create_access_token(subject="u6", role="employee", name="E")
    r = client.post(
        "/api/source/select",
        json={"mode": "simulation"},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert r.status_code == 200
    assert called == {"run_loop": True, "fresh": False}


# ─── 情境庫的入口與從頭開始要主管（WMOM-20261210-16、WMOM-20261217-01）──────────────


@pytest.mark.parametrize("role", ["employee", "leader", "treasury"])
@pytest.mark.parametrize("body", [{"mode": "view"}, {"mode": "scenario"}, {"mode": "simulation", "fresh": True}],
                         ids=["view", "scenario", "simulation-fresh"])
def test_scenario_sources_and_a_fresh_farm_need_a_supervisor(client, broker, monkeypatch, role, body):
    """調閱 / 產生情境（題庫）與「風場從頭開始」（丟掉累積的狀態）：其他角色 403，而且什麼都沒做。"""
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    called = []
    monkeypatch.setattr("server.app.activate_simulation", lambda run_loop=True, fresh=False: called.append(fresh))
    from modules.auth.tokens import create_access_token

    tok = create_access_token(subject="u7", role=role, name="X")
    r = client.post("/api/source/select", json=body, headers={"Authorization": f"Bearer {tok}"})

    assert r.status_code == 403
    assert called == [] and broker.source_kind is None


@pytest.mark.parametrize("role", ["supervisor", "admin"])
def test_a_supervisor_can_start_a_fresh_farm(client, monkeypatch, role):
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    called = []
    monkeypatch.setattr("server.app.activate_simulation", lambda run_loop=True, fresh=False: called.append(fresh))
    from modules.auth.tokens import create_access_token

    tok = create_access_token(subject="u8", role=role, name="S")
    r = client.post("/api/source/select", json={"mode": "simulation", "fresh": True},
                    headers={"Authorization": f"Bearer {tok}"})

    assert r.status_code == 200
    assert called == [True]


def test_without_enforced_login_a_fresh_farm_is_open_as_before(client, monkeypatch):
    """不強制登入（開發、教學）：照舊不用 token。"""
    monkeypatch.delenv("WMOM_AUTH_ENFORCE", raising=False)
    called = []
    monkeypatch.setattr("server.app.activate_simulation", lambda run_loop=True, fresh=False: called.append(fresh))

    r = client.post("/api/source/select", json={"mode": "simulation", "fresh": True})

    assert r.status_code == 200 and called == [True]


# ─── 已經在跑的即時模擬再選一次（審查找到：等於不帶 fresh 的從頭開始）────────────────


class _RunningSimulator:
    """只回答「Live 迴圈在不在轉」的假模擬器。"""

    def __init__(self, running: bool = True) -> None:
        self.is_running = running

    def stop(self) -> None:
        self.is_running = False


def _select_simulation_as(client, monkeypatch, role):
    """強制登入下以某個角色選「即時模擬」（不帶 fresh）；回 (回應, activate_simulation 被叫了幾次)。"""
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    called = []
    monkeypatch.setattr("server.app.activate_simulation", lambda run_loop=True, fresh=False: called.append(fresh))
    from modules.auth.tokens import create_access_token

    tok = create_access_token(subject="u9", role=role, name="R")
    r = client.post("/api/source/select", json={"mode": "simulation"}, headers={"Authorization": f"Bearer {tok}"})
    return r, called


@pytest.mark.parametrize("role", ["employee", "leader", "treasury"])
def test_reselecting_a_running_simulation_does_not_rebuild_it_for_staff(client, broker, monkeypatch, role):
    """即時模擬在跑時，主管以外的角色再選一次：200、模擬器還是原來那一個（沒開重啟續跑時重建＝從頭開始）。"""
    simulator = _RunningSimulator()
    broker._source_active, broker._source_kind, broker.simulator = True, "simulation", simulator

    r, called = _select_simulation_as(client, monkeypatch, role)

    assert r.status_code == 200 and r.json() == {"status": "ok", "active": True, "kind": "simulation"}
    assert called == [] and broker.simulator is simulator and simulator.is_running


@pytest.mark.parametrize("role", ["supervisor", "admin"])
def test_a_supervisor_reselecting_a_running_simulation_restarts_it_as_before(client, broker, monkeypatch, role):
    broker._source_active, broker._source_kind, broker.simulator = True, "simulation", _RunningSimulator()

    r, called = _select_simulation_as(client, monkeypatch, role)

    assert r.status_code == 200 and called == [False]


@pytest.mark.parametrize("kind,running", [("simulation", False), ("scenario", True), ("view", True), (None, True)])
def test_staff_can_still_start_the_simulation_when_it_is_not_running(client, broker, monkeypatch, kind, running):
    """沒有在跑的即時模擬（還沒選來源、Live 迴圈停著、目前是情境 / 調閱）：照舊由任何登入者啟動。"""
    broker._source_active, broker._source_kind = kind is not None, kind
    broker.simulator = _RunningSimulator(running) if kind in ("simulation", "scenario") else None

    r, called = _select_simulation_as(client, monkeypatch, "employee")

    assert r.status_code == 200 and called == [False]


def test_without_enforced_login_reselecting_restarts_as_before(client, broker, monkeypatch):
    monkeypatch.delenv("WMOM_AUTH_ENFORCE", raising=False)
    broker._source_active, broker._source_kind, broker.simulator = True, "simulation", _RunningSimulator()
    called = []
    monkeypatch.setattr("server.app.activate_simulation", lambda run_loop=True, fresh=False: called.append(fresh))

    r = client.post("/api/source/select", json={"mode": "simulation"})

    assert r.status_code == 200 and called == [False]
