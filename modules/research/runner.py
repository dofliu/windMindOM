"""在引擎自己的 Python 環境裡算尾流（子行程）。

引擎（PyWake、FLORIS）不裝進伺服器的環境：套件大、版本會互相打架。``tools/setup_research_engines.py`` 把它們各裝在
``WMOM_RESEARCH_ENGINES``（預設是專案資料夾的 ``.research_engines/``）底下一個環境；沒裝的引擎就不列它的模型。

給引擎的工作（JSON）::

    {"models": ["pywake_gauss"], "turbine": {...曲線...}, "flow": {"wd", "ws", "probability", "ti"},
     "layouts": [{"id": "a", "x": [...], "y": [...], "yaw_deg": [...]}]}

``yaw_deg`` 是每台機艙偏離風向幾度（從上往下看，順時針為正），沒有就是全部對準風；這時 ``turbine`` 要有 ``yaw_exponent``：
偏了 γ 的那一台，功率照風速乘上 cos(γ)^(指數 ÷ 3) 查曲線。兩個引擎自己的正負號是反過來的，由計算程式換。

引擎的回答::

    {"versions": {...}, "results": [{"layout", "model", "mean_kw": [每台], "direction_kw": [每個風向，全場]}]}

``direction_kw`` 已經乘上那個風向的機率，加起來就是全場的平均功率。
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple, Union

ROOT = Path(__file__).resolve().parents[2]
ENGINE_DIR = Path(__file__).resolve().parent / "engines"
ENGINES: Tuple[str, ...] = ("pywake", "floris")
TIMEOUT_S = 900.0


class Layout(NamedTuple):
    """一個要算的排列。"""

    id: str
    positions_m: Sequence[Tuple[float, float]]
    yaw_deg: Optional[Sequence[float]] = None  # 每台偏幾度，順時針為正；None＝全部對準風


@dataclass(frozen=True)
class WakeModel:
    """一個尾流模型。"""

    id: str
    engine: str
    name_zh: str
    name_en: str


# 第一個是基準：報一個數字時固定用它，因為只有這種設定有公布值可以對（IEA 740-10 參考風場），不是因為它最準；
# 其他的給範圍。兩種 Jensen 是同一種設定、兩個引擎；高斯模型的年尾流損失比 Jensen 小約三分之一到四分之一。
WAKE_MODELS: Tuple[WakeModel, ...] = (
    WakeModel("pywake_jensen", "pywake", "PyWake Jensen（公布值的設定）", "PyWake Jensen (published setting)"),
    WakeModel("floris_jensen", "floris", "FLORIS Jensen（同一種設定）", "FLORIS Jensen (same setting)"),
    WakeModel("pywake_gauss", "pywake", "PyWake 高斯（計入尾流增加的紊流）", "PyWake Gaussian (with added turbulence)"),
    WakeModel("floris_gauss", "floris", "FLORIS 高斯（引擎的預設）", "FLORIS Gaussian (engine default)"),
)
BASELINE_MODEL = WAKE_MODELS[0].id
# 算得出尾流偏開的設定；每一種怎麼把尾流推開都不一樣，差很多，所以只報範圍、沒有基準
YAW_MODELS: Tuple[WakeModel, ...] = (
    WAKE_MODELS[3],
    WakeModel("floris_gauss_plain", "floris", "FLORIS 高斯（不計偏航的附加效應）", "FLORIS Gaussian (no added yaw effects)"),
    WakeModel("pywake_gauss_jimenez", "pywake", "PyWake 高斯，Jiménez 偏轉", "PyWake Gaussian, Jiménez deflection"),
    WakeModel("pywake_gcl_hill", "pywake", "PyWake GCL，Hill 渦環偏轉", "PyWake GCL, Hill vortex deflection"),
)
MODELS: Tuple[WakeModel, ...] = tuple(dict.fromkeys(WAKE_MODELS + YAW_MODELS))


class EngineError(RuntimeError):
    """引擎沒裝、跑不起來或跑太久；訊息是給使用者看的。"""


def engines_home() -> Path:
    """引擎環境的資料夾。"""
    custom = os.environ.get("WMOM_RESEARCH_ENGINES", "").strip()
    return Path(custom).expanduser() if custom else ROOT / ".research_engines"


def engine_python(engine: str) -> Optional[Path]:
    """這個引擎環境的 Python；沒裝是 None。"""
    home = engines_home() / engine
    for path in (home / "Scripts" / "python.exe", home / "bin" / "python"):
        if path.exists():
            return path
    return None


def _run(python: Path, engine: str, args: Sequence[str], timeout: float) -> "subprocess.CompletedProcess[str]":
    """跑引擎的程式；優先權比伺服器低，運算函式庫的執行緒有上限（同一台電腦上還有即時風場）。"""
    env = {**os.environ, "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2", "MKL_NUM_THREADS": "2"}
    flags = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    # -I 不看 PYTHONIOENCODING，所以用 -X utf8：中文版 Windows 的錯誤訊息才不會變亂碼
    command = [str(python), "-I", "-X", "utf8", str(ENGINE_DIR / f"{engine}_worker.py"), *args]
    try:
        return subprocess.run(command, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=timeout, creationflags=flags)
    except subprocess.TimeoutExpired:
        raise EngineError(f"{engine} 跑超過 {timeout:.0f} 秒，已停止；風場小一點或風向分粗一點再試") from None
    except OSError as exc:
        raise EngineError(f"{engine} 跑不起來：{exc}") from exc


def _reason(done: "subprocess.CompletedProcess[str]") -> str:
    lines = [line for line in done.stderr.strip().splitlines() if line.strip()]
    return lines[-1][:300] if lines else f"結束代碼 {done.returncode}"


@lru_cache(maxsize=16)
def _ask_versions(engine: str, python: Path, _changed: float) -> Union[Mapping[str, str], str]:
    """問一個引擎環境的版本；跑不起來時回原因（也記住，不要每次更新畫面都再試一次）。"""
    try:
        done = _run(python, engine, ["--version"], timeout=120)
        return json.loads(done.stdout.strip().splitlines()[-1]) if done.returncode == 0 else _reason(done)
    except (EngineError, ValueError, IndexError) as exc:
        return str(exc)


def engine_versions(engine: str) -> Optional[Mapping[str, str]]:
    """引擎與它用到的套件的版本；沒裝是 None。

    Raises:
        EngineError: 環境在，但跑不起來。
    """
    python = engine_python(engine)
    if python is None:
        return None
    marker = engines_home() / engine / "pyvenv.cfg"  # 安裝工具裝完會改它的時間
    answer = _ask_versions(engine, python, marker.stat().st_mtime if marker.exists() else 0.0)
    if isinstance(answer, str):
        raise EngineError(f"{engine} 的環境不能用：{answer}")
    return answer


def working_versions() -> Dict[str, Mapping[str, str]]:
    """跑得起來的引擎與版本；沒裝、或裝到一半的不列。"""
    found: Dict[str, Mapping[str, str]] = {}
    for engine in ENGINES:
        try:
            versions = engine_versions(engine)
        except EngineError:
            continue
        if versions is not None:
            found[engine] = versions
    return found


def available_models(models: Sequence[WakeModel]) -> Tuple[WakeModel, ...]:
    """``models`` 裡引擎跑得起來的，順序不變。"""
    working = working_versions()
    return tuple(model for model in models if model.engine in working)


def _fingerprint(base: Path) -> str:
    files = [*(base / "engines").glob("*_worker.py"), base / "flow.py", base / "runner.py", *base.glob("card*.py"),
             *base.glob("*_card.py"), *(base / "data").rglob("*.json")]
    digest = hashlib.sha256()
    for path in sorted(files):
        digest.update(path.relative_to(base).as_posix().encode())
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))  # Windows 取出時換行會變
    return digest.hexdigest()[:16]


# 程式載入時算一次：更新了檔案、但伺服器還沒重新啟動時，正在跑的是舊的程式，要記舊的指紋
_LOADED = _fingerprint(ENGINE_DIR.parent)


def code_fingerprint() -> str:
    """會影響結果的程式與資料的指紋；改了就要重跑檢查。"""
    return _LOADED


def solve(turbine: Mapping[str, object], flow: Mapping[str, object], layouts: Sequence[Layout],
          models: Sequence[str]) -> Tuple[List[Dict[str, object]], Dict[str, Mapping[str, str]]]:
    """把排列交給每個模型算。

    Args:
        turbine: ``TurbineType.job()``。
        flow: ``Flow.job()``。
        layouts: 每個排列的座標與每台的偏航角；id 不可以重複。
        models: 模型 id；每個的引擎都要裝好。

    Returns:
        每個（排列, 模型）一筆結果，和各引擎的版本。

    Raises:
        EngineError: 引擎沒裝、跑不起來或跑太久。
    """
    wanted = {engine: [m.id for m in MODELS if m.engine == engine and m.id in models] for engine in ENGINES}
    used = [engine for engine in ENGINES if wanted[engine]]
    shapes = [{"id": layout.id, "x": [p[0] for p in layout.positions_m], "y": [p[1] for p in layout.positions_m],
               **({} if layout.yaw_deg is None else {"yaw_deg": list(layout.yaw_deg)})} for layout in layouts]
    with ThreadPoolExecutor(max_workers=len(ENGINES)) as pool:  # 兩個引擎各在自己的行程裡，同時跑
        answers = list(pool.map(
            lambda engine: _solve_with(engine, {"models": wanted[engine], "turbine": turbine, "flow": flow,
                                                "layouts": shapes}), used))
    results = [row for answer in answers for row in answer["results"]]  # type: ignore[attr-defined]
    return results, {engine: answer["versions"] for engine, answer in zip(used, answers)}  # type: ignore[misc]


def _solve_with(engine: str, job: Mapping[str, object]) -> Dict[str, object]:
    """把工作交給一個引擎，等它算完。"""
    python = engine_python(engine)
    if python is None:
        raise EngineError(f"還沒安裝 {engine}：在專案資料夾執行 python tools/setup_research_engines.py")
    with tempfile.TemporaryDirectory(prefix="wmom_research_") as folder:
        job_path, out_path = Path(folder) / "job.json", Path(folder) / "out.json"
        job_path.write_text(json.dumps(job), encoding="utf-8")
        done = _run(python, engine, [str(job_path), str(out_path)], timeout=TIMEOUT_S)
        if done.returncode != 0 or not out_path.exists():
            print(f"[research] {engine} 失敗：\n{done.stderr[-4000:]}", file=sys.stderr)
            raise EngineError(f"{engine} 計算失敗：{_reason(done)}")
        return json.loads(out_path.read_text(encoding="utf-8"))
