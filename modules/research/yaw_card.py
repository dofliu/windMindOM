"""偏航卡：把上風的風機轉開幾度、讓尾流偏開，整座風場多發還是少發（WMOM-20270102-02）。

轉開的那一台自己會少發，下風的少吃一點尾流會多發；兩邊差不多大，所以結果很依賴尾流模型怎麼把尾流推開。四種設定一起算，只報
範圍；沒有和公布值或量測對過，標「教學用」。角度一律從上往下看、順時針為正（機艙轉向比風向大的方位），尾流往下風看的左邊移。

算法：同一份風、同一組機組，從逆時針 30° 到順時針 30° 每 5° 各算一次，和全部對準風的那一次比。
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Dict, List, Literal, Mapping, Optional, Sequence, Tuple

import numpy as np
from pydantic import BaseModel, Field

from modules.research import catalog, runner
from modules.research.card import (
    Card, Json, SteadyWind, Strict, Versions, check_row, farm_input, farm_result, layout_notes, models_of, note,
    require_both_engines, require_room, turbine_from, turbine_input, turbine_kw, wobble_notes)
from modules.research.catalog import CatalogError, TurbineType
from modules.research.flow import curve_power_kw, free_stream_kw, steady_flow

ANGLES_DEG: Tuple[float, ...] = tuple(float(a) for a in range(-30, 31, 5))
# 多發不到這個比例（%）就當成沒有用
WORTH_PCT = 0.05
# 誰在誰的尾流裡：下風 20 倍直徑以內，輪轂在 Jensen 的尾流寬度裡（每走 1 公尺，兩邊各寬 0.05 公尺）
REACH_D = 20.0
WAKE_SPREAD = 0.05
# 偏航時自己少發的指數：FLORIS 的慣用值（NREL 5 MW 的數值模擬）；量測與風洞報告過的從 1.4 到 3，也有更大的（Tamaro et al. 2024）
DEFAULT_EXPONENT = 1.88

# 檢查的上限（%）：轉 0.01° 的增益、往對的和錯的那一邊轉至少要差多少、自己少發多少和公式的差
TINY_LIMIT_PCT = 0.01
SIDE_LIMIT_PCT = 0.5
OWN_LIMIT_PCT = 0.1


class YawParams(Strict):
    """偏航卡要填的東西。"""

    farm_id: str = Field(max_length=80)
    turbine_id: Optional[str] = Field(default=None, max_length=80)  # None＝這座風場原本的機型
    wind: SteadyWind
    # front＝每一排最上風的（沒有別台在它上風）；all＝每一台下風還有別台的
    turned: Literal["front", "all"] = "front"
    power_exponent: float = Field(default=DEFAULT_EXPONENT, ge=1, le=5)


def _in_wake(positions: Sequence[Tuple[float, float]], direction_deg: float, diameter_m: float) -> Tuple[np.ndarray, np.ndarray]:
    """``[上風的][下風的]``：下風那台在不在它的尾流裡，和離尾流中心多遠（0＝正中央，1＝邊上）。"""
    points = np.array(positions, dtype=float)
    angle = math.radians(direction_deg)
    along = -(points @ np.array([math.sin(angle), math.cos(angle)]))  # 往下風的距離
    across = points @ np.array([math.cos(angle), -math.sin(angle)])
    down = along[None, :] - along[:, None]
    off = np.abs(across[None, :] - across[:, None]) / (diameter_m / 2.0 + WAKE_SPREAD * np.maximum(down, 0.0))
    return (down > 1e-6) & (down <= REACH_D * diameter_m) & (off < 1.0), off


def turned_turbines(positions: Sequence[Tuple[float, float]], direction_deg: float, diameter_m: float,
                    which: Literal["front", "all"]) -> List[int]:
    """要轉開的是哪幾台（從 0 起算）：下風有別台在它的尾流裡；``front`` 再加上自己不在別台的尾流裡。"""
    hits, _ = _in_wake(positions, direction_deg, diameter_m)
    chosen = hits.any(axis=1) & (~hits.any(axis=0) if which == "front" else True)
    return [int(i) for i in np.flatnonzero(chosen)]


@lru_cache(maxsize=64)
def row_direction(positions: Tuple[Tuple[float, float], ...], diameter_m: float) -> Optional[int]:
    """沿著整排吹的風向（度）：最多台正好站在別台的尾流中央。任何風向都沒有時是 None。

    反過來吹（差 180°）一樣多時取數字大的那一個（西半邊）。
    """
    best, found = 0.0, None
    for direction in range(360):
        hits, off = _in_wake(positions, direction, diameter_m)
        score = float(np.where(hits, 1.0 - off, 0.0).max(axis=0).sum())
        if score > 1e-6 and score >= best - 1e-9:
            best, found = max(best, score), direction
    return found


def resolve_yaw(params: BaseModel) -> Json:
    """偏航卡：填的東西 → 完整的輸入（含要轉哪幾台、算哪些角度）。"""
    assert isinstance(params, YawParams)
    farm = catalog.get_farm(params.farm_id)
    turbine_id = params.turbine_id or farm.turbine
    if turbine_id is None:
        raise CatalogError(f"「{farm.name_zh}」的機型沒有現成的曲線，請選一個機型")
    turbine = catalog.get_turbine(turbine_id)
    require_room(farm, turbine)
    speed = params.wind.speed_m_s
    slowest = speed * math.cos(math.radians(max(ANGLES_DEG))) ** (params.power_exponent / 3.0)
    if min(curve_power_kw(turbine, (speed, slowest))) <= 0.0:
        raise CatalogError("這個風速太靠近切入或切出風速：轉開的機組會整台不發電，比不出尾流偏開有沒有用。請換一個風速")
    turned = turned_turbines(farm.positions_m, params.wind.direction_deg, turbine.rotor_diameter_m, params.turned)
    if not turned:
        along = row_direction(farm.positions_m, turbine.rotor_diameter_m)
        raise CatalogError("這個風向沒有一台在別台的尾流裡，轉開了也沒有用。"
                           + (f"沿著整排吹的風向是 {along}°" if along is not None else "這座風場每個風向都是這樣"))
    notes = layout_notes([farm], turbine) + wobble_notes(params.wind) + [
        note("只算了這一個風向和風速。其他風向時，尾流大多本來就吹不到下風的機組，一整年平均下來的好處會小很多。",
             "This is one wind direction and speed only. In most other directions the wakes miss the next turbines anyway, "
             "so the gain over a whole year is much smaller."),
        note(f"轉開的那一台自己少發多少是假設的（cos 的 {params.power_exponent:g} 次方）：量測與風洞報告過的從 1.4 到 3 次方都有，"
             "次方越大少發越多。轉開之後機組的受力變化沒有算。",
             f"How much a turned turbine loses itself is an assumption (cosine to the power {params.power_exponent:g}): "
             "measurements and wind tunnels report 1.4 to 3, and a larger power means a larger loss. The change in loads "
             "is not computed."),
    ]
    models = [model.id for model in runner.available_models(runner.YAW_MODELS)]
    if params.turned == "all" and "floris_gauss" in models and len(models) > 1:
        notes.append(note(
            "全部轉開時，各種設定差得特別多：FLORIS 預設計入的偏航附加效應（甩出的渦流讓後面的尾流混合得更快、也跟著偏）會一台接一台"
            "加上去，試過的風場都算出比其他設定大很多的好處。沒有量測可以說哪一個對。",
            "With every turbine turned the settings differ most: the added yaw effects in the FLORIS default (the shed vortices "
            "mix and deflect the wakes behind) add up turbine after turbine, and in every farm tried so far its gain was much "
            "larger than the others. There are no measurements here to say which is right."))
    return {"farms": [farm_input(farm)], "turbine": turbine_input(turbine), "wind": params.wind.model_dump(),
            "yaw": {"angles_deg": list(ANGLES_DEG), "turned": turned, "which": params.turned,
                    "power_exponent": params.power_exponent},
            "models": models, "notes": notes}


def _solve_angles(turbine: TurbineType, exponent: float, wind: Mapping[str, object], positions: Sequence[Tuple[float, float]],
                  turned: Sequence[int], angles: Sequence[float], models: Sequence[str],
                  ) -> Tuple[Dict[Tuple[float, str], Dict[str, object]], Versions]:
    """每個（角度, 模型）一筆引擎的結果。"""
    flow = steady_flow(float(wind["direction_deg"]), float(wind["speed_m_s"]),  # type: ignore[arg-type]
                       float(wind["ti"]), float(wind["wobble_deg"]))  # type: ignore[arg-type]
    layouts = [runner.Layout(str(i), positions, [angle if j in turned else 0.0 for j in range(len(positions))])
               for i, angle in enumerate(angles)]
    answers, versions = runner.solve({**turbine.job(), "yaw_exponent": exponent}, flow.job(), layouts, models)
    return {(angles[int(str(a["layout"]))], str(a["model"])): a for a in answers}, versions


def best_angle(angles: Sequence[float], gains: Sequence[Sequence[float]]) -> Tuple[float, bool]:
    """先看哪個角度。

    Args:
        gains: 每個模型一列、每個角度一個增益（%）。

    Returns:
        （角度, 每個模型都說會多發）。每個模型都說會多發的角度裡，挑「最保守的模型也多發最多」的那一個；沒有這種角度時，挑平均
        最好的。一樣好的挑轉得少的。
    """
    table = np.array(gains, dtype=float)
    lowest = table.min(axis=0)
    agreed = bool(lowest.max() > WORTH_PCT)
    score = lowest if agreed else table.mean(axis=0)
    others = [i for i, angle in enumerate(angles) if angle != 0]
    best = max(others, key=lambda i: (round(float(score[i]), 6), -abs(angles[i])))
    return angles[best], agreed


def compute_yaw(inputs: Json) -> Tuple[Json, Versions]:
    """偏航卡：只看 ``inputs`` 算出結果。

    Returns:
        ``farms`` 是全部對準風的那一次（和尾流與排列卡同一種格式），加上 ``"yaw": {"angle_deg", "agreed", "models": [{"id",
        "gain_pct": [每個角度], "turned_change_pct": [...], "turbine_change_kw": [[每台]...]}]}``：整座風場、轉開的那幾台合計
        （和它們自己對準風時比）、每一台，各多發多少；負的是少發。
    """
    turbine = turbine_from(inputs["turbine"])  # type: ignore[arg-type]
    yaw: Mapping[str, object] = inputs["yaw"]  # type: ignore[assignment]
    wind: Mapping[str, object] = inputs["wind"]  # type: ignore[assignment]
    farm: Json = inputs["farms"][0]  # type: ignore[index]
    angles: List[float] = yaw["angles_deg"]  # type: ignore[assignment]
    turned: List[int] = yaw["turned"]  # type: ignore[assignment]
    models = models_of(inputs)
    flow = steady_flow(float(wind["direction_deg"]), float(wind["speed_m_s"]),  # type: ignore[arg-type]
                       float(wind["ti"]), float(wind["wobble_deg"]))  # type: ignore[arg-type]
    free_kw, free_by_direction = free_stream_kw(turbine, flow)
    if free_kw <= 0:
        raise CatalogError("這個風速下機組不發電，算不出多發還是少發")
    found, versions = _solve_angles(turbine, float(yaw["power_exponent"]), wind, farm["positions_m"],  # type: ignore[arg-type]
                                    turned, angles, models)
    rows: List[Json] = []
    for model in models:
        straight = turbine_kw(found[0.0, model])
        changes = np.array([turbine_kw(found[angle, model]) - straight for angle in angles])  # [角度, 機組]
        rows.append({"id": model, "gain_pct": (100.0 * changes.sum(axis=1) / straight.sum()).tolist(),
                     "turned_change_pct": (100.0 * changes[:, turned].sum(axis=1) / straight[turned].sum()).tolist(),
                     "turbine_change_kw": changes.tolist()})
    angle, agreed = best_angle(angles, [row["gain_pct"] for row in rows])  # type: ignore[misc]
    base = farm_result(farm["id"], [found[0.0, model] for model in models], flow, free_kw, free_by_direction)
    return {"yearly": False, "directions_deg": None, "farms": [base], "comparison": None,
            "yaw": {"angle_deg": angle, "agreed": agreed, "models": rows}}, versions


def check_yaw() -> Tuple[List[Json], Versions]:
    """偏航卡的檢查：幾乎沒轉時沒有增益、轉的方向對、自己少發的和公式一樣。兩個引擎都要裝好。"""
    require_both_engines()
    models = [model.id for model in runner.YAW_MODELS]
    turbine = catalog.get_turbine("iea_10mw")
    d = turbine.rotor_diameter_m
    wind: Dict[str, object] = {"direction_deg": 270.0, "speed_m_s": 9.0, "ti": 0.06, "wobble_deg": 3.0}

    def gains(positions: Sequence[Tuple[float, float]], angles: Sequence[float], turned: Sequence[int],
              blowing: Mapping[str, object] = wind) -> Tuple[Dict[float, List[float]], Versions]:
        """每個角度：每個模型的增益（%）。"""
        found, used = _solve_angles(turbine, DEFAULT_EXPONENT, blowing, positions, turned, (0.0, *angles), models)
        total = {key: float(turbine_kw(answer).sum()) for key, answer in found.items()}
        return {a: [100.0 * (total[a, m] / total[0.0, m] - 1.0) for m in models] for a in angles}, used

    # 幾乎沒轉：五台一排，全部偏 0.01°。有的程式在這裡就會算出百分之幾的增益，那是錯的
    row = [(5.0 * d * i, 0.0) for i in range(5)]
    tiny, versions = gains(row, (0.01,), range(5))

    # 方向：下風那一台偏在北邊半個直徑，西風。逆時針把尾流往南推開，要多發；順時針推到它身上，要少發
    side, _ = gains([(0.0, 0.0), (7.0 * d, 0.5 * d)], (-20.0, 20.0), (0,))
    wrong_way = max(*side[20.0], *(-gain for gain in side[-20.0]))

    # 自己少發：單獨一台偏 20°，風向不擺動，和公式比
    speed = float(wind["speed_m_s"])  # type: ignore[arg-type]
    expected = 100.0 * (curve_power_kw(turbine, (speed * math.cos(math.radians(20.0)) ** (DEFAULT_EXPONENT / 3.0),))[0]
                        / curve_power_kw(turbine, (speed,))[0] - 1.0)
    alone, _ = gains([(0.0, 0.0)], (-20.0, 20.0), (0,), {**wind, "wobble_deg": 0.0})
    return [
        check_row("tiny", "一排五台全部只偏 0.01°（等於沒偏）時，發電的差", "Power change when a row of five is turned by only 0.01°",
                  max(abs(gain) for gain in tiny[0.01]), TINY_LIMIT_PCT),
        check_row("side", "轉對邊要多發、轉錯邊要少發：最差的一個（負的才對，而且至少要差這麼多）",
                  "Turning the right way must gain and the wrong way must lose: the worst case (negative is right, by at least this much)",
                  wrong_way, -SIDE_LIMIT_PCT),
        check_row("own", "單獨一台偏 20°：自己少發的和公式的差", "One turbine alone turned by 20°: its own loss against the formula",
                  max(abs(gain - expected) for angle in alone.values() for gain in angle), OWN_LIMIT_PCT),
    ], versions


YAW_CARD = Card(
    id="yaw_steering", name_zh="偏航：把尾流推開", name_en="Yaw: steer the wakes away",
    question_zh="把上風的風機轉開幾度，讓尾流偏開，整座風場會多發還是少發？",
    question_en="Turn the upwind turbines a few degrees to push their wakes aside: does the whole farm gain or lose?",
    level="teaching",
    scope_zh="只用 IEA 10 MW、9 m/s 的小例子檢查程式沒有算錯：沒轉時沒有增益、尾流往對的那一邊移、自己少發的和公式一樣。尾流會被推開"
             "多遠，還沒有和公布值或量測比對過（公開的比對是 FarmConners，要先登記才拿得到資料），所以只能用來比較，不能當成會多發多少的"
             "依據。FLORIS 的預設設定在這張卡多算了風切（轉開的機組甩出的渦流靠它衰減），所以沒轉時的尾流損失會和「尾流與排列」卡差一點。",
    scope_en="only that the program is right, on small examples with the IEA 10 MW at 9 m/s: no gain when nothing is turned, "
             "wakes move to the correct side, and a turned turbine loses what the formula says. The FLORIS default includes "
             "wind shear on this card (it is what makes the shed vortices decay), so its wake loss with nothing turned "
             "differs slightly from the wake card. How far a wake is pushed aside has not been compared with published values "
             "or measurements (the public benchmark, FarmConners, needs registration), so use this to compare, not to promise "
             "a gain.",
    models=runner.YAW_MODELS, baseline=None, params=YawParams, resolve=resolve_yaw, compute=compute_yaw, check=check_yaw)
