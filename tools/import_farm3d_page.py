"""把 3D 頁整理進部署電腦的資料夾，windMindOM 的 3D 入口就打得開（WMOM-20261229-01，DEC-20261229-01）。

3D 頁是一個資料夾：``index.html`` 和它旁邊的資料檔（從 claude.ai 下載的那一份）。這支工具：

1. 只挑頁面用得到的檔案：``index.html``、公開的場址資料、周邊地理。有密碼的資料檔不碰、不複製。
2. 把頁面要從外網載的程式庫（three.js 等）下載到本機並核對 SHA-256——之後拔掉網路線也打得開。沒有外網的電腦
   先在別台下載好，用 ``--lib-dir`` 指定。
3. 對頁面做幾個小修改（清單見 ``PATCHES``）：流場模擬的一個小錯、讓轉速 / 葉片角 / 機艙方向可以用風場的值、
   工程車可以不搶鏡頭、原本的「運維模式」改叫「回放與關卡」。每個修改要剛好找到一處，找不到就停下來、什麼都不寫。
4. 寫進 ``FARM3D_DIR``（沒設是 ``<FARM_DATA_DIR>/farm3d_page``）。**不要放進 repo**——repo 是公開的。

原來的資料夾與 claude.ai 上的那一份都不會改。頁面更新之後再跑一次就好；伺服器不必重啟，瀏覽器重新整理就是新的。

範例：
  python tools/import_farm3d_page.py D:/下載/3D頁
  python tools/import_farm3d_page.py D:/下載/3D頁.zip --check     # 只檢查，不寫
"""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.request
import zipfile
import zlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
for _path in (str(REPO_ROOT), str(REPO_ROOT / "modules" / "monitoring")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from server.farm3d_page import MANIFEST_NAME, PAGE_NAME, manifest, page_dir  # noqa: E402

LIB_DIR = "lib"
MAX_FILE_BYTES = 64 * 1024 * 1024          # 頁面約 2 MB；超過這個大小多半是放錯檔案
MAX_PACK_BYTES = 256 * 1024 * 1024         # 場址資料解開之後的上限
MAX_TURBINES = 100                         # 同 server/input_checks.py 的 MAX_TURBINES


class ImportProblem(Exception):
    """這一頁不能匯入；訊息直接給使用者看。"""


@dataclass(frozen=True)
class Library:
    """頁面用到的外部程式庫。

    Attributes:
        name: 存在本機的檔名。
        url: 下載位置。
        sha256: 檔案內容的 SHA-256（對不上就不用）。
    """

    name: str
    url: str
    sha256: str


LIBRARIES: Tuple[Library, ...] = (
    Library("three.min.js", "https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js",
            "9274bbcec8d96168626c732b5d31c775aa8cfb7eaa0599bec0c175908a2c1ce2"),
    Library("GLTFLoader.js", "https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js",
            "5c15967ba830918a9caea6338712c994c354bccd4edc4569bde411c3ec06a3e6"),
    # 頁面原本用 0.18.5：那一版讀別人給的試算表有已知的安全問題，0.20.2 起修好，只在 SheetJS 自己的網站提供
    Library("xlsx.full.min.js", "https://cdn.sheetjs.com/xlsx-0.20.3/package/dist/xlsx.full.min.js",
            "cc015130aa8521e7f088f88898eba949ccdcbfb38df0bd129b44b7273c3a6f41"),
)


@dataclass(frozen=True)
class Patch:
    """對頁面的一個小修改：把 ``old`` 換成 ``new``。

    Attributes:
        name: 名稱（寫進 ``page.json``）。
        old: 原來的文字。
        new: 換成的文字；頁面裡已經是這一段（母本自己改好了）就不再改。
        every: True＝每一處都換（至少一處）；False＝要剛好一處。
    """

    name: str
    old: str
    new: str
    every: bool = False


# 需要密碼的項目（資料檔不帶過來，按了只會要密碼）不列在選單裡
_HIDDEN_ENTRIES = ('.rp-menu [data-rp="real"],.rp-menu [data-rp="lv"],.rp-menu [data-rp="gm"],'
                   '.rp-menu [data-rp="gmlv"],.rp-menu [data-rp="pcv"],.rp-menu [data-om],.rp-menu .rp-yr')

PATCHES: Tuple[Patch, ...] = (
    Patch("three.js 用本機的",
          '<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>',
          f'<style id="wmom-embed">{_HIDDEN_ENTRIES}{{display:none!important}}</style>\n'
          f'<script src="{LIB_DIR}/three.min.js"></script>'),
    Patch("模型載入程式用本機的",
          "https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js",
          f"{LIB_DIR}/GLTFLoader.js"),
    Patch("試算表程式庫用本機的、換成修好的版本",
          "const XSRC = ['https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js', "
          "'https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js'];",
          f"const XSRC = ['{LIB_DIR}/xlsx.full.min.js'];"),
    # 致動盤上的速度原本整個換成上游的值，偏航 0.01° 也會少掉盤面的作用；改成只加上修正量
    Patch("流場模擬：偏航很小時不再多出假的增益",
          "if(st.y>0.)v=mix(v,texture2D(uVel,vUv-vec2(0.,st.x*uU0*uDt/uL.y)).xy,st.y);",
          "if(st.y>0.)v+=st.y*(texture2D(uVel,vUv-vec2(0.,st.x*uU0*uDt/uL.y)).xy-texture2D(uVel,vUv).xy);"),
    Patch("轉速可以用風場的值",
          "const tgt = run ? (u < 3 ? .12 :",
          "const lv = D.LV && D.LV[zi]; const tgt = lv ? lv.rpm * 2 * PI / 60 : run ? (u < 3 ? .12 :"),
    Patch("葉片角可以用風場的值",
          "const pt = run && u < 25 ?",
          "const pt = lv ? clamp(lv.pitch, 0, 90) * DEG : run && u < 25 ?"),
    Patch("機艙方向可以用風場的值",
          "const tg = m.yawT != null && m.st === 'hold' ? m.yawT : th;",
          "const tg = m.yawT != null && m.st === 'hold' ? m.yawT : lv ? WAKE.theta(lv.head) : th;"),
    Patch("工程車可以不搶鏡頭",
          "async function van(t) {",
          "async function van(t, quiet) { return quiet ? vanIn(t, { follow: null }, () => 0, () => {}, () => {}) "
          ": vanIn(t, cam, flyCam, toast, ro); }\n    async function vanIn(t, cam, flyCam, toast, ro) {"),
    # 研究台的結果畫在風機上：機身與地面的光圈換成指定的顏色（光圈不閃、遠近都看得到），null＝恢復原狀
    Patch("風機可以依數字上色",
          "const hideZ = (w, h) => {",
          "const paint = (w, hex) => { const m = Lx.z[w - 1], wm = z72Geo().wm; if (!m) return; m.paint = hex; "
          "if (hex != null && !m.coat) m.coat = wm.clone(); if (m.coat) { m.coat.color.setHex(hex == null ? 0xffffff : hex); "
          "m.g.traverse(o => { if (o.material === (hex == null ? m.coat : wm)) o.material = hex == null ? wm : m.coat; }); } };\n"
          "    const hideZ = (w, h) => {"),
    Patch("上色的函式給外面用", "state, hideZ, hold, G0,", "state, paint, hideZ, hold, G0,"),
    Patch("上色的風機，地面的光圈用那個顏色",
          "const rc = RC[m.st], ro_ = m.ring; ro_.visible = !!rc && far > .02; if (ro_.visible) { "
          "ro_.material.color.setHex(rc); ro_.material.opacity = far * (.35 + .4 * pul); ro_.scale.setScalar(1 + far * 1.6); }",
          "const pc = m.paint, rc = pc != null ? pc : RC[m.st], ro_ = m.ring; ro_.visible = pc != null || (!!rc && far > .02); "
          "if (ro_.visible) { ro_.material.color.setHex(rc); ro_.material.opacity = pc != null ? 1 : far * (.35 + .4 * pul); "
          "ro_.scale.setScalar(1 + far * (pc != null ? 3 : 1.6)); }"),
    # 開場地圖播放中就換模式時，它換掉的繪圖函式沒有人換回來，之後一直畫地圖：記住原本的，取消時馬上換回
    Patch("中途離開開場地圖也會畫回風場",
          "const pr = POST.render, sz = new T3.Vector2();",
          "const pr = POST.own = POST.own || POST.render, sz = new T3.Vector2();"),
    Patch("取消開場地圖時換回風場的繪圖",
          "function cancel() { if (RUN.res) { RUN.skip = true; } }",
          "function cancel() { if (POST.own) POST.render = POST.own; if (RUN.res) { RUN.skip = true; } }"),
    Patch("「運維模式」改叫「回放與關卡」（運維是即時的那一個）", "運維模式", "回放與關卡", every=True),
    Patch("匯入的資料不標成真實資料（中文）", "真實資料回放", "資料回放", every=True),
)

# 前端的連接程式（frontend/components/farm3d/farm3dDriver.ts）用到的名字；頁面改名時在這裡就擋下來。
# 真的跑不跑得起來由瀏覽器的檢查與連接程式開機時的檢查確認
REQUIRED: Tuple[str, ...] = (
    "window.__rp = RP;", "window.__owf={", "id=\"boot\"", "id=\"rpMapSkip\"", "id=\"overlay\"", "id=\"app\"",
    "return { start, stop, tick, hud,", "LAND, WAKE, FLOW, WK,",
    "return { enter, exit, frame, van, crane, clear, state,", "'rpWake'", "theta, sdir, build3D,",
)

_FONT_LINK = re.compile(r'<link\b[^>]*href="https://fonts\.googleapis\.com/[^"]*"[^>]*>\s*')
_EXTERNAL = re.compile(r"https?://[^\s\"'`)<>]+")
# 頁面自己抓的資料檔：fetch('x') 與圖片的 i.src = 'x'
_FETCHED = re.compile(r"fetch\('([\w.-]+)'|\.src = '([\w.-]+\.(?:png|jpg|webp))'")
_IMAGES = frozenset({".png", ".jpg", ".webp"})


def sha256(data: bytes) -> str:
    """內容的 SHA-256（十六進位）。"""
    return hashlib.sha256(data).hexdigest()


def patch_page(html: str) -> Tuple[str, List[str]]:
    """套用所有修改。

    Args:
        html: 原來的頁面。

    Returns:
        ``(改好的頁面, 做了哪些修改)``；母本已經改好的不算在內。

    Raises:
        ImportProblem: 有修改找不到位置、頁面缺了連接程式要用的名字，或還有外網的網址。
    """
    html = html.replace("\r\n", "\n")
    problems: List[str] = []
    done: List[str] = []
    html, fonts = _FONT_LINK.subn("", html)
    if fonts:
        done.append("不載外網的字型（用電腦裡的字型）")
    for patch in PATCHES:
        found = html.count(patch.old)
        if patch.every and found:
            html = html.replace(patch.old, patch.new)
        elif found == 1 and patch.new not in html:
            html = html.replace(patch.old, patch.new)
        elif patch.new in html:
            continue   # 母本已經是改好的樣子
        else:
            problems.append(f"「{patch.name}」要改的那一段找到 {found} 處（要剛好 1 處）")
            continue
        done.append(patch.name)
    problems += [f"找不到連接程式要用的「{name}」" for name in REQUIRED if name not in html]
    outside = sorted({url for url in _EXTERNAL.findall(html) if "www.w3.org" not in url})
    if outside:
        problems.append("頁面還會連到外網：" + "、".join(outside[:5]))
    if problems:
        raise ImportProblem("這一版的 3D 頁和匯入工具對不上，沒有寫入任何檔案：\n  - " + "\n  - ".join(problems))
    return html, done


def open_site_pack(data: bytes) -> Optional[Dict[str, object]]:
    """讀公開的場址資料（gzip 的 JSON 再 base64）；不是這種格式（有密碼的資料檔也算）回 None。

    Args:
        data: 檔案內容。

    Returns:
        場址資料，或 None。
    """
    try:
        packed = base64.b64decode(data.strip(), validate=True)
    except (binascii.Error, ValueError):
        return None
    if packed[:2] != b"\x1f\x8b":
        return None
    try:
        text = zlib.decompressobj(wbits=31).decompress(packed, MAX_PACK_BYTES)
        pack = json.loads(text)
    except (zlib.error, ValueError):
        return None
    return pack if isinstance(pack, dict) and isinstance(pack.get("wt"), list) else None


def _is_plain_json(data: bytes) -> bool:
    """內容是不是看得懂的 JSON 物件或陣列。"""
    try:
        return isinstance(json.loads(data), (dict, list))
    except ValueError:
        return False


def site_positions(pack: Mapping[str, object]) -> List[Dict[str, float]]:
    """場址資料裡的機組座標。

    Args:
        pack: 場址資料。

    Returns:
        每一台的 ``lat``、``lon``，依資料裡的順序（第 1 台＝WT001）。

    Raises:
        ImportProblem: 沒有機組、台數太多，或座標不是合理的經緯度。
    """
    rows = pack.get("wt")
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_TURBINES:
        raise ImportProblem(f"場址資料的機組要 1–{MAX_TURBINES} 台")
    out: List[Dict[str, float]] = []
    for index, row in enumerate(rows, start=1):
        lat, lon = (row.get("lat"), row.get("lon")) if isinstance(row, dict) else (None, None)
        if (isinstance(lat, bool) or isinstance(lon, bool) or not isinstance(lat, (int, float))
                or not isinstance(lon, (int, float)) or not abs(lat) <= 90 or not abs(lon) <= 180):
            raise ImportProblem(f"場址資料第 {index} 台沒有可用的經緯度")
        out.append({"lat": float(lat), "lon": float(lon)})
    return out


def read_source(source: Path) -> Dict[str, bytes]:
    """讀 3D 頁的檔案（資料夾或 zip；只看 ``index.html`` 那一層，不解開到磁碟）。

    Args:
        source: 資料夾、``index.html`` 本身，或下載的 zip。

    Returns:
        檔名 → 內容。

    Raises:
        ImportProblem: 找不到 ``index.html``，或檔案太大。
    """
    files: Dict[str, bytes] = {}
    if source.is_file() and zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as archive:
            pages = [i for i in archive.infolist() if i.filename.rsplit("/", 1)[-1] == PAGE_NAME]
            if len(pages) != 1:
                raise ImportProblem(f"zip 裡要剛好有一個 {PAGE_NAME}（找到 {len(pages)} 個）")
            prefix = pages[0].filename[: -len(PAGE_NAME)]
            if any(info.flag_bits & 0x1 for info in archive.infolist()):
                raise ImportProblem("這個 zip 有密碼，請先解開再指定資料夾")
            for info in archive.infolist():
                name = info.filename[len(prefix):]
                if not info.filename.startswith(prefix) or not name or "/" in name or "\\" in name:
                    continue
                if info.file_size > MAX_FILE_BYTES:
                    raise ImportProblem(f"{name} 太大（{info.file_size // 1024 // 1024} MB）")
                files[name] = archive.read(info)
        return files
    folder = source if source.is_dir() else source.parent
    if not (folder / PAGE_NAME).is_file():
        raise ImportProblem(f"在 {source} 找不到 {PAGE_NAME}")
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.stat().st_size <= MAX_FILE_BYTES:
            files[path.name] = path.read_bytes()
    return files


def _download(url: str) -> bytes:
    """下載一個檔案（走系統的代理設定）。"""
    with urllib.request.urlopen(url, timeout=60) as response:  # noqa: S310  網址是上面寫死的 https
        return bytes(response.read(MAX_FILE_BYTES))


def fetch_libraries(lib_dir: Optional[Path], current: Path,
                    download: Callable[[str], bytes] = _download) -> Dict[str, bytes]:
    """拿到每個程式庫的內容：``--lib-dir``、上次匯入的那一份，都沒有才下載；SHA-256 一定要對。

    Args:
        lib_dir: 事先下載好的資料夾；None＝沒有。
        current: 目的地（上次匯入的程式庫在它的 ``lib/``）。
        download: 下載函式（測試用假的）。

    Returns:
        檔名 → 內容。

    Raises:
        ImportProblem: 拿不到，或內容和釘住的 SHA-256 不同。
    """
    out: Dict[str, bytes] = {}
    for lib in LIBRARIES:
        for folder in (lib_dir, current / LIB_DIR):
            path = folder / lib.name if folder is not None else None
            if path is not None and path.is_file() and sha256(path.read_bytes()) == lib.sha256:
                out[lib.name] = path.read_bytes()
                break
        else:
            try:
                data = download(lib.url)
            except OSError as exc:
                raise ImportProblem(f"下載不到 {lib.name}（{exc}）。沒有外網時，在別台電腦下載 {lib.url}，"
                                    f"放進一個資料夾再用 --lib-dir 指定") from exc
            if sha256(data) != lib.sha256:
                raise ImportProblem(f"{lib.name} 的內容和預期的不同（SHA-256 對不上），沒有使用")
            out[lib.name] = data
    return out


def collect(files: Mapping[str, bytes]) -> Tuple[Dict[str, bytes], str, List[Dict[str, float]], List[str]]:
    """挑出要用的檔案、改好頁面。

    Args:
        files: 3D 頁資料夾的檔案。

    Returns:
        ``(要寫的檔案, 場址資料的檔名, 機組座標, 做了哪些修改)``。

    Raises:
        ImportProblem: 頁面對不上，或沒有剛好一份公開的場址資料。
    """
    original = files[PAGE_NAME].decode("utf-8", errors="strict")
    html, changes = patch_page(original)
    wanted = {name for match in _FETCHED.finditer(original) for name in match.groups() if name}
    out: Dict[str, bytes] = {PAGE_NAME: html.encode("utf-8")}
    packs: Dict[str, Dict[str, object]] = {}
    for name in sorted(wanted & set(files)):
        suffix = Path(name).suffix.lower()
        if suffix == ".txt":
            pack = open_site_pack(files[name])
            if pack is None:
                continue   # 有密碼的資料檔：不碰
            packs[name] = pack
        elif suffix == ".json":
            if not _is_plain_json(files[name]):
                continue   # 看不懂內容的檔案一律不帶
        elif suffix not in _IMAGES:
            continue
        out[name] = files[name]
    if len(packs) != 1:
        raise ImportProblem(f"資料夾裡要剛好有一份公開的場址資料（找到 {len(packs)} 份）")
    name, pack = next(iter(packs.items()))
    return out, name, site_positions(pack), changes


def write_page(dest: Path, files: Mapping[str, bytes], info: Mapping[str, object]) -> None:
    """寫進目的地：先寫在旁邊的暫存資料夾，全部寫好才換上去（舊的那一份最後才拿掉）。

    Args:
        dest: 目的地資料夾。
        files: 相對路徑 → 內容。
        info: ``page.json`` 的內容。

    Raises:
        ImportProblem: 目的地是別的資料夾（有東西、但不是這支工具寫的），或在 repo 裡而且會被 git 收進去。
    """
    if dest.exists() and any(dest.iterdir()) and not (dest / MANIFEST_NAME).is_file():
        raise ImportProblem(f"{dest} 裡有別的東西，不是之前匯入的 3D 頁；請指定空的資料夾")
    dest.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{dest.name}-", dir=dest.parent))
    try:
        for name, data in files.items():
            path = staging / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        (staging / MANIFEST_NAME).write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        staging.chmod(0o755)   # mkdtemp 建的是 700：伺服器可能用另一個帳號跑
        if not dest.exists():
            os.replace(staging, dest)
            return
        holder = Path(tempfile.mkdtemp(prefix=f".{dest.name}-old-", dir=dest.parent))
        old = holder / "page"
        try:
            os.replace(dest, old)   # Windows 上伺服器正在送其中的檔案時會失敗；舊的還在原處
            try:
                os.replace(staging, dest)
            except OSError:
                os.replace(old, dest)   # 換不上去：把舊的放回來
                raise
        except OSError:
            if not old.exists():
                shutil.rmtree(holder, ignore_errors=True)
            raise
        shutil.rmtree(holder, ignore_errors=True)
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def tracked_by_git(dest: Path) -> bool:
    """目的地在這個 repo 裡、而且不在 ``.gitignore`` 忽略的範圍（會被不小心提交）。"""
    try:
        relative = dest.resolve().relative_to(REPO_ROOT)
    except ValueError:
        return False
    return relative.name != "farm3d_page"   # .gitignore 有 farm3d_page/


def run(source: Path, dest: Path, lib_dir: Optional[Path] = None, check_only: bool = False,
        download: Callable[[str], bytes] = _download) -> Dict[str, object]:
    """匯入 3D 頁。

    Args:
        source: 3D 頁的資料夾或 zip。
        dest: 目的地資料夾。
        lib_dir: 事先下載好的程式庫；None＝沒有。
        check_only: 只檢查這一頁能不能匯入，不下載、不寫。
        download: 下載函式（測試用假的）。

    Returns:
        ``page.json`` 的內容。

    Raises:
        ImportProblem: 不能匯入；這時什麼都沒有寫。
    """
    if not check_only and tracked_by_git(dest):
        raise ImportProblem(f"{dest} 在 repo 裡、會被提交上去；repo 是公開的，請放到 repo 外面")
    raw = read_source(source)
    files, pack_name, positions, changes = collect(raw)
    if not check_only:
        libs = fetch_libraries(lib_dir, dest, download)
        files.update({f"{LIB_DIR}/{name}": data for name, data in libs.items()})
    info = manifest(pack_name, positions, {name: sha256(data) for name, data in sorted(files.items())},
                    datetime.now(timezone.utc).isoformat(timespec="seconds"), sha256(raw[PAGE_NAME]), changes)
    if not check_only:
        write_page(dest, files, info)
    return info


def main(argv: Optional[Sequence[str]] = None) -> int:
    """命令列入口。

    Args:
        argv: 參數；None＝``sys.argv``。

    Returns:
        0＝成功，1＝不能匯入。
    """
    from run import _load_dotenv  # 和伺服器讀同一份 .env 的 FARM3D_DIR / FARM_DATA_DIR（已經設的環境變數優先）

    parser = argparse.ArgumentParser(
        description="把 3D 頁整理進部署電腦的資料夾（windMindOM 的 3D 入口用）。",
        epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=Path, help="3D 頁的資料夾（裡面有 index.html），或下載的 zip")
    parser.add_argument("--dest", type=Path, default=None, help="目的地（預設 FARM3D_DIR 或 <FARM_DATA_DIR>/farm3d_page）")
    parser.add_argument("--lib-dir", type=Path, default=None, help="事先下載好的程式庫（沒有外網的電腦）")
    parser.add_argument("--check", action="store_true", help="只檢查這一頁能不能匯入，不寫檔案")
    args = parser.parse_args(argv)
    _load_dotenv()
    dest = args.dest if args.dest is not None else page_dir()
    try:
        info = run(args.source, dest, args.lib_dir, args.check)
    except (ImportProblem, OSError, UnicodeDecodeError, zipfile.BadZipFile) as exc:
        print(f"沒有匯入：{exc}", file=sys.stderr)
        return 1
    files = info["files"]
    site = info["site"]
    assert isinstance(files, dict) and isinstance(site, dict)
    print(("檢查通過" if args.check else f"匯入完成：{dest}") + f"（{len(files)} 個檔案、場址 {len(site['positions'])} 台）")
    for name in info["changes"]:  # type: ignore[attr-defined]
        print(f"  - {name}")
    if not args.check:
        print("打開 windMindOM，登入後左邊選「3D 風場」。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
