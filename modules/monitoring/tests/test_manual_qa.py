"""Z72 手冊 QA 答案檔與章節索引（WMOM-20261129-02，DEC-20261129-04）。

外部 RAG 驗證第 1 層的標準答案：每個模擬器會送出的警報碼，手冊裡相關的章節與答案要點，每個要點附手冊原文摘錄。

1. 章節索引和手冊的目錄一致（``tools/build_z72_manual_index.py --check``）
2. 答案檔涵蓋模擬器會送出的每個碼（新增 PLC 規則或保護停機的碼時要補答案）；每個要點的章節存在、頁碼在章節內、
   摘錄真的在那一頁；檔頭的事件清單頁碼範圍、每一題在事件清單的頁碼和來源一致（評分程式用，WMOM-20261129-03）
3. 核對抓得到錯：摘錄不在那一頁、章節不存在、缺必要的要點、檔頭或警報目錄的欄位過期
4. 手冊的文字要用 pypdf 7 以上擷取（WMOM-20261210-12）：6.x 把這本手冊的連字號擷取成字母「L」，答案檔裡有 15 句
   摘錄照著錯的抄（``timeLouts``、``RLS``）；摘錄與文件編號用手冊印的連字號
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]

# 沒裝 pypdf 或太舊（6.x 的擷取結果不能用，見 shared/manual_pdf.py）：整檔略過；CI 照 requirements-dev.txt 裝
pytest.importorskip("pypdf", minversion="7.0", reason="手冊的核對要 pypdf 7 以上（pip install -r requirements-dev.txt）")


def _tool(name: str) -> ModuleType:
    path = PROJECT_ROOT / "tools" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def qa() -> ModuleType:
    return _tool("build_z72_manual_qa")


@pytest.fixture(scope="module")
def document(qa: ModuleType) -> dict:
    return json.loads(qa.OUTPUT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def items(document: dict) -> list:
    return document["items"]


def test_the_section_index_matches_the_manual() -> None:
    index = _tool("build_z72_manual_index")
    built = index.build_index(index._pdf_pages(index.MANUAL))
    stored = json.loads(index.OUTPUT.read_text(encoding="utf-8"))
    assert built == stored, "手冊或索引的產生方式改了：python tools/build_z72_manual_index.py"
    ids = {s["id"] for s in stored["sections"]}
    assert {"4.2", "6.8.2.10", "8.3", "9.16", "10.2", "11.3", "A", "B", "C", "D"} <= ids


def test_every_simulated_code_has_a_checked_answer(qa: ModuleType, document: dict, items: list) -> None:
    """模擬器會送出的每個碼都有答案，而且每個要點的摘錄真的在手冊那一頁。"""
    codes = qa.simulated_codes()
    assert len(codes) >= 58 and {240, 351, 482, 39, 201} <= set(codes)
    assert qa.check_document(document, codes) == []
    # 事件清單（Appendix C）：104–130 頁；條目跨頁的碼，要點引用的頁可能比目錄記的晚一頁
    assert document["event_list_pages"] == [104, 130]
    by_code = {item["code"]: item for item in items}
    assert (by_code[262]["event_list_page"], by_code[336]["event_list_page"]) == (111, 117)
    for item in items:
        sections = {str(ref["section"]) for ref in item["relevant_sections"]}
        assert len(sections - {"C"}) >= 1, f"{item['code']}：答案不能只有 Appendix C"


def test_the_starter_kit_carries_the_same_answer_file(qa: ModuleType) -> None:
    """答案檔給學生（DEC-20261202-03）：kit 的副本和 shared/data 的一樣；改了答案之後跑 refresh 會同步。"""
    assert qa.KIT_COPY.read_bytes() == qa.OUTPUT.read_bytes(), "python tools/build_z72_manual_qa.py refresh"


def test_the_check_catches_mistakes(qa: ModuleType, items: list) -> None:
    broken = copy.deepcopy(items[:1])
    code = broken[0]["code"]
    broken[0]["answer_points"][0]["quote_en"] = "This sentence is not in the manual at all"
    broken[0]["relevant_sections"].append({"section": "99.9", "pages": [1]})
    broken[0]["answer_points"] = [p for p in broken[0]["answer_points"] if p["kind"] != "reset_restart"]
    problems = qa.check_entries(broken, [code, 99999])
    assert any("摘錄不在" in p for p in problems)
    assert any("沒有章節 99.9" in p for p in problems)
    assert any("缺 reset_restart" in p for p in problems)
    assert any("99999：沒有答案" in p for p in problems)


def test_the_check_catches_a_stale_header(qa: ModuleType, document: dict) -> None:
    stale = copy.deepcopy(document)
    stale["event_list_pages"] = [104, 131]
    stale["items"][0]["event_list_page"] = 1
    problems = qa.check_document(stale, [], verify_quotes=False)
    assert any("event_list_pages 應該是 [104, 130]" in p for p in problems)
    assert any("event_list_page 應該是" in p for p in problems) and len(problems) == 2
    # refresh 重寫檔頭與警報目錄的欄位，答案與確認狀態不動
    items = copy.deepcopy(stale["items"][:3])
    items[1]["review"] = "confirmed"
    rebuilt = qa.document(items)
    assert qa.check_document(rebuilt, [i["code"] for i in items], verify_quotes=False) == []
    assert [i["review"] for i in rebuilt["items"]] == ["draft", "confirmed", "draft"]
    assert [i["answer_points"] for i in rebuilt["items"]] == [i["answer_points"] for i in items]


# ── 4. 手冊的文字（WMOM-20261210-12）─────────────────────────────────────────


def test_the_manual_text_has_hyphens_where_the_manual_prints_them(qa: ModuleType) -> None:
    """擷取的文字裡機型與文件編號是手冊印的樣子——pypdf 6.x 給的是 ``Z72L2000LMV`` / ``HEL0378LR03``。"""
    page_two = qa.manual_pages()[1]
    assert "Z72-2000-MV" in page_two and "HE-0378-R03" in page_two
    assert "Z72L2000LMV" not in page_two


def test_the_document_label_in_the_data_files_is_the_printed_one(qa: ModuleType, document: dict) -> None:
    index = json.loads(qa.SECTIONS.read_text(encoding="utf-8"))
    assert "HE-0378-R03" in document["manual"] and "HE-0378-R03" in index["source"]
    assert "HEL0378LR03" not in document["manual"] + index["source"]


def test_no_excerpt_carries_the_old_extraction_artifact(items: list) -> None:
    """照 6.x 的文字抄下來的那 15 句（連字號變成大寫 L）都改回手冊印的樣子。

    摘錄在不在那一頁由 ``check_document`` 核對（7.x 的文字裡沒有 ``timeLouts``）；這裡另外把當時的寫法列出來，
    免得有人照舊的擷取結果再貼回來。``SDVaneLimitTolerance`` 這種參數名稱本來就有大寫 L，不算。
    """
    quotes = " ".join(point["quote_en"] for item in items for point in item["answer_points"])
    for old in ("timeLouts", "autoLrestart", "rideLthrough", "400L700", "phase RLS", "walkieLtalkies",
                "setLpoint", "fineLtuned", "MidiLMaestro", "MaxiLMaestro", "tripL or", "preL set"):
        assert old not in quotes, old
    for printed in ("time-outs", "auto-restart", "ride-through", "400-700", "phase R-S", "walkie-talkies",
                    "set-point", "fine-tuned", "Midi-Maestro", "trip- or alarm"):
        assert printed in quotes, printed


def test_hyphens_do_not_decide_whether_an_excerpt_is_on_a_page(qa: ModuleType) -> None:
    """行尾的連字號分不出是斷字還是字本身有：摘錄寫成一行時，有沒有連字號都對得上；別的字不一樣仍然對不上。"""
    pages = qa.manual_pages()
    page = next(i + 1 for i, text in enumerate(pages) if "time-outs" in text)
    assert qa.quote_on_page("yaw time-outs at locations", page)
    assert qa.quote_on_page("yaw timeouts at locations", page)
    assert qa.quote_on_page("yaw time‑outs at locations", page)       # U+2011 不斷行連字號
    assert not qa.quote_on_page("yaw timeLouts at locations", page)   # 6.x 的擷取結果
    assert not qa.quote_on_page("yaw time-outs at sea", page)
    assert not qa.quote_on_page("---", page) and not qa.quote_on_page(" - ", page), "只剩連字號的摘錄不算"


def test_a_hyphen_next_to_a_number_is_part_of_the_excerpt(qa: ModuleType) -> None:
    """負號與數字範圍是內容：拿掉橫線就對上別的數字的話，核對抓不到抄錯的設定值（審查的發現）。"""
    assert qa._squash("-5 °C") != qa._squash("5 °C")
    assert qa._squash("5-95°") != qa._squash("595°")
    assert qa._squash("400-700 V") != qa._squash("400700 V")
    # 各種橫線算同一個：手冊印的是減號或 en dash、摘錄打的是鍵盤上的連字號，照樣對得上
    assert qa._squash("−5 °C") == qa._squash("-5 °C") == qa._squash("–5 °C")
    assert qa._squash("5 – 95°") == qa._squash("5-95°")
    # 兩個字母之間的不比：斷字與字本身的連字號都對得上
    assert qa._squash("accelerat-\nions") == qa._squash("accelerations")
    assert qa._squash("off-\nline") == qa._squash("off-line") == qa._squash("offline")
    assert qa._squash("phase R-S") == qa._squash("phase RS")


def test_a_wrong_number_range_is_not_on_the_page(qa: ModuleType) -> None:
    """用手冊真的印的一段範圍核對：改掉橫線旁的數字、或拿掉橫線，都對不上那一頁。"""
    pages = qa.manual_pages()
    found = next(((i + 1, m.group(0)) for i, text in enumerate(pages)
                  for m in [re.search(r"\b\d{2,4}-\d{2,4}\b", text)] if m), None)
    assert found is not None, "（手冊裡找不到數字範圍：這個測試就沒有東西可核對）"
    page, printed = found
    low, high = printed.split("-")
    assert qa.quote_on_page(printed, page)
    assert not qa.quote_on_page(f"{low}{high}", page) or f"{low}{high}" in qa._squash(pages[page - 1])
    assert not qa.quote_on_page(f"{low}-{high}9", page) or f"{low}-{high}9" in qa._squash(pages[page - 1])


def test_an_old_pypdf_is_refused_with_the_reason(monkeypatch: pytest.MonkeyPatch) -> None:
    """裝到 6.x 時不默默用錯的文字核對：講清楚要升級。"""
    import pypdf

    sys.path.insert(0, str(PROJECT_ROOT))
    from shared import manual_pdf

    assert manual_pdf.pypdf_problem() is None
    monkeypatch.setattr(pypdf, "__version__", "6.17.0")
    problem = manual_pdf.pypdf_problem()
    assert problem is not None and "6.17.0" in problem and "7.0" in problem
    with pytest.raises(RuntimeError, match="太舊"):
        manual_pdf.manual_page_texts(PROJECT_ROOT / "docs" / "__Z72UserManual.pdf")
    monkeypatch.setattr(pypdf, "__version__", "10.0.1")
    assert manual_pdf.pypdf_problem() is None
