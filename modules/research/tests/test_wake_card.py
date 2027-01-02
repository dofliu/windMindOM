"""尾流與排列卡：輸入、結果的算法、兩關檢查（WMOM-20270102-01）。"""

from __future__ import annotations

import json
from typing import Dict

import pytest
from pydantic import ValidationError

from modules.research import runner
from modules.research.cards import CARDS
from modules.research.catalog import CatalogError, RegistryFarm
from modules.research.tests.conftest import LOSS, FakeEngines
from modules.research.wake_card import WakeParams, check_wake, compute_wake, resolve_wake

STEADY = {"kind": "steady", "direction_deg": 270, "speed_m_s": 9}
YEAR = {"kind": "year", "wind_id": "borssele"}


def _resolve(**params: object) -> Dict[str, object]:
    return resolve_wake(WakeParams.model_validate(params))


def _notes(inputs: Dict[str, object]) -> str:
    return " ".join(note["zh"] for note in inputs["notes"])  # type: ignore[attr-defined]


def test_loss_and_energy_of_one_layout(engines: FakeEngines, row_farm: object) -> None:
    result, versions = compute_wake(_resolve(farm_ids=["farm:row"], wind=STEADY))
    farm = result["farms"][0]  # type: ignore[index]
    main = farm["models"][0]
    assert main["id"] == runner.BASELINE_MODEL and versions == engines.versions
    assert main["turbine_loss_pct"] == pytest.approx([0, 10, 10])
    assert main["loss_pct"] == pytest.approx(100 * LOSS["pywake_jensen"] * 2 / 3)
    assert main["mean_mw"] == pytest.approx(farm["free_mw"] * (1 - 0.2 / 3))
    assert "gwh" not in main and result["comparison"] is None and result["directions_deg"] is None


def test_a_year_gives_energy_and_loss_per_direction(engines: FakeEngines) -> None:
    result, _ = compute_wake(_resolve(farm_ids=["iea740_regular"], wind=YEAR))
    main = result["farms"][0]["models"][0]  # type: ignore[index]
    assert main["gwh"] == pytest.approx(main["mean_mw"] * 8.76)
    assert len(main["direction_loss_pct"]) == len(result["directions_deg"]) == 72  # type: ignore[arg-type]
    assert main["direction_loss_pct"] == pytest.approx([main["loss_pct"]] * 72)


def test_layouts_with_different_counts_are_compared_per_turbine(engines: FakeEngines) -> None:
    result, _ = compute_wake(_resolve(farm_ids=["iea740_regular", "hornsrev1"], turbine_id="v80_2mw", wind=YEAR))
    a, b = (farm["models"][0]["loss_pct"] for farm in result["farms"])  # type: ignore[attr-defined]
    assert result["comparison"]["gain_pct"]["pywake_jensen"] == pytest.approx(  # type: ignore[index]
        100 * ((100 - b) / (100 - a) - 1))


def test_same_layout_twice_is_exactly_zero(engines: FakeEngines) -> None:
    result, _ = compute_wake(_resolve(farm_ids=["hornsrev1", "hornsrev1"], wind=YEAR))
    assert set(result["comparison"]["gain_pct"].values()) == {0.0}  # type: ignore[index]


def test_inputs_hold_everything_needed_to_repeat_the_run(engines: FakeEngines, monkeypatch: pytest.MonkeyPatch) -> None:
    from modules.research import catalog

    inputs = json.loads(json.dumps(_resolve(farm_ids=["iea740_regular"], wind=YEAR)))  # 存進資料庫再讀出來
    first, _ = compute_wake(inputs)
    monkeypatch.setattr(catalog, "DATA_DIR", catalog.DATA_DIR / "gone")
    for cached in (catalog.turbines, catalog.winds, catalog.reference_farms):
        cached.cache_clear()
    try:
        assert compute_wake(inputs)[0] == first
    finally:
        monkeypatch.undo()
        for cached in (catalog.turbines, catalog.winds, catalog.reference_farms):
            cached.cache_clear()


def test_notes_tell_what_the_result_cannot_be_used_for(engines: FakeEngines, row_farm: object) -> None:
    z72 = _notes(_resolve(farm_ids=["farm:row"], wind={**YEAR}))
    assert "只能當示範" in z72 and "不是當地的風" in z72
    assert "只隔 2.7 倍" in _notes(_resolve(farm_ids=["iea740_irregular"], wind=YEAR))
    assert _notes(_resolve(farm_ids=["iea740_regular"], wind=YEAR)) == ""
    assert "不是它原本的機型" in _notes(_resolve(farm_ids=["iea740_regular"], turbine_id="v80_2mw", wind=YEAR))
    assert "完全不擺動" in _notes(_resolve(farm_ids=["iea740_regular"], wind={**STEADY, "wobble_deg": 0}))
    assert "119 公尺高的，這個機型的輪轂在 64 公尺" in z72 and "偏高" in z72  # 風沒有換算高度
    assert "輪轂" not in _notes(_resolve(farm_ids=["hornsrev1"], wind={**YEAR, "wind_id": "hornsrev"}))


def test_refuses_what_it_cannot_compute(engines: FakeEngines, row_farm: "list[RegistryFarm]") -> None:
    with pytest.raises(CatalogError, match="放不下"):
        row_farm[0] = RegistryFarm("row", "太擠", ((0.0, 0.0), (250.0, 0.0)), 2000.0, 70.65)
        _resolve(farm_ids=["hornsrev1", "farm:row"], turbine_id="iea_10mw", wind=STEADY)
    with pytest.raises(CatalogError, match="沒有這座風場"):
        _resolve(farm_ids=["nope"], wind=YEAR)
    row_farm[0] = RegistryFarm("row", "別的機型", ((0.0, 0.0), (900.0, 0.0)), 5200.0, 127.0)
    with pytest.raises(CatalogError, match="請選一個機型"):
        _resolve(farm_ids=["farm:row"], wind=YEAR)


@pytest.mark.parametrize("params", [
    {"farm_ids": [], "wind": YEAR},
    {"farm_ids": ["hornsrev1"] * 3, "wind": YEAR},
    {"farm_ids": ["hornsrev1"], "wind": {**YEAR, "step_deg": 1}},
    {"farm_ids": ["hornsrev1"], "wind": {**STEADY, "speed_m_s": float("nan")}},
    {"farm_ids": ["hornsrev1"], "wind": {**STEADY, "speed_m_s": 40}},
    {"farm_ids": ["hornsrev1"], "wind": YEAR, "extra": 1},
])
def test_rejects_bad_parameters(params: Dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        WakeParams.model_validate(params)


def _checks(engines: FakeEngines) -> Dict[str, bool]:
    return {row["id"]: row["passed"] for row in check_wake()[0]}  # type: ignore[misc]


def test_check_catches_wrong_published_value_and_disagreeing_engines(engines: FakeEngines) -> None:
    engines.loss.update(dict.fromkeys(LOSS, 0.0))
    alone_ok = _checks(engines)
    assert alone_ok["alone"] and alone_ok["same"] and alone_ok["engines"]
    assert not alone_ok["published"]  # 完全沒有尾流：比公布值高幾個百分點
    engines.loss["floris_jensen"] = 0.02
    assert not _checks(engines)["engines"]


def test_numbers_that_are_not_numbers_never_pass(engines: FakeEngines, row_farm: object) -> None:
    engines.loss["floris_jensen"] = float("nan")
    with pytest.raises(runner.EngineError, match="不是數字"):
        compute_wake(_resolve(farm_ids=["farm:row"], wind=STEADY))
    with pytest.raises(runner.EngineError, match="不是數字"):
        check_wake()


def test_check_needs_both_engines(engines: FakeEngines, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "available_models", lambda models: [m for m in models if m.engine == "pywake"])
    with pytest.raises(runner.EngineError, match="floris"):
        check_wake()


REAL = len(runner.available_models(runner.MODELS)) == len(runner.MODELS)


@pytest.mark.skipif(not REAL, reason="沒裝 PyWake / FLORIS（tools/setup_research_engines.py）")
def test_real_engines_pass_both_gates() -> None:
    """裝了引擎的電腦上：公布值差 0.5 % 以內、兩個引擎逐台差 1 % 以內。"""
    rows, versions = CARDS["wake_layout"].check()
    assert {row["id"]: row["passed"] for row in rows} == dict.fromkeys(("same", "alone", "published", "engines"), True), rows
    assert versions["pywake"]["py_wake"] and versions["floris"]["floris"]
