"""風場的機組座標：風場設定的 ``layout``（WMOM-20261223-02）。

``layout`` 以前什麼都收、存了也沒有人讀，即時風場的尾流一律照內建的兩排排列算。這裡定下它的格式、檢查輸入，並換成
尾流模型用的公尺座標::

    {"positions": [{"x_m": 0, "y_m": 0}, {"x_m": 0, "y_m": 600}]}             # 公尺：x 向東、y 向北，原點任意
    {"positions": [{"lat": 20.00, "lon": 125.00}, {"lat": 20.01, "lon": 125.00}]}   # WGS84 經緯度

每一台一筆、整份用同一種座標；依 WT001、WT002…的順序，或每一筆都帶 ``turbine_id``（順序不拘）。``{}``＝沒有座標，
尾流用內建排列（``wind_field.builtin_farm_layout``）。

存進風場的是檢查過、排好順序的原座標——經緯度照樣留著，之後畫地圖要用；公尺座標在建模擬器時才換算。座標跟著風場設定，
登入的人都看得到；不進對外 API、資料包與回放。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from server.input_checks import MAX_TURBINES, InputError, is_number, shown
from simulator.physics.wind_field import TurbinePosition

# 風場裡最遠的兩台：再大就不是一座風場了，多半是座標打錯（少一位、經緯度填反）。也讓陣風走完整座風場的時間
# 有上限——風場模型在那之前一直留著它
MAX_FARM_EXTENT_M: float = 50_000.0

# 兩份座標的「同一個位置」：四捨五入與換算的誤差遠小於它，相鄰機組的間距遠大於它（:func:`same_layout`）
SAME_PLACE_M: float = 50.0

_METRES: Tuple[str, str] = ("x_m", "y_m")
_DEGREES: Tuple[str, str] = ("lat", "lon")
# 絕對值的上限；公尺座標的 10,000 km 夠放 TWD97、UTM 這類平面座標的數字。帶分帶號的東距（例如 CGCS2000 的 4,050 萬）
# 要先去掉帶號；Web Mercator 的「公尺」會隨緯度放大，不能用
_LIMITS: Dict[str, float] = {"lat": 90.0, "lon": 180.0, "x_m": 1e7, "y_m": 1e7}

Row = Tuple[object, Tuple[float, float]]   # 一筆座標：(turbine_id——沒寫是 None, 兩個座標值)

# WGS84 橢球的長半徑與第一離心率平方
_WGS84_A = 6_378_137.0
_WGS84_E2 = 6.694_379_990_14e-3


@dataclass(frozen=True)
class FarmLayout:
    """檢查過的機組座標。

    Attributes:
        stored: 存進風場設定的內容（``layout`` 的標準寫法：依機組順序、每一筆都有 ``turbine_id``、原來那一種座標）。
        positions: 公尺座標，WT001 起；經緯度換算的以風場中心為原點。
    """

    stored: Dict[str, object]
    positions: Tuple[TurbinePosition, ...]


def parse_layout(raw: object) -> Optional[FarmLayout]:
    """檢查 ``layout`` 並換成公尺座標。

    Args:
        raw: API 收到的、或風場設定裡存的 ``layout``。

    Returns:
        檢查過的座標；沒有座標（``None`` 或 ``{}``）時是 None。

    Raises:
        InputError: 格式不對、座標不是數字、超出範圍，或整座風場大得不合理。
    """
    if raw is None or raw == {}:
        return None
    if not isinstance(raw, Mapping):
        raise InputError(f"layout 必須是物件，例如 {{\"positions\": [{{\"x_m\": 0, \"y_m\": 0}}]}}（收到 {shown(raw)}）")
    unknown = sorted(set(raw) - {"positions"})
    if unknown:
        raise InputError(f"layout 只有 positions 這個欄位（收到 {', '.join(shown(key) for key in unknown[:5])}）")
    items = raw.get("positions")
    if not isinstance(items, list) or not items:
        raise InputError("layout.positions 必須是清單，每一台機組一筆（要拿掉座標時，layout 給 {}）")
    if len(items) > MAX_TURBINES:
        raise InputError(f"layout.positions 最多 {MAX_TURBINES} 筆（收到 {len(items)} 筆）")

    keys = _DEGREES if isinstance(items[0], Mapping) and set(_DEGREES) & set(items[0]) else _METRES
    rows = [_checked_row(item, index, keys) for index, item in enumerate(items, start=1)]
    pairs = [pair for _, pair in _in_turbine_order(rows)]
    metres = _to_metres(pairs) if keys == _DEGREES else np.array([[x, y, 0.0] for x, y in pairs])
    if len(pairs) > 1:
        first, second, farthest = _extreme_pair(metres, farthest=True)
        if farthest > MAX_FARM_EXTENT_M:
            raise InputError(f"{first} 和 {second} 相距 {math.ceil(farthest) / 1000:g} km，一座風場最多 "
                             f"{MAX_FARM_EXTENT_M / 1000:.0f} km：請檢查座標（少打一位、經緯度填反？）")
    return FarmLayout(
        stored={"positions": [{"turbine_id": _turbine_id(index), keys[0]: a, keys[1]: b}
                              for index, (a, b) in enumerate(pairs, start=1)]},
        positions=tuple(TurbinePosition(x=float(x), y=float(y)) for x, y, _ in metres))


def stored_layout(raw: object, turbine_count: int) -> Optional[FarmLayout]:
    """風場設定裡存的座標；沒有座標時是 None。

    存進去之前都檢查過，讀不懂或筆數不對的只會是檢查之前存的（以前 ``layout`` 什麼都收）、或手改的資料庫。

    Args:
        raw: 風場設定的 ``layout``。
        turbine_count: 風場的機組數。

    Returns:
        可以用的座標。

    Raises:
        InputError: 讀不懂，或筆數和機組數不同。
    """
    layout = parse_layout(raw)
    if layout is not None and len(layout.positions) != turbine_count:
        raise InputError(f"座標有 {len(layout.positions)} 筆、機組有 {turbine_count} 台")
    return layout


def usable_layout(raw: object, turbine_count: int) -> Optional[FarmLayout]:
    """同 :func:`stored_layout`，但用不上時也是 None（模擬器會改用內建排列）。"""
    try:
        return stored_layout(raw, turbine_count)
    except InputError:
        return None


def check_layout_fits(layout: Optional[FarmLayout], turbine_count: int, rotor_diameter: float) -> None:
    """座標和這座風場對得上：一台一筆，而且放得下這個機型的轉子。

    Args:
        layout: 檢查過的座標；None＝沒有座標，不檢查。
        turbine_count: 風場的機組數。
        rotor_diameter: 機型的轉子直徑（公尺）。

    Raises:
        InputError: 筆數不同，或有兩台太近。
    """
    if layout is None:
        return
    if len(layout.positions) != turbine_count:
        raise InputError(f"layout.positions 有 {len(layout.positions)} 筆，這座風場有 {turbine_count} 台機組："
                         "每一台要剛好一筆。要不同台數的風場，請另建一座")
    check_spacing(layout.positions, rotor_diameter)


def check_spacing(positions: Optional[Sequence[TurbinePosition]], rotor_diameter: float) -> None:
    """任兩台機組至少要隔一個轉子直徑——再近葉片就掃在一起，不可能是真的位置。

    Args:
        positions: 公尺座標，WT001 起；None＝沒有座標，不檢查。
        rotor_diameter: 機型的轉子直徑（公尺）。

    Raises:
        InputError: 有兩台太近。
    """
    if positions is None or len(positions) < 2:
        return
    first, second, nearest = _extreme_pair(np.array([[p.x, p.y, 0.0] for p in positions]), farthest=False)
    if nearest < rotor_diameter:
        raise InputError(f"{first} 和 {second} 只相距 {math.floor(nearest * 10) / 10:.1f} m，比轉子直徑 {rotor_diameter:g} m 還近："
                         "請檢查座標或機型")


def same_layout(first: Optional[FarmLayout], second: Optional[FarmLayout]) -> bool:
    """兩份座標是不是同一座風場的排列：台數一樣，以各自的重心為原點時每一台都在同一個位置（WMOM-20261229-01）。

    公尺座標的原點是任意的、經緯度的以風場中心為原點，所以先各自置中再比。

    Args:
        first: 檢查過的座標；None＝沒有座標。
        second: 同上。

    Returns:
        對得上時是 True；任一邊沒有座標時是 False。
    """
    if first is None or second is None or len(first.positions) != len(second.positions):
        return False
    a, b = (np.array([[p.x, p.y] for p in layout.positions]) for layout in (first, second))
    apart = np.linalg.norm((a - a.mean(axis=0)) - (b - b.mean(axis=0)), axis=1)
    return bool(apart.max() <= SAME_PLACE_M)


def positions_record(positions: Optional[Sequence[TurbinePosition]]) -> Optional[List[List[float]]]:
    """記進 session 設定的座標：``[[東, 北], …]``（公尺、到小數一位），WT001 起。

    風場的座標之後可以改，已經產生的歷史不會跟著變；記下來才查得到那一段是照什麼排列算的。None＝內建排列（它只由
    機組數與轉子直徑決定）。
    """
    return None if positions is None else [[round(p.x, 1), round(p.y, 1)] for p in positions]


def _turbine_id(index: int) -> str:
    return f"WT{index:03d}"


def _checked_row(item: object, index: int, keys: Tuple[str, str]) -> Row:
    """檢查一筆座標。"""
    where = f"layout.positions 第 {index} 筆"
    if not isinstance(item, Mapping):
        raise InputError(f"{where}必須是物件，例如 {{\"x_m\": 0, \"y_m\": 600}} 或 {{\"lat\": 20.0, \"lon\": 125.0}}"
                         f"（收到 {shown(item)}）")
    given = set(item) - {"turbine_id"}
    if given != set(keys):
        raise InputError(f"{where}要有 {keys[0]} 和 {keys[1]}，另外只能有 turbine_id（整份用同一種座標：x_m、y_m 或 "
                         f"lat、lon），收到的是 {shown(', '.join(sorted(map(str, given))) or '空的', 80)}")
    values = []
    for key in keys:
        value = item[key]
        if not is_number(value):
            raise InputError(f"{where}的 {key} 必須是數字（收到 {shown(value)}）")
        if abs(value) > _LIMITS[key]:
            raise InputError(f"{where}的 {key} 必須在 −{_LIMITS[key]:,.0f} 到 {_LIMITS[key]:,.0f} 之間（收到 {shown(value)}）")
        values.append(float(value))
    return item.get("turbine_id"), (values[0], values[1])


def _in_turbine_order(rows: List[Row]) -> List[Row]:
    """依 WT001、WT002…排好；都沒寫 ``turbine_id`` 時照清單的順序。"""
    ids = [turbine_id for turbine_id, _ in rows]
    if all(turbine_id is None for turbine_id in ids):
        return rows
    expected = [_turbine_id(index) for index in range(1, len(rows) + 1)]
    if not all(isinstance(turbine_id, str) for turbine_id in ids) or sorted(map(str, ids)) != expected:
        raise InputError(f"layout.positions 的 turbine_id 要是 {expected[0]} 到 {expected[-1]} 各一筆，"
                         "或全部不寫（依清單的順序）")
    return sorted(rows, key=lambda row: str(row[0]))


def _to_metres(lat_lon: Sequence[Tuple[float, float]]) -> np.ndarray:
    """WGS84 經緯度 → 風場中心切平面上的公尺座標（東、北、上），以風場中心為原點。

    先換成地心座標再投影，方位以風場中心的正北為準；50 km 以內的距離誤差不到 1 m。
    """
    lat, lon = np.radians(np.array(lat_lon, dtype=float)).T
    normal_radius = _WGS84_A / np.sqrt(1.0 - _WGS84_E2 * np.sin(lat) ** 2)
    earth_centred = np.stack([normal_radius * np.cos(lat) * np.cos(lon),
                              normal_radius * np.cos(lat) * np.sin(lon),
                              normal_radius * (1.0 - _WGS84_E2) * np.sin(lat)], axis=1)
    centre = earth_centred.mean(axis=0)
    lat0, lon0 = float(lat.mean()), math.atan2(centre[1], centre[0])
    axes = np.array([
        [-math.sin(lon0), math.cos(lon0), 0.0],                                                       # 東
        [-math.sin(lat0) * math.cos(lon0), -math.sin(lat0) * math.sin(lon0), math.cos(lat0)],         # 北
        [math.cos(lat0) * math.cos(lon0), math.cos(lat0) * math.sin(lon0), math.sin(lat0)],           # 上
    ])
    return (earth_centred - centre) @ axes.T


def _extreme_pair(points: np.ndarray, farthest: bool) -> Tuple[str, str, float]:
    """最遠（或最近）的兩台機組與它們的距離（公尺）；至少要有兩台。"""
    distances = np.linalg.norm(points[:, None, :] - points[None, :, :], axis=2)
    rows, columns = np.triu_indices(len(points), k=1)
    values = distances[rows, columns]
    at = int(values.argmax() if farthest else values.argmin())
    return _turbine_id(int(rows[at]) + 1), _turbine_id(int(columns[at]) + 1), float(values[at])
