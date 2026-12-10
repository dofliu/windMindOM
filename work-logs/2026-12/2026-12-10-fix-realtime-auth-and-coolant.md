# 2026-12-10 — 先修完整功能測試的兩個高的：`/ws/realtime` 的登入（-02）、冷卻故障修好後補冷卻水（-13）

- **Issue**：WMOM-20261210-02（done）、WMOM-20261210-13（done）；新開 WMOM-20261210-16
- **決定**：DEC-20261210-01（`/ws/realtime` 的 token 帶法與 `activeFaults` 給誰看）
- **分支**：`claude/awesome-ritchie-zfcb7t`
- **劉老師**：「先修 -02 和 -13」

## 1. -13：冷卻故障修好之後冷卻水沒有補回

### 1.1 原因

`converter_cooling_fault` 的物理是 O 型環漏水（`coolant_leak_lph += 12 × severity`）。`WaterCoolingLoop` 把液位扣到見底，
液位低於 70 % 泵就空蝕（流量最低剩 5 %）。工單完工時 `OmLoop._finish` → `fault_engine.clear(turbine, scenario)` 只停止洩漏，
沒有人補水——`CoolingSystem.refill_coolant()` 寫好了但沒有人呼叫。流量留在 5 %，PLC 的 439（流量 < 0.75、只在發電時判定）
一發電就成立：機組重啟 5 秒就再跳，維修班再開單、再完工、再跳。

`/api/faults/clear` 帶機組時會 `model.reset()`（順便補了水），不帶機組（清全部）時不會；情境開頭的 `start_clean_scenario`
只重設有 PLC 殘留狀態的機組。三條路的行為不一樣。

### 1.2 其他故障會不會也留下累積的狀態

逐一檢查 24 個情境：每個在嚴重度 1、PLC 關掉的情況下跑 2 小時 → 拿掉故障（加上補回）→ 再跑 1 小時，和同一個種子的健康機組比讀值。
全部回到正常（冷卻水 100 %、狀態 6）。有差異的只有 `grid_voltage_sag`（`WCNV_ReactPwr`）與 `hydraulic_leak`（`WLOD_DelTwrSs`），
換三個種子、恢復 3 小時再比，差異的正負號隨種子亂跳——是亂數序列分岔的雜訊，電氣模型與載荷沒有留著偏移的狀態。
液壓洩漏、泵磨耗、去離子樹脂、結垢每一步都由故障重算（或不是故障驅動的），拿掉就沒了。**只有冷卻水位是累積的。**

### 1.3 做法

- `turbine_physics.REPAIR_RESTORES`：故障 → 修好時要補回的東西（`converter_cooling_fault` → `coolant`）。
- `TurbinePhysicsModel.restore_after_repair(scenario_ids)`：補回列出的東西，不抽亂數、不改其他狀態。
- `engine._run_one_step`：每台機組比對「上一步給機組的故障」與「這一步的故障」，拿掉的就呼叫 `restore_after_repair`。
  在 Live 執行緒、這一步的物理之前做——不論哪一條路清的故障（工單完工、`/api/faults/clear`、情境開頭清故障）都一樣，
  也不會和 API 執行緒搶著改機組。上一步的故障清單在機組上，跟著狀態存檔，存檔落在「清掉之後、下一步之前」也補得到。
- 「完工後同一個碼馬上又跳、這張工單什麼都沒修到時改提醒主管」沒有做：根因修掉後不再發生，要的話另開。

### 1.4 測試與驗證

- `test_om_loop.py::test_a_repaired_coolant_leak_refills_the_loop_and_does_not_trip_again`：注入、液位設 15 %、等到 439 →
  工單開工 → 完工 → 回到發電、之後 15 分鐘沒有任何跳機、冷卻水 100 %、仍只有一張工單。修正前失敗（900 秒內回不到發電）。
- `test_repair_restores.py`（31 個）：`REPAIR_RESTORES` 的鍵都是真的情境；**每個情境**的 `coolant_leak_lph > 0` ⇔ 列在
  `REPAIR_RESTORES` 補冷卻水（新增會漏液的故障沒列會擋）；補水不動任何亂數（五個 RNG 的狀態比對）；不會消耗東西的故障不補；
  引擎的三條清除路徑、只清掉軸承磨耗時冷卻水不動、狀態存檔落在中間。拿掉 `engine.py` 的改動時 3 個引擎測試失敗。
- 端到端（`e2e_cooling.py`，用 `test_om_loop.Farm`：3 台、故障產生器只產生冷卻故障、維修班開著、4 個模擬天、5 秒一步，
  修正前的程式在另一個 worktree 跑同一份腳本，`retrip_after_finish` 的算法照 `harness/long_run/analyze.py`）：

| | 修正前 | 修正後 |
|---|---|---|
| 工單 | 39 | 14 |
| 完工但什麼都沒修到 | 25 | 0 |
| 完工後 2 分鐘內再跳（439 / 021） | 36 次 | 0 |
| 結束時的冷卻水 | 0 % / 0 % / 0 % | 100 % / 100 % / 0 %（WT003 那時有一個還沒修的新故障） |

## 2. -02：`/ws/realtime` 不用登入就連得上，訊息帶 `activeFaults`

### 2.1 token 怎麼帶：第一則訊息或標頭，不放網址

issue 建議照 `/ws/replay` 用 `?token=`。查了之後不這樣做：uvicorn（0.54）每接受一條 WebSocket 連線，就在 INFO 寫
`"WebSocket /ws/realtime?token=..." [accepted]`——登入的 token 會留在伺服器的 log 裡，前端每次重連再寫一次。實際的伺服器上確認過
（§2.4 的對照項）。回放 token 只能連一個回放、可以撤銷；登入的 token 能打所有 API，不能比照。

改成：連上之後的第一則訊息 `{"type": "auth", "token": "<JWT>"}`（瀏覽器的 WebSocket 不能設標頭），或 `Authorization: Bearer`
標頭（其他程式，有標頭就不等）。等第一則訊息最多 5 秒。

### 2.2 做法

- 新模組 `modules/monitoring/server/realtime_access.py`：
  - `authenticate(ws)`：不強制登入 → 什麼都看得到、不等訊息；強制登入 → 標頭或第一則訊息 → `viewer_from_token`。
  - `viewer_from_token`：規則同 `get_current_actor`——沒有 token 時開發模式用開發用的身分，否則拒絕；token 無效 / 過期 / 角色無法解析
    一律拒絕（開發模式也一樣）。記下 token 的 `exp`。
  - `reject`：送 `{"type": "error", "code": 4401, "message": ...}` 再以 4401 關閉（和 `/ws/replay` 一樣的樣子）。
  - `RealtimeHub`（取代 `ws_clients: List[WebSocket]`）：每條連線記自己看得到什麼；廣播時兩種版本（有 / 沒有 `activeFaults`）
    各序列化一次；token 到期的連線以 4401 關閉；走訪的是副本（送的時候會讓出事件迴圈）。
  - `FAULT_VIEW_ROLES`＝主管、管理員；`hide_active_faults` 給 REST 用。
- `app.py`：`websocket_realtime` 先 `authenticate`，通過才登記；接收迴圈改用 `ws.receive()`（二進位訊息不再讓 handler 丟例外）。
- REST：`GET /api/turbines`、`/api/turbines/{id}`、`/api/export/snapshot` 依 `resolve_actor_when_enforced` 遮 `activeFaults`；
  `GET /api/faults/active` 從「任何登入者」改成主管（和注入 / 清除一樣）。
- 前端：`useRealtimeData.ts` 連上之後有 token 送 auth 訊息、沒有送 `ping`（`realtimeHello`）；非陣列的訊息（error）不當讀值；
  被以 4401 關閉時呼叫 `authClient.handleUnauthorized`（清 token、導回登入，和 `authFetch` 的 401 共用），記下被拒時的 token、
  等它換了（重新登入）才再連——不會每 3 秒去撞一次；這段期間 REST 的備援輪詢也暫停（不然每 5 秒一次 401，使用者關掉的登入頁
  會一直彈回來——修正前沒有這個問題，是因為沒登入的 WebSocket 一直連著、輪詢不會跑）。故障模擬頁輪詢 `/api/faults/active`
  收到 403 當作沒有。
- 前端換了登入（審查找到的）：連線只在連上時送一次 token，主管登出、員工登入之後，舊的連線照舊用主管的權限收 `activeFaults`
  （直到主管的 token 到期才被伺服器關掉）；另外舊連線晚到的 4401 會把剛登入的新 token 清掉。改成：
  - `authClient.onAuthTokenChange`：登入、登出、登入失效、別的分頁換了登入（`storage` 事件）都通知，值沒變不通知；
    一個訂閱者出錯不影響登入。
  - `useRealtimeData`：token 一變就關掉舊的連線（先解除 handler）、馬上用新的 token 重連，畫面上的 `activeFaults` 先拿掉
    （看得到的話新連線的下一批讀值會帶回來）；已經換掉的連線晚到的事件一律不管；4401 只在「這條連線用的就是現在的 token」
    時才處理——帶了 token 被拒才清 token、彈登入頁，沒帶 token（剛按了登出）就安靜地等登入；換了登入之前送出的 REST 讀值不用。

### 2.3 測試

- `test_realtime_access.py`（36 個）：強制登入時不帶 token（送 `ping`）、什麼都不送（逾時）、7 種壞的 auth 訊息、別的密鑰簽的、
  過期的、開發模式帶無效 token → 都是 error＋4401、沒有登記；開發模式不帶 token 用開發用的身分；員工 / 組長 / 財務收到的
  `activeFaults` 是 null、主管 / 管理員有；同時兩條連線各收各的；登記後再送主管的 token 不會升級；token 到期以 4401 關閉；
  斷線拿掉登記；不強制登入照舊；網址帶 token 不算數；REST 三個端點依角色遮、`/api/faults/active` 的角色矩陣。
  Starlette 的測試連線收訊息沒有逾時，測試用 `anyio.fail_after` 包起來，回歸時是失敗而不是卡住。
- 變異：把 `authenticate` 換成一律放行 → 19 個失敗；遮蔽拿掉 → 5 個；到期檢查拿掉 → 1 個。
- 前端：`useRealtimeData.test.ts` 14 個（送 token、網址沒有 token、未登入送 ping、error 訊息不當讀值、4401 → 清 token＋導回登入、
  重新登入前不重連也不輪詢 REST、其他關閉碼照舊重連、`realtimeHello`；換人登入 → 舊連線關掉、新 token 重連、`activeFaults` 先拿掉；
  登出被拒不彈登入頁；換掉的連線晚到的讀值 / 4401 不管；token 沒通知就換掉時舊 token 的 4401 不清新的；別的分頁換了登入；
  換了登入之前送出的 REST 讀值不用；卸載後不再訂閱）、`authClient.test.ts` 6 個（`handleUnauthorized`、`onAuthTokenChange` 5 個）、
  `FaultInjectionPanel.test.tsx` 1 個（403）。這個測試檔原本沒有在測試之間卸載 hook（vitest 不開 globals，RTL 不會自己 cleanup），
  掛著的 hook 會跟著下一個測試的 token 變更重連，三個 describe 的 `afterEach` 都補了 `cleanup()`。
- 前端變異：拿掉 token listener → 5 個失敗；拿掉「換掉的連線不管」/「這條連線的 token 才處理 4401」/ REST 的 token 比對 /
  「沒帶 token 不彈登入頁」/ 拿掉 `activeFaults` → 各 1 個。

### 2.4 實際的伺服器

`python run.py`（`WMOM_AUTH_ENFORCE=true`、`WMOM_DEV_MODE=false`），即時模擬＋注入 `bearing_wear`，用 `websockets` 連：16 項全部通過——
不帶 token、網址帶 token、亂寫的 token、什麼都不送（5.0 秒）都是 4401；員工收到 14 台、`activeFaults` 全是 null、訊息裡沒有情境名稱；
主管（標頭）看得到 WT001 的故障；REST 員工 null / 主管有、`/api/faults/active` 員工 403、不帶 token 401；log 裡沒有員工與主管的 token，
**對照：放在網址的 admin token 出現在 log 裡**。

### 2.5 審查

`code-reviewer` 審了整個 diff：-13 沒有找到問題；-02 找到兩個前端的問題——換了登入之後舊的連線照舊用上一個人的權限、
舊連線晚到的 4401 會清掉新的 token——都修了（§2.2 最後一項）。

修完之後在真的瀏覽器上再走一次（`ws_browser_check.js`，Playwright；強制登入的伺服器提供建置好的前端、開機就跑即時模擬、
WT001 注入 `bearing_wear`；用 `tools/manage_users.py` 建一個主管、一個員工）：14 項全部通過。瀏覽器開的四條連線：
沒登入送 `ping` → 4401（沒有讀值）；主管登入 → 馬上重連、送主管的 token → 收到 WT001 的 `activeFaults`，機組細節頁有
「即時告警 Generator Bearing Wear」；按登出 → 主管的連線 80 ms 內關掉、畫面上的故障橫幅不見、重連送 `ping` → 4401；
員工登入 → 馬上重連、送員工的 token → 收到 5 批讀值、都沒有 `activeFaults`，細節頁沒有橫幅，REST 也沒有；
伺服器 log 裡 4 條連線的網址都沒有 token。

### 2.6 沒有做的（另開 WMOM-20261210-16）

帳號內其他看得到故障情境的地方：`/api/turbines/{id}/history` 的 `events` 與 `/api/export/events` 帶「Fault injected: <情境>」等事件
（沒過 `is_observable_event`）、`scadaTags` 帶模擬器內部量、測試計畫清單。外部 RAG 助理只用 API 金鑰、碰不到；問題在「現場工程師」
這個角色。要先定政策（機組詳情頁的疲勞 / 剩餘壽命也要一起決定給誰看），不在這次的範圍。

## 3. 文件

- `docs/product/decision_log.md`：DEC-20261210-01。
- `CLAUDE.md` §10：即時資料的登入守則、修好時補回守則；下次工作。
- `docs/deploy/long_term_deployment.md` §7 驗收清單：第 4 項「不登入連 `/ws/realtime` → 關閉碼 4401」（瀏覽器 Console 一行）。
- `docs/API_GUIDE.md`：WebSocket 的登入方式、`activeFaults` 只給主管。
- `ISSUES.md`、`STATUS.yaml`：-02 / -13 done、-16 open；open 17 / in_progress 2 / deferred 2 / done 198 = 219。

## 4. 全部測試

- 後端（CI 的同一行指令）：3033 passed / 13 skipped / 1 xfailed（20 分 37 秒；完整功能測試時 2965，加 68 個：
  `test_realtime_access.py` 36、`test_repair_restores.py` 31、`test_om_loop.py` 1）。
- 前端：`tsc --noEmit` 0、vitest 74 個檔 1593 passed（完整功能測試時 1572，加 21 個）、`vite build` OK。
- `ruff --select F`：改到的檔只有原本就有的兩個（`turbine_physics.py` 的 F841 兩處、`routers/turbines.py` 沒用到的 `iso_utc`）。

## 5. 下次怎麼接手

1. 中的 7 個：`-03` ～ `-09`（`farm_id` 不檢查、停用帳號的舊 token、正式模式前端的模擬身分、設定類端點不檢查輸入、風場匯出 500、
   歷史查詢混進情境讀值、Modbus）。`-04`（停用帳號的舊 token）也影響 `/ws/realtime`：連線的檢視範圍在連上時就定了，停用帳號不會斷線。
2. `-16`：先和劉老師定「答案給哪些角色看」，再逐條收。
3. 下一次長跑用 `harness/long_run/analyze.py` 的 `retrip_after_finish` 再確認一次 -13（這次是 3 台 × 4 天的端到端）。
