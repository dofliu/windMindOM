"""工單的時間來源：風場時鐘（WMOM-20261129-01，DEC-20261202-04）。

仿真風場有自己的時鐘——歷史回填時在過去、時間倍率大於 1 時跑在實際時間前面、伺服器停過之後落在實際時間後面。
事件、讀值、準備卡、可用率、收支都用風場時鐘；工單的建立 / 派工 / 開工 / 完工 / 結案時間用同一個，放在一起才
對得上（對外 API 的工單、準備卡的「以前的工單」、月報）。

workflow 不 import monitoring：由伺服器登記一個「這座風場現在幾點」的函式（``set_farm_clock``）。沒有登記、
或那座風場沒有時鐘（不是仿真風場）時，就是實際時間。

一次操作（建立一張工單、一次狀態轉換）裡的所有時間戳是同一個時刻：repository 在操作開始時把時間釘住
（``pinned``），domain 層照常呼叫 ``now()``。
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Callable, Iterator, Optional

logger = logging.getLogger(__name__)

# 風場 ID → 那座風場現在的時刻；沒有風場時鐘（不是仿真風場、不是作用中的風場）回 None
FarmClock = Callable[[str], Optional[datetime]]

_provider: Optional[FarmClock] = None
_pinned: ContextVar[Optional[datetime]] = ContextVar("workflow_pinned_now", default=None)


def _real_now() -> datetime:
    return datetime.now(tz=timezone.utc)


def set_farm_clock(provider: Optional[FarmClock]) -> None:
    """登記（或取消，``None``）風場時鐘的來源。伺服器啟動時登記、關閉時取消。"""
    global _provider
    _provider = provider


def get_farm_clock() -> Optional[FarmClock]:
    """目前登記的風場時鐘來源（測試與關閉時「只收掉自己登記的」用）。"""
    return _provider


def farm_now(farm_id: str) -> datetime:
    """這座風場現在的時刻：風場時鐘；沒有的話是實際時間。

    時鐘的來源出錯時只記 log、退回實際時間——時間取不到不該讓工單建不了、轉不了狀態。

    Args:
        farm_id: 風場 ID。

    Returns:
        tz-aware UTC。
    """
    provider = _provider
    if provider is not None:
        try:
            moment = provider(farm_id)
        except Exception:  # noqa: BLE001
            logger.exception("風場時鐘取不到（%s），這一次用實際時間", farm_id)
            moment = None
        if moment is not None:
            return moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment.astimezone(timezone.utc)
    return _real_now()


def now() -> datetime:
    """現在：釘住的時刻（在 ``pinned`` 裡面時），否則實際時間。"""
    pinned_moment = _pinned.get()
    return pinned_moment if pinned_moment is not None else _real_now()


@contextmanager
def pinned(moment: datetime) -> Iterator[datetime]:
    """這段程式裡 ``now()`` 都回 ``moment``（一次操作的所有時間戳是同一個時刻）。

    Args:
        moment: 要釘住的時刻（tz-aware）。
    """
    token = _pinned.set(moment)
    try:
        yield moment
    finally:
        _pinned.reset(token)
