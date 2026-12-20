# 2026-12-17 — 答案的可見範圍（-16）與 2026-12-10 測試剩下的低的問題（-10 / -11 / -12 / -14 / -15）

- **Issue**：WMOM-20261210-16（done）、WMOM-20261210-10 / -11 / -12 / -14（done）、WMOM-20261217-01（新開、done）、
  WMOM-20261210-15（done：保留期之後 `malloc_trim`，§7）
- **決定**：DEC-20261217-01（強制登入時，答案只給主管與管理員）——**照 ISSUES.md 裡的建議先做，劉老師還沒確認**
- **分支**：`claude/awesome-ritchie-zfcb7t`，PR dofliu/windMindOM#285
- **劉老師**：「繼續完成下一步工作 與測試」（上一輪的報告建議的下一步：先 -16、再低的 -10 / -11 / -12 / -14 / -15）
- **順序**：-16 → -1217-01 → -10 → -11 → -14 → -12，一個 issue 一個 commit；全部後端測試；實際伺服器的驗證（§8）；
  兩個審查代理看整份 diff（§9），修正再各一個 commit；-15 的長跑（§7）跑完之後一個 commit

## 1. -16：強制登入時，答案只給主管與管理員

-02 之後 `activeFaults` 只給主管與管理員，但同一個答案還有別的路給任何登入的帳號。把每一個任何登入者可讀的 `GET`
看過一遍（清單在 DEC-20261217-01），收成一條線：「模擬器知道、真實的 SCADA 不知道」的東西只給主管與管理員，其他角色
看到的和對外 API、盲測版資料包同一套；不強制登入時照舊什麼都看得到。

- **政策**：照 ISSUES.md 的建議（比照 -02）。組長也看不到：組長派工，派工要看的是工單與準備卡（本來就只放可觀測資料），
  組長看得到答案，員工的卡片評分就沒有意義。要放寬改 `answer_access.FAULT_VIEW_ROLES` 與那幾個端點的角色。
- **`server/answer_access.py`（新）**：誰算、怎麼遮都在這裡。
  - 讀值 `hide_answers`：`activeFaults`＝null、`scadaTags` 拿掉 `MODEL_INTERNAL_TAGS`、四個損傷欄位＝null
    （`/ws/realtime`、`/api/turbines`、`/api/turbines/{id}`、`/api/export/snapshot`）。不改快取的那一份。
  - 存下來的讀值 `visible_history_rows`（歷史、CSV 匯出——員工 84 欄、主管 88 欄、趨勢）、tag 清單 `visible_tags`。
  - 事件 `visible_events`：只給可觀測事件；PLC 事件只留白名單的欄位、狀態轉換重新組一次、停機原因只留
    `scenario_pack.stop_reason` 認得的。先在 SQL 濾（`Storage.query_events(observable_only=True)`），`limit` 算的是給出去的
    筆數——不然前面一串看不到的事件會讓回應是空的。SQL 的條件和 `is_observable_event` 一樣嚴，寫壞的 `payload_json` 不出錯。
  - `/api/turbines/{id}/control/status` 的 `shutdown_cause` 同樣處理。
- **整個端點只給主管**（`require_role(Role.SUPERVISOR)`）：疲勞警報時間軸、故障情境清單、測試計畫、`GET /api/config/grid`、
  `/api/config/sessions`、情境庫全部的 `GET`（含盲測版資料包——本來就以檔案交付、受測端不開帳號）、`/api/source/select`
  的 `scenario` / `view`。審查之後再加風況設定、可用率（§9）。
- **前端**：情境庫進 `SUPERVISOR_ONLY_VIEWS`、來源頁的兩張情境卡、機組詳情的累積損傷 / 剩餘壽命 / 疲勞警報時間軸
  （`roleAccess.canSeeAnswers`）。只是畫面，權限由後端擋。
- **守門**：`test_answer_access.py` 的 `REVIEWED_ANY_LOGIN_GETS` 要和程式裡任何登入者可讀的 `GET` 一樣——新增的要看過才加。
  審查之後擴到整個 app（§9）。
- 順手：決定紀錄從 2026-12-06 起新的決定都寫在範本的程式碼區塊裡面，移回範本前面。

## 2. WMOM-20261217-01：即時模擬「從頭開始」要主管

-16 盤點時看到：`POST /api/source/select` 的 `simulation`＋`fresh=true` 任何登入者都能送，風場累積的狀態（鎖存的跳機、
疲勞、結垢、進行中的回填）會被丟掉、`live_epoch` 也換。這是操作權限、不是答案外洩，另開 issue。強制登入時要主管；
接著上次的狀態跑仍是任何登入者。前端沒有送 `fresh` 的地方。審查之後再補「員工重選在跑的模擬不重建」（§9）。

## 3. -10：領料單送簽被拒不留簽核鏈；明細的料件要存在

1. `submit-for-approval` 原本先建簽核鏈才做狀態轉換：重複送簽（409）、不存在的領料單（404）都留下一條待簽的鏈。改成先確認
   領料單存在、現在可以送簽（在讀出來的那一份上走一次狀態機、不寫資料庫）才建鏈；兩個請求同時送簽、後到的在狀態轉換才
   被拒時，把剛建的鏈刪掉（`SignoffRepository.delete_chain`，連同各階與歷史，`cascade="all, delete-orphan"`）。
2. 建單前檢查明細的料件在料件主檔裡，不在回 422（`UnknownInventoryItem`，列出找不到的 ID），什麼都不建、不佔業務編號。

## 4. -11：空的舊資料庫不搬成 legacy 風場

沒設 `DB_PATH` 的測試或工具會在 `modules/monitoring/` 建出 `wind_farm_data.db`（有表格、沒有讀值）。全新的
`FARM_DATA_DIR` 第一次開機時它被搬成「既有資料（Legacy）」並啟用。遷移前先看那個檔裡有沒有一座風場累積下來的資料，沒有就
不遷移；只讀、不改那個檔。審查之後改成排除清單、鎖住的照舊搬、`-wal` 一起搬（§9）。

這個 repo 的工作目錄裡就有一個這樣的檔（176 KB，只有技師名單 4 列），gitignore 的，沒有動它。

## 5. -14：回填中重啟之後的說明

還原的存檔裡有還沒補完的回填時，`GET /api/operations/backfill` 的 `note` 是「還原了存檔：接著回填（從 X 補到現在）」，
補完就不顯示（`_backfill_resumed`）。還原了存檔、沒有在回填、卻設了回填天數的情況照舊說明為什麼沒有回填。

## 6. -12：手冊的核對改用 pypdf 7

查到差在哪：pypdf 6.x 把這本手冊的連字號擷取成字母「L」（time-outs → timeLouts、Z72-2000-MV → Z72L2000LMV、R-S → RLS），
7.x 擷取的才是連字號。答案檔有 15 句摘錄（52 個要點）照 6.x 的錯字抄，手冊的文件編號也一直寫成 HEL0378LR03
（印的是 HE-0378-R03）——答案檔有一份給學生（kit 的副本），錯字跟著出去了。

- 摘錄逐句改回連字號（walkie-talkies、pre-set、auto-restart、time-outs、ride-through、set-point、400-700、fine-tuned、
  phase R-S…）、文件編號改正、章節索引用 7.x 重建（只差一個標題：P-n curve），`refresh` 同步 kit 的副本。
- `shared/manual_pdf.py`：兩支工具從同一處讀手冊，pypdf 比 7 舊時講清楚原因、不用錯的文字核對。`requirements-dev.txt`
  改 `pypdf>=7.0`（這台是 7.4.1）。
- 只剩空白或符號的摘錄不算在那一頁（以前空字串對任何一頁都成立）。審查之後改成只拿掉字母之間的連字號（§9）。
- **沒做**：確認頁（https://claude.ai/artifact/12hdiMdTadnuAGZfa2cBh4）上那 15 句摘錄還是舊的寫法。內容沒變、只是字，
  老師確認對錯時不影響；確認回來改答案檔時用答案檔裡的版本。

## 7. -15：記憶體隨資料日上升

**結論：不是洩漏，是 glibc 留著沒還的空閒記憶體。修正：保留期之後 `malloc_trim(0)`。**

### 7.1 第一次、第二次（被容器重啟打斷）

兩台不重啟的伺服器，程式是 origin/main 的 `git archive`，全新的資料夾：A 用預設的 malloc，B 設 `MALLOC_ARENA_MAX=2`。
每 30 秒記 RSS（`RssAnon` / `RssFile`）、DB 與 WAL、日檔、模擬時鐘；伺服器裡另外記 Python 的配置
（`sys.getallocatedblocks`）、glibc 的 `mallinfo2`、pyarrow 的配置與物件的數量，另一支程式每 5 分鐘讀 `/proc/<pid>/smaps`
依映射分類。

14 台機組、回填 15 天（約 36–40 倍）跑了兩次，都被容器重啟打斷（2.25 個資料日、約 1 個資料日）：這個雲端環境在 session
閒置之後幾分鐘就回收容器，背景的程式跟著沒了。改成每台伺服器 3 台機組（約 150–185 倍），我這邊一直保持 session 在跑。

### 7.2 16 個資料日不重啟（3 台機組）

每個資料日 UTC 12:00 的取樣：

| 資料日 | A RSS | A glibc 用中 / 空閒 | B RSS | B glibc 用中 / 空閒 | DB |
|---|---|---|---|---|---|
| 1 | 263 | 76 / 2 | 262 | 75 / 1 | 17 MB |
| 3 | 328 | 85 / 24 | 326 | 85 / 23 | 195 MB |
| 6 | 423 | 85 / 104 | 398 | 85 / 78 | 479 MB |
| 9 | 441 | 93 / 105 | 413 | 91 / 81 | 508 MB |
| 12 | 455 | 93 / 90 | 448 | 93 / 83 | 532 MB |
| 16 | 483 | 91 / 108 | 456 | 92 / 81 | 552 MB |
| 17 | 466 | 91 / 92 | 468 | 156 / 36 | 552 MB |

- 前 3–5 天 RSS 跟著熱資料（SQLite 留 3 天）長；之後第 4 天起的斜率 A +5.2、B +6.9 MB / 天，後半段變慢（+1.9 / +3.3）。
- **持平的**：Python 配置的區塊數（約 210 萬）、glibc 用中的（91–93 MB）。**往上的**：glibc 留著的空閒（A 80–108 MB）、
  pyarrow 的 mimalloc 預留區（48–73 MB 起伏）、其他匿名映射（Python 的 arena 等，160–180 MB；保留期進行中暫時 +25 MB）。
- 階梯出現在每天的保留期：歸檔一天的讀值（`live_archive._write_day` 每台一次讀出 8640 列、解析 JSON）是配置的峰值，
  之後 glibc 把空出來的留著不還。
- 最後手動 `malloc_trim(0)`：A 466 → 389、B 468 → 389 MB（匿名 390 → 314）——約 77 MB 是 glibc 留著的空閒。
- `MALLOC_ARENA_MAX=2` 沒有幫助（B 一樣往上、trim 之後一樣落在 389），不寫進部署範本。

### 7.3 修正

`server/memory_release.py`：`release_free_memory()` 在 Linux 的 glibc 上呼叫 `malloc_trim(0)`（`ctypes`，只查一次；
Windows、macOS、musl 不做、回 False）。`DataBroker.run_retention` 在保留期跑完、出了 `_retention_lock` 之後呼叫——
trim 要走過整個 heap，放在鎖裡等鎖的人會跟著等。`test_memory_release.py` 6 個（glibc 上真的呼叫、非 Linux 不載入 libc、
musl 不做而且只查一次、參數是 0、`run_retention` 在鎖外呼叫）；拿掉呼叫或搬進鎖裡各有一個測試會失敗。

### 7.4 新舊對照（同時跑，各 3 台、回填 7 天）

A＝origin/main（沒有 trim）、B＝這個修正；每個資料日的 RSS（MB）：

| 資料日 | A 最小 / 中位數 / 最大 | B 最小 / 中位數 / 最大 | 中位數差 |
|---|---|---|---|
| 12-11 | 266 / 268 / 268 | 266 / 268 / 269 | 0 |
| 12-12 | 276 / 389 / 399 | 321 / 322 / 322 | +67 |
| 12-13 | 387 / 394 / 396 | 336 / 337 / 418 | +57 |
| 12-14 | 394 / 396 / 420 | 327 / 335 / 404 | +61 |
| 12-15 | 396 / 400 / 420 | 335 / 344 / 412 | +56 |
| 12-16 | 400 / 438 / 441 | 331 / 335 / 410 | +102 |
| 12-17 | 438 / 438 / 441 | 335 / 361 / 420 | +77 |

熱資料滿了之後（12-13 起）A 的中位數 394 → 438 MB，B 在 335–361 MB、沒有往上。保留期進行中兩台的峰值一樣（400–420 MB），
B 跑完就回到 330–340。

### 7.5 還沒量的

量的是 3 台機組。14 台、14 個資料日以上不重啟要約 8 小時，在這個環境做不到（容器閒置會被回收），要在長期運轉的那台電腦上量
（部署文件 §10 寫了怎麼記）。Windows 的 heap 和 glibc 不同，這個修正在 Windows 上不做事，也沒量過。
暫存資料在 `/tmp/claude-0/s/495216176644/scratchpad/lr4/`（16 天）與 `lr5/`（對照），不在 repo。

## 8. 實際伺服器的驗證（強制登入）

`uvicorn` 起真的伺服器（`WMOM_AUTH_ENFORCE=true`、全新的資料夾、即時模擬、注入兩個故障），每個角色開一個帳號。

**-16 / -1217-01 / -10 / -11：68 / 68 通過**（最後一輪含審查的修正）

- -11：全新的資料夾＋程式目錄裡放一個空的舊 DB → 啟用的是 `default_z72_2mw`、沒有 legacy 風場、log 寫不遷移。
- -16：從 `/openapi.json` 爬 86 個 `GET`、每個角色各一輪（路徑參數填真的機組、情境、工單）：
  - 員工 / 組長：200 × 42、403 × 38、404 × 5、422 × 1；財務 200 × 41、403 × 39。三個角色的回應裡沒有一個答案字
    （情境代號、`Fault injected`、`maintenance_lock`…）或內部量、沒有 5xx。
  - 主管 200 × 75，18 個端點看得到答案字、10 個看得到內部量——遮的東西真的在那裡。
  - 16 個只給主管的端點（含 `/api/config/wind`、`/wind/series`、`/api/operations/availability`、情境庫全部）員工 403、
    主管與管理員 200；沒有 token 401。
  - WT003 的歷史：員工 3 筆可觀測事件、主管 10 筆，來源只有 plc / simulator；`/api/export/events?limit=2` 給 2 筆可觀測的。
  - CSV 匯出：員工 84 欄、主管 88 欄。
  - `/ws/realtime`：員工與組長收不到 `activeFaults` 與內部 tag，主管收得到。
  - 準備卡員工照樣讀得到。
- -1217-01：`view` / `scenario` / `simulation`＋`fresh` 員工 403、來源不變；員工重選正在跑的模擬回 200、WT003
  （`main_bearing_temp_sensor_wire_break`）與 WT005（`bearing_wear`）的故障、時間倍率 20 都還在、log 沒有新的
  「Simulation source active」；主管重選照舊重啟。
- -10：不存在的領料單送簽兩次 404、待簽清單沒有多；不存在的料件 422（列出 ID）、沒建單；真的料件 201；送簽三次
  200 / 409 / 409，待簽剛好一筆。

**-14：11 / 11 通過**：全新的風場（不自動起動來源）`POST /api/operations/backfill` 0.12 天，補到一半 SIGTERM、重開；
再補一段 SIGKILL、重開。兩次都是 `active: true`、說明「還原了存檔：接著回填（從 2026-12-17T15:07:10.000000+00:00 補到現在）」、
時鐘接著走；補完 `active: false`、`finished_at` 有值、說明 null、14 台機組都在發資料。

（驗證程式不在 repo 裡：只用一次、含帳號密碼的建立。）

## 9. 程式審查

兩個 `code-reviewer` 代理，一個看 -16 / -1217-01，一個看 -10 / -11 / -12 / -14。沒有高的。

**-16 / -1217-01（6 項，都處理了）**

1. 中：員工重選即時模擬＝重啟。沒開存檔續跑時重啟就是從頭開始，等於沒擋 `fresh=true`。→ 即時模擬已經在跑時，非主管的
   重選直接回目前的狀態、不重建；主管與不強制登入時照舊。
2. 中：`GET /api/config/wind`、`/wind/series` 任何登入者可讀——誰設了哪個風況、播哪份實測序列（自訂名稱）、天氣模型的內部
   狀態，和電網設定一樣是出題的旋鈕。→ 主管。（原本在 DEC 的「看過、不動」，改了。）
3. 中低：`GET /api/operations/availability` 的分類用到 `maintenance_lock`——帶著故障重啟、之後因為風小停著的機組算非計畫
   停機，看得出哪一台有真的故障。→ 主管。
4. 低：設定頁對看不到答案的角色照樣輪詢 `/api/config/grid`，把 403 的 `{detail}` 當成狀態畫出來。→ 不輪詢、不顯示那兩區，
   `r.ok` 才當狀態；`apiConnected` 改由來源狀態的輪詢決定。
5. 低：守門測試只看監控模組的 router。→ 走整個 app（`server.app.app` 的 `effective_route_contexts()`，含 workflow、
   knowledge、auth）：任何登入者可讀的在 `REVIEWED_ANY_LOGIN_GETS`（加了 15 個 workflow / knowledge 的）、沒有路由層依賴的在
   `REVIEWED_UNGATED_GETS`（健康檢查、登入模式、`/api/auth/me` 等自己驗的、`/docs`…），其餘一定要有角色或 API 金鑰。
6. 低：`/api/i18n/tags*` 列出內部量的 tag 名稱與說明。→ 其他角色不列。

審查也確認了：`_OBSERVABLE_SQL` 和 `is_observable_event` 一致、`visible_event` 的白名單、快取的讀值沒有被改到、即時推播每一步
最多序列化兩次。

**-10 / -11 / -12 / -14（9 項）**

1. 處理：送簽只在 `LookupError` / `InvalidTransition` 時清鏈。→ 其他例外也重讀領料單，沒有進到等簽核就清；已經寫進去的留著。
2. 處理：`delete_chain` 沒看有沒有人簽過。→ 只刪沒有人簽過的。
3. **試過、退回**：料件檢查沒有加 `farm_id` 條件。加了之後 `test_material_request_repository.py` 11 個測試失敗——那些
   fixture 在同一個 DB 用不同的 farm_id。一座風場一個 DB，加條件不增加保護，退回、測試拿掉。
4. 沒改（之前就有）：`work_order_router.finish` 在 `set_signoff_chain_id` 失敗時也會留鏈。寫進 CLAUDE.md 的領料單送簽守則。
5. 處理：鎖住的舊 DB 會被當成空的。略過的遷移之後不會再做（登錄有風場之後就不遷移了），讀不到不能當成空的。→
   `legacy_db_state` 分 `data` / `empty` / `busy` / `unreadable`，`busy` 照舊遷移。
6. 處理：「有資料」只認三張表，太窄。→ 改排除清單：技師名單與 `sessions` 以外任何表有一列就算。
7. 沒改（之前就有）：回填與實測風況的說明在某些組合下不精確。和 -14 無關。
8. 處理：`_squash` 把所有連字號拿掉，負號與數字範圍（−5–95°）等於沒比。→ 各種連字號（含 U+2212）統一，只拿掉兩個字母之間的。
9. 處理：U+2212 負號沒有正規化。→ 同上。

另外自己看出來的：WAL 裡還沒合併的讀值——`-wal` / `-shm` 跟著主檔一起搬（先試過搬之前 checkpoint，和搬 sidecar 重複，拿掉）。

**突變檢查**：領料單 3 / 3、舊資料庫 8 / 8 個有意義的突變都被測試抓到。

## 10. 測試

- 後端全部（審查修正前，`95d2078`）：**3547 passed / 13 skipped / 1 xfailed**（24 分 32 秒）；CI 的 Backend pytest、
  Frontend、GitGuardian 在 `95d2078` 都綠。審查修正後的全部（`54f04e8`）：**3601 passed / 13 skipped / 1 xfailed**（24 分 27 秒；第一次跑到 59% 時容器被重啟、
  中斷，§7，重跑）。加 -15 之後（`a4c0dba`）：`test_memory_release.py` 6 個，保留期 / 歸檔 / broker 相關的 7 個測試檔 105 passed；
  全部的數字由 CI 跑（3601＋6＝3607）。
- 審查修正之後跑過的：`test_answer_access.py` 158、`test_source_selection.py` 76、碰到改過端點的所有測試檔 534 / 6 skipped、
  workflow / e2e / cost / reporting 827 / 1 xfailed、`test_material_request_submit_and_items.py` 19、
  `test_legacy_db_migration.py` 16、手冊 QA＋starter kit＋事件評分 110；`build_z72_manual_qa.py check` 0 個問題、
  `build_z72_manual_index.py --check` 一致。
- 前端：`tsc` 0、vitest **1659**（78 個檔）、build OK。
- ruff（F、E9）：改過的檔只有 4 個之前就有的沒用到的 import（`operations.py` 的 `WorkOrderType`、`signoff_repository.py` 的
  `timezone` / `SignoffHistoryEntry`、`material_request_router.py` 的 `StockKind`），沒動。

## 11. 文件

- `docs/product/decision_log.md`：DEC-20261217-01（含審查之後加的、行為改變：盲測版資料包、可用率、風況設定，強制登入時
  員工 / 組長 / 財務拿不到）。
- `docs/API_GUIDE.md`：「Who sees the answers」加 tag 字典、風況設定、可用率、`fresh=true`；新增「Choosing the live
  simulation」說明重選不重建。
- `CLAUDE.md`：答案的可見範圍守則（風況 / 可用率 / tag 字典、整個 app 的守門、老師還沒確認）、部署守則（-11）、外部 RAG
  驗證守則（-12）、歷史回填守則（-14）、新的領料單送簽守則（-10）、§10 的下次工作與測試數字。
- `ISSUES.md`、`STATUS.yaml`：-10 / -11 / -12 / -14 / -15 / -16 done、-1217-01 新開並 done；
  open 4 / in_progress 2 / deferred 2 / done 212 = 220。
- `CLAUDE.md` 的分層儲存守則加保留期之後 `malloc_trim`；`docs/deploy/long_term_deployment.md` §1 / §10 加記憶體的數字與在部署的電腦上怎麼量。
- `frontend/services/operationsService.ts` 的說明：可用率改寫成主管。

## 12. 下次怎麼接手

- **劉老師要確認 DEC-20261217-01**：答案只給主管與管理員（組長也看不到）。要放寬改 `answer_access.FAULT_VIEW_ROLES` 與那幾個
  端點的 `require_role`；`test_answer_access.py` 的 `SUPERVISOR_ONLY` 跟著改。
- **-15**：在長期運轉的那台電腦上記每天同一時刻的伺服器記憶體（14 台、14 個資料日以上）；熱資料滿了之後每天還多超過 20 MB、
  連續兩週，再開 issue（先看 `malloc_trim` 有沒有做——Windows 不做）。
- 其他 open：WMOM-20261207-03（低風速 1 ↔ 2 來回，先查手冊）、WMOM-20261206-01（要有學生的回答）、WMOM-20261202-03（H127，
  等材料）；in_progress 的 WMOM-20261129-02 等老師在確認頁確認、WMOM-20260504-12（前端記憶體，觀察）。
