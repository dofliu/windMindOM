"""研究台的佇列與實驗清單（WMOM-20270102-01）。"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterator

import pytest

from modules.research import runner
from modules.research.service import MAX_WAITING, BusyError, NotFoundError, ResearchService
from modules.research.store import ResearchStore, largest_difference
from modules.research.tests.conftest import FakeEngines

PARAMS: Dict[str, object] = {"farm_ids": ["iea740_regular"],
                             "wind": {"kind": "steady", "direction_deg": 270, "speed_m_s": 9}}


@pytest.fixture
def service(tmp_path: Path, engines: FakeEngines, monkeypatch: pytest.MonkeyPatch) -> Iterator[ResearchService]:
    """不開執行緒的研究台：測試用 :func:`work` 自己把排隊的算完。"""
    monkeypatch.setattr("threading.Thread.start", lambda self: None)
    yield ResearchService(ResearchStore(tmp_path / "research.db"))


def work(service: ResearchService) -> None:
    while not service._waiting.empty():
        service.compute(service._waiting.get())


def submit(service: ResearchService) -> int:
    return service.submit("wake_layout", PARAMS, "試", "學生")


def test_first_run_checks_the_card_before_computing(service: ResearchService) -> None:
    run_id = submit(service)
    check = service.store.last_check("wake_layout")
    assert check is not None and check["id"] < run_id and check["status"] == "queued"  # type: ignore[operator]
    work(service)
    run = service.store.get(run_id)
    assert run is not None
    assert (run["status"], run["title"], run["created_by"]) == ("done", "試", "學生")
    assert run["fingerprint"] == runner.code_fingerprint() and run["versions"] == service_versions()
    assert run["result"]["farms"][0]["models"][0]["id"] == runner.BASELINE_MODEL  # type: ignore[index]
    # 假引擎對不上公布值：檢查照實標沒過
    assert service.card_state("wake_layout")[0] == "failed"
    submit(service)
    assert service.store.last_check("wake_layout")["id"] == check["id"]  # type: ignore[index]  同一版不重複檢查


def service_versions() -> Dict[str, object]:
    return {engine: runner.engine_versions(engine) for engine in runner.ENGINES}


def _pass_the_check(service: ResearchService, monkeypatch: pytest.MonkeyPatch) -> None:
    from modules.research import service as module
    from dataclasses import replace

    card = module.CARDS["wake_layout"]
    passed = replace(card, check=lambda: ([{"id": "same", "passed": True}], service_versions()))
    monkeypatch.setitem(module.CARDS, "wake_layout", passed)


def test_ready_only_while_the_checked_version_is_the_one_in_use(
        service: ResearchService, engines: FakeEngines, monkeypatch: pytest.MonkeyPatch) -> None:
    _pass_the_check(service, monkeypatch)
    assert service.card_state("wake_layout") == ("unchecked", None)
    service.request_check("wake_layout")
    assert service.card_state("wake_layout")[0] == "unchecked"  # 還在排隊
    work(service)
    assert service.card_state("wake_layout")[0] == "ready"

    engines.versions["floris"] = {"floris": "2.0"}
    assert service.card_state("wake_layout")[0] == "unchecked"
    submit(service)
    work(service)
    assert service.card_state("wake_layout")[0] == "ready"
    monkeypatch.setattr(runner, "code_fingerprint", lambda: "changed")
    assert service.card_state("wake_layout")[0] == "unchecked"


def test_asking_twice_gives_the_same_check(service: ResearchService) -> None:
    assert service.request_check("wake_layout") == service.request_check("wake_layout")


def test_rerun_says_whether_the_numbers_are_the_same(service: ResearchService, engines: FakeEngines) -> None:
    first = submit(service)
    again = service.rerun(first, "別人")
    work(service)
    result = service.store.get(again)
    assert result is not None and result["rerun_of"] == first
    assert result["result"]["same_as"] == {"id": first, "identical": True, "difference": 0.0, "same_versions": True}  # type: ignore[index]

    engines.loss["floris_gauss"] = 0.08
    engines.versions["floris"] = {"floris": "2.0"}
    changed = service.rerun(again, None)  # 照「重跑的那一次」再重跑也可以
    work(service)
    same_as = service.store.get(changed)["result"]["same_as"]  # type: ignore[index]
    assert (same_as["identical"], same_as["same_versions"]) == (False, False) and same_as["difference"] > 0.001

    lost = service.rerun(first, None)
    assert service.store.delete(first)
    work(service)
    assert service.store.get(lost)["result"]["same_as"]["identical"] is None  # type: ignore[index]  原來的刪掉了，沒得比


def test_a_failure_is_kept_with_its_reason_and_the_next_run_goes_on(
        service: ResearchService, engines: FakeEngines, monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    bad, unexpected = submit(service), submit(service)

    def explode(*_args: object) -> None:
        raise runner.EngineError("引擎壞了") if len(calls) == 1 else RuntimeError("沒料到")

    calls: "list[int]" = []
    monkeypatch.setattr(runner, "solve", lambda *args: (calls.append(1), explode())[1])
    service.compute(bad)
    service.compute(unexpected)
    assert [service.store.get(i)["status"] for i in (bad, unexpected)] == ["failed", "failed"]  # type: ignore[index]
    assert service.store.get(bad)["error"] == "引擎壞了"  # type: ignore[index]
    assert "沒料到" in service.store.get(unexpected)["error"] and "沒料到" in capsys.readouterr().out  # type: ignore[index,operator]
    monkeypatch.setattr(runner, "solve", engines.solve)
    good = service.rerun(bad, None)
    service.compute(good)
    assert service.store.get(good)["status"] == "done"  # type: ignore[index]


def test_queue_has_a_limit(service: ResearchService) -> None:
    with pytest.raises(BusyError):
        for _ in range(MAX_WAITING + 1):
            submit(service)
    waiting = service._waiting.qsize()
    assert waiting <= MAX_WAITING
    assert len(service.store.list_runs(100)) == waiting - 1  # 擋下來的沒有留下一列（另一列是檢查）


def test_restart_marks_unfinished_runs(service: ResearchService) -> None:
    run_id = submit(service)
    service.store.start(run_id)
    assert service.store.abandon_unfinished() == 2  # 檢查與實驗
    run = service.store.get(run_id)
    assert run is not None and run["status"] == "failed" and "重新啟動" in str(run["error"])
    assert service.card_state("wake_layout")[0] == "unchecked"  # 沒做完不是沒過
    check = service.store.last_check("wake_layout")
    submit(service)
    assert service.store.last_check("wake_layout")["id"] > check["id"]  # type: ignore[index,operator]  自動再檢查


def test_worker_survives_when_even_the_reason_cannot_be_written(
        service: ResearchService, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    seen: "list[int]" = []

    def compute(run_id: int) -> None:
        seen.append(run_id)
        if run_id == 1:
            raise OSError("磁碟滿了")
        raise KeyboardInterrupt  # 測試用：讓迴圈停下來

    monkeypatch.setattr(service, "compute", compute)
    service._waiting.put(1)
    service._waiting.put(2)
    with pytest.raises(KeyboardInterrupt):
        service._work()
    assert seen == [1, 2] and "磁碟滿了" in capsys.readouterr().out


def test_deleting_a_waiting_run_skips_it(service: ResearchService, engines: FakeEngines) -> None:
    run_id = submit(service)
    assert service.store.delete(run_id) and not service.store.delete(run_id)
    service._waiting.get()  # 檢查不算
    service.compute(run_id)
    assert engines.jobs == []
    other = submit(service)
    service.store.start(other)
    assert not service.store.delete(other)  # 正在算的不刪


def test_needs_an_engine_and_a_known_card(service: ResearchService, monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(NotFoundError):
        service.submit("nope", PARAMS, "", None)
    with pytest.raises(NotFoundError):
        service.rerun(99, None)
    monkeypatch.setattr(runner, "available_models", lambda models: ())
    with pytest.raises(runner.EngineError, match="setup_research_engines"):
        submit(service)


def test_largest_difference() -> None:
    before = {"a": [1000.0, 0.0], "b": "x", "c": None, "d": True}
    assert largest_difference(before, dict(before)) == (True, 0.0)
    assert largest_difference(before, {**before, "a": [1001.0, 0.0]}) == (True, pytest.approx(1 / 1001))
    assert largest_difference(before, {**before, "a": [1000.0]})[0] is False
    assert largest_difference(before, {**before, "b": "y"})[0] is False
    assert largest_difference(before, {"a": 1})[0] is False
