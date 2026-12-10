"""長跑主程式（可以重複執行：做過的階段記在 state.json，中斷後再跑就接著做）。

回填 8 天（全速）→ 接著即時運轉、時間倍率 200 再跑 2 天 → 最後 10 分鐘倍率 1。
途中：48 h SIGTERM、120 h SIGKILL（都在回填中）、204 h 線上備份、210 h SIGTERM、216 h SIGKILL、222 h 改回 1 倍速。
"""
import os, signal, subprocess, sys, time, json
from datetime import datetime
from common import *

SCALE = 200
SETTINGS = {
    "/api/operations/fault-generator": {"enabled": True, "mean_days_between_faults": 10.0, "max_hours_to_full": 24.0},
    "/api/operations/crew": {"enabled": True},
    "/api/operations/inspection-plan": {"enabled": True, "interval_days": 7},
    "/api/operations/farm-events": {"enabled": True, "kinds": {
        "grid_voltage_dip": {"mean_days_between": 5.0},
        "grid_frequency_excursion": {"mean_days_between": 10.0},
        "rapid_wind_direction_change": {"mean_days_between": 4.0}}},
}
proc = None


def log(msg):
    line = f"{datetime.now().isoformat(timespec='seconds')} {msg}"
    print(line, flush=True)
    with open(LR / "phases.log", "a") as f:
        f.write(line + "\n")


def alive(pid):
    try:
        os.kill(pid, 0)
        return open(f"/proc/{pid}/cmdline").read().find("run.py") >= 0
    except Exception:
        return False


def start(note=""):
    global proc
    segment = load_state().get("segment", 0) + 1
    env = {**os.environ, **ENV}
    out = open(LR / f"server_{segment}.log", "w")
    proc = subprocess.Popen([sys.executable, "run.py"], cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
    save_state(pid=proc.pid, segment=segment)
    t_up = time.time()
    for _ in range(600):
        try:
            http("GET", "/api/health", timeout=5); break
        except Exception:
            time.sleep(1)
    else:
        raise SystemExit("server did not come up")
    for _ in range(300):
        try:
            if farm_clock():
                break
        except Exception:
            pass
        time.sleep(1)
    bf = admin("GET", "/api/operations/backfill")
    ts = admin("GET", "/api/config/simulation/time-scale")
    log(f"segment {segment} up pid={proc.pid} in {time.time()-t_up:.0f}s clock={farm_clock()} "
        f"backfill_active={bf['active']} time_scale={ts['time_scale']} {note}")
    return segment


def stop(sig):
    seg = load_state().get("segment")
    proc.send_signal(sig)
    try:
        proc.wait(timeout=180)
    except subprocess.TimeoutExpired:
        log("graceful stop timed out, killing"); proc.kill(); proc.wait()
    log(f"segment {seg} stopped with {sig.name}, rc={proc.returncode}")


def hours():
    t0 = load_state()["t0"]
    return (datetime.fromisoformat(farm_clock()) - datetime.fromisoformat(t0)).total_seconds() / 3600.0


def wait_until(h):
    while True:
        try:
            done = hours()
        except Exception as e:
            log(f"clock read failed: {e!r}"); time.sleep(5); continue
        if done >= h:
            log(f"reached {done:.2f} h"); return
        time.sleep(10)


def done(name):
    return name in load_state().get("done", [])


def mark(name):
    s = load_state(); save_state(done=s.get("done", []) + [name])


def restart_phase(name, h, sig):
    if done(name):
        return
    wait_until(h); stop(sig); mark(name); start(f"(after {sig.name} at {h} h)")


def backfill_finished():
    while True:
        bf = admin("GET", "/api/operations/backfill")
        if not bf["active"]:
            return bf
        time.sleep(10)


if __name__ == "__main__":
    st = load_state()
    if st.get("pid") and alive(st["pid"]):
        raise SystemExit(f"server pid {st['pid']} still alive; refusing to start a second harness")
    fresh = "t0" not in st
    start("(fresh)" if fresh else "(resume after unplanned stop)")
    if fresh:
        for path, body in SETTINGS.items():
            admin("PUT", path, body)
        key = admin("POST", "/api/auth/api-keys", {"name": "long-run assistant"})["key"]
        bf = admin("GET", "/api/operations/backfill")
        save_state(api_key=key, t0=bf["start"], started_real=time.time())
        log(f"t0 (backfill start) = {bf['start']}; settings applied: " + json.dumps(
            {p.rsplit('/', 1)[1]: admin('GET', p).get('config') for p in SETTINGS}, ensure_ascii=False))
    restart_phase("sigterm_48", 48, signal.SIGTERM)
    restart_phase("sigkill_120", 120, signal.SIGKILL)
    if not done("backfill_done"):
        bf = backfill_finished()
        log(f"backfill finished: {json.dumps(bf)} at {hours():.2f} h")
        save_state(backfill_finished_real=time.time(), backfill_finished_clock=bf.get("finished_at"))
        mark("backfill_done")
    ts = admin("GET", "/api/config/simulation/time-scale")["time_scale"]
    if not done("end_240") and ts != SCALE and not done("scale1"):
        admin("POST", "/api/config/simulation/time-scale", {"time_scale": SCALE})
        log(f"time scale {ts} -> {SCALE} at {hours():.2f} h")
    if not done("backup_204"):
        wait_until(204)
        t = time.time()
        r = subprocess.run([sys.executable, "tools/backup_data.py", "--dest", str(LR / "backup")],
                           cwd=REPO, env={**os.environ, **ENV}, capture_output=True, text=True)
        (LR / "backup.out").write_text(r.stdout + "\n--- stderr ---\n" + r.stderr)
        log(f"online backup rc={r.returncode} in {time.time()-t:.1f}s at {hours():.2f} h")
        mark("backup_204")
    restart_phase("sigterm_210", 210, signal.SIGTERM)
    restart_phase("sigkill_216", 216, signal.SIGKILL)
    if not done("scale1"):
        wait_until(222)
        admin("POST", "/api/config/simulation/time-scale", {"time_scale": 1})
        log(f"time scale 1 at clock {farm_clock()}")
        save_state(scale1_real=time.time(), scale1_clock=farm_clock())
        mark("scale1")
    remaining = 600 - (time.time() - load_state()["scale1_real"])
    if remaining > 0:
        time.sleep(remaining)
    log(f"end clock {farm_clock()}")
    save_state(t_end=farm_clock(), ended_real=time.time())
    stop(signal.SIGTERM)
    mark("end_240")
    log("done")
