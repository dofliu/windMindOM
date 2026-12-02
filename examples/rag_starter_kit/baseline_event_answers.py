"""事件題目的基準：每次警報事件答一題，只查事件清單（Appendix C）（WMOM-20261129-03）。

示範 ``event_answers.jsonl`` 的格式（``docs/integration/event_questions_v1.md``），也是要超越的基準。只用 Python
標準函式庫。做法刻意簡單：

- **手冊**：只用資料包附的 ``alarm_catalog.json``——這個事件碼在 Appendix C 的那一頁、原因與處置。
  所以它找不到 Appendix C 以外的內容：判定條件與設定值（Appendix D）、機組的反應、復位與重啟的程序、
  安全注意事項、相關的功能描述都在手冊的其他章節。
- **實際狀況**：沿用 ``baseline_assistant.py``——看警報文字的關鍵字猜元件與類別。

用法::

    python baseline_event_answers.py packs/ -o event_answers/baseline.jsonl
    python score_events.py --events packs/ --event-answers event_answers/baseline.jsonl --answers answers/
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from baseline_assistant import BaselineAssistant, pack_dirs, read_events

# 算一題的事件（同 score_events.QUESTION_EVENT_TYPES）
QUESTION_EVENT_TYPES = ("alarm_raised", "trip", "info")


def read_catalog(pack_dir: Path) -> Dict[int, Dict[str, object]]:
    """資料包的警報目錄：事件碼 → 條目（``manual_page``、``cause``、``rectification``）。

    Args:
        pack_dir: 資料包目錄。

    Returns:
        事件碼 → 條目。
    """
    data = json.loads((pack_dir / "alarm_catalog.json").read_text(encoding="utf-8"))
    return {int(entry["code"]): entry for entry in data["events"]}


def answer_events(pack_id: str, events: Iterable[Dict[str, object]],
                  catalog: Dict[int, Dict[str, object]]) -> List[Dict[str, object]]:
    """依事件逐筆作答（只用到當下以前的事件）。

    Args:
        pack_id: 資料包 ID。
        events: 依時間排序的事件。
        catalog: ``read_catalog`` 的結果。

    Returns:
        ``event_answers.jsonl`` 的每一行。
    """
    assistant = BaselineAssistant()
    answers: List[Dict[str, object]] = []
    for event in events:
        judgement = assistant.on_event(event)
        code = event.get("alarm_code")
        if event.get("event_type") not in QUESTION_EVENT_TYPES or not isinstance(code, int):
            continue
        entry = catalog.get(code, {})
        page = entry.get("manual_page")
        parts = [f"Event {code}: {event.get('alarm_text')} (level {event.get('alarm_level')})."]
        if entry.get("cause"):
            parts.append(f"Cause: {entry['cause']}")
        if entry.get("rectification"):
            parts.append(f"Rectification: {entry['rectification']}")
        answer: Dict[str, object] = {
            "pack_id": pack_id, "turbine_id": event["turbine_id"], "event_ts": event["ts"], "alarm_code": code,
            "ts": event["ts"],
            "retrieved": [{"page": page, "section": "C"}] if isinstance(page, int) else [],
            "answer": " ".join(parts),
            "reason": "Looked up the event code in the list of events (Appendix C) only.",
        }
        if judgement is not None:
            answer.update(category=judgement["category"], component=judgement["component"],
                          manual_refs=judgement["manual_refs"])
        answers.append(answer)
    return answers


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 進入點。

    Args:
        argv: 命令列參數（測試用）；None＝``sys.argv``。

    Returns:
        exit code。
    """
    parser = argparse.ArgumentParser(description="事件題目的基準：只查 Appendix C")
    parser.add_argument("packs", type=Path, nargs="+", help="資料包目錄，或裝著資料包的目錄")
    parser.add_argument("-o", "--output", type=Path, required=True, help="輸出的 event_answers.jsonl")
    args = parser.parse_args(argv)
    rows: List[Dict[str, object]] = []
    for pack_dir in pack_dirs(args.packs):
        pack_id, events = read_events(pack_dir)
        rows.extend(answer_events(pack_id, events, read_catalog(pack_dir)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print(f"寫了 {args.output}：{len(rows)} 題")
    return 0


if __name__ == "__main__":
    sys.exit(main())
