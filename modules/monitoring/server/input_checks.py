"""設定類端點的輸入檢查（WMOM-20261210-06）。

完整功能測試發現設定類端點幾乎不檢查輸入：``POST /api/config/simulation {"turbineCount": -1}`` 讓即時模擬停掉、
批次的 ``time_step=0`` 回 500、風速 −5 / 1e9、機組規格的額定功率 −1 或字串 ``"x"`` 都回 200（之後模擬器在 Live
執行緒裡出錯）。這裡放這些端點共用的上下限與檢查：

- 上下限常數：``server/models.py`` 的 Pydantic 模型與手寫的檢查共用；
- 機組規格（``TurbineSpec`` 的欄位與型別）：``POST /api/config/turbine-spec``、建風場 / 改風場的 ``turbine_spec``；
- 收 dict 的端點：批次的時長與步長、時間倍率、建風場的機組數。

檢查不通過丟 :class:`InputError`（``ValueError``），訊息給使用者看；路由轉成 HTTP 400（和同一個端點原本的檢查
一樣）。用 Pydantic 模型的端點由 FastAPI 回 422——伺服器的 422 走 :func:`validation_error_response`（請求裡有
``NaN`` / ``Infinity`` 時預設的 422 編不成 JSON、變成 500）。
"""

from __future__ import annotations

import dataclasses
import math
import typing
from typing import Dict, Mapping, Optional, Tuple

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from simulator.physics.turbine_physics import TurbineSpec

# ── 上下限 ────────────────────────────────────────────────────────────────

MAX_TURBINES: int = 100                  # 設定頁「風機數」的上限（建風場的畫面是 50）
MAX_WIND_SPEED_M_S: float = 50.0         # IEC 第 I 級的參考風速；模擬器的 profile 最高 26 m/s（storm）
MAX_TURBULENCE: float = 0.5              # 湍流強度
AMBIENT_TEMP_RANGE_C: Tuple[float, float] = (-50.0, 60.0)
MAX_BULK_HOURS: float = 8760.0           # 批次最長一年
BULK_STEP_RANGE_S: Tuple[float, float] = (1.0, 3600.0)   # 批次的步長（產生情境的畫面是 10 / 60 / 300 秒）
MAX_BULK_STEPS: int = int(8760 * 3600 / 10)              # 一年、每 10 秒一筆：步長更小時時長要短一些
TIME_SCALE_RANGE: Tuple[float, float] = (1.0, 86400.0)
GRID_FREQUENCY_SPAN: float = 0.2         # 手動的電網頻率：額定值 ±20 %（保護電驛在這之內就會動作）
GRID_VOLTAGE_MAX_RATIO: float = 2.0      # 手動的電網電壓：0（停電）到額定值的 2 倍
BETZ_LIMIT: float = 16.0 / 27.0

# 機組規格裡有物理上下限的欄位：(下限, 下限不含, 上限)。其他欄位（PLC 設定值、溫度門檻等，有的本來就是負的）
# 只要是有限的數字。所有內建的機型參數組都要在範圍內（測試會擋）。
_SPEC_BOUNDS: Dict[str, Tuple[float, bool, float]] = {
    "rated_power_kw": (0.0, True, 50_000.0),
    "rotor_diameter": (0.0, True, 400.0),
    "rotor_diameter_m": (0.0, True, 400.0),
    "hub_height": (0.0, True, 300.0),
    "cut_in_speed": (0.0, True, MAX_WIND_SPEED_M_S),
    "rated_speed": (0.0, True, MAX_WIND_SPEED_M_S),
    "cut_out_speed": (0.0, True, MAX_WIND_SPEED_M_S),
    "gear_ratio": (1.0, False, 300.0),
    "generator_efficiency": (0.0, True, 1.0),
    "generator_poles": (2.0, False, 400.0),
    "nominal_voltage": (0.0, True, 100_000.0),
    "air_density": (0.5, False, 2.0),
    "max_rotor_rpm": (0.0, True, 100.0),
    "optimal_tsr": (0.0, True, 20.0),
    "cp_max": (0.0, True, BETZ_LIMIT),
    "grid_frequency_nominal": (40.0, False, 70.0),
    "curtailment_kw": (0.0, False, 50_000.0),
}


class InputError(ValueError):
    """輸入不對；訊息給使用者看。"""


def is_number(value: object) -> bool:
    """有限的數字（int 或 float，不是 bool——``True`` 在 Python 裡是 1）。"""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _bounded(name: str, value: object, bounds: Optional[Tuple[float, bool, float]]) -> float:
    """``value`` 是有限的數字、而且在 ``bounds`` 之內；回傳 float。"""
    if not is_number(value):
        raise InputError(f"{name} 必須是數字（收到 {value!r}）")
    number = float(value)  # type: ignore[arg-type]  # is_number 檢查過
    if bounds is not None:
        low, low_open, high = bounds
        if (number <= low if low_open else number < low) or number > high:
            low_text = f"大於 {low:g}" if low_open else f"不小於 {low:g}"
            raise InputError(f"{name} 必須{low_text}、不大於 {high:g}（收到 {number:g}）")
    return number


# ── 機組規格 ─────────────────────────────────────────────────────────────

_SPEC_TYPES: Dict[str, object] = typing.get_type_hints(TurbineSpec)
SPEC_FIELDS = frozenset(f.name for f in dataclasses.fields(TurbineSpec))


def _check_range_pair(name: str, value: object) -> Tuple[float, float]:
    """``(下限, 上限)`` 的欄位（感測器的有效範圍）。"""
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise InputError(f"{name} 必須是 [下限, 上限]（收到 {value!r}）")
    low, high = (_bounded(name, part, None) for part in value)
    if low >= high:
        raise InputError(f"{name} 的下限必須小於上限（收到 {list(value)}）")
    return low, high


def _check_power_curve(value: object) -> list:
    """功率曲線：至少兩點的 ``[風速, 功率 kW]``，風速遞增、都不是負的。"""
    if not isinstance(value, (list, tuple)) or len(value) < 2:
        raise InputError("power_curve 必須是至少兩點的 [[風速, 功率 kW], ...]")
    points = []
    for point in value:
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            raise InputError(f"power_curve 的每一點必須是 [風速, 功率 kW]（收到 {point!r}）")
        speed, power = (_bounded("power_curve", part, (0.0, False, 1e6)) for part in point)
        if points and speed <= points[-1][0]:
            raise InputError("power_curve 的風速必須遞增")
        points.append((speed, power))
    return points


def check_spec_fields(values: Mapping[str, object], *, partial: bool) -> Dict[str, object]:
    """檢查機組規格的欄位：欄位名稱、型別（依 ``TurbineSpec`` 的型別標註）與物理上下限。

    Args:
        values: 欄位與值（``POST /api/config/turbine-spec`` 的內容，或建風場 / 改風場的 ``turbine_spec``）。
        partial: True＝只改有給的欄位，值是 None 的欄位不改（設定頁的空白欄位送 null）；False＝整份存起來，
            None 只能給可以是 None 的欄位（``curtailment_kw`` 等）。

    Returns:
        檢查過的欄位（感測器範圍轉成 tuple、整數欄位轉成 int；``partial`` 時不含 None 的欄位）。

    Raises:
        InputError: 不認得的欄位、型別不對或超出範圍。
    """
    if not isinstance(values, Mapping):
        raise InputError("turbine_spec 必須是 {欄位: 值}")
    cleaned: Dict[str, object] = {}
    for name, value in values.items():
        if name not in SPEC_FIELDS:
            raise InputError(f"不認得的機組規格欄位：{name}")
        expected = _SPEC_TYPES[name]
        optional = type(None) in typing.get_args(expected)
        if value is None:
            if partial:
                continue
            if not optional:
                raise InputError(f"{name} 不能是空的")
            cleaned[name] = None
            continue
        if name == "power_curve":
            cleaned[name] = _check_power_curve(value)
        elif typing.get_origin(expected) is tuple:
            cleaned[name] = _check_range_pair(name, value)
        elif expected is int:
            number = _bounded(name, value, _SPEC_BOUNDS.get(name))
            if not number.is_integer():
                raise InputError(f"{name} 必須是整數（收到 {value!r}）")
            cleaned[name] = int(number)
        else:
            cleaned[name] = _bounded(name, value, _SPEC_BOUNDS.get(name))
    return cleaned


def check_spec(spec: TurbineSpec) -> None:
    """合併之後的規格：切入 < 額定 < 切出風速。

    Raises:
        InputError: 順序不對。
    """
    if not spec.cut_in_speed < spec.rated_speed < spec.cut_out_speed:
        raise InputError(f"風速必須是 切入 < 額定 < 切出（收到 {spec.cut_in_speed:g} / {spec.rated_speed:g} / "
                         f"{spec.cut_out_speed:g} m/s）")


# ── 收 dict 的端點 ─────────────────────────────────────────────────────────


def check_turbine_count(value: object) -> int:
    """風場的機組數：1 到 :data:`MAX_TURBINES` 的整數。

    Raises:
        InputError: 不是整數或超出範圍。
    """
    if not is_number(value) or not float(value).is_integer():  # type: ignore[arg-type]  # is_number 檢查過
        raise InputError(f"turbine_count 必須是整數（收到 {value!r}）")
    count = int(value)  # type: ignore[arg-type]  # is_number 檢查過
    if not 1 <= count <= MAX_TURBINES:
        raise InputError(f"turbine_count 必須在 1–{MAX_TURBINES}（收到 {count}）")
    return count


def check_bulk_duration_and_step(body: Mapping[str, object]) -> Tuple[float, float]:
    """批次的時長（小時）與步長（秒）；沒給是 24 小時、10 秒。

    以前 ``time_step=0`` 除以零回 500，``duration_hours`` ≤ 0 回 200 卻什麼都沒產生。

    Returns:
        原本的值（整數照樣是整數：情境設定與回應裡記的是使用者給的）。

    Raises:
        InputError: 不是數字、超出範圍，或總步數超過 :data:`MAX_BULK_STEPS`。
    """
    duration = body.get("duration_hours", 24)
    step = body.get("time_step", 10.0)
    hours = _bounded("duration_hours", duration, (0.0, True, MAX_BULK_HOURS))
    seconds = _bounded("time_step", step, (BULK_STEP_RANGE_S[0], False, BULK_STEP_RANGE_S[1]))
    steps = hours * 3600.0 / seconds
    if steps > MAX_BULK_STEPS:
        raise InputError(f"總步數 {steps:,.0f} 超過上限 {MAX_BULK_STEPS:,}（一年、每 10 秒一筆）："
                         "縮短時長或加大步長")
    return duration, step  # type: ignore[return-value]  # _bounded 檢查過是數字


def check_time_scale(body: Mapping[str, object]) -> float:
    """``POST /api/config/simulation/time-scale`` 的 ``time_scale``：必填，1–86400。

    以前沒給時當作 1（``{}`` 會把倍率重設成 1）。

    Raises:
        InputError: 沒給、不是數字或超出範圍。
    """
    if "time_scale" not in body:
        raise InputError("缺少 time_scale")
    low, high = TIME_SCALE_RANGE
    return _bounded("time_scale", body["time_scale"], (low, False, high))


def check_grid_override(frequency_hz: Optional[float], voltage_v: Optional[float],
                        nominal_frequency_hz: float, nominal_voltage_v: float) -> None:
    """手動的電網頻率與電壓：頻率在額定值 ±20 %、電壓 0 到額定值的 2 倍（額定值跟著機型）。

    Raises:
        InputError: 超出範圍。
    """
    if frequency_hz is not None:
        low = nominal_frequency_hz * (1 - GRID_FREQUENCY_SPAN)
        high = nominal_frequency_hz * (1 + GRID_FREQUENCY_SPAN)
        _bounded("frequencyHz", frequency_hz, (low, False, high))
    if voltage_v is not None:
        _bounded("voltageV", voltage_v, (0.0, False, nominal_voltage_v * GRID_VOLTAGE_MAX_RATIO))


# ── 422 的回應 ────────────────────────────────────────────────────────────────


def _json_safe(value: object) -> object:
    """把 ``NaN`` / ``±Infinity`` 換成字串（JSON 沒有這些值），其他照舊。"""
    if isinstance(value, float) and not math.isfinite(value):
        return "NaN" if math.isnan(value) else ("Infinity" if value > 0 else "-Infinity")
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


async def validation_error_response(request: Request, exc: RequestValidationError) -> JSONResponse:
    """和 FastAPI 預設的 422 一樣，只是輸入裡不是有限數字的值寫成字串（伺服器在 ``server/app.py`` 登記）。

    FastAPI 預設的 422 把收到的輸入原樣放回 ``detail``；請求裡有 ``NaN`` / ``Infinity``（Python 的 ``json`` 收得下）
    時回應編不成 JSON，伺服器回 500。風速、湍流強度、故障嚴重度等欄位擋掉這些值（``allow_inf_nan=False``），
    擋下來的 422 要送得出去。

    Args:
        request: 請求（沒用到；FastAPI 的 exception handler 介面）。
        exc: 驗證錯誤。

    Returns:
        422，``{"detail": [...]}``。
    """
    return JSONResponse(status_code=422, content={"detail": _json_safe(jsonable_encoder(exc.errors()))})
