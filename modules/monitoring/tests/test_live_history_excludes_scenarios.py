"""即時風場的歷史查詢與 CSV 匯出不混進情境的讀值（WMOM-20261210-08）。

完整功能測試的 SCN-ISO-01：產生兩個情境之後，``GET /api/turbines/WT001/history`` 回 2673 列，其中 720 列是情境的、
654 列的時間比風場時鐘還晚（情境的時間從產生當下往後排）——歷史資料頁的圖與「下載 CSV」都混進了題庫的資料。
事件那邊早就排除情境 session（``get_history_events``），讀值沒有。鎖住：

1. 不指定 session 的歷史查詢（歷史資料頁、``/api/export/history`` 的 JSON 與 CSV）只給即時風場的讀值：
   情境 session 的不給；沒有 session 的舊資料、實接 SCADA 的 session 照給。
2. 排除在 SQL 裡、在 ``LIMIT`` 之前：情境的時間比即時的晚，依時間倒序取前幾筆時不會把即時的讀值擠掉。
3. 情境的讀值照樣從 ``/api/scenarios/{id}/turbines/{tid}/history`` 調閱（``session_id``）。
"""

from __future__ import annotations

import csv
import io
import sys
from pathlib import Path
from typing import Dict, List

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

from server.data_broker import DataBroker  # noqa: E402
from server.routers import export as export_ep  # noqa: E402
from server.routers import turbines as turbines_ep  # noqa: E402
from server.storage import Storage  # noqa: E402

# 寫進去的時間戳是 iso_utc 的固定格式（time_utils）
LIVE_TIMES = [f"2026-12-10T08:00:{second:02d}.000000+00:00" for second in range(0, 60, 10)]   # 6 筆
SCENARIO_TIMES = [f"2026-12-10T09:{minute:02d}:00.000000+00:00" for minute in range(10)]     # 10 筆，都比即時晚


def _reading(turbine_id: str, ts: str, power_kw: float) -> Dict[str, object]:
    return {"timestamp": ts, "turbine_id": turbine_id, "operational_state": "PRODUCING", "wind_speed": 8.0,
            "total_power": power_kw * 1000.0, "scada": {"WTUR_TurSt": 6, "WTUR_TotPwrAt": power_kw}}


@pytest.fixture
def storage(tmp_path: Path) -> Storage:
    """即時風場（power 1000 kW）、沒有 session 的舊讀值（2000）、實接 SCADA（3000）、兩個情境（9000 / 9100）。"""
    db = Storage(db_path=str(tmp_path / "farm.db"))
    live = db.create_session(data_source="SIMULATION", turbine_count=2)
    db.store_readings([_reading("WT001", ts, 1000.0) for ts in LIVE_TIMES[:4]], live)
    db.store_readings([_reading("WT001", LIVE_TIMES[4], 2000.0)])  # session_id 是 NULL（很早以前的資料）
    real = db.create_session(data_source="OPC", turbine_count=2, config={"kind": "real_scada"})
    db.store_readings([_reading("WT001", LIVE_TIMES[5], 3000.0)], real)
    for power, kind_name in ((9000.0, "颱風"), (9100.0, "電網擾動")):
        scenario = db.create_session(data_source="SIMULATION", turbine_count=2,
                                     config={"kind": db.SCENARIO_KIND, "name": kind_name})
        db.store_readings([_reading(tid, ts, power) for ts in SCENARIO_TIMES for tid in ("WT001", "WT002")],
                          scenario)
    db.store_readings([_reading("WT002", LIVE_TIMES[0], 1000.0)], live)
    return db


class _Broker:
    """真的 ``DataBroker.get_history`` / ``get_history_events`` / ``knows_turbine``（只用到 ``storage``）。

    沒有資料來源在跑（``turbine_ids`` 是空的）：機組認不認得只看歷史裡有沒有它的讀值（WMOM-20261210-06）。
    """

    get_history = DataBroker.get_history
    get_history_events = DataBroker.get_history_events
    knows_turbine = DataBroker.knows_turbine
    turbine_ids: tuple = ()

    def __init__(self, storage: Storage) -> None:
        self.storage = storage


@pytest.fixture
def client(storage: Storage, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("WMOM_AUTH_ENFORCE", "false")
    broker = _Broker(storage)
    for module in (turbines_ep, export_ep):
        monkeypatch.setattr(module, "get_broker", lambda: broker)
    app = FastAPI()
    app.include_router(turbines_ep.router)
    app.include_router(export_ep.router)
    return TestClient(app)


def _powers(rows: List[Dict[str, object]]) -> List[float]:
    return [float(row["scada"]["WTUR_TotPwrAt"]) for row in rows]  # type: ignore[index]  # scada 是 dict


def _scenario_ids(storage: Storage) -> List[int]:
    return [int(s["id"]) for s in storage.list_scenarios()]


# ── 1. 端點：歷史資料頁與匯出 ─────────────────────────────────────────────────


def test_issue_repro_history_page_gets_only_live_readings(client: TestClient) -> None:
    """issue 的重現：以前 limit 500 回的前 20 筆全是情境的（時間比較晚），即時的被擠到後面。"""
    body = client.get("/api/turbines/WT001/history", params={"limit": 500}).json()
    assert body["count"] == len(LIVE_TIMES)
    assert sorted(_powers(body["data"])) == [1000.0] * 4 + [2000.0, 3000.0]
    assert [row["timestamp"] for row in body["data"]] == sorted(LIVE_TIMES, reverse=True)


def test_limit_counts_live_readings_only(client: TestClient) -> None:
    """依時間倒序取 3 筆：是即時最新的 3 筆，不是情境的 3 筆（情境比較晚）。"""
    body = client.get("/api/turbines/WT001/history", params={"limit": 3}).json()
    assert [row["timestamp"] for row in body["data"]] == sorted(LIVE_TIMES, reverse=True)[:3]


def test_time_range_inside_the_scenario_window_has_no_live_rows(client: TestClient) -> None:
    body = client.get("/api/turbines/WT001/history",
                      params={"start": SCENARIO_TIMES[0], "end": SCENARIO_TIMES[-1]}).json()
    assert body["count"] == 0 and body["data"] == []


def test_json_export_gets_only_live_readings(client: TestClient) -> None:
    body = client.get("/api/export/history", params={"turbine_id": "WT001"}).json()
    assert sorted(_powers(body["data"])) == [1000.0] * 4 + [2000.0, 3000.0]


def test_csv_export_gets_only_live_readings(client: TestClient) -> None:
    response = client.get("/api/export/history", params={"turbine_id": "WT001", "format": "csv"})
    assert response.status_code == 200
    rows = list(csv.DictReader(io.StringIO(response.text)))
    assert len(rows) == len(LIVE_TIMES)
    timestamps = {row["timestamp"] for row in rows}
    assert timestamps == set(LIVE_TIMES)
    assert not timestamps & set(SCENARIO_TIMES)


# ── 2. storage 與情境調閱 ─────────────────────────────────────────────────────


def test_scenario_readings_are_still_available_by_session(storage: Storage) -> None:
    broker = _Broker(storage)
    first, second = sorted(_scenario_ids(storage))
    for scenario, power in ((first, 9000.0), (second, 9100.0)):
        rows = broker.get_history("WT001", limit=1000, session_id=scenario)
        assert len(rows) == len(SCENARIO_TIMES) and set(_powers(rows)) == {power}


def test_storage_default_is_unchanged(storage: Storage) -> None:
    """``Storage.query_history`` 本身預設不排除（呼叫端決定）；broker 不指定 session 時排除。"""
    every = storage.query_history("WT001", limit=1000)
    assert len(every) == len(LIVE_TIMES) + 2 * len(SCENARIO_TIMES)
    live_only = storage.query_history("WT001", limit=1000, exclude_scenario_sessions=True)
    assert len(live_only) == len(LIVE_TIMES)


def test_session_id_wins_over_the_exclusion(storage: Storage) -> None:
    """給了情境的 session_id 就是要那個情境：排除旗標不影響。"""
    scenario = _scenario_ids(storage)[0]
    rows = storage.query_history("WT001", limit=1000, session_id=scenario, exclude_scenario_sessions=True)
    assert len(rows) == len(SCENARIO_TIMES)


def test_other_turbines_are_not_mixed_in(client: TestClient) -> None:
    body = client.get("/api/turbines/WT002/history").json()
    assert body["count"] == 1 and _powers(body["data"]) == [1000.0]
