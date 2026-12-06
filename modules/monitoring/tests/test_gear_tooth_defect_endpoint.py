"""單齒缺陷的端點：``/api/faults/gear-tooth-defect``（WMOM-20260505-28）。"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "modules" / "monitoring"))

from modules.auth.roles import Role  # noqa: E402
from server.routers import faults as faults_ep  # noqa: E402
from simulator.physics import TurbinePhysicsModel  # noqa: E402
from simulator.physics.turbine_physics import TURBINE_PRESETS  # noqa: E402


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    turbines = {
        "WT001": TurbinePhysicsModel(TURBINE_PRESETS["vestas_v90_3mw"], seed=1),
        "WT002": TurbinePhysicsModel(TURBINE_PRESETS["z72_2mw"], seed=2),
    }
    monkeypatch.setattr(faults_ep, "get_broker", lambda: SimpleNamespace(simulator=SimpleNamespace(turbines=turbines)))
    app = FastAPI()
    app.include_router(faults_ep.router)
    return TestClient(app)


def test_set_list_and_clear_a_tooth_defect(client: TestClient) -> None:
    assert client.get("/api/faults/gear-tooth-defect").json() == []
    body = client.put("/api/faults/gear-tooth-defect",
                      json={"turbineId": "WT001", "stage": 3, "tooth": 5, "severity": 0.7}).json()
    assert body["status"] == "ok" and body["cleared"] is False
    assert (body["stage"], body["tooth"], body["severity"], body["mode"]) == (3, 5, 0.7, "spalling")
    assert body["shaftOrder"] > 90.0, "高速軸：每轉子一圈轉約 104 圈"
    listed = client.get("/api/faults/gear-tooth-defect").json()
    assert [row["turbineId"] for row in listed] == ["WT001"] and listed[0]["mode"] == "spalling"
    cleared = client.put("/api/faults/gear-tooth-defect", json={"turbineId": "WT001", "severity": 0.0}).json()
    assert cleared == {"status": "ok", "turbineId": "WT001", "cleared": True}
    assert client.get("/api/faults/gear-tooth-defect").json() == []


def test_direct_drive_and_bad_requests_are_refused(client: TestClient) -> None:
    put = lambda body: client.put("/api/faults/gear-tooth-defect", json=body).status_code  # noqa: E731
    assert put({"turbineId": "WT002", "severity": 0.5}) == 409, "Z72 是直驅"
    assert put({"turbineId": "WT009", "severity": 0.5}) == 404
    assert put({"turbineId": "WT001", "severity": 1.5}) == 422
    assert put({"turbineId": "WT001", "stage": 4, "severity": 0.5}) == 422
    assert put({"turbineId": "WT001", "stage": 3, "tooth": 500, "severity": 0.5}) == 422


def test_the_endpoints_are_for_supervisors() -> None:
    """嚴重度等於答案：讀與寫都只給主管。"""
    for route in faults_ep.router.routes:
        if route.path == "/api/faults/gear-tooth-defect":
            roles = [getattr(dep.dependency, "__closure__", None) for dep in route.dependencies]
            text = " ".join(str(cell.cell_contents) for cells in roles if cells for cell in cells)
            assert Role.SUPERVISOR.name in text or Role.SUPERVISOR.value in text or "SUPERVISOR" in text.upper(), route.methods
