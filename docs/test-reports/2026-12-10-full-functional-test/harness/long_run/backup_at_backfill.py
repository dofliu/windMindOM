"""回填一結束（風場時鐘≈實際時間）就做一次線上備份，給之後的還原測試與示範用。"""
import subprocess, sys, time
from common import *
while True:
    try:
        if not admin("GET", "/api/operations/backfill")["active"]:
            break
    except Exception:
        pass
    time.sleep(2)
t = time.time(); clock = farm_clock()
r = subprocess.run([sys.executable, "tools/backup_data.py", "--dest", str(LR / "backup_at_backfill")],
                   cwd=REPO, env={**os.environ, **ENV}, capture_output=True, text=True)
(LR / "backup_at_backfill.out").write_text(
    f"clock_before={clock} clock_after={farm_clock()} rc={r.returncode} seconds={time.time()-t:.1f}\n" + r.stdout + "\n--- stderr ---\n" + r.stderr)
