"""PyWake 的計算程式：在 PyWake 自己的 Python 環境裡跑，不匯入 windMindOM 的任何東西。

用法：``python -I pywake_worker.py job.json out.json``；``python -I pywake_worker.py --version`` 印出版本。
工作與結果的格式見 ``modules/research/runner.py``。
"""

import json
import os
import platform
import sys
import warnings

warnings.filterwarnings("ignore")

CHUNK_DIRECTIONS = 30  # 一次算幾個風向：74 台、每度一個風向全部一起算要好幾 GB


def _versions():
    import numpy
    import scipy
    from importlib.metadata import version

    return {"py_wake": version("py_wake"), "numpy": numpy.__version__, "scipy": scipy.__version__,
            "python": platform.python_version()}


def _farm_model(name, site, turbine):
    """尾流模型；設定只在這裡，改了要重跑檢查（程式指紋會變）。"""
    from py_wake.deficit_models.gaussian import NiayifarGaussianDeficit
    from py_wake.deficit_models.gcl import GCLDeficit
    from py_wake.deficit_models.noj import NOJDeficit
    from py_wake.deflection_models import JimenezWakeDeflection
    from py_wake.deflection_models.gcl_hill_vortex import GCLHillDeflection
    from py_wake.rotor_avg_models import CGIRotorAvg
    from py_wake.superposition_models import LinearSum, SquaredSum
    from py_wake.turbulence_models import CrespoHernandez
    from py_wake.wind_farm_models import PropagateDownwind

    if name == "pywake_jensen":
        return PropagateDownwind(site, turbine, NOJDeficit(k=0.05), superpositionModel=SquaredSum())
    gauss = NiayifarGaussianDeficit(use_effective_ws=True, use_effective_ti=True)
    # Hill 渦環的偏轉照原論文（Larsen et al. 2020）和 GCL 尾流一起用：配高斯模型時，近處的尾流太深，會推得太遠
    deficit, deflection = {
        "pywake_gauss": (gauss, None),
        "pywake_gauss_jimenez": (gauss, JimenezWakeDeflection()),
        "pywake_gcl_hill": (GCLDeficit(use_effective_ws=True, use_effective_ti=True), GCLHillDeflection()),
    }[name]
    return PropagateDownwind(site, turbine, deficit, superpositionModel=LinearSum(), turbulenceModel=CrespoHernandez(),
                             rotorAvgModel=CGIRotorAvg(7), deflectionModel=deflection)


def _yaw_loss(exponent):
    """偏航時自己少發多少：風速乘上 cos(γ)^(指數 ÷ 3) 再查功率曲線，推力乘上 cos(γ)——和 FLORIS 的 cosine-loss 相同。"""
    import numpy as np
    from py_wake.utils.model_utils import fix_shape
    from py_wake.wind_turbines.power_ct_functions import AdditionalModel

    class YawLoss(AdditionalModel):
        def __init__(self):
            AdditionalModel.__init__(self, input_keys=["ws", "yaw"], optional_inputs=["yaw"], output_keys=["power", "ct"])

        def __call__(self, f, ws, yaw=None, **kwargs):
            if yaw is None:
                return f(ws, **kwargs)
            cos = np.cos(np.deg2rad(fix_shape(yaw, ws, True)))
            return f(ws, **kwargs) * cos if kwargs["run_only"] == 1 else f(ws * cos ** (exponent / 3.0), **kwargs)

    return YawLoss()


def main(job_path, out_path):
    import numpy as np
    import xarray as xr
    from py_wake.site import XRSite
    from py_wake.wind_turbines import WindTurbine
    from py_wake.wind_turbines.power_ct_functions import PowerCtTabular

    with open(job_path, encoding="utf-8") as handle:
        job = json.load(handle)
    t, flow = job["turbine"], job["flow"]
    extra = {"additional_models": [_yaw_loss(t["yaw_exponent"])]} if "yaw_exponent" in t else {}
    turbine = WindTurbine(t["name"], t["rotor_diameter_m"], t["hub_height_m"],
                          PowerCtTabular(np.array(t["wind_speed"]), np.array(t["power_kw"]), "kW", np.array(t["ct"]), **extra))
    wd, ws = np.array(flow["wd"], float), np.array(flow["ws"], float)
    weight = np.array(flow["probability"], float)
    ti = np.array(flow["ti"], float)
    # 機率在伺服器那邊算好了，這裡的 P 只是 XRSite 要有的欄位
    site = XRSite(xr.Dataset({"P": 1.0, "TI": ("ws", np.r_[ti, ti[-1]])}, coords={"ws": np.r_[ws, ws[-1] + 1.0]}))
    results = []
    for layout in job["layouts"]:
        x, y = np.array(layout["x"], float), np.array(layout["y"], float)
        # PyWake 以逆時針為正
        turned = {"yaw": -np.array(layout["yaw_deg"], float), "tilt": 0} if "yaw_deg" in layout else {}
        for name in job["models"]:
            model = _farm_model(name, site, turbine)
            mean, by_direction = np.zeros(len(x)), []
            for start in range(0, len(wd), CHUNK_DIRECTIONS):
                part = slice(start, start + CHUNK_DIRECTIONS)
                power = model(x, y, wd=wd[part], ws=ws, **turned).Power.values / 1000.0  # [機組, 風向, 風速]，kW
                mean += np.einsum("ijk,jk->i", power, weight[part])
                by_direction += np.einsum("ijk,jk->j", power, weight[part]).tolist()
            results.append({"layout": layout["id"], "model": name, "mean_kw": mean.tolist(),
                            "direction_kw": by_direction})
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump({"versions": _versions(), "results": results}, handle)


if __name__ == "__main__":
    if hasattr(os, "nice"):
        os.nice(10)  # 讓即時風場先用 CPU（Windows 由呼叫端設優先權）
    if sys.argv[1:] == ["--version"]:
        print(json.dumps(_versions()))
    else:
        main(sys.argv[1], sys.argv[2])
