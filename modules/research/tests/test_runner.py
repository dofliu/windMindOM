"""引擎在自己的環境裡跑：子行程的往來、沒裝、失敗、超時（WMOM-20270102-01）。"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Dict, List

import pytest

from modules.research import runner

WORKER = '''
import json, os, sys
if sys.argv[1] == "--version":
    print("warning on stdout")
    print(json.dumps({"fake": "%(version)s"}))
    sys.exit()
job = json.load(open(sys.argv[1], encoding="utf-8"))
if job["turbine"].get("slow"):
    import time
    time.sleep(30)
if job["turbine"].get("broken"):
    sys.exit("ValueError: 曲線不對")
json.dump({"versions": {"fake": "%(version)s"}, "results": [
    {"layout": l["id"], "model": m, "mean_kw": l.get("yaw_deg", l["x"]), "direction_kw": [os.environ["OMP_NUM_THREADS"]]}
    for l in job["layouts"] for m in job["models"]]}, open(sys.argv[2], "w"))
'''


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """兩個假的引擎環境，Python 就用現在這一個。"""
    if os.name == "nt":
        pytest.skip("用 shell script 當假的 Python")
    workers = tmp_path / "workers"
    workers.mkdir()
    for version, engine in enumerate(runner.ENGINES):
        folder = tmp_path / "home" / engine / "bin"
        folder.mkdir(parents=True)
        (folder / "python").write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
        (folder / "python").chmod(0o755)
        (tmp_path / "home" / engine / "pyvenv.cfg").write_text("")
        (workers / f"{engine}_worker.py").write_text(WORKER % {"version": version}, encoding="utf-8")
    monkeypatch.setattr(runner, "ENGINE_DIR", workers)
    monkeypatch.setenv("WMOM_RESEARCH_ENGINES", str(tmp_path / "home"))
    return tmp_path / "home"


LAYOUTS: "List[runner.Layout]" = [runner.Layout("0", [(1.0, 2.0), (3.0, 4.0)])]
ALL = [model.id for model in runner.MODELS]


def test_each_engine_gets_its_own_models(home: Path) -> None:
    results, versions = runner.solve({}, {}, LAYOUTS, ALL)
    assert sorted(str(row["model"]) for row in results) == sorted(ALL)
    assert all(row["mean_kw"] == [1.0, 3.0] and row["direction_kw"] == ["2"] for row in results)
    assert versions == {"pywake": {"fake": "0"}, "floris": {"fake": "1"}}
    assert set(runner.solve({}, {}, LAYOUTS, ["floris_gauss"])[1]) == {"floris"}


def test_yaw_angles_reach_the_engine(home: Path) -> None:
    layouts = [runner.Layout("0", [(1.0, 2.0), (3.0, 4.0)], [20.0, 0.0])]
    assert runner.solve({}, {}, layouts, ["floris_gauss"])[0][0]["mean_kw"] == [20.0, 0.0]


def test_versions_follow_a_reinstall(home: Path) -> None:
    assert runner.engine_versions("pywake") == {"fake": "0"}
    (runner.ENGINE_DIR / "pywake_worker.py").write_text(WORKER % {"version": "new"}, encoding="utf-8")
    os.utime(home / "pywake" / "pyvenv.cfg", (1, 1))  # 安裝工具裝完會改它的時間
    assert runner.engine_versions("pywake") == {"fake": "new"}


def test_half_installed_engine_does_not_block_the_other(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (runner.ENGINE_DIR / "floris_worker.py").write_text("import not_there", encoding="utf-8")
    with pytest.raises(runner.EngineError, match="floris 的環境不能用.*not_there"):
        runner.engine_versions("floris")
    assert runner.working_versions() == {"pywake": {"fake": "0"}}
    assert {model.engine for model in runner.available_models(runner.MODELS)} == {"pywake"}
    calls: "list[object]" = []
    monkeypatch.setattr(runner, "_run", lambda *args, **kwargs: calls.append(args))
    runner.working_versions()
    assert calls == []  # 壞掉的也記住：畫面每幾秒更新一次，不要每次都開一個行程


def test_missing_engine_says_how_to_install(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WMOM_RESEARCH_ENGINES", str(home / "elsewhere"))
    assert runner.engine_versions("pywake") is None and runner.available_models(runner.MODELS) == ()
    with pytest.raises(runner.EngineError, match="setup_research_engines"):
        runner.solve({}, {}, LAYOUTS, ALL)


@pytest.mark.parametrize("turbine, limit, message", [({"broken": True}, 30.0, "曲線不對"), ({"slow": True}, 0.5, "已停止")])
def test_failure_and_timeout_are_explained(home: Path, monkeypatch: pytest.MonkeyPatch, turbine: Dict[str, object],
                                           limit: float, message: str) -> None:
    monkeypatch.setattr(runner, "TIMEOUT_S", limit)
    with pytest.raises(runner.EngineError, match=message):
        runner.solve(turbine, {}, LAYOUTS, ["pywake_gauss"])


def test_fingerprint_ignores_line_endings_but_not_content(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("flow.py", "runner.py", "cards.py"):
        (tmp_path / name).write_bytes(b"a\nb\n")
    first = runner._fingerprint(tmp_path)
    (tmp_path / "flow.py").write_bytes(b"a\r\nb\r\n")
    assert runner._fingerprint(tmp_path) == first
    (tmp_path / "flow.py").write_bytes(b"a\nc\n")
    assert runner._fingerprint(tmp_path) != first
    # 正在跑的是載入時的程式：檔案之後改了，也不能把新的指紋記到舊程式的結果上
    monkeypatch.setattr(runner, "ENGINE_DIR", tmp_path / "engines")
    assert runner.code_fingerprint() == runner._LOADED
