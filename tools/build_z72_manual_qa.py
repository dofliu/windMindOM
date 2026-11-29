"""Z72 手冊 QA 答案檔（WMOM-20261129-02，DEC-20261129-04）：外部 RAG 驗證第 1 層的標準答案。

每次警報事件＝一題；第 1 層的答案只看警報碼：手冊裡和這個碼相關的段落（整本手冊，不只 Appendix C）與答案要點。
每個要點都附手冊原文的摘錄與頁碼，這支程式核對摘錄真的在那一頁、章節真的存在。

用法::

    python tools/build_z72_manual_qa.py merge DRAFT_DIR    # 合併 draft_*.json → shared/data/z72_manual_qa.json
    python tools/build_z72_manual_qa.py check              # 核對現有的答案檔

答案檔的每一題有 ``review``：``draft``（草稿）／``confirmed``（劉老師確認過）／``revised``（確認時改過）。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
MANUAL = ROOT / "docs" / "__Z72UserManual.pdf"
SECTIONS = ROOT / "shared" / "data" / "z72_manual_sections.json"
OUTPUT = ROOT / "shared" / "data" / "z72_manual_qa.json"
KINDS = ("meaning", "condition", "system_response", "actions", "reset_restart", "safety", "related_function")
REQUIRED_KINDS = ("meaning", "actions", "reset_restart")
REVIEW_STATES = ("draft", "confirmed", "revised")


@lru_cache(maxsize=1)
def manual_pages() -> List[str]:
    """手冊每一頁的文字（第 1 頁在索引 0）。"""
    try:
        from pypdf import PdfReader
    except ImportError:  # pragma: no cover - 舊環境
        from PyPDF2 import PdfReader  # type: ignore[no-redef]  # pypdf 的前身
    return [page.extract_text() or "" for page in PdfReader(str(MANUAL)).pages]


def _squash(text: str) -> str:
    """比對摘錄用：去掉所有空白與斷行的連字號、統一引號（PDF 抽出來的字常被斷開，例 ``accessibl e``）。"""
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-")
    text = re.sub(r"-\s*\n\s*", "", text)
    return re.sub(r"\s+", "", text)


def quote_on_page(quote: str, page: int) -> bool:
    """摘錄是否出現在手冊的那一頁（忽略空白差異）。"""
    pages = manual_pages()
    if not 1 <= page <= len(pages) or not quote.strip():
        return False
    return _squash(quote) in _squash(pages[page - 1])


def section_index() -> Dict[str, Mapping[str, object]]:
    """章節編號 → 章節（``tools/build_z72_manual_index.py`` 產生的索引）。"""
    data = json.loads(SECTIONS.read_text(encoding="utf-8"))
    return {str(s["id"]): s for s in data["sections"]}


def _in_section(section: Mapping[str, object], page: int) -> bool:
    return int(str(section["start_page"])) <= page <= int(str(section["end_page"]))


def check_entries(entries: Sequence[Mapping[str, object]], codes: Sequence[int],
                  verify_quotes: bool = True) -> List[str]:
    """核對答案檔，回傳問題清單（空＝沒有問題）。

    Args:
        entries: 答案檔的 ``items``。
        codes: 應該涵蓋的警報碼。
        verify_quotes: 核對摘錄是否在手冊那一頁（要讀 PDF）。
    """
    problems: List[str] = []
    sections = section_index()
    seen = [int(str(e["code"])) for e in entries]
    for code in sorted(set(codes) - set(seen)):
        problems.append(f"{code}：沒有答案")
    for code in sorted({c for c in seen if seen.count(c) > 1}):
        problems.append(f"{code}：重複")
    for entry in entries:
        code = entry["code"]
        if entry.get("review") not in REVIEW_STATES:
            problems.append(f"{code}：review 要是 {REVIEW_STATES}")
        for ref in entry.get("relevant_sections", []):  # type: ignore[union-attr]
            section = sections.get(str(ref["section"]))
            if section is None:
                problems.append(f"{code}：沒有章節 {ref['section']}")
                continue
            for page in ref.get("pages", []):
                if not _in_section(section, int(page)):
                    problems.append(f"{code}：第 {page} 頁不在章節 {ref['section']}")
        points = list(entry.get("answer_points", []))  # type: ignore[arg-type]
        kinds = {str(p.get("kind")) for p in points}
        for kind in REQUIRED_KINDS:
            if kind not in kinds:
                problems.append(f"{code}：缺 {kind}")
        for index, point in enumerate(points):
            where = f"{code} 第 {index + 1} 點"
            if point.get("kind") not in KINDS:
                problems.append(f"{where}：kind 要是 {KINDS}")
            section = sections.get(str(point.get("section")))
            page = int(str(point.get("page") or 0))
            if section is None:
                problems.append(f"{where}：沒有章節 {point.get('section')}")
            elif not _in_section(section, page):
                problems.append(f"{where}：第 {page} 頁不在章節 {point.get('section')}")
            if not str(point.get("point_zh") or "").strip():
                problems.append(f"{where}：沒有要點")
            if verify_quotes and not quote_on_page(str(point.get("quote_en") or ""), page):
                problems.append(f"{where}：摘錄不在第 {page} 頁：{str(point.get('quote_en'))[:60]}")
    return problems


def simulated_codes() -> List[int]:
    """模擬器會送出的事件碼：PLC 保護規則、物理層保護停機、切出風速、操作員復位、自動重啟被封鎖。"""
    sys.path[:0] = [str(ROOT), str(ROOT / "modules" / "monitoring")]
    from simulator.physics import plc_protection as plc
    from simulator.physics.turbine_physics import TurbineSpec

    codes = {int(rule.code) for rule in plc.build_rules(TurbineSpec())}
    codes |= set(plc.PROTECTION_TRIP_CODES)
    codes |= {plc._CUT_OUT_CODE, plc._OPERATOR_RESET_CODE, plc._AUTO_RESTART_BLOCKED_CODE}
    return sorted(codes)


def merge(draft_dir: Path) -> Dict[str, object]:
    """合併各組的草稿（``draft_*.json``），補上警報目錄的欄位、標成 ``draft``。"""
    sys.path[:0] = [str(ROOT)]
    from shared.alarm_codes import find_alarm

    entries: List[Dict[str, object]] = []
    for path in sorted(draft_dir.glob("draft_*.json")):
        for raw in json.loads(path.read_text(encoding="utf-8")):
            alarm = find_alarm(int(raw["code"]))
            entries.append({
                "code": int(raw["code"]),
                "level": alarm.level if alarm else None,
                "text": alarm.text if alarm else None,
                "review": "draft",
                "relevant_sections": raw.get("relevant_sections", []),
                "answer_points": raw.get("answer_points", []),
                "uncertain_zh": raw.get("uncertain_zh", ""),
            })
    entries.sort(key=lambda e: int(str(e["code"])))
    return {
        "version": 1,
        "manual": "docs/__Z72UserManual.pdf（HEL0378LR03）",
        "sections": "shared/data/z72_manual_sections.json",
        "scope": "模擬器會送出的事件碼（tools/build_z72_manual_qa.py 的 simulated_codes）",
        "description": "外部 RAG 驗證第 1 層的標準答案（DEC-20261129-04）：每個警報碼在手冊裡相關的段落與答案要點，"
                       "每個要點附手冊原文摘錄與頁碼。review：draft＝Claude 起草、confirmed＝劉老師確認、revised＝確認時改過。",
        "items": entries,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    merge_cmd = sub.add_parser("merge", help="合併草稿")
    merge_cmd.add_argument("draft_dir", type=Path)
    sub.add_parser("check", help="核對答案檔")
    args = parser.parse_args()
    if args.command == "merge":
        data = merge(args.draft_dir)
        OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"寫了 {OUTPUT.relative_to(ROOT)}：{len(data['items'])} 個警報碼")  # type: ignore[arg-type]
    data = json.loads(OUTPUT.read_text(encoding="utf-8"))
    problems = check_entries(data["items"], simulated_codes())
    for problem in problems:
        print("  -", problem)
    print(f"{len(problems)} 個問題")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
