"""保護電驛協調模型（ANSI 27 / 59 / 81 / 51；WMOM-20260505-27）。

機組併網點的四類保護電驛，取代原本物理層以「每步累加」寫的電網保護限值：

- **27 低電壓** / **59 過電壓**：多段定時限（definite time），每段一個設定值與延時。
- **81 頻率**：低頻 / 過頻各兩段定時限，另加頻率變化率（ROCOF，df/dt）。
- **51 過電流**：反時限（IEC 60255-151 的 SI / VI / EI / LTI，IEEE C37.112 的 MI / VI / EI），含圓盤式的復歸。

時間一律以秒累計（``step(..., dt)``），和步長無關：原本的寫法每步加一格，批次（步長較大）比即時模擬晚好幾倍
才動作。

**協調（selectivity）**：電壓 / 頻率電驛是主保護（延時短），51 是後備（反時限、動作時間隨電流倍數縮短）。
主保護先動作、機組解聯後電流消失，51 復歸；主保護沒動作（``main_enabled=False``，例：電驛失效）時由 51 接手。
饋線端的後備 51 用同一條曲線、較大的時間倍數（TMS），和機組端的 51 之間留協調時間間隔（CTI）。

模型沒有亂數、只有純量狀態：可以 pickle（即時模擬的狀態存檔），也不影響任何感測器的亂數序列。

參考：IEC 60255-151:2009（反時限特性）、IEEE Std C37.112-2018（反時限過電流電驛特性方程式）。
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

# 電驛狀態（SCADA tag 的值）
RELAY_IDLE = 0
RELAY_PICKED_UP = 1
RELAY_OPERATED = 2

# 停機方式
ACTION_NORMAL = "normal"
ACTION_EMERGENCY = "emergency"

# 延時比較的浮點容差（dt 累加誤差）
_EPS_S = 1e-9


# ── 反時限曲線 ────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class InverseTimeCurve:
    """反時限特性：``t = TMS × (A / (M^p − 1) + B)``，M＝電流 ÷ 始動值。

    復歸（圓盤式）：``t_reset = TMS × tr / (1 − M²)``，M < 1。

    Attributes:
        name: 曲線名稱。
        a: 常數 A（秒）。
        b: 常數 B（秒；IEC 曲線為 0）。
        p: 指數。
        tr: 復歸常數（秒）。
    """

    name: str
    a: float
    b: float
    p: float
    tr: float

    def operate_time(self, multiple: float, tms: float = 1.0) -> float:
        """電流倍數固定時的動作時間（秒）；倍數 ≤ 1 不動作（無限大）。"""
        if multiple <= 1.0:
            return math.inf
        return tms * (self.a / (multiple ** self.p - 1.0) + self.b)

    def reset_time(self, multiple: float, tms: float = 1.0) -> float:
        """從完全動作復歸到零的時間（秒）；倍數 ≥ 1 不復歸（無限大）。"""
        if multiple >= 1.0:
            return math.inf
        return tms * self.tr / (1.0 - multiple ** 2)


# IEC 60255-151 表 1（A、p）；復歸常數取同標準附錄的建議值。IEEE C37.112 表 1（A、B、p、tr）
CURVES: Dict[str, InverseTimeCurve] = {
    "iec_si": InverseTimeCurve("IEC standard inverse", 0.14, 0.0, 0.02, 13.5),
    "iec_vi": InverseTimeCurve("IEC very inverse", 13.5, 0.0, 1.0, 47.3),
    "iec_ei": InverseTimeCurve("IEC extremely inverse", 80.0, 0.0, 2.0, 80.0),
    "iec_lti": InverseTimeCurve("IEC long-time inverse", 120.0, 0.0, 1.0, 120.0),
    "ieee_mi": InverseTimeCurve("IEEE moderately inverse", 0.0515, 0.114, 0.02, 4.85),
    "ieee_vi": InverseTimeCurve("IEEE very inverse", 19.61, 0.491, 2.0, 21.6),
    "ieee_ei": InverseTimeCurve("IEEE extremely inverse", 28.2, 0.1217, 2.0, 29.1),
}


# ── 電驛 ──────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class RelayTrip:
    """一次電驛動作。

    Attributes:
        function: ANSI 元件編號（``"27"`` / ``"59"`` / ``"81U"`` / ``"81O"`` / ``"81R"`` / ``"51"``）。
        stage: 第幾段（1 起算；51 與 81R 只有一段）。
        action: 停機方式（``normal`` / ``emergency``）。
        sim_time: 動作時刻（機組模擬時間，秒）。
        value: 動作當下的量測值（p.u.、Hz 或 Hz/s）。
    """

    function: str
    stage: int
    action: str
    sim_time: float
    value: float

    @property
    def cause(self) -> str:
        """給機組狀態機 / PLC 的停機原因字串。"""
        return f"relay:{self.function}:{self.stage}"


@dataclass
class DefiniteTimeStage:
    """定時限的一段。

    Attributes:
        setpoint: 設定值。
        delay_s: 延時（秒）。
        above: True＝量測值高於設定值時始動；False＝低於。
        action: 動作後的停機方式。
        reset_rate: 始動條件消失後計時器倒退的速率（秒 / 秒）；``inf``＝立刻歸零。
        timer_s: 已累計的時間（秒）。
        picked_up: 這一步始動條件是否成立。
    """

    setpoint: float
    delay_s: float
    above: bool
    action: str = ACTION_EMERGENCY
    reset_rate: float = math.inf
    timer_s: float = 0.0
    picked_up: bool = False

    def step(self, value: float, dt: float) -> bool:
        """推進一步；回傳這一步是否動作（動作後計時器歸零，條件持續時隔一個延時再動作一次）。"""
        self.picked_up = value > self.setpoint if self.above else value < self.setpoint
        if self.picked_up:
            self.timer_s += dt
            if self.timer_s + _EPS_S >= self.delay_s:
                self.timer_s = 0.0
                return True
            return False
        if math.isinf(self.reset_rate):
            self.timer_s = 0.0
        else:
            self.timer_s = max(0.0, self.timer_s - self.reset_rate * dt)
        return False


class _Relay:
    """電驛共用的狀態：始動 / 動作、動作次數、最近一次動作。"""

    function = ""

    def __init__(self) -> None:
        self.operated: bool = False
        self.trip_count: int = 0
        self.last_trip: Optional[RelayTrip] = None

    @property
    def picked_up(self) -> bool:
        raise NotImplementedError

    @property
    def status(self) -> int:
        """SCADA 用的狀態：0＝沒事、1＝始動（計時中）、2＝已動作（條件還在）。"""
        if self.operated:
            return RELAY_OPERATED
        return RELAY_PICKED_UP if self.picked_up else RELAY_IDLE

    def _record(self, trip: RelayTrip) -> RelayTrip:
        # 條件持續時電驛每隔一個延時再送一次跳脫；動作次數只在從「未動作」變成「已動作」時加一
        if not self.operated:
            self.trip_count += 1
            self.last_trip = trip
        self.operated = True
        return trip

    def reset(self) -> None:
        """清掉計時與動作狀態（動作次數與最近一次動作留著）。"""
        self.operated = False


class DefiniteTimeRelay(_Relay):
    """多段定時限電驛（27 / 59 / 81U / 81O 共用）。

    各段依序判定，最嚴重的一段排在最後；同一步有兩段動作時回報後面那一段（較嚴重），其他段的計時歸零。
    """

    def __init__(self, function: str, stages: Sequence[DefiniteTimeStage]) -> None:
        super().__init__()
        self.function = function
        self.stages: List[DefiniteTimeStage] = list(stages)

    @property
    def picked_up(self) -> bool:
        return any(stage.picked_up for stage in self.stages)

    def step(self, value: float, dt: float, sim_time: float = 0.0) -> Optional[RelayTrip]:
        """推進一步。

        Args:
            value: 量測值（電壓 p.u. 或頻率 Hz）。
            dt: 步長（秒）。
            sim_time: 機組模擬時間（秒），只用來記動作時刻。

        Returns:
            這一步的動作；沒有動作回 None。
        """
        fired: Optional[int] = None
        for index, stage in enumerate(self.stages):
            if stage.step(value, dt):
                fired = index
        if not self.picked_up and fired is None:
            self.operated = False
        if fired is None:
            return None
        for stage in self.stages:
            stage.timer_s = 0.0
        stage = self.stages[fired]
        return self._record(RelayTrip(self.function, fired + 1, stage.action, sim_time, value))

    def reset(self) -> None:
        super().reset()
        for stage in self.stages:
            stage.timer_s = 0.0
            stage.picked_up = False


class UndervoltageRelay(DefiniteTimeRelay):
    """ANSI 27：低電壓，設定值是 p.u.。"""

    def __init__(self, stages: Sequence[Tuple[float, float, str]], reset_rates: Optional[Sequence[float]] = None) -> None:
        rates = list(reset_rates or [math.inf] * len(stages))
        super().__init__("27", [DefiniteTimeStage(sp, delay, False, action, rate)
                                for (sp, delay, action), rate in zip(stages, rates)])


class OvervoltageRelay(DefiniteTimeRelay):
    """ANSI 59：過電壓，設定值是 p.u.。"""

    def __init__(self, stages: Sequence[Tuple[float, float, str]], reset_rates: Optional[Sequence[float]] = None) -> None:
        rates = list(reset_rates or [math.inf] * len(stages))
        super().__init__("59", [DefiniteTimeStage(sp, delay, True, action, rate)
                                for (sp, delay, action), rate in zip(stages, rates)])


class RocofElement(_Relay):
    """ANSI 81R：頻率變化率（df/dt）。

    變化率取前後兩步的頻率差 ÷ 步長；絕對值超過設定值、持續超過延時就動作。第一步沒有上一筆，不判定。

    限制：量到的是一步之內的平均變化率。比步長還快的頻率變化（例如一步之內跳 3 Hz）在 1 s 的步長看到 3 Hz/s、
    在批次的 5 s 子步只看到 0.6 Hz/s——這是取樣的解析度，不是計時的問題（定時限與反時限元件的動作時間和步長無關）。
    模擬器的頻率事件是幾秒到幾十秒的緩變，變化率遠低於設定值；81R 的預設值只會被比這快得多的變化觸發。
    """

    function = "81R"

    def __init__(self, setpoint_hz_s: float, delay_s: float, action: str = ACTION_EMERGENCY) -> None:
        super().__init__()
        self.stage = DefiniteTimeStage(setpoint_hz_s, delay_s, True, action)
        self._previous_hz: Optional[float] = None
        self.rocof_hz_s: float = 0.0

    @property
    def picked_up(self) -> bool:
        return self.stage.picked_up

    def step(self, frequency_hz: float, dt: float, sim_time: float = 0.0) -> Optional[RelayTrip]:
        """推進一步；回傳這一步的動作。"""
        previous, self._previous_hz = self._previous_hz, frequency_hz
        if previous is None or dt <= 0.0:
            self.rocof_hz_s = 0.0
            return None
        self.rocof_hz_s = (frequency_hz - previous) / dt
        fired = self.stage.step(abs(self.rocof_hz_s), dt)
        if not self.stage.picked_up:
            self.operated = False
        if not fired:
            return None
        return self._record(RelayTrip(self.function, 1, self.stage.action, sim_time, self.rocof_hz_s))

    def reset(self) -> None:
        super().reset()
        self.stage.timer_s = 0.0
        self.stage.picked_up = False
        self._previous_hz = None
        self.rocof_hz_s = 0.0


class InverseTimeOvercurrentRelay(_Relay):
    """ANSI 51：反時限過電流。

    以「圓盤行程」累計：每一步行程增加 ``dt ÷ t_op(M)``，到 1 就動作；電流低於始動值時依復歸特性倒退
    （``dt ÷ t_reset(M)``）。電流變動時這個積分和 IEEE C37.112 的動態方程式一致。

    Attributes:
        pickup: 始動電流（p.u.）。
        curve: 反時限曲線。
        tms: 時間倍數（time multiplier setting / time dial）。
        min_operate_s: 最短動作時間（秒；電流倍數很大時不再縮短）。
        travel: 圓盤行程（0–1）。
    """

    function = "51"

    def __init__(self, pickup: float, curve: InverseTimeCurve, tms: float = 1.0, min_operate_s: float = 0.0,
                 action: str = ACTION_EMERGENCY, function: str = "51") -> None:
        super().__init__()
        self.function = function
        self.pickup = pickup
        self.curve = curve
        self.tms = tms
        self.min_operate_s = min_operate_s
        self.action = action
        self.travel: float = 0.0
        self._picked_up: bool = False

    @property
    def picked_up(self) -> bool:
        return self._picked_up

    def operate_time(self, current: float) -> float:
        """電流固定時的動作時間（秒）。"""
        return max(self.min_operate_s, self.curve.operate_time(current / self.pickup, self.tms))

    def step(self, current: float, dt: float, sim_time: float = 0.0) -> Optional[RelayTrip]:
        """推進一步。

        Args:
            current: 電流（p.u.）。
            dt: 步長（秒）。
            sim_time: 機組模擬時間（秒）。

        Returns:
            這一步的動作；沒有動作回 None。
        """
        multiple = current / self.pickup if self.pickup > 0.0 else 0.0
        self._picked_up = multiple > 1.0
        if self._picked_up:
            self.travel += dt / self.operate_time(current)
            if self.travel + _EPS_S >= 1.0:
                self.travel = 0.0
                return self._record(RelayTrip(self.function, 1, self.action, sim_time, current))
            return None
        self.operated = False
        if self.travel > 0.0:
            self.travel = max(0.0, self.travel - dt / self.curve.reset_time(multiple, self.tms))
        return None

    def reset(self) -> None:
        super().reset()
        self.travel = 0.0
        self._picked_up = False


# ── 機組併網點的一組電驛 ──────────────────────────────────────────────────────


@dataclass(frozen=True)
class RelaySettings:
    """一台機組的電驛設定。電壓是 p.u.、頻率是相對額定值的偏差（Hz）。

    預設值沿用原本物理層的電網保護限值（WMOM-20261021-03a 校正過的）：一般段 0.87 / 1.10 p.u.、±1.0 Hz、
    4.5 s，嚴重段 0.81 / 1.15 p.u.、±1.4 Hz、1.4 s。51 的始動值 1.25 p.u.：變頻器把電流限制在額定附近，
    健康機組到不了。

    Attributes:
        uv_low_pu / uv_very_low_pu: 27 第 1 / 2 段。
        ov_high_pu / ov_very_high_pu: 59 第 1 / 2 段。
        freq_dev_hz / freq_severe_dev_hz: 81 第 1 / 2 段（低頻與過頻對稱）。
        stage1_delay_s / stage2_delay_s: 第 1 / 2 段的延時。
        stage1_reset_rate / stage2_reset_rate: 條件消失後計時倒退的速率（秒 / 秒）。
        rocof_hz_s / rocof_delay_s: 81R 的設定值與延時。
        oc_pickup_pu / oc_curve / oc_tms / oc_min_operate_s: 機組端 51。
        backup_oc_pickup_pu / backup_oc_tms: 饋線端後備 51（同一條曲線）。
    """

    uv_low_pu: float = 0.87
    uv_very_low_pu: float = 0.81
    ov_high_pu: float = 1.10
    ov_very_high_pu: float = 1.15
    freq_dev_hz: float = 1.0
    freq_severe_dev_hz: float = 1.4
    stage1_delay_s: float = 4.5
    stage2_delay_s: float = 1.4
    stage1_reset_rate: float = 0.55 * 4.5
    stage2_reset_rate: float = 0.45 * 1.4
    rocof_hz_s: float = 2.5
    rocof_delay_s: float = 0.5
    oc_pickup_pu: float = 1.25
    oc_curve: str = "iec_vi"
    oc_tms: float = 0.30
    oc_min_operate_s: float = 0.10
    backup_oc_pickup_pu: float = 1.40
    backup_oc_tms: float = 0.60

    @classmethod
    def for_turbine(cls, hz_margin: float = 0.0, volt_margin_pu: float = 0.0,
                    ride_through_scale: float = 1.0) -> "RelaySettings":
        """依機組的個體差定設定值（和原本物理層的算法相同）。

        Args:
            hz_margin: 頻率限值的個體差（Hz）；正值讓限值往額定值靠近（較早動作）。
            volt_margin_pu: 電壓限值的個體差（p.u.）；正值讓限值往額定值靠近。
            ride_through_scale: 穿越能力的個體差；大於 1 的延時較短。

        Returns:
            這台機組的設定。
        """
        scale = max(0.65, ride_through_scale)
        stage2 = max(0.6, 1.4 / scale)
        stage1 = max(1.5, 4.5 / scale)
        return cls(
            uv_low_pu=0.87 + volt_margin_pu, uv_very_low_pu=0.81 + volt_margin_pu,
            ov_high_pu=1.10 - volt_margin_pu, ov_very_high_pu=1.15 - volt_margin_pu,
            freq_dev_hz=1.0 - hz_margin, freq_severe_dev_hz=1.4 - hz_margin,
            stage1_delay_s=stage1, stage2_delay_s=stage2,
            stage1_reset_rate=0.55 * stage1, stage2_reset_rate=0.45 * stage2,
        )


@dataclass
class RelayOutputs:
    """給 SCADA tag 的電驛狀態。"""

    status_27: int = 0
    status_59: int = 0
    status_81: int = 0
    status_51: int = 0
    oc_travel_pct: float = 0.0
    trip_count: int = 0
    last_trip_time_s: float = -1.0


class ProtectionRelaySet:
    """機組併網點的一組電驛與協調邏輯。

    主保護：27、59、81U、81O、81R。後備：機組端 51（``51``）與饋線端 51（``51B``，TMS 較大）。

    Args:
        settings: 設定值。
        nominal_frequency_hz: 額定頻率。
    """

    def __init__(self, settings: Optional[RelaySettings] = None, nominal_frequency_hz: float = 60.0) -> None:
        self.settings = settings or RelaySettings()
        self.nominal_frequency_hz = nominal_frequency_hz
        self.main_enabled: bool = True
        self._build()

    def set_nominal_frequency(self, nominal_frequency_hz: float) -> None:
        """換額定頻率（換機型，50 ↔ 60 Hz）。真的有變時 81R 丟掉上一筆頻率：不然額定值那一跳會被當成頻率變化率。"""
        if nominal_frequency_hz == self.nominal_frequency_hz:
            return
        self.nominal_frequency_hz = nominal_frequency_hz
        self.rocof.reset()
        self.underfrequency.reset()
        self.overfrequency.reset()

    def _build(self) -> None:
        s = self.settings
        rates = (s.stage1_reset_rate, s.stage2_reset_rate)
        self.undervoltage = UndervoltageRelay(
            [(s.uv_low_pu, s.stage1_delay_s, ACTION_NORMAL), (s.uv_very_low_pu, s.stage2_delay_s, ACTION_EMERGENCY)],
            rates)
        self.overvoltage = OvervoltageRelay(
            [(s.ov_high_pu, s.stage1_delay_s, ACTION_NORMAL), (s.ov_very_high_pu, s.stage2_delay_s, ACTION_EMERGENCY)],
            rates)
        self.underfrequency = DefiniteTimeRelay("81U", [
            DefiniteTimeStage(-s.freq_dev_hz, s.stage1_delay_s, False, ACTION_NORMAL, rates[0]),
            DefiniteTimeStage(-s.freq_severe_dev_hz, s.stage2_delay_s, False, ACTION_EMERGENCY, rates[1])])
        self.overfrequency = DefiniteTimeRelay("81O", [
            DefiniteTimeStage(s.freq_dev_hz, s.stage1_delay_s, True, ACTION_NORMAL, rates[0]),
            DefiniteTimeStage(s.freq_severe_dev_hz, s.stage2_delay_s, True, ACTION_EMERGENCY, rates[1])])
        self.rocof = RocofElement(s.rocof_hz_s, s.rocof_delay_s)
        curve = CURVES[s.oc_curve]
        self.overcurrent = InverseTimeOvercurrentRelay(s.oc_pickup_pu, curve, s.oc_tms, s.oc_min_operate_s)
        self.backup_overcurrent = InverseTimeOvercurrentRelay(
            s.backup_oc_pickup_pu, curve, s.backup_oc_tms, s.oc_min_operate_s, function="51B")

    @property
    def _relays(self) -> Tuple[_Relay, ...]:
        return (self.undervoltage, self.overvoltage, self.underfrequency, self.overfrequency, self.rocof,
                self.overcurrent, self.backup_overcurrent)

    @property
    def grid_abnormal(self) -> bool:
        """電壓或頻率超出第 1 段的設定值（任何一顆電壓 / 頻率電驛始動中）：機組不該在這時候起動。"""
        return (self.undervoltage.picked_up or self.overvoltage.picked_up
                or self.underfrequency.picked_up or self.overfrequency.picked_up)

    def reset(self) -> None:
        """清掉所有計時（動作次數留著）。"""
        for relay in self._relays:
            relay.reset()

    def step_grid(self, voltage_pu: float, frequency_hz: float, dt: float, sim_time: float = 0.0) -> Optional[RelayTrip]:
        """電壓 / 頻率電驛（主保護）推進一步。

        Args:
            voltage_pu: 併網點電壓（p.u.）。
            frequency_hz: 電網頻率（Hz）。
            dt: 步長（秒）。
            sim_time: 機組模擬時間（秒）。

        Returns:
            這一步最嚴重的動作（緊急優先於正常停機）；沒有動作、或主保護停用時回 None。
        """
        deviation = frequency_hz - self.nominal_frequency_hz
        trips = [
            self.undervoltage.step(voltage_pu, dt, sim_time),
            self.overvoltage.step(voltage_pu, dt, sim_time),
            self.underfrequency.step(deviation, dt, sim_time),
            self.overfrequency.step(deviation, dt, sim_time),
            self.rocof.step(frequency_hz, dt, sim_time),
        ]
        fired = [trip for trip in trips if trip is not None]
        if not fired or not self.main_enabled:
            return None
        # 原本的電網保護：一次動作後兩組計時都重來
        for relay in (self.undervoltage, self.overvoltage, self.underfrequency, self.overfrequency):
            for stage in relay.stages:
                stage.timer_s = 0.0
        return max(fired, key=lambda trip: trip.action == ACTION_EMERGENCY)

    def step_current(self, current_pu: float, dt: float, sim_time: float = 0.0) -> Optional[RelayTrip]:
        """過電流電驛（後備）推進一步：機組端 51 與饋線端 51B。

        Returns:
            這一步的動作（機組端優先）；沒有動作回 None。
        """
        own = self.overcurrent.step(current_pu, dt, sim_time)
        backup = self.backup_overcurrent.step(current_pu, dt, sim_time)
        return own or backup

    @property
    def trip_count(self) -> int:
        """各電驛的動作次數合計（同一次事件裡條件持續不重複計）。"""
        return sum(relay.trip_count for relay in self._relays)

    @property
    def last_trip(self) -> Optional[RelayTrip]:
        """最近一次動作。"""
        trips = [relay.last_trip for relay in self._relays if relay.last_trip is not None]
        return max(trips, key=lambda trip: trip.sim_time) if trips else None

    def outputs(self) -> RelayOutputs:
        """目前的電驛狀態（給 SCADA tag）。"""
        return RelayOutputs(
            status_27=self.undervoltage.status,
            status_59=self.overvoltage.status,
            status_81=max(self.underfrequency.status, self.overfrequency.status, self.rocof.status),
            status_51=max(self.overcurrent.status, self.backup_overcurrent.status),
            oc_travel_pct=round(100.0 * max(self.overcurrent.travel, self.backup_overcurrent.travel), 2),
            trip_count=self.trip_count,
            last_trip_time_s=self.last_trip.sim_time if self.last_trip else -1.0,
        )


# ── 電網事件的示範 ────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class GridEventResult:
    """一次電網事件的電驛動作紀錄。

    Attributes:
        trips: 依時間排序的動作。
        cleared_by: 讓機組解聯的那一次動作（第一筆）；沒有電驛動作是 None。
        clearing_time_s: 從事件開始到解聯的時間（秒）；沒有動作是 None。
    """

    trips: Tuple[RelayTrip, ...] = field(default_factory=tuple)
    cleared_by: Optional[RelayTrip] = None
    clearing_time_s: Optional[float] = None


def run_grid_event(relays: ProtectionRelaySet, voltage_pu: Callable[[float], float],
                   frequency_hz: Callable[[float], float], current_pu: Callable[[float], float],
                   duration_s: float, dt: float = 0.01, event_start_s: float = 0.0) -> GridEventResult:
    """把一段電網事件餵給一組電驛，看誰先動作（保護協調的示範與測試用）。

    機組解聯（任何一顆電驛動作）之後電流歸零、電壓與頻率電驛照常量測；模擬到 ``duration_s`` 為止。

    Args:
        relays: 一組電驛。
        voltage_pu / frequency_hz / current_pu: 時間（秒）→ 量測值；電流是解聯前的值。
        duration_s: 模擬長度（秒）。
        dt: 步長（秒）。
        event_start_s: 事件開始的時刻（算清除時間用）。

    Returns:
        動作紀錄。
    """
    trips: List[RelayTrip] = []
    connected = True
    steps = int(round(duration_s / dt))
    for index in range(1, steps + 1):
        t = index * dt
        grid = relays.step_grid(voltage_pu(t), frequency_hz(t), dt, t)
        current = relays.step_current(current_pu(t) if connected else 0.0, dt, t)
        for trip in (grid, current):
            if trip is not None and connected:
                trips.append(trip)
                connected = False
    first = trips[0] if trips else None
    return GridEventResult(tuple(trips), first, None if first is None else round(first.sim_time - event_start_s, 6))


def distant_fault(depth_pu: float = 0.85, start_s: float = 1.0, clear_s: float = 1.3) -> Dict[str, Callable[[float], float]]:
    """遠端故障：電壓淺降、很快被上游清除——機組應該穿越（沒有電驛動作）。"""
    during = lambda t: start_s <= t < clear_s  # noqa: E731
    return {
        "voltage_pu": lambda t: depth_pu if during(t) else 1.0,
        "frequency_hz": lambda t: 60.0,
        "current_pu": lambda t: min(1.2, 1.0 / depth_pu) if during(t) else 1.0,
    }


def nearby_short_circuit(depth_pu: float = 0.15, start_s: float = 1.0, current_pu: float = 3.0) -> Dict[str, Callable[[float], float]]:
    """近端短路：電壓深降、沒有被清除，故障電流數倍於額定。"""
    return {
        "voltage_pu": lambda t: depth_pu if t >= start_s else 1.0,
        "frequency_hz": lambda t: 60.0,
        "current_pu": lambda t: current_pu if t >= start_s else 1.0,
    }


def frequency_excursion(deviation_hz: float = -1.6, start_s: float = 1.0, ramp_hz_s: float = 0.8) -> Dict[str, Callable[[float], float]]:
    """頻率偏移：以固定速率滑到 ``deviation_hz`` 後停住。"""
    def frequency(t: float) -> float:
        if t < start_s:
            return 60.0
        moved = min(abs(deviation_hz), ramp_hz_s * (t - start_s))
        return 60.0 + math.copysign(moved, deviation_hz)

    return {"voltage_pu": lambda t: 1.0, "frequency_hz": frequency, "current_pu": lambda t: 1.0}
