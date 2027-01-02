# Wind Farm SCADA API Guide

Digital Wind Turbine Simulator — API Reference for Students & Researchers

> National Chin-Yi University of Technology (NCUT), DOF Lab
> Last updated: 2026-04-12

---

## Quick Start

### 1. Requirements

- Python 3.10+
- `pip install requests websocket-client pandas`

### 2. Start the Server

```bash
cd digiWindTurbine
python run.py                    # default port 8100
python run.py --port 9000        # custom port
python run.py --auto-port        # auto-find available port
```

### 3. Verify Connection

```python
import requests
r = requests.get("http://localhost:8100/api/health")
print(r.json())
# {"status": "ok", "mode": "simulation", "turbineCount": 14}
```

### 4. API Documentation (Interactive)

Open in browser: `http://localhost:8100/docs` (Swagger UI)

---

## Connection Info

| Item | Value |
|------|-------|
| Default Port | `8100` |
| Host Binding | `0.0.0.0` (all interfaces) |
| LAN Access | `http://<server-ip>:8100` |
| CORS | Open (`*`) |
| Authentication | None in development; with `WMOM_AUTH_ENFORCE=true` every endpoint needs a login token (`Authorization: Bearer <JWT>` from `POST /api/auth/login`), the WebSocket included — see below. External systems use `/api/ext/v1` with an API key |
| WebSocket | `ws://<server-ip>:8100/ws/realtime` |
| Modbus TCP | `<server-ip>:5020` (`MODBUS_PORT`), live simulation only; addresses counted from 0 — see [Modbus TCP](#modbus-tcp-live-simulation) |

---

## SCADA Tag System

The simulator outputs **116 SCADA tags** per turbine, organized by subsystem:

| Subsystem | Tag Count | Description |
|-----------|-----------|-------------|
| WTUR | 2 | Turbine state & total power |
| WGEN | 7 | Generator (power, speed, voltage, current, temps) |
| WROT | 10 | Rotor / pitch (RPM, blade angles, temps, brake, imbalance force) |
| WCNV | 19 | Converter (DC voltage, grid-side phase voltages, frequency, reactive power, ride-through, IGCT cooling) |
| WGDC | 1 | Transformer temperature |
| WMET | 14 | Meteorological (wind speed/direction, ambient temp, humidity, wake effects, turbulence, shear, atmospheric stability, air density, pressure, raw anemometer reading) |
| WNAC | 4 | Nacelle (temps, vibration X/Y) |
| WYAW | 5 | Yaw (vane 1 / vane 2 alignment error, brake pressure, brake seals leak, cable windup) |
| WVIB | 30 | Vibration spectral (5 bands x 2 directions + crest/kurtosis + alarm flags/thresholds + bearing/gear fault frequencies + sidebands) |
| WLOD | 16 | Structural load & fatigue (tower fore-aft/side-side & blade flapwise/edgewise moments, DEL, cumulative damage, production hours, RUL, alarms) |
| WCOL | 2 | Coolant level & alarm |
| WDRV | 2 | Drivetrain (gearbox oil temp, tooth wear index) |
| WSRV | 3 | Service state (service mode, manual-stop override, emergency-stop state) |
| MBUS | 1 | Local/remote control |

### Get Tag Registry

```python
r = requests.get("http://localhost:8100/api/i18n/tags/registry")
tags = r.json()  # List of {id, opc_tag, subsystem, data_type, unit, label_en, label_zh, sim_min, sim_max, ...}
```

### Key Tag IDs

```
# Power & Speed
WTUR_TotPwrAt      # Total active power (kW)
WGEN_GnSpd         # Generator speed (RPM)
WROT_RotSpd         # Rotor speed (RPM)
WMET_WSpeedNac      # Wind speed (m/s)

# Temperatures
WGEN_GnStaTmp1      # Generator stator temp (deg C)
WGEN_GnBrgTmp1      # Generator bearing temp (deg C)
WNAC_NacTmp         # Nacelle temp (deg C)

# Vibration Spectral
WVIB_Band1pX/Y      # 1P frequency band (mm/s)
WVIB_Band3pX/Y      # 3P blade-pass band (mm/s)
WVIB_BandGearX/Y    # Gear mesh band (mm/s)
WVIB_BandHfX/Y      # High-frequency band (mm/s)
WVIB_BandBbX/Y      # Broadband (mm/s)
WVIB_CrestFactor    # Peak/RMS ratio
WVIB_Kurtosis       # Signal kurtosis

# Vibration Alarms (0=normal, 1=warning, 2=alarm)
WVIB_Alarm1p / Alarm3p / AlarmGear / AlarmHf / AlarmBb / AlarmOverall
WVIB_Thresh1pWarn   # Current 1P warning threshold (mm/s)
WVIB_Thresh1pAlrm   # Current 1P alarm threshold (mm/s)

# Structural Load & Fatigue
WLOD_TwrFaMom       # Tower fore-aft moment (kNm)
WLOD_TwrSsMom       # Tower side-side moment (kNm)
WLOD_BldFlapMom     # Blade flapwise moment (kNm)
WLOD_BldEdgeMom     # Blade edgewise moment (kNm)
WLOD_DelTwrFa       # DEL tower fore-aft (kNm)
WLOD_DelTwrSs       # DEL tower side-side (kNm)
WLOD_DelBldFlap     # DEL blade flapwise (kNm)
WLOD_DelBldEdge     # DEL blade edgewise (kNm)
WLOD_DmgTwrFa       # Cumulative damage, tower fore-aft (0-1)
WLOD_DmgTwrSs       # Cumulative damage, tower side-side (0-1)
WLOD_DmgBldFlap     # Cumulative damage, blade flapwise (0-1)
WLOD_DmgBldEdge     # Cumulative damage, blade edgewise (0-1)
WLOD_ProdHours      # Production hours (h)
WLOD_AlmTwr         # Tower fatigue alarm level (0-4)
WLOD_AlmBld         # Blade fatigue alarm level (0-4)
WLOD_RulHours       # Remaining useful life (h)

# Electrical Response
WCNV_ReactPwr       # Reactive power (kvar)
WCNV_PwrFactor      # Power factor
WCNV_FreqWattDerate # Frequency-watt derate factor
```

---

## API Endpoints

> **給外部系統用的唯讀 API 不在本檔**：`/api/ext/v1`（API 金鑰、只給可觀測資料與警報）見 [`docs/integration/external_api_v1.md`](integration/external_api_v1.md)。本檔以下的端點是操作端（登入的人員）用的，其中有些會回傳故障注入資訊，不要開給外部系統。

### Login and accounts

| Endpoint | Who | What |
|----------|-----|------|
| `GET /api/auth/mode` | anyone, no login | `{"login_required": true}` when the server runs with `WMOM_AUTH_ENFORCE=true`. The web front end asks this first and, when login is required, shows only the login page until someone signs in (no other request before login). |
| `POST /api/auth/login` | anyone | `{"username", "password"}` → `{"access_token", "token_type": "bearer", "actor": {"id", "name", "role"}}`; 401 on a wrong password or an inactive account. |
| `GET /api/auth/me` | logged in | The account behind the token (`id`, `name`, `role`). |
| `GET /api/auth/assignees` | employee, leader, supervisor, admin (the same as creating a work order); open without `WMOM_AUTH_ENFORCE` | The people a work order can be assigned to: active employee and leader accounts, `[{"id", "name", "role"}]`, employees first, by name. No login names. |
| `GET` / `POST /api/auth/users`, `/api/auth/api-keys` | admin | Accounts and external API keys (also `tools/manage_users.py`, `tools/external_api_keys.py`). |

When login is required, the work-order writes use the token's account as the actor (`actor_id` in a request body is
ignored), and the web front end shows the logged-in account as the current user; the mock identities of the
development switcher are only used when nobody is logged in on a server that does not require login. The same person
cannot sign two consecutive levels of one approval chain (409, "同一個人不能連簽兩階（職責分離）…").

**Who sees the answers (WMOM-20261210-16, DEC-20261217-01).** The simulated farm knows things a real SCADA does
not: which fault scenario is on a turbine, when it was injected and repaired, how far a part has degraded. With
`WMOM_AUTH_ENFORCE=true` these go to **supervisors and admins only**; employee, leader and treasury accounts get
what a real SCADA shows — the same line as the external API. Without `WMOM_AUTH_ENFORCE` everything is open, as
before.

| What | Supervisor, admin | Other logged-in roles |
|------|-------------------|-----------------------|
| Readings: `GET /api/turbines`, `/api/turbines/{id}`, `/api/export/snapshot`, `/ws/realtime` | everything | `activeFaults` is `null`; `scadaTags` without the simulator-internal tags (wake / atmosphere state, `WLOD_Dmg*`, `WLOD_RulHours`, `WLOD_AlmTwr` / `AlmBld`, `WROT_ImbForce`, `WDRV_GbxToothWear`, `WGDC_Rly*`, `WDRV_TthDefSev`, `WVIB_GearEnv*` — the list a scenario pack leaves out); `damageTowerFa` / `damageTowerSs` / `damageBladeFlap` / `damageBladeEdge` are `null` |
| Stored readings: `GET /api/turbines/{id}/history` (`data`), `/api/export/history` (JSON and CSV), `/api/turbines/{id}/trend` | every tag | the same tags left out (no CSV column, no trend series) |
| Events: `GET /api/turbines/{id}/history` (`events`), `/api/export/events`, `/api/maintenance/events/compare` | every stored event | observable events only — PLC events and operating-state changes, the ones `/api/ext/v1/events` gives; no "Fault injected", repair, wind / grid setting or operator-command records. A state change's stop cause is given only when the PLC shows it (a trip code, an operator stop, a grid event). The comparison's `farm_events` is empty |
| `GET /api/turbines/{id}/control/status` | `shutdown_cause` as stored | `shutdown_cause` only when the PLC shows it, otherwise `null` |
| Tag lists: `GET /api/i18n/tags`, `/api/i18n/tags/all`, `/api/i18n/tags/registry` | every tag | the simulator-internal tags are not listed |
| `GET /api/turbines/{id}/fatigue-alarms`, `GET /api/faults/scenarios`, `GET /api/faults/test-plans`, `GET /api/config/grid`, `GET /api/config/wind`, `GET /api/config/wind/series`, `GET /api/config/sessions`, `GET /api/operations/availability`, every `GET /api/scenarios…` (list, detail, summary, turbines, farm status, history, compare, blind pack), `POST /api/source/select` with mode `scenario` or `view`, or with mode `simulation` and `fresh: true` | allowed | 403 |

Wind and grid *settings* are simulator knobs (who set which wind, which measured series is playing, the weather
model's state); the wind itself is measured and stays in the readings. Availability is supervisor-only because
its downtime classes use the simulator's knowledge of whether a stopped turbine has an unrepaired fault.

The web front end follows the same line: for other roles the scenario library and the two scenario cards on the
source page are not shown, the turbine page's fatigue tab leaves out accumulated damage, remaining life and
the fatigue-alarm timeline, and the settings page leaves out the wind and grid sections (and does not poll them).

**Choosing the live simulation (WMOM-20261217-01).** `POST /api/source/select` with `{"mode": "simulation"}` is
open to any login. `fresh: true` (start the farm from scratch instead of resuming the saved state) needs a
supervisor. When the live simulation is already running, a non-supervisor selecting it again gets
`{"status": "ok", "active": true, "kind": "simulation"}` and nothing is rebuilt — injected faults, the time
scale and the simulation clock stay as they are; a supervisor (or a server without `WMOM_AUTH_ENFORCE`) restarts
it as before.

### Realtime Data

#### GET `/api/turbines`

Returns all turbines with current SCADA data.

```python
r = requests.get("http://localhost:8100/api/turbines")
turbines = r.json()  # List of TurbineReading objects

for t in turbines:
    print(f"{t['turbineId']}  Power={t['powerOutput']:.3f}MW  Wind={t['windSpeed']:.1f}m/s")
    # Full SCADA dict available at t['scadaTags']
```

#### GET `/api/turbines/{turbine_id}`

Single turbine (e.g., `WT001` to `WT014`).

```python
r = requests.get("http://localhost:8100/api/turbines/WT001")
t = r.json()
scada = t['scadaTags']  # dict of 116 tag_id -> float
print(f"Tower load = {scada['WLOD_TwrFaMom']:.1f} kNm")
```

#### GET `/api/turbines/farm-status`

Farm-level aggregated KPIs.

```python
r = requests.get("http://localhost:8100/api/turbines/farm-status")
farm = r.json()
# {"totalTurbines": 14, "operatingCount": 14, "totalPowerMW": 5.23, "avgWindSpeed": 8.1, ...}
```

#### GET `/api/export/snapshot`

All turbines in a single response (same data as `/api/turbines` but in `{count, data[]}` format).

---

### Historical Data

#### GET `/api/turbines/{turbine_id}/history`

Query stored history from SQLite. Only the live farm's readings and events: scenario sessions are left out
(WMOM-20261210-08) — read a scenario through `GET /api/scenarios/{id}/turbines/{turbine_id}/history`.
A turbine the farm does not have → 404 (WMOM-20261210-06): one that is neither in the running source nor in the
stored readings. A turbine removed by lowering the turbine count keeps its history.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `start` | ISO datetime | — | Start time filter |
| `end` | ISO datetime | — | End time filter |
| `limit` | int | 100 | Max rows (1-10000) |

```python
r = requests.get("http://localhost:8100/api/turbines/WT001/history", params={
    "limit": 500,
    # "start": "2026-04-12T00:00:00Z",   # UTC; a string without an offset is server-local time
    # "end": "2026-04-12T12:00:00Z",
})
data = r.json()
readings = data['data']    # List of history records with scada_json
events = data['events']    # List of events in same time range
```

#### GET `/api/turbines/{turbine_id}/trend`

In-memory trend buffer (up to 1 hour @ 1Hz, no persistence required).

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `tags` | comma-sep | all | SCADA tag IDs to include |
| `limit` | int | 100 | Max points (1-3600) |

```python
r = requests.get("http://localhost:8100/api/turbines/WT001/trend", params={
    "tags": "WTUR_TotPwrAt,WMET_WSpeedNac,WLOD_TwrFaMom",
    "limit": 300,
})
trend = r.json()
# {"turbineId": "WT001", "tags": [...], "count": 300, "data": [{timestamp, tag_values...}, ...]}
```

#### GET `/api/turbines/farm-trend`

Farm-level downsampled trend: total power (MW) and average wind speed per time bucket.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `range` | string | `5m` | `5m`, `1h`, `6h`, `12h`, `1d`, `7d`（其他值回 422，WMOM-20261210-06；以前當成 `5m`） |
| `points` | int | 150 | Downsample target (10-500) |

- `5m` / `1h`：即時模擬在跑時取記憶體裡的緩衝。
- `6h` / `12h` / `1d` / `7d`：讀即時風場的 1 分鐘 / 10 分鐘彙整表（2026-12-03 起，WMOM-20261203-01）。視窗的終點是風場時鐘（即時模擬的模擬時鐘；真實 SCADA 是實際時間），不是伺服器的實際時間。每個點的 `timestamp` 是時段的起點，`totalPower` 是各機組在那個時段的平均功率相加。時段：`6h` 3 分鐘、`12h` 5 分鐘、`1d` 10 分鐘、`7d` 70 分鐘（`points=150` 時）。只彙整已經收齊的時段，所以最新的一點差一個還沒收齊的時段（`6h` / `12h` 是一分鐘，`1d` / `7d` 是 10 分鐘）；端點讀之前會先把彙整補到現在。

---

### Data Export

#### GET `/api/turbines/{turbine_id}/fatigue-alarms`

這台機組的疲勞警報等級變化紀錄，新的在前（WMOM-20260505-25）。參數 `limit`（1–200，預設 20）。回 `{turbineId, events: [{timestamp, component: tower|blade, fromLevel, toLevel, rulHours}]}`；`rulHours` 沒有估計值時是 null。只給管理端的畫面，不在對外 API；強制登入時只給主管與管理員（WMOM-20261210-16，疲勞警報是模擬器的內部量）。

#### GET `/api/export/history`

Server-side export with format selection. Like `/api/turbines/{turbine_id}/history`, only the live farm's readings
(no scenario sessions, WMOM-20261210-08), and a turbine the farm does not have → 404 (WMOM-20261210-06).

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `turbine_id` | string | required | e.g., `WT001` |
| `format` | string | `json` | `json` or `csv` |
| `start` | ISO datetime | — | Start filter |
| `end` | ISO datetime | — | End filter |
| `limit` | int | 500 | Max rows |

```python
# JSON format
r = requests.get("http://localhost:8100/api/export/history", params={
    "turbine_id": "WT001", "format": "json", "limit": 1000
})
data = r.json()

# CSV format (streamed file download)
r = requests.get("http://localhost:8100/api/export/history", params={
    "turbine_id": "WT001", "format": "csv", "limit": 1000
})
with open("WT001_history.csv", "wb") as f:
    for chunk in r.iter_content(8192):
        f.write(chunk)
```

#### GET `/api/export/events`

Export event log.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `turbine_id` | string | — | Filter by turbine |
| `event_type` | string | — | `fault`, `grid`, `operator`, `state`, `wind` |
| `format` | string | `json` | `json` or `csv` |
| `limit` | int | 200 | Max events |

With `WMOM_AUTH_ENFORCE=true`, roles other than supervisor and admin get the observable events only (see "Who sees
the answers" above); `limit` counts the events that are returned.

---

### WebSocket Realtime Stream

All turbines broadcast every 2 seconds (the same readings as `GET /api/turbines`).

**Login (WMOM-20261210-02).** When the server runs with `WMOM_AUTH_ENFORCE=true` the connection needs a login
token, sent either as the first message `{"type": "auth", "token": "<JWT>"}` (browsers) or as an
`Authorization: Bearer <JWT>` header (other programs; then nothing has to be sent). Without a valid token — none,
invalid, expired, or no first message within 5 seconds — the server sends `{"type": "error", "code": 4401, ...}` and
closes with code 4401; a connection whose token expires is closed the same way. Do not put the token in the URL: the
server writes WebSocket URLs, query string included, to its log, so `?token=` is ignored. `activeFaults` (the
injected fault scenario — the answer) is only filled in for supervisors and admins; other roles get `null`, and
their `scadaTags` come without the simulator-internal tags (WMOM-20261210-16, see "Who sees the answers"). Without
`WMOM_AUTH_ENFORCE` no token is needed and everything is sent, as before.

**Accounts (WMOM-20261210-04).** A token is only good while its account is: deactivating the account, resetting its
password (`tools/manage_users.py deactivate` / `set-password`) or changing its role ends every login made before —
REST answers 401 at the next request, and an open `/ws/realtime` connection is re-checked every 15 seconds and closed
with 4401. Reactivating an account does not bring old tokens back. If the server cannot read the account database
it answers 503 (REST) or closes with 1011 at connect (reconnect later; this is not a login problem); a check that fails
on an open connection leaves it open until the next one.

```python
import websocket
import json

# On a server with WMOM_AUTH_ENFORCE=true send the login token (without it the server closes with 4401)
ws = websocket.create_connection("ws://localhost:8100/ws/realtime",
                                 header=["Authorization: Bearer <JWT>"])
while True:
    msg = ws.recv()
    turbines = json.loads(msg)  # List of 14 TurbineReading objects
    for t in turbines:
        scada = t.get("scadaTags", {})
        print(f"{t['turbineId']}  Power={t['powerOutput']:.3f}MW  "
              f"TwrFa={scada.get('WLOD_TwrFaMom', 0):.0f}kNm  "
              f"AlarmLv={scada.get('WVIB_AlarmOverall', 0)}")
```

---

### Simulation Control

#### POST `/api/config/simulation`

Change the running live simulation. Send only what you want to change (WMOM-20261223-02):

```python
requests.post("http://localhost:8100/api/config/simulation", json={"baseWindSpeed": 8.5})
# turbineCount, baseWindSpeed (m/s), turbulenceIntensity, timeStep (seconds per simulation step)
```

- A field left out keeps its current value. (Until 2026-12-23 it fell back to a default: changing only the wind
  speed rebuilt a 13-turbine farm with 14 turbines, changing only the turbulence fixed the wind at 10 m/s.)
- `baseWindSpeed` sets a manual wind speed. The answer's `baseWindSpeed` is the one in force, `null` = automatic wind.
- Another `turbineCount` starts the farm anew (`"restarted": true`) with the wind speed, turbulence and time step in
  force; a manual wind direction or temperature, a profile and a measured series are dropped. The count is for this
  run only: the farm's own count (`GET /api/farms`) applies again at its next start. A farm with coordinates answers
  another count with 409. `timeStep` takes effect only when the farm starts anew.
- If the farm is not running yet, this starts it: its own count, automatic wind and a turbulence of 0.1 unless given.

#### POST `/api/config/wind`

Set wind profile.

```python
# Use preset profile
requests.post("http://localhost:8100/api/config/wind", json={"profile": "strong"})
# Profiles: calm, moderate, rated, strong, storm, gusty, ramp_up, ramp_down, auto

# Manual override
requests.post("http://localhost:8100/api/config/wind", json={
    "windSpeed": 15.0,
    "windDirection": 270.0,
    "ambientTemp": 25.0,
})

# Return to auto mode (also stops a measured series)
requests.post("http://localhost:8100/api/config/wind/clear")
```

#### Measured wind series (WMOM-20261125-07)

Import a measured wind series (CSV, first row = column names) into the active farm, then let the farm run on it.
Columns are detected from common names (`timestamp` / `wind_speed` / `wind_direction` / `ambient_temp` /
`turbulence_intensity` or `wind_speed_std` / `humidity` / `pressure_hpa`, plus aliases such as `ws`, `vw`, `wd`,
`ti`, `rh`); map others with `columns`. Times without a time zone are read in the farm's time zone. With
`heightM` the wind speed is scaled to hub height (power law, `shearExponent`, default 0.14). Supervisor only.

```python
csv_text = open("met_mast_2025.csv", encoding="utf-8").read()
made = requests.post(f"{BASE}/api/config/wind/series", headers=AUTH,
                     json={"name": "Met mast 2025", "csv": csv_text, "heightM": 10}).json()
print(made["summary"])   # rows, start / end, step_s, missing values, long gaps, height_scale, ...

requests.get(f"{BASE}/api/config/wind/series", headers=AUTH)          # list (no data)
requests.post(f"{BASE}/api/config/wind/series/{made['id']}/apply", headers=AUTH, json={
    "alignment": "replay",      # replay: start playing now | absolute: simulation time = series time
    "atEnd": "loop",            # loop | hold (stay at the last value) | auto (back to the model)
    "startOffsetHours": 0,      # replay: start this far into the series
})
requests.delete(f"{BASE}/api/config/wind/series/{made['id']}", headers=AUTH)
```

Precedence: manual override / profile > measured series > model. Gaps longer than `maxGapMinutes`
(default 180, at least two sample steps) fall back to the model. While a series plays, `GET /api/config/wind`
reports `mode: "measured"` and the series under `measured`; scenarios record `wind_profile_applied: null`.

#### POST `/api/config/grid`

Set grid conditions.

```python
requests.post("http://localhost:8100/api/config/grid", json={"profile": "low_freq"})
# Profiles: nominal, low_freq, high_freq, undervoltage, overvoltage, weak_grid, recovery, auto
```

The farm grid's nominal frequency / voltage follow the farm's turbine spec (WMOM-20261202-01): 60 Hz / 3500 V
for the Z72, 690 V for the other presets. `GET /api/config/grid` reports them as `nominal_frequency_hz` /
`nominal_voltage_v`. Profiles and farm events are relative to the nominal values; a manual override
(`frequencyHz` / `voltageV`) is absolute, so give it in that farm's units.

> **Input checks (WMOM-20261210-06).** The settings endpoints check their input, and nothing changes when a check
> fails (the live simulation keeps running, no batch starts, wind / grid / time scale / turbine spec stay as they were).
> - Pydantic bodies → 422: `POST /api/config/simulation` (`turbineCount` 1–100, `baseWindSpeed` 0–50 m/s,
>   `turbulenceIntensity` 0–0.5, `timeStep` (0, 60]); `POST /api/config/wind` (`windSpeed` 0–50, `windDirection`
>   0–360, `ambientTemp` −50–60, `turbulence` 0–0.5, `profile` one of the names above); `POST /api/config/grid`
>   (`profile` one of the names above; a manual `frequencyHz` within ±20 % of the nominal frequency and `voltageV`
>   from 0 to twice the nominal voltage — the nominal values follow the turbine type); `POST /api/faults/inject`
>   (`severityRate` and `initialSeverity` 0–1). Numbers must be finite: Python's JSON parser accepts `NaN` /
>   `Infinity`, and the 422 reports them in `detail[].input` as the strings `"NaN"` / `"Infinity"` / `"-Infinity"`
>   (FastAPI's default 422 could not be encoded and became a 500).
> - dict bodies → 400: `POST /api/config/simulation/generate-bulk` (`duration_hours` > 0 and ≤ 8760, `time_step`
>   1–3600 s, at most 3,153,600 steps — a year at 10 s); `POST /api/config/simulation/time-scale` (`time_scale`
>   required, 1–86400; `{}` used to reset it to 1); `POST /api/config/turbine-spec` (field names and types follow
>   `TurbineSpec`, physical bounds where a field has them — e.g. `rated_power_kw` > 0, `cp_max` below the Betz
>   limit, `generator_poles` an integer ≥ 2 — and after merging cut-in < rated < cut-out; `null` leaves a field
>   unchanged; `true` / `false` are not numbers); `POST /api/farms` (`turbine_count` an integer 1–100,
>   `turbine_spec` the same checks — the spec is stored whole, so `null` only for optional fields such as
>   `curtailment_kw`) and `PATCH /api/farms/{farm_id}` (`turbine_spec`). Every numeric `TurbineSpec` field
>   has bounds: time constants and averaging windows > 0 and ≤ 86400 s, delays 0–86400 s, rates and currents
>   > 0, the rotor-speed / wind-speed thresholds of the PLC checks ≥ 0, any other field within ±1e6 — every
>   value these checks accept runs in the simulator. `POST /api/faults/test-plans/{plan_id}/run`: an unknown
>   plan → 404 and a bad `time_step` → 400, both before the batch slot is taken. An integer too large for a
>   float (e.g. `10**400`) is not a number: 400 on dict bodies, 422 on validated ones (it used to be a 500).
> - New farm IDs (`farm_id` of `POST /api/farms`, `new_farm_id` of `POST /api/farms/{farm_id}/clone`; when
>   omitted, derived from the name): 1–64 word characters (letters in any script, digits, `_`, `-`); a Windows
>   device name (`CON`, `PRN`, `AUX`, `NUL`, `COM1`…, `LPT1`…, any case) → 400; an ID that differs from an
>   existing farm's only in case (`Alpha` vs `alpha`) → 409, since Windows and macOS file systems would put
>   both farms in the same folder.
> - Unknown turbine → 404: `/api/turbines/{id}/history`, `/api/export/history`, `/api/faults/inject`,
>   `/api/faults/clear` (which also returns 404 for an unknown `scenarioId`).
> - `GET /api/turbines/farm-trend` with a `range` other than `5m` / `1h` / `6h` / `12h` / `1d` / `7d` → 422.
> - The 100-turbine limit applies to requests only: a farm created earlier with more turbines still starts.

> **Timestamps are UTC (WMOM-20261021-03-c).** Stored and returned timestamp strings are
> `YYYY-MM-DDTHH:MM:SS.ffffff+00:00`; Pydantic `datetime` fields (e.g. `TurbineReading.timestamp`)
> serialize as `...Z`. Query parameters such as `start` / `end` accept any ISO 8601 string — `Z` or
> another offset is converted to UTC; a string without an offset is read as the server's local time
> (the pre-UTC behaviour). Databases written before this change are converted once on startup.

> **Farm time zone (WMOM-20261021-11).** `POST /api/farms` and `PATCH /api/farms/{farm_id}` accept
> `timezone` (IANA name, default `Asia/Taipei`; unknown names, `localtime` and non-strings → 400).
> The simulator's diurnal and seasonal cycles follow the farm's local time, so the same UTC instants
> produce the same data on any server. A change takes effect the next time the farm's simulation
> starts. `POST /api/farms/{farm_id}/clone` keeps the source farm's zone. Live and scenario sessions
> record the zone they ran with in `config.site_timezone`. (`POST /api/farms/{farm_id}/datasets/generate`
> was removed in WMOM-20261021-05: it never produced data. Use a named scenario — `generate-bulk` with
> `name` — and export it as a scenario pack.) `POST /api/farms/{farm_id}/export` was removed in
> WMOM-20261210-07: it returned 500 on every call and the frontend never used it. To back up a whole
> farm use `tools/backup_data.py`; for one turbine's readings over a time range use
> `GET /api/export/history`; external systems page through `/api/ext/v1`.

#### Turbine coordinates: `layout` of POST `/api/farms` and PATCH `/api/farms/{farm_id}` (WMOM-20261223-02)

The simulator's wake (and the order in which gusts reach the turbines) follows the farm's own coordinates and the
turbine type's rotor diameter. A farm without coordinates uses a built-in arrangement: two staggered rows,
7.08 rotor diameters between turbines in a row and 4.95 between the rows (500 m and 350 m for the Z72).

```python
base, headers = "http://localhost:8100", {"Authorization": f"Bearer {token}"}   # supervisor or admin

# Metres: x_m points east, y_m points north, any origin. One entry per turbine, in the order WT001, WT002, ...
requests.post(f"{base}/api/farms", headers=headers, json={
    "name": "Demo row", "farm_id": "demo-row",
    "layout": {"positions": [{"x_m": 0, "y_m": 0}, {"x_m": 0, "y_m": 400}, {"x_m": 0, "y_m": 800}]},
})   # turbine_count may be left out: it is the number of positions

# Or WGS84 latitude / longitude. With "turbine_id" in every entry the order does not matter.
requests.patch(f"{base}/api/farms/demo-row", headers=headers, json={
    "layout": {"positions": [
        {"turbine_id": "WT001", "lat": 20.0000, "lon": 125.0000},
        {"turbine_id": "WT002", "lat": 20.0036, "lon": 125.0000},
        {"turbine_id": "WT003", "lat": 20.0072, "lon": 125.0000},
    ]},
})
requests.patch(f"{base}/api/farms/demo-row", headers=headers, json={"layout": {}})   # back to the built-in one

# Start the farm; the first time, with 7 days of history that follow its coordinates
requests.post(f"{base}/api/farms/demo-row/activate", headers=headers, json={"backfill_days": 7})
```

- Metres are metres on the ground: TWD97 and UTM coordinates will do, Web Mercator (EPSG:3857) will not (at 24° N it
  makes every distance 9.5 % too long).
- 400, and nothing is stored: an unknown field, metres and degrees in one list, a value that is not a number, more
  than 100 turbines, a farm more than 50 km across, a number of entries other than the farm's turbine count, or two
  turbines closer than one rotor diameter. (Until 2026-12-23 `layout` took anything and nobody read it. A farm that
  still holds such a value starts with the built-in arrangement, and the server log says why.)
- A change takes effect the next time the farm's simulation starts (activate the farm again, select the live
  simulation again, or restart the server), like the time zone and the turbine type. The running farm stays as it is,
  and data it already has is not computed again.
- `backfill_days` of `activate` (0 up to the days raw readings are kept) fills in history first, like
  `POST /api/operations/backfill`, whose status the answer has under `backfill`. A farm runs as soon as it is
  activated, and history cannot be put in front of data it already has: a new farm needs it with its first activation.
- The turbine count of a farm with coordinates is fixed: `POST /api/config/simulation` with another `turbineCount`
  → 409. `POST /api/config/turbine-spec` with a rotor that does not fit between two turbines → 400.
- `POST /api/farms`, `PATCH /api/farms/{farm_id}` and `activate` refuse fields they do not know (400); they used to
  drop them without a word. `PATCH` takes a whole farm as `GET /api/farms/{farm_id}` returns it, with your changes;
  `farm_id` and `turbine_count` cannot change (400).
- Sessions record what they ran with: `rotor_diameter_m`, and `config.positions_m` as `[[east, north], ...]` in
  metres (`null` = built-in arrangement).
- Every logged-in user can read the coordinates (`GET /api/farms`). They are not in `/api/ext/v1`, scenario packs
  or replays.

#### 3D entrance: GET `/api/farm3d/status`, GET `/api/farm3d/live`, `/farm3d/*` (WMOM-20261229-01)

For the 3D view of the web app; every logged-in user may read them. External systems use `/api/ext/v1`.

- `status`: whether a 3D page has been imported on this server (`tools/import_farm3d_page.py`), its turbine
  coordinates (`positions`; `positions_m` is the same in metres, `[east, north]` from the centre), and whether the
  active farm is at the same place (`farm_matches`; each turbine within `same_place_m` metres, same order).
- `live`: `farm_matches` as above, and one entry per turbine, in the order of the farm: wind speed and direction, power, rotor speed, pitch,
  nacelle heading, the active PLC codes, and `state` (`run`, `alarm`, `service`, `trip`, `grid`, `storm`, `operator`,
  `wait`). `state` comes only from what the PLC shows, never from the simulator's faults. `live: false` when no farm
  is running or a scenario is being generated.
- `POST /farm3d/pass` (with the login token) sets a one-hour cookie that opens the page's files under `/farm3d/`;
  without it they answer 401. The pass ends with the login it came from (account disabled, password reset, expiry).

#### Research bench: `/api/research` (WMOM-20270102-01, -02)

Wake and yaw studies computed by PyWake and FLORIS on the server (`tools/setup_research_engines.py` installs them). Every
logged-in user may read, start and re-run; deleting needs a supervisor. It uses farm coordinates only, never the live
readings, faults or work orders. Interactive schema: `http://localhost:8100/docs`.

- `GET /api/research`: the cards with their state (`ready`, `teaching`, `unchecked`, `failed`) and last check, the
  layouts, turbine types and winds to choose from, and the installed engines.
- `POST /api/research/runs` queues a run (202) and returns its summary with the `id`; if the card has not been checked
  with the current program and engines, a check is queued first. 404 unknown layout / turbine / wind, 422 out of range,
  429 when 20 runs are waiting, 503 when no engine works.
- `GET /api/research/runs/{id}`: the complete inputs, the result and the engine versions. `status` is `queued`,
  `running`, `done` or `failed`.
- `POST /api/research/runs/{id}/rerun` computes the same stored inputs again; `result.same_as` tells whether the numbers
  are the same.

```python
run = requests.post(f"{BASE}/api/research/runs", headers=login, json={
    "card": "wake_layout", "title": "Two layouts, one year",
    "params": {"farm_ids": ["iea740_regular", "iea740_irregular"], "wind": {"kind": "year", "wind_id": "borssele"}},
}).json()
# one wind: "wind": {"kind": "steady", "direction_deg": 270, "speed_m_s": 9, "wobble_deg": 3}
# another turbine on the same layout: "turbine_id": "v80_2mw"
```

```python
# yaw: turn the front turbines and see whether the farm gains (card "yaw_steering", teaching only)
"card": "yaw_steering", "params": {"farm_id": "hornsrev1", "turned": "front",  # or "all"
                                   "wind": {"kind": "steady", "direction_deg": 270, "speed_m_s": 9, "wobble_deg": 3}}
```

`result.yaw` has the gain of the farm, of the turned turbines and of every turbine for each angle in
`inputs.yaw.angles_deg` (seen from above, clockwise positive) and each of the four model settings; `agreed` is true only
when every setting gains at the suggested angle; the run list adds `any_gain` (false: no setting gains at any angle). A wind
speed so close to cut-in or cut-out that a turned turbine would stop is refused (422). `farms[].row_direction_deg` in
`GET /api/research` is the wind direction along the rows, where wakes matter most.

Loss is the share of energy lost to wakes, relative to the same turbines without wakes. Turbine types marked as
assumptions (Z72) carry a note in `inputs.notes`: results are for demonstration, not for citation.

#### POST `/api/faults/inject`

Inject fault for diagnostic study.

```python
requests.post("http://localhost:8100/api/faults/inject", json={
    "scenarioId": "bearing_wear",
    "turbineId": "WT001",
    "severityRate": 0.005,
    "initialSeverity": 0.0,
})
# Available: see "Fault Scenarios" below (GET /api/faults/scenarios lists all 24 with their expected Z72 codes)
```

#### POST `/api/faults/clear`

```python
requests.post("http://localhost:8100/api/faults/clear", json={
    "turbineId": "WT001",
    "scenarioId": "bearing_wear",
})
```

> **Trips are raised by the PLC protection layer (WMOM-20261021-03-b).** Fault severity only drives
> the physics; a fault becomes `tripped` when the turbine's PLC trips on one of the scenario's expected
> T codes. `GET /api/faults/scenarios` → `alarm_codes[]` lists those expected codes (`code` / `type` /
> `description`) and no longer carries a severity `threshold`; `GET /api/faults` entries add
> `trip_code`. PLC events (alarm raised / cleared, trip, restart blocked, operator reset) are recorded
> as history events with `event_type="fault"`, `source="plc"`. A tripped fault holds a restart inhibit:
> the `reset` command clears PLC latches but does not repair the fault; `/api/faults/clear` does
> (with `turbineId` it also resets the turbine model; without, the engine clears the PLC's hourly
> trip count and restart block on the next step).

> **Single-tooth gear defect (WMOM-20260505-28).** `GET /api/faults/gear-tooth-defect` lists the defect on
> each turbine; `PUT /api/faults/gear-tooth-defect` with `{"turbineId", "stage" (1–3, default 3),
> "tooth" (default 0), "severity" (0–1; 0 clears)}` sets it (manager roles; rejected during a batch).
> Geared turbine presets only — the Z72 is direct drive and returns 409. It is a physics hook, not a
> fault scenario: no ground truth, no alarm codes, and the tags it drives are not in packs.

> **Grid protection relays (WMOM-20260505-27).** Grid under/over-voltage, frequency and overcurrent trips
> are decided by relay elements (27 / 59 / 81 / 51) and show up as the real Z72 codes 481 / 482, 475 /
> 476, 489, 465 (+ 021). Relay state is in the admin readings only (`WGDC_Rly27St` / `59St` / `81St` /
> `51St`, `WGDC_Rly51Trv`, `WGDC_RlyTripCnt`).

> **Batch scenarios: observable events and ground truth (WMOM-20261021-04).** `POST
> /api/config/simulation/generate-bulk` (and `POST /api/faults/test-plans/{plan_id}/run`) now record the
> batch's observable events on the simulated timeline: PLC events (`source="plc"`, same format as live)
> and operating-state changes (`source="simulator"`, `event_type` `state` / `fault` / `grid` / `operator`).
> History events carry a `session_id`: a named scenario's events belong to the scenario session, an
> unnamed batch's to the live session. `GET /api/scenarios/{id}/turbines/{turbine_id}/history` and
> `/summary` isolate events by session (`events_by_time_window` / `eventsByTimeWindow` = `false`);
> scenarios generated earlier fall back to the simulated time window (`true`). Live event queries
> (`/api/turbines/{id}/history`, `/api/export/events`, maintenance comparisons) exclude scenario
> sessions, and so do the live reading queries (`/api/turbines/{id}/history`, `/api/export/history`;
> WMOM-20261210-08). A scenario summary's per-turbine `faultEvents` counts PLC alarms raised and trips only.
> `.../history?observable_only=true` returns only observable events (PLC events and operating-state
> changes) in the data pack's event format (no process values, set points or internal stop causes;
> WMOM-20261022-01). Named scenarios always start with the runtime faults cleared and with turbines that
> carry live PLC residue (active codes, latches, maintenance lock, stopping, restart limit reached) reset;
> their raw readings are kept until the scenario is deleted (not subject to the 3-day raw retention).
>
> **Batches run in a worker thread (WMOM-20261022-01, DEC-20261022-05).** `generate-bulk` and
> `test-plans/{plan_id}/run` no longer block the server: replays, OPC UA and queries keep running.
> Only one batch runs at a time (a second one gets 409), and while it runs the routes that change the
> simulator answer 409 (`/api/source/select`, `/api/farms/{id}/activate`, `/api/config/datasource`,
> `/simulation`, `/simulation/time-scale`, `/wind`, `/wind/clear`, `/grid`, `/grid/clear`,
> `/storage/maintenance`, `/turbine-spec`, `/api/control/command`, `/curtail`, `/api/faults/inject`,
> `/clear`, `DELETE /api/scenarios/{id}`). `wind_profile` in the body must be a string; the scenario also
> records the profile actually applied (`wind_profile_applied`), which is what packs and replays report.
>
> **Farm-level events: nuisance negatives (WMOM-20261021-08-b, DEC-20261023-02).** `generate-bulk` accepts
> an optional `farm_events` list. Each item: `kind` (`grid_voltage_dip` — magnitude = grid voltage in p.u.,
> 0–0.95; `grid_frequency_excursion` — offset in Hz, −3–3; `rapid_wind_direction_change` — swing amplitude in
> degrees, 5–120), `at_hour` or `offset_seconds` (default 0), `duration_s` or `duration_minutes` (required,
> > 0 and ≤ 86400 s) and `magnitude` (required). At most 50 items; unknown kind → 404; missing / non-numeric /
> non-finite / out-of-range values → 400. The events act on the whole farm during the batch (grid model
> override, wind-direction offset) and are undone afterwards. The response adds `farm_events_scheduled`; a
> named scenario records them in `config.farm_events`, and its ground truth labels the alarms / trips they
> cause as `nuisance` cases and lists them under `farm_events` (contract v1.5). They never appear in the
> blind pack or replay. A wind swing below ~26° never times out the yaw (the direction changes no faster than
> the yaw turns). `main_bearing_temp_loose_contact` is a nuisance fault scenario (category
> `nuisance`): it trips 242 now and then and restarts on its own (no maintenance lock, never `tripped`).
>
> `GET /api/scenarios/{id}/ground-truth` (supervisor; always requires a token, even when
> `WMOM_AUTH_ENFORCE` is off) returns the scenario's answer key
> (`ground_truth.json`, contract v0.1): one case per fault injection with `category`, `fault_id`,
> `component`, `root_cause`, `onset_ts`, `first_alarm_ts`, `trip_ts`, `expected_alarm_codes`,
> `observed_alarm_codes`, `manual_refs` (Z72 manual Appendix C; `see_abb` when the manual only says
> "See [ABB]"), `expected_actions`, `key_signals` and `simulation_notes`, plus `healthy_turbines` and
> `unattributed_events` (alarms / trips / info no case explains). It is stored apart from the events
> (blind test): scenario injection / trip markers (`source="scenario"` / `"test_plan"`) name the fault
> and are not observable events — exporters must filter with `storage.is_observable_event` (allow-list:
> PLC events and operating-state changes).
> Scenarios generated before this change have no ground truth (404).

> **Scenario packs (WMOM-20261021-05).** `GET /api/scenarios/{id}/pack` (supervisor since WMOM-20261210-16 —
> the scenario library holds the scenario's name and fault schedule; the pack itself is still blind and is
> handed to the system under test as a file) returns
> the blind pack as a zip: `manifest.json`, `tag_dictionary.json`, `alarm_catalog.json`,
> `timeseries_raw.parquet`, `stats_10min.parquet` and `events.jsonl` under `z72-scenario-{id:05d}/`.
> `GET /api/scenarios/{id}/pack/full` (supervisor; always requires a token) adds `ground_truth.json`.
> Raw columns are the Bachmann tag names with PLC types (`timestamp` is `timestamp[us, UTC]`); 16
> simulator-internal tags are left out (DEC-20261021-03). 10-minute stats are aligned to UTC,
> left-closed, with `window_end`, `n_samples` and `is_partial`. `events.jsonl` holds the observable events
> only, every line with the same keys (`ts`, `turbine_id`, `event_type`, `alarm_code`, `alarm_level`,
> `alarm_text`, `event_id`, `plc_tag`, `from_state`, `to_state`, `from_state_name`, `to_state_name`,
> `stop_reason`). The blind pack is meant to be handed over as a file; the people being tested should
> not have accounts (any user can list scenarios, whose names and fault schedules give the answer away).
> Errors: 404 unknown scenario; 409 scenario generated before WMOM-20261021-04, failed, or without
> readings; 413 more than 2,000,000 raw rows (use the CLI); 429 two exports already running.
> CLI: `python tools/export_scenario_pack.py <db> <scenario_id> --out packs/ [--ground-truth] [--zip]`
> (`--list` lists the scenarios in a DB; the blind pack goes to `<out>/<pack_id>/`, the `--ground-truth`
> version to `<out>/<pack_id>-full/`). Format details: `docs/product/EPIC-DS_realistic_data_source.md`
> §5.1 / §6.8.

#### POST `/api/control/command`

Operator commands.

```python
requests.post("http://localhost:8100/api/control/command", json={
    "turbineId": "WT001",
    "command": "stop",         # stop, emergency_stop, start, reset, service_on, service_off
})
```

---

### Modbus TCP (live simulation)

While the live simulation runs, the server also serves the readings over **Modbus TCP** on
`MODBUS_PORT` (default `5020`, all interfaces). Each turbine is one unit ID (`WT001` → 1, `WT002` → 2, …),
all values are **holding registers** (function code 3), signed INT16 scaled by the factor in the register map
(negative values in two's complement).

- **Addresses are protocol addresses, counted from 0** (WMOM-20261210-09): reading address `224` returns
  `WTUR_TurSt`, `228` returns `WROT_RotSpd × 100`, `267` returns `WTUR_TotPwrAt`. Tools that count from 1
  (Modicon `4xxxx` notation) use `40225`, `40229`, `40268`. Before this fix every value sat one address lower.
- The server follows the source: it starts with the live simulation and stops whenever the source changes
  (view past scenarios, generate scenarios, live OPC, another farm, a new turbine count); returning to the
  live simulation starts it again on the same port. Batch generation does not write to it — while a scenario
  is generated the registers keep the last live values.
- `running` is true only while the port is bound. If the port is taken the simulation still runs and
  `/api/modbus/status` returns `running: false` with the reason in `error`.

| Method | Path | Who | Notes |
|--------|------|-----|-------|
| GET | `/api/modbus/registers` | any login | Register map: `address`, `scada_tag` (or `internal_name`), `scale`, `description` |
| GET | `/api/modbus/status` | any login | `{running, host, port, turbine_count, register_count, error}` |
| POST | `/api/modbus/start` | admin | Body `{"port": 1–65535}` (default 5020). Only in the live simulation (409 otherwise); 409 with the reason when the port cannot be bound |
| POST | `/api/modbus/stop` | admin | Stops it and waits until the port is released; it starts again the next time the live simulation starts |

```python
from pymodbus.client import ModbusTcpClient

client = ModbusTcpClient("localhost", port=5020)
client.connect()
state = client.read_holding_registers(224, 1, slave=1).registers[0]      # WTUR_TurSt of WT001
rpm = client.read_holding_registers(228, 1, slave=1).registers[0] / 100  # WROT_RotSpd
```

---

### Multi-Turbine Event Comparison

```python
r = requests.get("http://localhost:8100/api/maintenance/events/compare", params={
    "turbine_ids": "WT001,WT002,WT003",
    "event_type": "fault",
    "limit": 50,
})
data = r.json()
# {"turbines": [...], "per_turbine": {...}, "timeline": [...], "summary": {...}}
```

---

## Complete Usage Example: Collect & Analyze

```python
import requests
import pandas as pd
import time

SERVER = "http://localhost:8100"

# 1. Set wind to strong
requests.post(f"{SERVER}/api/config/wind", json={"profile": "strong"})
print("Wind set to strong profile")

# 2. Collect 60 seconds of data
rows = []
for i in range(30):
    r = requests.get(f"{SERVER}/api/turbines/WT001")
    t = r.json()
    row = {"timestamp": t["timestamp"], "status": t["status"]}
    row.update(t.get("scadaTags", {}))
    rows.append(row)
    time.sleep(2)

# 3. Build DataFrame
df = pd.DataFrame(rows)
df['timestamp'] = pd.to_datetime(df['timestamp'])
df.set_index('timestamp', inplace=True)

# 4. Analyze
print(f"\nCollected {len(df)} samples")
print(df[['WTUR_TotPwrAt', 'WMET_WSpeedNac', 'WLOD_TwrFaMom', 'WVIB_BandHfX']].describe())

# 5. Save to CSV
df.to_csv("WT001_strong_wind.csv", encoding="utf-8-sig")
print("Saved to WT001_strong_wind.csv")

# 6. Inject fault and observe
requests.post(f"{SERVER}/api/faults/inject", json={
    "scenarioId": "bearing_wear",
    "turbineId": "WT001",
    "severityRate": 0.01,
})
print("\nBearing wear fault injected. Monitor vibration changes...")

# 7. Collect fault data
fault_rows = []
for i in range(30):
    r = requests.get(f"{SERVER}/api/turbines/WT001")
    t = r.json()
    row = {"timestamp": t["timestamp"]}
    row.update(t.get("scadaTags", {}))
    fault_rows.append(row)
    time.sleep(2)

df_fault = pd.DataFrame(fault_rows)
print(f"\nHF band before fault: {df['WVIB_BandHfX'].mean():.4f}")
print(f"HF band during fault: {df_fault['WVIB_BandHfX'].mean():.4f}")

# 8. Clear fault
requests.post(f"{SERVER}/api/faults/clear", json={"turbineId": "WT001"})
requests.post(f"{SERVER}/api/config/wind/clear")
```

---

## Example Script

A ready-to-use Python script with 8 example functions is available at:

```
examples/fetch_scada_data.py
```

Edit `SERVER_URL` at the top of the file, then run:

```bash
python examples/fetch_scada_data.py
```

---

## Turbine IDs

| ID | Name |
|----|------|
| WT001 ~ WT014 | WTG-01 ~ WTG-14 |

## Turbine States (TurState 1-9)

| State | Description |
|-------|-------------|
| 1 | Idle (stopped, locked) |
| 2 | Preheating |
| 3 | Ready / standby |
| 4 | Startup (pitching to work) |
| 5 | Synchronizing |
| 6 | **Producing** (normal operation) |
| 7 | Emergency stop |
| 8 | Fault lockout |
| 9 | Normal stop in progress |

## Fault Scenarios

| ID | Description |
|----|-------------|
| `bearing_wear` | Main bearing degradation |
| `pitch_imbalance` | Pitch angle mismatch between blades |
| `blade_icing` | Ice accumulation on blades |
| `generator_overspeed` | Generator overspeed condition |
| `stator_winding_degradation` | Generator stator winding fault |
| `hydraulic_leak` | Hydraulic system pressure loss |
| `nacelle_cooling_failure` | Nacelle cooling system fault |
| `converter_cooling_fault` | Converter cooling degradation (leak) |
| `transformer_overheat` | Transformer overheating |
| `grid_voltage_sag` | Grid voltage dip event |
| `yaw_sensor_drift` | Wind vane 1 drift (sensor fault) |
| `main_bearing_temp_sensor_drift` / `stator_temp_sensor_drift` | Pt100 measuring circuit drift (sensor fault) |
| `main_bearing_temp_sensor_wire_break` / `blade1_pitch_encoder_fault` / `yaw_brake_pressure_sensor_fault` | Broken sensor with its dedicated fault code (sensor fault) |
| `main_bearing_temp_loose_contact` | Pt100 loose contact (nuisance) |
| `pitch_motor_fault` | Blade 1 pitch drive overload: bearing / gear friction → motor current → 381 → 367 (WMOM-20261021-08-c) |
| `converter_cooling_pump_wear` | Converter cooling water pump wear → 422 → 432 → 439 + 021 |
| `cooling_water_deionizer_exhausted` | Cooling water conductivity rise → 423 → 440 + 021 |
| `rotor_speed_sensor_fault` | Rotor speed encoder connection (sensor fault) → 029 |
| `anemometer_fault` | Nacelle anemometer reads low, then seizes (sensor fault) → 230 |
| `wind_vane1_stuck` | Wind vane 1 frozen (sensor fault) → 231 |
| `yaw_misalignment` | Both wind vanes mounted off: power loss, **no alarm** |

`gearbox_overheat` was removed (WMOM-20261021-08-c): the Z72 is direct drive and has no gearbox events.
