"""風場 ID 只差大小寫、Windows 裝置名稱：farms router 的建立與複製（2026-12-13 程式審查）。

``farm_id`` 是 ``farms/`` 底下的資料夾名稱。Windows 與 macOS 預設的檔案系統不分大小寫：已有 ``Alpha`` 時建
``alpha``，登錄裡是兩座風場、磁碟上是同一個資料夾，兩座共用一個 DB。``CON``、``COM1`` 這類名稱在 Windows 上
指到裝置。建立與複製都要擋：只差大小寫回 409（和完全相同一樣），裝置名稱回 400，都不建出任何檔。
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Set

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

import pytest  # noqa: E402
from fastapi import HTTPException  # noqa: E402

from server.farm_registry import FarmIdConflict, FarmRegistry  # noqa: E402
from server.routers import farms as farms_ep  # noqa: E402


def _files(root: Path) -> Set[str]:
    """資料夾裡的檔案與子資料夾；登錄自己的 ``farms.db``（WAL 檔隨連線開關出現又消失）不算。"""
    return {str(p.relative_to(root)) for p in root.rglob("*") if not p.name.startswith("farms.db")}


@pytest.fixture
def registry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FarmRegistry:
    reg = FarmRegistry(tmp_path / "data")
    reg.create_farm(farm_id="Alpha", name="A")
    monkeypatch.setattr(farms_ep, "_get_registry", lambda: reg)
    return reg


@pytest.mark.parametrize(
    "call, status",
    [
        (lambda: farms_ep.create_farm({"name": "B", "farm_id": "alpha"}), 409),
        (lambda: farms_ep.create_farm({"name": "B", "farm_id": "Alpha"}), 409),
        (lambda: farms_ep.create_farm({"name": "Alpha"}), 409),  # 由名稱產生的 ID 是 alpha
        (lambda: farms_ep.create_farm({"name": "C", "farm_id": "CON"}), 400),
        (lambda: farms_ep.create_farm({"name": "con"}), 400),  # 由名稱產生的 ID 是 con
        (lambda: farms_ep.clone_farm("Alpha", {"new_name": "copy", "new_farm_id": "ALPHA"}), 409),
        (lambda: farms_ep.clone_farm("Alpha", {"new_name": "copy", "new_farm_id": "lpt1"}), 400),
    ],
    ids=["case-variant", "same", "from-name", "device", "device-from-name", "clone-case", "clone-device"],
)
def test_case_variants_are_409_and_device_names_are_400(
    registry: FarmRegistry, tmp_path: Path, call, status: int,
) -> None:
    before = _files(tmp_path)
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(call())
    assert exc_info.value.status_code == status, exc_info.value.detail
    assert _files(tmp_path) == before
    assert [farm.farm_id for farm in registry.list_farms()] == ["Alpha"]


def test_a_case_variant_created_after_the_check_is_still_409(
    registry: FarmRegistry, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """router 檢查之後、建立之前別人建了只差大小寫的：registry 丟 :class:`FarmIdConflict`，router 回 409。"""
    real_find = registry.find_farm_id
    calls = []

    def find_farm_id(farm_id: str):
        calls.append(farm_id)
        return None if len(calls) == 1 else real_find(farm_id)  # router 檢查時還沒有，建立時已經有

    monkeypatch.setattr(registry, "find_farm_id", find_farm_id)
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(farms_ep.create_farm({"name": "B", "farm_id": "ALPHA"}))
    assert exc_info.value.status_code == 409
    assert calls == ["ALPHA", "ALPHA"]
    assert [farm.farm_id for farm in registry.list_farms()] == ["Alpha"]


def test_other_ids_are_still_created(registry: FarmRegistry) -> None:
    created = asyncio.run(farms_ep.create_farm({"name": "Beta", "farm_id": "beta"}))
    assert created["farm"]["farm_id"] == "beta"
    cloned = asyncio.run(farms_ep.clone_farm("Alpha", {"new_name": "Console", "new_farm_id": "console"}))
    assert cloned["farm"]["farm_id"] == "console"
    assert sorted(farm.farm_id for farm in registry.list_farms()) == ["Alpha", "beta", "console"]


def test_the_conflict_names_the_existing_farm() -> None:
    error = FarmIdConflict("alpha", "Alpha")
    assert isinstance(error, ValueError)
    assert error.existing_farm_id == "Alpha" and "Alpha" in str(error) and "alpha" in str(error)
    assert str(FarmIdConflict("Alpha", "Alpha")) == "Farm already exists: Alpha"
