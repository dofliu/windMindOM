"""疲勞警報的觸發時間軸：``GET /api/turbines/{id}/fatigue-alarms``（WMOM-20260505-25）。"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Optional

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "modules" / "monitoring"))

from server.routers import turbines as turbines_ep
from server.storage import Storage


def _fatigue(storage: Storage, turbine_id: str, minute: int, component: str, from_level: int, to_level: int,
             rul: float) -> None:
    storage.record_event(
        event_type="fatigue", source="simulator", title=f"疲勞警報：{component} Lv{to_level}",
        turbine_id=turbine_id, timestamp=f"2026-03-02T01:{minute:02d}:00+00:00",
        payload={"turbineId": turbine_id, "component": component, "fromLevel": from_level,
                 "toLevel": to_level, "levelName": "", "rulHours": rul},
    )


@pytest.fixture
def storage(tmp_path: Path) -> Storage:
    store = Storage(str(tmp_path / "farm.db"))
    _fatigue(store, "WT001", 1, "塔架", 0, 1, 52000.0)
    store.record_event(event_type="fault", source="plc", title="Alarm 262", turbine_id="WT001",
                       timestamp="2026-03-02T01:02:00+00:00")
    _fatigue(store, "WT002", 3, "葉片", 0, 1, 40000.0)
    _fatigue(store, "WT001", 4, "葉片", 1, 2, -1)
    store.record_event(event_type="grid", source="simulator", title="farm-level event",
                       timestamp="2026-03-02T01:05:00+00:00")
    _fatigue(store, "WT001", 6, "塔架", 1, 2, 8000.5)
    return store


def test_the_event_type_filter_is_applied_before_the_limit(storage: Storage) -> None:
    """只要疲勞事件：別種事件再多也不佔 ``limit`` 的名額。"""
    for minute in range(10, 40):
        storage.record_event(event_type="state", source="simulator", title="state change", turbine_id="WT001",
                             timestamp=f"2026-03-02T02:{minute:02d}:00+00:00")
    events = storage.query_events("WT001", limit=3, event_type="fatigue")
    assert [e["event_type"] for e in events] == ["fatigue"] * 3
    assert [e["timestamp"][14:16] for e in events] == ["06", "04", "01"]
    assert len(storage.query_events("WT001", limit=500)) == 35, "不給種類時照舊：這台機組的＋風場層的"


def test_history_rows_become_level_changes_for_one_turbine(storage: Storage) -> None:
    events = storage.query_events("WT001", limit=50, event_type="fatigue")
    assert turbines_ep.fatigue_alarm_history(events, "WT001") == [
        {"timestamp": "2026-03-02T01:06:00.000000+00:00", "component": "tower", "fromLevel": 1, "toLevel": 2,
         "rulHours": 8000.5},
        {"timestamp": "2026-03-02T01:04:00.000000+00:00", "component": "blade", "fromLevel": 1, "toLevel": 2,
         "rulHours": None},
        {"timestamp": "2026-03-02T01:01:00.000000+00:00", "component": "tower", "fromLevel": 0, "toLevel": 1,
         "rulHours": 52000.0},
    ]


def test_incomplete_payloads_are_skipped() -> None:
    rows: List[Dict[str, object]] = [
        {"turbine_id": "WT001", "timestamp": "t1", "payload": None},
        {"turbine_id": "WT001", "timestamp": "t2", "payload": {"component": "機艙", "fromLevel": 0, "toLevel": 1}},
        {"turbine_id": "WT001", "timestamp": "t3", "payload": {"component": "塔架", "fromLevel": "0", "toLevel": 1}},
        {"turbine_id": "WT009", "timestamp": "t4", "payload": {"component": "塔架", "fromLevel": 0, "toLevel": 1}},
        {"turbine_id": "WT001", "timestamp": "t5", "payload": {"component": "塔架", "fromLevel": 0, "toLevel": 1}},
    ]
    assert turbines_ep.fatigue_alarm_history(rows, "WT001") == [
        {"timestamp": "t5", "component": "tower", "fromLevel": 0, "toLevel": 1, "rulHours": None}]


class _Broker:
    """只帶端點用到的方法；這座風場有 WT001–WT003。"""

    turbine_ids = ("WT001", "WT002", "WT003")

    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def knows_turbine(self, turbine_id: str) -> bool:
        return turbine_id in self.turbine_ids

    def get_history_events(self, turbine_id: Optional[str] = None, start: Optional[str] = None,
                           end: Optional[str] = None, limit: int = 500, session_id: Optional[int] = None,
                           source: Optional[str] = None, event_type: Optional[str] = None) -> List[dict]:
        return self._storage.query_events(turbine_id, start, end, limit, session_id=session_id, source=source,
                                          event_type=event_type)


def test_endpoint_returns_the_newest_changes_first(storage: Storage, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WMOM_AUTH_ENFORCE", raising=False)
    monkeypatch.setattr(turbines_ep, "get_broker", lambda: _Broker(storage))
    app = FastAPI()
    app.include_router(turbines_ep.router)
    client = TestClient(app)

    body = client.get("/api/turbines/WT001/fatigue-alarms?limit=2").json()
    assert body["turbineId"] == "WT001"
    assert [(e["component"], e["toLevel"]) for e in body["events"]] == [("tower", 2), ("blade", 2)]
    assert client.get("/api/turbines/WT003/fatigue-alarms").json()["events"] == []
    assert client.get("/api/turbines/WT001/fatigue-alarms?limit=0").status_code == 422
    # 這座風場沒有的機組 404（WMOM-20261210-06，和歷史查詢一樣）
    assert client.get("/api/turbines/WT999/fatigue-alarms").status_code == 404
