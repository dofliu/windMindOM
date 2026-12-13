"""Modbus TCP simulator server control API.

暫存器位址＝通訊協定上的位址（0 起算，WMOM-20261210-09）：``/registers`` 列的 224 就是 function code 3 讀 224；
用 1 起算的工具（Modicon 的 4xxxx）是 40225。server 由 broker 跟著即時模擬起停；這裡的 start / stop 是管理端
手動的（換來源之後照樣由 broker 重起）。
"""

import asyncio

from fastapi import APIRouter, Depends, HTTPException
from modules.auth.dependencies import require_authenticated, require_role
from modules.auth.roles import Role
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/modbus", tags=["modbus"])


def get_broker():
    """Return the shared DataBroker instance from the main app module."""
    from server.app import broker
    return broker


class ModbusStartRequest(BaseModel):
    port: int = Field(5020, ge=1, le=65535)


# WMOM-20260716-05h-2：檢視＝任何登入者
@router.get(
    "/status",
    dependencies=[Depends(require_authenticated())],
)
async def modbus_status():
    """Get Modbus server status.

    ``running`` 只在真的在監聽時是 True；綁不到埠時是 False，``error`` 寫原因（WMOM-20261210-09）。
    """
    b = get_broker()
    if not b.simulator:
        return {"running": False, "message": "Simulator not running"}
    if not b.simulator.modbus_server:
        return {"running": False, "message": "Modbus server not created"}
    return b.simulator.modbus_server.get_status()


# WMOM-20260716-05h-2：modbus 起停＝系統管理員（infra）
@router.post(
    "/start",
    dependencies=[Depends(require_role(Role.ADMIN))],
)
async def modbus_start(req: ModbusStartRequest):
    """Start the Modbus TCP simulator server (live simulation only).

    目前不是即時模擬、或綁不到埠時回 409 與原因（WMOM-20261210-09：以前一律回 started，狀態也說在跑）。
    """
    b = get_broker()
    current = b.simulator.modbus_server if b.simulator else None
    if current is not None and current.is_running:
        return {"status": "already_running", **current.get_status()}
    try:
        # 綁埠要等幾毫秒（最多幾秒）：不佔住事件迴圈
        server = await asyncio.to_thread(b.start_modbus, req.port)
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    if not server.is_running:
        raise HTTPException(409, f"Modbus server 沒有起來：{server.error}")
    return {"status": "started", **server.get_status()}


# WMOM-20260716-05h-2：modbus 起停＝系統管理員（infra）
@router.post(
    "/stop",
    dependencies=[Depends(require_role(Role.ADMIN))],
)
async def modbus_stop():
    """Stop the Modbus TCP simulator server (waits until the port is released)."""
    b = get_broker()
    await asyncio.to_thread(b.stop_modbus)
    return {"status": "stopped"}


# WMOM-20260716-05h-2：檢視＝任何登入者
@router.get(
    "/registers",
    dependencies=[Depends(require_authenticated())],
)
async def get_register_map():
    """Get the Modbus register map (for documentation).

    ``address``＝通訊協定上的位址（0 起算）：function code 3 讀這個位址就是這個 tag。
    """
    from simulator.modbus_server import ModbusSimServer
    return ModbusSimServer.get_register_map()
