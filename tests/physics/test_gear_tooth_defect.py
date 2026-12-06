"""單齒缺陷（點蝕 → 剝落）的頻譜特徵（WMOM-20260505-28）。

1. 傳動鏈：缺陷的狀態、受損齒輪那支軸的階次、直驅機型不能設
2. 頻譜：基準附近幾乎看不到 → 剝落後 GMF 邊帶大幅升起、峰值因數 / 峭度異常、包絡譜線出現在軸轉頻；
   邊帶一整族高度相近（均勻磨耗是 1 階明顯大於 2 階）
3. 機組：齒輪箱機型看得到，直驅的 Z72 沒有這個狀態、輸出不受影響
"""

from __future__ import annotations

import pickle
from typing import Dict, List

import numpy as np
import pytest

from simulator.physics import TurbinePhysicsModel
from simulator.physics import drivetrain_model as dm
from simulator.physics import vibration_spectral as vs
from simulator.physics.turbine_physics import TURBINE_PRESETS, TurbineSpec

GEARED = TURBINE_PRESETS["vestas_v90_3mw"]   # 三級齒輪箱，總齒輪比 104.5


# ── 1. 傳動鏈 ─────────────────────────────────────────────────────────────────


def test_defect_state_and_shaft_order() -> None:
    drivetrain = dm.DrivetrainModel(dm.DrivetrainSpec.for_geared(overall_ratio=104.5))
    assert drivetrain.tooth_defect is None and drivetrain.tooth_defect_severity == 0.0
    assert drivetrain.tooth_defect_shaft_order() == 0.0
    stages = drivetrain.spec.gearbox_stages
    defect = drivetrain.set_tooth_defect(stage=3, tooth=7, severity=0.3)
    assert defect == dm.ToothDefect(3, 7, 0.3) and defect.mode == "pitting"
    # 第 3 級的輸出軸＝高速軸：每轉子一圈轉「總齒輪比」圈
    assert drivetrain.tooth_defect_shaft_order() == pytest.approx(stages[0].ratio * stages[1].ratio * stages[2].ratio)
    assert drivetrain.set_tooth_defect(stage=1, tooth=0, severity=0.8).mode == "spalling"
    assert drivetrain.tooth_defect_shaft_order() == pytest.approx(stages[0].ratio)
    # 停機 / reset 不會讓齒長回來；大修才清除
    drivetrain.reset()
    assert drivetrain.tooth_defect_severity == 0.8
    drivetrain.reset_wear()
    assert drivetrain.tooth_defect is None
    # 嚴重度 0 等於清除
    drivetrain.set_tooth_defect(stage=2, severity=0.4)
    assert drivetrain.set_tooth_defect(stage=2, severity=0.0) is None and drivetrain.tooth_defect is None


def test_defect_arguments_are_checked() -> None:
    drivetrain = dm.DrivetrainModel(dm.DrivetrainSpec.for_geared())
    for kwargs in ({"stage": 0}, {"stage": 4}, {"stage": 1, "severity": 1.2}, {"stage": 1, "severity": -0.1},
                   {"stage": 1, "tooth": -1}, {"stage": 3, "tooth": drivetrain.spec.hss_pinion_teeth}):
        with pytest.raises(ValueError):
            drivetrain.set_tooth_defect(**{"severity": 0.5, **kwargs})
    direct = dm.DrivetrainModel(dm.DrivetrainSpec.for_direct_drive())
    with pytest.raises(ValueError):
        direct.set_tooth_defect(stage=1, severity=0.5)
    assert direct.tooth_defect_severity == 0.0


def test_spalling_threshold_is_the_same_in_both_models() -> None:
    assert vs._SPALLING_SEVERITY == dm.TOOTH_SPALLING_SEVERITY


def test_defect_raises_the_mesh_stiffness_ripple_only_slightly() -> None:
    drivetrain = dm.DrivetrainModel(dm.DrivetrainSpec.for_geared())
    healthy = drivetrain.mesh_stiffness_variation
    drivetrain.set_tooth_defect(stage=3, severity=1.0)
    assert healthy < drivetrain.mesh_stiffness_variation < 2.0 * healthy


# ── 2. 頻譜 ───────────────────────────────────────────────────────────────────


def _bands(severity: float, power_kw: float = 2000.0, rotor_rpm: float = 16.0, steps: int = 120,
           wear: float = 0.0, geared: bool = True) -> vs.VibrationBands:
    """同一個種子、同樣的運轉點跑到平滑收斂，回傳最後一步。"""
    model = vs.SpectralVibrationModel(seed=3, gear_ratio=104.5 if geared else 1.0)
    bands = vs.VibrationBands()
    for _ in range(steps):
        bands = model.step(rotor_rpm, 12.0, power_kw, 2000.0, 0.1, 1.0, tooth_wear_index=wear,
                           tooth_defect_severity=severity, tooth_defect_shaft_order=104.5)
    return bands


def test_impact_response_is_small_while_pitting_and_steep_after_spalling() -> None:
    response = vs.SpectralVibrationModel.tooth_defect_response
    assert response(0.0, 1.0) == 0.0
    assert response(0.1, 1.0) == pytest.approx(0.01) and response(0.25, 1.0) == pytest.approx(0.0625)
    assert response(0.5, 1.0) == pytest.approx(0.25) and response(1.0, 1.0) == pytest.approx(1.0)
    levels = [response(sev, 1.0) for sev in np.linspace(0.0, 1.0, 21)]
    assert levels == sorted(levels)
    # 剝落階段的斜率遠大於點蝕初期
    assert (response(0.9, 1.0) - response(0.8, 1.0)) > 4 * (response(0.2, 1.0) - response(0.1, 1.0))
    # 要有載荷才打得出來
    assert response(0.8, 0.1) < 0.4 * response(0.8, 1.0)


def test_early_pitting_is_barely_visible_and_spalling_is_obvious() -> None:
    healthy, early, severe = _bands(0.0), _bands(0.1), _bands(1.0)
    gmf = max(healthy.band_gear_x, healthy.band_gear_y)
    # 基準附近：各指標和健康機組差不到雜訊的量級
    assert early.sideband_1_amp - healthy.sideband_1_amp < 0.02 * gmf + 0.005
    assert abs(early.crest_factor - healthy.crest_factor) < 0.1
    assert early.gear_envelope_amp < 0.01
    # 剝落：邊帶大幅升起（比載波還高）、峰值因數與峭度超過警報門檻、高頻帶上升
    assert severe.sideband_1_amp > 10 * healthy.sideband_1_amp
    assert severe.sideband_ratio > 1.0 > 0.2 > healthy.sideband_ratio
    assert severe.crest_factor > 7.0 and severe.kurtosis > 8.0
    assert severe.band_hf_x > healthy.band_hf_x + 0.25
    # GMF 本身只升一點（其餘的齒是好的）
    assert 1.0 < max(severe.band_gear_x, severe.band_gear_y) / gmf < 1.3


def test_envelope_line_sits_at_the_damaged_shaft_frequency() -> None:
    severe = _bands(1.0, rotor_rpm=16.0)
    assert severe.tooth_defect_freq == pytest.approx(16.0 / 60.0 * 104.5)
    assert severe.gear_envelope_amp == pytest.approx(0.55, rel=0.02)
    assert _bands(0.0).tooth_defect_freq == 0.0 and _bands(0.0).gear_envelope_amp == 0.0
    # 載荷低時衝擊小
    assert _bands(1.0, power_kw=100.0, rotor_rpm=4.0).gear_envelope_amp < 0.6 * severe.gear_envelope_amp


def test_local_defect_has_a_flat_sideband_family_unlike_uniform_wear() -> None:
    """局部缺陷：2 階邊帶 ÷ 1 階邊帶接近 1；均勻磨耗（tooth_wear_index）約 0.55。"""
    local, worn = _bands(1.0), _bands(0.0, wear=1.0)
    assert local.sideband_2_amp / local.sideband_1_amp > 0.8
    assert worn.sideband_2_amp / worn.sideband_1_amp < 0.65
    assert worn.gear_envelope_amp == 0.0 and worn.crest_factor < 4.0


def test_defect_adds_no_random_draws() -> None:
    """有沒有缺陷，模型抽的亂數一樣多：缺陷清除之後的輸出和從來沒有缺陷的那一份逐位元相同。"""
    a = vs.SpectralVibrationModel(seed=9, gear_ratio=104.5)
    b = vs.SpectralVibrationModel(seed=9, gear_ratio=104.5)
    for _ in range(50):
        a.step(16.0, 12.0, 1800.0, 2000.0, 0.1, 1.0)
        b.step(16.0, 12.0, 1800.0, 2000.0, 0.1, 1.0, tooth_defect_severity=0.9, tooth_defect_shaft_order=104.5)
    assert a._rng.get_state()[1].tolist() == b._rng.get_state()[1].tolist()


def test_direct_drive_ignores_a_tooth_defect() -> None:
    plain, with_defect = _bands(0.0, geared=False), _bands(1.0, geared=False)
    assert plain.to_dict() == with_defect.to_dict()
    assert with_defect.gear_envelope_amp == 0.0 and with_defect.band_gear_x == 0.0


# ── 3. 機組 ───────────────────────────────────────────────────────────────────

_WATCHED = ("WVIB_BandGearX", "WVIB_Sideband1Amp", "WVIB_Sideband2Amp", "WVIB_SidebandRatio", "WVIB_CrestFactor",
            "WVIB_Kurtosis", "WVIB_BandHfX", "WVIB_AlarmCrest", "WVIB_AlarmKurt", "WDRV_TthDefSev",
            "WVIB_GearEnvFreq", "WVIB_GearEnvAmp")


def _run(model: TurbinePhysicsModel, seconds: int = 900) -> Dict[str, float]:
    samples: List[Dict[str, float]] = []
    for index in range(seconds):
        out = model.step(13.0, 270.0, 20.0, 1.0)
        if index >= seconds - 120:
            samples.append(out)
    assert model.tur_state == 6
    return {tag: float(np.mean([s[tag] for s in samples])) for tag in _WATCHED}


def test_geared_turbine_shows_the_defect_and_alarms_on_crest_and_kurtosis() -> None:
    healthy = _run(TurbinePhysicsModel(GEARED, seed=5))
    model = TurbinePhysicsModel(GEARED, seed=5)
    model.drivetrain.set_tooth_defect(stage=3, tooth=4, severity=0.9)
    faulty = _run(model)
    assert healthy["WDRV_TthDefSev"] == 0.0 and faulty["WDRV_TthDefSev"] == 90.0
    assert healthy["WVIB_GearEnvAmp"] == 0.0 and faulty["WVIB_GearEnvAmp"] > 0.2
    assert faulty["WVIB_GearEnvFreq"] > 10.0, "高速軸的轉頻（數十 Hz）"
    assert faulty["WVIB_Sideband1Amp"] > 5 * healthy["WVIB_Sideband1Amp"]
    assert faulty["WVIB_SidebandRatio"] > 3 * healthy["WVIB_SidebandRatio"]
    assert faulty["WVIB_CrestFactor"] > healthy["WVIB_CrestFactor"] + 2.0
    assert healthy["WVIB_AlarmCrest"] == 0.0 and faulty["WVIB_AlarmCrest"] >= 1.0
    assert faulty["WVIB_AlarmKurt"] >= 1.0


def test_defect_survives_a_checkpoint() -> None:
    model = TurbinePhysicsModel(GEARED, seed=5)
    model.drivetrain.set_tooth_defect(stage=2, tooth=1, severity=0.6)
    restored = pickle.loads(pickle.dumps(model))
    assert restored.drivetrain.tooth_defect == dm.ToothDefect(2, 1, 0.6)


def test_direct_drive_z72_has_no_tooth_defect_state() -> None:
    model = TurbinePhysicsModel(TurbineSpec(), seed=5)
    with pytest.raises(ValueError):
        model.drivetrain.set_tooth_defect(stage=1, severity=0.5)
    out = model.step(12.0, 270.0, 20.0, 1.0)
    assert out["WDRV_TthDefSev"] == 0.0 and out["WVIB_GearEnvAmp"] == 0.0 and out["WVIB_GearEnvFreq"] == 0.0


def test_update_spec_keeps_the_defect_and_a_cleared_defect_never_breaks_a_reader() -> None:
    """重套機型參數會重建傳動鏈：注入的缺陷要留著；換成直驅就沒有齒可以壞。"""
    model = TurbinePhysicsModel(spec=GEARED, seed=3)
    model.drivetrain.set_tooth_defect(3, 4, 0.7)
    model.update_spec(GEARED)
    defect = model.drivetrain.tooth_defect
    assert defect is not None and (defect.stage, defect.tooth, defect.severity) == (3, 4, 0.7)
    model.update_spec(TurbineSpec())
    assert model.drivetrain.tooth_defect is None and model.drivetrain.tooth_defect_severity == 0.0
    assert model.drivetrain.tooth_defect_shaft_order() == 0.0
