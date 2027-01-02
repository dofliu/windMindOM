"""研究台的佇列：一次只算一個，優先權比即時風場低。

題目卡的標示跟著檢查走：目前的程式與引擎版本檢查過、兩關都過，才是這張卡宣稱的等級。還沒檢查過（第一次用、換了版本）時，
送出實驗會先自動檢查一次。
"""

from __future__ import annotations

import queue
import threading
import time
from typing import List, Literal, Mapping, Optional, Tuple

from modules.research import runner
from modules.research.cards import CARDS, Card
from modules.research.catalog import CatalogError
from modules.research.runner import EngineError
from modules.research.store import Json, ResearchStore, largest_difference

MAX_WAITING = 20
# 同一台電腦重跑應該一模一樣；不同的處理器或套件版本，最後幾位數會不同
SAME_RESULT = 1e-9

CardState = Literal["ready", "teaching", "unchecked", "failed"]


class BusyError(RuntimeError):
    """排隊的太多了。"""


class NotFoundError(LookupError):
    """沒有這一筆。"""


class ResearchService:
    """實驗清單加上算的執行緒（第一次送出時才啟動）。"""

    def __init__(self, store: ResearchStore) -> None:
        self.store = store
        self._waiting: "queue.Queue[int]" = queue.Queue(maxsize=MAX_WAITING)
        self._lock = threading.Lock()
        self._worker: Optional[threading.Thread] = None

    # ── 送出 ──

    def submit(self, card_id: str, params: Mapping[str, object], title: str, created_by: Optional[str]) -> int:
        """送出一次實驗，回傳編號。

        Raises:
            NotFoundError: 沒有這張卡。
            pydantic.ValidationError / CatalogError: 填的東西不對。
            EngineError: 一個引擎都沒裝。
            BusyError: 排隊的太多了。
        """
        card = _card(card_id)
        inputs = card.resolve(card.params.model_validate(params))  # type: ignore[attr-defined]
        if not inputs["models"]:
            raise EngineError("還沒安裝尾流引擎：在這台伺服器的專案資料夾執行 python tools/setup_research_engines.py")
        with self._lock:
            if self._waiting.qsize() >= MAX_WAITING - 1:
                raise BusyError(f"已經有 {self._waiting.qsize()} 個在排隊，等一下再送")
            self._check_first(card)
            return self._enqueue(self.store.add("run", card.id, title, {"params": dict(params), **inputs}, created_by))

    def rerun(self, run_id: int, created_by: Optional[str]) -> int:
        """照同一份輸入再算一次；算完會和原來的比。"""
        original = self.store.get(run_id)
        if original is None or original["kind"] != "run":
            raise NotFoundError(f"沒有第 {run_id} 號實驗")
        with self._lock:
            if self._waiting.qsize() >= MAX_WAITING:
                raise BusyError(f"已經有 {self._waiting.qsize()} 個在排隊，等一下再送")
            return self._enqueue(self.store.add(
                "run", str(original["card"]), str(original["title"]), original["inputs"],  # type: ignore[arg-type]
                created_by, rerun_of=run_id))

    def request_check(self, card_id: str) -> int:
        """重新檢查一張卡；已經在排隊或正在檢查時回那一筆。"""
        card = _card(card_id)
        with self._lock:
            last = self.store.last_check(card.id)
            if last is not None and last["status"] in ("queued", "running"):
                return int(last["id"])  # type: ignore[call-overload]
            if self._waiting.qsize() >= MAX_WAITING:
                raise BusyError(f"已經有 {self._waiting.qsize()} 個在排隊，等一下再送")
            return self._enqueue(self.store.add("check", card.id, card.name_zh, {}))

    def _check_first(self, card: Card) -> None:
        """目前的版本還沒檢查過就先排一次檢查（兩個引擎都裝好時才做得了）。"""
        last = self.store.last_check(card.id)
        if last is not None and last["status"] in ("queued", "running"):
            return
        if self.card_state(card.id)[0] == "unchecked" and len(runner.working_versions()) == len(runner.ENGINES):
            self._enqueue(self.store.add("check", card.id, card.name_zh, {}))

    def _enqueue(self, run_id: int) -> int:
        self._waiting.put_nowait(run_id)
        if self._worker is None or not self._worker.is_alive():
            self._worker = threading.Thread(target=self._work, name="research", daemon=True)
            self._worker.start()
        return run_id

    # ── 狀態 ──

    def card_state(self, card_id: str) -> Tuple[CardState, Optional[Json]]:
        """一張卡現在標什麼，和依據的那一次檢查。

        Returns:
            （標示, 最近一次檢查）。檢查沒做完、或檢查的程式或引擎版本和現在不同時是 ``unchecked``；做完但有一項超過上限
            才是 ``failed``。
        """
        card = _card(card_id)
        last = self.store.last_check(card.id)
        if last is None or last["status"] != "done":
            return "unchecked", last  # 沒做完（例如中途重新啟動）不算沒過，下一次送出實驗時會再檢查
        if last["fingerprint"] != runner.code_fingerprint() or last["versions"] != runner.working_versions():
            return "unchecked", last
        checks: List[Json] = last["result"]["checks"]  # type: ignore[index,assignment]
        return (card.level if all(check["passed"] for check in checks) else "failed"), last

    # ── 算 ──

    def _work(self) -> None:
        while True:
            run_id = self._waiting.get()
            try:
                self.compute(run_id)
            except Exception as exc:  # noqa: BLE001  連原因都寫不進去（磁碟滿、資料庫被鎖住）：執行緒要留著
                raise_in_log(exc)

    def compute(self, run_id: int) -> None:
        """算一筆並寫下結果；任何錯誤都記在那一筆，不讓執行緒停掉。"""
        run = self.store.get(run_id)
        if run is None or not self.store.start(run_id):
            return  # 排隊時被刪掉了
        began = time.monotonic()
        try:
            card = _card(str(run["card"]))
            if run["kind"] == "check":
                checks, versions = card.check()
                result: Json = {"checks": checks}
            else:
                result, versions = card.compute(run["inputs"])  # type: ignore[arg-type]
                if run["rerun_of"] is not None:
                    result["same_as"] = self._compare(int(run["rerun_of"]), result, versions)  # type: ignore[call-overload]
            self.store.finish(run_id, result, versions, runner.code_fingerprint(), time.monotonic() - began)
        except (EngineError, CatalogError, NotFoundError) as exc:
            self.store.fail(run_id, str(exc))
        except Exception as exc:  # noqa: BLE001  執行緒要繼續服務下一筆；原因留在這一筆與伺服器的紀錄
            self.store.fail(run_id, f"程式錯誤：{type(exc).__name__}: {exc}"[:500])
            raise_in_log(exc)

    def _compare(self, original_id: int, result: Json, versions: Mapping[str, object]) -> Json:
        """重跑的結果和原來的比。"""
        original = self.store.get(original_id)
        if original is None or original["result"] is None:
            return {"id": original_id, "identical": None, "difference": None, "same_versions": None}
        before = {key: value for key, value in original["result"].items() if key != "same_as"}  # type: ignore[attr-defined]
        same_shape, gap = largest_difference(before, result)
        return {"id": original_id, "identical": same_shape and gap <= SAME_RESULT,
                "difference": gap if same_shape else None, "same_versions": original["versions"] == dict(versions)}


def _card(card_id: str) -> Card:
    if card_id not in CARDS:
        raise NotFoundError(f"沒有這張題目卡：{card_id[:80]}")
    return CARDS[card_id]


def raise_in_log(exc: BaseException) -> None:
    """把沒料到的錯誤印到伺服器的紀錄。"""
    import traceback

    print("[research] 沒料到的錯誤：\n" + "".join(traceback.format_exception(exc)))
