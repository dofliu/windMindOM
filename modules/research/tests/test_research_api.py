"""研究台的端點：角色、錯誤碼、從送出到拿到結果（WMOM-20270102-01）。"""

from __future__ import annotations

import secrets
import time
from pathlib import Path
from typing import Dict, Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from modules.auth.tokens import create_access_token
from modules.research import runner
from modules.research.routers import research_router, router
from modules.research.service import MAX_WAITING, ResearchService
from modules.research.store import ResearchStore
from modules.research.tests.conftest import FakeEngines

BODY: Dict[str, object] = {"card": "wake_layout", "title": " 比較 ", "params": {
    "farm_ids": ["iea740_regular", "iea740_irregular"], "wind": {"kind": "year", "wind_id": "borssele"}}}


@pytest.fixture
def client(tmp_path: Path, engines: FakeEngines, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.delenv("WMOM_DEV_MODE", raising=False)
    monkeypatch.delenv("WMOM_AUTH_ENFORCE", raising=False)
    monkeypatch.setenv("FARM_DATA_DIR", str(tmp_path))
    research_router.set_service(None)
    app = FastAPI()
    app.include_router(router)
    yield TestClient(app)
    research_router.set_service(None)


def _bearer(role: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject='u1', role=role, name='小明')}"}


def _finished(client: TestClient, run_id: int, headers: Dict[str, str]) -> Dict[str, object]:
    for _ in range(500):
        run = client.get(f"/api/research/runs/{run_id}", headers=headers).json()
        if run["status"] in ("done", "failed"):
            return run
        time.sleep(0.01)
    raise AssertionError("沒有算完")


def test_a_student_runs_a_card_and_only_a_supervisor_deletes(
        client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    for method, path in (("GET", ""), ("GET", "/runs"), ("GET", "/runs/1"), ("POST", "/runs"), ("POST", "/runs/1/rerun"),
                         ("POST", "/cards/wake_layout/check"), ("DELETE", "/runs/1")):
        assert client.request(method, f"/api/research{path}").status_code == 401, path
    student = _bearer("employee")
    overview = client.get("/api/research", headers=student).json()
    assert [(card["state"], card["baseline_model"]) for card in overview["cards"]] == [
        ("unchecked", runner.BASELINE_MODEL), ("unchecked", None)]
    assert {farm["id"]: farm["row_direction_deg"] for farm in overview["farms"]}["hornsrev1"] == 270
    assert {"z72_assumed": False, "v80_2mw": True}.items() <= {t["id"]: t["citable"] for t in overview["turbines"]}.items()

    started = client.post("/api/research/runs", json=BODY, headers=student)
    assert started.status_code == 202
    run = _finished(client, started.json()["id"], student)
    assert (run["status"], run["title"], run["created_by"]) == ("done", "比較", "小明")
    listed = client.get("/api/research/runs", headers=student).json()["runs"]
    assert [r["id"] for r in listed] == [run["id"]] and len(listed[0]["losses_pct"]) == 2
    assert "positions_m" not in str(listed) and "turbine_loss_pct" not in str(listed)
    assert client.get("/api/research", headers=student).json()["cards"][0]["check"]["status"] == "done"
    assert (tmp_path / "research.db").exists()

    again = client.post(f"/api/research/runs/{run['id']}/rerun", headers=student).json()["id"]
    assert _finished(client, again, student)["result"]["same_as"]["identical"] is True  # type: ignore[index]
    assert client.delete(f"/api/research/runs/{run['id']}", headers=student).status_code == 403
    assert client.delete(f"/api/research/runs/{run['id']}", headers=_bearer("supervisor")).json() == {"deleted": run["id"]}
    assert client.get(f"/api/research/runs/{run['id']}", headers=student).status_code == 404


def test_the_list_tells_what_a_yaw_run_found(client: TestClient) -> None:
    started = client.post("/api/research/runs", json={"card": "yaw_steering", "params": {
        "farm_id": "hornsrev1", "wind": {"kind": "steady", "direction_deg": 270, "speed_m_s": 9}}})
    assert started.status_code == 202, started.text
    run = _finished(client, started.json()["id"], {})
    assert run["status"] == "done", run["error"]
    listed = client.get("/api/research/runs").json()["runs"][0]
    yaw = run["result"]["yaw"]  # type: ignore[index]
    at = run["inputs"]["yaw"]["angles_deg"].index(yaw["angle_deg"])  # type: ignore[index]
    assert listed["yaw"] == {"angle_deg": yaw["angle_deg"], "agreed": yaw["agreed"],
                             "any_gain": any(max(m["gain_pct"]) > 0.05 for m in yaw["models"]),
                             "gain_pct": {m["id"]: m["gain_pct"][at] for m in yaw["models"]}}
    assert "turned_change_pct" not in str(listed)


def test_error_codes(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def post(**changes: object) -> int:
        return client.post("/api/research/runs", json={**BODY, **changes}).status_code

    params: Dict[str, object] = BODY["params"]  # type: ignore[assignment]
    assert post(params={**params, "farm_ids": ["nope"]}) == 422
    assert post(params={**params, "wind": {"kind": "year"}}) == 422
    assert post(card="nope") == 404 and post(other=1) == 422 and post(title="x" * 121) == 422
    assert client.get("/api/research/runs/99").status_code == 404
    assert client.post("/api/research/runs/99/rerun").status_code == 404
    assert client.delete("/api/research/runs/99").status_code == 404
    assert client.post("/api/research/cards/nope/check").status_code == 404
    assert client.get("/api/research/runs?limit=0").status_code == 422
    assert client.get(f"/api/research/runs/{10 ** 30}").status_code == 422
    assert client.get(f"/api/research/runs?before={10 ** 30}").status_code == 422
    monkeypatch.setattr(runner, "available_models", lambda models: ())
    assert post() == 503


def test_checks_are_not_listed_or_opened_as_runs(client: TestClient) -> None:
    check_id = client.post("/api/research/cards/wake_layout/check").json()["id"]
    assert client.get(f"/api/research/runs/{check_id}").status_code == 404
    assert client.delete(f"/api/research/runs/{check_id}").status_code == 404
    assert client.get("/api/research/runs").json() == {"runs": []}


def test_full_queue_is_refused(tmp_path: Path, client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    service = ResearchService(ResearchStore(tmp_path / "research.db"))
    monkeypatch.setattr(service, "_work", lambda: None)
    research_router.set_service(service)
    codes = [client.post("/api/research/runs", json=BODY).status_code for _ in range(MAX_WAITING)]
    assert codes[0] == 202 and codes[-1] == 429


def test_a_broken_engine_is_reported_not_hidden(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(engine: str) -> Dict[str, str]:
        if engine == "floris":
            raise runner.EngineError("floris 的環境不能用：缺套件")
        return {engine: "1.0"}

    monkeypatch.setattr(runner, "engine_versions", broken)
    overview = client.get("/api/research").json()
    assert [e["error"] for e in overview["engines"]] == [None, "floris 的環境不能用：缺套件"]
    assert overview["cards"][0]["state"] == "unchecked"
