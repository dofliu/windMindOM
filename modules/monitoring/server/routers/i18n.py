"""i18n API — SCADA tag labels in multiple languages."""

from fastapi import APIRouter, Depends, Request
from modules.auth.dependencies import require_authenticated, resolve_actor_when_enforced
from server.answer_access import hide_internal_tags, sees_answers, visible_tags

router = APIRouter(prefix="/api/i18n", tags=["i18n"])


@router.get(
    "/tags",
    # WMOM-20260716-05h-2：監控檢視＝任何登入者。enforce=false 放行。
    dependencies=[Depends(require_authenticated())],
)
async def get_tag_labels(request: Request, lang: str = "en"):
    """Get SCADA tag labels in the specified language (en, zh).

    強制登入時主管與管理員以外的角色拿不到模擬器內部量的 tag（WMOM-20261210-16）：他們的讀值裡本來就沒有
    這些量，清單裡列出來，歷史 / 趨勢頁的 tag 選單會多出選了也是空的項目。
    """
    from simulator.physics import SCADA_REGISTRY
    labels = SCADA_REGISTRY.labels(lang)
    return labels if sees_answers(resolve_actor_when_enforced(request)) else hide_internal_tags(labels)


@router.get(
    "/tags/all",
    # WMOM-20260716-05h-2：監控檢視＝任何登入者。enforce=false 放行。
    dependencies=[Depends(require_authenticated())],
)
async def get_all_tag_labels(request: Request):
    """Get full i18n dict: {tag_id: {en: ..., zh: ...}}（內部量同 ``/tags``：只給主管與管理員）。"""
    from simulator.physics import SCADA_REGISTRY
    labels = SCADA_REGISTRY.to_i18n_dict()
    return labels if sees_answers(resolve_actor_when_enforced(request)) else hide_internal_tags(labels)


@router.get(
    "/tags/registry",
    # WMOM-20260716-05h-2：監控檢視＝任何登入者。enforce=false 放行。
    dependencies=[Depends(require_authenticated())],
)
async def get_tag_registry(request: Request):
    """Get full tag registry with OPC tags, Modbus addresses, units, and ranges.

    內部量同 ``/tags``：只給主管與管理員（它們的 ``sim_min`` / ``sim_max`` 是模型的範圍）。
    """
    from simulator.physics import SCADA_REGISTRY
    tags = SCADA_REGISTRY.all_tags
    if not sees_answers(resolve_actor_when_enforced(request)):
        shown = set(visible_tags(t.id for t in tags))
        tags = [t for t in tags if t.id in shown]
    return [
        {
            "id": t.id,
            "opc_tag": t.opc_tag,
            "subsystem": t.subsystem,
            "data_type": t.data_type,
            "unit": t.unit,
            "label_en": t.label_en,
            "label_zh": t.label_zh,
            "modbus_reg": t.modbus_reg,
            "sim_min": t.sim_min,
            "sim_max": t.sim_max,
        }
        for t in tags
    ]
