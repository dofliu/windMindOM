"""偏航卡：轉哪幾台、結果的算法、檢查抓得到哪些錯（WMOM-20270102-02）。"""

from __future__ import annotations

import json
import math
from typing import Dict, List, Mapping, Sequence, Tuple

import numpy as np
import pytest
from pydantic import ValidationError

from modules.research import catalog, runner
from modules.research.cards import CARDS
from modules.research.catalog import CatalogError, RegistryFarm
from modules.research.flow import steady_flow
from modules.research.yaw_card import (
    DEFAULT_EXPONENT, YawParams, best_angle, check_yaw, compute_yaw, resolve_yaw, row_direction, turned_turbines)

WIND = {"kind": "steady", "direction_deg": 270, "speed_m_s": 9}
ROW = ((0.0, 0.0), (400.0, 0.0), (800.0, 0.0))


class ToyWake:
    """手算得出來的假引擎：西風；下風的損失隨「離尾流中心多遠」減少，上風轉 1° 尾流就移動 2 % 直徑。

    Attributes:
        side: 順時針把尾流往北推（1）；−1＝正負號弄反的引擎。
        own_loss: 轉開的自己會少發；False＝忘了算。
        fake_gain: 只要有轉就多發的比例（算法有錯的引擎）。
    """

    def __init__(self) -> None:
        self.side = 1.0
        self.own_loss = True
        self.fake_gain = 0.0
        self.turbines: List[Mapping[str, object]] = []

    def solve(self, turbine: Mapping[str, object], flow: Mapping[str, object], layouts: Sequence[runner.Layout],
              models: Sequence[str]) -> Tuple[List[Dict[str, object]], Dict[str, Mapping[str, str]]]:
        self.turbines.append(turbine)
        speed, d = float(flow["ws"][0]), float(turbine["rotor_diameter_m"])  # type: ignore[index,arg-type]
        out: List[Dict[str, object]] = []
        for layout in layouts:
            assert layout.yaw_deg is not None
            power = []
            for (x, y), yaw in zip(layout.positions_m, layout.yaw_deg):
                shift = [(y - v - self.side * 0.02 * a * d) / d for (u, v), a in zip(layout.positions_m, layout.yaw_deg) if u < x]
                deficit = max((0.2 * math.exp(-2.0 * s * s) for s in shift), default=0.0)
                own = math.cos(math.radians(yaw)) ** (float(turbine["yaw_exponent"]) / 3.0) if self.own_loss else 1.0  # type: ignore[arg-type]
                power.append(float(np.interp(speed * (1.0 - deficit) * own, turbine["wind_speed"], turbine["power_kw"]))  # type: ignore[call-overload]
                             * (1.0 + (self.fake_gain if yaw else 0.0)))
            out += [{"layout": layout.id, "model": model, "mean_kw": power, "direction_kw": [sum(power)]} for model in models]
        return out, {engine: {engine: "1.0"} for engine in runner.ENGINES}


@pytest.fixture
def toy(monkeypatch: pytest.MonkeyPatch) -> ToyWake:
    fake = ToyWake()
    monkeypatch.setattr(runner, "solve", fake.solve)
    monkeypatch.setattr(runner, "available_models", lambda models: tuple(models))
    return fake


def _resolve(**params: object) -> Dict[str, object]:
    return resolve_yaw(YawParams.model_validate({"farm_id": "farm:row", "wind": WIND, **params}))


def test_which_turbines_turn() -> None:
    assert turned_turbines(ROW, 270, 70.65, "front") == [0]
    assert turned_turbines(ROW, 270, 70.65, "all") == [0, 1]
    assert turned_turbines(ROW, 90, 70.65, "front") == [2]  # 東風：最東邊的在最前面
    assert turned_turbines(ROW, 0, 70.65, "all") == []  # 北風：沒有一台在別台的尾流裡
    assert turned_turbines(((0.0, 0.0), (1500.0, 0.0)), 270, 70.65, "front") == []  # 超過 20 倍直徑


def test_the_wind_along_the_rows_is_found() -> None:
    assert row_direction(ROW, 70.65) == 270
    slope = tuple((i * 400.0 * math.sin(math.radians(30)), i * 400.0 * math.cos(math.radians(30))) for i in range(4))
    assert row_direction(slope, 70.65) == 210
    assert row_direction(((0.0, 0.0), (5000.0, 0.0)), 70.65) is None


def test_best_angle_prefers_what_every_model_agrees_on() -> None:
    angles = [-20.0, -10.0, 0.0, 10.0, 20.0]
    # 第一個模型最喜歡 20°，但那裡第二個說會少發；兩個都說會多發的只有 10°
    assert best_angle(angles, [[-5, -2, 0, 3, 9], [-5, -2, 0, 1, -1]]) == (10.0, True)
    # 沒有都同意的：平均最好的，標成沒有共識
    assert best_angle(angles, [[-5, 4, 0, 3, 2], [-5, -1, 0, -2, -3]]) == (-10.0, False)
    # 對稱時挑轉得少的；多發不到 0.05 % 不算有用
    assert best_angle(angles, [[2, 2, 0, 1, 1]]) == (-10.0, True)
    assert best_angle(angles, [[-1, 0.01, 0, 0.04, -1]]) == (10.0, False)


def test_gain_own_loss_and_change_of_each_turbine(toy: ToyWake, row_farm: object) -> None:
    inputs = json.loads(json.dumps(_resolve()))  # 存進資料庫再讀出來
    assert inputs["yaw"]["turned"] == [0] and inputs["yaw"]["angles_deg"][0] == -30
    result, _ = compute_yaw(inputs)
    assert toy.turbines[0]["yaw_exponent"] == DEFAULT_EXPONENT
    yaw = result["yaw"]
    straight = result["farms"][0]["models"][0]  # type: ignore[index]
    assert straight["turbine_loss_pct"][0] == pytest.approx(0) and straight["turbine_loss_pct"][1] > 10
    row = yaw["models"][0]  # type: ignore[index]
    at = inputs["yaw"]["angles_deg"].index(20.0)
    change = row["turbine_change_kw"][at]
    assert change[0] < 0 < change[1]  # 轉開的少發、下風的多發
    total = straight["mean_mw"] * 1000
    assert row["gain_pct"][at] == pytest.approx(100 * sum(change) / total)
    free = result["farms"][0]["free_mw"] * 1000 / 3  # type: ignore[index]
    assert row["turned_change_pct"][at] == pytest.approx(100 * change[0] / free)
    still = inputs["yaw"]["angles_deg"].index(0.0)
    assert row["gain_pct"][still] == 0 and set(row["turbine_change_kw"][still]) == {0.0}
    assert yaw["angle_deg"] != 0  # type: ignore[index]


def test_notes_and_refusals(toy: ToyWake, row_farm: "list[RegistryFarm]") -> None:
    notes = " ".join(n["zh"] for n in _resolve(power_exponent=3)["notes"])  # type: ignore[attr-defined]
    assert "只能當示範" in notes and "這一個風向和風速" in notes and "cos 的 3 次方" in notes
    assert "一台接一台" not in notes
    assert "一台接一台" in " ".join(n["zh"] for n in _resolve(turned="all")["notes"])  # type: ignore[attr-defined]
    with pytest.raises(CatalogError, match="沿著整排吹的風向是 270°"):
        _resolve(wind={**WIND, "direction_deg": 0})
    row_farm[0] = RegistryFarm("row", "很散", ((0.0, 0.0), (5000.0, 0.0)), 2000.0, 70.65)
    with pytest.raises(CatalogError, match="每個風向都是這樣"):
        _resolve()


@pytest.mark.parametrize("speed, exponent, ok", [
    (4.0, 1.88, False),  # 正好是切入風速，轉開就不發電了
    (4.3, 1.88, False), (4.5, 1.88, True), (4.5, 5.0, False), (24.9, 1.88, True),
])
def test_refuses_speeds_where_a_turned_turbine_stops(toy: ToyWake, row_farm: object, speed: float, exponent: float,
                                                    ok: bool) -> None:
    def resolve() -> None:
        _resolve(turbine_id="iea_10mw", farm_id="iea740_regular", power_exponent=exponent,
                 wind={"kind": "steady", "direction_deg": 314, "speed_m_s": speed})

    if ok:
        resolve()
    else:
        with pytest.raises(CatalogError, match="太靠近切入或切出"):
            resolve()


def test_the_floris_note_only_when_floris_is_there(toy: ToyWake, row_farm: object, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "available_models", lambda models: tuple(m for m in models if m.engine == "pywake"))
    assert "FLORIS" not in " ".join(n["zh"] for n in _resolve(turned="all")["notes"])  # type: ignore[attr-defined]


@pytest.mark.parametrize("params", [
    {"farm_id": "hornsrev1", "wind": {"kind": "year", "wind_id": "borssele"}},
    {"farm_id": "hornsrev1", "wind": WIND, "turned": "some"},
    {"farm_id": "hornsrev1", "wind": WIND, "power_exponent": 0},
    {"farm_id": "hornsrev1"},
])
def test_rejects_bad_parameters(params: Dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        YawParams.model_validate(params)


def _checks() -> Dict[str, bool]:
    return {row["id"]: row["passed"] for row in check_yaw()[0]}  # type: ignore[misc]


def test_the_checks_catch_the_mistakes_they_are_for(toy: ToyWake) -> None:
    assert _checks() == {"tiny": True, "side": True, "own": True}
    toy.fake_gain = 0.03  # 幾乎沒轉就多發 3 %
    assert not _checks()["tiny"]
    toy.fake_gain = 0.0
    toy.side = -1.0  # 正負號弄反
    assert not _checks()["side"]
    toy.own_loss = False  # 轉開的自己沒有少發
    toy.side = 0.0  # 尾流也不動：整個忽略偏航的引擎
    assert _checks() == {"tiny": True, "side": False, "own": False}


def test_it_stays_a_teaching_card_without_a_baseline() -> None:
    card = CARDS["yaw_steering"]
    assert card.level == "teaching" and card.baseline is None
    assert "不能當成會多發多少的依據" in card.scope_zh


REAL = len(runner.available_models(runner.MODELS)) == len(runner.MODELS)


@pytest.mark.skipif(not REAL, reason="沒裝 PyWake / FLORIS（tools/setup_research_engines.py）")
def test_real_engines_pass_the_checks() -> None:
    """裝了引擎的電腦上：沒轉沒有增益、方向對、自己少發的和公式一樣。"""
    rows, _ = CARDS["yaw_steering"].check()
    assert {row["id"]: row["passed"] for row in rows} == dict.fromkeys(("tiny", "side", "own"), True), rows


@pytest.mark.skipif(not REAL, reason="沒裝 PyWake / FLORIS（tools/setup_research_engines.py）")
def test_every_model_still_turns_at_the_cut_in_speed(row_farm: "list[RegistryFarm]") -> None:
    """風速正好等於切入風速：風切的換算捨入到切入以下時，FLORIS 會整座風場不發電。"""
    turbine = catalog.get_turbine("iea_10mw")
    cut_in = next(v for v, kw in zip(turbine.wind_speed, turbine.power_kw) if kw > 0)
    flow = steady_flow(270.0, cut_in, 0.06, 0.0)
    layout = runner.Layout("one", [(0.0, 0.0)], [0.0])
    found, _ = runner.solve({**turbine.job(), "yaw_exponent": DEFAULT_EXPONENT}, flow.job(), [layout],
                            [model.id for model in runner.YAW_MODELS])
    assert all(answer["mean_kw"][0] > 0 for answer in found), found  # type: ignore[index]


@pytest.mark.skipif(not REAL, reason="沒裝 PyWake / FLORIS（tools/setup_research_engines.py）")
def test_vortices_of_turned_turbines_die_out(row_farm: "list[RegistryFarm]") -> None:
    """FLORIS 的渦流要會衰減：十台一排、全部偏 5°，計入附加效應的多發約 3 %；風切設成 0 時渦流不衰減，
    會算成 8.6 %。"""
    row_farm[0] = RegistryFarm("row", "長排", tuple((i * 560.0, 0.0) for i in range(10)), 2000.0, 70.65)
    result, _ = compute_yaw(_resolve(turbine_id="v80_2mw", turned="all", wind={**WIND, "ti": 0.07}))
    rows = {row["id"]: row["gain_pct"] for row in result["yaw"]["models"]}  # type: ignore[index]
    assert 1 < max(rows["floris_gauss"][5], rows["floris_gauss"][7]) < 5
