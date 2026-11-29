"""Z72 手冊 QA 答案檔與章節索引（WMOM-20261129-02，DEC-20261129-04）。

外部 RAG 驗證第 1 層的標準答案：每個模擬器會送出的警報碼，手冊裡相關的章節與答案要點，每個要點附手冊原文摘錄。

1. 章節索引和手冊的目錄一致（``tools/build_z72_manual_index.py --check``）
2. 答案檔涵蓋模擬器會送出的每個碼（新增 PLC 規則或保護停機的碼時要補答案）；每個要點的章節存在、頁碼在章節內、
   摘錄真的在那一頁
3. 核對抓得到錯：摘錄不在那一頁、章節不存在、缺必要的要點
"""

from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]

pytest.importorskip("pypdf")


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
def items(qa: ModuleType) -> list:
    return json.loads(qa.OUTPUT.read_text(encoding="utf-8"))["items"]


def test_the_section_index_matches_the_manual() -> None:
    index = _tool("build_z72_manual_index")
    built = index.build_index(index._pdf_pages(index.MANUAL))
    stored = json.loads(index.OUTPUT.read_text(encoding="utf-8"))
    assert built == stored, "手冊或索引的產生方式改了：python tools/build_z72_manual_index.py"
    ids = {s["id"] for s in stored["sections"]}
    assert {"4.2", "6.8.2.10", "8.3", "9.16", "10.2", "11.3", "A", "B", "C", "D"} <= ids


def test_every_simulated_code_has_a_checked_answer(qa: ModuleType, items: list) -> None:
    """模擬器會送出的每個碼都有答案，而且每個要點的摘錄真的在手冊那一頁。"""
    codes = qa.simulated_codes()
    assert len(codes) >= 58 and {240, 351, 482, 39, 201} <= set(codes)
    assert qa.check_entries(items, codes) == []
    for item in items:
        sections = {str(ref["section"]) for ref in item["relevant_sections"]}
        assert len(sections - {"C"}) >= 1, f"{item['code']}：答案不能只有 Appendix C"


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
