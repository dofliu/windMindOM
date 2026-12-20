"""保留期之後把 glibc 的空閒記憶體還給系統（WMOM-20261210-15，``server/memory_release.py``）。"""
import sys
import threading
from typing import Dict, List

import pytest

from server import data_broker as data_broker_module
from server import memory_release
from server.data_broker import DataBroker


@pytest.fixture
def fresh_lookup(monkeypatch: pytest.MonkeyPatch) -> None:
    """每個測試重新找一次 ``malloc_trim``（模組只找一次、記下來）。"""
    monkeypatch.setattr(memory_release, "_looked_up", False)
    monkeypatch.setattr(memory_release, "_trim", None)


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="malloc_trim 只有 Linux 的 glibc 有")
def test_it_calls_malloc_trim_on_glibc(fresh_lookup: None) -> None:
    junk = [bytearray(1000) for _ in range(50_000)]  # 約 50 MB 的小配置，放掉之後留在 glibc 的 free list
    del junk
    assert isinstance(memory_release.release_free_memory(), bool)
    assert memory_release._trim is not None, "這台是 glibc：要找得到 malloc_trim"


def test_other_platforms_do_nothing(fresh_lookup: None, monkeypatch: pytest.MonkeyPatch) -> None:
    def no_ctypes(*_a: object, **_k: object) -> None:
        raise AssertionError("不是 Linux 就不該載入 libc")

    monkeypatch.setattr(memory_release.sys, "platform", "win32")
    monkeypatch.setattr(memory_release.ctypes, "CDLL", no_ctypes)
    assert memory_release.release_free_memory() is False
    assert memory_release.release_free_memory() is False, "找不到的結果也記下來"


@pytest.mark.parametrize("problem", ["no_libc", "no_malloc_trim"])
def test_linux_without_glibc_does_nothing(fresh_lookup: None, monkeypatch: pytest.MonkeyPatch, problem: str) -> None:
    calls: List[str] = []

    class _Musl:
        """musl 的 libc：沒有 malloc_trim。"""

        def __getattr__(self, name: str) -> object:
            raise AttributeError(name)

    def fake_cdll(name: str) -> _Musl:
        calls.append(name)
        if problem == "no_libc":
            raise OSError(f"{name}: cannot open shared object file")
        return _Musl()

    monkeypatch.setattr(memory_release.sys, "platform", "linux")
    monkeypatch.setattr(memory_release.ctypes, "CDLL", fake_cdll)
    assert memory_release.release_free_memory() is False
    assert memory_release.release_free_memory() is False
    assert calls == ["libc.so.6"], "只找一次"


def test_it_passes_zero_and_reports_what_glibc_says(fresh_lookup: None, monkeypatch: pytest.MonkeyPatch) -> None:
    pads: List[int] = []

    def fake_trim(pad: int) -> int:
        pads.append(pad)
        return len(pads) % 2  # 第一次有還、第二次沒有可還的

    monkeypatch.setattr(memory_release, "_looked_up", True)
    monkeypatch.setattr(memory_release, "_trim", fake_trim)
    assert memory_release.release_free_memory() is True
    assert memory_release.release_free_memory() is False
    assert pads == [0, 0], "pad 0：能還的全部還"


def _bare_broker(monkeypatch: pytest.MonkeyPatch, order: List[str], result: Dict[str, object]) -> DataBroker:
    """只有保留期需要的部分（真的 DataBroker 一建立就開預設路徑的 Storage，測試不建它）。"""
    broker = DataBroker.__new__(DataBroker)
    broker._retention_lock = threading.Lock()

    def run() -> Dict[str, object]:
        assert broker._retention_lock.locked(), "保留期本身在鎖裡跑"
        order.append("retention")
        return result

    def release() -> bool:
        assert not broker._retention_lock.locked(), "還記憶體不佔著保留期的鎖"
        order.append("release")
        return True

    monkeypatch.setattr(broker, "_run_retention", run)
    monkeypatch.setattr(data_broker_module, "release_free_memory", release)
    return broker


def test_retention_releases_free_memory_after_it_is_done(monkeypatch: pytest.MonkeyPatch) -> None:
    order: List[str] = []
    expected: Dict[str, object] = {"archived": ["2026-12-01"], "pruned": [], "raw_delete_before": None}
    broker = _bare_broker(monkeypatch, order, expected)
    assert broker.run_retention() is expected, "回傳的仍是保留期的結果"
    assert broker.run_retention() is expected
    assert order == ["retention", "release", "retention", "release"]
