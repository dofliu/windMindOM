# 2026-12-06 — 疲勞警報時間軸（WMOM-20260505-25）

- **Issue**：WMOM-20260505-25（done）
- **分支**：`claude/awesome-ritchie-zfcb7t`

## 1. 做了什麼

母 issue 的 Part A / B / C 之前都做了，剩「RUL 觸發時間軸」。這次補上。

- **後端**
  - `Storage.query_events(..., event_type=)`、`DataBroker.get_history_events(..., event_type=)`：篩選在 SQL 裡，`limit` 算的是篩過的筆數。
  - `GET /api/turbines/{id}/fatigue-alarms?limit=20`（`routers/turbines.py`，任何登入者）：這台機組的疲勞警報等級變化，新的在前。每筆：時間、部位（`tower` / `blade`）、前後等級、當時的 RUL（沒有估計值是 null）。資料來自既有的 `event_type="fatigue"` 歷史事件，沒有新的寫入。
  - 沒有用既有的 `/history`：它同時回讀值，而且事件不分種類，疲勞事件會被別的事件擠出 `limit`。
- **前端**（`TurbineDetail.tsx`「載荷 / 疲勞」分頁）
  - `FatigueAlarmTimeline`：一列一筆——時間（風場時鐘，UTC）、「塔架 注意 → 警告」、當時的 RUL。
  - 沒有紀錄、讀取中、讀不到各有說明。
  - 目前的塔架 / 葉片等級一變就重讀。
  - 情境掛載中不讀（畫面是情境的資料，歷史事件是即時風場的），顯示說明。

## 2. 測試

- 後端 `tests/test_fatigue_alarm_history.py` 4 個：種類篩選先於 `limit`、轉成等級變化、payload 不完整的略過、端點。
- 前端 `TurbineDetail.test.tsx` 加 6 個：列出與順序、沒有紀錄、讀取失敗、等級變了重讀、情境掛載中不讀、英文。全部 1565 個通過，`tsc --noEmit` 沒有錯。

## 3. 沒做的

- 各頻帶的 A–D 區門檻曲線、crest / kurtosis 趨勢：後端只對外給 1P 的門檻，其餘在 `vibration_spectral.py` 內部。要做得先把門檻放進 SCADA tag，需要時另開 issue。
- 畫面沒有在瀏覽器裡人工看過；疲勞警報要累積很久才會升級，沒有實際跑到等級變化——時間軸用假的事件測。
- 疲勞警報是模擬器內部量（`WLOD_Alm*` 在 `MODEL_INTERNAL_TAGS`）：這個端點只給管理端，不要接進對外 API 或準備卡。
