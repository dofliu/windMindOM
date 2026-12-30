"""3D 頁的匯入工具（WMOM-20261229-01，``tools/import_farm3d_page.py``）。

用一個假的頁面（只有要改的那幾段與連接程式用到的名字）鎖住：

1. 只帶走公開的資料：有密碼的資料檔不複製、連名字都不寫進 ``page.json``。
2. 頁面不再連外網；程式庫的 SHA-256 對不上就不用。
3. 頁面改版後對不上時停下來，什麼都不寫；重新匯入失敗時舊的那一份還在。
4. 不會寫進 repo（repo 是公開的），也不會蓋掉別的資料夾。
"""

from __future__ import annotations

import base64
import gzip
import json
import os
import sys
import zipfile
from pathlib import Path
from typing import Dict

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
for _path in (REPO_ROOT, REPO_ROOT / "tools", REPO_ROOT / "modules" / "monitoring"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import import_farm3d_page as tool  # noqa: E402
from server.farm3d_page import PAGE_FORMAT, load_page  # noqa: E402

POSITIONS = [{"lat": 20.0, "lon": 125.0}, {"lat": 20.005, "lon": 125.001}]
FONTS = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto&display=swap">\n'


def _page() -> str:
    """假的 3D 頁：每個要改的地方各一處，加上連接程式要的名字與資料檔的引用。"""
    body = "\n".join([patch.old for patch in tool.PATCHES] + list(tool.REQUIRED))
    fetched = "fetch('site.txt'); fetch('locked.txt'); fetch('geo.json'); i.src = 'geo.png'; fetch('gone.txt'); "
    fetched += "fetch('locked.json'); fetch('locked.bin')"
    return f"<!doctype html>\n<title>x</title>\n{FONTS}{body}\n{fetched}\nxmlns='http://www.w3.org/2000/svg'\n"


def _pack(positions: object = None) -> bytes:
    """公開的場址資料（和頁面的格式一樣：gzip 的 JSON 再 base64）。"""
    rows = [{"n": f"T{i}", **p} for i, p in enumerate(POSITIONS)] if positions is None else positions
    return base64.b64encode(gzip.compress(json.dumps({"v": 2, "wt": rows}).encode()))


def _files() -> Dict[str, bytes]:
    return {"index.html": _page().encode(), "site.txt": _pack(), "locked.txt": base64.b64encode(b"\x07" * 400),
            "geo.json": b"{}", "geo.png": b"png", "locked.json": base64.b64encode(b"\x08" * 90), "locked.bin": b"\x07" * 90,
            "unrelated.txt": b"x", "notes.md": b"private"}


@pytest.fixture
def source(tmp_path: Path) -> Path:
    folder = tmp_path / "download"
    folder.mkdir()
    for name, data in _files().items():
        (folder / name).write_bytes(data)
    return folder


@pytest.fixture(autouse=True)
def _libraries(monkeypatch: pytest.MonkeyPatch) -> None:
    """程式庫換成小的假內容（SHA-256 一起換），測試不連線。"""
    fake = tuple(tool.Library(lib.name, lib.url, tool.sha256(lib.name.encode())) for lib in tool.LIBRARIES)
    monkeypatch.setattr(tool, "LIBRARIES", fake)


def _download(url: str) -> bytes:
    return next(lib.name for lib in tool.LIBRARIES if lib.url == url).encode()


def _no_network(url: str) -> bytes:
    raise OSError("no network")


def _import(source: Path, dest: Path) -> Dict[str, object]:
    return tool.run(source, dest, download=_download)


def test_only_the_open_files_are_taken(source: Path, tmp_path: Path) -> None:
    dest = tmp_path / "data" / "farm3d_page"
    _import(source, dest)
    names = {str(p.relative_to(dest)).replace("\\", "/") for p in dest.rglob("*") if p.is_file()}
    assert names == {"index.html", "site.txt", "geo.json", "geo.png", "page.json",
                     "lib/three.min.js", "lib/GLTFLoader.js", "lib/xlsx.full.min.js"}
    assert "locked" not in (dest / "page.json").read_text(encoding="utf-8")
    assert [p.name for p in dest.parent.iterdir()] == ["farm3d_page"], "暫存的資料夾有清掉"

    page = load_page(dest)
    assert page is not None and not page.outdated and page.format == PAGE_FORMAT
    assert page.site_pack == "site.txt"
    assert page.positions == ((20.0, 125.0), (20.005, 125.001))
    assert set(page.files) == names - {"page.json"}


def test_the_page_never_leaves_the_machine_and_gets_every_change(source: Path, tmp_path: Path) -> None:
    dest = tmp_path / "farm3d_page"
    info = _import(source, dest)
    html = (dest / "index.html").read_text(encoding="utf-8")
    assert [url for url in tool._EXTERNAL.findall(html) if "w3.org" not in url] == []
    for patch in tool.PATCHES:
        assert patch.new in html, patch.name
        assert patch.name in info["changes"]  # type: ignore[operator]
    # 新的文字包含舊的那幾個以外，舊的都不在了
    assert "運維模式" not in html and "真實資料回放" not in html and "0.18.5" not in html


def test_the_master_page_may_already_have_the_changes(source: Path, tmp_path: Path) -> None:
    """老師把其中幾個修改放回母本之後照樣能匯入。"""
    fixed, _ = tool.patch_page(_page())
    again, changes = tool.patch_page(fixed)
    assert again == fixed and changes == []


@pytest.mark.parametrize("patch", [p for p in tool.PATCHES if not p.every], ids=lambda p: p.name)
def test_a_page_that_moved_on_is_refused(source: Path, tmp_path: Path, patch: "tool.Patch") -> None:
    for broken in (_page().replace(patch.old, "changed"), _page() + patch.old):
        (source / "index.html").write_text(broken, encoding="utf-8")
        with pytest.raises(tool.ImportProblem, match="沒有寫入任何檔案"):
            _import(source, tmp_path / "farm3d_page")
        assert not (tmp_path / "farm3d_page").exists()


@pytest.mark.parametrize("name", tool.REQUIRED)
def test_renaming_what_the_driver_uses_is_refused(name: str) -> None:
    with pytest.raises(tool.ImportProblem, match="找不到連接程式要用的"):
        tool.patch_page(_page().replace(name, "renamed"))


def test_a_new_outside_address_is_refused() -> None:
    with pytest.raises(tool.ImportProblem, match="外網"):
        tool.patch_page(_page() + "<script src='https://example.com/x.js'></script>")


def test_a_failed_import_keeps_the_previous_page(source: Path, tmp_path: Path) -> None:
    dest = tmp_path / "farm3d_page"
    _import(source, dest)
    before = {p.name: p.read_bytes() for p in dest.iterdir() if p.is_file()}
    (source / "index.html").write_text("<html></html>", encoding="utf-8")
    with pytest.raises(tool.ImportProblem):
        _import(source, dest)
    assert {p.name: p.read_bytes() for p in dest.iterdir() if p.is_file()} == before


def test_importing_again_replaces_the_page_and_reuses_the_libraries(source: Path, tmp_path: Path) -> None:
    dest = tmp_path / "farm3d_page"
    _import(source, dest)
    (dest / "leftover.txt").write_text("old")
    (source / "site.txt").write_bytes(_pack([{"lat": 20.0, "lon": 125.0}]))
    tool.run(source, dest, download=_no_network)
    page = load_page(dest)
    assert page is not None and len(page.positions) == 1
    assert not (dest / "leftover.txt").exists()


@pytest.mark.parametrize("failing", [1, 2])
def test_a_page_in_use_stays_as_it_was(source: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                       failing: int) -> None:
    """換資料夾時失敗（Windows 上伺服器正在送其中的檔案）：舊的照樣能用，不留下多的資料夾。"""
    dest = tmp_path / "data" / "farm3d_page"
    _import(source, dest)
    before = (dest / "page.json").read_bytes()
    real, calls = os.replace, []

    def replace(old: Path, new: Path) -> None:
        calls.append(old)
        if len(calls) == failing:
            raise PermissionError("in use")
        real(old, new)

    monkeypatch.setattr(tool.os, "replace", replace)
    with pytest.raises(PermissionError):
        _import(source, dest)
    assert (dest / "page.json").read_bytes() == before and load_page(dest) is not None
    assert [p.name for p in dest.parent.iterdir()] == ["farm3d_page"]


def test_a_zip_with_a_password_is_refused(tmp_path: Path) -> None:
    archive = tmp_path / "page.zip"
    with zipfile.ZipFile(archive, "w") as out:
        for name, data in _files().items():
            out.writestr(name, data)
    raw = bytearray(archive.read_bytes())
    at = raw.index(b"PK\x01\x02")
    raw[at + 8] |= 1                      # 目錄裡第一個檔案標成有密碼
    archive.write_bytes(raw)
    with pytest.raises(tool.ImportProblem, match="密碼"):
        _import(archive, tmp_path / "farm3d_page")


def test_the_page_stays_out_of_docker_images() -> None:
    assert "**/farm3d_page" in (REPO_ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()


def test_libraries_must_match_their_checksum(source: Path, tmp_path: Path) -> None:
    dest = tmp_path / "farm3d_page"
    with pytest.raises(tool.ImportProblem, match="SHA-256"):
        tool.run(source, dest, download=lambda url: b"something else")
    with pytest.raises(tool.ImportProblem, match="--lib-dir"):
        tool.run(source, dest, download=_no_network)
    assert not dest.exists()
    offline = tmp_path / "libs"
    offline.mkdir()
    for lib in tool.LIBRARIES:
        (offline / lib.name).write_bytes(lib.name.encode())
    tool.run(source, dest, lib_dir=offline, download=_no_network)
    assert load_page(dest) is not None


def test_a_zip_works_like_the_folder(tmp_path: Path) -> None:
    archive = tmp_path / "page.zip"
    with zipfile.ZipFile(archive, "w") as out:
        for name, data in _files().items():
            out.writestr(f"download/{name}", data)
        out.writestr("download/sub/site.txt", b"nested")
        out.writestr("download/../../escape.txt", b"no")
    dest = tmp_path / "farm3d_page"
    _import(archive, dest)
    assert load_page(dest) is not None
    assert not (tmp_path / "escape.txt").exists()


@pytest.mark.parametrize("rows", [[], [{"lat": 20.0}], [{"lat": "20", "lon": 125.0}], [{"lat": 200.0, "lon": 125.0}],
                                  [{"lat": True, "lon": 125.0}], [None]])
def test_unusable_coordinates_are_refused(source: Path, tmp_path: Path, rows: object) -> None:
    (source / "site.txt").write_bytes(_pack(rows))
    with pytest.raises(tool.ImportProblem):
        _import(source, tmp_path / "farm3d_page")


def test_a_folder_without_an_open_site_is_refused(source: Path, tmp_path: Path) -> None:
    (source / "site.txt").unlink()
    with pytest.raises(tool.ImportProblem, match="找到 0 份"):
        _import(source, tmp_path / "farm3d_page")


def test_it_never_writes_into_the_public_repo_or_over_another_folder(source: Path, tmp_path: Path) -> None:
    with pytest.raises(tool.ImportProblem, match="repo"):
        _import(source, REPO_ROOT / "frontend" / "public" / "farm3d")
    assert not (REPO_ROOT / "frontend" / "public" / "farm3d").exists()
    ignored = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "farm3d_page/" in ignored, "預設位置（modules/monitoring/data/farm3d_page）不會被提交"
    other = tmp_path / "documents"
    other.mkdir()
    (other / "thesis.docx").write_bytes(b"x")
    with pytest.raises(tool.ImportProblem, match="別的東西"):
        _import(source, other)
    assert (other / "thesis.docx").exists()


def test_check_only_writes_nothing(source: Path, tmp_path: Path) -> None:
    info = tool.run(source, tmp_path / "farm3d_page", check_only=True, download=_no_network)
    assert info["changes"] and not (tmp_path / "farm3d_page").exists()


def test_command_line(source: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                      capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr("run._load_dotenv", lambda: None)
    monkeypatch.setenv("FARM_DATA_DIR", str(tmp_path / "farm"))
    monkeypatch.delenv("FARM3D_DIR", raising=False)
    assert tool.main([str(source), "--check"]) == 0
    assert tool.main([str(tmp_path / "nothing"), "--check"]) == 1
    assert "index.html" in capsys.readouterr().err
    offline = tmp_path / "libs"
    offline.mkdir()
    for lib in tool.LIBRARIES:
        (offline / lib.name).write_bytes(lib.name.encode())
    assert tool.main([str(source), "--lib-dir", str(offline)]) == 0
    assert load_page(tmp_path / "farm" / "farm3d_page") is not None
    assert load_page() is not None, "伺服器用同一套設定找得到"
