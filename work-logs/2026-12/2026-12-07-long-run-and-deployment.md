# 2026-12-07 — 長期運轉的部署流程（WMOM-20261207-02）＋保護電驛合併後的長時間運轉測試（WMOM-20261207-01）

> Session 類型：文件＋修正＋測試
> 主導：Claude（劉老師：「好 做個長時間運轉測試。另外我如果要在另外一台電腦讓這套系統跑起來長期運轉，請跟我說詳細的部署流程」）
> 結果：部署流程寫好、照流程從頭部署驗過一次，修了照流程部署會碰到的 8 個問題（DEC-20261207-01）。長時間運轉測試跑完 72 模擬小時（§3）：資料在 5 次停機（含兩次容器重啟＝斷電）前後都連續，找到並修了兩個錯誤（重啟後換成空風場、事件快照不過期）。

---

## 1. 部署流程

文件 `docs/deploy/long_term_deployment.md`，範本 `deploys/`：

- 三種裝法：**A. Windows＋NSSM**（推薦，和開發環境一樣）、**B. Docker Compose**、**C. Linux systemd**（＋選用 nginx）。
- 一台電腦一個服務：後端用 `WMOM_FRONTEND_DIST` 直接提供建好的前端，瀏覽器、外部 RAG 助理都連 8100。
- 程式（`C:\windMindOM`）與資料（`C:\windMindOM-data`：風場 DB、每日歸檔、即時模擬存檔、帳號資料庫）分開放。
- 第一次設定（帳號、API 金鑰、營運頁、時間倍率保持 1）、驗收清單、日常維運、備份與還原 / 搬家、升級、常見問題、安全。
- `deploys/long_term.env.example` 的 JWT 金鑰與管理員密碼留空：忘了填就登入不了，不會帶著範例值上線。

## 2. 照流程部署時碰到、修掉的問題

| # | 問題 | 修法 |
|---|------|------|
| 1 | 前端 35 個檔案 `VITE_API_BASE \|\| 'http://localhost:8100'`：空字串（前端與後端同一個網址）被當成沒設、退回 localhost。Docker 的 nginx 前端（`ENV VITE_API_BASE=`）在別台電腦的瀏覽器上其實連不到後端 | 改 `??`；即時資料的 WebSocket 位址抽成 `realtimeWsUrl`（空字串＝同主機，https 用 wss）；`frontend/.env.production` 讓 `npm run build` 預設同網址 |
| 2 | Windows 上同網址要另裝 nginx | 後端 `WMOM_FRONTEND_DIST`（`mount_frontend`，掛在所有路由之後；`/api/`、`/ws/` 底下沒有的路徑回 JSON 404、WebSocket 直接關閉） |
| 3 | docker-compose 的帳號資料庫預設在容器的 `/app` 底下、不在 volume 裡，重建容器帳號與 API 金鑰就沒了；也沒有正式模式的設定 | 帳號資料庫放進 volume；正式模式的環境變數、`stop_grace_period: 60s`、`./backups` 掛載、healthcheck 的 `start_period` 60 秒；Dockerfile 帶 `tools/` |
| 4 | 沒有備份工具（即時運轉中的 SQLite 不能直接複製） | `tools/backup_data.py`：SQLite 一次複製的線上備份、每座風場先複製存檔再備 DB、歸檔日檔只複製新的、目的地不能在資料夾裡 |
| 5 | 沒有改密碼的畫面或端點：管理員忘記密碼只能刪掉帳號資料庫 | `tools/manage_users.py`（建、列、重設密碼、停用 / 恢復） |
| 6 | 在伺服器第一次有人登入之前先用工具建帳號，資料庫就不是空的，`.env` 的 admin 永遠不會被建立（實測 admin 登入 401） | 工具先照伺服器的規則建 admin（`users.bootstrap_admin_if_empty`） |
| 7 | 正式模式剛登入時側欄顯示「後端離線」最多 30 秒（健康檢查在登入前拿到 401，30 秒後才重查） | 登入狀態一變就重查 |
| 8 | 正式模式下歷史資料頁與事件比較頁的「匯出」用 `window.open` 開 API 網址，新分頁不帶登入憑證，拿到 401 | `services/download.ts` 的 `downloadWithAuth`（`authFetch` → Blob） |

另外 `tools/external_api_keys.py` 也讀 `.env`（和伺服器同一個帳號資料庫）。

### 2.1 驗證

- 在 scratchpad 複製一份 repo，`.env` 只照範本填（不設任何環境變數，從別的目錄啟動）：
  - 啟動：`前端網頁由後端提供`、`autostart: live simulation, fresh state`、14 台。
  - 先用工具建帳號 → 工具先建了 `.env` 的 admin → admin 與新帳號都能登入。
  - 發 API 金鑰 → `/api/ext/v1/status` 200、`other_endpoints_require_login: true`；不登入打主管端點 401。
  - 營運頁的開關照 `.env`：故障產生器、維修班、自動定檢開，風場事件關。
  - SIGINT 停止 → `resumed from checkpoint`。
  - 伺服器跑著時備份 → 5 個 DB `integrity_check` 都 ok → 換一個資料夾還原 → 續跑、登入、金鑰都正常。
  - Playwright：登入後側欄「後端正常」，API 與 WebSocket 都打同一個網址（`127.0.0.1:8197`）；歷史資料「匯出區間」下載到 `WT001_scada_history.csv`。
- 測試：前端 vitest 74 個檔 / 1572 個測試、`tsc` 0；後端 `tests/`＋`modules/auth`＋對外 API＋新增的測試 632 passed。
  - 新增：`test_frontend_mount.py`（4）、`test_backup_data_cli.py`（9；含「比一段大的 DB、寫入不停要 15 秒內備完」——改回分段複製時這個大小要 30 秒）、`test_manage_users_cli.py`（4）、`download.test.ts`（4）、`useRealtimeData` 的 `realtimeWsUrl`（3）；匯出的兩個測試改驗帶 Authorization 下載。
- **沒有實機驗證的**：Windows 的 NSSM、防火牆、`powercfg`、`schtasks` 指令（這裡沒有 Windows）；Docker（沒有 docker）。指令照官方語法寫，code review 核對過。

### 2.2 Code review（code-reviewer 子代理）

必修 3 個都修了：

1. `source.backup(target, pages=4096)` 分段複製：來源被別的連線寫入時下一段從頭來，每 10 秒寫入、約 2 GB 的風場 DB 永遠備不完 → `pages=-1`，加併發測試（mutation 驗過：改回分段時測試失敗）。
2. 存檔先複製、所有 DB 備完才換下一個：多座風場時存檔與 DB 的時間差可能超過還原容許的 120 秒，那段讀值會寫兩次 → 每座風場複製存檔後緊接著備它的 DB。
3. 文件 Linux 的 `useradd --create-home` 讓 `/opt/windMindOM` 不是空的，`git clone` 失敗 → `--no-create-home` ＋ `install -d`。

應修：SQLite URI 用 `Path.as_uri()`；帳號資料庫網址用 SQLAlchemy 的 `make_url` 解析；`/api/`、`/ws/` 底下沒有的路徑回 JSON 404（原本掛前端後 POST 會回 405）；文件加 `.env` 存成 UTF-8、compose `.env` 的 `$` 要寫 `$$`；`manage_users` 改用公開的 `bootstrap_admin_if_empty`；歸檔日檔的「已經備過」加看時間。留著沒做：掛前端之後 `/api/x/`（多一個結尾斜線）不再轉址——目前沒有任何路由或前端的呼叫用到，寫進 CLAUDE.md 部署守則（新增路由不要用結尾斜線）。

## 3. 長時間運轉測試（WMOM-20261207-01）

設定：正式部署的設定（`WMOM_DEV_MODE=false`、`WMOM_AUTH_ENFORCE=true`、`WMOM_LIVE_RESUME`、`WMOM_AUTOSTART_SOURCE=simulation`、`WMOM_RAW_HOT_DAYS=1`）、14 台 Z72、時間倍率 200；故障產生器平均 3 天一次、最慢 12 小時到最嚴重；維修班；自動定檢 2 天；持續警報開單；風場事件三種都開、頻率調高（讓電驛常常動作）。24 模擬小時 SIGTERM 重啟、48 模擬小時 SIGKILL 重啟、72 模擬小時倍率改 1 再跑 10 分鐘。旁邊用 API 金鑰模擬外部 RAG 助理每 5 秒輪詢事件、工單、準備卡，另一支每 30 秒記記憶體與 DB 大小。

前 13 模擬小時的中途分析：讀值每台都是 10 秒一筆（開頭對齊時段的一筆除外）、沒有重複或倒退；PLC 事件 105 筆、沒有重複；電驛：沒有在停機中的機組被跳機、事件以外沒有電網跳機、51 反時限的累積一直是 0；外部助理收到的東西沒有重複、沒有錯誤、沒有洩漏答案；log 沒有錯誤。

觀察到的兩件事：

- 每次電網擾動，所有跳機的機組都開故障維修工單、維修班到場「修」4 小時（機組其實 0.6 分鐘後就自己恢復發電），算進非計畫停機——這是 DEC-20261127-10 的既定設計（「派人去看了才知道沒事」），不改。
- WT010 在風速低於切入停機之後，約 1 分鐘內在 SHUTDOWN（1）與 STANDBY（2）之間換了 13 次狀態：1 → 2 只看「風速 ≥ 切入」、2 → 1 只看「風速 < 切入」，中間沒有遲滯。既有的行為，改了會動到低風速時的狀態讀值與事件——另開 **WMOM-20261207-03**。

### 3.1 24 小時正常重啟時找到的錯誤：重啟後換成另一座空風場（已修）

24 模擬小時送 SIGTERM：伺服器正常存檔、關閉（`Shutdown complete`；回傳碼 −15 是 uvicorn 正常關閉後把訊號再送給自己）。
重新啟動時 log 卻是 `Migrated legacy database to farm 'legacy'`、`Active farm: legacy (autostart: live simulation, fresh state)`：
原本的風場 `default_z72_2mw` 沒有接著跑，換成一座新的空風場。

原因：開機時 `FarmRegistry.migrate_legacy_db` 只要看到 `modules/monitoring/wind_farm_data.db`（寫死的預設位置）就把它搬成 `legacy`
風場、**還設成啟用中的風場**。這個檔是我在長跑期間、在同一個程式目錄跑測試時建的——`DataBroker` 一建立就開預設路徑的
`Storage`，測試沒設 `DB_PATH`。正式部署也會碰到：在部署的程式資料夾跑過測試、或跑了沒讀 `.env` 又會建 broker 的工具，下次重啟
服務，風場就換成空的（資料還在、只是不是啟用中的那座）。

修法：遷移只給還沒有風場登錄的舊版升級用——登錄裡已經有風場時不動那個檔、不換啟用中的風場，log 印一行「已經有風場，不遷移 …」
（`test_legacy_db_migration.py`，mutation 驗過）。部署文件常見問題加一列。

續跑：停掉測試程式與第 2 段伺服器（跑的是那座空風場，第 2 段的紀錄不算）、把空風場的資料夾移到旁邊、登錄改回原本的風場，故意在
預設位置放一個 DB，用修好的程式重啟：log 是「已經有風場，不遷移 …」、`Active farm: default_z72_2mw (autostart: live simulation,
resumed from checkpoint)`、時鐘 2026-12-08T06:34（24.06 h）——原本的風場從正常關閉時的存檔接著跑。外部助理在第 2 段的游標停在原本
風場的位置（空風場的事件 id 都比游標小、沒有工單），沒有收到空風場的東西。

### 3.2 兩次容器重啟（非預期的強制中斷）

測試途中執行環境的容器重啟了兩次（約 27.7 與 70.3 模擬小時），所有程序被直接砍掉、log 沒有關閉的紀錄。兩次都先做
`PRAGMA quick_check`（ok），再用同一份資料重新啟動：`resumed from checkpoint`，存檔比最後寫進的讀值早約 23 模擬分鐘，
這段重跑、去重。等於多做了兩次「斷電後重啟」。排定的 48 小時 SIGKILL 也照樣做了。

測試程式自己的問題（不是系統的）：三支輔助程式同時改同一個狀態檔、非原子寫入，監看程式讀到寫到一半的檔而退出——
改成先寫暫存檔再改名、讀不到時重試；外部助理的游標原本只在記憶體，改存在自己的檔案，從中斷前的游標接著收。

### 3.3 找到的第二個錯誤：事件快照的保留期看實際時間（已修）

70 模擬小時時風場 DB 1.7 GB（原始讀值設 1 天熱資料）。`turbine_snapshots` 有 19 萬列、和原始讀值（23 萬列）差不多：
`Storage.run_cleanup` 的快照保留期（7 天）從**實際時間**往回算，但快照的時間戳是風場時鐘。時間倍率大於 1、風場時鐘跑在
實際時間前面時快照永遠不過期；回填出來的（時間戳在過去）反過來一寫進來就被刪。1 分鐘彙整在 WMOM-20261126-08 已經改成
看資料時鐘，快照漏了。改成同一個資料時鐘（`aggregate_clock`），測試 `test_snapshot_retention_follows_the_data_clock`、
`test_backfilled_snapshots_are_kept_while_the_data_clock_is_near_them`（改回實際時間兩個都失敗）。部署文件要求時間倍率
保持 1，那時風場時鐘就是實際時間、影響不大；在營運頁把倍率調高時才會一直長。

### 3.4 結果（72 模擬小時跑完）

分析程式在 scratchpad（不進 repo）：讀值逐台走 `LiveHistory`（SQLite＋Parquet 兩層）、事件 / 工單 / 故障紀錄 / 可用率直接讀風場 DB、
外部助理收到的東西和 DB 依對外 API 同一條路（`live_events` → `is_observable_event` → `pack_event`）重建的逐筆比對。

| 項目 | 結果 |
|------|------|
| 停機 | 5 次：24 h SIGTERM（第 1 段）、修遷移錯誤時 SIGINT（第 2 段跑的是空風場，不算）、27.7 h 容器重啟、48 h SIGKILL、70.3 h 容器重啟；最後 SIGTERM |
| 讀值 | 每台 26,022 筆（06:30:49 → 3 天後 06:47:30）、間隔全部 10 秒（只有開頭對齊時段的 1 秒一個）、沒有缺口 / 重複 / 倒退 |
| 事件 | PLC 事件 653 筆、狀態轉換 1,202 筆、重複 0；工單建立時間沒有往回 |
| 外部助理 | 收到 2,035 筆，和 DB 重建的 2,037 筆逐筆相同、順序相同；差的 2 筆是關機那一秒（06:47:33）寫進去、助理已經連不上的；61 張工單、61 張準備卡；沒有洩漏（故障情境名稱、風場事件種類、`WGDC_Rly`、ground_truth 都沒有出現）；錯誤 24 次，全部是重啟那幾十秒的 connection refused |
| 電驛 | 18 次風場事件（電網 252 筆故障紀錄是每台機組各一筆）；停機中的機組沒被跳機、事件以外沒有電網跳機、51 反時限累積一直 0；跳機碼 489 ×77、482 ×58、481 ×10、021 ×151 |
| 故障 | 故障產生器 14 次；工單修掉 4 次（其餘在排隊或潛伏） |
| 工單 | 61 張（故障維修 40、定檢 21）；結案 34、施工中 2、取消 1、還在排隊 24；準備卡 61 張（故障出勤 40、例行巡檢 21） |
| 可用率 | 時間 72.1 %、電量 70.9 %；非計畫停機 250 h（排隊造成，見下） |
| 歸檔 / 彙整 | 日檔 3 個（2026-12-07 / 08 / 09，約 16 MB / 天）；1 分鐘彙整 60,718 列、10 分鐘 6,062 列，(機組, 時段) 都唯一 |
| 資源 | RSS 每段中位數 600–747 MB、最高 760 MB；DB 最大 1.7 GB（快照 0.77 GB、原始讀值 0.51 GB、1 分鐘彙整 8 MB）；WAL 最大 14 MB |
| 倍率 1 | 最後 10 分鐘每 30 秒的模擬 / 實際時間比都是 1.00 |
| log | 6 段 0 錯誤、0 個 5xx |

查過、不是錯誤的：

- **工單排隊**：2 組維修班，一張單到場 2 h＋修 4 h，一組一天約 6 張；這次一天約 20 張（電網事件一天好幾次、每次全場 14 張，加上定檢每 2 天 14 張），
  工單依優先級再依先後，T1 跳機與定檢都是一般優先級（`om_loop`：T2 或 A039 才是高），所以真故障（例：WT012 的 021）也排在後面。是測試設定造成的，
  部署文件 §6.3 加了維修班的量能說明。
- **狀態來回的 8 台**：4 台是低風速 1 ↔ 2（WMOM-20261207-03），WT011 是切入風速附近發電與停機反覆（一起放進 -03）；WT001 / WT002 是 `generator_overspeed`
  故障的 351 跳機自動重啟——手冊 351 每小時可重啟 5 次，WT002 第 6 次由 A039 封鎖，正確；WT005 是電網事件的正常跳機與重啟。
- **倍率改 1 時多走了 1 分鐘**：改倍率那一下 Live 迴圈還在 200 倍的那一批，之後 1:1。

## 4. 下次怎麼接手

- WMOM-20261207-01 done。長跑的資料（約 2 GB）留在 scratchpad，沒有進 repo。
- 有 Windows 的機器時，照部署文件 §3 實際裝一次 NSSM 服務，確認停止服務時有存檔（log 的 `Shutdown complete`、下次啟動 `resumed from checkpoint`）。
- WMOM-20261207-03（低風速 1 ↔ 2 來回、切入風速附近發電與停機反覆）：先查手冊對 Standby / Pause 與切入的描述再改。
