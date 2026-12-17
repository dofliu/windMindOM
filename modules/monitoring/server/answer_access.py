"""誰看得到答案，看不到的人拿到什麼（WMOM-20261210-02 / -16，DEC-20261210-01、DEC-20261217-01）。

仿真風場的「答案」＝故障情境、注入與修復的紀錄、模擬器的內部量（疲勞損傷、剩餘壽命、電驛狀態……真實 Z72
沒有這些 tag，而且會直接透露劣化程度）。強制登入（``WMOM_AUTH_ENFORCE=true``）時答案只給主管與管理員
（``FAULT_VIEW_ROLES``）；員工、組長、總務登入後看到的是真實 SCADA 也看得到的東西，和給外部系統的同一條線：

- **讀值**（``hide_answers``）：``activeFaults`` 是 null、``scadaTags`` 沒有 ``MODEL_INTERNAL_TAGS``、由內部量
  填的欄位（疲勞損傷）是 null。``/ws/realtime``、``GET /api/turbines``、``/api/turbines/{id}``、
  ``/api/export/snapshot`` 同一套。
- **歷史讀值**（``visible_history_rows``）：``scada`` 沒有內部量。
- **歷史事件**（``visible_events``）：只有可觀測事件（``storage.is_observable_event``：PLC 事件與運轉狀態轉換），
  而且停機原因只給 PLC 看得到的那幾種（``visible_shutdown_cause``）——模擬器內部的原因（例：帶著還沒修的故障
  被擋住重啟）不給。「Fault injected: <情境>」、故障生命週期、工單修了哪些故障、疲勞等級都不在裡面。
- **趨勢的 tag**（``visible_tags``）：內部量不給。

整頁都是答案的端點（情境庫、故障情境清單、測試計畫、疲勞警報紀錄、電網的覆寫狀態、session 清單）不在這裡
過濾，直接掛 ``require_role(Role.SUPERVISOR)``。

不強制登入（開發、教室裡的示範）時照舊什麼都看得到：``resolve_actor_when_enforced`` 回 None，``sees_answers``
是 True。
"""

from __future__ import annotations

import json
from typing import Dict, FrozenSet, Iterable, List, Mapping, Optional, Sequence, TypeVar

from modules.auth.dependencies import Actor
from modules.auth.roles import Role

try:
    from .models import TurbineReading
    from .scenario_pack import MODEL_INTERNAL_TAGS, stop_reason
    from .storage import is_observable_event
except ImportError:  # sys.path 注入模式（modules/monitoring 在 sys.path）
    from server.models import TurbineReading  # type: ignore[no-redef]
    from server.scenario_pack import MODEL_INTERNAL_TAGS, stop_reason  # type: ignore[no-redef]
    from server.storage import is_observable_event  # type: ignore[no-redef]

# 看得到答案的角色：會注入 / 清除故障的人（主管）與管理員
FAULT_VIEW_ROLES: FrozenSet[Role] = frozenset({Role.SUPERVISOR, Role.ADMIN})
# 讀值裡由模擬器內部量填的欄位（``data_broker._sim_output_to_reading``：WLOD_Dmg*）；新增這種欄位要加進來
# （``test_answer_access.py`` 用每個內部量都帶記號的讀值檢查藏過之後找不到任何記號）
INTERNAL_READING_FIELDS: FrozenSet[str] = frozenset({
    "damageTowerFa", "damageTowerSs", "damageBladeFlap", "damageBladeEdge",
})
# PLC 事件的 payload 給出去的鍵（事件碼、等級、文字、PLC tag、訊號值與設定值——自動開的工單上也寫這些）
_PLC_PAYLOAD_KEYS = ("turbineId", "kind", "code", "level", "text", "plcTag", "eventId", "value", "setpoint")
# 歷史事件給出去的欄位（``history_events`` 的欄位；``payload`` / ``payload_json`` 另外處理）
_EVENT_COLUMNS = ("id", "timestamp", "end_timestamp", "turbine_id", "session_id")

_V = TypeVar("_V")


def sees_answers(actor: Optional[Actor]) -> bool:
    """這個身分看不看得到答案（故障情境、模擬器內部量）。

    Args:
        actor: 已驗證的身分；None＝沒有強制登入（``resolve_actor_when_enforced`` 的回傳），什麼都看得到。

    Returns:
        主管、管理員或沒有強制登入時是 True。
    """
    return actor is None or actor.role in FAULT_VIEW_ROLES


# -02 的名字（那時只管 ``activeFaults``）；同一個判斷
sees_active_faults = sees_answers


def hide_internal_tags(scada: Mapping[str, _V]) -> Dict[str, _V]:
    """拿掉 tag 字典裡的模擬器內部量（``MODEL_INTERNAL_TAGS``）。

    Args:
        scada: tag ID → 值。

    Returns:
        沒有內部量的新字典（順序照原本的；原本的不改）。
    """
    return {tag: value for tag, value in scada.items() if tag not in MODEL_INTERNAL_TAGS}


def visible_tags(tags: Iterable[str]) -> List[str]:
    """tag 清單裡看得到的那些（拿掉模擬器內部量，順序不變）。"""
    return [tag for tag in tags if tag not in MODEL_INTERNAL_TAGS]


def hide_answers(readings: Sequence[TurbineReading]) -> List[TurbineReading]:
    """讀值給看不到答案的角色的版本。

    ``activeFaults`` 是 None、``scadaTags`` 沒有模擬器內部量、由內部量填的欄位（``INTERNAL_READING_FIELDS``）
    是 None；其他欄位不變。

    Args:
        readings: 目前的讀值。

    Returns:
        副本（原本的物件不改）。
    """
    blank: Dict[str, object] = {name: None for name in INTERNAL_READING_FIELDS}
    out: List[TurbineReading] = []
    for reading in readings:
        update: Dict[str, object] = {"activeFaults": None, **blank}
        if reading.scadaTags is not None:
            update["scadaTags"] = hide_internal_tags(reading.scadaTags)
        out.append(reading.model_copy(update=update))
    return out


def visible_history_rows(rows: Iterable[Mapping[str, object]]) -> List[Dict[str, object]]:
    """歷史讀值（``storage.query_history`` 的列）給看不到答案的角色的版本。

    ``scada`` 沒有模擬器內部量，``scada_json`` 跟著重寫；其他欄位（時間、機組、狀態、功率等真實量）不變。
    ``scada_json`` 解析不出來的列（沒有 ``scada``）不給原字串。

    Args:
        rows: 歷史讀值的列。

    Returns:
        新的列（原本的不改）。
    """
    out: List[Dict[str, object]] = []
    for row in rows:
        clean = dict(row)
        scada = clean.get("scada")
        if isinstance(scada, dict):
            visible = hide_internal_tags(scada)
            clean["scada"] = visible
            if "scada_json" in clean:
                clean["scada_json"] = json.dumps(visible)
        elif "scada_json" in clean:
            clean["scada_json"] = None
        out.append(clean)
    return out


def visible_shutdown_cause(cause: object) -> Optional[str]:
    """機組回報的停機原因裡，PLC 看得到的那些。

    看得到＝``scenario_pack.stop_reason`` 認得的（PLC 跳機、風太大 / 太小、電網、超速、操作員）；其他是模擬器
    內部的詞彙（例：``maintenance_lock``——帶著還沒修的故障被擋住重啟，等於說「這台有真的故障」），不給。

    Args:
        cause: ``TurbinePhysicsModel`` 的停機原因。

    Returns:
        看得到就原樣回，否則 None。
    """
    if isinstance(cause, str) and stop_reason(cause) is not None:
        return cause
    return None


def visible_event(event: Mapping[str, object]) -> Optional[Dict[str, object]]:
    """一筆歷史事件給看不到答案的角色的版本。

    Args:
        event: ``storage.query_events`` 的事件（``payload`` 已解析）。

    Returns:
        可觀測事件 → 同樣欄位的新事件：PLC 事件的 payload 只留 ``_PLC_PAYLOAD_KEYS``；運轉狀態轉換的停機原因
        經 ``visible_shutdown_cause``，標題與說明由看得到的原因重新產生（和記錄當時同一套規則）。
        不可觀測的事件回 None。
    """
    if not is_observable_event(dict(event)):
        return None
    raw = event.get("payload")
    payload: Mapping[str, object] = raw if isinstance(raw, dict) else {}
    out: Dict[str, object] = {key: event[key] for key in _EVENT_COLUMNS if key in event}
    if event.get("source") == "plc":
        clean: Dict[str, object] = {key: payload[key] for key in _PLC_PAYLOAD_KEYS if key in payload}
        out.update(event_type=event.get("event_type"), source="plc",
                   title=event.get("title"), detail=event.get("detail"))
    else:
        fields = _state_transition(event.get("turbine_id"), payload)
        if fields is None:
            return None
        clean = fields.pop("payload")  # type: ignore[assignment]  # _state_transition_fields 的 payload 是 dict
        out.update(event_type=fields["event_type"], source="simulator",
                   title=fields["title"], detail=fields["detail"])
    out["payload"] = clean
    out["payload_json"] = json.dumps(clean, ensure_ascii=False)
    return out


def _state_transition(turbine_id: object, payload: Mapping[str, object]) -> Optional[Dict[str, object]]:
    """運轉狀態轉換的事件欄位，停機原因只用看得到的（規則同記錄當時的 ``_state_transition_fields``）。"""
    try:
        from .data_broker import DataBroker
    except ImportError:  # sys.path 注入模式
        from server.data_broker import DataBroker  # type: ignore[no-redef]

    from_state, to_state = payload.get("fromState"), payload.get("toState")
    if not isinstance(from_state, int) or not isinstance(to_state, int):
        return None
    return DataBroker._state_transition_fields(
        str(turbine_id or payload.get("turbineId") or ""), from_state, to_state,
        visible_shutdown_cause(payload.get("shutdownCause")))


def visible_events(events: Iterable[Mapping[str, object]]) -> List[Dict[str, object]]:
    """歷史事件給看不到答案的角色的版本（不可觀測的拿掉，順序不變）。

    Args:
        events: ``storage.query_events`` 的事件。

    Returns:
        ``visible_event`` 不是 None 的那些。
    """
    out: List[Dict[str, object]] = []
    for event in events:
        shown = visible_event(event)
        if shown is not None:
            out.append(shown)
    return out
