# 監控面 API 功能測試——子代理的最後回報（原文）

Final clean run: 63 pass / 9 fail / 2 skipped (74 tests), 84 of 85 in-scope operations covered, 323 s wall clock. I could not write `findings.md`: the write tool refused it for subagents. The full findings are below in this reply, so someone with write access needs to save them. All 9 failures are product defects, not test defects.

The final run wrote `results.json`, `coverage.json`, `summary.json` and `server.log` in `/tmp/claude-0/s/495216176644/scratchpad/full2/ft_a/`. I touched nothing in `/workspace/windMindOM`. Every repro below I ran by hand against a live server, at least twice, then saw again in the suite.

**Skipped:** SIMCFG-02 (OPC DA needs Windows and a real PLC) and KIT-02 (`check_pack` checks the starter-kit spec, not a pack directory).
**Uncovered operation:** `POST /api/farms/{id}/export`, which returns 500 every time.

## Confirmed product findings

| ID | Severity | Finding |
|---|---|---|
| F-08 | high | `/ws/realtime` accepts a connection with no token, or with `?token=garbage`, under `WMOM_AUTH_ENFORCE=true` and streams all 14 turbines every 2 s. Frames include `activeFaults` with scenario id, name, severity and phase. |
| F-04 | high | `POST /api/config/simulation {"turbineCount":-1}` returns 500 and the live simulation stops. |
| F-07 | medium | Config endpoints do not range-check. They accept wind -5 and 1e9, `rated_power_kw` -1, `farms turbine_count` -3, `initialSeverity` 9 and `generate-bulk duration_hours` -1, all with 200. |
| F-01 | medium | `POST /api/farms/{id}/export` returns 500 on every call. |
| F-02 | medium | After generating a scenario, `/api/turbines/{id}/history` and `/api/export/history` return scenario-session rows mixed with live rows. |
| F-09 | medium | Re-selecting `simulation` after `view` or `scenario` freezes Modbus. |
| F-11 | medium | `/api/modbus/registers` addresses are off by one against what Modbus TCP serves. |
| F-03 | low | `generate-bulk` with `time_step=0` returns 500. |
| F-06 | low | Unknown turbines return 200 on some routes and 404 on others. |
| F-10 | low | `farm-trend?range=bogus` silently falls back to 5 minutes. |
| F-05 | low | `POST turbine-spec` returns before the spec is applied, so an immediate `GET` reads the old spec. |

### Repros and code locations

- **F-08** (`server/app.py` ~508–520, `websocket_realtime` does `ws.accept()` with no check):
  - `websockets.connect("ws://127.0.0.1:8201/ws/realtime")` connects and yields 14 turbines with `scadaTags` and `activeFaults`.
  - After injecting `bearing_wear` on WT004, the anonymous frame carried `{"scenario_id":"bearing_wear","name_zh":"發電機軸承磨損","severity":0.1005,"phase":"incipient",…}`.
  - `GET /api/turbines` with no token returns 401, and `/ws/replay` with no token is rejected.
- **F-04** (`SimulationConfig.turbineCount` has no `ge`, unlike `timeStep`; `config.py:236` → `data_broker.py:577` → `wind_field.py:374`, which raises `ValueError: negative dimensions`):
  - `POST /api/config/simulation {"turbineCount":-1}` (supervisor) returns 500.
  - `/api/health` then shows `sourceActive:false`, and the turbine timestamps stop advancing.
  - `POST /api/config/datasource {"mode":"simulation"}` also returns 500 afterwards, because the broker keeps `turbineCount=-1`.
  - `POST /api/source/select {"mode":"simulation"}` recovers it.
  - A valid change (14 to 4 turbines) works and returns 200.
- **F-07** (`set_turbine_spec` merges `spec_dict` unchecked, `farms.py:111`):
  - `turbine-spec {"rated_power_kw":-1}` returns 200 and reads back -1.
  - `{"rated_power_kw":"x"}` returns 200 and then logs `[Simulator] Error: '>' not supported between 'str' and 'int'`. That is the worst case of the group.
  - Smaller cases: `{"profile":"nope"}` is accepted by both wind and grid, `time-scale {}` resets the scale to 1.0, and `curtail -5` returns 200 with `curtailment_kw:null`.
  - `time-scale` and `timeStep` do validate, so the gap is selective.
- **F-01** (`farms.py:262`, `storage.query_history(limit=500000)`, but `turbine_id` is required at `storage.py:1335`):
  - `POST /api/farms/default_z72_2mw/export {}` returns 500, and `ft_farm_b` does too.
  - The log shows `TypeError: …missing 1 required positional argument: 'turbine_id'`.
  - An unknown farm correctly returns 404.
  - The unhandled exception makes uvicorn close the keep-alive connection, so the next request on that connection gets `ConnectionResetError`.
- **F-02** (`get_history_events` excludes scenario sessions, whose comment says they would otherwise mix into the live timeline; `get_history`/`query_history` at `data_broker.py:1431` and `storage.py:1335` does not):
  - After `generate-bulk {"duration_hours":1,"time_step":10}` (scenario 11), `GET /api/turbines/WT002/history?limit=10000` shows session counts `{11:360, 1:244,…}`.
  - The newest row is the scenario's timestamp (12:02), ahead of live's 11:37.
  - `/api/export/history` is the same, and re-selecting `simulation` does not remove the scenario rows.
  - Events are correctly isolated.
- **F-09:**
  - `POST /api/source/select {"mode":"view"}` then `{"mode":"simulation"}`, or `view` → `scenario` → `simulation`.
  - `/api/modbus/status` still says `running:true`, but unit 3 registers 200–299 are identical 5 s apart while REST keeps changing.
  - The log shows `Failed to start server [Errno 98] … address already in use`.
  - `app.py:357` stops Modbus and `:371` restarts it without the old port being released. `_running` is set at construction, so the status stays true even though the bind failed.
- **F-11** (`modbus_server.py`: `ModbusSequentialDataBlock(0,…)` with `setValues(addr)`, pymodbus default `zero_mode=False`):
  - Published `WTUR_TurSt@224`, `WROT_RotSpd@228`, `WMET_WSpeedNac@248`; REST for WT002 gave 6, 22.52 and 12.58.
  - Reading holding registers (function code 3) at 224 returned 0, at 228 returned 0, at 248 returned 147.
  - Reading at 223, 227 and 247 returned 6, 2246 and 139, which match.
- **F-03:** `generate-bulk {"duration_hours":1,"time_step":0}` returns 500 (`engine.py:730`, ZeroDivisionError). `duration_hours` ≤ 0 returns 200 with `scenario_id:null`.
- **F-06:**
  - `GET /api/turbines/WT999/history`, `GET /api/export/history?turbine_id=WT999`, `faults/inject` and `faults/clear` on WT999 all return 200.
  - `/api/turbines/WT999`, `/trend`, `/control/…` and `command` return 404.
  - `history?start=garbage` returns 200 with empty data, and `end=garbage` is ignored.
- **F-10:** `routers/turbines.py:72` uses `range_map.get(time_range, 300)`, and the response echoes `range:"bogus"`.
- **F-05:** `POST {"preset":"vestas_v90_3mw"}` returns `spec.gear_ratio=104.5`, but an immediate `GET` reads 1.0 and 2000 kW. It reads 104.5 and 3000 kW after about 0.5 s. This happened in all four back-and-forth switches. CLAUDE.md documents that the Live loop applies the spec on its next step, so this is a read-after-write inconsistency, not a functional bug.

Environment note: with `modules/monitoring/wind_farm_data.db` present in the repo, a fresh data dir would boot a farm called `legacy`. `seed_registry()` works around it and I kept it.

## Candidates

- (a) confirmed (F-08).
- (b) confirmed (F-11).
- (c) confirmed (F-02).
- (d) confirmed but narrower than stated: re-selecting `simulation` from `simulation` does not freeze Modbus. Only the `view` or `scenario` → `simulation` path does.
- (e) confirmed, with different causes than assumed:
  - The `POST /api/config/simulation` 500 only happens for invalid `turbineCount`; a valid 14 to 4 change works.
  - The farm-export 500 is a plain `TypeError`.
  - The reset connections are a side effect of uvicorn closing the connection after an unhandled exception.
- (f) refuted. Presets apply, with a sub-second lag described in F-05. The original SPEC-01 read back immediately and also mistook the old vestas value for the Z72 one.

## Tests changed (all were test-script defects)

- FAULT-01: trip level is `T1`/`T2`, not `T`.
- STORE-01: the first row after boot may sit mid-slot. The writer stores the first reading of each 10 s slot, so I allow that one row and require the rest on the grid.
- SCN-05: the pack's `ground_truth.json` adds `pack_id` and uses `Z` timestamps by design (`ground_truth_for_pack`). I compare after normalising.
- RPL-03: the ack field is `ref`, not `id`, per contract §12. The predictions file is JSONL, and my parser mistook a single-line file for 9 entries.
- SCN-07: the compare response field is `scenarioId`.
- SPEC-01: poll the spec until it reflects the change, instead of reading immediately.
- SIMCFG-01, FARM-05, SEC-04: handle connection resets (retry once on a fresh connection) and fail with the real reason. SIMCFG-01 now runs the datasource check before the `-1` call, then recovers via `source/select`.
- TURB-04: expected-text corrected to match what it asserts (no 5xx).
- `lib.py`: `GET` retries once on a stale keep-alive connection.
- `report.py`: no longer imports the nonexistent `findings` module.

## Added

- `m4_security.py` (SEC-01 to SEC-06):
  - **SEC-01:** no token or a garbage token returns 401 on all 84 non-health operations. Passes.
  - **SEC-02:** 33 supervisor-only routes return 403 for an employee. Passes.
  - **SEC-03:** the 5 admin-only routes return 403 for a supervisor. Passes.
  - **SEC-04 to SEC-06:** invalid bodies, unknown ids and out-of-range values. These fail on F-03, F-06 and F-07.
- `m5_restart.py` (RESTART-01): SIGTERM exits -15 in 0.3 s. After restart on the same data dir:
  - the active farm and farm list are unchanged, and the log shows the checkpoint restore;
  - the sim clock continues;
  - live history shows no duplicates, and 10 s spacing apart from the restart itself (one or two shifted rows);
  - login still works.

  It passes, so I kept it in `MODULES`.

## Left undone

- `findings.md` not saved (see top).
- OPC UA live-simulation mode is untested; it needs `WMOM_OPCUA_ENABLE` and a separate server start.
- I did not activate the farm created with `turbine_count=-3`; I expect the same crash as F-04 but did not run it.

## Verified by running versus inferred

- Everything in the finding table was reproduced by running requests, plus the suite.
- The causes (which line, why pymodbus shifts the address, why the Modbus status stays true) are read from the source and consistent with the observed behaviour. I did not instrument them.