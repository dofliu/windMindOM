"""
Yaw system model with realistic control logic.
"""

import math
from typing import Dict, Optional

import numpy as np


class YawModel:
    """Physics-based yaw system with dead band, delay, rate shaping, and cable management."""

    # Z72 自動偏航的起動條件（手冊 p.46「Yaw auto」、Appendix D SDVw5sWndVnEn / SDVw60sWndVnEn）：
    # 5 秒平均風速 ≥ 3.5 m/s、60 秒平均 ≥ 3.0 m/s 才開始對風；已經在轉的轉到對準為止（停止條件只有對準）
    AUTO_YAW_MIN_WIND_5S = 3.5
    AUTO_YAW_MIN_WIND_60S = 3.0
    # 停止條件：偏差在 [-2°, +2°] 內（手冊 p.46）
    ALIGNED_DEG = 2.0

    def __init__(self, seed: Optional[int] = None):
        self.yaw_angle = 270.0
        self.cable_windup = 0.0
        self._rng = np.random.RandomState(seed)

        # Z72 OEM values
        self.dead_band = 15.0             # Z72: auto yaw start outside [-15°, +15°]
        self.yaw_rate = 0.5               # Z72: nominal yaw speed 0.5 deg/s
        self.activation_delay = 60.0      # seconds before yaw activates
        self.post_hold_time = 30.0        # seconds to hold after alignment within [-2°, +2°]
        self.unwind_threshold = 2.0       # Z72: cable twist > 2 turns → unwind

        self._error_timer = 0.0
        self._hold_timer = 0.0
        self._is_yawing = False
        self._is_unwinding = False
        self._brake_pressure = 210.0      # Z72: high friction = 210 bar
        self._yaw_command_filter = 0.0
        # 手冊 §6.8.1.1 進 START PRODUCTION 的「Yaw angle OK」：上一步的偏差在死區內、而且沒有在轉向對準
        # （WMOM-20261220-01）。建構時還不知道風向，先當作對準
        self.angle_ok = True

    @property
    def is_yawing(self) -> bool:
        """自動偏航是否在對風（開始轉了、還沒停）；解纜不算。"""
        return self._is_yawing

    @property
    def is_unwinding(self) -> bool:
        """是否在解纜（纜線扭轉超過上限時轉回去，不看風速、不是對風）。"""
        return self._is_unwinding

    def step(self, wind_direction: float, auto_yaw: bool, dt: float,
             wind_ok: bool = True) -> Dict[str, float]:
        """Advance yaw model by one timestep, returning yaw angle, error, and motor status.

        Args:
            wind_direction: 風向（度）。
            auto_yaw: 自動偏航是否開著——Z72 從 PRE-PRODUCTION 起（START 命令之後）就是自動偏航，
                PRE-PRODUCTION / START PRODUCTION / PRODUCTION 都對風（手冊 §6.8.1.1、p.61）。
            dt: 時間步長（秒）。
            wind_ok: 風速夠不夠開始對風（5 秒平均 ≥ 3.5 m/s、60 秒平均 ≥ 3.0 m/s，由機組算）。只擋
                「開始轉」：已經在轉的轉到對準為止。

        Returns:
            偏航角、偏差、煞車壓力、纜線扭轉、是否在轉 / 解纜。
        """
        error = self._angle_diff(wind_direction, self.yaw_angle)

        if not auto_yaw:
            self._is_yawing = False
            self._error_timer = 0.0
            self._yaw_command_filter = 0.0
            self._brake_pressure = min(210.0, self._brake_pressure + 3.0 * dt)  # Z72: 210 bar = brakes dropped
            self.angle_ok = abs(error) <= self.dead_band
            return self._output(error)

        if abs(self.cable_windup) > self.unwind_threshold:
            self._is_unwinding = True
        if self._is_unwinding:
            unwind_dir = -1.0 if self.cable_windup > 0 else 1.0
            self.yaw_angle = (self.yaw_angle + unwind_dir * self.yaw_rate * dt) % 360
            self.cable_windup += unwind_dir * self.yaw_rate * dt / 360
            self._brake_pressure = max(20.0, self._brake_pressure - 8.0 * dt)  # Z72: 20 bar = low friction
            if abs(self.cable_windup) < 0.3:
                self._is_unwinding = False
            self.angle_ok = False
            return self._output(error, yawing=True)

        if abs(error) > self.dead_band:
            self._error_timer += dt
            # 風太小時不開始轉（延時照樣累積：延時模擬的是「延遲過的風向標」，和風速無關）
            if self._error_timer >= self.activation_delay and (self._is_yawing or wind_ok):
                self._is_yawing = True
                self._hold_timer = 0.0
        else:
            self._error_timer = max(0.0, self._error_timer - dt * 2.0)
            if self._is_yawing:
                self._hold_timer += dt
                if self._hold_timer > self.post_hold_time:
                    self._is_yawing = False

        moving = self._is_yawing and abs(error) > self.ALIGNED_DEG
        self.angle_ok = abs(error) <= self.dead_band and not moving
        if moving:
            rate_gain = min(1.8, max(0.55, abs(error) / self.dead_band))
            target_rate = math.copysign(self.yaw_rate * rate_gain, error)
            self._yaw_command_filter += (target_rate - self._yaw_command_filter) * min(1.0, dt / 3.0)
            step_angle = self._yaw_command_filter * dt
            self.yaw_angle = (self.yaw_angle + step_angle) % 360
            self.cable_windup += step_angle / 360
            self.cable_windup = max(-4.0, min(4.0, self.cable_windup))
            self._brake_pressure = max(20.0, self._brake_pressure - 8.0 * dt)  # Z72: lifted for yaw
        else:
            self._yaw_command_filter *= max(0.0, 1.0 - dt / 2.0)
            self._brake_pressure = min(210.0, self._brake_pressure + 3.0 * dt)  # Z72: 210 bar = dropped

        return self._output(error, self._is_yawing)

    def _output(self, error: float, yawing: bool = False) -> Dict[str, float]:
        return {
            "yaw_angle": self.yaw_angle,
            "yaw_error": error,
            "brake_pressure": self._brake_pressure + self._rng.normal(0, 0.5),
            "cable_windup": self.cable_windup,
            "is_yawing": 1.0 if yawing else 0.0,
            # 解纜也是偏航（煞車鬆開），但不是「對風」：PLC 的偏航逾時（223）不計解纜（WMOM-20261021-08-b）
            "is_unwinding": 1.0 if self._is_unwinding else 0.0,
        }

    @staticmethod
    def _angle_diff(target: float, current: float) -> float:
        diff = (target - current) % 360
        if diff > 180:
            diff -= 360
        return diff
