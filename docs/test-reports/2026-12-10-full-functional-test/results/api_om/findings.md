# windMindOM 功能測試 B 部分（O&M / 管理端）— 發現事項

- 產生時間：2026-12-10T12:12:09+00:00（`python run_all.py` 自動產生，每次重跑都會覆寫）
- 這次執行：96 個案例——pass 90、fail 6、blocked 0、skipped 0；1496 個 HTTP 請求、26 次 CLI；耗時 749 秒
- 端點涵蓋：93/94（成功路徑；清單在 `coverage.json`）

## 一、疑似缺陷與文件 / 行為不一致

### F1（嚴重度：中 / medium）帶不存在的 farm_id 呼叫 workflow / cost 端點回 500（應該是 404）

**重現方式**

以任何登入身分：

```
GET /api/workflow/work-orders?farm_id=no-such-farm        → 500 Internal Server Error
GET /api/workflow/inventory?farm_id=no-such-farm          → 500
GET /api/cost/ledger?farm_id=no-such-farm                 → 500
POST /api/workflow/work-orders {"farm_id":"no-such-farm",...} → 500
POST /api/reporting/monthly?farm_id=no-such-farm&year=2026&month=12&format=json → 500
```
手動各打兩次以上都一樣；受影響：workflow 的 work-orders / inventory / material-requests / warehouses / day-work-forms / inspection-schedules（清單與單筆）、cost 的 ledger 與 ledger/summary、reporting 的 monthly。server.log 的 traceback 是 `sqlite3.OperationalError: unable to open database file`（例：modules/cost/routers/cost_ledger_router.py:72 → cost_ledger_repository.py:64 `_get_engine(db_path)`；modules/workflow/routers/work_order_router.py:129 → work_order_repository.py:182）。

**預期（依據）**

`shared/farm_registry_provider.py` 的 `resolve_farm_db_path` 註解寫「找不到 farm → 404」。但它依賴 `FarmRegistry.get_farm_db_path`（modules/monitoring/server/farm_registry.py:355），那個方法永遠回 `farms/<farm_id>/wind_farm.db` 這個 Path、不檢查風場存不存在，所以 `db_path is None` 的 404 分支是死碼，不存在的風場一路走到開 SQLite 檔才炸成 500。operations 的準備卡端點對同樣的 farm_id 回 409，其他端點又各自不同，行為不一致。

**這次執行看到的**

N-05 列出 16 個回 500 的端點；Z-02 因此也失敗（整批有 5xx 與 Traceback）。

相關案例：N-05, Z-02

### F2（嚴重度：中 / medium）farm_id 沒有檢查，`farm_id=..` 會在風場資料夾外建出 SQLite 檔（路徑穿越）

**重現方式**

任何登入的角色（employee 也可以）：

```
GET /api/workflow/warehouses?farm_id=..   → 200 {"items":[]}
```
手動打兩次；FARM_DATA_DIR 底下憑空多出 `wind_farm.db`、`wind_farm.db-wal`、`wind_farm.db-shm`（`farms/../wind_farm.db`，並且在裡面建了 workflow 的資料表）。`farm_id=../farms/<真的風場>` 也回 200（讀到同一個 DB 檔、只是 farm_id 欄位對不上所以是空的）；`farm_id=a/b` 回 500。

**預期（依據）**

同上一項：`get_farm_db_path` 直接把 `farm_id` 接在路徑後面，沒有驗證是登錄過的風場、也沒擋 `..` / `/`。farm_id 應該只收登錄過的風場（否則 404）。目前能碰到的只有「在資料夾裡開 / 建 SQLite 檔」，沒有看到資料外洩，所以列中而不是高；但搭配不同的資料夾結構（例如其他風場的資料庫在上一層）會更危險。

**這次執行看到的**

N-06 的失敗訊息；測試結尾會把多出來的檔案刪掉。

相關案例：N-06

### F3（嚴重度：中 / medium）領料單送簽被拒（409 / 404）時，仍然留下一條待簽的簽核鏈（孤兒鏈）

**重現方式**

1. 建一張領料單並 `POST /api/workflow/material-requests/{id}/submit-for-approval`（200，awaiting_approval）。
2. 再送一次同樣的請求 → 409（`cannot transition from 'awaiting_approval'`）。
3. `GET /api/workflow/approvals/pending?farm_id=…&level=employee&subject_type=material_request` → 這張領料單出現 2 條鏈、每重送一次就多一條（手動重送 2 次：2 → 3 條）。
4. 對隨機的 UUID 送簽 → 404，待簽清單卻多了 `subject_id` 是那個不存在的 UUID 的項目。

**預期（依據）**

modules/workflow/routers/material_request_router.py:287-345：`submit_for_approval` 先 `create_chain_for_material_request`（約 310 行）才做狀態轉換（約 321 行），轉換失敗時沒有把剛建的鏈撤掉。程式註解說「這樣失敗就不會 leave inconsistent state」，但失敗的是第二步，留下的是孤兒鏈；簽核人的待簽清單會被塞進永遠對不上的項目。

**這次執行看到的**

W-06 本身（正常送簽與三階簽核）已改成只認回傳的 signoff_chain_id，通過；W-06b 專門檢查孤兒鏈。

相關案例：W-06b

### F4（嚴重度：低 / low）領料單的明細可以引用不存在的料件（201），sku / name 都是 null

**重現方式**

`POST /api/workflow/material-requests {"farm_id":…, "requester_id":<任意 UUID>, "items":[{"item_id":<隨機 UUID>, "estimated_qty":1, "stock_kind":"new"}]}` → 201，items[0] 的 sku / name / unit 都是 null（手動打 3 次都一樣）；也能 submit-for-approval（只會在出庫時才失敗）。`requester_id` 也直接收 body 的任意值（不核對登入者）。

**預期（依據）**

沒有文件規定。庫存的 `GET /inventory/{id}` 對不存在的料件回 404，領料單建立時卻不檢查，參照完整性在出庫才被擋（W-08 的「insufficient new stock」訊息）。

**這次執行看到的**

N-07；屬於低嚴重度的驗證缺口。

相關案例：N-07

### F5（嚴重度：低 / low）帳號停用之後，停用前發出的登入憑證仍然有效（預設 12 小時）

**重現方式**

`manage_users.py create tok-user …` → 登入拿 token → `manage_users.py deactivate tok-user` → 重新登入 401（符合預期），但舊 token `GET /api/auth/me` 與 `GET /api/workflow/work-orders` 仍回 200（手動 2 次）。

**預期（依據）**

tools/manage_users.py 的說明是「停用（不能登入…）」，`docs/deploy/long_term_deployment.md` 沒有談停用後的 token；modules/auth/tokens.py:96 預設 12 小時、JWT 無狀態，所以不是和文件矛盾，是設計上的限制。若停用是為了「馬上讓人進不來」，這是個缺口（要等 token 過期或換 `WMOM_JWT_SECRET`）。

**這次執行看到的**

T-01b；T-01 本身只驗證文件有寫的部分（停用後不能登入、恢復後又能登入）。

相關案例：T-01b

## 一之二、候選項目與測試修正的判定（不是缺陷的，在這裡說清楚）

- **(b) E-10 非 GET 方法回 404 不是 405——不是缺陷。** `docs/integration/external_api_v1.md` 只說「全部端點都是 `GET`」「這個 API 仍然只有 GET」，沒有指定 405。404 來自 `mount_frontend`（modules/monitoring/server/app.py）的刻意設計：`/api/`、`/ws/` 底下沒對到路由的請求一律回 JSON 404，連管理端的 `POST /api/auth/me` 也是 404。實際執行：44 個請求（11 個端點 × 4 種方法）全部被拒、沒有 2xx、資料沒變。測試改成「404 或 405 都算拒絕」，並記在觀察。
- **(c) E-11 掃到 `'broken wire'` 與 `'根因'`——誤報，不是外洩。** `broken wire` 是警報目錄對 242 的手冊原文（"The I/O module has sensed a broken wire"），`根因` 是準備卡固定的免責句「不判定根因」。測試改成真正會洩漏的東西：答案類的鍵名（scenario / root_cause / ground_truth / origin / severity / fault_id / cleared_by / key_signals…）、所有故障情境的 ID 與中英文名稱、風場名稱、風場事件種類、測試自己打的工單文字。改完掃 201 KB 的對外資料（事件、讀值、工單、7 張準備卡）沒有任何一項。
- **(d) C-03 `POST /api/cost/monte-carlo/empirical` 回 409——不是缺陷。** 對 `farm:no-such-farm` 回 409「這座風場沒有維修紀錄可以回饋（不是正在運轉的仿真風場）」，是 modules/cost/routers/cost_router.py:249 的刻意設計（這個端點的訊息涵蓋「風場不存在或沒有在運轉」）；測試先前預期 404 是錯的。對運轉中的風場 `farm:<id>` 回 200。同理 `POST /api/cost/forecast` 對不存在的風場是照設計落到 K13（200、`dataset_meta.is_fallback=true` 並附 warning；modules/cost/tests/test_cost_api.py:99 也這樣寫），C-01 改成驗證這個行為。
- **(e) A-01 / A-02 維修班沒結案 / 沒有警報工單——測試程式的問題，不是產品。** (1) A-00 在 PUT 設定的同一個請求之後馬上查定檢計畫的排程，但計畫在 OmLoop 的下一步才建排程，所以 A-00 失敗、後面的「注入故障」與「時間倍率 60」根本沒做（伺服器時間倍率還是 1、沒有 active 故障），A-01 / A-02 自然等不到；A-00 改成等排程建好。(2) 風場事件（rapid_wind_direction_change）一開，全場 14 台一起跳 223，維修班 2 組、每台機組一次一張工單，A-02 要看的 WT007 先被 223 的工單佔住，A-03 的產生器故障也排不到：風場事件改到 A-04 才開、結束就關。(3) A-02 改成只認注入故障會響的碼（423 / 440）。(4) 時間倍率 60 時這台機器實際只跑到約 17 倍（12 實際分鐘 ≈ 3.3 模擬小時），等待時間的設計要看模擬時間而不是倍率。
- **O-02 預設值——測試錯，不是缺陷。** 持續警報開單的預設是「開、4 小時」（decision_log DEC-20261202-06 明寫「既有的風場升級後預設就會開這種工單」），測試以前當成預設關。
- **L-03 / L-04 / L-11 / L-13（閉環）——測試程式的問題。** 測試在伺服器剛啟動約 1 分鐘就注入故障，這時沒有歷史、`signals.peers=0`，準備卡依文件 §3.10 只會給 `deviation=unknown` + `too_few_peers`，不會是 `high`。加了 S-03「暖機」（時間倍率 200 跑 100 模擬分鐘再調回 1）之後，`peers=13`、`deviation=high`、`key_signal_flagged=true`。同樣的原因讓 E-04 / E-07 在年輕的風場上失敗（第一筆讀值不在整點，文件 §5 有寫；10 分鐘窗還沒收齊）。
- **其他測試程式的修正**：E-05（管理端事件匯出的鍵是 `data` 不是 `events`）、E-06（警報目錄沒有 `manual_only` 欄位，A039 是 `event_id=A_039`；315 筆）、E-03（齒輪箱的 8 個佔位 tag 是 `…Gear…` / `GbxOil`，註明在 `note` 的 "no gearbox"）、U-02 與 F-01（金鑰回應的 `prefix` 也以 `wmk_` 開頭，被誤當成明文金鑰）、W-09（W-07 的退料另有一筆負的帳本分錄）、B-03（還原後的伺服器在寫第一批讀值前 `latest_reading_ts` 是 null，用備份當下的時間當截止點）、B-04 / F-02 / Z-01（uvicorn 優雅關閉完會重送 SIGTERM，exit code 是 -15；改成檢查 exit code 0 或 -15 並且紀錄有 `Application shutdown complete`）。
- **環境備註**：repo 的 `modules/monitoring/` 底下如果有 pytest 留下的 `wind_farm_data.db`，全新的資料夾第一次啟動會把它遷移成名為 `legacy` 的風場、而不是 `default_z72_2mw`（前一次的除錯執行就是這樣）。這次執行時那個檔案不存在，風場是 `default_z72_2mw`；測試一律從 `/api/farms` 的 `active_farm_id` 讀，沒有寫死。

## 二、失敗的案例（還沒有歸到上面任何一項的）

沒有。


## 三、blocked / skipped 的案例

沒有。

## 四、沒有涵蓋到的端點

- `POST /api/workflow/work-orders/{work_order_id}/approve`：沒有測到成功路徑，只測到錯誤 / 權限路徑（案例 W-04, W-10, R-02）

## 五、觀察（不算缺陷，但值得知道）

- E-10：對外 API 打 POST / PUT / PATCH / DELETE 得到的是 JSON 404 `{"detail":"Not Found"}`、不是 405（連 /api/auth/me 這種管理端端點也一樣）。原因是 `mount_frontend` 的設計：`/api/` 底下沒對到路由的請求一律回 JSON 404（modules/monitoring/server/app.py）；對外文件只說「全部端點都是 GET」、沒有指定 405，所以不算缺陷。
- N-02：`GET /api/workflow/inventory/{item_id}/adjustments` 對不存在的料件回 200 `{"items":[]}`，而同一個料件的 `GET /inventory/{item_id}` 是 404——文件沒規定，算不一致的小地方，不列缺陷。

## 六、哪些是實際執行驗證的、哪些是讀程式碼推論的

- **實際執行驗證**：`results.json` 裡 status=pass / fail 的每一個案例，都是對真的在跑的伺服器（`python run.py`、`WMOM_AUTH_ENFORCE=true`、`WMOM_DEV_MODE=false`）送請求、或真的執行 CLI 工具得到的結果。
- **讀程式碼得來的**：各端點允許的角色（角色矩陣的預期值）、簽核鏈的階數、維修班與定檢計畫的固定 ID、設定檢查的規則、`MODEL_INTERNAL_TAGS` 的清單、對外 API 的白名單欄位——這些是先讀 router / domain 的原始碼與 `docs/integration/external_api_v1.md`、`CLAUDE.md` 得到預期值，再由案例實際去打端點核對。
- **沒有驗證的**：知識模組的 Chroma 後端（這台機器用的是關鍵字基準）、回答文字的 Claude 評分（不在範圍內、也不可呼叫外部服務）、真實 OPC 資料來源下的行為、超過幾個模擬小時的長時間行為。

