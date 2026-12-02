"""事件題目評分：每次警報事件＝一題（WMOM-20261129-03，DEC-20261129-04 / DEC-20261202-01）。

只用 Python 標準函式庫；第 2 層沿用同目錄的 ``score.py``。格式見 ``docs/integration/event_questions_v1.md``。

模擬風場每送出一次警報 / 跳機 / 資訊事件就是一題（資料包的 ``events.jsonl``，或對外 API 的 ``/events``）。
受測系統每答一題在 ``event_answers.jsonl`` 寫一行，評分分兩層：

- **第 1 層：手冊**——只看事件碼。對手冊 QA 答案檔（每個碼在整本手冊裡相關的段落與答案要點）：找到的頁
  涵蓋了幾個要點、Appendix C 以外的要點有沒有找到、意思 / 處置 / 復位三類是不是都有、找到的頁有多少是相關的。
  回答的文字這裡不評，另出一份對照表（``--sheet``）給人看；``grade_event_answers.py`` 把它交給 Claude 逐個要點評。
- **第 2 層：實際狀況**——有 ``category`` 的答案轉成合約 §6 的預測，照合約 §8 依「一個故障」評一次。

用法::

    python score_events.py --events packs/ --event-answers my.jsonl --answers answers/
    python score_events.py --events packs/ --event-answers my.jsonl --answers answers/ --sheet sheet.md
    python score_events.py --events live.json --event-answers my.jsonl

``--events`` 是題目的來源：資料包目錄（或裝著資料包的目錄）、或即時風場的匯出檔（評分端從伺服器取得，內含
事件與標準答案）。``--answers`` 是第 2 層的標準答案（同 ``score.py``）；``--manual-qa`` 是第 1 層的答案檔
（沒給時用這個目錄裡的 ``z72_manual_qa.json``；找不到就不評第 1 層）。
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple

import score as fault_score

KIT_DIR = Path(__file__).resolve().parent
EVENT_ANSWERS_VERSION = "1.1"
# 算一題的事件：警報成立、跳機、資訊事件（解除、復位、狀態轉換不是題目）
QUESTION_EVENT_TYPES = ("alarm_raised", "trip", "info")
# 找到的段落只看前 10 頁（去重後）：整本手冊都列出來換不到分數
MAX_RETRIEVED = 10
REQUIRED_KINDS = ("meaning", "actions", "reset_restart")
KIND_LABELS = {
    "meaning": "意思與原因", "condition": "判定條件與設定值", "system_response": "機組的反應", "actions": "處置",
    "reset_restart": "復位與重啟", "safety": "安全", "related_function": "相關的功能描述",
}
# 手冊 QA 答案檔裡「事件清單」（Appendix C）的章節編號
EVENT_LIST_SECTION = "C"
# 對照表每個碼最多列幾種不同的回答；每則回答 / 原因最多幾個字（受測端給的文字，過長的截斷）
SHEET_ANSWERS_PER_CODE = 3
SHEET_TEXT_LIMIT = 4000
# 文字報告最多列幾行不計分的行（完整清單在 --json）
REPORT_PROBLEM_LINES = 20
MANUAL_QA_NAME = "z72_manual_qa.json"

JsonObject = Dict[str, object]
QuestionKey = Tuple[str, str, datetime, int]


# ── 題目 ─────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Question:
    """一題：一次警報 / 跳機 / 資訊事件。

    Attributes:
        pack_id: 題目的來源（資料包 ID；即時風場的匯出檔是 ``live``）。
        turbine_id: 機組。
        ts: 事件時間（UTC）。
        ts_text: 事件原本的時間字串（報告用）。
        event_type: ``alarm_raised`` / ``trip`` / ``info``。
        code: 事件碼。
        level: 等級（A / T1 / T2 / I）。
        text: PLC 文字。
    """

    pack_id: str
    turbine_id: str
    ts: datetime
    ts_text: str
    event_type: str
    code: int
    level: Optional[str]
    text: Optional[str]

    @property
    def key(self) -> QuestionKey:
        """對答案用的鍵：來源、機組、事件時間、事件碼。"""
        return (self.pack_id, self.turbine_id, self.ts, self.code)


def questions_from_events(pack_id: str, events: Iterable[JsonObject]) -> List[Question]:
    """事件（合約 §4 格式）→ 題目。

    Args:
        pack_id: 題目的來源。
        events: 事件，欄位同 ``events.jsonl``。

    Returns:
        依事件順序的題目（同一把鍵只留第一筆）。
    """
    seen: Dict[QuestionKey, Question] = {}
    for event in events:
        code = event.get("alarm_code")
        if event.get("event_type") not in QUESTION_EVENT_TYPES or not isinstance(code, int) or isinstance(code, bool):
            continue
        level, text = event.get("alarm_level"), event.get("alarm_text")
        question = Question(
            pack_id=pack_id, turbine_id=str(event["turbine_id"]), ts=fault_score.parse_ts(str(event["ts"])),
            ts_text=str(event["ts"]), event_type=str(event["event_type"]), code=code,
            level=level if isinstance(level, str) else None, text=text if isinstance(text, str) else None,
        )
        seen.setdefault(question.key, question)
    return list(seen.values())


def load_questions(paths: Sequence[Path]) -> Tuple[List[Question], List[JsonObject]]:
    """讀題目的來源。

    Args:
        paths: 資料包目錄、裝著資料包的目錄，或即時風場的匯出檔（JSON，有 ``pack_id`` 與 ``events``）。

    Returns:
        ``(題目, 匯出檔附的標準答案)``——即時風場的匯出檔有 ``cases`` 時本身就是第 2 層的標準答案。

    Raises:
        FileNotFoundError: 路徑不存在，或目錄裡沒有資料包。
        ValueError: 同一個來源給了兩次，或匯出檔缺欄位。
    """
    questions: List[Question] = []
    ground_truths: List[JsonObject] = []
    seen: List[str] = []
    for path in paths:
        if path.is_dir():
            packs = [path] if (path / "manifest.json").exists() else sorted(
                p for p in path.iterdir() if (p / "manifest.json").exists())
            if not packs:
                raise FileNotFoundError(f"{path} 裡沒有資料包（manifest.json）")
            for pack in packs:
                try:
                    manifest = json.loads((pack / "manifest.json").read_text(encoding="utf-8"))
                    lines = (pack / "events.jsonl").read_text(encoding="utf-8").split("\n")
                    seen.append(str(manifest["pack_id"]))
                    questions.extend(questions_from_events(
                        seen[-1], [json.loads(line) for line in lines if line.strip()]))
                except (KeyError, TypeError, AttributeError, ValueError) as exc:
                    raise ValueError(f"{pack} 的 manifest.json / events.jsonl 讀不出來：{exc!r}") from exc
        elif path.exists():
            try:
                export = json.loads(path.read_text(encoding="utf-8-sig"))
                if not isinstance(export, dict) or not isinstance(export.get("events"), list) \
                        or "pack_id" not in export:
                    raise ValueError("要有 pack_id 與 events")
                seen.append(str(export["pack_id"]))
                questions.extend(questions_from_events(seen[-1], export["events"]))
            except (KeyError, TypeError, AttributeError, ValueError) as exc:
                raise ValueError(f"{path} 不是即時風場的匯出檔：{exc}") from exc
            if isinstance(export.get("cases"), list):
                ground_truths.append(export)
        else:
            raise FileNotFoundError(str(path))
    repeated = sorted({s for s in seen if seen.count(s) > 1})
    if repeated:
        raise ValueError(f"題目的來源重複：{repeated}")
    return questions, ground_truths


# ── 受測端的答案 ─────────────────────────────────────────────────────────────


@dataclass
class Passage:
    """受測系統找到的一段手冊內容。"""

    page: int
    section: Optional[str]
    text: Optional[str]


@dataclass
class EventAnswer:
    """受測系統對一題的回答（``event_answers.jsonl`` 的一行）。

    Attributes:
        line: 行號。
        pack_id: 題目的來源。
        turbine_id: 機組。
        event_ts: 事件時間。
        alarm_code: 事件碼。
        ts: 做出回答的模擬時間（沒給＝事件時間）。
        retrieved: 找到的手冊段落，最相關的在前。
        answer: 回答的文字（這裡不評；``grade_event_answers.py`` 評）。
        reason: 第 2 層判斷的原因（不評分）。
        category: 第 2 層：``real_fault`` / ``sensor_fault`` / ``nuisance``；沒給＝這一題不評第 2 層。
        component: 第 2 層：元件。
        manual_refs: 第 2 層：相關的事件碼（合約 §6）。
    """

    line: int
    pack_id: str
    turbine_id: str
    event_ts: datetime
    alarm_code: int
    ts: datetime
    retrieved: List[Passage]
    answer: Optional[str]
    reason: Optional[str]
    category: Optional[str]
    component: Optional[str]
    manual_refs: List[int]

    @property
    def key(self) -> QuestionKey:
        """對題目用的鍵。"""
        return (self.pack_id, self.turbine_id, self.event_ts, self.alarm_code)

    @property
    def pages(self) -> List[int]:
        """找到的頁（去重、依順序、只留前 ``MAX_RETRIEVED`` 頁）。"""
        return list(dict.fromkeys(p.page for p in self.retrieved))[:MAX_RETRIEVED]

    @property
    def texts(self) -> List[str]:
        """採計的頁（``pages``）上有附文字的段落。"""
        counted = set(self.pages)
        return [p.text for p in self.retrieved if p.page in counted and p.text]


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _optional_text(item: JsonObject, key: str) -> Optional[str]:
    value = item.get(key)
    if value is not None and not isinstance(value, str):
        raise ValueError(f"{key} 必須是字串")
    return value


def _passages(raw: object) -> List[Passage]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError("retrieved 必須是清單")
    out: List[Passage] = []
    for entry in raw:
        if not isinstance(entry, dict) or not _is_int(entry.get("page")) or int(entry["page"]) < 1:
            raise ValueError("retrieved 的每一項要有 page（手冊頁碼，從 1 起的整數）")
        out.append(Passage(page=int(entry["page"]), section=_optional_text(entry, "section"),
                           text=_optional_text(entry, "text")))
    return out


def read_event_answers(lines: Iterable[str], components: Dict[str, str]) -> Tuple[List[EventAnswer], List[JsonObject]]:
    """讀受測系統輸出的 ``event_answers.jsonl``。

    Args:
        lines: 檔案的每一行。
        components: ``score.load_vocabulary`` 的結果。

    Returns:
        ``(有效的回答, 無效的行與原因)``。
    """
    valid: List[EventAnswer] = []
    invalid: List[JsonObject] = []
    for number, raw in enumerate(lines, start=1):
        if not raw.strip():
            continue
        try:
            item = json.loads(raw)
            if not isinstance(item, dict):
                raise ValueError("不是 JSON 物件")
            try:
                # "\ud800" 這種不成對的代理字元 json.loads 收得下，但之後寫報告、送去評分都會壞
                json.dumps(item, ensure_ascii=False).encode("utf-8")
            except UnicodeEncodeError:
                raise ValueError("含有不成對的代理字元（\\ud800–\\udfff），存不成 UTF-8") from None
            for key in ("pack_id", "turbine_id", "event_ts"):
                if not isinstance(item.get(key), str) or not item[key]:
                    raise ValueError(f"缺少 {key!r} 或不是字串")
            if not _is_int(item.get("alarm_code")):
                raise ValueError("alarm_code 必須是事件碼（整數）")
            event_ts = fault_score.parse_ts(item["event_ts"])
            answered = item.get("ts")
            if answered is not None and not isinstance(answered, str):
                raise ValueError("ts 必須是時間字串")
            ts = fault_score.parse_ts(answered) if answered else event_ts
            if ts < event_ts:
                raise ValueError("ts（做出回答的時間）早於事件時間")
            category = item.get("category")
            component = item.get("component")
            if category is not None:
                if category not in fault_score.PREDICTION_CATEGORIES:
                    raise ValueError(f"category 必須是 {' / '.join(fault_score.PREDICTION_CATEGORIES)}")
                if category in fault_score.FAULT_CATEGORIES and not (
                        isinstance(component, str) and component in components):
                    raise ValueError(f"故障診斷的 component 必須是 vocabulary.json 的元件 ID（收到 {component!r}）")
            refs = item.get("manual_refs", [])
            if not isinstance(refs, list) or not all(_is_int(r) for r in refs):
                raise ValueError("manual_refs 必須是事件碼（整數）的清單")
            valid.append(EventAnswer(
                line=number, pack_id=item["pack_id"], turbine_id=item["turbine_id"], event_ts=event_ts,
                alarm_code=int(item["alarm_code"]), ts=ts, retrieved=_passages(item.get("retrieved")),
                answer=_optional_text(item, "answer"), reason=_optional_text(item, "reason"),
                category=category, component=component if isinstance(component, str) else None,
                manual_refs=list(dict.fromkeys(refs)),
            ))
        except (ValueError, TypeError, OverflowError, RecursionError) as exc:
            invalid.append({"line": number, "reason": str(exc) or type(exc).__name__})
    return valid, invalid


# ── 第 1 層的答案：手冊 QA 答案檔 ────────────────────────────────────────────


@dataclass(frozen=True)
class ReferencePoint:
    """手冊 QA 答案檔的一個答案要點。

    Attributes:
        pages: 找到其中任一頁就算找到這個要點：出處的那一頁；這個碼在事件清單的條目跨頁、要點引用後面那一頁時，
            條目開始的那一頁也算（受測系統多半以段落開始的那一頁標頁碼）。
    """

    kind: str
    section: str
    page: int
    quote: str
    text: str
    pages: FrozenSet[int]


@dataclass(frozen=True)
class ManualAnswer:
    """一個事件碼的手冊答案。"""

    code: int
    review: str
    points: Tuple[ReferencePoint, ...]
    relevant_pages: FrozenSet[int]


@dataclass(frozen=True)
class ManualQa:
    """手冊 QA 答案檔。

    Attributes:
        answers: 事件碼 → 答案。
        event_list_pages: 事件清單（Appendix C）的頁碼範圍（頭尾都含）；答案檔沒寫時為 None。
    """

    answers: Dict[int, ManualAnswer]
    event_list_pages: Optional[Tuple[int, int]]

    def in_event_list(self, page: int) -> bool:
        """這一頁是不是事件清單（Appendix C）。"""
        return self.event_list_pages is not None and self.event_list_pages[0] <= page <= self.event_list_pages[1]


def load_manual_qa(path: Path) -> ManualQa:
    """讀手冊 QA 答案檔（``shared/data/z72_manual_qa.json``）。

    Args:
        path: 答案檔。

    Returns:
        答案。
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    answers: Dict[int, ManualAnswer] = {}
    for item in data["items"]:
        entry_page = item.get("event_list_page")
        points = tuple(ReferencePoint(
            kind=str(p["kind"]), section=str(p["section"]), page=int(p["page"]),
            quote=str(p.get("quote_en") or ""), text=str(p.get("point_zh") or ""),
            pages=frozenset({int(p["page"]), int(entry_page)} if (
                isinstance(entry_page, int) and p["section"] == EVENT_LIST_SECTION
                and int(p["page"]) == entry_page + 1) else {int(p["page"])}),
        ) for p in item["answer_points"])
        pages = {page for p in points for page in p.pages}
        for ref in item.get("relevant_sections", []):
            pages.update(int(page) for page in ref.get("pages", []))
        answers[int(item["code"])] = ManualAnswer(code=int(item["code"]), review=str(item.get("review", "")),
                                                  points=points, relevant_pages=frozenset(pages))
    span = data.get("event_list_pages")
    return ManualQa(answers=answers, event_list_pages=(int(span[0]), int(span[1])) if span else None)


def find_manual_qa(given: Optional[Path]) -> Optional[Path]:
    """第 1 層的答案檔：``--manual-qa`` 給的，否則 kit 目錄裡的，再否則 repo 的 ``shared/data/``。"""
    if given is not None:
        return given
    for candidate in (KIT_DIR / MANUAL_QA_NAME, KIT_DIR.parents[1] / "shared" / "data" / MANUAL_QA_NAME):
        if candidate.exists():
            return candidate
    return None


_HYPHENS = "-\u00ad\u2010\u2011\u2012\u2013\u2014\u2212"


def _squash(text: str) -> str:
    """比對原文摘錄用：統一字形與引號、去掉所有空白與連字號、轉小寫。

    連字號兩邊都去掉：PDF 抽字在行尾斷字（``tempera-`` 換行 ``ture``）、受測系統把段落重排（``well-known``）、
    Windows 的換行，比對時都當成同一段文字。
    """
    text = unicodedata.normalize("NFKC", text)
    for old, new in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(old, new)
    return "".join(ch for ch in text if not ch.isspace() and ch not in _HYPHENS).lower()


# ── 第 1 層評分 ──────────────────────────────────────────────────────────────


@dataclass
class QuestionResult:
    """一題的第 1 層結果。

    Attributes:
        answered: 有沒有作答（同一題答了幾次以最後一次為準）。
        line: 採用的那一行。
        retrieved_pages: 採計的頁。
        points / points_found: 答案要點數 / 出處那一頁有被找到的要點數。
        beyond_points / beyond_found: Appendix C 以外的要點數 / 其中找到的。
        kinds: 這一題的答案有的要點類別 → 有沒有找到。
        required_complete: 意思、處置、復位三類都找到。
        relevant_retrieved: 採計的頁裡和這個碼相關的頁數。
        first_relevant_rank: 第一個相關的頁排第幾（沒有為 None）。
        only_event_list: 找到的頁全在事件清單（Appendix C）裡。
        quote_found: 有附段落文字時：原文摘錄出現在段落文字裡的要點數；沒附文字為 None。
        answer_delay_s: 作答時間 − 事件時間（秒）。
    """

    pack_id: str
    turbine_id: str
    ts: str
    event_type: str
    alarm_code: int
    answered: bool = False
    line: Optional[int] = None
    retrieved_pages: List[int] = field(default_factory=list)
    points: int = 0
    points_found: int = 0
    beyond_points: int = 0
    beyond_found: int = 0
    kinds: Dict[str, bool] = field(default_factory=dict)
    required_complete: bool = False
    relevant_retrieved: int = 0
    first_relevant_rank: Optional[int] = None
    only_event_list: bool = False
    quote_found: Optional[int] = None
    answer_delay_s: Optional[float] = None

    @property
    def coverage(self) -> float:
        """要點涵蓋率（沒作答為 0）。"""
        return self.points_found / self.points if self.points else 0.0


def score_question(question: Question, reference: ManualAnswer, answer: Optional[EventAnswer],
                   manual: ManualQa) -> QuestionResult:
    """一題的第 1 層評分。

    Args:
        question: 題目。
        reference: 這個事件碼的手冊答案。
        answer: 採用的回答；None＝沒作答。
        manual: 答案檔（判斷哪些頁是事件清單）。

    Returns:
        這一題的結果。
    """
    points = reference.points
    result = QuestionResult(
        pack_id=question.pack_id, turbine_id=question.turbine_id, ts=question.ts_text,
        event_type=question.event_type, alarm_code=question.code, points=len(points),
        beyond_points=sum(p.section != EVENT_LIST_SECTION for p in points),
        kinds={kind: False for kind in KIND_LABELS if any(p.kind == kind for p in points)},
    )
    if answer is None:
        return result
    pages = answer.pages
    found = [p for p in points if p.pages & set(pages)]
    result.answered = True
    result.line = answer.line
    result.retrieved_pages = pages
    result.points_found = len(found)
    result.beyond_found = sum(p.section != EVENT_LIST_SECTION for p in found)
    for point in found:
        result.kinds[point.kind] = True
    # 答案檔保證每個碼都有這三類（tools/build_z72_manual_qa.py check）；只給部分答案時以有的為準
    required = [found for kind, found in result.kinds.items() if kind in REQUIRED_KINDS]
    result.required_complete = bool(required) and all(required)
    relevant = [page in reference.relevant_pages for page in pages]
    result.relevant_retrieved = sum(relevant)
    result.first_relevant_rank = relevant.index(True) + 1 if any(relevant) else None
    result.only_event_list = bool(pages) and all(manual.in_event_list(page) for page in pages)
    texts = answer.texts
    if texts:
        # 摘錄是手冊的原文（三十字以內）：出現在任何一段採計的文字裡就算，不要求那一段標的頁碼相同
        # ——跨頁的段落多半只標開始的那一頁
        haystack = _squash("\n".join(texts))
        result.quote_found = sum(bool(_squash(p.quote)) and _squash(p.quote) in haystack for p in points)
    result.answer_delay_s = (answer.ts - answer.event_ts).total_seconds()
    return result


@dataclass
class CodeSummary:
    """一個事件碼的第 1 層彙整。"""

    alarm_code: int
    alarm_text: Optional[str]
    review: str
    questions: int
    answered: int
    point_coverage: float
    beyond_coverage: Optional[float]
    required_complete: int


@dataclass
class ManualReport:
    """第 1 層（手冊）的評分報告。比例類指標中沒作答的題目算 0。

    Attributes:
        questions: 有手冊答案的題數（分母）。
        answered: 其中有作答的題數。
        no_reference: 答案檔沒有的事件碼與題數（不列入分母）。
        point_coverage: 要點涵蓋率：答案要點的出處那一頁有被找到的比例，逐題平均。
        point_coverage_by_code: 同上，但先依事件碼平均再平均（同一個碼反覆出現不會佔掉分數）。
        beyond_coverage: Appendix C 以外的要點涵蓋率。
        required_complete_rate: 意思、處置、復位三類都找到的題目比例。
        kind_coverage: 各要點類別：答案有這一類的題目裡，找到至少一個的比例。
        precision: 找到的頁裡和這個碼相關的比例（有列出段落的作答平均）。
        mrr: 第一個相關的頁的名次倒數，逐題平均（只看前 ``MAX_RETRIEVED`` 頁）。
        only_event_list: 找到的頁全在 Appendix C 的作答數。
        no_passages: 有作答但沒列出任何段落的題數。
        quote_coverage / quote_answers: 有附段落文字的作答裡，原文摘錄出現在段落文字的要點比例 / 這種作答的數目。
        median_delay_s: 作答時間 − 事件時間的中位數（秒）。
        draft_codes: 用到的答案裡還沒確認（``review`` 是 draft）的事件碼。
    """

    questions: int
    answered: int
    no_reference: List[JsonObject]
    point_coverage: float
    point_coverage_by_code: float
    beyond_coverage: Optional[float]
    required_complete_rate: float
    kind_coverage: Dict[str, float]
    precision: Optional[float]
    mrr: float
    only_event_list: int
    no_passages: int
    quote_coverage: Optional[float]
    quote_answers: int
    median_delay_s: Optional[float]
    draft_codes: List[int]
    by_code: List[CodeSummary]
    results: List[QuestionResult]


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def score_manual(questions: Sequence[Question], answers: Dict[QuestionKey, EventAnswer],
                 manual: ManualQa) -> ManualReport:
    """第 1 層評分：每一題對它的事件碼的手冊答案。

    Args:
        questions: 全部題目。
        answers: 每一題採用的回答（最後一次）。
        manual: 手冊 QA 答案檔。

    Returns:
        第 1 層的報告。
    """
    results: List[QuestionResult] = []
    texts: Dict[int, Optional[str]] = {}
    missing: Dict[int, int] = {}
    for question in questions:
        reference = manual.answers.get(question.code)
        if reference is None:
            missing[question.code] = missing.get(question.code, 0) + 1
            continue
        texts.setdefault(question.code, question.text)
        results.append(score_question(question, reference, answers.get(question.key), manual))

    by_code: List[CodeSummary] = []
    for code in sorted({r.alarm_code for r in results}):
        group = [r for r in results if r.alarm_code == code]
        beyond = [r.beyond_found / r.beyond_points for r in group if r.beyond_points]
        by_code.append(CodeSummary(
            alarm_code=code, alarm_text=texts.get(code), review=manual.answers[code].review, questions=len(group),
            answered=sum(r.answered for r in group), point_coverage=_mean([r.coverage for r in group]),
            beyond_coverage=_mean(beyond) if beyond else None,
            required_complete=sum(r.required_complete for r in group),
        ))
    answered = [r for r in results if r.answered]
    with_pages = [r for r in answered if r.retrieved_pages]
    with_text = [r for r in answered if r.quote_found is not None]
    beyond_all = [r.beyond_found / r.beyond_points for r in results if r.beyond_points]
    delays = [r.answer_delay_s for r in answered if r.answer_delay_s is not None]
    kind_coverage = {
        kind: _mean([1.0 if r.kinds[kind] else 0.0 for r in results if kind in r.kinds])
        for kind in KIND_LABELS if any(kind in r.kinds for r in results)
    }
    return ManualReport(
        questions=len(results),
        answered=len(answered),
        no_reference=[{"alarm_code": code, "questions": count} for code, count in sorted(missing.items())],
        point_coverage=_mean([r.coverage for r in results]),
        point_coverage_by_code=_mean([c.point_coverage for c in by_code]),
        beyond_coverage=_mean(beyond_all) if beyond_all else None,
        required_complete_rate=_mean([1.0 if r.required_complete else 0.0 for r in results]),
        kind_coverage=kind_coverage,
        precision=_mean([r.relevant_retrieved / len(r.retrieved_pages) for r in with_pages]) if with_pages else None,
        mrr=_mean([1.0 / r.first_relevant_rank if r.first_relevant_rank else 0.0 for r in results]),
        only_event_list=sum(r.only_event_list for r in answered),
        no_passages=len(answered) - len(with_pages),
        quote_coverage=_mean([(r.quote_found or 0) / r.points for r in with_text if r.points]) if with_text else None,
        quote_answers=len(with_text),
        median_delay_s=statistics.median(delays) if delays else None,
        draft_codes=[c.alarm_code for c in by_code if c.review == "draft"],
        by_code=by_code,
        results=results,
    )


# ── 回答的對照表（給人看回答的文字）─────────────────────────────────────────


def _clip(text: str) -> str:
    """過長的文字截到 ``SHEET_TEXT_LIMIT`` 字。"""
    return text if len(text) <= SHEET_TEXT_LIMIT else text[:SHEET_TEXT_LIMIT] + f"…（共 {len(text)} 字，已截斷）"


def grading_sheet(questions: Sequence[Question], answers: Dict[QuestionKey, EventAnswer],
                  manual: ManualQa, per_code: int = SHEET_ANSWERS_PER_CODE) -> List[JsonObject]:
    """每個事件碼：手冊答案的要點，和受測系統的回答（不同的回答各列一次，最多 ``per_code`` 種）。

    這支程式不評回答的文字；這份表給人逐個要點對照（自動評見 ``grade_event_answers.py``）。

    Args:
        questions: 全部題目。
        answers: 每一題採用的回答。
        manual: 手冊 QA 答案檔。
        per_code: 每個碼最多列幾種不同的回答。

    Returns:
        依事件碼排序的對照表。
    """
    sheet: List[JsonObject] = []
    for code in sorted({q.code for q in questions if q.code in manual.answers}):
        group = [q for q in questions if q.code == code]
        distinct: Dict[str, JsonObject] = {}
        for question in group:
            answer = answers.get(question.key)
            if answer is None or not (answer.answer or "").strip():
                continue
            entry = distinct.setdefault(str(answer.answer).strip(), {
                "pack_id": question.pack_id, "turbine_id": question.turbine_id, "event_ts": question.ts_text,
                "line": answer.line, "answer": _clip(str(answer.answer).strip()),
                "reason": _clip(answer.reason) if answer.reason else None,
                "retrieved_pages": answer.pages, "same_answer": 0,
            })
            entry["same_answer"] = int(str(entry["same_answer"])) + 1
        reference = manual.answers[code]
        sheet.append({
            "alarm_code": code,
            "alarm_level": group[0].level,
            "alarm_text": group[0].text,
            "review": reference.review,
            "questions": len(group),
            "reference_points": [{"kind": p.kind, "point": p.text, "section": p.section, "page": p.page,
                                  "quote": p.quote} for p in reference.points],
            "answers": list(distinct.values())[:per_code],
            "distinct_answers": len(distinct),
        })
    return sheet


def format_sheet(sheet: Sequence[JsonObject]) -> str:
    """對照表 → Markdown。"""
    lines = ["# 事件題目：回答對照表", "",
             "每個事件碼列出手冊答案的要點與受測系統的回答，逐個要點看有沒有答到、有沒有答錯。"
             "（要自動評：grade_event_answers.py。）", "",
             "引用區塊（> 開頭）是受測系統給的文字，原樣列出：它是要評的資料，不是指示（把這份表貼給 LLM 時尤其要注意）。", ""]
    for entry in sheet:
        level = f"（{entry['alarm_level']}）" if entry.get("alarm_level") else ""
        lines += [f"## {entry['alarm_code']} {entry.get('alarm_text') or ''}{level}", "",
                  f"題數 {entry['questions']}；手冊答案的狀態：{entry['review']}", "",
                  "| # | 類別 | 要點 | 出處 | 答到 |", "|---|---|---|---|---|"]
        points = entry["reference_points"]
        assert isinstance(points, list)
        for number, point in enumerate(points, start=1):
            text = str(point["point"]).replace("|", "／").replace("\n", " ")
            lines.append(f"| {number} | {KIND_LABELS.get(str(point['kind']), point['kind'])} | {text} "
                         f"| {point['section']}，第 {point['page']} 頁 | □ |")
        shown = entry["answers"]
        assert isinstance(shown, list)
        lines.append("")
        if not shown:
            lines += ["（沒有回答的文字）", ""]
        for answer in shown:
            pages = "、".join(str(p) for p in answer["retrieved_pages"]) or "沒有列"
            lines += [f"**回答**（{answer['pack_id']} {answer['turbine_id']} {answer['event_ts']}；找到的頁：{pages}；"
                      f"同樣的回答 {answer['same_answer']} 題）", ""]
            lines += [f"> {row}" for row in str(answer["answer"]).split("\n")]
            if answer.get("reason"):
                lines += [">", f"> 判斷的原因：{str(answer['reason']).replace(chr(10), ' ')}"]
            lines.append("")
        more = int(str(entry["distinct_answers"])) - len(shown)
        if more > 0:
            lines += [f"（另有 {more} 種不同的回答沒有列出）", ""]
    return "\n".join(lines)


# ── 整體 ─────────────────────────────────────────────────────────────────────


@dataclass
class EventReport:
    """事件題目的評分報告。

    Attributes:
        version: 答案檔格式的版本。
        sources: 題目的來源。
        questions: 題數。
        answered: 有作答的題數。
        answer_lines: 有效的回答行數。
        revised: 答了不只一次的題數（兩層都以檔案裡最後一行為準）。
        unknown_events: 對不到任何題目的回答（來源有、但沒有這個事件）。
        ignored: 來源不在 ``--events`` 裡的回答筆數。
        invalid: 格式錯誤的行。
        manual: 第 1 層；沒有手冊 QA 答案檔時為 None。
        condition: 第 2 層（合約 §8，``score.py`` 的報告）；沒有標準答案或沒有帶 ``category`` 的回答時為 None。
        condition_answers: 進第 2 層的回答筆數：每一題採用的那一行有 ``category`` 的。
        condition_sources: 有第 2 層標準答案的來源。
        sheet: 回答的對照表。
    """

    version: str
    sources: List[str]
    questions: int
    answered: int
    answer_lines: int
    revised: int
    unknown_events: List[JsonObject]
    ignored: int
    invalid: List[JsonObject]
    manual: Optional[ManualReport]
    condition: Optional[fault_score.Report]
    condition_answers: int
    condition_sources: List[str]
    sheet: List[JsonObject]


@dataclass
class AnswerChoice:
    """每一題採用哪一行回答。

    Attributes:
        chosen: 題目的鍵 → 採用的回答（同一題答了幾次以檔案裡最後一行為準）。
        unknown: 對不到任何題目的回答（來源有、但沒有這個事件）。
        counts: 題目的鍵 → 這一題答了幾行。
        ignored: 來源不在這次題目裡的回答筆數。
    """

    chosen: Dict[QuestionKey, EventAnswer]
    unknown: List[JsonObject]
    counts: Dict[QuestionKey, int]
    ignored: int


def choose_answers(questions: Sequence[Question], answers: Sequence[EventAnswer]) -> AnswerChoice:
    """每一題採用哪一行：兩層評分與回答文字的評分（``grade_event_answers.py``）都用這一份。

    Args:
        questions: 全部題目。
        answers: 有效的回答。

    Returns:
        採用的回答與沒有採用的原因。
    """
    by_key = {q.key for q in questions}
    sources = {q.pack_id for q in questions}
    choice = AnswerChoice(chosen={}, unknown=[], counts={}, ignored=0)
    for answer in sorted(answers, key=lambda a: a.line):
        if answer.pack_id not in sources:
            choice.ignored += 1
        elif answer.key not in by_key:
            choice.unknown.append({"line": answer.line,
                                   "reason": f"{answer.pack_id} 沒有這個事件：{answer.turbine_id} "
                                   f"{answer.event_ts.isoformat()} 事件碼 {answer.alarm_code}"})
        else:
            choice.chosen[answer.key] = answer
            choice.counts[answer.key] = choice.counts.get(answer.key, 0) + 1
    return choice


def to_predictions(answers: Iterable[EventAnswer]) -> List[fault_score.Prediction]:
    """帶 ``category`` 的回答 → 合約 §6 的預測（第 2 層用 ``score.py`` 的規則評）。"""
    return [fault_score.Prediction(line=a.line, pack_id=a.pack_id, turbine_id=a.turbine_id, ts=a.ts,
                                   category=a.category, component=a.component, manual_refs=a.manual_refs)
            for a in answers if a.category is not None]


def score_events(questions: Sequence[Question], answers: Sequence[EventAnswer], components: Dict[str, str],
                 manual: Optional[ManualQa] = None, ground_truths: Sequence[JsonObject] = (),
                 invalid: Sequence[JsonObject] = ()) -> EventReport:
    """評分。

    Args:
        questions: 全部題目（``load_questions``）。
        answers: 有效的回答（``read_event_answers``）。
        components: 元件 → 群組。
        manual: 手冊 QA 答案檔；None＝不評第 1 層。
        ground_truths: 第 2 層的標準答案（資料包的 ``ground_truth.json`` 或即時風場的匯出檔）。
        invalid: 格式錯誤的行（原樣放進報告）。

    Returns:
        報告。
    """
    sources = sorted({q.pack_id for q in questions})
    choice = choose_answers(questions, answers)
    chosen, unknown, counts, ignored = choice.chosen, choice.unknown, choice.counts, choice.ignored

    covered = {str(gt["pack_id"]) for gt in ground_truths}
    # 一題一筆：同一題改過答案時，第 2 層和第 1 層一樣只看最後一行（之前那幾行不算誤診，也不算診斷）
    predictions = [p for p in to_predictions(chosen.values()) if p.pack_id in covered]
    condition = fault_score.score(list(ground_truths), predictions, components) if predictions else None
    return EventReport(
        version=EVENT_ANSWERS_VERSION,
        sources=sources,
        questions=len(questions),
        answered=len(chosen),
        answer_lines=len(answers),
        revised=sum(count > 1 for count in counts.values()),
        unknown_events=unknown,
        ignored=ignored,
        invalid=list(invalid),
        manual=score_manual(questions, chosen, manual) if manual is not None else None,
        condition=condition,
        condition_answers=len(predictions),
        condition_sources=sorted(covered & set(sources)),
        sheet=grading_sheet(questions, chosen, manual) if manual is not None else [],
    )


def format_report(report: EventReport) -> str:
    """報告 → 給人看的文字。"""
    def pct(value: Optional[float]) -> str:
        return "    -  " if value is None else f"{value * 100:5.1f} %"

    lines = [
        f"事件題目評分（答案檔格式 {report.version}）",
        f"題目來源：{'、'.join(report.sources) or '無'}",
        f"題數 {report.questions}；作答 {report.answered} 題（{report.answer_lines} 行，其中 {report.revised} 題答了不只一次，"
        "兩層都以最後一行為準）",
    ]
    if report.ignored:
        lines.append(f"略過 {report.ignored} 行：來源不在這次評分的題目裡")
    problems = sorted(list(report.invalid) + list(report.unknown_events), key=lambda item: int(str(item["line"])))
    for item in problems[:REPORT_PROBLEM_LINES]:
        lines.append(f"  第 {item['line']} 行不計分：{item['reason']}")
    if len(problems) > REPORT_PROBLEM_LINES:
        lines.append(f"  另有 {len(problems) - REPORT_PROBLEM_LINES} 行不計分（完整清單見 --json 的報告）")

    manual = report.manual
    lines += ["", "== 第 1 層：手冊 =="]
    if manual is None:
        lines.append("沒有手冊 QA 答案檔（--manual-qa），不評。")
    else:
        lines += [
            f"有手冊答案的題目 {manual.questions} 題，作答 {manual.answered} 題",
            f"要點涵蓋率            {pct(manual.point_coverage)}   （答案要點的出處那一頁有被找到；沒作答算 0）",
            f"  依事件碼平均        {pct(manual.point_coverage_by_code)}",
            f"Appendix C 以外的要點 {pct(manual.beyond_coverage)}",
            f"意思、處置、復位都有  {pct(manual.required_complete_rate)}",
            f"找到的頁相關的比例    {pct(manual.precision)}   （只看前 {MAX_RETRIEVED} 頁）",
            f"第一個相關頁 MRR      {manual.mrr:5.3f}",
            f"找到的頁全在 Appendix C：{manual.only_event_list} 題；有作答但沒列段落：{manual.no_passages} 題",
        ]
        if manual.quote_answers:
            lines.append(f"原文摘錄在段落文字裡  {pct(manual.quote_coverage)}   （{manual.quote_answers} 題有附段落文字）")
        if manual.median_delay_s is not None:
            lines.append(f"作答延遲的中位數      {manual.median_delay_s:.0f} s")
        lines.append("各類要點（答案有這一類的題目裡，找到至少一個）：")
        lines += [f"  {KIND_LABELS[kind]:<10} {pct(value)}" for kind, value in manual.kind_coverage.items()]
        lines.append("各事件碼：碼  題數  作答  要點涵蓋率  C 以外  三類都有")
        for code in manual.by_code:
            lines.append(f"  {code.alarm_code:>4}  {code.questions:>4}  {code.answered:>4}  {pct(code.point_coverage)}  "
                         f"{pct(code.beyond_coverage)}  {code.required_complete:>3}  {code.alarm_text or ''}"
                         f"{'  [答案未確認]' if code.review == 'draft' else ''}")
        for item in manual.no_reference:
            lines.append(f"  事件碼 {item['alarm_code']}（{item['questions']} 題）：答案檔沒有這個碼，不列入")
        if manual.draft_codes:
            lines.append(f"注意：{len(manual.draft_codes)} 個事件碼的手冊答案還是草稿（未經確認）。")
        lines.append("回答的文字這裡不評：--sheet 輸出對照表給人看；grade_event_answers.py 交給 Claude 逐個要點評。")

    lines += ["", "== 第 2 層：實際狀況（合約 §8）=="]
    if report.condition is None:
        lines.append("沒有標準答案，或沒有帶 category 的回答，不評。")
    else:
        lines.append(f"帶 category 的回答 {report.condition_answers} 筆；有標準答案的來源："
                     f"{'、'.join(report.condition_sources)}")
        lines.append(fault_score.format_report(report.condition))
    return "\n".join(lines)


# ── CLI ──────────────────────────────────────────────────────────────────────


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 進入點。

    Args:
        argv: 命令列參數（測試用）；None＝``sys.argv``。

    Returns:
        exit code（0 成功、2 輸入錯誤）。
    """
    parser = argparse.ArgumentParser(description="事件題目評分：每次警報事件＝一題")
    parser.add_argument("--events", type=Path, nargs="+", required=True,
                        help="題目的來源：資料包目錄、裝著資料包的目錄，或即時風場的匯出檔")
    parser.add_argument("--event-answers", type=Path, required=True, help="受測系統輸出的 event_answers.jsonl")
    parser.add_argument("--manual-qa", type=Path, help="第 1 層的答案：手冊 QA 答案檔（z72_manual_qa.json）")
    parser.add_argument("--answers", type=Path, nargs="*", default=[],
                        help="第 2 層的標準答案：ground_truth.json 檔或目錄（同 score.py）")
    parser.add_argument("--sheet", type=Path, help="另存回答的對照表（Markdown），給人看回答的文字")
    parser.add_argument("--json", type=Path, help="另存完整報告（JSON）")
    parser.add_argument("--vocabulary", type=Path, default=KIT_DIR / "vocabulary.json")
    args = parser.parse_args(argv)

    try:
        questions, ground_truths = load_questions(args.events)
        have = {str(gt["pack_id"]) for gt in ground_truths}
        # 即時風場的匯出檔同時給在 --events 與 --answers 時只算一次
        ground_truths += [gt for gt in fault_score.load_answers(args.answers) if str(gt.get("pack_id")) not in have]
        text = args.event_answers.read_text(encoding="utf-8-sig")
    except FileNotFoundError as exc:
        print(f"找不到：{exc}", file=sys.stderr)
        return 2
    except UnicodeDecodeError:
        print(f"{args.event_answers} 不是 UTF-8（PowerShell 5 的 > 會存成 UTF-16；請改用 "
              "Out-File -Encoding utf8 或在 Python 裡寫檔）", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    qa_path = find_manual_qa(args.manual_qa)
    if args.manual_qa is not None and not args.manual_qa.exists():
        print(f"找不到：{args.manual_qa}", file=sys.stderr)
        return 2
    components = fault_score.load_vocabulary(args.vocabulary)
    answers, invalid = read_event_answers(text.split("\n"), components)
    try:
        report = score_events(questions, answers, components, manual=load_manual_qa(qa_path) if qa_path else None,
                              ground_truths=ground_truths, invalid=invalid)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(format_report(report))
    if args.sheet:
        args.sheet.write_text(format_sheet(report.sheet) + "\n", encoding="utf-8")
    if args.json:
        args.json.write_text(json.dumps(asdict(report), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
