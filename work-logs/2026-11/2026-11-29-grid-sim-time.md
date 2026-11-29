# 2026-11-29 — 電網 recovery profile 的起點改用模擬時間（WMOM-20261126-04）

> Session 類型：實作
> 主導：Claude（劉老師：「好 這幾個 issue 一一進行」——-04、歷史回填 -02、葉片 1P WMOM-20261127-06，從最小的開始）
> 結果：done。沒有新的 DEC（照 WMOM-20261126-03 的做法）。

---

## 1. 問題

`simulator/grid_model.py` 的 `set_profile` / `set_override` 把 profile 起點設成 `utc_now()`（實際時間），recovery profile 用「模擬時間 − 起點」算斜坡：

- 帶 recovery profile 的批次不可重現：固定批次起點，實際時間差 30 秒資料就不同。
- 模擬時間比實際時間早 1 小時（批次起點釘在過去、Live 補跑中設定 profile）時，第一步算出 29.09 Hz / −7338 V；比實際時間晚（加速運轉過的 Live）時斜坡直接被跳過。

## 2. 改了什麼

- `simulator/grid_model.py`：不再匯入 `utc_now`。設定 profile / 手動覆寫時只寫 `_profile_start_pending`（**先**寫旗標、才改 profile 與覆寫值）；`get_frequency` / `get_voltage` 開頭經 `_profile_and_start`：先讀 profile、再用這一步的模擬時間定起點、最後讀起點——讀到新 profile 時一定也看得到它的待定旗標（設定在 API 執行緒、取值在 Live 執行緒，物件進狀態存檔所以不放鎖，和風況模型同一套）。誰先被呼叫都一樣（引擎先取頻率；風場事件的測試只取電壓）。
- **順帶評估 `FaultEngine.inject` 的 `started_at=utc_now()`**：只出現在管理端的故障清單（`get_fault_status`），不進讀值、事件、資料包；但批次注入的故障顯示的是實際時間，和情境的時間軸對不上。改法很小，一起改了：`inject(..., started_at=None)`，批次排程給排程的模擬時刻；沒給的（Live 的 API、故障產生器）由下一步的 `FaultEngine.step(at=sim_time)` 補上（還沒有一步時是 `null`）。故障引擎也不再匯入 `utc_now`。
- `simulator/engine.py`：`fault_engine.step(dt=..., at=sim_time)`；`generate_bulk` 的排程注入帶 `started_at=sim_time`。

## 3. 驗證

- `test_wind_setting_sim_time.py` 加 §5（11 項）：
  - 電網模型與故障引擎不匯入 `utc_now`。
  - 四種電網設定（recovery、手動覆寫、low_freq、recovery 後又回自動）在 5 個實際時間產生的批次逐位元相同；recovery 的批次第一步約 59 Hz、120 秒後回到 60 Hz（`WCNV_CnvGnFrq`）。
  - 實際時間比模擬時間晚 1 小時、早 1 小時、晚 300 天：斜坡都從 59 Hz / 3150 V 起、60 秒約 59.5 Hz、180 秒回到 60 Hz / 3500 V。
  - 只取電壓也用那一步的模擬時間定起點。
  - 設定 recovery 之後、下一步之前存檔：還原後接著跑逐位元相同，起點是下一步的時間。
  - 故障的注入時間：批次排程＝批次起點＋60 秒；沒給時間的由下一步補上、之後不變。
  - `_set_real_time` 的前提檢查改用以名稱匯入的 `utc_now`（電網模型不再有它）。
- `test_nuisance_events.py::test_frequency_event_keeps_the_voltage_recovery_ramp` 拿掉固定 `simulator.grid_model.utc_now` 的那一行，照樣通過。
- 兩檔 67 passed；相關的批次排程、亂數種子、風場事件、情境端點、UTC、續跑、故障測試另外跑（見 §4）。

## 4. 測試結果

- 批次排程、亂數種子（新舊子系統）、即時風場事件、情境端點、UTC 時間戳、Live 續跑、風況 / 電網模擬時間、干擾事件、故障相關（`test_fault*.py`）一起跑：591 passed。

## 5. 下次接手

- 接著做 WMOM-20261126-02（歷史回填）。
