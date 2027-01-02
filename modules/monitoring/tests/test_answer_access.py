"""帳號內看得到答案的地方（WMOM-20261210-16，DEC-20261217-01）。

-02 把讀值裡的 ``activeFaults`` 收到只給主管與管理員之後，員工 / 組長 / 總務的帳號還有別的路看得到答案：
歷史事件（「Fault injected: <情境>」、故障生命週期、工單修了哪些故障）、``scadaTags`` 裡的模擬器內部量（疲勞
損傷、剩餘壽命、電驛狀態）、停機原因的內部詞彙、故障情境目錄與測試計畫、情境庫、電網的覆寫狀態、session
的設定。鎖住：

1. ``answer_access`` 的每個函式：藏過的讀值找不到任何內部量、事件只剩可觀測的而且停機原因只給 PLC 看得到的。
2. SQL 的預篩（``query_events(observable_only=True)``）只會多給、不會少給，``limit`` 算的是篩過的筆數。
3. 每一條路：強制登入時員工 / 組長 / 總務拿不到，主管與管理員照舊；不強制登入時照舊什麼都看得到。
4. 任何登入者都能打的 GET 是一份審過的清單——新增這種端點要先想它帶不帶答案。
"""

from __future__ import annotations

import csv
import io
import json
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterator, List, Optional

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

from modules.auth.tokens import create_access_token  # noqa: E402
from server import answer_access as aa  # noqa: E402
from server import realtime_access as ra  # noqa: E402
from server.data_broker import DataBroker, _sim_output_to_reading  # noqa: E402
from server.models import TurbineReading  # noqa: E402
from server.routers import config as config_ep  # noqa: E402
from server.routers import control as control_ep  # noqa: E402
from server.routers import export as export_ep  # noqa: E402
from server.routers import faults as faults_ep  # noqa: E402
from server.routers import i18n as i18n_ep  # noqa: E402
from server.routers import maintenance as maintenance_ep  # noqa: E402
from server.routers import operations as operations_ep  # noqa: E402
from server.routers import scenarios as scenarios_ep  # noqa: E402
from server.routers import source as source_ep  # noqa: E402
from server.routers import turbines as turbines_ep  # noqa: E402
from server.scenario_pack import MODEL_INTERNAL_TAGS  # noqa: E402
from server.storage import Storage, is_observable_event  # noqa: E402
from simulator.physics.fault_engine import FAULT_SCENARIOS  # noqa: E402
from simulator.physics.scada_registry import SCADA_REGISTRY  # noqa: E402

SCENARIO = "converter_cooling_fault"
FAULT = {"turbine_id": "WT001", "scenario_id": SCENARIO, "name_zh": "變頻器冷卻故障",
         "severity": 0.42, "phase": "developing", "started_at": "2026-12-10T00:00:00+00:00", "tripped": False}
STAFF_ROLES = ("employee", "leader", "treasury")
ANSWER_ROLES = ("supervisor", "admin")
# 只有答案裡才有的字：出現在給員工的任何回應裡就是洩漏
SECRET_WORDS = (SCENARIO, "maintenance_lock", "repaired", "Fault injected", "scenarioId", "severityRate")


def _sentinel(index: int) -> float:
    """每個內部量一個認得出來的值（JSON 裡找這串數字）。"""
    return 9100000.5 + index


INTERNAL_SENTINELS: Dict[str, float] = {tag: _sentinel(i) for i, tag in enumerate(sorted(MODEL_INTERNAL_TAGS))}


def _scada() -> Dict[str, float]:
    """註冊表的每個 tag 都有值；內部量用記號值、其他用 1.25。"""
    return {tag.id: INTERNAL_SENTINELS.get(tag.id, 1.25) for tag in SCADA_REGISTRY.all_tags}


def _reading(turbine_id: str = "WT001") -> TurbineReading:
    """走伺服器把模擬器輸出轉成讀值的那條路（由內部量填的欄位也會帶到記號值）。"""
    return _sim_output_to_reading(
        {"turbine_id": turbine_id, "timestamp": datetime(2026, 12, 10, tzinfo=timezone.utc), "scada": _scada()},
        fault_info=[dict(FAULT)])


def _has_sentinel(text: str) -> List[str]:
    return [tag for tag, value in INTERNAL_SENTINELS.items() if repr(value) in text]


# ── 1. answer_access 的函式 ───────────────────────────────────────────────────


def test_the_registry_really_has_the_internal_tags() -> None:
    """記號值真的進得了讀值：內部量都在註冊表裡（不然下面的檢查什麼都沒檢查到）。"""
    registered = {tag.id for tag in SCADA_REGISTRY.all_tags}
    assert MODEL_INTERNAL_TAGS <= registered
    assert len(_has_sentinel(_reading().model_dump_json())) == len(MODEL_INTERNAL_TAGS)


def test_hidden_readings_carry_no_internal_quantity_anywhere() -> None:
    """藏過的讀值整份找不到任何內部量的值——``scadaTags`` 之外由內部量填的欄位也是（新增這種欄位會被這裡擋）。"""
    original = _reading()
    hidden = aa.hide_answers([original])[0]
    text = hidden.model_dump_json()
    assert _has_sentinel(text) == []
    assert hidden.activeFaults is None and SCENARIO not in text
    assert hidden.scadaTags is not None
    assert set(hidden.scadaTags) == {tag.id for tag in SCADA_REGISTRY.all_tags} - MODEL_INTERNAL_TAGS
    assert all(getattr(hidden, name) is None for name in aa.INTERNAL_READING_FIELDS)
    # 其他欄位不變、原本的物件不改
    assert hidden.powerOutput == original.powerOutput and hidden.delTowerFa == original.delTowerFa
    assert original.activeFaults == [FAULT] and original.damageTowerFa == INTERNAL_SENTINELS["WLOD_DmgTwrFa"]
    assert set(original.scadaTags or {}) >= MODEL_INTERNAL_TAGS


def test_hidden_readings_without_tags_stay_without_tags() -> None:
    bare = _reading().model_copy(update={"scadaTags": None})
    assert aa.hide_answers([bare])[0].scadaTags is None


def test_the_old_names_still_work() -> None:
    """-02 的名字照舊（``realtime_access`` 也照舊匯出）。"""
    assert aa.sees_active_faults is aa.sees_answers
    assert ra.FAULT_VIEW_ROLES is aa.FAULT_VIEW_ROLES and ra.hide_answers is aa.hide_answers
    assert aa.sees_answers(None) is True


def test_visible_tags_and_history_rows() -> None:
    assert aa.visible_tags(["WTUR_TotPwrAt", "WLOD_RulHours", "WMET_WSpeedNac", "WGDC_Rly27St"]) == [
        "WTUR_TotPwrAt", "WMET_WSpeedNac"]
    scada = _scada()
    rows = [{"turbine_id": "WT001", "power_output": 1.5, "scada": scada, "scada_json": json.dumps(scada)},
            {"turbine_id": "WT001", "scada_json": "not json"},
            {"turbine_id": "WT001", "power_output": 2.0}]
    shown = aa.visible_history_rows(rows)
    assert _has_sentinel(json.dumps(shown)) == []
    assert set(shown[0]["scada"]) == set(scada) - MODEL_INTERNAL_TAGS  # type: ignore[arg-type]
    assert json.loads(str(shown[0]["scada_json"])) == shown[0]["scada"]
    assert shown[0]["power_output"] == 1.5
    assert shown[1]["scada_json"] is None, "解析不出來的原字串不給"
    assert shown[2] == {"turbine_id": "WT001", "power_output": 2.0}
    assert "WLOD_RulHours" in rows[0]["scada"], "原本的列不改"  # type: ignore[operator]


@pytest.mark.parametrize("cause, shown", [
    ("plc:240", "plc:240"), ("cut_out", "cut_out"), ("low_wind", "low_wind"), ("grid_trip", "grid_trip"),
    ("ride_through:lvrt", "ride_through:lvrt"), ("overspeed", "overspeed"), ("operator", "operator"),
    ("service", "service"),
    ("maintenance_lock", None), ("fault:bearing_overheat", None), ("idle", None), ("reset", None),
    ("something_new", None), (None, None), (7, None),
])
def test_only_plc_visible_stop_causes_are_shown(cause: object, shown: Optional[str]) -> None:
    assert aa.visible_shutdown_cause(cause) == shown


def _plc_event(code: int = 439, kind: str = "trip") -> dict:
    return {"id": 1, "timestamp": "2026-12-10T01:00:00.000000+00:00", "end_timestamp": None,
            "turbine_id": "WT001", "session_id": 3, "event_type": "fault", "source": "plc",
            "title": f"Trip: T{code} Cooling water flow low", "detail": f"T {code} Cooling water flow low",
            "payload_json": "{}",
            "payload": {"turbineId": "WT001", "kind": kind, "code": code, "level": "T",
                        "text": "Cooling water flow low", "plcTag": "x", "eventId": f"T{code}",
                        "value": 1.0, "setpoint": 2.0, "origin": "signal"}}


def _state_event(cause: Optional[str], to_state: int = 9, from_state: int = 6) -> dict:
    fields = DataBroker._state_transition_fields("WT001", from_state, to_state, cause)
    assert fields is not None
    return {"id": 2, "timestamp": "2026-12-10T01:00:05.000000+00:00", "end_timestamp": None,
            "session_id": 3, **fields, "payload_json": json.dumps(fields["payload"])}


def _hidden_events() -> List[dict]:
    """不可觀測的事件，照伺服器實際會記的樣子。"""
    base = {"timestamp": "2026-12-10T01:00:00.000000+00:00", "turbine_id": "WT001"}
    return [
        {**base, "event_type": "fault", "source": "faults", "title": f"Fault injected: {SCENARIO}",
         "payload": {"scenarioId": SCENARIO, "turbineId": "WT001", "severityRate": 0.1}},
        {**base, "event_type": "fault", "source": "faults", "title": "Faults cleared",
         "payload": {"turbineId": "WT001", "scenarioId": None}},
        {**base, "event_type": "fault_lifecycle", "source": "simulator", "title": f"Fault started: {SCENARIO}",
         "payload": {"turbineId": "WT001", "scenarioId": SCENARIO, "phase": "incipient", "lifecycle": "start"}},
        {**base, "event_type": "fault", "source": "simulator", "title": "Automatic fault trip",
         "detail": f"Trip triggered by {SCENARIO}",
         "payload": {"turbineId": "WT001", "faults": [SCENARIO], "tripCodes": [439]}},
        {**base, "event_type": "fault", "source": "simulator", "title": "Fault trip cleared in simulator",
         "payload": {"turbineId": "WT001"}},
        {**base, "event_type": "fatigue", "source": "simulator", "title": "疲勞警報升級：塔架 Lv1",
         "payload": {"turbineId": "WT001", "component": "塔架", "fromLevel": 0, "toLevel": 1, "rulHours": 123.0}},
        {**base, "event_type": "maintenance", "source": "workflow", "title": "Work finished",
         "payload": {"work_order": "WO-1", "repaired": [SCENARIO]}},
        {**base, "event_type": "fault", "source": "test_plan", "title": f"Test plan: {SCENARIO} on WT001",
         "payload": {"plan_id": "p", "scenarioId": SCENARIO, "severityRate": 0.2}},
        {**base, "event_type": "fault", "source": "scenario", "title": f"Scenario fault: {SCENARIO} on WT001",
         "payload": {"scenarioId": SCENARIO}},
        {**base, "turbine_id": None, "event_type": "grid", "source": "config",
         "title": "Grid config updated: voltage_dip", "payload": {"profile": "voltage_dip"}},
        {**base, "turbine_id": None, "event_type": "wind", "source": "config", "title": "Wind config updated: storm",
         "payload": {"profile": "storm"}},
        {**base, "event_type": "operator", "source": "control", "title": "Operator command: stop",
         "payload": {"command": "stop"}},
        # 白名單來源但 payload 帶故障 ID：雙重保險
        {**base, "event_type": "fault", "source": "plc", "title": "x", "payload": {"scenarioId": SCENARIO}},
    ]


def test_plc_events_keep_only_what_the_plc_shows() -> None:
    shown = aa.visible_event(_plc_event())
    assert shown is not None
    assert shown["payload"] == {"turbineId": "WT001", "kind": "trip", "code": 439, "level": "T",
                                "text": "Cooling water flow low", "plcTag": "x", "eventId": "T439",
                                "value": 1.0, "setpoint": 2.0}, "origin（模擬器內部的分類）不給"
    assert json.loads(str(shown["payload_json"])) == shown["payload"]
    assert (shown["id"], shown["session_id"], shown["source"], shown["event_type"]) == (1, 3, "plc", "fault")
    assert shown["title"] == "Trip: T439 Cooling water flow low"


def test_state_changes_only_name_causes_the_plc_shows() -> None:
    locked = aa.visible_event(_state_event("maintenance_lock"))
    assert locked is not None and "maintenance_lock" not in json.dumps(locked)
    assert locked["payload"] == {"turbineId": "WT001", "fromState": 6, "toState": 9, "shutdownCause": None}
    assert locked["title"] == "Turbine stopping" and "unknown cause" in str(locked["detail"])

    tripped = aa.visible_event(_state_event("plc:439"))
    assert tripped is not None and tripped["event_type"] == "fault"
    assert tripped["title"] == "Automatic fault stop: PLC event 439"
    assert tripped["payload"]["shutdownCause"] == "plc:439"  # type: ignore[index]

    named = aa.visible_event(_state_event(f"fault:{SCENARIO}"))
    assert named is not None and SCENARIO not in json.dumps(named), "原因裡的情境名稱不給"

    producing = aa.visible_event(_state_event(None, to_state=6, from_state=5))
    assert producing is not None and producing["title"] == "Entered production"


def test_answer_events_are_dropped() -> None:
    for event in _hidden_events():
        assert aa.visible_event(event) is None, event["title"]
    mixed = [_plc_event(), *_hidden_events(), _state_event("maintenance_lock"), _state_event("operator")]
    shown = aa.visible_events(mixed)
    assert [e["source"] for e in shown] == ["plc", "simulator", "simulator"]
    text = json.dumps(shown, ensure_ascii=False)
    assert [word for word in SECRET_WORDS if word in text] == []
    assert [sid for sid in FAULT_SCENARIOS if sid in text] == []


# ── 2. SQL 的預篩 ─────────────────────────────────────────────────────────────


@pytest.fixture
def storage(tmp_path: Path) -> Storage:
    return Storage(str(tmp_path / "farm.db"))


def _record(store: Storage, event: dict, timestamp: str) -> None:
    store.record_event(event_type=event["event_type"], source=event["source"], title=event["title"],
                       turbine_id=event.get("turbine_id"), detail=event.get("detail"),
                       payload=event.get("payload"), timestamp=timestamp)


def _fill(store: Storage) -> None:
    """舊的 3 筆可觀測事件，之後 39 筆答案類的事件（比較新）。"""
    for minute, event in enumerate([_plc_event(240, "alarm_raised"), _state_event("plc:240"), _plc_event()]):
        _record(store, event, f"2026-12-10T00:0{minute}:00+00:00")
    for round_ in range(3):
        for index, event in enumerate(_hidden_events()):
            _record(store, event, f"2026-12-10T0{round_ + 1}:{index:02d}:00+00:00")


def test_the_sql_prefilter_never_drops_an_observable_event(storage: Storage) -> None:
    _fill(storage)
    everything = storage.query_events(turbine_id="WT001", limit=5000)
    narrowed = storage.query_events(turbine_id="WT001", limit=5000, observable_only=True)
    observable = [e["id"] for e in everything if is_observable_event(e)]
    assert len(observable) == 3
    assert [e["id"] for e in narrowed if is_observable_event(e)] == observable
    assert len(narrowed) < len(everything)


def test_the_limit_counts_filtered_events(storage: Storage) -> None:
    """答案類的事件比較新也比較多：不在 SQL 裡篩的話，``limit`` 的名額全被它們佔掉，員工什麼都看不到。"""
    _fill(storage)
    plain = aa.visible_events(storage.query_events(turbine_id="WT001", limit=3))
    assert plain == [], "（不預篩的話就是這樣）"
    shown = aa.visible_events(storage.query_events(turbine_id="WT001", limit=3, observable_only=True))
    assert [e["source"] for e in shown] == ["plc", "simulator", "plc"]


def test_a_malformed_payload_does_not_break_the_query(storage: Storage) -> None:
    _fill(storage)
    conn = storage._get_conn()
    conn.execute("INSERT INTO history_events (timestamp, turbine_id, event_type, source, title, payload_json) "
                 "VALUES ('2026-12-10T05:00:00.000000+00:00', 'WT001', 'state', 'simulator', 'x', '{not json')")
    conn.commit()
    conn.execute("INSERT INTO history_events (timestamp, turbine_id, event_type, source, title, payload_json) "
                 "VALUES ('2026-12-10T05:00:01.000000+00:00', 'WT001', 'fault', 'plc', 'Alarm: A1 x', '{not json')")
    conn.commit()
    shown = aa.visible_events(storage.query_events(turbine_id="WT001", limit=50, observable_only=True))
    assert len(shown) == 4 and shown[0]["title"] == "Alarm: A1 x", "PLC 事件的 payload 壞了還是 PLC 事件"
    assert shown[0]["payload"] == {}


# ── 3. 每一條路 ───────────────────────────────────────────────────────────────


class _Model:
    def get_control_status(self) -> Dict[str, object]:
        return {"operator_stop": False, "service_mode": False, "tur_state": 1, "stop_mode": None,
                "shutdown_cause": "maintenance_lock"}


class _GridModel:
    def get_status(self) -> Dict[str, object]:
        return {"mode": "manual", "profile": "voltage_dip", "event_voltage_v": 2800.0}


class _WindModel:
    def get_status(self) -> Dict[str, object]:
        return {"mode": "manual", "profile": "gust", "override_wind_speed": 18.0, "weather_in_front": True,
                "measured": {"name": "出題用的那份實測風況"}}


class _OmLoop:
    enabled = True

    def availability(self, start: datetime, end: datetime) -> Dict[str, object]:
        return {"turbines": [{"turbine_id": "WT001", "unplanned_downtime_hours": 3.0}], "farm": {}}


class _FaultEngine:
    def get_fault_status(self) -> List[Dict[str, object]]:
        return [dict(FAULT)]

    def get_scenarios(self) -> Dict[str, object]:
        return dict(FAULT_SCENARIOS)


class _Simulator:
    is_running = True

    def __init__(self) -> None:
        self.turbines = {"WT001": _Model()}
        self.grid_model = _GridModel()
        self.wind_model = _WindModel()
        self.fault_engine = _FaultEngine()

    def get_history(self, turbine_id: str, limit: int = 120) -> List[dict]:
        return [{"timestamp": "2026-12-10T00:00:00+00:00", "scada": _scada()}] if turbine_id == "WT001" else []


class _Broker:
    """讀值、歷史、控制狀態用固定的資料；事件走真的 ``Storage``（SQL 的預篩也一起走到）。"""

    def __init__(self, store: Storage) -> None:
        self.storage = store
        self.simulator = _Simulator()
        self.om_loop = _OmLoop()
        self.source_active, self.source_kind = True, "simulation"

    def live_clock(self) -> Optional[datetime]:
        return datetime(2026, 12, 10, 1, tzinfo=timezone.utc)

    def get_all_turbines(self) -> List[TurbineReading]:
        return [_reading("WT001"), _reading("WT002")]

    def get_turbine(self, turbine_id: str) -> Optional[TurbineReading]:
        return _reading(turbine_id) if turbine_id in ("WT001", "WT002") else None

    def knows_turbine(self, turbine_id: str) -> bool:
        return turbine_id == "WT001"

    def get_history(self, turbine_id: str, start: Optional[str] = None, end: Optional[str] = None,
                    limit: int = 1000) -> List[dict]:
        scada = _scada()
        return [{"timestamp": "2026-12-10T00:00:00.000000+00:00", "turbine_id": turbine_id, "status": "operating",
                 "tur_state": 6, "power_output": 1.5, "scada": scada, "scada_json": json.dumps(scada)}]

    get_history_events = DataBroker.get_history_events

    def select_view_only(self) -> None:
        self.source_kind = "view"


ROUTERS = (turbines_ep, export_ep, faults_ep, maintenance_ep, control_ep, config_ep, scenarios_ep, source_ep,
           i18n_ep, operations_ep)


@pytest.fixture
def client(storage: Storage, monkeypatch) -> TestClient:
    monkeypatch.setenv("WMOM_JWT_SECRET", secrets.token_hex(16))
    monkeypatch.delenv("WMOM_DEV_MODE", raising=False)
    monkeypatch.delenv("WMOM_AUTH_ENFORCE", raising=False)
    _fill(storage)
    _record(storage, _state_event("maintenance_lock"), "2026-12-10T00:03:00+00:00")
    broker = _Broker(storage)
    app = FastAPI()
    for module in ROUTERS:
        monkeypatch.setattr(module, "get_broker", lambda: broker, raising=False)   # i18n 不用 broker
        app.include_router(module.router)
    return TestClient(app)


def _auth(role: Optional[str]) -> Dict[str, str]:
    if role is None:
        return {}
    return {"Authorization": f"Bearer {create_access_token(subject='u1', role=role, name='U')}"}


# 會過濾內容的端點：員工拿到的回應裡不能有任何答案；主管照舊
FILTERED = [
    "/api/turbines",
    "/api/turbines/WT001",
    "/api/export/snapshot",
    "/api/turbines/WT001/history",
    "/api/export/history?turbine_id=WT001",
    "/api/export/history?turbine_id=WT001&format=csv",
    "/api/export/events",
    "/api/export/events?turbine_id=WT001",
    "/api/export/events?format=csv",
    "/api/maintenance/events/compare?turbine_ids=WT001",
    "/api/turbines/WT001/trend?tags=WTUR_TotPwrAt,WLOD_RulHours,WLOD_DmgTwrFa,WGDC_Rly27St",
    "/api/control/WT001/status",
    "/api/i18n/tags",
    "/api/i18n/tags?lang=zh",
    "/api/i18n/tags/all",
    "/api/i18n/tags/registry",
]


def _leaks(text: str) -> List[str]:
    found = [word for word in SECRET_WORDS if word in text]
    found += [tag for tag in sorted(MODEL_INTERNAL_TAGS) if tag in text]
    return found + _has_sentinel(text)


@pytest.mark.parametrize("path", FILTERED)
@pytest.mark.parametrize("role", STAFF_ROLES)
def test_staff_get_no_answer_from_the_filtered_endpoints(client: TestClient, monkeypatch, path: str,
                                                        role: str) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    response = client.get(path, headers=_auth(role))
    assert response.status_code == 200, response.text
    assert _leaks(response.text) == []


@pytest.mark.parametrize("path", FILTERED)
@pytest.mark.parametrize("role", [*ANSWER_ROLES, None])
def test_supervisors_and_open_servers_still_get_everything(client: TestClient, monkeypatch, path: str,
                                                          role: Optional[str]) -> None:
    """主管、管理員，以及不強制登入的伺服器（role None）：回應裡照舊有答案——這也證明上一個測試不是空的。"""
    if role is not None:
        monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    response = client.get(path, headers=_auth(role))
    assert response.status_code == 200, response.text
    assert _leaks(response.text) != []


def test_staff_history_keeps_what_the_plc_shows(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    body = client.get("/api/turbines/WT001/history", headers=_auth("employee")).json()
    assert [e["title"] for e in body["events"]] == [
        "Turbine stopping", "Trip: T439 Cooling water flow low", "Automatic fault stop: PLC event 240",
        "Trip: T240 Cooling water flow low"]
    assert body["events"][0]["payload"]["shutdownCause"] is None
    row = body["data"][0]
    assert row["power_output"] == 1.5 and row["scada"]["WTUR_TotPwrAt"] == 1.25
    assert json.loads(row["scada_json"]) == row["scada"]

    full = client.get("/api/turbines/WT001/history", headers=_auth("supervisor")).json()
    assert len(full["events"]) > len(body["events"])
    assert any(e["title"] == f"Fault injected: {SCENARIO}" for e in full["events"])


def test_staff_csv_has_no_internal_columns(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")

    def header(role: str) -> List[str]:
        text = client.get("/api/export/history?turbine_id=WT001&format=csv", headers=_auth(role)).text
        return next(csv.reader(io.StringIO(text)))

    staff, boss = header("leader"), header("supervisor")
    assert set(boss) - set(staff) == MODEL_INTERNAL_TAGS & set(export_ep.SCADA_CSV_COLUMNS)
    assert set(boss) - set(staff), "（匯出的欄位裡本來就有內部量）"
    assert [column for column in boss if column in staff] == staff, "其他欄位與順序不變"


def test_staff_event_comparison_has_no_farm_level_events(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    path = "/api/maintenance/events/compare?turbine_ids=WT001"
    staff = client.get(path, headers=_auth("employee")).json()
    assert staff["farm_events"] == [] and len(staff["per_turbine"]["WT001"]) == 4
    boss = client.get(path, headers=_auth("admin")).json()
    assert len(boss["farm_events"]) > 0 and len(boss["per_turbine"]["WT001"]) > 4


def test_staff_trend_skips_internal_tags(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    path = "/api/turbines/WT001/trend?tags=WTUR_TotPwrAt,WLOD_RulHours"
    staff = client.get(path, headers=_auth("employee")).json()
    assert staff["tags"] == ["WTUR_TotPwrAt"] and staff["data"] == [
        {"timestamp": "2026-12-10T00:00:00+00:00", "WTUR_TotPwrAt": 1.25}]
    boss = client.get(path, headers=_auth("supervisor")).json()
    assert boss["tags"] == ["WTUR_TotPwrAt", "WLOD_RulHours"]


def test_staff_control_status_hides_the_internal_stop_cause(client: TestClient, monkeypatch) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    staff = client.get("/api/control/WT001/status", headers=_auth("employee")).json()
    assert staff["shutdown_cause"] is None and staff["tur_state"] == 1
    assert client.get("/api/control/WT001/status",
                      headers=_auth("supervisor")).json()["shutdown_cause"] == "maintenance_lock"


# 整頁都是答案的端點：只給主管與管理員
SUPERVISOR_ONLY = [
    "/api/turbines/WT001/fatigue-alarms",
    "/api/config/grid",
    "/api/config/wind",
    "/api/config/wind/series",
    "/api/config/sessions",
    "/api/operations/availability",
    "/api/faults/scenarios",
    "/api/faults/test-plans",
    "/api/faults/active",
    "/api/scenarios",
    "/api/scenarios/compare?ids=1,2",
    "/api/scenarios/1",
    "/api/scenarios/1/summary",
    "/api/scenarios/1/turbines",
    "/api/scenarios/1/farm-status",
    "/api/scenarios/1/turbines/WT001/history",
    "/api/scenarios/1/pack",
]


@pytest.mark.parametrize("path", SUPERVISOR_ONLY)
def test_answer_pages_are_for_supervisors(client: TestClient, monkeypatch, path: str) -> None:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    assert client.get(path).status_code == 401
    for role in STAFF_ROLES:
        assert client.get(path, headers=_auth(role)).status_code == 403, role
    for role in ANSWER_ROLES:
        # 過了角色這一關（之後是 200，或情境不存在的 404）
        assert client.get(path, headers=_auth(role)).status_code in (200, 404), role


@pytest.mark.parametrize("path", ["/api/config/grid", "/api/config/wind", "/api/config/wind/series",
                                  "/api/config/sessions", "/api/operations/availability",
                                  "/api/faults/scenarios", "/api/faults/test-plans", "/api/scenarios"])
def test_answer_pages_stay_open_when_login_is_not_enforced(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("mode", ["scenario", "view"])
def test_the_scenario_sources_are_for_supervisors(client: TestClient, monkeypatch, mode: str) -> None:
    """產生新情境、調閱過去情境是情境庫的入口：員工不能把資料來源切過去（切到 scenario 會停掉即時模擬）。"""
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "true")
    called: List[bool] = []
    monkeypatch.setattr("server.app.activate_simulation", lambda run_loop=True, fresh=False: called.append(run_loop))
    for role in STAFF_ROLES:
        response = client.post("/api/source/select", json={"mode": mode}, headers=_auth(role))
        assert response.status_code == 403, role
    assert called == []
    assert client.post("/api/source/select", json={"mode": mode}, headers=_auth("supervisor")).status_code == 200


# ── 4. 任何登入者都能打的 GET：審過的清單 ─────────────────────────────────────

# 路徑 → 為什麼任何登入者可以看（或它怎麼過濾）。新增任何登入者都能打的 GET 之前先想：它帶不帶答案
#（故障情境、注入 / 修復紀錄、模擬器內部量、誰排了什麼干擾）？帶的話改掛 require_role(Role.SUPERVISOR)，
# 或經 answer_access 過濾，再加進這裡。
REVIEWED_ANY_LOGIN_GETS: Dict[str, str] = {
    "/api/turbines": "hide_answers",
    "/api/turbines/farm-status": "各狀態的機組數與總功率",
    "/api/farm3d/status": "3D 頁匯入了沒有、場址座標",
    "/api/farm3d/live": "狀態只由 PLC 看得到的東西決定（scene_state；test_farm3d.py 檢查不帶答案）",
    "/api/turbines/farm-trend": "總功率與平均風速",
    "/api/turbines/{turbine_id}": "hide_answers",
    "/api/turbines/{turbine_id}/history": "visible_history_rows + visible_events",
    "/api/turbines/{turbine_id}/trend": "visible_tags",
    "/api/export/snapshot": "hide_answers",
    "/api/export/history": "visible_history_rows + visible_tags",
    "/api/export/events": "visible_events",
    "/api/maintenance/events/compare": "visible_events，風場層事件不給",
    "/api/maintenance/work-orders": "舊介面的工單表（人填的）",
    "/api/maintenance/work-orders/{work_order_id}": "舊介面的工單表（人填的）",
    "/api/maintenance/technicians": "技師名單",
    "/api/control/{turbine_id}/status": "visible_shutdown_cause",
    "/api/config": "資料來源與機組數",
    "/api/config/simulation/time-scale": "時間倍率",
    "/api/config/storage/stats": "資料庫的列數與大小",
    "/api/config/turbine-spec": "機組規格",
    "/api/config/turbine-spec/presets": "機型參數組",
    "/api/farms": "風場清單",
    "/api/farms/active": "啟用中的風場",
    "/api/farms/{farm_id}": "風場設定",
    "/api/i18n/tags": "tag 的名稱（靜態）：hide_internal_tags",
    "/api/i18n/tags/all": "tag 的名稱（靜態）：hide_internal_tags",
    "/api/i18n/tags/registry": "tag 註冊表（靜態）：visible_tags",
    "/api/modbus/status": "Modbus server 的狀態",
    "/api/modbus/registers": "暫存器對照表（靜態，沒有內部量）",
    "/api/operations/work-orders/{work_order_id}/briefing": "準備卡（白名單欄位，和對外 API 同一張）",
    "/api/source/status": "有沒有選資料來源",
    "/api/research": "研究台：公開的參考資料、風場座標、題目卡的檢查",
    "/api/research/runs": "研究台的試算（人自己填的條件，不讀即時風場）",
    "/api/research/runs/{run_id}": "研究台的試算",
    # 其他模組（工單、料件、簽核、工作表、定檢排程都是人填的或系統依看得到的東西開的；運維閉環自動開的工單
    # 只寫事件碼、PLC 文字、訊號值——test_om_loop.py 守著，修了哪些故障不寫在工單上）
    "/api/workflow/work-orders": "工單（自動開的只寫看得到的東西）",
    "/api/workflow/work-orders/{work_order_id}": "工單",
    "/api/workflow/approvals/pending": "待簽清單",
    "/api/workflow/material-requests": "領料單",
    "/api/workflow/material-requests/{material_request_id}": "領料單",
    "/api/workflow/inventory": "料件",
    "/api/workflow/inventory/{item_id}": "料件",
    "/api/workflow/inventory/{item_id}/adjustments": "料件異動",
    "/api/workflow/warehouses": "倉庫",
    "/api/workflow/inspection-schedules": "定檢排程（只有週期）",
    "/api/workflow/inspection-schedules/{schedule_id}": "定檢排程",
    "/api/workflow/day-work-forms": "當日工作表",
    "/api/workflow/day-work-forms/by-date": "當日工作表",
    "/api/workflow/day-work-forms/{form_id}": "當日工作表",
    "/api/knowledge/info": "手冊語料的統計",
}

# 路由層沒有掛登入 / 角色 dependency 的 GET：不用登入的（健康檢查、登入模式、API 文件），或在函式參數裡自己驗的
#（帳號相關）。新增這種 GET 之前同樣先想它帶不帶答案。
REVIEWED_UNGATED_GETS = {
    "/api/health", "/api/auth/mode",                              # 不用登入
    "/api/auth/me", "/api/auth/users", "/api/auth/api-keys",      # 函式參數裡驗 token / 管理員
    "/farm3d/{name:path}",                                        # 3D 頁的檔案：強制登入時函式裡驗通行證
    "/docs", "/docs/oauth2-redirect", "/openapi.json", "/redoc",  # FastAPI 的 API 文件
}


def _gates(route: object) -> List[str]:
    """這條路由掛了哪些登入 / 角色的 dependency（``require_authenticated`` / ``require_role`` / ``require_roles``）。"""
    names = []
    for depends in getattr(route, "dependencies", []):
        qualname = getattr(depends.dependency, "__qualname__", "")
        if qualname.startswith("require_"):
            names.append(qualname.split(".")[0])
    return names


def _app_get_routes() -> Iterator[object]:
    """伺服器實際掛上去的每一條 GET 路由（全部模組：monitoring、workflow、cost、reporting、knowledge、auth）。"""
    from server.app import app

    for route in app.routes:
        # 新版 FastAPI 的 include_router 是延後展開的：app.routes 裡是一包一包的 router，要取展開後的路由
        expand = getattr(route, "effective_route_contexts", None)
        routes = [route] if expand is None else list(expand() if callable(expand) else expand)
        for each in routes:
            if "GET" in (getattr(each, "methods", None) or ()):
                yield each


def test_every_any_login_get_has_been_reviewed() -> None:
    """整個伺服器裡任何登入者都能打的 GET＝審過的清單（原本只看 monitoring 的 router，審查指出其他模組沒守）。"""
    any_login = {route.path for route in _app_get_routes() if _gates(route) == ["require_authenticated"]}
    assert len(any_login) > 30, "（沒有列到路由：這個測試就守不住東西）"
    assert any_login == set(REVIEWED_ANY_LOGIN_GETS), (
        "任何登入者都能打的 GET 和審過的清單不一樣：新增的端點先確認不帶答案（見清單上面的說明）")


def test_every_get_without_a_route_level_gate_is_known() -> None:
    ungated = {route.path for route in _app_get_routes() if _gates(route) == []}
    assert ungated == REVIEWED_UNGATED_GETS, "新增沒有掛登入檢查的 GET 之前先確認它不帶答案"


def test_every_other_get_has_a_role_or_key_gate() -> None:
    """剩下的 GET 都掛了角色（``require_role`` / ``require_roles``）或 API 金鑰——沒有第四種。"""
    kinds = {tuple(_gates(route)) for route in _app_get_routes()}
    assert kinds <= {(), ("require_authenticated",), ("require_role",), ("require_roles",), ("require_api_key",)}, kinds


def test_no_internal_quantity_in_the_modbus_registers() -> None:
    """Modbus 沒有帳號：暫存器對照表裡不能有模擬器內部量。"""
    from simulator.modbus_server import REGISTER_MAP

    assert [tag for tag in sorted(MODEL_INTERNAL_TAGS) if tag in json.dumps(REGISTER_MAP, default=str)] == []
