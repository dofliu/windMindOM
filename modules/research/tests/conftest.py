"""研究台測試共用：假的引擎（CI 沒裝真的），算法簡單、結果可以用手算。"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List, Mapping, Sequence, Tuple

import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
for folder in (PROJECT_ROOT, PROJECT_ROOT / "modules" / "monitoring"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from modules.research import catalog, runner  # noqa: E402

# 每個假模型：最西邊的那台沒有損失，其他每台的損失（比例）
LOSS = {"pywake_jensen": 0.10, "floris_jensen": 0.10, "pywake_gauss": 0.06, "floris_gauss": 0.07,
        "floris_gauss_plain": 0.08, "pywake_gauss_jimenez": 0.06, "pywake_gcl_hill": 0.05}


class FakeEngines:
    """記下收到的工作，回固定比例的損失；``loss`` 與 ``versions`` 可以改。"""

    def __init__(self) -> None:
        self.loss: Dict[str, float] = dict(LOSS)
        self.versions: Dict[str, Dict[str, str]] = {engine: {engine: "1.0"} for engine in runner.ENGINES}
        self.jobs: List[Sequence[runner.Layout]] = []

    def solve(self, turbine: Mapping[str, object], flow: Mapping[str, object], layouts: Sequence[runner.Layout],
              models: Sequence[str]) -> Tuple[List[Dict[str, object]], Dict[str, Mapping[str, str]]]:
        self.jobs.append(layouts)
        probability = np.array(flow["probability"])
        power = np.interp(flow["ws"], turbine["wind_speed"], turbine["power_kw"], left=0, right=0)  # type: ignore[call-overload]
        by_direction = probability @ power
        out: List[Dict[str, object]] = []
        for layout_id, positions, _ in layouts:
            west = min(x for x, _ in positions)
            for model in models:
                kept = np.array([1.0 if x == west else 1.0 - self.loss[model] for x, _ in positions])
                out.append({"layout": layout_id, "model": model, "mean_kw": (kept * by_direction.sum()).tolist(),
                            "direction_kw": (by_direction * kept.sum()).tolist()})
        return out, dict(self.versions)


@pytest.fixture
def engines(monkeypatch: pytest.MonkeyPatch) -> FakeEngines:
    """兩個引擎都「裝好」，用假的算。"""
    fake = FakeEngines()
    monkeypatch.setattr(runner, "solve", fake.solve)
    monkeypatch.setattr(runner, "available_models", lambda models: tuple(models))
    monkeypatch.setattr(runner, "engine_versions", lambda engine: fake.versions.get(engine))
    return fake


@pytest.fixture
def row_farm() -> "list[catalog.RegistryFarm]":
    """伺服器登錄裡的一座：三台 Z72，東西向一排、相距 400 公尺（編的座標）。"""
    farms = [catalog.RegistryFarm("row", "示範排", ((0.0, 0.0), (400.0, 0.0), (800.0, 0.0)), 2000.0, 70.65)]
    catalog.set_registry_farms(lambda: farms)
    yield farms
    catalog.set_registry_farms(None)
