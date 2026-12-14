# 2026-12-13 — 修完整功能測試的 7 個中等問題（-03 ～ -09）

- **Issue**：WMOM-20261210-03、-04、-05、-06、-07、-08、-09（全部 done）
- **決定**：DEC-20261213-01（token 每次對帳號；正式模式的前端以登入的帳號為準）、DEC-20261213-02（端點的輸入與資料範圍）、
  DEC-20261213-03（Modbus 的位址與生命週期）
- **分支**：`claude/awesome-ritchie-zfcb7t`
- **劉老師**：「繼續完成下一步工作 與測試」
- **順序**：-07 → -03 → -04 → -08 → -06 → -09 → -05，一個 issue 一個 commit（-06 另有兩個小的後續 commit）；之後重跑
  2026-12-10 的兩組 API 測試程式（§10）、兩個審查代理看整份 diff 並修掉找到的（§11，5 個 commit）、正式模式的瀏覽器實測（§12）

## 1. -07：`POST /api/farms/{id}/export` 每次都 500 → 拿掉

`storage.query_history` 的 `turbine_id` 是必要參數，這個端點沒帶，每次都 `TypeError`；沒處理的例外還讓 uvicorn 關掉
keep-alive 連線。要修好得同時處理分層儲存（舊的讀值在每日 Parquet）、情境 session 的讀值、帶故障情境的事件（盲測邊界），
還有整座風場一次讀進記憶體——而備份工具（`tools/backup_data.py`）、歷史匯出（`/api/export/history`）、對外 API 已經涵蓋，
前端也從沒呼叫過。所以**拿掉**，照同一個檔案裡資料集產生的先例留下說明。測試確認路由不在、舊路徑回 404；API_GUIDE 改寫。

## 2. -03：`farm_id` 只收登錄過的風場

`FarmRegistry.get_farm_db_path` 一律回 `farms/<farm_id>/wind_farm.db`、從不回 None，所以
`shared/farm_registry_provider.resolve_farm_db_path` 的 404 那一支走不到：不存在的風場在 workflow、成本帳本、月報 16 個端點
開 SQLite 失敗回 500，`farm_id=..` 會在 `FARM_DATA_DIR` 底下（`farms/` 外面）建出 `wind_farm.db`。

- `resolve_farm_db_path` 先查登錄（`get_farm`），沒有就 404。
- `FarmRegistry` 組路徑之前檢查 `farm_id` 是一層資料夾名稱；新的風場（建立、複製）只收 1–64 個文字（可以是中文）、數字、底線、
  連字號（審查之後再加：不分大小寫不能和已有的重複、不收 Windows 的裝置名稱，見 §11）；刪除之前登錄的怪 ID 時不碰資料夾。
- 成本模組的 `dataset=farm:<id>` 也不讀 `farms/` 外面的 `cost_inputs.json`。
- 測試：`tests/test_farm_id_must_be_registered.py` 44 個（用真的登錄與 router 重現 N-05 / N-06）；三個測試用的假登錄改成
  和真的一樣先查登錄。

## 3. -04：停用、重設密碼之後，之前發出的 token 馬上失效

token 12 小時有效，以前只驗簽章與到期。兩個做法（每個請求查帳號、或文件寫「換密鑰讓所有人重新登入」）選了前者：

- 帳號加「登入版本」`token_version`，登入時寫進 token 的 `ver`；停用、重設密碼時加一（`users.with_sessions_ended`），
  之前發出的 token 全部失效，恢復帳號也不會讓它們又能用。
- 驗 token 時查帳號（`modules/auth/accounts.py`）：不存在、停用、角色改了、版本對不上 → 401；帳號資料庫讀不到 → 503。
  `get_current_actor`、`resolve_actor_id`、`resolve_actor_id_optional` 共用 `_verified_payload`。查帳號的方式由伺服器 lifespan
  登記（和登入同一個帳號資料庫），沒登記時照舊只驗簽章——自己建 app 的測試與工具不受影響。不快取：依 id 查一筆很便宜，
  `tools/manage_users.py` 在另一個行程改資料庫，下一個請求就看得到。
- `/ws/realtime`：連上時查，連線期間每 15 秒再查一次，不能用了以 4401 關閉；資料庫讀不到時連上那一刻以 1011 關閉（前端照一般的
  斷線重連），連線期間讀不到先不動。
- 舊的帳號資料庫開檔時補 `token_version` 欄（已有的帳號是 0）；沒有 `ver` 的舊 token 當作 0——升級不用叫每個人重新登入。
  資料庫裡的版本只往上（伺服器與 `manage_users.py` 同時寫時不會改回去）。`manage_users.py` 的 deactivate / set-password 也加一。
- 測試：`modules/auth/tests/test_account_revocation.py` 22 個、`test_realtime_access.py` +11、`test_manage_users_cli.py` +1
  （伺服器開著時停用、重設密碼，已經登入的地方馬上失效）。
- 部署文件 §6.1 補一段（伺服器開著也可以執行、馬上生效，網頁的下一個動作回到登入頁、即時資料的連線 15 秒內斷開；之後 `activate`
  也不會讓停用前的登入又能用），安全清單那一句補上「他已經登入的地方馬上失效；懷疑登入被別人拿到就 `set-password`」。

## 4. -08：即時的歷史查詢與 CSV 匯出不混進情境的讀值

`GET /api/turbines/{id}/history` 與 `/api/export/history` 不排除情境 session 的列（事件早就排除了）。情境以模擬時間寫入、從產生當下
往後排，混進來的列時間比風場時鐘還晚，依時間倒序取前幾筆時還會把即時的讀值擠掉。

- `Storage.query_history` 加 `exclude_scenario_sessions`：和 `query_events` 同一個條件（`_NOT_SCENARIO_SQL`，不相關子查詢），
  在 SQL 裡，`limit` 算的是排除之後的筆數。
- `DataBroker.get_history` 不指定 session 時排除情境 session；沒有 session 的舊資料與實接 SCADA 的 session 照給。情境的讀值
  照樣從 `/api/scenarios/{id}/turbines/{tid}/history` 調閱。
- 測試：`test_live_history_excludes_scenarios.py` 9 個。

## 5. -06：設定類端點檢查輸入

- 新增 `server/input_checks.py`：上下限常數、`TurbineSpec` 的欄位與型別檢查、批次時長與步長、時間倍率、機組數、手動電網值；
  不通過丟 `InputError`，收 dict 的端點回 400（和同一個端點原本的檢查一樣）。
- Pydantic 模型加範圍與有限數字：即時模擬設定（機組數 1–100 只在請求模型上）、風況、電網、故障注入 → 422。
- 風況 / 電網的 profile 只收模型認得的名稱（`wind_model.PROFILE_NAMES`、`GridEnvironmentModel.PROFILE_NAMES`）。
- 批次先檢查再佔位子（`time_step=0` 以前除以零回 500）；`time-scale` 必填（`{}` 以前把倍率重設成 1）。
- 機組規格（設定頁、建風場、改風場）依 `TurbineSpec` 的欄位、型別、物理上下限與「切入 < 額定 < 切出」檢查。
- 不存在的機組：歷史、匯出、故障注入 / 清除回 404（`DataBroker.knows_turbine`：資料來源或歷史裡有——機組數改少之後拿掉的機組，
  歷史照樣查得到）。重跑 API 測試時發現疲勞警報時間軸（`/api/turbines/{id}/fatigue-alarms`）對不存在的機組還是 200
  （TURB-05 的預期寫 404，2026-12-10 那次沒有斷言），一併改成 404（後續 commit）。
- `farm-trend` 的 `range` 改成 `Literal`，不認得回 422（以前默默退回 5 分鐘）。`test_downsampling.py` 有一個測試直接呼叫
  路由函式、還用「不認得的範圍當成 5 分鐘」——它要驗的是「沒有模擬器時短範圍也讀彙整表」，改用 `5m`（後續 commit）。
- FastAPI 預設的 422 把輸入原樣放回 `detail`，`NaN` / `Infinity` 編不成 JSON、變成 500；伺服器登記的
  `validation_error_response` 把它們寫成字串。
- 前端：設定頁與故障注入頁顯示後端擋下的原因（`utils/responseError.ts`），不再顯示「已套用」或「無法連線」。
- 測試：`test_input_checks.py` 133 個（被擋下時什麼都不改：即時模擬沒重建、批次沒佔位子、風況 / 電網 / 倍率 / 規格照舊、
  沒建風場、沒記事件）；前端 responseError / SettingsPage / FaultInjectionPanel。突變 32/32 抓到。

## 6. -09：Modbus 位址對齊、切換資料來源後照常更新

兩個原因：(1) `ModbusSequentialDataBlock(0, …)` 加 `setValues(addr)`，pymodbus 的資料區塊會位移一格——公布 224、讀得到的在 223；
(2) 切換資料來源時 `app.py` 停掉 Modbus 再啟動，舊的埠還沒放開、新的綁不到（`Errno 98`），而 `_running` 在建構時就是 true，
status 照樣說 running。

- 暫存器改經 slave context 寫（和讀同一套位址換算）：公布的位址＝function code 3 讀得到的位址，從 0 起算（224＝`WTUR_TurSt`；
  從 1 起算的工具加 40001）。API_GUIDE 加 Modbus TCP 一節。
- Modbus server 的生命週期歸 `DataBroker`：換模擬器（切來源、改機組數量、換風場）與 `broker.stop()` 一律先停舊的；只有即時模擬
  才開，由伺服器開機時登記的 `modbus_factory`（`MODBUS_PORT`）建立。管理端的 `/api/modbus/start` 也走 broker：不是即時模擬或
  綁不到埠回 409、埠號檢查範圍。
- 每個 server 有自己的事件迴圈：`start()` 等埠綁好才回來，綁不到回 False 並寫原因（status 的 `running` / `error`）；`stop()`
  等埠放開，同一個埠馬上起得來。
- 批次產生情境時不寫暫存器（Modbus 給的是即時風場，和 OPC UA 一樣）。
- 測試：`test_modbus_server.py` 25 個，用真的 pymodbus client 讀——每個公布的位址＝REST 的讀值、切換來源 / 換風場 / 改機組數量後
  照常更新、埠被占用、停了馬上能重開、綁埠期間不說 running；`test_source_selection.py` 改寫。突變 22/22 抓到（第一輪 21/22：
  「`_running` 在 listen 之前就設」沒抓到，補了慢的 listen 的測試）。

## 7. -05：正式模式的前端

2026-12-10 測試寫的六點：(1) 側欄同時顯示「登入：陳工程師」與開發用的身分切換器，工單頁寫「目前身份：Alice Chen（模擬登入）」，
工作日誌用模擬身分查、員工帳號 403；(2) 派工要填 UUID；(3) 第一次開網頁的登入框標題是「連線階段已過期」、底下寫「過渡期未強制登入」；
(4) 完工後的提示寫「請至 /admin/workflow/approval 處理（WMOM-20 上線）」；(5) 連簽兩階時顯示提到 `WMOM_DEV_MODE` 的英文錯誤；
(6) 員工看得到全部 13 個選單、登入前送 6 個 API。

### 7.1 後端

- `GET /api/auth/mode`：不用登入，只回 `{"login_required": …}`（`WMOM_AUTH_ENFORCE`）。帶了壞的 token 也照樣回答。
- `GET /api/auth/assignees`：可以派工的人——在職的員工與組長，只給 id / 名字 / 角色（不給帳號名稱），員工在前、依名字排。
  角色門檻一開始寫成組長與主管（派工的人），後來發現建立工單的精靈（員工也能用）也要選人，改成和建立工單相同
  （員工、組長、主管、管理員），測試用真的 workflow router 鎖住兩者一致。
- 簽核的職責分離錯誤：「同一個人不能連簽兩階（職責分離）：這份簽核的前一階（員工）是你簽的，這一階要由別人簽」。

### 7.2 前端

- `AuthProvider` 開頭問 `/api/auth/mode`（`loginRequired`：問到之前 `null`）；問不到當作不用登入（照舊），收到 401 時再問一次
  （開網頁時伺服器還沒起來的情況）。
- `components/AuthGate.tsx`：`loginRequired === null` → 「載入中…」；要求登入而且沒有登入 → 只顯示登入頁（沒有「稍後再說」）；
  其他 → 照常掛 App。登出或 token 失效時 App 整個卸載、回到登入頁。
- `useCurrentUser`：有人登入時目前的使用者就是登入的帳號（`simulated: false`），否則是開發用的模擬身分。切換器只在
  `canSwitchUser`（沒有登入、伺服器也不要求登入）時顯示。Provider 的順序改成 `AuthProvider` 在 `UserProvider` 外面。
- 派工對話框與建立工單的精靈：`AssigneeSelect`（`useAssignees`：登入時問 `/api/auth/assignees`，模擬身分時用 fixture 裡的員工與組長）。
  工單已經指派給清單外的人時照樣顯示（模擬維修班顯示「模擬維修班」、其他顯示「其他人（id 前 8 碼…）」，加「（目前指派）」）。
  讀不到人選時顯示原因、確認鈕不能按。
- 選單：`utils/roleAccess.ts` 的 `canSeeView`——成本模型、報表、營運、故障模擬只給主管與管理員；換成看不到目前這一頁的角色時回總覽，
  看不到的頁面連一次都不掛（掛上就會送它的 API）。側欄的登入狀態加上角色。
- 文案：等待簽核的提示改成「到本頁上方的「簽核」分頁通過或駁回」；派工對話框的「目前身份」只有模擬身分時才加「（模擬登入）」；
  登入頁的「稍後再說」只在伺服器不要求登入時出現，說明改成「這台伺服器不要求登入：可以先「稍後再說」，以開發用的模擬身分操作」。

### 7.3 測試

- 後端 `modules/auth/tests/test_auth_mode_and_assignees.py` 23 個。
- 前端新增 AuthGate 6、useCurrentUser 9、roleAccess 9；useAuth +5；派工對話框、建立工單、登入頁、切換器、工單頁的測試改寫。

## 8. 文件

- decision_log：DEC-20261213-01 ～ -03。
- CLAUDE.md §10：帳號與登入守則、端點的輸入與資料範圍守則、Modbus 守則；下次工作、測試數字。
- API_GUIDE：Login and accounts 一節（`/api/auth/mode`、`/api/auth/assignees`）、Modbus TCP 一節、輸入檢查的回應碼、拿掉風場匯出。
  STARTUP_GUIDE 的「Modbus 會自動在 5020 埠啟動」改成選了即時模擬之後才有、位址從 0 起算。部署文件 §6.1（-04）。
- ISSUES：-03 ～ -09 done；open 10 / in_progress 2 / deferred 2 / done 205 = 219。
- 審查之後（§11）：DEC-20261213-01 ～ -03 各補一段「審查之後」；CLAUDE.md §10 的三條守則跟著改（帳號版本在資料庫裡加、
  恢復也加；風場 ID 不分大小寫、不收裝置名稱、可以是中文；機組規格每個數字欄位都有上下限、接受的值要跑得起來；測試計畫先檢查
  再佔位子；Modbus 監聽之後才公布；前端 401 只認送出去的 token、跟著別的分頁、開網頁先驗存著的登入）。API_GUIDE 的輸入檢查
  一節補上機組規格的上下限、測試計畫的 404 / 400、大整數、新風場 ID 的規則（不分大小寫重複 409、裝置名稱 400）。

## 9. 全部測試

- 後端全部（`python -m pytest`，這台有裝 chromadb / sentence-transformers，knowledge 的測試有跑）：第一次 3318 passed /
  **1 failed** / 13 skipped / 1 xfailed（1364 秒）。失敗的是 `test_downsampling.py` 直接呼叫路由函式、用不認得的範圍（見 §5），
  改用 `5m`；加上疲勞警報 404 的案例與審查的修正（§11）之後再跑一次：**3378 passed / 13 skipped / 1 xfailed**
  （1080 秒），沒有失敗。
- auth ＋ workflow 的測試（改 -04 / -05 時）：780 passed。
- 前端：vitest 78 個檔 1636 passed；`tsc --noEmit` 0；`vite build` OK（chunk 大小的警告和之前一樣）。審查的修正之後 1647 passed
  （authClient +2、useAuth +6、AuthGate +3），`tsc` 0、build OK。
- ruff（F、E9）：改過的檔案沒有新的問題（`server/routers/turbines.py` 有一個沒用到的 `iso_utc`，#275 留下的，沒動）。審查的
  修正之後對整個分支改過的 Python 檔再看一次：11 個，每個檔案的數目和 main 上的同一個檔案一樣（都是本來就有的）。

## 10. 重跑 2026-12-10 的 API 測試程式

真的伺服器（`python run.py`、`WMOM_AUTH_ENFORCE=true`、`WMOM_DEV_MODE=false`、全新的資料夾），兩組測試程式照 2026-12-10 的
寫法（不在 repo，見測試報告的附錄 B），只改了 -02 ～ -09 讓預期跟著變的地方：

- **第一組（監控 / 情境 / 安全 / 重啟，74 個案例、涵蓋 84/84 個 operation）**：全部跑一次 67 pass / 3 fail / 2 blocked /
  2 skipped（272 秒、611 個請求；server log 沒有 5xx、沒有 Traceback）。
  - FAULT-00、-01 失敗，-02、-03 因此 blocked：測試用員工查 `GET /api/faults/active`，-02（DEC-20261210-01）之後只給主管。
    預期改成主管之後，監控的兩個模組（m1 ＋ m2）重跑 38/38。
  - STORE-01（各機組的 10 秒歷史筆數相同）：每筆都在整 10 秒、相鄰剛好差 10 秒，只有筆數 WT001 133、WT014 136——兩次查詢之間
    風場又寫進了 3 筆。重跑通過，是測試先後查兩台的時間差，不是缺陷。
  - 跟著產品改的預期：FARM-05 改成確認風場匯出已拿掉（-07）、SEC-01（沒有 token 一律 401）因此不再有例外；TP-01 與
    FAULT-00 ～ -03 的 `/api/faults/active` 用主管。先只跑 m1 / m3 / m4 那一次 FARM-06 失敗，是因為它要 m2 注入的故障事件，
    全部一起跑時通過。2 個 skipped 和 2026-12-10 一樣（KIT-02 不是對資料包目錄的檢查、SIMCFG-02 要 Windows 的 OPC DA）。
  - 新找到的：TURB-05 的預期寫「不存在的機組 404」，但 2026-12-10 那次沒有斷言；這次加上斷言，疲勞警報時間軸
    （`/api/turbines/{id}/fatigue-alarms`）回 200——改成 404（§5 的後續 commit）。
  - -11 又碰到：程式目錄裡有 pytest 留下的 `wind_farm_data.db`（2026-12-10 17:20），全新資料夾第一次開機會把它搬成風場。
    這次先登錄預設風場 `default_z72_2mw` 再跑。
- **第二組（運維 / 管理端，96 個案例）**：94 pass / 2 fail / 0 blocked（694 秒、1485 個請求、26 次 CLI；三份 server log 都沒有
  ERROR）。2026-12-10 是 90 / 6。
  - 這次通過的 4 個：N-05（不存在的 `farm_id`，16 個請求都是 404）、N-06（`farm_id=..` 等都是 404、沒有多出檔案）、
    T-01b（`manage_users.py deactivate` 之後舊 token 立刻 401）、Z-02（整批沒有 5xx、沒有 Traceback）。
  - 還失敗的 2 個都是 -10（low，open）：W-06b（領料單送簽被拒留下孤兒簽核鏈）、N-07（明細接受不存在的料件）。
  - 跟著產品改的預期：W-06 的職責分離錯誤改成中文（-05）。

## 11. 程式審查與修正

兩個審查代理分別看後端與前端的 diff（-03 ～ -09），找到的都修了，一個 issue 一個 commit：

- **-06（`8884b65`）**
  - 機組規格以前只檢查型別與「切入 < 額定 < 切出」：時間常數、延時、門檻可以是 0、負數或 1e300（除以零、溢位、永遠到不了的
    延時）。現在每個數字欄位都有上下限：時間常數與平均的時間窗 0 < x ≤ 1 天、延時 0 ≤ x ≤ 1 天、速率與電流要大於 0、
    判定的轉速 / 風速門檻不能是負的，其他沒有特別列的 |x| ≤ 1e6（`input_checks._SPEC_BOUNDS`）。
    `test_every_numeric_spec_field_has_finite_bounds` 擋新欄位沒有上下限；`test_every_spec_value_the_checks_accept_runs_in_the_farm`
    把每個欄位設成上下限的值（約 166 組），在風場引擎裡以 dt 5 s 跑 60 步、風速 4 / 12 / 30 m/s 輪流，不能有例外或非有限的輸出
    （約 11 秒）。另外在這台用 600 步 × 699 組跑過一次（469 秒，沒有失敗；不進 CI）。
  - 測試計畫以前先佔批次的位子才檢查步長：先找計畫（404）、檢查時長與步長（400），再佔位子。
  - 很大的整數（`10**400`）`float()` 時丟 `OverflowError`，以前 500：`is_number` 當成不是數字（收 dict 的 400、Pydantic 的 422）。
  - `knows_turbine` 只看 SQLite 的熱層、也算情境的列：只改說明（歷史與匯出也只讀熱層，結果一致）。
- **-09（`232b978`）**：`start()` 等 5 秒逾時放棄之後，背景執行緒才綁好的埠沒有人關，留下一個在監聽的 server。現在監聽成功之後
  才公布（迴圈、server、`running`，在 `_publish_lock` 裡），每次 `start()` 一個 `cancelled`，放棄的那一次自己關掉；Live 執行緒
  每一步只讀一次 `modbus_server`。測試把 listen 放慢到 0.3 秒、逾時設 0.05 秒：舊的程式留下監聽的埠，新的不會。
- **-03（`a049cef`）**：Windows 與 macOS 預設的檔案系統不分大小寫，`Alpha` 和 `alpha` 會是同一個資料夾、兩座風場共用一個 DB。
  建立、複製時不分大小寫比對（NFC ＋ casefold，`farm_id_key`）→ 409（`FarmIdConflict`，在動任何檔案之前）；Windows 的裝置名稱
  （CON、PRN、AUX、NUL、COM0–9、LPT0–9，含上標 ¹²³，不分大小寫）→ 400。ID 的字元照舊是 `[\w-]{1,64}`（可以有中文）。
  測試：新的 `modules/monitoring/tests/test_farm_id_conflict.py` 10 個、`tests/test_farm_id_must_be_registered.py` 44 → 61。
- **-04（`5972e28`）**：停用、重設密碼的「版本加一」以前是讀出帳號、加一、整筆寫回——伺服器與 `manage_users.py` 同時改時會少加
  一次；恢復帳號不加版本，這個欄位加上之前就停用的帳號（版本 0）恢復之後，停用前的 token（沒有 `ver`，當作 0）又能用。
  新增 `UserStore.update_account`：只改給的欄位，`end_sessions` 時在同一個 `UPDATE` 裡 `token_version + 1`；
  `manage_users.py` 的 set-password、activate、deactivate 都用它、都讓版本加一。測試：`test_account_revocation.py` 22 → 24、
  `test_manage_users_cli.py` +1（兩個行程同時改，版本 [0, 2, 3]）。
- **-05（`e406897`）**
  - 舊的請求晚回來的 401 會把剛登入的新 token 清掉（登入之後馬上又被登出）：`authFetch` 只在送出去的 token 還是現在的 token 時
    才當成登入失效。
  - 別的分頁登入、登出、換人時，這個分頁的 token 換了、畫面上的人沒換：`AuthProvider` 在 token 改變（`onAuthTokenChange`）與
    別的分頁改了身分（storage 事件）時從 localStorage 同步。
  - 重新整理時存著的登入可能已經停用：以前 App 先掛上、送出一串 API 才被 401 踢回登入頁。要求登入時先用 `/api/auth/me` 驗
    （`sessionChecked`），驗過才掛 App；`AuthGate` 以 `actor.id` 當 key，換人時整個 App 重掛、不留前一個人的畫面狀態。
  - 測試：authClient +2、useAuth +6、AuthGate +3。
- **沒有改的**（取捨，記下來）：`/ws/realtime` 在帳號資料庫讀不到時，連上那一刻以 1011 關閉、連線期間先不關（-04 的設計）；
  async 的路由裡同步查帳號（依 id 查一筆，很快）。

## 12. 瀏覽器實測（正式模式）

真的伺服器（`WMOM_AUTH_ENFORCE=true`）＋重新建置的 `frontend/dist`，Playwright（Chromium）23 項全部通過：

- 登入前只送 `GET /api/auth/mode`、只有登入頁（標題「登入 windMindOM」，沒有「連線階段已過期」「過渡期」「稍後再說」）。
- 員工與組長的選單只有 9 頁（沒有成本模型、報表、營運、故障模擬）；側欄寫「登入：陳技師 · 員工」、沒有身分切換器。
- 建立工單的精靈與派工對話框都是下拉選單（林技師、陳技師、王組長；不含總務與管理員），派工對話框的「目前身份」是登入的帳號。
- 重新整理：先送 `/api/auth/mode` 與 `/api/auth/me`，驗過之後才送其他 API，還是同一個人。
- 用 `manage_users.py` 停用之後重新整理：直接回到「連線階段已過期」的登入頁，只送了登入相關的請求。
- 另一個分頁登入（林技師）與登出：這個分頁不用重新整理就跟著換。
- 頁面沒有 JavaScript 錯誤；伺服器的 log 沒有 ERROR。截圖逐張看過。

## 13. 下次怎麼接手

- 2026-12-10 測試找到的 14 個問題：高的 2 個（-02、-13）與中的 7 個都修了。還開著：
  - **-16**（medium）：帳號內其他看得到故障情境的地方（歷史事件的「Fault injected」、`scadaTags` 的模擬器內部量、
    測試計畫清單、情境掛載的故障事件）。要先定政策——建議比照 -02 只給主管與管理員；機組詳情頁的疲勞 / 剩餘壽命要給誰看
    也一起決定（DEC-20261213-01 的「不做」）。
  - 低的 5 個：-10（領料單送簽被拒留下簽核鏈、明細接受不存在的料件——重跑時 W-06b、N-07 照舊失敗）、-11（全新資料夾第一次開機
    搬走程式目錄裡測試留下的空資料庫——重跑時又碰到，見 §10）、-12（pypdf 7.x）、-14（回填中重啟後的說明）、-15（記憶體隨資料日
    上升，要一段 14 個資料日以上不重啟的長跑）。
- 其他：WMOM-20261207-03（低風速 1 ↔ 2 來回，先查手冊）、WMOM-20261206-01（回答文字的判定和人的判定對照，要有學生的回答）、
  WMOM-20261202-03（H127，等材料）；WMOM-20261129-02（手冊 QA 答案，等劉老師確認）。
- 新增只給主管的頁面要加進 `utils/roleAccess.ts` 的 `SUPERVISOR_ONLY_VIEWS`；App 一開就會送請求的 provider 要放進 `AuthGate`
  裡面；新增「之後舊的 token 不該再用」的帳號操作走 `UserStore.update_account(..., end_sessions=True)`（版本在資料庫裡加）；
  新增設定類端點照 `server/input_checks.py` 的寫法，`TurbineSpec` 新增數字欄位要在 `_SPEC_BOUNDS` 給上下限（不給就是
  |x| ≤ 1e6，而且上下限的值要在風場裡跑得起來，測試會擋）；新增會重建模擬器的路走 broker 原本的路（Modbus 跟著 broker）；
  前端新增會依登入身分給不同資料的狀態，換人時要跟著換（`AuthGate` 以 `actor.id` 重掛）。這些都寫進 CLAUDE.md §10 了。
- 兩組 API 測試程式不在 repo（測試帳號的密碼寫在案例裡，見測試報告的附錄 B）。下次重寫或重跑時，把 §10 列的預期改動帶進去。
