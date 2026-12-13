"""
Wind Farm management API — CRUD, activate, clone.
"""

import asyncio
import re

from fastapi import APIRouter, Depends, HTTPException

from modules.auth.dependencies import require_authenticated, require_role
from modules.auth.roles import Role
from server.batch_state import reject_during_batch
from server.farm_registry import FarmIdConflict
from server.input_checks import InputError, check_spec, check_spec_fields, check_turbine_count

router = APIRouter(prefix="/api/farms", tags=["farms"])


def _get_registry():
    from server.app import farm_registry
    return farm_registry


def _get_broker():
    from server.app import broker
    return broker


def _sanitize_id(name: str) -> str:
    """Convert a display name to a valid farm_id slug."""
    s = re.sub(r"[^\w\s-]", "", name.lower())
    s = re.sub(r"[\s]+", "_", s.strip())
    return s[:60] or "farm"


def _checked_farm_spec(spec: object) -> dict:
    """建風場 / 改風場的 ``turbine_spec``：依 ``TurbineSpec`` 的欄位、型別與上下限檢查（WMOM-20261210-06）。

    存進風場的是整份規格（之後每次啟動都用它建模擬器），所以 None 只能給可以是 None 的欄位，
    合併預設值之後還要 切入 < 額定 < 切出。

    Raises:
        InputError: 不認得的欄位、型別不對、超出範圍或風速順序不對。
    """
    from simulator.physics.turbine_physics import TurbineSpec

    cleaned = check_spec_fields(spec, partial=False)  # type: ignore[arg-type]  # 不是 Mapping 時它丟 InputError
    check_spec(TurbineSpec.from_dict(cleaned))
    return cleaned


# ── List / Get ──────────────────────────────────────────────────────────

@router.get(
    "",
    # WMOM-20260716-05h-2：檢視＝任何登入者
    dependencies=[Depends(require_authenticated())],
)
async def list_farms():
    """List all wind farm projects."""
    reg = _get_registry()
    farms = reg.list_farms()
    active_id = reg.get_active_farm_id()
    return {
        "active_farm_id": active_id,
        "farms": [f.to_dict() | {"is_active": f.farm_id == active_id} for f in farms],
    }


@router.get(
    "/active",
    # WMOM-20260716-05h-2：檢視＝任何登入者
    dependencies=[Depends(require_authenticated())],
)
async def get_active_farm():
    """Get the currently active wind farm."""
    reg = _get_registry()
    farm_id = reg.get_active_farm_id()
    if not farm_id:
        raise HTTPException(404, "No active farm")
    farm = reg.get_farm(farm_id)
    return farm.to_dict() | {"is_active": True}


@router.get(
    "/{farm_id}",
    # WMOM-20260716-05h-2：檢視＝任何登入者
    dependencies=[Depends(require_authenticated())],
)
async def get_farm(farm_id: str):
    """Get details of a specific wind farm."""
    farm = _get_registry().get_farm(farm_id)
    if not farm:
        raise HTTPException(404, f"Farm not found: {farm_id}")
    active_id = _get_registry().get_active_farm_id()
    return farm.to_dict() | {"is_active": farm_id == active_id}


# ── Create ──────────────────────────────────────────────────────────────

@router.post(
    "",
    # WMOM-20260716-05h-2：farm 建立＝主管
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def create_farm(body: dict):
    """Create a new wind farm project.

    Required: name
    Optional: farm_id, turbine_count, preset, turbine_spec,
              wind_profile, grid_profile, location, description,
              timezone（IANA 名稱，預設 Asia/Taipei；模擬的日夜 / 季節循環依此當地時刻）
    """
    reg = _get_registry()
    name = body.get("name")
    if not name:
        raise HTTPException(400, "name is required")

    farm_id = body.get("farm_id") or _sanitize_id(name)
    # 只差大小寫也算已有（Windows / macOS 上是同一個資料夾）；ID 本身不合法的由 reg.create_farm 回 400
    existing = reg.find_farm_id(farm_id) if isinstance(farm_id, str) else None
    if existing is not None:
        raise HTTPException(409, str(FarmIdConflict(farm_id, existing)))

    preset_name = body.get("preset")
    try:  # 機組數 1–100、規格依 TurbineSpec 的欄位與型別（WMOM-20261210-06：以前 turbine_count=-3 也建）
        turbine_count = check_turbine_count(body.get("turbine_count", 14))
        turbine_spec = {} if preset_name else _checked_farm_spec(body.get("turbine_spec") or {})
    except InputError as exc:
        raise HTTPException(400, str(exc)) from exc
    if preset_name:
        from simulator.physics.turbine_physics import TURBINE_PRESETS
        if preset_name not in TURBINE_PRESETS:
            raise HTTPException(404, f"Unknown preset: {preset_name}. Available: {list(TURBINE_PRESETS.keys())}")
        turbine_spec = TURBINE_PRESETS[preset_name].to_dict()

    try:  # ValueError：無效的時區名稱，或 farm_id 不是合法的風場 ID（WMOM-20261210-03）
        farm = reg.create_farm(
            farm_id=farm_id,
            name=name,
            turbine_count=turbine_count,
            turbine_spec=turbine_spec,
            wind_profile=body.get("wind_profile", {}),
            grid_profile=body.get("grid_profile", {}),
            layout=body.get("layout", {}),
            location=body.get("location", ""),
            description=body.get("description", ""),
            is_offshore=bool(body.get("is_offshore", False)),
            timezone=body.get("timezone"),
        )
    except FarmIdConflict as exc:  # 檢查之後、建立之前別人建了同名的
        raise HTTPException(409, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {"status": "created", "farm": farm.to_dict()}


# ── Update ──────────────────────────────────────────────────────────────

@router.patch(
    "/{farm_id}",
    # WMOM-20260716-05h-2：farm 編輯＝主管
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def update_farm(farm_id: str, body: dict):
    """Update farm metadata (name, description, location, turbine_spec, timezone, etc.).

    時區變更在下次啟動該風場的模擬時生效。``turbine_spec`` 和建風場一樣檢查（WMOM-20261210-06）。
    """
    if body.get("turbine_spec") is not None:
        try:
            body = {**body, "turbine_spec": _checked_farm_spec(body["turbine_spec"])}
        except InputError as exc:
            raise HTTPException(400, str(exc)) from exc
    try:
        farm = _get_registry().update_farm(farm_id, **body)
    except ValueError as exc:  # 無效的時區名稱 / is_offshore 型別
        raise HTTPException(400, str(exc))
    if not farm:
        raise HTTPException(404, f"Farm not found: {farm_id}")
    return {"status": "updated", "farm": farm.to_dict()}


# ── Delete ──────────────────────────────────────────────────────────────

@router.delete(
    "/{farm_id}",
    # WMOM-20260716-05h-2：刪 farm＝系統管理員（破壞性）
    dependencies=[Depends(require_role(Role.ADMIN))],
)
async def delete_farm(farm_id: str):
    """Delete a wind farm and all its data. Requires confirmation."""
    reg = _get_registry()
    if reg.get_active_farm_id() == farm_id:
        raise HTTPException(400, "Cannot delete the active farm. Switch to another farm first.")
    ok = reg.delete_farm(farm_id)
    if not ok:
        raise HTTPException(404, f"Farm not found: {farm_id}")
    return {"status": "deleted", "farm_id": farm_id}


# ── Activate ────────────────────────────────────────────────────────────

@router.post(
    "/{farm_id}/activate",
    # WMOM-20260716-05h-2：切換啟用 farm＝主管
    dependencies=[Depends(reject_during_batch), Depends(require_role(Role.SUPERVISOR))],
)
async def activate_farm(farm_id: str):
    """Switch the simulator to this wind farm.

    正式評測進行中不切換（409）：回放與 token 存在目前風場的 DB，切走後受測端重連會被當成無效 token、
    REST 的回放 id 也會對到另一個風場的回放（WMOM-20261022-01）。
    """
    b = _get_broker()
    if farm_id != b.active_farm_id and b.storage is not None:
        from server.replay import running_evaluations

        running = await asyncio.to_thread(running_evaluations, b.storage)
        if running:
            ids = ", ".join(f"#{view['id']}" for view in running)
            raise HTTPException(409, f"正式評測進行中（回放 {ids}）：評測結束或撤銷後再切換風場")
    ok = b.switch_farm(farm_id)
    if not ok:
        raise HTTPException(404, f"Farm not found: {farm_id}")
    farm = _get_registry().get_farm(farm_id)
    return {"status": "activated", "farm": farm.to_dict()}


# ── Clone ───────────────────────────────────────────────────────────────

@router.post(
    "/{farm_id}/clone",
    # WMOM-20260716-05h-2：clone farm＝主管
    dependencies=[Depends(require_role(Role.SUPERVISOR))],
)
async def clone_farm(farm_id: str, body: dict):
    """Clone a farm. Options: new_name (required), new_farm_id, include_data (bool)."""
    reg = _get_registry()
    new_name = body.get("new_name")
    if not new_name:
        raise HTTPException(400, "new_name is required")

    new_id = body.get("new_farm_id") or _sanitize_id(new_name)
    existing = reg.find_farm_id(new_id) if isinstance(new_id, str) else None
    if existing is not None:
        raise HTTPException(409, str(FarmIdConflict(new_id, existing)))

    include_data = body.get("include_data", False)
    try:
        farm = reg.clone_farm(farm_id, new_id, new_name, include_data=include_data)
    except FarmIdConflict as exc:
        raise HTTPException(409, str(exc)) from exc
    except ValueError as exc:  # new_farm_id 不是合法的風場 ID（WMOM-20261210-03）
        raise HTTPException(400, str(exc))
    if not farm:
        raise HTTPException(404, f"Source farm not found: {farm_id}")
    return {"status": "cloned", "farm": farm.to_dict()}


# ── Export（已移除，WMOM-20261210-07）──
# 原 ``POST /api/farms/{farm_id}/export`` 把整座風場的讀值與事件包成 zip：``storage.query_history`` 沒帶
# ``turbine_id`` 而每次都 500（至少從 EPIC-DS 起），前端從沒呼叫過。要修好得同時處理分層儲存（較舊的讀值在
# 每日 Parquet 檔，不在 SQLite）、情境 session 的讀值、帶故障情境的事件（只能給主管）、整座風場半年的讀值
# 一次放進記憶體——這些另有專門的路：
#   - 整個資料夾的備份與還原：``tools/backup_data.py``（每座風場的 DB、狀態存檔、``live_archive/``）
#   - 一台機組一段時間的讀值：``GET /api/export/history``（CSV）
#   - 給外部系統：``/api/ext/v1``（依游標分頁）；情境：``GET /api/scenarios/{id}/pack``
#   - 風場設定：``GET /api/farms/{farm_id}``


# ── Dataset Generation（已移除，WMOM-20261021-05）──
# 原 ``POST /api/farms/{farm_id}/datasets/generate`` 自寫一套步進迴圈，檢查從未啟動的
# ``sim._running`` 而永遠產出 0 筆，也不記事件與標準答案。資料集請改用命名情境
# （``POST /api/config/simulation/generate-bulk`` 帶 ``name``），再以
# ``GET /api/scenarios/{id}/pack`` 匯出資料包。
