# 2026-11-29 — 歷史回填：先補出一段歷史，再接著即時運轉（WMOM-20261126-02）

> Session 類型：實作
> 主導：Claude（劉老師：「好 這幾個 issue 一一進行」，第二項）
> 結果：done，DEC-20261129-02。新開 WMOM-20261129-01（工單時間用風場時鐘）。

---

## 1. 問題

新風場啟動時只有當下的資料，準備卡與外部助理要看的 7 到 30 天歷史要等風場跑那麼久才有。issue 列的問題：回填的列怎麼進每日歸檔、回填結束時的風場狀態怎麼接到 Live、回填期間的事件 / 工單 / 故障紀錄怎麼產生、`live_epoch` 與游標的順序。

## 2. 研究（Explore subagent ＋ 自己量）

- Live 迴圈本來就會「落後就全速補跑」（程序暫停、批次之後、重啟還原之後），只是落後超過 `MAX_CATCH_UP_S`（6 小時）就把時鐘跳到現在。
- Live 每步 1 秒；批次是 10 秒輸出、5 秒子步。**風況模型的天氣狀態是每次取值走一步**（`self._weather.step(1.0)`、中尺度狀態每次衰減），不是每模擬秒——步長變大，天氣的變化就跟著變慢。所以回填不能為了快而加大步長。
- 量：14 台只跑引擎每實際秒 74 個模擬秒（13.6 ms / 步）。

## 3. 設計（DEC-20261129-02）

回填走 Live 迴圈本身：時鐘設在過去、全速補到現在。讀值、事件、工單、故障紀錄、準備卡、可用率、收支都走即時運轉原本的路、依時間順序寫進去，歸檔（每天過完就歸檔）、`live_epoch`（同一段）、依寫入順序的游標都不必另外處理。

## 4. 改了什麼

- `simulator/engine.py`：`BackfillState`（起點、追上的時刻）、`begin_backfill(start)`、`backfilling`；`_loop` 在回填中落後多少都補、不看時間倍率，追上現在就結束並要求存檔；`backfill` 加進 `_CHECKPOINT_FIELDS`。
- `server/data_broker.py`：
  - `start` / `switch_mode` / `_start_simulator` 多 `backfill_days`、`measured_wind`。
  - `_begin_backfill`：只在風場從頭開始時；起點＝max(現在 − 天數, 最後一筆 Live 讀值＋10 秒, `archived_through`, `hot_from`, 模擬時鐘)，對齊 10 秒時段；離現在不到一個寫入間隔就不回填；原因寫在 `backfill_note`。
  - `backfill_status`：起點、追上的時刻、模擬時鐘、還差幾秒、每實際秒補幾秒（這次啟動後的平均）、估計還要多久。
  - 還原存檔時回填中的重跑段上限放寬到 `MAX_CATCH_UP_S`。
  - 保留期資料時鐘每往前一天也跑一次（`_retention_due`；`RETENTION_DATA_STEP`）。
  - 起跑前套用實測風況（`measured_wind`），事件記在回填的起點。
- `server/app.py`：`activate_simulation(..., backfill_days, measured_wind)`；`WMOM_BACKFILL_DAYS`。
- `server/routers/operations.py`：`GET/POST /api/operations/backfill`（永遠強制的主管、POST 掛 `reject_during_batch`；`wind_series_id` / `alignment`）。
- `server/routers/config.py`：回填中設時間倍率回 409。
- 前端：`BackfillCard.tsx`（營運頁「自動運轉」：進度、回填幾天、確認後「風場從頭開始並回填」）、`operationsService.ts`。

## 5. 驗證

- `test_history_backfill.py` 12 項（審查後 14 項，見 §7）：
  - 模擬器：要停著才能開始、起點不往回；一步不漏地補到現在、之後照常即時；一般補跑超過上限會跳、回填不跳（也不看時間倍率）；回填狀態跟著存檔。
  - broker：新風場回填依時間順序每 10 秒一筆；已有讀值到現在的風場不回填；還原了存檔不回填；**回填中強制關閉再重啟：接著補、重跑段不重寫**（把放寬的上限拿掉時這項會失敗，確認過）；實測風況在第一步前套用、事件記在起點。
  - 保留期的判斷；端點只給主管、天數範圍、OPC 時 409、沒有序列 404；回填中設時間倍率 409。
- `test_scenario_endpoints.py`：批次期間擋下的清單加 `POST /api/operations/backfill`。
- 前端：營運頁 20 項（加 2 項：進度顯示、確認後才送 / 沒有回填的原因；審查後 21 項），`tsc` 無錯。
- 端對端（真的 app、暫存資料夾、14 台、運維閉環＋維修班＋高發生率的故障產生器，回填 6 小時）：見 §6。

## 6. 端對端結果

真的 app（`server.app`，`FARM_DATA_DIR` 指到暫存資料夾）、14 台、運維閉環＋維修班＋故障產生器（平均 0.3 天一個），`activate_simulation(fresh=True, backfill_days=0.25)`：

- 6 小時補了 331 秒（每實際秒約 65 個模擬秒，含寫入、事件、運維閉環；只跑引擎是 74）。
- WT001 讀值 2195 筆，從起點後 1 秒起每 10 秒一筆，沒有缺口、沒有重複；追上之後接著即時寫。
- 事件 152 筆（`plc` 17、`simulator`、`workflow`），PLC 事件的時間都在回填的時段裡。
- 故障紀錄 12 筆（產生器）、工單 4 張（維修班接手：草稿 / 施工中）、準備卡 4 張（截止點都在回填的時段裡）、運轉狀態紀錄 98 列。
- 保留期在回填中跑過一次（`archived_through`＝當天 0 點、`hot_from`＝當時的資料時鐘 − 3 天），沒有出錯。

## 7. Code review（code-reviewer subagent）與處理

- **必修**：機組規格在 Live 迴圈起跑後才套（`activate_simulation` 在 `switch_mode` 之後 `update_spec`）——即時運轉時只差一步，回填一起跑就是全速，前面幾分鐘的歷史會用預設規格，PLC 也會在 Live 執行緒跑到一半時被重建 → 規格傳進 broker（`turbine_spec`），建好模擬器、還原存檔之後、起跑之前套上；測試在 `start` 被呼叫的當下檢查規格。
- **該修**：
  - `WMOM_BACKFILL_DAYS` 沒有上限 → 超過原始讀值的保留天數時改成保留天數（`backfill_max_days`，端點也用它）。
  - 保留期的「資料時鐘每往前一天」只有 maintenance 醒來時才看，平常 5 分鐘一次＝全速時約 6 個模擬天 → 回填中每 30 實際秒醒一次（`BACKFILL_MAINTENANCE_S`）。
  - 前端：`active` 原本是「正在補而且迴圈在跑」，批次暫停即時模擬時會變 false、輪詢就停了、按鈕又能按 → 狀態分成 `active`（還沒補完）與 `running`（迴圈正在補），前端依 `active` 輪詢、暫停時寫「暫停中」；問到一次成功就清掉之前的錯誤。
  - 前端沒寫最多幾天 → 狀態帶 `max_days`，欄位提示「最多 N 天」。
  - `_CHECKPOINT_FIELDS` 加了欄位 → `CHECKPOINT_VERSION` 升 2。
- **小地方**：要回填卻沒有回填時實測風況也套用了 → 不套用，原因寫出來（加測試）；`_loop` 多餘的 None 檢查加註解（給型別檢查）。
- 修完：`test_history_backfill.py` 14 項；前端營運頁 21 項、`tsc` 無錯；完整 backend 見 §8。

## 8. 完整測試

- 完整 backend（審查修正後）：2725 passed / 7 skipped / 1 xfailed / 1 failed——`test_live_clock.py` 的 spy 包住 `_start_simulator` 時寫死參數，不接受新的 `backfill_days` 等選項；spy 改成照傳其他參數（檢查的事不變），該檔 14 passed。

## 9. 下次接手

- 工單的時間仍是實際時間：回填期間開的工單都標在回填的那幾個小時（WMOM-20261129-01）。
- 接著做 WMOM-20261127-06（葉片 1P 和自己的基準比）：要 8 天以上的歷史——可以用回填產生（14 台約 3 小時），含注入結冰 / 變槳不平衡。
