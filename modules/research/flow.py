"""把風展開成引擎要算的（風向, 風速）和各自的機率。

機率只在這裡算一次，兩個引擎拿到的是同一份——引擎之間的差就只剩尾流模型。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

from modules.research.catalog import TurbineType, WindResource

HOURS_PER_YEAR = 8760.0
SECTOR_DEG = 30.0
# 算全年時的風速：4–25 m/s，每 1 m/s 一格（和參考風場公布值的算法相同）
WIND_SPEEDS: Tuple[float, ...] = tuple(float(v) for v in range(4, 26))
# 固定風向時，把風向的擺動展開成常態分布的幾個點（±2 倍標準差）
WOBBLE_POINTS = 9


@dataclass(frozen=True)
class Flow:
    """要算的情況。

    Attributes:
        wd / ws: 風向（度，0＝北風）與風速（m/s，輪轂高度）。
        probability: ``[風向][風速]`` 的機率。全年的合計略小於 1（切入以下、切出以上沒有列）。
        ti: 各風速的紊流強度。
        yearly: 全年；False＝一種風。
    """

    wd: Tuple[float, ...]
    ws: Tuple[float, ...]
    probability: np.ndarray
    ti: Tuple[float, ...]
    yearly: bool

    def job(self) -> Dict[str, object]:
        """給引擎的內容。"""
        return {"wd": list(self.wd), "ws": list(self.ws), "probability": self.probability.tolist(), "ti": list(self.ti)}


def yearly_flow(wind: WindResource, step_deg: float) -> Flow:
    """一年：每 ``step_deg`` 度一個風向，扇區之間線性內插。"""
    wd = np.arange(0.0, 360.0, step_deg)
    around = np.arange(0.0, 360.0 + SECTOR_DEG, SECTOR_DEG)

    def at(values: Tuple[float, ...]) -> np.ndarray:
        return np.interp(wd, around, [*values, values[0]])[:, None]

    ws = np.array(WIND_SPEEDS)
    a, k = at(wind.weibull_a), at(wind.weibull_k)
    share = at(wind.sector_probability) * step_deg / SECTOR_DEG
    probability = share * (np.exp(-((ws - 0.5) / a) ** k) - np.exp(-((ws + 0.5) / a) ** k))
    return Flow(tuple(wd.tolist()), WIND_SPEEDS, probability,
                tuple(np.interp(ws, wind.ti_wind_speed, wind.ti).tolist()), yearly=True)


def steady_flow(direction_deg: float, speed: float, ti: float, wobble_deg: float) -> Flow:
    """一種風；``wobble_deg`` 是風向擺動的標準差（0＝完全不動，結果會很依賴剛好是哪一度）。"""
    if wobble_deg <= 0:
        return Flow((direction_deg % 360.0,), (speed,), np.array([[1.0]]), (ti,), yearly=False)
    offsets = np.linspace(-2.0, 2.0, WOBBLE_POINTS)
    weights = np.exp(-offsets ** 2 / 2.0)
    wd = [(direction_deg + o * wobble_deg) % 360.0 for o in offsets]
    return Flow(tuple(wd), (speed,), (weights / weights.sum())[:, None], (ti,), yearly=False)


def curve_power_kw(turbine: TurbineType, speeds: Tuple[float, ...]) -> np.ndarray:
    """沒有尾流時各風速的功率（kW）。"""
    return np.interp(speeds, turbine.wind_speed, turbine.power_kw, left=0.0, right=0.0)


def free_stream_kw(turbine: TurbineType, flow: Flow) -> Tuple[float, List[float]]:
    """沒有尾流時一台的平均功率（kW），和各風向分到的量（加起來就是平均功率）。"""
    by_direction = flow.probability @ curve_power_kw(turbine, flow.ws)
    return float(math.fsum(by_direction)), by_direction.tolist()
