"""3D 入口用的 3D 頁：放在哪裡、匯入了沒有（WMOM-20261229-01，DEC-20261229-01）。

3D 頁是劉老師自己的單一網頁（課堂版在 claude.ai），程式和場址資料都不進這個公開的 repo；用
``tools/import_farm3d_page.py`` 把它整理進部署那台電腦的資料夾（``FARM3D_DIR``，沒設是
``<FARM_DATA_DIR>/farm3d_page``），由 ``server/routers/farm3d.py`` 在同一個網址的 ``/farm3d/`` 提供。

資料夾裡的 ``page.json`` 是匯入工具寫的說明：格式版本、匯入時間、場址資料檔名、機組座標、每個檔案的
SHA-256。伺服器只提供 ``page.json`` 列出來的檔案。這個模組只用標準函式庫，匯入工具也用它。
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Mapping, Optional, Sequence, Tuple

# 匯入工具對頁面做的小修改有變動時加一：舊的匯入結果要重新匯入（前端的連接程式靠這些修改）
PAGE_FORMAT: int = 2
MANIFEST_NAME: str = "page.json"
PAGE_NAME: str = "index.html"


@dataclass(frozen=True)
class Farm3DPage:
    """匯入好的 3D 頁。

    Attributes:
        directory: 放頁面檔案的資料夾。
        format: 匯入時的格式版本（``PAGE_FORMAT``）。
        imported_at: 匯入時間（UTC ISO 字串）。
        site_pack: 場址資料的檔名。
        positions: 場址的機組座標 ``(lat, lon)``，依 WT001、WT002…的順序。
        files: 可以提供的檔案（相對路徑 → SHA-256）。
    """

    directory: Path
    format: int
    imported_at: str
    site_pack: str
    positions: Tuple[Tuple[float, float], ...]
    files: Mapping[str, str]

    @property
    def outdated(self) -> bool:
        """匯入的時候用的是舊的格式：要重新匯入。"""
        return self.format != PAGE_FORMAT


def page_dir() -> Path:
    """3D 頁的資料夾（``FARM3D_DIR``，沒設是 ``<FARM_DATA_DIR>/farm3d_page``）。每次都重讀環境變數。"""
    raw = os.environ.get("FARM3D_DIR", "").strip()
    if raw:
        return Path(raw).expanduser()
    data = os.environ.get("FARM_DATA_DIR", "").strip()
    return (Path(data) if data else Path(__file__).resolve().parent.parent / "data") / "farm3d_page"


def load_page(directory: Optional[Path] = None) -> Optional[Farm3DPage]:
    """讀匯入好的 3D 頁；沒有匯入、或說明檔讀不出來時回 None。

    Args:
        directory: 頁面的資料夾；None＝:func:`page_dir`。

    Returns:
        匯入好的頁面，或 None。
    """
    folder = directory if directory is not None else page_dir()
    try:
        raw = json.loads((folder / MANIFEST_NAME).read_text(encoding="utf-8"))
        files = {str(name): str(digest) for name, digest in raw["files"].items()}
        positions = tuple((float(row["lat"]), float(row["lon"])) for row in raw["site"]["positions"])
        page = Farm3DPage(
            directory=folder, format=int(raw["format"]), imported_at=str(raw["imported_at"]),
            site_pack=str(raw["site"]["pack"]), positions=positions, files=files)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    if PAGE_NAME not in files or page.site_pack not in files or not positions:
        return None
    if any(not (folder / name).is_file() for name in files):
        return None
    return page


def manifest(site_pack: str, positions: Sequence[Mapping[str, float]], files: Mapping[str, str],
             imported_at: str, source_sha256: str, changes: Sequence[str]) -> Dict[str, object]:
    """匯入工具寫的 ``page.json`` 內容（:func:`load_page` 讀的就是它）。

    Args:
        site_pack: 場址資料的檔名。
        positions: 機組座標（``lat``、``lon``）。
        files: 檔案（相對路徑 → SHA-256）。
        imported_at: 匯入時間。
        source_sha256: 原來那一頁（修改之前）的 SHA-256。
        changes: 對頁面做了哪些修改（名稱）。

    Returns:
        可以寫成 JSON 的內容。
    """
    return {"format": PAGE_FORMAT, "imported_at": imported_at, "source_sha256": source_sha256,
            "changes": list(changes),
            "site": {"pack": site_pack, "positions": [{"lat": p["lat"], "lon": p["lon"]} for p in positions]},
            "files": dict(files)}
