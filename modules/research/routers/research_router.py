"""研究台的端點（WMOM-20270102-01）。

| Method | Path                          | 做什麼                                   |
|--------|-------------------------------|------------------------------------------|
| GET    | /api/research                 | 題目卡、可以選的風場 / 機型 / 風、引擎   |
| GET    | /api/research/runs            | 實驗清單（摘要，新的在前）               |
| GET    | /api/research/runs/{id}       | 一次實驗的全部：輸入、結果、版本         |
| POST   | /api/research/runs            | 送出一次實驗（排隊，背景算）             |
| POST   | /api/research/runs/{id}/rerun | 照同一份輸入再算一次，和原來的比         |
| POST   | /api/research/cards/{id}/check | 重新檢查一張卡                          |
| DELETE | /api/research/runs/{id}       | 刪掉一次實驗（主管）                     |

登入的人都能用：研究台只試算，輸入是公開的參考資料與風場座標（``GET /api/farms`` 本來就看得到），不含即時風場的狀態，
也沒有故障的答案。端點都是同步函式（FastAPI 放到執行緒池跑）：第一次問引擎版本要開子行程。
"""

from __future__ import annotations

import threading
from typing import Annotated, Dict, List, Mapping, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from modules.auth.dependencies import require_authenticated, require_role, resolve_actor_when_enforced
from modules.auth.roles import Role
from modules.research import catalog, runner
from modules.research.card import nearest_spacing
from modules.research.cards import CARDS
from modules.research.catalog import CatalogError
from modules.research.runner import EngineError
from modules.research.service import BusyError, NotFoundError, ResearchService
from modules.research.store import Json, ResearchStore, default_path
from modules.research.yaw_card import WORTH_PCT, row_direction

router = APIRouter(prefix="/api/research", tags=["research"], dependencies=[Depends(require_authenticated())])

_MAX_ID = 2 ** 62  # SQLite 的整數上限以內
RunId = Annotated[int, Path(ge=1, le=_MAX_ID)]

_service: Optional[ResearchService] = None
_service_lock = threading.Lock()


def get_service() -> ResearchService:
    """這個伺服器的研究台；第一次用到才開 ``research.db``。"""
    global _service
    with _service_lock:
        if _service is None:
            store = ResearchStore(default_path())
            store.abandon_unfinished()
            _service = ResearchService(store)
        return _service


def set_service(service: Optional[ResearchService]) -> None:
    """換一個研究台（測試用）；None＝下次重新建。"""
    global _service
    with _service_lock:
        _service = service


class RunRequest(BaseModel):
    """送出一次實驗。"""

    model_config = ConfigDict(extra="forbid")

    card: str = Field(max_length=80)
    title: str = Field(default="", max_length=120)
    params: Dict[str, object]


def _actor_name(request: Request) -> Optional[str]:
    actor = resolve_actor_when_enforced(request)
    return actor.name or actor.id if actor else None


def _summary(run: Mapping[str, object]) -> Json:
    """清單上的一列：不帶座標與逐台的結果。"""
    inputs: Mapping[str, object] = run["inputs"]  # type: ignore[assignment]
    result: Optional[Mapping[str, object]] = run["result"]  # type: ignore[assignment]
    item: Json = {key: run[key] for key in ("id", "card", "title", "status", "created_at", "created_by", "rerun_of",
                                            "seconds", "error")}
    item["farms"] = [{key: farm[key] for key in ("id", "name_zh", "name_en")} for farm in inputs["farms"]]  # type: ignore[union-attr]
    item["turbine"] = {key: inputs["turbine"][key] for key in ("id", "name_zh", "name_en", "citable")}  # type: ignore[index]
    item["wind"] = {key: value for key, value in inputs["wind"].items()  # type: ignore[union-attr]
                    if key in ("kind", "wind_id", "name_zh", "name_en", "step_deg", "direction_deg", "speed_m_s", "ti",
                               "wobble_deg")}
    item["losses_pct"] = [{model["id"]: model["loss_pct"] for model in farm["models"]}
                          for farm in result["farms"]] if result else None  # type: ignore[union-attr]
    yaw: Optional[Mapping[str, object]] = result.get("yaw") if result else None  # type: ignore[assignment]
    if yaw is not None:  # 偏航卡：先看的那個角度，每個模型多發多少；有沒有哪個模型、哪個角度算出多發
        at = inputs["yaw"]["angles_deg"].index(yaw["angle_deg"])  # type: ignore[index]
        item["yaw"] = {"angle_deg": yaw["angle_deg"], "agreed": yaw["agreed"],
                       "any_gain": any(max(model["gain_pct"]) > WORTH_PCT for model in yaw["models"]),  # type: ignore[attr-defined]
                       "gain_pct": {model["id"]: model["gain_pct"][at] for model in yaw["models"]}}  # type: ignore[attr-defined]
    item["same_as"] = result.get("same_as") if result else None
    return item


def _row_direction(farm: catalog.ResearchFarm) -> Optional[int]:
    """沿著整排吹的風向；機型沒有曲線的風場用間距估直徑（間距大多是直徑的 5 倍左右）。"""
    if len(farm.positions_m) < 2:
        return None
    diameter = catalog.get_turbine(farm.turbine).rotor_diameter_m if farm.turbine else nearest_spacing(farm.positions_m) / 5
    return row_direction(farm.positions_m, diameter)


@router.get("")
def overview() -> Json:
    """題目卡與它們的標示、可以選的風場 / 機型 / 風、裝了哪些引擎。"""
    service = get_service()
    engines: List[Json] = []
    for engine in runner.ENGINES:
        try:
            versions, error = runner.engine_versions(engine), None
        except EngineError as exc:
            versions, error = None, str(exc)
        engines.append({"id": engine, "versions": versions, "error": error})
    cards: List[Json] = []
    for card in CARDS.values():
        state, check = service.card_state(card.id)
        cards.append({
            "id": card.id, "name_zh": card.name_zh, "name_en": card.name_en, "question_zh": card.question_zh,
            "question_en": card.question_en, "scope_zh": card.scope_zh, "scope_en": card.scope_en, "state": state,
            "baseline_model": card.baseline,
            "check": {key: check[key] for key in ("status", "created_at", "error", "versions", "result")} if check else None,
        })
    return {
        "cards": cards, "engines": engines,
        "models": [{"id": m.id, "engine": m.engine, "name_zh": m.name_zh, "name_en": m.name_en} for m in runner.MODELS],
        "farms": [{"id": f.id, "name_zh": f.name_zh, "name_en": f.name_en, "turbines": len(f.positions_m),
                   "turbine": f.turbine, "wind": f.wind, "row_direction_deg": _row_direction(f),
                   "source": f.source.as_dict()} for f in catalog.farms().values()],
        "turbines": [{"id": t.id, "name_zh": t.name_zh, "name_en": t.name_en, "rated_kw": t.rated_kw,
                      "rotor_diameter_m": t.rotor_diameter_m, "hub_height_m": t.hub_height_m, "citable": t.citable,
                      "source": t.source.as_dict()} for t in catalog.turbines().values()],
        "winds": [{"id": w.id, "name_zh": w.name_zh, "name_en": w.name_en, "source": w.source.as_dict()}
                  for w in catalog.winds().values()],
    }


@router.get("/runs")
def list_runs(limit: int = Query(50, ge=1, le=200), before: Optional[int] = Query(None, ge=1, le=_MAX_ID)) -> Json:
    """實驗清單，新的在前；``before`` 是上一頁最後一筆的編號。"""
    return {"runs": [_summary(run) for run in get_service().store.list_runs(limit, before)]}


@router.get("/runs/{run_id}")
def get_run(run_id: RunId) -> Json:
    """一次實驗的全部內容。"""
    run = get_service().store.get(run_id)
    if run is None or run["kind"] != "run":
        raise HTTPException(404, f"沒有第 {run_id} 號實驗")
    return run


@router.post("/runs", status_code=202)
def start_run(body: RunRequest, request: Request) -> Json:
    """送出一次實驗；這張卡用目前的引擎版本還沒檢查過時，會先自動檢查一次。"""
    try:
        run_id = get_service().submit(body.card, body.params, body.title.strip(), _actor_name(request))
    except ValidationError as exc:
        raise HTTPException(422, [{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors()]) from exc
    except CatalogError as exc:
        raise HTTPException(422, str(exc)) from exc
    except (EngineError, NotFoundError, BusyError) as exc:
        raise _http_error(exc) from exc
    return {"id": run_id}


@router.post("/runs/{run_id}/rerun", status_code=202)
def rerun(run_id: RunId, request: Request) -> Json:
    """照同一份輸入再算一次。"""
    try:
        return {"id": get_service().rerun(run_id, _actor_name(request))}
    except (NotFoundError, BusyError) as exc:
        raise _http_error(exc) from exc


@router.post("/cards/{card_id}/check", status_code=202)
def check_card(card_id: str) -> Json:
    """重新檢查一張卡（兩關）；已經在檢查時不會再排一次。"""
    try:
        return {"id": get_service().request_check(card_id)}
    except (NotFoundError, BusyError) as exc:
        raise _http_error(exc) from exc


@router.delete("/runs/{run_id}", dependencies=[Depends(require_role(Role.SUPERVISOR))])
def delete_run(run_id: RunId) -> Json:
    """刪掉一次實驗；正在算的不能刪。"""
    if get_service().store.delete(run_id):
        return {"deleted": run_id}
    run = get_service().store.get(run_id)
    if run is None or run["kind"] != "run":
        raise HTTPException(404, f"沒有第 {run_id} 號實驗")
    raise HTTPException(409, "正在計算，算完再刪")


def _http_error(exc: Exception) -> HTTPException:
    if isinstance(exc, NotFoundError):
        return HTTPException(404, str(exc))
    return HTTPException(429 if isinstance(exc, BusyError) else 503, str(exc))
