"""題目卡：要填什麼、怎麼算、怎麼檢查。

一張卡要過兩關才標「可以做」：

1. 比較的兩組條件相同（或只差一點點）時，差異要接近 0；
2. 有公布值的例子算得出來，而且和第二個引擎逐台比對得上。

檢查的結果跟著程式指紋與引擎版本走（``service``）：換了任何一個都要重新檢查，沒過就不標「可以做」。

``resolve`` 把使用者填的變成完整的輸入（座標、整條曲線、風的統計都抄一份進去），``compute`` 只看這份輸入——之後參考資料或
風場座標改了，舊的紀錄照樣重跑得出同一個結果。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Dict, List, Literal, Mapping, Optional, Sequence, Tuple, Union

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from modules.research import catalog, runner
from modules.research.catalog import CatalogError, ResearchFarm, Source, TurbineType, WindResource
from modules.research.flow import HOURS_PER_YEAR, Flow, free_stream_kw, steady_flow, yearly_flow

# 相鄰機組的間距（轉子直徑的倍數）：小於前者不算，小於後者提醒
MIN_SPACING_D = 1.5
NEAR_SPACING_D = 3.0
# 風的資料和輪轂的高度差超過幾公尺就提醒
HEIGHT_GAP_M = 10.0

# 第二關：和公布值的差、兩個引擎逐台的差（%）；第一關：一台移動 1 公分時的差（%）
PUBLISHED_LIMIT_PCT = 0.5
ENGINE_LIMIT_PCT = 1.0
SAME_LIMIT_PCT = 0.001

Json = Dict[str, object]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class YearWind(_Strict):
    """一整年的風：選一份風的統計。"""

    kind: Literal["year"] = "year"
    wind_id: str = Field(max_length=80)
    # 每幾度算一個風向：5 比較快，2 比較細
    step_deg: Literal[5, 2] = 5


class SteadyWind(_Strict):
    """一種風。"""

    kind: Literal["steady"]
    direction_deg: float = Field(ge=0, le=360)
    speed_m_s: float = Field(ge=4, le=25)
    ti: float = Field(default=0.1, ge=0.02, le=0.3)
    wobble_deg: float = Field(default=3.0, ge=0, le=10)


class WakeParams(_Strict):
    """尾流與排列卡要填的東西。"""

    farm_ids: List[str] = Field(min_length=1, max_length=2)
    turbine_id: Optional[str] = Field(default=None, max_length=80)  # None＝第一座風場原本的機型
    wind: Union[YearWind, SteadyWind] = Field(discriminator="kind")


@dataclass(frozen=True)
class Card:
    """一張題目卡。

    Attributes:
        level: 過了兩關之後標什麼——``ready`` 可以做，``teaching`` 教學用（只能比較，不能當結論）。
    """

    id: str
    name_zh: str
    name_en: str
    question_zh: str
    question_en: str
    level: Literal["ready", "teaching"]
    params: type
    resolve: Callable[[BaseModel], Json]
    compute: Callable[[Json], Tuple[Json, Dict[str, Mapping[str, str]]]]
    check: Callable[[], Tuple[List[Json], Dict[str, Mapping[str, str]]]]


# ── 尾流與排列 ─────────────────────────────────────────────────────────────


def _nearest_spacing(positions: Sequence[Tuple[float, float]]) -> float:
    """最近的兩台相距幾公尺；只有一台是無限大。"""
    points = np.array(positions, dtype=float)
    if len(points) < 2:
        return math.inf
    gaps = np.hypot(*(points[:, None, :] - points[None, :, :]).transpose(2, 0, 1))
    np.fill_diagonal(gaps, np.inf)
    return float(gaps.min())


def _note(zh: str, en: str) -> Json:
    return {"zh": zh, "en": en}


def _wake_notes(farms: Sequence[ResearchFarm], turbine: TurbineType, params: WakeParams) -> List[Json]:
    """解讀結果之前要知道的事。"""
    notes: List[Json] = []
    if not turbine.citable:
        notes.append(_note("機型的功率與推力曲線沒有公開的出處，結果只能當示範，不能引用。",
                           "The turbine curves have no public source: a demonstration only, not citable."))
    for farm in farms:
        ratio = _nearest_spacing(farm.positions_m) / turbine.rotor_diameter_m
        if ratio < NEAR_SPACING_D:
            notes.append(_note(f"{farm.name_zh}：最近的兩台只隔 {ratio:.1f} 倍轉子直徑，尾流模型在這麼近的地方不準。",
                               f"{farm.name_en}: the closest pair is {ratio:.1f} rotor diameters apart; "
                               "wake models are not reliable that close."))
        if farm.turbine is not None and farm.turbine != turbine.id:
            notes.append(_note(f"{farm.name_zh}：換成了不是它原本的機型。",
                               f"{farm.name_en}: not its own turbine type."))
        if params.wind.kind == "year" and farm.wind != params.wind.wind_id:
            notes.append(_note(f"{farm.name_zh}：用的不是當地的風，年發電量只能用來比較。",
                               f"{farm.name_en}: this is not the local wind; use the yearly energy for comparison only."))
    if params.wind.kind == "steady" and params.wind.wobble_deg == 0:
        notes.append(_note("風向完全不擺動：風向差幾度，結果就可能差很多，偏高或偏低都有可能。要看平均的情形，把擺動設成 3–5°。",
                           "The wind direction does not move at all: a few degrees either way can change the result a lot, "
                           "up or down. For a typical average, set the wobble to 3–5°."))
    if params.wind.kind == "year":
        height = catalog.get_wind(params.wind.wind_id).reference_height_m
        if abs(height - turbine.hub_height_m) > HEIGHT_GAP_M:
            notes.append(_note(
                f"風的資料是 {height:.0f} 公尺高的，這個機型的輪轂在 {turbine.hub_height_m:.0f} 公尺，沒有換算：越高風越大，"
                f"年發電量會偏{'高' if height > turbine.hub_height_m else '低'}。",
                f"The wind data are for {height:.0f} m and this turbine's hub is at {turbine.hub_height_m:.0f} m; no "
                f"conversion is made, so the yearly energy is too {'high' if height > turbine.hub_height_m else 'low'}."))
    return notes


def _farm_input(farm: ResearchFarm) -> Json:
    return {"id": farm.id, "name_zh": farm.name_zh, "name_en": farm.name_en, "source": farm.source.as_dict(),
            "positions_m": [list(p) for p in farm.positions_m], "published_net_aep_gwh": farm.published_net_aep_gwh}


def resolve_wake(params: BaseModel) -> Json:
    """尾流與排列卡：填的東西 → 完整的輸入。"""
    assert isinstance(params, WakeParams)
    farms = [catalog.get_farm(farm_id) for farm_id in params.farm_ids]
    turbine_id = params.turbine_id or farms[0].turbine
    if turbine_id is None:
        raise CatalogError(f"「{farms[0].name_zh}」的機型沒有現成的曲線，請選一個機型")
    turbine = catalog.get_turbine(turbine_id)
    for farm in farms:
        gap = _nearest_spacing(farm.positions_m)
        if gap < MIN_SPACING_D * turbine.rotor_diameter_m:
            raise CatalogError(f"「{farm.name_zh}」最近的兩台只隔 {gap:.0f} 公尺，放不下轉子直徑 "
                               f"{turbine.rotor_diameter_m:.0f} 公尺的機型")
    wind: Json = params.wind.model_dump()
    if params.wind.kind == "year":
        resource = catalog.get_wind(params.wind.wind_id)
        wind.update(name_zh=resource.name_zh, name_en=resource.name_en, source=resource.source.as_dict(),
                    reference_height_m=resource.reference_height_m, sector_probability=list(resource.sector_probability), weibull_a=list(resource.weibull_a),
                    weibull_k=list(resource.weibull_k), ti_wind_speed=list(resource.ti_wind_speed),
                    ti=list(resource.ti))
    models = [model.id for model in runner.available_models()]
    return {"farms": [_farm_input(farm) for farm in farms],
            "turbine": {**turbine.job(), "id": turbine.id, "name_zh": turbine.name_zh, "name_en": turbine.name_en,
                        "rated_kw": turbine.rated_kw, "citable": turbine.citable, "source": turbine.source.as_dict()},
            "wind": wind, "models": models, "notes": _wake_notes(farms, turbine, params)}


def _flow_of(wind: Mapping[str, object]) -> Flow:
    if wind["kind"] == "steady":
        return steady_flow(float(wind["direction_deg"]), float(wind["speed_m_s"]),  # type: ignore[arg-type]
                           float(wind["ti"]), float(wind["wobble_deg"]))  # type: ignore[arg-type]
    resource = WindResource(id="", name_zh="", name_en="", source=Source("", None, None), reference_height_m=0.0, **{
        key: tuple(wind[key])  # type: ignore[arg-type]
        for key in ("sector_probability", "weibull_a", "weibull_k", "ti_wind_speed", "ti")})
    return yearly_flow(resource, float(wind["step_deg"]))  # type: ignore[arg-type]


def _turbine_of(raw: Mapping[str, object]) -> TurbineType:
    return TurbineType(id=str(raw["id"]), name_zh="", name_en="", rated_kw=float(raw["rated_kw"]),  # type: ignore[arg-type]
                       rotor_diameter_m=float(raw["rotor_diameter_m"]), hub_height_m=float(raw["hub_height_m"]),  # type: ignore[arg-type]
                       citable=False, source=Source("", None, None), wind_speed=tuple(raw["wind_speed"]),  # type: ignore[arg-type]
                       power_kw=tuple(raw["power_kw"]), ct=tuple(raw["ct"]))  # type: ignore[arg-type]


def compute_wake(inputs: Json) -> Tuple[Json, Dict[str, Mapping[str, str]]]:
    """尾流與排列卡：只看 ``inputs`` 算出結果。

    Returns:
        ``{"yearly", "directions_deg", "farms": [{"id", "turbines", "free_mw", "free_gwh", "models": [{"id", "mean_mw",
        "gwh", "loss_pct", "turbine_loss_pct": [...], "direction_loss_pct": [...]}]}], "comparison"}`` 與引擎版本。
        只有一種風時沒有 ``gwh`` 與 ``direction_loss_pct``；只有一座風場時 ``comparison`` 是 None。
    """
    turbine, flow = _turbine_of(inputs["turbine"]), _flow_of(inputs["wind"])  # type: ignore[arg-type]
    farms: List[Json] = inputs["farms"]  # type: ignore[assignment]
    models: List[str] = inputs["models"]  # type: ignore[assignment]
    if not models:
        raise runner.EngineError("還沒安裝尾流引擎：在專案資料夾執行 python tools/setup_research_engines.py")
    # 兩座選到同一座時也各算一次：那就是「條件相同、差異要是 0」的檢查
    layouts = [(str(index), farm["positions_m"]) for index, farm in enumerate(farms)]
    answers, versions = runner.solve(turbine.job(), flow.job(), layouts, models)  # type: ignore[arg-type]
    found = {(answer["layout"], answer["model"]): answer for answer in answers}
    free_kw, free_by_direction = free_stream_kw(turbine, flow)
    if free_kw <= 0:
        raise CatalogError("這個風速下機組不發電，算不出尾流損失")
    out: List[Json] = []
    for index, farm in enumerate(farms):
        count = len(farm["positions_m"])  # type: ignore[arg-type]
        rows: List[Json] = []
        for model in models:
            answer = found[str(index), model]
            mean = np.array(answer["mean_kw"], dtype=float)
            if not np.isfinite(mean).all():
                raise runner.EngineError(f"{model} 算出來的不是數字，這次的結果不能用")
            row: Json = {"id": model, "mean_mw": float(mean.sum()) / 1000.0,
                         "loss_pct": 100.0 * (1.0 - float(mean.mean()) / free_kw),
                         "turbine_loss_pct": (100.0 * (1.0 - mean / free_kw)).tolist()}
            if flow.yearly:
                row["gwh"] = float(mean.sum()) * HOURS_PER_YEAR / 1e6
                row["direction_loss_pct"] = [100.0 * (1.0 - got / (free * count)) if free > 0 else 0.0
                                             for got, free in zip(answer["direction_kw"], free_by_direction)]  # type: ignore[call-overload]
            rows.append(row)
        entry: Json = {"id": farm["id"], "turbines": count, "free_mw": free_kw * count / 1000.0, "models": rows}
        if flow.yearly:
            entry["free_gwh"] = free_kw * count * HOURS_PER_YEAR / 1e6
        out.append(entry)
    comparison: Optional[Json] = None
    if len(out) == 2:
        first, second = out
        # 台數可能不同，所以比「平均每台」
        gains = {a["id"]: 100.0 * ((b["mean_mw"] / second["turbines"]) / (a["mean_mw"] / first["turbines"]) - 1.0)
                 for a, b in zip(first["models"], second["models"])}  # type: ignore[call-overload]
        comparison = {"gain_pct": gains}
    return {"yearly": flow.yearly, "directions_deg": list(flow.wd) if flow.yearly else None, "farms": out,
            "comparison": comparison}, versions


def _inputs_for_check(farms: Sequence[Json], turbine_id: str, step_deg: Literal[5, 2], models: Sequence[str]) -> Json:
    """檢查用的輸入：借用第一座參考風場的風，換掉座標與模型。"""
    base = resolve_wake(WakeParams(farm_ids=["iea740_regular"], turbine_id=turbine_id,
                                   wind=YearWind(wind_id="borssele", step_deg=step_deg)))
    return {**base, "farms": list(farms), "models": list(models)}


def _result(check_id: str, zh: str, en: str, worst: float, limit: float) -> Json:
    return {"id": check_id, "name_zh": zh, "name_en": en, "worst_pct": worst, "limit_pct": limit,
            "passed": bool(worst <= limit)}  # 不是數字（NaN）時是 False


def check_wake() -> Tuple[List[Json], Dict[str, Mapping[str, str]]]:
    """尾流與排列卡的兩關。兩個引擎都要裝好。"""
    models = [model.id for model in runner.MODELS]
    missing = {model.engine for model in runner.MODELS} - {model.engine for model in runner.available_models()}
    if missing:
        raise runner.EngineError(f"兩個引擎都裝好才能檢查，還缺 {'、'.join(sorted(missing))}："
                                 "在專案資料夾執行 python tools/setup_research_engines.py")
    regular, irregular = (catalog.get_farm(i) for i in ("iea740_regular", "iea740_irregular"))

    # 第一關：九台的小風場，和其中一台移動 1 公分的同一座比
    nine = [list(regular.positions_m[i]) for i in range(9)]
    moved = [[nine[0][0] + 0.01, nine[0][1]], *nine[1:]]
    small: List[Json] = [{"id": name, "positions_m": positions} for name, positions in (("a", nine), ("b", moved))]
    same, _ = compute_wake(_inputs_for_check(small, "iea_10mw", 5, models))
    gains: Mapping[str, float] = same["comparison"]["gain_pct"]  # type: ignore[index]

    # 一台單獨的機組不該有尾流損失：同時檢查引擎讀到的功率曲線和我們的一樣
    alone, _ = compute_wake(_inputs_for_check([{"id": "one", "positions_m": [[0.0, 0.0]]}], "iea_10mw", 5, models))
    alone_loss = max(abs(row["loss_pct"]) for row in alone["farms"][0]["models"])  # type: ignore[index]

    # 第二關：公布值，和兩個引擎逐台比（同一種設定）
    pair = ["pywake_jensen", "floris_jensen"]
    public, versions = compute_wake(_inputs_for_check([_farm_input(regular), _farm_input(irregular)], "iea_10mw", 2, pair))
    published = 0.0
    engines = 0.0
    for farm, answer in zip((regular, irregular), public["farms"]):  # type: ignore[call-overload]
        assert farm.published_net_aep_gwh is not None
        for row in answer["models"]:
            published = max(published, abs(100.0 * (row["gwh"] / farm.published_net_aep_gwh - 1.0)))
        kept = [100.0 - np.array(row["turbine_loss_pct"]) for row in answer["models"]]
        engines = max(engines, float(np.abs(100.0 * (kept[0] / kept[1] - 1.0)).max()))
    return [
        _result("same", "排列幾乎相同時（一台移動 1 公分），年發電量的差", "Yearly energy when one turbine moves by 1 cm",
                max(abs(v) for v in gains.values()), SAME_LIMIT_PCT),
        _result("alone", "只有一台時的尾流損失", "Wake loss of a single turbine", alone_loss, SAME_LIMIT_PCT),
        _result("published", "IEA 740-10 參考風場兩種排列，年發電量和公布值的差",
                "IEA 740-10 plant, both layouts: yearly energy against the published value", published, PUBLISHED_LIMIT_PCT),
        _result("engines", "同一種設定，兩個引擎逐台比的最大差", "Same setting, two engines: largest difference of any turbine",
                engines, ENGINE_LIMIT_PCT),
    ], versions


CARDS: Dict[str, Card] = {card.id: card for card in (
    Card(id="wake_layout", name_zh="尾流與排列", name_en="Wake and layout",
         question_zh="這樣排風機，尾流會少發多少電？換一種排列差多少？",
         question_en="How much energy do wakes cost this layout, and how does another layout compare?",
         level="ready", params=WakeParams, resolve=resolve_wake, compute=compute_wake, check=check_wake),
)}
