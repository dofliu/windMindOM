"""Z72 手冊的章節索引（WMOM-20261129-02）：從 ``docs/__Z72UserManual.pdf`` 的目錄頁產生章節編號、標題、頁碼範圍。

外部 RAG 驗證的第 1 層（DEC-20261129-04）要求答案涵蓋整本手冊，手冊 QA 答案檔（``shared/data/z72_manual_qa.json``）
用這份索引的章節編號指出處。手冊本來就在 repo、使用者那邊也有，索引只存章節與頁碼，不存內文。

用法::

    python tools/build_z72_manual_index.py            # 寫 shared/data/z72_manual_sections.json
    python tools/build_z72_manual_index.py --check    # 只比對，不一致時結束碼 1
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
MANUAL = ROOT / "docs" / "__Z72UserManual.pdf"
OUTPUT = ROOT / "shared" / "data" / "z72_manual_sections.json"
# 目錄在第 3–6 頁；章節「3.1.  標題 ........ 7」、附錄「Appendix C.  標題 ..... 104」
_TOC_PAGES = range(2, 6)
_SECTION = re.compile(r"^\s*((?:\d+\.)+\d*)\s+(.+?)\s*\.{3,}\s*(\d+)\s*$", re.M)
_APPENDIX = re.compile(r"^\s*Appendix\s+([A-Z])\.\s+(.+?)\s*\.{3,}\s*(\d+)\s*$", re.M)


def _pdf_pages(path: Path) -> List[str]:
    try:
        from pypdf import PdfReader
    except ImportError:  # pragma: no cover - 舊環境
        from PyPDF2 import PdfReader  # type: ignore[no-redef]  # pypdf 的前身
    return [page.extract_text() or "" for page in PdfReader(str(path)).pages]


def build_index(pages: List[str]) -> Dict[str, object]:
    """從目錄頁產生章節索引。

    Args:
        pages: 每一頁的文字（第 1 頁在索引 0）。

    Returns:
        ``{"source", "pages", "sections": [{"id", "title", "level", "start_page", "end_page"}]}``；``end_page``＝下一個
        章節開始的那一頁（同一頁開始時就是這一頁），最後一節到手冊結尾。
    """
    toc = "\n".join(pages[i] for i in _TOC_PAGES)
    found: List[Dict[str, object]] = []
    for number, title, page in _SECTION.findall(toc):
        section_id = number.rstrip(".")
        found.append({"id": section_id, "title": re.sub(r"\s*\.{2,}$", "", title).strip(),
                      "level": section_id.count(".") + 1, "start_page": int(page)})
    for letter, title, page in _APPENDIX.findall(toc):
        found.append({"id": letter, "title": title.strip(), "level": 1, "start_page": int(page)})
    found.sort(key=lambda s: (int(str(s["start_page"])), str(s["id"])))
    for index, section in enumerate(found):
        later = [int(str(s["start_page"])) for s in found[index + 1:] if int(str(s["start_page"])) > int(str(section["start_page"]))]
        section["end_page"] = (later[0] - 1) if later else len(pages)
        if int(str(section["end_page"])) < int(str(section["start_page"])):
            section["end_page"] = section["start_page"]
    return {"source": "docs/__Z72UserManual.pdf（HEL0378LR03, Harakosan Europe BV）", "pages": len(pages),
            "sections": found}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="只比對現有的索引檔")
    args = parser.parse_args()
    index = build_index(_pdf_pages(MANUAL))
    text = json.dumps(index, ensure_ascii=False, indent=1) + "\n"
    if args.check:
        same = OUTPUT.exists() and OUTPUT.read_text(encoding="utf-8") == text
        print("索引一致" if same else "索引和手冊不一致：請重新產生")
        return 0 if same else 1
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"寫了 {OUTPUT.relative_to(ROOT)}：{len(index['sections'])} 個章節、{index['pages']} 頁")  # type: ignore[arg-type]
    return 0


if __name__ == "__main__":
    sys.exit(main())
