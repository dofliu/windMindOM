"""
Modbus TCP Simulator Server — exposes physics model data via Modbus registers.

Register map aligned to: docs/1040610-Z72_PLC_OPC_TAG_1040510.xlsx
Sheet: "Modbus標籤對應(from Bachmann)"

Each turbine gets its own Modbus slave ID (1-based).
External SCADA software (WinCC, InTouch, Bachmann M-OPC) can connect directly.

暫存器位址＝通訊協定上的位址（PDU address，0 起算，WMOM-20261210-09）：function code 3 讀 224 拿到
``WTUR_TurSt``，和 ``REGISTER_MAP`` / ``/api/modbus/registers`` 公布的一樣；用 1 起算的工具（Modicon 的 4xxxx）
是 40225。寫入走 slave context 的 ``setValues``，和讀取走同一套位址換算——不要改回直接寫資料區塊
（pymodbus 預設會把請求的位址加 1，直接寫區塊的話讀到的會差一格）。

每個 server 自己開一個事件迴圈（不用 pymodbus 的 ``StartTcpServer`` / ``ServerStop``：那兩個共用一個全域的
「目前的 server」，停的時候只等 0.1 秒）。``start()`` 等到真的開始監聽才回來、綁不到埠回 False；``stop()``
等埠放開才回來，馬上在同一個埠起新的 server 不會撞到。

Usage:
    server = ModbusSimServer(port=5020)
    server.start()          # True＝開始監聽；False＝綁不到埠，原因在 server.error
    server.update_turbine("WT001", scada_dict)  # called by engine each step
    server.stop()
"""

import asyncio
import threading
import logging
from typing import Dict, Optional, List

from pymodbus.datastore import ModbusServerContext, ModbusSequentialDataBlock

# Compatible with pymodbus 3.5+ (ModbusSlaveContext) and 3.12+ (ModbusDeviceContext)
try:
    from pymodbus.datastore import ModbusDeviceContext as _SlaveContext
except ImportError:
    from pymodbus.datastore import ModbusSlaveContext as _SlaveContext

logger = logging.getLogger(__name__)


# ─── Register map: SCADA tag → Modbus HoldingRegister address ───────────
# Based on "Modbus標籤對應(from Bachmann)" sheet
# Values are stored as INT16 (×10 or ×100 scaling for decimals)

# Each entry: (register_address, scada_tag_id, scale_factor, description_zh)
REGISTER_MAP: List[tuple] = [
    # ── Control (Coils 1-6, mapped to HR 1-6 as read-only status) ──
    (1, "_coil_start", 1, "遠端起動命令"),
    (2, "_coil_stop", 1, "遠端停車命令"),
    (3, "_coil_reset", 1, "遠端復位命令"),

    # ── Parameters (HR 100-122) ──
    # These are config values, not live data — skip for now

    # ── Live data (HR 200+) ──
    (224, "WTUR_TurSt", 1, "風機當前狀態 (1-9)"),
    (228, "WROT_RotSpd", 100, "輪轂轉速 (×100 RPM)"),
    (229, "_hub_angle", 1, "輪轂角度"),
    (230, "WROT_PtAngValBl1", 10, "葉片1角度 (×10 deg)"),
    (231, "WROT_PtAngValBl2", 10, "葉片2角度 (×10 deg)"),
    (232, "WROT_PtAngValBl3", 10, "葉片3角度 (×10 deg)"),
    (233, "_pitch_motor_cur1", 10, "變槳電機1電流"),
    (234, "_pitch_motor_cur2", 10, "變槳電機2電流"),
    (235, "_pitch_motor_cur3", 10, "變槳電機3電流"),
    (236, "_overspeed_mon", 100, "超速感測器轉速"),
    (241, "_yaw_state", 1, "偏航狀態 (1-6)"),
    (243, "WYAW_YwVn1AlgnAvg5s", 10, "5秒偏航排列平均值 (×10 deg)"),
    (244, "WNAC_VibMsNacXDir", 100, "X方向振動值 (×100 mm/s)"),
    (245, "WNAC_VibMsNacYDir", 100, "Y方向振動值 (×100 mm/s)"),
    (246, "WYAW_CabWup", 10, "扭纜角度 (×10 turns)"),
    (247, "WYAW_YwBrkHyPrs", 10, "液壓制動壓力 (×10 bar)"),
    (248, "WMET_WSpeedNac", 10, "機艙風速 (×10 m/s)"),
    (249, "_vib_abs", 100, "振動絕對值 (×100)"),
    (250, "_atm_pressure", 10, "大氣壓力 (×10 hPa)"),

    # ── Converter (HR 251-292) ──
    (251, "_cnv_ctrl_state", 1, "變頻器控制狀態"),
    (255, "WGEN_GnCurMs", 1, "變頻器電網側電流 (A)"),  # low 16 bits
    (261, "WGEN_GnVtgMs", 1, "變頻器電網側電壓 (V)"),  # low 16 bits
    (267, "WTUR_TotPwrAt", 1, "變頻器電網側有功功率 (kW)"),  # low 16 bits
    (273, "WCNV_CnvGnPwr", 1, "變頻器發電機側功率 (kW)"),
    (274, "WCNV_CnvGnFrq", 100, "發電機運行頻率 (×100 Hz)"),
    (275, "WGEN_GnCurMs", 1, "發電機電流 (A)"),  # duplicate for compat
    (276, "_gen_torque", 10, "發電機轉矩"),
    (277, "WCNV_CnvCabinTmp", 10, "變頻器入口溫度 (×10 °C)"),
    (278, "_cnv_outlet_tmp", 10, "變頻器出口溫度"),
    (279, "WCNV_IGCTWtrPres1", 10, "變頻器入口壓力 (×10 bar)"),
    (280, "WCNV_IGCTWtrPres2", 10, "變頻器出口壓力 (×10 bar)"),
    (290, "_gen_power_limit", 10, "發電機功率限幅值"),
    (291, "_reactive_power_sp", 10, "無功功率設定值"),
    (292, "_hub_rpm_power_calc", 100, "輪轂轉速功率計算值"),

    # ── Status registers (HR 400-411) ──
    (400, "_cooling_status", 1, "水冷系統狀態"),
    (402, "_cnv_status", 1, "變頻器狀態"),
    (404, "_gen_status", 1, "發電機狀態"),
    (405, "_rotor_status1", 1, "葉輪運行狀態1"),
    (406, "_rotor_status2", 1, "葉輪運行狀態2"),
    (410, "_turbine_run_status", 1, "風機運行狀態"),
    (411, "_yaw_status_bits", 1, "偏航狀態"),

    # ── Temperature registers (HR 501-517) ──
    (501, "WGEN_GnStaTmp1", 10, "發電機定子溫度1 (×10 °C)"),
    (502, "WGEN_GnStaTmp2", 10, "發電機定子溫度2 (×10 °C)"),
    (503, "_gen_stator_tmp3", 10, "發電機定子溫度3"),
    (504, "_gen_stator_tmp4", 10, "發電機定子溫度4"),
    (505, "_gen_stator_tmp5", 10, "發電機定子溫度5"),
    (506, "_gen_stator_tmp6", 10, "發電機定子溫度6"),
    (507, "WGEN_GnAirTmp1", 10, "發電機空氣溫度1 (×10 °C)"),
    (508, "_gen_air_tmp2", 10, "發電機空氣溫度2"),
    (509, "WGEN_GnBrgTmp1", 10, "主軸承溫度1 (×10 °C)"),
    (510, "WGEN_GnBrgTmp2", 10, "主軸承溫度2 (×10 °C)"),
    (511, "WROT_RotTmp", 10, "輪轂溫度 (×10 °C)"),
    (512, "WROT_RotCabTmp", 10, "輪轂控制櫃溫度 (×10 °C)"),
    (513, "WNAC_NacTmp", 10, "機艙溫度 (×10 °C)"),
    (514, "WNAC_NacCabTmp", 10, "機艙控制櫃溫度 (×10 °C)"),
    (515, "_cnv_inu_tmp", 10, "變頻器INU溫度"),
    (516, "_cnv_isu_tmp", 10, "變頻器ISU溫度"),
    (517, "WCNV_IGCTWtrTmp", 10, "變頻器INU RMIO溫度 (×10 °C)"),

    # ── Counters (HR 550-553) ──
    (550, "_cable_turns", 10, "扭纜圈數"),
    (551, "_pitch_motor_pwr1", 10, "變槳電機1功率估算"),
    (552, "_pitch_motor_pwr2", 10, "變槳電機2功率估算"),
    (553, "_pitch_motor_pwr3", 10, "變槳電機3功率估算"),

    # ── Event registers (HR 600-634) ──
    # EventWord bit fields — skipped for now, driven by fault engine
]

# Build lookup: register_addr → (scada_tag, scale)
_REG_LOOKUP: Dict[int, tuple] = {}
for addr, tag, scale, _ in REGISTER_MAP:
    if not tag.startswith('_'):
        _REG_LOOKUP[addr] = (tag, scale)

# Max register address needed
_MAX_REG = max(addr for addr, _, _, _ in REGISTER_MAP) + 10

# 讀保持暫存器（function code 3）：寫入也用這個碼，走和讀取同一套位址換算
_FC_HOLDING_REGISTERS = 3


class ModbusSimServer:
    """
    Modbus TCP server backed by the physics engine.

    Each turbine = one slave ID (WT001 → slave 1, WT002 → slave 2, ...).
    All data in Holding Registers (function code 3).
    """

    # 等 server 開始監聽、等它停好的上限（秒）；綁埠與關閉都是幾毫秒的事
    START_TIMEOUT_S = 5.0
    STOP_TIMEOUT_S = 5.0

    def __init__(self, port: int = 5020, turbine_count: int = 14, host: str = "0.0.0.0"):
        self.host = host
        self.port = port
        self.turbine_count = turbine_count
        self._running = False
        self._error: Optional[str] = None
        # start / stop 互斥：start 等到開始監聽（或失敗）才放開，stop 不會插在中間
        self._lifecycle_lock = threading.Lock()
        # 背景執行緒公布「在監聽了」與 start() 逾時放棄，兩件事互斥：不是 start() 看得到它、關得掉，
        # 就是它看到已經放棄、自己關掉（不會留下一個沒人管、佔著埠的 server）
        self._publish_lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._server: Optional[object] = None
        self._server_context: Optional[ModbusServerContext] = None

        # Build device contexts (one per turbine = one slave ID)
        slaves: Dict[int, _SlaveContext] = {}
        for i in range(1, turbine_count + 1):
            hr = ModbusSequentialDataBlock(0, [0] * (_MAX_REG + 1))
            slaves[i] = _SlaveContext(
                di=ModbusSequentialDataBlock(0, [0] * 10),
                co=ModbusSequentialDataBlock(0, [0] * 10),
                hr=hr,
                ir=ModbusSequentialDataBlock(0, [0] * 10),
            )
        # Compatible: pymodbus <3.7 uses 'slaves=', >=3.7 uses 'devices='
        try:
            self._server_context = ModbusServerContext(devices=slaves, single=False)
        except TypeError:
            self._server_context = ModbusServerContext(slaves=slaves, single=False)

    def start(self) -> bool:
        """在背景執行緒起 Modbus TCP server，等到真的開始監聽（或失敗）才回來。

        Returns:
            有沒有開始監聽。綁不到埠（被占用、沒有權限）回 False，原因在 ``error``；``is_running`` 只在
            真的在監聽時是 True（WMOM-20261210-09：以前一呼叫就設成 True，綁埠失敗也照樣回報在跑）。
        """
        with self._lifecycle_lock:
            if self._running:
                return True
            self._join_finished_thread()
            self._error = None
            ready = threading.Event()
            cancelled = threading.Event()
            self._thread = threading.Thread(
                target=self._run_server, args=(ready, cancelled), daemon=True,
                name=f"modbus-tcp-{self.port}",
            )
            self._thread.start()
            if not ready.wait(self.START_TIMEOUT_S):
                with self._publish_lock:
                    # 還沒公布的話，背景執行緒之後看到這個就自己關掉；已經公布的話下面關得到它
                    cancelled.set()
                self._error = f"Modbus server 沒有在 {self.START_TIMEOUT_S:g} 秒內開始監聽"
                self._shutdown_locked()
                return False
            if self._running:
                logger.info(f"[Modbus] TCP server listening on {self.host}:{self.port} "
                            f"({self.turbine_count} slaves)")
            else:
                logger.warning(f"[Modbus] TCP server not started: {self._error}")
            return self._running

    def _run_server(self, ready: threading.Event, cancelled: threading.Event) -> None:
        """背景執行緒：這個 server 自己的事件迴圈，``stop()`` 之後才結束。"""
        try:
            asyncio.run(self._serve(ready, cancelled))
        except Exception as exc:  # noqa: BLE001  背景執行緒裡的錯誤記下來，由 status 回報
            if not cancelled.is_set():
                self._error = f"{type(exc).__name__}: {exc}"
            logger.error(f"[Modbus] Server error: {exc}")
        finally:
            # 已經放棄的那一次不動共用的狀態：之後可能有新的一次 start() 在用（放棄時由 start() 收拾）
            if not cancelled.is_set():
                self._running = False
                self._loop = None
                self._server = None
            ready.set()

    async def _serve(self, ready: threading.Event, cancelled: threading.Event) -> None:
        """建 server、監聽，一直服務到 ``shutdown()``。

        監聽成功之後才把迴圈與 server 公布給 ``stop()``（關閉只會碰到已經在監聽的 server，不會插在綁埠的
        中間）；``start()`` 先逾時放棄了的話不公布、自己把剛綁好的埠關掉。
        """
        from pymodbus.server import ModbusTcpServer

        if cancelled.is_set():
            return
        # pymodbus 的 server 要在跑著的事件迴圈裡建
        server = ModbusTcpServer(self._server_context, address=(self.host, self.port))
        # 3.6 起叫 listen()，3.5 叫 transport_listen()；兩個都是綁不到埠時回 False（不丟例外）
        listen = getattr(server, "listen", None) or getattr(server, "transport_listen")
        if not await listen():
            if not cancelled.is_set():
                self._error = f"無法在 {self.host}:{self.port} 監聽（埠被占用或沒有權限）"
            await server.shutdown()
            return
        listener = server.transport   # asyncio 的 Server：關閉時 pymodbus 會把這個欄位清掉，先留著
        with self._publish_lock:
            published = not cancelled.is_set()
            if published:
                self._loop = asyncio.get_running_loop()
                self._server = server
                self._running = True
        if not published:
            await server.shutdown()
            await self._close_late_connections(listener)
            return
        ready.set()
        await server.serving
        await self._close_late_connections(listener)

    @staticmethod
    async def _shutdown(server: object) -> None:
        """在 server 自己的迴圈上關閉：先讓已經接受、還在建立中的連線建好，再關。

        asyncio 接受連線分兩步（接受、下一輪才建 transport 並掛到 server 上）；兩步之間關掉 server 的話，
        那條連線的 transport 建不起來，回收時 asyncio 丟例外（Python 3.13：``Server._wakeup`` 的 TypeError）、
        socket 晚關。
        """
        for _ in range(3):
            await asyncio.sleep(0)
        await server.shutdown()

    @staticmethod
    async def _close_late_connections(listener: object) -> None:
        """關閉之後收尾：pymodbus 沒關到的連線也關掉，transport 在迴圈結束前關好。

        pymodbus 關連線時，還沒拿到 transport 的那幾條（關閉當下才建立好）會一直開著。先讓還沒跑的 callback
        跑完，再關掉還掛在 server 上的連線（``close_clients``，Python 3.13 起才有）。
        """
        for _ in range(3):
            await asyncio.sleep(0)
        close_clients = getattr(listener, "close_clients", None)
        if close_clients is not None:
            close_clients()
            for _ in range(3):
                await asyncio.sleep(0)

    def stop(self) -> None:
        """停掉 server，等埠放開、背景執行緒結束才回來（之後馬上在同一個埠起新的不會撞到）。"""
        with self._lifecycle_lock:
            was_running = self._running
            self._shutdown_locked()
        if was_running:
            logger.info("[Modbus] Server stopped")

    def _shutdown_locked(self) -> None:
        """關掉 server 並等執行緒結束；呼叫端要拿著 ``_lifecycle_lock``。"""
        thread, loop, server = self._thread, self._loop, self._server
        if thread is not None and thread.is_alive() and loop is not None and server is not None:
            try:
                future = asyncio.run_coroutine_threadsafe(self._shutdown(server), loop)
                future.result(timeout=self.STOP_TIMEOUT_S)
            except Exception as exc:  # noqa: BLE001  迴圈已經在收尾（自己結束了）：下面照樣等執行緒
                logger.warning(f"[Modbus] Shutdown did not complete cleanly: {exc}")
        self._join_finished_thread()
        self._running = False
        self._loop = None
        self._server = None

    def _join_finished_thread(self) -> None:
        """等上一個背景執行緒結束（它結束時監聽的 socket 已經關了）。"""
        thread = self._thread
        if thread is not None:
            thread.join(timeout=self.STOP_TIMEOUT_S)
            if thread.is_alive():
                logger.warning("[Modbus] Server thread did not finish in time")
            self._thread = None

    def update_turbine(self, turbine_id: str, scada: Dict[str, float]):
        """
        Update Modbus registers for a turbine from SCADA output dict.

        Args:
            turbine_id: e.g. "WT001" → slave ID 1
            scada: flat dict from TurbinePhysicsModel.step()
        """
        if not self._server_context:
            return

        try:
            slave_id = int(turbine_id.replace("WT", ""))
        except ValueError:
            return

        try:
            ctx = self._server_context[slave_id]
        except Exception:
            return

        # 寫進 slave context（不是直接寫資料區塊）：和讀取同一套位址換算，公布的位址＝讀得到的位址
        for addr, (tag, scale) in _REG_LOOKUP.items():
            val = scada.get(tag)
            if val is not None:
                # Scale and clamp to INT16 range
                scaled = int(round(val * scale))
                scaled = max(-32768, min(32767, scaled))
                # pymodbus uses unsigned, convert signed to unsigned
                if scaled < 0:
                    scaled = scaled + 65536
                try:
                    ctx.setValues(_FC_HOLDING_REGISTERS, addr, [scaled])
                except Exception:
                    pass

        # Also fill in derived values from SCADA data
        # Vibration absolute = sqrt(x² + y²)
        vx = scada.get("WNAC_VibMsNacXDir", 0)
        vy = scada.get("WNAC_VibMsNacYDir", 0)
        vib_abs = (vx**2 + vy**2) ** 0.5
        try:
            ctx.setValues(_FC_HOLDING_REGISTERS, 249, [min(32767, int(round(vib_abs * 100)))])
        except Exception:
            pass

    def get_status(self) -> dict:
        """Return Modbus TCP server status including port, turbine count, and register count.

        ``running`` 只在真的在監聽時是 True；``error``＝最近一次起不來的原因（綁不到埠之類），起來了是 None。
        """
        return {
            "running": self._running,
            "host": self.host,
            "port": self.port,
            "turbine_count": self.turbine_count,
            "register_count": len(REGISTER_MAP),
            "error": self._error,
        }

    @property
    def error(self) -> Optional[str]:
        """最近一次起不來的原因；在監聽或還沒起過時是 None。"""
        return self._error

    @property
    def is_running(self) -> bool:
        """Whether the server is listening (set only after the port was bound)."""
        return self._running

    @staticmethod
    def get_register_map() -> List[dict]:
        """Return the register map for documentation/API."""
        return [
            {
                "address": addr,
                "scada_tag": tag if not tag.startswith('_') else None,
                "internal_name": tag if tag.startswith('_') else None,
                "scale": scale,
                "description": desc,
            }
            for addr, tag, scale, desc in REGISTER_MAP
        ]
