"""即時風場的事件題目與標準答案（WMOM-20261129-03，DEC-20261202-01）。

每次警報事件＝一題（DEC-20261129-04）。題庫的題目在資料包的 ``events.jsonl``、答案在 ``ground_truth.json``；
即時風場沒有資料包，這裡把一段時間的可觀測事件（同對外 API 的 ``/events``），加上不對外的故障紀錄，整理成和
資料包標準答案同樣格式（合約 §7）的一份匯出檔——評分端拿它評受測系統交回的 ``event_answers.jsonl``
（``examples/rag_starter_kit/score_events.py``）。

**只給評分端**：內容出自故障紀錄（Live 版的標準答案），由永遠強制的主管端點讀
（``GET /api/operations/live-ground-truth``）。不進對外 API、準備卡、可觀測事件。

case 的來源：

- 故障紀錄裡這段時間還在的故障（產生器或手動注入）：一筆一個 case，時間窗從發生到修好（還沒修好＝到匯出的終點）。
  發生在匯出起點之前的標 ``pre_existing``（受測系統可能沒看到開頭，不評時效）。
- 風場事件的紀錄：這台機組有送出事件自己的碼才算一個 nuisance case（沒有反應的機組沒有題目）；時間窗到事件結束
  與最後一個事件自己的碼較晚者 ＋ 30 分鐘（合約 §7.1）。
- 其餘沒有任何 case 涵蓋的警報 / 跳機 / 資訊事件：同機組相隔 30 分鐘內算一個環境性 nuisance case（合約 §7.1）；
  中間夾著別的 case 時切開，時間窗不跨進同機組下一個 case。

時間窗：還沒修好的故障 ``window_end_ts`` 是 null（＝到匯出的終點）；在匯出終點之後才修好的，``window_end_ts``
是修好的時刻（比 ``sim_end`` 晚）。兩種都涵蓋到匯出的終點。
"""

from __future__ import annotations

from bisect import bisect_right
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Tuple

from server import scenario_pack as sp
from server.fault_record import ORIGIN_FARM_EVENT
from server.storage import is_observable_event
from simulator.ground_truth import CONTRACT_VERSION, FAULT_CATEGORIES, NUISANCE_WINDOW_GRACE_S, environment_answer
from simulator.time_utils import iso_utc, parse_iso

if TYPE_CHECKING:
    from server.data_broker import DataBroker

JsonValue = sp.JsonValue

# 即時風場的題目來源 ID：受測系統的 event_answers.jsonl 在 pack_id 填這個值
LIVE_PACK_ID = "live"
EXPORT_KIND = "live_ground_truth"
# 算一題的事件（同 score_events.QUESTION_EVENT_TYPES）
QUESTION_EVENT_TYPES = frozenset({"alarm_raised", "trip", "info"})
# 一次最多匯出這麼多筆事件、這麼多筆故障紀錄：超過請縮短時間範圍（不默默截斷——少了紀錄，它的事件會被錯當成環境性的）
MAX_EVENTS = 50_000
MAX_RECORDS = 20_000
_SCAN_BATCH = 2000


class ExportTooLarge(ValueError):
    """時間範圍裡的事件或故障紀錄太多。"""


def _z(value: Optional[str]) -> Optional[str]:
    return sp.iso_z(value) if value else None


def _observable_events(broker: "DataBroker", start: datetime, end: datetime) -> List[Dict[str, JsonValue]]:
    """``[start, end)`` 的可觀測事件（合約 §4 格式），依寫入順序。"""
    out: List[Dict[str, JsonValue]] = []
    cursor = 0
    while True:
        batch = broker.storage.live_events(after_id=cursor, start=iso_utc(start), end=iso_utc(end), limit=_SCAN_BATCH)
        for event in batch:
            cursor = int(event["id"])
            if not is_observable_event(event):
                continue
            packed = sp.pack_event(event)
            if packed is not None:
                out.append(packed)
        if len(out) > MAX_EVENTS:
            raise ExportTooLarge(f"這段時間的事件超過 {MAX_EVENTS} 筆，請縮短時間範圍")
        if len(batch) < _SCAN_BATCH:
            return out


def _record_cases(broker: "DataBroker", start: datetime, end: datetime) -> List[Dict[str, JsonValue]]:
    """故障紀錄 → case（合約 §7 的欄位）：只取時間窗和 ``[start, end)`` 有重疊的。"""
    cases: List[Dict[str, JsonValue]] = []
    records = broker.fault_records.cases(limit=MAX_RECORDS + 1, overlapping=(iso_utc(start), iso_utc(end)))
    if len(records) > MAX_RECORDS:
        raise ExportTooLarge(f"這段時間的故障紀錄超過 {MAX_RECORDS} 筆，請縮短時間範圍")
    for record in reversed(records):
        onset = parse_iso(str(record["onset_ts"]))
        cleared = parse_iso(str(record["cleared_ts"])) if record.get("cleared_ts") else None
        if onset >= end or (cleared is not None and cleared <= start) or "category" not in record:
            continue
        observed: Sequence[Dict[str, object]] = record.get("observed") or []  # type: ignore[assignment]
        expected_seen = [int(str(o["code"])) for o in observed if o.get("expected")]
        window_end = cleared
        if record["source"] == ORIGIN_FARM_EVENT:
            if not expected_seen:
                continue  # 這台機組對這次風場事件沒有反應：沒有題目
            if cleared is not None:
                last = max(parse_iso(str(o["ts"])) for o in observed if o.get("expected"))
                window_end = min(max(cleared, last) + timedelta(seconds=NUISANCE_WINDOW_GRACE_S), end)
        cases.append({
            **{key: value for key, value in record.items() if key not in ("observed", "source", "cleared_ts")},
            "onset_ts": _z(str(record["onset_ts"])),
            "window_end_ts": _z(iso_utc(window_end)) if window_end is not None else None,
            "first_alarm_ts": _z(record.get("first_alarm_ts")),  # type: ignore[arg-type]
            "trip_ts": _z(record.get("trip_ts")),  # type: ignore[arg-type]
            "observed_alarm_codes": list(dict.fromkeys(expected_seen)),
            "other_observed_codes": list(dict.fromkeys(
                int(str(o["code"])) for o in observed if not o.get("expected"))),
            "record_source": record["source"],
            "farm_event_id": None,
            "superseded": False,
            "pre_existing": onset < start,
        })
    return cases


def _covered(cases: Sequence[Dict[str, JsonValue]], end: datetime) -> Dict[str, List[Tuple[datetime, datetime]]]:
    """機組 → 各 case 的時間窗合併成互不重疊的區間 ``(起, 迄)``，依起點排序。"""
    spans: Dict[str, List[Tuple[datetime, datetime]]] = {}
    for case in cases:
        window_end = parse_iso(str(case["window_end_ts"])) if case.get("window_end_ts") else end
        spans.setdefault(str(case["turbine_id"]), []).append((parse_iso(str(case["onset_ts"])), window_end))
    merged: Dict[str, List[Tuple[datetime, datetime]]] = {}
    for turbine, items in spans.items():
        out: List[Tuple[datetime, datetime]] = []
        for first, last in sorted(items):
            if out and first <= out[-1][1]:
                out[-1] = (out[-1][0], max(out[-1][1], last))
            else:
                out.append((first, last))
        merged[turbine] = out
    return merged


def _environment_cases(events: Sequence[Dict[str, JsonValue]], cases: Sequence[Dict[str, JsonValue]],
                       end: datetime) -> List[Dict[str, JsonValue]]:
    """沒有任何 case 涵蓋的警報 / 跳機 / 資訊事件 → 環境性 nuisance case。

    同機組相隔 30 分鐘內算一個；兩筆事件中間夾著別的 case 的時間窗時切開（否則環境性 case 的時間窗會蓋住
    那個 case：同一段時間不能同時是故障和環境性干擾），時間窗也不跨進同機組下一個 case。
    """
    grace = timedelta(seconds=NUISANCE_WINDOW_GRACE_S)
    covered = _covered(cases, end)
    starts = {turbine: [first for first, _ in spans] for turbine, spans in covered.items()}

    def in_a_case(turbine: str, ts: datetime) -> bool:
        index = bisect_right(starts.get(turbine, []), ts) - 1
        return index >= 0 and ts <= covered[turbine][index][1]

    def next_case_start(turbine: str, ts: datetime) -> Optional[datetime]:
        """``ts`` 之後開始的第一個 case 的起點。"""
        index = bisect_right(starts.get(turbine, []), ts)
        return starts[turbine][index] if index < len(starts.get(turbine, [])) else None

    loose: Dict[str, List[Tuple[datetime, Dict[str, JsonValue]]]] = {}
    for event in events:
        if event.get("event_type") not in QUESTION_EVENT_TYPES or not isinstance(event.get("alarm_code"), int):
            continue
        turbine, ts = str(event["turbine_id"]), parse_iso(str(event["ts"]))
        if not in_a_case(turbine, ts):
            loose.setdefault(turbine, []).append((ts, event))
    out: List[Dict[str, JsonValue]] = []
    for turbine in sorted(loose):
        groups: List[List[Tuple[datetime, Dict[str, JsonValue]]]] = []
        for item in sorted(loose[turbine], key=lambda pair: pair[0]):
            previous = groups[-1][-1][0] if groups else None
            boundary = next_case_start(turbine, previous) if previous is not None else None
            if previous is not None and item[0] - previous <= grace and (boundary is None or boundary > item[0]):
                groups[-1].append(item)
            else:
                groups.append([item])
        for group in groups:
            first_ts, last_ts = group[0][0], group[-1][0]
            window_end = min(last_ts + grace, end)
            boundary = next_case_start(turbine, last_ts)
            if boundary is not None:
                window_end = min(window_end, boundary)
            codes = list(dict.fromkeys(int(str(event["alarm_code"])) for _, event in group))
            alarms = [(ts, event) for ts, event in group if event["event_type"] in ("alarm_raised", "trip")]
            trips = [(ts, event) for ts, event in group if event["event_type"] == "trip"]
            out.append({
                "case_id": f"live-env-{turbine}-{first_ts.strftime('%Y%m%dT%H%M%S')}",
                "turbine_id": turbine,
                **environment_answer(codes),
                "onset_ts": _z(iso_utc(first_ts)),
                "window_end_ts": _z(iso_utc(window_end)),
                "first_alarm_ts": _z(iso_utc(alarms[0][0])) if alarms else None,
                "first_alarm_code": alarms[0][1]["alarm_code"] if alarms else None,
                "trip_ts": _z(iso_utc(trips[0][0])) if trips else None,
                "trip_code": trips[0][1]["alarm_code"] if trips else None,
                "observed_alarm_codes": list(codes),
                "other_observed_codes": [],
                "record_source": "environment",
                "farm_event_id": None,
                "superseded": False,
                "pre_existing": False,
            })
    return out


def live_ground_truth(broker: "DataBroker", start: datetime, end: datetime,
                      turbines: Optional[Sequence[str]] = None) -> Dict[str, JsonValue]:
    """一段時間的即時風場 → 事件題目與標準答案。

    Args:
        broker: 風場的 broker。
        start: 時間下限（含），風場時鐘。
        end: 時間上限（不含）。
        turbines: 全場機組；None＝即時模擬的機組，沒在跑時取事件與紀錄裡出現的。

    Returns:
        和資料包 ``ground_truth.json`` 同樣格式（合約 §7：``pack_id``、``sim_start`` / ``sim_end``、``turbines``、
        ``healthy_turbines``、``cases``），另加 ``events``（這段時間的可觀測事件，合約 §4 格式）。``pack_id`` 固定是
        ``live``。

    Raises:
        ExportTooLarge: 事件超過 ``MAX_EVENTS`` 筆，或故障紀錄超過 ``MAX_RECORDS`` 筆。
    """
    events = _observable_events(broker, start, end)
    cases = _record_cases(broker, start, end)
    cases += _environment_cases(events, cases, end)
    cases.sort(key=lambda case: (str(case["onset_ts"]), str(case["case_id"])))
    listed = list(turbines if turbines is not None else broker.turbine_ids)
    if not listed:
        listed = sorted({str(e["turbine_id"]) for e in events if e.get("turbine_id")}
                        | {str(c["turbine_id"]) for c in cases})
    faulty = {str(c["turbine_id"]) for c in cases if c.get("category") in FAULT_CATEGORIES}
    return {
        "contract_version": CONTRACT_VERSION,
        "kind": EXPORT_KIND,
        "pack_id": LIVE_PACK_ID,
        "turbine_model": "Z72",
        "turbines": list(listed),
        "sim_start": _z(iso_utc(start)),
        "sim_end": _z(iso_utc(end)),
        "healthy_turbines": [t for t in listed if t not in faulty],
        "cases": list(cases),
        "farm_events": [],
        "unattributed_events": [],
        "events": list(events),
    }
