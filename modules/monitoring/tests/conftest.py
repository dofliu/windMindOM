"""monitoring 測試共用的收尾。"""

from __future__ import annotations

import sys
from typing import Iterator

import pytest


@pytest.fixture(autouse=True)
def _reset_workflow_farm_clock() -> Iterator[None]:
    """每個測試後取消工單模組登記的風場時鐘（WMOM-20261129-01）。

    測試用的風場（``test_om_loop.Farm``）照伺服器的接線把工單的時間接到它的模擬時鐘；這個登記是整個行程共用的，
    不取消的話，下一個測試的工單會拿到上一座已經收掉的風場的時間。沒載入工單模組的測試不受影響。
    """
    yield
    clock = sys.modules.get("modules.workflow.clock")
    if clock is not None:
        clock.set_farm_clock(None)
