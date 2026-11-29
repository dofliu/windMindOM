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

- `test_history_backfill.py` 12 項：
  - 模擬器：要停著才能開始、起點不往回；一步不漏地補到現在、之後照常即時；一般補跑超過上限會跳、回填不跳（也不看時間倍率）；回填狀態跟著存檔。
  - broker：新風場回填依時間順序每 10 秒一筆；已有讀值到現在的風場不回填；還原了存檔不回填；**回填中強制關閉再重啟：接著補、重跑段不重寫**（把放寬的上限拿掉時這項會失敗，確認過）；實測風況在第一步前套用、事件記在起點。
  - 保留期的判斷；端點只給主管、天數範圍、OPC 時 409、沒有序列 404；回填中設時間倍率 409。
- `test_scenario_endpoints.py`：批次期間擋下的清單加 `POST /api/operations/backfill`。
- 前端：營運頁 20 項（加 2 項：進度顯示、確認後才送 / 沒有回填的原因），`tsc` 無錯。
- 端對端（真的 app、暫存資料夾、14 台、運維閉環＋維修班＋高發生率的故障產生器，回填 6 小時）：見 §6。

## 6. 端對端結果

（待補）

## 7. 下次接手

- 工單的時間仍是實際時間：回填期間開的工單都標在回填的那幾個小時（WMOM-20261129-01）。
- 接著做 WMOM-20261127-06（葉片 1P 和自己的基準比）：要 8 天以上的歷史——可以用回填產生（14 台約 2.7 小時），含注入結冰 / 變槳不平衡。
