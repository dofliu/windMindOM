"""研究台用的風場、機型、風：公開的參考資料（``data/``），加上伺服器登記的風場。

每一份都有出處（``source``）。沒有公開出處的曲線（``citable=False``）照樣可以算，但結果一律標「示範」——Z72 的功率與
推力曲線就是這樣（劉老師 2027-01-02：沒有可以引用的出處）。同樣 2 MW、有公開曲線的是 V80。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple

DATA_DIR = Path(__file__).resolve().parent / "data"

# 沒有另外選機型時，伺服器的風場是 Z72 就用這一條
Z72_TURBINE_ID = "z72_assumed"
# 伺服器的風場在研究台的 id（和參考風場分開，不會撞名）
REGISTRY_PREFIX = "farm:"


class CatalogError(ValueError):
    """沒有這座風場、這個機型、這份風的資料，或資料不能用；訊息是給使用者看的。"""


@dataclass(frozen=True)
class Source:
    """資料的出處。"""

    text: str
    url: Optional[str]
    license: Optional[str]

    def as_dict(self) -> Dict[str, Optional[str]]:
        return {"text": self.text, "url": self.url, "license": self.license}


@dataclass(frozen=True)
class TurbineType:
    """一個機型的功率與推力曲線。

    Attributes:
        citable: 曲線有公開的出處、可以引用。False＝假設的，結果只能當示範。
        wind_speed: m/s，遞增；曲線外（切入以下、切出以上）不發電。
    """

    id: str
    name_zh: str
    name_en: str
    rated_kw: float
    rotor_diameter_m: float
    hub_height_m: float
    citable: bool
    source: Source
    wind_speed: Tuple[float, ...]
    power_kw: Tuple[float, ...]
    ct: Tuple[float, ...]

    def job(self) -> Dict[str, object]:
        """給引擎的內容。"""
        return {"name": self.id, "rotor_diameter_m": self.rotor_diameter_m, "hub_height_m": self.hub_height_m,
                "wind_speed": list(self.wind_speed), "power_kw": list(self.power_kw), "ct": list(self.ct)}


@dataclass(frozen=True)
class WindResource:
    """一份風的統計：12 個風向（0°＝北風，每 30°）各自的機率與 Weibull 參數，紊流強度隨風速。"""

    id: str
    name_zh: str
    name_en: str
    source: Source
    reference_height_m: float
    sector_probability: Tuple[float, ...]
    weibull_a: Tuple[float, ...]
    weibull_k: Tuple[float, ...]
    ti_wind_speed: Tuple[float, ...]
    ti: Tuple[float, ...]


@dataclass(frozen=True)
class ResearchFarm:
    """一座風場的座標（公尺，x 向東、y 向北）。

    Attributes:
        turbine / wind: 這座風場原本的機型與風；None＝使用者要自己選。
        published_net_aep_gwh: 公布的年發電量（扣掉尾流），用來檢查算得對不對。
    """

    id: str
    name_zh: str
    name_en: str
    positions_m: Tuple[Tuple[float, float], ...]
    turbine: Optional[str]
    wind: Optional[str]
    source: Source
    published_net_aep_gwh: Optional[float] = None


@dataclass(frozen=True)
class RegistryFarm:
    """伺服器登錄裡有座標的一座風場（由伺服器轉好，這個模組不認得監控那邊的型別）。"""

    farm_id: str
    name: str
    positions_m: Tuple[Tuple[float, float], ...]
    rated_kw: float
    rotor_diameter_m: float


_registry_farms: Optional[Callable[[], Sequence[RegistryFarm]]] = None


def set_registry_farms(provider: Optional[Callable[[], Sequence[RegistryFarm]]]) -> None:
    """伺服器開機時登記「有座標的風場有哪些」；None＝取消。"""
    global _registry_farms
    _registry_farms = provider


def _load(folder: str) -> List[Mapping[str, object]]:
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted((DATA_DIR / folder).glob("*.json"))]


def _source(raw: object) -> Source:
    assert isinstance(raw, Mapping)
    return Source(text=str(raw["text"]), url=raw["url"], license=raw["license"])


@lru_cache(maxsize=1)
def turbines() -> Dict[str, TurbineType]:
    """所有機型，有出處的排前面。"""
    items = [TurbineType(id=str(d["id"]), name_zh=str(d["name_zh"]), name_en=str(d["name_en"]),
                         rated_kw=float(d["rated_kw"]), rotor_diameter_m=float(d["rotor_diameter_m"]),  # type: ignore[arg-type]
                         hub_height_m=float(d["hub_height_m"]), citable=bool(d["citable"]),  # type: ignore[arg-type]
                         source=_source(d["source"]), wind_speed=tuple(d["wind_speed"]),  # type: ignore[arg-type]
                         power_kw=tuple(d["power_kw"]), ct=tuple(d["ct"])) for d in _load("turbines")]  # type: ignore[arg-type]
    return {t.id: t for t in sorted(items, key=lambda t: not t.citable)}


@lru_cache(maxsize=1)
def winds() -> Dict[str, WindResource]:
    """所有風的資料。"""
    return {str(d["id"]): WindResource(
        id=str(d["id"]), name_zh=str(d["name_zh"]), name_en=str(d["name_en"]), source=_source(d["source"]),
        reference_height_m=float(d["reference_height_m"]),  # type: ignore[arg-type]
        **{key: tuple(d[key]) for key in ("sector_probability", "weibull_a", "weibull_k", "ti_wind_speed", "ti")},  # type: ignore[arg-type]
    ) for d in _load("winds")}


@lru_cache(maxsize=1)
def reference_farms() -> Dict[str, ResearchFarm]:
    """公開的參考風場。"""
    return {str(d["id"]): ResearchFarm(
        id=str(d["id"]), name_zh=str(d["name_zh"]), name_en=str(d["name_en"]),
        positions_m=tuple((float(x), float(y)) for x, y in d["positions_m"]),  # type: ignore[union-attr]
        turbine=str(d["turbine"]), wind=str(d["wind"]), source=_source(d["source"]),
        published_net_aep_gwh=d["published_net_aep_gwh"],  # type: ignore[arg-type]
    ) for d in _load("farms")}


def farms() -> Dict[str, ResearchFarm]:
    """參考風場，加上伺服器登錄裡有座標的風場。"""
    found = dict(reference_farms())
    z72 = turbines()[Z72_TURBINE_ID]
    for farm in (_registry_farms() if _registry_farms else ()):
        is_z72 = abs(farm.rated_kw - z72.rated_kw) < 1 and abs(farm.rotor_diameter_m - z72.rotor_diameter_m) < 0.5
        found[REGISTRY_PREFIX + farm.farm_id] = ResearchFarm(
            id=REGISTRY_PREFIX + farm.farm_id, name_zh=farm.name, name_en=farm.name, positions_m=farm.positions_m,
            turbine=Z72_TURBINE_ID if is_z72 else None, wind=None,
            source=Source(text="windMindOM 裡的風場座標", url=None, license=None))
    return found


def get_farm(farm_id: str) -> ResearchFarm:
    """一座風場；沒有就丟 :class:`CatalogError`。"""
    found = farms().get(farm_id)
    if found is None:
        raise CatalogError(f"沒有這座風場，或它沒有座標：{farm_id[:80]}")
    return found


def get_turbine(turbine_id: str) -> TurbineType:
    """一個機型；沒有就丟 :class:`CatalogError`。"""
    if turbine_id not in turbines():
        raise CatalogError(f"沒有這個機型：{turbine_id[:80]}")
    return turbines()[turbine_id]


def get_wind(wind_id: str) -> WindResource:
    """一份風的資料；沒有就丟 :class:`CatalogError`。"""
    if wind_id not in winds():
        raise CatalogError(f"沒有這份風的資料：{wind_id[:80]}")
    return winds()[wind_id]
