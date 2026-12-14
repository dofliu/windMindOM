"""Modbus TCP：用真的 Modbus client 讀暫存器（WMOM-20261210-09）。

以前兩個問題：(1) 公布的位址（``/api/modbus/registers``）比實際讀得到的多 1——讀 224 拿不到 ``WTUR_TurSt``，
在 223；(2) 切到「調閱過去情境」再切回即時模擬之後暫存器不再變，``/api/modbus/status`` 仍說在跑——舊的
server 沒停、一直佔著埠，新的綁不到埠卻把自己標成在跑。

這裡都用 pymodbus 的 client 在 127.0.0.1 實際連線讀，不看 server 內部的資料區塊：
- 每個公布的位址讀到的值＝``GET /api/turbines`` 的 ``scadaTags`` 依倍率換算的值（即時模擬、真的 broker）；
- 停掉之後同一個埠馬上起得來（連線中停也一樣）、埠被占用時 ``running`` 是 False 並寫原因；
- 切到調閱過去情境會放開埠，切回即時模擬、換風場、改機組數量之後暫存器照樣跟著新的模擬器；
- 批次產生情境時不寫（Modbus 給的是即時風場）；
- 管理端的 ``/api/modbus/start`` / ``/stop``。
"""

from __future__ import annotations

import asyncio
import math
import socket
import sys
import threading
import time
from pathlib import Path
from typing import Callable, Dict, Iterator, List

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

from pymodbus.client import ModbusTcpClient  # noqa: E402

from server.data_broker import DataBroker  # noqa: E402
from server.farm_registry import FarmRegistry  # noqa: E402
from server.models import DataSourceConfig, DataSourceMode, SimulationConfig  # noqa: E402
from server.routers import modbus as modbus_ep  # noqa: E402
from server.routers import turbines as turbines_ep  # noqa: E402
from simulator.engine import WindFarmSimulator  # noqa: E402
from simulator.modbus_server import REGISTER_MAP, ModbusSimServer  # noqa: E402
from simulator.time_utils import utc_now  # noqa: E402

HOST = "127.0.0.1"
VIBRATION_ABS_REGISTER = 249


# ── 工具 ─────────────────────────────────────────────────────────────────────


def _free_port() -> int:
    """作業系統給的一個空的埠（關掉之後馬上給 server 用）。"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((HOST, 0))
        return int(probe.getsockname()[1])


def _register_value(value: float, scale: int) -> int:
    """SCADA 值寫進暫存器之後的樣子：乘倍率、四捨五入、夾在 INT16，負數用二補數。"""
    scaled = max(-32768, min(32767, int(round(value * scale))))
    return scaled + 65536 if scaled < 0 else scaled


def _read(client: ModbusTcpClient, address: int, slave: int) -> int:
    response = client.read_holding_registers(address, 1, slave=slave)
    assert not response.isError(), f"slave {slave} 位址 {address}：{response}"
    return int(response.registers[0])


def _connect(port: int) -> ModbusTcpClient:
    client = ModbusTcpClient(HOST, port=port, timeout=3)
    assert client.connect(), f"連不上 {HOST}:{port}"
    return client


def _refuses_connections(port: int) -> bool:
    try:
        with socket.create_connection((HOST, port), timeout=1):
            return False
    except OSError:
        return True


def _published_tags() -> List[tuple]:
    """公布的位址裡對應到 SCADA tag 的那些：(位址, tag, 倍率)。"""
    return [(addr, tag, scale) for addr, tag, scale, _ in REGISTER_MAP if not tag.startswith("_")]


def _wait_until(condition: Callable[[], bool], timeout_s: float = 20.0) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.05)
    raise AssertionError("等不到條件成立")


# ── server 本身 ──────────────────────────────────────────────────────────────


@pytest.fixture
def server() -> Iterator[ModbusSimServer]:
    srv = ModbusSimServer(port=_free_port(), turbine_count=2, host=HOST)
    try:
        yield srv
    finally:
        srv.stop()


def _distinct_scada() -> Dict[str, float]:
    """每個公布的 tag 給一個不一樣的值（相鄰位址的值都不同，位址差一格一定看得出來），再加一個負值。"""
    scada: Dict[str, float] = {}
    for index, (_, tag, scale) in enumerate(_published_tags()):
        scada[tag] = (1000 + 7 * index) / scale
    scada["WYAW_YwVn1AlgnAvg5s"] = -12.3
    return scada


def test_every_published_address_reads_its_own_tag(server: ModbusSimServer) -> None:
    """function code 3 讀公布的位址，拿到的就是那個 tag（以前差一格：讀 224 是 0，``WTUR_TurSt`` 在 223）。"""
    assert server.start() is True
    scada = _distinct_scada()
    server.update_turbine("WT002", scada)
    client = _connect(server.port)
    try:
        wrong = []
        for addr, tag, scale in _published_tags():
            got = _read(client, addr, slave=2)
            if got != _register_value(scada[tag], scale):
                wrong.append(f"{addr} {tag}: {got} ≠ {_register_value(scada[tag], scale)}")
        assert wrong == []
        vibration = math.hypot(scada["WNAC_VibMsNacXDir"], scada["WNAC_VibMsNacYDir"])
        assert _read(client, VIBRATION_ABS_REGISTER, slave=2) == min(32767, round(vibration * 100))
        assert _read(client, 224, slave=1) == 0, "別台機組的暫存器不受影響"
    finally:
        client.close()


def test_status_reports_listening_only_after_the_port_is_bound(server: ModbusSimServer) -> None:
    assert server.get_status()["running"] is False
    assert server.start() is True
    status = server.get_status()
    assert status["running"] is True and status["error"] is None
    assert status["port"] == server.port and status["host"] == HOST
    assert not _refuses_connections(server.port)


def test_a_port_in_use_is_reported_not_running() -> None:
    """綁不到埠：``start()`` 回 False、``running`` 是 False、``error`` 寫原因（以前回報在跑、暫存器從此不變）。"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as squatter:
        squatter.bind((HOST, 0))
        squatter.listen(1)
        port = int(squatter.getsockname()[1])
        srv = ModbusSimServer(port=port, turbine_count=1, host=HOST)
        try:
            assert srv.start() is False
            status = srv.get_status()
            assert status["running"] is False and srv.is_running is False
            assert str(port) in (status["error"] or "")
        finally:
            srv.stop()


def test_status_is_not_running_while_the_port_is_still_being_bound(monkeypatch) -> None:
    """綁埠還沒有結果時不說在跑：綁不到的話從頭到尾都不該被看成在跑（引擎每一步看 ``is_running`` 決定寫不寫）。"""
    from pymodbus.server import ModbusTcpServer

    binding = threading.Event()
    release = threading.Event()

    async def slow_failed_listen(self: ModbusTcpServer) -> bool:
        binding.set()
        while not release.is_set():
            await asyncio.sleep(0.01)
        return False

    monkeypatch.setattr(ModbusTcpServer, "listen", slow_failed_listen)
    srv = ModbusSimServer(port=_free_port(), turbine_count=1, host=HOST)
    outcome: Dict[str, bool] = {}
    starter = threading.Thread(target=lambda: outcome.setdefault("started", srv.start()))
    starter.start()
    try:
        assert binding.wait(5)
        assert srv.is_running is False
        assert srv.get_status()["running"] is False
    finally:
        release.set()
        starter.join(10)
        srv.stop()
    assert outcome == {"started": False}
    assert srv.is_running is False


def test_a_start_that_times_out_leaves_no_server_listening(monkeypatch) -> None:
    """``start()`` 等不到開始監聽就放棄：之後才綁好的埠由背景執行緒自己關掉，不會留下沒人管、佔著埠的 server。

    以前逾時時迴圈與 server 還沒公布，``stop()`` 關不到；背景執行緒之後綁好埠，就一直服務下去。
    """
    from pymodbus.server import ModbusTcpServer

    original_listen = ModbusTcpServer.listen

    async def slow_listen(self: ModbusTcpServer) -> bool:
        await asyncio.sleep(0.3)
        return await original_listen(self)

    monkeypatch.setattr(ModbusTcpServer, "listen", slow_listen)
    srv = ModbusSimServer(port=_free_port(), turbine_count=1, host=HOST)
    srv.START_TIMEOUT_S = 0.05
    try:
        assert srv.start() is False
        assert srv.is_running is False and "0.05" in (srv.error or "")
        # start() 回來時背景執行緒已經結束（放棄後它自己關掉剛綁好的埠）
        assert _refuses_connections(srv.port)
        time.sleep(0.4)
        assert _refuses_connections(srv.port) and srv.is_running is False
        # 同一個物件之後照樣起得來、關得掉
        monkeypatch.setattr(ModbusTcpServer, "listen", original_listen)
        srv.START_TIMEOUT_S = ModbusSimServer.START_TIMEOUT_S
        assert srv.start() is True, srv.error
        assert not _refuses_connections(srv.port)
        srv.stop()
        assert _refuses_connections(srv.port)
    finally:
        srv.stop()


def test_the_same_port_can_be_reused_right_after_stop(server: ModbusSimServer) -> None:
    """``stop()`` 等埠放開才回來：連線還開著時停，馬上在同一個埠起新的也起得來。"""
    assert server.start() is True
    client = _connect(server.port)
    try:
        server.update_turbine("WT001", {"WTUR_TurSt": 7})
        assert _read(client, 224, slave=1) == 7
        server.stop()
        assert server.is_running is False
        assert _refuses_connections(server.port)
        successor = ModbusSimServer(port=server.port, turbine_count=2, host=HOST)
        try:
            assert successor.start() is True, successor.error
            successor.update_turbine("WT001", {"WTUR_TurSt": 3})
            with_new = _connect(server.port)
            try:
                assert _read(with_new, 224, slave=1) == 3
            finally:
                with_new.close()
        finally:
            successor.stop()
        # 同一個物件也能再起
        assert server.start() is True
    finally:
        client.close()


def test_two_servers_stop_independently() -> None:
    """不再用 pymodbus 的全域 ``ServerStop``（只停最後起的那一個）：每個 server 停自己的。"""
    first = ModbusSimServer(port=_free_port(), turbine_count=1, host=HOST)
    second = ModbusSimServer(port=_free_port(), turbine_count=1, host=HOST)
    try:
        assert first.start() and second.start()
        first.stop()
        assert _refuses_connections(first.port)
        assert not _refuses_connections(second.port)
        assert second.is_running
    finally:
        first.stop()
        second.stop()


# ── 跟著 broker 的即時模擬 ───────────────────────────────────────────────────


class _Factory:
    """伺服器登記的 ``modbus_factory``：只聽 127.0.0.1、用固定的埠，記下建了幾個。"""

    def __init__(self, port: int) -> None:
        self.port = port
        self.built: List[ModbusSimServer] = []

    def __call__(self, turbine_count: int) -> ModbusSimServer:
        srv = ModbusSimServer(port=self.port, turbine_count=turbine_count, host=HOST)
        self.built.append(srv)
        return srv


@pytest.fixture
def live(tmp_path: Path, monkeypatch) -> Iterator[tuple]:
    """真的 broker（暫存資料夾的風場），登記了 Modbus 的 factory；路由的 ``get_broker`` 指到它。"""
    monkeypatch.delenv("WMOM_AUTH_ENFORCE", raising=False)
    registry = FarmRegistry(data_dir=tmp_path / "data")
    broker = DataBroker(farm_registry=registry)
    factory = _Factory(_free_port())
    broker.modbus_factory = factory
    monkeypatch.setattr(modbus_ep, "get_broker", lambda: broker)
    monkeypatch.setattr(turbines_ep, "get_broker", lambda: broker)
    app = FastAPI()
    app.include_router(modbus_ep.router)
    app.include_router(turbines_ep.router)
    try:
        yield broker, factory, TestClient(app), registry
    finally:
        broker.stop()
        for srv in factory.built:
            srv.stop()


def _start_live(broker: DataBroker, turbine_count: int = 3) -> None:
    broker.switch_mode(DataSourceConfig(mode=DataSourceMode.SIMULATION),
                       SimulationConfig(turbineCount=turbine_count), run_loop=True)
    simulator = broker.simulator
    assert simulator is not None
    _wait_until(lambda: all(simulator.latest_data.get(tid) for tid in simulator.turbines))


def _assert_registers_match_rest(client: TestClient, port: int) -> None:
    """Live 迴圈停住之後：每台機組每個公布的位址＝REST 的 ``scadaTags`` 換算的值。"""
    published = client.get("/api/modbus/registers").json()
    readings = client.get("/api/turbines").json()
    assert readings, "REST 沒有讀值"
    modbus = _connect(port)
    try:
        wrong = []
        for reading in readings:
            slave = int(reading["turbineId"].replace("WT", ""))
            scada = reading["scadaTags"]
            for entry in published:
                tag = entry["scada_tag"]
                if tag is None or tag not in scada:
                    continue
                expected = _register_value(scada[tag], entry["scale"])
                got = _read(modbus, entry["address"], slave)
                if got != expected:
                    wrong.append(f"{reading['turbineId']} {entry['address']} {tag}: {got} ≠ {expected}")
        assert wrong == []
    finally:
        modbus.close()


def test_live_registers_equal_the_rest_readings(live) -> None:
    broker, factory, client, _ = live
    _start_live(broker)
    status = client.get("/api/modbus/status").json()
    assert status["running"] is True and status["port"] == factory.port and status["turbine_count"] == 3
    broker.simulator.stop_live_loop()   # 定住，REST 與 Modbus 才是同一步
    _assert_registers_match_rest(client, factory.port)


def test_switching_to_view_releases_the_port_and_back_keeps_updating(live) -> None:
    """即時模擬 → 調閱過去情境 → 即時模擬：中間放開埠；回來之後的暫存器是新的模擬器的（以前停在切走那一刻）。"""
    broker, factory, client, _ = live
    _start_live(broker)
    first = factory.built[-1]

    broker.select_view_only()
    assert first.is_running is False
    assert _refuses_connections(factory.port), "調閱過去情境時不該還在給即時模擬的暫存器"
    assert client.get("/api/modbus/status").json()["running"] is False

    _start_live(broker)
    assert len(factory.built) == 2 and factory.built[-1] is not first
    status = client.get("/api/modbus/status").json()
    assert status["running"] is True and status["error"] is None
    broker.simulator.stop_live_loop()
    _assert_registers_match_rest(client, factory.port)


@pytest.mark.parametrize("next_source", ["scenario", "opc"])
def test_other_sources_stop_modbus(live, next_source: str) -> None:
    broker, factory, client, _ = live
    _start_live(broker)
    if next_source == "scenario":
        broker.switch_mode(DataSourceConfig(mode=DataSourceMode.SIMULATION), run_loop=False)
    else:
        broker.stop()   # 實際對接的 OPC 在這台機器連不上：停掉來源就是換成它之前的那一步
    assert factory.built[-1].is_running is False
    assert _refuses_connections(factory.port)
    assert len(factory.built) == 1, "產生情境不起 Modbus"


def test_a_new_turbine_count_gets_a_server_with_that_many_slaves(live) -> None:
    """改機組數量會換掉模擬器：Modbus 也換成新的機組數（以前留著舊的 server，新的綁不到埠）。"""
    broker, factory, client, _ = live
    _start_live(broker, turbine_count=2)
    _start_live(broker, turbine_count=4)
    assert [srv.turbine_count for srv in factory.built] == [2, 4]
    assert factory.built[0].is_running is False and factory.built[1].is_running is True
    broker.simulator.stop_live_loop()
    _assert_registers_match_rest(client, factory.port)


def test_switching_farms_restarts_modbus_for_the_new_farm(live) -> None:
    broker, factory, client, registry = live
    _start_live(broker)
    registry.create_farm(farm_id="second_farm", name="Second", turbine_count=2)
    assert broker.switch_farm("second_farm") is True
    simulator = broker.simulator
    _wait_until(lambda: all(simulator.latest_data.get(tid) for tid in simulator.turbines))
    assert len(factory.built) == 2 and factory.built[-1].turbine_count == 2
    assert factory.built[0].is_running is False and factory.built[-1].is_running is True
    simulator.stop_live_loop()
    _assert_registers_match_rest(client, factory.port)


def test_a_broker_without_a_factory_opens_no_port(tmp_path: Path) -> None:
    """沒登記 factory（測試、工具直接建的 broker）：即時模擬照跑，不開埠。"""
    broker = DataBroker(farm_registry=FarmRegistry(data_dir=tmp_path))
    try:
        _start_live(broker)
        assert broker.simulator.modbus_server is None
    finally:
        broker.stop()


def test_a_factory_that_fails_degrades_to_no_modbus(live, capsys) -> None:
    """建不起來（pymodbus 版本不相容之類）：即時模擬照跑，沒有 Modbus。"""
    broker, _, _, _ = live

    def boom(turbine_count: int) -> ModbusSimServer:
        raise RuntimeError("pymodbus incompatible")

    broker.modbus_factory = boom
    _start_live(broker)
    assert broker.simulator.is_running and broker.simulator.modbus_server is None
    assert "pymodbus incompatible" in capsys.readouterr().out


def test_a_bind_failure_keeps_the_live_simulation_running(live) -> None:
    broker, factory, client, _ = live
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as squatter:
        squatter.bind((HOST, factory.port))
        squatter.listen(1)
        _start_live(broker)
        assert broker.simulator.is_running
        status = client.get("/api/modbus/status").json()
        assert status["running"] is False and str(factory.port) in status["error"]


# ── 批次產生情境不寫 ─────────────────────────────────────────────────────────


class _Recorder:
    is_running = True

    def __init__(self) -> None:
        self.updates: List[str] = []

    def update_turbine(self, turbine_id: str, scada: Dict[str, float]) -> None:
        self.updates.append(turbine_id)


def test_batch_generation_does_not_write_scenario_readings_to_modbus() -> None:
    """批次跑的是情境：寫進 Modbus 的話外部會在即時風場的暫存器上讀到情境的值（和 OPC UA 一樣不發布）。"""
    simulator = WindFarmSimulator(turbine_count=2)
    recorder = _Recorder()
    simulator.modbus_server = recorder
    readings = simulator.generate_bulk(duration_hours=60 / 3600, time_step=10.0)
    assert readings, "批次沒有產生讀值"
    assert recorder.updates == []
    simulator._run_one_step(utc_now(), 1.0)
    assert sorted(recorder.updates) == ["WT001", "WT002"], "即時的一步照樣寫"


# ── 管理端的 start / stop ───────────────────────────────────────────────────


def test_manual_start_and_stop(live) -> None:
    broker, factory, client, _ = live
    _start_live(broker)
    assert client.post("/api/modbus/start", json={}).json()["status"] == "already_running"

    assert client.post("/api/modbus/stop").json() == {"status": "stopped"}
    assert broker.simulator.modbus_server is None and _refuses_connections(factory.port)

    other_port = _free_port()
    response = client.post("/api/modbus/start", json={"port": other_port})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "started" and body["running"] is True and body["port"] == other_port
    modbus = _connect(other_port)
    modbus.close()
    client.post("/api/modbus/stop")
    assert _refuses_connections(other_port)


def test_manual_start_on_a_busy_port_is_409(live) -> None:
    broker, _, client, _ = live
    _start_live(broker)
    client.post("/api/modbus/stop")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as squatter:
        squatter.bind(("0.0.0.0", 0))
        squatter.listen(1)
        port = int(squatter.getsockname()[1])
        response = client.post("/api/modbus/start", json={"port": port})
        assert response.status_code == 409 and str(port) in response.json()["detail"]
        status = client.get("/api/modbus/status").json()
        assert status["running"] is False and str(port) in status["error"]


@pytest.mark.parametrize("kind", ["none", "view", "scenario"])
def test_manual_start_needs_the_live_simulation(live, kind: str) -> None:
    broker, _, client, _ = live
    if kind == "view":
        broker.select_view_only()
    elif kind == "scenario":
        broker.switch_mode(DataSourceConfig(mode=DataSourceMode.SIMULATION), run_loop=False)
    response = client.post("/api/modbus/start", json={"port": _free_port()})
    assert response.status_code == 409 and "即時模擬" in response.json()["detail"]


@pytest.mark.parametrize("port", [0, -1, 65536, "x"])
def test_manual_start_rejects_a_bad_port(live, port) -> None:
    _, _, client, _ = live
    assert client.post("/api/modbus/start", json={"port": port}).status_code == 422
