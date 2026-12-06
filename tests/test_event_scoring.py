"""事件題目評分（WMOM-20261129-03，DEC-20261129-04 / DEC-20261202-01）。

每次警報事件＝一題；受測系統每答一題在 ``event_answers.jsonl`` 寫一行（``docs/integration/event_questions_v1.md``）。

1. 題目：只有警報成立、跳機、資訊事件；範例資料包的每個題目在手冊 QA 答案檔都有答案
2. 第 1 層（手冊）：要點涵蓋率、Appendix C 以外、三類都有、相關的比例、MRR、只看前 10 頁、條目跨頁、原文摘錄
3. 回答的讀取：格式錯誤、對不到題目、最後一次為準
4. 第 2 層（實際狀況）和 ``score.py`` 同一套規則
5. 基準（只查 Appendix C）在範例資料包上的成績；對照表；CLI
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Dict, Iterator, List, Optional

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
KIT = PROJECT_ROOT / "examples" / "rag_starter_kit"
MANUAL_QA = PROJECT_ROOT / "shared" / "data" / "z72_manual_qa.json"
PACK = "p1"


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"rag_kit_{name}", KIT / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def kit() -> Iterator[Dict[str, ModuleType]]:
    """kit 不是 package：照學生的用法把它的目錄放進 sys.path 再載入。"""
    sys.path.insert(0, str(KIT))
    try:
        yield {name: _load(name) for name in ("score_events", "baseline_event_answers", "baseline_assistant", "score")}
    finally:
        sys.path.remove(str(KIT))


@pytest.fixture(scope="module")
def se(kit: Dict[str, ModuleType]) -> ModuleType:
    return kit["score_events"]


def _event(ts: str, code: Optional[int], kind: str = "alarm_raised", turbine: str = "WT001") -> Dict[str, object]:
    return {"ts": ts, "turbine_id": turbine, "event_type": kind, "alarm_code": code, "alarm_level": "A",
            "alarm_text": f"event {code}", "event_id": None, "plc_tag": None}


def _point(kind: str, section: str, page: int, quote: str = "") -> Dict[str, object]:
    return {"kind": kind, "point_zh": f"{kind} @ {section} p{page}", "section": section, "page": page,
            "quote_en": quote}


@pytest.fixture
def manual(se: ModuleType, tmp_path: Path) -> object:
    """合成的答案檔。事件碼 262：五個要點分在 Appendix C（111）、D（131）與第 6、8、4 章；
    336：條目從 117 頁開始、要點引用的是延續到 118 頁的那一段。"""
    data = {
        "event_list_pages": [104, 130],
        "items": [
            {"code": 262, "review": "confirmed", "event_list_page": 111,
             "relevant_sections": [{"section": "C", "pages": [104, 111]}, {"section": "6.7.3", "pages": [35]}],
             "answer_points": [
                 _point("meaning", "C", 111, "Main bearing temperature 1 is high"),
                 _point("actions", "C", 111, "Check lubrication main bearing."),
                 _point("condition", "D", 131, "SDGnBrgTmp_H 85 [deg C]"),
                 _point("reset_restart", "8.3", 63, "press TURBINE RESET"),
                 _point("safety", "4.2", 10, "Only qualified personnel"),
             ]},
            {"code": 336, "review": "draft", "event_list_page": 117,
             "relevant_sections": [{"section": "C", "pages": [117, 118]}],
             "answer_points": [_point("meaning", "C", 118), _point("actions", "C", 118),
                               _point("reset_restart", "C", 104)]},
        ],
    }
    path = tmp_path / "qa.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return se.load_manual_qa(path)


def _answer(event_ts: str, code: int, pages: List[int], **extra: object) -> str:
    return json.dumps({"pack_id": PACK, "turbine_id": "WT001", "event_ts": event_ts, "alarm_code": code,
                       "retrieved": [{"page": page} for page in pages], **extra})


def _score(se: ModuleType, events: List[Dict[str, object]], lines: List[str], manual: object,
           ground_truths: tuple = ()) -> object:
    components = se.fault_score.load_vocabulary()
    answers, invalid = se.read_event_answers(lines, components)
    return se.score_events(se.questions_from_events(PACK, events), answers, components, manual=manual,
                           ground_truths=ground_truths, invalid=invalid)


T1, T2, T3 = "2026-03-02T02:00:10.000000Z", "2026-03-02T02:05:00.000000Z", "2026-03-02T03:00:00.000000Z"


# ── 1. 題目 ──────────────────────────────────────────────────────────────────


def test_only_raised_alarms_trips_and_info_events_are_questions(se: ModuleType) -> None:
    events = [
        _event(T1, 262), _event(T2, 240, "trip"), _event(T3, 201, "info"),
        _event(T3, 262, "alarm_cleared"), _event(T3, 240, "trip_cleared"), _event(T3, 8, "reset"),
        {"ts": T3, "turbine_id": "WT001", "event_type": "state_change", "alarm_code": None},
        _event(T1, 262),   # 同一筆事件給了兩次：一題
    ]
    questions = se.questions_from_events(PACK, events)
    assert [(q.event_type, q.code) for q in questions] == [("alarm_raised", 262), ("trip", 240), ("info", 201)]
    assert questions[0].key == (PACK, "WT001", se.fault_score.parse_ts(T1), 262)


def test_every_question_in_the_starter_packs_has_a_manual_answer(se: ModuleType) -> None:
    questions, live_truths = se.load_questions([KIT / "packs"])
    manual = se.load_manual_qa(MANUAL_QA)
    assert live_truths == [] and len({q.pack_id for q in questions}) == 7
    assert manual.event_list_pages == (104, 130)
    missing = sorted({q.code for q in questions} - set(manual.answers))
    assert not missing, f"範例資料包有題目的事件碼沒有手冊答案：{missing}"


def test_question_event_types_are_the_same_everywhere(kit: Dict[str, ModuleType]) -> None:
    sys.path[:0] = [str(PROJECT_ROOT), str(PROJECT_ROOT / "modules" / "monitoring")]
    from server import live_answers

    expected = set(kit["score_events"].QUESTION_EVENT_TYPES)
    assert set(kit["baseline_event_answers"].QUESTION_EVENT_TYPES) == expected
    assert set(live_answers.QUESTION_EVENT_TYPES) == expected


# ── 2. 第 1 層：手冊 ─────────────────────────────────────────────────────────


def test_point_coverage_counts_the_points_whose_page_was_found(se: ModuleType, manual: object) -> None:
    report = _score(se, [_event(T1, 262)], [_answer(T1, 262, [111, 63, 50])], manual).manual
    (result,) = report.results
    assert (result.points, result.points_found) == (5, 3)            # 111 頁兩個要點、63 頁一個
    assert (result.beyond_points, result.beyond_found) == (3, 1)     # C 以外：D、8.3、4.2，找到 8.3
    assert result.kinds == {"meaning": True, "condition": False, "actions": True, "reset_restart": True,
                            "safety": False}
    assert result.required_complete is True
    assert (result.relevant_retrieved, result.first_relevant_rank) == (2, 1)   # 50 頁不相關
    assert result.only_event_list is False
    assert report.point_coverage == pytest.approx(0.6) and report.beyond_coverage == pytest.approx(1 / 3)
    assert report.precision == pytest.approx(2 / 3) and report.mrr == 1.0
    assert report.kind_coverage["safety"] == 0.0 and report.required_complete_rate == 1.0
    assert report.draft_codes == [] and report.no_reference == []


def test_looking_only_at_the_event_list_misses_the_rest_of_the_manual(se: ModuleType, manual: object) -> None:
    report = _score(se, [_event(T1, 262)], [_answer(T1, 262, [111, 104])], manual).manual
    (result,) = report.results
    assert result.only_event_list is True and result.required_complete is False   # 復位在第 8 章
    assert report.beyond_coverage == 0.0 and report.only_event_list == 1
    assert report.point_coverage == pytest.approx(0.4) and report.precision == 1.0


def test_unanswered_questions_score_zero_and_repeated_codes_do_not_dominate(se: ModuleType, manual: object) -> None:
    events = [_event(T1, 262), _event(T2, 262), _event(T3, 262), _event(T1, 336, "trip")]
    lines = [_answer(T1, 262, [111, 131, 63, 10]), _answer(T1, 336, [50])]
    report = _score(se, events, lines, manual).manual
    assert (report.questions, report.answered) == (4, 2)
    # 逐題：(1.0 + 0 + 0 + 0) / 4；依事件碼：262 → 1/3、336 → 0
    assert report.point_coverage == pytest.approx(0.25)
    assert report.point_coverage_by_code == pytest.approx((1 / 3 + 0) / 2)
    assert report.mrr == pytest.approx(0.25) and report.precision == pytest.approx(0.5)
    assert [(c.alarm_code, c.questions, c.answered) for c in report.by_code] == [(262, 3, 1), (336, 1, 1)]
    assert report.draft_codes == [336]


def test_only_the_first_ten_pages_count(se: ModuleType, manual: object) -> None:
    padding = list(range(20, 30))                      # 十頁不相關的
    report = _score(se, [_event(T1, 262)], [_answer(T1, 262, padding + [111, 131, 63, 10])], manual).manual
    (result,) = report.results
    assert result.retrieved_pages == padding and result.points_found == 0 and result.first_relevant_rank is None
    # 重複的頁只算一次：列很多次同一頁不會把別的頁擠出去
    report = _score(se, [_event(T1, 262)], [_answer(T1, 262, [111] * 12 + [63])], manual).manual
    assert report.results[0].retrieved_pages == [111, 63] and report.results[0].points_found == 3


def test_an_event_list_entry_that_runs_onto_the_next_page_counts_from_either_page(se: ModuleType,
                                                                                 manual: object) -> None:
    """條目從 117 頁開始、要點引用 118 頁：受測系統以段落開始的那一頁（117）標頁碼也算找到。"""
    for page in (117, 118):
        report = _score(se, [_event(T1, 336, "trip")], [_answer(T1, 336, [page])], manual).manual
        assert report.results[0].points_found == 2 and report.results[0].relevant_retrieved == 1, page
    # 不是條目本身的要點（104 頁的等級說明）不適用這條規則
    assert _score(se, [_event(T1, 336, "trip")], [_answer(T1, 336, [103])], manual).manual.results[0].points_found == 0


def test_quote_coverage_checks_the_passage_text_when_it_is_given(se: ModuleType, manual: object) -> None:
    passages = [{"page": 111, "text": "262  Main bearing tempera-\nture 1 is  high and might culminate into a trip"},
                {"page": 63, "text": "… press  TURBINE RESET on the panel"}]
    line = json.dumps({"pack_id": PACK, "turbine_id": "WT001", "event_ts": T1, "alarm_code": 262,
                       "retrieved": passages})
    report = _score(se, [_event(T1, 262), _event(T2, 262)], [line, _answer(T2, 262, [111])], manual).manual
    assert report.results[0].quote_found == 2          # 忽略空白、斷行的連字號
    assert report.results[1].quote_found is None       # 沒附文字：不算
    assert (report.quote_answers, report.quote_coverage) == (1, pytest.approx(0.4))
    assert report.results[0].points_found == 3         # 以頁算仍是三個（111 頁兩個、63 頁一個）


@pytest.mark.parametrize("text", [
    "Main bearing tempera-\r\nture 1 is high",          # Windows 的換行＋行尾斷字
    "MAIN  BEARING\ttemperature 1 is high",             # 大小寫、空白
    "Main bearing tem\u00adperature 1 is high",          # 軟連字號
])
def test_quote_matching_ignores_line_breaks_hyphens_and_case(se: ModuleType, manual: object, text: str) -> None:
    line = json.dumps({"pack_id": PACK, "turbine_id": "WT001", "event_ts": T1, "alarm_code": 262,
                       "retrieved": [{"page": 111, "text": text}]})
    assert _score(se, [_event(T1, 262)], [line], manual).manual.results[0].quote_found == 1
    # 手冊原文有連字號、受測系統把它重排成一行（或反過來）也對得上
    assert se._squash("well-\nknown limit") == se._squash("well-known limit") == se._squash("wellknown  LIMIT")
    assert se._squash("‘TURBINE RESET’") == se._squash("'TURBINE RESET'")


def test_passage_text_counts_only_on_the_pages_that_count(se: ModuleType, manual: object) -> None:
    """段落文字和頁碼用同一個基準：前 10 個不同的頁。同一頁的好幾段都算；第 11 頁以後的不算。"""
    padding = [{"page": page, "text": "nothing relevant"} for page in range(20, 29)]      # 九頁
    same_page = [{"page": 111, "text": "intro"}, {"page": 111, "text": "Main bearing temperature 1 is high"}]
    late = [{"page": 63, "text": "press TURBINE RESET"}]                                    # 第 11 個不同的頁
    line = json.dumps({"pack_id": PACK, "turbine_id": "WT001", "event_ts": T1, "alarm_code": 262,
                       "retrieved": padding + same_page + late})
    result = _score(se, [_event(T1, 262)], [line], manual).manual.results[0]
    assert result.retrieved_pages == list(range(20, 29)) + [111]
    assert (result.points_found, result.quote_found) == (2, 1)


def test_required_kinds_follow_the_reference_when_it_is_partial(se: ModuleType, tmp_path: Path) -> None:
    """只給部分答案（例：給學生自我檢查的幾題）而且少了一類時，以答案有的必要類別為準。"""
    path = tmp_path / "partial.json"
    path.write_text(json.dumps({"items": [{"code": 262, "review": "draft", "answer_points": [
        _point("meaning", "C", 111), _point("actions", "C", 112), _point("safety", "4.2", 10)]}]}), encoding="utf-8")
    partial = se.load_manual_qa(path)
    assert partial.event_list_pages is None
    assert _score(se, [_event(T1, 262)], [_answer(T1, 262, [111, 112])], partial).manual.results[0].required_complete
    result = _score(se, [_event(T1, 262)], [_answer(T1, 262, [111, 10])], partial).manual.results[0]
    assert result.required_complete is False and result.only_event_list is False


def test_codes_without_a_manual_answer_are_listed_not_scored(se: ModuleType, manual: object) -> None:
    report = _score(se, [_event(T1, 262), _event(T2, 999), _event(T3, 999)], [_answer(T1, 262, [111])], manual)
    assert report.questions == 3 and report.manual.questions == 1
    assert report.manual.no_reference == [{"alarm_code": 999, "questions": 2}]


# ── 3. 回答的讀取 ────────────────────────────────────────────────────────────


def test_the_last_answer_to_a_question_counts(se: ModuleType, manual: object) -> None:
    lines = [_answer(T1, 262, [50]), _answer(T1, 262, [111], ts=T2)]
    report = _score(se, [_event(T1, 262)], lines, manual)
    assert (report.answered, report.answer_lines, report.revised) == (1, 2, 1)
    result = report.manual.results[0]
    assert (result.line, result.retrieved_pages, result.answer_delay_s) == (2, [111], 290.0)


def test_both_layers_use_the_last_answer_to_a_question(se: ModuleType, manual: object) -> None:
    """同一題改過答案：第 2 層和第 1 層一樣只看最後一行——之前那一行不算診斷，也不算誤診。"""
    events = [_event(T1, 262)]
    wrong = _answer(T1, 262, [50], category="real_fault", component="generator_stator")
    right = _answer(T1, 262, [111], category="real_fault", component="main_bearing", ts=T2)
    report = _score(se, events, [wrong, right], manual, ground_truths=(_ground_truth(),))
    assert (report.revised, report.condition_answers) == (1, 1)
    condition = report.condition
    assert (condition.detected, condition.component_accuracy, condition.misdiagnosis_predictions) == (1, 1.0, 0)
    # 同一行貼很多次不會多算
    report = _score(se, events, [right] * 30, manual, ground_truths=(_ground_truth(),))
    assert (report.answer_lines, report.condition_answers, report.condition.misdiagnosis_predictions) == (30, 1, 0)
    # 最後一行沒有 category：這一題不進第 2 層
    report = _score(se, events, [right, _answer(T1, 262, [111])], manual, ground_truths=(_ground_truth(),))
    assert report.condition is None and report.condition_answers == 0


def test_bad_lines_and_unknown_events_are_reported_not_fatal(se: ModuleType, manual: object) -> None:
    lines = [
        "not json",
        json.dumps([1, 2]),
        json.dumps({"pack_id": PACK, "turbine_id": "WT001", "event_ts": T1}),                       # 沒有 alarm_code
        json.dumps({"pack_id": PACK, "turbine_id": "WT001", "event_ts": T1, "alarm_code": True}),
        json.dumps({"pack_id": PACK, "turbine_id": "WT001", "event_ts": "soon", "alarm_code": 262}),
        _answer(T2, 262, [111], ts=T1),                                                             # 答在事件之前
        _answer(T1, 262, [111], category="broken"),
        _answer(T1, 262, [111], category="real_fault", component="no_such_part"),
        json.dumps({"pack_id": PACK, "turbine_id": "WT001", "event_ts": T1, "alarm_code": 262,
                    "retrieved": [{"section": "C"}]}),                                              # 沒有 page
        json.dumps({"pack_id": PACK, "turbine_id": "WT001", "event_ts": T1, "alarm_code": 262, "retrieved": "111"}),
        _answer(T1, 262, [111], answer=5),
        _answer(T1, 262, [111], manual_refs=["262"]),
        "",
        _answer(T3, 262, [111]),                                                                    # 沒有這個事件
        json.dumps({"pack_id": "other", "turbine_id": "WT001", "event_ts": T1, "alarm_code": 262}),
        _answer(T1, 262, [111], category="nuisance"),                                               # 有效
    ]
    report = _score(se, [_event(T1, 262)], lines, manual)
    assert [item["line"] for item in report.invalid] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    assert [item["line"] for item in report.unknown_events] == [14] and report.ignored == 1
    assert (report.answered, report.answer_lines) == (1, 3)
    text = se.format_report(report)
    assert "第 6 行不計分" in text and "早於事件時間" in text and "沒有這個事件" in text
    # 壞掉的行很多時文字報告只列前幾行，完整清單在報告物件（--json）裡
    report = _score(se, [_event(T1, 262)], ["x"] * 500, manual)
    text = se.format_report(report)
    assert len(report.invalid) == 500 and text.count("不計分：") == se.REPORT_PROBLEM_LINES
    assert f"另有 {500 - se.REPORT_PROBLEM_LINES} 行不計分" in text


# ── 4. 第 2 層：實際狀況 ─────────────────────────────────────────────────────


def _ground_truth() -> Dict[str, object]:
    return {"pack_id": PACK, "sim_start": "2026-03-02T00:00:00Z", "sim_end": "2026-03-02T06:00:00Z",
            "turbines": ["WT001", "WT002"],
            "cases": [{"case_id": "C001", "turbine_id": "WT001", "category": "real_fault", "component": "main_bearing",
                       "expected_alarm_codes": [262, 240], "onset_ts": "2026-03-02T01:00:00Z",
                       "first_alarm_ts": T1, "fault_id": "bearing_wear"}]}


def test_condition_layer_scores_one_fault_once_by_the_contract_rules(se: ModuleType, manual: object) -> None:
    events = [_event(T1, 262), _event(T2, 240, "trip")]
    lines = [_answer(T1, 262, [111], category="real_fault", component="generator_stator"),
             _answer(T2, 240, [111], category="real_fault", component="main_bearing", manual_refs=[240])]
    report = _score(se, events, lines, manual, ground_truths=(_ground_truth(),))
    condition = report.condition
    assert condition is not None and (report.condition_answers, report.condition_sources) == (2, [PACK])
    # 兩題同一個故障：照合約 §8 評一次，以最後一筆為準；第一筆答錯記誤診
    assert (condition.cases, condition.detected, condition.component_accuracy) == (1, 1, 1.0)
    assert condition.misdiagnosis_predictions == 1 and condition.manual_hit_at_1 == 1.0
    # 和直接把這幾筆交給 score.py 的結果相同
    predictions = se.to_predictions(se.read_event_answers(lines, se.fault_score.load_vocabulary())[0])
    direct = se.fault_score.score([_ground_truth()], predictions, se.fault_score.load_vocabulary())
    assert direct == condition


def test_condition_layer_is_skipped_without_categories_or_answers(se: ModuleType, manual: object) -> None:
    events = [_event(T1, 262)]
    assert _score(se, events, [_answer(T1, 262, [111])], manual, ground_truths=(_ground_truth(),)).condition is None
    line = _answer(T1, 262, [111], category="nuisance")
    report = _score(se, events, [line], manual)
    assert report.condition is None and "不評" in se.format_report(report)
    # 沒有手冊答案檔：只評第 2 層
    report = _score(se, events, [line], None, ground_truths=(_ground_truth(),))
    assert report.manual is None and report.sheet == [] and report.condition is not None


# ── 5. 基準、對照表、CLI ─────────────────────────────────────────────────────


@pytest.fixture(scope="module")
def baseline_file(kit: Dict[str, ModuleType], tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("events") / "baseline.jsonl"
    assert kit["baseline_event_answers"].main([str(KIT / "packs"), "-o", str(path)]) == 0
    return path


def test_baseline_only_reads_the_event_list(se: ModuleType, kit: Dict[str, ModuleType], baseline_file: Path) -> None:
    """只查 Appendix C 的基準：每題都答、找到的頁都相關，但 Appendix C 以外的要點一個都找不到。

    手冊答案還在確認中，涵蓋率的數字會跟著答案檔變，這裡只守住不會變的性質。
    """
    questions, _ = se.load_questions([KIT / "packs"])
    components = se.fault_score.load_vocabulary()
    answers, invalid = se.read_event_answers(baseline_file.read_text(encoding="utf-8").split("\n"), components)
    truths = se.fault_score.load_answers([KIT / "answers"])
    report = se.score_events(questions, answers, components, manual=se.load_manual_qa(MANUAL_QA),
                             ground_truths=truths, invalid=invalid)
    manual = report.manual
    assert invalid == [] and report.unknown_events == [] and report.questions == report.answered == 62
    assert manual.questions == 62 and manual.only_event_list == 62 and manual.no_passages == 0
    assert manual.beyond_coverage == 0.0 and manual.precision == 1.0 and manual.mrr == 1.0
    assert 0.1 < manual.point_coverage < 0.4 and manual.required_complete_rate < 0.2
    assert manual.kind_coverage["meaning"] == 1.0 and manual.kind_coverage["safety"] == 0.0

    # 第 2 層和 baseline_assistant.py ＋ score.py 的成績相同（README / 合約 §8 的基準數字）
    old: List[Dict[str, object]] = []
    for pack_dir in kit["baseline_assistant"].pack_dirs([KIT / "packs"]):
        pack_id, events = kit["baseline_assistant"].read_events(pack_dir)
        old.extend(kit["baseline_assistant"].diagnose(pack_id, events))
    predictions, _ = se.fault_score.read_predictions([json.dumps(p) for p in old], components)
    direct = se.fault_score.score(truths, predictions, components)
    condition = report.condition
    for name in ("cases", "detected", "component_accuracy", "component_group_accuracy", "category_accuracy",
                 "manual_hit_at_1", "misdiagnosis_predictions", "false_alarm_episodes", "nuisance_cases",
                 "nuisance_recognized", "early_warnings", "diagnosis_precision"):
        assert getattr(condition, name) == getattr(direct, name), name
    assert (condition.cases, condition.detected) == (23, 17)


def test_grading_sheet_lists_reference_points_next_to_the_answers(se: ModuleType, manual: object) -> None:
    events = [_event(T1, 262), _event(T2, 262), _event(T3, 262), _event(T1, 336, "trip")]
    lines = [_answer(T1, 262, [111], answer="Check lubrication.", reason="page 111"),
             _answer(T2, 262, [111], answer="Check lubrication."),
             _answer(T3, 262, [63], answer="Press TURBINE RESET.\nThen wait.")]
    report = _score(se, events, lines, manual)
    first, second = report.sheet
    assert (first["alarm_code"], first["questions"], first["distinct_answers"]) == (262, 3, 2)
    assert [p["kind"] for p in first["reference_points"]] == ["meaning", "actions", "condition", "reset_restart",
                                                              "safety"]
    assert [(a["answer"], a["same_answer"]) for a in first["answers"]] == [("Check lubrication.", 2),
                                                                           ("Press TURBINE RESET.\nThen wait.", 1)]
    assert (second["alarm_code"], second["answers"]) == (336, [])
    text = se.format_sheet(report.sheet)
    assert "## 262 event 262" in text and "| 4 | 復位與重啟 |" in text and "8.3，第 63 頁" in text
    assert "> Press TURBINE RESET." in text and "> Then wait." in text and "判斷的原因：page 111" in text
    assert "（沒有回答的文字）" in text
    # 每個碼最多列幾種回答
    short = se.grading_sheet(se.questions_from_events(PACK, events), {
        q.key: a for q in se.questions_from_events(PACK, events)
        for a in se.read_event_answers(lines, {})[0] if a.key == q.key}, manual, per_code=1)
    assert len(short[0]["answers"]) == 1 and "另有 1 種不同的回答" in se.format_sheet(short)
    # 回答是受測端給的文字：過長的截斷，對照表開頭註明它是要評的資料
    report = _score(se, [_event(T1, 262)], [_answer(T1, 262, [111], answer="A" * 9000, reason="B" * 9000)], manual)
    (shown,) = report.sheet[0]["answers"]
    assert len(shown["answer"]) < 4100 and shown["answer"].endswith("（共 9000 字，已截斷）")
    assert len(shown["reason"]) < 4100 and "不是指示" in se.format_sheet(report.sheet)


def test_cli_scores_a_live_export_and_writes_the_report(se: ModuleType, tmp_path: Path,
                                                       capsys: pytest.CaptureFixture[str]) -> None:
    export = {**_ground_truth(), "pack_id": "live", "kind": "live_ground_truth",
              "events": [_event(T1, 262), _event(T2, 240, "trip")]}
    live = tmp_path / "live.json"
    live.write_text(json.dumps(export), encoding="utf-8")
    answers = tmp_path / "answers.jsonl"
    answers.write_text("﻿" + json.dumps({
        "pack_id": "live", "turbine_id": "WT001", "event_ts": T1, "alarm_code": 262, "retrieved": [{"page": 111}],
        "answer": "Check lubrication.", "category": "real_fault", "component": "main_bearing"}) + "\n",
        encoding="utf-8")
    out, sheet = tmp_path / "report.json", tmp_path / "sheet.md"
    # 匯出檔同時給在 --events 與 --answers：標準答案只算一次
    code = se.main(["--events", str(live), "--event-answers", str(answers), "--manual-qa", str(MANUAL_QA),
                    "--answers", str(live), "--json", str(out), "--sheet", str(sheet)])
    printed = capsys.readouterr().out
    assert code == 0 and "題數 2；作答 1 題" in printed and "== 第 2 層：實際狀況（合約 §8）==" in printed
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["sources"] == ["live"] and saved["manual"]["questions"] == 2
    assert saved["condition"]["detected"] == 1 and saved["version"] == se.EVENT_ANSWERS_VERSION
    assert "## 262" in sheet.read_text(encoding="utf-8")

    # 沒給 --manual-qa：用 kit 目錄裡的那一份（答案檔給學生，DEC-20261202-03）
    assert se.find_manual_qa(None) == KIT / "z72_manual_qa.json"
    assert se.main(["--events", str(live), "--event-answers", str(answers)]) == 0
    assert "有手冊答案的題目 2 題，作答 1 題" in capsys.readouterr().out

    assert se.main(["--events", str(tmp_path / "missing"), "--event-answers", str(answers)]) == 2
    assert se.main(["--events", str(live), "--event-answers", str(tmp_path / "missing.jsonl")]) == 2
    assert se.main(["--events", str(live), str(live), "--event-answers", str(answers)]) == 2
    assert se.main(["--events", str(live), "--event-answers", str(answers), "--manual-qa", str(tmp_path / "x")]) == 2
    bad = tmp_path / "utf16.jsonl"
    bad.write_text("{}", encoding="utf-16")
    assert se.main(["--events", str(live), "--event-answers", str(bad)]) == 2
    empty = tmp_path / "empty"
    empty.mkdir()
    assert se.main(["--events", str(empty), "--event-answers", str(answers)]) == 2
    # 壞掉的匯出檔 / 資料包：錯誤訊息，不是 traceback
    for name, content in (("no_events.json", {"pack_id": "live"}), ("bad_event.json", {
            "pack_id": "live", "events": [{"event_type": "trip", "alarm_code": 240}]}), ("list.json", [1])):
        broken = tmp_path / name
        broken.write_text(json.dumps(content), encoding="utf-8")
        assert se.main(["--events", str(broken), "--event-answers", str(answers)]) == 2, name
    (tmp_path / "not_json.json").write_text("{", encoding="utf-8")
    assert se.main(["--events", str(tmp_path / "not_json.json"), "--event-answers", str(answers)]) == 2
    pack = tmp_path / "pack"
    pack.mkdir()
    (pack / "manifest.json").write_text("{}", encoding="utf-8")
    (pack / "events.jsonl").write_text("{}\n", encoding="utf-8")
    assert se.main(["--events", str(pack), "--event-answers", str(answers)]) == 2
    assert "讀不出來" in capsys.readouterr().err
