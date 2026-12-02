"""即時風場的事件題目與標準答案（WMOM-20261129-03，DEC-20261202-01）。

每次警報事件＝一題。即時風場沒有資料包：把一段時間的可觀測事件加上不對外的故障紀錄整理成資料包標準答案的格式，
給評分端評受測系統交回的 ``event_answers.jsonl``。

1. 故障紀錄 → 故障 case；匯出檔能直接給 ``score_events.py`` 評分（第 1 層＋第 2 層）
2. 匯出的事件只有可觀測的（和對外 API 給的一樣）；沒有 case 涵蓋的事件歸成環境性 nuisance case
3. 風場事件：有反應的機組才有 case、時間窗到事件結束後 30 分鐘；時間範圍外的紀錄不算；範圍前就開始的標 pre_existing
4. 端點只給主管，伺服器沒開強制登入也要驗
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
from datetime import timedelta
from pathlib import Path
from types import ModuleType
from typing import Dict, Iterator, List

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from modules.workflow import hooks
from modules.workflow.repository import work_order_repository as wo_repo
from server import live_answers
from server.routers import operations as ops
from server.storage import is_observable_event
from simulator.physics.plc_protection import PlcEvent
from simulator.time_utils import iso_utc

from .test_om_loop import T0, WIRE_BREAK, Farm

KIT = PROJECT_ROOT / "examples" / "rag_starter_kit"
MANUAL_QA = PROJECT_ROOT / "shared" / "data" / "z72_manual_qa.json"
GRID_DIP = "grid_voltage_dip"


@pytest.fixture
def farm(tmp_path: Path) -> Iterator[Farm]:
    f = Farm(tmp_path, turbines=4)
    try:
        yield f
    finally:
        hooks.clear_work_order_listeners()
        wo_repo.clear_engine_cache_for_test()


@pytest.fixture
def kit(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """kit 的事件題目評分程式（kit 不是 package：照學生的用法從它的目錄載入）。"""
    monkeypatch.syspath_prepend(str(KIT))
    spec = importlib.util.spec_from_file_location("rag_kit_score_events", KIT / "score_events.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    return module


def _plc(code: int, kind: str = "trip", level: str = "T1", text: str = "x") -> PlcEvent:
    return PlcEvent(sim_time=1.0, kind=kind, code=code, level=level, text=text, plc_tag=None,
                    event_id=f"{level[0]}_{code:03d}", value=None, setpoint=None, source="signal")


def _export(farm: Farm, start_s: int = 0, end_s: int = 100_000) -> Dict[str, object]:
    return live_answers.live_ground_truth(farm.broker, T0 + timedelta(seconds=start_s), T0 + timedelta(seconds=end_s))


def _questions(export: Dict[str, object]) -> List[Dict[str, object]]:
    events = export["events"]
    assert isinstance(events, list)
    return [e for e in events if e["event_type"] in live_answers.QUESTION_EVENT_TYPES and e["alarm_code"] is not None]


# ── 1. 故障紀錄 → case；評分 ──────────────────────────────────────────────


def test_a_fault_becomes_a_case_and_the_export_scores_event_answers(farm: Farm, kit: ModuleType,
                                                                    tmp_path: Path) -> None:
    farm.drive(5)
    farm.inject(WIRE_BREAK, "WT001")
    farm.drive(60)
    export = _export(farm)
    assert (export["pack_id"], export["kind"]) == ("live", "live_ground_truth")
    (case,) = export["cases"]  # type: ignore[misc]
    assert (case["turbine_id"], case["fault_id"], case["category"]) == ("WT001", WIRE_BREAK, "sensor_fault")
    assert case["expected_alarm_codes"] == [242] and case["first_alarm_code"] == 242
    assert case["onset_ts"].endswith("Z") and case["window_end_ts"] is None and case["pre_existing"] is False
    assert export["healthy_turbines"] == ["WT002", "WT003", "WT004"]
    questions = _questions(export)
    assert [(q["turbine_id"], q["alarm_code"]) for q in questions] == [("WT001", 242)]

    # 受測系統照事件作答 → 評分端用匯出檔評兩層
    path = tmp_path / "live.json"
    path.write_text(json.dumps(export, ensure_ascii=False), encoding="utf-8")
    answers = tmp_path / "answers.jsonl"
    answers.write_text(json.dumps({
        "pack_id": "live", "turbine_id": "WT001", "event_ts": questions[0]["ts"], "alarm_code": 242,
        "retrieved": [{"page": 110}], "answer": "Bearing 1 temperature fault", "category": case["category"],
        "component": case["component"],
    }) + "\n", encoding="utf-8")
    loaded, ground_truths = kit.load_questions([path])
    components = kit.fault_score.load_vocabulary()
    valid, invalid = kit.read_event_answers(answers.read_text(encoding="utf-8").split("\n"), components)
    report = kit.score_events(loaded, valid, components, manual=kit.load_manual_qa(MANUAL_QA),
                              ground_truths=ground_truths, invalid=invalid)
    assert (report.questions, report.answered, report.invalid, report.unknown_events) == (1, 1, [], [])
    assert report.manual is not None and report.manual.questions == 1 and report.manual.point_coverage > 0
    assert report.condition is not None and report.condition.detected == 1
    assert report.condition.component_accuracy == 1.0 and report.condition.category_accuracy == 1.0


def test_a_repaired_fault_keeps_its_window_and_records_outside_the_range_are_left_out(farm: Farm) -> None:
    farm.drive(5)
    farm.inject(WIRE_BREAK, "WT001")
    farm.drive(60)
    (order,) = [o for o in farm.orders() if o.turbine_id == "WT001"]
    farm.finish(farm.start(order))
    farm.drive(30)
    (case,) = _export(farm)["cases"]  # type: ignore[misc]
    assert case["window_end_ts"] is not None and case["cleared_by"].startswith("work_order:")
    assert case["onset_ts"] < case["window_end_ts"]
    # 修好之後才開始的範圍：這筆紀錄不算；修好之前開始、但在故障之後才開始看：pre_existing
    assert _export(farm, start_s=farm._step + 10)["cases"] == []
    (late,) = _export(farm, start_s=30)["cases"]  # type: ignore[misc]
    assert late["pre_existing"] is True and late["onset_ts"] == case["onset_ts"]


# ── 2. 可觀測事件；環境性 case ────────────────────────────────────────────


def test_events_are_the_observable_ones_and_loose_events_become_environment_cases(farm: Farm) -> None:
    farm.drive(5)
    farm.inject(WIRE_BREAK, "WT001")
    farm.drive(30)
    farm.broker._record_plc_event("WT003", _plc(201, kind="info", level="I", text="Wind speed too high"))
    farm.drive(600)
    farm.broker._record_plc_event("WT003", _plc(256, kind="alarm_raised", level="A", text="Ambient temperature"))
    farm.drive(3000)
    farm.broker._record_plc_event("WT003", _plc(201, kind="info", level="I", text="Wind speed too high"))
    farm.drive(10)
    export = _export(farm)

    # 事件和對外 API 給的是同一批：逐筆過 is_observable_event、合約 §4 的欄位，沒有故障情境
    stored = [e for e in farm.broker.storage.live_events(limit=5000) if is_observable_event(e)]
    assert len(export["events"]) == len(stored) > 0  # type: ignore[arg-type]
    text = json.dumps(export["events"], ensure_ascii=False)
    assert WIRE_BREAK not in text and "workflow" not in text
    assert all(set(e) == set(live_answers.sp.EVENT_KEYS) for e in export["events"])  # type: ignore[union-attr]

    cases = {c["case_id"]: c for c in export["cases"]}  # type: ignore[union-attr]
    environment = [c for c in cases.values() if c["nuisance_cause"] == "environment"]
    # WT003：201 與 10 分鐘後的 256 算同一個；50 分鐘後的 201 另一個
    assert [(c["turbine_id"], c["expected_alarm_codes"]) for c in environment] == [("WT003", [201, 256]),
                                                                                   ("WT003", [201])]
    first = environment[0]
    assert first["category"] == "nuisance" and first["component"] is None
    assert first["window_end_ts"] > first["onset_ts"] and first["record_source"] == "environment"
    # 故障機組上的事件在故障的時間窗裡，不另外歸成環境性 case
    assert not [c for c in environment if c["turbine_id"] == "WT001"]
    assert "WT003" in export["healthy_turbines"]  # type: ignore[operator]


def test_an_environment_case_never_covers_another_case(farm: Farm) -> None:
    """兩筆沒有 case 涵蓋的事件相隔不到 30 分鐘、中間夾著一個故障：切成兩個環境性 case，時間窗不蓋住故障。"""
    farm.drive(5)
    farm.broker._record_plc_event("WT001", _plc(201, kind="info", level="I", text="Wind speed too high"))
    farm.drive(300)
    farm.inject(WIRE_BREAK, "WT001")
    farm.drive(60)
    (order,) = [o for o in farm.orders() if o.turbine_id == "WT001"]
    farm.finish(farm.start(order))
    farm.drive(120)
    farm.broker._record_plc_event("WT001", _plc(201, kind="info", level="I", text="Wind speed too high"))
    farm.drive(10)
    cases = _export(farm)["cases"]
    assert isinstance(cases, list)
    (fault,) = [c for c in cases if c["category"] == "sensor_fault"]
    before, after = [c for c in cases if c["nuisance_cause"] == "environment"]
    assert before["onset_ts"] < before["window_end_ts"] == fault["onset_ts"]      # 到故障開始為止
    assert fault["window_end_ts"] < after["onset_ts"]
    # 沒有夾著別的 case 時，這兩筆（相隔約 8 分鐘）會算成同一個
    spans = sorted((c["onset_ts"], c["window_end_ts"]) for c in cases)
    assert all(first[1] <= second[0] for first, second in zip(spans, spans[1:])), "同機組的時間窗不重疊"


def test_only_records_overlapping_the_range_are_loaded_and_too_many_is_an_error(
        farm: Farm, monkeypatch: pytest.MonkeyPatch) -> None:
    farm.drive(5)
    farm.inject(WIRE_BREAK, "WT001")
    farm.drive(60)
    (order,) = [o for o in farm.orders() if o.turbine_id == "WT001"]
    farm.finish(farm.start(order))
    farm.drive(30)
    farm.inject(WIRE_BREAK, "WT002")
    farm.drive(30)
    storage = farm.broker.storage
    first, second = storage.fault_records()
    cleared, later = first["cleared_ts"], iso_utc(T0 + timedelta(days=1))
    assert [r["id"] for r in storage.fault_records(overlapping=(iso_utc(T0), later))] == [first["id"], second["id"]]
    assert [r["id"] for r in storage.fault_records(overlapping=(cleared, later))] == [second["id"]]   # 已經修好
    assert storage.fault_records(overlapping=(iso_utc(T0), first["onset_ts"])) == []                    # 還沒發生
    # 紀錄太多：不默默截斷（少了紀錄，它的事件會被錯當成環境性的）
    monkeypatch.setattr(live_answers, "MAX_RECORDS", 1)
    with pytest.raises(live_answers.ExportTooLarge, match="故障紀錄"):
        _export(farm)
    assert len(_export(farm, start_s=farm._step - 20)["cases"]) == 1   # type: ignore[arg-type]


# ── 3. 風場事件 ───────────────────────────────────────────────────────────


def test_farm_event_cases_only_for_turbines_that_reacted(farm: Farm) -> None:
    farm.drive(10)
    storage = farm.broker.storage
    onset = iso_utc(T0 + timedelta(seconds=10))
    for turbine in ("WT002", "WT003"):
        storage.open_fault_record(turbine, GRID_DIP, "farm_event", onset)
    farm.broker._record_plc_event("WT002", _plc(482, text="Undervoltage ARU phase R-S very low"))
    farm.drive(20)
    for record in storage.open_fault_records():
        storage.update_fault_record(int(record["id"]), cleared_ts=iso_utc(T0 + timedelta(seconds=25)),
                                    cleared_by="farm_event_end")
    farm.drive(10)
    export = _export(farm)
    (case,) = export["cases"]  # type: ignore[misc]
    assert (case["turbine_id"], case["category"], case["nuisance_cause"]) == ("WT002", "nuisance", "grid_disturbance")
    assert case["expected_alarm_codes"] == [482] and case["record_source"] == "farm_event"
    # 時間窗到事件結束後 30 分鐘（不超過匯出的終點）：之後幾分鐘內的回答仍對得到這個 case
    assert case["window_end_ts"] == live_answers.sp.iso_z(iso_utc(T0 + timedelta(seconds=25 + 1800)))
    assert _export(farm, end_s=100)["cases"][0]["window_end_ts"].startswith("2026-01-01T00:01:40")  # type: ignore[index]
    assert set(export["healthy_turbines"]) == {"WT001", "WT002", "WT003", "WT004"}  # type: ignore[arg-type]


# ── 4. 端點 ───────────────────────────────────────────────────────────────


def test_endpoint_is_for_supervisors_only_even_without_enforced_login(farm: Farm,
                                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ops, "get_broker", lambda: farm.broker)
    monkeypatch.delenv("WMOM_AUTH_ENFORCE", raising=False)
    farm.drive(5)
    farm.inject(WIRE_BREAK, "WT001")
    farm.drive(30)
    body = asyncio.run(ops.live_ground_truth(start=iso_utc(T0)))
    assert body["pack_id"] == "live" and len(body["cases"]) == 1  # type: ignore[arg-type]
    assert body["sim_end"] == live_answers.sp.iso_z(iso_utc(farm.broker.live_clock()))
    for call in (ops.live_ground_truth(start="yesterday"),
                 ops.live_ground_truth(start=iso_utc(T0), end=iso_utc(T0)),
                 ops.live_ground_truth(start=iso_utc(T0), end=iso_utc(T0 + timedelta(days=500)))):
        with pytest.raises(HTTPException) as caught:
            asyncio.run(call)
        assert caught.value.status_code == 422
    monkeypatch.setattr(live_answers, "MAX_EVENTS", 0)
    with pytest.raises(HTTPException) as caught:
        asyncio.run(ops.live_ground_truth(start=iso_utc(T0)))
    assert caught.value.status_code == 422

    app = FastAPI()
    app.include_router(ops.router)
    response = TestClient(app).get("/api/operations/live-ground-truth", params={"start": iso_utc(T0)})
    assert response.status_code in (401, 403)


def test_the_export_is_not_part_of_the_external_api() -> None:
    """匯出檔出自故障紀錄：對外唯讀 API 沒有這個端點，也不 import 這個模組。"""
    from server.routers import external

    assert not [route.path for route in external.router.routes if "ground" in route.path or "answer" in route.path]
    source = (MONITORING_ROOT / "server" / "routers" / "external.py").read_text(encoding="utf-8")
    assert "live_answers" not in source and "fault_records" not in source
