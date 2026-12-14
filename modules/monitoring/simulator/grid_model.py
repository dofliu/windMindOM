from datetime import datetime
from typing import Optional, Tuple

import numpy as np

from simulator.time_utils import to_utc


class GridEnvironmentModel:
    """Simple grid-side environment model for frequency and voltage events.

    不讀實際時間（WMOM-20261126-04，比照風況模型的 WMOM-20261126-03）：它知道的時間只有引擎傳給
    ``get_frequency`` / ``get_voltage`` 的模擬時間。設定 profile / 手動覆寫時只把起點標記為待定
    （``_profile_start_pending``），由下一次取值用那一步的模擬時間定下來——批次與 Live 走同一條路，
    模擬時間與實際時間差多少都一樣。

    設定在 API 執行緒、取值在 Live 執行緒，物件會進狀態存檔所以不放鎖：設定的一方**先**寫待定旗標、
    才改 profile 與覆寫值；取值的一方先定起點（看到旗標就用這一步的時間）、才讀 profile 與起點。
    """

    def __init__(self, frequency_hz: float = 60.0, voltage_v: float = 3500.0,
                 seed: Optional[int] = None):
        self.base_frequency_hz = frequency_hz
        self.base_voltage_v = voltage_v
        self._rng = np.random.RandomState(seed)
        self._override_frequency: Optional[float] = None
        self._override_voltage: Optional[float] = None
        self._active_profile: Optional[str] = None
        self._profile_start_time: Optional[datetime] = None
        # profile / 手動覆寫的起點待定：下一次取值用那一步的模擬時間定（不讀實際時間）
        self._profile_start_pending = False
        # 風場事件（WMOM-20261021-08-b）的覆寫：只蓋它指定的量，另一個量照原本的 profile / 覆寫 / 自動
        self._event_frequency: Optional[float] = None
        self._event_voltage: Optional[float] = None

    # 具名的 profile：相對額定值的（頻率偏移 Hz、電壓倍數）
    _PROFILES = {
        "nominal": (0.0, 1.0),
        "low_freq": (-0.8, 1.0),
        "high_freq": (0.8, 1.0),
        "undervoltage": (0.0, 0.91),
        "overvoltage": (0.0, 1.07),
        "weak_grid": (-0.4, 0.95),
    }

    def set_nominal(self, frequency_hz: float, voltage_v: float) -> None:
        """風場的電網額定值跟著機型（WMOM-20261202-01）：自動模式的基準、profile 與風場事件都相對於它。

        電壓的波動與雜訊本來就依額定值的比例算，換額定值不改亂數的抽樣次數。作用中的具名 profile 依新的額定值
        重算；手動覆寫是使用者給的絕對值，不動。由設定的一方（套用機組規格時）呼叫，不在 Live 迴圈裡。

        Args:
            frequency_hz: 額定頻率（Hz）。
            voltage_v: 額定電壓（V）。
        """
        if frequency_hz == self.base_frequency_hz and voltage_v == self.base_voltage_v:
            return
        self.base_frequency_hz = frequency_hz
        self.base_voltage_v = voltage_v
        shift = self._PROFILES.get(self._active_profile or "")
        if shift is not None:
            self._override_frequency = frequency_hz + shift[0]
            self._override_voltage = voltage_v * shift[1]

    def set_override(self, frequency_hz: Optional[float] = None, voltage_v: Optional[float] = None):
        """Apply manual frequency and/or voltage override."""
        if frequency_hz is not None or voltage_v is not None:
            self._profile_start_pending = True
        self._override_frequency = frequency_hz
        self._override_voltage = voltage_v
        self._active_profile = "manual" if frequency_hz is not None or voltage_v is not None else None

    def apply_event_override(self, frequency_hz: Optional[float], voltage_v: Optional[float]) -> None:
        """風場事件（電網擾動，WMOM-20261021-08-b）期間的覆寫；None＝該量不覆寫（照原本的 profile / 覆寫 / 自動）。

        不動 profile 與手動覆寫，事件結束 ``clear_event_override`` 就回到原狀。與手動覆寫同樣每次讀值加量測雜訊
        （亂數抽樣次數與其他模式相同，事件以外的資料不受影響）。
        """
        self._event_frequency = frequency_hz
        self._event_voltage = voltage_v

    def clear_event_override(self) -> None:
        """風場事件結束：拿掉事件覆寫。"""
        self._event_frequency = None
        self._event_voltage = None

    @property
    def event_override_active(self) -> bool:
        """有沒有風場事件的覆寫在作用。"""
        return self._event_frequency is not None or self._event_voltage is not None

    def clear_override(self):
        """Remove all manual overrides and return to auto mode."""
        self._override_frequency = None
        self._override_voltage = None
        self._active_profile = None
        self._profile_start_pending = False
        self._profile_start_time = None

    # set_profile 認得的全部名稱（POST /api/config/grid 只收這些，WMOM-20261210-06）
    PROFILE_NAMES = ("auto", *_PROFILES, "recovery")

    def set_profile(self, profile: str):
        """Activate a named grid profile (nominal, low_freq, high_freq, etc.)."""
        nom_f = self.base_frequency_hz
        nom_v = self.base_voltage_v
        profiles = {name: (nom_f + shift, nom_v * scale) for name, (shift, scale) in self._PROFILES.items()}
        if profile == "auto":
            self.clear_override()
            return
        if profile == "recovery":
            self._profile_start_pending = True
            self._active_profile = profile
            self._override_frequency = None
            self._override_voltage = None
            return
        if profile in profiles:
            freq, volt = profiles[profile]
            self._profile_start_pending = True
            self._active_profile = profile
            self._override_frequency = freq
            self._override_voltage = volt

    def _profile_and_start(self, timestamp: datetime) -> Tuple[Optional[str], Optional[datetime]]:
        """這一步的 profile 與它的起點；起點待定時用這一步的模擬時間定下來。

        ``get_frequency`` / ``get_voltage`` 誰先被呼叫都一樣（引擎先取頻率）。順序：先讀 profile、再定起點、
        最後讀起點——設定的一方先寫待定旗標才改 profile，所以讀到新 profile 時一定也看得到它的待定旗標。
        """
        profile = self._active_profile
        if self._profile_start_pending:
            self._profile_start_time = to_utc(timestamp)
            self._profile_start_pending = False
        return profile, self._profile_start_time

    def get_status(self) -> dict:
        """Return current grid model status including mode, profile, and overrides."""
        return {
            "mode": "manual" if self._active_profile else "auto",
            "profile": self._active_profile,
            "nominal_frequency_hz": self.base_frequency_hz,
            "nominal_voltage_v": self.base_voltage_v,
            "override_frequency_hz": self._override_frequency,
            "override_voltage_v": self._override_voltage,
            "event_frequency_hz": self._event_frequency,
            "event_voltage_v": self._event_voltage,
        }

    def get_frequency(self, timestamp: datetime) -> float:
        """Compute current grid frequency (Hz) with profile and noise effects."""
        profile, start = self._profile_and_start(timestamp)
        if self._event_frequency is not None:
            return self._event_frequency + self._rng.normal(0, 0.02)
        if profile == "recovery" and start:
            elapsed = (to_utc(timestamp) - start).total_seconds()
            base = (self.base_frequency_hz - 1.0) + min(1.0, elapsed / 120.0)
            return base + self._rng.normal(0, 0.03)
        if self._override_frequency is not None:
            return self._override_frequency + self._rng.normal(0, 0.02)
        return self.base_frequency_hz + 0.05 * np.sin(timestamp.timestamp() / 180.0) + self._rng.normal(0, 0.01)

    def get_voltage(self, timestamp: datetime) -> float:
        """Compute current grid voltage (V) with profile and noise effects."""
        profile, start = self._profile_and_start(timestamp)
        nom = self.base_voltage_v
        if self._event_voltage is not None:
            return self._event_voltage + self._rng.normal(0, nom * 0.001)
        if profile == "recovery" and start:
            elapsed = (to_utc(timestamp) - start).total_seconds()
            base = nom * 0.90 + min(nom * 0.10, elapsed / 120.0 * nom * 0.10)
            return base + self._rng.normal(0, nom * 0.001)
        if self._override_voltage is not None:
            return self._override_voltage + self._rng.normal(0, nom * 0.001)
        return nom + nom * 0.007 * np.sin(timestamp.timestamp() / 240.0 + 0.5) + self._rng.normal(0, nom * 0.001)
