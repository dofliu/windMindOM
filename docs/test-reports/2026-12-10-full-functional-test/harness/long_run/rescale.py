"""重啟後時間倍率會回到 1（設計如此）：在最後回到倍率 1 的階段之前，看到不是 200 就調回去。"""
import time, datetime
from common import *
while True:
    logtxt = (LR / "phases.log").read_text()
    if "time scale 1 at clock" in logtxt or logtxt.rstrip().endswith("done"):
        break
    try:
        ts = admin("GET", "/api/config/simulation/time-scale")["time_scale"]
        if ts != 200:
            admin("POST", "/api/config/simulation/time-scale", {"time_scale": 200})
            with open(LR / "phases.log", "a") as f:
                f.write(f"{datetime.datetime.utcnow().isoformat(timespec='seconds')} rescale helper: time scale {ts} -> 200 (after a restart the scale is back to 1 by design)\n")
    except Exception:
        pass
    time.sleep(3)
