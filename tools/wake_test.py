"""尾流測試：另建一座 5 台排成東西向一排的風場，比較西風（沿著整排吹）和北風（橫著吹）。

伺服器要先開著（開發模式、不要求登入，見 ``docs/STARTUP_GUIDE.md``）。約一分鐘；原來的風場資料不會動到，但測完
啟用中的是新建的那一座，用畫面左下的風場選單切回去。

範例：
  python tools/wake_test.py
  python tools/wake_test.py --url http://192.168.1.50:8100
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request

# 要換成自己的場址，改這裡：一台一筆，公尺（x_m 往東、y_m 往北）或 {"lat": 緯度, "lon": 經度}
POSITIONS: list[dict[str, float]] = [{"x_m": 400.0 * i, "y_m": 0.0} for i in range(5)]

WIND_SPEED_M_S = 10.0
DIRECTIONS: list[tuple[str, float]] = [("西風（沿著整排吹）", 270.0), ("北風（橫著吹）", 0.0)]
TIME_SCALE = 30       # 模擬跑快一點，不用等好幾分鐘
SETTLE_S = 20         # 換風向之後等多久（實際秒）
SAMPLES = 10          # 之後每秒取一筆，取平均


def call(base: str, method: str, path: str, body: dict[str, object] | None = None):  # noqa: ANN201  回傳端點的 JSON
    """呼叫後端；失敗時印出原因並結束程式。"""
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(base + path, data, {"Content-Type": "application/json"}, method=method)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            raise SystemExit("這台伺服器要求登入。這支程式只給開發模式用，見 docs/STARTUP_GUIDE.md。") from None
        raise SystemExit(f"{path} 失敗（{error.code}）：{error.read().decode()}") from None
    except urllib.error.URLError as error:
        raise SystemExit(f"連不到 {base}（{error.reason}）。先在另一個視窗執行 python run.py。") from None


def average_readings(base: str) -> dict[str, tuple[float, float, float]]:
    """取幾秒的平均：每台機組的（風速 m/s、功率 MW、尾流擋掉的風速 %）。"""
    rows: dict[str, list[tuple[float, float, float]]] = {}
    for _ in range(SAMPLES):
        for turbine in call(base, "GET", "/api/turbines"):
            rows.setdefault(turbine["turbineId"], []).append(
                (turbine["windSpeed"], turbine["powerOutput"], turbine["scadaTags"]["WMET_WakeDef"]))
        time.sleep(1)
    return {name: (sum(r[0] for r in values) / len(values), sum(r[1] for r in values) / len(values),
                   sum(r[2] for r in values) / len(values)) for name, values in rows.items()}


def main() -> int:
    """建風場、換兩種風向、印出每台機組的結果。"""
    parser = argparse.ArgumentParser(description="比較順著整排吹和橫著吹時的尾流")
    parser.add_argument("--url", default="http://localhost:8100", help="後端的網址")
    base = parser.parse_args().url.rstrip("/")

    farm_id = time.strftime("wake-%m%d-%H%M%S")
    call(base, "POST", "/api/farms", {"name": f"尾流測試 {farm_id}", "farm_id": farm_id, "preset": "z72_2mw",
                                      "layout": {"positions": POSITIONS}})
    call(base, "POST", f"/api/farms/{farm_id}/activate", {"backfill_days": 0})
    try:
        call(base, "POST", "/api/config/simulation/time-scale", {"time_scale": TIME_SCALE})
        for name, direction in DIRECTIONS:
            call(base, "POST", "/api/config/wind", {"windSpeed": WIND_SPEED_M_S, "windDirection": direction})
            print(f"\n{name}：等風穩定，約 {SETTLE_S + SAMPLES} 秒……", flush=True)
            time.sleep(SETTLE_S)
            print("機組     風速 m/s   功率 MW   尾流擋掉的風速 %")
            for turbine, (wind, power, wake) in average_readings(base).items():
                print(f"{turbine}   {wind:7.1f}   {power:7.2f}   {abs(wake):7.1f}")
    finally:  # 中途按 Ctrl+C 也把速度和風況還原
        call(base, "POST", "/api/config/simulation/time-scale", {"time_scale": 1})
        call(base, "POST", "/api/config/wind", {"profile": "auto"})
    print("\n完成，風況已改回自動。用畫面左下的風場選單切回原來的風場。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
