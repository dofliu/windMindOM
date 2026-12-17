"""讀 Z72 手冊 PDF 每一頁的文字（WMOM-20261210-12）。

手冊章節索引（``tools/build_z72_manual_index.py``）與手冊 QA 答案檔的核對（``tools/build_z72_manual_qa.py``）
都從這裡讀，兩邊看到的是同一份文字。

要 ``pypdf`` 7 以上：6.x 把這本手冊的連字號擷取成字母「L」（``time-outs`` → ``timeLouts``、``Z72-2000-MV`` →
``Z72L2000LMV``、``R-S`` → ``RLS``），照那份文字抄下來的摘錄和手冊印的不一樣。7.x 擷取的是連字號。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

MIN_PYPDF: Tuple[int, int] = (7, 0)


def _version(text: str) -> Tuple[int, int]:
    """``"7.4.1"`` → ``(7, 4)``；讀不出來當成 ``(0, 0)``。"""
    match = re.match(r"(\d+)\.(\d+)", text)
    return (int(match.group(1)), int(match.group(2))) if match else (0, 0)


def pypdf_problem() -> str | None:
    """現在裝的 ``pypdf`` 不能用來核對手冊時，回傳原因；可以用回 None。"""
    try:
        import pypdf
    except ImportError:
        return "沒有安裝 pypdf（pip install -r requirements-dev.txt）"
    if _version(pypdf.__version__) < MIN_PYPDF:
        need = ".".join(str(part) for part in MIN_PYPDF)
        return (f"pypdf {pypdf.__version__} 太舊，要 {need} 以上：舊版把手冊的連字號擷取成字母 L，"
                "索引與摘錄會對不上（pip install -r requirements-dev.txt）")
    return None


def manual_page_texts(path: Path) -> List[str]:
    """手冊每一頁的文字（第 1 頁在索引 0）。

    Raises:
        RuntimeError: 沒有 ``pypdf``，或版本比 ``MIN_PYPDF`` 舊。
    """
    problem = pypdf_problem()
    if problem is not None:
        raise RuntimeError(problem)
    from pypdf import PdfReader

    return [page.extract_text() or "" for page in PdfReader(str(path)).pages]
