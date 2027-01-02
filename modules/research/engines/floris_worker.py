"""FLORIS 的計算程式：在 FLORIS 自己的 Python 環境裡跑，不匯入 windMindOM 的任何東西。

用法：``python -I floris_worker.py job.json out.json``；``python -I floris_worker.py --version`` 印出版本。
工作與結果的格式見 ``modules/research/runner.py``。
"""

import json
import os
import platform
import sys
import warnings

warnings.filterwarnings("ignore")

# 有人偏航時用的風切（FLORIS 的預設）：轉開的風機甩出的渦流靠風切才會衰減，風切是 0 時會一直累積到最後一排，
# 80 台的風場能把「多發 5 %」灌成 11 %。沒有人偏航時用 0：整個轉子的風速一樣，才能和 PyWake、公布值比
YAW_SHEAR = 0.12
CHUNK_CASES = 400  # 一次算幾個（風向, 風速）：全部一起算，74 台要好幾 GB


def _versions():
    import numpy
    import scipy
    from importlib.metadata import version

    return {"floris": version("floris"), "numpy": numpy.__version__, "scipy": scipy.__version__,
            "python": platform.python_version()}


def _wake(name):
    """尾流設定；設定只在這裡，改了要重跑檢查（程式指紋會變）。"""
    import floris
    import yaml

    with open(os.path.join(os.path.dirname(floris.__file__), "default_inputs.yaml"), encoding="utf-8") as handle:
        wake = yaml.safe_load(handle)["wake"]  # FLORIS 附的預設（高斯模型）
    if name == "floris_gauss":
        return wake
    plain = {"enable_secondary_steering": False, "enable_yaw_added_recovery": False, "enable_transverse_velocities": False}
    if name == "floris_gauss_plain":  # 尾流照樣偏開，不計偏航的三個附加效應
        return {**wake, **plain}
    if name == "floris_jensen":
        wake["model_strings"].update(velocity_model="jensen", deflection_model="none", turbulence_model="none",
                                     combination_model="sosfs")
        wake["wake_velocity_parameters"]["jensen"] = {"we": 0.05}
        return {**wake, **plain}
    raise SystemExit(f"不認得的模型 {name}")


def main(job_path, out_path):
    import numpy as np
    from floris import FlorisModel

    with open(job_path, encoding="utf-8") as handle:
        job = json.load(handle)
    t, flow = job["turbine"], job["flow"]
    turbine = {"turbine_type": "research", "hub_height": t["hub_height_m"], "rotor_diameter": t["rotor_diameter_m"],
               "TSR": 8.0, "operation_model": "simple",
               "power_thrust_table": {"ref_air_density": 1.225, "ref_tilt": 0.0, "wind_speed": t["wind_speed"],
                                      "power": t["power_kw"], "thrust_coefficient": t["ct"]}}
    if "yaw_exponent" in t:  # 偏航時自己會少發
        turbine["operation_model"] = "cosine-loss"
        turbine["power_thrust_table"].update(cosine_loss_exponent_yaw=t["yaw_exponent"], cosine_loss_exponent_tilt=0.0)
    wd, ws = np.array(flow["wd"], float), np.array(flow["ws"], float)
    weight, ti = np.array(flow["probability"], float), np.array(flow["ti"], float)
    di, si = (index.ravel() for index in np.meshgrid(range(len(wd)), range(len(ws)), indexing="ij"))
    quiet = {"enable": False, "level": "WARNING"}
    results = []

    def farm(x, y, name, shear):
        return FlorisModel({
            "name": "research", "description": "research", "floris_version": "v4",
            "logging": {"console": quiet, "file": quiet},
            "solver": {"type": "turbine_grid", "turbine_grid_points": 3},
            "farm": {"layout_x": x, "layout_y": y, "turbine_type": [turbine]},
            "flow_field": {"air_density": 1.225, "reference_wind_height": t["hub_height_m"],
                           "turbulence_intensities": [0.1], "wind_directions": [270.0], "wind_shear": shear,
                           "wind_speeds": [10.0], "wind_veer": 0.0},
            "wake": _wake(name)})

    for layout in job["layouts"]:
        x, y = layout["x"], layout["y"]
        # FLORIS 以逆時針為正
        yaw = -np.array(layout["yaw_deg"], float) if "yaw_deg" in layout else np.zeros(len(x))
        for name in job["models"]:
            shear, scale = 0.0, 1.0
            if "yaw_deg" in layout and name == "floris_gauss":
                shear = YAW_SHEAR
                alone = farm([0.0], [0.0], name, shear)
                alone.run()
                # 有風切時，單獨一台照樣要和功率曲線一樣；多 1e-9 是免得風速正好等於切入時，捨入到切入以下就不發電了
                scale = 10.0 / float(alone.turbine_average_velocities[0, 0]) * (1.0 + 1e-9)
            model = farm(x, y, name, shear)
            mean, by_direction = np.zeros(len(x)), np.zeros(len(wd))
            for start in range(0, len(di), CHUNK_CASES):
                d, s = di[start:start + CHUNK_CASES], si[start:start + CHUNK_CASES]
                model.set(wind_directions=wd[d], wind_speeds=ws[s] * scale, turbulence_intensities=ti[s],
                          yaw_angles=np.tile(yaw, (len(d), 1)))
                model.run()
                weighted = model.get_turbine_powers() / 1000.0 * weight[d, s][:, None]  # [情況, 機組]，kW
                mean += weighted.sum(axis=0)
                np.add.at(by_direction, d, weighted.sum(axis=1))
            results.append({"layout": layout["id"], "model": name, "mean_kw": mean.tolist(),
                            "direction_kw": by_direction.tolist()})
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump({"versions": _versions(), "results": results}, handle)


if __name__ == "__main__":
    if hasattr(os, "nice"):
        os.nice(10)  # 讓即時風場先用 CPU（Windows 由呼叫端設優先權）
    if sys.argv[1:] == ["--version"]:
        print(json.dumps(_versions()))
    else:
        main(sys.argv[1], sys.argv[2])
