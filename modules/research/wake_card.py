"""尾流與排列卡：這樣排風機少發多少電、換一種排列差多少（WMOM-20270102-01）。"""

from __future__ import annotations

from typing import List, Literal, Mapping, Optional, Sequence, Tuple, Union

import numpy as np
from pydantic import BaseModel, Field

from modules.research import catalog, runner
from modules.research.card import (
    Card, Json, SteadyWind, Strict, Versions, check_row, farm_input, farm_result, layout_notes, models_of, note,
    require_both_engines, require_room, turbine_from, turbine_input, wobble_notes)
from modules.research.catalog import CatalogError, ResearchFarm, Source, TurbineType, WindResource
from modules.research.flow import Flow, free_stream_kw, steady_flow, yearly_flow

# 風的資料和輪轂的高度差超過幾公尺就提醒
HEIGHT_GAP_M = 10.0

# 第二關：和公布值的差、兩個引擎逐台的差（%）；第一關：一台移動 1 公分時的差（%）
PUBLISHED_LIMIT_PCT = 0.5
ENGINE_LIMIT_PCT = 1.0
SAME_LIMIT_PCT = 0.001


class YearWind(Strict):
    """一整年的風：選一份風的統計。"""

    kind: Literal["year"] = "year"
    wind_id: str = Field(max_length=80)
    # 每幾度算一個風向：5 比較快，2 比較細
    step_deg: Literal[5, 2] = 5


class WakeParams(Strict):
    """尾流與排列卡要填的東西。"""

    farm_ids: List[str] = Field(min_length=1, max_length=2)
    turbine_id: Optional[str] = Field(default=None, max_length=80)  # None＝第一座風場原本的機型
    wind: Union[YearWind, SteadyWind] = Field(discriminator="kind")


def _wake_notes(farms: Sequence[ResearchFarm], turbine: TurbineType, params: WakeParams) -> List[Json]:
    """解讀結果之前要知道的事。"""
    notes = layout_notes(farms, turbine)
    for farm in farms:
        if params.wind.kind == "year" and farm.wind != params.wind.wind_id:
            notes.append(note(f"{farm.name_zh}：用的不是當地的風，年發電量只能用來比較。",
                              f"{farm.name_en}: this is not the local wind; use the yearly energy for comparison only."))
    notes += wobble_notes(params.wind)
    if params.wind.kind == "year":
        height = catalog.get_wind(params.wind.wind_id).reference_height_m
        if abs(height - turbine.hub_height_m) > HEIGHT_GAP_M:
            notes.append(note(
                f"風的資料是 {height:.0f} 公尺高的，這個機型的輪轂在 {turbine.hub_height_m:.0f} 公尺，沒有換算：越高風越大，"
                f"年發電量會偏{'高' if height > turbine.hub_height_m else '低'}。",
                f"The wind data are for {height:.0f} m and this turbine's hub is at {turbine.hub_height_m:.0f} m; no "
                f"conversion is made, so the yearly energy is too {'high' if height > turbine.hub_height_m else 'low'}."))
    return notes


def resolve_wake(params: BaseModel) -> Json:
    """尾流與排列卡：填的東西 → 完整的輸入。"""
    assert isinstance(params, WakeParams)
    farms = [catalog.get_farm(farm_id) for farm_id in params.farm_ids]
    turbine_id = params.turbine_id or farms[0].turbine
    if turbine_id is None:
        raise CatalogError(f"「{farms[0].name_zh}」的機型沒有現成的曲線，請選一個機型")
    turbine = catalog.get_turbine(turbine_id)
    for farm in farms:
        require_room(farm, turbine)
    wind: Json = params.wind.model_dump()
    if params.wind.kind == "year":
        resource = catalog.get_wind(params.wind.wind_id)
        wind.update(name_zh=resource.name_zh, name_en=resource.name_en, source=resource.source.as_dict(),
                    reference_height_m=resource.reference_height_m, sector_probability=list(resource.sector_probability),
                    weibull_a=list(resource.weibull_a), weibull_k=list(resource.weibull_k),
                    ti_wind_speed=list(resource.ti_wind_speed), ti=list(resource.ti))
    return {"farms": [farm_input(farm) for farm in farms], "turbine": turbine_input(turbine), "wind": wind,
            "models": [model.id for model in runner.available_models(runner.WAKE_MODELS)],
            "notes": _wake_notes(farms, turbine, params)}


def _flow_of(wind: Mapping[str, object]) -> Flow:
    if wind["kind"] == "steady":
        return steady_flow(float(wind["direction_deg"]), float(wind["speed_m_s"]),  # type: ignore[arg-type]
                           float(wind["ti"]), float(wind["wobble_deg"]))  # type: ignore[arg-type]
    resource = WindResource(id="", name_zh="", name_en="", source=Source("", None, None), reference_height_m=0.0, **{
        key: tuple(wind[key])  # type: ignore[arg-type]
        for key in ("sector_probability", "weibull_a", "weibull_k", "ti_wind_speed", "ti")})
    return yearly_flow(resource, float(wind["step_deg"]))  # type: ignore[arg-type]


def compute_wake(inputs: Json) -> Tuple[Json, Versions]:
    """尾流與排列卡：只看 ``inputs`` 算出結果。

    Returns:
        ``{"yearly", "directions_deg", "farms": [{"id", "turbines", "free_mw", "free_gwh", "models": [{"id", "mean_mw",
        "gwh", "loss_pct", "turbine_loss_pct": [...], "direction_loss_pct": [...]}]}], "comparison"}`` 與引擎版本。
        只有一種風時沒有 ``gwh`` 與 ``direction_loss_pct``；只有一座風場時 ``comparison`` 是 None。
    """
    turbine, flow = turbine_from(inputs["turbine"]), _flow_of(inputs["wind"])  # type: ignore[arg-type]
    farms: List[Json] = inputs["farms"]  # type: ignore[assignment]
    models = models_of(inputs)
    # 兩座選到同一座時也各算一次：那就是「條件相同、差異要是 0」的檢查
    layouts = [runner.Layout(str(index), farm["positions_m"]) for index, farm in enumerate(farms)]
    answers, versions = runner.solve(turbine.job(), flow.job(), layouts, models)  # type: ignore[arg-type]
    found = {(answer["layout"], answer["model"]): answer for answer in answers}
    free_kw, free_by_direction = free_stream_kw(turbine, flow)
    if free_kw <= 0:
        raise CatalogError("這個風速下機組不發電，算不出尾流損失")
    out = [farm_result(farm["id"], [found[str(index), model] for model in models], flow, free_kw, free_by_direction)
           for index, farm in enumerate(farms)]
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


def check_wake() -> Tuple[List[Json], Versions]:
    """尾流與排列卡的兩關。兩個引擎都要裝好。"""
    require_both_engines()
    models = [model.id for model in runner.WAKE_MODELS]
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
    public, versions = compute_wake(_inputs_for_check([farm_input(regular), farm_input(irregular)], "iea_10mw", 2, pair))
    published = 0.0
    engines = 0.0
    for farm, answer in zip((regular, irregular), public["farms"]):  # type: ignore[call-overload]
        assert farm.published_net_aep_gwh is not None
        for row in answer["models"]:
            published = max(published, abs(100.0 * (row["gwh"] / farm.published_net_aep_gwh - 1.0)))
        kept = [100.0 - np.array(row["turbine_loss_pct"]) for row in answer["models"]]
        engines = max(engines, float(np.abs(100.0 * (kept[0] / kept[1] - 1.0)).max()))
    return [
        check_row("same", "排列幾乎相同時（一台移動 1 公分），年發電量的差", "Yearly energy when one turbine moves by 1 cm",
                  max(abs(v) for v in gains.values()), SAME_LIMIT_PCT),
        check_row("alone", "只有一台時的尾流損失", "Wake loss of a single turbine", alone_loss, SAME_LIMIT_PCT),
        check_row("published", "IEA 740-10 參考風場兩種排列，年發電量和公布值的差",
                  "IEA 740-10 plant, both layouts: yearly energy against the published value", published, PUBLISHED_LIMIT_PCT),
        check_row("engines", "同一種設定，兩個引擎逐台比的最大差", "Same setting, two engines: largest difference of any turbine",
                  engines, ENGINE_LIMIT_PCT),
    ], versions


WAKE_CARD = Card(
    id="wake_layout", name_zh="尾流與排列", name_en="Wake and layout",
    question_zh="這樣排風機，尾流會少發多少電？換一種排列差多少？",
    question_en="How much energy do wakes cost this layout, and how does another layout compare?",
    level="ready",
    scope_zh="兩個 Jensen 模型算 IEA 740-10 參考風場的一整年，和公布值比、也互相比。兩個高斯模型只做前兩項，用來看不同模型會差多少。"
             "其他機型、固定的風，以及真實風場的量測，都還沒有比對過。",
    scope_en="a whole year at the IEA 740-10 plant with the two Jensen models, against the published value and against each "
             "other. The two Gaussian models only take the first two checks; they show how far models differ. Other turbine "
             "types, a fixed wind, and measurements from a real farm have not been compared.",
    models=runner.WAKE_MODELS, baseline=runner.BASELINE_MODEL, params=WakeParams, resolve=resolve_wake,
    compute=compute_wake, check=check_wake)
