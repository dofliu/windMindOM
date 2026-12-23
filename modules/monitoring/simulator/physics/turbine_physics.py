"""
Independent physics-based wind turbine model.

Composes independent sub-models (each can be replaced separately):
  - PowerCurveModel:  Region 2/3 power output
  - RotorSpeedModel:  RPM tracking with inertia
  - ThermalSystem:    10-point temperature model
  - VibrationModel:   RPM + turbulence + load driven
  - YawModel:         Dead band + delay + cable management

No dependency on FastAPI, frontend, or storage; only numpy.
"""

import math
import numpy as np
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, Iterable, List, Mapping, Optional, Tuple

from simulator.physics.power_curve import PowerCurveModel, RotorSpeedModel
from simulator.physics.thermal_model import ThermalSystem
from simulator.physics.vibration_model import VibrationModel
from simulator.physics.yaw_model import YawModel
from simulator.physics.drivetrain_model import DrivetrainModel, DrivetrainSpec
from simulator.physics.cooling_model import CoolingSystem, CoolingSpec
from simulator.physics.electrical_model import ElectricalModel, ElectricalSpec
from simulator.physics.vibration_spectral import SpectralVibrationModel
from simulator.physics.fatigue_model import FatigueModel, FatigueSpec
from simulator.physics.plc_protection import PlcProtection
from simulator.physics.protection_relay import ProtectionRelaySet, RelaySettings, RelayTrip
from simulator.physics.wind_field import REFERENCE_ROTOR_DIAMETER_M

# 各葉片變槳的健康誤差（WMOM-20261021-12）：零點校正誤差 σ、伺服死區與編碼器雜訊；起動（狀態 5）/
# 緊急順槳（狀態 7）的追蹤誤差較大，其餘狀態用小的值。健康機組葉片間差異須遠小於手冊的 1° 設定值
_PITCH_OFFSET_SIGMA_DEG = 0.06
_PITCH_DEADBAND_DEG = 0.10
_PITCH_NOISE_DEG = 0.04
_PITCH_DEADBAND_TRANSIENT_DEG = 0.18
_PITCH_NOISE_TRANSIENT_DEG = 0.18


class _RollingMean:
    """固定時間窗的移動平均（PLC 的「10 分鐘平均」「3 秒平均」）。

    每個樣本代表它之前 dt 秒的值，依 dt 加權；窗內累積時間超過窗長時，丟掉最舊的樣本、最後一個
    只丟超出的部分，使平均恰好涵蓋最近的 ``window_s`` 秒（任何 dt 皆然；dt ≥ 窗長時等於最新樣本）。
    """

    def __init__(self, window_s: float) -> None:
        """建立空的移動平均。

        Args:
            window_s: 時間窗（秒）。
        """
        self.window_s = window_s
        self._samples: Deque[Tuple[float, float]] = deque()
        self._weighted_sum = 0.0
        self._duration = 0.0

    def add(self, value: float, dt: float) -> float:
        """加入一個樣本並回傳目前平均。

        Args:
            value: 樣本值。
            dt: 樣本代表的時間長度（秒）。

        Returns:
            窗內的時間加權平均。
        """
        self._samples.append((dt, value))
        self._weighted_sum += value * dt
        self._duration += dt
        while len(self._samples) > 1 and self._duration - self._samples[0][0] >= self.window_s:
            old_dt, old_value = self._samples.popleft()
            self._weighted_sum -= old_value * old_dt
            self._duration -= old_dt
        excess = self._duration - self.window_s
        if excess > 0:
            # 最舊的樣本只有後段還在窗內：縮短它的 dt
            old_dt, old_value = self._samples[0]
            self._samples[0] = (old_dt - excess, old_value)
            self._weighted_sum -= old_value * excess
            self._duration = self.window_s
        return self._weighted_sum / self._duration if self._duration > 0 else value

    @property
    def is_full(self) -> bool:
        """窗內已累積滿一個窗長的資料（平均值才有意義）。"""
        return self._duration >= self.window_s - 1e-9


# SCADA 擷取的卡值事件長度（秒，均勻分布）：必須遠短於風向標凍結判定的 60 s（231 / 232，WMOM-20261021-08-c）
_SENSOR_STUCK_S = (6.0, 20.0)
# 斷線 / 編碼器故障這類「一壞就壞」的感測器故障在嚴重度到這裡時發生（之前讀值正常；WMOM-20261021-08-a）
SENSOR_BREAK_SEVERITY = 0.5
# Pt100 接觸不良（nuisance，手冊 §11.3，WMOM-20261021-08-b）：注入後第一次瞬斷的時間、每次瞬斷的長度、
# 兩次瞬斷的間隔（秒，各取均勻分布）。瞬斷讀值同斷線（PLC 報 242），接回後讀值正常
LOOSE_CONTACT_FIRST_S = (300.0, 1200.0)
LOOSE_CONTACT_GLITCH_S = (10.0, 30.0)
LOOSE_CONTACT_INTERVAL_S = (900.0, 2700.0)
# 風速計卡死（WMOM-20261021-08-c）：嚴重度到這裡時杯子停轉、讀值 0；之前軸承摩擦讓讀值隨嚴重度偏低
ANEMOMETER_SEIZE_SEVERITY = 0.8
# 變槳直流馬達電流模型（WMOM-20261021-08-c，assumed）：通電時的基本電流、在額定推力下抵抗氣動扭矩的電流、
# 每 °/s 變槳速度的電流。健康機組 10 分鐘平均遠低於手冊的 18 A（CDOvrCurr10m）
# 算併網側電流時電壓的下限（p.u.）：電壓接近 0 時 S ÷ V 會發散
_MIN_CURRENT_VOLTAGE_PU = 0.05
# 直流鏈視為「已充電」的電壓（V）：發電時 1100 V，起動時從 900 V 充上來
_DC_LINK_CHARGED_V = 1000.0
_PITCH_MOTOR_IDLE_A = 2.0
_PITCH_MOTOR_AERO_A = 7.0
_PITCH_MOTOR_RATE_A = 1.2
_PITCH_MOTOR_MAX_LOAD = 1.5  # 推力比上限（陣風）
# pitch_motor_fault 滿嚴重度時葉片 1 變槳軸承 / 齒輪摩擦增加的電流（A）
PITCH_FRICTION_MAX_A = 16.0
# 冷卻水導電度（µS/cm，WMOM-20261021-08-c）：去離子水 25 °C 的基準值範圍、溫度係數（每 °C）、
# cooling_water_deionizer_exhausted 滿嚴重度時的上升量（25 °C 值）
_CONDUCTIVITY_BASE_US_CM = (0.15, 0.25)
_CONDUCTIVITY_TEMP_COEF = 0.02
DEIONIZER_RISE_MAX_US_CM = 0.9
# yaw_misalignment 滿嚴重度時風向標的安裝偏差（度；兩支風向標一起偏，WMOM-20261021-08-c）
YAW_MISALIGNMENT_MAX_DEG = 16.0
# 故障修好時要補回的東西（WMOM-20261210-13）：故障在物理上消耗掉、拿掉故障也不會自己回來的狀態。其他故障的
# 效果每一步由 _get_fault_physics 重算，故障拿掉就沒了，不必補。新增會讓狀態一直累積的故障（漏液、耗材）時
# 要列進來（test_repair_restores.py 會擋漏液的）
REPAIR_RESTORES: Dict[str, Tuple[str, ...]] = {
    # O 型環漏掉的冷卻水：修漏之後補液（情境的 expected_actions「補液並修漏」）
    "converter_cooling_fault": ("coolant",),
}


@dataclass
class TurbineSpec:
    """Configurable wind turbine specifications."""

    rated_power_kw: float = 2000.0
    rotor_diameter: float = 70.65
    hub_height: float = 64.0
    cut_in_speed: float = 3.0
    rated_speed: float = 13.0
    cut_out_speed: float = 25.0
    # 切出風速（手冊事件 201，WMOM-20261021-10）：10 分鐘平均 > cut_out_speed 或 3 秒平均（-02 前 5 秒）>
    # cut_out_gust_speed 時正常停機；10 分鐘平均 < cut_back_in_speed 才可重啟。瞬間陣風不直接停機。
    cut_out_avg_window_s: float = 600.0       # manual (V wind, 10 min avg; Appendix D SDVwind_hi_10m)
    cut_out_gust_speed: float = 35.0          # manual (Appendix D SDVwind_hi_3s)
    # Appendix D: 3 s average (SDVwind_hi_3s); Appendix C event 201 text says 5 s. Appendix D (the
    # configured values) wins where the two disagree (WMOM-20261022-02, DEC-20261023-01)
    cut_out_gust_window_s: float = 3.0
    cut_back_in_speed: float = 20.0           # manual (wait until V wind, 10 min avg < 20 m/s)

    # Z72: direct-drive PMSG, no gearbox (gear_ratio=1)
    gear_ratio: float = 1.0
    generator_efficiency: float = 0.95
    generator_poles: int = 60
    nominal_voltage: float = 3500.0  # Z72 MV generator: 3.5kV
    air_density: float = 1.225

    max_rotor_rpm: float = 22.5
    optimal_tsr: float = 7.0
    cp_max: float = 0.45

    # Z72 protection setpoints
    overspeed_software_rpm: float = 26.5
    overspeed_hardware_rpm: float = 28.5
    power_limit_5s_pct: float = 1.10   # 110% of rated
    power_limit_10m_pct: float = 1.05  # 105% of rated
    # Auto-restart limits are per trip code (catalog max_per_hour, manual §6.8.1 / §8.3), counted by
    # PlcProtection; there is no global starts-per-hour limit (WMOM-20261022-02, DEC-20261023-01)

    # Z72 pitch angles (degrees)
    pitch_vane: float = 86.0      # feathered / emergency
    pitch_startup: float = 30.0   # startup position
    pitch_work: float = -1.0      # optimal production
    pitch_emergency_rate: float = 5.0  # min deg/s for emergency pitch

    # Z72 temperature thresholds (°C)
    gen_stator_alarm: float = 140.0
    gen_stator_trip: float = 150.0
    gen_bearing_alarm: float = 85.0
    gen_bearing_trip: float = 95.0
    nacelle_cab_alarm: float = 45.0
    nacelle_cab_trip: float = 50.0
    rotor_cab_alarm: float = 45.0
    rotor_cab_trip: float = 50.0
    outside_temp_low: float = -25.0
    outside_temp_high: float = 45.0

    # Z72 yaw brake (hydraulic) pressure, manual Appendix D: SDHyPres_L 170 bar → 260, SDHyPres_LL 150 bar
    # → 228, both reset above SDHyPres_H 190 bar, event delay SDYwHyBrkTm 30 s. Appendix C's text says
    # 260 < 180 bar (nominal 200 −10 %); Appendix D (the configured values) wins (DEC-20261023-01).
    # This model's healthy pressure is 210 bar.
    yaw_pressure_trip: float = 150.0     # bar, very low (event 228)
    yaw_pressure_alarm: float = 170.0    # bar, low (event 260)
    yaw_pressure_reset_bar: float = 190.0  # bar, both low events clear above this
    yaw_pressure_delay_s: float = 30.0   # s, event delay for both low events
    yaw_pressure_normal: float = 210.0   # bar, high friction
    yaw_leak_detector_alarm_bar: float = 3.0  # event 261: leakage detector > 3 bar
    # Z72 yaw time-out (manual Appendix D: SDYawTmOutFact 5, SDYawTmOutOffs 0 s → event 223, WMOM-20261021-08-b):
    # yawing into the wind may take at most factor × expected time + offset, expected time = yaw error at the
    # start ÷ nominal yaw speed. Healthy yaw runs take ≤ 1.4 × the expected time.
    yaw_timeout_factor: float = 5.0
    yaw_timeout_offset_s: float = 0.0
    yaw_rate_deg_s: float = 0.5          # Z72 nominal yaw speed (YawModel.yaw_rate)
    cable_twist_limit: float = 2.5       # turns

    # Z72 PLC protection setpoints for the remaining scenario events (WMOM-20261021-03a).
    # "manual" = stated in the Z72 user manual (Appendix D configuration data, else Appendix C;
    # Appendix D wins where they disagree, WMOM-20261022-02); "assumed" = the manual only
    # says "See [ABB]" (converter / transformer) or gives no number, so the value is a
    # simulator assumption chosen above this model's healthy maximum on the hottest day
    # the weather model produces (37 °C ambient, rated load). Manual setpoints are kept
    # as-is even where a healthy turbine reaches them on such a day (nacelle cabinet
    # 50 °C, event 256) — the real machine trips there too. Non-Z72 presets inherit
    # these Z72 values (EPIC-DS data source is Z72-only).
    generator_overspeed_rpm: float = 28.0         # manual, event 027
    blade_discrepancy_5s_deg: float = 1.0         # manual, events 335-337 (> 1° for 5 s)
    blade_discrepancy_3s_deg: float = 3.0         # manual (> 3° for 3 s)
    blade_discrepancy_instant_deg: float = 8.0    # manual (> 8° instantly)
    vane_discrepancy_deg: float = 15.0            # manual, event 233 (25 s filtered vanes; SDWndVnMaxDscrp)
    vane_discrepancy_delay_s: float = 60.0        # manual (SDWndVnDiscrTm)
    vane_discrepancy_min_wind: float = 4.5        # manual (SDVw60sWndVnDiscr; Appendix C says 10 min avg)
    vane_discrepancy_wind_avg_s: float = 60.0     # manual (Appendix D parameter name: 60 s average)
    nacelle_air_alarm: float = 45.0               # manual, event 273 (WNAC_NacTmp; SDNacTmp_H)
    pt100_filter_tau_s: float = 10.0              # manual, PLC temperature filters (CDTauPT100)
    transformer_alarm: float = 80.0               # assumed, event 417 (WGDC_TrfCoreTmp)
    transformer_trip: float = 90.0                # assumed, event 444
    cooling_water_alarm: float = 51.0             # assumed, event 420 (WCNV_IGCTWtrTmp)
    cooling_water_trip: float = 56.0              # assumed, event 437
    converter_cabinet_alarm: float = 62.0         # assumed, event 421 (WCNV_CnvCabinTmp)
    converter_cabinet_trip: float = 67.0          # assumed, event 438
    cooling_static_pressure_low_bar: float = 2.5  # assumed, event 432 (WCNV_IGCTWtrPres1, producing)
    # assumed, event 236 (WNAC_VibMsNac X/Y). The manual's setpoint is SDNacVibR_HH 1.75 m/s² on the
    # resultant tower acceleration (VibMsNacR); this model's nacelle vibration is a velocity (mm/s)
    tower_vibration_trip_mm_s: float = 7.0

    # Z72 sensor-signal faults (WMOM-20261021-08-a). The manual's sensor fault events (242/243 bearing
    # temperature, 250/251 stator temperature, 229 yaw brake pressure sensor: "the I/O module has sensed
    # a broken wire"; 326-328 encoder: "blade angle ... outside range") fire when a measured signal
    # leaves its valid range; the PLC then ignores that signal in its over / under limit rules. The
    # blade encoder range is from the manual; the other ranges and the broken-wire readings are assumed
    # (the manual gives no numbers), wide enough that healthy and real-fault process values never leave them.
    pt100_valid_range_c: Tuple[float, float] = (-40.0, 250.0)          # assumed, events 242/243/250/251
    pt100_broken_wire_c: float = 850.0                                   # assumed: an open Pt100 reads full scale
    yaw_pressure_valid_range_bar: Tuple[float, float] = (-5.0, 260.0)  # assumed, event 229 (4-20 mA, 0-250 bar)
    yaw_pressure_broken_wire_bar: float = -62.5                          # 0 mA on a 4-20 mA, 0-250 bar transmitter
    # manual, events 326-328: blade encoder range 0-90° ± SDVaneLimitTolerance 5°
    blade_angle_valid_range_deg: Tuple[float, float] = (-5.0, 95.0)
    blade_encoder_fault_deg: float = 135.0                               # assumed: faulty encoder reads out of range

    # Z72 fault library expansion (WMOM-20261021-08-c).
    # Pitch DC motor current limits, manual Appendix D CDOvrCurr5s / 60s / 10m (events 367-369). The servo
    # drive's I2t current limiter (381-383) is "see [Control Techniques]": its continuous current and thermal
    # time constant are assumed.
    pitch_motor_overcurrent_5s_a: float = 22.0    # manual
    pitch_motor_overcurrent_60s_a: float = 20.0   # manual
    pitch_motor_overcurrent_10m_a: float = 18.0   # manual
    pitch_drive_continuous_a: float = 14.0        # assumed, I2t limiter active above this RMS current
    pitch_drive_i2t_tau_s: float = 60.0           # assumed
    # Rotor speed sensor fault 029: manual Appendix C "> 10 %" vs the converter's generator speed; the speed
    # floor and delay are not given (assumed; the floor reuses SDRotSpdMinRange of event 230)
    rotor_speed_deviation: float = 0.10           # manual
    rotor_speed_check_min_rpm: float = 6.5        # assumed
    rotor_speed_deviation_delay_s: float = 5.0    # assumed
    # Wind meter fault 230: manual Appendix D SDWspdMinRange 0.5 m/s, SDRotSpdMinRange 6.5 (rotor speed; the
    # table prints m/s), SDWndMtrFltTm 60 s — the anemometer reads < 0.5 m/s while the rotor turns > 6.5 rpm
    anemometer_min_wind: float = 0.5              # manual
    anemometer_min_rotor_rpm: float = 6.5         # manual
    anemometer_fault_delay_s: float = 60.0        # manual
    # Wind vane fault 231 / 232: signal frozen > 1 min (Appendix D SDWndVnFltTm 60 s) while the 1 min average
    # wind speed > 4.0 m/s (Appendix C)
    vane_frozen_delay_s: float = 60.0             # manual
    vane_frozen_min_wind: float = 4.0             # manual
    # ABB converter cooling water flow (422 / 439) and conductivity (423 / 440): "See [ABB]" → assumed
    cooling_flow_alarm_ratio: float = 0.90        # assumed, flow < 90 % of rated
    cooling_flow_trip_ratio: float = 0.75         # assumed
    cooling_conductivity_alarm_us_cm: float = 0.5  # assumed, deionized water loop
    cooling_conductivity_trip_us_cm: float = 1.0   # assumed

    # Z72 grid (60Hz system)
    grid_frequency_nominal: float = 60.0

    curtailment_kw: Optional[float] = None
    power_curve: Optional[List[Tuple[float, float]]] = None

    rotor_diameter_m: Optional[float] = None  # alias for session tracking

    def to_dict(self) -> dict:
        """Serialize turbine spec to a plain dictionary."""
        d = {k: getattr(self, k) for k in self.__dataclass_fields__}
        d['rotor_diameter_m'] = self.rotor_diameter
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "TurbineSpec":
        """Construct a TurbineSpec from a dictionary, ignoring unknown keys."""
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})

    @classmethod
    def from_farm_dict(cls, d: dict) -> "TurbineSpec":
        """從風場存下的 turbine_spec 建立規格：Z72 PLC 設定值一律用目前程式的值。

        風場建立時存的是當時完整的 ``to_dict()``（含 PLC 設定值）；若照單全收，手冊保真度的修正
        （例：液壓壓力低 180 → 170 bar，WMOM-20261022-02）對既有風場永遠不生效。PLC 設定值是 Z72 手冊
        常數，不是風場參數（非 Z72 機型也共用），所以忽略存檔裡的值；要在執行中改請走 spec 更新 API。

        Args:
            d: 風場存下的 turbine_spec。

        Returns:
            規格。
        """
        return cls.from_dict({k: v for k, v in d.items() if k not in Z72_PLC_SETPOINT_FIELDS})


# Z72 PLC 保護設定值（手冊常數）：PlcProtection / 切出判定讀的欄位，風場存檔不覆寫（from_farm_dict）
Z72_PLC_SETPOINT_FIELDS = frozenset({
    "cut_out_avg_window_s", "cut_out_gust_speed", "cut_out_gust_window_s", "cut_back_in_speed",
    "gen_stator_alarm", "gen_stator_trip", "gen_bearing_alarm", "gen_bearing_trip",
    "nacelle_cab_alarm", "nacelle_cab_trip",
    "yaw_pressure_trip", "yaw_pressure_alarm", "yaw_pressure_reset_bar", "yaw_pressure_delay_s",
    "yaw_leak_detector_alarm_bar", "yaw_timeout_factor", "yaw_timeout_offset_s",
    "generator_overspeed_rpm", "blade_discrepancy_5s_deg", "blade_discrepancy_3s_deg",
    "blade_discrepancy_instant_deg", "vane_discrepancy_deg", "vane_discrepancy_delay_s",
    "vane_discrepancy_min_wind", "vane_discrepancy_wind_avg_s", "nacelle_air_alarm", "pt100_filter_tau_s",
    "transformer_alarm", "transformer_trip", "cooling_water_alarm", "cooling_water_trip",
    "converter_cabinet_alarm", "converter_cabinet_trip", "cooling_static_pressure_low_bar",
    "tower_vibration_trip_mm_s",
    "pt100_valid_range_c", "pt100_broken_wire_c", "yaw_pressure_valid_range_bar", "yaw_pressure_broken_wire_bar",
    "blade_angle_valid_range_deg", "blade_encoder_fault_deg",
    "pitch_motor_overcurrent_5s_a", "pitch_motor_overcurrent_60s_a", "pitch_motor_overcurrent_10m_a",
    "pitch_drive_continuous_a", "pitch_drive_i2t_tau_s",
    "rotor_speed_deviation", "rotor_speed_check_min_rpm", "rotor_speed_deviation_delay_s",
    "anemometer_min_wind", "anemometer_min_rotor_rpm", "anemometer_fault_delay_s",
    "vane_frozen_delay_s", "vane_frozen_min_wind",
    "cooling_flow_alarm_ratio", "cooling_flow_trip_ratio",
    "cooling_conductivity_alarm_us_cm", "cooling_conductivity_trip_us_cm",
})

Z72_RATED_POWER_KW = TurbineSpec().rated_power_kw  # 熱模型與 PLC 設定值校準的機型
# 電網電壓的個體差、局部波動與雜訊是照 Z72 的 3.5 kV 定的（伏特）；其他額定電壓依比例縮放（WMOM-20261202-01）。
# 不縮放的話 690 V 的機型會有 ±3% 以上的電壓偏差，健康機組就進電壓降載。Z72 的倍數剛好是 1.0，輸出逐位元不變
Z72_NOMINAL_VOLTAGE_V = TurbineSpec().nominal_voltage
# yaw_sensor_drift 滿嚴重度時風向標 1 的漂移（度；隨嚴重度平方增加，見 _get_fault_physics）
YAW_SENSOR_DRIFT_MAX_DEG = 24.0

TURBINE_PRESETS: Dict[str, TurbineSpec] = {
    # Default: Z72-2000-MV (Harakosan, direct-drive PMSG, 60Hz)
    "z72_2mw": TurbineSpec(),
    "vestas_v90_3mw": TurbineSpec(
        rated_power_kw=3000, rotor_diameter=90, hub_height=80,
        cut_in_speed=4.0, rated_speed=13.0, cut_out_speed=25.0,
        gear_ratio=104.5, generator_poles=4, nominal_voltage=690.0,
        max_rotor_rpm=16.7, optimal_tsr=8.0,
        grid_frequency_nominal=60.0,
    ),
    "sg_8mw": TurbineSpec(
        rated_power_kw=8000, rotor_diameter=167, hub_height=92,
        cut_in_speed=3.0, rated_speed=12.0, cut_out_speed=25.0,
        gear_ratio=1.0, generator_poles=300, nominal_voltage=690.0,
        max_rotor_rpm=10.6, optimal_tsr=9.0, cp_max=0.49,
        grid_frequency_nominal=50.0,
    ),
    "goldwind_2.5mw": TurbineSpec(
        rated_power_kw=2500, rotor_diameter=121, hub_height=90,
        cut_in_speed=3.0, rated_speed=10.3, cut_out_speed=22.0,
        gear_ratio=1.0, generator_poles=96, nominal_voltage=690.0,
        max_rotor_rpm=11.5, optimal_tsr=8.5, cp_max=0.47,
        grid_frequency_nominal=50.0,
    ),
}


def preset_name_of(spec: TurbineSpec) -> Optional[str]:
    """這組機型參數是哪一個參數組（``TURBINE_PRESETS`` 的 key）；都不是（自訂）回 None。

    風場只存展開後的參數，名稱由比對得到。風場設定載入時 PLC 設定值一律是程式的預設值
    （``TurbineSpec.from_farm_dict``），所以從參數組建立的風場對得回原本的名稱。
    """
    # 不比的欄位：rotor_diameter_m 只是 to_dict 補上的別名；PLC 設定值存進風場時不保留（from_farm_dict），
    # 比了的話同一組參數在「剛改完」和「存過再載入」會得到不同的名稱
    skip = Z72_PLC_SETPOINT_FIELDS | {"rotor_diameter_m"}

    def comparable(candidate: TurbineSpec) -> Dict[str, object]:
        return {key: value for key, value in candidate.to_dict().items() if key not in skip}

    plain = comparable(spec)
    for name, preset in TURBINE_PRESETS.items():
        if comparable(preset) == plain:
            return name
    return None


# session 記的機型名稱：Z72 沿用原本的寫法，其他參數組用它的 key，都不是就是自訂
_SESSION_MODEL_NAMES = {"z72_2mw": "Z72-2000-MV"}


def session_model_name(spec: TurbineSpec) -> str:
    """這組機型參數在 session 紀錄裡的名稱（``Z72-2000-MV``、參數組的 key，或 ``Custom``）。"""
    preset = preset_name_of(spec)
    if preset is None:
        return "Custom"
    return _SESSION_MODEL_NAMES.get(preset, preset)


def thermal_heat_scale(spec: TurbineSpec) -> float:
    """熱模型的電氣發熱倍數：以 Z72 的額定功率正規化。

    熱阻與 PLC 的溫度設定值都是 Z72（2 MW）的；其他機型（``TURBINE_PRESETS``）若照絕對 kW 發熱，健康機組
    就會被 Z72 的溫度保護跳機（8 MW 約 5 分鐘）。冷卻系統依容量放大，故發熱 × Z72 額定 ÷ 本機額定。
    """
    return Z72_RATED_POWER_KW / spec.rated_power_kw if spec.rated_power_kw > 0 else 1.0


class TurbinePhysicsModel:
    """
    Complete wind turbine physics model with staged startup and shutdown dynamics.

    TurState mapping:
      1: Shutdown
      2: Standby
      3: Wait Restart
      4: Pre-Production
      5: Start Production / Synchronization
      6: Production
      7: Emergency Stop
      8: Restart
      9: Normal Stop
    """

    # 類別層的預設值：哪天有不經 __init__ 還原的物件（例：沒有這個屬性的舊狀態存檔）也讀得到（WMOM-20261207-03）
    waiting_for_wind: bool = False

    def __init__(self, spec: Optional[TurbineSpec] = None, seed: Optional[int] = None):
        self.spec = spec or TurbineSpec()
        self._rng = np.random.RandomState(seed)
        _seed = seed or 0
        # Separate stream for sensors added after the physics baseline was calibrated
        # (vane 2, converter grid voltages): drawing them from self._rng would shift
        # every existing tag's noise sequence (WMOM-20261021-03a).
        self._aux_rng = np.random.RandomState(None if seed is None else (seed + 104729) % (2 ** 32))
        self._vane2_bias = self._aux_rng.uniform(-2.0, 2.0)
        self._cnv_grid_phase_scale = [1.0 + self._aux_rng.normal(0.0, 0.004) for _ in range(3)]
        # Second Pt100s (WGEN_GnStaTmp2 / WGEN_GnBrgTmp2, WMOM-20261021-08-a) get their own stream: drawing them
        # from self._aux_rng would shift the noise of the existing aux sensors (vane 2, grid voltages).
        self._rtd_rng = np.random.RandomState(None if seed is None else (seed + 7919) % (2 ** 32))
        # Stator Pt100 #2 sits in another slot of the same winding: fixed per-turbine offset
        self._stator_rtd2_offset = float(np.clip(self._rtd_rng.normal(0.0, 0.8), -2.0, 2.0))
        # Pt100 loose-contact nuisance (WMOM-20261021-08-b): glitch timing from its own stream, drawn only while
        # that nuisance is active, so no existing stream (or healthy output) changes
        self._contact_rng = np.random.RandomState(None if seed is None else (seed + 104723) % (2 ** 32))
        self._contact_glitch_until = -1.0
        self._contact_next_glitch: Optional[float] = None
        # 排程屬於哪一次注入（FaultEngine 的 instance_id）：再注入就重新起算
        self._contact_instance: Optional[int] = None
        # Sensors added in WMOM-20261021-08-c (pitch motor currents, cooling water conductivity) get their own
        # stream: per-turbine constants drawn here, measurement noise in _apply_sensor_model
        self._ext_rng = np.random.RandomState(None if seed is None else (seed + 15485863) % (2 ** 32))
        self._pitch_current_scale = [1.0 + float(self._ext_rng.uniform(-0.06, 0.06)) for _ in range(3)]
        self._conductivity_base = float(self._ext_rng.uniform(*_CONDUCTIVITY_BASE_US_CM))
        # 併網側電流與頻率（WMOM-20260505-26）自己的 stream：三相的個體差在這裡抽，量測雜訊在 _apply_sensor_model
        self._grid_rng = np.random.RandomState(None if seed is None else (seed + 32452843) % (2 ** 32))
        self._grid_current_phase_scale = [1.0 + float(self._grid_rng.normal(0.0, 0.006)) for _ in range(3)]
        # 卡住的感測器（sensor_faults 的 hold 模式）：tag → (注入編號, 卡住時的讀值)
        self._held_sensor: Dict[str, Tuple[float, float]] = {}

        # Per-turbine blade mass offsets (fractional, ±0.5% manufacturing tolerance)
        _blade_mass_offsets = [
            self._rng.normal(0, 0.005),
            self._rng.normal(0, 0.005),
            self._rng.normal(0, 0.005),
        ]

        # Per-turbine individuality: small but persistent differences in efficiency,
        # cooling, sensor alignment, and control response.
        self._individuality = {
            "power_scale": 1.0 + self._rng.uniform(-0.035, 0.03),
            "cut_in_offset": self._rng.uniform(-0.18, 0.22),
            "yaw_sensor_bias": self._rng.uniform(-2.5, 2.5),
            "wind_sensor_scale": 1.0 + self._rng.uniform(-0.025, 0.025),
            "thermal_scale": 1.0 + self._rng.uniform(-0.08, 0.10),
            "cooling_scale": 1.0 + self._rng.uniform(-0.12, 0.10),
            "bearing_friction_scale": 1.0 + self._rng.uniform(-0.10, 0.14),
            "converter_loss_scale": 1.0 + self._rng.uniform(-0.06, 0.08),
            "grid_voltage_bias": self._rng.uniform(-6.0, 6.0),
            "pitch_response_scale": 1.0 + self._rng.uniform(-0.12, 0.12),
            "start_delay_offset": self._rng.uniform(-1.5, 2.0),
            "restart_delay_offset": self._rng.uniform(-3.0, 4.0),
            "drivetrain_stiffness_scale": 1.0 + self._rng.uniform(-0.18, 0.16),
            "shaft_damping_scale": 1.0 + self._rng.uniform(-0.15, 0.18),
            "normal_brake_scale": 1.0 + self._rng.uniform(-0.10, 0.12),
            "emergency_brake_scale": 1.0 + self._rng.uniform(-0.08, 0.10),
            "grid_freq_bias": self._rng.uniform(-0.04, 0.04),
            "grid_voltage_local_bias": self._rng.uniform(-8.0, 8.0),
            "grid_derate_sensitivity": 1.0 + self._rng.uniform(-0.18, 0.24),
            "grid_trip_margin_hz": self._rng.uniform(-0.10, 0.12),
            "grid_trip_margin_v": self._rng.uniform(-12.0, 14.0),
            "grid_ride_through_scale": 1.0 + self._rng.uniform(-0.22, 0.25),
            "grid_reconnect_delay": self._rng.uniform(-5.0, 8.0),
            "tower_shadow_amp": 0.12 + self._rng.uniform(-0.03, 0.03),
            # Per-turbine permanent shear offset (±0.04–0.06) applied on top
            # of the time-varying farm-level α from the atmospheric stability
            # model (see #99). Legacy key `wind_shear_exp` removed.
            "wind_shear_exp_offset": self._rng.uniform(-0.04, 0.06),
            "blade_mass_offsets": _blade_mass_offsets,
            "wind_veer_rate": 0.10 + self._rng.uniform(-0.03, 0.03),
        }

        self.power_curve = PowerCurveModel(
            power_curve=self.spec.power_curve,
            rated_power_kw=self.spec.rated_power_kw,
            cut_in=self.spec.cut_in_speed + self._individuality["cut_in_offset"],
            rated_speed=self.spec.rated_speed,
            # 切出是控制器依平均風速決定的（_update_state）；氣動模型對機組正在面對的任何風速都照算，
            # 否則運轉中一陣 > 25 m/s 的瞬間陣風會讓功率瞬間歸零（WMOM-20261021-10）
            cut_out=math.inf,
            rotor_diameter=self.spec.rotor_diameter,
            cp_max=self.spec.cp_max,
            air_density=self.spec.air_density,
        )
        self.rotor_model = RotorSpeedModel(
            rotor_diameter=self.spec.rotor_diameter,
            optimal_tsr=self.spec.optimal_tsr,
            max_rpm=self.spec.max_rotor_rpm,
            rated_speed=self.spec.rated_speed,
            gear_ratio=self.spec.gear_ratio,
        )
        self.thermal = ThermalSystem(heat_scale=thermal_heat_scale(self.spec))
        self.vibration = VibrationModel(seed=_seed)
        self.yaw = YawModel(seed=_seed)

        # Drivetrain model (#28)
        if self.spec.gear_ratio > 1.0:
            dt_spec = DrivetrainSpec.for_geared(overall_ratio=self.spec.gear_ratio)
        else:
            dt_spec = DrivetrainSpec.for_direct_drive()
        self.drivetrain = DrivetrainModel(spec=dt_spec, individuality=self._individuality)

        # Cooling system model (#29)
        self.cooling = CoolingSystem(
            spec=CoolingSpec(),
            individuality_scale=self._individuality["cooling_scale"],
        )

        # Electrical response model (frequency-watt, reactive power, ride-through)
        elec_spec = ElectricalSpec(
            apparent_power_max_mva=self.spec.rated_power_kw / 1000.0 * 1.15,
        )
        self.electrical = ElectricalModel(spec=elec_spec, individuality=self._individuality)

        # Spectral vibration model (frequency-band decomposition)
        self.vib_spectral = SpectralVibrationModel(
            seed=_seed,
            gear_ratio=self.spec.gear_ratio,
        )

        # Fatigue / structural load model (cloud version logic)
        self.fatigue = FatigueModel(
            spec=FatigueSpec(),
            seed=_seed,
            rated_power_kw=self.spec.rated_power_kw,
            rotor_diameter=self.spec.rotor_diameter,
            hub_height=self.spec.hub_height,
        )

        # Z72 PLC protection layer (WMOM-20261021-03-b): judges the sensorized signals
        # against TurbineSpec setpoints, raises real Z72 event codes and trips the turbine.
        self.plc = PlcProtection(self.spec)
        # Set by the engine while a fault on this turbine has caused a PLC trip: the
        # turbine stays down until maintenance clears the fault (reset ≠ repair,
        # WMOM-20260719-01) — a restart inhibit, not repeated emergency stops.
        self.maintenance_lock = False
        # 維護鎖擋不擋重啟：批次情境擋（跳機後停到維護清除）；即時模擬不擋——PLC 的鎖存解除後機組照
        # 手冊自動重啟，故障還在就再跳一次，超過每小時上限才由 A039 封鎖（WMOM-20261125-06-a）
        self.lock_blocks_restart = True

        self.tur_state = 1
        self.rotor_speed = 0.0
        self.pitch_angle = self.spec.pitch_vane  # Z72: vane position (86°)
        self._pitch_bl = [self.spec.pitch_vane] * 3
        self._rotor_azimuth = self._rng.uniform(0.0, math.tau)
        self._imbalance_force_kn = 0.0
        self._local_ti_multiplier = 1.0
        self._wake_deficit = 0.0
        self._wake_meander_offset_m = 0.0
        self._wake_yaw_deflection_m = 0.0
        # Wake-added TI fraction (Crespo-Hernández) — combined upstream contribution (#103)
        self._wake_added_ti = 0.0
        # Atmospheric stability coupling (#99): α is farm-level time-varying,
        # applied with per-turbine permanent offset from individuality.
        self._effective_shear_alpha = 0.2 + self._individuality.get("wind_shear_exp_offset", 0.0)
        self._atm_stability = 0.0
        # Air density ρ(T, RH, P) — updated per step from ambient temp + humidity + pressure (#101, #106)
        self._air_density = self.spec.air_density
        self._ambient_pressure_pa = 101325.0
        self._sim_time = 0.0
        self._generated_power_kw = 0.0
        self._generator_speed = 0.0
        self._grid_voltage = 0.0
        self._grid_frequency = 0.0
        self._sync_progress = 0.0
        self._drivetrain_twist = 0.0
        self._state_timer = 0.0
        self._wind_ready_timer = 0.0
        # 起動或發電被風太小打斷、還在 PRE-PRODUCTION / START PRODUCTION 等風（WMOM-20261207-03）：狀態碼照手冊是
        # 4 / 5，但不發電、也不是真的在起動——風場總覽把它算待機（engine._scada_to_output）。被打斷時設、併網或
        # 離開 4 / 5 時清（_enter_state）；不看每一步的瞬間風速，風在切入附近時才不會一下待機一下運轉。風夠了、
        # 轉子還轉不到併網轉速（3.0–3.3 m/s）也一樣算等風——手冊 p.62：轉不到就留在起動位置等風。PRE-PRODUCTION 要
        # 對風、但風還不夠開始轉時也設，開始對風時清（WMOM-20261220-01）
        self.waiting_for_wind = False
        self._reset_wind_averages()
        self._restart_wait_timer = 0.0
        self._restart_block_timer = 0.0
        self._stop_requested = False
        self._stop_mode = "normal"
        self._shutdown_cause = "idle"
        self._grid_phase = self._rng.uniform(0.0, math.tau)
        self._grid_local_phase = self._rng.uniform(0.0, math.tau)
        self._grid_voltage_ref = self.spec.nominal_voltage + self._individuality["grid_voltage_bias"] * self._volt_scale()
        self._grid_frequency_ref = self.spec.grid_frequency_nominal
        # 併網點的保護電驛（27 / 59 / 81 / 51，WMOM-20260505-27）：設定值帶這台機組的個體差；沒有亂數
        self.relays = ProtectionRelaySet(
            RelaySettings.for_turbine(
                hz_margin=self._individuality["grid_trip_margin_hz"],
                volt_margin_pu=self._individuality["grid_trip_margin_v"] / Z72_NOMINAL_VOLTAGE_V,
                ride_through_scale=self._individuality["grid_ride_through_scale"]),
            nominal_frequency_hz=self.spec.grid_frequency_nominal)
        # 葉片零點校正誤差（WMOM-20261021-12）：真實機組試車時把葉片間差異校到約 ±0.1–0.2°。原 σ 0.12°
        # 讓兩片相差可達 0.6°，加上追蹤誤差就碰到手冊的葉片差異設定值（5 s > 1° → T2 335–337），
        # 健康機組長時間會偶發誤跳。只改 σ、不改抽樣次數：主 _rng 序列不位移
        self._pitch_offset_bl = [self._rng.normal(0, _PITCH_OFFSET_SIGMA_DEG) for _ in range(3)]
        self._pitch_stiction = [0.0, 0.0, 0.0]
        self._sensor_bias: Dict[str, float] = {}
        self._sensor_stuck_until: Dict[str, float] = {}
        self._sensor_last: Dict[str, float] = {}
        # 注入感測器故障的 tag「沒有故障時」的讀值（同一個雜訊樣本另算，WMOM-20261021-08-c）：風場尾流模型的偏航
        # 輸入取風向標 1 讀值，感測器故障不能透過它影響其他機組
        self._unfaulted_readings: Dict[str, float] = {}
        self._sensor_last_unfaulted: Dict[str, float] = {}
        # 尾流模型的偏航輸入（度）：風向標 1 讀值，風向標 1 有感測器故障時用沒有故障的讀值
        self.wake_yaw_reading_deg = 0.0

        self.operator_stop = False
        self.operator_start_pending = False
        self.service_mode = False
        self.local_control = False
        self.curtailment_kw: Optional[float] = None

        self.fault_modifiers: Dict[str, float] = {}
        self.active_faults: List[Dict] = []

    def update_spec(self, spec: TurbineSpec):
        """Update turbine specifications and rebuild sub-models."""
        self.spec = spec
        self.thermal.heat_scale = thermal_heat_scale(spec)
        self.power_curve = PowerCurveModel(
            power_curve=spec.power_curve,
            rated_power_kw=spec.rated_power_kw,
            cut_in=spec.cut_in_speed + self._individuality["cut_in_offset"],
            rated_speed=spec.rated_speed,
            cut_out=math.inf,  # 見 __init__：切出由控制器依平均風速決定
            rotor_diameter=spec.rotor_diameter,
            cp_max=spec.cp_max,
            air_density=spec.air_density,
        )
        self.rotor_model = RotorSpeedModel(
            rotor_diameter=spec.rotor_diameter,
            optimal_tsr=spec.optimal_tsr,
            max_rpm=spec.max_rotor_rpm,
            rated_speed=spec.rated_speed,
            gear_ratio=spec.gear_ratio,
        )
        if spec.gear_ratio > 1.0:
            dt_spec = DrivetrainSpec.for_geared(overall_ratio=spec.gear_ratio)
        else:
            dt_spec = DrivetrainSpec.for_direct_drive()
        tooth_defect = self.drivetrain.tooth_defect
        self.drivetrain = DrivetrainModel(spec=dt_spec, individuality=self._individuality)
        if tooth_defect is not None and self.drivetrain.is_geared:   # 單齒缺陷是注入的狀態，換規格不等於換齒輪
            stage = min(tooth_defect.stage, len(dt_spec.gearbox_stages))
            self.drivetrain.set_tooth_defect(stage, tooth_defect.tooth, tooth_defect.severity)
        # 建構時依機型參數定的其他子模型也要跟著換（WMOM-20261202-01）。伺服器套用機型參數只走這裡：
        # 視在功率上限沒跟著換的話還是 Z72 的 2.3 MVA，3 MW 以上的機型變頻器過熱、跳 420 → 437 ＋ 021。
        # 只改數值、不重建物件：累積的疲勞損傷、振動的平滑狀態與各自的亂數都留著（Z72 重套同樣的規格時輸出不變）
        self.electrical.set_apparent_power_max(spec.rated_power_kw / 1000.0 * 1.15)
        self.vib_spectral.set_gear_ratio(spec.gear_ratio)
        self.fatigue.set_rating(spec.rated_power_kw, spec.rotor_diameter, spec.hub_height)
        self.relays.set_nominal_frequency(spec.grid_frequency_nominal)
        plc_enabled = self.plc.enabled
        self.plc = PlcProtection(spec)
        self.plc.enabled = plc_enabled
        # 平均風速與暴風停機旗標保留（改設定不是重啟機組）；只有窗長改了才重建該平均
        if self._wind_avg_10min.window_s != spec.cut_out_avg_window_s:
            self._wind_avg_10min = _RollingMean(spec.cut_out_avg_window_s)
        if self._wind_avg_gust.window_s != spec.cut_out_gust_window_s:
            self._wind_avg_gust = _RollingMean(spec.cut_out_gust_window_s)

    def step(self, wind_speed: float, wind_direction: float,
             ambient_temp: float = 25.0, dt: float = 1.0,
             grid_frequency_ref: Optional[float] = None,
             grid_voltage_ref: Optional[float] = None,
             ambient_humidity_pct: float = 65.0,
             local_ti_multiplier: float = 1.0,
             wake_deficit: float = 0.0,
             wake_meander_offset_m: float = 0.0,
             wake_yaw_deflection_m: float = 0.0,
             wake_added_ti: float = 0.0,
             wind_shear_exp_base: float = 0.2,
             atm_stability: float = 0.0,
             air_density: float = 1.225,
             ambient_pressure_pa: float = 101325.0,
             effective_ti: float = 0.10) -> Dict[str, float]:
        """Advance the turbine physics simulation by one timestep and return all SCADA tag values."""
        s = self.spec
        self._local_ti_multiplier = max(0.0, float(local_ti_multiplier))
        self._wake_deficit = max(0.0, min(0.70, float(wake_deficit)))
        # 3 倍轉子直徑處的側向位移：上限也跟著轉子直徑（Z72 是 80 m，WMOM-20261223-02）
        offset_limit = 80.0 * (s.rotor_diameter / REFERENCE_ROTOR_DIAMETER_M)
        self._wake_meander_offset_m = max(-offset_limit, min(offset_limit, float(wake_meander_offset_m)))
        self._wake_yaw_deflection_m = max(-offset_limit, min(offset_limit, float(wake_yaw_deflection_m)))
        # Wake-added TI fraction from upstream sources (Crespo-Hernández, #103)
        self._wake_added_ti = max(0.0, min(0.40, float(wake_added_ti)))
        # Atmospheric stability: farm-level α base + per-turbine permanent offset (#99)
        shear_offset = self._individuality.get("wind_shear_exp_offset", 0.0)
        self._effective_shear_alpha = max(
            0.04, min(0.35, float(wind_shear_exp_base) + float(shear_offset))
        )
        self._atm_stability = max(-1.0, min(1.0, float(atm_stability)))
        # Air density ρ(T, RH, P) drives aero power (P ∝ ρ·V³) and thrust (F ∝ ρ·V²) (#101, #106)
        self._air_density = max(0.95, min(1.35, float(air_density)))
        self.power_curve.air_density = self._air_density
        # Ambient pressure (#106): reported as hPa for SCADA trend readability
        self._ambient_pressure_pa = max(90000.0, min(105000.0, float(ambient_pressure_pa)))
        self._sim_time += dt
        self._update_grid_reference(dt, grid_frequency_ref, grid_voltage_ref)
        fault_physics = self._get_fault_physics()
        # grid_voltage_sag: depress the local terminal voltage before derate / ride-through
        # evaluation (_grid_voltage_ref is re-assigned every step, so this never compounds).
        self._grid_voltage_ref *= fault_physics["grid_voltage_scale"]
        effective_wind_speed = max(
            0.0,
            wind_speed * fault_physics["wind_scale"] * self._individuality["wind_sensor_scale"]
        )
        grid_derate = self._get_grid_derate()
        grid_trip = self._check_grid_trip(dt)

        self._update_state(effective_wind_speed, dt)
        is_producing = self.tur_state == 6
        is_starting = self.tur_state in (4, 5)
        is_normal_stop = self.tur_state == 9
        is_emergency_stop = self.tur_state == 7

        # 電驛動作只對還連著電網的機組要求停機；已經停下來的機組由「電網異常不起動」擋著（_update_state），
        # 不再每隔一個延時要求一次停機——那會讓停著的機組在 SHUTDOWN 與 NORMAL STOP 之間來回、事件流多出
        # 一串狀態轉換
        if grid_trip is not None and grid_trip.action == "emergency" and self.tur_state in (4, 5, 6, 8, 9):
            self.operator_start_pending = False
            self._request_stop("emergency", "grid_trip", relay=grid_trip)
            is_producing = self.tur_state == 6
            is_starting = self.tur_state in (4, 5)
            is_normal_stop = self.tur_state == 9
            is_emergency_stop = self.tur_state == 7
        elif grid_trip is not None and self.tur_state in (4, 5, 6, 8):
            self._request_stop("normal", "grid_protection", relay=grid_trip)

        # PRE-PRODUCTION 對風中（機艙還沒對準）葉片還在順槳附近（76°）、機艙不對風，轉子不轉起來——和 STANDBY 一樣；
        # 對準了才照起動的路加速（WMOM-20261220-01）。轉速模型不看葉片角度，以前 4 只停 3 秒看不出來，現在對風要
        # 幾分鐘，不擋的話轉子在 4 就空轉到運轉轉速。偏差在死區內的起動和以前逐位元相同
        rotor_starting = is_starting and not (self.tur_state == 4 and not self.yaw.angle_ok)
        aero_rotor_speed = self.rotor_model.step(
            self.rotor_speed, effective_wind_speed, s.cut_in_speed,
            is_producing, rotor_starting, dt
        )
        aero_rotor_speed += fault_physics["rotor_speed_bias"] * dt

        # Compute full aerodynamics via Cp(λ,β) surface (#27)
        aero_out = self.power_curve.get_power_cp(
            effective_wind_speed, self.rotor_speed, self.pitch_angle, dt)

        # Tower shadow: 3P torque/thrust modulation (#69)
        omega_rad = self.rotor_speed * math.pi / 30.0
        self._rotor_azimuth = (self._rotor_azimuth + omega_rad * dt) % math.tau
        ts_amp = self._individuality["tower_shadow_amp"]
        ts_sigma = 0.15
        ts_factor = 1.0
        for i in range(3):
            blade_az = (self._rotor_azimuth + i * math.tau / 3.0) % math.tau
            delta = abs(blade_az - math.pi)
            if delta > math.pi:
                delta = math.tau - delta
            ts_factor -= ts_amp / 3.0 * math.exp(-0.5 * (delta / ts_sigma) ** 2)
        aero_out.aero_torque_knm *= ts_factor
        aero_out.thrust_kn *= ts_factor
        aero_out.power_kw *= ts_factor

        # Wind shear: 1P torque modulation from vertical wind profile (#71)
        # V(h) = V_hub × (h/h_hub)^α — blade sweeps different wind speeds
        # α is now farm-level time-varying (diurnal stability, #99) + per-turbine offset
        shear_exp = self._effective_shear_alpha
        R = s.rotor_diameter / 2.0
        H = s.hub_height
        shear_torque_factor = 0.0
        for i in range(3):
            blade_az = (self._rotor_azimuth + i * math.tau / 3.0) % math.tau
            h_blade = H + R * 0.7 * math.cos(blade_az)
            h_blade = max(10.0, h_blade)
            shear_torque_factor += (h_blade / H) ** (shear_exp * 2.0)
        shear_torque_factor /= 3.0  # average across 3 blades, force ~ V²
        aero_out.aero_torque_knm *= shear_torque_factor
        aero_out.thrust_kn *= shear_torque_factor

        # Wind veer: direction offset with height → equivalent yaw error per blade (#79)
        # Stability × Ekman coupling (#111): veer rate scales with atmospheric
        # stability (Holton 5.3, Stull 8.5, van der Laan 2017). Stable ABL
        # (s<0) preserves the Ekman spiral → strong veer; convective ABL (s>0)
        # mixes it out → weak veer. Per-turbine offset stays as site/manufacturing
        # variance on top of the atmospheric trend.
        veer_base = self._individuality.get("wind_veer_rate", 0.10)
        veer_factor = max(0.3, min(2.5, 1.0 - 1.0 * self._atm_stability))
        veer_rate = veer_base * veer_factor
        if is_producing and omega_rad > 0.1 and veer_rate > 0:
            veer_power_loss = 0.0
            for i in range(3):
                blade_az = (self._rotor_azimuth + i * math.tau / 3.0) % math.tau
                veer_offset_rad = math.radians(veer_rate * R * math.cos(blade_az))
                veer_power_loss += (1.0 - math.cos(veer_offset_rad) ** 2) / 3.0
            aero_out.aero_torque_knm *= (1.0 - veer_power_loss)
            aero_out.power_kw *= (1.0 - veer_power_loss)

        # Blade mass imbalance: centrifugal force F = Δm × r_cg × ω² (#72)
        blade_mass_offsets = self._individuality["blade_mass_offsets"]
        blade_mass_kg = 4000.0 * (R / 35.0) ** 2.5
        r_cg = R / 3.0
        omega_sq = omega_rad ** 2
        imb_fx = 0.0
        imb_fy = 0.0
        for i in range(3):
            dm = blade_mass_offsets[i] * blade_mass_kg
            blade_az = (self._rotor_azimuth + i * math.tau / 3.0) % math.tau
            imb_fx += dm * r_cg * omega_sq * math.cos(blade_az)
            imb_fy += dm * r_cg * omega_sq * math.sin(blade_az)
        self._imbalance_force_kn = math.sqrt(imb_fx ** 2 + imb_fy ** 2) / 1000.0

        # Use new DrivetrainModel (#28) instead of inline dynamics
        (
            self.rotor_speed,
            gen_speed,
            drivetrain_loss_kw,
            brake_heat_kw,
            torsion_vib_lss,
            torsion_vib_hss,
        ) = self.drivetrain.step(
            aero_rotor_speed=aero_rotor_speed,
            current_rotor_speed=self.rotor_speed,
            aero_torque_knm=aero_out.aero_torque_knm,
            aero_load_factor=aero_out.aero_load_factor,
            dt=dt,
            is_producing=is_producing,
            is_starting=is_starting,
            is_normal_stop=is_normal_stop,
            is_emergency_stop=is_emergency_stop,
            ambient_temp=ambient_temp,
        )
        # Combined torsion vibration (backward compatible single value)
        torsion_vib = torsion_vib_lss + torsion_vib_hss * 0.5

        # Use Cp-based power when producing, fallback to lookup otherwise
        if is_producing and aero_out.power_kw > 0:
            aerodynamic_power_kw = (
                aero_out.power_kw
                * fault_physics["power_scale"]
                * self._individuality["power_scale"]
                * grid_derate
            )
        else:
            aerodynamic_power_kw = (
                self.power_curve.get_power(effective_wind_speed)
                * fault_physics["power_scale"]
                * self._individuality["power_scale"]
                * grid_derate
            )
        # Allow brief overshoot matching power_curve Region 3 Cp-based output
        effective_limit = s.rated_power_kw * 1.04
        if self.curtailment_kw is not None:
            effective_limit = min(effective_limit, self.curtailment_kw)
        elif s.curtailment_kw is not None:
            effective_limit = min(effective_limit, s.curtailment_kw)
        aerodynamic_power_kw = min(aerodynamic_power_kw, effective_limit)

        if is_producing:
            target_power_kw = aerodynamic_power_kw
        elif is_starting:
            rotor_gate = min(1.0, self.rotor_speed / max(1.0, self.rotor_model.rated_rpm * 0.9))
            target_power_kw = aerodynamic_power_kw * self._sync_progress * rotor_gate * 0.2
        else:
            target_power_kw = 0.0

        # Region 3: shorter ramp tau (2s) lets pitch-lag power variation pass through;
        # Region 2: keep 4s to smooth partial-load transitions
        region3 = is_producing and effective_wind_speed >= s.rated_speed
        ramp_tau = 2.0 if region3 else 4.0 if is_producing else 2.0
        if is_normal_stop:
            ramp_tau = 2.0
        elif is_emergency_stop:
            ramp_tau = 0.35
        alpha = 1.0 - math.exp(-dt / ramp_tau)
        self._generated_power_kw += (target_power_kw - self._generated_power_kw) * alpha
        gen_power_kw = max(0.0, self._generated_power_kw)

        pitch_before = self.pitch_angle
        self._calc_pitch(effective_wind_speed, is_producing, dt)
        self._pitch_bl[0] += fault_physics["blade1_pitch_bias"]
        pitch_currents = self._pitch_motor_currents(
            abs(self.pitch_angle - pitch_before) / dt if dt > 0 else 0.0,
            aero_out.thrust_kn, fault_physics["pitch1_friction_a"])  # type: ignore[arg-type]  # 見 _get_fault_physics

        # For direct-drive PMSG, the converter outputs grid frequency regardless of rotor speed
        mechanical_freq = (gen_speed * s.generator_poles / 2) / 60.0 if (is_producing or is_starting) else 0.0
        if s.gear_ratio <= 1.0:
            # Direct-drive: converter always outputs grid frequency when producing
            target_freq = self._grid_frequency_ref if (is_producing or is_starting) else 0.0
        else:
            target_freq = self._grid_frequency_ref if is_producing else mechanical_freq if is_starting else 0.0
        target_voltage = self._grid_voltage_ref if (is_producing or is_starting) else 0.0
        elec_alpha = 1.0 - math.exp(-dt / (1.0 if is_producing else 0.75))
        self._grid_frequency += (target_freq - self._grid_frequency) * elec_alpha
        self._grid_voltage += (target_voltage - self._grid_voltage) * elec_alpha
        if is_normal_stop:
            self._grid_frequency = max(0.0, self._grid_frequency - 6.0 * dt)
            self._grid_voltage = max(0.0, self._grid_voltage - 95.0 * self._volt_scale() * dt)
        elif is_emergency_stop:
            self._grid_frequency = max(0.0, self._grid_frequency - 30.0 * dt)
            self._grid_voltage = max(0.0, self._grid_voltage - 400.0 * self._volt_scale() * dt)

        gen_freq = self._grid_frequency if (is_producing or is_starting) else 0.0
        gen_voltage = self._grid_voltage if (is_producing or is_starting) else 0.0
        gen_power_kw = max(0.0, gen_power_kw - drivetrain_loss_kw)
        cnv_gn_pwr = gen_power_kw
        converter_eff = (0.985 if is_producing else 0.95) - (self._individuality["converter_loss_scale"] - 1.0) * 0.02
        converter_eff = max(0.90, min(0.992, converter_eff))
        cnv_gd_pwr = gen_power_kw * converter_eff

        # Electrical response model: frequency-watt, reactive power, ride-through
        elec_out = self.electrical.step(
            gen_power_kw=cnv_gd_pwr,
            grid_frequency_hz=self._grid_frequency_ref,
            grid_voltage_v=self._grid_voltage_ref,
            nominal_freq_hz=s.grid_frequency_nominal,
            nominal_voltage_v=s.nominal_voltage,
            rated_power_kw=s.rated_power_kw,
            dt=dt,
            is_producing=is_producing,
            is_starting=is_starting,
        )

        # Apply frequency-watt derate to grid-side power
        # 下垂降載少送出的功率（變槳少擷取）不是變頻器的熱：熱只算效率損失。原本整段差額都算進變頻器發熱，
        # 頻率偏高未跳機時冷卻水溫一分鐘升 18 °C、誤送 420（WMOM-20261021-08-b）。沒有降載時為 0，健康輸出不變
        withheld_kw = 0.0
        if is_producing:
            withheld_kw = cnv_gd_pwr * (1.0 - elec_out["freq_watt_derate"])
            cnv_gd_pwr = elec_out["active_power_kw"]

        # Check ride-through trip
        elec_trip = self.electrical.should_trip()
        if elec_trip and self.tur_state not in (7, 9, 1):
            self.cmd_emergency_stop(cause=f"ride_through:{elec_trip}")

        reactive_power_kvar = elec_out["reactive_power_kvar"]
        power_factor = elec_out["power_factor"]
        apparent_power_kva = elec_out["apparent_power_kva"]

        gen_current = (
            apparent_power_kva * 1000 / (gen_voltage * math.sqrt(3))
            if gen_voltage > 0 and apparent_power_kva > 0 else 0.0
        )
        # 過電流電驛（51，後備）：主保護（電壓 / 頻率電驛、穿越曲線）這一步已經要求停機時不再判定
        grid_current_pu = self._grid_current_pu(apparent_power_kva)
        oc_trip = self.relays.step_current(grid_current_pu if not self._stop_requested else 0.0, dt, self._sim_time)
        if oc_trip is not None and self.tur_state not in (7, 9, 1):
            self.operator_start_pending = False
            self._request_stop("emergency", "grid_trip", relay=oc_trip)
        if is_producing:
            cnv_dc_vtg = 1100.0
        elif is_starting:
            cnv_dc_vtg = 900.0 + self._sync_progress * 200.0
        else:
            cnv_dc_vtg = 0.0

        # 自動偏航從 PRE-PRODUCTION 起就開（手冊 §6.8.1.1「yaw control is switched to AUTO YAW」）：起動中、
        # 等風中（4 / 5）也對風，風速條件不夠時不開始轉（WMOM-20261220-01；以前只在發電時偏航）
        yaw_out = self.yaw.step(wind_direction, self.tur_state in (4, 5, 6), dt, wind_ok=self._yaw_wind_ok)
        # The yaw controller follows wind vane 1. A drifting vane 1 (yaw_sensor_drift)
        # therefore turns the nacelle until vane 1 reads ~0: the rotor is physically
        # misaligned by −drift, vane 1 still shows only the controller residual, and
        # vane 2 shows the true misalignment. Yaw slippage (hydraulic_leak) is a real
        # misalignment seen by both vanes. yaw_out["yaw_error"] keeps feeding fatigue
        # and yaw skew with the physical misalignment (+ the per-turbine vane 1 mounting
        # bias, as before); the farm wake model takes the vane 1 reading instead
        # (wake_yaw_reading_deg).
        # Both vanes mounted off by the same angle (yaw_misalignment, WMOM-20261021-08-c): the controller nulls
        # vane 1, so the rotor sits misaligned by −offset while both vanes agree (no 233).
        vane1_drift = fault_physics["vane1_drift_deg"]
        mount_offset = fault_physics["vane_mount_offset_deg"]
        physical_misalignment = (yaw_out["yaw_error"] + fault_physics["yaw_error_bias"] - vane1_drift
                                 - mount_offset)
        vane2_error = physical_misalignment + self._vane2_bias + mount_offset
        yaw_out["yaw_error"] = physical_misalignment + self._individuality["yaw_sensor_bias"]
        vane1_reading = yaw_out["yaw_error"] + vane1_drift + mount_offset
        yaw_out["brake_pressure"] += fault_physics["yaw_brake_bias"]

        # Coolant leak from converter_cooling_fault (#75)
        leak_rate = fault_physics.get("coolant_leak_lph", 0.0)
        self.cooling.water_loop.set_leak_rate(leak_rate)
        # Worn pump impeller (converter_cooling_pump_wear, WMOM-20261021-08-c)
        self.cooling.water_loop.pump_flow_scale = fault_physics["pump_flow_scale"]

        # Cooling system model (#29) — produces cooling_bias for thermal model.
        # Humidity (#89) derates air-cooled paths via density + condensation.
        cooling_bias = self.cooling.step(
            gen_power_kw, ambient_temp, effective_wind_speed, dt,
            turbine_running=is_producing,
            ambient_humidity_pct=ambient_humidity_pct,
        )
        # Merge fault cooling bias (multiplicative)
        for key in cooling_bias:
            cooling_bias[key] *= fault_physics["cooling_bias"].get(key, 1.0)

        # Separate main bearing and gearbox bearing heat (#28)
        main_brg_heat = self.drivetrain.main_bearing_heat_kw
        gbx_brg_heat = self.drivetrain.gearbox_bearing_heat_kw

        # Fault heat and drivetrain / brake / converter heat are ADDED per node.
        # (Previously a dict union let the right-hand operand overwrite the fault
        # heat for "bearing" / "nacelle" / "converter", so bearing_wear,
        # nacelle_cooling_failure and converter faults never heated anything —
        # WMOM-20261021-03a.)
        extra_heat = {
            key: value * self._individuality["thermal_scale"]
            for key, value in fault_physics["extra_heat"].items()
        }
        for key, value in {
            "bearing": main_brg_heat + gbx_brg_heat * 0.6,
            "rotor": brake_heat_kw * 0.30,
            "hub": brake_heat_kw * 0.24,
            "nacelle": brake_heat_kw * 0.10 + gbx_brg_heat * 0.4,
            "converter": max(0.0, cnv_gn_pwr - cnv_gd_pwr - withheld_kw),
        }.items():
            extra_heat[key] = extra_heat.get(key, 0.0) + value

        temps = self.thermal.step(
            gen_power_kw, cnv_gd_pwr, self.rotor_speed,
            ambient_temp, s.generator_efficiency, dt,
            wind_speed=effective_wind_speed,
            tur_state=self.tur_state,
            sync_progress=self._sync_progress,
            extra_heat=extra_heat,
            cooling_bias=cooling_bias,
            cooling_degradation=fault_physics["cooling_bias"],
        )

        vib_x, vib_y = self.vibration.step(
            self.rotor_speed, effective_wind_speed, gen_power_kw,
            turbulence=0.1, dt=dt
        )
        # Aero-load coupling into vibration (#27): thrust transients cause nacelle vibration
        vib_x += torsion_vib * 0.85 + aero_out.thrust_kn * 0.0008
        vib_y += torsion_vib * 0.55
        # HSS torsional mode adds higher-frequency vibration component
        vib_x += torsion_vib_hss * 0.35
        vib_y += torsion_vib_hss * 0.20
        vib_x += fault_physics["vibration_x"]
        vib_y += fault_physics["vibration_y"]
        if is_normal_stop:
            vib_x += 0.35 + abs(self._rng.normal(0, 0.12))
            vib_y += 0.30 + abs(self._rng.normal(0, 0.12))
        elif is_emergency_stop:
            vib_x += 1.30 + abs(self._rng.normal(0, 0.45))
            vib_y += 1.10 + abs(self._rng.normal(0, 0.40))

        # Spectral vibration bands (frequency decomposition + fault signatures)
        vib_bands = self.vib_spectral.step(
            rotor_speed_rpm=self.rotor_speed,
            wind_speed=effective_wind_speed,
            power_kw=gen_power_kw,
            rated_power_kw=s.rated_power_kw,
            turbulence=0.1,
            dt=dt,
            active_faults=self.active_faults,
            imbalance_force_kn=self._imbalance_force_kn,
            tooth_wear_index=self.drivetrain.tooth_wear_index,
            mesh_stiffness_ripple=self.drivetrain.mesh_stiffness_variation,
            tooth_defect_severity=self.drivetrain.tooth_defect_severity,
            tooth_defect_shaft_order=self.drivetrain.tooth_defect_shaft_order(),
        )

        # Vibration alarm thresholds (local feature)
        vib_alarms = self.vib_spectral.compute_alarms(
            bands=vib_bands,
            rotor_speed_rpm=self.rotor_speed,
            power_kw=gen_power_kw,
            rated_power_kw=s.rated_power_kw,
            dt=dt,
        )

        # Fatigue / structural load tracking (cloud feature)
        fatigue_out = self.fatigue.step(
            dt=dt,
            wind_speed=effective_wind_speed,
            rotor_speed_rpm=self.rotor_speed,
            power_kw=gen_power_kw,
            pitch_angle_deg=self._pitch_bl[0],
            yaw_error_deg=yaw_out["yaw_error"],
            thrust_kn=aero_out.thrust_kn,
            turbulence_intensity=0.1,
            is_producing=is_producing,
            is_starting=is_starting,
            is_emergency_stop=is_emergency_stop,
            rotor_azimuth_rad=self._rotor_azimuth,
            wind_shear_exponent=self._effective_shear_alpha,
            imbalance_force_kn=self._imbalance_force_kn,
            wind_veer_rate=veer_rate,
        )

        # IGCT water pressure now driven by cooling system pump (#29)
        water_pres = self.cooling.water_loop.pressure_bar
        if is_producing:
            igct_pres1 = water_pres * 1.0 + self._rng.normal(0, 0.08)
            igct_pres2 = water_pres * 0.94 + self._rng.normal(0, 0.08)
        elif is_starting:
            igct_pres1 = water_pres * 0.7 + self._sync_progress * 0.8 + self._rng.normal(0, 0.05)
            igct_pres2 = water_pres * 0.65 + self._sync_progress * 0.7 + self._rng.normal(0, 0.05)
        else:
            igct_pres1 = water_pres * 0.3 if is_normal_stop else 0.1 if is_emergency_stop else 0.0
            igct_pres2 = water_pres * 0.25 if is_normal_stop else 0.05 if is_emergency_stop else 0.0
        # Cooling water conductivity (µS/cm, WMOM-20261021-08-c; was miscomputed as a flow ratio): deionized water
        # rises ~2 %/°C with temperature, and when the deionizer resin is exhausted
        igct_cond = ((self._conductivity_base + fault_physics["conductivity_rise_us_cm"])
                     * (1.0 + _CONDUCTIVITY_TEMP_COEF * (temps["cnv_water"] - 25.0)))

        rotor_locked = 1 if self.tur_state in (1, 2, 3) else 0
        brake_active = 1 if self.tur_state in (1, 7, 9) else 0

        # ── Glauert yaw-skew factor (#125) shared by NTF + WVTF ──
        # Under yaw misalignment γ, axial induction collapses as cos²(γ) (Glauert
        # 1935 / Coleman skewed-wake / Burton et al. 2011 §3.10) and the rotor
        # swirl vector projects onto the nacelle plane by cos(γ). γ is clamped to
        # ±45° (beyond that the BEM closed form breaks down).
        yaw_err_deg = max(-45.0, min(45.0, yaw_out["yaw_error"]))
        cos_gamma = math.cos(math.radians(yaw_err_deg))
        cos2_gamma = cos_gamma * cos_gamma

        # ── Nacelle Anemometer Transfer Function (#117, IEC 61400-12-1 Annex D) ──
        # ── + Glauert yaw skewed-flow correction (#125, Burton et al. 2011 §3.10) ──
        # Real cup/sonic anemometer sits ~1.5R behind hub on top of nacelle, so it
        # reads systematically below free-stream because of axial induction.
        # a = 0.5(1 − √(1 − Ct)) (1-D momentum theory); k_pos≈0.55 weights the
        # induction at the anemometer position. Stopped/parked rotor sees a small
        # bluff-body speed-up (+4%) instead of induction. Yaw-skew correction
        # (#125): induction reduction scales by cos²(γ).
        ct_clip = max(0.0, min(0.95, aero_out.ct))
        induction_a = 0.5 * (1.0 - math.sqrt(1.0 - ct_clip)) if ct_clip > 0 else 0.0
        yaw_skew_rad = math.radians(max(-45.0, min(45.0, yaw_out["yaw_error"])))
        yaw_skew_cos = math.cos(yaw_skew_rad)
        induction_a_yawed = induction_a * yaw_skew_cos * yaw_skew_cos
        if (is_producing or is_starting) and self.rotor_speed > 1.0:
            ntf_factor = 1.0 - 0.55 * induction_a * cos2_gamma
        else:
            ntf_factor = 1.04
        ntf_factor = max(0.78, min(1.10, ntf_factor))
        nac_anem_raw = effective_wind_speed * ntf_factor

        # ── Cup-Anemometer Overspeeding Bias (#127, IEC 61400-12-1 Annex H) ──
        # Cup-type anemometers respond faster to gusts than to lulls (asymmetric
        # drag torque, D ∝ V²), producing a long-term mean reading biased high
        # by k_overspeed · TI² (Kristensen 1998 Risø-R-1024; Pedersen 2006
        # Risø-R-1473).  k=1.5 for heated Risø Class 1 cup; sonic anemometers
        # k≈0.  Combine atmospheric (#99 effective_ti × #91 pocket multiplier)
        # with wake-added TI (#103) in quadrature: independent stochastic sources.
        # Stopped/parked rotor: cup not turning → bias = 1.0 (unchanged baseline).
        if (is_producing or is_starting) and self.rotor_speed > 1.0:
            ti_pocket = max(0.0, float(effective_ti)) * self._local_ti_multiplier
            ti_local_total = math.sqrt(ti_pocket * ti_pocket + self._wake_added_ti * self._wake_added_ti)
            overspeed_bias = 1.0 + 1.5 * ti_local_total * ti_local_total
            overspeed_bias = min(overspeed_bias, 1.10)
        else:
            overspeed_bias = 1.0
        nac_anem_raw *= overspeed_bias

        # ── Nacelle Wind Vane Transfer Function (#119, IEC 61400-12-2 Annex E) ──
        # ── + yaw projection (#125, Burton et al. 2011 §3.7 + projection geometry) ──
        # Real wind vane on top of nacelle reads systematic swirl bias from rotor wake.
        # θ_swirl ≈ Ct / (2·λ) [rad] (Burton et al. 2011, Wind Energy Handbook §3.7).
        # Right-handed rotor (industry standard, clockwise from upwind) → +bias.
        # Yaw-skew correction (#125): swirl vector projects onto nacelle plane by cos(γ).
        if (is_producing or is_starting) and self.rotor_speed > 1.0 and aero_out.tsr > 1.0:
            swirl_rad = (ct_clip / (2.0 * aero_out.tsr)) * cos_gamma
            vane_bias_deg = math.degrees(swirl_rad)
        else:
            vane_bias_deg = 0.0
        vane_bias_deg = max(-8.0, min(8.0, vane_bias_deg))
        nac_vane_raw = (wind_direction + vane_bias_deg) % 360.0

        grid_ln_kv = self._grid_voltage_ref / math.sqrt(3.0) / 1000.0
        # 併網側電流（A）：p.u. × 額定電流（變頻器視在功率上限 ÷ √3 ÷ 額定電壓）
        rated_grid_current_a = (self.electrical.spec.apparent_power_max_mva * 1.0e6
                                / (math.sqrt(3.0) * s.nominal_voltage) if s.nominal_voltage > 0.0 else 0.0)
        grid_current_a = grid_current_pu * rated_grid_current_a
        converter_on = self.tur_state in (4, 5, 6)
        relay_out = self.relays.outputs()
        start_blocked = (self._restart_inhibited() or self.relays.grid_abnormal or self.operator_stop
                         or self.service_mode or self._storm_stop)
        power_reduced = self.tur_state == 6 and (
            grid_derate < 1.0 or elec_out["freq_watt_derate"] < 0.99 or self.curtailment_kw is not None)

        output: Dict[str, float] = {
            "WTUR_TurSt": float(self.tur_state),
            "WTUR_TotPwrAt": round(cnv_gd_pwr, 2),
            "WGEN_GnPwrMs": round(gen_power_kw, 2),
            "WGEN_GnSpd": round(gen_speed, 2),
            "WGEN_GnVtgMs": round(gen_voltage, 2),
            "WGEN_GnCurMs": round(gen_current, 2),
            "WGEN_GnStaTmp1": temps["gen_stator"],
            "WGEN_GnAirTmp1": temps["gen_air"],
            "WGEN_GnBrgTmp1": temps["gen_bearing"],
            "WGEN_GnStaTmp2": round(temps["gen_stator"] + self._stator_rtd2_offset, 2),
            "WGEN_GnBrgTmp2": temps["gen_bearing2"],
            "WROT_RotSpd": round(self.rotor_speed, 3),
            "WROT_PtAngValBl1": round(self._pitch_bl[0], 2),
            "WROT_PtAngValBl2": round(self._pitch_bl[1], 2),
            "WROT_PtAngValBl3": round(self._pitch_bl[2], 2),
            "WROT_PtMotCurBl1": round(pitch_currents[0], 2),
            "WROT_PtMotCurBl2": round(pitch_currents[1], 2),
            "WROT_PtMotCurBl3": round(pitch_currents[2], 2),
            "WROT_RotTmp": temps["rotor"],
            "WROT_RotCabTmp": temps["hub_cabinet"],
            "WROT_LckngPnPos": 1.0 if rotor_locked else 0.0,
            "WROT_RotLckd": float(rotor_locked),
            "WROT_SrvcBrkAct": float(brake_active),
            "WCNV_CnvCabinTmp": temps["cnv_cabinet"],
            "WCNV_CnvDClVtg": round(cnv_dc_vtg, 2),
            # Grid-side phase-to-neutral voltage (kV) measured by the converter, as on the
            # real site SCADA (V_A_N / V_B_N / V_C_N); present whenever the turbine is
            # grid-connected, independent of production.
            "WCNV_VtgMsCnvGd1": round(grid_ln_kv * self._cnv_grid_phase_scale[0], 4),
            "WCNV_VtgMsCnvGd2": round(grid_ln_kv * self._cnv_grid_phase_scale[1], 4),
            "WCNV_VtgMsCnvGd3": round(grid_ln_kv * self._cnv_grid_phase_scale[2], 4),
            "WCNV_CnvGdPwrAt": round(cnv_gd_pwr, 2),
            "WCNV_CnvGnFrq": round(gen_freq, 3),
            "WCNV_CnvGnPwr": round(cnv_gn_pwr, 2),
            # ── 變頻器 / 併網側狀態（WMOM-20260505-26，真實 tag）──
            "WCNV_CnvBrkClsd": 1.0 if converter_on else 0.0,
            "WCNV_CnvDClChrgd": 1.0 if cnv_dc_vtg >= _DC_LINK_CHARGED_V else 0.0,
            "WCNV_CnvRdy2Strt": 1.0 if self.tur_state in (1, 2, 3) and not start_blocked else 0.0,
            "WCNV_CnvPwrRed": 1.0 if power_reduced else 0.0,
            "WCNV_CurMsCnvGd1": round(grid_current_a * self._grid_current_phase_scale[0], 2),
            "WCNV_CurMsCnvGd2": round(grid_current_a * self._grid_current_phase_scale[1], 2),
            "WCNV_CurMsCnvGd3": round(grid_current_a * self._grid_current_phase_scale[2], 2),
            "WCNV_CnvGdFrq": round(self._grid_frequency_ref, 4),
            # ── 保護電驛狀態（WMOM-20260505-27，模擬器內部）──
            "WGDC_Rly27St": float(relay_out.status_27),
            "WGDC_Rly59St": float(relay_out.status_59),
            "WGDC_Rly81St": float(relay_out.status_81),
            "WGDC_Rly51St": float(relay_out.status_51),
            "WGDC_Rly51Trv": relay_out.oc_travel_pct,
            "WGDC_RlyTripCnt": float(relay_out.trip_count),
            "WCNV_IGCTWtrCond": round(max(0.0, igct_cond), 3),
            "WCNV_IGCTWtrPres1": round(igct_pres1, 2),
            "WCNV_IGCTWtrPres2": round(igct_pres2, 2),
            "WCNV_IGCTWtrTmp": temps["cnv_water"],
            "WGDC_TrfCoreTmp": temps["transformer"],
            "WMET_WSpeedNac": round(effective_wind_speed, 2),
            "WMET_WDirAbs": round(wind_direction % 360, 2),
            "WMET_TmpOutside": round(ambient_temp, 2),
            "WMET_HumOutside": round(self.cooling.last_ambient_humidity, 2),
            "WMET_LocalTi": round(self._local_ti_multiplier * 100.0, 1),
            "WMET_WakeDef": round(self._wake_deficit * 100.0, 2),
            "WMET_WakeMndr": round(self._wake_meander_offset_m, 2),
            "WMET_WakeDefl": round(self._wake_yaw_deflection_m, 2),
            "WMET_WakeTi": round(self._wake_added_ti * 100.0, 2),
            "WMET_ShearAlpha": round(self._effective_shear_alpha, 4),
            "WMET_AtmStab": round(self._atm_stability, 3),
            "WMET_AirDensity": round(self._air_density, 4),
            "WMET_AmbPressure": round(self._ambient_pressure_pa / 100.0, 1),
            "WMET_WSpeedRaw": round(nac_anem_raw, 2),
            "WNAC_NacTmp": temps["nacelle"],
            "WNAC_NacCabTmp": temps["nac_cabinet"],
            "WNAC_VibMsNacXDir": round(vib_x, 3),
            "WNAC_VibMsNacYDir": round(vib_y, 3),
            "WYAW_YwVn1AlgnAvg5s": round(vane1_reading, 2),
            "WYAW_YwVn2AlgnAvg5s": round(vane2_error, 2),
            "WYAW_YwBrkHyPrs": round(max(0, yaw_out["brake_pressure"]), 2),
            "WYAW_YwBrkSealsLeak": 1.0 if fault_physics["yaw_leak_detector_bar"] > s.yaw_leak_detector_alarm_bar else 0.0,
            "WYAW_CabWup": round(yaw_out["cable_windup"], 2),
            "WSRV_SrvOn": 1.0 if self.service_mode else 0.0,
            # WMOM-20260505-26-a：映射既有真實狀態——operator_stop 由 cmd_stop()/
            # cmd_start()/cmd_reset() 翻轉；tur_state==7 為 emergency stop 狀態機狀態
            "WSRV_ManualOverride": 1.0 if self.operator_stop else 0.0,
            "WSRV_LockoutState": 1.0 if self.tur_state == 7 else 0.0,
            "MBUS_Contact2": 1.0 if self.local_control else 0.0,
            # ── Drivetrain tags ──
            "WDRV_GbxOilTmp": round(self.drivetrain.oil_temperature, 2),
            "WDRV_GbxToothWear": round(self.drivetrain.tooth_wear_index * 100.0, 3),
            # 單齒缺陷（WMOM-20260505-28；只有齒輪箱機型有值，模擬器內部）
            "WDRV_TthDefSev": round(self.drivetrain.tooth_defect_severity * 100.0, 2),
            "WVIB_GearEnvFreq": round(vib_bands.tooth_defect_freq, 3),
            "WVIB_GearEnvAmp": round(vib_bands.gear_envelope_amp, 4),
            # ── Electrical response tags ──
            "WCNV_ReactPwr": round(reactive_power_kvar, 2),
            "WCNV_PwrFactor": round(power_factor, 4),
            "WCNV_AppPwr": round(apparent_power_kva, 2),
            "WCNV_FreqWattDerate": round(elec_out["freq_watt_derate"], 4),
            "WCNV_InertiaPwr": round(elec_out["inertia_power_kw"], 2),
            "WCNV_CnvMode": float({"idle": 0, "starting": 1, "normal": 2,
                                    "freq_response": 3, "voltage_support": 4,
                                    "ride_through": 5}.get(elec_out["converter_mode"], 0)),
            "WCNV_RtBand": float(elec_out["ride_through_band"]),
            # ── Vibration spectral band tags ──
            "WVIB_Band1pX": round(vib_bands.band_1p_x, 4),
            "WVIB_Band1pY": round(vib_bands.band_1p_y, 4),
            "WVIB_Band3pX": round(vib_bands.band_3p_x, 4),
            "WVIB_Band3pY": round(vib_bands.band_3p_y, 4),
            "WVIB_BandGearX": round(vib_bands.band_gear_x, 4),
            "WVIB_BandGearY": round(vib_bands.band_gear_y, 4),
            "WVIB_BandHfX": round(vib_bands.band_hf_x, 4),
            "WVIB_BandHfY": round(vib_bands.band_hf_y, 4),
            "WVIB_BandBbX": round(vib_bands.band_bb_x, 4),
            "WVIB_BandBbY": round(vib_bands.band_bb_y, 4),
            "WVIB_CrestFactor": round(vib_bands.crest_factor, 3),
            "WVIB_Kurtosis": round(vib_bands.kurtosis, 3),
            # ── Vibration alarm threshold tags (local feature) ──
            "WVIB_Alarm1p": float(vib_alarms.alarm_1p),
            "WVIB_Alarm3p": float(vib_alarms.alarm_3p),
            "WVIB_AlarmGear": float(vib_alarms.alarm_gear),
            "WVIB_AlarmHf": float(vib_alarms.alarm_hf),
            "WVIB_AlarmBb": float(vib_alarms.alarm_bb),
            "WVIB_AlarmCrest": float(vib_alarms.alarm_crest),
            "WVIB_AlarmKurt": float(vib_alarms.alarm_kurtosis),
            "WVIB_AlarmOverall": float(vib_alarms.alarm_overall),
            "WVIB_Thresh1pWarn": round(vib_alarms.thresh_1p_warn, 4),
            "WVIB_Thresh1pAlrm": round(vib_alarms.thresh_1p_alrm, 4),
            "WVIB_BpfoFreq": round(vib_bands.bpfo_freq, 2),
            "WVIB_BpfiFreq": round(vib_bands.bpfi_freq, 2),
            "WVIB_BpfoAmp": round(vib_bands.bpfo_amp, 4),
            "WVIB_BpfiAmp": round(vib_bands.bpfi_amp, 4),
            "WVIB_GmfFreq": round(vib_bands.gmf_freq, 2),
            "WVIB_Sideband1Amp": round(vib_bands.sideband_1_amp, 4),
            "WVIB_Sideband2Amp": round(vib_bands.sideband_2_amp, 4),
            "WVIB_SidebandRatio": round(vib_bands.sideband_ratio, 4),
            # ── Fatigue / structural load tags (cloud convention) ──
            "WLOD_TwrFaMom": fatigue_out["tower_fa_moment_knm"],
            "WLOD_TwrSsMom": fatigue_out["tower_ss_moment_knm"],
            "WLOD_BldFlapMom": fatigue_out["blade_flap_moment_knm"],
            "WLOD_BldEdgeMom": fatigue_out["blade_edge_moment_knm"],
            "WLOD_DelTwrFa": fatigue_out["del_tower_fa_knm"],
            "WLOD_DelTwrSs": fatigue_out["del_tower_ss_knm"],
            "WLOD_DelBldFlap": fatigue_out["del_blade_flap_knm"],
            "WLOD_DelBldEdge": fatigue_out["del_blade_edge_knm"],
            "WLOD_DmgTwrFa": fatigue_out["damage_tower_fa"],
            "WLOD_DmgTwrSs": fatigue_out["damage_tower_ss"],
            "WLOD_DmgBldFlap": fatigue_out["damage_blade_flap"],
            "WLOD_DmgBldEdge": fatigue_out["damage_blade_edge"],
            "WLOD_ProdHours": fatigue_out["production_hours"],
            "WLOD_AlmTwr": fatigue_out["alarm_level_tower"],
            "WLOD_AlmBld": fatigue_out["alarm_level_blade"],
            "WLOD_RulHours": fatigue_out["rul_hours"],
            # ── Rotor imbalance tag (#72) ──
            "WROT_ImbForce": round(self._imbalance_force_kn, 4),
            # ── Coolant level tags (#75) ──
            "WCOL_CoolantLvl": round(self.cooling.water_loop.coolant_level_pct, 1),
            "WCOL_CoolantAlm": float(self.cooling.water_loop.coolant_alarm_level),
        }

        # NOTE: fault_modifiers tag-offset path has been removed.
        # All fault effects now flow through _get_fault_physics() which
        # modifies physical causes (heat, friction, wind, cooling, pitch)
        # with operating-condition coupling. This ensures ML models must
        # learn physically grounded fault signatures.

        # Injected sensor faults (WMOM-20261021-08-a) change what one sensor measures — the
        # process (physics, control) is untouched. Both the PLC and SCADA see the faulty reading.
        sensor_faults: Dict[str, Tuple[str, float]] = fault_physics["sensor_faults"]  # type: ignore[assignment]  # 見 _get_fault_physics
        measured = self._apply_sensor_faults(output, sensor_faults)
        sensorized = self._apply_sensor_model(
            measured, unfaulted={tag: output[tag] for tag in sensor_faults if tag in output})
        self.wake_yaw_reading_deg = self._unfaulted_readings.get(
            "WYAW_YwVn1AlgnAvg5s", sensorized["WYAW_YwVn1AlgnAvg5s"])
        for tag, (mode, _value) in sensor_faults.items():
            if mode in ("pinned", "hold") and tag in sensorized:
                # a broken wire / failed encoder / seized sensor reads a constant, no noise
                sensorized[tag] = measured[tag]
                self._sensor_last[tag] = measured[tag]  # a later stuck-sensor event must not replay a clipped reading

        # The PLC judges the process values (pre sensor model): the sensor model's noise /
        # drift / stuck values are SCADA-acquisition artefacts tuned for trend realism and
        # too large for protection logic (see plc_protection docstring). Injected sensor faults
        # are the exception: the faulty sensor's reading is what the PLC gets. T1 = normal servo
        # stop, T2 = emergency pitch (_request_stop never downgrades a pending emergency).
        # Inputs that are not SCADA tags (WMOM-20261021-08-c): the converter's speed (direct-drive PMSG: from the
        # electrical frequency, i.e. the real rotor speed — the 029 reference), the ABB cooling unit's flow, and
        # the wind vane I/O readings (with acquisition noise) for the PLC's frozen-signal check (231 / 232)
        plc_inputs = {
            "converter_rotor_rpm": output["WROT_RotSpd"],
            "cooling_flow_ratio": self.cooling.water_loop.flow_lpm / max(self.cooling.spec.pump_flow_rated_lpm, 1.0),
            "vane1_io": sensorized["WYAW_YwVn1AlgnAvg5s"],
            "vane2_io": sensorized["WYAW_YwVn2AlgnAvg5s"],
        }
        for code, level in self.plc.evaluate(measured, self._sim_time, dt, producing=self.tur_state == 6,
                                             yawing=bool(yaw_out.get("is_yawing", 0.0)),
                                             unwinding=bool(yaw_out.get("is_unwinding", 0.0)),
                                             internal=plc_inputs):
            self._request_stop("emergency" if level == "T2" else "normal", f"plc:{code}")
        return sensorized

    def _restart_inhibited(self) -> bool:
        """PLC 跳機鎖存（含封鎖）或維修鎖期間不可啟動。"""
        return (self.maintenance_lock and self.lock_blocks_restart) or self.plc.restart_inhibited

    def _reset_wind_averages(self) -> None:
        """建立空的切出判定用平均風速，暴風停機旗標歸零（只在建構時）。"""
        self._wind_avg_10min = _RollingMean(self.spec.cut_out_avg_window_s)
        self._wind_avg_gust = _RollingMean(self.spec.cut_out_gust_window_s)
        self._storm_stop = False
        # 自動偏航的起動條件用的 5 秒 / 60 秒平均風速（手冊 p.46，WMOM-20261220-01）
        self._wind_avg_5s = _RollingMean(5.0)
        self._wind_avg_60s = _RollingMean(60.0)
        self._yaw_wind_ok = False

    def _update_yaw_wind(self, wind_speed: float, dt: float) -> None:
        """更新自動偏航的風速條件：5 秒平均 ≥ 3.5 m/s 且 60 秒平均 ≥ 3.0 m/s（手冊 p.46、Appendix D）。

        和切出判定一樣用本步的有效風速；平均還沒累積滿一個窗長時用已有的部分。

        Args:
            wind_speed: 本步有效風速（m/s）。
            dt: 時間步長（秒）。
        """
        avg_5s = self._wind_avg_5s.add(wind_speed, dt)
        avg_60s = self._wind_avg_60s.add(wind_speed, dt)
        self._yaw_wind_ok = (avg_5s >= YawModel.AUTO_YAW_MIN_WIND_5S
                             and avg_60s >= YawModel.AUTO_YAW_MIN_WIND_60S)

    def _update_storm_stop(self, wind_speed: float, dt: float) -> None:
        """更新暴風停機旗標（手冊事件 201）：10 分鐘平均 > 切出風速或 3 秒平均 > 陣風上限時成立，
        10 分鐘平均 < 回切風速才解除。

        平均值要累積滿一個窗長才判定：開機 / reset 後前 10 分鐘沒有「10 分鐘平均」，否則第一個
        陣風樣本就等於平均值，可能讓機組一開機就進暴風停機、且平均風速介於 20-25 m/s 時永遠不解除。
        這段期間由 3 秒平均（陣風上限）保護。

        Args:
            wind_speed: 本步有效風速（m/s）。
            dt: 時間步長（秒）。
        """
        s = self.spec
        avg_10min = self._wind_avg_10min.add(wind_speed, dt)
        avg_gust = self._wind_avg_gust.add(wind_speed, dt)
        avg_10min_valid = self._wind_avg_10min.is_full
        if ((avg_10min_valid and avg_10min > s.cut_out_speed)
                or (self._wind_avg_gust.is_full and avg_gust > s.cut_out_gust_speed)):
            self._storm_stop = True
        elif self._storm_stop and avg_10min_valid and avg_10min < s.cut_back_in_speed:
            self._storm_stop = False

    def _update_state(self, wind_speed: float, dt: float):
        s = self.spec
        st = self.tur_state
        self._update_storm_stop(wind_speed, dt)
        self._update_yaw_wind(wind_speed, dt)
        # 上限不再看瞬間風速：暴風停機（平均風速）期間不可啟動 / 重啟（WMOM-20261021-10）
        wind_ok = s.cut_in_speed <= wind_speed and not self._storm_stop
        strong_wind = wind_speed >= s.cut_in_speed + 0.6
        # Z72 direct-drive: converter decouples gen freq from grid freq.
        # For direct-drive (gear_ratio <= 1), sync is based on rotor speed threshold.
        # For geared turbines, sync requires frequency/voltage matching.
        if s.gear_ratio <= 1.0:
            # Direct-drive: converter ready when rotor reaches ~6 RPM (Z72 OEM spec)
            sync_ok = self.rotor_speed >= 6.0
        else:
            # 齒輪箱機型視為 DFIG：轉子側變頻器吃 ±30 % 轉差，發電機機械頻率落在電網頻率的 0.7–1.3 倍
            # 即可併網（WMOM-20261023-01：此前要求 ±0.25 Hz 同步窗，V90 轉子到上限 16.7 rpm 是 58.2 Hz
            # 對 60 Hz 永遠併不上；舊程式只因傳動鏈數值不穩定讓轉速掃過那個窗才碰巧併網）
            gen_mech_freq = (self.rotor_speed * s.gear_ratio * s.generator_poles / 2) / 60.0 if self.rotor_speed > 0 else 0.0
            sync_ok = (
                abs(self._grid_frequency_ref - gen_mech_freq) <= 0.3 * self._grid_frequency_ref
                and abs(self._grid_voltage_ref - self._grid_voltage) < 25.0 * self._volt_scale()
            )

        self._state_timer += dt
        self._restart_block_timer = max(0.0, self._restart_block_timer - dt)
        if wind_ok and strong_wind:
            self._wind_ready_timer += dt
        else:
            self._wind_ready_timer = 0.0

        # Z72: Software overspeed protection (Event 351) / hardware overspeed relay (Event 320)
        if self.rotor_speed > s.overspeed_software_rpm and st not in (7,):
            self._request_stop("emergency", "overspeed_software")
        if self.rotor_speed > s.overspeed_hardware_rpm and st not in (7,):
            self._request_stop("emergency", "overspeed_hardware")

        # 操作員停機 / 維修模式：還沒停好才要求停機。已經在 SHUTDOWN（1）的機組不再要求——每一步都要求
        # 的話，機組會在 SHUTDOWN 與 NORMAL STOP 之間每 13 秒來回一次，事件流裡是一串沒有意義的狀態轉換
        held = self.operator_stop or self.service_mode
        if held and st != 1:
            self._request_stop("normal", "operator")
        # 已有停機要求（例：PLC 剛以 T1 跳機）時不再要求，否則同模式的要求會把 shutdown_cause
        # 從 "plc:<碼>" 蓋成內部機制名稱
        if self.maintenance_lock and self.lock_blocks_restart and st in (4, 5, 6, 8) and not self._stop_requested:
            self._request_stop("normal", "maintenance_lock")
        # 電壓 / 頻率電驛始動中（電網還沒回到正常範圍）不起動
        inhibit = self._restart_inhibited() or self.relays.grid_abnormal
        # 暴風停機走正常停機（事件 201 是 I 類資訊事件，不是跳機）；已有停機要求時不改寫原因
        if self._storm_stop and st in (4, 5, 6, 8) and not self._stop_requested:
            self._request_stop("normal", "cut_out")

        if self._stop_requested and st not in (7, 9):
            self._enter_state(9 if self._stop_mode == "normal" else 7)
            st = self.tur_state

        if self.operator_start_pending and st in (1, 2, 3) and wind_ok and self._restart_block_timer <= 0.0 and not inhibit:
            self.operator_start_pending = False
            self._enter_state(8 if st == 3 else 4)
            st = self.tur_state

        # Auto-restart limits are per trip code (PlcProtection): over the limit the PLC raises A039 and
        # the turbine goes to SHUTDOWN until an operator reset (manual §6.8.1 / §8.3). Normal starts and
        # stops (low wind, cut-out) are not limited (WMOM-20261022-02).
        if st == 1:
            self._sync_progress = 0.0
            if wind_ok and not inhibit and not held:
                self._enter_state(2)
        elif st == 2:
            # 手冊 §6.8.1.1：STANDBY＝跳機都已清除，和風速無關——風小時在這裡等，不退回 SHUTDOWN。以前
            # 風速一低於切入就退回 1、一高於切入又進 2，風在切入附近時每 1–2 秒換一次（WMOM-20261207-03）
            if inhibit:
                pass  # Z72: stay in standby while a PLC trip is latched
            elif not self.operator_stop and self._wind_ready_timer >= 10.0 + self._individuality["start_delay_offset"] and self._restart_block_timer <= 0.0:
                self._enter_state(4)
        elif st == 3:
            self._restart_wait_timer += dt
            restart_delay = (
                8.0
                + self._individuality["restart_delay_offset"]
                + max(0.0, self._individuality["grid_reconnect_delay"])
            )
            if self.plc.auto_restart_blocked:
                # Z72: max restarts/hr of a trip exceeded (A039) → SHUTDOWN (state 1)
                self._enter_state(1)
            elif (self._restart_wait_timer >= restart_delay and wind_ok and not self.operator_stop
                  and not self.service_mode and self._restart_block_timer <= 0.0 and not inhibit):
                self._enter_state(2)
        elif st == 4:
            # Z72 Pre-Production: converter to standby, yaw to auto。進 START PRODUCTION 要「Wind speed OK」
            # （手冊 §6.8.1.1）；風太小時在這裡等、計時重來，不停機（WMOM-20261207-03）。也要「Yaw angle OK」：
            # 「When the rotor is aligned upwind, the Start Production state is entered」（p.61）——偏差超出死區時
            # 先對風、對準了才進（WMOM-20261220-01）
            if not wind_ok:
                self._state_timer = 0.0
                self.waiting_for_wind = True
            elif self._state_timer >= 3.0 and self.yaw.angle_ok:
                self._enter_state(5)
            elif self.yaw.is_yawing:
                # 開始對風了＝起動在走，不再算等風（開始轉之後轉到對準為止，不會一下等風一下起動）
                self.waiting_for_wind = False
            elif not self.yaw.angle_ok and not self._yaw_wind_ok and not self.yaw.is_unwinding:
                # 要對風、但風還不夠開始轉（手冊 p.46）：也是等風，風場總覽算待機。解纜不看風速、機艙在轉，不算
                self.waiting_for_wind = True
        elif st == 5:
            # Z72 Start Production: blades to startup (30°), then to work when rotor > 3.5 rpm。風太小、轉不到
            # 3.5 rpm 時「葉片留在起動位置，等風大到可以起動」（手冊 p.61–62）：不停機，計時重來、葉片回到起動位置
            if not wind_ok:
                self._state_timer = 0.0
                self.waiting_for_wind = True
            self._sync_progress = min(1.0, self._state_timer / 7.0)
            # Z72: rotor > 3.5 rpm → blades move to work; rotor > 6.0 rpm → converter production
            if wind_ok and self.rotor_speed >= 3.5 and self._state_timer >= 7.0 and sync_ok:
                self._enter_state(6)
        elif st == 6:
            self._sync_progress = 1.0
            # 風太小時變頻器停止發電、回到 START PRODUCTION 等風（葉片回起動位置），不跑整套正常停機——手冊的
            # 起停順序沒有因為風小而停機的路，起動完成後「一直運轉到操作員停機或跳機」（p.62）
            if wind_speed < s.cut_in_speed - 0.3:
                self._shutdown_cause = "below_cut_in"
                self._enter_state(5)
                self.waiting_for_wind = True
        elif st == 7:
            # Z72 Emergency Stop: blades go to vane (86°) via emergency pitch
            if self.rotor_speed < 0.3 and self._state_timer >= 4.0:
                self._stop_requested = False
                self._enter_state(3)
        elif st == 8:
            if wind_ok and self._restart_block_timer <= 0.0 and not inhibit:
                self._enter_state(4)
            else:
                self._enter_state(3)
        elif st == 9:
            # Z72 Normal Stop: blades to vane via servo
            if self.rotor_speed < 0.3 and self._state_timer >= 12.0:
                self._stop_requested = False
                self._enter_state(1)


    def _calc_pitch(self, wind_speed: float, is_producing: bool, dt: float):
        """Z72 pitch control with real setpoints from OEM manual.

        Angles:  vane=86°, startup=30°, work=-1°
        Emergency pitch: battery-driven DC motor, min 5°/s
        Normal servo: DC servo motor per blade
        """
        s = self.spec
        max_rate = 8.0 * self._individuality["pitch_response_scale"]

        if self.tur_state == 7:
            # Z72 Emergency: batteries drive blades to vane (86°)
            target = s.pitch_vane
            max_rate = max(s.pitch_emergency_rate, 18.0)  # emergency pitch speed
        elif self.tur_state == 9:
            # Z72 Normal Stop: servo drives blades to vane (86°)
            target = s.pitch_vane
            max_rate = 10.0
        elif self.tur_state == 4:
            # Z72 Pre-Production: blades stay near vane, preparing
            target = s.pitch_vane - 10.0  # ~76°, slight move from vane
            max_rate = 6.0
        elif self.tur_state == 5:
            # Z72 Start Production: blades go to startup (30°), then to work as rotor spins up
            if self._sync_progress < 0.4:
                target = s.pitch_startup  # 30°
            else:
                # Transition from startup to work position
                target = s.pitch_startup - self._sync_progress * (s.pitch_startup - s.pitch_work)
            max_rate = 7.5
        elif not is_producing:
            # Z72 Standby/Shutdown: blades at vane
            target = s.pitch_vane
        elif wind_speed < s.rated_speed:
            # Z72 Region 2 (partial load): pitch at work position for max Cp
            target = s.pitch_work  # -1°
        else:
            # Z72 Region 3 (full load): pitch to limit power
            excess_wind = wind_speed - s.rated_speed
            target = max(s.pitch_work, s.pitch_work + excess_wind * 2.0 + excess_wind ** 2 * 0.1)
            target = min(30.0, target)

        active_curtail = self.curtailment_kw if self.curtailment_kw is not None else s.curtailment_kw
        if is_producing and active_curtail is not None and active_curtail < s.rated_power_kw:
            curtail_ratio = active_curtail / s.rated_power_kw
            target = max(target, (1 - curtail_ratio) * 15.0)

        diff = target - self.pitch_angle
        if abs(diff) < 0.25:
            diff = 0.0
        command = max(-max_rate * dt, min(max_rate * dt, diff))
        self.pitch_angle += command

        # 各葉片獨立伺服追蹤共同指令。起動 / 緊急順槳以外的誤差（死區＋編碼器雜訊）要遠小於手冊的葉片差異
        # 設定值（5 s > 1°），否則健康機組會誤跳 T2 335–337（WMOM-20261021-12）；起動 / 緊急順槳時誤差較大，
        # 但 PLC 只在穩定發電時判定。只改雜訊 σ、不改抽樣次數：主 _rng 序列不位移
        transient = self.tur_state in (5, 7)
        deadband = _PITCH_DEADBAND_TRANSIENT_DEG if transient else _PITCH_DEADBAND_DEG
        spread = _PITCH_NOISE_TRANSIENT_DEG if transient else _PITCH_NOISE_DEG
        for i in range(3):
            blade_target = self.pitch_angle + self._pitch_offset_bl[i]
            blade_diff = blade_target - self._pitch_bl[i]
            if abs(blade_diff) < deadband:
                blade_diff = 0.0
            blade_rate = max_rate * (0.92 + i * 0.03)
            blade_change = max(-blade_rate * dt, min(blade_rate * dt, blade_diff))
            self._pitch_bl[i] += blade_change
            self._pitch_bl[i] += self._rng.normal(0, spread)

    def force_state(self, state: int):
        """Force the turbine into a specific state (1-9) for testing purposes."""
        if 1 <= state <= 9:
            self._enter_state(state)

    def cmd_stop(self):
        """Request a normal (controlled) shutdown initiated by the operator."""
        self.operator_stop = True
        self.operator_start_pending = False
        self._request_stop("normal", "operator")

    def cmd_start(self):
        """Request turbine startup; clears stop and service flags."""
        self.operator_stop = False
        self.service_mode = False
        self.operator_start_pending = True

    def cmd_reset(self):
        """復位：解除 latched trip 與控制旗標、回到 idle 準備重啟。

        本方法清除本機組的控制旗標與電氣/機械暫態讀數（發電量、轉速、電網電壓/頻率、
        同步進度、傳動扭轉、兩個 grid-trip 累積器，並 ``drivetrain.reset()``），
        亦含 transient ``fault_modifiers``。但由 ``FaultEngine`` 持有的故障「不會」在此
        被移除——那些故障需經維護中心（``/api/faults/clear``）才會解除。因此若故障仍
        active 且 tripped，引擎每步會再次 emergency-stop 本機組，復位無法讓帶病機組恢復發電。
        """
        self.plc.operator_reset(self._sim_time)
        self.operator_stop = False
        self.service_mode = False
        self.operator_start_pending = False
        self._stop_requested = False
        self._stop_mode = "normal"
        self._shutdown_cause = "reset"
        self._restart_block_timer = 3.0
        self._generated_power_kw = 0.0
        self._generator_speed = 0.0
        self._grid_voltage = 0.0
        self._grid_frequency = 0.0
        self._sync_progress = 0.0
        self._drivetrain_twist = 0.0
        self.relays.reset()
        self.fault_modifiers.clear()
        self.drivetrain.reset()
        if self.tur_state in (3, 7, 8, 9):
            self._enter_state(1)

    def cmd_service(self, on: bool):
        """Enter or exit service/maintenance mode."""
        self.service_mode = on
        if on:
            self.operator_stop = False
            self._request_stop("normal", "service")

    def cmd_curtail(self, power_kw: Optional[float]):
        """Set or clear power curtailment limit in kW."""
        self.curtailment_kw = power_kw

    def cmd_emergency_stop(self, cause: str = "emergency"):
        """Trigger immediate emergency stop with rapid braking."""
        self.operator_start_pending = False
        self._request_stop("emergency", cause)

    def get_control_status(self) -> dict:
        """Return current control flags and operational state summary."""
        return {
            "operator_stop": self.operator_stop,
            "service_mode": self.service_mode,
            "local_control": self.local_control,
            "curtailment_kw": self.curtailment_kw,
            "tur_state": self.tur_state,
            "stop_mode": self._stop_mode if self._stop_requested or self.tur_state == 7 else None,
            "shutdown_cause": self._shutdown_cause,
        }

    def restore_after_repair(self, scenario_ids: Iterable[str]) -> List[str]:
        """故障修好了：補回那些故障消耗掉、不會自己回來的物理狀態（``REPAIR_RESTORES``，WMOM-20261210-13）。

        以前修掉變頻器冷卻故障只停止洩漏、沒有補水，冷卻水留在見底，流量停在額定的 5 %，機組每次重啟發電
        幾秒就再跳 439 / 021。由引擎在故障從這台機組拿掉後的那一步、物理之前呼叫（不論哪一條清除路徑）。
        不抽亂數、不改其他狀態。

        Args:
            scenario_ids: 這一步從這台機組拿掉的故障情境 ID。

        Returns:
            補了哪些（例：``["coolant"]``），依名稱排序；沒有要補的回空串列。
        """
        items = sorted({item for sid in scenario_ids for item in REPAIR_RESTORES.get(sid, ())})
        for item in items:
            if item == "coolant":
                self.cooling.refill_coolant()
        return items

    def reset(self):
        """Full reset of turbine physics state to initial idle conditions.

        切出判定用的平均風速與暴風停機旗標不清除（WMOM-20261021-10）：風速歷史是環境量、不是機組
        狀態——否則暴風停機中的機組 reset（例：維護清除故障）後會立刻在暴風中重啟。
        """
        self.tur_state = 1
        self.rotor_speed = 0.0
        self.pitch_angle = self.spec.pitch_vane  # Z72: vane position (86°)
        self._pitch_bl = [self.spec.pitch_vane] * 3
        self._rotor_azimuth = self._rng.uniform(0.0, math.tau)
        self._imbalance_force_kn = 0.0
        self._local_ti_multiplier = 1.0
        self._wake_deficit = 0.0
        self._wake_meander_offset_m = 0.0
        self._wake_yaw_deflection_m = 0.0
        # Wake-added TI fraction (Crespo-Hernández) — combined upstream contribution (#103)
        self._wake_added_ti = 0.0
        # Atmospheric stability coupling (#99): α is farm-level time-varying,
        # applied with per-turbine permanent offset from individuality.
        self._effective_shear_alpha = 0.2 + self._individuality.get("wind_shear_exp_offset", 0.0)
        self._atm_stability = 0.0
        # Air density ρ(T, RH, P) — updated per step from ambient temp + humidity + pressure (#101, #106)
        self._air_density = self.spec.air_density
        self._ambient_pressure_pa = 101325.0
        self._sim_time = 0.0
        self._generated_power_kw = 0.0
        self._generator_speed = 0.0
        self._grid_voltage = 0.0
        self._grid_frequency = 0.0
        self._sync_progress = 0.0
        self._drivetrain_twist = 0.0
        self._state_timer = 0.0
        self._wind_ready_timer = 0.0
        self.waiting_for_wind = False
        self._restart_wait_timer = 0.0
        self._restart_block_timer = 0.0
        self._stop_requested = False
        self._stop_mode = "normal"
        self._shutdown_cause = "idle"
        self._grid_phase = self._rng.uniform(0.0, math.tau)
        self._grid_local_phase = self._rng.uniform(0.0, math.tau)
        self._grid_voltage_ref = self.spec.nominal_voltage
        self._grid_frequency_ref = self.spec.grid_frequency_nominal
        self.relays.reset()
        self.operator_stop = False
        self.service_mode = False
        self.operator_start_pending = False
        self.curtailment_kw = None
        self.fault_modifiers.clear()
        self.active_faults = []
        self._sensor_bias.clear()
        self._sensor_stuck_until.clear()
        self._sensor_last.clear()
        self._unfaulted_readings.clear()
        self._sensor_last_unfaulted.clear()
        self.drivetrain.reset()
        self.cooling.reset()
        self.electrical.reset()
        self.plc.reset()
        self.maintenance_lock = False
        self._contact_glitch_until = -1.0
        self._contact_next_glitch = None
        self._contact_instance = None
        self._held_sensor.clear()

    def _enter_state(self, state: int):
        self.tur_state = state
        self._state_timer = 0.0
        if state not in (4, 5):
            self.waiting_for_wind = False
        if state in (1, 2):
            self._sync_progress = 0.0
        elif state == 3:
            self._restart_wait_timer = 0.0
            self._sync_progress = 0.0
        elif state == 4:
            self._sync_progress = 0.0
        elif state == 5:
            self._sync_progress = 0.0
        elif state == 6:
            self._sync_progress = 1.0
        if state in (4, 6, 8):
            self.plc.on_restart(self._sim_time)
        if state in (7, 9):
            self._restart_block_timer = max(self._restart_block_timer, 20.0 if state == 7 else 10.0)

    def _request_stop(self, mode: str, cause: Optional[str] = None, relay: Optional[RelayTrip] = None):
        cause = cause or mode
        if self._stop_requested and self._stop_mode == "emergency" and mode != "emergency":
            # A pending emergency stop is never downgraded by a later normal request
            # (operator flag, maintenance lock, a T1 trip in the same stop cycle).
            return
        if not self._stop_requested or cause != self._shutdown_cause:
            # Existing physics protections (overspeed, LVRT / grid, cut-out) get their
            # Z72 event code; other causes are ignored by the PLC.
            self.plc.note_protection_stop(cause, self._sim_time, relay=relay)
        self._stop_requested = True
        self._stop_mode = mode
        self._shutdown_cause = cause

    def _volt_scale(self) -> float:
        """電壓的個體差 / 局部波動 / 雜訊（照 Z72 的 3.5 kV 定的伏特值）換到這個機型額定電壓的倍數；Z72＝1.0。"""
        return self.spec.nominal_voltage / Z72_NOMINAL_VOLTAGE_V

    def _update_grid_reference(self, dt: float, grid_frequency_ref: Optional[float] = None,
                               grid_voltage_ref: Optional[float] = None):
        self._grid_phase = (self._grid_phase + dt * 0.03) % math.tau
        self._grid_local_phase = (self._grid_local_phase + dt * 0.05) % math.tau
        # 伏特的項各自乘上倍數（× 1.0 不改值）：Z72 的結果與抽樣次數都和原本一樣
        k = self._volt_scale()
        freq_base = self.spec.grid_frequency_nominal + 0.08 * math.sin(self._grid_phase) + self._rng.normal(0.0, 0.01)
        volt_base = (self.spec.nominal_voltage + self._individuality["grid_voltage_bias"] * k
                     + 6.0 * k * math.sin(self._grid_phase * 0.7 + 0.4) + self._rng.normal(0.0, 0.8) * k)
        farm_freq = grid_frequency_ref if grid_frequency_ref is not None else freq_base
        farm_volt = grid_voltage_ref if grid_voltage_ref is not None else volt_base
        local_freq = (
            self._individuality["grid_freq_bias"]
            + 0.03 * self._individuality["grid_ride_through_scale"] * math.sin(self._grid_local_phase + 0.2)
            + self._rng.normal(0.0, 0.004)
        )
        local_volt = (
            self._individuality["grid_voltage_local_bias"] * k
            + 3.5 * k * self._individuality["grid_ride_through_scale"] * math.sin(self._grid_local_phase * 0.9 - 0.3)
            + self._rng.normal(0.0, 0.6) * k
        )
        self._grid_frequency_ref = farm_freq + local_freq
        self._grid_voltage_ref = farm_volt + local_volt

    def _get_grid_derate(self) -> float:
        freq_dev = abs(self._grid_frequency_ref - self.spec.grid_frequency_nominal)
        volt_dev = abs(self._grid_voltage_ref - self.spec.nominal_voltage)
        nom_volt = self.spec.nominal_voltage
        sensitivity = self._individuality["grid_derate_sensitivity"]
        freq_scale = 1.0 if freq_dev < 0.15 else max(0.72, 1.0 - (freq_dev - 0.15) * 0.45 * sensitivity)
        # Voltage derate relative to nominal (works for both 690V and 3500V)
        volt_pct_dev = volt_dev / nom_volt  # fraction of nominal
        volt_scale = 1.0 if volt_pct_dev < 0.03 else max(0.68, 1.0 - (volt_pct_dev - 0.03) * 3.5 * sensitivity)
        return min(freq_scale, volt_scale)

    def _check_grid_trip(self, dt: float) -> Optional[RelayTrip]:
        """併網點的電壓 / 頻率電驛（27 / 59 / 81）推進一步。

        原本這裡是兩個「每步加一格」的累加器（一般 / 嚴重限值），動作時間跟著步長變；改成以秒計時的電驛
        （WMOM-20260505-27）。步長 1 秒時動作的時刻和原本一樣。

        Args:
            dt: 步長（秒）。

        Returns:
            這一步動作的電驛；沒有動作回 None。
        """
        nominal = self.spec.nominal_voltage
        voltage_pu = self._grid_voltage_ref / nominal if nominal > 0.0 else 1.0
        return self.relays.step_grid(voltage_pu, self._grid_frequency_ref, dt, self._sim_time)

    def _grid_current_pu(self, apparent_power_kva: float) -> float:
        """併網側電流（p.u.，以變頻器的視在功率上限與額定電壓為基準）：S ÷ V。"""
        base_kva = self.electrical.spec.apparent_power_max_mva * 1000.0
        nominal = self.spec.nominal_voltage
        if base_kva <= 0.0 or nominal <= 0.0 or apparent_power_kva <= 0.0:
            return 0.0
        voltage_pu = max(_MIN_CURRENT_VOLTAGE_PU, self._grid_voltage_ref / nominal)
        return apparent_power_kva / base_kva / voltage_pu

    # Sensors whose noise comes from self._aux_rng (see __init__)
    _AUX_SENSOR_TAGS = frozenset({
        "WYAW_YwVn2AlgnAvg5s",
        "WCNV_VtgMsCnvGd1", "WCNV_VtgMsCnvGd2", "WCNV_VtgMsCnvGd3",
    })
    # Second Pt100s (WMOM-20261021-08-a): noise from self._rtd_rng, so neither the main nor the aux
    # stream shifts
    _RTD_SENSOR_TAGS = frozenset({"WGEN_GnStaTmp2", "WGEN_GnBrgTmp2"})
    # Pitch motor currents (WMOM-20261021-08-c): noise from self._ext_rng
    _EXT_SENSOR_TAGS = frozenset({"WROT_PtMotCurBl1", "WROT_PtMotCurBl2", "WROT_PtMotCurBl3"})
    # Grid-side currents and frequency (WMOM-20260505-26): noise from self._grid_rng
    _GRID_SENSOR_TAGS = frozenset({"WCNV_CurMsCnvGd1", "WCNV_CurMsCnvGd2", "WCNV_CurMsCnvGd3", "WCNV_CnvGdFrq"})

    def _apply_sensor_faults(self, output: Dict[str, float],
                             sensor_faults: Dict[str, Tuple[str, float]]) -> Dict[str, float]:
        """注入的感測器故障 → 該感測器的量測值（WMOM-20261021-08-a / -08-c）。

        Args:
            output: 製程值。
            sensor_faults: ``{tag: (模式, 值)}``；``offset`` 在製程值上加偏移（漂移）、``scale`` 乘上倍率
                （少算脈波 / 軸承摩擦）、``pinned`` 固定讀值（斷線 / 編碼器故障）、``hold`` 停在卡住當下的讀值
                （值＝注入編號，換一次注入就重新取讀值）。

        Returns:
            量測值；沒有感測器故障時就是 ``output`` 本身（健康機組不受影響）。
        """
        # 故障清掉（感測器修好）後，下次卡住從新的讀值起算
        for tag in [t for t in list(self._held_sensor) if sensor_faults.get(t, ("", 0.0))[0] != "hold"]:
            self._held_sensor.pop(tag, None)
        if not sensor_faults:
            return output
        measured = dict(output)
        for tag, (mode, value) in sensor_faults.items():
            if tag not in measured:
                continue
            if mode == "pinned":
                measured[tag] = value
            elif mode == "hold":
                held = self._held_sensor.get(tag)
                if held is None or held[0] != value:
                    held = (value, measured[tag])
                    self._held_sensor[tag] = held
                measured[tag] = held[1]
            elif mode == "scale":
                measured[tag] = round(measured[tag] * value, 3)
            elif mode == "offset":
                measured[tag] = round(measured[tag] + value, 2)
            else:
                raise ValueError(f"未知的感測器故障模式：{mode}（{tag}）")
        return measured

    def _pitch_motor_currents(self, pitch_rate_deg_s: float, thrust_kn: float,
                              blade1_friction_a: float) -> List[float]:
        """三支變槳直流馬達的電流（A，電流 ∝ 扭矩；WMOM-20261021-08-c）。

        伺服通電（起動、發電、正常停機，或正在變槳）時：基本電流＋抵抗氣動扭矩（隨推力）＋變槳速度。
        停機在順槳位置、馬達煞車扣住時為 0。

        Args:
            pitch_rate_deg_s: 共同變槳指令的速度（°/s）。
            thrust_kn: 轉子推力（kN）。
            blade1_friction_a: 葉片 1 變槳軸承 / 齒輪摩擦增加的電流（pitch_motor_fault）。

        Returns:
            葉片 1–3 的電流。
        """
        if self.tur_state not in (4, 5, 6, 9) and pitch_rate_deg_s <= 0.0:
            return [0.0, 0.0, 0.0]
        s = self.spec
        # 額定風速下的推力（Ct ≈ 0.8）當基準
        thrust_ref_kn = 0.5 * s.air_density * math.pi * (s.rotor_diameter / 2.0) ** 2 * s.rated_speed ** 2 * 0.8 / 1000.0
        load = min(_PITCH_MOTOR_MAX_LOAD, max(0.0, thrust_kn) / max(thrust_ref_kn, 1.0))
        base = _PITCH_MOTOR_IDLE_A + _PITCH_MOTOR_AERO_A * load + _PITCH_MOTOR_RATE_A * pitch_rate_deg_s
        currents = [base * scale for scale in self._pitch_current_scale]
        currents[0] += blade1_friction_a
        return currents

    def _apply_sensor_model(self, output: Dict[str, float],
                            unfaulted: Optional[Mapping[str, float]] = None) -> Dict[str, float]:
        """量測值 → SCADA 讀值（雜訊、漂移、卡值、解析度）。

        Args:
            output: 量測值（注入感測器故障的那支為故障讀值）。
            unfaulted: 注入感測器故障的 tag 的製程值；以同一個雜訊樣本另算「沒有故障時的讀值」，存進
                ``self._unfaulted_readings``（抽樣次數不變，WMOM-20261021-08-c）。

        Returns:
            SCADA 讀值。
        """
        unfaulted = unfaulted or {}
        self._unfaulted_readings = {}
        # 故障結束（修好）的 tag：卡值事件回放的是沒有故障時的最後讀值
        for tag in [t for t in self._sensor_last_unfaulted if t not in unfaulted]:
            self._sensor_last[tag] = self._sensor_last_unfaulted.pop(tag)
        # Tags that should not be filtered through the sensor model
        _integer_tags = {"WTUR_TurSt", "WCNV_CnvMode", "WCNV_RtBand",
                         "WROT_RotLckd", "WROT_SrvcBrkAct", "WROT_LckngPnPos",
                         "WSRV_SrvOn", "WSRV_ManualOverride", "WSRV_LockoutState",
                         "MBUS_Contact2", "WYAW_YwBrkSealsLeak",
                         # Converter states (WMOM-20260505-26) and protection relay states (-27)
                         "WCNV_CnvBrkClsd", "WCNV_CnvDClChrgd", "WCNV_CnvRdy2Strt", "WCNV_CnvPwrRed",
                         "WGDC_Rly27St", "WGDC_Rly59St", "WGDC_Rly81St", "WGDC_Rly51St", "WGDC_RlyTripCnt",
                         # Vibration alarm levels (discrete integers)
                         "WVIB_Alarm1p", "WVIB_Alarm3p", "WVIB_AlarmGear",
                         "WVIB_AlarmHf", "WVIB_AlarmBb",
                         "WVIB_AlarmCrest", "WVIB_AlarmKurt", "WVIB_AlarmOverall",
                         # Fatigue alarm levels (discrete integers)
                         "WLOD_AlmTwr", "WLOD_AlmBld"}
        # Computed metrics — pass through without sensor noise
        _passthrough_tags = {"WLOD_DmgTwrFa", "WLOD_DmgTwrSs", "WLOD_DmgBldFlap",
                             "WLOD_DmgBldEdge", "WLOD_ProdHours",
                             "WLOD_DelTwrFa", "WLOD_DelTwrSs",
                             "WLOD_DelBldFlap", "WLOD_DelBldEdge",
                             "WVIB_Thresh1pWarn", "WVIB_Thresh1pAlrm",
                             "WLOD_RulHours", "WGDC_Rly51Trv",
                             "WDRV_TthDefSev", "WVIB_GearEnvFreq", "WVIB_GearEnvAmp"}
        sensorized: Dict[str, float] = {}
        for tag, value in output.items():
            rng = (self._rtd_rng if tag in self._RTD_SENSOR_TAGS
                   else self._aux_rng if tag in self._AUX_SENSOR_TAGS
                   else self._ext_rng if tag in self._EXT_SENSOR_TAGS
                   else self._grid_rng if tag in self._GRID_SENSOR_TAGS else self._rng)
            if tag in _integer_tags:
                # round(inf/nan) → OverflowError；非有限值歸零（WMOM-20260718-10）。
                sensorized[tag] = round(value) if math.isfinite(value) else 0
                continue
            if tag in _passthrough_tags:
                sensorized[tag] = value
                continue
            cfg = self._get_sensor_config(tag)
            if cfg["drift"] > 0.0:
                self._sensor_bias[tag] = self._sensor_bias.get(tag, 0.0) + rng.normal(0.0, cfg["drift"])
                self._sensor_bias[tag] = max(-cfg["bias_limit"], min(cfg["bias_limit"], self._sensor_bias[tag]))
            if self._sim_time >= self._sensor_stuck_until.get(tag, 0.0) and rng.uniform() < cfg["stuck_prob"]:
                self._sensor_stuck_until[tag] = self._sim_time + rng.uniform(*_SENSOR_STUCK_S)
            if self._sim_time < self._sensor_stuck_until.get(tag, 0.0) and tag in self._sensor_last:
                sensorized[tag] = self._sensor_last[tag]
                if tag in unfaulted:
                    self._unfaulted_readings[tag] = self._sensor_last_unfaulted.get(tag, self._sensor_last[tag])
                continue
            bias = self._sensor_bias.get(tag, 0.0)
            noise = rng.normal(0.0, cfg["noise"])
            # 加法順序（值 + 偏差 + 雜訊）不可改：浮點數不滿足結合律，改了健康輸出就不再逐位元相同
            sensorized[tag] = self._sensor_last[tag] = self._sensor_reading(value + bias + noise, cfg)
            if tag in unfaulted:
                reading = self._sensor_reading(unfaulted[tag] + bias + noise, cfg)
                self._unfaulted_readings[tag] = self._sensor_last_unfaulted[tag] = reading
        return sensorized

    @staticmethod
    def _sensor_reading(measured: float, cfg: Mapping[str, float]) -> float:
        """量測值（含偏差與雜訊）→ 讀值：解析度、上下限。

        上游物理若發散成 inf/nan，round() 會拋 OverflowError 弄垮整個 step()（這正是「生成情境」500 + 前端誤報
        CORS 的根因）。非有限值直接歸零（引擎層 _zero_non_finite 亦兜底）（WMOM-20260718-10）。
        """
        if not math.isfinite(measured):
            return 0.0
        resolution = cfg["resolution"]
        if resolution > 0:
            measured = round(measured / resolution) * resolution
        measured = max(cfg["min"], measured) if cfg["min"] is not None else measured
        return min(cfg["max"], measured) if cfg["max"] is not None else measured

    def _get_sensor_config(self, tag: str) -> Dict[str, float]:
        if tag.startswith("WGEN_Gn") and "Tmp" in tag:
            return {"noise": 0.18, "drift": 0.002, "bias_limit": 1.5, "resolution": 0.1, "stuck_prob": 0.0002, "min": -40.0, "max": 180.0}
        if tag.startswith("WCNV_IGCTWtrPres"):
            return {"noise": 0.02, "drift": 0.0005, "bias_limit": 0.15, "resolution": 0.01, "stuck_prob": 0.00015, "min": 0.0, "max": 10.0}
        # Conductivity (µS/cm, WMOM-20261021-08-c): same draws as the default config (drift > 0, never stuck),
        # so the main stream stays aligned
        if tag == "WCNV_IGCTWtrCond":
            return {"noise": 0.004, "drift": 0.00005, "bias_limit": 0.02, "resolution": 0.001, "stuck_prob": 0.0, "min": 0.0, "max": 20.0}
        if tag == "WCNV_CnvGdFrq":
            return {"noise": 0.004, "drift": 0.00005, "bias_limit": 0.01, "resolution": 0.001, "stuck_prob": 0.0, "min": 0.0, "max": 70.0}
        if tag.startswith("WCNV_CurMsCnvGd"):
            return {"noise": 0.6, "drift": 0.005, "bias_limit": 2.0, "resolution": 0.1, "stuck_prob": 0.00005, "min": 0.0, "max": 5000.0}
        if tag.startswith("WROT_PtMotCur"):
            return {"noise": 0.25, "drift": 0.002, "bias_limit": 0.4, "resolution": 0.1, "stuck_prob": 0.00005, "min": 0.0, "max": 60.0}
        # Electrical response tags — small noise, no stuck
        if tag == "WCNV_PwrFactor":
            return {"noise": 0.003, "drift": 0.0001, "bias_limit": 0.01, "resolution": 0.001, "stuck_prob": 0.0, "min": -1.0, "max": 1.0}
        if tag in ("WCNV_FreqWattDerate",):
            return {"noise": 0.002, "drift": 0.0001, "bias_limit": 0.005, "resolution": 0.001, "stuck_prob": 0.0, "min": 0.0, "max": 1.0}
        # Structural load moment tags — small noise, clamped to 0
        if tag.startswith("WLOD_Twr") or tag.startswith("WLOD_Bld"):
            return {"noise": 5.0, "drift": 0.05, "bias_limit": 15.0, "resolution": 0.1, "stuck_prob": 0.00005, "min": 0.0, "max": 50000.0}
        # Vibration spectral bands — similar to main vibration
        if tag.startswith("WVIB_Band") or tag.startswith("WVIB_Crest") or tag.startswith("WVIB_Kurt"):
            return {"noise": 0.005, "drift": 0.0003, "bias_limit": 0.05, "resolution": 0.001, "stuck_prob": 0.0001, "min": 0.0, "max": 30.0}
        if "Tmp" in tag:
            return {"noise": 0.12, "drift": 0.0015, "bias_limit": 1.0, "resolution": 0.1, "stuck_prob": 0.00012, "min": -40.0, "max": 180.0}
        if "Spd" in tag or "Frq" in tag:
            return {"noise": 0.04, "drift": 0.0008, "bias_limit": 0.25, "resolution": 0.01, "stuck_prob": 0.0001, "min": 0.0, "max": 5000.0}
        if tag.startswith("WCNV_VtgMsCnvGd"):  # kV phase-to-neutral
            return {"noise": 0.002, "drift": 0.00002, "bias_limit": 0.01, "resolution": 0.0001, "stuck_prob": 0.00005, "min": 0.0, "max": 5.0}
        if "Vtg" in tag:
            return {"noise": 1.5, "drift": 0.01, "bias_limit": 6.0, "resolution": 0.1, "stuck_prob": 0.00005, "min": 0.0, "max": 5000.0}
        if "Cur" in tag:
            return {"noise": 0.8, "drift": 0.01, "bias_limit": 3.0, "resolution": 0.1, "stuck_prob": 0.00005, "min": 0.0, "max": 10000.0}
        if "Pwr" in tag:
            return {"noise": 8.0, "drift": 0.08, "bias_limit": 35.0, "resolution": 1.0, "stuck_prob": 0.00008, "min": -500.0, "max": 10000.0}
        if "Vib" in tag:
            return {"noise": 0.03, "drift": 0.0008, "bias_limit": 0.25, "resolution": 0.01, "stuck_prob": 0.0002, "min": 0.0, "max": 30.0}
        if "PtAng" in tag or "YwVn" in tag or "WDir" in tag:
            return {"noise": 0.08, "drift": 0.001, "bias_limit": 0.8, "resolution": 0.01, "stuck_prob": 0.00012, "min": -360.0, "max": 360.0}
        return {"noise": 0.02, "drift": 0.0002, "bias_limit": 0.2, "resolution": 0.01, "stuck_prob": 0.0, "min": -1.0e9, "max": 1.0e9}

    def _loose_contact_glitch(self, instance: Optional[int]) -> bool:
        """Pt100 接觸不良：現在是否在瞬斷中（第一次在注入後 5–20 分鐘，之後每 15–45 分鐘一次、每次 10–30 秒）。

        時間排程只用 ``_contact_rng``、只在這個 nuisance 進行中抽樣；同一個模擬時刻重複呼叫結果相同。換了一次注入
        （``instance`` 不同，例：連續兩個命名情境都在開頭注入）就從現在重新排程，不沿用上一次的時刻。

        Args:
            instance: 這次注入的 ``ActiveFault.instance_id``。

        Returns:
            True＝讀值斷線。
        """
        t = self._sim_time
        if instance != self._contact_instance:
            self._contact_instance = instance
            self._contact_next_glitch = None
            self._contact_glitch_until = -1.0
        if self._contact_next_glitch is None:
            self._contact_next_glitch = t + self._contact_rng.uniform(*LOOSE_CONTACT_FIRST_S)
        if t >= self._contact_next_glitch and t >= self._contact_glitch_until:
            self._contact_glitch_until = t + self._contact_rng.uniform(*LOOSE_CONTACT_GLITCH_S)
            self._contact_next_glitch = self._contact_glitch_until + self._contact_rng.uniform(*LOOSE_CONTACT_INTERVAL_S)
        return t < self._contact_glitch_until

    def _get_fault_physics(self) -> Dict[str, object]:
        """Compute physical effects of all active faults.

        All fault effects flow through physical causes (heat, friction, wind,
        pitch, cooling) rather than direct tag offsets. Effects scale with
        current operating conditions so ML models must learn to separate
        load-dependent fault signatures from normal operational variation.
        """
        fault_physics = {
            "wind_scale": 1.0,
            "power_scale": 1.0,
            "rotor_speed_bias": 0.0,
            "blade1_pitch_bias": 0.0,
            "yaw_error_bias": 0.0,
            "vane1_drift_deg": 0.0,
            "yaw_brake_bias": 0.0,
            "vibration_x": 0.0,
            "vibration_y": 0.0,
            "extra_heat": {
                "generator": 0.0,
                "converter": 0.0,
                "transformer": 0.0,
                "bearing": 0.0,
                "nacelle": 0.0,
            },
            # Heat-path condition per thermal node (1.0 = healthy, <1.0 = degraded).
            # Lowers the response rate AND raises the steady-state temperature
            # (thermal resistance ↑, see ThermalSystem.step cooling_degradation).
            "cooling_bias": {
                "nacelle": 1.0,
                "exposed": 1.0,
                "cabinet": 1.0,
                "water": 1.0,
                "transformer": 1.0,
                "bearing": 1.0,
                "stator": 1.0,
            },
            "coolant_leak_lph": 0.0,
            # Local grid voltage at the turbine terminals (p.u. multiplier)
            "grid_voltage_scale": 1.0,
            # Yaw brake leakage-detector line pressure (bar); Z72 event 261 at > 3 bar
            "yaw_leak_detector_bar": 0.0,
            # Injected sensor faults (WMOM-20261021-08-a / -08-c): {tag: ("offset", Δ) | ("scale", factor) |
            # ("pinned", reading) | ("hold", injection id)}. Only the measurement changes; the process stays healthy.
            "sensor_faults": {},
            # WMOM-20261021-08-c: blade 1 pitch friction current (A), converter cooling pump flow scale, cooling
            # water conductivity rise (µS/cm at 25 °C), wind vane mounting offset (deg, both vanes)
            "pitch1_friction_a": 0.0,
            "pump_flow_scale": 1.0,
            "conductivity_rise_us_cm": 0.0,
            "vane_mount_offset_deg": 0.0,
        }

        # Operating condition factors for load-dependent fault coupling.
        # Use previous-step values (available before current step computes).
        rated_pwr = max(self.spec.rated_power_kw, 1.0)
        power_ratio = max(0.0, min(1.0, self._generated_power_kw / rated_pwr))
        speed_ratio = max(0.0, min(1.0, self.rotor_speed / max(self.spec.max_rotor_rpm, 1.0)))
        load_factor = max(power_ratio, speed_ratio)  # general load indicator

        for fault in self.active_faults:
            severity = float(fault.get("severity", 0.0))
            scenario_id = fault.get("scenario_id")

            # ── bearing_wear ─────────────────────────────────────────
            # Bearing friction generates heat proportional to speed, and the
            # starved / contaminated lubricant film conducts heat away worse
            # (bearing thermal resistance ↑). Calibrated so that near rated load
            # the bearing crosses the Z72 alarm (85 °C, event 262) and trip
            # (95 °C, event 240) setpoints at high severity (WMOM-20261021-03a).
            # Vibration increases with both speed and load.
            if scenario_id == "bearing_wear":
                speed_coupling = 0.3 + 0.7 * speed_ratio
                load_coupling = 0.4 + 0.6 * load_factor
                fault_physics["extra_heat"]["bearing"] += 30.0 * severity * speed_coupling
                fault_physics["cooling_bias"]["bearing"] *= max(0.25, 1.0 - 0.75 * severity)
                fault_physics["extra_heat"]["generator"] += 6.0 * severity * load_coupling
                fault_physics["vibration_x"] += 1.5 * severity * speed_coupling
                fault_physics["vibration_y"] += 1.2 * severity * speed_coupling

            # ── generator_overspeed ──────────────────────────────────
            # Control failure lets rotor accelerate. Worse at high wind.
            elif scenario_id == "generator_overspeed":
                fault_physics["rotor_speed_bias"] += 0.8 * severity
                fault_physics["vibration_x"] += 2.2 * severity * (0.5 + 0.5 * speed_ratio)
                fault_physics["vibration_y"] += 1.8 * severity * (0.5 + 0.5 * speed_ratio)
                fault_physics["extra_heat"]["generator"] += 8.0 * severity * (0.4 + 0.6 * load_factor)

            # ── converter_cooling_fault ──────────────────────────────
            # Cooling degradation. Heat accumulates faster at high power.
            elif scenario_id == "converter_cooling_fault":
                fault_physics["extra_heat"]["converter"] += 16.0 * severity * (0.3 + 0.7 * power_ratio)
                fault_physics["cooling_bias"]["water"] *= max(0.20, 1.0 - 0.80 * severity)
                fault_physics["cooling_bias"]["cabinet"] *= max(0.55, 1.0 - 0.35 * severity)
                fault_physics["power_scale"] *= max(0.82, 1.0 - 0.08 * severity)
                # O-ring degradation causes coolant leak proportional to severity.
                # Fast enough that over hours the level falls below ~70 % → pump
                # cavitation → static pressure drop (Z72 event 432) (WMOM-20261021-03a).
                fault_physics["coolant_leak_lph"] += 12.0 * severity

            # ── transformer_overheat ─────────────────────────────────
            # Transformer losses scale with power squared (I²R).
            elif scenario_id == "transformer_overheat":
                power_sq = power_ratio ** 2
                fault_physics["extra_heat"]["transformer"] += 30.0 * severity * (0.2 + 0.8 * power_sq)
                fault_physics["cooling_bias"]["transformer"] *= max(0.30, 1.0 - 0.55 * severity)
                fault_physics["extra_heat"]["nacelle"] += 2.5 * severity * (0.3 + 0.7 * power_ratio)

            # ── pitch_imbalance ──────────────────────────────────────
            # Blade 1 calibration drift. Causes 1P vibration (speed-dependent)
            # and aerodynamic power loss (wind-dependent).
            # Measured blade-1 angle deviates ~1.25° at full severity: the Z72 PLC
            # discrepancy trip (> 1° for 5 s, events 335/336) is only reached late,
            # keeping the fault subtle for most of its development (WMOM-20261021-03a).
            elif scenario_id == "pitch_imbalance":
                fault_physics["blade1_pitch_bias"] += 1.25 * severity
                fault_physics["power_scale"] *= max(0.88, 1.0 - 0.04 * severity * load_factor)
                fault_physics["vibration_x"] += 1.5 * severity * speed_ratio
                fault_physics["vibration_y"] += 0.8 * severity * speed_ratio
                fault_physics["extra_heat"]["bearing"] += 3.0 * severity * speed_ratio

            # ── yaw_sensor_drift ─────────────────────────────────────
            # Position sensor drifts. Power loss from misalignment is
            # proportional to cos(yaw_error) — more loss at higher wind.
            # Wind vane 1 drifts; vane 2 stays true, so the PLC's vane 1-2
            # discrepancy check (> 15°, event 233) trips late. The PLC sees
            # drift + (vane 1 − vane 2 mounting bias), and that bias difference
            # spans ±4.5° (yaw_sensor_bias ±2.5°, _vane2_bias ±2°). A linear 18°
            # never reached 15° when the difference was below −3° (WMOM-20261022-02),
            # so the drift grows with severity² up to 24°: every turbine crosses 15°
            # by full severity (≥ 19.5°) and none at half severity (≤ 10.5°).
            elif scenario_id == "yaw_sensor_drift":
                yaw_deg = YAW_SENSOR_DRIFT_MAX_DEG * severity * severity
                fault_physics["vane1_drift_deg"] += yaw_deg
                cos_loss = math.cos(math.radians(min(30.0, abs(yaw_deg))))
                fault_physics["wind_scale"] *= max(0.75, cos_loss)

            # ── 感測器故障（WMOM-20261021-08-a）：只改那支感測器的量測值，製程照常 ──
            # 讀值像真故障：Pt100 量測回路接觸電阻增加（約 0.385 Ω/°C），讀值 = 製程值 + 隨嚴重度線性增加的
            # 偏移；PLC 照樣以讀值判定 262 / 240、264 / 244（同主軸承磨耗 / 定子劣化的碼）。滿嚴重度在高負載
            # （14 m/s）越過跳機設定、嚴重度 0.5 還不到警報設定。
            elif scenario_id == "main_bearing_temp_sensor_drift":
                fault_physics["sensor_faults"]["WGEN_GnBrgTmp1"] = ("offset", 60.0 * severity)
            elif scenario_id == "stator_temp_sensor_drift":
                fault_physics["sensor_faults"]["WGEN_GnStaTmp1"] = ("offset", 100.0 * severity)
            # 專屬故障碼：斷線（I/O 模組偵測到）/ 編碼器讀值超出範圍，嚴重度到 SENSOR_BREAK_SEVERITY 時發生
            elif scenario_id == "main_bearing_temp_sensor_wire_break":
                if severity >= SENSOR_BREAK_SEVERITY:
                    fault_physics["sensor_faults"]["WGEN_GnBrgTmp1"] = ("pinned", self.spec.pt100_broken_wire_c)
            elif scenario_id == "blade1_pitch_encoder_fault":
                if severity >= SENSOR_BREAK_SEVERITY:
                    fault_physics["sensor_faults"]["WROT_PtAngValBl1"] = ("pinned", self.spec.blade_encoder_fault_deg)
            elif scenario_id == "yaw_brake_pressure_sensor_fault":
                if severity >= SENSOR_BREAK_SEVERITY:
                    fault_physics["sensor_faults"]["WYAW_YwBrkHyPrs"] = (
                        "pinned", self.spec.yaw_pressure_broken_wire_bar)
            # nuisance（手冊 §11.3「a loose wire in a generator Pt100」）：偶爾瞬間斷線又自己接上
            elif scenario_id == "main_bearing_temp_loose_contact":
                if self._loose_contact_glitch(fault.get("instance_id")):
                    fault_physics["sensor_faults"]["WGEN_GnBrgTmp1"] = ("pinned", self.spec.pt100_broken_wire_c)

            # ── stator_winding_degradation ───────────────────────────
            # Insulation resistance decreases. Extra I²R losses at load.
            # Temperature-vs-power slope changes — key ML feature.
            # Degraded insulation also conducts winding heat worse (stator thermal
            # resistance ↑), so near rated load the stator crosses the Z72 alarm
            # (140 °C, event 264) and trip (150 °C, event 244) setpoints at high
            # severity, while at low load it stays well below (WMOM-20261021-03a).
            elif scenario_id == "stator_winding_degradation":
                power_sq = power_ratio ** 2
                fault_physics["extra_heat"]["generator"] += 40.0 * severity * (0.15 + 0.85 * power_sq)
                fault_physics["cooling_bias"]["stator"] *= max(0.25, 1.0 - 0.70 * severity)
                # Slight current increase from reduced insulation efficiency
                fault_physics["power_scale"] *= max(0.92, 1.0 - 0.03 * severity * power_ratio)

            # ── hydraulic_leak ───────────────────────────────────────
            # Slow pressure drop. Yaw slippage under high wind loads.
            # Yaw error variance increases with load (thrust force).
            elif scenario_id == "hydraulic_leak":
                fault_physics["yaw_brake_bias"] -= 80.0 * severity
                # Oil escaping past the brake seals pressurises the leakage-detector
                # line (Z72 event 261 at > 3 bar, WYAW_YwBrkSealsLeak).
                fault_physics["yaw_leak_detector_bar"] += 6.0 * severity
                # Under load, thrust causes yaw slippage
                slip_amplitude = 5.0 * severity * load_factor
                fault_physics["yaw_error_bias"] += slip_amplitude * math.sin(self._sim_time * 0.08)

            # ── blade_icing ──────────────────────────────────────────
            # Aerodynamic imbalance. Power loss and asymmetric vibration.
            # Effect is independent of load (ice doesn't care about power)
            # but vibration couples with rotation speed.
            # Rotor-speed loss kept small so the iced rotor keeps producing (a larger
            # bias stalled it in start-up); the mass imbalance drives nacelle
            # acceleration up to the Z72 tower-acceleration trip (event 236) at
            # high severity (WMOM-20261021-03a).
            elif scenario_id == "blade_icing":
                fault_physics["power_scale"] *= max(0.60, 1.0 - 0.25 * severity)
                fault_physics["rotor_speed_bias"] -= 0.3 * severity
                fault_physics["vibration_x"] += 6.0 * severity * speed_ratio
                fault_physics["vibration_y"] += 9.0 * severity * speed_ratio  # asymmetric
                # (No blade-1 pitch offset: Z72 has collective pitch, ice does not make the
                # blades lose synchronisation — the old +2°·severity offset tripped the PLC
                # blade-discrepancy protection, WMOM-20261021-03-b.)

            # ── grid_voltage_sag ─────────────────────────────────────
            # Converter stress from grid fluctuations.
            # Switching losses increase, especially at high power.
            # The local grid voltage sags (mean depth 11 % at full severity) with a
            # slow ~60 s oscillation. From about severity 0.7 the existing LVRT logic
            # (ElectricalModel band 1: < 0.90 p.u. held too long) trips the turbine
            # ("ride_through:lvrt_band1"); deeper sags hit the grid-protection limits
            # (< 0.87 p.u. normal, < 0.81 p.u. emergency). The lower voltage also
            # engages the existing voltage derate, so power falls well before the trip
            # (WMOM-20261021-03a).
            elif scenario_id == "grid_voltage_sag":
                sag = 0.11 * severity + 0.05 * severity * math.sin(self._sim_time * math.tau / 60.0)
                fault_physics["grid_voltage_scale"] *= max(0.5, 1.0 - sag)
                fault_physics["extra_heat"]["converter"] += 8.0 * severity * (0.3 + 0.7 * power_ratio)
                fault_physics["power_scale"] *= max(0.80, 1.0 - 0.10 * severity * power_ratio)
                fault_physics["cooling_bias"]["cabinet"] *= max(0.75, 1.0 - 0.15 * severity)

            # ── nacelle_cooling_failure ───────────────────────────────
            # Main ventilation failure. Multiple components heat up.
            # Heat accumulation is proportional to power dissipation.
            elif scenario_id == "nacelle_cooling_failure":
                heat_scale = 0.25 + 0.75 * power_ratio
                fault_physics["cooling_bias"]["nacelle"] *= max(0.25, 1.0 - 0.65 * severity)
                fault_physics["cooling_bias"]["cabinet"] *= max(0.60, 1.0 - 0.25 * severity)
                fault_physics["extra_heat"]["nacelle"] += 22.0 * severity * heat_scale
                fault_physics["extra_heat"]["generator"] += 8.0 * severity * heat_scale
                fault_physics["extra_heat"]["converter"] += 6.0 * severity * heat_scale
                fault_physics["extra_heat"]["bearing"] += 4.0 * severity * heat_scale

            # ── 故障庫擴充（WMOM-20261021-08-c）──────────────────────
            # pitch_motor_fault: blade 1 pitch bearing / gear friction (lubrication failure). The DC pitch
            # motor needs more current for the same pitch action whenever the servo is energised; the drive's
            # I2t limiter (381) comes first, then the manual's current limits (367: 10 min > 18 A, 60 s > 20 A,
            # 5 s > 22 A). Load dependent: more aerodynamic torque → higher total current.
            elif scenario_id == "pitch_motor_fault":
                fault_physics["pitch1_friction_a"] += PITCH_FRICTION_MAX_A * severity
            # converter_cooling_pump_wear: worn impeller → less flow (422 → 439); loop pressure follows flow²
            # (432) and the water runs hotter (convective heat transfer ∝ flow^0.8).
            elif scenario_id == "converter_cooling_pump_wear":
                flow_scale = max(0.2, 1.0 - 0.5 * severity * severity)
                fault_physics["pump_flow_scale"] *= flow_scale
                fault_physics["cooling_bias"]["water"] *= flow_scale ** 0.8
            # cooling_water_deionizer_exhausted: ion exchange resin used up → conductivity climbs (423 → 440).
            elif scenario_id == "cooling_water_deionizer_exhausted":
                fault_physics["conductivity_rise_us_cm"] += DEIONIZER_RISE_MAX_US_CM * severity * severity
            # rotor_speed_sensor_fault: loose rotor speed encoder connection in the hub → missing pulses, the
            # PLC's rotor speed reads low vs the converter's generator speed (029 at > 10 %, about severity 0.58).
            elif scenario_id == "rotor_speed_sensor_fault":
                fault_physics["sensor_faults"]["WROT_RotSpd"] = ("scale", 1.0 - 0.3 * severity * severity)
            # anemometer_fault: cup anemometer bearing wears → reads low, then seizes (reads 0) → 230 once the
            # rotor still turns > 6.5 rpm for 60 s. Both wind speed tags come from this anemometer.
            elif scenario_id == "anemometer_fault":
                if severity >= ANEMOMETER_SEIZE_SEVERITY:
                    anemometer: Tuple[str, float] = ("pinned", 0.0)
                else:
                    anemometer = ("scale", 1.0 - 0.3 * severity)
                fault_physics["sensor_faults"]["WMET_WSpeedNac"] = anemometer
                fault_physics["sensor_faults"]["WMET_WSpeedRaw"] = anemometer
            # wind_vane1_stuck: vane 1 bearing seized / iced → its reading freezes (231 after 60 s with wind).
            elif scenario_id == "wind_vane1_stuck":
                if severity >= SENSOR_BREAK_SEVERITY:
                    fault_physics["sensor_faults"]["WYAW_YwVn1AlgnAvg5s"] = (
                        "hold", float(fault.get("instance_id") or 0))
            # yaw_misalignment: both wind vanes mounted off by the same angle (e.g. after a vane replacement):
            # the controller aligns them, so the rotor runs misaligned with no alarm and loses power ∝ cos³.
            # (Applied as a power loss, not as less wind: this model's region 3 pitch follows the wind speed,
            # and less wind there would pitch less and produce more.)
            elif scenario_id == "yaw_misalignment":
                offset = YAW_MISALIGNMENT_MAX_DEG * severity
                fault_physics["vane_mount_offset_deg"] += offset
                fault_physics["power_scale"] *= math.cos(math.radians(offset)) ** 3

        return fault_physics
