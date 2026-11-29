"""例行巡檢卡的葉片項：1P 振動除以轉速²、和這台機組自己 7 天前比（WMOM-20261127-06，卡片 1.5）。

每台機組的葉輪本來就有不同的固有不平衡（模擬器 ±25%），健康機組彼此的 1P 就差很多——和同場比分不出結冰。
除掉轉速²、和自己 7 天前同樣長的一段比，固有不平衡抵掉，結冰 / 變槳不平衡多出來的 1P 才看得出來。

1. 合成的讀值：固有不平衡最大的健康機組不標、結冰的那台標偏高（和同場比的話正好相反）
2. 只看偏高：7 天前那段有結冰、現在好了，不標
3. 轉速太低、讀值太少、沒有 7 天前的讀值：無法比較
4. 例行巡檢卡：葉片項有 1P 的證據（帶比值），沒有故障的機組不標注意
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
MONITORING_ROOT = PROJECT_ROOT / "modules" / "monitoring"
if str(MONITORING_ROOT) not in sys.path:
    sys.path.insert(0, str(MONITORING_ROOT))

import numpy as np
import pandas as pd
import pytest

from modules.workflow.domain.work_order import WorkOrder, WorkOrderType
from server import briefing
from server import scenario_pack as sp
from server.briefing_replay import PackEvents, PackReadings

UTC = timezone.utc
CUTOFF = datetime(2026, 3, 9, 12, 0, tzinfo=UTC)
STEP = timedelta(seconds=60)
# 固有不平衡（健康機組彼此差 ±25%）：WT001 最大、WT002 最小
IMBALANCE = {"WT001": 1.28, "WT002": 0.78, "WT003": 1.0, "WT004": 0.92, "WT005": 1.1, "WT006": 0.85}


def _name(tag: str) -> str:
    return {column.tag.id: column.name for column in sp.pack_columns()}[tag]


def _frame(extra_now: Dict[str, float], extra_before: Optional[Dict[str, float]] = None,
           rpm: float = 18.0, before: bool = True) -> pd.DataFrame:
    """兩段 6 小時的讀值（截止點前、以及 7 天前同樣長的一段），每分鐘一筆、都在發電。

    1P＝固有不平衡 ×（轉速 / 22）² × 0.385 ＋ 故障多出來的 ×（轉速 / 22）（同模擬器的振動模型）。
    """
    rng = np.random.default_rng(7)
    rows: List[Dict[str, object]] = []
    spans = [(CUTOFF - timedelta(hours=6), CUTOFF + STEP, extra_now)]
    if before:
        spans.append((CUTOFF - timedelta(days=7, hours=6), CUTOFF - timedelta(days=7), extra_before or {}))
    for start, end, extra in spans:
        moment = start
        while moment < end:
            for turbine, imbalance in IMBALANCE.items():
                speed = float(np.clip(rpm + rng.normal(0, 2.0), 0, 22.5))
                ratio = min(1.0, speed / 22.0)
                fault = extra.get(turbine, 0.0) * ratio
                rows.append({
                    "timestamp": pd.Timestamp(moment), "turbine_id": turbine,
                    _name("WTUR_TurSt"): 6.0, _name("WROT_RotSpd"): speed,
                    _name("WVIB_Band1pX"): imbalance * ratio ** 2 * 0.35 * 0.85 + 0.7 * fault + abs(rng.normal(0, 0.015)),
                    _name("WVIB_Band1pY"): imbalance * ratio ** 2 * 0.35 * 1.10 + 1.1 * fault + abs(rng.normal(0, 0.018)),
                })
            moment += STEP
    return pd.DataFrame(rows)


def _signals(frame: pd.DataFrame, turbine: str,
             tags: Sequence[str] = ("WVIB_Band1pX", "WVIB_Band1pY", "WROT_RotSpd")) -> Dict[str, Dict[str, object]]:
    items, _ = briefing._signal_items(
        PackReadings(frame), turbine, list(IMBALANCE), list(tags), (), CUTOFF, window=briefing.INSPECTION_SIGNAL_WINDOW,
        recent=briefing.INSPECTION_RECENT_WINDOW, baseline_lag=briefing.INSPECTION_BASELINE_LAG, normalize=True)
    return {str(item["name"]): item for item in items}


# ── 1. 和自己的基準比 ─────────────────────────────────────────────────────


def test_own_baseline_flags_the_iced_turbine_not_the_most_imbalanced_one() -> None:
    frame = _frame({"WT002": 0.12})   # 輕微的結冰落在固有不平衡最小的那台：讀值仍在同場的範圍內
    iced, healthy = _signals(frame, "WT002"), _signals(frame, "WT001")
    y = _name("WVIB_Band1pY")
    assert iced[y]["deviation"] == "high" and iced[y]["compare"] == "own_baseline"
    assert float(str(iced[y]["own_ratio"])) > briefing.OWN_BASELINE_HIGH_RATIO
    assert iced[y]["normalized_transform"] == "speed_squared"
    assert iced[y]["normalized_by"] == _name("WROT_RotSpd")
    assert healthy[y]["deviation"] == "normal" and abs(float(str(healthy[y]["own_ratio"])) - 1.0) < 0.1
    # 對照：直接和同場比，結冰那台的 1P 反而在同場範圍內、固有不平衡最大的健康機組最高
    assert float(str(iced[y]["turbine_mean"])) < float(str(healthy[y]["turbine_mean"]))


def test_only_an_increase_counts() -> None:
    """7 天前那段有結冰、現在好了：比值變小，不標（那不是要檢查的東西）。"""
    frame = _frame({}, extra_before={"WT002": 0.3})
    y = _name("WVIB_Band1pY")
    signal = _signals(frame, "WT002")[y]
    assert float(str(signal["own_ratio"])) < 0.8 and signal["deviation"] == "normal"


@pytest.mark.parametrize("case", ["no_baseline", "too_slow"])
def test_cannot_compare_without_enough_usable_readings(case: str) -> None:
    frame = _frame({"WT002": 0.3}, before=False) if case == "no_baseline" else _frame({"WT002": 0.3}, rpm=4.0)
    signal = _signals(frame, "WT002")[_name("WVIB_Band1pY")]
    assert signal["deviation"] == "unknown" and signal["own_ratio"] is None


def test_both_windows_must_be_comparable() -> None:
    """最後一小時停機（能用的讀值不夠）：門檻是在「6 小時與最後 1 小時都要過」下定的，只有 6 小時不下判斷。"""
    frame = _frame({"WT002": 0.3})
    last_hour = (frame["timestamp"] >= pd.Timestamp(CUTOFF - timedelta(hours=1))) & (frame["turbine_id"] == "WT002")
    frame.loc[last_hour, _name("WTUR_TurSt")] = 1.0
    signal = _signals(frame, "WT002")[_name("WVIB_Band1pY")]
    assert float(str(signal["own_ratio"])) > briefing.OWN_BASELINE_HIGH_RATIO
    assert signal["recent_own_ratio"] is None and signal["deviation"] == "unknown"


def test_without_rotor_speed_it_does_not_fall_back_to_the_farm() -> None:
    """沒有轉速可除：無法比較，不退回和同場比（固有不平衡最大的健康機組在同場比會偏高）。"""
    frame = _frame({})
    signal = _signals(frame, "WT001", tags=("WVIB_Band1pX", "WVIB_Band1pY"))[_name("WVIB_Band1pY")]
    assert signal["compare"] == "own_baseline" and signal["deviation"] == "unknown"
    assert signal["own_ratio"] is None and signal["normalized_transform"] is None


def test_one_direction_is_enough() -> None:
    """X 或 Y 任一個偏高就算（變槳不平衡有時只有一個方向兩段都過門檻）。"""
    frame = _frame({"WT002": 0.3})
    frame.loc[frame["turbine_id"] == "WT002", _name("WVIB_Band1pX")] = frame.loc[
        frame["turbine_id"] == "WT001", _name("WVIB_Band1pX")].to_numpy()[: int((frame["turbine_id"] == "WT002").sum())]
    signals = _signals(frame, "WT002")
    assert signals[_name("WVIB_Band1pY")]["deviation"] == "high"
    card = _card(frame, "WT002")
    blades = next(item for item in card["checklist"]["items"] if item["id"] == "blades")  # type: ignore[index]
    assert blades["attention"] is True


# ── 2. 例行巡檢卡 ─────────────────────────────────────────────────────────


class _Events(PackEvents):
    def query_events(self, **_kwargs: object) -> list:   # 沒有工單完工的紀錄
        return []


def _card(frame: pd.DataFrame, turbine: str) -> Dict[str, object]:
    order = WorkOrder(farm_id="test", turbine_id=turbine, type=WorkOrderType.INSPECTION, title="定檢",
                      description="", business_key=f"T-{turbine}")
    return briefing.build_inspection_card(storage=_Events([]), history=PackReadings(frame),  # type: ignore[arg-type]
                                          work_order=order, turbine_id=turbine, turbines=list(IMBALANCE),
                                          cutoff=CUTOFF)


def test_the_blade_item_carries_the_1p_evidence() -> None:
    frame = _frame({"WT002": 0.3})
    card = _card(frame, "WT002")
    assert card["card_version"] == briefing.CARD_VERSION == "1.5"
    blades = next(item for item in card["checklist"]["items"] if item["id"] == "blades")  # type: ignore[index]
    assert blades["attention"] is True and blades["position"] == 1
    evidence = [e for e in blades["evidence"] if e["type"] == "signal"]
    assert evidence and all(e["compare"] == "own_baseline" and e["own_ratio"] > 1.3 for e in evidence)
    healthy = _card(frame, "WT001")
    assert not any(item["attention"] for item in healthy["checklist"]["items"])  # type: ignore[index]
