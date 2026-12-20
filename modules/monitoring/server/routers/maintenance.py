"""
Maintenance work order and technician management API（**舊介面**）.

Replaces the frontend mock data with real persistent storage.

這是 digiWT 時期的工單表（風場 DB 裡的 ``work_orders`` / ``technicians``），只有狀態欄位、沒有狀態機與簽核。
正式的工單在 ``modules/workflow``（``/api/workflow/work-orders``）。運維閉環（WMOM-20261125-04：跳機開單、
完工修復機組、可用率）只接正式的工單——這裡的工單完工**不會**修復模擬器裡的機組。保留是因為既有畫面
（``frontend`` 的 ``useMaintenanceData``）還在用；新功能不要接這裡。
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import Request
from modules.auth.dependencies import require_authenticated, require_role, resolve_actor_when_enforced
from modules.auth.roles import Role
from pydantic import BaseModel
from typing import Optional, List

from server.answer_access import sees_answers, visible_events

router = APIRouter(prefix="/api/maintenance", tags=["maintenance"])


def get_broker():
    """Return the shared DataBroker instance from the main app module."""
    from server.app import broker
    return broker


# ── Request / Response Models ──

class CreateWorkOrderRequest(BaseModel):
    turbineId: int
    turbineName: str
    faultDescription: str
    technicianId: Optional[int] = None


class UpdateWorkOrderRequest(BaseModel):
    status: Optional[str] = None   # OPEN, IN_PROGRESS, COMPLETED
    notes: Optional[str] = None
    photos: Optional[List[str]] = None  # base64 strings


class UpdateTechnicianRequest(BaseModel):
    status: str  # ON_DUTY, OFF_DUTY, DISPATCHED


class CreateTechnicianRequest(BaseModel):
    name: str
    status: str = "ON_DUTY"


# ── Work Order Endpoints ──

# WMOM-20260716-05h-2：檢視＝任何登入者
@router.get(
    "/work-orders",
    dependencies=[Depends(require_authenticated())],
)
async def list_work_orders(
    status: Optional[str] = Query(None, description="Filter by status"),
    turbine_id: Optional[int] = Query(None, description="Filter by turbine"),
    limit: int = Query(100, ge=1, le=1000),
):
    """List all work orders, newest first."""
    storage = get_broker().storage
    orders = storage.query_work_orders(status=status, turbine_id=turbine_id, limit=limit)
    return {"count": len(orders), "data": orders}


# WMOM-20260716-05h-2：建單／改單＝主管
@router.post(
    "/work-orders",
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def create_work_order(req: CreateWorkOrderRequest):
    """Create a new work order and optionally dispatch a technician."""
    storage = get_broker().storage
    wo = storage.create_work_order(
        turbine_id=req.turbineId,
        turbine_name=req.turbineName,
        fault_description=req.faultDescription,
        technician_id=req.technicianId,
    )

    # If technician assigned, set them to DISPATCHED
    if req.technicianId is not None:
        storage.update_technician(req.technicianId, status="DISPATCHED")

    # Record event
    get_broker().record_event(
        event_type="operator",
        source="maintenance",
        title="Work order created",
        turbine_id=f"WT{req.turbineId:03d}",
        detail=f"WO {wo['id']}: {req.faultDescription}",
        payload={"workOrderId": wo["id"], "turbineId": req.turbineId, "technicianId": req.technicianId},
    )
    return wo


# WMOM-20260716-05h-2：檢視＝任何登入者
@router.get(
    "/work-orders/{work_order_id}",
    dependencies=[Depends(require_authenticated())],
)
async def get_work_order(work_order_id: str):
    """Get a single work order by ID."""
    storage = get_broker().storage
    wo = storage.get_work_order(work_order_id)
    if not wo:
        raise HTTPException(404, f"Work order {work_order_id} not found")
    return wo


# WMOM-20260716-05h-2：建單／改單＝主管
@router.patch(
    "/work-orders/{work_order_id}",
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def update_work_order(work_order_id: str, req: UpdateWorkOrderRequest):
    """Update work order status, notes, or photos."""
    storage = get_broker().storage
    wo = storage.get_work_order(work_order_id)
    if not wo:
        raise HTTPException(404, f"Work order {work_order_id} not found")

    updates = {}
    if req.status is not None:
        if req.status not in ("OPEN", "IN_PROGRESS", "COMPLETED"):
            raise HTTPException(400, f"Invalid status: {req.status}")
        updates["status"] = req.status
    if req.notes is not None:
        updates["notes"] = req.notes
    if req.photos is not None:
        updates["photos"] = req.photos

    updated = storage.update_work_order(work_order_id, **updates)

    # If completed, release technician
    if req.status == "COMPLETED" and wo.get("technician_id"):
        storage.update_technician(wo["technician_id"], status="ON_DUTY")

    # Record event
    if req.status:
        get_broker().record_event(
            event_type="operator",
            source="maintenance",
            title=f"Work order {req.status.lower()}",
            turbine_id=f"WT{wo.get('turbine_id', 0):03d}" if wo.get("turbine_id") else None,
            detail=f"WO {work_order_id} status changed to {req.status}",
            payload={"workOrderId": work_order_id, "status": req.status},
        )

    return updated


# ── Technician Endpoints ──

# WMOM-20260716-05h-2：檢視＝任何登入者
@router.get(
    "/technicians",
    dependencies=[Depends(require_authenticated())],
)
async def list_technicians():
    """List all technicians."""
    storage = get_broker().storage
    techs = storage.query_technicians()
    return {"count": len(techs), "data": techs}


# WMOM-20260716-05h-2：建單／改單＝主管
@router.post(
    "/technicians",
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def create_technician(req: CreateTechnicianRequest):
    """Create a new technician."""
    storage = get_broker().storage
    tech = storage.create_technician(req.name, req.status)
    return tech


# WMOM-20260716-05h-2：建單／改單＝主管
@router.patch(
    "/technicians/{technician_id}/status",
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def update_technician_status(technician_id: int, req: UpdateTechnicianRequest):
    """Update technician duty status."""
    storage = get_broker().storage
    if req.status not in ("ON_DUTY", "OFF_DUTY", "DISPATCHED"):
        raise HTTPException(400, f"Invalid status: {req.status}")
    updated = storage.update_technician(technician_id, status=req.status)
    if not updated:
        raise HTTPException(404, f"Technician {technician_id} not found")
    return updated


# ── Multi-Turbine Event Comparison ──

# WMOM-20260716-05h-2：檢視＝任何登入者
@router.get(
    "/events/compare",
    dependencies=[Depends(require_authenticated())],
)
async def compare_turbine_events(
    request: Request,
    turbine_ids: str = Query(..., description="Comma-separated turbine IDs (e.g. WT001,WT002,WT003)"),
    start: Optional[str] = Query(None, description="ISO datetime start"),
    end: Optional[str] = Query(None, description="ISO datetime end"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    limit: int = Query(500, ge=1, le=5000),
):
    """Compare events across multiple turbines side-by-side.

    Returns events grouped by turbine for timeline comparison.

    強制登入時答案只給主管與管理員（WMOM-20261210-16）：其他角色只拿到可觀測事件（PLC 事件與運轉狀態轉換），
    風場層的事件（風況 / 電網設定——可能是出題者排的干擾）不給。
    """
    full = sees_answers(resolve_actor_when_enforced(request))
    tid_list = [t.strip() for t in turbine_ids.split(",") if t.strip()]
    if not tid_list:
        raise HTTPException(400, "At least one turbine_id is required")
    if len(tid_list) > 14:
        raise HTTPException(400, "Maximum 14 turbines for comparison")

    storage = get_broker().storage
    result = {}
    all_events = []

    for tid in tid_list:
        events = storage.query_events(turbine_id=tid, start=start, end=end, limit=limit,
                                      exclude_scenario_sessions=True,  # 情境事件不混進 Live（WMOM-20261021-04）
                                      observable_only=not full)
        if not full:
            events = visible_events(events)
        if event_type:
            events = [e for e in events if e.get("event_type") == event_type]
        result[tid] = events
        for ev in events:
            ev["_turbine_id"] = tid
            all_events.append(ev)

    # Also get farm-wide events (turbine_id is NULL)
    farm_events = storage.query_events(turbine_id=None, start=start, end=end, limit=limit,
                                       exclude_scenario_sessions=True) if full else []
    if event_type:
        farm_events = [e for e in farm_events if e.get("event_type") == event_type]

    # Build timeline: merge all events sorted by time
    all_events.sort(key=lambda e: e.get("timestamp", ""), reverse=True)

    # Summary statistics
    summary = {}
    for tid in tid_list:
        tid_events = result[tid]
        summary[tid] = {
            "total": len(tid_events),
            "by_type": {},
        }
        for ev in tid_events:
            et = ev.get("event_type", "other")
            summary[tid]["by_type"][et] = summary[tid]["by_type"].get(et, 0) + 1

    return {
        "turbines": tid_list,
        "per_turbine": result,
        "farm_events": farm_events,
        "timeline": all_events[:limit],
        "summary": summary,
    }
