# windMindOM — Issues

> 本檔案是 windMindOM 的單一 source of truth issue tracker。
> 所有工作都從這裡認領；新工作請開新 issue 並寫進來。
> Issue ID 格式：`WMOM-{YYYYMMDD}-{NN}`。模板見 `templates/issue-template.md`。
>
> Status 流轉：`open → in_progress → done`（或 `blocked`）。
> 每次 session 開工 / 結尾，請更新 issue status 與下方統計表。

---

## 統計

| Status | Count |
|--------|------|
| open | 23 |
| in_progress | 3 |
| blocked | 0 |
| deferred | 2 |
| done | 223 |
| **total** | **251** |

最後更新：2027-01-02（**WMOM-20270102-09 done**：功能測試與三分鐘示範影片——15 個頁面與手機 33 步、端點權限與對外介面 16 項、領料 10 項、題庫交付 4 項、3D 11 項、研究台 7 項都通過；報告 `docs/test-reports/2027-01-02-functional-test/README.md`。找到的畫面問題開了 -10 ～ -13。open 23 / in_progress 3 / deferred 2 / done 223 = 251）。

前次更新：2027-01-02（**WMOM-20270102-02 done**（DEC-20270102-02）：研究台的第二張題目卡「偏航：把尾流推開」——上風的風機轉開幾度，整座風場多發還是少發，PyWake 與 FLORIS 各兩種設定列成範圍，標「教學用」；結果能畫在 3D 的風機上，轉開的機艙真的轉開。新開 -07（每台各轉各的角度）、-08（和 FarmConners 公布的比對）。open 19 / in_progress 3 / deferred 2 / done 222 = 246。詳見 `work-logs/2027-01/2027-01-02-yaw-card.md`）。

前次更新：2027-01-02（**WMOM-20270102-04 done**：研究台的結果畫在 3D 的風機上——排列就是 3D 的場址時，打開結果按「在 3D 上看」，每台的機身與地面光圈依少發多少上色、標籤寫數字。已經匯入過 3D 頁的電腦升級後要再匯入一次。回放檔的部分另開 -06。open 18 / in_progress 3 / deferred 2 / done 221 = 244。詳見 `work-logs/2027-01/2027-01-02-results-on-3d.md`）。

前次更新：2027-01-02（**WMOM-20270102-01 done**（DEC-20270102-01）：研究台與第一張題目卡「尾流與排列」——選排列、機型、風就能算，兩個開源引擎（PyWake、FLORIS）一起算、每次都存下來可以重跑，和 IEA 740-10 參考風場公布的年發電量差 0.30 %；側欄「研究台」和 3D 的研究模式都打得開，引擎用 `tools/setup_research_engines.py` 安裝。新開 -02 ～ -05（偏航卡、出海等待卡、結果畫在 3D 上與匯出回放、風場自己的風）。open 18 / in_progress 3 / deferred 2 / done 220 = 243。詳見 `work-logs/2027-01/2027-01-02-research-bench.md`）。

前次最後更新：2026-12-29（**WMOM-20261229-01 done**（DEC-20261229-01）：正式的 3D 風場入口——打開就是目前的風場，每台機組照自己的轉速、葉片角、機艙方向轉，顏色是 PLC 看得到的狀態，點機組看讀值、事件碼、工單與準備卡，服務車開到施工中的那台；另有開發、研究兩種模式。3D 頁由匯入工具放在部署的電腦上，要登入、不需要外網。新開 -02（維修動畫依警報碼挑）。open 14 / in_progress 3 / deferred 2 / done 219 = 238。詳見 `work-logs/2026-12/2026-12-29-3d-entrance.md`）。

前次最後更新：2026-12-24（**WMOM-20261224-01 done**：啟動說明的示範帳號密碼與角色改正（都是 `demo1234`）；`start_servers.ps1` 埠被佔用時會關掉自己的視窗，改成問過再關佔用的程式；加尾流測試程式 `tools/wake_test.py`。open 13 / in_progress 3 / deferred 2 / done 218 = 236。詳見 `work-logs/2026-12/2026-12-24-startup-fixes.md`）。

前次最後更新：2026-12-23（**WMOM-20261223-02 done**（DEC-20261223-02）：即時風場的尾流照風場自己的座標與機型的轉子直徑算。風場可以存座標（`layout`，公尺或經緯度，下一次啟動生效）；沒有座標的照舊用內建排列、間距改以轉子直徑為單位，Z72 逐位元不變、範例資料包不用重建。13 台 Z72 陸域場址西風 10 m/s 少發 22.9 % → 5.8 %；IEA 740-10-MW 參考風場的年發電量 +1.44 % / +0.96 %。劉老師同意 DEC-20261223-01 的方向（windMindOM 前面做 3D 入口，課堂版留在 claude.ai）。新開 **WMOM-20261223-10**（自然陣風的方向與提早結束，low）；審查時確認的三個舊問題開 **-11**（風場的文字與 profile 欄位沒檢查，`NaN` 會讓風場清單讀不到）、**-12**（切換風場和產生情境同時送到會寫錯風場）、**-13**（設定頁從 OPC DA 換回模擬沒有送出去），都是 low。-08 另一個工作階段在做，改 in_progress。open 13 / in_progress 3 / deferred 2 / done 217 = 235。詳見 `work-logs/2026-12/2026-12-23-wake-from-farm-coordinates.md`）。

前次最後更新：2026-12-23（**WMOM-20261223-09 done**：偶爾失敗的前端測試 `AuthGate.test.tsx`——畫面出現了、掛上的次數還沒加上去就檢查，改成等它；只改測試。open 11 / in_progress 2 / deferred 2 / done 216 = 231。詳見 `work-logs/2026-12/2026-12-23-authgate-flaky-test.md`）。

前次最後更新：2026-12-23（**WMOM-20261223-01 done**（評估，DEC-20261223-01）：3D 風場頁和 windMindOM 可以整合，建議在現有系統前面做 3D 入口、先不另外做一個新的系統介面，見 `docs/architecture/3d-interface-evaluation.md`；新開 -02 ～ -08（尾流座標、尾流對控制的反應、內建風況、離岸成本模型、非 Z72 機型的疲勞參考值、額定以下葉片角不影響發電量、即時狀態欄洩漏答案））

前次最後更新：2026-12-21（**WMOM-20261220-01 done**（DEC-20261221-01）：自動偏航從 PRE-PRODUCTION 起就開，對準了才進 START PRODUCTION（手冊 §6.8.1.1、p.46、p.61）——4 / 5 / 6 都對風；開始轉要 5 秒平均風速 ≥ 3.5 m/s、60 秒平均 ≥ 3.0 m/s，已經在轉的轉到對準為止；4 → 5 加「Yaw angle OK」（偏差在死區 ±15° 內、沒有在轉）；卡在 4 等風夠開始轉也算等風；對風中轉子不轉起來（不擋的話強風時轉子在 4 空轉到額定轉速）。偏 90° 的起動 14 → 約 199 秒、併網時偏差 90° → 約 4°；死區內的起動照舊；發電中的偏航不變；健康風場沒有 PLC 事件（dt 1 / 5 s）。範例資料包 02 / 03 / 05 重建（05 的事件 150 → 142、標準答案不變）；故障出勤卡的離線重播重點訊號被標出 65 % → 71 %。新開 **WMOM-20261221-01**（偏航在差約 4° 時就停，low）。open 4 / in_progress 2 / deferred 2 / done 214 = 222。詳見 `work-logs/2026-12/2026-12-21-auto-yaw-start.md`）。

前次最後更新：2026-12-20（**WMOM-20261207-03 done**（DEC-20261220-01）：風小時不停機，照手冊的起停順序——STANDBY 在原地等風、不因風小退回 SHUTDOWN；PRE-PRODUCTION / START PRODUCTION 風小時在原地等（葉片在起動位置 30°）；發電中風小時回到 START PRODUCTION 等風（6 → 5），不跑正常停機（手冊 §6.8.1.1、p.61–62）。重現的每台每小時狀態轉換 61 / 74 / 19 / 6 → 4 / 7 / 4 / 3 次（平均 2.5 / 3.0 / 3.5 / 4.0 m/s），發電量沒有變少；範例資料包 03 事件 291 → 109 筆、標準答案不變。新開 **WMOM-20261220-01**（起動中自動偏航，low）。open 4 / in_progress 2 / deferred 2 / done 213 = 221。詳見 `work-logs/2026-12/2026-12-20-low-wind-states.md`）。

前次最後更新：2026-12-17（**WMOM-20261210-16 done**（DEC-20261217-01，政策照建議先做、劉老師還沒確認）：強制登入時，模擬器知道、真實 SCADA 不知道的東西（故障情境、注入與修復的紀錄、模擬器內部量、風況 / 電網設定、可用率的分類、題庫）只給主管與管理員，其他角色和對外 API 同一條線；規則都在 `server/answer_access.py`，守門測試走整個 app 的每一個 `GET`。**WMOM-20261210-10 / -11 / -12 / -14 done**：領料單送簽被拒不留簽核鏈、明細的料件要存在；空的舊資料庫不搬成 legacy 風場；手冊的核對改用 pypdf 7（15 句摘錄與文件編號改回手冊印的連字號）；回填中重啟後說明「接著回填」。新開並完成 **WMOM-20261217-01**（即時模擬從頭開始要主管）。**WMOM-20261210-15 done**：記憶體隨資料日上升不是洩漏，是 glibc 留著沒還的空閒記憶體——保留期之後 `malloc_trim`，新舊對照（各 3 台、回填 7 天）熱資料滿了之後舊版每天的中位數 394 → 438 MB、新版 335–361 MB 不往上；`MALLOC_ARENA_MAX=2` 沒有幫助。open 4 / in_progress 2 / deferred 2 / done 212 = 220。詳見 `work-logs/2026-12/2026-12-17-answer-visibility-and-low-issues.md`）。

前次最後更新：2026-12-13（**WMOM-20261210-03 ～ -09 done**（DEC-20261213-01 ～ -03）：`farm_id` 只收登錄過的風場、新風場的 ID 不分大小寫不能重複；停用、恢復、重設密碼之後舊的 token 馬上失效（每次驗 token 查帳號、token 帶登入版本、版本在資料庫裡加）；正式模式的前端以登入的帳號為準、登入前只顯示登入頁、派工改成選人、選單依角色、跟著別的分頁換人；設定類端點檢查輸入（機組規格每個數字欄位都有上下限）；拿掉每次都 500 的風場匯出；即時的歷史不含情境；Modbus 位址對齊、歸 broker 管。2026-12-10 的兩組 API 測試程式全部重跑（第一組只剩跟著產品改的預期、第二組 94 / 2——剩下的兩個是 -10），正式模式的瀏覽器實測 23 項通過。open 10 / in_progress 2 / deferred 2 / done 205 = 219。詳見 `work-logs/2026-12/2026-12-13-fix-medium-issues.md`）。

前次最後更新：2026-12-10（**WMOM-20261210-02 / -13 done**（DEC-20261210-01）：強制登入時 `/ws/realtime` 要登入的 token（第一則訊息或 `Authorization` 標頭，不放網址——uvicorn 會把網址寫進 log），沒有 / 無效 / 到期以 4401 關閉；`activeFaults` 與 `GET /api/faults/active` 只給主管與管理員。故障修好時補回它消耗掉的物理狀態（`REPAIR_RESTORES`，冷卻故障補冷卻水），端到端 4 個模擬天完工後再跳從 36 次降到 0。新開 **WMOM-20261210-16**（帳號內其他看得到故障情境的地方）。open 17 / in_progress 2 / deferred 2 / done 198 = 219。詳見 `work-logs/2026-12/2026-12-10-fix-realtime-auth-and-coolant.md`）。

前次最後更新：2026-12-10（**WMOM-20261210-01 done**：完整功能測試——自動化測試、API 功能測試 170 個案例、操作介面 13 頁＋示範影片的 34 步、即時介面、長時間運轉（9.3 個模擬天、停機 5 次都從存檔接著跑，資料沒有缺漏）、備份與還原；報告與示範影片在 `docs/test-reports/2026-12-10-full-functional-test/`。新開 **WMOM-20261210-02 ～ -15**（高 2：-02 `/ws/realtime` 不用登入、-13 冷卻故障修好後冷卻水沒補回；中 7；低 5），`pypdf` 釘 `<7`（-12）。open 18 / in_progress 2 / deferred 2 / done 196 = 218。詳見 `work-logs/2026-12/2026-12-10-full-functional-test.md`）。

前次最後更新：2026-12-07（**WMOM-20261207-01 done**：72 模擬小時長跑跑完——每台 26,022 筆讀值在 5 次停機〔24 h SIGTERM、48 h SIGKILL、兩次容器重啟＝斷電〕前後都連續、沒有重複；外部 RAG 助理收到的事件和 DB 重建的逐筆相同；找到並修了兩個錯誤：重啟後換成另一座空風場〔舊資料庫遷移，`test_legacy_db_migration.py`〕、事件快照的保留期看實際時間〔`test_snapshot_retention_follows_the_data_clock`〕；實測數字寫進部署文件 §8.2 / §10。**WMOM-20261207-02 done**（DEC-20261207-01）：長期運轉的部署流程 `docs/deploy/long_term_deployment.md`〔Windows＋NSSM / Docker Compose / Linux systemd〕與範本 `deploys/`、部署修正與工具。新開 **WMOM-20261207-03**〔低風速時 1 ↔ 2 來回〕。open 4 / in_progress 2 / deferred 2 / done 195 = 203。詳見 `work-logs/2026-12/2026-12-07-long-run-and-deployment.md`）。

前次最後更新：2026-12-06（**WMOM-20260505-27 / -26 / -28 done**（DEC-20261206-02 / -03）：電網保護改由併網點的保護電驛判定（27 / 59 / 81 / 51＋後備 51B，動作時間和步長無關，事件碼用真實的 ARU 碼，多了 465 / 476）；資料包多 8 個真實 tag（變頻器狀態、併網側電流、電網頻率），合約 1.8；單齒缺陷只做模型層與主管端點。前次：**WMOM-20260505-25 done**：機組詳情頁「載荷 / 疲勞」分頁加上疲勞警報時間軸：塔架 / 葉片的警報等級什麼時候變的、前後等級、當時估的剩餘壽命，新的在前；新端點 `GET /api/turbines/{id}/fatigue-alarms`（任何登入者，只給管理端）、`query_events` 多一個 `event_type` 篩選。母 issue 的 Part A / B / C 與時間軸都做了；各頻帶的 A–D 區門檻曲線與 crest / kurtosis 趨勢沒做（後端只給 1P 的門檻）。open 6 / in_progress 2 / deferred 2 / done 190 = 200。詳見 `work-logs/2026-12/2026-12-06-fatigue-alarm-timeline.md`）。

前次最後更新：2026-12-06（**WMOM-20261202-02 done**（DEC-20261206-01）：Z72 是直驅、沒有齒輪箱：資料包 / 回放 / OPC UA / 對外 API 的 8 個齒輪箱欄位留著（刪欄位要升合約主版本），tag 字典的 `note` 與 OPC UA 節點的說明註明不帶資訊、下一個主版本拿掉；前端機組詳情頁在直驅機型不顯示齒輪箱的健康分數、齒輪嚙合頻帶、GMF 與邊帶。範例資料包重建（讀值逐欄相同）。open 7 / in_progress 2 / deferred 2 / done 189 = 200。詳見 `work-logs/2026-12/2026-12-06-gearbox-tags.md`）。

前次最後更新：2026-12-06（**WMOM-20261202-05 done**：回答文字的評分用真的 API 跑過——`--self-check 3` 12/12 通過（12 次呼叫約 80 秒）；範例資料包的基準回答 26 份（64 題）要點答對率 19.6 %、依事件碼平均 20.8 %，沒有講錯、沒有評不出來的、沒有動用 fallback；不用快取重評一次，239 個要點的判定 237 個相同、答對率一樣；26 份輸入 90,451、輸出約 20,500–20,900 token，一份平均輸入約 3,480、輸出約 800；照 `claude-opus-5-5` 每百萬 token 輸入 4 美元、輸出 20 美元算，一份約 0.03 美元、100 份不同的回答約 3 美元。和人的判定對照另開 **WMOM-20261206-01**。open 8 / in_progress 2 / deferred 2 / done 188 = 200。詳見 `work-logs/2026-12/2026-12-06-llm-grading-live.md`）。

前次最後更新：2026-12-03（**WMOM-20261126-11 done**（WAL 不縮，DEC-20261203-02）：保留期的刪除改成分批——每個交易每台機組各刪最舊的幾列、全部機組一起往前走、合計最多 2000 列；開風場 DB 的每條 connection 設 `journal_size_limit`＝64 MB；儲存統計多列 `wal_size_mb`。重現的 WAL 峰值 1108 MB → 6.4 MB。open 8 / in_progress 2 / deferred 2 / done 187 = 199。詳見 `work-logs/2026-12/2026-12-03-wal-size.md`）。

前次最後更新：2026-12-03（**WMOM-20261126-08 done**（彙整表，DEC-20261203-01）：1 分鐘 / 10 分鐘彙整表改成只收即時風場、依資料時鐘、只彙整已收齊的時段、一台機組一個時段一列（覆寫）；舊的彙整資料開檔時丟掉重建。做的時候發現風場總覽的長時間趨勢圖把全場功率放大了幾十倍——新開 **WMOM-20261203-01** 並一起修掉（改讀彙整表、視窗依風場時鐘、6H / 7D 問對範圍）。open 9 / in_progress 2 / deferred 2 / done 186 = 199。詳見 `work-logs/2026-12/2026-12-03-aggregates-and-farm-trend.md`）。

前次最後更新：2026-12-02（**WMOM-20261126-10 done**（持續的警報開工單，DEC-20261202-06）：同一個 A 級警報在過去 24 小時內成立的時間累計 ≥ 4 小時、機組沒有未結案的工單時，運維閉環開一張一般優先的故障維修工單；同一台機組同一個警報碼一天最多一張；設定 `alarm_orders`、`/api/operations/alarm-orders`、營運頁多一張卡。open 10 / in_progress 2 / deferred 2 / done 184 = 198。詳見 `work-logs/2026-12/2026-12-02-alarm-work-orders.md`）。

前次最後更新：2026-12-02（**WMOM-20261202-04 done**（回答的文字用 Claude 評，DEC-20261202-05）：`examples/rag_starter_kit/grade_event_answers.py`——逐個答案要點判定講到 / 部分 / 沒講到 / 講錯、相同的回答只評一次（快取）、回答當資料、評不出來不算分；答案檔格式 1.1。**真的 API 還沒跑過**（開發環境拿不到金鑰），新開 **WMOM-20261202-05**（驗證、量費用、抽查校準）。劉老師：H127 是下風式 5.2 MW、原型是日立的機型，記進機型設定檔的設計。open 11 / in_progress 2 / deferred 2 / done 183 = 198。詳見 `work-logs/2026-12/2026-12-02-llm-grading.md`）。

前次最後更新：2026-12-02（**WMOM-20261129-01 done**（工單的時間用風場時鐘，DEC-20261202-04）：`modules/workflow/clock.py`、`DataBroker.farm_clock`、建立時間不往回；對外 API 文件 §3.9 / §5 改掉「工單的時間是實際時間」。open 11 / in_progress 2 / deferred 2 / done 182 = 197。詳見 `work-logs/2026-12/2026-12-02-work-order-farm-clock.md`）。

前次最後更新：2026-12-02（**WMOM-20261202-01 done**：非 Z72 的三組機型參數在風場裡跑得起來了——風場電網的額定值跟著機型、`update_spec` 補上電氣 / 頻譜振動 / 疲勞三個子模型；機型名稱由存的參數比對回來、session 記實際的機型；前端自訂電網的預設值改帶額定值。open 12 / in_progress 2 / deferred 2 / done 181 = 197。詳見 `work-logs/2026-12/2026-12-02-presets-in-farm.md`）。

前次最後更新：2026-12-02（劉老師的決定，DEC-20261202-03：下一個機型 H127；手冊 QA 答案檔給學生〔已放進 kit〕；回答的文字用 LLM 自動評，新開 **WMOM-20261202-04**；WMOM-20261202-01 與 WMOM-20261129-01 接著做。open 13 / in_progress 2 / deferred 2 / done 180 = 197）。

前次最後更新：2026-12-02（**WMOM-20261129-04 done**（機型設定檔的設計，DEC-20261202-02）：`docs/architecture/turbine-type-profile.md`——風場分三層、機型知識層整層換、以保護規則表為中心、三個等級、分階段；盤點時發現非 Z72 的機型參數組在風場裡跑不起來，新開 **WMOM-20261202-01**（電網跟著機型＋存下機型名稱）、**-02**（直驅的 Z72 輸出齒輪箱的 tag）、**-03**（階段 1：Z72 整理成第一個設定檔，等確定第二個機型）。open 12 / in_progress 2 / deferred 2 / done 180 = 196。詳見 `work-logs/2026-12/2026-12-02-turbine-type-profile.md`）。

前次最後更新：2026-12-02（**WMOM-20261129-03 done**（事件題目與評分工具，DEC-20261202-01）：答案檔格式 `event_answers.jsonl` 1.0〔`docs/integration/event_questions_v1.md`〕、評分程式 `examples/rag_starter_kit/score_events.py`〔第 1 層對手冊 QA 答案檔、第 2 層沿用 `score.py`〕、只查 Appendix C 的基準、即時風場的標準答案匯出 `GET /api/operations/live-ground-truth`。open 10 / in_progress 2 / deferred 2 / done 179 = 193。詳見 `work-logs/2026-12/2026-12-02-event-questions.md`）。

前次最後更新：2026-11-29（外部 RAG 驗證的三層用途討論，DEC-20261129-04：新開 WMOM-20261129-02〔手冊 QA 答案檔，in_progress〕、-03〔事件題目與評分工具〕、-04〔機型設定檔〕。open 11 / in_progress 2 / deferred 2 / done 178 = 193）。

前次：2026-11-29（**WMOM-20261127-06 done**：例行巡檢卡的葉片項看 1P 振動——除以轉速²、和自己 7 天前比（固有不平衡抵掉），6 小時與最後 1 小時都高 15% 以上才算；用歷史回填產生 8.5 天資料驗證：健康 0/160、沒有警報的結冰 / 變槳不平衡 57/57；卡片 1.5，DEC-20261129-03。open 9 / in_progress 1 / deferred 2 / done 178 = 190。詳見 `work-logs/2026-11/2026-11-29-blade-1p-own-baseline.md`）。

前次：2026-11-29（**WMOM-20261126-02 done**：歷史回填——Live 迴圈的時鐘從過去起跑、全速補到現在（每步 1 秒、14 台約 70 倍），讀值、事件、工單、故障紀錄、準備卡都和即時運轉一樣產生、依時間順序寫進去；回填中重啟接著補；可在起跑前套用實測風況；`POST/GET /api/operations/backfill`、`WMOM_BACKFILL_DAYS`、營運頁卡片，DEC-20261129-02。新開 WMOM-20261129-01（工單時間用風場時鐘）。open 10 / in_progress 1 / deferred 2 / done 177 = 190。詳見 `work-logs/2026-11/2026-11-29-history-backfill.md`）。

前次：2026-11-29（**WMOM-20261126-04 done**：電網 recovery profile 的起點改用模擬時間——設定時只標記待定、下一次取值用那一步的模擬時間定；故障的注入時間也是模擬時間；電網模型與故障引擎不再讀實際時間。修正前模擬時間比實際時間早 1 小時，第一步算出 29 Hz / −7338 V；帶 recovery 的批次實際時間差 30 秒資料就不同。open 10 / in_progress 1 / deferred 2 / done 176 = 189。詳見 `work-logs/2026-11/2026-11-29-grid-sim-time.md`）。

前次：2026-11-29（**WMOM-20261127-09 done**：準備卡認得只有 10 分鐘資料——卡片從讀值量取樣間隔（`signals.data_resolution_s`），過期的門檻＝一個取樣間隔＋5 分鐘，取樣間隔 ≥ 60 秒時標 `coarse_data`（不算降級）、卡上多一句說明；卡片 1.4，兩種卡共用；重播只有 10 分鐘統計時過期 10 → 0、標示資料有問題 76% → 59%（剩下是資料包太短沒有基準、同場機組太少），DEC-20261129-01。統計表原本停在 13 / 171 / 187，逐條核實後改正。open 11 / in_progress 1 / deferred 2 / done 175 = 189。詳見 `work-logs/2026-11/2026-11-29-ten-minute-cards.md`）。

前次：2026-11-27（**WMOM-20261127-08 done**：故障出勤卡 階段 A——盲測版資料包離線重播、用標準答案自動評分（同一個 `build_fault_card`）；7 個範例資料包 29 次出勤：有故障的重點訊號被標出 65%（5 台以上的資料包 8/11）、沒有故障時誤判 0/12（干擾自己的訊號不算誤判）、電網事件 100% 列出同場同碼、手冊 100%；缺測 / 讀值晚到 / 重複 / 只有 10 分鐘統計四種資料條件；護欄測試，DEC-20261127-11。新開 WMOM-20261127-09（卡片認得只有 10 分鐘資料）。open 12 / in_progress 1 / deferred 2 / done 174 = 189。詳見 `work-logs/2026-11/2026-11-27-fault-card-stage-a.md`）。

前次：2026-11-27（**WMOM-20261126-07 done**：風場事件（電網電壓驟降、頻率越界、風向快速變化）在即時模擬裡依機率發生——和故障產生器同一套機制、自己的亂數、固定抽樣次數，事件期間覆寫電網 / 風向、結束復原，沒有事件時讀值逐位元不變；不對外的故障紀錄每台機組記一筆 nuisance；跳機開的工單答案標出風場事件，準備卡的「同場同時同碼」與 `false_escalation` 有資料；`GET/PUT /api/operations/farm-events`、營運頁加設定卡，預設關，DEC-20261127-10。open 11 / in_progress 1 / deferred 2 / done 173 = 187。詳見 `work-logs/2026-11/2026-11-27-live-farm-events.md`）。

前次：2026-11-27（**WMOM-20261127-07 done**：RUL 回饋與成本表確認——工單換掉的零件耗損從換新起算，故障產生器的發生率跟著降；本風場由工單修好的故障以可信度加權回饋 K13 故障率（先驗 14 機組年，只改模擬器有對應情境的元件），`GET /api/operations/failure-rates`、`POST /api/cost/monte-carlo/empirical`（永遠強制的主管），營運頁加故障率回饋表，DEC-20261127-09；陸域成本、修復等級、K13 元件對應共 60 列整理成確認頁，劉老師全部同意、設定檔的值不變。open 12 / in_progress 1 / deferred 2 / done 172 = 187。詳見 `work-logs/2026-11/2026-11-27-rul-feedback.md`）。

前次：2026-11-27（**WMOM-20261127-02 done**（第 1 點）：仿真風場的設備與固定成本——駐場技師年薪與設備年費依運轉天數攤、工單工時已含在年薪裡不另算、拆大件的修復另記吊車動員，DEC-20261127-08；收支端點、月報、營運頁同一套算法。RUL 回饋與成本表確認另開 WMOM-20261127-07。open 13 / in_progress 1 / deferred 2 / done 171 = 187。詳見 `work-logs/2026-11/2026-11-27-fixed-costs.md`）。

前次：2026-11-27（**葉片 1P 振動試算**：照「和同場比」的做法沒有效果（各台固有不平衡 ±25%、結冰讓轉速下降抵掉 1P 的增加），沒有加；改成和自己一週前比需要 8 天以上的長跑驗證，開 WMOM-20261127-06。open 13 / in_progress 1 / deferred 2 / done 170 = 186。詳見 `work-logs/2026-11/2026-11-27-blade-1p-trial.md`）。

前次：2026-11-27（**WMOM-20261127-05 done**：例行巡檢卡看得到沒有警報的偏航失準——功率曲線試算後分不出來（健康機組彼此差 ±5–10%），改用 3P 振動頻帶加進「機艙頂氣象感測器與對風」，DEC-20261127-07；兩份長跑資料重做卡片：偏航失準從第 9 排到第 1、有故障 5/5、沒有故障 0/9 與 0/52 誤報。open 12 / in_progress 1 / deferred 2 / done 170 = 185。詳見 `work-logs/2026-11/2026-11-27-inspection-card-yaw.md`）。

前次：2026-11-27（**WMOM-20261127-04 done**（1–4 點）：例行巡檢卡 1.3——量測扣掉運轉點再和同場比、兩種比法與兩段時間都偏同一邊才算、偏航死區內算正常、已處理過的事件不算分、`no_evidence` 改成真的沒有證據，DEC-20261127-06；兩份長跑資料重做卡片，誤報 6/9 → 0/9、30/52 → 0/52。第 5 點（看不到偏航失準）另開 WMOM-20261127-05。open 13 / in_progress 1 / deferred 2 / done 169 = 185。詳見 `work-logs/2026-11/2026-11-27-inspection-card-false-attention.md`）。

前次：2026-11-27（**完整測試檢查**：全套 backend 2633 passed / 7 skipped / 1 xfailed、frontend 1538 passed；真伺服器 14 台、故障產生器＋維修班＋自動定檢全開跑 48 模擬小時——每台一張自動定檢、三個注入的潛伏故障與一個只響警報的故障都由定檢修掉、正常重啟與 kill -9 後讀值 0 重複 0 缺口、log 0 錯誤、外部助理沒拿到答案。例行巡檢卡的誤報（沒有故障的 9 張有 6 張標了注意）開 WMOM-20261127-04。open 13 / in_progress 1 / deferred 2 / done 168 = 184。詳見 `work-logs/2026-11/2026-11-27-full-check.md`）。

前次：2026-11-27（**WMOM-20261127-03 done**：仿真風場的自動定檢計畫——每台機組一個依風場時鐘到期的定檢排程（預設 182 天、全場錯開），到期開定檢工單；已有未結案的定檢工單不再開；人工排程器（實際時間）不碰這些排程；潛伏故障由定檢修掉；營運頁加設定卡，DEC-20261127-05。open 12 / in_progress 1 / deferred 2 / done 168 = 183。詳見 `work-logs/2026-11/2026-11-27-inspection-plan.md`）。

前次：2026-11-27（**WMOM-20261126-05 done**：例行巡檢卡——固定的 11 項檢查清單，依看得到的證據排順序（30 天的警報 / 跳機、量測偏離、未結案的故障維修工單），潛伏的故障也會把那一項排到前面；定檢 / 預防保養工單建立時產生，卡片 1.2，前端顯示，DEC-20261127-04。另開 WMOM-20261127-03（依風場時鐘定期開定檢工單）。open 13 / in_progress 1 / deferred 2 / done 167 = 183。詳見 `work-logs/2026-11/2026-11-27-inspection-card.md`）。

前次：2026-11-27（**WMOM-20261127-01 done**：側欄新增「營運」頁——收支與可用率、自動運轉（故障產生器、模擬維修班）、實測風況（匯入、套用、刪除、回到模型），只用既有的端點；設備與固定成本、RUL 回饋、修復等級表確認拆到 WMOM-20261127-02。open 13 / in_progress 1 / deferred 2 / done 166 = 182。詳見 `work-logs/2026-11/2026-11-27-operations-page.md`）。

前次：2026-11-27（**WMOM-20261125-07 done**（EPIC-SF 第 7 項，DEC-20261127-03）：實測風況匯入——CSV 匯入、存在風場 DB、套用後風場依實測序列運轉（重播 / 絕對時間、播完循環 / 停住 / 回到模型），手動設定優先、模型在底下照跑、批次可重現。**EPIC-SF 七項全部完成**。open 13 / in_progress 1 / deferred 2 / done 165 = 181。詳見 `work-logs/2026-11/2026-11-27-measured-wind.md`）。

前次：2026-11-27（**WMOM-20260504-11 done**（EPIC-SF 第 6 項，DEC-20261127-02）：仿真風場的收支——發電收入與停機少收的錢由運轉狀態紀錄 × 電價算；工單完工時人工與料件寫進成本帳本（每張一次、修復等級對應 K13 FTC、有領料單時料件不另算）；`GET /api/operations/finance`（主管）；月報加發電收入與淨額。另開 WMOM-20261127-01（設備與固定成本、RUL 回饋、前端畫面）。open 14 / in_progress 1 / deferred 2 / done 164 = 181。詳見 `work-logs/2026-11/2026-11-27-operations-finance.md`）。

前次：2026-11-27（**WMOM-20261126-09 done**：潛伏的故障〔嚴重度到頂、沒跳過機、沒有預期碼成立〕不佔機組的故障名額，故障產生器不再被卡住，DEC-20261127-01；例行巡檢修掉潛伏故障併進 WMOM-20261126-05。open 14 / in_progress 1 / deferred 2 / done 163 = 180。詳見 `work-logs/2026-11/2026-11-27-latent-faults.md`）。

前次：2026-11-26（**WMOM-20261126-01 done**：72 小時連續運轉測試——14 台、故障產生器＋模擬維修班開著、倍率 200、中間正常重啟與強制關閉各一次，最後 65 分鐘回到實際時間。伺服器三段 log 沒有錯誤、讀值每 10 秒、歸檔每日產生、記憶體每段持平；15 個自動產生的故障有 7 個走完開單 → 修好。修三個 bug（強制關閉後重複寫讀值、一次停機開兩張工單、修好後復位又跳一次），DEC-20261126-09。新開 -08（1 / 10 分鐘彙整表依實際時間、時段重複）、-09（潛伏故障佔著名額）、-10（持續警報不開單）、-11（WAL 不縮）。open 15 / in_progress 1 / deferred 2 / done 162 = 180。詳見 `work-logs/2026-11/2026-11-26-long-run-test.md`）。

前次：2026-11-26（**WMOM-20261125-06 done**（EPIC-SF 第 5 項，DEC-20261126-07 / -08）：即時模擬裡跳過機的故障不鎖機組（自動重啟、再跳、A039 封鎖）；機率式故障產生器（耗損提高發生率、亂數可重現）；不對外的故障紀錄（Live 版的標準答案）；模擬維修班（沒人處理時自動開工、完工、結案）。產生器與維修班預設關，用 `PUT /api/operations/fault-generator` / `/crew` 打開。風場事件的機率觸發另開 WMOM-20261126-07。open 12 / in_progress 1 / deferred 2 / done 161 = 176。詳見 `work-logs/2026-11/2026-11-26-fault-generator-and-crew.md`）。

前次：2026-11-26（**WMOM-20261126-06 done**：第 1–4 項的端到端情境測試（真伺服器、14 台）與找到的問題——準備卡的資料截止點改為建單之後第一批讀值（量測回路斷線的卡原本看不出異常）、每個訊號加最後一筆讀值（卡片 1.1）；操作員停機 / 維修模式的機組停好之後留在 SHUTDOWN（原本每 13 秒來回切狀態）；跳機鎖存自動解除查明是照手冊的行為、不改。DEC-20261126-06。open 12 / in_progress 1 / deferred 2 / done 160 = 175。詳見 `work-logs/2026-11/2026-11-26-scenario-test.md`）。

前次：2026-11-26（**WMOM-20261125-05 done**（EPIC-SF 第 4 項，DEC-20261126-05）：出發前準備卡——故障維修工單建立當下產生故障出勤卡（本次事件、近 7 天事件、相關訊號與同場對照、過往工單、手冊列的原因與處置），只用可觀測資料、以資料截止點為界、缺資料降級、不判定根因；卡片不可變，評分用的答案另存、只給主管；管理端與 `/field/` 都看得到；對外 API 1.2 加工單與準備卡兩個端點。沒有照規格做的：不引用知識庫（語料是對照故障情境寫的佔位內容）、不列料件（沒有對應表）。例行巡檢卡另開 WMOM-20261126-05（原本編 -04，和同一天另一個 session 開的電網 recovery profile 撞號，合併時改成 -05）。依 Status 列逐條核實：open 12 / in_progress 1 / deferred 2 / done 159 = 174。詳見 `work-logs/2026-11/2026-11-26-briefing-card.md`）。

前次：2026-11-26（**WMOM-20261126-03 done**：風況覆寫 / profile 的漸變起點改用模擬時間——風況模型不再讀實際時間，帶風況覆寫的批次在任何實際時間產生都逐位元相同（守門測試 `test_wind_setting_sim_time.py`）；既有的測試資料與七個範例資料包沒有變，沒有重建、沒有 DEC。新開 **WMOM-20261126-04**（電網 recovery profile 的起點也讀實際時間，open）。`_farm` 裡暫時固定 `wind_model.utc_now` 的那一行拿掉了。統計表先前停在 168，一併更正。open 12 / in_progress 1 / deferred 2 / done 158 = 173。詳見 `work-logs/2026-11/2026-11-26-wind-override-sim-time.md`）。

前次：2026-11-26（**WMOM-20261125-04 done**（EPIC-SF 第 3 項，DEC-20261126-04）：運維閉環——即時模擬的跳機自動開故障維修工單、工單開工讓機組進維修模式、完工才修好（完工即修好）、可用率 / 停機時數 / 少發的電由運轉狀態紀錄計算並接到月報；伺服器預設開（`WMOM_OM_LOOP`）。另開 WMOM-20261126-03（風況覆寫的漸變起點讀實際時間，批次不完全可重現；這次全套測試撞到一次才發現）。open 12 / in_progress 1 / deferred 2 / done 157 = 172。詳見 `work-logs/2026-11/2026-11-26-om-loop.md`）。

前次：2026-11-26（**WMOM-20261125-03-c done、母 issue -03 done**（EPIC-SF 第 2 項，DEC-20261126-03）：原始讀值預設留半年——最近 3 天在 SQLite、較舊的在每日 Parquet 檔，保留期可設定（`WMOM_RAW_RETENTION_DAYS` / `WMOM_RAW_HOT_DAYS`），對外 API 用同一個游標查兩層（API 1.1）；新開 WMOM-20261126-01（72 小時連續運轉測試）、-02（歷史回填）。open 12 / in_progress 1 / deferred 2 / done 156 = 171。詳見 `work-logs/2026-11/2026-11-26-tiered-storage.md`）。

前次：2026-11-26（**WMOM-20261125-03-a / -03-b done**（EPIC-SF 第 2 項前兩段，DEC-20261126-02）：Live 的模擬時鐘只往前走、寫入對齊 10 秒；狀態存檔與重啟續跑（`WMOM_LIVE_RESUME`）、開機自動啟動（`WMOM_AUTOSTART_SOURCE`）、產生情境不動到即時風場；母 issue -03 改 in_progress，剩 -03-c。open 10 / in_progress 2 / deferred 2 / done 154 = 168。詳見 `work-logs/2026-11/2026-11-26-live-clock-and-resume.md`）。
前次：2026-11-26（**WMOM-20261125-02 done**（EPIC-SF 第 1 項，DEC-20261126-01）：對外唯讀 API `/api/ext/v1`（九個 `GET`）與外部系統的 API 金鑰——金鑰不是角色、一律強制，只給 Live 的可觀測資料與警報，格式與盲測版資料包相同；管理走 admin 端點或 `tools/external_api_keys.py`；文件 `docs/integration/external_api_v1.md`；code review 的必須修（統計的窗結束判定）已修。實測發現寫進 -03。open 11 / in_progress 1 / deferred 2 / done 152 = 166。詳見 `work-logs/2026-11/2026-11-26-external-readonly-api.md`）。
前次：2026-11-26（**WMOM-20261125-08 done**：研究架構圖定稿（劉老師回覆「架構圖可以定稿」），收進 `docs/architecture/research-framework.md`。open 12 / in_progress 1 / deferred 2 / done 151 = 166）。
前次：2026-11-25 深夜（劉老師 2026-11-25 回覆「同意你的規劃」：開發順序、保留半年、REST 為主、外部身分用長效 API 金鑰對應唯讀角色，都確認；新增 **WMOM-20261125-08 研究架構圖**（in_progress，草稿 v0.1 已發布、待劉老師看過定稿）。open 12 / in_progress 2 / deferred 2 / done 150 = 166。詳見 `work-logs/2026-11/2026-11-25-research-framework-diagram.md`）。
前次：2026-11-25（**WMOM-20261125-01 done**（重新定位：仿真運維風場，DEC-20261125-01）：新主線 EPIC-SF，新增 WMOM-20261125-02 ~ -07（對外唯讀 API、長時間運轉的基礎、運維閉環、出發前準備卡、機率式故障產生器、實測風況匯入），成本一項沿用 WMOM-20260504-11；沒有程式變更。逐條解析 header 核實前值 open 6 / in_progress 1 / deferred 2 / done 149 = 158（統計表先前停在 157，一併更正）；本次 +6 open、+1 done：open 12 / in_progress 1 / deferred 2 / done 150 = 165。詳見 `work-logs/2026-11/2026-11-25-repositioning-decision.md`）。
前次：2026-10-26（**WMOM-20261021-08-d done**（EPIC-DS Phase 4-d 多重故障＋早期徵兆，DEC-20261026-01；母 issue -08 全部子項 done → done）：同機組多 case 歸屬不變＋新指標診斷精確率、早期徵兆 case 分開列；排程 `max_severity` 把故障壓在門檻下；範例資料包 07；合約 v1.7。open 6 / in_progress 1 / deferred 2 / done 149 = 158。詳見 `work-logs/2026-10/2026-10-26-multi-fault-early-signs.md`）。
前次：2026-10-25（**WMOM-20261023-01 done**（直驅 `WGEN_GnSpd` 偏離轉子轉速，DEC-20261025-01）：根因是傳動鏈扭轉的顯式 Euler 在批次子步 5 s 數值不穩定（二週期振盪、取樣看起來像 2.7 倍）；扭轉＋發電機轉速改以 ≤ 1 s 子步積分，dt 1 s 逐位元不變、批次資料改變，範例資料包重建；守門測試 14 種子 × 3 個 dt。open 6 / in_progress 2 / deferred 2 / done 147 = 157。詳見 `work-logs/2026-10/2026-10-25-gnspd-divergence.md`）。
前次：2026-10-23（**WMOM-20261021-08-c done**（EPIC-DS Phase 4-c 故障庫擴充，DEC-20261023-03）：7 個新情境（17 → 24）——變槳驅動過載 381 → 367、冷卻水泵磨耗 422 → 439、去離子樹脂耗盡 423 → 440、轉速感測器 029 / 風速計 230 / 風向標 1 卡住 231、沒有警報的靜態偏航失準；刪 `gearbox_overheat`；新增真實 tag `WROT_PtMotCurBl1-3`；`WCNV_IGCTWtrCond` 改為導電度；範例資料包 06；合約 v1.6；code review 後新開 WMOM-20261023-01（`WGEN_GnSpd` 長期偏離，既有問題）。open 7 / in_progress 2 / deferred 2 / done 146 = 157。詳見 `work-logs/2026-10/2026-10-23-fault-library-expansion.md`）。
前次：2026-10-23（**WMOM-20261021-08-b done**（EPIC-DS Phase 4-b 誤報 / 健康負樣本，DEC-20261023-02）：風場層級事件（電網電壓驟降、頻率越界、風向快速變化）＋新 PLC 規則偏航逾時 223（Appendix D）＋ nuisance 情境 Pt100 接點鬆動（手冊 §11.3）；標準答案 nuisance case（`nuisance_cause` / `window_end_ts` / `farm_events`，環境性停機自動歸類）；評分加干擾辨識率、把干擾當故障、誤報率（每 100 機組小時），舊規則不變；starter kit 第五個範例資料包（健康負樣本）；合約 v1.5。open 6 / in_progress 2 / deferred 2 / done 145 = 155。詳見 `work-logs/2026-10/2026-10-23-nuisance-negatives.md`）。
前次最後更新：2026-10-23（**WMOM-20261022-02 done**（手冊保真度，DEC-20261023-01）：手冊 Appendix C / D 衝突以 D 為準（液壓 170 / 150 bar、30 s、190 bar 解除；233 延時 60 s＋60 s 平均風速；Pt100 10 s 濾波；切出陣風 3 s；273 為 45 °C；編碼器 −5–95°）；自動重啟被封鎖改送 A039（手冊獨有碼，目錄 315 碼）、拿掉全域每小時 3 次啟動上限；`yaw_sensor_drift` 每台機組都跳 233；合約 v1.4、範例資料包重建。逐條解析 header 核實：open 6 / in_progress 2 / deferred 2 / done 144 = 154。詳見 `work-logs/2026-10/2026-10-23-manual-fidelity.md`）。
更早：2026-10-22（**WMOM-20261022-03 done**（架構全貌圖與專案文件同步）：架構說明頁、`docs/architecture/windMindOM-architecture.md` 全面改寫（全貌、EPIC-DS 資料流、儲存結構、時程）、README / PRODUCT_VISION / ROADMAP 跟上 EPIC-DS 現況；順手修正 starter kit 與 `tools/opcua_server.py` 範例網址的 port（8000 → 8100）。逐條解析 header 核實：open 7 / in_progress 2 / deferred 2 / done 143 = 154。詳見 `work-logs/2026-10/2026-10-22-architecture-docs.md`）。
前次最後更新：2026-10-22（**WMOM-20261022-01 done**（EPIC-DS 全面檢查，-08 其餘子項前）：三路 code review（🔴 2、🟡 18、🟢 14）＋真伺服器端到端 47 項；修非 Z72 機型被 Z72 溫度保護跳機、Live 殘留 PLC 狀態漏進情境、評測 stream=false 搶先開播等；劉老師決定（DEC-20261022-05）正式評測要伺服器強制登入、批次生成移到背景執行緒、建立正式評測檢查總速率、手冊保真度另開 **WMOM-20261022-02（open，排在 -08 其餘子項前）**。逐條解析 header 核實：open 7 / in_progress 2 / deferred 2 / done 142 = 153。詳見 `work-logs/2026-10/2026-10-22-epic-ds-verification.md`）。
前次最後更新：2026-10-22（**WMOM-20261021-08-a done**（EPIC-DS Phase 4-a，-08 改 in_progress）：感測器故障 vs 真故障——PLC 只對注入的感測器改看量測值、5 個感測器故障情境（讀值像真故障的軸承 / 定子溫度量測回路劣化，與專屬碼 242 / 326 / 229）、component 填被量測的元件以 category 區分（劉老師確認，DEC-20261022-04）；新增真實 tag WGEN_GnBrgTmp2 / GnStaTmp2；starter kit 第四個範例資料包；合約 v1.3。逐條解析 header 核實：open 6 / in_progress 2 / deferred 2 / done 141 = 151。詳見 `work-logs/2026-10/2026-10-22-sensor-faults.md`）。
前次最後更新：2026-10-22（**WMOM-20261021-07 done**（EPIC-DS Phase 3c ③ OPC UA）：模仿 Bachmann Z72 tag 的 OPC UA server——NodeId＝真實 OPC DA item ID、讀值與盲測版資料包同一組、`WSpeedNacAvg10m` 由 server 算、事件碼陣列（`ActiveEventLists`，即時與回放同規則）；回放 CLI `tools/opcua_server.py`（正式評測在 server 啟動時開播、WS `?stream=false` 共用時鐘）＋ 即時模擬 `WMOM_OPCUA_ENABLE`；只收匿名、唯讀（劉老師確認，DEC-20261022-03）；starter kit `opcua_client.py`；合約 v1.2（§13）。逐條解析 header 核實：open 7 / in_progress 1 / deferred 2 / done 140 = 150。詳見 `work-logs/2026-10/2026-10-22-opcua-server.md`）。
前次最後更新：2026-10-22（**WMOM-20261021-06 done**（EPIC-DS Phase 3b ② 串流）：凍結情境 WebSocket 回放——回放器 `server/replay.py`（與盲測版資料包逐筆相同，-07 共用）、`/ws/replay`（回放 token、單次直播＋練習模式、出題端定速度、預測走同一條連線由伺服器蓋 ts，劉老師確認，DEC-20261022-02）、REST 與 CLI `tools/replay_runs.py`（建回放 / 列表 / 撤銷 / 下載預測給 score.py）、starter kit `stream_client.py`；合約 v1.1（§12）。逐條解析 header 核實：open 8 / in_progress 1 / deferred 2 / done 139 = 150。詳見 `work-logs/2026-10/2026-10-22-ws-replay.md`）。
前次最後更新：2026-10-22（**WMOM-20261021-12 done**：健康機組長時間偶發 T2 336 的根因是物理——葉片零點校正誤差 σ 0.12°加上伺服死區 / 雜訊，尾端碰到手冊的 5 s > 1°；PLC 規則與手冊一致，不改規則、不列 nuisance（DEC-20261022-01）。零點 σ 0.12 → 0.06°、起動 / 緊急順槳以外的死區 0.10° / 雜訊 0.04°；新增健康風場長時間守門測試（原始重現點 12 h ＋ 冬季夜間 / 夏季清晨各 6 h）與 14 種子 × 12 h 葉片同步機制測試；starter kit 重產（基準成績不變）。
逐條解析 header 核實：open 9 / in_progress 1 / deferred 2 / done 138 = 150。詳見 `work-logs/2026-10/2026-10-22-healthy-blade-sync.md`）。
前次最後更新：2026-10-21 深夜（**WMOM-20261021-09 done**（EPIC-DS Phase 3d）：RAG 學生專題 starter kit——介面合約 v1 定稿
（`docs/integration/rag_assistant_data_contract_v1.md`：受測端 predictions.jsonl、評分定義，評分欄位經劉老師確認）、
`examples/rag_starter_kit/`（3 個範例資料包 + 分開的標準答案、vocabulary.json、pack_reader / baseline_assistant / score）、
`tools/build_rag_starter_kit.py`（固定起點重產，逐位元相同）；CONTRACT_VERSION 1.0。
逐條解析 header 核實：open 10 / in_progress 1 / deferred 2 / done 137 = 150。詳見 `work-logs/2026-10/2026-10-21-rag-starter-kit.md`）。
前次最後更新：2026-10-21 深夜（**WMOM-20261021-05 done**（EPIC-DS Phase 3a ① 檔案）：情境資料包匯出——`server/scenario_pack.py`
（manifest、tag 字典〔真實 / 自創〕、警報目錄快照、raw / 10 分鐘統計 Parquet、可觀測事件 events.jsonl、評分端版另附 ground_truth.json）、
`GET /api/scenarios/{id}/pack`（盲測）/ `/pack/full`（主管）、CLI `tools/export_scenario_pack.py`；移除壞掉的資料集端點；
code review 全修（events 欄位一致、id 順序串流、殘缺窗標記、排除 16 個模擬器內部量 DEC-20261021-03…）。
逐條解析 header 核實：open 11 / in_progress 1 / deferred 2 / done 136 = 150。詳見 `work-logs/2026-10/2026-10-21-scenario-pack-export.md`）。
前次最後更新：2026-10-21 深夜（**WMOM-20261021-04 done**（EPIC-DS Phase 2）：故障情境標準答案 metadata（元件 / 根因 / 類別 / 難度 /
key signals / 建議處置，手冊條目由警報目錄組出、See [ABB] 標記）；批次路徑產生可觀測事件（PLC 事件 + 狀態轉換，模擬時間戳）；
`history_events.session_id`（情境事件以 session 隔離）；標準答案存 `scenario_ground_truth` 表、`GET /api/scenarios/{id}/ground-truth`（主管），
與可觀測事件分離（`storage.is_observable_event`）；依 code review 新增 `WMOM-20261021-12`（健康機組長時間偶發 T2 336，+1 筆）。
逐條解析 header 核實：open 12 / in_progress 1 / deferred 2 / done 135 = 150。詳見 `work-logs/2026-10/2026-10-21-ground-truth-scenario-events.md`）。
前次最後更新：2026-10-21 深夜（**WMOM-20261021-11 done**：風場時區——`FarmConfig.timezone`（預設 Asia/Taipei、`farms.db` 新欄、API 驗證）、
broker 以目前風場時區建立模擬器、`wind_model` 以 `to_site_naive` 取風場當地時刻；同一組 UTC 時刻在任何伺服器時區下輸出逐位元相同；
情境 session 記下 `site_timezone`；-10 / -11 code review 修正（移動平均窗精確化、I201 每停機週期一次、reset 保留平均風速；
clone / 資料集產生帶風場時區、`tzdata`、無效時區 fallback）。逐條解析 header 核實：open 12 / in_progress 1 / deferred 2 / done 134 = 149。
詳見 `work-logs/2026-10/2026-10-21-farm-timezone.md`、`2026-10-21-cut-out-averaging.md`）。
前次最後更新：2026-10-21 深夜（**WMOM-20261021-10 done**：切出風速改依手冊事件 201——10 分鐘平均 > 25 m/s 或 5 秒平均 > 35 m/s
正常停機、10 分鐘平均 < 20 m/s 才重啟（平均累積滿窗長才判定）、氣動模型不再於瞬間風速 > 25 m/s 歸零；16 m/s / TI 0.18
發電時間 31.5 % → 99.8 %、I201 事件 7 → 0。逐條解析 header 核實：open 13 / in_progress 1 / deferred 2 / done 133 = 149。
詳見 `work-logs/2026-10/2026-10-21-cut-out-averaging.md`）。
前次最後更新：2026-10-21 深夜（**WMOM-20261021-03-c done → 母 issue -03 done**：monitoring 時間戳全面改 UTC tz-aware——新增
`simulator/time_utils.py`（固定格式 `...ffffff+00:00`、naive 視為伺服器本地時間）、寫入一律 UTC、storage 邊界正規化查詢範圍、
既有 DB 開檔一次性把 naive 本地時間轉 UTC（`PRAGMA user_version`）、風況日夜循環仍以本地時間計；依 code review 新增
`WMOM-20261021-11`（風場時區設定，+1 筆）。逐條解析 header 核實：open 14 / in_progress 1 / deferred 2 / done 132 = 149。詳見 `work-logs/2026-10/2026-10-21-utc-timestamps.md`）。
前次最後更新：2026-10-21 晚（**WMOM-20261021-03-b done**：PLC 保護層——警報 / 跳機改由製程訊號越過 `TurbineSpec` 真實設定值觸發
（遲滯、延時、葉片三段、風向標 25 s 濾波、偏航煞車 / 穩定發電判定窗），T1 正常停機 / T2 緊急變槳，跳機鎖存 + 每小時
重啟上限 + 復位（事件 008），物理層保護停機補事件碼，`FaultEngine` 改由 PLC 跳機轉 tripped 並以 `maintenance_lock` 取代每步
緊急停機（修 7↔3）；新增 `WMOM-20261021-10`（切出風速改用平均風速，+1 筆）。逐條解析 header 核實：open 14 / in_progress 2 /
deferred 2 / done 130 = 148。詳見 `work-logs/2026-10/2026-10-21-plc-protection-layer.md`）。
前次最後更新：2026-10-21 下午（**WMOM-20261021-03-a done**：故障物理校正到真實 Z72 保護設定值——修 `extra_heat` dict union 覆蓋 bug、
冷卻劣化改為提高熱阻、重新校正 11 個情境、新增 5 個真實 Bachmann tag（111 → 116，健康輸出逐位元不變）、`TurbineSpec` 新增
保護設定值；-03 拆為 -03-a/-b/-c（+3 筆），-03 改 in_progress。詳見 `work-logs/2026-10/2026-10-21-fault-physics-calibration.md`）。
前次最後更新：2026-10-21（**方向調整 DEC-20261021-01 + EPIC-DS 立案**：商業時程與真實現場介接暫緩，
`WMOM-20260503-05`、`WMOM-20260509-F6` → deferred（新增 deferred 狀態）；主線改為 EPIC-DS
擬真資料源（`WMOM-20261021-01`~`-09`，見下方 📌 2026-10-21 區塊與「🎯 未來大目標」）。
**WMOM-20261021-02 done**：Z72 真實警報目錄（xlsx 314 筆 + 手冊 Appendix C）+ 11 個故障情境改用真實碼。
本次逐條解析 `### WMOM-` header 重新核實計數：舊表少算 `-25-b`/`-25-c` 兩筆（實際 done 126 / open 7 /
in_progress 2 = 135），已一併更正。詳見 `work-logs/2026-10/2026-10-21-epic-ds-direction-and-alarm-catalog.md`）。
前次最後更新：2026-10-06（**WMOM-20260505-26-a 完成**——劉老師 2026-10-06 核准降低版提案後實作：
`scada_registry.py` 新增 `WSRV_ManualOverride`（映射既有 `operator_stop`）/
`WSRV_LockoutState`（映射既有 `tur_state==7`）兩個 SCADA tag，SCADA tag 109→111；
新增 10 測（含引擎層故障跳機路徑），mutation-verified；data quality 20 通過/0 待改善
與 main 一致。**同日劉老師另回覆**：HTTPS 部署由劉老師本機自測（移出 autonomous 佇列）；
`-25` Part B/C 核准開工；無法提供 docker 環境（`WMOM-20260509-F6` 維持卡住）。
詳見 `work-logs/2026-10/2026-10-06-scada-service-state-tags.md`）。
前次最後更新：2026-09-28（**WMOM-20260505-25-a 完成（第二十一個 autonomous
session）——`TurbineDetail.tsx` `fatigue` tab 新增 RUL 倒數 + 塔架/葉片疲勞警報
badge + 累積損傷比例顯示**：連續 4 個 session 判定全部 open/in_progress issue
皆需劉老師決策或跨日大工，本次重新盤點 `WMOM-20260505-25`（母 issue，RUL/多
band alarm 視覺化，先前估 1.5-2 天）時發現其「需要 3 個新元件+新 tab」的假設
已過時——實地查證 `data_broker.py::_sim_output_to_reading` 確認 `TurbineReading.
scadaTags` 早已完整透傳 `WLOD_AlmTwr`/`WLOD_AlmBld`/`WLOD_RulHours`，
`frontend/types.ts` 亦已型別化，RUL/警報顯示**零後端改動**即可做、且無設計
歧義，可拆出零風險的「Part A」單 session 完工（母 issue 標「done Part A」，
`SpectralAlarmPanel`/`BearingDiagPanel`/RUL 觸發時間軸留待未來 Part B/C）。
新增 `Cumulative Damage & RUL` section（就地擴充既有 `fatigue` tab，非新增
tab/新檔案，貼合實際程式碼結構）。**code-reviewer subagent review：Needs
revision，1 must-fix + 3 should-fix + 1 nice-to-have 皆已修復**——must-fix 是
真實可重現的 crash：`fatigueAlarmInfo()` 對範圍內的非整數 `scadaTags` 值
（如 `2.5`）未 `round` 就當陣列索引，導致 `undefined.tone` 炸掉整個 fatigue
tab render（`scadaTags` 型別是 `Record<string,number>`，型別層無法保證整數），
已加 `Math.round` + clamp 修復；should-fix 包含警報 badge 改用既有 `DataRow`
（原手刻 div 樣式與其他列不一致）、累積損傷 warn/alert 門檻改對齊
`FatigueSpec` 真實 alarm 門檻（0.30/0.80，原任意 0.5/0.8）、補齊 2 個測試
缺口（非整數/超出範圍警報等級、RUL 介於 0-24 小時的已知顯示粒度限制）。最終
新增 **9 測**（`TurbineDetail.test.tsx`），皆 mutation-verified（`git stash`
還原元件本體，must-fix 那條測試精準重現 reviewer 回報的
`TypeError: Cannot read properties of undefined (reading 'tone')`，其餘測試
如預期 fail，再 `stash pop` 還原）。frontend 1477→**1486 passed**（70 files
不變，零 regression）、tsc 0、build OK；backend 未動 1295 passed（7 skipped,
1 xfailed）不變。**誠實揭露**：僅驗證「給定警報等級/RUL 值 → 顯示正確」，未做
「故障注入後長時間模擬、等級隨時間真實升級」的端到端驗證（`fatigue_model.py`
損傷累積在 1x 時間尺度需數小時模擬時間，非本次驗證範圍）。詳見
`work-logs/2026-09/2026-09-28-rul-fatigue-alarm-frontend.md`。
**前一 session：WMOM-20260928-04 完成（第二十個 autonomous session）——
preflight 全綠，重新確認本 sandbox docker daemon 可用（需手動啟動 `dockerd`），
仍無可行 autonomous 工作**：backend 1295 passed（7 skipped, 1 xfailed）/
frontend tsc 0 / vitest 1477 passed（70 files）/ build OK，皆與 baseline 一致
零 regression；無開放 PR。前兩個 session（`-01`/`-02`）判定「無 docker」只是
沒手動啟動 `dockerd`，重新確認後兩個「需 docker」issue 中 `WMOM-20260716-06`
早已完成、`WMOM-20260509-F6` 真正卡點是架構決策未拍板（非 docker 可用性），
維持 🟡 不接。其餘 6 個 open + 2 個 in_progress issue 結論與前三個連續 session
一致。**未實作任何程式碼**，未開功能性 PR。詳見
`work-logs/2026-09/2026-09-28-docker-daemon-reconfirm-no-actionable-work.md`。
**前一 session：WMOM-20260928-03 完成（第十九個 autonomous session）——
preflight 全綠，接續前一 session 建議草擬 `WMOM-20260505-26` Service/Maintenance
state 子項降低版提案（`WMOM-20260505-26-a`）**：**未實作任何程式碼**，依
routine §4 item 7 不自行開工。詳見
`work-logs/2026-09/2026-09-28-scada-26-service-maintenance-subscope-proposal.md`。
**前一 session：WMOM-20260928-02 完成（第十八個 autonomous session）——
preflight 全綠，逐一核對 7 個 open issue 後本次無單 session 可行候選，乾淨收尾**：
7 個 open + 2 個 in_progress issue 皆維持既有「多日工作/需劉老師決策或客戶素材/需
docker 環境/等待人工動作」結論。詳見
`work-logs/2026-09/2026-09-28-preflight-only-no-actionable-work.md`。**前一
session：WMOM-20260928-01 完成（第十七個 autonomous session）—
同步 `docs/routines/autonomous-daily-worker-prompt.md` 為實際 v4.1 內文**：
canonical routine 文件版本標記長期停在 v3（2026-06-03），已被連續多個
session work-log 提醒卻從未真正同步；本次把實際收到的 v4.1 cron prompt 全文
整理進檔案，取代舊內容，並在「## 3. 現況」章節與「維護備註」加註解說明快照
會過時、決策樹改依 `ISSUES.md`/`STATUS.yaml` 實際內容判斷，避免同款 drift
循環重演。純文件修改，backend 1295 passed / frontend tsc 0/vitest 1477
passed（70 files）/build OK（preflight baseline，未改動任何測試涵蓋的程式碼
故未重跑）。**code-reviewer subagent review：Needs revision，0 must-fix，3
should-fix 皆已修復**（work-log/ISSUES.md 收尾敘述本身的統計落差與跨檔案
數字矛盾，非 canonical 文件本體問題）。詳見
`work-logs/2026-09/2026-09-28-sync-autonomous-worker-prompt-v4.1.md`。
**前一 session：2026-09-27（WMOM-20260927-07 完成（第十六個 autonomous session）—
`scada_registry.py` 內 `WCOL_*` 兩個 tag 的 `subsystem` 欄位誤植修正**：410/413
行 `"WCNV"`→`"WCOL"`，dataclass docstring subsystem 列舉補上 `WCOL`/`WDRV`；
新增 regression test（2 tests，mutation-verify 確認還原後皆 fail）。backend
1295 passed（baseline 1293 + 新增 2）零 regression、frontend 未動（preflight
baseline 確認 tsc 0/vitest 1477 passed/build OK）。**code-reviewer subagent
review：Approve，0 must-fix，1 should-fix 已修復**（20-24 行 subsystem 列舉
註解一併補上早已缺漏的 `WVIB`/`WLOD`）。**reviewer 額外糾正 issue 原描述的
誤判**：`modules/monitoring/server/routers/i18n.py` 的
`GET /api/i18n/tags/registry` 端點會直接回傳 `.subsystem` 欄位給前端，本次
修正前該 API 對這兩個 tag 實際回傳錯誤的 `"WCNV"`，並非「全庫無呼叫端依賴、
零行為影響」——本次一併糾正此 API 層級既有錯誤。詳見
`work-logs/2026-09/2026-09-27-scada-registry-wcol-subsystem-fix.md`。
**前一 session：2026-09-27（WMOM-20260927-06 完成（第十五個 autonomous session）—
`docs/API_GUIDE.md` SCADA Tag System 章節 tag 總數/subsystem breakdown 全面
重新盤點**：獨立重新核對 `scada_registry.py` 全部 14 個 subsystem 的實際 tag
數量，文件總數 74→109，breakdown table 全數重寫（新增 `WCOL`/`WDRV` 兩個先前
完全遺漏的 subsystem，`WROT`/`WMET`/`WVIB`/`WLOD` 的數字與描述文字皆核實
更新），另一處第 160 行相同過時數字一併修正。順手清理 `turbine_physics.py`
內確認永遠打不到的 `WFAT_TwrBs`/`WFAT_BldRt` 死碼分支。純文件修改（+1 處
死碼移除），backend 1293 passed 零 regression、frontend 未動。
**code-reviewer subagent review：Approve，0 must-fix，1 should-fix 已修復
（`WMET` 描述文字漏了仍存在的 ambient temp/atmospheric stability/raw
anemometer reading）、2 nice-to-have（1 已採納：`WLOD` tower/blade 力矩用語
拆開；1 已登記新 issue **WMOM-20260927-07**：`scada_registry.py` 內
`WCOL_*` 兩個 tag 的 `subsystem` 欄位誤植為 `WCNV`）**。詳見
`work-logs/2026-09/2026-09-27-api-guide-tag-count-audit.md`。
**前一 session：2026-09-27（WMOM-20260927-05 完成（第十四個 autonomous session）—
`docs/API_GUIDE.md` 仍教學查詢不存在的 `WFAT_*` SCADA tag 修正**：核對
`scada_registry.py` 發現現行 schema 實際登記 16 個 `WLOD_*` tag（非簡單 7 對 7
改名），「Fatigue / Load」參考清單區塊整段換成「Structural Load & Fatigue」列出
全部現行 tag；4 處內嵌範例程式碼 `WFAT_TwrBsMy`→`WLOD_TwrFaMom`。純文件修改，
backend/frontend 皆未動、零 regression。**code-reviewer subagent review（背景
非同步，收尾提交後才回報）：1 must-fix 已用 follow-up commit 修復**——文件第
69 行 subsystem breakdown table 仍殘留一列不存在的 `WFAT` subsystem，緊接在
剛修好的段落正下方會自相矛盾，已改為 `WLOD`；1 should-fix 已登記新 issue
**WMOM-20260927-06**（`docs/API_GUIDE.md` SCADA Tag System 章節 tag 總數/
subsystem breakdown 全面過時，實測 109 非文件寫的 74，且缺 `WCOL`/`WDRV` 兩個
subsystem，遠超本次改名範圍，需另開 0.5-1 天 issue 重新盤點）；1 nice-to-have
記錄於新 issue（`turbine_physics.py` 死碼分支）。詳見
`work-logs/2026-09/2026-09-27-api-guide-wfat-tag-fix.md`。
**前一 session：2026-09-27（WMOM-20260927-04 完成，第十三個 autonomous session）—
`data_broker.py` 「WFAT (Legacy)」區塊 7 個永遠 `None` 欄位清理**：查證全庫確認
這 7 個欄位（`twrBsMy`/`twrBsMx`/`bldRtMy`/`bldRtMx`/`delTwr`/`delBld`/
`dmgAccum`）完全未被前端/報表消費後，從 `models.py`/`data_broker.py`/
`frontend/hooks/useRealtimeData.ts`/`frontend/types.ts` 四處整組移除；順手修正
`fetch_scada_data.py` 範例 1 改讀實際有值的 `towerFaMoment`。backend 1293
passed（零 regression，純刪除死碼未新增測試）；frontend tsc 0/vitest 1477
passed（70 files）/build OK（零 regression）。**code-reviewer subagent
review：Approve，0 must-fix**，1 should-fix 登記 **WMOM-20260927-05** 追蹤
（`docs/API_GUIDE.md` 仍教學查詢不存在的 `WFAT_*` tag，範圍外未修），2
nice-to-have（同檔案標籤一致性已採納；API 相容性記錄）。**本 session 額外發現**：
本檔頂部統計表長期與實際 issue 數量脫節（`grep -c "^### WMOM-"` 實際 123 筆，
表格先前寫 147/149），已一併更正為準確數字（open 8 / in_progress 2 / done 113 /
total 123），非本次 issue 造成，純粹順手修正發現的既有 drift。詳見
`work-logs/2026-09/2026-09-27-data-broker-wfat-legacy-cleanup.md`。
**前一 session：2026-09-27（WMOM-20260927-02 完成，第十二個 autonomous session）—
`fetch_scada_data.py` 殘留已死 `WFAT_*` tag 引用改成現行 `WLOD_*` tag**：確認
`scada_registry.py`/`turbine_physics.py` 現行 schema 只實際產生 `WLOD_TwrFaMom`/
`WLOD_BldFlapMom`（`WFAT_TwrBsMy`/`WFAT_BldRtMy` 只是 sensor noise config 裡的
「legacy 相容」分支，非實際產生的 tag），沿用 WMOM-20260505-24 已確認的同款對應，
把範例腳本 219/305 行改成正確 tag 名稱。**誠實揭露**：本次修改無自動化測試保護——
該腳本是獨立範例，走 live server REST/WebSocket，未被任何 pytest 匯入，僅以讀
原始碼層級驗證（語法檢查 + 對照現行 schema），未做執行期驗證（需真的起 server）。
backend 1293 passed（7 skipped, 1 xfailed）不變；frontend 1477 passed（70 files）/
tsc 0/build OK 不變，皆零 regression（本次不影響任何 import 路徑）。
**code-reviewer subagent review：Approve，0 must-fix，0 should-fix**，1
nice-to-have 已採納（登記 **WMOM-20260927-04** 追蹤 `data_broker.py` 同款
「WFAT (Legacy)」區塊 7 個永遠 `None` 的欄位，未修）。詳見
`work-logs/2026-09/2026-09-27-fetch-scada-data-stale-tags.md`。
**前一 session：2026-09-27（WMOM-20260927-03 完成，第十一個 autonomous session）—
legacy `subsystems.py`（`WindTurbine`/`main.py` 路徑）未種子化 RNG 修正**：確認該路徑
是完全未被 `run.py`/`api/`/Docker/任何測試引用的死碼後，選擇比照 WMOM-20260927-01
的最小修法（種子化而非刪除整條 8 檔 legacy 檔案樹，避免範圍外風險）——
`GearboxSystem`/`HydraulicSystem` 建構子新增 `seed` 參數 + `self._rng`，
`WindTurbine.__init__` 往下傳（`main.py::add_turbine()` 不變，預設 `seed=None`
保留既有行為）。**code-reviewer subagent review 抓到 1 should-fix 已採納**：
原本 `WindTurbine` 把同一個 `seed` 同時餵給兩個獨立 `RandomState`，reviewer
實測出兩條物理無關的噪聲會鎖死成固定比例 5.0（比未種子化更糟的合成資料假象）——
改用 `seed+1`/`seed+2` 偏移（比照 `simulator/wind_field.py` 既有 seed+1000/+2000
慣例）。新增 8 測（`test_legacy_subsystems_rng_seeding.py`）皆
mutation-verified。backend 1285→**1293 passed**（+8，零 regression）；frontend
未動 1477 passed（70 files）/tsc 0/build OK 不變。詳見
`work-logs/2026-09/2026-09-27-legacy-subsystems-rng-seeding.md`。
**前一次更新：2026-09-26（**WMOM-20260926-05 完成（第八個 autonomous session）—
`ScenarioMountBanner.tsx` component render 測試**：`components/ui/` 剩餘 7 支零測試
primitive 中優先評估的一支（PR C Phase 1 新增，有真正條件邏輯：`error` 決定 `Card`
tone/是否顯示錯誤說明、`loading && !error` 短路、lang en/zh 切換），先確認
`FarmOverview.tsx`/`TurbineDetail.tsx` host page 既有測試從未餵過 `loading`/`error`
props、這兩條分支完全零覆蓋，非為了補而補。新增
`frontend/components/ui/__tests__/ScenarioMountBanner.test.tsx`（16 tests，含 code
review 後補的 1 則），**未修改元件本體任何一行**。5 項關鍵邏輯 mutation-verified。
code-reviewer subagent review：Approve，0 must-fix，0 should-fix，2 nice-to-have（1
個採納：補 `error=''` falsy 邊界測試明確鎖住既有行為；1 個未採納：純風格建議）。
backend 1274 passed 不變；frontend tsc 0、1461→**1477 passed**（69→70 files，+16，
零 regression）、build OK。`components/ui/` 剩餘 6 支（`Btn`/`Card`/`Field`/`Logo`/
`PageHeader`/`Stat`）維持既有評估結論（純展示、ROI 低，暫不主動補測試）。詳見
`work-logs/2026-09/2026-09-26-scenariomountbanner-render-tests.md`。
**前一 session：WMOM-20260926-03 完成（第六個 autonomous session）—
PR C Phase 1 實作：情境掛載唯讀端點 + FarmOverview/TurbineDetail 接線**：後端新增
`GET /api/scenarios/{id}/turbines`/`farm-status` 兩個唯讀端點 + 前端
`ScenarioMountContext`/`ScenarioMountBanner` + `ScenarioDetail`/`App.tsx` 掛載入口 +
`FarmOverview`/`TurbineDetail` 停用所有即時資料/寫入子面板。code-reviewer subagent
review 抓到 1 must-fix（情境掛載後永遠無法回報 FAULT 狀態，改依已持久化故障事件
離線重算 tripped 狀態）+ 3 should-fix + 2 nice-to-have，全數已修復並
mutation-verified，見 `WMOM-20260926-03` 條目 completion summary。backend
1255→1274 passed（+19）；frontend 1402→1443 passed（+41）、tsc 0、build OK，
皆零 regression。`DEC-20260720-01`/`DEC-20260720-02` 的 PR C 至此完整收尾
（Phase 2 工單/維護 what-if 演練維持明確 deferred）。詳見
`work-logs/2026-09/2026-09-26-scenario-mount-phase1.md`。**前一 session
（WMOM-20260926-02 完成，第五個 autonomous session）— PR C（情境掛載 app）子設計
定案**：`WMOM-20260926-01` 完成後
唯一剩下的「可立即接手」項目 PR C 自 2026-07-20 立案以來被至少 8 個 session 因「需
獨立子設計」原地擱置。本 session 用 Explore agent 徹底讀過 `data_broker.py`/
`routers/source.py`/`routers/scenarios.py`/decision log 全文，確認掛載情境若照
DEC-20260720-01 原案動 `DataBroker` 單一 active source 狀態機，會與剛硬化好的
`WMOM-20260720-04`/`-08` 並發關鍵區衝突；改採「與 broker 正交的唯讀端點（新增
`GET /api/scenarios/{id}/turbines`/`farm-status`）+ 前端 `ScenarioMountContext`」
方案，寫入 `docs/product/decision_log.md` `DEC-20260926-01` 定案。範圍明確切成
Phase 1（FarmOverview+TurbineDetail 唯讀掛載，開新 issue `WMOM-20260926-03`
open，deliverable 已寫清楚可直接接手）/ Phase 2（工單演練，deferred 不評估）。
純設計/文件 session，**零程式碼變更**：backend 1255 passed / frontend 1402
passed / tsc 0 / build OK 皆與變更前一致（無需 mutation-verify）。詳見
`work-logs/2026-09/2026-09-26-pr-c-scenario-mount-subdesign.md`。
**前一 session（WMOM-20260926-01 三項全數完成，issue 標 done，第四個
autonomous session）— `work_order.finish()` → day_work_form 自動寫入 hook**：工單完工
（`approve_all`：`AWAITING_SIGNOFF → CLOSED`）時，自動幫該工單 `assignee_id` 對應員工
當天日誌 append 一筆 `completed_wo` activity。掛在 `WorkOrderRepository.transition()`
內部 `action == "approve_all"`——唯一能同時覆蓋 `approval_router` 簽核鏈自動觸發與
`work_order_router` 直接 `/approve` 入口兩條完工路徑的地方。`work_date` 用
Asia/Taipei 曆日；day_work_form 寫入失敗只 log 不影響已 commit 的工單關閉。
**code-reviewer subagent review：Approve，0 must-fix，2 should-fix + 2 nice-to-have，
2 個 should-fix 皆已修復**：①`DayWorkFormORM.__table__.create(checkfirst=True)`
補建 schema 呼叫其實已多餘（reviewer 追出 package `__init__.py` import 順序保證
table 早已註冊，多打的呼叫在完工熱路徑上每次多一次 engine 連線 + 寫鎖 round
trip）——已刪除，本 session 獨立驗證 import 順序後才動手；②一個測試名稱宣稱測
`work_order_router` 直接入口實際只是複製 repository 層測試的假覆蓋——已刪除，改在
`test_approval_api.py` 新增走完整簽核鏈 HTTP 流程的端到端整合測試；③`created_by`
比照 router 慣例補齊（nice-to-have，已採納）。新增/調整測試皆 mutation-verified。
backend 1250→**1255 passed**（+5，零 regression）；frontend 未動 1402 passed 不變、
tsc 0、build OK。**前一 session（WMOM-20260926-01 第 3 項完成，第三個 autonomous
session）— 讀取端點 ownership 限制**：`list`/`by-date`/`{form_id}` 3 個讀取端點先前只檢查「有沒有
登入」，未限制查詢範圍（含 TREASURY 也能瀏覽任一員工任一天完整日誌，issue 原文點名的
問題）。新增 `modules/auth/dependencies.py::resolve_actor_when_enforced`（enforce=false
過渡期不限制、完全不解 token，比照 `require_role`/`require_authenticated` 的
enforce-aware gate 風格）；`_FULL_VISIBILITY_ROLES = {LEADER, SUPERVISOR, ADMIN}` 維持
可查全員，EMPLOYEE 與 TREASURY 收窄成只能查自己（list 靜默覆寫 employee_id filter、
by-date 必填參數非本人 403、detail 404-before-403 比照既有 `append_activity` 慣例）。
**code-reviewer subagent review：Approve，0 must-fix，2 should-fix + 2 nice-to-have，
皆已處理**：①新測試原只用 TREASURY 驗證「非本人」路徑，EMPLOYEE（主要呼叫者）交集案例
留白——補 3 個 EMPLOYEE 版本測試；②work-log mutation/測試數字兩節原留 TODO——已回填；
③`_viewer_uuid`/`_employee_uuid` 重複的 UUID 轉換 pattern——已採納，抽出共用 `_to_uuid`
helper；④cutover 前建議確認前端無依賴 TREASURY 舊行為畫面——記錄供 M6 部署前
checklist。reviewer 獨立追蹤完整授權邏輯鏈路確認無 bypass。新增 13 測皆
mutation-verified。backend 1237→**1250 passed**（+13，零 regression）；frontend 未動
1402 passed 不變、tsc 0、build OK。`WMOM-20260926-01` 狀態維持 `in_progress`（第 1、3
項完成，第 2 項 `work_order.finish() hook` 仍 open——已讀完 `state_machine.py` +
`approval_router.py`，掛點答案已寫入 work-log：`WorkOrderRepository.transition()` 內部
`action == "approve_all"` 時觸發）。詳見
`work-logs/2026-09/2026-09-26-day-work-form-read-ownership.md`。
前一 session：2026-09-26（**WMOM-20260926-01 第 1 項完成（第二個 autonomous session）—
`day_work_form` 前端（工作日誌 tab，本人專用）**：`services/dayWorkFormService.ts` +
`hooks/useDayWorkForm.ts` + `components/workflow/DayWorkFormPanel.tsx`（新檔）+
`statusUtils.ts`/`WorkflowPage.tsx`（新增 daywork tab）。code-reviewer subagent review
抓到 **1 must-fix + 3 should-fix + 3 nice-to-have**，must-fix 與 3 個 should-fix 全數
已修復：①`useDayWorkForm.appendActivity` 的 `setForm` 缺對稱 race 防護（送出期間切日期
會蓋回舊資料且不自我修正）——補 `latestWorkDateRef` 比對；②`myWorkOrderOptions` 誤共用
Orders tab 已過濾的 `wo.items`——改掛獨立 `useWorkOrders({ farmId })`；③`item_id` 缺 UUID
格式驗證 + 錯誤訊息不友善——補 regex 前置驗證 + `readError` 比照 `knowledgeService.ts`
解析陣列 detail；④過期 `woId` 未重新對齊——補 `stillValid` 比對（mutation test 過程中
額外發現並修正這個修法本身漏處理清單變空的邊界、以及第一版回歸測試斷言 channel 選錯的
問題，詳見 work-log）。2 個 nice-to-have 已採納（已記錄過工單自動排除選單 + `fmtDate`
docstring 補充）。reviewer 獨立核對「本人限定」scope-narrowing 前後端一致無漏洞。frontend
1354→**1402 passed**（63→65 files，+48，零 regression）；backend 未動 1237 passed 不變、
tsc 0、build OK。`WMOM-20260926-01` 狀態改標 `in_progress`（第 1 項完成，第 2、3 項
`work_order.finish() hook` + `讀取端點 ownership 限制`仍 open）。詳見
`work-logs/2026-09/2026-09-26-day-work-form-frontend.md`。
前一 session：2026-09-26（**WMOM-20260505-21 後端完成（autonomous session）— `day_work_form`
員工當天工作日誌**：domain（`ActivityKind` enum + `ActivityEntry`/`DayWorkForm` dataclass +
`validate_activity_entry` 純函式）+ ORM/repository（`DayWorkFormRepository`：
`(farm_id, employee_id, work_date)` 唯一索引 natural-key `get_or_create_for_date` + 累加式
`append_activity`）+ router（5 endpoints：get-or-create/list/by-date/detail/append-activity）
全數完成，55 個新測試皆 mutation-verified。code-reviewer subagent review 抓到 **1
must-fix**（`append_activity` 完全沒有 ownership 檢查，任何在職員工可竄改別人的日誌，且
**我自己寫的測試字面上把這個錯誤行為鎖成預期通過**——reviewer 用既有測試斷言反證出
bug）+ **3 should-fix**（domain/schema 兩份 `_REQUIRED_FIELDS` 複製無 parity 測試 / repository
helper 缺型別標註 / 讀取端點無 ownership 限制），must-fix 與前兩項 should-fix 已修復（讀取端點
ownership 限制因涉及更廣角色可見性設計，拆進新 follow-up **WMOM-20260926-01**）+ 2
nice-to-have（`work_date` 時區語意 + kind-irrelevant 欄位持久化，皆已文件化）。新增 3 個
regression test 鎖住 ownership 修復（過渡期換人 403 + enforce 換人 403 + SUPERVISOR 代填仍
403）。backend 1182→**1237 passed**（+55，零 regression）；frontend 未動 1354 passed（63
files）不變、tsc 0、build OK。**前端 + work_order.finish() 整合 hook + 讀取端點 ownership
限制**拆成新 follow-up **WMOM-20260926-01**（open，下個 session 可接手，API 已齊全）。
`WMOM-20260505-21` 狀態改標 `in_progress`（後端 done，前端待補），非直接 `done`。
前一 session：2026-09-25（**WMOM-20260505-22 後端完成（autonomous session）— `inspection_schedule`
定檢計畫 + scheduler auto-spawn**：domain（`Recurrence` enum + 純函式）+ ORM/repository
（`InspectionScheduleRepository`）+ service（`run_inspection_scheduler`，手動觸發、冪等、撞
multi-WO constraint 時跳過不漏排）+ router（7 endpoints，CRUD=LEADER/SUPERVISOR、
list/get=任何登入者、`run-scheduler`=SUPERVISOR only）全數完成，79 個新測試皆
mutation-verified。code-reviewer subagent review 抓到 **1 must-fix**（PATCH 可寫入
`recurrence=custom_days` 卻缺 `interval_days` 的無效狀態，scheduler 到期時才炸開，造成重複
spawn 工單 + 500，reviewer 有獨立 repro script 實測重現）+ **1 should-fix**（`create()` 驗證
可被明確帶 `first_due_at` 繞過），皆已用三層防禦修復（`create()`/`update_metadata()`/
scheduler 各自驗證）並補 6 個 regression test mutation-verified。backend 1103→**1182
passed**（+79，零 regression）；frontend 未動 1288 passed（60 files）不變、tsc 0、build OK。
**前端未做**（`TurbineDetail.tsx` 安排檢查鈕 + 定檢計畫管理頁），拆成新 follow-up
**WMOM-20260925-05**（open，下個 session 可直接接手，API 已齊全）。`WMOM-20260505-22` 狀態
改標 `in_progress`（後端 done，前端待補），非直接 `done`——避免未來 session 誤判整個 issue
已完工。
前一 session：2026-09-25（**WMOM-20260925-04 — `FarmOverview.tsx` header『+ 新報告』鈕接線
（`WMOM-20260507-02` sub-task f）**：PageHeader「+ 新報告」鈕原為零功能 placeholder。
認領前依 issue 建議先讀 `modules/reporting/routers/reporting_router.py` 摸清報告類型
（僅 `monthly`/`annual-budget` 兩種），並發現 `frontend/components/reporting/
ReportsPage.tsx`（`/admin/reports`，M4 `WMOM-20260509-09` 早已做）**已是完整功能頁**
（monthly/annual 兩 tab、HTML preview + PDF 下載齊全）——**刻意偏離 issue 原文「開
modal 選報告類型」寫法**，改把按鈕接到既有頁面導覽（`App.tsx` 既有
`handleNavSelect('reports')`，與 sidebar nav 同路徑）直接跳轉 `/admin/reports`，
避免重造一個功能較弱的重複子集 modal。`FarmOverviewProps` 新增必填 prop
`onNavigateReports: () => void`（比照 `onSelectTurbine` 既有必填慣例）；`App.tsx`
呼叫點補上；新增 2 測（zh/en aria-label 各一點擊接線），皆 mutation-verified。
backend 未動 1103 passed 不變；frontend tsc 0、1286→1288 passed（60 files，零
regression）、build OK。code-reviewer subagent review：**Approve，0 must-fix，0
should-fix**（獨立核對 `handleNavSelect('reports')` 對 `selectedTurbine` 無副作用、
`FarmOverview` 全站僅一處 render 呼叫點、新測試非同義反覆）；提醒本次「導向既有頁面
而非開 modal」的決策溝通風險（未來 session 可能誤讀 issue 原文而重複開工建 modal），
已在本 issue completion summary + work-log 明確記錄化解。**`WMOM-20260507-02` 清單
至此僅剩 sub-task d**（依賴 `WMOM-20260505-22` `inspection_schedule` 尚未做，持續
卡著）。**下個 session**：見下方「需劉老師決策」清單、PR C（需先寫 broker 子設計）、
或評估是否要動 `WMOM-20260505-22` 解開 sub-task d 最後一項阻塞。）
前一 session：2026-09-25（**WMOM-20260925-03 — `MaintenanceHub.tsx` header『+ 新工單』鈕
接線（`WMOM-20260507-02` sub-task e）**：PageHeader「+ 新工單」鈕原為零功能
placeholder，新增 `NewWorkOrderModal`（比照 `TurbineDetail.tsx` `CurtailModal` /
`DispatchModal` / `FarmSelector.tsx` `CreateFarmModal` 遮罩 + `role="dialog"` 慣例）：
風機下拉（新增 `turbines` prop，非寫死清單）+ 問題描述 textarea + 技師下拉（僅列
`ON_DUTY` 技師，比照 `DispatchModal` 既有「只能派遣在崗者」規則）。送出打既有
`maintenanceData.createWorkOrder`（`useMaintenanceData.ts` 早已實作、原供 `DispatchModal`
使用，`POST /api/maintenance/work-orders`，`SUPERVISOR`-only），成功後關窗（不額外維護
送出狀態，比照 sub-task b/c 決策）。`useMaintenanceData.createWorkOrder` 第 4 參數
`technicianId` 型別由必填 `number` 改選填 `number?`（對齊後端 `Optional[int] = None`
既有契約，`DispatchModal` 既有呼叫方不受影響）。`App.tsx` 呼叫點補 `turbines`/`lang`
（`lang` 是附帶發現的既有缺口，先前完全未傳，一併修正）。新增 11 測（開關 dialog、
取消/✕ 不呼叫 API、必填欄位擋送出 disabled、風機+描述+無技師送出
`technicianId=undefined`、風機+描述+技師送出 number 型別、技師下拉僅列 `ON_DUTY`、
風機選項來自 prop、lang=en 文案、`turbines=[]` 邊界、**已選技師於輪詢期間變成非
`ON_DUTY` → 送出視同未指派**），皆 mutation-verified。backend 未動 1103 passed 不變；
frontend tsc 0、1275→1286 passed（60 files，+11 新測，零 regression）、build OK。
code-reviewer subagent review：**Approve，0 must-fix**，2 should-fix（① 技師選取與
10s 輪詢資料脫節可能送出過期 id，已修：送出前重新核對是否仍在 `available` 內，不在則
視同未指派，+1 測 mutation-verified；② 本次選擇沿用 `DispatchModal` 的
fire-and-forget 模式而非同檔案 `CurtailModal` 已示範的 `submitting`/`error` state 完整
寫法——reviewer 確認屬已誠實揭露的既有系統性缺口非本次新增錯誤，不阻塞，未採納
修正）+ 3 nice-to-have（`role="dialog"` 缺 `aria-label`——新舊 modal 慣例並存的既有
現象，未採納；`turbines=[]` 邊界測試缺口，已採納 +1 測；死碼
`useMockMaintenanceData.ts` 型別未同步放寬，全 repo 無呼叫方不影響，未採納）。
`WMOM-20260507-02` 清單至此僅剩 sub-task d（依賴 `WMOM-20260505-22` 尚未做）與 f
（需先確認 reporting module 報告類型 API）。）
前一 session：2026-09-25（**WMOM-20260925-02 — `TurbineDetail.tsx` header『限載』鈕接線
（`WMOM-20260507-02` sub-task c）**：PageHeader「限載」鈕原為零功能 placeholder，新增
`CurtailModal`（比照 `FarmSelector.tsx` 的 `CreateFarmModal` 遮罩/`role="dialog"` 慣例）
收 kW 值後打 `authFetch POST /api/control/curtail`（`SUPERVISOR`-only），是右欄
`OperatorControlCard` 限載輸入的重複入口（比照 sub-task b『停機』header 鈕先例，不重寫
`OperatorControlCard` 邏輯）。留空 = 解除限載（語意與既有 `setCurtail` 一致）、前端擋負值/
非數字、後端非 2xx 顯示 `detail` 訊息不關窗。新增 8 測（開關 dialog、送出 kW 值/留空解除、
前端擋負值、後端錯誤顯示、`authFetch` header），皆 mutation-verified；另修共用
`stubFetch()` helper 補 `ok: true`（原缺此欄位會讓新寫的 `res.ok` 檢查誤判）。backend 未動
1103 passed 不變；frontend tsc 0、1267→1275 passed（60 files，+8 新測，零 regression）、
build OK。code-reviewer subagent review：**Approve，0 must-fix**，1 should-fix（本 issue
狀態同步收尾，已修正）、1 nice-to-have（`CurtailModal` 送出中 Cancel/✕ 未 disable——逐字
複製 `CreateFarmModal` 既有相同結構，非本次新增問題，未採納）。reviewer 獨立額外做 2 輪
mutation-verify（移除負值檢查、body 漏 `turbineId`）確認測試非同義反覆。`WMOM-20260507-02`
清單尚餘 sub-task d~f（`d` 依賴 `WMOM-20260505-22` `inspection_schedule` 尚未做；`e`/`f`
無阻塞可續接）。）
前一 session：2026-09-24（**WMOM-20260923-08 — `FarmOverview.tsx` farm-trend fetch 補
`authFetch`**：`TrendCard` 內僅存的一處裸 `fetch`（`/api/turbines/farm-trend`，後端
`require_authenticated()` 任何登入者可讀）改 `authFetch`，比照同檔案 WMOM-20260923-07
匯出鈕已建立的手法。新增 2 測（已登入時 mount GET 帶 `Authorization` header；未登入時驗證
過渡期行為不變），皆 mutation-verified（authFetch 改回裸 fetch → 已登入測試如預期 fail
`Cannot read properties of undefined (reading 'headers')`，用 scratchpad 備份而非
`git checkout` 還原確認）。backend 未動 1103 passed 不變；frontend 1252→1254 passed（+2
新測，58 files 不變）、tsc 0、build OK。此為 `WMOM-20260923-07` review 時登記的
nice-to-have follow-up，`FarmOverview.tsx` 全檔至此無裸 `fetch` 殘留。code-reviewer
subagent review：Approve，0 must-fix，1 should-fix（範圍外發現：`grep -rln` 遞迴重掃
`frontend/components/` 全樹後找到 `components/field/MyOrdersMode.tsx:31` 仍是裸
fetch——`WMOM-20260923-10` 原稽核指令未遞迴子目錄，漏掉這支現場工程師頁面，登記為新
follow-up **WMOM-20260924-08**、非本次範圍）。）
前一 session：**WMOM-20260924-07 — `WMOM-20260923-10` sub-task（清單收尾）：
`TrendChartPanel.tsx` authFetch 補齊**：即時趨勢圖面板 2 處裸 fetch（mount 時 GET
`/api/i18n/tags` + mount/preset/自訂 tag/turbineId 變更時且每 2 秒輪詢 GET
`/api/turbines/{id}/trend`，皆任何登入者可讀）改 `authFetch`，比照姊妹 PR
（WMOM-20260923-07/-09/WMOM-20260924-01~06）手法。新增 2 測（已登入時兩條 mount GET 皆帶
`Authorization` header；未登入時驗證過渡期行為不變），皆 mutation-verified。backend 未動
1103 passed 不變；frontend 1250→1252 passed（+2 新測）、tsc 0、build OK。**`WMOM-20260923-10`
稽核清單（7 支元件）至此全數完成，已標 done**，並回頭勾掉
`docs/product/WMOM-20260716-05_auth_enforcement_plan.md` §6 cutover 檢查表「前端所有寫入
request 都帶 token」項目。）
前一 session：WMOM-20260924-06 — `WMOM-20260923-10` sub-task：`HistoryPage.tsx`
authFetch 補齊：歷史資料頁 2 處裸 fetch（mount 時 GET `/api/i18n/tags` + mount/篩選變更時 GET
`/api/turbines/{id}/history`，皆任何登入者可讀，後者帶 `AbortController` signal）改
`authFetch`，新增 2 測皆 mutation-verified。backend 未動 1103 passed 不變；frontend
1248→1250 passed（+2 新測）、tsc 0、build OK。
前一 session：WMOM-20260924-05 — `WMOM-20260923-10` sub-task：`EventComparisonView.tsx`
authFetch 補齊：多風機事件比較面板 1 處裸 fetch（mount + filter 變更時 GET
`/api/maintenance/events/compare`，任何登入者可讀）改 `authFetch`，比照姊妹 PR
（WMOM-20260923-07/-09/WMOM-20260924-01~04）手法。新增 2 測（已登入時 mount GET 帶
`Authorization` header；未登入時驗證過渡期行為不變），皆 mutation-verified。backend 未動 1103
passed 不變；frontend 1246→1248 passed（+2 新測）、tsc 0、build OK。
前一 session：WMOM-20260924-04 — `WMOM-20260923-10` sub-task：`CostPage.tsx`
authFetch 補齊：`/admin/cost` 成本模型頁 dataset/farm selector 用的 mount fetch（GET
`/api/farms`，任何登入者可讀）改 `authFetch`，比照姊妹 PR（WMOM-20260923-07/-09/
WMOM-20260924-01/-02/-03）手法。新增 2 測（已登入時 mount GET 帶 `Authorization` header；未
登入時驗證過渡期行為不變），皆 mutation-verified。code-reviewer review：0 must-fix，Approve
（附帶說明：reviewer 過程中誤執行 `git checkout` 重置 working tree，已自行發現並手動重建，
本 session 事後獨立以 `git diff` + 全套重跑確認內容與行為未受影響）。backend 未動 1103
passed 不變；frontend 1244→1246 passed（+2 新測）、tsc 0、build OK。`WMOM-20260923-10`
稽核清單（7 支元件）尚餘 3 支純讀取元件：`EventComparisonView`/`HistoryPage`/
`TrendChartPanel`。
前一 session：WMOM-20260924-03 — `WMOM-20260923-10` sub-task：`SettingsPage.tsx` authFetch
補齊：`/admin/settings` 系統設定面板 11 處 fetch 呼叫（5 條 GET + 6 個 `SUPERVISOR`-only 寫入：
wind/grid profile+自訂、turbine-spec preset+套用規格）全改 `authFetch`，新增 8 測皆
mutation-verified。code-reviewer review：0 must-fix、0 should-fix、2 nice-to-have，Approve。
backend 未動 1103 passed 不變；frontend 1236→1244 passed（+8 新測）、tsc 0、build OK。
前一 session：WMOM-20260924-02 — `WMOM-20260923-10` sub-task：`FarmSelector.tsx`
authFetch 補齊：sidebar 底部風場切換器 3 處 fetch 呼叫（GET 列表 + POST 切換/建立，後兩者皆
`SUPERVISOR`-only 寫入）全改 `authFetch`，新增 4 測皆 mutation-verified。code-reviewer
review：0 must-fix、0 should-fix、2 nice-to-have，Approve。backend 未動 1103 passed 不變；
frontend 1232→1236 passed（+4 新測）、tsc 0、build OK。
前一 session：WMOM-20260924-01 — `WMOM-20260923-10` sub-task：`FaultInjectionPanel.tsx`
authFetch 補齊：`/admin` 故障模擬頁 6 處 fetch 呼叫（含 3 個 `SUPERVISOR`-only 寫入：注入/清除
故障/執行測試計畫）全改 `authFetch`，比照姊妹 PR（WMOM-20260923-07/-09）手法。新增 5 測（已登入
時 mount 3 條 GET + 3 個寫入端點皆帶 `Authorization` header；未登入時驗證過渡期行為不變），皆
mutation-verified。code-reviewer review：0 must-fix、0 should-fix、2 nice-to-have（皆為記錄性
說明，不需改動），Approve。backend 未動 1103 passed 不變；frontend 1227→1232 passed（+5 新測）、
tsc 0、build OK。）
前一 session：**WMOM-20260923-07 — PageHeader 按鈕 sub-task a：風場總覽「匯出」接線**：
`WMOM-20260507-02` 清單第一項——`FarmOverview.tsx` 的「匯出」鈕原是零功能 placeholder，本次接
`GET /api/export/snapshot`（後端 `require_authenticated()` 閘門）：`handleExportSnapshot` 走既有
`authFetch`（非裸 `fetch`，正確帶 `Authorization` header）→ `resp.blob()`（不解析 JSON、保留原始
位元組）→ 沿用 reporting module 既有 `downloadBlob` 工具觸發瀏覽器下載
`farm-snapshot-{YYYY-MM-DD}.json`；`Btn` `loading` state 覆蓋下載期間；失敗僅 `console.error`
（沿用劉老師 2026-05-07 對本 issue 的決定「沒作用沒關係，開發階段」，不彈 alert）。新增 4 測
（happy path Blob+檔名斷言 / **`authFetch` 帶 token 的 Authorization header** / loading 中
disabled→完成恢復 / 非 2xx 失敗態），5 個關鍵路徑皆 mutation-verified（含 code-reviewer review
中途抓到的 1 個測試 gap：原 happy-path 斷言用 `expect.any(Object)` 驗 fetch 第二參數，無法區分
`authFetch` 與裸 `fetch`，補開專測直接斷言 header 內容並 mutation-verified 確認會抓到回退成
裸 `fetch` 的 regression）。code-reviewer review：0 must-fix，2 should-fix 全數採納（上述 auth
header 測試缺口 + 測試檔一則誤導性註解「沿用 MonthlyReportPanel 範式」已更正說明本檔實為本
repo 首次為此情境引入 `vi.mock` reportingService 模式）+ 3 nice-to-have（同檔案內既有
farm-trend fetch 同款需要 auth 卻仍用裸 `fetch` 的既存缺口，登記為新 follow-up
issue **WMOM-20260923-08**、不阻塞本次；unmount guard／UTC 檔名日期兩項判定非阻塞不採納），
Approve。backend 未動 1103 passed 不變；frontend 1216→1220 passed（+4 新測）、tsc 0、
vite build OK。`WMOM-20260507-02` 清單尚餘 5 項（b~f）。）
前一 session：**WMOM-20260923-06 — 情境比較分析 A2 Part 4：跨情境差異圖**：DEC-20260720-02
A2 epic 完整範圍至此全數完成，詳見下方 issue 條目。）
前一 session：**WMOM-20260923-05 — `Sidebar.tsx` component render 測試**：前一
session（WMOM-20260923-04）逐檔評估 `components/ui/*.tsx` 9 支 primitive 檔案時，判定
`Sidebar.tsx`（220px 主導覽，294 行）範圍較大另開一支，本次接手——全站唯一主導覽入口先前
完全零 `__tests__`。新增 `components/ui/__tests__/Sidebar.test.tsx`（23 tests）：
primary/secondary 導覽項目渲染（lang zh/en、active 樣式、badge 顯示條件含 `badge=0`
falsy 邊界）、onSelect/onMobileClose 點擊行為（含 desktop 未傳 `onMobileClose` 的 optional
chaining 安全性）、backend 健康狀態 dot、lang/theme 切換按鈕（透過真實 `useTheme().toggle()`）、
footerExtra 條件渲染、mobile drawer 響應式行為（`window.innerWidth < 768` 的
fixed/sticky + transform + 遮罩點擊關閉）。5 個關鍵邏輯分支手動 mutation-verified。零
production 變更。code-reviewer subagent review：**1 must-fix（已修）**——work-log 原稿
缺 Implement/Verify/Review/Wrap-up 段落且自我指向不存在內容，已補齊；**2 should-fix 全數
採納**：(1) 主題切換測試會把 `'dark'` 寫進真實 `localStorage['wmom.theme']`，同檔案內
vitest per-file isolation 下後續測試可能讀到污染值（本檔是本 repo 第一支真正呼叫
`toggle()` 的測試），`afterEach` 加 `localStorage.clear()`；(2) backend 健康狀態 dot
測試原用全域 `querySelector('span[aria-hidden]')`，但頁面另有 theme 按鈕圖示同款屬性，
改用 `getByText(...)` 先定位到文字所在 row 再 scope 查詢，避免隱性耦合 DOM 順序。1
nice-to-have（`NavIcon` active/inactive 顏色分支未斷言）未採納，留待未來。皆
mutation-verified/重跑確認後 Approve。backend 未動 1103 passed 不變；frontend
1148→1171 passed（55→56 files）、tsc 0、build OK。
前一 session：**WMOM-20260923-04 — `components/ui` primitives（`StatusPill`/`Charts`）
測試補齊**：TODO.md 點名「ui primitives 目前零 `__tests__`，尚未評估是否需要」——逐檔讀過 9 支
檔案（1220 行）後判定：`Btn`/`Card`/`Field`/`Stat`/`PageHeader` 純展示型、已被全站既有 page-level
測試間接覆蓋，ROI 低；`Logo`/`Sidebar` 範圍較大另開一支；`StatusPill.tsx`（3 支狀態顏色映射純
函式）與 `Charts.tsx`（`MiniSparkline`/`BigChart`/`HealthBar` 的 SVG path 數學 + clamp + 顏色
門檻）有實際邏輯分支值得補測試。新增 `StatusPill.test.tsx`（27 測）+ `Charts.test.tsx`
（21 測），6 個關鍵分支手動 mutation-verified。零 production 變更。code-reviewer subagent
review：0 must-fix，2 should-fix 全數採納（issue 未登記進 ISSUES.md/STATUS.yaml；docstring
用詞「比照既有慣例」易誤讀成沿用而非本 repo 首次引入此模式，已改寫）+ 1 nice-to-have 採納
（`BigChart` events 測試從「存在性斷言」改精確 `cx` 座標斷言，mutation-verified）+ 1
nice-to-have 不採納（`hexToRgb` helper 兩處重複，reviewer 亦判斷不急著抽），Approve。
backend 未動 1103 passed 不變；frontend 1100→1148 passed（53→55 files）、tsc 0、build OK。
前一 session：**WMOM-20260923-03 — 情境比較分析 A2 Part 3：跨情境相對時間對齊時序疊圖**
（DEC-20260720-02，決策更新 `DEC-20260923-01`）：連續兩個 session 把「相對時間對齊疊圖」標成
「需要新後端端點」而延後；本次判定不需要——既有單情境端點 `GET /api/scenarios/{id}/turbines/
{tid}/history`（A1 已在用）+ 前端已持有的 `config.sim_start` 就足以純前端算相對時間對齊，零後端
變更。新增 `utils/scenarioTimeline.ts`（純函式）+ `ScenarioCompareTimelineView.tsx`（新頁籤：
機組+指標選擇器、每情境各自 fetch、recharts 各 `<Line>` 自帶 `data` 疊圖、純 DOM 圖例因應 jsdom
限制），`ScenarioCompareAcrossView.tsx` 加頁籤列（摘要並排/時序疊圖）。只做疊圖，差異圖（Part 4）
留待下個 session。4 個關鍵分支手動 mutation-verified。code-reviewer subagent review：**1
must-fix（架構翻案未寫進 decision_log，已補 DEC-20260923-01）**+ **2 should-fix 全數採納**
（① recharts 跨線 tooltip 精確比對非最近點、取樣間隔不同時可能只命中部分情境——非 bug，已加註解
+ UI 說明；② 單一情境 fetch 失敗原本靜默併入「無資料」，新增獨立 `failed` 旗標 + banner 區分，
2 測 + mutation-verified）+ 1 個 nice-to-have（docstring 歸屬）已修，2 個影響有限暫不動，
Approve。backend 未動 1103 passed 不變；frontend 1067→1100 passed（+33 新測）、tsc 0、
vite build OK。）
前一 session（2026-09-23）：**WMOM-20260923-02 — `FaultInjectionPanel` component render 測試**
（EPIC-M5 測試覆蓋擴大，`MaintenanceHub` 同批 untested 大元件的最後一支）：`/admin` 故障模擬
頁面元件（555 行）先前零 component 測試，比照 `TrendChartPanel`/`SettingsPage` 範式（fetch mock
+ fake timers）補上 40 測（PageHeader/注入參數 Fields/inject·clear all/活躍故障表/診斷測試
計畫卡片/執行測試計畫+結果卡/3s 輪詢與 unmount cleanup），6 個關鍵邏輯分支手動 mutation-verified。
code-reviewer review：0 must-fix，2 should-fix 全數採納（`scenario_id ?? name_en` fallback 優先
順序對照測試；`.parentElement` DOM 遍歷 scoping 技術債留待日後統一處理）+ 3 nice-to-have 未採納，
Approve。純測試新增；backend 未動 1103 passed 不變；frontend 1027→1067 passed（+40 新測）、
tsc 0、vite build OK。
session #8（2026-09-23）：**WMOM-20260923-01 — `MaintenanceHub` component render 測試**：
`/admin/maintenance` 頁面元件（439 行）先前零 component 測試，比照 `DispatchModal` 範式補上 49 測，
5 個關鍵邏輯分支 mutation-verified。code-reviewer review：0 must-fix，3 should-fix 全數採納
（「最後一位無分隔線」斷言修正、`WeekCalendar` 星期分桶測試精確 scope、技師非 ON_DUTY 查表
fallback 覆蓋）+ 4 nice-to-have 採納，production 加一行 `data-testid` 供測試選取，Approve。
frontend 978→1027 passed（+49 新測）、tsc 0、build OK。
session #7（2026-09-22）：**WMOM-20260922-04 — 情境比較分析 A2 Part 2 前端：
跨情境摘要比較 UI**——消費前一 session 已完成但無前端呼叫方的 `GET /api/scenarios/compare`，
「過去情境」清單新增勾選（2–5 個）+「比較所選」→ 新頁 `ScenarioCompareAcrossView`（風場層
rollup 並排：headline 卡片 + 指標選擇 + 長條圖 + 全指標並排表），與 A1 對稱（比較單位是情境而非
機組）。開發過程中自行抓到並修正 2 個真實 bug（並排表格式化誤用目前選中指標的格式化函式；刪除
已勾選情境未同步清除勾選，會讓後續 `/compare` 因殘留失效 id 整批 404），皆已測試鎖住 +
mutation-verified。code-reviewer review：0 must-fix / 0 should-fix / 3 nice-to-have（皆非阻塞，
未採納），Approve。backend 未動 1103 passed 不變；frontend 961→978 passed（+17 新測）、tsc 0、
build OK。
session #6（追蹤檔更正，無程式碼變更）：確認 CI runner 基礎設施疑似恢復（PR #162 全自動
auto-merge）。session #5：**WMOM-20260922-03 — 情境比較分析 A2 Part 1：跨情境
摘要並排端點** `GET /api/scenarios/compare?ids=1,2,3`——重用 A0 單情境摘要邏輯，依請求順序並排回傳；
新增 HTTP 層路由順序守門測試守住「`/compare` 必須註冊在 `/{scenario_id}` 之前」這個易踩雷點。
code-reviewer review：0 must-fix，1 should-fix（改 `asyncio.gather` 平行取代序列 await）+ 2
nice-to-have 已採納，皆 mutation-verified。backend 1094→1103 passed；frontend 未動 961 passed
不變。
session #4：**WMOM-20260922-02 — PR D：`GuidedTourPage` inline
component remount 修**——DEC-20260720-01 拆的 PR D 殘留項，5 個純展示用子元件（`Eyebrow`/`ModChip`/
`Beat`/`Story`/`Row`）原定義在 `GuidedTourPage` 函式體內，每次 render（含跟 step 無關的 theme 切換）
都重新產生新 component type，逼 React 整棵子樹 unmount/remount；提升到 module scope 解決，比照同日
`ScenarioTrendView`（WMOM-20260720-13）同款修法。新增 DOM node identity 回歸測試，mutation-verified。
frontend 960→961 passed；backend 未動、1094 不變（PR #160）。
session #3：**WMOM-20260922-01 accelerated 模式 stop() 響應性收尾**——`_loop` accelerated 分支
（`time_scale>1`）的 `time.sleep(wall_sleep)` 同款不可中斷，改 `Event.wait()`，mutation-verified
（PR #158）。session #2：**WMOM-20260720-13 A1 round-2 follow-up 全修（4 個 Should-fix）**（PR #157）。
session #1：**WMOM-20260720-04 + WMOM-20260720-08 live/OPC 後端硬化收尾**——M6 現場部署唯一硬阻塞。

⚠ **CI runner 基礎設施當日全程失效（帳號/組織層級問題，仍待人工排查）**：每一個 CI run 皆在數秒內
`runner_id: 0` 失敗、auto-merge 全數 `skipped`，PR #157 / #158 / #159 均由劉老師人工合併，
詳見 TODO.md 頂部警語。

📌 **統計數字的合併事故（已修復，供日後警惕）**：#157 與 #158 各自把 `done` 從 102 改成 103，git 視為
同一筆文字變更只計一次 → main 一度出現 `11+0+0+103=114 ≠ 宣告的 total 115`。PR #159 更正為 `done: 104`
後，又與 PR #160（+WMOM-20260922-02）的 squash merge 相撞，**同時損壞了 STATUS.yaml（重複鍵 + 引號外
的孤兒文字，YAML 直接無法解析）、ISSUES.md（孤兒統計列）與 TODO.md（區塊重複）**，已於後續修復 PR
一併修好。目前正確基準：`open 11 / in_progress 0 / blocked 0 / done 105 / total 116`。
**每個 session 收尾前請自行重算 `open+in_progress+blocked+done == total`，不要相信自動合併的結果。**

> 📁 2026-07-18 以前的統計 blurb（auth 全面完成 / GuidedTourPage / Settings 風速修正等）已封存，完整紀錄見 git log 與下方各 `### WMOM-*` / 📌 session 區段。

> 📁 前一筆詳細 changelog（2026-06-07/08，FarmSelector render 測試 + M5 大推進）已封存到 work-logs/2026-06/；各 issue 詳細紀錄保留於下方 `### WMOM-*` 區段。

> 📁 更早一筆 changelog（WMOM-20260607-03 EventComparisonView）詳見 work-logs/2026-06/2026-06-07-eventcomparisonview-render-tests.md；各 issue 詳細紀錄仍保留於下方 `### WMOM-*` 區段，更早 session 的 changelog blurb 已封存到 `docs/legacy/issues_changelog_archive.md`。

---

> 📁 更早的 session changelog 已封存到 [`docs/legacy/issues_changelog_archive.md`](docs/legacy/issues_changelog_archive.md)（避免本檔無限膨脹；完整 work-log 在 `work-logs/`）。

---

## 📌 2026-07-16 session 新增 issue（專案檢視 follow-up）

**Done（#105-108, #110, #112-#113, #115-#122）**
- **WMOM-20260716-01** — 專案檢視（`PROJECT_REVIEW_2026-07-16.md` F1-F6）+ P0 onboarding 文件真相對齊 + CI 補 monitoring/physics（#105 #106）✅
- **WMOM-20260716-02** — M6 部署決策簡報（auth/footprint）+ openopc2 GPL/體積標示 + footprint 量測（#107）✅
- **WMOM-20260716-03** — M6-4 真 auth 基礎層：stdlib JWT + RBAC + login，非破壞（#108，DEC-20260716-01）✅
- **WMOM-20260716-04** — auth follow-up：DB-backed user store（`SqlUserStore`）+ admin 建帳/列帳 API（`/api/auth/users`）+ env bootstrap 首個 admin，非破壞（+17 tests, #110）✅
- **WMOM-20260716-05** — auth follow-up：全 5 module router（含 monitoring 9 支 + workflow + cost + reporting + knowledge）授權強制遷移 + 前端真登入頁與 AuthProvider（#112-#113, #115-#122）✅

**Done（footprint follow-up）**
- **WMOM-20260716-06** — ✅ **footprint CPU-torch pin**（Dockerfile，DEC-20260716-02）：多個 session
  因「本地無 docker daemon」卡住的 follow-up，本次 preflight 意外發現本 sandbox 這次可手動啟動
  `dockerd` 成功，接手實測收尾。`Dockerfile` 在 `pip install -r requirements.txt` 前新增一行
  `pip install torch --index-url https://download.pytorch.org/whl/cpu`，讓
  `sentence-transformers>=3.0` 隱含的 torch 依賴先被 CPU wheel 滿足，避免 pip 在 linux 預設解析出
  CUDA 版本 + 整批 `nvidia-cu13*` 函式庫（本容器無 GPU 純浪費）。`requirements.txt` 不動，維持 dev
  端 GPU 相容。
  - **實測（非僅理論推導）**：`docker build` 改前 image content size **3.37GB**（含
    `torch-2.14.0+cu130` + `triton` 247.9MB wheel + 全套 `nvidia-cu13*`）；改後 **550MB**
    （`torch-2.14.0+cpu`，`torch.cuda.is_available()==False`）——省下 **~2.8GB**，優於
    DEC-20260716-02 原估「砍半到 2-2.5GB」。`sentence_transformers`/`chromadb` import smoke test
    正常；進一步疊上真正 app 程式碼層（`run.py`+`modules/`+`shared/`）`docker run` 起容器，
    `curl /api/health` 回應 200 OK + 正常啟動 log，確認不只是 pip install 成功、而是整個 FastAPI
    app 在 CPU-only torch image 內能正常開機服務。
  - **環境限制**：本 sandbox outbound HTTPS 走 TLS 攔截代理，量測用 image 額外加了「安裝代理
    CA + `--network host`」兩行 work-around 才能連上 pypi/download.pytorch.org——這兩行純屬本
    sandbox 量測腳手架，**未進入 commit 的 `Dockerfile`**，已於驗證後連同所有 docker
    image/container/build cache 一併清除。
  - 🔍 **code-reviewer subagent review**：0 must-fix。1 should-fix（本節 ISSUES.md 統計表未同步）
    已修（見下方統計表）；1 nice-to-have（狀態標記格式，本節已改用標準 `✅`/completion summary
    格式）已採納；另指出一個非阻塞的已知風險供未來參考——目前作法依賴 pip「已滿足依賴不重裝」的
    resolver 行為，若未來 `sentence-transformers`/`chromadb` 升級要求比 CPU wheel index 當下更新
    的 torch 版本，pip 可能 backtrack 改從預設 index 重裝回 CUDA 版本、且無 CI image build 自動
    偵測（CI 目前不 build Docker image），屬 DEC-20260716-02 已知並接受的風險，非本次需解決範圍。
  - 本機 backend/frontend 自我測試套件（純 host 環境，不涉及 Docker）未受影響：backend
    `1103 passed, 7 skipped, 1 xfailed`；frontend `1216 passed`（58 files）、tsc 0、build OK。
  - **Reference**: work-logs/2026-09/2026-09-23-footprint-cpu-torch-pin.md

---

## 📌 2026-07-18 session 新增 issue（模擬運作模式 + 機組資料修正）

> 用戶實測機組資料 → 反映風況設定/呈現 6 點問題 → 深挖出「連續即時模擬 + 持續落地」的架構質疑。
> 拍板 **DEC-20260718-01：模擬改雙軌（Scenario 批次生成為主 / Live 實接連續落地）**。

**Done**
- **WMOM-20260718-01** — 🔵 修「Settings 改風速對 sim 無反應」：`baseWindSpeed` 前端 `simChanged`
  偵測漏掉 + 後端 in-place 分支丟掉，改用 `wind_model.set_override()`（+6 tests；PR #123 merged）✅
- **WMOM-20260718-02** — 🟡 **DEC-20260718-01 模擬運作模式雙軌決策**（PR #124 merged，方向拍板）✅

**In progress / Open**
- **WMOM-20260718-03** — 🟡 #2 scenario-setup 流程（雙 PR）。
  - **後端 primitive（#125 merged）✅**：`generate_bulk` 新增 `fault_schedule`（於指定 sim-time
    注入排定故障，事件用模擬時間戳）+ `on_fault_injected`；`generate-bulk` 端點接 `_parse_fault_schedule`；
    `run_test_plan` 重構委派去重（+19 tests，含 code review 修正）。
  - **前端情境頁（#126 merged）✅**：新增「情境」nav 獨立頁 `ScenarioPage`（選風況 profile + 時長 +
    解析度 + 故障排程增刪 → POST wind + generate-bulk → 結果卡 + 跳歷史探索）；`authFetch` enforce-ready；
    新增 `scenario` nav 圖示（+18 render tests）。
  - **情境頁 code review 修正（本 PR）**：風況 POST 檢查 `res.ok`（原未檢查 → 可能用殘留風況生成卻
    顯示成功）；`severityRate` 夾限 [0.00001, 0.1]（原 `|| 預設` 會把 0 靜默換掉、負值直送後端）；
    成功後清「生成中」訊息；補 7 tests（風況失敗中止 / 速率 0/負/超界夾限 / 空清單 disabled / 時長越界）。
- **WMOM-20260718-04** — 🔵 #3 狀態可見性。
  - **主 PR（#128 merged）✅**：turbine 詳情在功率≈0 時顯示「為何不發電」chip（`noPowerReason`）+
    App header 當前風場 context strip（風場名 + 台數 + 資料來源）。+12 tests。
  - **code review 修正（本 PR）**：🔴 `dataSourceLabel` 修 `MODBUS_TCP` 誤標成「模擬」（真實資料源）；
    `noPowerReason` 人為停機(7/9/2)優先於風速（避免正常停機遇高風誤標切出）、OFFLINE tone 對齊
    `turbineStatusTone`(muted)、加 NaN 防禦、複用 `TUR_STATE_LABELS`；抽 `utils/farmHeader.ts`
    （`dataSourceLabel`/`parseActiveFarm`）+ health poll 的 res.json() 失敗不再誤判後端不健康；+14 tests。
- **WMOM-20260718-05** — 🔵 #5 turbine 顯示重設計（本 PR）：把 `TrendChartPanel`（預設即 Power & Wind
  即時趨勢，讀真實 /api/turbines/{id}/trend）從左欄最下**拉到最上**當主圖 + 重下標題「發電量 vs 風速 ·
  過去到現在」；四色 mini-trend（3/4 為合成假資料）**降級到左欄最下**（發電量/風速已在主圖 + hero 呈現）。
  +3 render tests（DOM 順序 / 主圖掛載 / en 標題）。**收尾 DEC-20260718-01 全 5 階段**。
- **WMOM-20260718-06** — 🔵 趨勢圖雙 Y 軸（本 PR，#5 follow-up）：用戶反映功率（數百 kW）與風速
  （個位數 m/s）同軸 → 風速被壓貼底看不見。`TrendChartPanel` 加雙 Y 軸——量級差一個數量級以上的
  tag（`rightAxisTags` 純函式判定）移右軸、各自 auto-scale；單一線的軸用該線顏色標示。+8 unit tests。
- **WMOM-20260718-07** — 🔴 CORS：情境模擬「生成情境」JSON POST 被瀏覽器 CORS 擋（`OPTIONS ... 400`）。
  根因＝舊版 Starlette（<0.19）不展開 `allow_methods=["*"]` → POST preflight 落空（GET 不 preflight 故正常）。
  `server.app` CORS methods/headers 改**明列**（跨 Starlette 版本穩定，利客戶部署）+3 preflight regression tests。
  註：用戶本機另需升新 Starlette 才立即生效（但升級要小心 pymodbus，見 -08）。
- **WMOM-20260718-08** — 🔴 pymodbus 版本上限：`pip install -U` 把 pymodbus 拉到 3.14（`>=3.5` floor
  太鬆），3.11+ 重寫 datastore 令 `ModbusSequentialDataBlock(0,…)` → `TypeError: 0 <= address < 65535`、
  app 啟動失敗。requirements 改 `pymodbus>=3.5,<3.8`（3.5–3.7 用舊 datastore、code 已相容 3.7）。
  用戶本機需 `pip install "pymodbus==3.6.9"` 降回相容版。
- **WMOM-20260718-09** — 🔴 non-finite 防呆：某風場的風機規格讓上游物理發散成 inf/nan →
  `[Simulator] Error: cannot convert float infinity to integer`（Modbus int() 崩）+ fatigue numpy
  warning + 前端 recharts 畫壞。修：`RainflowCounter.add_sample` 忽略非有限；`engine._zero_non_finite`
  每步把 SCADA 的 inf/nan 就地歸零（單一 choke point）。+4 tests。**註：當時猜「風機規格異常」為
  根因是錯的——真根因見 -10。而且該防呆放在 model.step 之後，攔不到 step 內部的 round(inf) 崩。**
- **WMOM-20260718-10** — 🔴 **真根因＋根治**：物理積分在 **dt>~5s 數值發散**（rotor speed 爆到
  ~1e5 rpm → imbalance `**2` overflow → inf）。generate_bulk 用大 time_step（10/60s）換速度，正好
  踩進不穩定區 → `_apply_sensor_model` 的 `round(inf)` 拋 OverflowError → 「生成情境」500，前端**誤報
  CORS**（500 無 ACAO）。修：(a) `generate_bulk` 把每個輸出步拆成 ≤5s 子步跑物理（`_MAX_PHYSICS_DT`），
  輸出仍以 time_step 為節奏；(b) `_apply_sensor_model` 的兩處 `round()` 加非有限防呆（step 內安全網）。
  實測 time_step=60 + moderate profile：rotor speed 穩在 ~20 rpm、零 inf。+1 stability regression test。

## 📌 2026-07-19 session 新增 issue（Scenario 上線實測 follow-up）

> DEC-20260718-01 Scenario 模式上線後，用戶實測跑通完整案例（注入→分析→開單→維護解決→復歸）
> 並回報 4 點：#1 案例跑通 ✅、#2 復位語意 bug、#3 啟動流程、#4 情境保存。

**Done**
- **WMOM-20260719-01** — 🔴 復位(reset) 語意 bug：`/api/control/command` 的 reset 分支多做
  `fault_engine.clear(turbineId)`，一按復位就刪掉未解決故障、帶病機組立刻復電（用戶：照理應不行）。
  修：移除該 clear；引擎本就每步對 tripped 故障重新 `cmd_emergency_stop`，故復位後帶病機組被
  重壓在跳機(7)↔重啟等待(3)、永不復電；唯一清故障路徑保持維護中心 `/api/faults/clear`。
  +3 引擎層 tests；code review Approve（0 must-fix / 4 should-fix 已收）。PR #137。

**方向已定（用戶選「先 #4 再 #3」，DEC-20260719-01）**
- **WMOM-20260719-02** — ✅ **#4 情境保存/調閱（雙 PR，done）**。根因＝`generate-bulk` 把資料寫進
  當前 active session、無情境識別 → 融進歷史。情境建模成 `config_json.kind=="scenario"` 的專屬
  ended session。
  - **後端（#138 merged）✅**：`query_history` 加 `session_id` 隔離；storage 加 `list/get/delete_scenario`
    + `update_session_config` + `SCENARIO_KIND` + 4 表 session_id 索引；`generate-bulk` 帶 `name` →
    開情境 session 寫入/回填/end（失敗 try/except 收尾）、回傳 `scenario_id`；新 `/api/scenarios`
    router（list/get/history/delete，delete=ADMIN）。+11 tests（7 storage + 4 endpoint），端到端 verify。
  - **前端（本 PR）✅**：ScenarioPage 加情境命名（留空自動命名）+「過去情境」清單（觀察/刪除）+
    observe 模式；新 `ScenarioDetail`（發電量 vs 風速雙軸趨勢 + 故障事件，複用 `rightAxisTags`）。
    +14 render tests（ScenarioPage +8 / ScenarioDetail 6），前端 905 全綠。
- **WMOM-20260719-04** — ✅ **#3 啟動 gate（done）**：開機不自動跑預設風場（`app.py` lifespan idle，
  不建 simulator、不產資料）；新增 `/api/source`（status/select）+ broker `source_active/kind` 狀態機
  + `select_view_only`（view 模式不起任何來源）；前端 `SourceSelectPage` 四卡全屏（實接/即時模擬/
  產生情境/調閱過去情境）+ App gate（依 `/api/source/status`，登入後重查）。+12 tests（後端 7 +
  前端 5），e2e verify 開機 idle。**DEC-20260719-01 三階段全完成，Scenario 實測 follow-up 收尾。**
- **WMOM-20260719-05** — ✅ **#140 review follow-up（done）**：#140 合併後 review 抓到 Must-fix——
  `select_view_only` 沒把 storage 重指 active farm DB（第一動作就 view → 情境清單讀到空的 legacy
  DB，即 #4「情境調不回來」新根因）。修：view 補 `_init_farm_storage`；+回歸測試（原會 fail）+
  app-level verify。連收 should-fix：live 需 SUPERVISOR（enforce 開時）、gate 抽 `useSourceGate` hook
  ＋登出防呆＋6 測、fixture 隔離修正；nice：health 回 sourceActive/kind。backend 98 / 前端 919 全綠。

## 📌 2026-07-20 session 新增 issue（#3 上線後實測 bug）

**Done**
- **WMOM-20260720-04 + WMOM-20260720-08** — 🟢 **live/OPC 後端硬化（M6 現場部署唯一硬阻塞）
  → PR #156（CI 綠後 auto-merge）**：#144/#146/#147 review 累積延後的 5 個子問題，排 M6 實接前一次做完：
  (1) `DataBroker.stop()` 之前未呼叫 `_opc_adapter.stop()` → 切走 live 後孤兒輪詢 thread 續跑並繼續寫入
  **新** session（與 #142 同類 orphan-thread）——`stop()` 補上停 + 清空參照；(2) 起 live 需 SUPERVISOR、
  切走 live（回 simulation/scenario/view）卻無角色檢查的不對稱——`/api/source/select` 對「目前來源是
  live 且切走」比照起 live 同樣要求 SUPERVISOR；(3) `config.py::set_simulation` 在 active source 非即時
  模擬（view/live/scenario）時會落到 `switch_mode(SIMULATION)` 悄悄切回、斷 live SCADA——definitive fix
  改為直接 409 拒絕（#146 前端 gate 只能 best-effort，這裡是後端最終防線）；(4) `DataBroker.start/stop/
  switch_mode` 全程無鎖，真併發呼叫（如連點兩下 `/api/source/select`）會撞 `_start_maintenance` 讀到
  已賦值但尚未 `.start()` 的 thread、或併發寫同一 farm registry / SQLite（實測重現
  `IntegrityError: UNIQUE constraint failed: farms.farm_id` + `OperationalError: database is locked`）
  ——加 `threading.RLock`（可重入，因 `switch_mode` 同執行緒內會呼叫 `stop()` 再 `start()`）；自行擴大
  盤點後發現 `select_view_only()` / `switch_farm()` 兩個公開入口也在 `stop()` 之後繼續改
  `source_kind`/`simulator`，同樣需要這把鎖，一併補上（確定性延遲測試重現：不鎖時
  `select_view_only` 最終回報 `source_kind=view` 但背景其實有交錯插入的 `start()` 留下的
  maintenance thread 還在跑）；
  (5) `simulator/engine.py` `_loop` real-time 分支的 `time.sleep(time_step)` 不可中斷，`stop()` 撞上該次
  睡眠得等它自然結束才能 join——比照 #147 已修的 maintenance thread，改 `threading.Event().wait()`
  可被 `stop()` 的 `set()` 立刻喚醒。5 項皆獨立 mutation-verified（逐一改回舊邏輯 → 對應新測真的 fail →
  還原）；(4) 額外用 4 threads×30 輪併發壓測腳本直接驗證：無鎖時 20s 內即重現 15 次真實例外，加鎖後
  同壓測 0.77s 完成、零例外。**code-reviewer subagent 一輪 review**：2 Must-fix（皆已修）——
  (a) `switch_farm()` / `select_view_only()` 兩個公開入口也在 `stop()` 之後繼續改共用狀態，未一併
  上鎖之處已在自查中補上，但 review 額外指出這正是 ISSUES.md 自陳的 `farms.farm_id` UNIQUE 撞鍵
  症狀的殘留路徑，補了確定性延遲測試鎖死；(b) `OPCDAAdapter._poll_loop`（Z72 預設輪詢間隔 17 秒）
  的 `time.sleep` 同款不可中斷，`stop()` 的 `join(timeout=10)` 常態性小於 poll_interval 而逾時，
  孤兒 thread 續寫新 session 的窗口只是縮小、沒真正關閉——比照 engine.py 同款改
  `threading.Event().wait()`。另 1 Should-fix：壓測用的 storage mock 在 `_init_farm_storage()`
  換掉 `self.storage` 後失效（monkeypatch 打在舊 instance 上），改為預先設定 `_active_farm_id`
  讓該分支全程不觸發。monitoring +17 測（1093 passed / 7 skipped / 1 xfailed）。frontend 無改動、
  957 passed / tsc 0 / build OK 全綠回歸驗證。
- **WMOM-20260720-01** — 🔴 **generate-bulk「database is locked」（Windows 實測 500）→ PR #142 merged**：
  選「即時模擬/產生情境」後 Live 迴圈與批次並行（`_running` 同為兩者旗標）→ 兩 writer 並寫同一
  SQLite + `store_reading` 逐列 commit → Windows 鎖競爭耗盡 busy_timeout。修：(1) 批次期間暫停 Live
  迴圈，抽共用 context manager `DataBroker.pause_live_for_batch()`（config.py generate-bulk +
  faults.py run_test_plan 共用），批次續跑改用**獨立 `_bulk_running` 旗標**與 `_running` 解耦、`stop()`
  後**阻塞式再 join** 消除「join 逾時 → 舊 thread 借屍還魂 + 洩漏」；(2) `store_readings` 改單一
  transaction；(3) Modbus 起不來降級（抽 `_start_modbus_for`）。**兩輪 code review**（round 1 修 3
  Must-fix；round 2 確認 production 正確 + 補齊測試假綠並逐一 mutation 驗證）。monitoring 112 /
  physics+e2e 127 全綠。
  - 使用者其餘：#1 view 無情境＝空（**預期**，已有空狀態文案）；#2 未選風場產生情境「無法啟用」
    → **已定位根因**（view 模式不起 simulator），拆為 **WMOM-20260720-02**。

- **WMOM-20260720-02** — 🟡 **#2 情境頁「未起模擬就生成」guided activation → PR #143 merged**：使用者從
  「調閱過去情境」（view，`simulator=None`）進來到情境頁按生成 → `400 Simulator not running`＝「無法
  啟用」；後來「選風場」順帶起了 live 迴圈才能生成（正是撞 #4 的路）。approach「**一鍵啟動提示**」：
  情境頁偵測來源種類（`/api/source/status`），非 simulation 則停用「生成」並顯示提示 +「啟動模擬以生成」
  按鈕（`/api/source/select {mode:simulation}`）。純前端（ScenarioPage）+4 vitest。

- **WMOM-20260720-03** — 🔴 **#143 review Must-fix：live 一鍵切走無確認/無回頭路 → PR #144 merged**：#143
  的「啟動模擬以生成」按鈕對**任何**非 simulation 來源都顯示——包含 `live`（實接現場 SCADA）。現場工程師
  手滑點到會**無預警斷掉真實連線**（`switch_mode` 內 `stop()`），且 App 只在 `sourceActive===false` 時
  顯示選源頁 → UI 無法切回 live。修：`handleActivateSim` 對 `sourceKind==='live'` 加二次確認（比照刪除
  情境的 `window.confirm`）；連收 should-fix：`sourceKind` 改 `SourceMode` 型別、補 live 分支 + 載入中
  不閃動 + `loadFarm` 重載三個覆蓋缺口、失敗解析後端 detail（共用 `parseErrorDetail`）。純前端 +5 vitest
  （2 組 mutation 自驗；兩輪 review approve）。

**Open**
- **WMOM-20260720-05** — 🟡 **設定頁改任何選項就跳回頁頂 → PR #145 merged**：`Section` 元件定義在
  `SettingsPage` render body 內 → 每次 re-render 生出新元件 identity → React 卸載並重建整個表單 DOM →
  捲動/焦點被重置回 top。修：`Section` 移到 module scope。純前端 +1 回歸測試（哨兵 heading `toBe`）。

- **WMOM-20260720-06** — 🟡 **情境=凍結資料集 · PR A：設定依實際來源 gate → PR #146 merged**（DEC-
  20260720-01）：設定頁查 `/api/source/status`，view/live/scenario 時把**模擬參數/風況/電網/機組**以說明
  取代（fail-open）。**兩輪 review 各抓一 Must-fix**：(1) 模擬參數初版沒 gate，但 view/live 下按儲存若
  sim 參數有變 → `POST /api/config/simulation` → 後端 `switch_mode` 悄悄切回 simulation（live 斷 SCADA）；
  (2) gate 只藏 UI 不 reset `formData`，編輯到一半來源被切走仍會夾帶 stale 值送出——`handleSubmit` 送出
  點防守 + 端到端回歸測試。+6 vitest。residual（≤5s 輪詢窗）之 definitive fix 歸 WMOM-20260720-04(3)。

- **WMOM-20260720-13** — ✅ **A1 round-2 pre-merge follow-up，4 個 Should-fix 全修 → PR #157**
  （2026-09-22 autonomous session）：A1（#150）在 round-2 review 回傳前就被合併；review 無 Must-fix
  （功能無損），但點出 4 個 Should-fix，其中 2 個是 round-1 修正時新引入的小回歸。全數修完：
  - ✅ **(1) `scheduleMissing` 防呆 banner 誤報**（`ScenarioCompareView.tsx`）：原判定
    `faultedIds.size===0 && 有機組 faultEvents>0` 無法區分「`fault_schedule` 真的缺」與「存在但正確為空
    陣列 `[]`（刻意的純風況基準情境）」，緊接在有故障情境後生成乾淨情境時 `faultEvents` 被時間窗污染 →
    誤報「未帶排程」。改判 `scenario.config?.fault_schedule === undefined`。+1 回歸測（刻意空排程 + 污染
    faultEvents → 不誤報）。
  - ✅ **(2) 抽出 `ScenarioTrendView` 後切頁籤丟失所選機組**（`ScenarioDetail.tsx` 條件式渲染 unmount 子
    元件、`turbineId` 隨 state 銷毀，切回趨勢頁重設回 WT001）：`turbineId` 提升到 `ScenarioDetail`
    （controlled prop + `onTurbineIdChange`），跨頁籤切換保留選取。+1 回歸測（切比較→切回趨勢，Select
    仍是換過的機組、重抓的是該機組而非 WT001）。
  - ✅ **(3) `ScenarioPage.handleGenerate` 缺端到端回歸測試**：原本 fault_schedule 相關測試都在
    ScenarioCompareView 層、繞過 handleGenerate。新增「生成→觀察此情境→機組比較頁」整條路徑測試，直接
    從 UI 驗證排定故障的機組在比較頁被正確標出。
  - ✅ **(4) `fault_schedule` 在 handleGenerate 映射兩次、形狀不同**（request body 原用 `at_hour`、
    lastScenario 用 `offset_seconds`）→ 漂移風險：抽共用 `toFaultScheduleEntries` helper，兩處共用同一次
    映射（後端 `_parse_fault_schedule` 本就優先吃 `offset_seconds`，確認過對 request body 改送
    `offset_seconds` 相容）。既有「生成時把排定故障轉成 fault_schedule」測試同步改斷言 `offset_seconds`。
  - 純前端，+3 vitest（frontend 957→960），4 處修正逐項 mutation-verified（各自復原成 round-2 描述的
    舊行為，確認對應新/改測試會 fail，再還原）。
  - 🟢 未動（nice-to-have，留待之後）：abort-race 專屬測；`ScenarioConfig`/`SavedScenario` 抽
    `types.ts` 消循環 import；`ScenarioDetail` 加 `key={scenario.id}` 讓 tab 重置不依賴呼叫端 control
    flow。

- **WMOM-20260720-10** — ✅ **情境比較分析 · A1：同情境內比較 → PR #150 merged**（DEC-20260720-02）：消費 A0 summary 端點的
  前端比較視圖——單一情境內比較不同機組，凸顯「有故障 vs 健康機組」的差異（每台機組跨指標比較圖表 +
  faulted/healthy 分群著色 + 風場層 headline）。**faulted 判別由情境 `fault_schedule`（注入排程，session
  隔離、可靠）**，非 summary 的 `faultEvents`（後者走時間窗、`eventsByTimeWindow` 可能混入重疊情境）；
  `faultEvents` 另作為「實際觀測到的故障次數」並列顯示。純函式（判別/排序/分群平均）抽出便於測試、
  mutation-verified。2 輪 review（pre-push round-1 抓 happy-path faulted Must-fix；round-2 於合併後回報
  4 Should → 見 WMOM-20260720-13）。附帶折入 A0 round-2 遺留：`count_scenario_fault_events` docstring 補 `Args:`。

- **WMOM-20260720-09** — ✅ **情境比較分析 · A0：情境摘要端點 → PR #148 merged**（DEC-20260720-02）：`GET /api/scenarios/
  {id}/summary`——給定情境 id，聚合該 session 的物理資料出「每台機組（發電量/容量因數/生產佔比/累積損傷/
  結束 RUL/極限負載/DEL/跳機數/故障事件數）+ 風場層 rollup」。聚合放 storage 層（可測、與端點解耦），
  端點只組裝 + 權限（比照 list/get scenario）。是 A1/A2 的資料基礎，可獨立出價值（前端情境總覽）。
  - **PR #148 review round-1（3 Must + 6 Should + 4 Nice，皆已處理）**：reviewer 用真 physics engine 實測
    抓到聚合語意 bug——🔴 RUL 非單調 + `-1.0` sentinel（不可用 MIN）、🔴 DEL 每 10 分鐘重算覆蓋（不可用
    MAX）→ 兩者改取**每台機組最後一列**真實值（`ROW_NUMBER`），sentinel→None；🔴 async 端點同步阻塞
    SQLite（長情境外插 ~7 分鐘卡 event loop）→ `asyncio.to_thread`。🟡 額定功率釘進情境 session（非 Z72
    機型容量因數才不會 >100%）；🟡 `availability`→`productionRate`（避免撞 reporting 模組定義）；🟡 故障
    計數改 SQL COUNT（無 LIMIT 截斷）；🟡 storage 測改非單調資料守住「取末列」語意。
  - **deferred（本 issue 後續 / 小優化，不阻擋）**：`scenario_turbine_aggregates` 回傳改 TypedDict；情境凍結後
    summary 可預先算好快取（DEC-20260720-01 情境為凍結資料集，算一次終身重用，兼緩解阻塞）。

- **WMOM-20260720-07** — ✅ **情境=凍結資料集 · PR B：產生情境不自由跑 → PR #147 merged**（DEC-20260720-01）：選「產生新
  情境」不再自由跑連續產資料。後端 `broker.start/switch_mode/_start_simulator` 加 `run_loop`，False 時建
  simulator 供批次但**不起自由跑迴圈**；新 `source_kind='scenario'`（app.py `activate_simulation(run_loop)`、
  source.py `mode=='scenario'`、不起 Modbus）。前端 `SourceMode +'scenario'`、App 情境卡→scenario、
  ScenarioPage 生成 gate 放行 scenario + 一鍵啟動改走 scenario、SettingsPage 一併擋 scenario。+8 測
  （backend 4 + 前端 4）。
  - **PR #147 review round-1（1 Must-fix + 4 Should-fix + 2 Nice-to-have，皆已處理）**：
    - 🔴 **Must-fix**：`get_all_turbines()` 在 scenario 穩態（simulator 已建、尚未跑過 step）回傳 N 筆
      重複假 `WT001`（engine `latest_data` 空 dict 佔位 + `_sim_output_to_reading({})` 把 tid fallback 成
      常數）。run_loop=True 下此空窗僅毫秒級無害，scenario 讓它變長效穩態故必現——餵給 `/api/turbines`、
      farm-status、WS 廣播。修：比照 `get_turbine()` 加 `if not output: continue`。+1 mutation-verified 測。
    - 🟡 App.tsx id→mode 抽成純函式 `utils/sourceMode.ts`（+1 測，守住 scenario 卡不得退回 simulation）；
      `activate_simulation(run_loop=False)` 不起 Modbus 補整合測（+2）；source.py/data_broker.py/
      SourceSelectPage 文件補 `scenario`；ScenarioPage sourceKindLabel + data_broker 型別標註。
    - 🟢 **順帶修既有 bug**：`_maintenance_loop` 的 `time.sleep(300)` 不可中斷 → `stop()` 每次卡滿 join
      timeout 5 秒（打在本 PR 主打的「一鍵啟動/切換來源」體驗上，且本 PR 新測是首批觸發它者、+10s CI）。
      改 `threading.Event().wait(300)` 可中斷睡眠，`stop()` 由 5.0s → ~0s。+1 mutation-verified 測。
  - **後續（DEC-20260720-01）**：PR C 檢視情境把 app 掛上去（broker，最大、需子設計）；PR D
    `GuidedTourPage` 同款 remount 修。
  - **並行 epic（DEC-20260720-02）情境比較分析**：A0 情境摘要端點 → A1 同情境內比較 → A2 跨情境比較
    （相對時間對齊）→ A3 事件 session 化/匯出。物理資料已全落地（`scada_json`），純讀取/聚合/UI。
    順序：**B → A0 → C 與 A1/A2 並進**。

**Done（併入 WMOM-20260720-04，見上方「2026-07-20 session」Done 區塊）**
- **WMOM-20260720-08** — 🟢 **切換來源生命週期硬化（stop() 響應性 + 併發）→ 與 -04 同 PR 一併解決**：
  round-2 reviewer 用壓力測在既有碼發現兩處同類「不可中斷睡眠 / 無鎖」問題（#147 只修了 maintenance
  thread 那一處）：(1) `DataBroker.start/stop/switch_mode` 全程無鎖 → `threading.RLock`；(2)
  `simulator/engine.py` `_loop` 的 `time.sleep(time_step)` 同款不可中斷 → `threading.Event().wait()`。
  兩處皆與 -04 用同一把 `_lifecycle_lock` / `_wake` 機制解決，詳見上方 -04 entry。

## 📌 2026-09-01 session 新增 issue（對外素材：介紹影片）

**Done**
- **WMOM-20260901-01** — 🟢 **用 `intro-video` 技能做出 3 分鐘專案介紹影片（含背景配樂）**：
  來源＝本 repo（README / STATUS.yaml / CLAUDE.md / `WorkOrderStatus` 7 state / `Role` 4 角色）。
  產出 `promo/`：18 景 standalone HTML 動畫（5 章色調換場：深海／青／金／紫／藍紫／綠／藍／高對比青）
  + `storyboard.json`（xfade 0.6s）+ `gen_scenes.py`（**改文案的唯一入口**，避免在 18 個檔案裡追 CSS）
  + 成片 `windMindOM-intro-3min.mp4`（**180.0s / 1920×1080 / 30fps**，安靜合成氛圍 -23 LUFS）。
  全片唯一戲劇景＝**Simulator-first「沒有實場也能完整 demo」**；數據景用 6 modules / 998 backend
  + 957 frontend tests / 104 SCADA tags / 11 fault scenarios / 40+ endpoints / 531 RAG chunks。
  用途：M6 客戶接觸（WMOM-20260503-05）與 partner 對接的第一份素材。
  - **限制（下一步升級點）**：repo 內沒有自家 UI 截圖（只有 `openopc2` 第三方文件圖，版權/相關性
    皆不宜入片）→ 全片走 CSS mock。抓 6-8 張真實 UI 截圖過 `prep_assets.py` 換進 `.shot` 版位，
    是這支片投報率最高的改進。
  - **配樂**：使用者未附音檔 → 先用合成氛圍；技能明載「真實音樂 >> 合成」，取得免版稅音樂後
    重跑 assemble（秒級，不必重渲）即可換。
  - 詳見 [`promo/README.md`](promo/README.md) 與
    work-log `work-logs/2026-09/2026-09-01-intro-video-3min.md`。

## 📌 2026-09-22 session 新增 issue（live/OPC 後端硬化 follow-up）

**Done**
- **WMOM-20260922-01** — 🟢 **accelerated 模式（`time_scale > 1`）`_loop` 的 `stop()` 響應性**：
  同日稍早的 `WMOM-20260720-04` + `-08`（PR #156）修好了 `_loop` real-time 分支「`stop()` 撞上不可
  中斷 `time.sleep()`」的問題，但 work-log §7 open questions 留了 accelerated 分支（第 337 行
  `time.sleep(wall_sleep)`）同款問題未修——`set_time_scale` API（`/api/config/time-scale`）可在模擬
  跑著時即時調高倍率，wall_sleep 可達數秒，未修前 `stop()` 得等它自然結束才能 `join()`（逼近甚至超過
  `join(timeout=5)` 預算，與已修的兩個問題同一根因）。修法完全比照 real-time 分支：改
  `self._wake.wait(wall_sleep)`，`stop()` 的 `set()` 立刻喚醒。新增
  `test_stop_returns_promptly_during_accelerated_wall_sleep`（time_scale=2.0、time_step=5.0 讓
  wall_sleep=5s，驗證 stop() 於 1s 內返回），mutation-verified（還原成 `time.sleep` 後測試 4.95s
  fail，還原修正後 3 測全過）。**code-reviewer subagent review**：0 Must-fix，Approve；1 Should-fix
  （`_wake` 欄位宣告處註解只提 real-time 分支、未涵蓋 accelerated 分支）已採納補上；2 Nice-to-have
  （兩處 `_wake.wait()` 可抽 helper；`set_time_scale` 本身不會喚醒正在等待的舊 wall_sleep）記錄但不在
  本次範圍處理，留給未來若需要再開新 issue。monitoring +1 測（1094 passed / 7 skipped / 1 xfailed）；
  frontend 未動於本次修正本身，957 passed / tsc 0 / build OK 全綠回歸驗證（merge 進最新 main 後因
  WMOM-20260720-13 帶入的 3 個新測，整合後應為 960 passed，見下方附帶發現）。
  - **附帶發現（CI 基礎設施失效，截至本條目寫成時仍未恢復）**：本 issue 開發當下，
    `WMOM-20260720-13`（A1 round-2 follow-up，PR #157）本機驗證早已全綠，但 CI runner 基礎設施持續
    失效——當日**每一個** CI run（含 PR #157 / #158 / #159 與跟 PR 無關的 `main` push run）都在 2-8 秒內
    `runner_id: 0` 失敗、check output 全空，多次重跑結果相同，已在 PR #157 / #158 留言完整診斷為
    帳號/組織層級 GitHub Actions 配額或計費問題，非本 repo 程式碼可修復範圍。
    **飛輪停擺**：`auto-merge.yml` 的 run 全數 `skipped`（需 CI 綠才動），**PR #157 / #158 最終是劉老師
    人工合併**（倚賴 autonomous session 的本機驗證），非 auto-merge。PR #158 合併過程中因與 #157 同動
    ISSUES.md / STATUS.yaml / TODO.md 產生 merge conflict，遠端自動解法取了分支側原文而留下失準數字，
    已另開 PR #159 更正（詳見 work-log §4.1）。

- **WMOM-20260922-02** — 🟢 **PR D：`GuidedTourPage` inline component remount 修**（DEC-20260720-01）：
  `frontend/components/tour/GuidedTourPage.tsx` 的 5 個純展示用子元件（`Eyebrow`/`ModChip`/`Beat`/
  `Story`/`Row`）原本定義在 `GuidedTourPage` 函式體內，屬經典 React「unstable nested component」
  反模式——每次 `GuidedTourPage` 重新 render（不只是切換情境步驟，任何觸發 re-render 的變動，例如
  App 的 `ThemeProvider` 切換主題，因為 `GuidedTourPage` 本身呼叫 `useTheme()` 訂閱了該 context）都
  會產生全新的 component type（新函式參考），逼 React 把該子樹整個 unmount 再 remount（展示頁若有
  過渡動畫/焦點狀態會被重置）。與同日 `WMOM-20260720-13`（A1 round-2）`ScenarioTrendView` 修的同一類
  問題（該次是 controlled state 提升；本次是元件本身提升）。
  - **修法**：把 5 個子元件提升到 module scope，維持跨 render 穩定的 component identity。原本透過
    closure 拿到的 `C`（theme palette）：提升後的元件改各自呼叫 `useTheme()`（安全，因
    `GuidedTourPage` 恆在 `<ThemeProvider>` 內渲染）。原本透過 closure 拿到的 `ui`（翻譯器，依賴
    `lang` prop）：`Beat`/`Story` 改接收顯式 `lang: Lang` prop，內部重建局部 `ui` helper；5 處
    `<Story .../>` 呼叫點（`stage()` switch 的 case 1–5）皆補上 `lang={lang}`。
  - **回歸測試**：`GuidedTourPage.test.tsx` 新增一測——掛一顆額外會呼叫 `useTheme().toggle()` 的
    按鈕（不碰 `step` state），點擊切換主題後斷言 `Story`/`Eyebrow` 子樹內某文字節點（情境一 kicker
    「情境一 · 監控總覽」）前後是**同一個 DOM node 物件**（`toBe`/`Object.is`）——代表 React 是就地
    reconcile 而非整棵拆掉重建。**mutation-verified**：把 `GuidedTourPage.tsx` 還原成修正前版本（子
    元件搬回函式體內）、保留新測試 → 如預期 fail（斷言收到兩個不同的 DOM node 物件）；還原修正後
    6 測全過。
  - **驗證**：純前端變更，backend 未動（1094 passed 不變）；frontend tsc 0 error、
    `npx vitest run` 960→961 passed、`npx vite build` OK。
  - **範圍內未動**：ESLint（`react/no-unstable-nested-components`）——本 repo 目前**未設置任何
    ESLint 設定**（無 `.eslintrc*`、無 `eslint` devDependency），DEC-20260720-01 把它列為「可選」，
    新增整套 ESLint 工具鏈屬引入新基礎設施、超出本次單一 bug-fix 範圍，故未做，留待之後若要做前端
    lint 基礎建設時再一併規劃。

- **WMOM-20260922-03** — 🟢 **情境比較分析 · A2 Part 1：跨情境摘要並排端點**（DEC-20260720-02）：
  新增 `GET /api/scenarios/compare?ids=1,2,3`，重用 A0（`WMOM-20260720-09`）的單情境摘要邏輯（抽成
  `_load_scenario_summary` helper 供 `get_scenario_summary` 與新端點共用），依請求 `ids` 順序並排
  回傳多個情境的完整摘要；純函式 `_parse_compare_ids` 處理逗號分隔解析、去重保序、數量邊界
  `[2, 5]`（下限 2——少於 2 談不上比較；上限 5，DEC-20260720-02 原文「挑 2–3 情境」，程式碼註解說明
  留餘裕同時避免單次請求疊加過多長情境聚合掃描拖垮回應時間）。
  - **範圍取捨**：A2 完整範圍（後端對齊端點 + 前端摘要並排/雷達 + 相對時間對齊時序疊圖 + 差異圖）
    橫跨後端聚合、時間對齊演算法、前端多選 UI、疊圖繪製，不適合塞進單一 session。比照 A0→A1 既有
    節奏，本次只做純後端「摘要並排」（Part 1，不需要新資料層工作、設計無歧義、可獨立驗收）；相對
    時間對齊的時序疊圖與差異圖（Part 2，需要新的 `t − sim_start` 對齊邏輯 + 前端疊圖 UI）留給下個
    session；本端點目前無前端呼叫方，是純後端就緒的地基（同 A0 當初模式）。
  - **路由順序**（易踩雷點）：`/compare` 為單一路徑段，**必須**註冊在 `/{scenario_id}`（int 型別
    路徑參數）之前，否則 FastAPI 會用 `/{scenario_id}` 先匹配、把 `"compare"` 嘗試解析成 int 失敗
    → 422，永遠打不到新端點。已確認並在檔案內把新路由放在正確位置，docstring 內也寫明此限制。
  - **回歸測試**：`test_scenario_endpoints.py` +9 tests——整合測試（真情境驗排序/去重/未知 id
    404）、純函式測試（`_parse_compare_ids` 邊界，含「去重後剛好等於上限 5」邊界案例）、**HTTP 層
    路由順序守門測試**（掛真 `FastAPI()` app + `TestClient` 實際打 `GET /api/scenarios/compare`，
    不像其他測試繞過 HTTP 直呼函式——這條測試專門抓「路由順序錯誤導致 422」這類純函式測試抓不到的
    bug）、HTTP 層 400 驗證測試。
  - 🔍 **code-reviewer subagent review**：0 must-fix，Approve。1 should-fix（`compare_scenarios`
    原本序列化 `await` 逐一取摘要，與程式碼自己「避免疊加過多長情境掃描拖垮回應時間」的設計意圖
    矛盾——改 `asyncio.gather` 平行取，worst case 從 N 個摘要延遲總和降到最長那個）已採納；2
    nice-to-have（補 HTTP 層 400 測試、常數搬到消費者附近）已採納；1 nice-to-have（空段落靜默忽略）
    婉拒——已是刻意行為且 docstring 已明寫，目前無前端消費方佐證需收緊。所有採納項目皆
    mutation-verified（route-ordering、dedup、400 驗證路徑逐一還原成舊邏輯確認測試會 fail，再還原）。
  - ✅ **Verify**：backend 1094→1103 passed（+9 新測，零 regression）；frontend 本次未動，961
    passed / tsc 0 / build OK 全綠回歸（`git status` 確認異動僅兩個 backend 檔案）。
  - **下次接手**：A2 Part 2（相對時間對齊時序疊圖 + 差異圖，後端可能需要多情境版本的歷史查詢端點
    + 前端新 UI，可能命名 `ScenarioCompareAcrossView.tsx` 比照 A1 的 `ScenarioCompareView.tsx`）；
    PR C（檢視情境掛載 app，需先寫 broker 子設計，仍卡）。
- **Reference**: [`work-logs/2026-09/2026-09-22-scenario-compare-a2-backend.md`](work-logs/2026-09/2026-09-22-scenario-compare-a2-backend.md)

- **WMOM-20260922-04** — ✅ **情境比較分析 · A2 Part 2 前端：跨情境摘要比較 UI**（DEC-20260720-02）：
  消費 A2 Part 1（`WMOM-20260922-03`）已完成但當時無前端呼叫方的 `GET /api/scenarios/compare`，
  「過去情境」清單每列加勾選 checkbox（2–5 個，比照後端 MIN/MAX_COMPARE_SCENARIOS）+「比較所選」
  按鈕 → 新頁 `ScenarioCompareAcrossView`：headline 卡片（依配色標記）→ 指標選擇（6 個風場層
  指標）→ 跨情境長條圖 → 全指標並排表。比較單位是**風場層 rollup**（`ScenarioSummary.farm`）而非
  個別機組——不同情境機組組成可能不同，逐機組比較無意義。與 A1（`ScenarioCompareView`，同情境內
  跨機組）對稱：A1 比較「機組 vs 機組」，本頁比較「情境 vs 情境」。
  - **範圍取捨**：A2 完整範圍另一半（相對時間對齊時序疊圖 + 差異圖）需要新後端端點（跨情境時間軸
    重疊 + downsampling 表非 session-safe，見 DEC-20260720-02 caveat），刻意不在本次範圍，留給
    未來 session（見 work-log §5）。
  - **配色**：複用既有 `Palette` 型別本就為區分圖表類別而設的 5 色 hex token（`chartFault`/
    `chartWind`/`chartOperator`/`chartState`/`chartGrid`，恰為 `MAX_COMPARE_SCENARIOS=5`），未
    新增顏色，符合 CLAUDE.md §7 慣例。
  - **開發過程中自行抓到並修正 2 個真實 bug**（皆已測試鎖住 + mutation-verified）：
    1. 全指標並排表初版誤用「目前選中指標」的格式化函式格式化每一列，導致例如發電量列被當百分比
       格式化（實測 `700000.0 %`，應為 `7,000 kWh`）——寫回歸測試時自行抓到（測試在修正前就
       fail）；修法：每列改用自己的 `MetricDef.fmt`。
    2. 刪除已勾選的情境未同步清除 `selectedForCompare` 的勾選——殘留失效 id 會讓後續 `/compare`
       因任一 id 404 使整批 `asyncio.gather` 連帶失敗；修法：`deleteScenario` 成功時一併清除。
  - **回歸測試**：`utils/scenarioCompare.test.ts` +3、`ScenarioCompareAcrossView.test.tsx`
    （新檔）+8、`ScenarioPage.test.tsx` +6（工具列門檻/勾選/取消/上限防呆/刪除同步清除回歸）。
  - 🔍 **code-reviewer subagent review**：0 must-fix、0 should-fix，3 nice-to-have（palette/MAX
    耦合無執行期斷言；`ScenarioPage.tsx` 本地既有 `scenarioLabel`（故障場景用）與本次新增的
    `scenarioLabel`（情境摘要用）同名不同義但無實際衝突；測試邊界小缺口如「所有情境同指標皆缺值」
    未逐一斷言）皆非阻塞、未採納，Approve。
  - ✅ **Verify**：backend 未動，1103 passed 不變；frontend 961→978 passed（+17 新測，零
    regression）、tsc 0 error、`npx vite build` OK。
  - **下次接手**：A2 Part 2 剩餘（相對時間對齊時序疊圖 + 差異圖，新後端端點 + 新前端元件）；
    PR C（檢視情境掛載 app，需先寫 broker 子設計，仍卡）。
- **Reference**: [`work-logs/2026-09/2026-09-22-scenario-compare-a2-frontend.md`](work-logs/2026-09/2026-09-22-scenario-compare-a2-frontend.md)

## 📌 2026-09-23 session 新增 issue（測試覆蓋擴大）

**Done**
- **WMOM-20260923-01** — ✅ **`MaintenanceHub` component render 測試**（EPIC-M5 測試覆蓋擴大）：
  `/admin/maintenance` 維護中心頁面元件（439 行）先前零 component render 測試（只有其 data hook
  `useMaintenanceData` 有單元測試）——TODO.md 從 2026-06 起多筆 session 的「下次續做」都點名
  `MaintenanceHub` / `FaultInjectionPanel` 為 untested 大元件，但一直沒有 session 接手；本次認領
  `MaintenanceHub`（較小的一個）。元件純由 `maintenanceData`（`ReturnType<typeof
  useMaintenanceData>`）與 callback props 驅動、無 fetch/timer，比照 `DispatchModal` 範式（不需
  mock hook 本體，直接餵結構完整的假資料物件），是本系列中最單純的一支。
  - **新增 `components/__tests__/MaintenanceHub.test.tsx`（新檔，49 tests）**：涵蓋 PageHeader
    殼層（標題/sub 未結工單數+在崗技師數，兩者皆算全部而非篩選後結果/Filter select/新工單按鈕）、
    Filter 篩選（all/open/in_progress/completed）、WorkOrderTable（ID 截斷/問題首行截斷 60 字/
    技師名查表含 fallback，含 technicianId 存在但查無此人、以及技師目前非 ON_DUTY 兩種邊界/
    createdAt 動態算優先權 HIGH·MED·LOW 與 SLA 字串/狀態 pill zh+en/點列 callback）、RosterCard
    （空狀態/技師卡/切換班別鈕文字+disabled/Avatar 空姓名 fallback/最後一位無分隔線）、
    WeekCalendar（標題/星期標籤 zh+en/依 createdAt 正確分桶到星期格的計數徽章）。
  - **時間相依處理**：priority/SLA 皆以 `Date.now() - createdAt` 動態算，fixture 一律用「現在
    時刻往回推固定分鐘/小時數」構造（不用 fake timers，比照 MonthlyReportPanel 教訓）；
    WeekCalendar 分桶測試額外鏡射元件內部「本週 Monday..Sunday」日期推算邏輯，算出待測 fixture
    對應的正確星期 index。
  - **手動 mutation-verified 5 個關鍵邏輯分支**（techMap fallback / 優先權門檻 / filter 邏輯 /
    DISPATCHED disable / 計數徽章有無出現）確認會抓到對應 regression。
  - 🔍 **code-reviewer subagent review**：0 must-fix，**3 should-fix（皆為「confirmed via
    mutation testing」的具體覆蓋率缺口，非空談）全數採納**：
    1. 「多名技師→最後一位無底部分隔線」測試名稱宣稱驗證分隔線，但斷言只檢查姓名文字存在——
       reviewer 把生產碼 `borderBottom` 邏輯改成永遠加線後重跑，46 測全過，證實是 false
       positive。修法：改用 `.parentElement!.parentElement` 抓到整列 row，斷言
       `style.borderBottom` 而非僅內容存在。
    2. `WeekCalendar` 三個計數徽章測試都只用 `screen.getByText('×N')` 全域查找，未驗證徽章
       出現在**正確的星期格**——reviewer 把 `counts` 陣列整體位移一天（off-by-one 分桶 bug）
       後重跑，46 測仍全過，證實星期分桶邏輯完全沒被鎖住。修法：production 加一行
       `data-testid="week-day-{i}"`（純測試選取用，i=0 週一…6 週日），測試鏡射元件內部週一
       推算邏輯建構「本週內但非今天」的 fixture，用 `within(getByTestId(...))` 精確 scope
       斷言徽章只出現在正確格、今天格維持 0。
    3. 「technicianId 對應到現有技師」測試的技師 `status` 都是預設值 `ON_DUTY`，未驗證技師
       目前 `OFF_DUTY`/`DISPATCHED` 時 `techMap` 仍應正確顯示姓名——reviewer 把 `techMap`
       建構時加上 `status===ON_DUTY` 過濾後重跑，46 測仍全過。修法：新增技師為 `OFF_DUTY`
       的對照測試。
    3 個 should-fix 逐一改回舊邏輯 mutation-verified 確認新測會 fail，再還原。另採納 4
    nice-to-have（Avatar 空姓名 fallback、Filter fixture 改工廠函式避免 module-level 共用陣列、
    en 星期標籤重複字母 T/S 精確計數、filter 切換後補 `toHaveValue` 斷言）。Overall verdict:
    Approve。
  - ✅ **Verify**：純測試 + production 加 1 行 `data-testid`（無視覺/邏輯影響），零其他
    production 變更；backend 未動 1103 passed 不變；frontend 978→1027 passed（+49 新測，零
    regression）、tsc 0 error、`npx vite build` OK。
  - **下次接手**：`FaultInjectionPanel.tsx`（555 行，同批 untested 大元件的另一支，TODO.md 多筆
    session 的「下次續做」點名但尚未接手）；ui primitives（`components/ui/*.tsx`）目前零
    `__tests__` 目錄，尚未評估是否需要。
- **Reference**: work-logs/2026-09/2026-09-23-maintenancehub-render-tests.md

**Done**
- **WMOM-20260923-02** — ✅ **`FaultInjectionPanel` component render 測試**（EPIC-M5 測試覆蓋
  擴大）：`/admin` 故障模擬頁面元件（555 行）先前零 component 測試——前一 session work-log 點名
  `MaintenanceHub`/`FaultInjectionPanel` 為同批 untested 大元件，`MaintenanceHub` 已於前一
  session 處理，本次接手最後一支。元件比 `MaintenanceHub` 複雜得多：有 3 條 mount-time fetch
  effect（scenarios/test-plans/active）+ 3s 輪詢 `refreshActive` + 2 個 POST action
  （inject/clear all）+ 1 個 POST action（run test plan）+ message toast（3s/8s 自動清除），
  比照 `TrendChartPanel`/`SettingsPage` 範式（fetch mock + `vi.useFakeTimers()` 精確控制輪詢與
  訊息清除計時器）而非 `MaintenanceHub` 的純 props-driven範式。
  - **新增 `components/__tests__/FaultInjectionPanel.test.tsx`（新檔，40 tests）**：涵蓋
    PageHeader 殼層（標題/sub/注入按鈕未選場景時 disabled）、注入參數 Fields（場景 Select 含
    fetch 選項+placeholder、風機 Select 固定 14 台、速率 Input）、`handleInject`（POST body 正確
    性、成功/失敗、觸發 `refreshActive`、訊息 3s 自動清除）、`handleClearAll`（POST 空 body、
    訊息顯示）、活躍故障表（僅非空時渲染、嚴重度%/階段+TRIP 後綴/告警 join 或「—」）、診斷測試
    計畫卡片（難度 label 對映含未知 id fallback「極限」、風機 chips 排序、scenarios_used 超過 4
    個顯示 `+N`）、`handleRunPlan`（執行中按鈕文字+全域互斥 disable，用可手動 resolve 的 pending
    Promise 控制執行中間態、成功結果卡 Stat 區塊+DB 大小缺值 fallback+可選最終故障狀態表、
    scenario_id 缺值/有值兩種 fallback 分支、失敗訊息、8s 自動清除）、3s 輪詢與 unmount 後
    `clearInterval` 生效（含 unmount 後推進 9s 仍不再 fetch 的回歸測試）。
  - **手動 mutation-verified 6 個關鍵邏輯分支**（inject 按鈕 disabled 條件、風機選項數固定 14、
    執行中其他計畫按鈕同時 disable、DB 大小 fallback「—」、訊息 3s 自動清除秒數、3s 輪詢間隔）
    確認會抓到對應 regression，逐一改回舊邏輯確認新測會 fail、再還原（production 檔案最終
    `git diff` 乾淨，零變更）。
  - 🔍 **code-reviewer subagent review**：0 must-fix，**2 should-fix 全數採納**：
    1. `final_fault_status` 的 `scenario_id ?? name_en` fallback 測試原本只用
       `scenario_id: undefined` 一種輸入，兩種實作（`a ?? b` 與反過來的 `b ?? a`）在此輸入下
       輸出相同，無法區分優先順序——reviewer 把運算元順序整個反過來重跑，39 測仍全過，證實只
       驗證了一半。修法：新增 `scenario_id` 有明確值且與 `name_en` 不同的對照測試，斷言優先
       顯示 `scenario_id` 而非 `name_en`，mutation-verified。
    2. `planCardByName` 等多處靠 `.parentElement` 層數鏈找 `Card` 容器 DOM 節點，對元件結構
       變動零抵抗力（隱性契約）——reviewer 明確標註「優先度低、不必卡此 PR」，且與既有
       `MaintenanceHub`/`TrendChartPanel` 等測試同款寫法（非本次新增問題），故本次不動，留待
       日後若 `Card` 等 ui primitives 加 `data-testid` 支援時統一收斂到 `getByTestId`。
    另有 3 nice-to-have（`active_alarms` 多筆告警的 join 分隔符號未被驗證——目前只測 1 筆、
    `active_alarms`/`storage_stats` 為 `undefined`（而非 `[]`/`{}`）兩種缺值變體未測、
    `callsTo()` 未篩 HTTP method 純靠 URL substring）未採納，皆屬「目前行為正確但未鎖 regression
    test」的次要覆蓋率缺口，留待未來需要時再補。Overall verdict：Approve。
  - ✅ **Verify**：純測試新增，零 production 變更；backend 未動 1103 passed 不變；frontend
    1027→1067 passed（+40 新測，零 regression）、tsc 0 error、`npx vite build` OK。
  - **下次接手**：ui primitives（`components/ui/*.tsx`）目前零 `__tests__` 目錄，尚未評估是否
    需要；`.parentElement` DOM 遍歷型 test scoping 的技術債（見上方 should-fix #2）留待有需要時
    統一改用 `data-testid`。
- **Reference**: work-logs/2026-09/2026-09-23-faultinjectionpanel-render-tests.md

- **WMOM-20260923-03** — ✅ **情境比較分析 · A2 Part 3：跨情境相對時間對齊時序疊圖**
  （DEC-20260720-02，決策更新見 `DEC-20260923-01`）：連續兩個 session（-03/-04）把「相對時間對齊
  時序疊圖」標成「需要新後端端點」而延後；本次重新檢視資料層，判定**不需要**——既有單情境端點
  `GET /api/scenarios/{id}/turbines/{tid}/history`（A1 `ScenarioTrendView` 已在用）+ 前端已持有的
  `SavedScenario.config.sim_start` 就足以純前端算相對時間對齊，零後端變更。已把此決策翻案寫進
  `docs/product/decision_log.md` DEC-20260923-01（`DEC-20260720-02` 原文加註 superseded）。
  - **新增 `utils/scenarioTimeline.ts`**（純函式 `simStartMs`/`buildTimelinePoints`/`formatElapsed`）
    + **`components/ScenarioCompareTimelineView.tsx`**（新頁籤：機組+指標選擇器、每情境各自
    fetch 既有 history 端點、recharts 各 `<Line>` 自帶 `data`（3.x 原生支援）疊圖、純 DOM 圖例
    因應 jsdom 無 ResizeObserver 的既有測試限制）。`ScenarioCompareAcrossView.tsx` 加頁籤列
    （摘要並排/時序疊圖，預設摘要並排，向後相容 optional prop `savedScenarios`）；
    `ScenarioPage.tsx` 多傳既有記憶體資料、零額外 fetch。
  - **範圍取捨**：只做疊圖（Part 3），差異圖（Part 4，需先解決多序列取樣點不完全對齊的插值/
    分桶問題）留待下個 session，比照 A0→A1→A2 Part1→Part2 一路拆小任務的既有節奏。
  - 🔍 **code-reviewer subagent review**：**1 must-fix（已修）**——架構翻案（A2 原案「後端對齊
    端點」被本次判定不需要）未寫進 decision_log，違反 CLAUDE.md §6.3；已補 `DEC-20260923-01`。
    **2 should-fix（已修）**：(1) recharts 跨線 tooltip 用精確數值比對（非最近點）找對應值，
    取樣間隔不同的情境游標可能只命中部分情境資料點——非 bug，是 recharts 已知行為特性，已加
    程式碼註解 + UI 提示文字說明，重採樣修正留給差異圖一併評估；(2) 單一情境 fetch 失敗（非 ok
    /例外）原本靜默併入「無資料」，新增獨立 `failed` 旗標 + banner 區分「載入失敗可重試」與
    「情境本來就沒資料」，2 測 + mutation-verified。3 個 nice-to-have 中 1 個（docstring 歸屬
    誤植）已修，其餘 2 個（跨頁籤配色索引理論邊界、tab 切換無 cache）評估影響有限，本次不動。
  - ✅ **Verify**：手動 mutation-verified 4 個關鍵分支（DESC→ASC reverse、`formatElapsed` 日/
    小時邊界、fetch effect 不依賴 `tag`、頁籤預設值）+ review 後對 2 個 `failed` 旗標分支各自
    mutation-verified，皆確認會抓到對應 regression、再還原（production `git diff` 最終乾淨）。
    backend 未動，全程 `1103 passed, 7 skipped, 1 xfailed`；frontend `npx tsc --noEmit` 0 error；
    `npx vitest run` `1067→1100 passed`（51→53 files，+33 新測）；`npx vite build` OK。
  - **下次接手**：A2 Part 4（差異圖）——需先解決「多情境序列取樣點不完全對齊」的插值/分桶問題，
    本次 `buildTimelinePoints` 已是可直接復用的地基；或轉向 PR C（檢視情境掛載 app，需先寫 broker
    子設計，仍卡）。
- **Reference**: work-logs/2026-09/2026-09-23-scenario-compare-a2-part3-timeline.md

- **WMOM-20260923-04** — ✅ **`components/ui` primitives（`StatusPill`/`Charts`）測試補齊**
  （EPIC-M5 測試覆蓋擴大）：`components/ui/*.tsx` 9 支 UI primitive 檔案（1220 行）先前完全
  零 `__tests__`（前兩個 session 皆點名「尚未評估是否需要」）——本次逐檔讀過評估：
  `Btn`/`Card`/`Field`/`Stat`/`PageHeader` 純展示型 wrapper，條件邏輯僅單層 truthy 分支，且已
  被全站幾十個既有 page-level component 測試以真實元件間接渲染覆蓋，ROI 低，**本次不動**；
  `Logo`/`Sidebar` 範圍較大（`Sidebar` 有 mobile drawer + badge + `window.innerWidth` 多個
  responsive 分支），適合另開一支，**本次不動**；`StatusPill.tsx`（3 支匯出純函式決定全站
  風機/工單/技師狀態顏色語意）與 `Charts.tsx`（`MiniSparkline`/`BigChart`/`HealthBar` 的 SVG
  path 數學 + `range=0` 除以零防呆 + clamp + 顏色門檻）有實際邏輯分支值得補測試。
  - **新增 `components/ui/__tests__/StatusPill.test.tsx`（27 tests）**：元件渲染（7 種 tone
    對應 theme 顏色、`colorBg`/`colorFg` 覆蓋、size 變化、title 透傳）+ 3 支純函式
    （`turbineStatusTone`/`workOrderStatusTone`/`technicianStatusTone`）逐一測完整分支含
    default fallback。
  - **新增 `components/ui/__tests__/Charts.test.tsx`（21 tests）**：`MiniSparkline`（空陣列/
    單值/多值/全同值 range=0 防呆/fill on-off）、`BigChart`（無資料 placeholder/band 長度檢查/
    fill 疊層/grid on-off/events circle+text+精確 cx 座標）、`HealthBar`（clamp 上下限、顏色
    門檻三段含邊界值 75/85）。
  - **6 個關鍵分支手動 mutation-verified**（`turbineStatusTone` IDLE 分支、`workOrderStatusTone`
    default 分支、`MiniSparkline` range 防呆、`BigChart` band 長度檢查、`HealthBar` 顏色門檻
    邊界、`HealthBar` clamp 下限）逐一改回舊邏輯確認新測會 fail、再還原，`git diff` 對
    production 檔案（`StatusPill.tsx`/`Charts.tsx`）全程乾淨、零變更。
  - 🔍 **code-reviewer subagent review**：0 must-fix，**2 should-fix 全數採納**：(1) issue 未
    登記進 `ISSUES.md`/`STATUS.yaml`（本節即補件）；(2) `StatusPill.test.tsx` docstring 原寫
    「比照既有慣例」，reviewer 獨立 grep 全 repo 確認這其實是本 repo**首次**對 inline style
    字串斷言計算後顏色（先前 53 支既有測試皆無此模式），已改寫成明確講「首次引入」+ 選擇原因
    （jsdom 不支援 `getComputedStyle` 展開簡寫）。另 **1 nice-to-have 採納**（`BigChart` events
    測試從「circle 存在性」改精確 `cx` 座標斷言，mutation-verified）+ **1 nice-to-have 不採納**
    （`hexToRgb` helper 兩處重複，reviewer 亦判斷僅 2 處不急著抽）。reviewer 額外自行重算全部
    14 個 palette hex 驗證 `hexToRgb` 位數切分無誤、dump `HealthBar` 實際 DOM 逐層確認測試遍歷
    路徑非巧合命中、確認 `vitest.config.ts` 預設 `test.isolate: true` 排除跨檔 `localStorage`
    汙染風險。Overall verdict：Approve。
  - ✅ **Verify**：純測試新增，零 production 變更；backend 未動 1103 passed 不變；frontend
    1100→1148 passed（53→55 files，+48 新測）、tsc 0 error、build OK。
  - **下次接手**：`Sidebar.tsx` component 測試（範圍較大另計）；A2 Part 4（差異圖）/ PR C
    （檢視情境掛載 app）維持前次 session 的候選清單不變。
- **Reference**: work-logs/2026-09/2026-09-23-ui-primitives-statuspill-charts-tests.md

**Done**
- **WMOM-20260923-05** — ✅ **`Sidebar.tsx` component render 測試**（EPIC-M5 測試覆蓋
  擴大）：前一 session（WMOM-20260923-04）逐檔評估 `components/ui/*.tsx` 9 支 primitive
  檔案時，點名 `Sidebar.tsx`（220px 主導覽，294 行）範圍較大另開一支——全站唯一主導覽
  入口先前完全零 `__tests__`，本次接手。
  - **新增 `components/ui/__tests__/Sidebar.test.tsx`（新檔，23 tests）**：primary/
    secondary 導覽項目渲染（lang zh/en label、secondary 為空不顯示「工具」標題、
    `aria-current` 正確標記、active 項目 `C.accentSoft`/`C.accent` 樣式、badge `>0`
    才顯示含 `badge=0` falsy 邊界、點擊呼叫 `onSelect`+`onMobileClose` 含 desktop 下
    未傳 `onMobileClose` 的 optional chaining 安全性）、backend 健康狀態 dot（顏色+
    zh/en 文字）、lang toggle 按鈕、theme toggle 按鈕（透過真實 `useTheme().toggle()`
    驗證 `aria-pressed`/圖示/文字隨 mode 翻轉）、`footerExtra` 條件渲染、mobile drawer
    響應式行為（`window.innerWidth < 768` 的 `fixed`/`sticky` + `transform` + 遮罩
    點擊關閉，desktop 下即使 `mobileOpen=true` 也不受影響且不渲染遮罩）。
  - **5 個關鍵邏輯分支手動 mutation-verified**（badge falsy 檢查、active 背景色、
    mobile transform 條件、遮罩渲染條件 `showAsDrawer && mobileOpen`、
    `aria-pressed={mode === 'dark'}`）逐一改回舊邏輯確認新測會 fail、再還原，`git diff`
    對 `Sidebar.tsx` 最終乾淨、零變更。
  - 🔍 **code-reviewer subagent review**：**1 must-fix（已修）**——work-log 原稿在
    Preflight 後直接斷掉，缺 Implement/Verify/Review/Wrap-up/Commit 段落，且結尾自我
    指向一個不存在的「下方 Wrap-up」，已補齊完整 8-phase 記錄。**2 should-fix 全數
    採納**：(1) 主題切換測試透過真實 `ThemeProvider.toggle()` 把 `'dark'` 寫進真實
    `localStorage['wmom.theme']`，vitest 預設 `isolate: true` 只做 per-file 隔離，
    同檔案內排在其後的測試若渲染新 `ThemeProvider` 會讀到污染值（本檔是本 repo 第一支
    真正呼叫 `toggle()` 的測試，先前既有測試慣例未覆蓋過這個坑）——`afterEach` 加
    `localStorage.clear()`；(2) backend 健康狀態 dot 測試原用全域
    `container.querySelector('span[aria-hidden]')`，但 `Sidebar.tsx` 有兩個
    `aria-hidden` span（health dot + theme 按鈕圖示），測試通過只是僥倖命中 DOM 順序——
    改用 `getByText(...)` 定位到文字所在 row 再 scope 查詢。1 個 nice-to-have（`NavIcon`
    active/inactive 顏色分支未斷言）reviewer 自行標註不影響本次結論，未採納，留待未來。
    reviewer 另自行做 3 組獨立 mutation spot-check（`secondary.length > 0`→`true`、
    `aria-current`、badge 條件變體）+ 確認 `window.innerWidth` 判定方式與 production
    一致，皆通過。Overall verdict：Needs revision → 已全數處理 → Approve。
  - ✅ **Verify**：純測試新增 + should-fix 修復，零 production 變更；backend 未動
    1103 passed 不變；frontend 1148→1171 passed（55→56 files，+23 新測，零
    regression）、tsc 0 error、build OK。
  - **下次接手**：`components/ui/*.tsx` 全 9 支檔案測試評估至此全數完成
    （`Btn`/`Card`/`Field`/`Stat`/`PageHeader`/`Logo` ROI 低不動、
    `StatusPill`/`Charts`/`Sidebar` 已補測試）；A2 Part 4（差異圖）/ PR C（檢視情境
    掛載 app）維持候選清單不變。
  - ⚠ **附帶提醒**：`docs/routines/autonomous-daily-worker-prompt.md`（canonical
    routine 文件）內文仍停在 v3（baseline backend 638 / frontend 59，無「自我測試」/
    mutation 驗證/降級模式框架），已明顯落後於本次 cron trigger 實際送進來的 prompt
    （v4.1，baseline 1076/970）。建議劉老師找時間把 cron trigger 目前設定的完整 prompt
    貼回這份文件同步，避免未來 session 讀到舊版誤判 baseline regression。
- **Reference**: work-logs/2026-09/2026-09-23-sidebar-render-tests.md

- **WMOM-20260923-06** — ✅ **情境比較分析 · A2 Part 4：跨情境差異圖**（DEC-20260720-02，A2 epic
  完整範圍至此全數完成）：連續兩個 session（-03、-05 的「下次接手」）把差異圖列為 A2 Part 4，
  留給本次接手——decision_log `DEC-20260923-01` 留了 caveat「差異圖是否需要後端聚合，留給本階段
  依實作探勘判斷」。
  - **判定不需要後端**：比照 Part 3（時序疊圖），純前端處理「多情境序列取樣時間點不完全對齊」
    的問題。`utils/scenarioTimeline.ts` 新增 4 個純函式：`medianInterval`（序列相鄰間距中位數）、
    `pickBinMs`（取多個序列中**最粗**的取樣間隔當桶寬，刻意不選最細，避免對粗序列插補假精度）、
    `binSeries`（分桶取平均、忽略 null）、`buildDiffSeries`（逐桶算 `compare − baseline`，只有
    兩邊該桶都有值才算得出差異，否則為 `null` 缺口、非 0）。
  - **新增 `utils/scenarioHistoryFetch.ts`**：把 Part 3 既有的「單情境單機組 history 抓取 + 對齊
    基準計算」邏輯抽成獨立函式供本次新頁籤重用，避免第三份重複 fetch 邏輯；`ScenarioCompare
    TimelineView.tsx` 本身刻意不動（只加 `export` 讓常數可共用），降低觸及已測試程式碼的風險。
  - **新增 `ScenarioCompareDiffView.tsx`**：第三個頁籤「差異圖」——baseline 情境可選（預設第一個），
    其餘情境逐點算「該情境 − baseline」疊圖，`y=0` 為參考線；`ScenarioCompareAcrossView.tsx` 掛
    上第三個頁籤，A2 完整範圍（摘要並排＋疊圖＋差異圖）至此全數完成。
  - **開發過程中自行抓到並修正 2 個真實 bug（皆 mutation-verified）**：(1) `hasAnyDiff` 誤把
    「兩序列聯集後桶陣列非空」當成「有資料」，即使兩情境完全不重疊也會誤判成有資料而畫出全
    缺口的線；改成檢查「至少一個桶兩邊都有值」。(2) 元件測試 `getByText(情境名稱)` 同時命中
    `<Select>` 的 `<option>` 與純 DOM 圖例，改用 `data-testid` 精準定位。
  - 🔍 **code-reviewer subagent review**：**1 must-fix + 3 should-fix 全數採納**：
    (1) must-fix：`usedFallbackAlign`（缺 `sim_start` 走 fallback 對齊）抓了卻從未提示使用者——
    差異圖把兩條線相減成一個數字，一真一假對齊時算出來的差異看起來精確卻是誤導；已補
    `fallbackNames` banner。(2) should-fix：`truncated`（命中 `HISTORY_LIMIT`）同樣未提示，
    已補 `truncatedNames` banner。(3) should-fix：抽出的 `fetchScenarioHistory` 在 HTTP 失敗
    分支寫死 `usedFallbackAlign: false`，與原本內嵌寫法在「失敗+缺 sim_start」組合上已分歧，
    已修正一致並補測試鎖住這個先前沒蓋到的組合。(4) should-fix：`diffByScenario` useMemo 省略
    依賴卻沒解釋，已補說明註解。另採納 3 個 nice-to-have（decision_log 回填已解決、`binSeries`
    補 3+ 點/桶測試、baseline 失敗時排除通用提示避免與專屬提示語意重疊）、1 個不採納（`binMs`
    切換指標時的無害重算）。皆逐項 mutation-verified，Approve。
  - ✅ **Verify**：backend 未動（無 Python 變更），全程 `1103 passed, 7 skipped, 1 xfailed`；
    frontend `npx tsc --noEmit` 0 error、`npx vitest run` `1171→1216 passed`（56→58 files，
    +45 新測：scenarioTimeline +18、scenarioHistoryFetch +8 新檔、ScenarioCompareDiffView +17
    新檔、ScenarioCompareAcrossView +2）、`npx vite build` OK。
  - **下次接手**：PR C（檢視情境掛載 app，需先寫 broker 子設計）/ WMOM-20260716-06（footprint
    CPU-torch pin，卡 docker daemon）/ WMOM-20260509-F6（PostgreSQL row-lock，同款卡 docker
    daemon）/ M6 部署前置（HTTPS 配置，需先定部署目標/憑證策略）。
- **Reference**: work-logs/2026-09/2026-09-23-scenario-compare-a2-part4-diff.md

## 📌 2026-10-21 session 新增 issue（方向調整：EPIC-DS 擬真資料源）

> 依 DEC-20261021-01。設計文件：[`docs/product/EPIC-DS_realistic_data_source.md`](docs/product/EPIC-DS_realistic_data_source.md)。

### WMOM-20261021-01 — 方向調整：暫停商業時程，立 EPIC-DS 擬真資料源

- **Status**: done（2026-10-21）
- **Milestone**: EPIC-DS
- **Priority**: high
- **Estimate**: 0.5 天
- **Owner**: Claude session 2026-10-21（劉老師定調）
- **Description**: 劉老師 2026-10-21 定調：商業時程不再需要、先把功能完備；真實風場 / OPC 暫緩；主線改為產生擬真資料餵給外部 RAG 即時維修助手（學生專題）驗證，輸出管道要檔案、串流、模仿 tag 的 OPC UA server 三種。本 issue 只做文件與追蹤檔同步。
- **Deliverable**:
  - `docs/product/decision_log.md` DEC-20261021-01
  - `docs/product/EPIC-DS_realistic_data_source.md`（現況盤點 + 架構 + 介面合約 v0 + 分階段計畫）
  - `docs/product/ROADMAP.md`、`STATUS.yaml`、`CLAUDE.md` §10/§15、`TODO.md` 同步
  - 本檔：EPIC-DS、WMOM-20261021-02 ~ -09；WMOM-20260503-05、WMOM-20260509-F6 → deferred
- **Reference**: `work-logs/2026-10/2026-10-21-epic-ds-direction-and-alarm-catalog.md`

### WMOM-20261021-02 — Phase 1a：Z72 真實警報目錄 + 故障情境改用真實碼

- **Status**: done（2026-10-21）
- **Milestone**: EPIC-DS
- **Priority**: high
- **Estimate**: 1 天
- **Owner**: Claude session 2026-10-21
- **Description**: 模擬器的 24 個警報碼散在 `fault_engine.py` 的 11 個 `FAULT_SCENARIOS`，多個與真實 Z72 清單不符（350/351/311/30/32/241 意義不同、41/42/43 不存在、223/256/273 等級錯）。以 `docs/1040610-Z72_PLC_OPC_TAG_1040510.xlsx`「警告訊息列表」314 筆為唯一 source of truth，建立共用警報目錄，並把 11 個情境的 `alarm_codes` 改成真實碼（等級、文字一併對齊）。手冊 Appendix C 的原因 / 處置提示 / 每小時重啟次數若能可靠解析就併入，否則留給 Phase 2。
- **Deliverable**:
  - `tools/build_z72_alarm_catalog.py`（xlsx + 手冊 → JSON，build-time 才需要 openpyxl、pdfplumber）
  - `shared/data/z72_alarm_catalog.json`
  - `shared/alarm_codes.py`（型別化查詢 API）
  - `modules/monitoring/simulator/physics/fault_engine.py`（11 情境改真實碼）
  - 測試：目錄完整性、情境警報碼全部存在於目錄且等級一致
- **Depends on**: WMOM-20261021-01
- **Blocks**: WMOM-20261021-04、-05、-06、-07
- **完成紀錄（2026-10-21）**:
  - 目錄 314 筆（T1 207 / A 62 / I 24 / T2 21），其中 306 筆併入手冊原因 / 處置 / 每小時重啟上限 / 頁碼；手冊 Appendix C 用 pdfplumber 解析表格（p.104 為 14 欄寬版面、其餘 6 欄，跨頁續行併回上一筆）。xlsx 與手冊等級不一致的 5 筆（283、363-366）以 xlsx 為準並記 `manual_level`
  - 11 個情境改碼（舊 → 新）：bearing_wear 262/240/241 → 262/240；generator_overspeed 41/27 → 351/320（對齊物理層軟體 26.5 / 硬體 28.5 rpm 兩道保護）；converter_cooling_fault 32/21 → 420/421/432/437/21；transformer_overheat 350/351 → 417/444；pitch_imbalance 43/311 → 335/336；yaw_sensor_drift 223 → 233；blade_icing 42/236 → 236；grid_voltage_sag 30/24 → 481/21；nacelle_cooling_failure 256/273/258 → 273/256；stator 不變；hydraulic 碼不變、260 門檻 0.3 → 0.4（對齊 180 bar）
  - 門檻慣例：A 級 < `auto_trip_severity`；T1/T2 == `auto_trip_severity`（跳機碼只在跳機當下出現）
  - 連帶同步：`modules/knowledge/data/baseline_corpus_z72.json` 9 個 chunk 的碼與文字、`FieldPage.tsx` 一鍵告警碼（31「齒輪箱高溫」對直驅 Z72 不成立，改 21/262/260/335）
  - 測試：`tests/test_alarm_codes.py`（含裝了 openpyxl + pdfplumber 時的來源漂移偵測）、`modules/monitoring/tests/test_fault_alarm_codes.py`（含語料一致性）；舊碼還原後 46 項失敗（mutation-verified）
  - code-reviewer subagent review：0 must-fix；5 should-fix 已處理（3 個情境換更貼切的碼、液壓門檻對齊物理量；builder 加 sanity guard / 重複碼偵測 / workbook close、空值統一為 None、修 PDF 斷字；設計文件補門檻慣例與已知限制；FieldPage chip 同時帶入真實等級）；「警報對齊物理訊號量級」與「T1 走正常停機」併入 -03
  - 已知限制見 `docs/product/EPIC-DS_realistic_data_source.md` §6.1

### WMOM-20261021-03 — Phase 1b：警報與時間戳擬真（溫度門檻、狀態跳動、UTC）

- **Status**: done（2026-10-21；拆成 -03-a / -03-b / -03-c，三段皆 done）
- **Milestone**: EPIC-DS
- **Priority**: high
- **Estimate**: 3-4 天（原估 1-1.5 天；2026-10-21 實測發現多數故障物理碰不到真實門檻，需先校正）
- **拆分（2026-10-21）**：實測 3 h 掃描顯示多數故障的物理訊號離真實門檻很遠（bearing_wear 滿嚴重度軸承只到 44 °C、門檻 85/95；converter_cooling 冷卻水溫反而下降；grid_voltage_sag 電壓完全不變），警報不能直接改成由訊號觸發。依序：-03-a 故障物理校正 → -03-b PLC 保護層（訊號觸發 + T1/T2 停機 + 鎖存與重啟上限 + 修 7↔3）→ -03-c UTC 時間戳。
- **Owner**: -
- **Description**: (1) `TurbineSpec` 宣告的溫度 / 壓力 alarm·trip 門檻（`turbine_physics.py:66-79`）從未使用，接上並對應真實警報碼；(2) 故障持續期間狀態在 7↔3 間跳動（`scada_registry.py:426-427`），改為真實 PLC 行為（跳機後 latched、依每小時重啟次數限制，上限可用目錄 `max_per_hour`）；(3) monitoring 全面使用 naive local `datetime.now()`，改為 UTC tz-aware（knowledge `AlertEvent` 已要求 tz-aware）；(4) **警報改由物理訊號越過真實判定條件觸發**，取代單純看 severity（設計文件 §6.1：葉片偏差 1°/3°/8°、風向標差 15°、超速 26.5/28.5 rpm、偏航煞車 180/150 bar；`grid_voltage_sag` 需補電壓訊號）；(5) T1 跳機改走正常伺服停機、T2 才走緊急變槳（目前 `engine.py` 一律 `cmd_emergency_stop`）。
- **Deliverable**: `turbine_physics.py`、`scada_registry.py`、`modules/monitoring/server/storage.py` 時間戳處理 + 測試
- **Depends on**: WMOM-20261021-02

### WMOM-20261021-03-a — 故障物理校正到真實 Z72 保護設定值

- **Status**: done（2026-10-21）
- **Milestone**: EPIC-DS
- **Priority**: high
- **Estimate**: 1 天
- **Owner**: Claude session 2026-10-21
- **Description**: 讓每個故障情境的量測訊號在物理上真的能越過其跳機事件的真實設定值，作為 -03-b 改成訊號觸發的前提。
- **完成紀錄**:
  - **修 bug**：`turbine_physics.py` 組 `extra_heat` 用 dict union，右邊（傳動 / 煞車 / 變頻器熱）覆蓋了故障熱的 `bearing` / `nacelle` / `converter` 鍵 → bearing_wear、nacelle_cooling_failure、converter 類故障從未發熱
  - **熱模型語意修正**：冷卻劣化原本只拉長時間常數、不改穩態溫度；`ThermalSystem.step(cooling_degradation=…)` 改為同時提高受影響節點熱阻（water / cabinet / transformer / nacelle / bearing / stator）
  - **重新校正**：bearing（潤滑劣化熱阻 + 30 kW 摩擦熱）、stator（絕緣熱阻 + 40 kW）、transformer（30 kW、冷卻 floor 0.30）、nacelle（通風 floor 0.25、22 kW）、converter 洩漏係數 0.8 → 12（洩漏率 = 12 × 嚴重度 L/h，數小時後靜水壓降）、pitch 偏差 3.0 → 1.25°（跳機延後到後期）、vane 1 漂移 12 → 18°、icing 轉速 bias −1.5 → −0.3（不再卡在啟動）、grid sag 端電壓下陷 11 % + 5 % 擺盪
  - **新增 5 個真實 Bachmann tag**（111 → 116）：`WYAW_YwVn2AlgnAvg5s`（風向標 2，233 比對對象）、`WCNV_VtgMsCnvGd1/2/3`（變頻器電網側電壓，481 量測）、`WYAW_YwBrkSealsLeak`（油封洩漏偵測，261）；新類比 tag 用獨立 `_aux_rng`，**健康機組既有 111 tag 輸出逐位元不變**（3 工況 × 90 樣本 0 差異）
  - **`TurbineSpec` 新增保護設定值**：每個標 manual（手冊 Appendix C）或 assumed（手冊只寫 See [ABB]，取高於健康機組 37 °C 最熱日的最大值）；`yaw_pressure_alarm` 170 → 180（對齊手冊 260 的 < 180 bar），兩個 git 追蹤的 farm `config.json` 同步更新
  - **code-reviewer review**：1 must-fix（assumed 設定值原本只對 30 °C 安全，天氣模型最熱 37 °C 會誤報 → 改 46 / 51-56 / 62-67 並把健康測試擴到 37 °C）+ 7 should-fix 已處理（洩漏偵測用 spec 值、farm config、`VtgMsCnvGd` 改 kV 相電壓對齊現場 SCADA、`YwBrkSealsLeak` 改 BOOL、電壓驟降實際走 LVRT band 1、風向標漂移改為「控制器跟隨風向標 1」的一致語意、補 RNG 隔離與熱阻倍率守門測試）
  - **測試** `tests/physics/test_fault_threshold_reach.py`（36 項）：健康機組 30 / 37 °C × 9/14/20 m/s 不越設定值；14 m/s 滿嚴重度越過跳機設定值；嚴重度 0.5 尚未到；定子故障低負載不到警報；新感測器只用 `_aux_rng`；熱阻倍率邊界。mutation：把合併 bug 放回 → 2 項失敗
  - 驗證：backend 1471 passed / 7 skipped / 1 xfailed；`examples/data_quality_analysis.py` 20 項通過 / 0 待改善（與 main 一致）
- **未做（-03-b）**：警報 / 跳機仍由 `FaultEngine` severity 觸發；物理訊號與事件時點目前只在高負載下大致一致

### WMOM-20261021-03-b — PLC 保護層：警報 / 跳機改由物理訊號觸發

- **Status**: done（2026-10-21）
- **Milestone**: EPIC-DS
- **Priority**: high
- **Estimate**: 2 天
- **Owner**: Claude session 2026-10-21
- **Description**: 新增 PLC 保護層，以 `TurbineSpec` 設定值（-03-a）對量測訊號做判定（含遲滯、延時：葉片差 5 s / 3 s / 瞬間——健康機組紊流下瞬間差異可達 1.16°，不可看瞬間值；風向標 25 s 濾波 + 10 分鐘風速條件；電網欠壓對應物理層 `ride_through:lvrt_*` / `grid_*` 跳機原因），注意事項見設計文件 §6.2，送出真實事件碼；T1 走正常伺服停機、T2 走緊急變槳；跳機鎖存，條件解除後依目錄 `max_per_hour` 自動重啟，超過則需復位；故障機組維持「復位不等於修好」的既有不變量（WMOM-20260719-01），但改用重啟封鎖取代每步 `cmd_emergency_stop`（修 7↔3 擺盪）；物理層自有跳機（overspeed / cut-out / grid）對應事件碼；`FaultEngine.alarm_codes` 改為情境的預期碼 metadata；broker 事件改記 PLC 事件碼。
- **完成紀錄**:
  - **新模組** `modules/monitoring/simulator/physics/plc_protection.py`：`PlcProtection`（每台機組一個，`TurbinePhysicsModel.plc`）以 `TurbineSpec` 設定值判定**製程值**（感測器模型之前——感測器雜訊 / 漂移 / 卡值對保護判定太大，健康機組會約兩天一次葉片同步 T2 誤跳；感測器故障跳機留給 -08 以標註方式建模）。規則：主軸承 262/240、定子 264/244、機艙 273/256、變壓器 417/444、冷卻水 420/437(+021)、變頻器機櫃 421/438(+021)、靜水壓 432（只在發電時）、偏航煞車 260/228（煞車施加 90 s 後）、油封 261、風向標 233（25 s 濾波 + 10 分鐘風速 > 4.5）、葉片 335/336/337（瞬間 8° / 3 s 3° / 5 s 1°，穩定發電 60 s 後）、振動 236；遲滯 + 嚴格延時
  - **跳機語意**：A 級 raised / cleared 不停機；T1 → 正常伺服停機（TurSt 9）、T2 → 緊急變槳（7）；鎖存到條件解除，一小時內次數 ≤ 目錄 `max_per_hour` 自動解除，超過 `restart_blocked` 需復位；`cmd_reset` → `operator_reset`（事件 008）；已排定的緊急停機不被正常停機要求降級
  - **物理層保護停機補事件碼**：超速 351/320、LVRT band 1-2 → 481+021、band ≥ 3 → 482+021、HVRT → 475+021、`grid_protection`/`grid_trip` 依電壓 → 481/482/475/489(+021)、切出風速 → I 201（600 s 去重；-10 起改為每個停機週期一次）
  - **`FaultEngine`**：移除 24 個 severity `threshold`，`alarm_codes` 改為情境預期碼（ground truth metadata）；新增 `mark_tripped` / `trip_code`；引擎在 PLC 以預期 T 碼跳機時轉 tripped，tripped 期間設 `model.maintenance_lock` 阻擋重啟（取代每步 `cmd_emergency_stop`）→ **7↔3 擺盪已修**；「復位不等於修好」不變量保留（`test_reset_keeps_fault.py` 改寫 + 新增無 7↔3 測試）
  - **broker / 情境**：即時路徑 `drain_events()` 記 `source="plc"` 事件（payload 含 kind/code/level/plcTag/eventId/value/setpoint），移除 severity「Fault alarm threshold reached」事件；情境排程記 `kind="trip"` 事件，`/api/scenarios` 依 trip 事件判斷已跳機（舊 session 沿用 severity 公式）
  - blade_icing 移除「葉片 1 變槳 bias 2°×嚴重度」（會讓結冰情境以葉片同步 T2 跳機，與預期碼 236 不符）
  - **驗證**：健康 3 機風場 2 h 無任何訊號判定事件；11 情境滿嚴重度（15 m/s、25 °C）都以預期碼跳機、停機模式依等級；主軸承漸進故障 A262 先於 T240；健康機組既有 111 tag 輸出與 main 逐位元相同；`data_quality_analysis.py` 20 通過 / 0 待改善
  - **測試**：`test_plc_protection.py`（40）、`test_plc_integration.py`（13）、`test_plc_event_recording.py`（2）、`test_scenario_endpoints.py` +3；改寫 `test_reset_keeps_fault.py`、`test_fault_alarm_codes.py`（門檻慣例 → 預期碼必須可由 PLC 送出）、`test_generate_bulk_fault_schedule.py`；`tests/physics` 兩個物理特性測試關閉 PLC
  - 實測事件序列與已知限制見設計文件 §6.3
  - **code-reviewer review**（Needs revision → 已處理）：2 must-fix——(1) 一小時內第二次跳機後只清故障不 reset 機組（`/api/faults/clear` 不帶機組、情境批次、測試計畫）會留下 `restart_blocked`，修好的機組永遠停機 → 維修鎖解除時引擎呼叫新的 `PlcProtection.maintenance_release`（清每小時計數與封鎖、保留鎖存讓殘餘條件解除時自動解除）；(2) T1 跳機的停機原因被維修鎖要求蓋成 `maintenance_lock` → 已有停機要求時不再要求，broker 認 `plc:` 前綴分類為故障停機。6 should-fix 中 5 項已修：判定窗關閉不再等於條件解除（鎖存的葉片跳機不會在減速時立刻解除、偏航中 A260 不會被清掉）、批次結束清空 PLC 佇列、事件 value / setpoint 取實際成立的規則、延時改為從第一個越限樣本起算（dt = 5 s 的 3 s 規則不再單一樣本成立）、物理層保護停機改以每次起動為一個週期記事件；另補測試（broker 記錄與時間戳、情境端點 trip 事件接線、訊號路徑復位 + 啟動、只清故障的二次跳機）。nice-to-have 中處理了 LVRT / 電網欠壓碼分界一致化（band ≥ 2 與 < 0.81 p.u. → 482）、停用 PLC 時不擋重啟、`API_GUIDE.md` 註記、部分 docstring；未處理：每小時計數時點（手冊未明，記為已知限制）、`update_spec` 與 sim 執行緒競爭（既有模式）
- **未做**：物理層保護停機的模式未依手冊等級（351 是 T1 但仍走緊急停機）；切出風速用瞬間風速（→ WMOM-20261021-10）；批次路徑 `generate_bulk` 不收 PLC 事件（→ -04）；`faults.py` `run_test_plan` 不記 trip 事件
- **Depends on**: WMOM-20261021-03-a

### WMOM-20261021-03-c — monitoring 時間戳改 UTC tz-aware

- **Status**: done（2026-10-21）
- **Milestone**: EPIC-DS
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: Claude session 2026-10-21
- **Description**: monitoring 全面使用 naive local `datetime.now()`；改為 UTC tz-aware（storage 寫入 / 讀取、事件、情境 sim time），knowledge `AlertEvent` 已要求 tz-aware。需處理既有 SQLite 資料的相容讀取。
- **完成紀錄**:
  - **新模組** `modules/monitoring/simulator/time_utils.py`：`utc_now` / `to_utc` / `iso_utc`（固定格式 `YYYY-MM-DDTHH:MM:SS.ffffff+00:00`，字典序＝時間序）/ `parse_iso`（接受 `Z`、任意時區後綴，naive 視為伺服器本地時間）/ `normalize_iso` / `to_local_naive`
  - **寫入一律 UTC**：模擬時間（Live、`generate_bulk`）、reading、事件、session、工單、OPC 即時讀值、故障 `started_at`、電網 profile 起點、farm registry；`examples/data_quality_analysis.py` 同步
  - **storage 邊界正規化**：`record_event` / `close_open_events` / reading 與 snapshot 寫入、`query_history` / `query_events` / `query_snapshots` / `count_scenario_fault_events` 的 start/end——前端以 `toISOString()`（`Z`）送的範圍與 DB 一致
  - **既有 DB 一次性轉換**：`PRAGMA user_version` 0 → 1，把 10 個時間戳欄位與情境 `config.sim_start/sim_end` 中沒有時區後綴的 naive 本地時間轉成 UTC（整秒用 SQL `strftime(..., 'utc')`、小數秒原樣保留；依 rowid 每 2 萬列一批 commit，中斷可續）；新建 DB 直接標新版本；`farms.db` 的 `created_at` / `last_active_at` 同樣轉換；`tools/vacuum_db.py` 以 `migrate_timestamps=False` 開檔（先清理不轉換）
  - **日夜 / 季節循環不位移**：`wind_model.py` 各 getter 先把 UTC 轉回伺服器本地 naive 再取 hour / month（與改動前相同）
  - **情境 tripped 重算**：`_parse_scenario_timestamp` 一律回 tz-aware，`as_of` 正規化，避免 naive / aware 混比 `TypeError`
  - **前端**：`HistoryPage` 資料預覽表的時間欄原本直接印後端字串，改用 `toLocaleString()`（其餘時間顯示本來就經過 `new Date()`）
  - **順帶修好的既有 bug**：前端以 UTC 送查詢範圍、DB 存本地時間，伺服器在 UTC+8 時歷史查詢窗偏 8 小時；`/api/turbines/farm-trend` 12 h / 1 d 的分桶用了字面 `'%%s'`（參數化查詢不經 `%` 格式化），全部落同一桶只回 1 點
  - **code-reviewer review**（Needs revision → 已處理）：1 must-fix——SQL 轉換用 `%f` 只到毫秒（且四捨五入），情境 `sim_start` 走 Python 保留微秒，同一瞬間兩條路徑結果不同，舊情境 offset-0 的注入事件會被時間窗查詢排除（約半數舊情境）→ 小數秒原樣保留；4 should-fix 皆處理——轉換改分批 commit（原單一交易 1.25 GB DB 的 WAL 峰值 1.25 GB）+ 啟動 log 印換算時區 + vacuum 工具不觸發轉換、`farms.db` 一次性轉換（否則 `list_farms` 字串排序混排）、補測試（查詢正規化每個函式、`end_timestamp` / `closed_at`、工單、downsampling 分桶、風況 5 個 getter、ramp profile、轉換邊界值）、`wind_model` 殘留的 naive `datetime.now()` 改 UTC；nice-to-have 處理了 URL 未編碼 `+`、`API_GUIDE` 範例改 `Z`、docstring、farm-trend 分桶 bug，並開 WMOM-20261021-11（風場時區）
  - **測試**：`test_utc_timestamps.py`（18，時區相關的測試把程序時區設成 Asia/Taipei；每個修正都做過 mutation 驗證）、`HistoryPage.test.tsx` +1（mutation 驗證）；既有測試只改 `test_plc_event_recording.py` 的時間戳斷言
  - 設計與已知限制見設計文件 §6.4
- **未做**：日夜循環依伺服器本地時區、不是風場時區（→ WMOM-20261021-11）；`farms.py` 匯出 zip 的檔名仍用本地時間（給人看的檔名）；legacy 獨立腳本（`main.py`、`dashboard.py`、`scada_system.py`、`turbine_model.py`，不寫 storage、不被 server 匯入）仍為 naive 本地時間；舊 DB 換算假設在寫入它的同一時區開啟（見設計文件 §6.4 已知限制）
- **Depends on**: WMOM-20261021-03-a

### WMOM-20261021-04 — Phase 2：標準答案（ground truth）+ 情境路徑事件

- **Status**: done（2026-10-21）
- **Milestone**: EPIC-DS
- **Priority**: high
- **Estimate**: 2 天
- **Owner**: Claude session 2026-10-21
- **Description**: (1) 每個故障情境補 metadata：根因、元件、預期警報序列、手冊 Appendix C 條目、建議處置（變頻器 400-700 碼手冊只寫「See [ABB]」，需標註）；(2) `generate_bulk` 目前不跑 `_detect_sim_events`，情境內沒有警報 / 跳機 / 狀態事件——讓 bulk 路徑也產生事件；(3) `history_events` 加 `session_id`（目前靠時間窗比對）；(4) ground truth 隨情境落庫，且與可觀測事件分離（盲測）；(5) 警報事件的 title / payload 帶事件碼與等級，T1/T2 不再一律稱為「alarm threshold reached」。
- **Deliverable**: `fault_engine.py` metadata、`engine.py` bulk 事件、`storage.py` schema migration、`routers/scenarios.py` + 測試
- **完成紀錄**:
  - **(1) metadata**：`FaultScenario` 加 `component`、`root_cause_zh/en`、`category`（yaw_sensor_drift＝sensor_fault）、`origin`（blade_icing＝environmental、grid_voltage_sag＝external_grid）、`difficulty`、`key_signals`、`expected_actions_zh/en`；預期警報序列沿用 `alarm_codes`（A 在 T 前，測試擋）；手冊條目由警報目錄組出（頁碼、原因、處置），「See [ABB]」標 `see_abb`、case 標 `manual_coverage`。key signals 依探測選定並有物理測試（偏離健康 > 3σ 且 > 2 %）；探測發現風向標漂移的訊號在風向標 2（偏航依漂移的風向標 1 追風）
  - **(2) bulk 事件**：`generate_bulk(on_events=...)` 每個物理子步收集 PLC 事件（時刻依機組 `_sim_time` 回推）與 `WTUR_TurSt` 轉換（含停機原因）；批次前清掉 Live 殘留佇列；收集不改讀值（固定起點兩次生成逐位元相同）。`DataBroker.record_bulk_events` 與 Live 共用格式（`_plc_event_fields` / `_state_transition_fields`），一次 commit；測試計畫也記事件與跳機標記
  - **(3) `session_id`**：`history_events` 補欄 + 索引（舊 DB 自動補、舊列 NULL）；`record_event` 預設 Live session；情境 config `events_session_isolated: true` → 調閱 / 摘要依 session（`eventsByTimeWindow` false），舊情境退回時間窗；掛載 FAULT 重算只撈 `source="scenario"`；刪情境一併刪事件與標準答案
  - **(4) ground truth**：`simulator/ground_truth.py::GroundTruthRecorder`（onset / 首次預期警報 / 跳機、實際出現的預期碼與其他碼、取代、`healthy_turbines`）→ `scenario_ground_truth` 表 → `GET /api/scenarios/{id}/ground-truth`（主管）；可觀測事件判定 `storage.is_observable_event`（排除情境 / 測試計畫標記、`fault_lifecycle`、payload 帶故障 ID 者），整合測試檢查可觀測事件不含任何故障 ID
  - **(5)** 已於 -03-b 達成（PLC 事件 title `Trip: T_240 …`、payload 帶 `code` / `level`），未改格式
  - **實測**：14 機、6 h、stress_test 前 8 個故障 → 62 筆事件，生成時間與不收事件相同（77.6 s vs 81.6 s）；hydraulic_leak `260 → 261 → 228`、超速 / 結冰 / 葉片 / 風向標首次警報＝跳機
  - **測試**：`test_fault_ground_truth.py`（42）、`test_bulk_events.py`（18）、`test_scenario_endpoints.py` +8、`test_monitoring_routers_auth.py` +3、`test_fault_threshold_reach.py` +11；mutation 16 項皆被抓到；健康輸出逐位元不變、`data_quality_analysis.py` 20 / 0
  - 設計與已知限制見設計文件 §6.7
  - **code-reviewer review**（Needs revision → 已處理）：
    - **2 must-fix**：
      - (1) 端點測試依 wall-clock 的季節風況，超速有時不跳機、測試時過時不過 → fixture 固定批次起點，超速測試固定 14 m/s。
      - (2) 命名情境不帶排程時，Live 殘留的故障會帶進資料，標準答案卻把那台列為健康 → 命名情境一律先清故障；`build()` 把結束時仍在、卻沒有注入紀錄的故障列成 `pre_existing` case，不靜默略過。
    - **should-fix 全修**：
      - Live 端的事件查詢排除情境 session（情境以模擬時間寫入，會擠掉 Live 事件）。
      - 摘要的 `faultEvents` 改只數 PLC 警報成立 / 跳機；前端趨勢圖只標警報成立 / 跳機與情境標記（`utils/scenarioEvents.ts`），健康機組的 I201、解除、停機狀態不再畫成「故障」線。
      - 標準答案加 `unattributed_events`：沒有 case 能解釋的警報 / 跳機 / 資訊，例如健康機組的偶發跳機、I201。
      - `is_observable_event` 改白名單（PLC 事件 + 狀態轉換）。
      - 答案卷端點改用永遠強制的 `require_roles`（`require_role` 在 enforce 未開時放行）。
      - 情境調閱加 `observable_only`。
      - 答案文字依手冊與物理修正：
        - 處置標「（手冊）」，補手冊條目：超速補「峰值轉速重設」「320 檢查輪轂」，定子補「外氣溫 / 產能」「聯絡 Harakosan」。
        - 模擬與真實的差異移到 `simulation_notes`：320 不會出現、結冰的氣溫不耦合、電網下陷只影響單機。
        - 電網處置改為「多機同時下陷＝電網，只有本機＝饋線」。
        - 液壓的碼順序改正。
      - 情境 raw 讀值不受 3 天 retention 清除。
      - 同時刻事件依 `id` 排序。
      - 補測試：Live 快照觸發條件（重構回歸）、PLC 時刻回推、跳機只歸對應故障一次、只有成立 / 跳機算首警、onset 當刻含、`record_events` 跨連線可見、session 索引查詢計畫。
      - `DEC-20261021-02`。
      - 過時 docstring。
    - **新開**：`WMOM-20261021-12`。reviewer 實測健康 14 機 12 h 出現 T2 336，我已重現。
    - mutation：review 修正 18 項中 17 項被抓到；存活的 1 項是等價的冗餘 level 過濾，已移除。
    - 全套測試時發現既有的 `test_generate_bulk_fault_schedule.py::test_scheduled_fault_progresses_to_trip` 也依 wall-clock 風況（10/21 的 12-18 UTC 低風不跳機），同樣改固定 14 m/s。
  - backend 1574 → **1687 passed** / 7 skipped / 1 xfailed；frontend vitest 1502 → 1512；tsc 0；健康輸出逐位元不變、`data_quality_analysis.py` 20 / 0
- **未做**：
  - Live 路徑沒有標準答案（`Automatic fault trip` / `fault_lifecycle` 帶故障 ID，操作端展示用，不是盲測資料源）。
  - 測試計畫不產生標準答案。
  - 健康 / nuisance case 留給 -08（`unattributed_events` 已列出事件）。
  - `farms.py::generate_dataset` 不記事件（-05）。
  - 情境 config 的 `fault_schedule` 與摘要的 `faultsInjected` 寫明故障，-05 manifest 不得帶出。
  - 可重現性（seed、`TurbineSpec`、模擬器狀態未重置）留給 -05。
- **Depends on**: WMOM-20261021-02

### WMOM-20261021-05 — Phase 3a：① 檔案——情境資料包匯出

- **Status**: done（2026-10-21）
- **Milestone**: EPIC-DS
- **Priority**: high
- **Estimate**: 1.5-2 天
- **Owner**: Claude session 2026-10-21
- **Description**: 依設計文件 §5.1 匯出 scenario pack（manifest、tag 字典、警報目錄快照、raw Parquet、10-min avg/min/max/std、events.jsonl、ground_truth.json）。現有 10-min 聚合只有約 9 欄且依 wall-clock 觸發，情境資料不會被聚合——匯出時直接從 raw 計算。順帶處理 `routers/farms.py::generate_dataset`（檢查 `sim._running` 導致產出 0 筆）：修好或移除。
- **Deliverable**: 匯出端點 / CLI、`pyarrow` 依賴、測試
- **完成紀錄**:
  - `server/scenario_pack.py::export_scenario_pack`：
    - **raw Parquet**：`timestamp[us, UTC]`、`turbine_id`、100 個 tag 欄（116 個排除 16 個模擬器內部量，DEC-20261021-03）；欄名＝Bachmann tag 名，型別依 PLC 資料型別；依 id 順序串流讀寫。
    - **10 分鐘統計**：串流逐窗計算，窗對齊 UTC 10 分鐘、左閉右開。`window_start` / `window_end`、`n_samples`、`is_partial`；類比 tag 給 avg / min / max / std（ddof 1，風向用圓統計），離散 tag 給 min / max。
    - **events.jsonl**：只有可觀測事件；合約格式、`Z` 時間戳、每行欄位相同；不帶製程值 / 設定值；停機原因正規化。
    - **tag 字典**：真實 / 自創 45 / 55，模擬語意不同處帶 `note`。
    - **警報目錄**：快照 314 碼。
    - **manifest**：各檔 sha256、`stats_convention`、取樣週期由資料推得、`exporter_version`；不帶情境名稱 / 故障排程 / 注入數，`wind_profile` 只輸出已知 profile。
    - **ground_truth.json**：只在評分端版。
    - **原子寫入**：先寫暫存目錄、manifest 最後搬；失敗不動舊資料包。
    - **拒絕匯出**：-04 之前的情境、生成未成功、沒有讀值。
  - **端點**：`GET /api/scenarios/{id}/pack`（盲測版，登入者）、`/pack/full`（含答案，永遠需主管）；同時 2 個（429）、raw 200 萬筆上限（413）、暫存目錄自動清理。盲測版以檔案交付，受測端不開帳號（DEC-20261021-03）。
  - **CLI**：`tools/export_scenario_pack.py`（`--list` / `--ground-truth` / `--zip`）。
  - `shared/data/z72_plc_tags.json`（`tools/build_z72_plc_tags.py` 從 xlsx 擷取 1811 個 tag）+ `shared/plc_tags.py`；`requirements-dev.txt` 加 `openpyxl`（CI 跑 xlsx 一致性測試）。
  - **移除** `POST /api/farms/{id}/datasets/generate`：永遠 0 筆、無事件 / 標準答案、前端未使用。資料集改用命名情境 + 資料包。
  - `requirements.txt` 加 `pyarrow`。
  - **code review**（Needs revision → 全修）：events 欄位不齊（polars 掉欄）、`ORDER BY timestamp` 無法串流（43 萬筆第一批 7.7 s）、殘缺窗無法分辨；另修暫存目錄清理、匯出上限、內部量洩漏、自訂風況文字、原子寫入、LF、圓統計、CLI 不轉時間戳、文件同步。
  - **測試**：`test_scenario_pack.py`（50）、`tests/test_plc_tags.py`（3）、auth +2；mutation 16 + 24 項皆被抓到（`events_dropped` 一度存活，補測後抓到）。
  - **效能**：43.6 萬筆 raw 匯出 32 s、峰值記憶體 220 MB，第一批不再等全表排序（原 7.7 s）；14 機 × 6 h 數秒（生成 98 s）。
  - 設計與已知限制見設計文件 §6.8。
- **Depends on**: WMOM-20261021-04

### WMOM-20261021-06 — Phase 3b：② 串流——凍結情境 WebSocket 回放

- **Status**: done（2026-10-22）
- **Milestone**: EPIC-DS
- **Priority**: medium
- **Estimate**: 1.5 天
- **Owner**: Claude session 2026-10-22
- **Description**: 新增可依 speed（1x / 加速）回放凍結情境的回放器，與 `ws://{host}/ws/replay/{scenario_id}` 端點；訊息含 reading / event / control 三型（設計文件 §5.2），不推送 ground truth。回放器同時供 Phase 3c OPC UA server 使用。
- **Deliverable**: 回放器模組、WS 端點、測試
- **完成紀錄**:
  - **劉老師確認**（2026-10-22，DEC-20261022-02）：
    - 單次直播（evaluation，時鐘從第一次連線起算、不能暫停 / 倒帶）＋練習模式（practice，每次連線從頭播）。
    - 速度由出題端建回放時固定。
    - 預測走同一條 WS，伺服器以收到時的模擬時間蓋 `ts`。
    - 受測端以回放 token 連線（不開帳號）。
  - **回放器** `modules/monitoring/server/replay.py`（-07 共用）：
    - `ScenarioReplay` 依時間產生 `reading` / `event` / `stats` 訊息，與盲測版資料包逐筆相同（REAL32 讀回 float32 逐位元相同），不含答案。
    - 讀值以 id 分頁取，10 分鐘統計與匯出器共用 `StatsBuilder`。
    - `ReplayClock`；預測檢查（機組、類別、詞彙、手冊引用、文字長度）。
  - **端點** `server/routers/replay.py`：
    - REST（主管）：建回放（token 只回一次，DB 存 sha256）、列表與狀態、撤銷、下載 `predictions.jsonl`。
    - WS `/ws/replay`：started / reading / event / stats / finished / ack / pong / error；關閉碼 4401 / 4403 / 4404 / 4409 / 4410。
    - 情境結束後的預測退回；每則訊息 64 KB、每個回放 4 條連線、20000 筆預測。
  - **DB**：`replay_runs`、`replay_predictions`；刪除情境時一併刪除。
  - **CLI** `tools/replay_runs.py`：create / list / revoke / predictions。
  - **starter kit**：`stream_client.py`（基準助手的即時版，收與想分開）、README「即時回放」、`websockets>=13`。
  - **合約 v1.1**：新增 §12；`CONTRACT_VERSION` 1.1、vocabulary 1.1；範例資料包重產（資料檔不變）。
  - **與原描述不同**：
    - 端點是 `/ws/replay`，以回放 token 選情境，不帶 scenario_id。
    - 速度由出題端建回放時決定。
    - 訊息除 reading / event / control 外，還有 stats / ack / pong / error；受測端送 prediction / ping。
  - **code review**（Needs revision → 全修，見設計文件 §6.11）：
    - M1：詞彙唯一來源移到 `shared/data/`，找不到就失敗。
    - M2：連線上限檢查與佔位之間不 await。
    - S1–S10：
      - 壞訊息不斷線；撤銷 / 到期中途斷線；兩種模式並存防呆與 `?check=true`。
      - 索引快取、讀值上限；訊息 16 KB、總量 20 MB。
      - 預取、讀值轉換加速、正式評測速度上限。
      - 刪除情境要 `force`（前端提示）；kit 客戶端的關閉碼與 proxy；文件。
  - **測試**：`test_replay.py` 54 項（含 kit 客戶端對真的 uvicorn 伺服器、CLI、假時鐘傳送端因果）；前端 ScenarioPage +1。
  - **完整 backend**：1778 → 1833 passed / 7 skipped / 1 xfailed。
  - 設計、已知限制見設計文件 §6.11。
- **Depends on**: WMOM-20261021-04

### WMOM-20261021-07 — Phase 3c：③ OPC UA server——模仿 Bachmann Z72 tag

- **Status**: done（2026-10-22）
- **Milestone**: EPIC-DS
- **Priority**: medium
- **Estimate**: 2 天
- **Owner**: Claude
- **Description**: 以 `asyncua` 實作 OPC UA server，節點路徑對齊真實讀取腳本 `shared/plc_clients/bachmann/opc_data_reader.py`（`Z72.H{n}.{group}.Z72PLC__UI_Loc_*`、`Z72PLC__ActiveAlarm[0..9]`、`ActiveTrip1/2[0..9]`），資料來自 3b 回放器或 live 模擬。legacy `modules/monitoring/opcua_interface.py`（`opcua` 套件、11 個通用變數、未接線）不沿用。
- **Deliverable**: OPC UA server 模組、啟動設定、用 `asyncua` client 讀回的整合測試
- **完成紀錄**:
  - **劉老師確認**（2026-10-22，DEC-20261022-03）：回放＋即時模擬兩種來源、合成 tag 全部掛上並標示、匿名唯讀、正式評測在出題端啟動 server 時開播。
  - **server** `modules/monitoring/server/opcua_server.py`：
    - NodeId＝真實 OPC DA item ID；讀值欄位與盲測版資料包同一組（型別依 PLC、合成 tag 節點說明標示）。
    - `WSpeedNacAvg10m`：真實讀取腳本會讀、模擬器沒有輸出，server 以 `WSpeedNac` 的 10 分鐘移動平均算出。
    - 事件碼陣列 `ActiveAlarm` / `ActiveTrip1` / `ActiveTrip2`[0..20]；`WindMindOM.*` 狀態節點。
    - 只收匿名、關閉內建 admin、唯讀 user manager。
    - `ReplayFeeder`（回放）、`LiveFeeder`（即時模擬，批次期間與批次留下的讀值不發布）。
  - **事件碼陣列** `plc_protection.ActiveEventLists`：即時模擬與回放同一套規則；操作員復位為每個解除的鎖存送 `trip_cleared`。
  - **CLI** `tools/opcua_server.py`：建好節點、開始監聽後開播（正式評測寫入 `started_at`；練習記下這次的起點）。
  - **WS** `/ws/replay?stream=false`：只收預測；練習回放的時鐘用 OPC UA 的起點（還沒播出 4412）。
  - **主程式**：`WMOM_OPCUA_ENABLE=true` 起即時模擬的 OPC UA（`server/opcua_config.py`，預設只聽 `127.0.0.1`）。
  - **starter kit**：`opcua_client.py`、README「OPC UA」、`asyncua>=2.1,<3`。
  - **合約 v1.2**：新增 §13、§12 `stream=false` 與 4412；`CONTRACT_VERSION` / vocabulary 1.2；範例資料包重產（資料檔不變）。
  - **與原描述不同**：事件碼陣列是 `[0..20]`（PLC 的 SINT16[21]，真實讀取腳本只讀前 10 個）。
  - **code review**（Needs revision → 全修，見設計文件 §6.12）：M1 admin 登入可寫、M2 即時 OPC UA 播出產生中的考題、M3 練習回放的 OPC UA 與 WS 時鐘不同；S4–S14（移動平均時間倒退、事件碼陣列與鎖存、CLI、kit 客戶端、型別、預設位址、關機）。
  - **測試**：`test_opcua_server.py` 20 項（一律用 asyncua client 讀回，含 kit 客戶端對真的 OPC UA + uvicorn WS 伺服器）。
  - 設計、已知限制見設計文件 §6.12。
- **Depends on**: WMOM-20261021-06

### WMOM-20261021-08 — Phase 4：情境難度與多樣性

- **Status**: done（2026-10-26；拆子項分 PR：-08-a / -08-b / -08-c / -08-d 全部 done）
- **Milestone**: EPIC-DS
- **Priority**: medium
- **Estimate**: 3-5 天（可拆）
- **Owner**: -
- **Description**: 讓資料能真正考驗 RAG：警報連鎖（A → T1 → 跳機）與每小時重啟限制、感測器故障（卡值 / 漂移，標記為 `sensor_fault`）vs 真故障、多重故障並發、誤報（`nuisance`）、健康負樣本、警報觸發前的早期徵兆案例；故障庫往 Z72 常見事件擴充（目前 11 種、真實清單 314 筆）。另修 `gearbox_overheat` / `pitch_motor_fault` / `yaw_misalignment` 三個有物理但不能注入的 alias。
- **Deliverable**: 依子項拆 PR
- **Depends on**: WMOM-20261021-04

### WMOM-20261021-08-a — Phase 4-a：感測器故障 vs 真故障

- **Status**: done（2026-10-22）
- **Milestone**: EPIC-DS
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: Claude
- **Description**: -08 的第一個子項（劉老師選定）。讓「分辨感測器故障」真的能考：新增讀值像真故障的感測器故障（與真故障同樣的警報碼）與有專屬故障碼的感測器故障；標準答案的 component 填被量測的元件、以 category 區分。
- **Deliverable**: 感測器故障機制、PLC 規則、新情境與標準答案、測試、範例資料包
- **完成紀錄**:
  - **劉老師確認**（2026-10-22，DEC-20261022-04）：PLC 只對注入的感測器改看量測值；讀值像真故障 + 專屬故障碼兩種；component 填被量測的元件。
  - **機制**：`_get_fault_physics` 的 `sensor_faults`（offset 漂移 / pinned 固定讀值），量測值同時給 PLC 與 SCADA，製程與其他感測器不變。
  - **5 個情境**：`main_bearing_temp_sensor_drift`（262 / 240）、`stator_temp_sensor_drift`（264 / 244）、`main_bearing_temp_sensor_wire_break`（242）、`blade1_pitch_encoder_fault`（326）、`yaw_brake_pressure_sensor_fault`（229）。
  - **新增真實 tag**：`WGEN_GnBrgTmp2`、`WGEN_GnStaTmp2`（116 → 118；資料包 102 欄）與 PLC 規則 263 / 241 / 243、265 / 245 / 251。
  - **PLC**：讀值超出有效範圍 → 感測器故障碼；失效的讀值不參與越限判定。
  - **knowledge** baseline 語料補 3 段；**starter kit** 加 `z72-starter-04`、基準助手的類別規則；**合約 v1.3**。
  - **code review**（Needs revision → 全修）：M1 軸承溫度 2 原本分不出真故障與感測器故障 → 主軸承磨耗時軸承 2 升溫約三成；S1 新感測器改用獨立 `_rtd_rng`（既有 tag 逐位元不變）；S2 `ProtectionRule.valid`（失效讀值立即解除已成立的規則）；S3 測試改慢速漂移；定子繞組劣化補預期碼 265 / 245。
  - **測試**：`test_sensor_faults.py` 16 項、`test_fault_threshold_reach.py` +12 項（含「故障機組除了那支感測器逐位元等於健康機組」）；既有守門自動涵蓋。
  - 設計、已知限制見設計文件 §6.13。
- **Depends on**: WMOM-20261021-04

### WMOM-20261021-08-b — Phase 4-b：誤報 / 健康負樣本

- **Status**: done（2026-10-23）
- **Milestone**: EPIC-DS
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: Claude
- **Description**: -08 的第二個子項（劉老師 2026-10-23 排定：先做誤報 / 健康負樣本）。到 v1.4 標準答案只有故障 case，看到警報就報故障不會被扣分；要讓「不是故障的警報 / 跳機」也有答案、評分量得到誤報。
- **Deliverable**: 干擾來源（風場事件、nuisance 情境）、標準答案 nuisance case、評分新指標、健康負樣本範例資料包、合約 v1.5
- **完成紀錄**:
  - **劉老師確認**（2026-10-23，DEC-20261023-02）：干擾來源四個都做（電網擾動、手冊 §11.3 nuisance 跳機、環境性停機標記、全健康負樣本資料包）；答案用 nuisance case；評分加新指標、不改舊規則；-08 每個子項各一個 PR。
  - **風場層級事件**（`simulator/farm_events.py`、`generate-bulk` 的 `farm_events`）：`grid_voltage_dip`（482 / 481 + 021）、`grid_frequency_excursion`（489 + 021）、`rapid_wind_direction_change`（180 s 週期正弦擺動 → 223）；事件前的資料逐位元不變，批次結束後電網 / 風向復原。
  - **新 PLC 規則 223 偏航逾時**（Appendix D `SDYawTmOutFact` 5 / `SDYawTmOutOffs` 0 s；解纜不算；健康偏航最多用到允許時間的 0.29）。
  - **nuisance 情境 `main_bearing_temp_loose_contact`**：Pt100 間歇瞬斷 → 242 跳機、自動重啟，不鎖機組；排程用獨立 `_contact_rng`；故障清掉後排程重設。
  - **標準答案**：nuisance case（風場事件每台有反應的機組一個、注入的 nuisance 一個、其餘沒有故障時的事件歸環境性 case）；`nuisance_cause` / `window_end_ts` / `farm_event_id` / 頂層 `farm_events`；`healthy_turbines` 只看故障 case；跟在 nuisance 跳機後的 A039 歸同一個 case。詞彙加 `nuisance_causes`。
  - **評分**：干擾辨識率、把干擾當故障、誤報率（誤報次數 ÷ 沒有故障的機組時數 × 100）；故障指標只算故障 case、規則不變；舊答案照常評分。基準助手加「同一個碼 60 秒內另一台也出現 → nuisance」。
  - **starter kit**：`z72-starter-05` 健康負樣本（12 個 nuisance case、0 故障）；01–04 的資料逐位元不變。基準：干擾辨識率 66.7 %、誤報 4 次、5.46 / 100 機組小時。
  - **合約 v1.5**（§6 / §7 / §7.1 / §8 / §9 / §10 / §11）、API_GUIDE、設計文件 §6.16。
  - **code review**（沒有 must-fix）：S1–S6 全修——風場事件歸屬（最晚開始、進行中連帶、事件碼不讓故障認領）、A039 跟前一次跳機、`build()` 可重呼叫、評分加干擾判定準確率、合約維持 v1.5 並在 §2 註明；S2 的重現追到物理：下垂降載少送的功率被算成變頻器發熱（頻率 +1 Hz 未跳機時誤送 420），改為只算效率損失（健康資料逐位元不變）。
  - **測試**：新 `test_nuisance_events.py` 24 項；PLC 223 規則 3 項；評分 / 基準 4 項；端點 13 項；Pt100 接觸不良物理守門 1 項。backend 1991 → 2051 passed / 7 skipped / 1 xfailed（含 Codex review 修正 5 項）。
  - work-log：`work-logs/2026-10/2026-10-23-nuisance-negatives.md`
- **Depends on**: WMOM-20261022-02

### WMOM-20261021-08-c — Phase 4-c：故障庫擴充

- **Status**: done（2026-10-23）
- **Milestone**: EPIC-DS
- **Priority**: medium
- **Estimate**: 1-2 天
- **Owner**: Claude
- **Description**: -08 的第三個子項（劉老師 2026-10-23 排定）。故障庫往 Z72 常見事件擴充，並處理三個有物理但不能注入的 alias（`gearbox_overheat` / `pitch_motor_fault` / `yaw_misalignment`）。
- **Deliverable**: 新故障情境（物理、PLC 規則、標準答案、測試）、alias 處理、`WCNV_IGCTWtrCond` 改為導電度、範例資料包 06、合約 v1.6
- **劉老師確認**（2026-10-23）：四組全做——變槳驅動劣化（升格 `pitch_motor_fault`，新增真實 tag `WROT_PtMotCurBl1-3`，381 → 367）、冷卻水泵磨耗（422 → 439）、量測感測器三種（轉速感測器 029、風速計 230、風向標 1 卡住 231）、靜態偏航失準（升格 `yaw_misalignment`，無警報）；`gearbox_overheat` 刪除（Z72 直驅）；`WCNV_IGCTWtrCond` 改為導電度並加去離子劣化故障（423 → 440）；加範例資料包 06。
- **完成紀錄**（DEC-20261023-03）：
  - **7 個新情境**（17 → 24）：`pitch_motor_fault`（381 → 367，手冊 Appendix D `CDOvrCurr*`）、`converter_cooling_pump_wear`（422 → 432 → 439 + 021）、`cooling_water_deionizer_exhausted`（423 → 440 + 021）、`rotor_speed_sensor_fault`（029）、`anemometer_fault`（230，Appendix D）、`wind_vane1_stuck`（231）、`yaw_misalignment`（沒有警報）。
  - **物理**：新 RNG stream `_ext_rng`；感測器故障新模式 scale / hold；健康輸出除了 `WCNV_IGCTWtrCond` 逐位元不變；範例 01–05 的事件與既有欄位不變。
  - **PLC**：新規則 029 / 230 / 231 / 232 / 367–369 / 381–383 / 422 / 439 / 423 / 440（+021）、`evaluate(..., internal=)`；029 比變頻器轉速、231 看 I/O 讀值。
  - **標準答案 / 評分**：`manual_coverage` 加 `none`、手冊引用分母只算有預期碼的 case；詞彙 +3 元件；knowledge 語料 +6 段；合約 v1.6；範例資料包 06（基準助手 15 個故障 case 偵測 14 個）。
  - **code review**（Needs revision → 全修）：M1 卡住的風向標經尾流模型影響其他機組（尾流改用沒有故障的讀值）、M2 嚴重度超出範圍時泵磨耗算出複數；S1 既有洩漏情境加 422 / 439、S2 029 停機時保持轉速差、S3 `WGEN_GnSpd` 長期偏離（另開 WMOM-20261023-01）、S4–S6 測試與 docstring。
  - work-log：`work-logs/2026-10/2026-10-23-fault-library-expansion.md`
- **Depends on**: WMOM-20261021-08-b

### WMOM-20261021-08-d — Phase 4-d：多重故障＋早期徵兆

- **Status**: done（2026-10-26）
- **Milestone**: EPIC-DS
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: Claude session 2026-10-26
- **Description**: -08 的最後一個子項（劉老師 2026-10-26：「同一台機組多個 case 的評分規則請你建議就好，然後開始多重故障＋早期徵兆」）。同一台機組同時有多個故障 case 時的評分規則，以及「訊號已偏離、但到不了警報」的早期徵兆題。
- **Deliverable**: 評分規則（合約 §8 規則 7 / 8、診斷精確率、早期徵兆 case）、排程 `max_severity`、範例資料包 07、合約 v1.7、測試
- **完成紀錄**（DEC-20261026-01）：
  - **評分規則**：歸屬加一級（先對同元件的 case，其次同群組的，否則最晚開始的），每個 case 各自評；新指標**診斷精確率**抓「每個元件猜一遍」；早期徵兆 case（開始時間已知、有預期碼、情境內沒到警報）分開列，元件診斷正確＝早期預警；共用碼仍歸每個 case，範例不放共用碼組合（`check_pack`）。既有單 case 成績與 01–06 基準不變。
  - **出題**：`FaultEngine.inject(max_severity=)` / `TestPlanStep.max_severity` / `fault_schedule.max_severity`（(0, 1] 且 ≥ initial_severity，否則 400 / ValueError）；標準答案 `injection.max_severity`；合約 1.7。
  - **範例資料包 07**：6 台 6 h，8 個 case（3 個會出警報、4 個早期徵兆、1 個沒有警報）；基準助手抓到 3 個。
  - 測試：`test_fault_severity_cap.py`、kit 測試（精確率、早期徵兆、共用碼守門、`max_severity` < 1 不得出警報）、parser 驗證。
  - work-log：`work-logs/2026-10/2026-10-26-multi-fault-early-signs.md`
- **Depends on**: WMOM-20261021-08-c

### WMOM-20261023-01 — 直驅機組 `WGEN_GnSpd` 與轉子轉速持續偏離（傳動鏈模型）

- **Status**: done（2026-10-25）
- **Milestone**: EPIC-DS
- **Priority**: medium
- **Estimate**: 0.5-1 天
- **Owner**: Claude session 2026-10-25
- **Description**: -08-c 的 code review 查到（既有問題，不是 -08-c 造成）：傳動鏈模型的 `_generator_speed` 在部分健康機組長期偏離轉子轉速。Z72 是直驅，兩者實際上剛性連接、應相同。範例資料包發電中的平均值：
  - 05 的 WT001：57.9 對 22.0 rpm。
  - 06 的 WT001：59.4 對 22.0；WT006：53.5 對 21.4；WT002：0.4 對 22.1。
  - dt 5 s、風速快速變化時也有大幅暫態差異。
  - 給 RAG 的資料裡 `WGEN_GnSpd` 因此不可信；-08-c 的 029 已改比「變頻器轉速」（轉子實際轉速），處置建議不叫人比 `WGEN_GnSpd`。
- **Deliverable**：
  - 找出傳動鏈發電機轉速偏離的根因（直驅分支的 slip / coupling 積分、子步長）。
  - 修正後確認健康輸出的影響範圍（會改既有健康資料，要重建範例資料包），並加守門測試（健康機組 `WGEN_GnSpd` 與 `WROT_RotSpd` 差 < 數 %）。
- **完成紀錄**（DEC-20261025-01）：
  - **根因**：不是長期偏離，是**數值不穩定**。傳動鏈的 LSS 扭轉＋發電機轉速是二階振盪系統（阻尼振盪、週期約 36 s），顯式 Euler 在批次子步 dt 5 s（`_MAX_PHYSICS_DT`）對剛性 / 阻尼抽得高的個體（`drivetrain_stiffness_scale` ≳ 1.09）不穩定，被 `max(0, …)` 與轉子夾住後鎖進二週期振盪：gen 0 ↔ 60.3 rpm、rotor 22.9 ↔ 22.3。資料包每 10 s 取樣（每兩個子步）剛好看到同一相位，才像穩定的 2.7 倍。dt 1 s（Live）所有種子都穩定。14 個種子裡 seed 1 / 2 / 6 在 dt 5 s 出問題（與範例 05 / 06 的 WT001 / WT002 / WT006 吻合）。
  - **修正**：`DrivetrainModel.step` 的扭轉（LSS / HSS）＋發電機轉速以 ≤ 1 s 的子步積分（`_TORSION_MAX_DT`，步內輸入不變）；dt ≤ 1 s 子步數為 1、算式逐位元相同（seed 1 / 7 / 42 × dt 1 s 比對相同）。dt 5 s 的健康輸出改變（發電機轉速進電氣 / 熱模型），所以批次生成的資料全變。
  - **守門測試**：`tests/physics/test_invariants.py` 14 個種子 × dt 2.5 / 5 s 每一步 |gen − rotor| / rotor < 1 %（舊程式 6 組失敗）、`DrivetrainModel` 在個體差異上限（剛性 +16 % / 阻尼 +18 %）dt 5 s 收斂。
  - 範例資料包 01–06 重建；029 仍比變頻器轉速（設計不變），程式註解與處置備註拿掉「長期偏離」。
  - **code review**（Needs revision → 全修）：M1 齒輪箱機型 `vestas_v90_3mw` 不再併網——併網門檻要求 ±0.25 Hz 同步窗，V90 轉子上限 16.7 rpm 是 58.2 Hz 對 60 Hz，舊程式只因數值不穩定碰巧掃過（改為 DFIG 轉差帶 0.7–1.3 倍）；S1 齒輪箱 spec 在 dt 5 s 更糟（預設就振盪、上限發散到 1e72，寫進 DEC）；S2 加齒輪箱守門測試（三組 scale＋ V90 全模型）；S3 守門測試拿掉 dt 1 s 控制組；N 其餘註解。
  - work-log：`work-logs/2026-10/2026-10-25-gnspd-divergence.md`
- **Depends on**: WMOM-20261021-08-c

### WMOM-20261021-09 — Phase 3d：學生專題 starter kit（介面合約 v1 + 範例資料包）

- **Status**: done（2026-10-21）
- **Milestone**: EPIC-DS
- **Priority**: high
- **Estimate**: 1 天
- **Owner**: Claude session 2026-10-21
- **Description**: 學生專題要開發外部 RAG 維修助手，需要穩定的介面合約與可直接拿來用的資料。把設計文件 §5 的 v0 草案定稿為 v1（獨立文件），附 2-3 個範例資料包（含簡單 / 中等 / 有干擾的案例）與讀取範例程式（Python：讀 Parquet + events.jsonl、對 ground truth 打分）。
- **Deliverable**: `docs/integration/rag_assistant_data_contract_v1.md`、範例資料包、`examples/` 讀取與評分範例
- **Decision needed**: 合約 v1 定稿前請劉老師確認欄位（尤其 ground truth 的評分欄位）
- **完成紀錄**:
  - **劉老師確認評分欄位**（2026-10-21）：診斷以元件 + 類別自動評分（root_cause 留給人工 / LLM）；手冊引用以事件碼 hit@k / MRR；時效報延遲與早期預警；各項指標分列不合成總分。
  - **合約 v1**（`docs/integration/rag_assistant_data_contract_v1.md`）：
    - 角色與交付流程、版本規則（加欄位升次版本、改名 / 刪欄位升主版本、讀取端忽略未知欄位）。
    - 資料包 / 事件 / 標準答案的欄位表、時間慣例。
    - 受測端 `predictions.jsonl`、評分對應規則與指標定義、詞彙、模擬與真實的差異。
    - `CONTRACT_VERSION` 0.1 → 1.0；-04 起存的答案匯出時標成 1.0。
  - **`examples/rag_starter_kit/`**：
    - 3 個範例資料包（入門 01、中等 02、有干擾 03），標準答案另放 `answers/`。
    - `vocabulary.json`（11 元件 / 8 群組 / 類別 / 事件種類）。
    - `pack_reader.py`（pandas：sha256 核對、`raw_until` / `events_until`）。
    - `baseline_assistant.py`（關鍵字基準）、`score.py`（只用標準函式庫）、README。
  - **`tools/build_rag_starter_kit.py`**：固定起點 / 風況 / 排程，從全新模擬器生成。要同時釘住 `simulator.engine` 與 `wind_model` 的 `utc_now`（`set_override` 從「現在」的自動風況過渡）；之後兩個獨立行程產生的資料檔 sha256 相同。
  - **`scenario_pack`**：`export_scenario_pack(pack_id=...)`、`export_ground_truth()`。
  - **基準成績**：偵測 100 %、元件 80 %、群組 100 %、類別 80 %、手冊 hit@1 100 %、早期預警 0、誤診 1。
  - **code review**（Needs revision → 全修）：
    - 早期預警可被狂猜換到：改為「最後一段連續正確」，並加誤診計數。
    - superseded / pre_existing 時間窗修正。
    - 壞行 / UTF-16 / BOM 不再讓評分中斷。
    - 答案目錄可給評分端版資料包；誤報改以次數計；MRR@10；`stats_until`。
    - 合約標籤只轉換 0.1；pack_id 嚴格驗證；`.gitattributes`；文件與型別同步（DEC-20261021-04）。
  - **測試**：`tests/test_rag_starter_kit.py`（31 項）；mutation 35 項全抓到。
  - **端對端功能測試**：真實伺服器、隔離 DB，15 / 15 通過。
  - **完整 backend**：1741 → 1772 passed / 7 skipped / 1 xfailed；frontend 未改動（tsc、vitest 1512、build 通過）。
  - 設計與已知限制見設計文件 §6.9。
- **Depends on**: WMOM-20261021-05

### WMOM-20261021-10 — 切出風速改用平均風速判定（手冊事件 201）

- **Status**: done（2026-10-21）
- **Milestone**: EPIC-DS
- **Priority**: medium
- **Estimate**: 0.5-1 天
- **Owner**: Claude session 2026-10-21
- **Description**: 物理層 `_update_state` 以**瞬間**有效風速判定切出（> 25 m/s 或 > 25.5 m/s 即要求停機），且走緊急停機；手冊事件 201（I 類）的條件是 10 分鐘平均 > 25 m/s 或 5 秒平均 > 35 m/s，暴風停機屬正常停機。高紊流、高風速時機組會因瞬間陣風反覆切出、重啟，產生大量 I201 事件與不真實的發電中斷（-03-b 實作時觀察到，I201 已以 600 s 去重）。改為 10 分鐘 / 5 秒平均判定、正常停機，並設定回切（restart）風速遲滯；需確認 `data_quality_analysis.py` 與既有功率曲線測試不退化。
- **Deliverable**: `turbine_physics.py` 切出邏輯 + 測試
- **完成紀錄**:
  - **規則**（`TurbineSpec` 新增 `cut_out_avg_window_s` 600 / `cut_out_gust_speed` 35 / `cut_out_gust_window_s` 5 / `cut_back_in_speed` 20，皆依手冊）：10 分鐘平均 > 25 或 5 秒平均 > 35 m/s → 暴風停機旗標成立、**正常停機**（原為瞬間 > 25 m/s 緊急停機）；10 分鐘平均 < 20 m/s 才解除。時間加權移動平均（`_RollingMean`），**累積滿一個窗長才判定**——否則開機時第一個陣風樣本就等於 10 分鐘平均，平均風速 20-25 m/s 時會永遠停在暴風停機（實作時發現，已有測試守住）
  - 啟動條件 `wind_ok` 不再看瞬間風速上限；暴風停機旗標期間不可啟動 / 重啟
  - **氣動模型**：`PowerCurveModel` 的 `cut_out` 改為 `math.inf`——切出是控制器的決定，運轉中 > 25 m/s 的陣風不再讓功率瞬間歸零（探測：25-35 m/s 維持額定轉速 22.5 rpm、額定功率、槳距約 30°，無超速）
  - **實測**（1 機 2 h）：16 m/s / TI 0.18 發電時間 31.5 % → 99.8 %、切出 1 → 0、I201 7 → 0；22-27 m/s 各 1 次切出、I201 12 → 1
  - **測試**：`tests/physics/test_envelope.py` 的切出測試改寫為 6 項（10 分鐘平均跨過 25 才停機且為正常停機、停機後功率歸零、5 秒平均 > 35 快速停機、短暫陣風不停機也不歸零、短暫陣風不阻擋啟動、20 m/s 回切遲滯）；mutation：放回瞬間上限 / 拿掉滿窗判定 / 拿掉 20 m/s 遲滯 / 氣動閘門放回 25 / 改回緊急停機 / 拿掉陣風規則，各有測試失敗
  - 健康機組既有 111 tag 輸出逐位元不變；`data_quality_analysis.py` 20 / 0；backend 1539 → 1543
  - 設計與已知限制見設計文件 §6.5
  - **code-reviewer review**（Needs revision → 已處理）：3 should-fix 皆修——(1) `_RollingMean` 剔除最舊樣本時整筆丟，dt 不整除窗長時平均窗偏短 → 最舊樣本只剔除超出的部分，任何 dt 都恰好涵蓋最近一個窗長；(2) I201 以 600 s 時間窗去重會吞掉 600 s 內真實的第二次暴風停機 → 改為每個停機週期一次（與其他保護停機同語意，機組再次起動時重計）；(3) `reset()` / `update_spec()` 清空平均值，暴風停機中的機組被維護 reset 後會立刻在暴風中重啟 → 保留平均值與旗標（風速歷史是環境量），只有窗長改變才重建。nice-to-have：預設功率曲線表拿掉 25.5 / 26 m/s → 0 kW 的尾端點（查表只在起動爬升 / Cp 無輸出時當 fallback，末端改夾在額定）。其餘記為已知限制（§6.5）：批次 dt 5 s 的陣風規則較敏感、冷啟動前 10 分鐘的暴風發電、判定風速含個體差與故障 `wind_scale`、前端 `noPowerReason` 仍以瞬間 > 25 m/s 顯示切出
  - review 修正後測試：`TestCutOutBehavior` 6 → 13 項 + `_RollingMean` 參數化 5 項 + 功率曲線表 1 項、`test_plc_protection.py` +1（每週期一次）；每項修正都以 mutation 驗證（放回舊行為 → 測試失敗）
- **未做**：高風速時陣風模型偏強（`wind_field.py` 自然陣風頻率與振幅隨風速放大，22-24 m/s 時 5 秒平均約 7 分鐘內越過 35 m/s）——切出規則照手冊，陣風校準留給 -08 / Phase 5；判定用自由流有效風速而非機艙風速計讀值
- **Depends on**: WMOM-20261021-03-b

### WMOM-20261021-11 — 風場時區設定：日夜 / 季節循環改用風場所在時區

- **Status**: done（2026-10-21）
- **Milestone**: EPIC-DS
- **Priority**: medium
- **Estimate**: 0.5-1 天
- **Owner**: Claude session 2026-10-21
- **Description**: -03-c 起時間戳一律 UTC，但 `wind_model.py` 的日夜 / 季節循環仍以「伺服器本地時區」取 hour / month（`to_local_naive`），同一情境在 UTC 的 CI 與 UTC+8 的開發機上相位差 8 小時，資料包（-05）不可重現。改為 farm 層級的時區設定（Z72 參考風場預設 `Asia/Taipei`，`zoneinfo`），模擬器依風場時區換算；需確認 `data_quality_analysis.py` 與既有物理測試不退化（CI 是 UTC，改成固定 Asia/Taipei 後日夜相位會移動）。
- **Deliverable**: farm 設定欄位、`wind_model.py` 換算、測試
- **完成紀錄**:
  - `simulator/time_utils.py`：`DEFAULT_SITE_TIMEZONE`（Asia/Taipei）、`site_timezone(name)`（`zoneinfo`，無效名稱 raise `ValueError`）、`to_site_naive(ts, tz)` 取代 `to_local_naive`（aware → 風場當地牆鐘；naive 視為已是風場牆鐘）
  - `wind_model.py`：`WindEnvironmentModel(site_timezone_name=...)` / `set_site_timezone`，6 個讀 hour / month 的 getter 改 `to_site_naive`；`WindFarmSimulator(site_timezone=...)`
  - `FarmConfig.timezone`：`farms.db` 新欄（既有風場以 ALTER 補預設 Asia/Taipei）；`create_farm` / `update_farm` 驗證，`POST /api/farms`、`PATCH /api/farms/{id}` 無效名稱回 400
  - broker 以目前風場的時區建立模擬器（`_active_farm_timezone`）；情境 session 的 `config.site_timezone` 記下所用時區（-05 manifest 用）
  - **可重現**：同一組 UTC 時刻在 UTC / Asia/Taipei / America/New_York 伺服器時區下風況逐位元相同；模擬器全部 SCADA tag 在 UTC 與 Asia/Taipei 下逐位元相同
  - **行為改變**：伺服器時區不是 Asia/Taipei 的機器（CI、Docker）日夜相位移動 +8 小時；健康機組物理輸出（不經風況模型）逐位元不變；`data_quality_analysis.py` 20 / 0；既有測試全過（只改 -03-c 的風況測試名稱與敘述）
  - **測試**：`test_farm_timezone.py`（8）、`test_scenario_endpoints.py` 加 `site_timezone` 斷言；mutation：改回伺服器本地 / broker 不帶風場時區 / 建立不驗證 / 情境不記時區，各有測試失敗
  - **code-reviewer review**（Needs revision → 已處理）：1 must-fix——`clone_farm` 沒帶時區，複製的風場變回預設 → 帶 `source.timezone`；should-fix——資料集產生（`POST /api/farms/{id}/datasets/generate`）的暫存模擬器沒用風場時區 → 帶入並記進 session config；`requirements.txt` 加 `tzdata`（Windows 與精簡容器沒有系統 tz 資料）；`farms.db` 存了本機無效的名稱時 broker 印警告退回預設（不讓模擬起不來）；`update_farm` 改為先驗證全部欄位再開連線（中途 raise 不留未提交交易、`finally` 關連線）、ALTER 只吞「duplicate column」；`localtime`（＝伺服器時區）與非字串拒絕；Live session 也記 `site_timezone`；`time_utils` 模組說明補 `to_site_naive` 的 naive 語意。記為已知限制（§6.6）：`PATCH` 時區要重啟模擬才生效、起點仍是 `utc_now()`（內容可重產還需固定起始時刻，-05）、DST 依民用時間
  - review 修正後測試：`test_farm_timezone.py` 8 → 17（`to_site_naive`、跨月邊界、`localtime`、clone、驗證失敗不留鎖也不寫入其他欄位、API 預設 / 非字串 400 / PATCH 成功、資料集產生、切換風場、無效時區 fallback）；mutation 8 項皆被抓到
- **未做**：前端建立風場表單未加時區欄位（API 預設 Asia/Taipei，需要時再加）
- **Depends on**: WMOM-20261021-03-c
- **Blocks**: WMOM-20261021-05（資料包可重現）

### WMOM-20261021-12 — 健康機組長時間模擬偶發葉片同步差異 T2 跳機（336）

- **Status**: done（2026-10-22）
- **Milestone**: EPIC-DS
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: Claude session 2026-10-22
- **Description**: -04 code review 實測：健康 14 機風場、起點 2026-04-10T09:00Z、12 h、`time_step` 60（物理子步 5 s），WT002 在 16:04:45 發生 T2 336（Discrepancy blade 1-3，訊號值 1.01 / 設定值 1.0），10 秒後解除。-03-b 的守門測試（`test_plc_integration.py`）只涵蓋 2 h，長時間下健康機組仍會偶發誤跳。疑似與 -10 的已知限制同源：子步 dt 5 s 時「5 秒延時」的規則等於單一樣本就成立；也可能是紊流下葉片角度的健康偏差分佈尾端碰到 1°。要查：(1) 健康機組葉片角度差的分佈與 336 規則的延時判定；(2) 依手冊確認 1° / 5 s 的語意；(3) 決定修規則（延時至少 2 個樣本）或接受為真實的 nuisance（標準答案已以 `unattributed_events` 列出，-08 可做成 nuisance case）。修完要加長時間（≥ 12 h、多起點）的健康風場無訊號事件測試。
- **Deliverable**: 根因分析 + 規則修正或 nuisance 定案 + 長時間守門測試
- **完成紀錄**:
  - **(1) 分佈與延時**：
    - 延時判定沒問題：-03-b 起延時從第一個越限樣本起算，5 s 子步要兩個連續樣本，單一樣本不會成立。
    - 原始重現（3 機、2026-04-10T09:00Z、12 h）中，WT002 葉片 1–3 有 77 個樣本 > 1°，只有一次連續兩個樣本，就是 16:04:45 那次跳機。
    - 根因在物理：
      - 各葉片零點校正誤差 σ 0.12°（WT002 葉片 1 與 3 相差 0.62°）。
      - 加上伺服死區 0.18°、編碼器雜訊 0.08° 的追蹤誤差，尾端碰到 1°。
  - **(2) 手冊語意**：335–337 是 T2（每小時最多 3 次），原因「葉片間同步喪失（瞬間 > 8°、3 s > 3°、5 s > 1°）」，處置是檢查變槳驅動 / 軸承 / 潤滑 / I2t。5 s > 1° 對手冊而言是故障，健康機組的同步誤差應遠小於 1°。
  - **(3) 定案：修物理，不改規則、不列 nuisance**（DEC-20261022-01）。PLC 規則照手冊不動。
    - `turbine_physics.py`：零點 σ 0.12 → 0.06°。
    - 起動（5）/ 緊急順槳（7）以外的死區 0.18 → 0.10°、雜訊 0.08 → 0.04°；起動 / 緊急順槳維持 0.18°。
    - 只改 σ、不改抽樣次數，主 `_rng` 序列不位移。
  - **結果**：
    - 健康 14 機 × 12 h 葉片差異「連續 5 s」最大值 1.02 → 0.49°。
    - 原始重現點與另外兩個起點、14 機 12 h、Live 1 s 步長 4 h 都沒有訊號判定事件。
    - 健康輸出只有 6 個 tag 改變（葉片角度 3 個、葉片揮舞彎矩與其 DEL / 損傷），其餘 110 個逐位元不變；data quality 20/0。
  - **守門測試**（`modules/monitoring/tests/test_healthy_blade_sync.py`，6 項；修正前失敗 4 項：機制 2 項、零點、原始重現點）：
    - 機制：14 支種子 × 12 h × Live 1 s / 批次 5 s，用 PLC 的延時算法量葉片差異。5 s 持續 < 0.7°、3 s 持續 < 1.5°、峰值 < 2°。
    - 零點校正誤差：50 支種子任兩片相差 < 0.4°。
    - 整合：健康 3 機，原始重現點 12 h ＋ 冬季夜間 / 夏季清晨各 6 h，不得有訊號判定事件。
    - 起點長度的取捨（code review）：葉片誤差是各機組種子的隨機漫步，與起點、風況幾乎無關。修正前三個起點都在 +7:04:45 由 WT002 跳同一次 336，三個 12 h 等於同一個樣本、CI 多花約 2 分鐘。葉片同步的覆蓋改由 14 種子 × 12 h 的機制測試負責；另兩個起點縮成 6 h，看季節 / 日夜風況與氣溫下其他規則也不誤跳。
  - **starter kit 重產**：
    - 只有資料包 03 的 WT005 葉片不平衡故障跳機早 5 s。
    - 原本雜訊造成的 `trip_cleared`（故障未修卻解除）消失。
    - 基準成績、lead time、狀態轉換 238 筆都不變。
  - **code review**（Approve，0 must-fix）：
    - 文件的失敗數、§6.3 逐位元不變的敘述、`plc_protection.py` 註解的健康數字都已更正。
    - 「穩定發電時」改為「起動 / 緊急順槳以外」，與程式一致。
    - 測試不需要的 `wind_model` 時鐘釘選已移除；既有 2 h 健康測試的起點已釘住。
    - 文件補上陣風（TI 30%）峰值，以及中等嚴重度 `pitch_imbalance` 不一定跳機（給 -08 參考）。
  - **完整 backend**：1772 → 1778 passed / 7 skipped / 1 xfailed。
- **Depends on**: WMOM-20261021-03-b

---

## 📌 2026-10-22 session 新增 issue（EPIC-DS 全面檢查）

### WMOM-20261022-01 — EPIC-DS 全面程式碼檢查 + 功能驗證（-08 其餘子項前）

- **Status**: done（2026-10-22）
- **Milestone**: EPIC-DS
- **Priority**: high
- **Estimate**: 0.5-1 天
- **Owner**: Claude
- **Description**: 劉老師要求在做 -08 其餘子項前，先對 EPIC-DS 至今的程式（Phase 1a–4-a，約 70 個 Python 檔）做一次整體程式碼檢查與功能測試驗證。各 issue 合併前都個別 review 過，這次找跨模組才看得出來的問題、文件與程式不一致，並以真伺服器跑過三條管道（① 資料包 ② WS 回放 ③ OPC UA）到評分。
- **Deliverable**: 三路 code review 結果與修正、完整 backend / frontend 測試、靜態檢查、端到端驗證紀錄、work-log
- **完成紀錄**:
  - **三路 code review**（模擬器 / PLC、伺服器 / 資料包 / 回放、OPC UA / kit / 合約）：🔴 2、🟡 18、🟢 14，多數以腳本證實。
  - **直接修**：非 Z72 機型健康機組被 Z72 溫度保護跳機（熱模型以額定功率正規化，Z72 逐位元不變）；Live 殘留 PLC 狀態漏進命名情境（`start_clean_scenario`）；`reset()` 後重啟上限一直成立；正式評測 `stream=false` 搶先開播（4412）；`wind_profile` 非字串讓匯出 500、回放用掉單次評測（`wind_profile_applied`）；id / limit 範圍檢查；`observable_only` 事件改資料包格式；CLI 評分端版另放 `-full/`；評測中不能切換風場；kit 三個客戶端的例外 / 晚出現機組 / U+2028；OPC UA 回放狀態檢查失敗不中斷；合約 / README 文字。
  - **劉老師決定**（DEC-20261022-05）：正式評測要伺服器強制登入（REST / CLI / OPC UA CLI）；批次生成移到背景執行緒（同時一個、批次期間改模擬器的 16 個路由 409）；建立正式評測時檢查整台伺服器的總速率；手冊保真度另開 WMOM-20261022-02。
  - **驗證**：真伺服器端到端 47 項全過（三條管道逐筆 / 逐位元相同、評分相同；生成期間查狀態最慢 0.10 s，原本 31.4 s）；完整 backend / frontend 見 work-log。
  - 詳見設計文件 §6.14、`work-logs/2026-10/2026-10-22-epic-ds-verification.md`。
- **Depends on**: WMOM-20261021-08-a

### WMOM-20261022-02 — 手冊保真度：Appendix D 延遲 / 範圍、A039、yaw_sensor_drift 不跳 233

- **Status**: done（2026-10-23）
- **Milestone**: EPIC-DS
- **Priority**: high（排在 -08 其餘子項前，劉老師確認）
- **Estimate**: 1 天
- **Owner**: Claude
- **Description**: WMOM-20261022-01 的模擬器 review 對照手冊找到的不一致，修了都會改變資料時間點，範例資料包要重建：
  - Appendix D 的設定值：液壓壓力低（260 / 228）延遲 30 s（`SDYwHyBrkTm`，模擬器 10 / 5 s）；風向標差異 233 延遲 60 s（`SDWndVnDiscrTm`，模擬器 0 s）；編碼器有效範圍 −5–95°（0–90° ± `SDVaneLimitTolerance` 5°，模擬器 −10–100° 且註明「手冊沒給」）；機艙 273 設定 45 °C（模擬器 46）；Pt100 濾波 10 s（`CDTauPT100`）。液壓 170 / 190 bar（Appendix D）與 180 bar（Appendix C）手冊自相矛盾，註明取捨。
  - 自動重啟被擋時真實 Z72 送 A039「Auto restart blocked」（手冊獨有碼，目錄的 `manual_only_codes`）；模擬器送自創的 `restart_blocked` 並帶跳機碼，物理層 `_max_restarts_exceeded` 停機時完全沒事件。
  - `yaw_sensor_drift`：漂移 18° 加上機組個體差（bias1 − bias2 < −3°）時差異到不了 15°，233 永遠不出現（種子 33 / 34 / 119…）；守門測試只測 seed 7。
- **Deliverable**: PLC / spec 設定值與註解、A039、yaw drift、多種子守門測試、設計文件 §6.3 表格重量、範例資料包重建、合約說明
- **Depends on**: WMOM-20261022-01
- **完成紀錄（2026-10-23）**：三個決策由劉老師確認（DEC-20261023-01）。
  - **手冊 Appendix C / D 衝突以 D 為準**：液壓 260 / 228 為 170 / 150 bar、延時 30 s、> 190 bar 解除；233 延時 60 s、風速條件 60 s 平均；切出陣風 3 s 平均；273 為 45 °C；PLC 溫度（Pt100）10 s 濾波取代假設的事件延時（斷線判定用未濾波讀值）；編碼器 −5–95°。
  - **自動重啟被封鎖送 A039**：A039 收進警報目錄（`manual_only`，315 碼）；跳機碼超過每小時上限時保持鎖存、送 A039、機組進 SHUTDOWN，操作員 / 維護復位時解除；不再送 `restart_blocked`。
  - **拿掉全域「每小時 3 次啟動」上限**：物理層保護停機（超速、電網）改照每碼計數，超過在跳機當下封鎖；低風速起停不再被卡在待機。
  - **`yaw_sensor_drift`**：漂移 24° × 嚴重度²，任何安裝偏差下滿嚴重度都跳 233、0.5 不跳；300 種子機制測試＋極端種子端到端。
  - **既有風場**：`TurbineSpec.from_farm_dict` 載入風場時不讓存檔裡的舊 PLC 設定值覆寫。
  - 合約 v1.4；範例資料包重建（PLC 事件都與 -02 前相同，只有 03 多了低風速起停）；設計文件 §6.3 實測重量、§6.15。
  - code review（無 must-fix）修正：情境開頭的乾淨機組也清每小時跳機計數（S1）、233 的風速條件改判定窗不再讓鎖存的跳機在風速低谷解除（S2）、每碼狀態在 reset 時建好避免 API 執行緒迭代競爭（S5）；021 跨成因計數與判定時點寫進 DEC（S3 / S4）。
  - 仍未對上（留給後續）：236 塔架加速度（手冊看 m/s²，模型是 mm/s）、Appendix D 的暴風等級（204 Storm park）。
  - **測試**：backend 1963 → 1991 passed / 7 skipped / 1 xfailed。
  - work-log：`work-logs/2026-10/2026-10-23-manual-fidelity.md`

### WMOM-20261022-03 — 架構全貌圖更新與專案文件同步（EPIC-DS 之後）

- **Status**: done（2026-10-22）
- **Milestone**: EPIC-DS（文件）
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: Claude
- **Description**: 劉老師要求「用一個架構圖說明專案功能與目前狀況，並更新專案文件」。`docs/architecture/windMindOM-architecture.md` 停在 2026-05（M3、v0.8.1 初版），README 還沒有 EPIC-DS、測試數與文件地圖過時，PRODUCT_VISION 沒提 2026-10-21 的方向調整。
- **Deliverable**: 架構說明頁（artifact）、架構文件改寫（全貌圖、EPIC-DS 資料流、儲存結構、時程）、README、PRODUCT_VISION / ROADMAP 註記、work-log
- **Depends on**: WMOM-20261022-01
- **完成紀錄（2026-10-22）**：
  - 架構說明頁（互動頁，含全貌圖、EPIC-DS 資料流與盲測邊界、六模組現況、各階段進度、正式評測規則）。
  - `docs/architecture/windMindOM-architecture.md` 全面改寫：9 張 mermaid 圖都經 mermaid-cli 渲染檢查；儲存結構改用實際表名。
  - README：EPIC-DS 主線、三條管道、環境變數、測試數、文件地圖、repo 結構。
  - PRODUCT_VISION 頂部加 DEC-20261021-01 方向調整說明。
  - ROADMAP 的 EPIC-DS 表加狀態欄，並補上 -10 / -11 / -12、全面檢查與手冊保真度。
  - 順手修正：starter kit 的 `stream_client.py` / `opcua_client.py` / README 與 `tools/opcua_server.py` 範例網址的 port 寫成 8000，backend 預設是 8100。
  - work-log：`work-logs/2026-10/2026-10-22-architecture-docs.md`

---

## 📌 2026-11-25 session 新增 issue（重新定位：EPIC-SF 仿真運維風場）

> 依 [DEC-20261125-01](docs/product/decision_log.md)。缺口分析：`work-logs/2026-11/2026-11-25-repositioning-gap-analysis.md`。
> 順序由 Claude 建議、劉老師 2026-11-25 回覆「同意你的規劃」確認：-02 → -03 → -04 → -05 → -06 → WMOM-20260504-11（成本）→ -07。

### WMOM-20261125-01 — 重新定位：仿真運維風場（DEC、EPIC-SF 拆解、文件同步）

- **Status**: done（2026-11-25）
- **Milestone**: EPIC-SF
- **Priority**: high
- **Estimate**: 0.5 天
- **Owner**: Claude session 2026-11-25（劉老師定調）
- **Description**: 劉老師 2026-11-25 提出重新定位六項（擬真物理、持續運轉與循環保存、可設定的故障與耗損、工單 / 定檢 / 可用率、成本、對外資料 API 給 RAG 運維助理），並確認出發前助理保留、作為仿真風場裡工單上的功能。本 issue 把定位寫成決策、對照程式碼拆成 issue、同步文件。沒有程式變更。
- **Deliverable**:
  - `docs/product/decision_log.md` DEC-20261125-01
  - 本檔：EPIC-SF、WMOM-20261125-02 ~ -07
  - `docs/product/ROADMAP.md`、`docs/product/PRODUCT_VISION.md`、`CLAUDE.md` §1 / §10、`STATUS.yaml`、`TODO.md` 同步
- **Reference**: `work-logs/2026-11/2026-11-24-predeparture-assistant-review.md`、`work-logs/2026-11/2026-11-25-repositioning-gap-analysis.md`、`work-logs/2026-11/2026-11-25-repositioning-decision.md`

### WMOM-20261125-02 — 對外唯讀 API 與外部系統身分（只給可觀測資料與警報）

- **Status**: done（2026-11-26）
- **Milestone**: EPIC-SF
- **Priority**: high
- **Estimate**: 2–3 天
- **Owner**: Claude session 2026-11-26
- **Description**: 讓外部系統（劉老師的 RAG 運維助理）像外部監控一樣，向持續運轉的仿真風場取 SCADA 資料與警報。
  - **現況**：角色只有人員的五種（`modules/auth/roles.py`），沒有外部系統身分。`GET /api/export/events` 回傳全部事件，包含 `Fault injected: {scenarioId}`（`server/routers/faults.py` 的 `record_event`）；`GET /api/faults/active` 任何登入者可讀。外部系統照現況接，等於看到答案。
  - **要做**：
    1. 外部系統身分：唯讀，碰不到 `/api/faults/*`、答案卷、情境設定、控制與設定類端點。
    2. 一組對外端點：風場與機組清單、即時讀值、歷史（原始 / 10 分鐘統計）、進行中的警報、警報歷史、tag 字典、警報目錄。
    3. 事件過濾重用 `storage.is_observable_event`；讀值欄位重用 `scenario_pack.pack_columns()`（排除 `MODEL_INTERNAL_TAGS`）。Live 與凍結情境給外部看的東西要是同一套。
    4. 寫進介面合約（`docs/integration/`），測試鎖住「對外端點不含故障注入資訊、不含模型內部量」。
  - -04 完成後補工單的唯讀端點，供外部助理對同一張工單產生摘要（-05 的對照）。
- **Decision**: 外部身分用長效 API 金鑰對應一個唯讀角色，不走人員登入（劉老師 2026-11-25 回覆「同意你的規劃」確認）。
- **Blocks**: 劉老師的 RAG 運維助理接 Live 資料
- **完成紀錄**（DEC-20261126-01）：
  - **金鑰**：`modules/auth/api_keys.py`——`wmk_` 開頭、只在建立時顯示一次、DB 只存 sha256（`auth_api_keys` 表，dev mode 也存 SQL）；`require_api_key` 一律強制。金鑰不是 RBAC 角色，放在 `X-API-Key`，其他端點不認它。管理：`POST / GET / DELETE /api/auth/api-keys`（admin）與 CLI `tools/external_api_keys.py`。
  - **端點**：`modules/monitoring/server/routers/external.py`，`/api/ext/v1` 九個 `GET`——`status`、`farm`、`tags`、`alarm-catalog`、`readings/latest`、`readings`、`stats-10min`、`events`、`alarms/active`。讀值欄位＝盲測版資料包的 105 個 tag；事件逐筆過 `is_observable_event` 再 `pack_event`；只取 Live（排除情境 session）；游標依寫入順序翻頁 / 輪詢；10 分鐘統計即時計算。
  - **文件**：`docs/integration/external_api_v1.md`（API v1.0；資料介面合約維持 v1.7，沒有升版）。
  - **驗證**：新測試 76 項（`test_external_api.py` 51、`test_api_keys.py` 22、`test_external_api_keys_cli.py` 3）；八項變異檢查（逐一拿掉防線）全部被測試抓到。真伺服器端到端（`WMOM_AUTH_ENFORCE=true`、14 台）：金鑰打其他端點全是 401；注入兩個故障後，外部金鑰看到 WT003 的真實跳機碼 242，16 萬位元組的回應裡掃不到故障情境名稱 / `scenarioId` / `severity`；重啟後金鑰仍有效、歷史接得上；撤銷立刻 401。
  - **code review**（`code-reviewer`：沒有找到外洩故障資訊的路徑；1 項必須修、5 項應該修）：
    - 必須修（已修）：`stats-10min` 以實際時間判定窗是否結束——最後一筆還沒寫入的窗會被放出去、之後值又變，時間倍率大於 1 時未來的窗查不到。改看這台機組最近一次寫入的讀值時間（`storage.last_live_reading_timestamp`）。
    - 已修：極端日期（`0001-…+05:00`）讓時間參數解析拋 `OverflowError` 回 500 → 422；`/status` 拿掉 `batch_running`（等於告訴外部系統管理端正在出題）；輪詢查詢改成從游標沿主鍵往後掃（原本每次掃整台機組再排序）。
    - 查證後不改：`session_id` 為 NULL 的舊事件——那些是 -04 之前的 Live 事件；當時產生情境只寫 `source="scenario"` 的標記，不是可觀測事件。加了測試鎖住。
    - 寫進文件：dev mode 下金鑰管理端點不用登入（與使用者管理相同），dev mode 不能用來做盲測。
    - 留給 -03：有時間下限的讀值查詢要把範圍內的列排序，成本隨保留期成長。
  - **實測發現**寫進 WMOM-20261125-03（重啟後狀態歸零、重啟後要重新選定資料來源、寫入間隔 10.12–10.17 秒、時間倍率、批次打斷 Live）。
  - **沒有做**：前端的金鑰管理頁；工單的唯讀端點（等 -04）；`/api/export/events`、`/api/faults/active` 照舊給登入的人員看。
  - work-log：`work-logs/2026-11/2026-11-26-external-readonly-api.md`
- **Reference**: DEC-20261125-01；盲測守則、資料包守則（`CLAUDE.md` §10）

### WMOM-20261125-03 — 長時間運轉的基礎：保留期可設定、分層儲存、重啟續跑、穩定性

- **Status**: done（2026-11-26；-03-a、-03-b、-03-c 三段皆 done。原列的「72 小時連續運轉測試」與「歷史回填」沒有做，另開 WMOM-20261126-01、WMOM-20261126-02）
- **Milestone**: EPIC-SF
- **Priority**: high
- **Estimate**: 4–6 天（動工時拆子項）
- **Owner**: Claude session 2026-11-26
- **Description**: 讓仿真風場能像真實風場一樣連續運轉數月，資料循環保存。
  - **現況**：`server/data_broker.py` 寫死 `RAW_RETENTION_DAYS = 3`、`AGG_1M_RETENTION_DAYS = 90`、`SNAPSHOTS_RETENTION_DAYS = 7`，10 分鐘彙整永久保留。模擬器狀態（故障、嚴重度、疲勞損傷、冷卻結垢、PLC 鎖存、模擬時鐘）不存檔，重啟就歸零。長時間運轉沒有驗證過。
  - **容量實測**（14 台、10 秒取樣、1 小時）：SQLite 每列約 4.2 KB（`scada_json` 平均 3.1 KB），約 0.5 GB / 天、15 GB / 月、91 GB / 半年。範例資料包的 `timeseries_raw.parquet` 每列約 113 bytes，約 0.4 GB / 月、2.5 GB / 半年（由 6 小時的檔外推，動工時要重量）。
  - **要做**（建議拆成 -03-a ~ -03-d）：
    - a. 保留期可設定；分層儲存——近期留在 SQLite，較舊的轉成每日一個 Parquet 檔，循環保存就是刪最舊的日檔；查詢要能跨兩層。
    - b. 重啟續跑：模擬器狀態存檔與還原。
    - c. 72 小時連續運轉測試；重現企劃 v0.1 記的兩個現象——雲端長跑約 57 分停止寫入、十分鐘彙整重疊計數（原始紀錄不在 repo，先重現再判斷）。
    - d. 歷史回填：先用批次生成補出一段歷史，再接著 Live 運轉（14 台 1 小時約 11 秒，一個月約 2.3 小時）。
  - **-02 實測發現、要在這裡處理的**（2026-11-26，真伺服器端到端檢查）：
    - 伺服器重啟後模擬器狀態歸零：重啟前鎖存的跳機不在目前成立的警報裡，事件流也沒有對應的解除事件，兩邊對不上。
    - 伺服器重啟後要有人登入重新選定資料來源，即時模擬才會再跑；在那之前 storage 指向預設 DB，Live 的歷史查不到。
    - Live 的寫入間隔不是精確的 10 秒：以「距上次寫入滿 10 秒的第一個 tick」寫入，實測 10.12–10.17 秒，一個 10 分鐘窗通常 59 筆。應改成對齊 10 秒整點的固定間隔。
    - 時間倍率大於 1 時仍以實際時間每 10 秒寫一次，資料變稀疏（倍率 60＝每 600 秒模擬時間一筆）；時間戳跑在實際時間前面，倍率調回 1 時會跳回實際時間，Live 的時間戳不單調。
    - 產生情境（批次）會暫停即時模擬並重設風場狀態，Live 資料在那裡不連續（對外 API 以 `live_epoch` 標示）。要當成持續運轉的風場，批次應該用另一個 simulator。
  - 目標：10 秒原始資料保留半年（DEC-20261125-01，劉老師 2026-11-25 確認）。-05 的準備卡回看 7 到 30 天，所以至少要 30 天。
- **磁碟空間**（實測，14 台）：SQLite 約 0.5 GB / 天（預設留 3 天＝1.5 GB），每日 Parquet 檔約 16 MB / 天（半年約 2.9 GB）。合計約 4.4 GB，另加彙整表與事件。
- **Blocks**: WMOM-20261125-05、WMOM-20261125-06
- **Reference**: DEC-20261125-01；時間戳守則、批次守則（`CLAUDE.md` §10）

### WMOM-20261125-03-a — Live 時鐘只往前走、寫入對齊 10 秒

- **Status**: done（2026-11-26）
- **Milestone**: EPIC-SF
- **Priority**: high
- **Estimate**: 1 天
- **Owner**: Claude session 2026-11-26
- **Description**: -02 實測發現的三件事：寫入間隔約 10.15 秒、時間倍率大於 1 時資料變稀疏、倍率調回 1 時時間戳跳回實際時間。
- **完成紀錄**（DEC-20261126-02）：
  - `simulator/engine.py` 的 Live 迴圈改寫：模擬時鐘（`sim_clock`）每步推進剛好一個 `time_step`、起點對齊整秒、只往前走；時間到了才算下一步；落後時不等待、全速補跑，落後超過 `MAX_CATCH_UP_S`（6 小時）跳到現在。callback 每一步都呼叫。
  - `data_broker.py`：寫入依讀值的模擬時間對齊 10 秒時段；Live 的事件沒給時間時用模擬時鐘（`live_clock()`）。
  - 快照（事件前後的 1 秒資料）的視窗與冷卻改用模擬時間；事件的結束時間、事件參照的時間字串也跟模擬時鐘（code review）。
  - 驗證：`test_live_clock.py` 14 項；真伺服器上讀值時間落在 `:00 / :10 / :20`，間隔全是 10 秒。
- **Depends on**: WMOM-20261125-02

### WMOM-20261125-03-b — 重啟續跑：狀態存檔、開機自動啟動、產生情境不動到即時風場

- **Status**: done（2026-11-26）
- **Milestone**: EPIC-SF
- **Priority**: high
- **Estimate**: 1–2 天
- **Owner**: Claude session 2026-11-26
- **Description**: 伺服器重啟後風場狀態歸零、要有人登入選來源；產生情境會清掉即時風場的故障。
- **完成紀錄**（DEC-20261126-02）：
  - `WindFarmSimulator.checkpoint_state` / `restore_state`（pickle）；`simulator/checkpoint.py`：存檔檔案（JSON 檔頭帶版本與模擬器程式指紋，對不上就不解開、從頭開始；壞檔與還原途中出錯都當成沒有存檔）。實測 14 台 1.2 MB、存一次 26 ms；還原後接著跑與沒有中斷的那一份逐位元相同。
  - `WMOM_LIVE_RESUME=true`：Live 迴圈每 30 秒存一次、操作員動過風場後下一步就存、正常停止時再存；啟動時還原。`WMOM_AUTOSTART_SOURCE=simulation`：開機就啟動即時模擬。兩個都預設關。
  - 伺服器被強制關閉：存檔點之後已寫進 storage 的讀值與事件，重啟後重跑那一段時不重寫（重跑段）；最後一筆讀值之後才記的事件逐筆查重（去重段）。
  - 開了續跑時，選即時模擬預設接著上次的狀態；`POST /api/source/select` 帶 `fresh: true` 從頭開始。存檔時若在加速，還原後時間倍率回到 1。
  - `pause_live_for_batch` 在批次前後保存 / 還原 Live 的狀態（不必開存檔）：產生情境不再清掉即時風場的故障，走勢小圖的歷史也保留；批次端點回報的結束時故障狀態在還原之前取；還原失敗時 `live_epoch` 改變。
  - `live_epoch` 改為「這份狀態從頭開始的那個 session 的 id」，還原沿用。
  - code review（`code-reviewer`）：3 項必須修（正常重啟後「故障開始」重複記一次、啟動瞬間的事件用到實際時間、強制關閉前最後幾秒的事件重複）與 10 項補強，都修了；清單見 work-log §2.5。
  - 驗證：`test_live_resume.py` 27 項、`test_source_selection.py` 多 15 項；變異檢查 15 項都被抓到；backend 2369 passed / 1 skipped / 1 xfailed（本機）。修完後在真伺服器再做一次：跳機後 1 秒 `kill -9`（最後一筆讀值之後才記的跳機事件）→ 重啟後事件與讀值都沒有重複；`fresh: true` 之後 `live_epoch` 改變、沒有鎖存。真伺服器：開機自動啟動、注入故障後 `kill -9`、40 秒後重啟——鎖存的 242 還在、中斷期間的讀值補上且間隔全是 10 秒、沒有重複的讀值與事件、`live_epoch` 不變；正常停止再重啟亦同。改過模擬器程式後重啟：印出「存檔不還原」、風場從頭開始。
  - **限制**：模擬器程式每更新一次，風場狀態重來一次（`live_epoch` 改變，前一段鎖存的跳機沒有解除事件）。
- **Depends on**: WMOM-20261125-03-a

### WMOM-20261125-03-c — 保留期可設定、分層儲存（SQLite 留最近幾天、每日 Parquet 歸檔留半年）

- **Status**: done（2026-11-26）
- **Milestone**: EPIC-SF
- **Priority**: high
- **Estimate**: 1–2 天
- **Owner**: Claude session 2026-11-26
- **Description**: 原始讀值原本只留 3 天（寫死），SQLite 每列約 4.2 KB，半年要 91 GB。
- **完成紀錄**（DEC-20261126-03）：
  - `server/live_archive.py`：較舊的 Live 讀值依 UTC 日期轉成 Parquet 日檔（每台機組一個 row group，每列約 131 bytes）；只歸檔過完的日子、之後才寫進來的列會補進日檔、中途出錯就停在那一天之前；循環保存刪最舊的日檔。索引記 `archived_through` 與 `hot_from`。
  - `server/live_history.py`：兩層查詢，以 `hot_from` 分界、依 id 合併，每一列只給一次；兩層給的值經過同一套 PLC 型別轉換（`server/plc_types.py`）。
  - `data_broker.run_retention`（每小時，有鎖）：歸檔 → 記界線 → 清 SQLite（每一天只刪 id 不大於該日檔最大 id 的列，逐台機組各一個交易）→ 刪最舊的日檔。保留期看資料自己的時間。索引讀不出來時從日檔重建，不當成沒有歸檔。
  - `WMOM_RAW_RETENTION_DAYS`（預設 183，0＝不歸檔）、`WMOM_RAW_HOT_DAYS`（預設 3）。
  - 對外 API 1.1：`/readings`、`/stats-10min` 查得到半年；`/status` 加 `raw_retention_days`。
  - 即時模擬從頭開始時，模擬時鐘接在已存的 Live 讀值之後（Live 的歷史在時間上不往回）。
  - 實測（一整天 14 台、0.5 GB）：歸檔一天 5.2 秒、清理一天 4.3 秒（其間 Live 寫入最久等 0.39 秒）、從歸檔讀一頁 0.04 秒；清理前後查到的內容相同。
  - code review：盲測邊界沒有破；3 項必須修（索引壞掉後舊日檔被丟掉、例行工作沒有互斥、整數超範圍時兩層的值不同）與 8 項補強都修了。變異檢查 25 項都被抓到。真伺服器：手動維護歸檔 12 萬列之後，對外 API 的讀值與統計和歸檔前逐位元相同，用同一個游標從日檔翻到 SQLite。backend 2409 passed / 1 skipped / 1 xfailed（本機）。細節見 work-log `work-logs/2026-11/2026-11-26-tiered-storage.md`。
- **Depends on**: WMOM-20261125-03-b

### WMOM-20261126-01 — 72 小時連續運轉測試

- **Status**: done（2026-11-26；73 模擬小時、倍率 200〔實際約 47 倍〕、最後 65 分鐘實際時間。修三個 bug，DEC-20261126-09；找到的其他問題另開 WMOM-20261126-08 / -09 / -10 / -11。報告見 `work-logs/2026-11/2026-11-26-long-run-test.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 1 天人工＋3 天等待
- **Owner**: -
- **Description**: 開 `WMOM_LIVE_RESUME=true`、`WMOM_AUTOSTART_SOURCE=simulation`，讓 14 台機組的即時模擬連續跑 72 小時以上，中間至少重啟一次、強制關閉一次。檢查：讀值間隔全是 10 秒、沒有重複或缺口（重啟超過 6 小時除外）；每日歸檔準時產生、SQLite 的列數與檔案大小穩定；記憶體不持續成長；maintenance 執行緒沒有錯誤；企劃 v0.1 記的「雲端長跑約 57 分停止寫入」「十分鐘彙整重疊計數」有沒有出現（原始紀錄不在 repo，-03 沒有重現）。
- **Depends on**: WMOM-20261125-03
- **Reference**: DEC-20261126-02、DEC-20261126-03

### WMOM-20261127-01 — 營運頁：收支與可用率、自動運轉、實測風況的前端畫面

- **Status**: done（2026-11-27；側欄新增「營運」頁，三個分頁。原本同一個 issue 裡的設備與固定成本、RUL 回饋、修復等級表確認移到 WMOM-20261127-02。詳見 `work-logs/2026-11/2026-11-27-operations-page.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: Claude session 2026-11-27
- **Source**: WMOM-20260504-11（DEC-20261127-02）、WMOM-20261125-06、-07 都只有 API。劉老師 2026-11-27：「照你的建議先做前端畫面」。
- **Description**: 新增「營運」頁（`frontend/components/operations/`、`services/operationsService.ts`）：(1) 收支與可用率——發電量、收入、計畫 / 非計畫停機少收、運維支出、淨額、可用率，每台機組一列，區間依風場時鐘（最近 24 小時 / 7 天 / 30 天）；(2) 自動運轉——故障產生器與模擬維修班的設定；(3) 實測風況——匯入 CSV、匯入過的序列、套用（對時、播完）、刪除、回到模型的風況。只用既有的端點，沒有改後端。
- **Depends on**: WMOM-20260504-11、WMOM-20261125-06、WMOM-20261125-07（done）

### WMOM-20261127-08 — 故障出勤卡 階段 A：離線重播與自動評分

- **Status**: done（2026-11-27，DEC-20261127-11：`server/briefing_replay.py`、`tools/replay_fault_cards.py`；7 個範例資料包 29 次出勤、5 種資料條件；`test_briefing_replay.py` 的護欄。詳見 `work-logs/2026-11/2026-11-27-fault-card-stage-a.md`）
- **Milestone**: EPIC-SF（出發前準備卡）
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: Claude
- **Source**: 劉老師 2026-11-27「照你的建議，先做故障出勤卡，從階段 A 開始」——回覆 2026-11-24 出發前助理企劃的審查（`work-logs/2026-11/2026-11-24-predeparture-assistant-review.md` §2.4：階段 A 讀盲測版資料包產生卡片、用標準答案自動評分；補資料品質劣化與只有 10 分鐘資料的模式）。卡片本身已在 WMOM-20261125-05 做好（即時風場），這裡做的是離線重播與評分。
- **Description**: 盲測版資料包換掉卡片讀資料的兩個介面，用同一個 `build_fault_card` 重播每次跳機；用標準答案評分（重點訊號被標出、沒有故障時誤判、電網事件列出同場同碼、手冊查得到）；資料條件：原始、缺測、讀值晚到、重複、只有 10 分鐘統計；報告與護欄測試。
- **Depends on**: WMOM-20261125-05（done）、EPIC-DS 題庫（done）
- **Reference**: DEC-20261127-11、DEC-20261126-05

### WMOM-20261129-02 — 外部 RAG 驗證（第 1 層）：Z72 手冊 QA 答案檔

- **Status**: in_progress（2026-11-29：章節索引 138 節、58 個碼的答案草稿〔532 個要點、每點附手冊原文摘錄並核對過、引用 61 個章節〕、確認頁 https://claude.ai/artifact/12hdiMdTadnuAGZfa2cBh4 ；等劉老師確認。詳見 `work-logs/2026-11/2026-11-29-manual-qa.md`）
- **Milestone**: EPIC-SF（對外驗證）
- **Priority**: medium
- **Estimate**: 3–5 天（含劉老師確認）
- **Owner**: Claude
- **Source**: 2026-11-29 劉老師討論外部 RAG 的三層用途（DEC-20261129-04）：第 1 層＝警報觸發 → 受測系統查手冊 RAG → 驗證答得對不對；答案要涵蓋**整本手冊**（安全、功能描述、操作程序、設定值），不能只抄 Appendix C。
- **Description**: (1) 把 `docs/__Z72UserManual.pdf`（135 頁）拆成章節索引（章節編號、標題、頁碼範圍）；(2) 模擬會觸發的 49 個警報碼（PLC 規則的碼），每個整理出手冊裡相關的段落（頁碼、章節）與答案要點；(3) 確認頁請劉老師逐條確認；(4) 確認後擴到全部 315 個碼。答案檔放在 repo（手冊本來就在 repo、使用者那邊也有手冊，不必藏）。
- **Depends on**: -

### WMOM-20261129-03 — 外部 RAG 驗證：事件題目與評分工具（第 1 層＋第 2 層）

- **Status**: done（2026-12-02，DEC-20261202-01：題目的鍵＝來源、機組、事件時間、事件碼〔即時風場的來源是 `live`〕；受測系統每答一題在 `event_answers.jsonl` 寫一行〔格式 1.0，`docs/integration/event_questions_v1.md`〕；評分程式 `examples/rag_starter_kit/score_events.py`——第 1 層以「答案要點的出處那一頁有沒有被找到」自動評〔要點涵蓋率、Appendix C 以外的要點、意思 / 處置 / 復位三類、相關的比例、MRR，有附段落文字時另報原文摘錄〕，回答的文字出對照表給人或 LLM 評；第 2 層把帶 `category` 的回答交給 `score.py` 照合約 §8 評；基準 `baseline_event_answers.py` 只查 Appendix C：七個範例資料包 64 題，找到的頁都相關、要點涵蓋率約 21 %、Appendix C 以外 0 %；即時風場的標準答案由主管端點 `GET /api/operations/live-ground-truth` 匯出〔`server/live_answers.py`：故障紀錄 → case、風場事件只算有反應的機組、沒有 case 涵蓋的題目歸成環境性 nuisance case〕；手冊 QA 答案檔加 `event_list_pages` / `event_list_page`；真伺服器端到端驗過；code review 的 3 個必修、6 個應修都修了。手冊 QA 答案檔預設不放進 kit，要不要給學生待劉老師決定。詳見 `work-logs/2026-12/2026-12-02-event-questions.md`）
- **Milestone**: EPIC-SF（對外驗證）
- **Priority**: medium
- **Estimate**: 2 天
- **Owner**: Claude
- **Source**: DEC-20261129-04。
- **Description**: 每次警報事件＝一題。受測系統每答一題記一筆（事件編號、找到的段落、回答、判斷的原因），以檔案交回；評分工具依事件編號對兩份答案：第 1 層對手冊 QA 答案檔（WMOM-20261129-02，依警報碼），第 2 層對不對外的故障紀錄（即時風場）或標準答案（題庫），照合約 §8 依「一個故障」評一次。對外 API 維持只有 `GET`（交檔案、主管評分）；要改成 API 收答案另開 DEC。
- **Depends on**: WMOM-20261129-02

### WMOM-20261203-01 — 風場總覽的長時間趨勢：全場功率被放大幾十倍、視窗用實際時間、6H / 7D 問錯範圍

- **Status**: done（2026-12-03，DEC-20261203-01。`GET /api/turbines/farm-trend` 的長時間範圍改讀彙整表〔`Storage.aggregate_trend`：各機組在那個時段的平均功率相加、風速依樣本數加權〕，視窗的終點是風場時鐘〔`DataBroker.farm_clock()`，沒有時用實際時間〕；範圍加 `6h`、`7d`，前端 `RANGE_TO_API` 的 6H → `6h`、7D → `7d`。3 台各 1.5 MW 的風場：12 小時圖原本 130 MW、一天圖 261 MW，現在 4.5 MW。`docs/API_GUIDE.md` 更新）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 2 小時（在 WMOM-20261126-08 之後）
- **Owner**: Claude
- **Source**: 做 WMOM-20261126-08 時查「誰讀彙整表」發現的。
- **Description**: `routers/turbines.py` 的 `farm_trend` 在 12h / 1d 時直接對 `turbine_data` 下 `SUM(power_output) … GROUP BY 時段`：(1) 時段裡每一筆的功率都加進去，全場功率＝真正的值 × 每台機組在時段裡的筆數（12h 約 29 倍、1d 約 58 倍）；(2) 視窗用 `utc_now()`，回填、時間倍率、伺服器停過之後風場時鐘和實際時間對不上，圖是空的或不是最近的；(3) 沒有帶機組的時間範圍查詢，掃整張原始讀值表；(4) 前端 6H 送 `range=12h`、7D 送 `range=1d`。
- **Depends on**: WMOM-20261126-08

### WMOM-20261207-01 — 保護電驛合併後的長時間運轉測試（72 模擬小時、正常與強制重啟）

- **Status**: done（2026-12-07。14 台 Z72、正式部署的設定、倍率 200 跑 72 模擬小時、最後 10 分鐘倍率 1；停了 5 次——24 h SIGTERM、48 h SIGKILL、執行環境的容器自己重啟兩次〔27.7 / 70.3 h，等於斷電，資料庫 `quick_check` 都 ok〕——每台 26,022 筆讀值全部 10 秒一筆、沒有缺口 / 重複 / 倒退；事件與工單沒有重複、工單時間沒有往回；外部助理收到的事件和 DB 依對外 API 同一條路重建的逐筆相同〔只差關機那一秒的 2 筆〕、沒有洩漏；電驛：18 次風場事件，停機中的機組沒被跳機、事件以外沒有電網跳機、51 不累積；RSS 600–760 MB、WAL 最大 14 MB、log 0 錯誤。找到並修了兩個錯誤：(1) 開機的舊資料庫遷移把程式目錄裡沒設 `DB_PATH` 的測試建的 `wind_farm_data.db` 搬成 `legacy` 風場、還換成啟用中的風場，重啟後原本的風場沒有接著跑——已經有風場時不遷移〔`test_legacy_db_migration.py`〕；(2) 事件快照的 7 天保留期從實際時間往回算、時間戳卻是風場時鐘，倍率 200 時一列都沒刪〔3 個模擬天 19 萬列、0.77 GB，比原始讀值還大〕——改看資料時鐘〔`test_snapshot_retention_follows_the_data_clock`〕。查過不是錯誤的：工單排隊〔2 組維修班一天約 12 張、這次一天約 20 張，可用率 72 %，測試設定造成；部署文件 §6.3 加量能說明〕、351 自動重啟 5 次後 A039〔手冊每小時 5 次〕。低風速的狀態來回放進 WMOM-20261207-03。實測數字寫進部署文件 §1 / §8.2 / §10）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: Claude
- **Source**: 劉老師 2026-12-07「做個長時間運轉測試」（WMOM-20260505-27 / -26 / -28 合併之後，PR dofliu/windMindOM#278）。
- **Description**: 用正式部署的設定（`WMOM_DEV_MODE=false`、`WMOM_AUTH_ENFORCE=true`、`WMOM_LIVE_RESUME`、`WMOM_AUTOSTART_SOURCE`）跑 14 台 Z72 的即時風場 72 模擬小時（時間倍率 200），故障產生器、模擬維修班、自動定檢、持續警報開單、風場事件（頻率調高，讓電驛常常動作）都開著；24 小時正常停止重啟（SIGTERM）、48 小時強制砍掉重啟（SIGKILL），最後 10 分鐘倍率 1。同時用 API 金鑰模擬外部 RAG 助理每 5 秒輪詢對外 API。檢查：讀值的取樣間隔、重複與倒退；電驛（停機中的機組不被跳機、事件之外沒有電網跳機、51 反時限不累積、事件後機組回到發電）；狀態來回；事件重複；工單、準備卡、可用率、歸檔、彙整表；記憶體、DB、WAL；log 的錯誤；對外資料有沒有帶答案。
- **Depends on**: WMOM-20260505-27（done）

### WMOM-20261207-02 — 長期運轉的部署流程與部署修正（前端同網址、帳號資料庫進 volume、備份與帳號工具）

- **Status**: done（2026-12-07，DEC-20261207-01。部署文件 `docs/deploy/long_term_deployment.md`〔Windows＋NSSM、Docker Compose、Linux systemd 三種、第一次設定、驗收、日常維運、備份與還原、升級、常見問題、安全〕與範本 `deploys/`〔`long_term.env.example`、systemd unit、nginx 設定〕。修正：(1) 前端 35 個檔案 `VITE_API_BASE || 'http://localhost:8100'` → `??`，空字串（同一個網址）不再退回 localhost——Docker 的 nginx 前端在別台電腦的瀏覽器上原本連不到後端；即時資料的 WebSocket 位址抽成 `realtimeWsUrl`；`frontend/.env.production` 讓 `npm run build` 預設同網址；(2) 後端 `WMOM_FRONTEND_DIST` 直接提供建好的前端，一台電腦只要一個服務、不必裝 nginx〔`/api/`、`/ws/` 底下沒有的路徑照 API 的樣子回 404〕；(3) docker-compose 的帳號資料庫原本在容器的 `/app` 底下、不在 volume 裡，重建容器帳號與 API 金鑰就沒了，改到 volume；加正式模式的設定、`stop_grace_period`、`./backups` 掛載；Dockerfile 帶 `tools/`；(4) `tools/backup_data.py`：伺服器跑著也能備份〔SQLite 一次複製的線上備份、每座風場先複製存檔再備 DB、歸檔日檔只複製新的〕；(5) `tools/manage_users.py`：建帳號、列出、重設密碼、停用 / 恢復——原本沒有改密碼的方式；工具先照伺服器的規則建 `.env` 的 admin；(6) 正式模式剛登入時側欄顯示「後端離線」最多 30 秒〔健康檢查在登入前拿到 401、30 秒後才重查〕，改成登入狀態一變就重查；(7) `tools/external_api_keys.py` 讀 `.env`；(8) 正式模式下歷史資料頁與事件比較頁的「匯出」用 `window.open` 開 API 網址、不帶登入憑證，會拿到 401——改成帶憑證下載〔`frontend/services/download.ts` 的 `downloadWithAuth`〕，真瀏覽器下載到 CSV。在複製出來的資料夾照文件從頭部署一次：`.env` 範本 → 啟動 → 瀏覽器登入〔API 與 WebSocket 都走同一個網址〕→ 建帳號、發金鑰 → 正常停止續跑 → 線上備份 → 換資料夾還原，都通過。code review 的 3 個必修〔分段備份在持續寫入時做不完、存檔與 DB 的時間差、Linux `useradd` 建了家目錄讓 `git clone` 失敗〕與應修都修了。Windows 的 NSSM / 防火牆 / 排程指令沒有實機驗證）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: Claude
- **Source**: 劉老師 2026-12-07「如果要在另外一台電腦讓這套系統跑起來長期運轉，請跟我說詳細的部署流程」。
- **Description**: 寫出在另一台電腦長期運轉的完整流程，並修掉照流程部署時會碰到的問題。
- **Depends on**: -

### WMOM-20261207-03 — 低風速時 SHUTDOWN（1）↔ STANDBY（2）每 1–2 秒來回

- **Status**: done（2026-12-20，DEC-20261220-01。查了手冊：§6.8.1.1 的 STANDBY＝跳機都已清除、和風速無關；p.61–62 轉不到 3.5 rpm〔風 < 4 m/s〕時葉片留在起動位置、等風大到可以起動，起動完成後一直運轉到停機命令或跳機——整本手冊沒有「風小 → 停機」的路。照這個改 `turbine_physics._update_state`：STANDBY 風小時在原地等、不退回 SHUTDOWN；PRE-PRODUCTION / START PRODUCTION 風小時在原地等、計時重來，在 START PRODUCTION 時葉片回到起動位置 30°；發電中風速低於切入 − 0.3 m/s 回到 START PRODUCTION 等風〔6 → 5，停機原因 `below_cut_in`，管理端事件標題「Production paused: waiting for wind」〕，不跑正常停機；等風的機組在風場總覽算待機〔`waiting_for_wind`：起動或發電被風小打斷時設、併網才清，`operational_state` IDLE，`WTUR_TurSt` 照舊；機組詳情寫「等風中」〕。風速 OK 時走的路逐位元不變、不動亂數〔新舊兩版 15 / 8 m/s、dt 1 / 5 s 的讀值雜湊相同〕。4 台、自動紊流、各 3 小時的重現：平均 2.5 / 3.0 / 3.5 / 4.0 m/s 每台每小時狀態轉換 61.2 / 73.6 / 19.0 / 6.2 → 4.2 / 6.8 / 4.0 / 2.6，剩下的幾乎都是 5 ↔ 6；發電量 11.3 / 26.3 / 59.0 / 88.8 → 15.8 / 34.1 / 61.3 / 90.1 kWh／台／小時。範例資料包 03 事件 291 → 109 筆〔低風速的正常停機 42 → 0〕、標準答案不變，其他六個資料包不變；故障出勤卡的離線重播只差「只有 10 分鐘統計」的一張〔03 的 WT005 以前是被窗裡的低風速停機帶高了葉片角度的平均才標出，71 % → 65 %〕。測試：`test_low_wind_states.py` 12 個〔在舊的狀態機上 10 個失敗，另外兩個是兩版都該過的；含 Live 步長 dt 1 s 與批次子步 dt 5 s 的風場〕、`test_plc_integration.py` 的低風速起停改成數回到發電的次數並要求沒有正常停機。起動中不偏航另開 WMOM-20261220-01。詳見 `work-logs/2026-12/2026-12-20-low-wind-states.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 0.5 天
- **Owner**: Claude
- **Source**: WMOM-20261207-01 的長時間運轉測試：WT010 在風場時鐘 2026-12-07 11:29 因風速低於切入停機之後，約 1 分鐘內在 1 與 2 之間換了 13 次狀態才重新起動。跑完的分析：WT003 / WT006 / WT013 在 2026-12-08 23:00 前後也一樣；WT011 是切入風速附近發電 → 正常停機 → 再起動每 2–3 分鐘反覆（6 → 9 → 1 → 2 → 4 → 5 → 6），一起看。
- **Description**: `turbine_physics._update_state` 的 1 → 2 只看「風速 ≥ 切入風速」、2 → 1 只看「風速 < 切入風速」，中間沒有遲滯也沒有計時；風速在切入附近隨亂流上下時每一步都換狀態。每次轉換都是可觀測事件（對外 API、資料包、OPC UA 的狀態都看得到），風速長時間在切入附近時事件流會多一大串沒有意義的轉換。做法候選：2 → 1 用和發電中停機一樣的遲滯（切入 − 0.3 m/s），或 1 → 2 要風速持續夠久。先查手冊對 Standby / Pause 的描述。改了會動到低風速時的狀態讀值與事件：照物理改動守則確認健康風場、批次子步、範例資料包要不要重建。
- **Depends on**: -

### WMOM-20261220-01 — 自動偏航從 PRE-PRODUCTION 起就開（模擬器只在發電時偏航）

- **Status**: done（2026-12-21，DEC-20261221-01。照手冊 §6.8.1.1、p.46、p.61、Appendix D 改：(1) 自動偏航在 PRE-PRODUCTION / START PRODUCTION / PRODUCTION 都開〔`yaw.step(..., self.tur_state in (4, 5, 6), ...)`，參數 `is_producing` 改名 `auto_yaw`〕，SHUTDOWN / STANDBY 照舊不動；(2) 開始轉要 5 秒平均風速 ≥ 3.5 m/s、60 秒平均 ≥ 3.0 m/s〔`turbine_physics._update_yaw_wind`，`YawModel.AUTO_YAW_MIN_WIND_5S / _60S`〕，已經在轉的轉到對準為止、延時照樣累積；(3) 4 → 5 加「Yaw angle OK」〔`YawModel.angle_ok`：上一步偏差在死區 ±15° 內、沒有在轉向對準〕；(4) 卡在 4 等風夠開始轉也設 `waiting_for_wind`（風場總覽算待機；解纜時不設、開始對風時清）；(5) 4 而且還沒對準時轉速模型走 STANDBY 的路（審查之後的強風實驗發現：轉速模型不看葉片角度，葉片還在 76°、機艙偏 90° 的轉子在 4 的幾分鐘就空轉到額定 22.5 rpm）。不動亂數〔`_output` 每次都抽一次煞車壓力雜訊〕，偏航的轉速、死區、延時、`post_hold_time`、解纜都沒改。量測：6 m/s 偏 90° 的起動 4 → 6 約 14 → 199 秒、併網時偏差 90° → 約 4°〔偏 30°：14 → 123 秒〕；自動風況 6 台 6 小時只有一開始的起動變慢，狀態轉換、發電中的風向標偏差不變，發電量 −0.5 %；等風時風向轉 50°，風回來馬上對風〔以前要發電 60 秒後〕；低風速 2.5–4.0 m/s 發電量 −1–3 %、狀態轉換不增加；強風 12 / 18 / 22 m/s 偏 90° / 180° 併網前轉子最高 6–8 rpm；全部沒有 PLC 事件，批次子步 dt 5 s 一樣。範例資料包 02 / 03 / 05 重建〔05 的事件 150 → 142：風向快速變化時 WT001 的 223 跳機 3 → 2 次；七個資料包的標準答案除了產生時間都不變；事件題目 62 → 61 題，`test_event_scoring.py` 與 `event_questions_v1.md` 跟著改〕；故障出勤卡的離線重播重點訊號被標出 65 % → 71 %〔03 的 WT003 233：同場的 WT005 不再偏著發電，基準不被拉高〕、沒有故障卻標偏高 / 偏低仍 0 %。測試：`test_auto_yaw_start.py` 18 個〔含審查要的強風起動 8 個參數組合——拿掉轉子的修正時 8 個都失敗——與對風途中操作員停機、解纜〕；七個既有測試的起動原本靠偏 90° 照樣快速併網〔`test_envelope` 的 spin-up、低風速的 START PRODUCTION、`test_fault_signature` 的健康基準、`test_plc_integration` 的 A039、`test_consistency` 的 V³、`test_invariants` 的能量守恆與直驅轉速〕，改成先把機艙對準風。全部後端 3637 passed / 13 skipped / 1 xfailed。`code-reviewer` 0 個必須改，4 個建議改都處理了。偏航在差約 4° 時就停另開 WMOM-20261221-01。詳見 `work-logs/2026-12/2026-12-21-auto-yaw-start.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 0.5 天
- **Owner**: Claude
- **Source**: WMOM-20261207-03 查手冊時看到的。手冊 §6.8.1.1：PRE-PRODUCTION「converter to standby, yaw to auto」，進 START PRODUCTION 的條件有「Auto yaw active」「Yaw angle OK」；Appendix D 的自動偏航啟用條件是 5 秒平均風速 ≥ 3.5 m/s（SDVw5sWndVnEn）或 60 秒平均 ≥ 3 m/s（SDVw60sWndVnEn）。模擬器的 `YawModel.step` 只在發電（6）時追風，其他狀態一律不動、煞車壓力往 210 bar 走。
- **Description**: 以前機組風小時停在 SHUTDOWN / STANDBY，也不偏航；DEC-20261220-01 之後風小時在 START PRODUCTION 等，等得比較久，風向在這段時間轉了的話，風回來時對不準。照手冊改成 PRE-PRODUCTION / START PRODUCTION 也偏航，但要用手冊的風速條件（風太小時不偏航），「Yaw angle OK」要不要變成進 START PRODUCTION 的條件也要一起看。會動到**每一次起動**的偏航與讀值（不只低風速）：照物理改動守則確認健康風場、批次子步、`test_fault_threshold_reach.py`、範例資料包要重建；偏航失準的情境（靜態偏航失準、`yaw_sensor_drift` 的 233）與 3P 振動頻帶的巡檢卡門檻要重新確認。
- **Depends on**: -

### WMOM-20261221-01 — 自動偏航在差約 4° 時就停（`post_hold_time` 從進入死區算起，不是從對準算起）

- **Status**: open
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 0.5 天
- **Owner**: -
- **Source**: WMOM-20261220-01 的測試：偏 90° 起動時 PRE-PRODUCTION 對風之後，進 START PRODUCTION 時還差約 4°（不是手冊的 ±2°）。
- **Description**: `YawModel.step` 的 `post_hold_time`（30 秒）從偏差**進入**死區（±15°）就開始算，30 秒到了就停，不管有沒有轉到 ±2° 內；轉速隨偏差變小（`rate_gain` 下限 0.55，約 0.28°/s）加上命令濾波，從 15° 轉到 2° 要 40 秒以上，所以每次都在差約 4° 時停。發電中也一樣（以前就是這樣，不是 WMOM-20261220-01 造成的）。手冊 p.46 的停止條件是「5 秒平均偏差在 ±2° 內」。做法：轉到 ±2° 內才停（或從進入 ±2° 才開始算保持時間），停的判定要不要用 5 秒平均也一起看。會動到**發電中每一次偏航**的偏航角、風向標讀值、3P 振動與功率：照物理改動守則確認健康風場、批次子步、`test_fault_threshold_reach.py`；偏航失準情境與巡檢卡的 3P 門檻（`WVIB_Band3pX/Y`、偏航死區 `YAW_DEAD_BAND_DEG`）、範例資料包要重建、故障出勤卡的離線重播要重跑。
- **Depends on**: -

### WMOM-20261210-01 — 完整功能測試：API、操作介面、長時間運轉、示範影片與測試報告

- **Status**: done（2026-12-10。報告 `docs/test-reports/2026-12-10-full-functional-test/README.md`（網頁版 https://claude.ai/artifact/KPDLCHgL9h2yB8w4TwQAUt）、示範影片 `windMindOM-demo-20261210.mp4`。自動化測試：後端 2,965 passed / 13 skipped / 1 xfailed、前端 vitest 1,572 passed；API 功能測試 170 個案例 153 通過、15 沒過（都是產品的問題）、2 略過，OpenAPI 179 個操作涵蓋 177 個；操作介面 13 頁走查（管理員、員工、手機）、示範影片那一趟 34 步全部通過；即時 OPC UA 通過；長時間運轉 9.3 個模擬天（回填 8 天＋時間倍率 200）：2 次正常停止、2 次強制關閉、1 次非預期的容器重啟（＝斷電）都從存檔接著跑，讀值 / 事件沒有缺漏、重複、倒退，外部助理的替身用 API 金鑰收到的事件和資料庫逐筆相同、沒有答案外洩，log 0 個錯誤，資料庫大小持平，記憶體最高 864 MB、同一段運轉裡隨資料日慢慢上升（-15）；WT012 的冷卻故障修好後再跳 14 次（-13）；線上備份 2 次、還原到新資料夾 1 次（2.4 秒起來、從存檔接著跑、工單 / 事件 / 準備卡 / 歸檔 / API 金鑰都在）。找到 14 個問題另開 WMOM-20261210-02 ～ -15，高 2 個：-02 `/ws/realtime` 不用登入就連得上而且帶故障情境、-13 冷卻故障修好後冷卻水沒補回讓機組永遠再跳；CI 的 `pypdf` 7.x 先釘版本（-12）。詳見 `work-logs/2026-12/2026-12-10-full-functional-test.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: Claude
- **Source**: 劉老師 2026-12-10「進行一次完整功能性測試 長時間運轉測試 然後紀錄操作介面 流程步驟 做成示範DEMO影片 測試報告」。
- **Description**: 在 `main` @ `4127397` 上用正式部署的設定做一次完整的功能測試：自動化測試、API 功能測試（監控面、運維面，串成運維閉環）、操作介面（頁面走查、流程步驟、示範影片）、即時介面（WebSocket、Modbus、OPC UA）、長時間運轉（回填 8 天＋時間倍率 200，中途正常停止 / 強制關閉）、備份與還原；寫成測試報告，發現的問題開 issue、這次不修。
- **Depends on**: -

### WMOM-20261210-02 — `/ws/realtime` 不用登入就連得上，訊息裡帶著故障情境（盲測邊界）

- **Status**: done（2026-12-10，DEC-20261210-01。強制登入時 `/ws/realtime` 要登入的 token：連上之後第一則訊息 `{"type": "auth", "token": ...}`，或 `Authorization: Bearer` 標頭；沒有、無效、到期都送 `{"type": "error", "code": 4401}` 再以 4401 關閉，連線期間 token 到期也關。**沒有照下面寫的用查詢參數帶**：uvicorn 每接受一條 WebSocket 連線就把含查詢字串的路徑寫進 log，在實際的伺服器上確認過，登入的 token 會留在 log 裡。`activeFaults` 只給主管與管理員（`/ws/realtime` 每條連線依角色收、`GET /api/turbines`、`/api/turbines/{id}`、`/api/export/snapshot`），`GET /api/faults/active` 改成主管；不強制登入時照舊。程式：`modules/monitoring/server/realtime_access.py`（新）、`app.py`、三個 router；前端 `hooks/useRealtimeData.ts` 送 auth 訊息、4401 時和 REST 的 401 一樣導回登入（`authClient.handleUnauthorized`），重新登入後才再連；換了登入（登出、換人、別的分頁，`authClient.onAuthTokenChange`）馬上關掉舊的連線、用新的 token 重連，畫面上的 `activeFaults` 先拿掉，已經換掉的連線晚到的事件不管（審查找到：舊的連線會照舊用上一個人的權限、晚到的 4401 會清掉新的 token）；故障模擬頁的輪詢收到 403 當作沒有。測試：`test_realtime_access.py` 36 個（拿掉登入檢查、遮蔽、到期檢查三種變異都會失敗）、前端 21 個（六種前端變異都會失敗）；實際的 uvicorn（強制登入）16 項檢查通過（含：放在網址的 token 真的出現在 log）。部署文件的驗收清單加一條。帳號內其他看得到故障情境的地方另開 WMOM-20261210-16。詳見 `work-logs/2026-12/2026-12-10-fix-realtime-auth-and-coolant.md`）
- **Milestone**: EPIC-SF（對外驗證）
- **Priority**: high
- **Estimate**: 0.5 天
- **Owner**: -
- **Source**: WMOM-20261210-01 的完整功能測試（API 測試 WS-RT-02；人工用 python `websockets` 重現）。
- **Description**: 正式模式（`WMOM_AUTH_ENFORCE=true`、`WMOM_DEV_MODE=false`）下，不帶 token 或帶亂寫的 token 連 `ws://<主機>/ws/realtime` 都連得上，每 2 秒收到 14 台機組的完整即時資料（每台 91 個欄位）；同樣的資料走 REST（`GET /api/turbines`）是 401。訊息裡有 `activeFaults`：`scenario_id`、`name_zh`、`severity`、`phase`、`started_at`——同一個網路上的任何程式（包括受測的外部 RAG 助理）不用金鑰就讀得到故障原因與注入時間，盲測守則（故障根因只能進標準答案；盲測要開 `WMOM_AUTH_ENFORCE`）在這條路上沒有擋。程式：`modules/monitoring/server/app.py` 的 `websocket_realtime` 一進來就 `ws.accept()`。做法：強制登入時驗 token（照 `/ws/replay` 用查詢參數帶），前端 `hooks/useRealtimeData.ts` 的 `realtimeWsUrl` 帶上登入憑證；`activeFaults` 只給主管以上的角色；補測試（強制登入時沒有 token 被拒）。部署文件的驗收清單加一條。
- **Depends on**: -

### WMOM-20261210-03 — 帶 `farm_id` 的端點不檢查風場存不存在（500、可以在風場資料夾外面建資料庫檔）

- **Status**: done（2026-12-13，DEC-20261213-02。`shared/farm_registry_provider.resolve_farm_db_path` 先查登錄、沒有就 404（以前 `get_farm_db_path` 從不回 None，那一支走不到）；`FarmRegistry` 組路徑之前檢查 `farm_id` 是一層資料夾名稱，新的風場（建立、複製）只收 1–64 個文字（可以是中文）、數字、底線、連字號；審查之後再加：和已有的風場只差大小寫 → 409（Windows 與 macOS 的檔案系統不分大小寫，會共用一個 DB；在動任何檔案之前擋），Windows 的裝置名稱（CON、COM1…）→ 400；刪除之前登錄的怪 ID 時不碰資料夾；成本的 `dataset=farm:<id>` 也不讀 `farms/` 外面的 `cost_inputs.json`。測試：`tests/test_farm_id_must_be_registered.py` 61 個（用真的登錄與 router 重現 N-05 / N-06）、`modules/monitoring/tests/test_farm_id_conflict.py` 10 個，三個測試用的假登錄改成和真的一樣先查登錄。重跑 2026-12-10 的 API 測試：N-05 通過（不存在的 farm_id，16 個請求都是 404）、N-06 通過（farm_id=.. 等都是 404、沒有多出檔案）。詳見 `work-logs/2026-12/2026-12-13-fix-medium-issues.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: Claude
- **Source**: WMOM-20261210-01（API 測試 N-05 / N-06；人工重現）。
- **Description**: `FarmRegistry.get_farm_db_path`（`modules/monitoring/server/farm_registry.py`）一律回 `farms/<farm_id>/wind_farm.db`、從不回 None，`shared/farm_registry_provider.resolve_farm_db_path` 的 404 那一支走不到。結果：(1) 不存在的 `farm_id` 在 workflow（工單、庫存、領料單、倉庫、工作日誌、定檢排程的清單與單筆）、成本帳本、`POST /api/reporting/monthly` 共 16 個端點回 500（`sqlite3.OperationalError: unable to open database file`）；(2) `farm_id=..` 回 200，並在 `FARM_DATA_DIR` 底下（`farms/` 外面）建出 `wind_farm.db`、`-wal`、`-shm`——登入的任何角色都可以讓伺服器在已存在的資料夾建 / 開一個 `wind_farm.db`。做法：`resolve_farm_db_path` 先查登錄（`get_farm`），沒有就 404；`farm_id` 只收登錄過的 ID；補測試。
- **Depends on**: -

### WMOM-20261210-04 — 停用帳號之後，已經發出去的 token 還能用到過期（最長 12 小時）

- **Status**: done（2026-12-13，DEC-20261213-01。照第一個做法、不快取：token 帶登入版本 `ver`，停用、恢復、重設密碼時帳號的 `token_version` 在資料庫裡加一（`UserStore.update_account` 的 `end_sessions`，同一個 `UPDATE`——伺服器與 `tools/manage_users.py` 同時改也不會少加），之前發出的 token 全部失效、恢復帳號也不會回來；每次驗 token 都查帳號（`modules/auth/accounts.py`：不存在、停用、角色改了、版本對不上 → 401，帳號資料庫讀不到 → 503），`/ws/realtime` 連上時與連線期間每 15 秒查一次（4401 關閉）。舊的帳號資料庫開檔時補欄位、舊的 token 當版本 0，升級不用重新登入。部署文件 §6.1 補一段。測試：`modules/auth/tests/test_account_revocation.py` 24 個、`test_realtime_access.py` +11、`test_manage_users_cli.py` +2（伺服器開著時停用 / 重設密碼；兩個行程同時改）。重跑：T-01b 通過（停用後舊 token 立刻 401）。詳見 `work-logs/2026-12/2026-12-13-fix-medium-issues.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 2 小時
- **Owner**: Claude
- **Source**: WMOM-20261210-01（API 測試 T-01b；人工重現）。
- **Description**: `tools/manage_users.py deactivate`（或 admin 端點）之後重新登入是 401，但停用前拿到的 token 打 `/api/auth/me`、`/api/turbines`、`/api/workflow/work-orders` 仍然 200；token 有效 12 小時（`modules/auth/tokens.py`）。部署文件 §6 寫「帳號離開了就 `deactivate`」，沒有說舊的 token 還能用。兩個做法擇一：驗 token 時查帳號是否有效（每個請求多一次查詢，可以快取幾十秒），或在文件寫清楚並提供「換 `WMOM_JWT_SECRET` 讓所有人重新登入」的步驟。
- **Depends on**: -

### WMOM-20261210-05 — 正式模式的前端：工單頁用開發用的模擬身分，不是登入的帳號；幾處開發期的文案

- **Status**: done（2026-12-13，DEC-20261213-01。(1) 有人登入時「目前的使用者」就是登入的帳號，開發用的模擬身分與切換器只在沒有登入、伺服器也不要求登入時出現；(2) 派工與建立工單改成下拉選人（新的 `GET /api/auth/assignees`：在職的員工與組長，角色門檻和建立工單相同）；(3) 前端先問新的 `GET /api/auth/mode`，要求登入時登入之前只顯示登入頁（`components/AuthGate.tsx`）、不送其他 API，登入頁不再寫「過渡期」；(4) 完工後的提示改成「到本頁上方的「簽核」分頁通過或駁回」；(5) 職責分離的錯誤改成中文、說是哪一階；(6) 成本模型、報表、營運、故障模擬只列給主管與管理員（`utils/roleAccess.ts`），側欄的登入狀態顯示角色。審查之後再加：舊的請求晚回來的 401 不清掉剛登入的 token（`authFetch` 只認送出去的那個）、別的分頁登入 / 登出 / 換人時跟著換、重新整理時先用 `/api/auth/me` 驗存著的登入才掛 App（`AuthGate` 以帳號 id 當 key，換人時整個重掛）。測試：後端 `test_auth_mode_and_assignees.py` 23 個；前端 AuthGate 9、useCurrentUser 9、roleAccess 9、useAuth +11、authClient +2，派工對話框、建立工單、登入頁、切換器、工單頁的測試改寫。瀏覽器實測（正式模式、Playwright）23 項通過：登入前只送 /api/auth/mode、員工與組長的選單沒有只給主管的四頁、派工是下拉選單、重新整理先驗 /api/auth/me、停用的帳號重新整理直接回登入頁、別的分頁登入 / 登出跟著換、沒有 JavaScript 錯誤。詳見 `work-logs/2026-12/2026-12-13-fix-medium-issues.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: Claude
- **Source**: WMOM-20261210-01（操作介面測試與示範錄影）。
- **Description**: 正式模式（強制登入）下：(1) 側欄同時顯示「登入：陳工程師」與開發用的身分切換器「Alice Chen 員工」，工單管理頁寫「目前身份：Alice Chen（模擬登入）」；工作日誌用模擬身分的 ID 查（`GET /api/workflow/day-work-forms/by-date?...employee_id=00000000-…-00a1`），員工帳號得到 403。(2) 派工對話框要填技師的 UUID（預填的是模擬身分）。(3) 第一次開網頁的登入框標題是「連線階段已過期／請重新登入以繼續操作」，底下還寫「過渡期未強制登入，可先稍後再說…」（`components/LoginPage.tsx`）。(4) 完工後的提示「⏳ 等待簽核中。請至 /admin/workflow/approval 處理（WMOM-20 上線）」是開發期的備註（`components/workflow/WorkOrderDetailModal.tsx`）。(5) 同一個人連簽兩階時直接顯示 API 的英文錯誤（提到 `WMOM_DEV_MODE=true`）。(6) 員工帳號看得到全部 13 個選單（營運頁有友善的提示，成本模型是 403）；登入前前端就送 6 個 API 請求（都 401）。做法：正式模式下身分一律取登入的帳號、藏掉身分切換器；派工改成選人；改文案；選單依角色收起來。
- **Depends on**: -

### WMOM-20261210-06 — 設定類端點不檢查輸入：負的機組數讓即時模擬停掉、`time_step=0` 回 500、數值範圍沒有檢查

- **Status**: done（2026-12-13，DEC-20261213-02。新增 `server/input_checks.py`（收 dict 的端點 400）、Pydantic 模型加範圍與有限數字（422）：即時模擬設定的機組數 1–100、風況、電網、故障注入；profile 只收模型認得的名稱；批次與測試計畫先檢查再佔位子（`time_step=0` 不再 500）；`time-scale` 必填；機組規格依 `TurbineSpec` 的欄位、型別、「切入 < 額定 < 切出」，審查之後每個數字欄位都有上下限（時間常數 0 < x ≤ 1 天、延時 0 ≤ x ≤ 1 天、其他 |x| ≤ 1e6），接受的值在風場裡都跑得起來（測試逐欄位把上下限套進去跑）；大到轉不成 float 的整數回 400 / 422（以前 500）；不存在的機組一律 404（`DataBroker.knows_turbine`；重跑時發現疲勞警報時間軸也是，一併改）；`farm-trend` 不認得的 range 回 422；被擋下時什麼都不改。FastAPI 預設的 422 遇到 `NaN` / `Infinity` 會變成 500，伺服器登記的處理器把它們寫成字串。前端設定頁與故障注入頁顯示後端擋下的原因。測試：`test_input_checks.py` 160 個，突變 32/32 抓到。重跑：SIMCFG-01、SEC-04、SEC-05、SEC-06 通過。詳見 `work-logs/2026-12/2026-12-13-fix-medium-issues.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: Claude
- **Source**: WMOM-20261210-01（API 測試 SIMCFG-01 / SEC-04 / SEC-05 / SEC-06；`turbineCount=-1` 人工重現）。
- **Description**: (1) `POST /api/config/simulation {"turbineCount":-1}`（主管）回 500，即時模擬停掉（`/api/health` 的 `sourceActive:false`），要 `POST /api/source/select` 重選來源才恢復——`SimulationConfig.turbineCount` 沒有下限（`timeStep` 有）。(2) `POST /api/config/simulation/generate-bulk` 的 `time_step=0` 回 500（除以零），`duration_hours ≤ 0` 回 200、`scenario_id:null`。(3) 數值範圍沒有檢查都回 200：風速 −5 / 1e9、`turbine-spec` 的 `rated_power_kw=-1`、字串 `"x"`（之後模擬器記錄 `'>' not supported between 'str' and 'int'`）、新風場 `turbine_count=-3`、故障 `initialSeverity=9`；不認得的 `profile` 被接受；`time-scale {}` 把倍率重設成 1。(4) 不存在的機組：`/history`、`/export/history`、`faults/inject`、`faults/clear` 回 200，`/api/turbines/{id}`、`/trend`、`/control` 回 404。(5) `farm-trend?range=bogus` 默默退回 5 分鐘。做法：Pydantic 欄位加範圍、`turbine-spec` 依 `TurbineSpec` 的欄位型別檢查、不存在的機組一律 404、不認得的 `range` 回 422；補測試。
- **Depends on**: -

### WMOM-20261210-07 — `POST /api/farms/{id}/export` 每次都回 500

- **Status**: done（2026-12-13，DEC-20261213-02。**拿掉**這個端點、不是修好：要修好得同時處理分層儲存、情境讀值、帶故障情境的事件與整座風場的記憶體用量，而備份工具、歷史匯出、對外 API 已經涵蓋，前端也沒用。測試確認路由不在、舊路徑 404；API_GUIDE 改寫。重跑：FARM-05 改成確認端點已拿掉——通過；SEC-01（沒有 token 一律 401）因此不再有例外。詳見 `work-logs/2026-12/2026-12-13-fix-medium-issues.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 1 小時
- **Owner**: Claude
- **Source**: WMOM-20261210-01（API 測試 FARM-05；人工重現）。
- **Description**: `routers/farms.py` 的匯出呼叫 `storage.query_history(limit=500000)`，但 `query_history` 的 `turbine_id` 是必要參數（`TypeError: … missing 1 required positional argument: 'turbine_id'`）。沒有處理的例外還讓 uvicorn 關掉 keep-alive 連線，同一條連線的下一個請求會被重設。不存在的風場正確回 404。前端目前沒有呼叫這個端點。做法：逐台機組查、或拿掉這個端點（長期資料的匯出已經有備份工具與歷史匯出）；補測試。
- **Depends on**: -

### WMOM-20261210-08 — 產生情境之後，即時的歷史查詢與 CSV 匯出混進情境的讀值

- **Status**: done（2026-12-13，DEC-20261213-02。`Storage.query_history` 加 `exclude_scenario_sessions`（和事件同一個條件、在 SQL 裡，`limit` 算排除之後的筆數），`DataBroker.get_history` 不指定 session 時排除情境 session；沒有 session 的舊資料與實接 SCADA 的 session 照給，情境的讀值走 `/api/scenarios/{id}/turbines/{tid}/history`。測試：`test_live_history_excludes_scenarios.py` 9 個。重跑：SCN-ISO-01 通過（WT001 的歷史只有即時的 session）。詳見 `work-logs/2026-12/2026-12-13-fix-medium-issues.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: Claude
- **Source**: WMOM-20261210-01（API 測試 SCN-ISO-01；人工重現）。
- **Description**: `GET /api/turbines/{id}/history` 與 `/api/export/history`（歷史資料頁與「下載 CSV」用的端點）不排除情境 session 的列：測試伺服器的 WT001 回 2673 列，其中 720 列是兩個情境的（session 3、4），654 列的時間比風場時鐘還晚（情境的時間從產生當下往後排）。事件有隔開（`get_history_events` 排除情境 session），讀值沒有（`data_broker.get_history` → `storage.query_history`）。對外 API 與歸檔不受影響（走 `live_readings`）。做法：這兩個端點預設只給即時風場的讀值（和事件一致），要看情境的讀值走 `/api/scenarios/{id}/turbines/{tid}/history`；補測試。
- **Depends on**: -

### WMOM-20261210-09 — Modbus：公布的暫存器位址比實際多 1；切換資料來源之後不再更新

- **Status**: done（2026-12-13，DEC-20261213-03。(1) 暫存器改經 slave context 寫，公布的位址＝function code 3 讀得到的位址，從 0 起算（224＝`WTUR_TurSt`；從 1 起算的工具加 40001），寫進 API_GUIDE；(2) Modbus server 歸 `DataBroker` 管：換模擬器與 `broker.stop()` 一律先停舊的，只在即時模擬開（伺服器登記的 `modbus_factory`）；`start()` 等埠綁好才回來、綁不到回 False 並記原因（status 的 `running` / `error`），`stop()` 等埠放開；審查之後：監聽成功之後才公布、逾時放棄的那一次自己關掉埠（以前會留下一個在監聽的 server）；`/api/modbus/start` 也走 broker（不是即時模擬或綁不到埠 409）；批次產生情境時不寫暫存器。測試：`test_modbus_server.py` 26 個（真的 pymodbus client 和 REST 比）、`test_source_selection.py` 改寫，突變 22/22 抓到。重跑：MODBUS-01、-02、-03 通過（位址 224 讀到 `WTUR_TurSt`、切換來源後照常更新）。詳見 `work-logs/2026-12/2026-12-13-fix-medium-issues.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: Claude
- **Source**: WMOM-20261210-01（API 測試 MODBUS-01 / MODBUS-03；用 pymodbus 3.7.4 的 client 人工重現）。
- **Description**: (1) `/api/modbus/registers` 公布 `WTUR_TurSt` 在 224、`WROT_RotSpd` 228、`WTUR_TotPwrAt` 267，實際用 Modbus TCP 讀（function code 3）值在 223、227、266——`modbus_server.py` 用 `ModbusSequentialDataBlock(0, …)` 加 `setValues(addr)`，pymodbus 預設會位移一格。(2) 資料來源 `view`（或 `scenario`）→ `simulation` 之後暫存器的值不再變（REST 照樣更新），`/api/modbus/status` 仍回 `running:true`；log：`Failed to start server [Errno 98] … address already in use`——`app.py` 停掉 Modbus 再啟動時舊的 port 還沒放開，`_running` 在建構時就設成 true。做法：位址對齊（改資料區塊的起點或公布的位址，擇一並寫進 API 文件）、重啟前等舊的 server 關好、bind 失敗時狀態要是 false；補「用 Modbus client 實際讀值和 REST 比」的測試。
- **Depends on**: -

### WMOM-20261210-10 — 領料單：送簽被拒仍留下待簽的簽核鏈；接受不存在的料件

- **Status**: done（2026-12-17。(1) 送簽先確認領料單存在、現在可以送簽（在讀出來的那一份上走一次狀態機、不寫資料庫）才建簽核鏈；重複送簽 409、不存在 404 都不留鏈。兩個請求同時送簽、後到的在狀態轉換才被拒，或狀態轉換丟出其他例外時，重讀領料單：沒有進到等簽核就把剛建的鏈拿掉（`SignoffRepository.delete_chain`，連同各階與歷史），已經寫進去的留著。`delete_chain` 只刪沒有人簽過的鏈（有核准 / 退回的一階、或有 `decided_by` 就不刪），刪不掉只記 log、照樣回原本的錯誤。(2) 建單前檢查明細的料件在這座風場的料件主檔裡，不在回 422（`UnknownInventoryItem`，列出找不到的 ID），什麼都不建、不佔業務編號。審查建議「料件查詢加 `farm_id` 條件」試過、退回：一座風場一個 DB，既有測試的 fixture 在同一個 DB 用不同的 farm_id，加了 11 個測試失敗、也不增加保護。測試：`test_material_request_submit_and_items.py` 19 個（把修正逐一拿掉都會失敗）；實際伺服器：不存在的領料單送簽兩次 404、待簽清單沒有多；不存在的料件 422、沒建單；送簽三次 200 / 409 / 409、待簽剛好一筆。`work_order_router.finish` 在 `set_signoff_chain_id` 失敗時也會留鏈，是之前就有的、沒有改。詳見 `work-logs/2026-12/2026-12-17-answer-visibility-and-low-issues.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 2 小時
- **Owner**: -
- **Source**: WMOM-20261210-01（API 測試 W-06b / N-07；孤兒簽核鏈人工重現）。
- **Description**: (1) `POST /api/workflow/material-requests/{id}/submit-for-approval` 被拒（重複送簽 409、不存在的 ID 404）時簽核鏈已經建好：對不存在的領料單送簽兩次，員工層的待簽清單多 2 筆沒有主體的項目（`material_request_router.py` 先建鏈才做狀態轉換）。(2) 領料單明細的 `item_id` 不存在時回 201，建出 sku / name 都是 null 的領料單。做法：先檢查主體與狀態、通過才建鏈（或同一個交易裡失敗就回復）；建單時檢查料件存在；補測試。
- **Depends on**: -

### WMOM-20261210-11 — 全新的資料夾第一次開機時，程式目錄裡測試留下的空資料庫被搬成 `legacy` 風場

- **Status**: done（2026-12-17。遷移前先看舊資料庫的狀態（`FarmRegistry.legacy_db_state`：`data` / `empty` / `busy` / `unreadable`，唯讀開檔、不改檔）：除了一建立就有的技師名單（`technicians`）與 `sessions` 以外，任何表有一列就算有資料（`_LEGACY_NOT_FARM_DATA`，排除清單——原本只認三張表，審查指出太窄）；沒有資料、讀不出來的不遷移、檔留在原地，開機時分開說明；被別的程式鎖住（`busy`）時照舊當成要升級的舊資料遷移——略過的遷移之後不會再做，讀不到不能當成空的；`-wal` / `-shm` 跟著主檔一起搬，WAL 裡還沒合併的讀值也看得到、一起走。測試：`test_legacy_db_migration.py` 16 個（真的 `Storage` 建的空 DB、各種有資料的情況、只有 session 不算、不是 SQLite 的檔、鎖住的 DB、WAL 裡的讀值），突變 8/8 抓到；實際伺服器：全新的資料夾＋程式目錄裡的空 DB，啟用的是 `default_z72_2mw`、沒有 legacy 風場、log 寫不遷移。詳見 `work-logs/2026-12/2026-12-17-answer-visibility-and-low-issues.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 1 小時
- **Owner**: -
- **Source**: WMOM-20261210-01（操作介面測試的伺服器第一次開機碰到；WMOM-20261207-01 修的是「已經有風場時不遷移」，這是剩下的那一半）。
- **Description**: 沒設 `DB_PATH` 的 pytest 或工具會在 `modules/monitoring/` 建出 `wind_farm_data.db`。在全新的 `FARM_DATA_DIR`（登錄裡還沒有風場）第一次啟動時，`FarmRegistry.migrate_legacy_db` 把它搬成風場「既有資料（Legacy）」並設成啟用中的風場——新部署的電腦只要先跑過一次測試，第一次開機看到的就不是預設的 Z72 風場（機組規格是空的 `{}`）。做法：舊資料庫裡沒有任何讀值時不遷移（或只在它比某個大小大時才當成要升級的舊資料）；`test_legacy_db_migration.py` 加這個情況。
- **Depends on**: -

### WMOM-20261210-12 — `pypdf` 7.x 擷取的手冊文字不同，手冊索引與 QA 摘錄的核對測試失敗（暫時釘在 7 以下）

- **Status**: done（2026-12-17。差在 pypdf 6.x 把這本手冊的連字號擷取成字母「L」（time-outs → timeLouts、Z72-2000-MV → Z72L2000LMV），7.x 擷取的才是連字號——答案檔有 15 句摘錄（52 個要點）照 6.x 的錯字抄，文件編號也一直寫成 HEL0378LR03（手冊印的是 HE-0378-R03），而且答案檔有一份給學生。摘錄逐句改回連字號、文件編號改正、章節索引用 7.x 重建（只差一個標題：P-n curve），`refresh` 同步 kit 的副本；`shared/manual_pdf.py`：兩支工具從同一處讀手冊，pypdf 比 7 舊時講清楚原因；`requirements-dev.txt` 改 `pypdf>=7.0`。核對摘錄時各種連字號（含 U+2212 負號）統一成 `-`，只拿掉兩個字母之間的（換行斷字）——負號與數字範圍照樣比（審查指出原本全拿掉等於沒比）；只剩空白或符號的摘錄不算在那一頁。測試：`test_manual_qa.py` 12 個；評分與 starter kit 的測試 110 通過；`build_z72_manual_qa.py check` 0 個問題、`build_z72_manual_index.py --check` 一致。確認頁（https://claude.ai/artifact/12hdiMdTadnuAGZfa2cBh4）上那 15 句摘錄還是舊的寫法，沒有更新——內容沒變、只是字，老師確認時不影響。詳見 `work-logs/2026-12/2026-12-17-answer-visibility-and-low-issues.md`）
- **Milestone**: EPIC-SF（對外驗證）
- **Priority**: low
- **Estimate**: 2 小時
- **Owner**: -
- **Source**: WMOM-20261210-01 的 PR dofliu/windMindOM#281：CI 當天裝到 `pypdf` 7.3.1（`requirements-dev.txt` 只寫 `>=4.0`），`test_manual_qa.py` 的 `test_the_section_index_matches_the_manual`、`test_every_simulated_code_has_a_checked_answer` 失敗（52 個摘錄「不在那一頁」）；本機裝 7.3.1 重現、6.17.0 全過。和那個 PR 的內容無關，`main` 重跑也會紅。
- **Description**: 那個 PR 先把版本釘在 `pypdf>=4.0,<7`。要改用 7.x：比對 6.x / 7.x 擷取同一頁的文字差在哪裡（空白、連字、換行），決定核對時要不要正規化，或用 7.x 重建 `shared/data/z72_manual_sections.json`（`tools/build_z72_manual_index.py`）並確認 `tools/build_z72_manual_qa.py check` 的摘錄都還在那一頁；之後拿掉上限。
- **Depends on**: -

### WMOM-20261210-13 — 變頻器冷卻故障修好之後冷卻水沒有補回，機組每次重啟 5 秒就再跳 439 / 021，維修班無止境地開單

- **Status**: done（2026-12-10。故障從機組拿掉時——不論工單完工、`/api/faults/clear` 或情境開頭清故障——引擎在下一步的物理之前補回那個故障消耗掉、不會自己回來的狀態：`turbine_physics.REPAIR_RESTORES`（目前只有 `converter_cooling_fault` → 補冷卻水）、`TurbinePhysicsModel.restore_after_repair`，不抽亂數、不動其他狀態；上一步給機組的故障清單會跟著狀態存檔，續跑時也補得到。其他故障逐一檢查過（24 個情境各在嚴重度 1 跑 2 小時、拿掉故障再跑 1 小時，和同種子的健康機組比）：只有冷卻水位是累積的狀態，液壓洩漏、泵磨耗、樹脂、結垢每一步由故障重算，拿掉就回到正常。測試：`test_om_loop.py` 加「注入 → 跳機 → 工單完工 → 回到發電、15 分鐘沒有再跳」（修正前失敗）；`test_repair_restores.py` 31 個（會漏液的故障一定要列在 `REPAIR_RESTORES`、補水不動亂數、三條清除路徑、狀態存檔）。端到端（3 台、故障產生器只產生冷卻故障、維修班開著、4 個模擬天）：修正前 39 張工單、25 張什麼都沒修到、完工後再跳 36 次、冷卻水全見底；修正後 14 張、0、0。「完工後同一個碼馬上又跳時改提醒主管」沒有做：根因修掉後不再發生，要的話另開。詳見 `work-logs/2026-12/2026-12-10-fix-realtime-auth-and-coolant.md`）
- **Milestone**: EPIC-SF
- **Priority**: high
- **Estimate**: 0.5 天
- **Owner**: -
- **Source**: WMOM-20261210-01 的長時間運轉測試（故障產生器＋模擬維修班開著）。
- **Description**: 故障產生器在 WT012 產生 `converter_cooling_fault`（風場時鐘 2026-12-05 01:43）→ 422 / 432 警報 → 10:32 跳 021＋439。工單 WO-DEFAU-202612-037 在 12-06 12:45:10 完工、修掉這個故障（故障紀錄 `cleared_by` 是這張工單）；機組重新起動，**進入發電 5 秒後又跳 T1 439「Cooling water flow very low」（訊號值 0.05、設定值 0.75）＋021**，自動開下一張工單。之後每一次完工都一樣：到回填結束（12-10 14:38）又開了 11 張「沒有對應的故障，只做復位」的工單，WT012 停了 4 天（回填期間不計畫停機 124 小時，佔全場的三成），收支、可用率、成本帳本都跟著錯。長跑結束時（風場時鐘 2026-12-11 12:16）WT012 共 16 張工單（其他機組 5–9 張），完工後 2 分鐘內再跳 14 次（`harness/long_run/analyze.py` 的 `retrip_after_finish`），只有這一台出現迴圈（WT011 有 1 次完工後再跳，是警報碼不同的工單沒修到另一個故障、下一張修好，不是迴圈）。三天後的讀值：WT012 的 `WCOL_CoolantLvl` ≈ 0 %、`WCNV_IGCTWtrPres1` 0.08 bar（健康機組 100 %、3.28 bar）。原因：這個故障的物理是冷卻水洩漏（`turbine_physics` 的 `coolant_leak_lph += 12 × severity`），`WaterCoolingLoop.step` 把液位扣到見底，液位低於 70 % 時泵空蝕（`cavitation_factor` 最低 0.05）；故障修掉只停止洩漏，**沒有任何地方補水**——`CoolingSystem.refill_coolant()` / `WaterCoolingLoop.refill()` 寫好了但沒有人呼叫。流量留在額定的 5 %，`cooling_flow` 的規則（`producing_only`、延時）一發電就成立。狀態存檔會把液位存下來，重啟伺服器也出不來；`/api/faults/clear` 一樣。做法：工單修掉故障時把該故障消耗掉的物理狀態補回來（這個故障補冷卻水；同時檢查其他會留下累積狀態的故障——液壓洩漏、泵磨耗、樹脂、結垢——修好之後讀值會不會回到正常），補水不抽亂數；加測試：注入到跳機 → 經運維閉環完工 → 機組回到發電、之後 N 分鐘沒有 439。另外可以考慮：完工後同一個碼馬上又跳、而且這張工單什麼都沒修到時，不再自動開同樣的單，改成提醒主管（設計問題，先討論）。
- **Depends on**: -

### WMOM-20261210-14 — 回填中途重啟之後，回填狀態的說明寫「沒有回填」，實際上還在回填

- **Status**: done（2026-12-17。還原的存檔裡有還沒補完的回填時，補的期間 `note` 是「還原了存檔：接著回填（從 X 補到現在）」（`_backfill_resumed`），補完就不顯示；還原了存檔、沒有在回填、卻設了回填天數的情況照舊說明為什麼沒有回填。測試：`test_history_backfill.py` 加 3 個、既有的重啟測試加斷言，突變 4/4 抓到；實際伺服器：回填 0.12 天時 SIGTERM 與 SIGKILL 各一次，重開後 `active: true`、說明是「接著回填」、時鐘接著走；補完 `active: false`、`finished_at` 有值、說明是 null（11/11）。詳見 `work-logs/2026-12/2026-12-17-answer-visibility-and-low-issues.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 1 小時
- **Owner**: -
- **Source**: WMOM-20261210-01 的長時間運轉測試。
- **Description**: 回填進行中正常停止（或強制關閉）再開機，伺服器從存檔接著回填，`GET /api/operations/backfill` 回 `active: true`、`rate: 43.5`、`eta_s` 都對，但 `note` 是「還原了存檔：風場接著上次的狀態跑，沒有回填（要回填請選擇從頭開始）」——和狀態矛盾，營運頁的「歷史回填」卡會顯示這句話。回填結束後 `note` 仍是這句。做法：還原的存檔裡有進行中的回填時改成「還原了存檔：接著回填（從 X 補到現在）」，回填結束後不顯示；補測試。
- **Depends on**: -

### WMOM-20261210-15 — 伺服器記憶體在同一段運轉裡隨資料日緩慢上升，要確認會不會停在某個值

- **Status**: done（2026-12-17。**不是洩漏，是 glibc 留著沒還的空閒記憶體。**兩台不重啟的伺服器（3 台機組、回填 16 個資料日；A 預設的 malloc、B 設 `MALLOC_ARENA_MAX=2`）：熱資料滿之前（前 3–5 天）RSS 跟著 DB 從 263 升到 400 MB 上下，之後 A 423 → 466、B 398 → 468 MB，第 4 天起的斜率 A +5.2、B +6.9 MB / 天，後半段變慢（+1.9 / +3.3）。伺服器裡記的：Python 配置的區塊數（約 210 萬）與 glibc 用中的（91–93 MB）都持平；往上的是 glibc 留著的空閒（80–108 MB）、pyarrow 的 mimalloc 預留區（48–73 MB 起伏）與其他匿名映射；階梯出現在每天的保留期（歸檔一天的讀值是配置的峰值，`live_archive._write_day` 一次讀出 8640 列×每台）。最後手動 `malloc_trim(0)`：A 466 → 389、B 468 → 389 MB。`MALLOC_ARENA_MAX=2` 沒有幫助，不寫進部署範本。**修正**：`DataBroker.run_retention` 跑完保留期之後（在 `_retention_lock` 外）呼叫 `server/memory_release.release_free_memory()`（glibc 的 `malloc_trim(0)`；Windows、macOS、musl 不做），`test_memory_release.py` 6 個。**新舊對照**（各 3 台、回填 7 天、同時跑；A＝origin/main、B＝這個修正）：熱資料滿了之後（12-13 → 12-17）每個資料日的 RSS 中位數 A 394 → 396 → 400 → 438 → 438 MB、B 337 → 335 → 344 → 335 → 361 MB，差 56–105 MB；保留期進行中兩台的峰值一樣（400–420 MB），B 跑完就回到 330–340。**限制**：量的是 3 台機組；14 台、14 個資料日以上的 RSS 要在長期運轉的那台電腦上量（這個雲端容器閒置時會被回收，跑不了 8 小時；做法見 `docs/deploy/long_term_deployment.md` §10），Windows 的 heap 不同、沒量過。詳見 `work-logs/2026-12/2026-12-17-answer-visibility-and-low-issues.md` §7）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 0.5 天
- **Owner**: -
- **Source**: WMOM-20261210-01 的長時間運轉測試（`results/long_run/monitor.jsonl`，每 30 秒的 RSS）。
- **Description**: 長跑的第 3 段（48 → 120 模擬小時）與第 4 段（120 → 210 模擬小時）都沒有重啟，伺服器的 RSS 在開機後幾個模擬小時升到 700–750 MB，之後**呈階梯狀慢慢往上**：每天同一個時刻取樣，第 3 段 727 → 786 → 813 MB，第 4 段 749 → 769 → 837 → 840 MB——每個資料日 +3 到 +68 MB，平均約 35 MB。階梯大多出現在每個資料日的保留期執行時（每次 +10–25 MB；寫完日檔後回落約 20 MB）。最後一天只多 3 MB，可能快要停了，但這次每一段最長 90 個模擬小時，判斷不了。前兩次長跑（WMOM-20261126-01、WMOM-20261207-01）每段更短，看起來持平。時間倍率 1 的實際部署一天就是一個資料日，如果不會停，半年會多好幾 GB（DEC-20261207-01 的長期運轉）。做法：起一台不重啟的伺服器跑 14 個以上的資料日（回填即可，`WMOM_BACKFILL_DAYS`），每天同一個時刻記 RSS；會一直往上的話，用 tracemalloc 比較保留期執行前後的配置（先看 `live_archive` 的 pyarrow / pandas 與保留期的分批刪除），若是 glibc 的 arena 碎片，試 `MALLOC_ARENA_MAX` 或保留期之後 `malloc_trim`。
- **Depends on**: -

### WMOM-20261210-16 — 員工 / 組長的帳號在其他地方仍看得到故障情境（歷史事件、模擬器內部量）

- **Status**: done（2026-12-17，DEC-20261217-01——**政策照這裡的建議先做（比照 -02：答案只給主管與管理員），劉老師還沒確認**，要放寬改 `answer_access.FAULT_VIEW_ROLES` 與那幾個端點的 `require_role`。新增 `server/answer_access.py`：讀值 `hide_answers`（`activeFaults`、`scadaTags` 的 `MODEL_INTERNAL_TAGS`、四個損傷欄位）、存下來的讀值 / CSV / 趨勢 `visible_history_rows`、tag 清單 `visible_tags`、事件 `visible_events`（只給可觀測事件，先在 SQL 濾——`query_events(observable_only=True)`，`limit` 算給出去的；PLC 事件只留白名單欄位、停機原因只留 PLC 看得到的）、`control/status` 的 `shutdown_cause`；整個端點只給主管：疲勞警報時間軸、故障情境清單、測試計畫、`GET /api/config/grid` / `wind` / `wind/series` / `sessions`、`GET /api/operations/availability`（分類用到 `maintenance_lock`）、情境庫全部的 `GET`（含盲測版資料包）、`/api/source/select` 的 `scenario` / `view`；tag 字典對其他角色不列內部量。前端：情境庫進 `SUPERVISOR_ONLY_VIEWS`、來源頁的情境卡、機組詳情的累積損傷 / 剩餘壽命 / 疲勞警報時間軸、設定頁的風況 / 電網兩區（`canSeeAnswers`）。守門：`test_answer_access.py` 走整個 app 的每一個 `GET`（含 workflow、knowledge、auth）：任何登入者可讀的要列在 `REVIEWED_ANY_LOGIN_GETS`、沒有路由層依賴的列在 `REVIEWED_UNGATED_GETS`，其餘一定要有角色或 API 金鑰。兩個審查代理看過，沒有高的；中低的 6 項都處理了（見 work-log）。測試：`test_answer_access.py` 158 個；實際伺服器（強制登入）從 `/openapi.json` 爬 86 個 `GET`、每個角色各一輪：員工 / 組長 / 財務的回應裡沒有一個答案字或內部量、沒有 5xx，主管在 18 個端點看得到答案字、10 個看得到內部量；16 個只給主管的端點員工 403、主管 200；`/ws/realtime` 員工收不到 `activeFaults` 與內部 tag；準備卡員工照樣讀得到（68/68）。詳見 `work-logs/2026-12/2026-12-17-answer-visibility-and-low-issues.md`）
- **Milestone**: EPIC-SF（對外驗證）
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: -
- **Source**: WMOM-20261210-02 修的時候順手盤點（DEC-20261210-01 的「不做」）。
- **Description**: -02 之後 `activeFaults` 只給主管與管理員，但同樣的答案還有別的路給任何登入者：(1) `GET /api/turbines/{id}/history` 的 `events` 與 `GET /api/export/events` 回傳全部歷史事件，包括 `/api/faults/inject` 記的「Fault injected: <情境>」與清除故障的事件（沒有經過 `storage.is_observable_event`）；(2) 讀值的 `scadaTags`（`/ws/realtime`、`/api/turbines`、`/api/export/snapshot`）是完整的 SCADA dict，帶 `scenario_pack.MODEL_INTERNAL_TAGS`（疲勞損傷、剩餘壽命、不平衡力、齒面磨耗、電驛狀態、單齒缺陷嚴重度），有幾個會透露劣化程度；(3) 待盤點：`GET /api/faults/test-plans` 列出每個測試計畫用到的情境與機組（是範本、不是即時的狀態）、情境清單的設定。外部 RAG 助理只用 API 金鑰、碰不到這些（對外 API 照舊）；問題在仿真風場裡「現場工程師」這個角色看得到答案。做法：先定政策（建議比照 -02：答案只給主管與管理員），歷史事件對其他角色只給可觀測事件、`scadaTags` 拿掉內部量（機組詳情頁的疲勞 / 剩餘壽命是管理端功能，要一起決定給誰看），每條路補「員工看不到」的測試。
- **Depends on**: WMOM-20261210-02

### WMOM-20261217-01 — 任何登入者都能把即時模擬「從頭開始」（`POST /api/source/select` 的 `fresh=true`）

- **Status**: done（2026-12-17。強制登入時 `simulation`＋`fresh=true` 要主管（員工 / 組長 / 財務 403、來源不變）；接著上次的狀態跑仍是任何登入者。審查補一條：沒開存檔續跑（`WMOM_LIVE_RESUME`）時重選＝從頭開始，等於沒擋——即時模擬已經在跑時，非主管的重選直接回目前的狀態、不重建模擬器（注入的故障、時間倍率、模擬時鐘都留著）；主管與不強制登入時照舊重啟。前端沒有送 `fresh` 的地方，回填走 `/api/operations/backfill`（本來就是主管）。測試：`test_source_selection.py` 加 403 / 200、員工重選不重建、主管重選照舊、沒在跑時員工照樣可以起動（76 個）；實際伺服器：員工重選正在跑的模擬回 200、WT003 / WT005 注入的故障與時間倍率 20 都還在、log 沒有新的「Simulation source active」；主管重選照舊重啟。詳見 `work-logs/2026-12/2026-12-17-answer-visibility-and-low-issues.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 1 小時
- **Owner**: -
- **Source**: WMOM-20261210-16 盤點時看到（操作權限的問題、不是答案外洩，DEC-20261217-01 的「不在這裡做」）。
- **Description**: `POST /api/source/select` 的 `{"mode": "simulation", "fresh": true}` 任何登入者都能送：風場累積的狀態（鎖存的跳機、疲勞、結垢、進行中的回填）會被丟掉、`live_epoch` 也換，對外 API 的游標跟著重來。和切走實際資料一樣改成要主管（只在強制登入時）。
- **Depends on**: -

### WMOM-20261206-01 — 回答文字的評分：和人的判定對照（抽查校準）

- **Status**: open
- **Milestone**: EPIC-SF（對外驗證）
- **Priority**: medium
- **Estimate**: 0.5 天（不含老師對照的時間）
- **Owner**: -
- **Source**: WMOM-20261202-05 的第 (5) 點，拆出來——要有學生的回答才能做。
- **Description**: 有學生的 `event_answers.jsonl` 之後，用 `grade_event_answers.py --detail` 出逐份的判定，請劉老師抽 30 個以上的要點判定對照（學生的回答會有講錯、部分對的，基準回答沒有）。一致的比例明顯低於九成就改提示、升 `GRADER_VERSION`，再跑 `--self-check` 與基準（基準應該在兩成上下）。量到幾千份以上時再評估 Batches API。
- **Depends on**: 學生的回答；正式的要等 WMOM-20261129-02（手冊答案確認）

### WMOM-20261202-05 — 回答文字的評分：用真的 API 驗證、量費用、抽查校準

- **Status**: done（2026-12-06。(1) `--self-check 3` 12/12 通過；(2) 基準回答 26 份要點答對率 19.6 %〔依事件碼 20.8 %〕，`--detail` 抽看的判定合理，不用快取重評 237/239 個判定相同；(3) `fallbacks: "default"` 與結構化輸出可以一起用，沒有 400；(4) 26 份輸入 90,451、輸出約 20,500–20,900 token，一份平均輸入約 3,480、輸出約 800；照 `claude-opus-5-5` 每百萬 token 輸入 4 美元、輸出 20 美元算，一份約 0.03 美元、100 份不同的回答約 3 美元，補進 `event_questions_v1.md` §4.1；(5) 抽查校準要有學生的回答，拆到 **WMOM-20261206-01**；(6) Batches API 先不加〔一班差十幾美元，換來不即時、沒有 fallback〕。提示與 `GRADER_VERSION` 沒有改。紀錄 `work-logs/2026-12/2026-12-06-llm-grading-live.md`）
- **Milestone**: EPIC-SF（對外驗證）
- **Priority**: medium
- **Estimate**: 0.5 天（驗證與量費用）；抽查校準要等有學生的回答
- **Owner**: -
- **Source**: WMOM-20261202-04（DEC-20261202-05）：評分程式做好了，但開發的雲端環境拿不到 Anthropic 的 API 金鑰，沒有用真的 API 跑過。
- **Description**: 在有金鑰的環境（`ANTHROPIC_API_KEY`）跑 `examples/rag_starter_kit/grade_event_answers.py`：(1) `--self-check 3`（12 次呼叫）要全過；(2) 評範例資料包的基準回答（26 次呼叫），要點答對率應該在二十幾 %（子代理試跑是 23–25 %）、看 `--detail` 的判定合不合理；(3) 確認 API 接受 `fallbacks: "default"` 與結構化輸出一起用（回 400 時用 `--no-fallback` 分辨）；(4) 把報告印出的 token 數換算成每份的費用，補進 `docs/integration/event_questions_v1.md` §4.1 的「現況」；(5) 有學生的回答之後，請劉老師抽 30 個以上的判定對照，一致的比例明顯低於九成就改提示、升 `GRADER_VERSION`；(6) 評一整班時要不要加 Batches API（便宜一半、不即時、不能和 fallback 一起用）。指令在 `work-logs/2026-12/2026-12-02-llm-grading.md` §6。
- **Depends on**: WMOM-20261202-04（done）；(5) 要有學生的回答，正式的要等 WMOM-20261129-02（手冊答案確認）

### WMOM-20261202-04 — 事件題目：回答的文字用 LLM 自動評

- **Status**: done（2026-12-02，DEC-20261202-05。`examples/rag_starter_kit/grade_event_answers.py`：每一題採用的回答交給 Claude〔預設 `claude-opus-5-5`、effort medium、開 server-side fallback〕，每個答案要點判定 covered / partial / missing / wrong 並附回答的原文與說明；要點答對率＝（講到＋0.5×部分）÷要點數，講錯另外計數；相同的回答只評一次〔JSONL 快取，鍵含評分程式的版本與評分者〕；回答只放在使用者訊息的資料區塊、輸出用 JSON schema、依據要在回答裡、對評分者說的話標出來；評不出來的不算 0 分、不列入平均；一次最多 500 份、連續 5 份失敗就停、`--dry-run`、`--self-check`。答案檔格式 1.0 → 1.1。測試 27 個〔假的評分者與 client；另用真的 SDK、假的傳輸層核對請求〕。**沒有用真的 API 跑過**——開發環境拿不到金鑰；提示用 Claude 子代理試過 24 則〔檢查評分者 8 則全對、基準回答 8 份兩次平均 23–25 %〕。真的 API 的驗證、費用、抽查校準在 WMOM-20261202-05）
- **Milestone**: EPIC-SF（對外驗證）
- **Priority**: medium
- **Estimate**: 1.5 天
- **Owner**: Claude
- **Source**: 劉老師 2026-12-02（DEC-20261202-03）：手冊 QA 答案檔給學生、回答的文字要用 LLM 自動評。2026-12-02：「LLM 評分用 Claude 就好」。
- **Description**: `score_events.py` 目前只自動評「找到的頁」，回答的文字出對照表（`--sheet`）給人評。答案檔給了學生之後頁碼可以照抄，正式評分要看回答的文字：每個事件碼的每一種回答，讓 LLM 逐個答案要點判斷——答到、部分答到、沒答到、答錯（和手冊矛盾）——附理由；彙整成每題的要點答對率、必要三類（意思 / 處置 / 復位）是否都答到、答錯的數目，依事件碼與整體平均。要定：用哪個模型與金鑰怎麼給、同樣的回答只評一次（依回答文字去重，結果存檔可重用）、受測端的文字是不可信輸入（不能讓它改變評分的指示）、輸出格式要能機器讀、評不出來（模型拒答 / 格式壞掉）的處理、費用估計。評分程式本體仍只用標準函式庫，LLM 評分做成另外一支。
- **Depends on**: WMOM-20261129-03（done）；WMOM-20261129-02（答案確認後再跑正式的）

### WMOM-20261202-01 — 非 Z72 的機型參數組在風場裡跑不起來：電網跟著機型的額定電壓與頻率；存下機型名稱

- **Status**: done（2026-12-02。原因有兩個、疊在一起：(a) 風場的電網模型固定 60 Hz / 3500 V——新增 `WindFarmSimulator.apply_turbine_spec`〔套每台機組的規格＋`GridEnvironmentModel.set_nominal`〕，broker 與設定 API 三處改走它，切換風場時規格在起跑前套上；機組裡以伏特寫死的量乘 `_volt_scale()`。(b) 修好電壓後另外三組仍然停機：`update_spec` 沒有跟著換電氣模型的視在功率上限〔還是 Z72 的 2.3 MVA〕，3 MW 以上的機型變頻器過熱、跳 420 → 437＋021——`update_spec` 補上電氣、頻譜振動的齒輪比、疲勞的額定功率與轉子直徑〔只改數值、不重建、不動亂數〕。驗證：四組參數在風場引擎各跑 2 小時〔固定 12 m/s 與自動風況〕都在發電、沒有 PLC 事件、電壓在額定的 ±1.1% 內；**Z72 的輸出逐位元不變**〔Live 1 s、批次 5 s、電網 profile、風場事件、重套規格五種情況的雜湊前後相同〕。Code review 後補：建模擬器的每一條路〔改機組數量、重選模擬來源、OPC 退回模擬〕都讀這座風場存的規格〔`_active_farm_spec`〕，不再悄悄建回 Z72；即時模擬在跑時換規格改由 Live 迴圈在下一步的開頭套〔機組與電網同一步換〕；疲勞模型補輪轂高度。機型名稱不另存，由存的參數比對回來〔`preset_name_of`，不看 PLC 設定值〕；session 記實際的機型；`GET /api/config/grid` 多 `nominal_frequency_hz` / `nominal_voltage_v`；前端自訂電網的預設值由寫死的 50 Hz / 690 V 改成這座風場的額定值〔在 Z72 風場直接按套用會全場欠壓跳機〕。`FarmConfig.grid_profile` 仍然有存、沒有套用，留到機型設定檔的階段 1。詳見 `work-logs/2026-12/2026-12-02-presets-in-farm.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: Claude
- **Source**: WMOM-20261129-04 的盤點（DEC-20261202-02，機型設定檔的階段 0）。
- **Description**: (1) `GridEnvironmentModel` 固定 60 Hz / 3500 V（`simulator/grid_model.py`，`engine.py` 建立時只給種子），每一步把這個電壓 / 頻率當成每台機組的電網參考；額定 690 V 的三組機型參數（`vestas_v90_3mw`、`sg_8mw`、`goldwind_2.5mw`）一併網就被判成過電壓，跳 475＋021——實際跑一小時 12 m/s：Z72 三台發電，其他三組全部停在停機狀態、鎖著 21 與 475。前端的建立風場畫面（`FarmSelector.tsx`）有這幾個選項。`test_plc_integration.py` 的機型測試只呼叫單台的 `model.step`、不經過風場的電網，所以沒抓到。做法：風場的電網以機型的額定電壓 / 頻率為基準（或以標么值傳給機組）；風場事件的電壓驟降 / 頻率偏移也要跟著。**Z72 的輸出要逐位元不變**（電網模型的亂數抽樣次數不可變）。補一個經過風場引擎的機型測試。`FarmConfig.grid_profile` 有存、沒有套用，一併決定留不留。(2) 建風場時機型參數組的名稱沒有存下來（只存展開的參數）；即時模擬的 session 一律記成「Z72-2000-MV、2000 kW」（`data_broker.py`）；`PUT /api/config/turbine-spec` 的說明列了不存在的 `z72_5mw`。存下機型名稱（之後的 `turbine_type`）、session 記實際的機型。
- **Depends on**: -

### WMOM-20261202-02 — 直驅的 Z72 輸出齒輪箱的 tag（資料包、OPC UA、前端）

- **Status**: done（2026-12-06，DEC-20261206-01。Z72 是直驅、沒有齒輪箱：資料包 / 回放 / OPC UA / 對外 API 的 8 個齒輪箱欄位留著（刪欄位要升合約主版本），tag 字典的 `note` 與 OPC UA 節點的說明註明不帶資訊、下一個主版本拿掉；前端機組詳情頁在直驅機型不顯示齒輪箱的健康分數、齒輪嚙合頻帶、GMF 與邊帶〔`useHasGearbox` 讀 `/api/config/turbine-spec` 的 `gear_ratio`〕。盤點時多找到 4 個齒輪的欄位（GMF、邊帶一階 / 二階 / 能量比），一共 8 個，列在 `scenario_pack.GEARBOX_TAGS`；故障情境的 `key_signals` 不能選它們、註冊表新增名稱像齒輪箱的 tag 要加進去〔測試會擋〕。`CONTRACT_VERSION` 不變。沒有動：`storage` / `models` 的 `gearbox_temp`〔舊的管理端 API〕，留到機型設定檔一起整理。紀錄 `work-logs/2026-12/2026-12-06-gearbox-tags.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 0.5 天（決定之後）
- **Owner**: -
- **Source**: WMOM-20261129-04 的盤點。
- **Description**: Z72 沒有齒輪箱，但 `WDRV_GbxOilTmp`（讀值等於氣溫）、`WVIB_BandGearX/Y`、`WVIB_AlarmGear`（讀值 0）在資料包的欄位與 OPC UA 裡，標成合成 tag；`WDRV_GbxToothWear` 已在 `MODEL_INTERNAL_TAGS`。前端的「齒輪箱」健康分數讀的是發電機定子溫度，還有齒輪診斷的區塊；`storage` / `models` 有 `gearbox_temp` 欄位（填機艙溫度）。要決定：從資料包與 OPC UA 拿掉這幾個 tag（刪欄位＝合約升主版本、範例資料包重建），或留著並在 tag 字典註明「這個機型沒有齒輪箱」；前端的齒輪箱分數與區塊在直驅機型隱藏。
- **Depends on**: -

### WMOM-20261202-03 — 機型設定檔 階段 1：Z72 整理成第一個設定檔（行為不變）

- **Status**: open（等確定要做第二個機型才開始，DEC-20261202-02 第 7 點）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 1.5–2 週
- **Owner**: -
- **Source**: DEC-20261202-02，設計見 `docs/architecture/turbine-type-profile.md` §4、§6。
- **Description**: 風場設定加 `turbine_type`；`shared/turbine_types/z72/` 放警報目錄、tag 註冊表、設定值、保護規則表、故障情境、準備卡的對應、巡檢清單、修復等級、詞彙、手冊索引與 QA；各模組改成跟風場拿機型物件，不再在載入時讀寫死的路徑與常數。分兩步：先搬資料檔與載入方式，再把規則表與故障情境搬成資料。**行為不變**：健康機組的輸出逐位元相同、既有測試全過、範例資料包不必重建。
- **Depends on**: WMOM-20261202-01；劉老師決定下一個機型與等級

### WMOM-20261129-04 — 機型設定檔：換手冊 / 機型時要整層換的東西

- **Status**: done（2026-12-02，DEC-20261202-02〔proposed，待劉老師決定等級、下一個機型、階段 0〕：設計文件 `docs/architecture/turbine-type-profile.md`——風場分三層〔風場層不動、物理層多數靠參數換、機型知識層整層換〕；盤點 Z72 專屬的東西在哪裡、是資料還是程式〔72 條 PLC 規則 / 49 個碼、58 個設定值、121 個 tag、24 個故障情境、34 處故障物理的分支、49 筆準備卡對應、11 項巡檢清單〕；一座風場一個機型、設定檔＝一個目錄的資料檔加一個機型的 Python 模組、以保護規則表為中心、故障拆成機制與機型的對應；三個等級與工作量；分階段，階段 1 等確定第二個機型；新機型要準備的材料。盤點時發現非 Z72 的機型參數組在風場裡跑不起來 → WMOM-20261202-01；直驅輸出齒輪箱的 tag → -02；階段 1 → -03。詳見 `work-logs/2026-12/2026-12-02-turbine-type-profile.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 設計 1 天；每個機型約 1.5–2 週（有手冊、警報表、tag 表時）
- **Owner**: Claude
- **Source**: 2026-11-29 劉老師問：用其他手冊（V80、V47、E-40、H127…）時整個風場的運轉模型是不是都要變動。
- **Description**: 物理層大致靠 `TurbineSpec` 參數換（已有 V90、SG 8 MW、金風 2.5 MW 的參數組）；機型專屬層要整層換：警報目錄、PLC 保護規則與設定值、SCADA tag 清單、故障情境的預期碼、準備卡的訊號對應、巡檢清單、修復等級。把這一層整理成「機型設定檔」，Z72 是第一個，一座風場一個機型。先寫設計（DEC），等拿到其他機型的手冊與警報表再做。
- **Depends on**: -

### WMOM-20261129-01 — 工單的時間用風場時鐘

- **Status**: done（2026-12-02，DEC-20261202-04：工單的建立 / 派工 / 開工 / 完工 / 結案時間、事件紀錄、進度備註、業務編號的年月一律用風場時鐘，不分誰開的單、只記一個時間；`modules/workflow/clock.py`〔伺服器登記時鐘的來源，workflow 不 import monitoring；一次操作的時間戳釘在同一個時刻〕；`DataBroker.farm_clock`〔即時模擬在跑＝模擬時鐘、仿真風場但沒在跑＝最後一筆 Live 讀值的時間、真實 SCADA 或沒有資料＝實際時間〕；**時間不往回**——新工單的建立時間不早於這座風場最後一張工單〔對外 API 的工單游標依建立時間翻頁〕、每次轉換不早於上一次；對外 API 文件 §3.9 / §5 改寫、記成 1.2 的修訂，端點、欄位、游標格式沒變；改之前開的工單仍是當時的實際時間。`crew.py` / `inspection_plan.py` / 準備卡的「以前的工單」不必改〔它們本來就用風場時鐘，現在工單的時間對得上了〕。領料單、庫存、簽核步驟仍是實際時間，當日工作表照實際的日期。Code review 後補：準備卡 `notes` 與對外 API 端點說明裡「工單的時間是實際時間」的舊文字、準備卡「以前的工單」在建立時間相同時以工單編號分先後、`(farm_id, created_at, business_key)` 索引。詳見 `work-logs/2026-12/2026-12-02-work-order-farm-clock.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 1 天
- **Owner**: Claude
- **Source**: WMOM-20261126-02（DEC-20261129-02）。歷史回填與時間倍率讓風場時鐘和實際時間不同，工單的建立 / 開工 / 完工時間（workflow 的 `created_at`、`started_at`、`finished_at`、業務編號的年月）仍是實際時間：回填期間開的工單都標在回填的那幾個小時，和事件、準備卡的風場時鐘對不上；對外 API 的工單游標依 `created_at`。
- **Description**: 即時模擬開的工單（運維閉環、維修班、自動定檢）用風場時鐘記時間；人在畫面上開的單照實際時間——或一律記兩個時間。要決定：對外 API 給哪一個、業務編號的年月、工單游標、`crew.py` 與 `inspection_plan.py` 現在的換算、準備卡「以前的工單」的篩選（`briefing.py` 依 `created_at`）。
- **Depends on**: WMOM-20261126-02（done）

### WMOM-20261127-09 — 故障出勤卡認得只有 10 分鐘資料的情況

- **Status**: done（2026-11-29，DEC-20261129-01：卡片的 `signals` 加 `data_resolution_s`〔視窗與基準那段的讀值一起量、相鄰兩筆時間差的中位數，不到 3 個間隔為 null〕；`stale_data`＝最後一筆比截止點早超過一個取樣間隔＋5 分鐘〔`briefing.stale_after`〕；取樣間隔 ≥ 60 秒標 `coarse_data`、`notes` 多一句說明、不算降級；兩種卡共用〔`_reading_flags`〕，卡片 1.4；`external_api_v1.md` §3.10、前端跟著改；重播只有 10 分鐘統計時 `stale_data` 10 → 0、`coarse_data` 27/29〔另 2 張在資料包開始不久就跳機、統計不到 4 筆，量不出取樣間隔〕、標示資料有問題 76% → 59%，其他資料條件不變。詳見 `work-logs/2026-11/2026-11-29-ten-minute-cards.md`）
- **Milestone**: EPIC-SF（出發前準備卡）
- **Priority**: low
- **Estimate**: 半天
- **Owner**: -
- **Source**: WMOM-20261127-08 的發現：只有 10 分鐘統計時，重點訊號被標出的比例和原始資料差不多（71% vs 65%），但 76% 的卡標了資料有問題——新鮮度規則（最後一筆離截止點超過 5 分鐘就算過期）是照 10 秒資料定的。
- **Description**: 卡片知道資料的取樣間隔（`data_resolution_s`），新鮮度門檻照它放寬（例：一個統計窗＋5 分鐘），卡上標明「只有 10 分鐘資料」；加欄位升 `CARD_VERSION`、更新 `external_api_v1.md` §3.10 與前端；重播報告重跑。
- **Depends on**: WMOM-20261127-08（done）

### WMOM-20261127-07 — 仿真風場收支的後續：RUL 回饋與修復等級表確認

- **Status**: done（2026-11-27，DEC-20261127-09：(1) 工單換掉的零件〔`part_of`：真故障換元件、感測器故障只換感測器〕耗損從換新起算，`FaultGenerator.record_replacement`；本風場由工單修好、產生器產生的故障以可信度加權回饋 K13 故障率〔`modules/cost/services/failure_rates.py`，先驗 14 機組年〕，`GET /api/operations/failure-rates`、`POST /api/cost/monte-carlo/empirical`，營運頁加故障率回饋表；(2) 陸域成本、修復等級、K13 元件對應〔新增 `k13_components`〕共 60 列整理成確認頁 https://claude.ai/artifact/MxC1AaPVnhaCoJrj3GvSup ，劉老師 2026-11-27 全部同意，設定檔的值不變、說明改成已確認。詳見 `work-logs/2026-11/2026-11-27-rul-feedback.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 1 天
- **Owner**: Claude
- **Source**: 從 WMOM-20261127-02 拆出（第 2、3 點）。
- **Description**: (1) 料件更換對 RUL 與蒙地卡羅參數（`freq_min/ml/max`）的回饋；(2) 修復等級對應表（`modules/cost/data/z72_repair_classes.json`）與陸域成本假設值（`modules/cost/data/z72_onshore_costs.json`：人數比例、年薪、設備年費、吊車費）請劉老師看過。
- **Depends on**: WMOM-20261127-02（done）
- **Reference**: DEC-20261127-02、DEC-20261127-08

### WMOM-20261127-02 — 仿真風場收支的後續：設備與固定成本、RUL 回饋、修復等級表確認

- **Status**: done（2026-11-27，第 1 點，DEC-20261127-08：技師年薪＋設備年費依運轉天數攤、工單工時不另算、大件修復記吊車動員；陸域假設值在 `modules/cost/data/z72_onshore_costs.json`；收支端點、月報、營運頁都改了。第 2、3 點另開 WMOM-20261127-07）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 2 天
- **Owner**: -
- **Source**: 從 WMOM-20261127-01 拆出（DEC-20261127-02 沒做的部分）。
- **Description**: (1) 設備 / 吊車與固定成本：K13 的設備是離岸船機、以年費計；陸域 Z72 大件更換（主軸承、定子）要吊車，要定每次動員的費用與固定成本（人員年薪、設備租賃）怎麼攤到每天；(2) 料件更換對 RUL 與蒙地卡羅參數（`freq_min/ml/max`）的回饋；(3) 修復等級對應表（`modules/cost/data/z72_repair_classes.json`）請劉老師看過。
- **Depends on**: WMOM-20260504-11（done）
- **Reference**: DEC-20261127-02

### WMOM-20261127-03 — 仿真風場依風場時鐘定期開定檢工單

- **Status**: done（2026-11-27，DEC-20261127-05：`server/inspection_plan.py`；每台機組一個 workflow 定檢排程〔`created_by=PLAN_ACTOR`〕，預設 182 天、第一次到期全場錯開；運維閉環依風場時鐘每 15 分鐘看一次；已有未結案的定檢 / 預防保養工單就算那張；人工排程器跳過〔`automated_schedule_owner`〕；設定 `inspection_plan` 存在風場 DB、`GET/PUT /api/operations/inspection-plan`、`WMOM_INSPECTION_PLAN`；營運頁「自動運轉」加一張卡；`test_inspection_plan.py` 20 項（含 code review 後 4 項））
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: -
- **Source**: WMOM-20261126-05（DEC-20261127-04）。
- **Description**: 定檢排程（`inspection_schedules`）到期才開工單，但只有人呼叫 `POST /api/workflow/inspection-schedules/run-scheduler` 時才跑，而且看實際時間。仿真風場自己運轉時不會有定檢，潛伏的故障（DEC-20261127-01）也就不會被巡檢發現、修掉。做法：運維閉環依風場時鐘定期跑排程（`run_inspection_scheduler(as_of=風場時鐘)`），預設關、存在風場設定；模擬維修班照樣接手。要決定：預設的排程（例：每台機組每半年一次，錯開）、批次期間不跑、重啟後不重複開。
- **Depends on**: WMOM-20261126-05（done）

### WMOM-20261127-06 — 例行巡檢卡的葉片項：1P 振動要和自己的基準比

- **Status**: done（2026-11-29，DEC-20261129-03，卡片 1.5：葉片項看 `WVIB_Band1pX/Y`，不和同場比——每筆發電中、轉速 ≥ 14 rpm 的讀值除以轉速²，6 小時與最後 1 小時都比自己 7 天前那段高 15% 以上才算偏高〔只看偏高〕；用歷史回填產生 8.5 天的資料〔8 台、第 7.5 天注入結冰 0.3 / 0.15、變槳不平衡 0.25〕驗證：健康 0/160 個機組小時、故障 57/57；真的做卡片健康 50 張葉片項 0 張標注意、故障 18/18。詳見 `work-logs/2026-11/2026-11-29-blade-1p-own-baseline.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 1 天＋一次 8 天以上的長跑（驗證用）
- **Owner**: -
- **Source**: 2026-11-27 劉老師「照你的建議做葉片的 1P 振動」。試算後照現在「和同場比」的做法沒有效果，沒有加（`work-logs/2026-11/2026-11-27-blade-1p-trial.md`）。
- **Description**: 檢查清單的「葉片」那一項沒有任何量測。試算 1P 振動頻帶（`WVIB_Band1pX/Y`）：(1) 各台機組的葉輪本來就有 ±25% 的固有不平衡（模擬器的 `_imbalance_1p`），健康機組彼此的 1P 就差很多；(2) 1P 約和轉速平方成正比，結冰讓葉輪轉慢（嚴重度 0.45：16.9 vs 同場 21–22 rpm），轉速掉的部分抵掉故障多出來的 1P——直接比反而偏低；按轉速平方扣掉之後也只有約 +2.5σ；(3) 再嚴重一點就跳 236（塔架加速度）。變槳不平衡（嚴重度 0.25，沒有警報）也只多 8%。結冰最明顯的是機艙振動，已經在「主軸承與振動」那一項（236 也歸那一項，評分算抓到）。兩份長跑資料上加 1P 不會造成誤報，但也抓不到東西，所以沒有加。可行的做法：1P ÷ 轉速²，和**這台機組自己一週前**比（固有不平衡會抵掉）——卡片已經有 7 天前的基準窗（`baseline_window`），但現有的長跑只有 2–3 天，要先跑一次 8 天以上（含注入結冰 / 變槳不平衡）才能驗證。
- **Depends on**: WMOM-20261127-04（done）
- **Reference**: DEC-20261127-06、DEC-20261127-07

### WMOM-20261127-05 — 例行巡檢卡看不到偏航失準：要不要加「發電量 vs 風速」的證據

- **Status**: done（2026-11-27，劉老師「照你的建議做第 5 點」；DEC-20261127-07：試算後功率曲線在卡片的時間窗裡分不出來〔健康機組彼此差 ±5–10%〕，改用 3P 振動頻帶——清單的「機艙頂氣象感測器」改名「…與對風」、加 `WVIB_Band3pX/Y`，看風速扣運轉點；48 小時長跑的 WT006 從第 9 排到第 1，有故障 5/5、沒有故障 0/9 誤報；72 小時長跑沒有故障 0/52 誤報）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 1 天
- **Owner**: -
- **Source**: WMOM-20261127-04 的第 5 點（DEC-20261127-06）。
- **Description**: 沒有警報的靜態偏航失準（兩支風向標一起偏，控制器把讀值對到 0）在巡檢卡上看不到：徵兆是發電量比同風速的機組低（cos² 損失），清單沒有這類證據。可以在清單加一項「發電量 vs 風速」（功率曲線偏差，同場的同風速比較），或把它併進偏航那一項。要先決定：門檻（偏多少才算）、風速計本身有問題時怎麼辦（功率曲線會一起偏）、會不會和尾流混在一起。
- **Depends on**: WMOM-20261127-04（done）
- **Reference**: DEC-20261127-06

### WMOM-20261127-04 — 例行巡檢卡的誤報：運轉點、偏航死區、已修好的事件、no_evidence 旗標、偏航失準

- **Status**: done（2026-11-27，1–4 點，DEC-20261127-06：卡片 1.3——平均只算發電中、扣掉運轉點再比〔Theil–Sen，轉速 / 變槳 / 振動看風速、風速計看功率的立方根、其餘看功率〕、兩種比法與兩段時間都偏同一邊才算、偏航死區 ±15°、已處理的事件不算分、等簽核的工單不算、`no_evidence` 改成沒有算分的證據；只改巡檢卡。兩份長跑資料重做：誤報 6/9 → 0/9、30/52 → 0/52，找到 4/5 → 4/5、31/32 → 30/32。第 5 點另開 WMOM-20261127-05）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 1 天（不含第 5 點）
- **Owner**: -
- **Source**: 2026-11-27 完整測試檢查（48 模擬小時長跑，`work-logs/2026-11/2026-11-27-full-check.md`）。沒有故障的 9 張例行巡檢卡有 6 張標了注意。
- **Description**:
  1. **沒有扣掉風況差異**：量測直接和同場發電中的機組比。上風處的 WT002（風速 7.35 vs 全場中位數 6.34 m/s）轉速、發電機、變頻器、變壓器溫度整排偏高，7 項標注意；WT008 轉速偏高、WT014 最後一小時偏冷也是。改成和運轉點相近的機組比，或先扣掉風速 / 功率的影響。
  2. **風向標對準沒有考慮偏航死區**：健康機組發電時對準的小時平均本來就在 ±10° 內飄好幾小時；WT007 6 小時平均 −7.2° 被標偏低。
  3. **已修好的故障留下的事件**：30 天內已結案、同一個碼的故障維修工單之前的事件還算證據（WT005、WT012）。工單是看得到的，可以不算。
  4. **`no_evidence` 旗標其實是「順序沒變」**：有證據的項目剛好排第一時卡上同時有注意與 `no_evidence`（WT005、WT012）。改成真的沒有證據才標，順序沒變另給旗標或不給。
  5. **看不到偏航失準**：靜態偏航失準沒有警報，徵兆是發電量比同風速的機組低；清單沒有這類證據（要不要加「功率曲線」證據請劉老師決定）。
- **Depends on**: WMOM-20261126-05（done）
- **Reference**: DEC-20261127-04

### WMOM-20261126-08 — 1 分鐘 / 10 分鐘彙整表依實際時間、時段重複彙整

- **Status**: done（2026-12-03，DEC-20261203-01。沒有拿掉：`Storage.run_downsampling(clock)` 改成依資料時鐘、只彙整已收齊的時段、只收 Live〔情境 session 不進〕、`(turbine_id, timestamp)` 唯一並以 upsert 覆寫、每次從上次最後一個時段重算；10 分鐘列由 1 分鐘列依樣本數加權；沒有唯一索引的舊表開檔時整張重建；1 分鐘彙整的 90 天保留期看資料時鐘；maintenance 每分鐘彙整一次、產生情境之後不再彙整。14 台 3 天的資料第一次彙整約 1 秒、之後每次約 0.02 秒。它現在有讀者了：風場趨勢的長時間範圍〔WMOM-20261203-01〕）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 半天
- **Owner**: Claude
- **Source**: WMOM-20261126-01 長跑。
- **Description**: `storage.run_downsampling` 用實際時間（`utc_now()`）決定彙整到哪裡，增量條件是「時間大於已彙整的最大時間」。長跑結果：1 分鐘彙整 448 個時段有 84 個不只一列（樣本數 5 ＋ 1，時段沒收齊就先彙整、之後再彙整一次），10 分鐘彙整 56 個時段全部不只一列；模擬時鐘跑在實際時間前面時，第一次重啟後兩張表就不再更新。企劃 v0.1 記的「十分鐘彙整重疊計數」就是這個。改成依資料時鐘（同保留期，DEC-20261126-03）、只彙整已收齊的時段、以時段為鍵 upsert。目前沒有任何功能讀這兩張表（對外 API 的 10 分鐘統計從原始讀值算），也可以考慮拿掉。
- **Depends on**: -
- **Reference**: DEC-20261126-03

### WMOM-20261126-09 — 潛伏故障：嚴重度到頂卻不報警，佔著機組的名額、永遠修不掉

- **Status**: done（2026-11-27；劉老師選 (d)：潛伏的故障不佔名額，DEC-20261127-01。(b) 例行巡檢發現並修掉，併進 WMOM-20261126-05）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 1 天（看選哪個做法）
- **Owner**: -
- **Source**: WMOM-20261126-01 長跑。
- **Description**: 長跑產生的 15 個故障裡 5 個嚴重度早就到頂、訊號卻沒越過警報門檻：WT004 機艙散熱（機艙溫度 40.5 °C，門檻 45）、三台變壓器過熱（最高 64–68 °C，門檻 80）等。11 月、平均風速 8 m/s 下到不了門檻。沒有警報就沒有工單、永遠修不掉，而且佔著那台機組的故障名額（每台同時一個），那台之後不再產生故障。做法要劉老師決定：(a) 產生器只挑在目前條件下到得了門檻的情境；(b) 例行巡檢（WMOM-20261126-05）能發現並修掉；(c) 潛伏超過一段時間自己消失（不記成修好）；(d) 潛伏的不佔名額。
- **Depends on**: -
- **Reference**: DEC-20261126-08

### WMOM-20261126-10 — 持續的警報不開工單

- **Status**: done（2026-12-02，DEC-20261202-06。`OmLoop.ensure_alarm_work_orders`：PLC 目前成立的 A 級警報〔不含 A039〕，過去 24 小時內成立的時間累計 ≥ `hours`〔預設 4，由歷史裡的 PLC 事件算，一直響的與反覆響的都算〕、那台機組沒有任何未結案的工單、同一個警報碼 24 小時內沒開過 → 開一張一般優先的故障維修工單〔帶警報碼，只寫看得到的；照樣有故障出勤卡；完工修掉預期會送出這個碼的故障〕；一台機組一次一張、挑成立最久的；每 10 分鐘（風場時鐘）檢查。警報的工單還沒有人接手機組就跳機時，撤掉它、改開跳機的工單。設定 `alarm_orders`〔`enabled` 預設開、`hours`〕存在風場 DB，`GET` / `PUT /api/operations/alarm-orders`，營運頁「自動運轉」多一張卡。測試：後端 17 個、前端 1 個）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 半天
- **Owner**: Claude
- **Source**: WMOM-20261126-01 長跑。
- **Description**: 運維閉環只對跳機與 A039 開單。長跑裡 WT010 定子溫度感測器漂移的警報 264 響了兩天半，沒有工單、沒有人修。真實運維多半會對「同一個警報持續超過幾小時」開一張一般優先的工單（維修班照樣會處理）。要決定持續多久、哪些警報算（排除環境性的、風場事件的）、同一台機組已有工單時怎麼辦（DEC-20261126-09：一次停機一張）。
- **Depends on**: -
- **Reference**: DEC-20261126-04、DEC-20261126-09

### WMOM-20261126-11 — 大量刪除之後 WAL 不縮

- **Status**: done（2026-12-03，DEC-20261203-02。重現：14 台 × 2.2 天、另一條執行緒每 50 ms 寫一批時 WAL 長到 1108 MB〔和 DB 一樣大〕。原因：SQLite 不會自己截短 WAL；原本逐台機組各一個交易，而各機組同一刻的讀值交錯在同一批頁面上，同一段頁面重寫 14 次；有別人在寫時 WAL 沒有機會從頭重用。做法：`Storage._delete_live_readings` 分批刪〔每個交易每台機組各刪最舊的幾列、全部機組一起往前走，合計最多 `LIVE_DELETE_BATCH_ROWS`＝2000 列〕，已歸檔的、超過總保留期的、不分層時 `run_cleanup` 的刪除都走它；開風場 DB 的每條 connection〔`open_sqlite`、workflow 的 engine〕設 `journal_size_limit`＝64 MB；`get_db_stats` 多列 `wal_size_mb`。沒有加 `wal_checkpoint(TRUNCATE)`〔它等的時候佔著寫入鎖〕。實測 WAL 峰值 1108 MB → 6.4 MB、保留期的時間少約四分之一。詳見 `work-logs/2026-12/2026-12-03-wal-size.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 2 小時
- **Owner**: Claude session 2026-12-03
- **Source**: WMOM-20261126-01 長跑。
- **Description**: 強制關閉後重啟，保留期一次刪掉一天多的熱層讀值，WAL 長到 932 MB 之後就一直是這個大小（SQLite 不會自己截短 WAL）。DB 檔本身 1.07 GB、穩定。加 `PRAGMA journal_size_limit`，或在 `run_retention` 刪完之後 `wal_checkpoint(TRUNCATE)`；刪除也可以分批。
- **Depends on**: -
- **Reference**: DEC-20261126-03

### WMOM-20261126-02 — 歷史回填：先補出一段歷史，再接著即時運轉

- **Status**: done（2026-11-29，DEC-20261129-02：回填走 Live 迴圈本身——`WindFarmSimulator.begin_backfill(start)` 讓時鐘從過去起跑、全速補到現在〔不受 6 小時補跑上限、不看時間倍率，每步照樣 1 秒：天氣狀態是每次取值走一步，加大步長天氣會變慢〕，讀值 / 事件 / 工單 / 故障紀錄 / 準備卡 / 可用率都走即時運轉原本的路、依時間順序寫進去，歸檔、`live_epoch`、游標都不必另外處理；回填狀態跟著存檔、回填中重啟接著補且重跑段不重寫；起點不早於已存的資料；保留期資料時鐘每往前一天也跑一次；`POST/GET /api/operations/backfill`〔可在起跑前套用實測風況 `absolute`〕、`WMOM_BACKFILL_DAYS`、營運頁「歷史回填」卡；機組規格在起跑前套上〔code review〕；14 台約 65–70 倍〔端對端 6 小時 331 秒；7 天約 2.5 小時〕。工單時間仍是實際時間，另開 WMOM-20261129-01。詳見 `work-logs/2026-11/2026-11-29-history-backfill.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 2–3 天
- **Owner**: -
- **Description**: 新風場啟動時只有當下的資料，準備卡與外部助理要看的 7 到 30 天歷史要等風場跑那麼久才有。用批次生成先補出一段歷史（14 台 1 小時約 11 秒，一個月約 2.3 小時），再接著 Live 運轉。要處理：回填的列直接寫成每日歸檔（現在的分層儲存不會把時間早於 `hot_from` 的補寫列歸檔）；回填結束時的風場狀態要接到 Live（狀態存檔）；回填期間的事件、工單、故障紀錄怎麼產生；`live_epoch` 與游標的順序。另一個做法是用時間倍率讓 Live 自己跑出歷史（14 台實測約 75 倍），代價是風場的時間會一直在未來。
- **Depends on**: WMOM-20261125-03、WMOM-20261125-06（機率式故障，回填的歷史才有故障可看）
- **Reference**: DEC-20261126-03

### WMOM-20261126-03 — 風況覆寫的漸變起點讀實際時間，批次生成不完全可重現

- **Status**: done（2026-11-26）
- **Milestone**: EPIC-DS / EPIC-SF（模擬器）
- **Priority**: low
- **Estimate**: 0.5–1 天
- **Owner**: Claude session 2026-11-26
- **Description**: `modules/monitoring/wind_model.py` 的 `set_override`（以及 `set_profile` / 清除覆寫的同類寫法，第 153、206、211 行附近）用 `utc_now()` 取「現在的自動風況」當漸變的起點，`_get_auto_wind` 的解析度是一分鐘。批次生成的模擬時間是固定的，但這個起點跟著**實際時間**變：同樣的設定在不同的實際分鐘產生，前幾分鐘的讀值就不同。
  - 發現經過（2026-11-26）：全套 backend 測試跑到 `test_nuisance_events.py::test_data_before_a_farm_event_is_identical_to_a_run_without_it` 失敗一次——同一個測試裡先後建的兩座風場剛好跨過實際時間的整分鐘。重現：固定 `engine.utc_now`、把 `wind_model.utc_now` 分別設在同一分鐘內與跨過整分鐘，前者逐位元相同、後者不同。測試已先固定住 `wind_model.utc_now`（只改測試）。
  - 影響：帶風況覆寫的情境 / 批次不保證逐位元可重現。`tools/build_rag_starter_kit.py` 的範例資料包要確認是否受影響（它宣稱固定起點重產會逐位元相同）。即時模擬不受影響。
  - 要做：漸變的起點改用模擬時間（批次的 `sim_time`、Live 的模擬時鐘），不讀實際時間；補一個「不同實際時間產生的批次逐位元相同」的守門測試；確認健康輸出與範例資料包有沒有變（有變要重建並記進 decision_log）。動物理 / 風況模型前先讀 `docs/legacy/digiwt_project_notes.md`。
- **完成紀錄**：
  - **重現**：固定批次起點、只改實際時間。風速覆寫與固定 profile：同一分鐘內相同、跨過整分鐘不同、另一個季節第一筆風速 6.14 與 9.93 m/s。ramp profile 連同一分鐘內都不同（profile 起點精確到秒）。
  - **另一個後果**：ramp profile 的經過時間是「模擬時間 − 實際時間」。模擬時間比實際時間早 1 小時的時候（批次起點釘在過去、Live 補跑中設定 profile），120 步的漸變完成後 `ramp_up` 掉到 0 m/s、`ramp_down` 變成 452.88 m/s。
  - **修正**：風況模型不再匯入 `utc_now`，它知道的時間只有引擎傳給 getter 的模擬時間。`set_override` / `set_profile` 把漸變起點的自動風況與 ramp profile 的起點標記為待定（`_transition_from_pending`、`_profile_start_pending`），下一次 `get_wind_speed` 用那一步的模擬時間定下來。批次與即時模擬走同一條路。亂數抽樣次數不變（原本在設定時走的那一步自動風況，改在下一步走）。已有覆寫時起點仍是覆寫值。待定的旗標跟著狀態存檔；存檔格式沒有變。
  - **影響範圍**：以前「兩個時鐘都釘在批次起點」產生的資料逐位元不變（48 組比對 40 組相同；不同的 8 組是起點在某分鐘第 57 秒、步長 10 s——起點取在第一個物理子步的時刻，跨過了整分鐘。現有測試與範例資料包的起點都在整分或整點）。七個範例資料包重建後資料檔逐位元相同，沒有重建、沒有 DEC。自動風況（沒有覆寫）的路徑沒有動。
  - **即時模擬**：上面的描述寫「即時模擬不受影響」，實測模擬時鐘與實際時間不同時也受影響。模擬時鐘等於實際時間時起點從「呼叫當下」變成「下一步」，差不到一步。模擬時鐘與實際時間不同時（加速運轉過、補跑中）覆寫從模擬當下的風況接著漸變：真的 Live 迴圈、模擬時鐘領先半年，設定那一步的基準風速變化從約 +2.2 降到約 +0.02 m/s。
  - **守門測試**：`modules/monitoring/tests/test_wind_setting_sim_time.py`（26 項；修正前 24 項失敗）。「實際時間」用替換 `simulator.time_utils` 裡的 `datetime` 來設定，所有經 `utc_now()` 讀時鐘的地方都涵蓋。`tests/test_rag_starter_kit.py` 的重產檢查改在另一個實際時間做。`tools/build_rag_starter_kit.py` 的 `_sim_clock` 只釘批次起點。
  - **code review**（Approve，沒有必須修）：兩項建議修都修了——建置工具檔頭的 docstring；API 的設定落在 Live 那一步的中間時，第一次設定會拿新的漸變去配還沒定的起點（算成 0 m/s，只錯一步），改成設定的一方先寫待定旗標、`get_wind_speed` 先讀開始與終點再定起點。變異檢查 8 項都被抓到。backend 2435 passed / 1 skipped / 1 xfailed；合併 main（WMOM-20261125-04）之後 2472 passed / 7 skipped / 1 xfailed。
  - `test_nuisance_events.py` 的 `_farm` 裡暫時固定 `wind_model.utc_now` 的那一行（隨 WMOM-20261125-04 進來的）拿掉了：風況模型已經沒有這個名稱，只釘 `simulator.engine.utc_now` 就夠。
  - 電網模型的 recovery profile 有同類問題，另開 WMOM-20261126-04。
  - work-log：`work-logs/2026-11/2026-11-26-wind-override-sim-time.md`
- **Reference**: 物理改動守則、時間戳守則（`CLAUDE.md` §10）

### WMOM-20261126-04 — 電網 recovery profile 的起點讀實際時間

- **Status**: done（2026-11-29：電網模型不讀實際時間——profile / 手動覆寫的起點標記待定〔`_profile_start_pending`〕，下一次 `get_frequency` / `get_voltage` 用那一步的模擬時間定；故障引擎的 `started_at` 也改成模擬時間〔批次排程給排程時刻，其他由下一步的 `FaultEngine.step(at=)` 補上〕，電網模型與故障引擎都不再匯入 `utc_now`；`test_wind_setting_sim_time.py` 加電網設定〔recovery、手動覆寫、low_freq、設了又清掉〕的守門、斜坡從模擬時間起算〔實際時間差 ±1 小時 / 300 天〕、存檔還原、注入時間；`test_nuisance_events.py` 固定 `utc_now` 的那一行拿掉。詳見 `work-logs/2026-11/2026-11-29-grid-sim-time.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: -
- **Description**: WMOM-20261126-03 的同類問題，在 `modules/monitoring/simulator/grid_model.py`。`set_profile("recovery")`（以及 `set_override`、其他 profile）把 `_profile_start_time` 設成 `utc_now()`，`get_frequency` / `get_voltage` 拿模擬時間減它算 recovery 斜坡的經過時間。
  - 帶 recovery profile 的批次不可重現：固定批次起點，實際時間差 30 秒資料就不同。
  - 模擬時間與實際時間不同時值會錯：模擬時間比實際時間早 1 小時（批次起點釘在過去、Live 補跑中設定 profile），第一步算出 29.09 Hz / −7338 V（額定 60 Hz / 3500 V），遠超出頻率 / 電壓保護的設定值；模擬時間比實際時間晚（加速運轉過的 Live）則斜坡直接被跳過。
  - 只有 recovery profile 用到這個起點；手動覆寫與其他 profile 的讀值不受影響。
- **Deliverable**：
  - 比照 -03：電網模型不讀實際時間，profile 起點標記待定、下一次 `get_frequency` 用那一步的模擬時間定下來（`_run_one_step` 先呼叫 `get_frequency` 再呼叫 `get_voltage`）。
  - `test_wind_setting_sim_time.py` 的守門測試加上電網設定（recovery profile、手動覆寫）。
  - `test_nuisance_events.py::test_frequency_event_keeps_the_voltage_recovery_ramp` 裡固定 `simulator.grid_model.utc_now` 的那一行拿掉。
  - 順帶評估 `FaultEngine.inject` 的 `started_at=utc_now()`：只出現在管理端的故障狀態清單（`get_fault_status`），不進讀值、事件、資料包；批次注入的故障顯示的是實際時間而不是模擬時間。
- **Depends on**: WMOM-20261126-03
- **Reference**: `work-logs/2026-11/2026-11-26-wind-override-sim-time.md` §2.7

### WMOM-20261126-07 — 風場事件在即時模擬裡機率觸發

- **Status**: done（2026-11-27，DEC-20261127-10：`simulator/farm_event_generator.py`；即時模擬每一步一開始套用、結束復原、批次不帶；故障紀錄每台機組一筆 nuisance〔`origin="farm_event"`〕；評分答案加 `farm_events`；`GET/PUT /api/operations/farm-events`、`WMOM_FARM_EVENTS`；營運頁「自動運轉」加設定卡；`test_live_farm_events.py`。詳見 `work-logs/2026-11/2026-11-27-live-farm-events.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 2–3 天
- **Owner**: Claude
- **Source**: WMOM-20261125-06 的第 3 項（規格列了，這次沒做）。
- **Description**: 電網擾動、風向快速變化這些風場事件（`simulator/farm_events.py`）目前只在批次情境套用。要讓持續運轉的風場也會遇到：(1) 風場事件能在即時模擬套用與復原（電網覆寫的亂數抽樣次數不可變、事件結束要復原，干擾守則）；(2) 由故障產生器同一套機制機率觸發，用自己的亂數；(3) 不對外的故障紀錄要記成 nuisance（這些碼不是機組故障）；(4) 準備卡的「同場同時同碼」區塊正好對應這種情況，評分的 `false_escalation` 才有資料。
- **Depends on**: WMOM-20261125-06（done）
- **Reference**: DEC-20261126-08；干擾守則（`CLAUDE.md` §10）

### WMOM-20261126-06 — 第 1–4 項的端到端情境測試，修掉找到的問題

- **Status**: done（2026-11-26）
- **Milestone**: EPIC-SF
- **Priority**: high
- **Owner**: Claude session 2026-11-26
- **Source**: 劉老師 2026-11-26：第 5 項開始之前先跑一次情境、出測試報告；看過報告後指示「先修第 1、2 個，第 3 個查清楚，然後再測試一次，確認無誤再進第五項」。
- **Description**: 在真伺服器（14 台 Z72、強制登入、續跑開啟）從頭到尾跑一次：累積 8 小時歷史 → 注入軸承磨耗（WT005）與量測回路斷線（WT009）、開一張定檢工單（WT002）→ 跳機自動開單與準備卡 → 外部 API 看到什麼 → 重啟續跑 → 派工 / 開工 / 完工 → 可用率。
- **完成紀錄**（DEC-20261126-06）：
  1. 第一次跑：整條鏈走得通，找到四個問題。
  2. **修**：量測回路斷線的卡片五個訊號全是「相近」——卡片在跳機當下產生，異常讀值還沒寫進歷史。資料截止點改為建單之後第一批讀值的時間（最多晚 10 秒），訊號視窗含截止點那一筆，每個訊號加 `last_value`（卡片 1.1）。
  3. **修**：維修模式 / 操作員停機期間機組每 13 秒在 SHUTDOWN 與 NORMAL STOP 之間來回。改成停好之後留在 SHUTDOWN。
  4. **查明、不改**：軸承溫度跳機的鎖存在跳機後約 100 秒自動解除，和重啟無關，是 PLC 照手冊的行為；機組仍由 `maintenance_lock` 鎖著等維修。
  5. **記錄、不處理**：時間倍率 60 實際約 32 倍。
  6. 修完重跑同一個情境，結果見 work-log。
- **Reference**: `work-logs/2026-11/2026-11-26-scenario-test.md`；DEC-20261126-06

### WMOM-20261126-05 — 出發前準備卡：例行巡檢卡（定檢工單）

- **Status**: done（2026-11-27；DEC-20261127-04。固定的 11 項檢查清單、依看得到的證據排順序〔30 天的警報 / 跳機、量測偏離、未結案的故障維修工單〕、評分只給主管；定檢 / 預防保養工單建立時產生，卡片 1.2；前端工單詳情與「我的工單」都顯示。依風場時鐘自動開定檢單另開 WMOM-20261127-03。詳見 `work-logs/2026-11/2026-11-27-inspection-card.md`）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 3–4 天
- **Owner**: -
- **Source**: WMOM-20261125-05 拆出（規格本來就排在故障出勤卡之後）。
- **Description**: 定檢 / 預防保養工單的出發前準備卡。企劃 v0.1 的內容是「原訂清單的排序建議；證據不足就維持原順序」。
  - 要先決定的事：(1) 定檢工單目前沒有逐項的檢查清單可以排序（`inspection-schedules` 只有排程），「原訂清單」從哪裡來；(2) 排序依據用什麼——候選是上次定檢以來這台機組的警報次數、各量測相對同場的偏離（可以沿用故障出勤卡的 `_signal_items`）、未結案的故障維修工單；(3) 卡片種類用 `kind="routine_inspection"`，沿用 `briefing_cards` 與現有端點。
  - 原則與故障出勤卡相同（DEC-20261126-05）：只用可觀測資料、以資料截止點為界、可回查、缺資料降級、不判定根因；對外 API 給同一張卡。
  - 評分要另外定：定檢時機組通常沒有故障，「有沒有指到重點訊號」不適用；候選是「有還沒到警報的劣化時，排序有沒有把相關的項目往前排」，要等機率式故障產生器（WMOM-20261125-06）才有資料可對。
  - **潛伏故障**（WMOM-20261126-09 的 (b)，劉老師 2026-11-27 同意）：定檢工單完工時要能修掉機組上的潛伏故障（嚴重度到頂卻沒有警報，`fault_generator.is_latent`）。目前定檢工單完工會修掉那台機組的全部故障（`_repair_targets`），所以已經會修掉；這裡要決定的是巡檢卡要不要、怎麼把它的徵兆往前排（例：變壓器溫度比同場高 20 °C 但沒到門檻）。
- **Depends on**: WMOM-20261125-05（done）；評分部分依賴 WMOM-20261125-06
- **Reference**: DEC-20261126-05；`modules/monitoring/server/briefing.py`

### WMOM-20261125-04 — 運維閉環：警報開單、工單完工才修復、定檢計畫停機、可用率由運轉狀態計算

- **Status**: done（2026-11-26）
- **Milestone**: EPIC-SF
- **Priority**: high
- **Estimate**: 4–6 天（動工時拆子項）
- **Owner**: Claude session 2026-11-26
- **Description**: 把工單模組和模擬器接起來，讓派工、修復、停機、發電、可用率是同一件事的不同面。
  - **現況**：`modules/workflow` 沒有 import monitoring。警報不會開單；工單完工不影響機組，修復只能 `POST /api/faults/clear`。`modules/reporting/services/kpi_calculator.py` 的可用率由工單工時推估（程式註明工時不等於停機時間），留了 `availability_provider` 沒接。monitoring 另有一套舊的 `work_orders` 表（`server/routers/maintenance.py`）。
  - **要做**：
    1. 警報 / 跳機自動開工單，帶既有的 `source_alarm_code` 與機組；同機組同碼不重複開（既有規則）。
    2. 工單完工是唯一的修復路徑：清故障、解 `maintenance_lock`、復位。「復位不等於修好」的規則不變。
    3. 定檢工單執行期間，機組進入計畫停機。
    4. 可用率、停機時數、損失發電量由運轉狀態紀錄計算，分計畫 / 非計畫，接上 `availability_provider`。
    5. 舊的 `work_orders` 表整併到 workflow，或明確標示為舊介面。
- **Decision**: 第一版採「完工即修好」（DEC-20261126-04）。
- **完成紀錄**（DEC-20261126-04）：
  1. 跳機（T1 / T2）與自動重啟被封鎖（A039）自動開故障維修工單，帶警報碼與機組；同機組同碼不重複開。工單只寫事件碼、PLC 文字、訊號值與設定值。
  2. 工單完工（`finish`）才修好：帶警報碼的修掉預期會送出那個碼的故障，其餘類型修掉該機組全部的故障；然後復位、啟動。操作員復位仍然修不好。管理端的 `/api/faults/*` 是出題用的後門，照舊。
  3. 工單開工時機組進維修模式（正常停機）；定檢 / 預防保養 / 試運轉算計畫停機，故障維修算非計畫。
  4. 運轉狀態紀錄 `availability_hourly`：每 10 秒（模擬時間）把每台機組歸到發電中 / 可發電但沒在發電 / 計畫停機 / 非計畫停機，累加秒數、發電量、停機少發的電。`GET /api/operations/availability`；月報的可用率改由它提供（`set_availability_provider`）。
  5. 舊的 `work_orders` 表（`/api/maintenance/*`）標示為舊介面，沒有整併。
  - 作法：`modules/workflow/hooks.py`（工單的掛鉤，workflow 不 import monitoring）、`modules/monitoring/server/om_loop.py`。伺服器預設開（`WMOM_OM_LOOP`）。
  - 鎖著的機組沒有未結案的工單時（工單被撤、開單時已達上限），每 10 分鐘（風場時鐘）補開一張。簽核退回視同重新開工。
  - 驗證：`test_om_loop.py` 43 項（含每一個會跳機的故障情境走完一圈）；真伺服器走完跳機 → 自動開單 → 派工 → 開工 → 完工 → 60 秒內回到發電，外部金鑰讀到的事件沒有工單或修復的資訊。code review：1 項必須修（完工會把正常發電的機組復位）與 6 項補強，處理情形見 work-log `work-logs/2026-11/2026-11-26-om-loop.md`；變異檢查 18 項都被抓到。backend 2446 passed / 7 skipped / 1 xfailed（本機）。
  - **沒有做**：模擬維修班（在 -06；沒有人處理工單時機組會一直停著）、「處置對了才修好」、機組自己恢復時自動撤單、前端顯示、定檢排程自動觸發、對外 API 的工單端點（在 -05）。
- **Blocks**: WMOM-20261125-05、WMOM-20261125-06
- **Reference**: DEC-20261125-01；PLC 保護層守則（`CLAUDE.md` §10）

### WMOM-20261125-05 — 出發前準備卡：故障出勤卡先做，掛在工單上

- **Status**: done（2026-11-26；故障出勤卡。例行巡檢卡移到 WMOM-20261126-05）
- **Milestone**: EPIC-SF
- **Priority**: high
- **Estimate**: 4–6 天（故障出勤卡），例行巡檢卡另估
- **Owner**: Claude session 2026-11-26
- **Source**: 「風場運維出發前助理可行性企劃」審查版 v0.1（2026-11-23）；劉老師 2026-11-25 確認保留——仿真風場裡工單派出來時，要有這份資訊協助檢視判斷。
- **Description**: 工單建立時產生一張準備卡，讓人在出發前看到整理好的證據。
  - **故障出勤卡**（先做，對應警報 / 跳機開出的工單）：本次事件；該機組近 7 天同碼與相關警報；相關訊號，以及和同場其他機組的對照；過往工單；手冊對該警報碼列的原因與處置（警報目錄的 Appendix C、knowledge 模組的檢索）；所需料件的庫存。
  - **例行巡檢卡**（後做，對應定檢工單）：原訂清單的排序建議；證據不足就維持原順序。
  - **原則**（企劃 v0.1）：只用可觀測資料，與對外 API 同一條邊界；以資料截止點為界；每條可回查到機組、時間、來源；缺資料或資料過期要標明並降級；不判定根因——引用手冊列的原因不算判定。
  - **評分**：用仿真風場不對外的故障紀錄自動核對——有沒有指到該故障的重點訊號、有沒有把健康機組升級、缺資料時有沒有降級。準備時間能省多少，要等真人或真實風場才量。
  - **顯示**：`/field/` 的工單頁與管理端工單頁。
  - **對照**：對外 API 提供同一張工單與同一批資料，外部 RAG 運維助理可以產生自己的摘要，與規則版比較。
- **完成紀錄**（DEC-20261126-05）：
  1. **故障出勤卡**：故障維修工單建立當下產生（自動開的與手動開的都有），資料截止點＝那一刻的風場時鐘。內容：本次事件；這台機組近 7 天同碼與其他碼的次數；事件前後 10 分鐘同場還有誰同碼；相關訊號（本機 1 小時平均、最後 10 分鐘、同場發電中機組的中位數、自己前 6 小時、偏高 / 偏低 / 相近）；這台機組先前的工單；警報目錄（Appendix C）列的原因與處置；資料品質旗標。
  2. **原則**：卡上只有對外 API 本來就給得出去的東西（可觀測事件、`pack_columns()` 的讀值、工單的結構化欄位、警報目錄）。相關訊號由 PLC 的判定規則挑（`build_rules` ＋ 對應表），不看故障情境。每一項有時間窗與來源。缺資料時標旗標並降級（八種）。不判定根因。
  3. **卡片不可變**，存在 `briefing_cards`；沒有卡、還沒完工的故障維修工單會補一張（批次結束、定期檢查、或 `POST`），標 `generated_late`。即時模擬的執行緒開的單，卡片排到背景執行緒做。
  4. **評分**：工單建立當下機組實際的故障另存（`answer_json`，不在卡片裡）。`GET /api/operations/work-orders/{id}/briefing/score`（主管，永遠強制）：有沒有把故障的重點訊號標成偏離、沒有故障時有沒有亂標、缺資料時有沒有降級。
  5. **顯示**：管理端的工單視窗（故障維修工單）與 `/field/` 的我的工單（按鈕展開）。
  6. **對照**：對外 API 1.2——`GET /api/ext/v1/work-orders`（結構化欄位、字串游標）與 `GET /api/ext/v1/work-orders/{business_key}/briefing`（同一張卡）。文件 `docs/integration/external_api_v1.md` §3.9、§3.10。
  - **和規格不同**：(a) 手冊只引警報目錄，沒有接 knowledge 模組——知識庫目前的語料是對照故障情境寫的佔位內容（有鑑別診斷，有一段寫明是模擬），放上卡會把答案的線索給外部；(b) 沒有列料件——沒有「警報碼 → 料件」的對應表；(c) 例行巡檢卡沒有做，移到 WMOM-20261126-05。
  - 驗證：`test_briefing.py` 27 項、前端 `BriefingCard.test.tsx` 9 項；真伺服器（14 台、強制登入）：注入軸承磨耗 → 跳機 240 → 工單與卡片自動出現 → 外部金鑰讀到卡片（軸承溫度偏高、風速 / 功率 / 轉速相近、沒有任何故障情境的字樣）→ 評分 `key_signal_flagged` true → 外部金鑰打內部卡片與評分端點 401；透過 API 建單回應 15 ms、卡片在背景不到 1 秒後出現；管理端畫面看過。code review 兩輪：第一輪 4 項必須修（知識庫引文洩題、碼 21 的手寫對應、對外工單清單漏舊單、文件沒更新）與 10 項補強；第二輪看第一輪之後新寫的部分，4 項必須修（API 建單時在事件迴圈上同步做卡、背景工作跨風場切換、補卡重複排隊、過往工單的警報碼是自由文字）與 6 項補強。處理情形見 work-log `work-logs/2026-11/2026-11-26-briefing-card.md`；變異檢查兩輪共 45 項都被測試抓到。
  - **沒有做**：例行巡檢卡；料件；知識庫；多張卡的評分彙整；`/field/` 離線時的卡片快取。規則版的極限：量測本身壞掉時只能指出「這個讀值和別台不一樣」；沒有警報的劣化沒有工單、也就沒有卡。
- **Depends on**: WMOM-20261125-03（原始資料至少留 30 天）、WMOM-20261125-04（警報開單）
- **Reference**: DEC-20261125-01、DEC-20261126-05；`work-logs/2026-11/2026-11-24-predeparture-assistant-review.md`

### WMOM-20261125-06 — 機率式故障產生器、不對外的故障紀錄、模擬維修班

- **Status**: done（2026-11-26；風場事件的機率觸發移到 WMOM-20261126-07）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 4–6 天（動工時拆子項）
- **Owner**: -
- **Description**: 讓持續運轉的風場自己發生故障，不用人手動注入。
  - **現況**：24 個故障情境只能手動注入（`POST /api/faults/inject`）或走批次排程。冷卻結垢、疲勞損傷會隨時間累積，但不會自己演變成故障。
  - **要做**：
    1. 各情境的發生率、種類、機組權重可設定；亂數可重現，用自己的 stream，不動既有的 RNG 序列（物理改動守則）。
    2. 耗損量（疲勞損傷、冷卻結垢）提高對應故障的發生率。
    3. 風場事件（電網擾動、風向快速變化）也可機率觸發。
    4. 不對外的故障紀錄：Live 版的標準答案，格式重用 `simulator/ground_truth.py`，只給評分端。
    5. 模擬維修班：沒有人處理工單時，依設定的反應時間與修復時間自動完工。少了它，跳機的機組會一直鎖著，風場會一台一台停下來。
- **子項**（動工時拆）：
  - **-06-a done（2026-11-26，DEC-20261126-07）**：即時模擬裡跳過機的故障不鎖機組——鎖存解除後自動重啟、故障還在就再跳、同一個碼一小時內第二次由 A039 封鎖；批次情境不變；A039 在已有故障維修工單時不另開一張。`WMOM_LIVE_RETRIP`（伺服器預設開）。
  - **-06-b done（DEC-20261126-08）**：機率式故障產生器 `simulator/fault_generator.py`——每台機組一個卜瓦松過程，發生率 / 情境權重 / 機組權重可設定；耗損（疲勞、結垢，各除以參考值）提高發生率並偏向相關的故障；自己的亂數 stream、抽樣次數固定、跟著狀態存檔；只作用在即時模擬。四個沒有工單修得掉的情境預設不產生。
  - **-06-c done**：不對外的故障紀錄 `fault_records`——來源、發生、第一次警報、跳機與次數、被哪張工單修好，加上 `scenario_answer` 的答案欄位。`GET /api/operations/fault-records`（主管，永遠強制）。
  - **-06-d done**：模擬維修班 `server/crew.py`——過了反應時間沒人處理才接手、修復時間到就完工並結案、同時幾組、優先級；人開工的與有簽核鏈的不碰。
  - 設定存在風場 DB，`PUT /api/operations/fault-generator` / `/crew`；預設都關（`WMOM_FAULT_GENERATOR` / `WMOM_CREW` 決定還沒存過設定的風場的預設）。
  - 驗證：`test_fault_generator.py` 29 項、`test_crew_and_records.py` 20 項（含「5 台機組跑 5 小時，自己故障、開單、修復，最後全部回到發電」）；code review 2 項必須修（設定的布林值把字串當真、批次期間改設定會被還原蓋掉）與 7 項補強，處理情形見 work-log；變異檢查 20 項，18 項被抓到、2 項是重複的防護。
  - **沒有做**：風場事件（電網擾動、風向快速變化）的機率觸發（WMOM-20261126-07）；準備卡評分的彙整報表；前端的設定畫面（目前只有 API）。
- **Depends on**: WMOM-20261125-04
- **Reference**: DEC-20261125-01；干擾守則、盲測守則（`CLAUDE.md` §10）

### WMOM-20261125-07 — 實測風況匯入

- **Status**: done（2026-11-27；EPIC-SF 第 7 項，DEC-20261127-03。CSV 匯入實測風速 / 風向 / 氣溫 / 紊流強度 / 濕度 / 氣壓，存在風場 DB；套用後取代模型的基準風速〔手動設定優先〕，重播或絕對時間、播完循環 / 停住 / 回到模型，過長的缺口回到模型；`/api/config/wind/series`。詳見 `work-logs/2026-11/2026-11-27-measured-wind.md`）
- **Milestone**: EPIC-SF
- **Priority**: low
- **Estimate**: 1–2 天
- **Owner**: -
- **Description**: 風況目前由模型產生（季節、日夜、紊流、9 種設定檔、手動覆寫，`server/models.py` 的 `WindOverrideRequest`），沒有匯入實測風速 / 風向 / 氣溫序列的入口。加一個入口讓風場依實測序列運轉。物理加深另見既有的 WMOM-20260505-26 / -27 / -28。
- **Reference**: DEC-20261125-01

### WMOM-20261125-08 — 研究架構圖

- **Status**: done（2026-11-26）
- **Milestone**: EPIC-SF
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: Claude session 2026-11-25
- **Description**: 劉老師同意規劃後，要求動工前先看一張研究架構圖。草稿 v0.1 已發布：仿真風場一次產生兩份東西——看得到的資料往右給對外 API、工單與準備卡、可用率與成本；故障的真正原因另存、只給評分端——並標出已有 / 待建與建置順序。劉老師 2026-11-26 回覆「架構圖可以定稿」：收進 `docs/architecture/research-framework.md`（獨立 SVG＋說明），`windMindOM-architecture.md` 與 `CLAUDE.md` §3 加上連結。
- **Deliverable**:
  - 草稿（Artifact）：https://claude.ai/artifact/4uZ6VgrG7wcBPRLYvVWFt4
  - `docs/architecture/research-framework.md`、`docs/architecture/research-framework.svg`
- **Reference**: `work-logs/2026-11/2026-11-25-research-framework-diagram.md`

---

## 📌 2026-12-23 session 新增 issue（3D 介面整合評估）

### WMOM-20261223-01 — 評估：3D 風場介面和 windMindOM 能不能整合

- **Status**: done（2026-12-23。評估文件 [`docs/architecture/3d-interface-evaluation.md`](docs/architecture/3d-interface-evaluation.md)；DEC-20261223-01 的方向同一天定了）
- **Milestone**: -
- **Priority**: high
- **Estimate**: 1 天
- **Owner**: Claude
- **Source**: 劉老師 2026-12-23 上傳「離岸風場開發模擬」3D 頁，問能不能和 windMindOM 整合成一個新介面（開發模式、運維模式），還是另外做一個新的系統介面；希望打開就有 3D 場景、同時產生資料，並能在裡面做尾流、運維策略、成本、控制等研究。
- **Description**: 讀完兩邊的程式、在暫存環境做整合原型（3D 頁不改，由 windMindOM 的即時資料帶動，走完故障到修復）、兩邊尾流模型與公開工具在同一個排列上比、用一座有公布值的離岸參考風場檢驗各個模型、試跑四個開源引擎，比較四種做法並提出建議、分階段與要決定的事。評估中確認的問題另開 -02 ～ -08。
- **Reference**: `work-logs/2026-12/2026-12-23-3d-interface-evaluation.md`
- **Depends on**: -

### WMOM-20261223-02 — 尾流沒有用風場的座標，轉子直徑也固定是 Z72 的

- **Status**: done（2026-12-23，DEC-20261223-02。尾流、陣風與紊流團照風場自己的座標〔`layout`：公尺或經緯度，建 / 改風場時檢查，下一次啟動生效〕與機型的轉子直徑算；沒有座標的風場照舊用內建排列、間距改以轉子直徑為單位，Z72 逐位元不變。驗收：13 台場址西風 10 m/s 少發 5.8 %〔照內建排列 22.9 %〕，IEA 740-10-MW 參考風場年發電量 +1.44 % / +0.96 %。詳見 `work-logs/2026-12/2026-12-23-wake-from-farm-coordinates.md`）
- **Milestone**: 3D 入口第 1 階段（DEC-20261223-01）
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: Claude
- **Source**: WMOM-20261223-01 的評估。`simulator/engine.py:118` 建尾流模型時只給機組數，永遠用內建的兩排排列（500 m × 350 m）；風場登錄的 `layout` 存得下座標，沒有人讀。`apply_turbine_spec` 換機型時只換機組與電網，尾流的轉子直徑留在 70.65 m。
- **Description**: 同一組 13 台的場址座標，西風 10 m/s 時即時風場因尾流少發 5.8 %，照內建排列是 22.9 %（用同一條通用功率曲線比模型時是 10.0 % 和 44.8 %，評估文件附錄 A.1），所以現在任何「這座風場的尾流」都沒有意義。讓 `layout` 的座標（經緯度或公尺）傳進 `PerTurbineWind(positions=...)`，沒有座標的風場維持現在的排列、輸出逐位元不變；換機型時一起換轉子直徑。注意尾流模型在狀態存檔裡，而還原時只比對版本、程式、機組清單、時區（`simulator/checkpoint.py:157-164`），改過的排列會被舊的蓋掉，還原後要重新套用。驗收可以用 IEA 740-10-MW 參考風場：給對座標與轉子直徑，年發電量和公布值差 1–1.5 %（評估文件附錄 A.7）。要做 3D 介面的話這一項最先做：新風場的歷史是照當時的排列回填的，之後不能重算。
- **一起改的**：`POST /api/config/simulation` 沒給的欄位維持現在的，設定頁只送改過的欄位、被擋下時說明原因；`POST /api/farms/{id}/activate` 可以帶 `backfill_days`（新風場的歷史要在第一次啟用時一起補）；建 / 改 / 啟用風場時不認得的欄位回 400。
- **沒有做**：輸入座標的畫面（目前用 API，`docs/API_GUIDE.md`「Turbine coordinates」）；偏航、停機、限載時的尾流（-03）；功率與推力曲線（-07）。
- **Depends on**: -

### WMOM-20261223-03 — 尾流對控制的反應不對：偏航不少發電、尾流偏到錯的一邊、停機的機組照樣有完整的尾流

- **Status**: open
- **Milestone**: 3D 入口第 5 階段（DEC-20261223-01）
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: -
- **Source**: WMOM-20261223-01 的評估，三項都用原本的程式實測：
  1. 3 台成一列、間距 5D、8 m/s：第一台偏 20°，自己的發電不變（619 kW），全場多 4.9 %——健康機組的功率沒有乘偏航損失。
  2. 機艙逆時針偏 20°，尾流往左（順著風看），FLORIS 與動量推導都是往右（`wind_field.py` 的 `_update_wake_factors` 裡 `r_lat -= self._yaw_tan_theta_c[j] * x_down` 的正負號）。
  3. 上游機組停機或限載，下游的尾流損失不變——整場共用一個由平均風速算的推力係數（同一個函式裡「Operating Ct heuristic」那一段）。
- **Description**: 修好之前，模擬器不能拿來做偏航轉向或降載的研究，也不要在介面上提供。要補偏航損失、改方向、每台機組自己的推力，再加偏航偏角的指令（現在的偏航控制器誤差超過 15° 才動，偏角要有自己的模式）。每一項都做成風場的選項、預設維持現在的行為；預設改變時健康風場的測試要重跑、範例資料包要重建。順便改 `docs/physics_model_status.md` 裡把尾流轉向寫成已完成的那一段。
- **Depends on**: WMOM-20261223-02

### WMOM-20261223-04 — 內建風況太平穩，而且天氣的快慢跟著步長走

- **Status**: open
- **Milestone**: 待定（DEC-20261223-01）
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: -
- **Source**: WMOM-20261223-01 的評估。冬季 60 天、兩組亂數：每小時平均風速 8.2–8.3 m/s、標準差 1.3–1.4 m/s（相當於 Weibull 形狀參數約 7），12 m/s 以上占 1.2–1.5 %、4 m/s 以下 0 %；程式自己的一月參數（尺度 10.5、形狀 2.1）應該約 27 % 與 12 %。
- **Description**: `wind_model.py` 用季節平均值加天氣系統，沒有從 Weibull 抽樣；天氣狀態每呼叫一次走一步，所以步長 5 s 的批次和 1 s 的即時風場天氣快慢不同。拿內建風況算年發電量、天氣窗、成本都會偏。先在文件與介面註明「年度研究要用匯入的風況」；要不要改內建風況另外決定（會動到所有健康輸出）。
- **Depends on**: -

### WMOM-20261223-05 — 離岸成本模型對策略沒有反應：固定成本照抄示範案例、船與技師數量不影響結果

- **Status**: open
- **Milestone**: 3D 入口第 3 階段（DEC-20261223-01）
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: -
- **Source**: WMOM-20261223-01 的評估。只限離岸成本引擎（從 ECN 工具移植的那一套）：換成自己的風場時，示範案例 K13（130 × 4 MW）的固定成本整筆照抄，沒有依容量縮放——14 台 2 MW 時占年度總額 84 %、7 台 8 MW 時占 78 %；改船的數量或技師人數，結果不變。用 10 年風浪算等待時間的程式（`run_waiting_time_analysis`）只有測試在呼叫。仿真風場的收支是另一套，會用風場的技師人數與年薪，不在這一項裡，但它和模擬維修班的班數沒有連動，也沒有船。
- **Description**: 固定成本要能依容量或台數縮放、或由風場自己填；成本端點要收得進策略的輸入（船、人力、出海門檻），等待時間接上天氣窗的計算（計算可以用：K13 十年風浪，一次 8–9 小時、可以做到晚上時，浪高上限 1.5 m 平均等 35 小時、2.5 m 等 8 小時；和 ECN 附的參考值比，秋冬一致，春夏多約 7–11 %，`test_waiting_time.py` 標成 xfail，原因還沒查）。做法和要接的策略引擎一起定。
- **Depends on**: -

### WMOM-20261223-06 — 非 Z72 機型的疲勞參考值與讀值上限

- **Status**: open
- **Milestone**: 待定
- **Priority**: low
- **Estimate**: 0.5 天
- **Owner**: -
- **Source**: WMOM-20261223-01 的評估。疲勞的參考載荷只有 Z72 的（`fatigue_model.py:40-43`）：在 8 m/s，8 MW 的參數組約 1 分鐘、2.5 MW 的約 4 分鐘，葉片損傷就到 1.0、送出最高級的疲勞警報。讀值上限（`turbine_physics.py:2055-2095`）現在就切到內建的 8 MW：9 m/s 時 84 % 的塔架前後彎矩讀值停在 50,000 kNm，13 m/s 時併網側電流全部停在 5,000 A（8 MW、690 V 的額定電流約 6,700 A）。
- **Description**: 參考值依轉子直徑、輪轂高、額定功率縮放，或跟著機型設定檔走；讀值上限跟著機型。在那之前，非 Z72 機型不要顯示剩餘壽命與載荷，故障產生器的耗損加成也不要開。和 WMOM-20261202-03（下一個機型的設定檔）一起做比較省事。
- **Depends on**: -

### WMOM-20261223-07 — 額定風速以下，葉片角與轉速不影響發電量（功率落在「機型表 × 0.85」的下限）

- **Status**: open
- **Milestone**: 3D 入口第 5 階段（DEC-20261223-01）
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: -
- **Source**: WMOM-20261223-01 的評估。`power_curve.py:244` 是 `max(氣動功率, 機型表 × 0.85)`。機型表偏高（9 m/s 時相當於 58 % 的效率，理論上限 59.3 %），所以 7–11 m/s 之間功率一直是下限那個值：8 m/s 時葉片角 0°、5°、10°、20°、30° 都是 586 kW，30° 時氣動效率已經是 0。即時模擬裡的機組因此是表的 83 %（8 m/s 平均 572 kW，表是 690 kW）。
- **Description**: 變槳、轉速、葉片效率的變化在額定以下反映不到發電量，不能拿來做這類控制研究。要找一條有出處的 Z72 功率曲線（原廠文件或量測），再決定下限要拿掉還是降低；會動到健康風場的發電量與溫度，要重跑校準測試、重建範例資料包。和 -03 一起做比較省事。
- **Depends on**: -

### WMOM-20261223-08 — 即時狀態的「故障」會洩漏答案：只有注入的故障跳機才會出現

- **Status**: in_progress（2026-12-23：另一個工作階段在做，分支 `claude/eager-volta-2p60ay`，還沒推上來）
- **Milestone**: 待定（DEC-20261223-01；不做 3D 也該修）
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: Claude（另一個工作階段）
- **Source**: WMOM-20261223-01 的評估。`data_broker.py` 的 `_sim_output_to_reading` 用故障引擎的 `tripped` 決定 `status`，`answer_access.hide_answers` 沒有處理這一欄，所以一般員工也看得到。實測：同樣是事件碼 242，感測器真的斷線顯示 FAULT，接點鬆動的干擾顯示 IDLE；暴風停機也是 IDLE。故障跳機後自動重啟、正在發電的機組仍然是 FAULT（主軸承磨耗、11 m/s：1,329–1,448 秒之間在發電，狀態一直是 FAULT）。
- **Description**: `status` 與風場總覽的故障台數改由 PLC 看得到的鎖存跳機碼與運轉狀態決定，真故障和干擾看起來一樣。歷史存的是運轉狀態、對外 API 沒有這個欄位，都不受影響。即時訊息順便帶停機原因（現在只有 `GET /api/control/{id}/status` 逐台問得到，非主管只給 `scenario_pack.stop_reason` 認得的）。3D 風場的顏色與轉動要等這一項修好才上線。
- **Depends on**: -

---

## 📌 2026-12-23 session 新增 issue（偶爾失敗的前端測試）

### WMOM-20261223-09 — 前端測試 `AuthGate.test.tsx` 偶爾失敗：畫面出現了，掛上的次數還沒加上去

- **Status**: done（2026-12-23。三個直接檢查「掛上幾次」的地方改成 `await waitFor(...)`，原因寫在 `Shell` 的說明；檢查 0 次的三行不變。只改測試，`AuthGate` / `useAuth` 沒有動。驗證：把 `useEffect` 固定延後，改之前每次都失敗、正好是第 131 與 212 行，改之後都過；同樣的負載下混著跑，改之前 3000 次失敗 45 次、改之後 0 次；整個測試檔同時 20 份跑 160 次沒有失敗；故意改壞 `AuthGate` 的三種方式照樣抓得到。前端 1661 個測試、`tsc`、build 都過）
- **Milestone**: -（CI）
- **Priority**: medium
- **Estimate**: 1 小時
- **Owner**: Claude
- **Source**: main 在 `e974c05` 的 CI（2026-12-21）前端失敗：`登入之後才掛畫面；登出回登入頁、畫面卸載` 第 131 行 `expect(shellMounts).toBe(1)` 得到 0；之後前端沒有動過，`f4360e9` 的 CI 是過的。`claude/*` 的 PR 要 CI 全綠才會自動合併，碰到一次就擋住一個 PR。
- **Description**: 測試裡代替 App 畫面的 `Shell` 在 `useEffect` 裡把次數加一。React 提交畫面之後先讓出、下一輪才跑 `useEffect`；`findByTestId` 看到畫面就回來，通常 `useEffect` 已經跑完，但沒有保證，機器忙的時候會反過來。功能沒有問題。把直接檢查次數的地方改成等它。
- **Deliverable**:
  - `frontend/components/__tests__/AuthGate.test.tsx`
- **Reference**: `work-logs/2026-12/2026-12-23-authgate-flaky-test.md`
- **Depends on**: -

---

## 📌 2026-12-23 session 新增 issue（改尾流時看到的）

### WMOM-20261223-10 — 自然陣風從隨機方向掃過風場，慢的風速變化在最遠的機組上提早結束

- **Status**: open
- **Milestone**: 待定
- **Priority**: low
- **Estimate**: 0.5 天
- **Owner**: -
- **Source**: 改 WMOM-20261223-02 時看到的，以前就有，和座標無關。
- **Description**: `wind_field.py` 的自然風況事件（`WindEventPropagation`）有兩個問題：
  1. **提早結束**：事件的保留時間只算「持續＋下降＋到達延遲＋10 秒」，漏了上升時間。陣風的上升只有 2–5 秒，沒有影響；斜升（上升 15–45 秒）與風向變化（10–30 秒）在最遠的那一台還沒下降完就直接消失。實測 +3 m/s、上升 45 秒、下降 60 秒的一次：最遠那台的風速一秒內跳 2.0 m/s。照亂數的範圍估，斜升有一半會跳超過 0.5 m/s。
  2. **方向**：陣風、斜升、風向變化掃過風場的方向是 0–360° 隨機，和當時的風向無關——西風時，陣風可能先到東邊的機組。

  改了會動到每一座風場的健康輸出，要重跑健康風場的測試、重建範例資料包；和 -04（內建風況）一起做比較省事。
- **Depends on**: -

### WMOM-20261223-11 — 風場的名稱、時區、風況與電網 profile 沒有檢查型別：回 500，存進 `NaN` 會讓風場清單誰都讀不到

- **Status**: open
- **Milestone**: 待定
- **Priority**: low
- **Estimate**: 2 小時
- **Owner**: -
- **Source**: WMOM-20261223-02 的審查，以前就有。`PATCH /api/farms/{id}` 送 `wind_profile: {"x": NaN}`：先存進去、組回應時才 500，之後 `GET /api/farms` 對每個人都是 500（風場選單、標題列都讀它），要手動改資料庫才會好。另外回 500 的：時區給 `Asia`（是一個資料夾）或很長的字、`name` / `new_name` / `location` 不是文字、`preset` 給陣列或物件；`name` 給物件又帶 `farm_id` 時還會留下一個空資料夾。都要主管以上才送得出去。
- **Description**: 建風場之前（動資料夾之前）與改風場時檢查：文字欄位要是文字；`turbine_spec` / `wind_profile` / `grid_profile` 要能存成標準的 JSON（`json.dumps(value, allow_nan=False)`）；時區把 `OSError` 也當成格式錯；`preset` 先確認是文字再查表（`routers/farms.py` 與 `routers/config.py` 各一處）。照這個改法在暫存的副本試過：上面每一種都回 400 或 404、什麼都沒存。
- **Depends on**: -

### WMOM-20261223-12 — 切換風場和產生情境幾乎同時送到時，情境會寫進另一座風場的資料庫

- **Status**: open
- **Milestone**: 待定
- **Priority**: low
- **Estimate**: 0.5 天
- **Owner**: -
- **Source**: WMOM-20261223-02 的審查，以前就有。`reject_during_batch` 只在端點開始前看一次，批次在背景執行緒裡才佔位子。兩個請求相差十幾毫秒送到時，切換風場通過檢查、把模擬器與資料庫換掉，批次卻還在跑：情境的讀值一部分寫進新的那座風場，批次結束後舊的模擬器又被叫起來，兩個即時迴圈一起寫，要重啟伺服器才停。故意同時送 30 輪，兩個都收下的 17 輪裡有 7 輪寫錯。平常用不會碰到：要兩個人（或程式）在同一瞬間按。
- **Description**: 換模擬器、換風場、換機型的那一段和「批次佔位子」共用一把鎖：有批次就 409，換完之前新的批次先等。`pause_live_for_batch` 結束時也要確認模擬器還是原來那一個才還原。照這個改法在暫存的副本試過，30 輪都沒有寫錯；只加後面那個檢查不夠（24 輪錯 9 輪）。要一起看其他會換模擬器的端點（`/api/source/select`、`/api/config/datasource`、`/api/config/simulation`、`/api/operations/backfill`）。
- **Depends on**: -

### WMOM-20261223-13 — 設定頁從 OPC DA 換回「物理模擬」什麼都沒送，卻顯示「已儲存」

- **Status**: open
- **Milestone**: 待定
- **Priority**: low
- **Estimate**: 2 小時
- **Owner**: -
- **Source**: WMOM-20261223-02 的審查，以前就有。資料源選 OPC DA 儲存之後，即時模擬停掉；再選回「物理模擬」儲存，頁面說「已儲存」、標題列寫「模擬」，後端還停在 OPC DA。要到「選擇資料來源」選即時模擬才會回來。
- **Description**: 換回物理模擬要請後端切回即時模擬（`POST /api/source/select`）。注意：即時模擬本來就在跑時不能重送——沒開重啟續跑的伺服器會讓風場從頭開始（WMOM-20261217-01）。同一頁還有一個小問題可以一起修：基準風速與湍流強度顯示的是這個瀏覽器上次存的，不是風場現在的（機組數在 -02 已經改成顯示現在的）；風場在自動風況時應該看得出來。
- **Depends on**: -

---

## 📌 2026-12-24 session 新增 issue（老師要自己啟動測試）

### WMOM-20261224-01 — 啟動說明的示範密碼是錯的、一鍵啟動腳本會關掉自己的視窗

- **Status**: done（2026-12-24。說明改成程式裡的密碼與角色；腳本改名變數、存成有 BOM 的 UTF-8、關掉佔用埠的程式之前先問；加 `tools/wake_test.py` 與測試。腳本在真的 Windows 上還沒跑過）
- **Milestone**: -
- **Priority**: medium
- **Estimate**: 1 小時
- **Owner**: Claude
- **Source**: 劉老師 2026-12-24 問怎麼自己啟動測試，照文件走一遍時找到的。
- **Description**:
  1. `README.md` 與 `docs/STARTUP_GUIDE.md` 寫密碼是 `carol123` 這類，程式裡四個示範帳號都是 `demo1234`；`carol`、`owner` 的角色也寫錯（實際是總務與系統管理員）。說明還寫開發模式的兩行已經在 `.env` 裡，範本其實沒有。
  2. `start_servers.ps1` 用 `$pid` 當變數，那是 PowerShell 唯讀的內建變數（自己的程序），埠被佔用時關掉的是自己的視窗。檔案沒有 BOM，Windows PowerShell 5.1 會用系統編碼讀中文。變數改對之後它會真的強制關掉佔用埠的程式，可能是正在運轉的風場，所以改成先問。
  3. 比較順風與橫風時尾流的小程式放進 repo。
- **Deliverable**:
  - `README.md`、`docs/STARTUP_GUIDE.md`、`start_servers.ps1`、`tools/wake_test.py`、`tests/test_startup_files.py`
- **Reference**: `work-logs/2026-12/2026-12-24-startup-fixes.md`

### WMOM-20261229-01 — 3D 風場入口：開發 / 運維 / 研究三種模式（DEC-20261223-01 的第 0、1 階段）

- **Status**: done（2026-12-29，DEC-20261229-01。詳見 `work-logs/2026-12/2026-12-29-3d-entrance.md`）
- **Milestone**: 3D 入口第 0、1 階段（DEC-20261223-01）
- **Priority**: high
- **Estimate**: 2 天
- **Owner**: Claude
- **Source**: 劉老師 2026-12-29：在要用的電腦上試過，「兩個場景都很順，開始做正式的 3D 入口」。
- **Description**: 評估文件 §8 的第 0 階段剩下的（匯入工具、3D 頁的小修改、自動檢查）和第 1 階段（打開就是即時的 3D 風場）。
- **Acceptance**（評估 §8）：
  - 拔掉外網打得開；連接用到的名字少一個就說明；全部機組偏 0.01° 時流體模擬的增益小於 0.1 %。
  - 一個故障從跳機到修好，3D、工單、可用率對得上；同一個警報碼，真故障和干擾看起來一樣；電網停機的機組畫成停機；一般員工看不到故障原因和收支；連續三天以上（風場時間）3D 還跟得上。
- **Deliverable**:
  - `tools/import_farm3d_page.py`、`tools/check_farm3d.cjs`、`modules/monitoring/server/farm3d_page.py`、`modules/monitoring/server/routers/farm3d.py`
  - `frontend/components/farm3d/`、`frontend/services/farm3dService.ts`、`frontend/hooks/useFarm3DStatus.ts`
  - 部署流程 §6.6、`docs/STARTUP_GUIDE.md`「3D 風場」

### WMOM-20261229-02 — 3D 的維修動畫依警報碼挑

- **Status**: open
- **Milestone**: 3D 入口（DEC-20261223-01）
- **Priority**: low
- **Estimate**: 1 天
- **Owner**: -
- **Source**: WMOM-20261229-01。評估 §8 第 1 階段列的「警報碼與維修動畫的對照表」還沒做：現在施工中的工單只讓服務車開到那台機組，不播維修過程。
- **Description**: 3D 頁有各種零件的維修示範。工單施工中時，依工單上的**警報碼**（不是故障原因）對應一段示範，標明「處理過程為示意」；沒有對應的碼只派車。
  對照表要涵蓋模擬器會送出的每個碼（寫「沒有示範」也算）。Z72 沒有齒輪箱，不能挑到齒輪箱的示範。
- **Depends on**: WMOM-20261229-01

### WMOM-20270102-01 — 研究台與第一張題目卡「尾流與排列」（DEC-20261223-01 第 2 階段的前半）

- **Status**: done（2027-01-02，DEC-20270102-01。詳見 `work-logs/2027-01/2027-01-02-research-bench.md`）
- **Milestone**: 3D 入口第 2 階段（DEC-20261223-01）
- **Priority**: high
- **Estimate**: 2 天
- **Owner**: Claude
- **Source**: 劉老師 2027-01-02 回答評估文件 §10：Z72 的功率與推力曲線沒有可引用的出處。研究用公開的參考機型，Z72 只當示範。
- **Description**: 風場、機型、風的公開資料；兩個尾流引擎；存得下來、重跑得出同樣數字的實驗清單；尾流與排列卡與它的兩關檢查；指令與畫面。
- **Acceptance**（評估 §8）：
  - 參考風場的年發電量和公布值差 0.5 % 以內：0.30 %。
  - 別人重跑得到同樣的數字：在同一台重跑差 0；用指令重跑下載的紀錄差 0。
  - 13 台場址算得出來，每台機組少發多少標在地圖上。
  - 「沒參與開發的學生只看卡片就做得完」還沒有找學生試。
- **Deliverable**:
  - `modules/research/`、`tools/setup_research_engines.py`、`tools/research.py`
  - `frontend/components/research/`、`frontend/services/researchService.ts`
  - 部署流程 §6.7、`docs/API_GUIDE.md`「Research bench」

### WMOM-20270102-02 — 研究台：偏航試算卡

- **Status**: done（2027-01-02，DEC-20270102-02。詳見 `work-logs/2027-01/2027-01-02-yaw-card.md`）
- **Milestone**: 3D 入口第 2 階段（DEC-20261223-01）
- **Priority**: medium
- **Estimate**: 1–2 天
- **Owner**: -
- **Source**: 評估文件 §6.3、§8 第 2 階段。
- **Description**: 把上游的風機轉一個角度、讓尾流偏開，全場多發還是少發。FLORIS 與 PyWake 各至少兩種設定，結果列成範圍。
  第一關要加「全部偏 0.01° 時增益接近 0」（評估 §7 找到的假增益就是這一關擋得住的），也要看被轉的那一台自己少發多少。
  公開的比對是 FarmConners；跑過之前標「教學用」。
- **Acceptance criteria**:
  - [x] 選風場、機型、一種風、轉開哪幾台，算 −30° 到 +30°（每 5°）整座風場多發還是少發，四種設定並列
  - [x] 被轉的那幾台自己少發多少：結果的句子、表格、地圖上都有
  - [x] 檢查擋得住假的增益：全部偏 0.01° 增益接近 0、尾流偏的方向對、單獨一台偏了之後少發的和公式一樣
  - [x] 模型看法不一時直接寫「看法不一」，不給一個數字
  - [x] 結果能畫在 3D 的風機上，轉開的機艙真的轉開（`tools/check_farm3d.cjs` 加了這一項）
- **Depends on**: WMOM-20270102-01

### WMOM-20270102-07 — 偏航卡：每台各轉各的角度

- **Status**: open
- **Milestone**: 3D 入口第 2 階段之後（DEC-20261223-01）
- **Priority**: low
- **Estimate**: 1–2 天
- **Owner**: -
- **Source**: WMOM-20270102-02：現在轉開的機組都轉同一個角度，實際的做法是越後面轉得越少，各台不同。
- **Description**: 找每台機組各自最好的角度（FLORIS 有現成的最佳化；PyWake 要自己做，或拿 FLORIS 的角度再算一次）。
  結果要註明「是用哪個模型找的角度」，並把同一組角度交給另外三種設定算——只在找角度的那個模型有好處的，不能當成結論。
  輸入本來就是每台一個角度（`turbines.yaw_deg`），引擎那一層不用改。
- **Depends on**: WMOM-20270102-02

### WMOM-20270102-08 — 偏航卡和公布的比對（FarmConners）

- **Status**: open
- **Milestone**: 3D 入口第 2 階段之後（DEC-20261223-01）
- **Priority**: low
- **Estimate**: 1 天（資料拿到之後）
- **Owner**: -
- **Source**: WMOM-20270102-02 做的時候查過：[FarmConners](https://wes.copernicus.org/articles/7/1791/2022/) 的資料只給登記的參加者（[資料說明](https://farmconners.readthedocs.io/en/latest/provided_data_sets.html)），
  論文裡各角度的數字只有圖、沒有表，所以偏航卡還沒有第二關。
- **Description**: 拿到資料（或找到另一份有表格的偏航實驗）之後，照它的排列、機型、風算一次，把差多少寫進檢查；過了才把「教學用」拿掉。
- **Depends on**: WMOM-20270102-02

### WMOM-20270102-09 — 功能測試與三分鐘示範影片

- **Status**: done（2027-01-02。報告 `docs/test-reports/2027-01-02-functional-test/README.md`，詳見 `work-logs/2027-01/2027-01-02-functional-test.md`）
- **Milestone**: 測試
- **Priority**: high
- **Estimate**: 0.5 天
- **Owner**: Claude
- **Source**: 劉老師 2027-01-02：「請跑一次功能測試，介面操作示範，展示所有功能，包含最近加入的 3D，時長三分鐘」。
- **Description**: 在正式模式的設定下，用瀏覽器走過每一個頁面與手機、3D 的三種模式、故障到簽核的完整流程，每一步有檢查；
  另外檢查每個查詢端點的權限、對外 API、WebSocket、Modbus、OPC UA、備份，跑 3D 與研究台的檢查工具。同一趟錄成三分鐘的影片。
- **Deliverable**: 測試報告、測試程式的存檔、示範影片（影片有真實場址的 3D 畫面，只交給劉老師，不放進這個公開的 repo）；找到的問題另開 -10 ～ -13。

### WMOM-20270102-10 — 維護中心讀的是舊的工單表，看不到真正的工單

- **Status**: open
- **Milestone**: 前端
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: -
- **Source**: WMOM-20270102-09 的功能測試。
- **Description**: 「工單管理」裡有一張施工中的工單時，「維護中心」寫「0 張未結工單」「暫無工單」；技師排班列的是範例人名，不是系統的帳號。
  這一頁讀的是舊的 `/api/maintenance/*`（CLAUDE.md 的運維閉環守則：舊介面，新功能不要接）。第一次用的人會以為沒有工單。
- **Acceptance**: 兩頁看到的未結工單一樣多；或把這一頁併進「工單管理」、從側欄拿掉。要先決定這一頁留不留。

### WMOM-20270102-11 — 風機細節的「最近事件」不是真的事件

- **Status**: open
- **Milestone**: 前端
- **Priority**: medium
- **Estimate**: 0.5 天
- **Owner**: -
- **Source**: WMOM-20270102-09 的功能測試。
- **Description**: 這張卡是從目前的讀值湊出來的（程式裡註明 mock）：時間一律是「–:–」，正常發電時只有一行「併網中」，
  剛跳過機也看不到跳機碼；看得到答案的角色看到的是故障情境的名稱，不是 PLC 事件碼。歷史事件的端點早就有了。
- **Acceptance**: 列出這台機組最近的 PLC 事件與狀態轉換，有時間、有事件碼；走 `answer_access` 的可見範圍。

### WMOM-20270102-12 — 風場總覽的地點一律寫「彰化沿海」

- **Status**: open
- **Milestone**: 前端
- **Priority**: low
- **Estimate**: 1 小時
- **Owner**: -
- **Source**: WMOM-20270102-09 的功能測試。
- **Description**: `frontend/components/FarmOverview.tsx` 的副標題寫死「彰化沿海」，換成別的風場也一樣。改成風場的名稱或登錄裡的地點，沒有就不寫。

### WMOM-20270102-13 — 四個小地方：找不到的 `/index.css`、手機工單狀態是英文、導覽的台數、月報的總成本

- **Status**: open
- **Milestone**: 前端
- **Priority**: low
- **Estimate**: 1 小時
- **Owner**: -
- **Source**: WMOM-20270102-09 的功能測試。
- **Description**:
  1. `frontend/index.html` 連到不存在的 `/index.css`，每次打開都有一個 404（畫面不受影響）。
  2. 手機的「我的工單」把狀態寫成 `in_progress`，沒有換成「施工中」（`frontend/components/field/MyOrdersMode.tsx`）。
  3. 情境導覽固定寫「14 台機組即時上線」，和現在的風場不同。改成不寫台數，或註明是示範資料。
  4. 報表頁最上面的「總成本」只有工單的料件與人工，不含技師年薪與設備年費，沒有寫明；和營運頁的支出放在一起看會以為算錯
     （月報裡「運維支出」與「淨額」和營運頁相同，已核對）。加一句說明，或兩個數字都列。

### WMOM-20270102-03 — 研究台：出海等待時間卡

- **Status**: open
- **Milestone**: 3D 入口第 2 階段（DEC-20261223-01）
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: -
- **Source**: 評估文件 §8 第 2 階段。
- **Description**: 依浪高與風速的上限，算每一季平均要等多久才能出海。計算已經有（`modules/cost/engine/waiting_time`），先用 repo 裡的北海風浪
  （`modules/cost/data/demo/k13_metocean.csv`）。ECN 工具附的參考值秋冬一致、春夏多約 7–11 %，原因還沒查，先標「教學用」。
  台灣的結論要有台灣的風浪資料才能講。
- **Depends on**: WMOM-20270102-01

### WMOM-20270102-04 — 研究台的結果畫在 3D 的風機上

- **Status**: done（2027-01-02。詳見 `work-logs/2027-01/2027-01-02-results-on-3d.md`）
- **Milestone**: 3D 入口第 2 階段（DEC-20261223-01）
- **Priority**: medium
- **Estimate**: 1–2 天
- **Owner**: -
- **Source**: 評估文件 §5.2、§8 第 2 階段。
- **Description**: 研究模式裡打開一次結果時，把「每台少發多少」上到 3D 的風機（原本只在右邊的地圖上）。座標和 3D 的場址相同才上色。
  原本一起列的「匯出課堂版的回放檔」另開 WMOM-20270102-06。
- **Acceptance criteria**:
  - [x] 排列就是 3D 的場址時，研究台的結果有「在 3D 上看」；排列不同時沒有按鈕、說明原因（和伺服器 `same_layout` 同一個規則）
  - [x] 每台的顏色與數字和 2D 的地圖一樣；換模型只換顏色，色階不變
  - [x] 3D 頁自己的尾流研究不會混在同一個畫面；換模式、按「不看了」之後顏色拿掉
  - [x] 真的 3D 頁、真的計算跑過（`tools/check_farm3d.cjs` 加了這一項）
- **Depends on**: WMOM-20270102-01、WMOM-20261229-01

### WMOM-20270102-06 — 即時紀錄匯出成課堂版的回放檔

- **Status**: open
- **Milestone**: 3D 入口第 2 階段（DEC-20261223-01）
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: -
- **Source**: 評估文件 §5.2、§8 第 2 階段；從 WMOM-20270102-04 拆出來的第 2 點。
- **Description**: 把即時風場的一段紀錄轉成 3D 頁的回放檔，給 claude.ai 的課堂版用。試作時確認過 3D 頁不改就播得出來。
  匯出的檔案會離開伺服器，所以只能放和對外 API 同一條線的東西（不含故障情境與模擬器內部量）。
- **Depends on**: WMOM-20261229-01

### WMOM-20270102-05 — 研究台用風場自己的風；風速換算到輪轂高度

- **Status**: open
- **Milestone**: 3D 入口第 2 階段（DEC-20261223-01）
- **Priority**: medium
- **Estimate**: 1 天
- **Owner**: -
- **Source**: WMOM-20270102-01：陸域場址現在只能借北海的風，年發電量只能用來比較。
- **Description**:
  1. 風場匯入過的實測風況（`/api/config/wind/series`）可以拿來算，不到一年的要說明。模擬出來的風不算實測。
  2. 風資料的高度和輪轂不同時依冪次律換算，指數可以選、寫進結果。現在只註明「沒有換算」。
- **Depends on**: WMOM-20270102-01


---

## 🎯 未來大目標（EPIC-SF / EPIC-DS / M5 / M6 epics）

> **2026-11-25 起現行主線為 EPIC-SF 仿真運維風場**（DEC-20261125-01）；EPIC-DS 已完成、保留為題庫；EPIC-M6 deferred。
> 2026-10-21 至 10-26 的主線為 EPIC-DS（DEC-20261021-01）。
> M1-M4 已 100%。以下是接下來的「大局目標」拆解，給 session 規劃用。
> 詳細月度交付見 [`docs/product/ROADMAP.md`](docs/product/ROADMAP.md) Month 5 / Month 6。
> 標 🔵 = autonomous-friendly（無設計歧義可自動接）；🟡 = 需劉老師決策 / 素材 / 現場。

### EPIC-SF — 仿真運維風場（2026-11-25 起現行主線）

> 依 DEC-20261125-01。一座像真實風場一樣持續運轉的仿真風場：擬真物理、資料循環保存、可設定的故障與耗損、工單 / 定檢 / 可用率連動、成本、對外資料 API。
> 出發前助理保留，作為工單上的準備卡。外部的 RAG 運維助理經對外 API 取資料，本身不在 windMindOM 內。
> Done criteria：風場無人值守連續運轉一個月以上，自己發生故障、開單、修復；外部助理只靠對外 API 取得資料與警報；每張故障工單有準備卡，內容可用不對外的故障紀錄核對。
> 順序由 Claude 建議、劉老師 2026-11-25 回覆「同意你的規劃」確認。研究架構圖見 [`docs/architecture/research-framework.md`](docs/architecture/research-framework.md)。

| 順序 | Issue | 內容 | 類型 |
|---|---|---|---|
| 0 | ~~WMOM-20261125-01~~ ✅ | 重新定位：DEC、EPIC 拆解、文件同步 | 🔵 |
| 1 | ~~WMOM-20261125-02~~ ✅ | 對外唯讀 API 與外部系統身分（只給可觀測資料與警報；`/api/ext/v1`、API 金鑰，DEC-20261126-01） | 🔵 |
| 2 | WMOM-20261125-03 | 長時間運轉的基礎：~~-03-a Live 時鐘只往前走、寫入對齊 10 秒~~、~~-03-b 重啟續跑~~（DEC-20261126-02）、~~-03-c 保留期可設定與分層儲存~~（DEC-20261126-03）。72 小時連續運轉測試、歷史回填另開 WMOM-20261126-01 / -02 | ✅ done 2026-11-26 |
| 3 | WMOM-20261125-04 | ~~運維閉環：跳機開單、工單完工才修復、定檢計畫停機、可用率由運轉狀態計算~~（DEC-20261126-04；第一版完工即修好） | ✅ done 2026-11-26 |
| 4 | WMOM-20261125-05 | ~~出發前準備卡：故障出勤卡~~（DEC-20261126-05；對外 API 1.2）。例行巡檢卡另開 WMOM-20261126-05 | ✅ done 2026-11-26 |
| 5 | WMOM-20261125-06 | ~~機率式故障產生器、不對外的故障紀錄、模擬維修班~~（DEC-20261126-07 / -08）。風場事件的機率觸發另開 WMOM-20261126-07 | ✅ done 2026-11-26 |
| 6 | WMOM-20260504-11 | 成本模組吃模擬結果（發電收入、故障與停機的支出） | 🔵 |
| 7 | WMOM-20261125-07 | 實測風況匯入；物理加深見 WMOM-20260505-26 / -27 / -28 | 🔵 |

### EPIC-DS — 擬真資料源，供外部 RAG 即時維修助手驗證（2026-10-21 至 10-26 的主線，已完成）

> 依 DEC-20261021-01；設計與介面合約 v0 見 [`docs/product/EPIC-DS_realistic_data_source.md`](docs/product/EPIC-DS_realistic_data_source.md)。
> 目標：模擬器產生附標準答案的擬真 Z72 運轉資料，經 ① 檔案 ② 串流 ③ 模仿 tag 的 OPC UA server 餵給外部 RAG 維修助手（學生專題）。
> Done criteria：學生端只靠介面合約 + 範例資料包，就能用任一條管道取得資料並以 `ground_truth.json` 評分。

| Phase | Issue | 內容 | 類型 |
|---|---|---|---|
| 0 | ~~WMOM-20261021-01~~ ✅ | 方向調整文件（DEC + 設計 + ROADMAP/STATUS/CLAUDE.md 同步） | 🔵 |
| 1a | ~~WMOM-20261021-02~~ ✅ | Z72 真實警報目錄 + 11 故障情境改用真實碼 | 🔵 |
| 1b | ~~WMOM-20261021-03~~ ✅ | 拆三段：~~-03-a 故障物理校正~~ ✅ → ~~-03-b PLC 保護層（訊號觸發、T1/T2 停機、鎖存、修 7↔3）~~ ✅ → ~~-03-c UTC 時間戳~~ ✅ | 🔵 |
| 1b+ | ~~WMOM-20261021-10~~ ✅ | 切出風速改用 10 分鐘 / 5 秒平均（手冊 201）、正常停機 | 🔵 |
| 1b+ | ~~WMOM-20261021-11~~ ✅ | 風場時區設定：日夜 / 季節循環改用風場時區（資料包可重現，-05 前） | 🔵 |
| 1b+ | ~~WMOM-20261021-12~~ ✅ | 健康機組長時間偶發葉片同步差異 T2 336（修物理：葉片同步誤差） | 🔵 |
| 2 | ~~WMOM-20261021-04~~ ✅ | 標準答案 metadata + 情境路徑事件 + `session_id` | 🔵 |
| 3a | ~~WMOM-20261021-05~~ ✅ | ① 情境資料包匯出（含 10-min stats） | 🔵 |
| 3b | ~~WMOM-20261021-06~~ ✅ | ② WebSocket 回放串流（回放 token、單次直播＋練習、伺服器蓋 ts；合約 v1.1） | 🔵 |
| 3c | ~~WMOM-20261021-07~~ ✅ | ③ OPC UA server（模仿 Bachmann tag；回放＋即時模擬，合約 v1.2） | 🔵 |
| 3d | ~~WMOM-20261021-09~~ ✅ | 學生專題 starter kit（合約 v1 + 範例資料包） | 🔵 |
| 檢查 | ~~WMOM-20261022-01~~ ✅ | 全面程式碼檢查 + 功能驗證（DEC-20261022-05） | 🔵 |
| 4 | ~~WMOM-20261022-02~~ ✅ | 手冊保真度：Appendix D 延遲 / 範圍、A039、yaw drift 233（-08 其餘子項前） | 🔵 |
| 4 | WMOM-20261021-08 | 難度與多樣性（連鎖、感測器故障、多重故障、誤報、負樣本）；拆子項：~~-08-a 感測器故障 vs 真故障~~ ✅、~~-08-b 誤報 / 健康負樣本~~ ✅、~~-08-c 故障庫擴充~~ ✅；其餘：多重故障 + 早期徵兆（同機組多 case 評分規則待定） | 🟡 |

### EPIC-M5 — Knowledge / RAG + 現場 mobile UI（2026-09，PMF 關鍵）

> 目標：警報跳出 → 30 秒內現場工程師手機看到「手冊對應段落 + 過去同類警報處置」。
> Demo killer：「這比 LINE 群組問師傅快嗎？」

| # | Epic 子目標 | 類型 | 依賴 / 備註 |
|---|---|---|---|
| M5-1 | ~~**Knowledge module 後端**：`retrieve.py` / `strategy_loader.py` / `alert_handler.py`~~ ✅ done（WMOM-20260601-01，baseline 檢索層） | 🔵 | 平台只載入 + query，不重新 embed |
| M5-2 | **ChromaDB 整合**（嵌入式、依 OEM 機型載入向量檔） | 🔵 | |
| M5-3 | **RAG_Ultimate strategy 對接**：拿 Phase 3 的 `strategy.yaml` + `z72_manual.parquet` | 🟡 | 需 RAG_Ultimate Phase 3 產出；未 ready 用 baseline placeholder |
| M5-4 | **灌 Z72 手冊 + 一年警報 csv** 跑通 ingest pipeline | 🟡 | 手冊已有 `docs/__Z72UserManual.pdf` |
| M5-5 | **`/field/` mobile-first frontend**：~~知識檢索查詢（Part A）~~ ✅ done（WMOM-20260603-03）/ ~~alert detail with RAG（Part B-1）~~ ✅ done（WMOM-20260603-04）/ ~~my work orders · completion（Part B-2）~~ ✅ done（WMOM-20260608-02，2026-09-26 稽核更正：本行過期未同步） | 🔵 | 現場工程師 persona、PMF 關鍵——**至此全數完成** |
| M5-6 | ~~**Alert → RAG auto query**：警報事件觸發即 retrieve，前端顯示 top-3 chunks~~ ✅ done（WMOM-20260603-01，FastAPI knowledge router 3 endpoints） | 🔵 | 串 M5-1 + monitoring 告警 |

### EPIC-M6 — 第一個運維廠商 PoC + 第一筆合約（2026-10）— ⏸️ deferred（DEC-20261021-01）

> 2026-10-21 起暫緩：商業時程暫停、真實現場 / OPC 介接暫緩。M6-4（auth/RBAC）已完成部分保留；其餘子目標不排期。

> Done criteria：客戶老闆說「下個月續用」+ 現場工程師 80% 警報走 RAG + 第一份月報沒被業主退件 + 收到合約金。

| # | Epic 子目標 | 類型 | 依賴 / 備註 |
|---|---|---|---|
| M6-1 | **Friendly 運維廠商現場部署**（docker-compose 在客戶端跑起來） | 🟡 | 需客戶現場 |
| M6-2 | **Z72 PLC 連線測試**（客戶端 OPC tunnel） | 🟡 | 需客戶 PLC |
| M6-3 | **PostgreSQL backend 切換 + row-lock 驗證**（WMOM-20260509-F6） | 🟡 | 部署前；2026-09-23 重新調查後更正——需先拍板是否選 PostgreSQL backend（架構決策），非單純 autonomous 可決，詳見 issue 條目 |
| M6-4 | **deployment hardening**：JWT / RBAC / HTTPS（取代 mock login）— **全部 done**（含基礎層 -03、DB user store -04、全 router 授權與前端真登入 -05）；剩餘 HTTPS 部署配置 | 🔵 | M6-4 auth 強制授權與前端真登入已於 PR #110-#122 完整合入 |
| M6-5 | **培訓 + 第一個月運轉 + 收反饋** | 🟡 | 需客戶 |
| M6-6 | **第一份自動月報交業主** | 🔵 | reporting module 已 ready，需真資料驗證 |

### 跨 milestone 持續工作

- ~~**WMOM-20260503-05** — Friendly 客戶接觸（infrastructure done，待劉老師 cold email + 約 demo）🟡~~ ⏸️ deferred（DEC-20261021-01）
- **測試覆蓋持續擴大**：component render 測試（需 jsdom setupFiles）、E2E lifecycle 強化 🔵
- **物理模型強化**（學術深度，非商業 must-have）：WMOM-20260505-23~28 🔵

---

## M5（2026-09）— Knowledge / RAG + 現場 mobile UI

### WMOM-20260607-04 — FarmSelector component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-07 完成，第四輪）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；sidebar 風場切換器 + 新增風場 modal，先前零 render 覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-07 第四輪)
- **Completion summary**:
  - ✅ **`components/__tests__/FarmSelector.test.tsx`（新，39 tests，純測試零 production 變更）**：為 `FarmSelector.tsx`（532 行）補 component render 測試。本元件是 sidebar 底部「風場切換器 + 新增風場 modal」：mount GET `/api/farms` 取清單+active；trigger 顯目前 active farm 名+額定 MW（無 active 退 fallback）；點開向上彈 dropdown（role=listbox）列每個 farm 名/台數/MW/地點、active 標 aria-selected+「使用中」；點非 active option→POST activate→`window.location.reload()`，點 active 自己為 no-op；「+ 新增」開 CreateFarmModal（role=dialog，4 機型 preset、風機數量、離岸 checkbox、Create 鈕 name 空 disabled，送出 POST `/api/farms`→onCreated 重新 fetch+switchFarm）。
  - ✅ **Mock 策略**：`useTheme` 用真實 ThemeProvider；`global.fetch` 以 `vi.fn` 路由三端點（`GET /api/farms` 列表·`POST /api/farms/{id}/activate` 切換·`POST /api/farms` 建立），helper `installFetch({ listBody, activateOk, createBody, rejectAll })` 可逐測覆寫，用 `init.method` 區分同路徑 `/api/farms` 的 GET（list）vs POST（create），未預期 URL reject；`window.location` 整顆換成只有 `reload: vi.fn()` 的物件（jsdom 未實作 navigation 直呼會 throw），**afterEach 用 `originalLocation` 還原避免測試間洩漏**。所有 render 以 `await renderSelector(...)` / `openDropdown(...)` flush mount fetch effect。
  - ✅ **覆蓋契約**：mount fetch / trigger 殼層（mount GET 一次·aria-haspopup=listbox·初始 aria-expanded=false·active 落地顯名+8.0 MW·無 active fallback 選擇風場/Select farm·en label）/ 展開收合（初始無 listbox·點 trigger 展開+expanded=true·再點收合·標頭風場專案/+新增 zh+en·click-outside document mousedown 關閉）/ farm 清單（option 數=farms 數·名/台數/MW/地點·active aria-selected=true+「使用中」·非 active false 無標記·en Active/turbines·空清單尚未建立風場/No farms 且無 option）/ 切換（點非 active→POST `/api/farms/f2/activate`+reload 一次·點 active 自己 no-op 不打 API 不 reload·activate 非 ok 不 reload）/ 新增 modal（開 dialog+關 dropdown·4 preset z72 預設 aria-pressed=true·切 preset 轉移·name 空 Create disabled→輸入啟用·離岸 checkbox 預設未勾→點勾·送出 POST body 驗 name+preset+is_offshore·建立成功 onCreated 重新 fetchFarms GET≥2·✕/取消/overlay 三條關閉路徑·en 標題 Create wind farm/Create farm）/ 容錯（fetchFarms reject 不崩潰顯 fallback·reject 後仍可展開顯空狀態）。
  - ✅ **眉角**：同路徑 `/api/farms` GET（list）vs POST（create）撞 URL→用 `init.method` 分流；`window.location` 整顆替換需在 afterEach 還原 `originalLocation` 否則污染後續測試；MW/台數同字串可能多處出現→option 斷言用 farm 名 regex（`getByRole('option', { name: /雲林陸域風場/ })`）+ `within(option)` 縮範圍避多元素命中。
  - 🔍 **code-reviewer review**：回 **5 must-fix + 7 should-fix + 3 nice-to-have**，**採納 9 / 駁回誤判 1 / 婉拒 3**。採納：must#1 Create 鈕補斷言顯示文案「建立並啟用」（原僅命中 aria-label 有假綠風險）·must#3 activate 非 ok 測試補 `await act` flush microtask·must#4 兩條 activate 測試補驗 method=POST·`calls()` 統一兩參數 lambda·should#1 補測 onCreated 觸發 switchFarm（POST activate 新風場 f-new，建立後自動切換核心 side-effect）·should#2 補測 creating inflight（pending POST→disabled+「建立中…」）·should#3 補測 POST 失敗 error path（顯 detail+modal 不關）·should#5 補測「點 Card 內部不關 modal」守 stopPropagation·`openCreateModal` 移至 top-level helper·空清單 installFetch 排序注釋。駁回誤判：must#2 指單參數 lambda 為 TS 型別錯誤——TS 容許 fewer-params 賦值、`tsc` 0 error 實證（仍採一致性精神）。婉拒：must#5 `vi.spyOn(window.location,'reload')` 在本 jsdom throw「Cannot redefine property: reload」（probe 實證）→保留整顆 location 替換+afterEach 還原·must#6 module-level fetchMock 與既有 EventComparisonView 慣例一致·should#4/#6 switching 並發 guard（需可控 pending、易 flaky）/ aria-expanded=false（aria-* 一律序列化字串、現行正確）ROI 低。採納後 35→39 tests。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **790 passed**（751 baseline + 39 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：render 測試剩餘 untested 元件（MaintenanceHub 439 / FaultInjectionPanel 555 / ui primitives——接手前先 `ls components/ui` 確認哪些已覆蓋）；非 render 方向 M5-2 ChromaDB（🟡）/ M5-5 `/field/` mobile Part B-2（🟡）/ stale PR triage（#30–#68 共 21 筆）。
- **Reference**: [`work-logs/2026-06/2026-06-07-farmselector-render-tests.md`](work-logs/2026-06/2026-06-07-farmselector-render-tests.md)

### WMOM-20260607-03 — EventComparisonView component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-07 完成，第三輪）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；多風機事件比較分析面板，先前零 render 覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-07 第三輪)
- **Completion summary**:
  - ✅ **`components/__tests__/EventComparisonView.test.tsx`（新，32 tests，純測試零 production 變更）**：為 `EventComparisonView.tsx`（332 行）補 component render 測試。本元件是多風機事件比較分析面板：風機 toggle 選擇器（預設選前 4 台）+ 全選/清除 / 時間範圍（datetime-local）+ 事件類型 Select + 匯出 CSV / 狀態列（載入中·N 事件·M 台）/ 單機摘要（每台 total + by_type pills）/ 全場事件 / 事件時間線（含空狀態）。mount 即 fetch `/api/maintenance/events/compare`，filter 變更觸發 refetch。
  - ✅ **Mock 策略**：`useTheme` 用真實 ThemeProvider + ui 元件（驗實際渲染）；`global.fetch` 以 `vi.fn` 路由 `/api/maintenance/events/compare` 回 `{ timeline, summary, farm_events }`（未預期 URL reject 不靜默吞），helper `installFetch({ body, rejectAll })` 可逐測覆寫；`window.open` stub 成 `vi.fn`（jsdom 未實作，驗匯出 CSV URL 拼裝）。turbine fixture 5 台（id 1-5 → WT001-005，元件預設選前 4 台）。所有 render 以 `await renderView(...)` flush mount fetch effect。
  - ✅ **覆蓋契約**：殼層標題（zh 選擇風機/事件時間線·en Select turbines/Event timeline·預設 lang zh）/ 風機選擇器（5 顆 toggle 鈕·預設前 4 台 pressed 第 5 台 false·點選加入/取消·全選全 true·清除全 false+摘要隱藏·en All/None）/ filters 匯出（事件類型 Select 選項 zh/en·匯出 CSV→window.open 帶 `/api/export/events?format=csv`·en Export CSV）/ fetch 接線（mount compare 帶 turbine_ids+limit=500·選事件類型觸發 event_type fetch·變更開始時間觸發新 fetch·清除後 selectedIds 空不再 fetch）/ 狀態列（settle 後 N 事件·M 台·pending 顯載入中…·清除後 0 台）/ 單機摘要（summary 有資料顯 total+by_type pills·缺台退回 total=0 fallback 各顯一個 0）/ 全場事件（farm_events 有資料顯區塊+標題·空陣列不渲染）/ 時間線（有事件顯標題+severity pill·detail 行內細節·_turbine_id 優先+兩者皆缺「—」fallback·空狀態 zh「未找到事件。」en「No events found.」）/ 容錯（fetch reject 不崩潰仍渲染殼層+空狀態·空 turbines 無按鈕無 fetch）。
  - ✅ **眉角**：WT###（如 WT001）同時出現在選擇器按鈕/摘要卡/時間線欄→摘要與時間線斷言改用 distinctive total 數字/by_type pill 文字/事件標題避多元素命中；`turbine_ids` 逗號經 URLSearchParams encode 為 `%2C`→URL regex 同時容忍 `,`/`%2C`；event_type/datetime refetch 用 `countBefore`+`slice`+`waitFor` 確保斷言的是套用後那次。
  - 🔍 **code-reviewer review**：回 **0 must-fix + 4 should-fix + 6 nice-to-have**，**採納 8 / 婉拒 2**：should#1 摘要 test `waitFor` 等的是 mount 即存在的 section heading（恆真）→改等 fetch 產物（total 數字）本身，bare expects 入 async 保護；should#2 `getAllByText('0')` 弱斷言 `>0`→`toHaveLength(3)` 精確；should#3 en Select test 描述列 All 但未驗→補 All option 斷言；should#4 狀態列 test timeline fixture 殘缺欄位（只 id）會觸發 Invalid Date→補完整 ComparisonEvent 欄位；nice#1 補 `載入中…` loading 態（pending fetch）；nice#2 補 `ev.detail` 行內文字；nice#3 補 `_turbine_id` 優先+`—` fallback；nice#5 補 datetime 範圍變更 refetch。**婉拒 2**：nice#4 severity 缺席空 `<span/>` 佔位（無可斷言文字、價值低）；nice#6 farmEvents `slice(0,30)` 截斷（31 筆 fixture 噪音大、純展示細節非 regression 熱點）。採納後 28→32 tests。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **751 passed**（719 baseline + 32 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：render 測試剩餘 untested 元件（MaintenanceHub 439 / FarmSelector 532 / FaultInjectionPanel 555 / ui primitives——接手前先 `ls components/ui/__tests__` 確認哪些已覆蓋）；非 render 方向 M5-2 ChromaDB（🟡）/ M5-5 `/field/` mobile Part B-2（🟡）/ stale PR triage（#30–#68 共 22 筆）。
- **Reference**: [`work-logs/2026-06/2026-06-07-eventcomparisonview-render-tests.md`](work-logs/2026-06/2026-06-07-eventcomparisonview-render-tests.md)

### WMOM-20260607-02 — TrendChartPanel component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-07 完成，第二輪）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；風機詳情頁即時趨勢圖面板，先前零 render 覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-07 第二輪)
- **Completion summary**:
  - ✅ **`components/__tests__/TrendChartPanel.test.tsx`（新，27 tests）+ `TrendChartPanel.tsx` footer 加 `data-testid="trend-footer"`（穩定選取用微 production 變更）**：為 `TrendChartPanel.tsx`（225 行）補 component render 測試。本元件是風機詳情頁的「即時趨勢圖」面板：標題 / 7 個 tag preset 按鈕（預設 power active）/ 自訂 tag 輸入框（逗號分隔）+ 套用 / recharts LineChart / 底部「顯示標籤」列（i18n label）/ mount 兩條 fetch effect（i18n labels + trend）+ 每 2s 輪詢 + unmount clearInterval。
  - ✅ **Mock 策略**：`useTheme` 用真實 ThemeProvider；`recharts` 全 stub 成 marker div（與 CostPage.test 一致，避 jsdom 0 寬度 ResponsiveContainer 噪音）；`global.fetch` 以 `vi.fn` 依 URL 路由（`/api/i18n/tags` 回 tag label 對映、`/trend` 回 `{ data: [...] }`，未預期 URL reject 不靜默吞），helper `installFetch({labels, trendData})` 可逐測覆寫；輪詢/cleanup 專屬測試用 `vi.useFakeTimers()` + `advanceTimersByTimeAsync` 精確驗證。所有 render 以 `await renderPanel(...)` flush 兩條 mount fetch effect。
  - ✅ **覆蓋契約**：標題殼層（zh「即時趨勢圖」/en「Real-time trend」/預設 lang 走 zh）/ preset 按鈕（7 顆 zh+en label·預設 power aria-pressed=true 其餘 false·點選高亮轉移）/ 自訂 tag（placeholder+套用鈕 zh/en·輸入+套用切 tags 清 preset 高亮+footer 反映·自動 trim·空白純逗號 guard 不變更）/ fetch 接線（mount fetch i18n 帶 lang zh/en·mount fetch trend 帶 turbineId+power tags+limit=120·點 preset 觸發帶新 tags 的 trend fetch）/ i18n label 解析 footer（有 label 顯 label·無 label 退 raw tag·部分 label 混合·前綴 zh「顯示標籤」en「Showing」）/ 輪詢 cleanup（每 2s 輪詢一次·unmount clearInterval 不再輪詢）/ 容錯（i18n+trend 皆 reject 不崩潰仍渲染殼層+footer raw tags·trend 缺 data 欄位不崩潰）。
  - ✅ **眉角**：footer 列以「葉節點 div（`children.length===0`）且 textContent 以前綴開頭」matcher 精確抓，避開祖先 div 同 textContent 的多元素命中；自訂 tag trim 驗證同時斷言 footer 文字與送出的 trend fetch URL（`tags=FOO,BAR`），雙重守住 `handleCustomApply`。
  - 🔍 **code-reviewer review**：回 4 must-fix + 5 should-fix + 3 nice-to-have，**採納 8 / 婉拒 2**：must#1 `renderPanel` 補 `lang='zh'` 預設+回傳；must#2 unmount 包 `act` 防 flaky；must#3 footer 加 `data-testid` + 測試改 `getByTestId`（取代脆弱葉節點 predicate）；must#4 空 label 測試加 `waitFor` settle（去恆真命題）；should#5 `aria-pressed` 改 RTL `getByRole({pressed})` 語意查詢；should#6 trim 測試改 `countBefore`+`slice`+`waitFor`；should#8 容錯走 `installFetch` 加 `rejectAll`/`trendBody` 封裝；nice#9 guard 測試補「trend fetch 次數不變」斷言；nice#10/#11 補 turbineId/lang prop 變動 rerender 重 fetch 覆蓋。**婉拒 2**：should#7 recharts mock 補 CartesianGrid/Cell——本元件未 import，mock 應對齊 component 實際 import；nice#12 `WGDC_TrfCoreTmp` 命名——測試正確鏡射元件值，tag 命名是另案。採納後 25→27 tests。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **719 passed**（692 baseline + 27 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：render 測試剩餘 untested 元件（EventComparisonView 332 / MaintenanceHub 439 / FarmSelector 532 / FaultInjectionPanel 555 / 根 `WorkOrderDetailModal.tsx` 315 疑似 stale 重複——另有 `components/workflow/WorkOrderDetailModal.tsx` 已測，接手前先確認哪支實際被引用 / ui primitives）；非 render 方向 M5-2 ChromaDB（🟡）/ M5-5 `/field/` mobile Part B-2（🟡）/ stale PR triage（#30–#68 共 22 筆）。
- **Reference**: [`work-logs/2026-06/2026-06-07-trendchartpanel-render-tests.md`](work-logs/2026-06/2026-06-07-trendchartpanel-render-tests.md)

### WMOM-20260607-01 — UserSwitcher component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-07 完成，第一輪）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；sidebar mock-login 切換器，WMOM-20260510-01 Part B 雙 persona demo 關鍵元件，先前零 render 覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-07 第一輪)
- **Completion summary**:
  - ✅ **`components/__tests__/UserSwitcher.test.tsx`（新，27 tests，純測試零 production 變更）**：為 `UserSwitcher.tsx`（231 行）補 component render 測試。本元件是 sidebar 底部 mock-login 切換器：trigger 鈕顯示目前 user 名+主要 role，向上彈出 dropdown（listbox）列出所有 `is_active` fixture user，點選即切換；目前 user 標 aria-selected + 「使用中/Active」；`dev_mode_only` user 標「dev/dev only」tag；多角（Owner）role 以「 / 」join；無障礙 Escape/click-outside 關閉 + option Enter/Space 選取。
  - ✅ **Mock 策略**：元件 props 僅 `lang`、資料全來自 `useCurrentUser` context → **mock 掉該 hook**（注入 currentUser/availableUsers 含一名停用者驗 `is_active` filter + spy `setCurrentUser`），`useTheme` 用真實 ThemeProvider。provider 本體（localStorage 持久化/fixtures）已由既有 `services/__tests__/mockUsers.test.ts`（20 tests）獨立覆蓋，故 component 測試 mock hook 不犧牲整合保真度。工廠 `makeUser` 結構式滿足 `MockUser`（不用 `as`），衍生 ALICE/BOB/CAROL/OWNER/INACTIVE 五 fixture。
  - ✅ **覆蓋契約**：殼層（trigger aria-haspopup/expanded·名稱+role zh·多角 join·treasury 單角 Carol「財務」·初始不渲染 listbox）/ 展開收合（點開 aria-expanded+listbox·再點收合·listbox aria-label+標頭）/ 選項清單（每 active user 一 option·`is_active=false` filter·aria-selected 反映 currentUser·「使用中」唯一·dev tag 標/不標·role join+email「 · 」附後·email 空不附·`availableUsers=[]` 空陣列展開 0 option）/ 選取接線（click→setCurrentUser+收合·Enter·Space·自選自己仍觸發·Tab 不觸發且維持開）/ 關閉路徑（click-outside body mousedown 關·dropdown 內 mousedown 不關·Escape 關）/ 語系 en（trigger aria-label+role·標頭+aria-label+dev only+Active·多角 join）。
  - ✅ **眉角**：多元素命中防呆——殼層斷言一律 `within(trigger)`、option 斷言一律 `within(listbox)` 或 `closest('[role=option]')` scope；「使用中」用 `getAllByText().toHaveLength(1)` 守唯一；click-outside 用 `fireEvent.mouseDown(document.body)`（body 非 dropdownRef 後代 → contains 回 false → 關閉）。加 inline comment 說明 RTL `getByText` 以 `getNodeText` 只比對直接 text-node、不含巢狀 dev span。
  - 🔍 **code-reviewer review**：回 1 must-fix + 4 should-fix + 2 nice-to-have，**採納 5**：should#2 `clearAllMocks`→`restoreAllMocks` 與 DispatchModal 一致；should#3 補 Carol（treasury 單角）fixture+test 獨立守 `formatRoles` 財務標籤；should#5 補「自選自己 option」test 守無 guard 行為；nice#6 email-empty test 改用 BOB id（與 currentUser 不同）去 isActive 混淆；nice#7 補空陣列 edge case。**婉拒 2**：**must#1 誤判**——指 `getByText('Owner (dev)')` 在 dev_mode_only=true 必拋錯（理由 textContent 含巢狀 span），但 RTL 預設以 `getNodeText` 只比對直接 text-node 子節點、**不含**巢狀 element 內文，實證初版 24 tests 全綠含被點名 3 條（line 220/276/339），若真 throw 整 suite 會 error；should#4 移除冗餘 setCtx 為低價值 churn（顯式列 availableUsers 反而自我說明）。採納後 24→27 tests。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **692 passed**（665 baseline + 27 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：render 測試剩餘 untested 元件（TrendChartPanel 225 recharts / EventComparisonView 332 / MaintenanceHub 439 / FarmSelector 532 / FaultInjectionPanel 555 / ui primitives）；非 render 方向 M5-2 ChromaDB（🟡 需劉老師拍板 chromadb 依賴+向量檔來源）/ M5-5 `/field/` mobile Part B-2（🟡 需劉老師拍板現場工程師身分/完工流程）/ stale PR triage（#30–#68 共 22 筆）。
- **Reference**: [`work-logs/2026-06/2026-06-07-userswitcher-render-tests.md`](work-logs/2026-06/2026-06-07-userswitcher-render-tests.md)

### WMOM-20260606-08 — AnnualBudgetPanel component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-06 完成，同日第八輪）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；A9 年度預算面板，MonthlyReportPanel 姊妹面板，同樣**直接餵 M6-6「第一份自動月報 / 預算交業主」** deliverable，先前本面板本體零 render 覆蓋——頁面層 ReportsPage 把它 mock 掉、僅 formatters 有單元測試）
- **Owner**: Claude (autonomous worker, session 2026-06-06 第八輪)
- **Completion summary**:
  - ✅ **`components/reporting/__tests__/AnnualBudgetPanel.test.tsx`（新，37 tests，純測試零 production 變更）**：為 `AnnualBudgetPanel.tsx` 補 component render 測試。本面板是 `/admin/reports` 年度預算分頁：選 year + current month（結算邊界）→ Generate → KPI 卡（全年預測/實際合計）+ 12 月 forecast vs actual BarChart + 月份明細表（4 大類成本 + method pill 三態 + 年度合計列）+ PDF 下載。
  - ✅ **依賴隔離**：依賴僅 `useTheme` → ThemeProvider 包裹；純 props-driven，唯一 async 副作用 `onDownloadPdf`（prop 注入 Promise）→ 受控 Promise + `waitFor` 驗下載中態 + 失敗錯誤卡。`Btn`/`Card`/`Field`/`Select`/`Stat`/`StatusPill` 用真實 ui 元件不 mock；**recharts 全 stub 成 marker div**（對齊 CostPage 範式，避 jsdom 0 寬度噪音）。工廠 `makeMonth`/`makeMonths`/`makeData` 結構式滿足型別不用 `as`。
  - ✅ **時間眉角**：預設選「今年 + 本月」依賴 `new Date()`；不用 fake timers（卡死 waitFor polling），改用與元件相同邏輯動態算 `EXPECTED_YEAR`/`EXPECTED_MONTH`（`getMonth()+1`），跨月/跨年穩定。
  - ✅ **DOM scope 眉角**：月份標籤（`1月`/`Jan`）同時出現在「當月 Select 選項」與「明細表 cell」→ row 查詢先 `within(getByRole('table'))` scope 再取 row，避 multi-element error；loading 態因 `Btn` 的 aria-label 固定，以 aria-label 取鈕 + `toHaveTextContent` 驗中間態。
  - ✅ **覆蓋契約**：filter bar（年/當月 Select + Generate·farmId 空 disabled·預設今年+本月·年份 cur-4…cur+1 共 6）/ 生成接線（onGenerate 帶當前選擇·改選年份/當月帶新值·loading「生成中…」+disabled）/ empty state 四態 / KPI（farm/year/method scope 在 KPI header·farmName 空退 farmId·全年預測 €1.23M + 實際 €456.79k 各**恰 2 處** KPI+合計列·notes 條件顯示）/ 圖表（months 非空渲染標題·空陣列不渲染）/ 明細表（4 類別表頭·method pill 三態 actual→實際·partial→當月部分·forecast→預測·各類別成本 row scope·actual_total null **與 undefined** 均退 dash「—」·年度合計列）/ PDF 下載（無 data 無鈕·受控 Promise 驗下載中態恢復·失敗錯誤卡）/ 雙 error 獨立 / 語系（en filter/按鈕/KPI/表格/圖表標題·method pill 三態英文·空狀態英文）。
  - 🔍 **code-reviewer review**：回 2 must-fix + 3 should-fix + 3 nice-to-have，**採納 6**：must#1 KPI 年份斷言假綠（裸 `getByText('2026')` 誤命中年份 Select 的 `<option>2026</option>` 而非 KPI 卡）→ 改以 farm span 的 `closest('div')` scope 到 KPI header + `toHaveTextContent` 精確守住；must#2 `getAllByText(...).length >= 1` 過鬆 → 改 `toHaveLength(2)` 同時守 KPI Stat + 合計列兩渲染點；should#3 補 method pill en 三態（Partial/Forecast，原只測 Actual）；should#4 補 `actual_total: undefined`（欄位 omit）退 dash 路徑；should#5 補 null-guard 註解與姊妹測試一致；nice#7 補 en empty state 引導文字。**婉拒 2**（nice#6 vi.fn generic 形式提醒非問題；nice#8 forecast_by_category 缺 key 防禦路徑低價值）。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **665 passed**（628 baseline + 37 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：render 測試剩餘 untested 元件（UserSwitcher 231 / FarmSelector 532 / EventComparisonView 332 / MaintenanceHub 439 / FaultInjectionPanel 555 / TrendChartPanel recharts 重元件 / ui primitives）；非 render 方向 M5-2 ChromaDB（需劉老師拍板 chromadb 依賴+向量檔來源）/ M5-5 `/field/` mobile Part B-2（需劉老師拍板現場工程師身分/完工流程）/ stale PR triage（#30–#68 共 22 筆）。
- **Reference**: [`work-logs/2026-06/2026-06-06-annualbudgetpanel-render-tests.md`](work-logs/2026-06/2026-06-06-annualbudgetpanel-render-tests.md)

### WMOM-20260606-07 — MonthlyReportPanel component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-06 完成，同日第七輪）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；A9 月報生成面板，**直接餵 M6-6「第一份自動月報交業主」** deliverable，先前本面板本體零 render 覆蓋——頁面層 ReportsPage 把它 mock 掉、僅 formatters 有單元測試）
- **Owner**: Claude (autonomous worker, session 2026-06-06 第七輪)
- **Completion summary**:
  - ✅ **`components/reporting/__tests__/MonthlyReportPanel.test.tsx`（新，33 tests，純測試零 production 變更）**：為 `MonthlyReportPanel.tsx`（357 行）補 component render 測試。本面板是 `/admin/reports` 月報分頁：選 year/month → Generate → KPI 5 卡 + 4 大類成本明細表 + HTML iframe 預覽 + PDF 下載；filter bar farmId 空則 disabled、預設選上個月、generate/download 兩 error 各自獨立區塊。
  - ✅ **依賴隔離**：依賴僅 `useTheme` → ThemeProvider 包裹即可；純 props-driven，唯一 async 副作用 `onDownloadPdf`（prop 注入 Promise）→ 受控 Promise + `waitFor`/`findBy` 驗下載中態 + 失敗錯誤卡。`Btn`/`Card`/`Field`/`Select`/`Stat` 用真實 ui 元件不 mock（驗整合輸出）。工廠 `makeKpi`/`makeCategory`/`makeCost`/`makeData` 結構式滿足型別不用 `as`。
  - ✅ **時間眉角**：預設選「上個月」依賴元件內部 `new Date()`。初版誤用 `vi.useFakeTimers()` 固定系統時間 → fake timers 卡死 `waitFor`/`findBy` polling（5 個 async 測試 timeout）。改為**不 fake timers**、在測試裡用與元件相同邏輯動態算期望年/月（`EXPECTED_YEAR`/`EXPECTED_MONTH`），跨月跑也穩定（runner TZ 由 vitest.config 固定 UTC）。
  - ✅ **覆蓋契約**：filter bar（年/月 Select + Generate·farmId 空 disabled·非空 enabled·預設上月·年份 cur-4…cur+1）/ 生成接線（onGenerate 帶當前選擇·改選帶新值·loading 顯示「生成中…」+disabled）/ empty state 四態（未生成顯示·loading·有 data·error 各不顯示）/ KPI 5 卡格式化（總成本 €1.23M·確認比例 73.2%·完工 8 `within` scope·平均 4.50 h·可用率 96.1%）+ header（風場名·年月 zero-pad·產出時間 T→空白 slice19·farmName 空退 farmId）/ 成本表（4 大類繁中 label+合計列·合計三欄格式化·每類別 row `within` scope 三欄·非數字退 dash「—」）/ PDF 下載（無 data 無鈕·有 data 顯示·點下載帶 year+month·受控 Promise 驗下載中態恢復·失敗錯誤卡）/ 雙 error 獨立（generate error 卡·generate+download 同時各自顯示·再次生成清舊 download error）/ HTML preview（html 空不渲染·非空渲染 srcDoc+`sandbox=""` XSS 防護）/ 語系（lang=en 按鈕/標籤/空狀態·KPI+成本表英文標題+欄表頭·英文月名）/ KPI NaN 降級不 crash。
  - 🔍 **code-reviewer review**：回 3 must-fix + 4 should-fix + 3 nice-to-have，**採納 8**：must#2 `.closest('tr')!` 改 `expect(...).not.toBeNull()` + `as HTMLElement`（不靠 `!` 吞 null、結構變更給有意義失敗訊息）；must#3 download 中間態 `waitFor` 內每次重查按鈕（避快取舊 DOM 參考 re-render 後成 stale node）；should#4 `getByText('8')` 以 `within` 鎖定「完工工單」Stat 容器（避裸數字撞欄位）；should#5 移除無用 `farm_name: null` override（header 只讀 farmName prop）；should#6 同步呼叫 `onDownloadPdf` 去掉多餘 `waitFor`；should#7 補 `getMonth()` 0-indexed 換算註解；nice#8 加 KPI NaN edge case test；nice#9 補 en 欄表頭 Estimated/Confirmed 斷言。**婉拒 2**：must#1（regex `getByText` 多元素拋錯）為**誤判**——`getByText` 用 `getNodeText`（只取直接 text 子節點）非 `textContent`，父容器不命中，suite 實跑 33 全綠；nice#10（unhandled rejection 警告）未觀察到、catch 同步掛載。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **628 passed**（595 baseline + 33 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **給劉老師 follow-up（非阻塞）**：MonthlyReportPanel 對 KPI 降級資料（`average_repair_hours=NaN` / 比例 NaN）目前無 guard，會直接輸出「NaN h」「NaN%」（本輪以 test 守住現行行為）；若真資料偶有 SCADA 異常欄位，未來可在 `fmtMoneyDecimal`/`fmtPct`/`.toFixed` 層補 NaN→「—」fallback。
- **下次續做**：render 測試剩餘 untested 元件（AnnualBudgetPanel 姊妹面板 396 行 / UserSwitcher 231 / EventComparisonView 332 / MaintenanceHub 439 / FarmSelector 532 / FaultInjectionPanel 555 / TrendChartPanel recharts 重元件 / ui primitives）；非 render 方向 M5-2 ChromaDB（需劉老師拍板 chromadb 依賴+向量檔來源）/ M5-5 `/field/` mobile Part B-2（有設計歧義需劉老師拍板現場工程師身分/完工流程）/ stale PR triage（#30–#68 共 22 筆）。
- **Reference**: [`work-logs/2026-06/2026-06-06-monthlyreportpanel-render-tests.md`](work-logs/2026-06/2026-06-06-monthlyreportpanel-render-tests.md)

### WMOM-20260606-06 — DispatchModal component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-06 完成，同日第六輪）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；「AI 故障診斷 → 派工」確認對話框，與上輪 TurbineDetail onDispatch 接點直接相關，先前無任何測試覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-06 第六輪)
- **Completion summary**:
  - ✅ **`components/__tests__/DispatchModal.test.tsx`（新，21 tests，純測試零 production 變更）**：為 `DispatchModal.tsx`（194 行）補 component render 測試。本元件是「AI 故障診斷 → 派工」流程的確認對話框，自 TurbineDetail AI 診斷卡（onDispatch）或風場總覽觸發、於 App.tsx 掛載：header 標題「Dispatch Technician」+✕、目標風機名+狀態、AI fault analysis `<pre>` 卡、可用技師清單（僅 ON_DUTY 入選、逐張可點 aria-pressed、無人值班→警告卡）、footer Cancel + Confirm dispatch（未選 disabled）。是 detail modal 系列中**最單純**的一支（純 props-driven、無 fetch/async/lang prop）。
  - ✅ **依賴隔離**：依賴僅 `useTheme` → render wrapper 包 `ThemeProvider` 即可；`Btn`/`Card`/`StatusPill` 用真實 ui 元件不 mock（驗整合輸出）。無 fetch/timer/async callback，故不需 stubFetch/fake timer/await act 收尾。工廠 `makeTurbine`/`makeTech` 結構式滿足型別不用 `as`。
  - ✅ **覆蓋契約**：殼層靜態（dialog role+aria-modal·標題 heading·Close aria-label·目標風機名+狀態·AI fault analysis `<pre>` 原樣字串·區塊標題）/ 技師清單（只列 ON_DUTY 過濾 OFF_DUTY/DISPATCHED·每卡姓名+ON DUTY pill `within` scope·無 ON_DUTY 警告卡·空陣列警告卡·初始 aria-pressed=false·點選→true·改選互斥）/ Confirm gating+callback（未選 disabled·選後可按·`onConfirm(turbineId,technicianId,faultAnalysis)` 原樣透傳 `toHaveBeenCalledWith(42,9,text)`+不自動 onClose·無技師 disabled·id=0 falsy guard 邊界）/ 四關閉路徑（遮罩→onClose·內容點擊 stopPropagation 不關·✕·Cancel）。
  - 🔍 **code-reviewer review**：回 3 must-fix + 4 should-fix + 2 nice-to-have，採納 4：① dead `beforeEach` import 移除；② 新增 id=0 falsy guard 邊界 test（卡視覺選中 aria-pressed=true 但 Confirm 維持 disabled，守住兩 guard 一致行為）；③ `getByText('ON DUTY')` → `getByText(TechnicianStatus.ON_DUTY)` 與 enum 同步；④ Confirm 後補 `expect(onClose).not.toHaveBeenCalled()`。婉拒 5（遮罩/stopPropagation 已由 test pair 雙向覆蓋、regex partial match 為刻意、'FAULT' 碰撞投機、2 nice-to-have 低價值）。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **595 passed**（574 baseline + 21 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **給劉老師 follow-up（非阻塞）**：DispatchModal id=0 falsy guard 小瑕疵——技師 id=0 時卡顯示「已選中」卻按不下 Confirm（視覺/行為不一致）；實務技師 id 從 1 起不影響現況，若未來改 0-indexed 應改 guard 為 `!== null`。
- **下次續做**：render 測試剩餘 untested 元件（UserSwitcher / EventComparisonView / reporting 子面板 MonthlyReportPanel·AnnualBudgetPanel / MaintenanceHub / FarmSelector / FaultInjectionPanel / TrendChartPanel / ui primitives）；非 render 方向 M5-2 ChromaDB（需劉老師拍板 chromadb 依賴+向量檔來源）/ M5-5 `/field/` mobile Part B-2 / stale PR triage（#30–#68 共 22 筆）。
- **Reference**: [`work-logs/2026-06/2026-06-06-dispatchmodal-render-tests.md`](work-logs/2026-06/2026-06-06-dispatchmodal-render-tests.md)

### WMOM-20260606-05 — TurbineDetail component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-06 完成，同日第五輪）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；本系列至今最大元件 1056 行、monitoring 風機詳情頁，先前零 component 測試覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-06 第五輪)
- **Completion summary**:
  - ✅ **`components/__tests__/TurbineDetail.test.tsx`（新，49 tests，純測試零 production 變更）**：為 `TurbineDetail.tsx`（1056 行）補 component render 測試。本元件是 `/admin` 風機詳情頁（A · Calm Operator 改版）：PageHeader 麵包屑+機名·TurState label+狀態 pill+Curtail/Stop/Inspect actions、故障 banner（僅 activeFaults 非空才渲染）、4 hero 數字（Power/Wind/RPM/Gen °C）、左欄即時趨勢 4 通道+子系統健康 8 格+明細 8 tabs+詳細趨勢（TrendChartPanel）、右欄 OperatorControlCard（6 指令+限載+每 3s 輪詢 control status）+最近事件+AI 故障診斷（僅 FAULT 才渲染）。
  - ✅ **外部依賴隔離**（本元件比先前 detail modal 多 3 種外部副作用）：`useTheme`→ThemeProvider 包裹；`analyzeTurbineFault`（services/geminiService）→ `vi.mock` 注入 `mockAnalyze` spy（避免真打 Gemini，`beforeEach` reset+預設 resolve、個別測試 `mockResolvedValueOnce`/`mockRejectedValue` 覆寫）；`TrendChartPanel`（recharts+多支 fetch 重元件）→ `vi.mock` 換輕量 stub div（帶 `data-turbine`/`data-lang`，只驗接線）；`global.fetch` → `stubFetch(status)` helper 接管 control GET/POST（回 spy 斷言 body）。
  - ✅ **flakiness 對策**：所有 render 以 `await renderDetail`（內部 `act(async)` 包 render+flush microtask）收尾 → 消「state update not wrapped in act()」警告；3s 輪詢+2s 清訊息用 **real timer**（快速測試<1s 內不二次觸發）+ `afterEach(cleanup)` 卸載 clearInterval + `vi.restoreAllMocks()`。
  - ✅ **覆蓋契約**：殼層/header（機名·TurState label·未知→「State {n}」fallback·返回鈕 aria-label+onBack·三 action 按鈕·狀態 pill 四態·室外溫/風向 sub·lang=en 殼層+actions+breadcrumb）/ hero 4 數字+genStatorTemp1 缺漏退 temperature / 故障 banner（無故障不渲染·嚴重度%+phase·tripped→TRIPPED·alarms 逐筆 type+desc）/ 子系統健康 8 格（`within(healthCard)` scope）+明細 8 tab 切換+缺值「—」fallback+lang=en / TrendChartPanel padding 接線（WT007·id=12→WT012·lang）/ OperatorControlCard（GET padding id·6 指令+限載鈕·status-driven 5 pill：定檢·手動停機·緊急停機·限載+解除鈕·shutdown_cause 非 idle vs idle 不顯示·指令/限載 POST body：start/emergency_stop/service_on/parseFloat/空→null/解除→null+OK 訊息 pill）/ 最近事件 4 態（併網中·待機·高風速>12·無事件 placeholder）/ AI 診斷卡（非 FAULT 不渲染·FAULT 自動分析+結果回填·重新分析二次呼+更新·失敗→錯誤訊息·有結果無 WO→派遣鈕呼 onDispatch(turbine,result)·有 activeWorkOrder→工單處理中 pill 取代派遣鈕·lang=en）。
  - ✅ **實作眉角**：① 3 處 `getByText` 撞重複文字 →（a）IDLE「待機」header pill 與最近事件並存（b）hero 值 2.34/8.5/95 與 live-trends 通道 cur 同值（c）健康卡「發電機/變頻器」label 與明細 tab 按鈕同字 → 對策 (a)(b) 改 `getAllByText().length>0`、(c) 以 `within(healthCard)` scope（`screen.getByText('子系統健康').parentElement`）；② `vi.fn<[Args],Ret>()` 雙型別參數本 vitest 版不支援（TS2558）→ 改 `vi.fn<(t)=>Promise<string>>()` 函式型別式。工廠 `makeTurbine`/`makeFault`/`makeWorkOrder` 結構式滿足型別不用 `as`。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **574 passed**（525 baseline + 49 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：render 測試剩餘大元件（`FieldPage` 系列 / `KnowledgePage` / monitoring 其他面板）；detail modal（WorkOrder/MaterialRequest）+ wizard（WorkOrder/MaterialRequest）+ 列表面板 + TurbineDetail 已覆蓋。非 render 方向 M5-2 ChromaDB（需劉老師拍板 chromadb 依賴+向量檔來源）/ M5-5 `/field/` mobile Part B-2（my work orders·completion）/ stale PR triage（#30–#68 共 22 筆 pre-flywheel draft）。
- **Reference**: [`work-logs/2026-06/2026-06-06-turbinedetail-render-tests.md`](work-logs/2026-06/2026-06-06-turbinedetail-render-tests.md)

### WMOM-20260606-04 — MaterialRequestDetailModal component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-06 完成，同日第四輪）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；領料單狀態機 transition modal，WorkOrderDetailModal 姊妹元件，先前無任何測試覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-06 第四輪)
- **Completion summary**:
  - ✅ **`components/workflow/__tests__/MaterialRequestDetailModal.test.tsx`（新，42 tests，純測試零 production 變更）**：為 `MaterialRequestDetailModal.tsx`（902 行）補 component render 測試。本元件是 `/admin/workflow` 領料單詳情 + 狀態機 transition 控制 modal：依 `materialRequest.status` 顯示對應 footer action（submit_for_approval / dispatch / receive / close / cancel / createReturn），點按開 collapsible inline form 收必填欄位 → 呼對應 callback → 成功 patch 本地 MR + 收 form / 失敗回填錯誤卡；receive form 自動以 estimated_qty 預填 + 提交前驗證非負整數；return form 組裝 `CreateMaterialReturnPayload`。是前一輪 WorkOrderDetailModal（PR #90）的姊妹 detail modal。
  - ✅ **Mock 策略**：本元件不打 fetch、不依賴自訂資料 hook；依賴僅 `useTheme`（ThemeProvider）+ `useCurrentUser`（UserProvider）→ render wrapper 雙層包裹；6 個 transition callback 由 prop 傳入；`beforeEach` 清 localStorage 讓 UserProvider fallback 到 DEFAULT_USER（Alice Chen），各 transition 的 actor_id / returned_by fallback 斷言用 `DEFAULT_USER.id`。`makeItem` / `makeMR` 工廠結構式滿足型別（不用 `as`）；`resolveWith(base,patch)` 產回傳帶 status 變化 mock 驗成功後本地狀態更新。
  - ✅ **覆蓋契約**：殼層/靜態（dialog aria-label·h2 標題·business_key·status pill·關聯工單尾碼有 vs 無·timeline grid Asia/Taipei +8 格式 vs 未發生 dash·items table 有值 vs 缺漏 fallback `…item_id.slice(-12)`·(料件已不在主檔)·actual_qty 有值·cancel_reason 卡·reject_reason 卡·lang=en）/ status-driven 9 態（draft·awaiting_approval·approved·dispatched·received·used·closed·cancelled·rejected）/ submit·dispatch·close 確認流程（開→確認→callback(id,actor)·成功狀態更新·form open footer 鎖定·失敗錯誤卡不收合·submitting 中態 disabled·form 取消不呼）/ cancel（空·純空白 disabled·填→trim）/ receive（預填 estimated_qty·編輯·負數·空 NaN 驗證錯誤不呼·0 合法·多 item record）/ return（未選 disabled·payload trim·數量<1 disabled·空 note→null·失敗錯誤卡）/ 關閉路徑（backdrop·stopPropagation·footer Close·header ✕·lang=en）。
  - ✅ **實作眉角**：① 與 WorkOrderDetailModal 不同，本元件 footer 開啟鈕與 form 提交鈕 aria-label 互不相同（footer「派發」vs form「確認派發」）→ 多數直接 getByRole，**不需** formSubmit parentElement scope helper；② 唯一重複「關閉」（header ✕ + footer Close）→ `footerClose()` 以 getAllByRole 取最後一個（footer）、header ✕ 取第一個；③ `…${slice}` fallback 因「…」與 slice 屬不同 text node → 斷言改 substring regex；④ submitting 中態以受控 Promise 斷言中間態 + 收尾 `act(resolve)` 收 form 避免 act 警告。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **525 passed**（481 baseline + 44 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：`TurbineDetail`（1056，monitoring 大元件，需 mock 即時資料）；detail modal 系列（WorkOrder / MaterialRequest）已覆蓋完畢。非 render 方向 M5-2 ChromaDB（需劉老師拍板 chromadb 依賴 + 向量檔來源）/ stale PR triage（#30–#68 共 22 筆 pre-flywheel draft）。
- **Reference**: [`work-logs/2026-06/2026-06-06-materialrequestdetailmodal-render-tests.md`](work-logs/2026-06/2026-06-06-materialrequestdetailmodal-render-tests.md)

### WMOM-20260606-03 — WorkOrderDetailModal component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-06 完成，同日第三輪）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；工單狀態機 transition modal，detail modal 系列第一個，先前無任何測試覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-06 第三輪)
- **Completion summary**:
  - ✅ **`components/workflow/__tests__/WorkOrderDetailModal.test.tsx`（新，42 tests）**：為 `WorkOrderDetailModal.tsx`（933 行）補 component render 測試。本元件是 `/admin/workflow` 工單詳情 + 狀態機 transition 控制 modal：依 `work_order.status` 顯示對應 action 按鈕（draft→派工 / dispatched→開始作業 / in_progress→新增進度·完工 / awaiting_signoff→駁回 / closed→重開 + cancel 規則），點按開 collapsible inline form 收必填欄位 → 呼對應 callback（7 個 transition：dispatch/start_work/progress/finish/reject/cancel/reopen）→ 成功 patch 本地 WO + 收 form、失敗回填錯誤卡，含 offshore farm start_work 強制 weather_window_id 分支。是前份 handoff 點名的「detail modal」系列第一個。
  - ✅ **Mock 策略**：本元件不打 fetch、不依賴自訂資料 hook；依賴僅 `useTheme`（ThemeProvider）+ `useCurrentUser`（UserProvider）→ render wrapper 雙層包裹；7 個 transition callback 由 prop 傳入全部 `vi.fn().mockResolvedValue(makeWO(...))`；`beforeEach` 清 localStorage 讓 UserProvider fallback 到 DEFAULT_USER（Alice Chen）使 dispatch assignee fallback 斷言穩定。`makeWO` 工廠結構式滿足 `WorkOrderResponse`（不用 `as`，overrides 末尾 spread）；`resolveWith(base,patch)` 產「回傳同單帶 status 變化」mock 驗成功後本地狀態更新。
  - ✅ **覆蓋契約**：殼層/靜態（dialog aria-label·h2 標題·business_key·turbine·typeLabel·detail grid 有值 vs —·source alarm —·description·progress_notes 空不渲染 vs 有值計數+內容·完工摘要 closed·cancel/reject/reopen 原因卡·awaiting_signoff 待簽核提示·lang=en）/ status-driven 按鈕可見性（draft·dispatched·in_progress·awaiting_signoff 無取消·closed·reopened 6 態）/ dispatch form（空 assignee→fallback currentUser.id·已有 assignee 留空→既有·輸入 trim·成功本地狀態更新「已派工」·失敗錯誤卡且 form 不收合·submitting「派工中…」disabled）/ start_work form（onshore→onStartWork(id,false)·offshore 空 weather window Start disabled·填值→(id,true,wwid) trim）/ progress·finish（progress 空 disabled·填→onUpdateProgress trim·finish 空工時驗證錯誤不呼·填→onFinish 完整 payload trim·null 空值·followup_needed→額外欄位）/ reject·cancel·reopen（各空 reason disabled·填→對應 callback(id,reason)）/ 關閉路徑（backdrop→onClose·content stopPropagation 不關·footer Close→onClose）。
  - ✅ **實作眉角**：① 多個 footer 開啟按鈕與 form 提交按鈕 **aria-label 同字串**（駁回/開始作業/重開/取消工單）→ getByRole 多重命中 → 抽 `formSubmit(cancelName,submitName)` helper，以 form 內唯一 Cancel/返回 鈕的 `parentElement` 同層容器 `within(...)` scope 提交鈕；② footer Close 與 header ✕ 皆 aria-label「關閉」→ `getAllByRole` 取最後一個；③ submitting 中態以受控 Promise（手動 resolve）斷言中間態 + 收尾 `act(resolve)` 讓 form 收合避免 act 警告。
  - 🔧 **附帶 production 修正**（review must-fix）：finish 驗證 `!actualHours` → `!actualHours.trim()`，避免「只敲空白」的 `actual_hours` 被 `Number('   ')=0` 當成 0 工時靜默送出（與全 codebase 其他欄位 `.trim()` 慣例一致），補純空白 regression test。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **481 passed**（439 baseline + 42 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：`MaterialRequestDetailModal`（902，另一 detail modal，需 mock 多 action callback + 狀態機 tab）/ `TurbineDetail`（1056）；非 render 方向 M5-2 ChromaDB（需劉老師拍板 chromadb 依賴 + 向量檔來源）/ stale PR triage（#30–#68 共 22 筆 pre-flywheel draft）。
- **Reference**: [`work-logs/2026-06/2026-06-06-workorderdetailmodal-render-tests.md`](work-logs/2026-06/2026-06-06-workorderdetailmodal-render-tests.md)

---

### WMOM-20260606-02 — CreateMaterialRequestWizard component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-06 完成，同日第二輪）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；領料單 tab「建立領料單」3 步精靈，本系列第二個多步驟 wizard，首次需 mock 自訂 hook + cart 增刪 + confirm 守門關閉，先前無任何測試覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-06 第二輪)
- **Completion summary**:
  - ✅ **`components/workflow/__tests__/CreateMaterialRequestWizard.test.tsx`（新，41 tests）**：為 `CreateMaterialRequestWizard.tsx`（690 行）補 component render 測試。本元件是 `/admin/workflow` 領料單 tab 的「建立領料單」3 步精靈（Step 1 選關聯工單 → Step 2 左右 split 料件 picker + cart → Step 3 檢閱 + 送出）。是本系列第二個多步驟 wizard，**首次引入需 mock 自訂 hook（`useInventoryItems`，async picker 來源）** + cart 增刪同步 availableItems + `window.confirm` 守門的 backdrop 關閉路徑。以 `vi.hoisted` + `vi.mock` 注入可控 inventory 狀態（items/loading/error/refresh），`beforeEach` 重設預設 items 並重建 refresh spy；render wrapper 僅需 ThemeProvider（不依賴 useCurrentUser，requesterId 由 prop 傳入）。`makeItem/makeWorkOrder` 工廠結構式滿足型別（不用 `as`）。
  - ✅ **覆蓋契約**：殼層（dialog aria-label + h2 標題 zh/en 不外洩中文 / step indicator「第 N 步 / 共 3 步」/ footer 鈕各 step 出現規則）/ Step 1（「不關聯工單」預設選中·closed/cancelled filter·business_key 降冪排序·空清單提示卡 zh/en·preselectWorkOrderId 預選·點工單卡 aria-pressed 切換·Step 1 Next 無 gating）/ Step 2（進入呼 inv.refresh·清單 sku/name/N·U·R 庫存·below_safety→Low pill·loading/empty/error 態·加入移到 cart 並從左側消失·移除回左·qty 夾限 min 1·stock kind 三選項·canNext2 gating·Back）/ Step 3（summary 反映工單 business_key·無關聯→（無）·料件數·每行 sku·name×qty unit·庫存類型）/ 送出（buildRequest 序列化：farm_id·requester_id·無關聯→work_order_id null·items·qty/stock_kind 修改反映·submitting 中態「建立中…」+disabled·reject→⚠ 錯誤卡+不 onClose+鈕回復）/ 關閉路徑（✕·取消直呼 onClose 不彈 confirm·遮罩空 cart 直接關·遮罩有 cart 走 window.confirm OK→關 / Cancel→不關·content stopPropagation 不關）。
  - ✅ **實作眉角**：① 送出鈕 accessible name 恆為 aria-label「建立領料單」→ submitting 中態以 `findByText('建立中…').closest('button')` 驗；② backdrop 守門以 `vi.spyOn(window,'confirm')` 控回傳；③ ✕/取消鈕綁 `onClose` 直呼（非 handleBackdropClick）→ 即使 cart 有料件也不彈 confirm，為獨立契約測試。
  - ⚠️ **踩雷（已修）**：`makeWorkOrder` 初版結尾漏 `...overrides` spread → 所有 work order fall back 成 default（WO-2026-001），導致 5 個依賴多工單區分的 test 失敗；`tsc` 不報錯（overrides 僅未用 param）。靠「降冪排序」value-discriminating test 抓出。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **438 passed**（398 baseline + 41 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：detail modal（WorkOrderDetailModal 933 / MaterialRequestDetailModal 902，需 mock 多 action callback + 狀態機 tab）/ TurbineDetail（1056）；非 render 方向 M5-2 ChromaDB（需劉老師拍板 chromadb 依賴 + 向量檔來源）/ stale PR triage（#30–#68 共 22 筆 pre-flywheel draft）。
- **Reference**: [`work-logs/2026-06/2026-06-06-creatematerialrequestwizard-render-tests.md`](work-logs/2026-06/2026-06-06-creatematerialrequestwizard-render-tests.md)

---

### WMOM-20260606-01 — CreateWorkOrderWizard component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-06 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；工單 tab「建立工單」3 步精靈，本系列首個多步驟 wizard 形態，先前無任何測試覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-06)
- **Completion summary**:
  - ✅ **`components/workflow/__tests__/CreateWorkOrderWizard.test.tsx`（新，32 tests）**：為 `CreateWorkOrderWizard.tsx`（466 行）補 component render 測試。本元件是 `/admin/workflow` 工單 tab 的「建立工單」3 步精靈（Step 1 選風機 → Step 2 工單細節 → Step 3 派工+工時 → 送出），是四個未測 workflow 元件中**最小最自包含**（不依賴 useCurrentUser，僅需 ThemeProvider），引入本系列尚未覆蓋的**多步驟 wizard 形態**（step machine + 逐步 gating + buildRequest 序列化 + async 送出）。`makeTurbine` 工廠結構式滿足 `TurbineData`（不用 `as`）；`selectTurbine/gotoStep2/gotoStep3` 步驟導覽 helper。
  - ✅ **覆蓋契約**：殼層（dialog aria-label + h2 標題 zh/en 不外洩中文 / step indicator「第 N 步 / 共 3 步」vs「Step N of 3」/ footer 鈕在各 step 出現規則）/ Step 1（空列表提示卡 zh/en·name localeCompare 排序·FAULT ⚠ 有無·功率風速 toFixed·未選 Next disabled→選後啟用+aria-pressed·preselectTurbineId 預選解鎖）/ Step 2（欄位齊備+step indicator 更新·title|description gating 任一空 disabled+純空白 trim 後不算·Back 回 Step 1 保留已選風機·type/priority Select 完整選項）/ Step 3（派工欄位+建立鈕無下一步·summary 卡反映風機·類型·標題·crew_size 夾限 >20→20·<1→1）/ 送出（完整 request：trim 值+空選填送 null+estimated_hours `Number` 轉型·estimated_hours 空→null+source_alarm_code·assignee trim 值·submitting 中態文字「建立中…」+disabled·onSubmit reject→⚠ 錯誤卡+不 onClose+鈕回復可按）/ 關閉路徑（遮罩·✕·取消→onClose·content stopPropagation 不 onClose）。
  - ✅ **實作眉角**：① 送出鈕 accessible name 恆為 aria-label「建立工單」（aria-label 蓋過可見文字）→ submitting 中態不能用 `getByRole('button',{name:'建立中…'})`，改 `findByText('建立中…').closest('button')`；② RTL `getByText` 比對元素「直接 text node」串接（getNodeText），summary 類型行 `{typeLabel} ·{StatusPill}` 會被拆成「故障維修 ·」→ 改 `toHaveTextContent` 子字串斷言。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **398 passed**（366 baseline + 32 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：CreateMaterialRequestWizard（690，另一多步驟 wizard）/ detail modal（WorkOrderDetailModal 933 / MaterialRequestDetailModal 902，需 mock 多 callback）/ TurbineDetail（1056）；非 render 方向 M5-2 ChromaDB（需劉老師拍板 chromadb 依賴 + 向量檔來源）/ stale PR triage（#30–#68 共 22 筆 pre-flywheel draft）。
- **Reference**: [`work-logs/2026-06/2026-06-06-createworkorderwizard-render-tests.md`](work-logs/2026-06/2026-06-06-createworkorderwizard-render-tests.md)

---

### WMOM-20260605-08 — InventoryDetailDrawer component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-05 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；庫存料件詳情 drawer，含 async lazy-load lifecycle + 內嵌有狀態 adjust dialog，先前無任何測試覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-05)
- **Completion summary**:
  - ✅ **`components/workflow/__tests__/InventoryDetailDrawer.test.tsx`（新，21 tests）**：為 `InventoryDetailDrawer.tsx`（478 行）補 component render 測試。本元件是庫存頁右側 480px 滑出的料件詳情 drawer（identity / stocks / metadata / audit log），含本系列尚未覆蓋的 **async lifecycle**（mount useEffect → `loadAdjustments(item.id)` → logs/loading/error 三態、Refresh 再拉、adjust 成功 reload）+ **內嵌另一個有狀態 dialog**（`InventoryAdjustmentDialog`，z=300）。render wrapper **同包 ThemeProvider + UserProvider**（內嵌 dialog 依賴 useCurrentUser），`beforeEach` 清 `localStorage`；`settleInitialLoad` helper 集中 await mount lazy load 結算，避免 async setState 洩漏觸發 act 警告。`makeItem/makeLog/makeResult` 工廠結構式滿足型別（不用 `as`）。
  - ✅ **覆蓋契約**：dialog/關閉鈕 aria-label（zh「料件詳情」「關閉抽屜」vs en「Inventory item detail」「Close drawer」不外洩 zh）+ header sku·name / 庫存分項三欄（new/used/repairing label + qty，scope 進「庫存分項」Card 避誤命中 audit row 同 label）/ 可用總計·安全庫存 / below_safety=true→LOW pill·false→無 pill / metadata（unit·unit_cost·warehouse_id 末8碼 `…12345678`·description 空→「（無）」·四時間欄 `fmtDateTime` Asia/Taipei +8 換算驗算）/ audit log（mount 即以 item.id 呼 `loadAdjustments` 一次·空→「尚無異動紀錄。」+ header(0)·有 log→AuditRow `+5 全新`/`-2 良品`+reason+actor 末8碼+計數(2)·note 有無分支·reject→⚠ 錯誤卡且不顯空狀態）/ Refresh 鈕→`loadAdjustments` 再呼(2) / 內嵌 dialog（點「+ 調整庫存」→ 兩 dialog aria-label 並存·送出→`onAdjust` 收 `(item.id, payload)`+成功 reload `loadAdjustments`(2)）/ 關閉路徑（遮罩·✕→onClose；content wrapper + 子孫 stopPropagation 不 onClose）。
  - ✅ **code-reviewer 採納 2 must-fix + 2 should-fix + 1 nice-to-have**：must-fix（① `settleInitialLoad` 語意不完整只等 call 不等 setState flush → 改為再等 Refresh 鈕文案回「重新整理」確保 `setLogsLoading(false)` flush + lang-aware，去 act 洩漏；② below_safety / note 兩 test 單 `it` 內雙 render + cleanup 時序脆弱 → 各拆兩個獨立 `it`）；should-fix（③ `getStockCard` 的 `parentElement` 耦合 Card DOM + within scope 過寬 → 改 `getStockGrid()` 以 `closest('[style*="grid-template-columns"]')` 精確定位三欄、summary 測試改 screen-level；④ fmtDateTime test 補 last_received_at 斷言）；nice-to-have（⑤ error 態補驗 Refresh 鈕回復可按）。**不採納**：must-fix 3（遮罩 test 原碼已先 settle，reviewer 誤判）/ should-fix 3·4 與 nice-to-have 1·3（說明性或既有 test 已正確）。詳見 work-log。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **366 passed**（345 baseline + 21 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：Create*Wizard（多步驟）/ detail modal（WorkOrderDetailModal 933 / MaterialRequestDetailModal 902，需 mock 多 callback）/ TurbineDetail（1056）；非 render 方向 M5-2 ChromaDB（需劉老師拍板 chromadb 依賴 + 向量檔來源）/ stale PR triage（#30–#68 共 22 筆 pre-flywheel draft）。
- **Reference**: [`work-logs/2026-06/2026-06-05-inventorydetaildrawer-render-tests.md`](work-logs/2026-06/2026-06-05-inventorydetaildrawer-render-tests.md)

---

### WMOM-20260605-07 — InventoryAdjustmentDialog component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-05 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；庫存「手動 +/- 調整」對話框，含 useCurrentUser 依賴 + 即時預覽計算 + async 送出，先前無任何測試覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-05)
- **Completion summary**:
  - ✅ **`components/workflow/__tests__/InventoryAdjustmentDialog.test.tsx`（新，23 tests）**：為 `InventoryAdjustmentDialog.tsx`（339 行）補 component render 測試。本元件是庫存頁「手動 +/- 調整」對話框（選 stock kind → 整數異動量允許負 → 必填原因 → 選填備註 → 送出呼 `useInventory.adjust`）。與 ApprovalActionDialog 同屬「有狀態 + async」對話框，但**多 useCurrentUser 依賴**（送出 payload 帶 actor_id）+ **即時預覽計算**（currentQty±delta=next、負庫存 ⚠409 警告）。render wrapper **同包 ThemeProvider + UserProvider**，`beforeEach` 清 `localStorage` 確保 currentUser 落 `DEFAULT_USER`（actor_id 斷言可預測）。`makeItem/makeLog/makeResult` 工廠結構式滿足型別（不用 `as`）；async 送出以受控 Promise + `waitFor` 收尾（無 act 警告）。
  - ✅ **覆蓋契約**：標題/dialog aria-label（zh 同字串「調整庫存」·en `Adjust inventory` vs `Adjust stock` 可區分且不外洩 zh）+ header 副標 sku·name / 三欄回顧（new/used/repairing label scope 進 grid 避誤命中 + qty）/ delta 預覽（new+1·負號·切 kind 改 currentQty·無效 0/NaN→「—」+ 鈕 disabled）/ 扣負數 ⚠409 警告但鈕仍可按（前端只警告交 backend 拒）/ gating（reason 空 disabled·填入 enabled·僅空白 trim 後仍 disabled）/ 送出空備註→`note=undefined`+`actor_id=DEFAULT_USER.id`+成功 `onAdjusted`+`onClose` / 送出換 kind(used)+負 delta(-3)+有備註→payload 反映+note trim / 拋錯→⚠ 回填且**不** onClose 鈕回復可按 / 拋錯後重試成功→舊錯誤卡清除（守 `setError(null)`）/ submitting 中→「送出中…/Submitting…」+ disabled（zh/en 對稱）/ 關閉路徑（遮罩·✕·取消→onClose；內容 wrapper 本身 + 子孫 stopPropagation 不 onClose）。
  - ✅ **code-reviewer 採納 4 must-fix + 2 should-fix**：must-fix（① `getPreviewCard` 去 `as` 改 null-guard；② 兩 submitting 測試 resolve 後改 await `onClose` 收尾，避免 act 警告洩漏；③ 三欄 grid locator 改 `closest('[style*="grid-template-columns"]')` + instanceof guard，去結構脆弱 + `as`；④ `onAdjusted` 斷言強化為 item.id + log 具體欄位）；should-fix（⑤ 遮罩測試補「overlay=role=dialog 節點」註解；⑥ 補測 `onAdjusted` 省略時送出仍不拋錯，守 optional chain，+1 test）。**不採納**：SF beforeEach 改 setItem（現狀 clear() 正確且簡潔）/ retry 泛型風格 / delta=0 與 NaN「重複」（實走不同分支）/ nice testid（會動產品碼）。詳見 work-log。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **345 passed**（322 baseline + 23 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：InventoryDetailDrawer（478）/ Create*Wizard / detail modal（WorkOrderDetailModal 933 / MaterialRequestDetailModal 902，需 mock dialog）/ TurbineDetail（1056）；非 render 方向 M5-2 ChromaDB（需劉老師拍板 chromadb 依賴 + 向量檔來源）/ stale PR triage（15 筆 pre-flywheel draft）。
- **Reference**: [`work-logs/2026-06/2026-06-05-inventoryadjustmentdialog-render-tests.md`](work-logs/2026-06/2026-06-05-inventoryadjustmentdialog-render-tests.md)

---

### WMOM-20260605-06 — ApprovalActionDialog component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-05 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；簽核流程「最後一哩」對話框，系列首個含 internal state + async 送出的元件，先前無任何測試覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-05)
- **Completion summary**:
  - ✅ **`components/workflow/__tests__/ApprovalActionDialog.test.tsx`（新，24 tests）**：為 `ApprovalActionDialog.tsx`（309 行）補 component render 測試。本元件是 reviewer 從 PendingApprovalPanel 按 通過/駁回 後彈出的確認對話框，與先前覆蓋的三大列表面板 + PendingApprovalPanel（皆純 props）不同——**含 internal state（comment/reason/submitting/error/warning）+ async 送出 + 樂觀關閉 / 錯誤回填**，是 workflow render 測試系列首個「有狀態 + 非同步」元件。`makeStep/makeChain/makePending/makeWO/makeResult` 工廠結構式滿足型別（不用 `as`）；async 送出以受控 Promise + `waitFor` 收尾（無 act 警告）。
  - ✅ **覆蓋契約**：標題/dialog aria-label（mode approve/reject × lang zh/en 含 zh negative leak）/ subject 摘要（workOrder 命中 business_key·turbine·title·priority·status pill·typeLabel，以 `within` scope 精準斷言；vs cache miss fallback subjectTypeLabel·…subjectId8）/ step·chain context（層級 signoffLevelLabel·階段 seq+1/levels.length）/ approve·reject 輸入互斥（簽核備註 Input vs 駁回原因 textarea）/ 送出鈕 gating（approve 恆 enabled·reject reason 空→disabled·僅空白 trim 後仍 disabled）/ 送出 approve（空備註→`onApprove(id,null)`·有備註+workOrder 命中→trim 值·成功 onClose）/ 送出 reject（`onReject(id,reason.trim())`·成功 onClose）/ subject_transition_error→警告卡且**不** onClose 且鈕回復可按 / 送出拋錯→⚠ 回填且**不** onClose 且鈕回復可按 / 拋錯後重試成功→舊錯誤卡清除 / submitting 中→「送出中…/Submitting…」+ disabled（zh/en 對稱防重複送出）/ 關閉路徑（遮罩·✕·取消→onClose；內容 wrapper 本身 + 子孫點擊 stopPropagation 不 onClose）。
  - ✅ **code-reviewer 採納 3 must-fix + 3 should-fix + 1 nice**：must-fix（① en submitting 補 `toBeDisabled`，與 zh 對稱守防重複送出；② stopPropagation 測試改點內容 wrapper 節點本身（最精準），並保留子孫點擊；③ subject_transition_error 後補「鈕回復可按」斷言，半成功狀態使用者可補正）；should-fix（④ 加註 Btn `ariaLabel`→`aria-label` 假設；⑤ 1 個 approve submit 測試改走 workOrder 命中路徑，確認 onClose happy path 與 workOrder 無關；⑥ priority/status 斷言以 `within(summary)` scope 避免誤命中）；nice（⑦ 新增「拋錯→重試成功清除舊錯誤卡」測試，守 `setError(null)` 置於 handleSubmit 開頭的迴歸）。**不採納**：should-fix「工廠抽共用 factories.ts」——會動到已 auto-merged 的 `PendingApprovalPanel.test.tsx`，本 session scope creep，留待專門重構 session。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **322 passed**（298 baseline + 24 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：InventoryAdjustmentDialog（339）/ InventoryDetailDrawer（478）/ Create*Wizard / detail modal（WorkOrderDetailModal 933 / MaterialRequestDetailModal 902，需 mock dialog）/ TurbineDetail（1056）；非 render 方向 M5-2 ChromaDB（需劉老師拍板 chromadb 依賴 + 向量檔來源）/ stale PR triage（22 筆 pre-flywheel draft）。
- **Reference**: [`work-logs/2026-06/2026-06-05-approvalactiondialog-render-tests.md`](work-logs/2026-06/2026-06-05-approvalactiondialog-render-tests.md)

---

### WMOM-20260605-05 — PendingApprovalPanel component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-05 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；`/admin/workflow` 簽核 tab 核心「簽核 signoff」流程主清單，先前無任何測試覆蓋本面板真實渲染）
- **Owner**: Claude (autonomous worker, session 2026-06-05)
- **Completion summary**:
  - ✅ **`components/workflow/__tests__/PendingApprovalPanel.test.tsx`（新，27 tests）**：延續 WorkOrder/MaterialRequest/Inventory 三大列表面板已落地的 render 測試範式（ThemeProvider 包裹 + jest-dom matcher + afterEach cleanup），為 `PendingApprovalPanel.tsx`（270 行）補 component render 測試。本面板為簽核流程主清單（員工/組長/主管/總務各層看「輪到我簽的步驟」按 通過/駁回），與三大列表面板同構之純 props 元件（`items`/`total`/`loading`/`error`/`level`/`subjectType`/`workOrderCache` + 5 callback + `lang`），**無 hook / 無 fetch / 無 internal state** → 測試直接 render + fireEvent + 斷言。`makeStep()`/`makeChain()`/`makePending()`/`makeWO()` 工廠結構式滿足 `SignoffStepResponse`/`SignoffChainResponse`/`PendingSignoffItem`/`WorkOrderResponse`（不用 `as` 強轉）。
  - ✅ **覆蓋契約**：基本渲染 + 語系（zh「我的簽核層級/對象類型/重新整理」+ counter「顯示 1 / 3 筆 組長 待簽」；en「Acting as level/Subject type/Refresh/Showing 1 of 5 pending steps for Supervisor」含 zh negative leak 守住）+ level Select（員工/組長/主管/總務 4 層·value 反映 prop·onChange→onLevelChange）+ subject_type Select（「全部對象」+工單+領料單·value·onChange→onSubjectTypeChange·en 正向 All subjects/Work order/Material request）+ Refresh（onClick→onRefresh·loading→「載入中…」/「Loading…」**且 disabled**·disabled 點擊不觸發）+ counter（N/total+level 標籤）+ error warn card（⚠ + 訊息同節點合一斷言）+ empty 態（zh/en·loading·error 時不顯示）+ row（work_order 命中 cache：business_key·turbine·title·chain progress pill「組長 · 1/2」·priority/status pill·開啟時間時區 2026-06-02 16:30；非工單/cache miss fallback：subjectTypeLabel·…subjectId8 末 8 碼）+ 通過/駁回→onApproveClick/onRejectClick 帶該 pending item·多 row 按鈕順序對齊第 2 列帶第 2 筆。
  - ✅ **外加同型 1 行 production UX bug 修正**：`PendingApprovalPanel.tsx` Refresh `Btn` 漏傳 `loading` prop → 載入中按鈕未 disabled（可重複點擊重複觸發查詢）。補 `loading={loading}` 接上 Btn 既有 `isDisabled = disabled || loading`，與三大列表面板的同型修正一致。**至此 workflow 四大面板（WorkOrder/MaterialRequest/Inventory/PendingApproval）同型 bug 全數修正**。
  - ✅ **code-reviewer 0 must-fix / 採納 3 should-fix + 2 nice**：onChange 測試補 `toHaveBeenCalledTimes(1)`（#1）/ error 兩斷言指向同節點 → 合一為 `getByText(/⚠ 載入待簽失敗（500）/)`（#2）/ fallback row 改精準計數 `.filter(OPTION 排除).toHaveLength(2)`——修正 reviewer 漏算 subject_type Select 的 `<option>`（全域 3 次，row 內 2 次）（#3）/ 補 en 空狀態文案測試 + en 通過/駁回按鈕 aria-label 測試（nice）。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **298 passed**（271 baseline + 27 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：進入 detail modal（WorkOrderDetailModal 933 / MaterialRequestDetailModal 902，互動多需 mock dialog）/ TurbineDetail（1056）；或非 render 方向 M5-2 ChromaDB / stale PR triage。
- **Reference**: [`work-logs/2026-06/2026-06-05-pendingapprovalpanel-render-tests.md`](work-logs/2026-06/2026-06-05-pendingapprovalpanel-render-tests.md)

---

### WMOM-20260605-04 — InventoryListPanel component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-05 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；`/admin/workflow` 庫存 tab 核心「庫存」模組清單，先前無任何測試覆蓋本面板真實渲染）
- **Owner**: Claude (autonomous worker, session 2026-06-05)
- **Completion summary**:
  - ✅ **`components/workflow/__tests__/InventoryListPanel.test.tsx`（新，29 tests）**：延續 WorkOrderListPanel / MaterialRequestListPanel 已落地的 render 測試範式（ThemeProvider 包裹 + jest-dom matcher + afterEach cleanup），為 `InventoryListPanel.tsx`（286 行）補 component render 測試。本面板與前兩列表面板高度同構之純 props 元件（`items`/`total`/`loading`/`error`/`warehouses`/`warehouseId`/`belowSafetyOnly`/`search` + 5 callback + `lang`），**無 hook / 無 fetch / 無 internal state** → 測試直接 render + fireEvent + 斷言。多了 warehouse Select（★ default 倉前綴）+ below-safety toggle（aria-pressed）兩個過濾控件。`makeItem()`/`makeWarehouse()` 工廠結構式滿足 `InventoryItemResponse`/`WarehouseResponse`（不用 `as` 強轉；`total_available`/`below_safety` computed 欄位以 overrides 明確指定）。
  - ✅ **覆蓋契約**：基本渲染 + 語系（zh「倉別/搜尋（料號 / 名稱）/重新整理」+ counter「顯示 1 / 3 個料件」；en「Warehouse/Search (SKU / name)/Refresh/Showing 1 of 5 inventory items」含 zh negative leak 守住）+ warehouse Select（選項涵蓋「全部倉」+各倉 ★default 前綴·value 反映 prop·onChange→onWarehouseChange）+ below-safety toggle（文案「全部」↔「只顯示低於安全庫存」·aria-pressed 反映·onClick→onBelowSafetyChange 取反值）+ search Input（value+onChange→onSearchChange）+ Refresh（onClick→onRefresh·loading→「載入中…」/「Loading…」**且 disabled**·disabled 點擊不觸發）+ counter（N/total·filter 截斷 2/50）+ error warn card（⚠ + 訊息）+ empty 態（items=[] 顯示·loading·error 時不顯示）+ row（SKU·name·單位·三欄 stock 全新/良品/維修中·安全/可用·LOW pill below_safety 有/無·最後出庫時間 last_used_at 有 2026-06-02 16:30/null 不顯示·aria-label 鎖定）+ 點擊 row→onSelect objectContaining。
  - ✅ **外加同型 1 行 production UX bug 修正**：`InventoryListPanel.tsx` Refresh `Btn` 漏傳 `loading` prop → 載入中按鈕未 disabled（可重複點擊重複觸發查詢）。補 `loading={loading}` 接上 Btn 既有 `isDisabled = disabled || loading`，與 WorkOrderListPanel / MaterialRequestListPanel 的同型修正一致。**至此 workflow 三大列表面板同型 bug 全數修正**。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **271 passed**（242 baseline + 29 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：同範式推 PendingApprovalPanel（270，簽核核心）；或進入 detail modal（WorkOrderDetailModal 933 / MaterialRequestDetailModal 902，互動多需 mock dialog）/ TurbineDetail（1056）。
- **Reference**: [`work-logs/2026-06/2026-06-05-inventorylistpanel-render-tests.md`](work-logs/2026-06/2026-06-05-inventorylistpanel-render-tests.md)

---

### WMOM-20260605-03 — MaterialRequestListPanel component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-05 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；`/admin/workflow` 領料 tab 核心「庫存派工」清單，先前無任何測試覆蓋本面板真實渲染）
- **Owner**: Claude (autonomous worker, session 2026-06-05)
- **Completion summary**:
  - ✅ **`components/workflow/__tests__/MaterialRequestListPanel.test.tsx`（新，22 tests）**：延續 WorkOrderListPanel 已落地的 render 測試範式（ThemeProvider 包裹 + jest-dom matcher + afterEach cleanup），為 `MaterialRequestListPanel.tsx`（203 行）補 component render 測試。本面板與 WorkOrderListPanel 高度同構之純 props 元件（`items`/`total`/`loading`/`error`/`status`/`search` + 4 callback + `lang`），**無 hook / 無 fetch / 無 internal state** → 測試直接 render + fireEvent + 斷言。`makeMR()`/`makeItem()` 工廠結構式滿足 `MaterialRequestResponse`/`MaterialRequestItem`（不用 `as` 強轉）。
  - ✅ **code-reviewer 採納 must-fix 1 + should-fix 3 + nice 1**：`makeItem` JSDoc 補 null join 欄位說明（#2）/ `vitest.config.ts` 加 `process.env.TZ='UTC'` flaky 防護（#3）/ empty-error 斷言改比對訊息文字避免 `getByText(/⚠/)` 多元素脆點（#4）/ 新增「loading disabled 點擊不觸發 onRefresh」行為測試（#5）/ 新增 en status Select 選項 `toEqual` 守 en 拼字（#6）。
  - ✅ **覆蓋契約**：基本渲染 + 語系（zh「狀態/搜尋（領料編號 / 工單）/重新整理」+ counter「顯示 1 / 3 筆領料單」；en「Status/Search (key / work order)/Refresh/Showing 1 of 5 material requests」含 4 個 zh negative leak 守住）+ status filter Select（選項涵蓋「全部狀態」+ 9 status 順序鎖定 MaterialRequestStatusValues·value 反映 prop·onChange→onStatusChange）+ search Input（value+onChange→onSearchChange）+ Refresh（onClick→onRefresh·loading→「載入中…」/「Loading…」**且 disabled**）+ counter（N/total·filter 截斷 2/50）+ error warn card（⚠ + 訊息）+ empty 態（items=[] 顯示·loading·error 時不顯示）+ row（business_key·work_order 連結 有「工單 …{後8碼}」/null「（無關聯工單）」·料件項數+預估總量 reduce·更新於時區 2026-06-02 16:30·狀態 pill·en 單數 item·aria-label 鎖定）+ 點擊 row→onSelect objectContaining。
  - ✅ **外加同型 1 行 production UX bug 修正**：`MaterialRequestListPanel.tsx` Refresh `Btn` 漏傳 `loading` prop → 載入中按鈕未 disabled（可重複點擊重複觸發查詢）。補 `loading={loading}` 接上 Btn 既有 `isDisabled = disabled || loading`，與上個 session 對 WorkOrderListPanel 的同型修正一致。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **242 passed**（220 baseline + 23 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：同範式推 PendingApprovalPanel（270，簽核核心）/ InventoryListPanel（286）/ TurbineDetail（1056）；或較大的 WorkOrderDetailModal（933）/ MaterialRequestDetailModal（902）。
- **Reference**: [`work-logs/2026-06/2026-06-05-materialrequestlistpanel-render-tests.md`](work-logs/2026-06/2026-06-05-materialrequestlistpanel-render-tests.md)

---

### WMOM-20260605-02 — WorkOrderListPanel component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-05 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；`/admin/workflow` 工單 tab 核心「派工」清單，先前僅被 WorkflowPage 測試 mock 成 marker、真實渲染零覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-05)
- **Completion summary**:
  - ✅ **`components/workflow/__tests__/WorkOrderListPanel.test.tsx`（新，20 tests）**：延續 CostPage / HistoryPage / WorkflowPage 已落地的 render 測試範式（ThemeProvider 包裹 + jest-dom matcher + afterEach cleanup），為 `WorkOrderListPanel.tsx`（221 行）補 component render 測試。本面板為純 props 元件（`items`/`total`/`loading`/`error`/`status`/`search` + 4 callback + `lang`），**無 hook / 無 fetch / 無 internal state** → 測試直接 render + fireEvent + 斷言，不需 stub global.fetch / async act。`makeWO()` 工廠結構式滿足 `WorkOrderResponse`（不用 `as` 強轉）。
  - ✅ **覆蓋契約**：基本渲染 + 語系（zh「狀態/搜尋（編號 / 標題 / 風機）/重新整理」+ counter「顯示 1 / 3 筆工單」；en「Status/Search (key / title / turbine)/Refresh/Showing 1 of 5 work orders」含 4 個 zh negative leak 守住）+ status filter Select（選項涵蓋「全部狀態」+ 7 status 順序鎖定 WorkOrderStatusValues·value 反映 prop·onChange→onStatusChange）+ search Input（value+onChange→onSearchChange）+ Refresh（onClick→onRefresh·loading→「載入中…」/「Loading…」**且 disabled**）+ counter（N/total·filter 截斷 2/50）+ error warn card（⚠ + 訊息）+ empty 態（items=[] 顯示·loading·error 時不顯示）+ row（business_key·turbine·typeLabel·title·更新於時區 2026-06-02 16:30·預估工時 null 不顯示·優先級+狀態 pill·aria-label 鎖定）+ 點擊 row→onSelect objectContaining。
  - ✅ **外加 review must-fix #1 修 1 行 production UX bug**：`WorkOrderListPanel.tsx:105` Refresh `Btn` 漏傳 `loading` prop → 載入中按鈕未 disabled（可重複點擊重複觸發查詢）。補 `loading={loading}` 接上 Btn 既有 `isDisabled = disabled || loading`。
  - ✅ **Verify**：`tsc` 0 error + `vitest` **220 passed**（200 baseline + 20 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：同範式推 PendingApprovalPanel（270，簽核核心）/ MaterialRequestListPanel（203，與本面板同構）/ InventoryListPanel（286）/ TurbineDetail（1056）；或較大的 WorkOrderDetailModal（933）/ MaterialRequestDetailModal（902）。
- **Reference**: [`work-logs/2026-06/2026-06-05-workorderlistpanel-render-tests.md`](work-logs/2026-06/2026-06-05-workorderlistpanel-render-tests.md)

---

### WMOM-20260605-01 — HistoryPage component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-05 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；`/admin/history` SCADA 歷史查詢 + 事件標記 + CSV 匯出 demo 主畫面，先前頁面層零覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-05)
- **Completion summary**:
  - ✅ **`components/__tests__/HistoryPage.test.tsx`（新，21 tests）**：延續 CostPage / FarmOverview / SettingsPage 已落地的 render 測試範式（ThemeProvider 包裹 + jest-dom matcher + afterEach cleanup + `global.fetch` stub + `await act(async)` flush mount effect），為 `/admin/history`（`components/HistoryPage.tsx`，809 行）補第一批 component render 測試。HistoryPage 純 props（`turbines` / `lang`）+ 兩條 fetch（`/api/i18n/tags`、`/api/turbines/:id/history`）驅動；唯一重子元件 `EventComparisonView`（compare tab）mock 成 sentinel；recharts 圖表在 jsdom width=0 不渲染內部但不 crash → 斷言聚焦非圖表 UI。
  - ✅ **覆蓋契約**：基本渲染 + 語系（zh「歷史資料」+ CSV 按鈕「匯出區間/匯出聚焦」+ tab「單機歷史/多機比較」；en「History」/「Single turbine」/「Multi compare」/「Latest 20 rows」含 negative 守 zh 不外洩；en→i18n GET 帶 `lang=en`）+ 單機/比較 tab 切換（aria-pressed + 點「多機比較」掛 EventComparisonView + single 查詢卡消失）+ 查詢卡（風機 Select options 由 turbines props 生成 / mount 即 fetch WT001 / 切風機·筆數 Select→重新 fetch 帶新 id·limit）+ 歷史資料表（數值 toFixed(2) + 缺值「—」+ 表頭 startup 標籤）+ 事件清單（button role 鎖定避開詳情 div 同名）→詳情（detail + payload temp）+ 空事件 warn +「請從左側選擇事件。」+ 事件類型 toggle 過濾（關「故障」→ 故障事件消失·grid 仍在）+ 事件搜尋（關鍵字過濾）+ 標籤切換（預設 thermal→重新 fetch+表頭換 thermal 標籤·startup 消失；自訂套用→activeTags 換值）+ CSV 匯出（window.open 帶 `/api/export/history?...format=csv&turbine_id=WT001`）+ i18n 標籤對映（i18n 回 `{WTUR_TurSt:'渦輪狀態'}`→表頭顯示中文）。
  - ✅ **mock 策略**：`makeTurbine`/`makeHistoryPayload` 工廠結構式滿足型別（不用 `as` 強轉）；`global.fetch` stub 路由 i18n/tags + history，未預期 URL `reject('Unexpected fetch')` 不靜默吞；`window.open` 以 spy 取代（jsdom 未實作）；`tagLabels` per-test 覆寫（`beforeEach` reset），無跨測試殘留；HistoryPage 無 module-level 可變快取依賴 → 測試彼此獨立、`--randomize` 安全。
  - ✅ **零 production 程式改動**。**Verify**：`tsc` 0 error + `vitest` **200 passed**（179 baseline + 21 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：同範式推 TurbineDetail（1056）/ workflow 子面板（WorkOrderListPanel / PendingApprovalPanel 等 panel 級互動）；或補 HistoryPage focus window 深度斷言 / EventComparisonView 獨立測試。
- **Reference**: [`work-logs/2026-06/2026-06-05-historypage-render-tests.md`](work-logs/2026-06/2026-06-05-historypage-render-tests.md)

---

### WMOM-20260604-06 — SettingsPage component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-04 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；`/admin/settings` 切資料源 / 風況電網覆寫 / 套機型規格 demo 操作面板，先前頁面層零覆蓋）
- **Owner**: Claude (autonomous worker, session 2026-06-04)
- **Completion summary**:
  - ✅ **`components/__tests__/SettingsPage.test.tsx`（新，17 tests）**：延續 CostPage / FarmOverview 已落地的 render 測試範式（ThemeProvider 包裹 + jest-dom matcher + afterEach cleanup + `global.fetch` stub + `await act(async)` flush mount effect），為 `/admin/settings`（`components/SettingsPage.tsx`，781 行）補第一批 component render 測試。SettingsPage 純 props（`settings` / `onSave` / `lang`）+ fetch 驅動、**無 stateful hook 依賴**，ui primitive（Btn / Card / Field / Input / Select / PageHeader / StatusPill）真渲染，僅 stub `global.fetch`。
  - ✅ **覆蓋契約**：基本渲染 + 語系（zh「系統設定」/ en「Settings」+ Save 按鈕，含 negative 守 u() 映射未對調）+ dataSource 驅動條件區塊（MOCK→無模擬/OPC/Modbus；SIMULATION→模擬參數+風機規格+風況控制+電網控制；OPC_DA→含 ProgID；MODBUS_TCP→IP/埠號/Slave ID）+ Select 切換接線（MOCK→SIMULATION 即時出現模擬區塊）+ settings prop 同步（rerender→useEffect [settings]→setFormData）+ Save（type=submit）→ `onSave` 帶 formData +「已儲存」pill + backend down（wind GET reject→「無法連線到後端 API」warn card）+ wind status 顯示 + wind profile 按鈕（POST /api/config/wind {profile} + aria-pressed）+ custom wind 套用（POST 帶解析後數值 body）+ grid profile 按鈕（POST /api/config/grid）+ turbine spec presets 渲染 + apply spec（POST /api/config/turbine-spec 帶 editSpec payload）。
  - ✅ **mock 策略**：`makeSettings(dataSource)` 工廠結構式滿足 `AppSettings`（不用 `as` 強轉，欄位漂移 tsc 即失敗）；`global.fetch` stub 路由 4 GET config endpoint（presets 先於 turbine-spec 判斷避免超字串誤命中）+ 3 POST（turbine-spec 回 `{spec}`、wind/grid 回 ok），未預期 URL/method `reject('Unexpected fetch')` 不靜默吞；POST 斷言以 method 過濾 `fetchMock.mock.calls` 取 body，避開 mount 多次 GET。
  - ✅ **零 production 程式改動**。**Verify**：`tsc` 0 error + `vitest` **179 passed**（162 baseline + 17 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：同範式推 HistoryPage（809）/ TurbineDetail（1056）/ workflow 子面板（WorkOrderListPanel / PendingApprovalPanel 等 panel 級互動）。
- **Reference**: [`work-logs/2026-06/2026-06-04-settingspage-render-tests.md`](work-logs/2026-06/2026-06-04-settingspage-render-tests.md)

---

### WMOM-20260604-05 — WorkflowPage component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-04 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；核心 workflow 模組主入口、商業價值最高；前四個同日 session handoff 背書「同範式續推 workflow 各 panel」）
- **Owner**: Claude (autonomous worker, session 2026-06-04)
- **Completion summary**:
  - ✅ **`components/workflow/__tests__/WorkflowPage.test.tsx`（新，21 tests）**：延續 FieldPage / ReportsPage / CostPage / FarmOverview 已落地的 render 測試範式（mock hook + 子元件 marker mock + ThemeProvider 包裹 + jest-dom matcher + afterEach cleanup + async act flush），為核心「庫存派工簽核」模組主入口（`components/workflow/WorkflowPage.tsx`，502 行）補第一批 component render 測試（先前 workflow 目錄僅 `statusUtils` helper 測試、頁面層零覆蓋）。
  - ✅ **覆蓋契約**：active farm 載入三態（載入中 farmId null →「載入風場中…」/ fetch 失敗 → warn card「無法載入目前風場：」/ 成功 → header 風場名 + currentUser.name + 預設工單 tab）+ 四 tab 切換（工單 / 領料單 / 庫存 / 簽核）面板互斥 + aria-pressed 翻轉 + Create 按鈕依 tab（orders→建立工單 / material→建立領料單 / inventory·approval→無）+ 簽核 pending 徽章（total>0 顯示·=0 不顯示）+ 子面板 props wiring（total/loading/error 攤平斷言）+ row 點選開 4 種 modal·drawer（WorkOrderDetailModal / MaterialRequestDetailModal / InventoryDetailDrawer / ApprovalActionDialog）+ 建立 wizard onSubmit → `wo.create` 帶正確 req 接線 + 語系 en（tab/create aria-label 英文）。
  - ✅ **mock 策略**：5 個 stateful hook（useWorkOrders / useMaterialRequests / useInventory / usePendingApprovals / useCurrentUser）全 mock，`makeWO`/`makeMR`/`makeInv`/`makeApprovals` 結構式完整實作 `UseXxxResult` 介面（不用 `as` 強轉，欄位/簽章漂移 tsc 即失敗）；11 個子面板/wizard/modal 以輕量 marker 取代（攤平關鍵 props 到 data-* + 提供觸發回呼按鈕）；`global.fetch` stub 路由 `/api/farms`（未預期 URL reject 不靜默吞）；fixtures（makeWorkOrder / makeMaterialRequest / makeInventoryItem / makePending）全列必填欄位、enum 字面量 union 嚴格對齊 service signature。
  - ✅ **零 production 程式改動**。**Verify**：`tsc` 0 error + `vitest` **162 passed**（141 baseline + 21 新，零 regression、`--sequence.shuffle` 亦綠）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：同範式推 SettingsPage（781）/ HistoryPage（809）/ TurbineDetail（1056）/ workflow 子面板（WorkOrderListPanel / PendingApprovalPanel 等 panel 級互動）。
- **Reference**: [`work-logs/2026-06/2026-06-04-workflowpage-render-tests.md`](work-logs/2026-06/2026-06-04-workflowpage-render-tests.md)

---

### WMOM-20260604-04 — FarmOverview component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-04 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；前三個同日 session handoff 背書「同範式續推 FarmOverview」）
- **Owner**: Claude (autonomous worker, session 2026-06-04 late-night2)
- **Completion summary**:
  - ✅ **`components/__tests__/FarmOverview.test.tsx`（新，18 tests）**：延續 FieldPage / ReportsPage / CostPage 已落地的 render 測試範式（ThemeProvider 包裹 + jest-dom matcher + afterEach cleanup + async act flush），為 `/admin` 風場總覽落地頁（730 行）補第一批 component render 測試。
  - ✅ **覆蓋契約**：PageHeader（zh/en 標題 + `dataSource=MOCK` 才顯 MOCK 徽章）+ HeroStats KPI 計算（風場功率加總 / 平均風速 / 運轉計數「全部健康·狀態混合」/ 故障「請關注·一切順利」）+ cards·summary·table 三檢視切換 + aria-pressed + summary fmtPower（<1 MW → kW）+ table 欄位 toFixed·缺值 cell「—」+ 點卡片/點 row → onSelectTurbine 帶正確 turbine + TrendCard（預設 24H aria-pressed + mount 觸發 `farm-trend?range=1d` + 切 6H→`range=12h` + 切 7D→`range=1d`（守後端只支援至 1d 的刻意 cap）+ 收集中/有資料兩態）+ 語系 en 表頭。
  - ✅ **mock 策略**：純由 props（turbines / settings / lang）驅動，`makeTurbine` 工廠全列核心必填欄位不用 `as` 強轉（tsc 守住與 types.ts 對齊）；`global.fetch` 以 `vi.stubGlobal` 路由 farm-trend（未預期 URL reject 不靜默吞）；`jsonResponse` 含 ok/status；`flushAsync`（setTimeout 0）drain 多層 fetch chain。
  - ✅ **code review 7 must-fix**：採納 4（① 模組級 `_trendCache` 順序污染 → 改「有資料」測試先空 mount 再切 6H 隔離，`--sequence.shuffle` 佐證順序無關；② jsonResponse 補 ok/status；③ '—' 改 cell-specific 斷言；④ flushAsync drain 多 tick + 補 6H fetch 接線測試）；駁回 1 false-positive（reviewer 誤判 `RANGE_TO_API['7D']='1d'` 為 bug — 實查 `modules/monitoring/server/routers/turbines.py` 後端 farm-trend 只接受 5m/1h/12h/1d，改 '7d' 會 fallback 成 5m 而壞掉 → 改加測試守住刻意 cap）；其餘記錄理由（getByText 對歧義是大聲失敗非假綠 / 需動 production testid / 低 ROI 邊界）。
  - ✅ **零 production 程式改動**。**Verify**：`tsc` 0 error + `vitest` **141 passed**（123 baseline + 18 新，零 regression、`--sequence.shuffle` 亦綠）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **給劉老師小問題**：總覽趨勢圖「7D」時段實際只拉最近 1 天（前端 `RANGE_TO_API['7D']='1d'`，後端無 7d range）。若預期則 UI 標示待修；若應顯 7 天需開後端 issue 加 7d range + SQLite 查詢。
- **下次續做**：同範式推 SettingsPage（781 行）/ HistoryPage（809）/ workflow 各 panel（`components/workflow/` 11 元件，僅 statusUtils helper test）。
- **Reference**: [`work-logs/2026-06/2026-06-04-farmoverview-render-tests.md`](work-logs/2026-06/2026-06-04-farmoverview-render-tests.md)

---

### WMOM-20260604-03 — CostPage component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-04 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；前兩個同日 session handoff 背書「同範式續推 CostPage」）
- **Owner**: Claude (autonomous worker, session 2026-06-04 late-night)
- **Completion summary**:
  - ✅ **`components/__tests__/CostPage.test.tsx`（新，15 tests）**：延續 FieldPage / ReportsPage 已落地的 render 測試範式（mock hook + ThemeProvider 包裹 + jest-dom matcher + afterEach cleanup），為 `/admin/cost` 成本模型主入口（784 行）補第一批 component render 測試。
  - ✅ **覆蓋契約**：mount 自動接線（dataset effect 觸發 `forecast.run({dataset})` + `lcoe/monteCarlo/varFluct.reset()`）+ dataset 切換（選 farm → forecast.run 帶新 dataset + 其他 reset）+ farms 載入（`/api/farms` resolve → selector 出現 farm 選項）+ Run scenario 全跑（4 endpoint 帶正確 params）+ 各 panel run 接線（Forecast / LCOE 帶 capex·discount / MonteCarlo 帶 nSim·seed / VarFluct）+ loading·error 態（按鈕 disabled + 計算中… / ErrorBox）+ KPI strip 格式化（data present 正確 fmtMoney·LCOE 兩位小數；無資料「—」）+ DatasetMetaBadge + 語系 en。
  - ✅ **mock 策略**：`useCostData` hook 控 4 個 AsyncState（data/loading/error/run/reset spy）、`recharts` 輕量 stub 成 marker div（避免 jsdom 0-width 圖表噪音 + data-present 渲染穩定）、`global.fetch` 依 URL 路由 `/api/farms`·`/api/i18n`（零真連線）；`Slice<T>` / fixtures 工廠全列欄位不用 `as` 強轉（tsc 守住與 costService signature 對齊）。
  - ✅ **零 production 程式改動**。**Verify**：`tsc` 0 error + `vitest` **123 passed**（108 baseline + 15 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：同範式推 FarmOverview（730 行）/ SettingsPage（781）/ HistoryPage（809）/ workflow 各頁 component 測試。
- **Reference**: [`work-logs/2026-06/2026-06-04-costpage-render-tests.md`](work-logs/2026-06/2026-06-04-costpage-render-tests.md)

---

### WMOM-20260604-02 — ReportsPage component render 測試（EPIC-M5 測試覆蓋擴大）

- **Status**: done（2026-06-04 完成）
- **Milestone**: M5（測試覆蓋持續工作）
- **Priority**: medium（regression 防護網；前次 handoff 建議 #1 明確背書）
- **Owner**: Claude (autonomous worker, session 2026-06-04 night)
- **Completion summary**:
  - ✅ **`components/reporting/__tests__/ReportsPage.test.tsx`（新，11 tests）**：延續 FieldPage 已落地的 render 測試範式（mock hook + ThemeProvider 包裹 + jest-dom matcher + afterEach cleanup），為 `/admin/reports` 主入口補第一批 component render 測試。
  - ✅ **覆蓋契約**：active farm 載入四態（載入中 / fetch 失敗剝技術前綴 / 無啟用風場引導 / 成功）+ tab 切換（月報 ⇄ 年度預算 + aria-pressed 翻轉）+ 子面板 props wiring（farmId / farmName / lang）+ onGenerate 接線（子面板觸發 → 帶 active `farm_id` 呼叫 `generateMonthly` / `generateAnnual`）+ 語系 en。
  - ✅ **mock 策略**：`farmApi.list` 控 active farm 載入態、`useReports` hook 控兩條 sub-state + 四個 action spy、兩個重量級子面板（MonthlyReportPanel / AnnualBudgetPanel 各 350+ 行）輕量 mock 成 marker div + 攤平 props 到 `data-*`，讓測試聚焦 ReportsPage 路由 / 接線；`makeReports` 六欄全列不用 `as` 強轉（tsc 守住與 hook signature 對齊）。
  - ✅ **零 production 程式改動**。**Verify**：`tsc` 0 error + `vitest` **108 passed**（97 baseline + 11 新，零 regression）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **下次續做**：同範式推 CostPage（784 行）/ FarmOverview（730 行）/ workflow 各頁 component 測試。
- **Reference**: [`work-logs/2026-06/2026-06-04-reportspage-render-tests.md`](work-logs/2026-06/2026-06-04-reportspage-render-tests.md)

---

### WMOM-20260603-04 — `/field/` 警報檢索模式（EPIC-M5 M5-5 Part B-1，killer feature）

- **Status**: done（2026-06-03 完成）
- **Milestone**: M5
- **Priority**: high（PMF killer feature：警報跳出 → 30 秒看到手冊處置）
- **Owner**: Claude (autonomous worker, session 2026-06-03)
- **Completion summary**:
  - ✅ **`/field/` 新增「警報檢索」模式**（串 Part A 已備好的 `knowledgeService.queryByAlert` → `POST /api/knowledge/alert`）：模擬 SCADA 警報事件（告警碼 / 等級 A·T1·T2 / 機組 / 異常標籤）→ 後端自動構造 query 檢索 top-k 手冊處置段落；結果先顯示警報摘要 + **透明標示「系統據此檢索」**的 auto-built query，再列 chunks。
  - ✅ **`hooks/useKnowledge.ts`**：新增第三條流 `alert`（`runAlert` / `clearAlert`），用**獨立** `alertReqRef` 單調遞增序號做 race 防護，與既有 `search` 流（`reqRef`）完全隔離。
  - ✅ **`components/field/FieldPage.tsx`**：重構為 `ModeToggle`（segmented，`aria-pressed`）+ `QueryMode`（Part A 抽出）+ `AlertMode`（新）+ 共用 `ResultList`/`ResultCard`；`timestamp` 用 `new Date().toISOString()` 避免 naive datetime 被 schema validator 擋 422（CLAUDE.md §B）；全走 ui 元件庫 **零 hex**。
  - ✅ **Verify**：`tsc` 0 error（無 `any`）+ `vitest` **78 passed**（73 baseline + 5 新：runAlert happy/race/error + clearAlert in-flight 丟棄 + search/alert 兩流獨立）+ `vite build` ✓；backend 未動 638 / 1 xfailed 不受影響。
- **不在本 issue 範圍**（Part B 續做）：my work orders list + completion flow（需串 `work_order` router，涉及 persona / auth）；alert detail 從真 monitoring 警報事件帶入（目前用表單模擬 demo）。
- **Reference**: [`work-logs/2026-06/2026-06-03-field-alert-rag.md`](work-logs/2026-06/2026-06-03-field-alert-rag.md)

---

### WMOM-20260601-01 — Knowledge module baseline 檢索層（EPIC-M5 M5-1）

- **Status**: done（2026-06-01 完成）
- **Milestone**: M5
- **Priority**: high（PMF 關鍵 epic 起手）
- **Owner**: Claude (autonomous daily worker, session 2026-06-01)
- **Completion summary**:
  - ✅ **Simulator-first baseline 檢索層**（不依賴 ChromaDB / RAG_Ultimate 真向量檔，純 Python）：
    - `modules/knowledge/schemas.py` — 6 個 pydantic v2 模型（RagStrategy[+chunking/embedding/retrieval] / KnowledgeChunk / RetrievalQuery / RetrievedChunk / AlertEvent / AlertRagResult）；`AlertEvent.timestamp` 強制 UTC-aware（CLAUDE.md §B）
    - `modules/knowledge/strategy_loader.py` — 載入 RAG 策略 yaml；檔案缺失 / 空檔 / 非 mapping → baseline default（M5-3 placeholder 契約，不丟例外）
    - `modules/knowledge/corpus.py` — `KnowledgeCorpus`（載入 baseline JSON + `by_alarm_code` / `filter(oem,model)`）；單筆 chunk 損毀 graceful skip + warning
    - `modules/knowledge/retrieve.py` — `Retriever` Protocol（`name` / `is_baseline` / `retrieve` 契約）+ `BaselineKeywordRetriever`（告警碼 0.6 + 關鍵字命中比例 0.3 + 文字 Jaccard 0.1，clamp 0..1，繁中可解釋 `match_reason`，確定性排序）
    - `modules/knowledge/alert_handler.py` — `AlertHandler.on_alert(event)`：警報 → 構造 query（告警碼 + 機型 + 異常 tag）→ retrieve top-k → `AlertRagResult`；只依賴 `Retriever` 介面（MVP_ARCHITECTURE §3.5 升級契約：換 retriever 不改 handler）
    - `modules/knowledge/__init__.py` — `build_baseline_alert_handler()` 便捷工廠（一行起手）
  - ✅ **baseline 資料**：`config/rag_strategy_z72_manual.yaml`（對齊 MVP_ARCHITECTURE §3.5 範例）+ `data/baseline_corpus_z72.json`（11 個 Z72/Bachmann fault scenario SOP，告警碼對齊 `modules/monitoring/simulator/physics/fault_engine.FAULT_SCENARIOS`）
  - ✅ **54 tests**（schemas / strategy_loader / corpus / retrieve / alert_handler）全 pass；backend 全套 624 passed / 1 xfailed 零 regression
  - ✅ **Code review**（code-reviewer subagent）：2 must / 7 should / 4 nice → must+should 全採納 + 便宜 nice 採納（NTH1 過早優化不採納）
- **不在本 issue 範圍**（後續 epic 子目標）：
  - M5-2 ChromaDB 整合（新增 `ChromaVectorRetriever` 實作 `Retriever`，`is_baseline=False`）🔵（需 chromadb 依賴）
  - M5-3 / M5-4 接 RAG_Ultimate Phase 3 真策略檔 + `z72_manual.parquet` 🟡（需研究端產出）
  - M5-5 `/field/` mobile-first frontend 🔵
  - ~~M5-6 Alert → RAG auto query 串前端 FastAPI knowledge router 🔵~~ ✅ done（WMOM-20260603-01）
- **Reference**: [`work-logs/2026-06/2026-06-01-knowledge-rag-foundation.md`](work-logs/2026-06/2026-06-01-knowledge-rag-foundation.md)

---

### WMOM-20260608-01 — M5-2 ChromaVectorRetriever（接 RAG_Ultimate 預算向量檔 + 內嵌 query encoder）

- **Status**: done（2026-06-08 完成；branch `claude/issue-WMOM-20260608-01-2026-06-08`）
- **Completion summary**:
  - ✅ `vector_loader.py`（載入 RAG_Ultimate 預算向量 27×512 + adapter + 驗證）/ `embedder.py`（lazy SentenceTransformer query encoder）/ `chroma_retrieve.py`（`ChromaVectorRetriever` 實作 `Retriever`，cosine top-k）
  - ✅ `build_chroma_alert_handler()`（warmup + 任一缺失 graceful fallback baseline）+ router env 開關 `WMOM_KNOWLEDGE_RETRIEVER=chroma`
  - ✅ 向量檔入庫 `data/wind_farm_vectors/`（244KB，manifest 絕對路徑已清洗）；模型 92MB gitignore 走 deploy artifact
  - ✅ requirements：chromadb>=1.0（需 >=1.0 相容 numpy 2.0）+ sentence-transformers>=3.0
  - ✅ tests：vector_loader 18 + chroma（skip-if-no-model）+ fallback 2 必跑；**全 backend 701 passed / 1 xfailed 零 regression**
  - ✅ code review 3 must + 4 should + 2 nice → 採納 9/9（nice#2 延後 M5-3）
  - 語意檢索實測：「軸承振動異常」命中 bearing_fault；env 開關實測切換 chroma/baseline OK
- **Reference**: [`work-logs/2026-06/2026-06-08-wmom-20260608-01-chroma-vector-retriever.md`](work-logs/2026-06/2026-06-08-wmom-20260608-01-chroma-vector-retriever.md)

<details><summary>📜 原始 issue description</summary>
- **Milestone**: M5（M5-2）
- **Priority**: high（語意檢索升級；PMF 關鍵的檢索品質）
- **Estimate**: 1.5-2 工作天
- **Source**: DEC-20260608-01（劉老師 2026-06-08 拍板「上 ChromaDB + 收 query encoder」）
- **Decision baseline**: 採 RAG_Ultimate 預算向量檔（C 方案），過渡自嵌入（A）作廢。`ChromaVectorRetriever` 實作既有 `Retriever` Protocol（`is_baseline=False`），baseline retriever 保留 fallback。
- **要做什麼**：
  1. **新依賴**：`chromadb` + `sentence-transformers` + `torch` 進 requirements；ship `Z72_WT_embed_small`（95MB ST 模型）到 `modules/knowledge/models/Z72_WT_embed_small/`
  2. **向量載入器**：讀 `../RAG_Ultimate/exports/wind_farm_vectors/`（vectors.npy `(27,512)` float32 L2-normalized + chunks.jsonl 逐列對齊 + manifest.json 契約）→ 灌進嵌入式 Chroma collection
  3. **schema adapter**：RAG_Ultimate `{doc_id, chunk_index, text}` → `KnowledgeChunk{document_source=doc_id, section, alarm_codes=[], keywords=[]}`
  4. **`ChromaVectorRetriever`**：query 端 `SentenceTransformer(model_path).encode(query)`（512 維 normalized）→ Chroma cosine top-k → `RetrievedChunk`（繁中 `match_reason`：語意相似度）；實作 `Retriever`（`name`/`is_baseline=False`/`retrieve`）
  5. **接線**：`build_baseline_alert_handler()` 旁加 `build_chroma_alert_handler()`；`knowledge_router` info endpoint 標示 retriever 來源（baseline vs chroma badge）
  6. **tests**：向量載入對齊驗證 / encode 維度 512 / cosine top-k 確定性 / fallback to baseline（模型或向量檔缺）/ adapter 映射
- **驗收**：
  - query「軸承振動異常」能語意命中 bearing_fault chunk（baseline keyword 可能漏）
  - 模型/向量檔缺失時 graceful fallback baseline、不崩
  - backend 全套零 regression
- **退路（follow-up 選項）**：避 torch → 模型轉 ONNX runtime 再 ship（多一道轉檔，另開 issue）
- **語料注意**：此份是 RAG_Ultimate test fixture（5 文件 / 27 chunks），打通管線 + demo 足夠；完整 Z72 手冊之後同格式補（M5-3/4）
- **Depends on**: WMOM-20260601-01（knowledge baseline，done）；RAG_Ultimate 向量檔（已交付 2026-06-08）
- **Reference**:
  - DEC-20260608-01（decision_log.md）
  - `../RAG_Ultimate/exports/wind_farm_vectors/manifest.json`
  - `modules/knowledge/retrieve.py`（`Retriever` Protocol + 升級註解）

</details>

---

### WMOM-20260608-02 — M5-5 Part B-2：我的工單列表 + 完工簽名/拍照流程（`/field/` mobile）

- **Status**: done（2026-06-08 完成；branch `claude/issue-WMOM-20260608-02-2026-06-08`）
- **Completion summary**:
  - ✅ Backend：domain/state_machine/ORM/schema/repo/router 加 `completion_signature`+`completion_photos`（optional）+ `list(assignee_id=)` 過濾 + 輕量 migration（既有 DB 補欄，try/except 防 multi-worker 鎖）
  - ✅ Frontend：`MyOrdersMode.tsx`（我的工單 assignee 過濾 + 完工表單 + 簽名 canvas + 拍照，**簽名+照片+工時齊備才送** = DEC 前端強制）+ reload race guard；接進 FieldPage 第三模式
  - ✅ tests：backend 11（round-trip / assignee 過濾+None 排除 / migration / API）+ frontend 7 render；**全 backend 711 / 1 xfailed + frontend tsc 0 / vitest 797 零 regression**
  - ✅ code review 2 must + 5 should + 4 nice → 採納 6（migration 鎖 / onPointerCancel / assignee=None test / reload race / 錯誤訊息 / ensure_ascii）
  - 設計：signature/photo backend optional（不破壞 office finish）+ 前端強制（現場語意）；base64 demo-first
- **Follow-up**: 完工佐證大小上限（base64 photo 無界，M6 前加 max_length + 物件儲存）
- **Reference**: [`work-logs/2026-06/2026-06-08-wmom-20260608-02-field-completion.md`](work-logs/2026-06/2026-06-08-wmom-20260608-02-field-completion.md)

<details><summary>📜 原始 issue description</summary>
- **Milestone**: M5（M5-5 Part B-2）
- **Priority**: high（現場工程師 persona、PMF 關鍵）
- **Estimate**: 2-3 工作天（含 workflow schema 擴充）
- **Source**: DEC-20260608-02（劉老師 2026-06-08 拍板）
- **Decision baseline**:
  1. 「我的工單」**依指派 `assignee_id` 過濾**（綁 WMOM-20260510-01 mock login persona）
  2. 「完工」需**簽名 + 拍照**佐證（不只改狀態）
- **要做什麼**：
  - **Backend**：work order 完工 schema 加 signature + photo 欄位 + 儲存策略（檔案 / base64 / 物件儲存擇一，先求 demo 可跑）；完工 API 收 actual_qty + signature + photo
  - **Frontend**（`frontend/components/field/FieldPage.tsx`）：「我的工單」列表（依 assignee_id 過濾）+ 工單詳情 + 完工流程（填實際用料 → 簽名 canvas → 拍照上傳 → 送出）
  - **整合注意**：完工填的 `actual_qty` 是 WMOM-20260519-01 退料 guard（`physical_ceiling`）的上游輸入 → 兩者欄位語意要對齊
- **驗收**：現場工程師（mock login persona）登入 → 只看到自己被指派的工單 → 完工含簽名+照片 → 後端落地 → 月報材料成本反映 actual_qty
- **Depends on**: WMOM-20260510-01（mock login persona / assignee 身分）；WMOM-20260603-04（Part B-1，done）
- **關聯**: WMOM-20260519-01（退料 guard，actual_qty 上游）
- **Reference**:
  - DEC-20260608-02（decision_log.md）
  - `frontend/components/field/FieldPage.tsx`

</details>

---

### WMOM-20260608-03 — M5-3/4 接完整 Z72 手冊向量檔（取代 27-chunk fixture）

- **Status**: done（2026-06-08 完成；branch `claude/issue-M5-3-4-z72-manual-2026-06-08`）
- **Milestone**: M5（M5-3/4）
- **Source**: M5-2 完成後接完整語料（option A — 進 RAG_Ultimate 跑 ingest pipeline）
- **Completion summary**:
  - ✅ RAG_Ultimate `build_vector_file.py`（chunking 500/50 + Z72_WT_embed_small，與線上同模型同切法）跑 `docs/__Z72UserManual.pdf`（135 頁 fitz 抽 238K 字 → txt corpus）→ **531 chunks / 512 dim / L2-norm** export
  - ✅ 複製進 `data/wind_farm_vectors/`（vectors.npy 1MB + chunks.jsonl + manifest；刪冗餘 embeddings.jsonl 3MB；manifest 清絕對路徑）
  - ✅ **windMindOM 程式碼零改動**（DEC-20260608-01 升級契約成立）；只改測試斷言 27→531
  - ✅ 實測檢索：emergency pitch / gearbox temp / safety instructions 皆語意命中；中文 query 跨語有命中
  - ✅ knowledge 94 passed / 全 backend 721 passed / 1 xfailed 零 regression
- **Reference**: [`work-logs/2026-06/2026-06-08-m5-3-4-z72-manual-vectors.md`](work-logs/2026-06/2026-06-08-m5-3-4-z72-manual-vectors.md)

---

### WMOM-20260603-01 — Knowledge RAG FastAPI router（EPIC-M5 M5-6）

- **Status**: done（2026-06-03 完成）
- **Milestone**: M5
- **Priority**: high（PMF 關鍵；為 M5-5 `/field/` 前端鋪路）
- **Owner**: Claude (autonomous daily worker, session 2026-06-03)
- **Completion summary**:
  - ✅ **`modules/knowledge/routers/knowledge_router.py`（新）— 3 endpoints**（串 M5-1 baseline 檢索層）：
    - `POST /api/knowledge/alert`（body `AlertEvent` → `AlertRagResult`）— **killer feature**：SCADA 警報事件即時檢索 top-k 手冊處置段落 + 繁中可解釋命中原因
    - `POST /api/knowledge/query`（body `RetrievalQuery` → `KnowledgeQueryResponse`）— 現場工程師手動關鍵字 / 告警碼查手冊
    - `GET /api/knowledge/info`（→ `KnowledgeInfoResponse`）— 前端標示 RAG 來源 / baseline 模式 badge
  - ✅ **DI pattern 對齊 reporting_router**：`set_handler_factory(factory|None)`（`None` 清快取，test 隔離）+ lazy 快取 singleton handler（baseline corpus / 策略檔程序生命週期內不變，避免每請求重讀 JSON+yaml）
  - ✅ **`AlertHandler` 加 `retriever` / `strategy` 唯讀 property** — router 透過 `Retriever` 契約屬性（`name`/`is_baseline`）標示來源，不碰私有狀態（維持 MVP_ARCHITECTURE §3.5 升級契約）
  - ✅ **`schemas.py` 加 `KnowledgeQueryResponse` / `KnowledgeInfoResponse`** 回傳包裝
  - ✅ **`modules/monitoring/server/app.py`** `include_router(knowledge_router)` 註冊
  - ✅ **14 tests**（`test_knowledge_api.py`）全 pass；knowledge 全套 68；backend 全套 **638 passed / 1 xfailed** 零 regression；`Any` 0
  - ✅ naive timestamp 經 schema validator → API 邊界回 422（UTC-aware 防線延伸）；`alarm_code` 加 `ge=1` 下界
  - ✅ **Code review**（code-reviewer subagent）：4 must / 5 should / 3 nice → must 全採納 + 便宜 should/nice 採納（S8 sys.path→conftest 不採納，記 backlog）。must 重點：handler 初始化失敗 → 503（非洩漏 traceback 的 500）+ error-path 測試 + DI singleton autouse reset fixture；S9：`KnowledgeQueryResponse.total` 改 `@computed_field` 保證與 items 一致
- **不在本 issue 範圍**（後續）：M5-5 `/field/` mobile 前端（串本 router）、M5-2 ChromaDB、M5-3/4 RAG_Ultimate 真向量檔
- **Reference**: [`work-logs/2026-06/2026-06-03-knowledge-rag-router.md`](work-logs/2026-06/2026-06-03-knowledge-rag-router.md)

---

### WMOM-20260603-03 — `/field/` 現場 mobile 知識查詢頁（EPIC-M5 M5-5 Part A）

- **Status**: done（2026-06-03 完成）
- **Milestone**: M5
- **Priority**: high（PMF 關鍵：現場工程師 persona + mobile UI）
- **Owner**: Claude (autonomous worker, session 2026-06-03)
- **Completion summary**:
  - ✅ **`frontend/services/knowledgeService.ts`（新）— knowledge API client**：3 endpoint wrapper（`info` / `query` / `queryByAlert`）+ 型別嚴格對齊 `modules/knowledge/schemas.py`（KnowledgeChunk / RetrievedChunk / RetrievalQuery / AlertEvent / AlertRagResult / KnowledgeQueryResponse / KnowledgeInfoResponse）；錯誤處理沿用 reportingService 的 `readError`（抽 FastAPI `detail`，fallback `HTTP {status}`）
  - ✅ **`frontend/hooks/useKnowledge.ts`（新）— state hook**：`info`（mount 載入一次 baseline badge）+ `search`（手動檢索）兩條獨立流；race 防護用單調遞增 `reqRef` 丟棄過期回應（連續快速送查的 stale-overwrites-fresh）；`clearSearch` 推進序號使 in-flight 回應視為 stale
  - ✅ **`frontend/components/field/FieldPage.tsx`（新）— mobile-first UI**（maxWidth 560、單欄、大觸控目標）：關鍵字 + 告警碼 input、常用 Z72 告警碼一鍵 chips、結果卡（相關度 % + 繁中命中原因 + 文件來源 §章節·頁碼 + 段落正文 + alarm code pills）、loading / error / 空結果狀態；全走 ui 元件庫 + theme palette，**零 hex**
  - ✅ **`App.tsx`**：新增 `field` ViewId + SECONDARY_NAV「現場查詢 / Field」+ render case；**`ui/Logo.tsx`**：新增 `field` NavIconId + 手機 + 放大鏡 SVG icon
  - ✅ **14 tests**（service 8 fetch-mocked：method/path/body 契約 + 錯誤 detail 抽取，含 Pydantic 422 detail 陣列抽 msg + queryByAlert 503 error path；hook 6 service-mocked：mount loadInfo / info 失敗 / search happy / **race 舊查詢後到不蓋新** / search 失敗 / clearSearch 丟棄 in-flight）→ frontend 全套 **73 passed**（59 baseline + 14 新，零 regression）；`tsc` 0 error（無 `any`）；`vite build` ✓
  - ✅ backend 完全沒動 → 638 / 1 xfailed 不受影響
- **不在本 issue 範圍**（Part B 待續）：my work orders list + completion flow（串 work_order router）、alert detail with RAG（串 `queryByAlert`，client 已備）、真正 mobile 獨立路徑（需引入 router）
- **Reference**: [`work-logs/2026-06/2026-06-03-field-knowledge-mobile.md`](work-logs/2026-06/2026-06-03-field-knowledge-mobile.md)

---

## 工程基礎設施 / DevOps

### WMOM-20260603-02 — CI（GitHub Actions）+ auto-merge 飛輪 + routine 改 3-hourly

- **Status**: done（2026-06-03 完成）
- **Milestone**: 跨 milestone（autonomous worker 基礎建設）
- **Priority**: high（高頻 autonomous 開發的前提；劉老師交辦）
- **Owner**: Claude (autonomous worker, session 2026-06-03)
- **Completion summary**:
  - ✅ **`.github/workflows/ci.yml`（新）**：PR + push main 觸發，2 jobs — backend pytest（workflow + cost + reporting + knowledge，baseline 638）+ frontend（`npm ci` → `tsc --noEmit` → `vitest run` → `vite build`）；`concurrency` 取消舊 run
  - ✅ **`.github/workflows/auto-merge.yml`（新）**：`workflow_run`（CI completed）觸發 — CI 全綠且 head 為 `claude/*` 且標題非 `[WIP]` 且無 `hold`/`do-not-merge` label → `gh pr ready` + `gh pr merge --squash --delete-branch` 自動合 main。用 `workflow_run`（workflow 檔取自 main）避免 PR 竄改合併邏輯
  - ✅ **routine prompt v3**（`docs/routines/autonomous-daily-worker-prompt.md`）：cadence 每日 20:00 → **每 3 小時**；baseline 570→638；新增 stack-aware preflight（高頻下避免與前一個未合併 session 重工）+ 「沒乾淨工作就 graceful 收尾不硬擠」；PR 收尾語意改為「完工→正常 PR（CI 綠自動合）/ 半成品→`[WIP]` draft（auto-merge 跳過）」
  - ✅ 急停開關：PR 加 `hold` / `do-not-merge` label 即可讓 auto-merge 跳過
- **劉老師需手動做的事**（repo 側無法代勞）：到 Claude Code on the web trigger 設定把排程改 **每 3 小時** + 貼上 routine v3 prompt（見 work-log §決策）
- **Reference**: [`work-logs/2026-06/2026-06-03-ci-automerge-flywheel.md`](work-logs/2026-06/2026-06-03-ci-automerge-flywheel.md)

---

## M1（2026-05）— Setup baseline

### WMOM-20260503-01 — Repo baseline 整理（digiWT → modules/monitoring/）

- **Status**: done（2026-05-03 完成）
- **Milestone**: M1
- **Priority**: critical
- **Estimate**: 2-3 工作天 → **實際半天**（因採「move + sys.path 注入」策略，避開大規模 import 重寫）
- **Owner**: Claude (session 2026-05-03)
- **Completion summary**:
  - ✅ 5 modules（monitoring / workflow / cost / reporting / knowledge）+ shared（schemas / plc_clients / domain）+ tests 骨架就位
  - ✅ digiWT 既有 monitoring 程式（simulator、server、wind_model、scada_system、subsystems、turbine_model、opcua_interface、dashboard、main、common_types、main_architecture、examples、data、wind_farm_data.db、wind_turbine_data.db）全部搬到 modules/monitoring/
  - ✅ opc_bachmann/ 抽到 shared/plc_clients/bachmann/
  - ✅ run.py 注入 sys.path（modules/monitoring 在最前面），既有 `from simulator.x` / `from server.x` import 完全不用改
  - ✅ Dockerfile + docker-compose.yml + .dockerignore 路徑更新（含 DB_PATH、FARM_DATA_DIR、volume mount、container_name）
  - ✅ docs/legacy/digiwt_directory_layout.md 搬遷對照表 + sys.path 策略 + 影響相對路徑分析 + 驗證紀錄
  - ✅ 6 項 smoke test 全通過：legacy import、modern import、5 modules 全 importable、18-秒模擬跑出 109 SCADA tag、FastAPI app 67 routes 載入、run.py compile 通過
- **Decision resolved**: pyproject.toml 整合**未做**（保留 requirements.txt），下個 issue 處理 — 跟搬遷脫鉤可降低 risk
- **Follow-up**：
  - ✅ 完整跑 `python run.py` + 開 browser 看 dashboard（2026-05-03 用戶截圖確認 — 14 台 WTG OPERATING、3.55 MW、6.2 m/s、台中港曲風場 active farm 正確載入、5-min trend 即時更新）
  - ✅ `docker-compose` 設定靜態驗證 PASS（2026-05-03 — YAML parse、COPY directives、env vars (DB_PATH/FARM_DATA_DIR)、volume mount、相對路徑等價性 全部 OK）；實際 `docker compose up --build` 因本機未裝 Docker Desktop **deferred**（留給部署 partner / overnight 跑）
  - ✅ 重跑 examples/data_quality_analysis.py（短版）2026-05-03：0.17h × 5 turbines / 3060 rows / wall 3.7s → 15/16 quality check pass、風速↔功率 r=+0.970、1P振動↔轉速 r=+0.944、無 NaN、無 out-of-range；唯一 ⚠ 是定子溫-功率 r=-0.313 偏低，屬 duration artifact（短 sim 沒熱平衡時間，跟搬遷無關）。Pre-migration baseline 已備份；完整 2h 對照留給 overnight session
  - ⬜ Mass-rewrite imports 為 fully qualified `modules.monitoring.*` 形式（M1-M2 穩定後另開 issue）
  - ⬜ 盤點 modules/monitoring/main.py + main_architecture.py 是否為 dead code
- **Reference**:
  - [`docs/legacy/digiwt_directory_layout.md`](docs/legacy/digiwt_directory_layout.md)（搬遷對照表）
  - [`work-logs/2026-05/2026-05-03-repo-baseline-and-tracking-files.md`](work-logs/2026-05/2026-05-03-repo-baseline-and-tracking-files.md)（session 紀錄）

<details><summary>📜 原始 issue description（保留歷史 / 開工時範圍）</summary>

- **Description**:
  把根目錄既有 digiWT 檔案搬到 `modules/monitoring/`，建立 4 個空 module 占位
  （`workflow/`、`cost/`、`reporting/`、`knowledge/`），以及 `shared/` / `tests/`
  / `frontend/` 的標準骨架。確認搬完後 import path、Docker、既有 18/21 quality
  check 仍能跑通；不破壞物理一致性。
  - 子任務：
    1. 建立 `modules/{monitoring,workflow,cost,reporting,knowledge}/` 與 `__init__.py` 占位
    2. 建立 `shared/{schemas,plc_clients,domain}/` 占位（M1 後續 issue 才會放東西）
    3. 把 root 的 `simulator/`、`server/`、`scada_system.py`、`turbine_model.py`、
       `wind_model.py`、`subsystems.py`、`opcua_interface.py`、`dashboard.py`、
       `main.py`、`run.py`、`common_types.py`、`main_architecture.py`、
       `wind_farm_data.db`、`wind_turbine_data.db`、`config/`、`data/`、
       `examples/` 搬進 `modules/monitoring/`
    4. 把 `opc_bachmann/` 抽到 `shared/plc_clients/bachmann/`
    5. 修 import path（`from simulator.x` → `from modules.monitoring.simulator.x` 等）
    6. 更新 `Dockerfile` / `docker-compose.yml` 路徑
    7. 跑 `python -m pytest`（如有）+ 啟動 backend 確認 endpoint 還活著
    8. 留一個 `docs/legacy/digiwt_directory_layout.md` 紀錄搬遷對照表
- **Deliverable**:
  - `modules/monitoring/...`（搬遷後檔案）
  - `modules/{workflow,cost,reporting,knowledge}/__init__.py`（空殼）
  - `shared/plc_clients/bachmann/`
  - `docs/legacy/digiwt_directory_layout.md`（搬遷對照表）
  - 更新後的 `Dockerfile`、`docker-compose.yml`、`pyproject.toml`（或 requirements.txt）
- **Decision needed**: 是否 M1 就把 `pyproject.toml` 整合好（vs M2 才做）→ 預設 M1 做
- **Depends on**: -
- **Blocks**: WMOM-20260503-02（v0.5 資產搬入路徑會用到新結構）、WMOM-20260603-* (M2 cost 移植)
- **Reference**:
  - `docs/product/MVP_ARCHITECTURE.md`（5 modules 設計）
  - `docs/legacy/digiwt_project_notes.md`（既有物理層細節）
  - `CLAUDE.md` §4 repo 結構

</details>

---

### WMOM-20260503-02 — 搬入 v0.5 有用資產

- **Status**: done（2026-05-04 完成）
- **Milestone**: M1
- **Priority**: high
- **Estimate**: 0.5-1 工作天 → **實際 ~2 小時**（多數「搬入」項已在更早 session 完成現代化，本 session 主力為 inventory + decision 紀錄）
- **Owner**: Claude (session 2026-05-04)
- **Completion summary**:
  - ✅ Pitch deck baseline 入庫：`docs/sales/pitch_deck_v0.5_baseline.{md,pptx}`（從 `../windFarmOM_bk/docs/pitch_deck.{md,pptx}` 複製）
  - ✅ Diff 比對 `docs/routines/daily-workflow.md` (v1.1, 2026-05-03)、`templates/*.md`、`docs/claude-code-templates/` → 已現代化，無需搬
  - ✅ 寫 `docs/sales/v05_assets_inventory.md`（搬入 / 已現代化 / 棄用三類對照）
  - ✅ `docs/product/decision_log.md` 追加 DEC-20260504-01（v0.5 棄用資產清單明列化）
- **Reference**:
  - [`docs/sales/v05_assets_inventory.md`](docs/sales/v05_assets_inventory.md)（資產對照清單）
  - [`docs/product/decision_log.md`](docs/product/decision_log.md) DEC-20260504-01
  - [`work-logs/2026-05/2026-05-04-migrate-v05-assets.md`](work-logs/2026-05/2026-05-04-migrate-v05-assets.md)（session 紀錄）

<details><summary>📜 原始 issue description</summary>

- **Description**:
  從 v0.5（windMindOM 早期 prototype）搬入仍有用的資產，不要重複造輪子：
  - `pitch_deck.md` / `pitch_deck.pptx`（給客戶用的簡報）→ `docs/sales/`
  - `daily-workflow.md`（已搬入 `docs/routines/`，確認最新版）
  - `claude-code-templates/`（已存在 `docs/`，盤點是否完整）
  - `templates/`（已存在 root，盤點 work-log / issue / decision 模板是否齊全）
  - 其他 v0.5 規劃文件中**已被 v0.8.1 取代的廢棄**（如舊版 plugin SDK 設計）→ 不搬，但在 `docs/product/decision_log.md` 紀錄為何丟棄
- **Deliverable**:
  - `docs/sales/pitch_deck_v0.5_baseline.{md,pptx}`（先存底，v0.8.1 改版見 WMOM-20260503-04）
  - `docs/routines/daily-workflow.md`（已存在）
  - `templates/`（盤點清單）
  - `docs/claude-code-templates/`（盤點清單）
- **Depends on**: WMOM-20260503-01（搬遷後新結構就位才好搬）
- **Blocks**: WMOM-20260503-04（pitch deck 改版前要先有 v0.5 baseline）
- **Reference**: `CLAUDE.md` §3 文件入口

</details>

---

### WMOM-20260503-03 — Root CLAUDE.md 改為 windMindOM 產品脈絡

- **Status**: done
- **Milestone**: M1
- **Priority**: high
- **Estimate**: 0.5 工作天
- **Owner**: 劉老師（pre-session, 2026-05-02）
- **Description**:
  既有 root `CLAUDE.md` 已於 2026-05-02 baseline commit 改為 windMindOM v0.8.1
  產品脈絡（5 modules、ICP、其他 7 repo 關係、daily routine、coding 規範）。
  既有 digiWT 版本的 root CLAUDE.md 已備份在 `docs/legacy/`（如未備份則本 issue 含此項）。
- **Deliverable**:
  - `CLAUDE.md`（已是 windMindOM v0.8.1 版本）
  - `docs/legacy/digiwt_CLAUDE.md`（如尚未備份，補上）
- **Reference**: 本檔案開頭 `CLAUDE.md` §1-15

---

### WMOM-20260503-04 — Pitch deck v0.8.1 改版

- **Status**: done（2026-05-04 完成）
- **Milestone**: M1
- **Priority**: high
- **Estimate**: 1-2 工作天 → **實際半天**（先 outline 對齊、後 build；用戶選 Journal 主題不影響故事線）
- **Owner**: Claude (session 2026-05-04)
- **Completion summary**:
  - ✅ Outline 先 source of truth：[`docs/sales/pitch_deck_v0.8.1_outline.md`](docs/sales/pitch_deck_v0.8.1_outline.md)（10 主 + 2 附錄、每張視覺指示、v0.5→v0.8.1 9 項差異對照）
  - ✅ 主 deck 12 張：[`docs/sales/pitch_deck_v0.8.1.pptx`](docs/sales/pitch_deck_v0.8.1.pptx) + PDF（760 KB / 12 頁）
  - ✅ Onepager A4 直式：[`docs/sales/pitch_deck_v0.8.1_onepager.pptx`](docs/sales/pitch_deck_v0.8.1_onepager.pptx) + PDF（426 KB / 1 頁）
  - ✅ **Journal 主題**（米白墨綠期刊風 / 學術襯線書冊風） — 用戶決定取代原 Navy
  - ✅ Builder script: `tools/pitch_deck/build_v081_pitch.js` + `build_v081_onepager.js`（pptxgenjs，可重 build）
  - ✅ QA：python-pptx structural check 12 張 + 表格 8×8 + 頁腳 / 章節序號齊全
  - ✅ PDF 轉檔：PowerPoint COM via PowerShell（本機無 LibreOffice 的解法）
- **Reference**:
  - [`docs/sales/pitch_deck_v0.8.1_outline.md`](docs/sales/pitch_deck_v0.8.1_outline.md)（大綱 source of truth）
  - [`tools/pitch_deck/`](tools/pitch_deck/)（pptxgenjs builder）
  - [`work-logs/2026-05/2026-05-04-pitch-deck-v081.md`](work-logs/2026-05/2026-05-04-pitch-deck-v081.md)（session 紀錄）

<details><summary>📜 原始 issue description</summary>

- **Description**:
  把 v0.5 pitch deck（windMindOM 早期 framework 定位）改寫為 v0.8.1
  「**離岸風場運維廠商工具**」定位。
  - 主視覺改為「Operator-focused tool」
  - 套餐改為 Operator Basic / Pro / Enterprise（取代 v0.5 的「整合容器」分層）
  - 加上 5 modules 一張圖（monitoring / workflow / cost / reporting / knowledge）
  - 加上 simulator-first demo flow（**無實場可成立**是 sales killer feature）
  - 第一個目標客戶：Z72 機型運維廠商
  - 用 `pptx-jliu-style` skill 出 Navy 主題（科技類）→ 改 Journal
- **Deliverable**:
  - `docs/sales/pitch_deck_v0.8.1.pptx`
  - `docs/sales/pitch_deck_v0.8.1_outline.md`（投影片大綱）
  - 一頁 onepager PDF（給 cold email 附件用）
- **Depends on**: WMOM-20260503-02（先有 v0.5 baseline 才能改版）
- **Blocks**: WMOM-20260503-05（接觸客戶要先有可寄的 deck）
- **Reference**:
  - `docs/product/PRODUCT_VISION.md`（套餐分層、ICP）
  - `CLAUDE.md` §15 「第一個客戶定 Z72」

</details>

---

### WMOM-20260503-05 — Friendly 客戶接觸名單

- **Status**: deferred（2026-10-21 DEC-20261021-01：商業時程暫停；原狀態 in_progress，infrastructure done 2026-05-04）
- **Milestone**: M1
- **Priority**: medium
- **Estimate**: 0.5 工作天（infrastructure）+ 持續整月（contact）
- **Owner**: 劉老師（contact 執行）/ Claude session 2026-05-04（infrastructure）
- **Infrastructure done（2026-05-04）**:
  - ✅ [`docs/sales/friendly_contacts.md.template`](docs/sales/friendly_contacts.md.template) — 4 大渠道分類（NCUT 學界 / Bachmann / 第三階段運維分包商 / 業界研討會）+ contact entry 模板
  - ✅ [`docs/sales/outreach_script.md`](docs/sales/outreach_script.md) — cold email 3 範本（介紹 / cold / follow-up）+ 30 分鐘 demo agenda + objection handling FAQ + 寄送 logistics
  - ✅ [`docs/sales/customer_feedback/README.md`](docs/sales/customer_feedback/README.md) + [`_TEMPLATE.md`](docs/sales/customer_feedback/_TEMPLATE.md) — demo 後 24 小時內紀錄結構
  - ✅ `.gitignore`：`friendly_contacts.md` + `customer_feedback/202*-*-*-*.md` 不入 git（PII），但模板與 README 可 commit
- **Pending（劉老師執行）**:
  - ⬜ `cp friendly_contacts.md.template friendly_contacts.md`，從 4 大渠道盤 5-10 位潛在 contact
  - ⬜ 寄出 3-5 封 cold email（用 outreach_script.md 範本 A / B）
  - ⬜ 約到第一場 30 分鐘 demo（M1 月底前）
  - ⬜ Demo 後 24 小時內寫 `customer_feedback/YYYY-MM-DD-{客戶代號}.md`
- **完成定義**：1+ 場 demo done + feedback 寫進 customer_feedback/ → 標 done
- **Depends on**: WMOM-20260503-04（done — deck 已就位）
- **Reference**:
  - `docs/product/PRODUCT_VISION.md` §ICP（運維廠商）
  - `work-logs/2026-05/2026-05-04-friendly-contacts.md`（infrastructure session 紀錄）

---

## M2（2026-06）— Cost module（從 ECN 移植）

### WMOM-20260504-01 — ECN K13 baseline + 移植規劃（discovery-first）

- **Status**: done（2026-05-04 完成）
- **Milestone**: M2
- **Priority**: critical（**M2 第一個 issue**，blocking 所有後續 cost migration）
- **Estimate**: 0.5 工作天
- **Owner**: Claude (session 2026-05-04)
- **Completion summary**:
  - ✅ 在 ECN 跑 4 支 test 全 pass（cost_cal + waiting_time × 3 + monte_carlo），抓到 K13 黃金數字
  - ✅ 寫 [`docs/legacy/ecn_k13_baseline.md`](docs/legacy/ecn_k13_baseline.md)：K13 reference vs computed 偏差表 + 4 季 breakdown + Monte Carlo + LCOE = 72.94 EUR/MWh + 重跑 SOP
  - ✅ 寫 [`docs/legacy/ecn_engine_inventory.md`](docs/legacy/ecn_engine_inventory.md)：4 submodule × ~3,000 行 inventory + 跨模組依賴 + migration mapping + 風險評估 + 不移的東西明列
  - ✅ 在 `modules/cost/` 建 skeleton（10 個 sub-namespace `engine/{cost_cal,waiting_time,monte_carlo,var_fluct}` + `models/` + `routers/` + `schemas/` + `tests/` + `data/demo/`），import smoke test pass
  - ✅ 確認 ECN engine **完全 pure compute**（grep 無 `app.models / app.schemas / app.config` 引用），migration 邊界乾淨
- **Key decisions documented**:
  - windMindOM `modules/cost/` 結構鏡像 ECN backend/app/，降低移植 risk
  - 只移 engine（4 submodule），**不**移 models / routers / schemas / database / utils — windMindOM 自己做
  - 推薦 migration 順序：waiting_time → cost_cal → monte_carlo → var_fluct（總估時 3-3.5 天）
  - 浮點誤差容忍：< 1e-6（嚴格 numerical equivalence）
- **Reference**:
  - [`docs/legacy/ecn_k13_baseline.md`](docs/legacy/ecn_k13_baseline.md)（K13 黃金數字）
  - [`docs/legacy/ecn_engine_inventory.md`](docs/legacy/ecn_engine_inventory.md)（移植計畫 + risk）
  - [`work-logs/2026-05/2026-05-04-ecn-k13-baseline.md`](work-logs/2026-05/2026-05-04-ecn-k13-baseline.md)（session 紀錄）

---

### WMOM-20260504-08 — Cost dashboard frontend（M2 收官）

**Polish update（2026-05-04 同日）**：
- VarFluct chart 軸 label / legend 重疊修復（移除過長右軸 label，靠 legend 顏色說明；增加 chart 高度 + bottom margin）
- 全頁中文 i18n（用既有 `useI18n` hook + `ui()` 模式，與 maintenance / history page 一致）：
  panel title / subtitle / button / metric label / chart legend keys / season names 全雙語
- 預設 lang 從 `localStorage.windFarmLang` 讀（既有設計，預設 zh）
- Vite build 仍 pass（0 TS errors）

---


- **Status**: done（2026-05-04 完成）
- **Milestone**: M2
- **Priority**: high
- **Estimate**: 1-2 工作天 → **實際 ~30 分鐘**
- **Owner**: Claude (session 2026-05-04)
- **Completion summary**:
  - ✅ `frontend/services/costService.ts` (160 行) — TypeScript API client + 完整 type chain 對齊 backend pydantic schemas
  - ✅ `frontend/hooks/useCostData.ts` (70 行) — `useAsync` 通用 hook，4 個 endpoint state（data/loading/error/run）
  - ✅ `frontend/components/CostPage.tsx` (440 行) — 4 panel dashboard：
    - **ForecastPanel**: 6 metric cards + 4 季 stacked bar chart（auto-run on mount）
    - **LCOEPanel**: capex/discount input → LCOE breakdown
    - **MonteCarloPanel**: n_sim/seed input → P10/P50/Mean/P90 bar
    - **VarFluctPanel**: 20 年 line chart（Total Effort + Multiplier + Availability 三線）
    - 共用 UI bits: MetricCard / Panel / Btn / ErrorBox + money formatter
  - ✅ `frontend/App.tsx` 加 nav button (Cost icon) + view router case
  - ✅ Vite production build pass：710 modules, 1020 KB（含 recharts），0 TS errors
- **可即時測試**:
  ```bash
  python run.py                    # backend
  cd frontend && npm run dev       # frontend
  # → http://localhost:5173 → 點 nav "Cost"
  ```
- **Reference**:
  - [`work-logs/2026-05/2026-05-04-cost-frontend.md`](work-logs/2026-05/2026-05-04-cost-frontend.md)
  - [`frontend/components/CostPage.tsx`](frontend/components/CostPage.tsx)

---

### WMOM-20260504-07 — FastAPI cost router（4 endpoints）

- **Status**: done（2026-05-04 完成）
- **Milestone**: M2
- **Priority**: high
- **Estimate**: 0.5-1 工作天 → **實際 ~25 分鐘**
- **Owner**: Claude (session 2026-05-04)
- **Completion summary**:
  - ✅ `modules/cost/routers/cost_router.py` (180 行) — 4 個 POST endpoints：
    - POST /api/cost/forecast    — CostForecastRequest → CostForecastResponse
    - POST /api/cost/lcoe         — LCOERequest → LCOEResponse
    - POST /api/cost/monte-carlo  — MonteCarloRequest → MonteCarloResponse
    - POST /api/cost/var-fluct    — VarFluctRequest → VarFluctResponse
  - ✅ Mount 進主 FastAPI app (`modules/monitoring/server/app.py`)
  - ✅ `modules/cost/tests/test_cost_api.py` (160 行) — **11 tests 全 PASS**：
    - 4 endpoints × bit-perfect baseline 比對
    - validation：unknown dataset → 422、n_simulations < 10 → 422
    - var_fluct custom bathtub override / constant model
  - ✅ 整 modules/ pytest：43 PASS + 1 XFAIL（cost 41 + monitoring 3，6.22s）
  - ✅ Smoke test 主 app 4 routes 成功 mount 在 `/api/cost/*`
- **可即時測試**: `python run.py` → `http://localhost:8100/docs` (FastAPI auto OpenAPI swagger)
- **Reference**:
  - [`work-logs/2026-05/2026-05-04-cost-api.md`](work-logs/2026-05/2026-05-04-cost-api.md)
  - [`modules/cost/routers/cost_router.py`](modules/cost/routers/cost_router.py)
  - [`modules/cost/tests/test_cost_api.py`](modules/cost/tests/test_cost_api.py)

---

### WMOM-20260504-09 — SQLite 並發 lock 修復（hotfix）

- **Status**: done（2026-05-04 完成）
- **Milestone**: M1 follow-up（hotfix，不在原規劃 issue 內）
- **Priority**: high（production crash — 用戶實際跑 monitoring 時撞到）
- **Estimate**: 0.25 工作天 → **實際 ~25 分鐘**
- **Owner**: Claude (session 2026-05-04)
- **Trigger**: 劉老師執行 `python run.py` 時 log 噴 `sqlite3.OperationalError: database is locked`，500 Error 在 `/api/maintenance/technicians`
- **Root cause**:
  - `Storage._get_conn()` 與 `FarmRegistry._get_conn()` 開 SQLite 沒設 PRAGMA
  - 預設 `journal_mode=DELETE` + `busy_timeout=0` → 撞鎖立刻 raise
  - 4 thread 並發（FastAPI handlers / DataBroker write / maintenance DELETE / simulator）撞鎖機率高
- **Completion summary**:
  - ✅ 新增 `modules/monitoring/server/sqlite_utils.py` (55 行) — `open_sqlite()` helper 統一設 WAL + synchronous=NORMAL + busy_timeout=5000
  - ✅ 改 `storage.py` `_get_conn` + `_init_db` 用新 helper
  - ✅ 改 `farm_registry.py` `_get_conn` 用新 helper
  - ✅ 新增 `modules/monitoring/tests/test_storage_concurrency.py` (130 行) — 3 tests
    - `test_pragmas_applied` — 驗證 connection 真的有 WAL + busy_timeout
    - `test_concurrent_read_write_no_lock` — 4 thread 並發 1 秒，0 lock errors（reader×2 + writer + deleter，~8,800 ops）
    - `test_storage_basic_crud_still_works` — regression: CRUD 仍正常
  - ✅ 整 modules/ test suite：32 PASS + 1 XFAIL（cost 30 + monitoring 3）
- **未動**: `modules/monitoring/scada_system.py` 的 4 個 sqlite3.connect()（看似 legacy，與 Storage 不共用 DB path，未在 crash 路徑上）
- **Reference**:
  - [`work-logs/2026-05/2026-05-04-sqlite-lock-fix.md`](work-logs/2026-05/2026-05-04-sqlite-lock-fix.md)
  - [`modules/monitoring/server/sqlite_utils.py`](modules/monitoring/server/sqlite_utils.py)
  - [`modules/monitoring/tests/test_storage_concurrency.py`](modules/monitoring/tests/test_storage_concurrency.py)

---

### WMOM-20260504-06 — Cost adapter + pydantic schemas（M2 抽象層）

- **Status**: done（2026-05-04 完成）
- **Milestone**: M2
- **Priority**: high
- **Estimate**: 0.5-1 工作天 → **實際 ~1 小時**
- **Owner**: Claude (session 2026-05-04)
- **Completion summary**:
  - ✅ `modules/cost/adapter.py` (393 行)：`EngineParams` dataclass + `load_k13_engine_params(stochastic=)` + 4 個 result→response 轉換器
  - ✅ `modules/cost/schemas/cost_schemas.py` (198 行)：10 個 pydantic models（Request × 4 + Response × 4 + 子 model × 2）
  - ✅ Refactor 3 個 engine test 用新 loader：
    - test_k13_equivalence.py: 362 → 155 行（省 207）
    - test_monte_carlo.py: 370 → 203 行（省 167）
    - test_var_fluct.py: 402 → 243 行（省 159）
    - test_waiting_time.py 不動（讀 metocean CSV，scope 不重複）
  - ✅ `modules/cost/tests/test_adapter.py` (207 行)：9 tests 涵蓋 K13 loader + 4 個 result→response + pydantic round-trip + regression gate
  - ✅ 整 cost module pytest：**29 PASS + 1 XFAIL**（4.17s，比 -05 多 9 個 adapter test）
- **Code metrics**: tests 1439 → 1113（省 326）；adapter + schemas +591；淨 +265 行
- **Reference**:
  - [`work-logs/2026-05/2026-05-04-cost-adapter.md`](work-logs/2026-05/2026-05-04-cost-adapter.md)
  - [`modules/cost/adapter.py`](modules/cost/adapter.py)
  - [`modules/cost/schemas/cost_schemas.py`](modules/cost/schemas/cost_schemas.py)
  - [`modules/cost/tests/test_adapter.py`](modules/cost/tests/test_adapter.py)

---

### WMOM-20260504-05 — `engine/var_fluct/` 移植（4 engine 收官）

- **Status**: done（2026-05-04 完成）
- **Milestone**: M2
- **Priority**: medium
- **Estimate**: 0.5 工作天 → **實際 ~25 分鐘**
- **Owner**: Claude (session 2026-05-04)
- **Completion summary**:
  - ✅ 3 engine files (360 行) 從 ECN 複製 + sed 改 import + grep 確認無 ECN-specific 依賴
  - ✅ ECN 沒有對應 unit test → **從零寫 9 tests**
  - ✅ `tools/pin_var_fluct.py` 取 ~30 個 pinned 數字（20 年 bathtub 曲線 + 6 邊界 + Year 1/10/20 完整 YearResult + Summary）
  - ✅ `modules/cost/tests/test_var_fluct.py` 9 tests 全 PASS：
    - bathtub_default_curve / bathtub_edges / bathtub_curve_helper
    - varfluct_lifetime_length / year_1_pinned (early peak 1.5x) / year_10_pinned (mid life) / year_20_pinned (late peak 2.0x) / summary_pinned / year_index_consistency
  - ✅ Cross-test invariant: Year 10 var_fluct availability == -03 cost_cal pinned baseline (0.9402)
- **整 cost module pytest**: **20 PASS + 1 XFAIL**（4.88s，含 -02/-03/-04/-05 累計 21 tests）
- **4 個 ECN engine submodule 全部 ported**: cost_cal + waiting_time + monte_carlo + var_fluct
- **Reference**:
  - [`work-logs/2026-05/2026-05-04-var-fluct-migration.md`](work-logs/2026-05/2026-05-04-var-fluct-migration.md)（session 紀錄）
  - [`modules/cost/tests/test_var_fluct.py`](modules/cost/tests/test_var_fluct.py)

---

### WMOM-20260504-04 — `engine/monte_carlo/` 移植 + LCOE bit-perfect

- **Status**: done（2026-05-04 完成）
- **Milestone**: M2
- **Priority**: high
- **Estimate**: 0.5 工作天 → **實際 ~25 分鐘**
- **Owner**: Claude (session 2026-05-04)
- **Completion summary**:
  - ✅ 4 engine files (674 lines) 從 ECN 複製到 `modules/cost/engine/monte_carlo/`，sed 改 import
  - ✅ Grep 確認 monte_carlo 完全乾淨（無 ECN-specific 依賴），跟 cost_cal 一樣
  - ✅ ECN 用 `np.random.default_rng(seed)` modern API，seed=42 完全 reproducible
  - ✅ `tools/pin_monte_carlo.py` 一次性工具取 21 個 pinned 數字（4 deterministic + 11 percentile + 6 LCOE，含 LCOE = 72.94 EUR/MWh）
  - ✅ `modules/cost/tests/test_monte_carlo.py` 5 tests 全 PASS：
    - `test_mc_deterministic_pinned` — 4 metric bit-perfect（reuse cost_cal）
    - `test_mc_percentiles_pinned` — 11 percentile bit-perfect
    - `test_mc_lcoe_pinned` — LCOE 72.94 EUR/MWh bit-perfect
    - `test_mc_sanity_checks` — P10<P50<P90 / std>0 / CDF monotonic
    - `test_mc_tornado` — bars > 0 且 cost_range 排序正確
- **整個 cost module pytest**: 11 PASS + 1 XFAIL（含 -02/-03/-04 累計 12 tests）
- **Reference**:
  - [`work-logs/2026-05/2026-05-04-monte-carlo-migration.md`](work-logs/2026-05/2026-05-04-monte-carlo-migration.md)（session 紀錄）
  - [`modules/cost/tests/test_monte_carlo.py`](modules/cost/tests/test_monte_carlo.py)

---

### WMOM-20260504-03 — `engine/cost_cal/` 移植 + K13 equivalence（M2 主菜）

- **Status**: done（2026-05-04 完成）
- **Milestone**: M2
- **Priority**: critical（M2 主菜，K13 主驗證 gate）
- **Estimate**: 1-1.5 工作天 → **實際 ~30 分鐘**（SOP 第二次跑就快很多）
- **Owner**: Claude (session 2026-05-04)
- **Completion summary**:
  - ✅ 8 engine files (957 lines) 從 ECN 複製到 `modules/cost/engine/cost_cal/`，sed 改 import
  - ✅ Grep 確認 cost_cal **完全乾淨**：無任何 ECN-specific 依賴（比 waiting_time 更乾淨，不需要 stub 任何 function）
  - ✅ 寫 `tools/pin_cost_cal.py` 一次性工具取 ECN baseline 26 個數字（用 `repr()` 取 float64 完整精度）→ 跑完刪掉
  - ✅ `modules/cost/tests/test_k13_equivalence.py`：3 tests 全 PASS
    - `test_k13_migration_equivalence_pinned` — 6 top-level metrics（availability time/energy、revenue loss、repair cost、total effort、cost per kWh）bit-perfect
    - `test_k13_migration_equivalence_seasonal` — 4 seasons × 5 cost subcategories（material / equipment / revenue_loss / preventive_material / fixed_cost）bit-perfect
    - `test_k13_cost_calculation` — ECN V5 reference 比對（與 ECN 原版同 tolerance 5-30%）
  - ✅ 用 `@pytest.fixture(scope="module")` 共用 K13 結果，3 tests 跑 0.22s
- **整個 cost module pytest**: 6 PASS + 1 XFAIL（含 -02 waiting_time 的 4 tests）
- **Reference**:
  - [`work-logs/2026-05/2026-05-04-cost-cal-migration.md`](work-logs/2026-05/2026-05-04-cost-cal-migration.md)（session 紀錄）
  - [`modules/cost/tests/test_k13_equivalence.py`](modules/cost/tests/test_k13_equivalence.py)（3 tests + 26 pinned 數字）

---

### WMOM-20260504-02 — `engine/waiting_time/` 移植 + K13 equivalence

- **Status**: done（2026-05-04 完成）
- **Milestone**: M2
- **Priority**: high（migration pattern 樹立用）
- **Estimate**: 0.5 工作天
- **Owner**: Claude (session 2026-05-04)
- **Completion summary**:
  - ✅ 7 engine files (1,059 lines) 從 ECN 複製到 `modules/cost/engine/waiting_time/`，sed 一鍵改 import path
  - ✅ Stub `data_processor.preprocess_metocean_data()` — 唯一 ECN-specific 依賴（function-level lazy import 到 SQLAlchemy ORM），engine pipeline 不會走到
  - ✅ K13 demo data (7 檔，~32k 行) 搬到 `modules/cost/data/demo/`
  - ✅ ECN test 適配 → `modules/cost/tests/test_waiting_time.py`：path 改、return → assert、加 xfail with reason
  - ✅ 加 `test_migration_equivalence_pinned`：用 `repr()` 取 ECN float64 完整精度做 pin，windMindOM 必須 bit-perfect 一致
  - ✅ 4 tests 結果：3 PASS（含 migration equivalence）+ 1 XFAIL（pre-existing ECN issue：spring/summer K13 ref 對不上 ECN compute，與 migration 無關）
- **Migration pattern 樹立**（後續 cost_cal / monte_carlo / var_fluct 沿用）:
  1. cp + sed 改 import
  2. grep `from app\.` 找 ECN-specific 依賴 → stub or migrate
  3. 適配 test：path 改、return → assert
  4. 加 pinned equivalence test 用 `repr()` 取精度
  5. xfail with reason 標記 pre-existing ECN issue
- **Reference**:
  - [`work-logs/2026-05/2026-05-04-waiting-time-migration.md`](work-logs/2026-05/2026-05-04-waiting-time-migration.md)（session 紀錄）
  - [`modules/cost/tests/test_waiting_time.py`](modules/cost/tests/test_waiting_time.py)（4 tests）

---

## M3-M4 Planning Open（劉老師 2026-05-04 提的 product 議題）

### WMOM-20260504-10 — Cost ↔ Wind farm config 整合（規劃缺口）

- **Status**: done（2026-05-04 完成 — M3 第一週插入工作）
- **Milestone**: M3（第一週）
- **Priority**: high（M2 demo OK 但對 friendly customer 不夠 personalize）
- **Estimate**: 1-2 工作天 → **實際半天**（K13 overlay 模式收斂得快）
- **Owner**: Claude (session 2026-05-04)
- **Branch**: `claude/issue-20260504-10-2026-05-04`
- **Work-log**: [`work-logs/2026-05/2026-05-04-cost-farm-integration.md`](work-logs/2026-05/2026-05-04-cost-farm-integration.md)
- **Completion summary**:
  - ✅ `cost_inputs.json` schema + `data/farms/{台中港曲風場,彰化離岸風場台電}/cost_inputs.json` 兩個 demo
  - ✅ `adapter.py` 加 `FarmDatasetMeta` + `load_engine_params_from_farm()`：三層 lookup（farm_overlay → registry_derived → k13_fallback）
  - ✅ `schemas/cost_schemas.py`：dataset 從 `Literal["k13"]` 改 str；4 個 response 加 optional `dataset_meta`
  - ✅ `cost_router.py`：`_resolve_dataset()` 統一處理 `k13` / `farm:{id}` / 未知值（404）
  - ✅ Tests +9：5 個 adapter farm loader（overlay / fallback / registry_derived / unknown / unknown_fields filter）+ 4 個 API endpoint（farm overlay / k13 meta / fallback / empty farm_id 422）
  - ✅ Frontend `CostPage.tsx` 加 dataset selector dropdown（K13 + 動態 farm list 從 `/api/farms` 拉）+ `DatasetMetaBadge` 顯示 4 種 source；切 dataset 自動 re-run forecast
  - ✅ `docs/product/MVP_ARCHITECTURE.md` 補節 5.4「Cost ↔ Farm config 整合」
  - ✅ 整 modules pytest：52 PASS + 1 XFAIL（cost 49 / monitoring 3）；frontend Vite build 0 TS error
- **Reference**:
  - [`modules/cost/data/farms/README.md`](modules/cost/data/farms/README.md)
  - [`modules/cost/adapter.py`](modules/cost/adapter.py)（`load_engine_params_from_farm` + `FarmDatasetMeta`）
  - [`docs/product/MVP_ARCHITECTURE.md`](docs/product/MVP_ARCHITECTURE.md) §5.4
  - [`work-logs/2026-05/2026-05-04-cost-farm-integration.md`](work-logs/2026-05/2026-05-04-cost-farm-integration.md)
- **Source**: 劉老師 2026-05-04 收工提問："cost model 跟模擬風機 / 未來實際風機 有連結嗎？"
- **問題描述**:
  目前 `modules/cost/adapter.py` 的 `load_k13_engine_params()` 完全 hard-coded 讀 K13 dataset
  （130 turbines, 4 MW, EUR-based, North Sea offshore wind ECN reference）。
  **與既有 monitoring 完全脫鉤**：
  - 14 台模擬風機（Z72, MW range, 台中港）跑著
  - cost engine 跑著
  - 兩邊互不知道對方存在
- **客戶問會被問倒的**:
  > 「我的風場只有 30 台 Vestas V164，你算 130 台 K13 給我看幹嘛？」
- **要做什麼**:
  1. **設計 farm-aware cost dataset schema**（per-customer JSON）
     - 風場參數：turbine count、capacity_kw、location（→ vessel rates）、kWh tariff、CAPEX
     - 故障率：per-turbine-model FTC table（Z72 / Vestas / SGRE 各別 MTBF）
     - 設備 / 船：local market rates（台灣海域 ≠ 北海）
  2. **adapter 多支援一個 entry point**：
     `load_engine_params_from_farm(farm_id)` — 從 `monitoring/farm_registry` 取 farm config
     + 對應 cost dataset → engine params
  3. **API endpoint 加 dataset 參數**：
     `POST /api/cost/forecast { "dataset": "farm:taichung-z72-001" }`（vs `"k13"`）
  4. **預設 fallback**：找不到 farm-specific dataset 時用 K13 + warning
- **Deliverable**:
  - `modules/cost/data/farms/{farm_id}/cost_inputs.json` 雛形
  - `adapter.py` 加 `load_engine_params_from_farm(farm_id)`
  - frontend 「dataset selector」（dropdown 選 K13 demo / 真實 farm）
  - `docs/product/MVP_ARCHITECTURE.md` 補一節「Cost ↔ Farm config 整合」
- **Reference**:
  - 已在 cost engine 的 K13_FTC_DEFAULTS / K13_MC_EQUIPMENT 是這個方向的 hard-code 版

---

### WMOM-20260504-13 — Cost 系列 fetch 加 AbortController 防 race

- **Status**: done（2026-05-23 完成 — autonomous daily worker）
- **Milestone**: M5 / M6（不阻塞 demo）
- **Priority**: low
- **Estimate**: 0.25 工作天 → **實際 ~0.25d**（frontend only）
- **Owner**: Claude (session 2026-05-23)
- **Branch**: `claude/issue-WMOM-20260504-13-2026-05-23`
- **Source**: code-reviewer 對 WMOM-10 的 finding #5（2026-05-04）
- **Completion summary**:
  - ✅ `frontend/services/costService.ts`：`postJSON` + `costApi`×4（forecast/lcoe/monteCarlo/varFluct）加 optional `AbortSignal` 參數透傳給 `fetch`（純擴充，不帶 signal 的呼叫行為不變）
  - ✅ `frontend/hooks/useCostData.ts`：`useAsync.run` 三道防線消除 race：
    1. `useRef<AbortController>` 追蹤最新 in-flight request，下一筆 run 前先 `abort()` 上一筆
    2. `signal.aborted` 早退 → 即使舊 fetch 已 resolve 也不 `setData` 蓋掉新結果
    3. `controllerRef.current === controller` loading guard → 只有最新 request 結束 loading
  - ✅ `isAbortError` 接 `DOMException` + `Error`（瀏覽器原生 / polyfill 兩種）；`reset()` 也 abort + 清 loading；`useEffect` cleanup 在 unmount abort 仍 in-flight 的 request
  - ✅ Verify：`tsc --noEmit` 0 errors + `vite build` 748 modules / 4.58s / 0 errors；backend 未動（zero regression）
  - ✅ Code review 1 must + 1 should + 1 nice：should（isAbortError 補 DOMException）採納；must（reset 與 in-flight run 交錯疑 loading 殘留）以 timeline 推導判定**非真 bug**（reset 已 unconditional setLoading(false)；await resolve→finally 之間 microtask 不可插入外部 callback），不採納 hacky dead-controller，改加註解文件化
- **驗收**（劉老師本機 dev 手動）:
  - dev mode 切 dataset 5 次，最終顯示的 forecast 對應最後一次選的 dataset ✅（邏輯保證）
  - 取消舊 fetch 不會 throw 進 error state ✅（isAbortError + signal.aborted 早退）
- **已知限制**: frontend 無測試框架（無 vitest/jest），未加自動化 regression test — 為 0.25d 小工不引入整套 harness；建議另開 issue 一次導入 vitest+RTL
- **Reference**:
  - [`frontend/hooks/useCostData.ts`](frontend/hooks/useCostData.ts)
  - [`frontend/services/costService.ts`](frontend/services/costService.ts)
  - [`work-logs/2026-05/2026-05-23-cost-abortcontroller.md`](work-logs/2026-05/2026-05-23-cost-abortcontroller.md)（session 紀錄）

---

### WMOM-20260505-01 — Snapshots 表失控（41.9 GB SQLite hotfix）

- **Status**: done（2026-05-05 — PR #3 merged, VACUUM 釋放 41 GB 確認）
- **Milestone**: M1 follow-up（hotfix — production blocker，不在原規劃 issue 內）
- **Priority**: critical（production data growth — 17.5 天累積 41.9 GB；不修一個月可達 1 TB+）
- **Estimate**: 0.5-1 工作天
- **Owner**: Claude (session 2026-05-05)
- **Branch**: `claude/issue-20260505-01-2026-05-05`
- **Trigger**: 劉老師 2026-05-05 截圖 — 彰化離岸風場台電 farm 的 `wind_farm.db` 累積到 41.9 GB
- **Root cause analysis**:
  - `turbine_snapshots` 表 1,081 萬 row 佔絕大部分容量
  - 17.5 天範圍 / 19,594 個 distinct event_ref / 每 event 平均 606 row（10 分鐘 1Hz capture）
  - **三個放大因子疊加**：
    1. `storage.run_cleanup` **不清** snapshots（schema 註解寫 permanent，但實際是 bug — 沒有 retention）
    2. `data_broker._trigger_snapshot` 每次重新 trigger 時 retroactively 寫入 ~10 分鐘 in-memory history → 同類 event 重 trigger 時放大
    3. simulator state machine 在 stop=7 附近 flapping，每幾秒對同一台同一原因 emit 新 event_ref
  - 觀察證據：top event_ref 全是 `stop:WT007:7:...` 在 80 秒內連 trigger 11 次新 event
- **修法（3 件事一起做）**:
  1. `storage.run_cleanup` 加 `snapshots_retention_days` 參數（預設 7 天），DELETE FROM turbine_snapshots WHERE timestamp < cutoff
  2. `data_broker._trigger_snapshot` 加 dedupe + cooldown：
     - event_class（去掉 timestamp 部分，e.g. `stop:WT007:7`）作 dedupe key
     - 同類在 cooldown 期間（預設 5 分鐘）→ 僅延長現有 window，不重新 retroactive write
  3. 提供 `tools/vacuum_db.py` — 用 `VACUUM INTO` 寫到 sibling 路徑再 swap，避開 SQLite 原 VACUUM 需 2× 空間需求（41.9 GB 場景吃 84 GB）
- **Tests**:
  - test_storage_cleanup_snapshots_with_retention
  - test_data_broker_snapshot_dedupe_within_cooldown
- **Deliverable**:
  - 修改 `modules/monitoring/server/storage.py`（run_cleanup + 對應 maintenance_thread caller）
  - 修改 `modules/monitoring/server/data_broker.py`（_trigger_snapshot dedupe）
  - 新增 `modules/monitoring/tests/test_storage_cleanup.py` + `test_broker_snapshot_dedupe.py`
  - 新增 `tools/vacuum_db.py`（CLI tool，VACUUM INTO + swap）
- **Reference**:
  - 觀察分析資料：`/tmp/db_check2.py` 取樣結果（17.5 天 / 19,594 events / 606 row/event / 2,441 bytes/row）
  - 根因關鍵程式碼：[`data_broker.py:397`](modules/monitoring/server/data_broker.py) `_trigger_snapshot`
  - 根因關鍵程式碼：[`storage.py:520`](modules/monitoring/server/storage.py) `run_cleanup`（沒清 snapshots）

---

### WMOM-20260504-12 — Frontend 長時間執行記憶體成長（觀察）

- **Status**: in_progress（2026-05-24 — autonomous daily worker：root cause WS 殭屍重連洩漏已根治 + 卡片 React.memo；待劉老師 24h 記憶體驗收後 close）
- **Milestone**: M5 / M6（不阻塞 demo，可選優化）
- **Priority**: low → **medium**（進場發現含真 bug：WS 殭屍重連 leak）
- **Estimate**: 0.5-1 工作天
- **Owner**: Claude (session 2026-05-24)
- **Branch**: `claude/upbeat-davinci-348BY`
- **Progress（2026-05-24）**:
  - ✅ **真因 = suspect #4：WS 殭屍重連洩漏**。`useRealtimeData` 的 `ws.onclose` 無條件 `setTimeout(connect, 3000)`；unmount cleanup 呼叫 `ws.close()` 非同步觸發 onclose，在 cleanup 跑完後又排一條清不到的重連 timer → 殭屍 WebSocket 無限累積（每條每次 push 都呼叫 setTurbines）。React 18 Strict Mode dev 雙觸發立刻引爆 = 劉老師回報的 dev 記憶體成長。**修法**：`disposed` 旗標貫穿 connect/onopen/onmessage/onclose/onerror/poll；cleanup 設 disposed=true + 先解除 ws 四個 handler 再 close() + 清 timer/interval；initial REST fetch 加 cancelled guard。
  - ✅ **suspect #1：卡片 React.memo**。`FarmOverview` 的 `TCard` / `CompactTile` 加 `React.memo` + 自訂 `areEqual`（只比渲染欄位 + 新增 `lang` prop），父層因非資料因素 re-render（檢視模式切換 / 健康輪詢 / modal）時跳過 14 張 SVG 重繪。onClick/tr 刻意排除（onClick stale 由 App `liveTurbine` 以 id 反查保證；tr 為 lang 純函式；theme 走 context 不受 memo 影響）。
  - ⏭️ **suspect #2（selective setState）不做** — 已被卡片層 areEqual 取代（per-card 比較更直接）。
  - ⏭️ **suspect #3（Recharts leak）不適用 overview** — overview sparkline 走自寫 SVG（`ui/Charts.tsx`），非 Recharts；只 HistoryPage 用 recharts，若該頁長跑有 leak 另開 issue。
  - ⏭️ **suspect #5（升級/pin recharts）** 不在本 PR scope。
  - **Verify**: tsc 0 errors + vite build 748 modules / ~3.4s / 0 errors；backend 未動 zero regression。Code review 1 must（onClick stale，判定非 bug）+ 2 should（onerror disposed guard 採納；compactTileEqual turState 不採納）+ 1 nice（history reference 比較，判定非 bug）。
  - **註**：issue 描述的元件名 `MiniTrendChart`/`TurbineCard` 在 5/07 UI 改版（WMOM-20260507-01）後已不存在，實際目標改為 `TCard`/`CompactTile`。
- **待 close 條件**: 劉老師本機 dev 長跑驗收 — (1) Strict Mode 來回切頁不再累積多條 `[WS] Connected`，WS 連線數穩定為 1；(2) 24h 連續執行記憶體成長 < 50%。
- **Reference**:
  - [`frontend/hooks/useRealtimeData.ts`](frontend/hooks/useRealtimeData.ts)（WS 生命週期修復）
  - [`frontend/components/FarmOverview.tsx`](frontend/components/FarmOverview.tsx)（TCard/CompactTile React.memo）
  - [`work-logs/2026-05/2026-05-24-frontend-realtime-memory-fix.md`](work-logs/2026-05/2026-05-24-frontend-realtime-memory-fix.md)（session 紀錄）
- **觀察結果**:
  - **Backend 儲存有 bug — 見 [WMOM-20260505-01](#wmom-20260505-01--snapshots-表失控419-gb-sqlite-hotfix)**：原本以為 `storage.py` 4 層 tiered retention 正常運作；2026-05-05 發現 turbine_snapshots 沒清 → 失控膨脹
  - **前端跑數小時記憶體成長** = 典型 React SPA 長時間運行 GC 跟不上問題，與資料儲存無關，refresh 即重置
- **可能來源（依嫌疑度）**:
  1. **MiniTrendChart × 14 張卡** — 每張 turbine card 帶一個 Recharts SVG mini-chart，每次 WebSocket push（10s）都 re-render 14 個 SVG，DOM 節點累積
  2. **`useRealtimeData` 整批替換 state** — 每次 WS push 整 array of 14 turbines 全替換而非 selective update，React diff 開銷大
  3. **Recharts ResponsiveContainer** 已知 resize observer / portal listener 在某些版本長時間執行有 leak
  4. WebSocket 重連時的 listener 累積（要查 cleanup）
- **建議的緩解（順序）**:
  1. 對 TurbineCard / MiniTrendChart 加 `React.memo` + 自訂 `areEqual`（只在 power/status 變才 re-render）
  2. `useRealtimeData` selective update：比對舊新 turbine list 只 mutate 改變的，不整批 setState
  3. 評估把 MiniTrendChart 換成 canvas-based（chart.js / 自寫 canvas），跳過 SVG DOM
  4. 加「自動 24h 軟 reload」機制（demo 用）— 簡單暴力但有效
  5. 升級 / pin recharts 版本，看 changelog 有沒有 leak fix
- **不阻塞**: refresh 即解決，不影響資料儲存，不影響客戶 demo（30 分鐘 demo 不會撞到）
- **驗收**: 24 小時連續執行記憶體成長 < 50% 視為可接受
- **Reference**:
  - `frontend/hooks/useRealtimeData.ts:229` — turbines state 整批替換
  - `frontend/components/MiniTrendChart.tsx` — 14 個 SVG re-render 來源

---

### WMOM-20260504-11 — Event-driven cost ledger（M4 增強）

- **Status**: done（2026-11-27；EPIC-SF 第 6 項，DEC-20261127-02。收入與少收的錢由運轉狀態紀錄 × 電價算、不寫進帳本；工單完工時人工與料件寫進帳本〔每張一次、有領料單時料件不另算〕；`GET /api/operations/finance`；月報加發電收入與淨額。設備 / 固定成本、RUL 回饋、前端畫面另開 WMOM-20261127-01。詳見 `work-logs/2026-11/2026-11-27-operations-finance.md`）
- **Milestone**: M4（部分覆蓋）+ **新功能延伸到 M5/M6**
- **Priority**: high
- **Estimate**: 2-3 工作天（M4 既有 work order → ledger 之上補完）
- **Source**: 劉老師 2026-05-04 提問："cost 是否會隨故障/更換零件/發電/停機 來計算（收入支出）？"
- **既有 ROADMAP 涵蓋**:
  - ✅ M4 規劃「Cost ↔ Workflow 雙向: Work Order 完工 → cost ledger（actual）」
  - ✅ `GET /api/cost/ledger` endpoint
  - ✅ `/admin/cost/ledger` UI
- **規劃缺口（要補進來）**:
  1. **收入端**：發電量 × 電價 → 每日 / 每月入帳
     - Source：monitoring 的 `turbine_data` 表（每 10 秒 power_output kW）
     - Aggregate：每日 sum × tariff → daily_revenue table
     - 目前 turbine_data 已 ready，缺 aggregator + ledger entry
  2. **故障即時影響**：fault 發生 → 估推 revenue loss = downtime × expected_power × tariff
     - 整合 `modules/monitoring/scada_system.py` 的 fault scenario detection
     - Push pending revenue_loss 到 ledger（status: estimated → confirmed when 完工）
  3. **零件更換成本 + RUL 影響**：
     - 工單填料件清單 → 對應 component 表 → cost + RUL adjustment
     - 影響下次 monte_carlo 的 freq_min/ml/max（empirical update）
  4. **Ledger schema 設計**：
     ```
     CostLedger {
       id, farm_id, timestamp, type: 'revenue' | 'expense',
       category: 'generation' | 'corrective' | 'preventive' | 'fixed' | 'revenue_loss',
       amount, source_event_id, status: 'estimated' | 'confirmed'
     }
     ```
- **Deliverable**:
  - `modules/cost/models/cost_ledger.py` — SQLAlchemy / dataclass schema
  - `modules/cost/services/revenue_aggregator.py` — turbine_data → daily revenue
  - `modules/cost/services/event_ledger.py` — fault / work-order / inventory → ledger entries
  - 整合 `modules/workflow/work_order.py`（M3 完成後）— 工單完工 → ledger expense
  - 新 endpoint `GET /api/cost/ledger?farm_id=&from=&to=&type=`
  - frontend `/admin/cost/ledger` page — 實際 vs 預測對比
- **依賴**:
  - WMOM-10（farm 整合）必須先做 — ledger 需要 farm_id 維度
  - M3 work order CRUD 完成 — expense ledger 才能寫入
  - M4 inventory 完成 — 零件 cost 才能拆分
- **設計筆記應該寫進**: `docs/product/decision_log.md` DEC-{date}-XX「Cost 從 budget calculator 升級為 real-time ledger」

---

## M3 主線（2026-07）— Workflow Part 1: Work Order + Approval

> M3 主軸：從 z72_etech 取設計 → design notes → walkthrough → Work Order CRUD + 狀態機 + Approval。
> 7 個 sub-issue。`WMOM-20260504-10` (cost↔farm) 已先在 M3 第一週插入完成。

### WMOM-20260504-14 — z72_etech 取設計 + 3 份 design notes（**取材選 A**）

- **Status**: done（2026-05-05 完成 — 三份 DN 全寫 + walkthrough confirmed 一次到位）
- **Milestone**: M3
- **Priority**: critical（M3 spike，已解 blocking）
- **Estimate**: 1-2 工作天 → **實際 1 天**（劉老師全 agree default 建議，walkthrough 跟設計一次合併）
- **Owner**: Claude (session 2026-05-04 / 2026-05-05)
- **Branch**: `claude/issue-20260504-14-2026-05-04` (DN-01 part) + `claude/issue-20260504-15-walkthrough-2026-05-05` (DN-02/03 + walkthrough)
- **Completion summary**:
  - ✅ z72_SCADA_etech repo inventory（盤點報告 + 重構路線圖 + 5+ 個關鍵 module 程式）
  - ✅ DN-01 [Work Order Lifecycle](docs/design-notes/m3/DN-01-work-order-lifecycle.md) — 含 walkthrough 7 Q 答覆 + schema 微調（FollowupKind 二元 / Priority enum / multi-WO constraint / inspection auto-spawn hook）
  - ✅ DN-02 [Approval Multi-level](docs/design-notes/m3/DN-02-approval-multilevel.md) — 4 階 signoff / 工單 2 階 / 領料 3 階 / reject 回 IN_PROGRESS / signoff_history KPI
  - ✅ DN-03 [Inventory ↔ Material Request](docs/design-notes/m3/DN-03-inventory-material-request.md) — 3 欄位庫存 / 估計 vs 實際領料 / 退料 4 種分類 / 多倉預留 / inventory_adjustment_log 給庫管員手動 +/-
  - ✅ [README](docs/design-notes/m3/README.md) — 三份 DN 索引 + etech 10 大模組對照表 + 不取的東西清單
  - ✅ 衍生兩個新 issue：[WMOM-20260505-21](#wmom-20260505-21) (day_work_form) + [WMOM-20260505-22](#wmom-20260505-22) (inspection_schedule)
- **Reference**:
  - [`docs/design-notes/m3/`](docs/design-notes/m3/)（三份 DN + README）
  - [`work-logs/2026-05/2026-05-05-walkthrough-and-dn02-dn03.md`](work-logs/2026-05/2026-05-05-walkthrough-and-dn02-dn03.md)

---

### WMOM-20260504-15 — 30 分鐘 walkthrough 跟劉老師確認 design notes

- **Status**: done（2026-05-05 完成 — 與 -14 合併走完）
- **Milestone**: M3
- **Priority**: high
- **Estimate**: 0.5 工作天 → **實際 30 分**（合併在 -14 內，劉老師逐一答 17 個 Q）
- **Owner**: Claude + 劉老師
- **Completion summary**:
  - ✅ DN-01 7 個 Q 全 confirmed（含 removeFrom / chooseschange / multi-WO / 4 type / weather_window / dayworkForm / inspection）
  - ✅ DN-02 5 個 Q 全 agree default（4 階 signoff / 工單 2 階 vs 領料 3 階 / reject 回 IN_PROGRESS / 線性 / history 保留）
  - ✅ DN-03 5 個 Q 全 agree default（3 欄位庫存 / 系統追蹤部分 + 紙本歸還 / 估計 vs 實際 / 4 種退料分類 / 多倉預留）
  - ✅ Q&A 直接整合進對應 DN 文件（取代原「open questions」section）
  - ✅ 兩個衍生 issue 開好（WMOM-21 + WMOM-22）

---

### WMOM-20260504-16 — Work Order 領域模型 + 狀態機（pure domain）

- **Status**: done（2026-05-05 完成）
- **Milestone**: M3
- **Priority**: critical
- **Estimate**: 1 工作天 → **實際半天**（含 code review fix）
- **Owner**: Claude (session 2026-05-05)
- **Branch**: `claude/issue-20260504-16-2026-05-05`
- **Completion summary**:
  - ✅ `modules/workflow/domain/work_order.py`：4 Enum + ProgressNote + WorkOrderFollowup + WorkOrder dataclass
  - ✅ `modules/workflow/domain/state_machine.py`：TransitionRule + WORK_ORDER_TRANSITIONS（9 rule / 8 action）+ 6 guard + WorkOrderStateMachine + helper
  - ✅ Tests +73：test_work_order.py (20) + test_state_machine.py (53) — 含完整 lifecycle / parametrized 反例 / guard 不污染 state regression
  - ✅ Code review 13 finding 全處理（5 must-fix + 5 should-fix + 3 nice-to-have）
  - ✅ 整 pytest 163 PASS + 1 XFAIL（cost 49 + monitoring 35 + workflow 79）
- **Reference**:
  - [`modules/workflow/domain/`](modules/workflow/domain/)
  - [`work-logs/2026-05/2026-05-05-work-order-domain.md`](work-logs/2026-05/2026-05-05-work-order-domain.md)

---

### WMOM-20260504-17 — Work Order CRUD + REST API + tests

- **Status**: done（2026-05-05 完成）
- **Milestone**: M3
- **Priority**: critical
- **Estimate**: 1 工作天 → **實際 ~1 天**（含 code review 9 finding 全處理）
- **Owner**: Claude (session 2026-05-05)
- **Branch**: `claude/issue-20260504-17-2026-05-05`
- **Completion summary**:
  - ✅ `modules/workflow/repository/`：3 個 SQLAlchemy 2.0 ORM + WorkOrderRepository（CRUD + transition + multi-WO constraint + business_key + event log）
  - ✅ `modules/workflow/schemas/work_order_schemas.py`：10 個 pydantic v2 model
  - ✅ `modules/workflow/routers/work_order_router.py`：11 個 FastAPI endpoints
  - ✅ Mount 進主 FastAPI app
  - ✅ Tests +50：repository 31 + API 19
  - ✅ Code review 9 finding 全處理（3 must-fix + 5 should-fix + 1 nice-to-have）
  - ✅ 整 pytest 213 PASS + 1 XFAIL（cost 49 + monitoring 35 + workflow 129）
- **Reference**:
  - [`modules/workflow/`](modules/workflow/)
  - [`work-logs/2026-05/2026-05-05-work-order-crud-api.md`](work-logs/2026-05/2026-05-05-work-order-crud-api.md)

---

### WMOM-20260504-18 — Approval 多階簽核 + tests

- **Status**: done（2026-05-05 完成）
- **Milestone**: M3
- **Priority**: critical
- **Estimate**: 1 工作天 → **實際 ~1 天**（含 code review 11 finding 全處理）
- **Owner**: Claude (session 2026-05-05)
- **Branch**: `claude/issue-20260504-18-2026-05-05`
- **Completion summary**:
  - ✅ `modules/workflow/domain/signoff.py`：4 階 SignoffLevel + chain/step/history dataclasses + chain policy + user_group_to_level helper
  - ✅ `modules/workflow/repository/orm_models.py`：+3 個 SQLAlchemy 2.0 mapped class
  - ✅ `modules/workflow/repository/signoff_repository.py`：create_chain + approve/reject + pending list + history audit
  - ✅ `modules/workflow/schemas/signoff_schemas.py`：6 個 pydantic v2 model
  - ✅ `modules/workflow/routers/approval_router.py`：3 個 endpoints + factory injection
  - ✅ Integration: work_order finish → auto-create chain；approve last → 自動 work_order.approve_all；reject → 自動 work_order.reject
  - ✅ Mount 進主 FastAPI app
  - ✅ Tests +34（signoff repo 28 + approval API 9）；整 pytest 250 PASS + 1 XFAIL
  - ✅ Code review 11 finding 全處理（5 must-fix + 4 should-fix + 2 nice-to-have）
- **Reference**:
  - [`modules/workflow/`](modules/workflow/)（domain/signoff.py + repository/signoff_repository.py + routers/approval_router.py）
  - [`work-logs/2026-05/2026-05-05-approval-signoff-api.md`](work-logs/2026-05/2026-05-05-approval-signoff-api.md)

---

### WMOM-20260504-19 — `/admin/workflow/orders` frontend（建立精靈 + 列表 + 詳情）

- **Status**: done（2026-05-09 完成）
- **Milestone**: M3
- **Priority**: high
- **Estimate**: 1-1.5 工作天 → **實際 ~半天**（API client + hook + 4 components + nav 接線）
- **Owner**: Claude (session 2026-05-09)
- **Completion summary**:
  - ✅ `frontend/services/workOrderService.ts`：11 個 endpoint TypeScript wrapper（CRUD + 8 transitions + farm list helper）+ enum / type 與後端 schema 對齊
  - ✅ `frontend/hooks/useWorkOrders.ts`：stateful hook（list / loading / error + 9 mutations，patch local state on success，AbortController race guard）
  - ✅ `frontend/components/workflow/` 4 個檔案：
    - `WorkflowPage.tsx`：主入口（farm 自動偵測 + tab 預留 approval -20 + create modal/detail modal 對接）
    - `WorkOrderListPanel.tsx`：列表（status filter / search / refresh / empty state / error display）
    - `CreateWorkOrderWizard.tsx`：3-step 精靈（風機卡片選 → type+priority+title+description → assignee+crew+hours + review）
    - `WorkOrderDetailModal.tsx`：詳情 + 7 inline transition forms（dispatch / start-work / progress / finish / reject / cancel / reopen；approve 走 -20）
    - `statusUtils.ts`：status / priority / type / followup enum 對 PillTone + zh/en label + datetime fmt 共用 helper
  - ✅ `frontend/App.tsx`：加 `workflow` ViewId + nav；傳 turbines 到 WorkflowPage
  - ✅ `frontend/components/ui/Logo.tsx`：加 `workflow` NavIcon（briefcase）
  - ✅ Smoke test：`tsc --noEmit` clean、`vite build` 成功（725 modules / 1.05 MB）、dev server localhost:5179 回 HTTP 200
  - ✅ UI directive 遵守：全程走 `frontend/components/ui/` + `useTheme().C`，無 Tailwind utility、無 hex（chart event 例外）
- **Decisions made during impl**:
  - 詳情 modal 寫在 `components/workflow/WorkOrderDetailModal.tsx`（與 legacy mock 版 `components/WorkOrderDetailModal.tsx` 區分）— 後者對應的 WorkOrder type 跟 backend schema 完全不同 shape，沿用會強行轉型不健康
  - `actor_id` 採 `DEV_ACTOR_ID = '00000000-...01'` 占位（auth 系統 M5+ 才接），constant 在 service.ts，TODO 註解明確
  - approve 按鈕在 detail modal **disable**，顯示提示「走 -20 approval 流程」；list 顯示 `awaiting_signoff` 狀態讓 user 知道需要去 approval tab（-20 上線後）
  - turbine_id 用 `turbine.name` 字串（與 backend simulator 的 string id convention 對齊）
  - 列表 search 設計：server-side 走 status filter，client-side 過濾 business_key / title / turbine_id 子字串（避免 backend 加 search index 的工程量）
- **Follow-up**：
  - ⬜ approve 按鈕真正啟用 → WMOM-20260504-20 上線時補
  - ⬜ Pagination UI（目前 limit=200 單頁）→ 工單量 > 200 時再加（M4 後）
  - ⬜ `/api/workflow/work-orders/{id}/event-log` 讀取顯示 → 等 backend 加 endpoint
  - ⬜ assignee_id 由文字輸入改成 user picker → 等 auth/user system 上線
- **Reference**:
  - [`work-logs/2026-05/2026-05-08-work-order-frontend.md`](work-logs/2026-05/2026-05-08-work-order-frontend.md)
  - Backend: WMOM-20260504-17（CRUD/state API）+ WMOM-20260504-18（signoff chain）

<details><summary>📜 原始 issue description</summary>

- **UI directive（WMOM-20260507-01 後）**：
  必須使用 `frontend/components/ui/`（Card / Btn / PageHeader / StatusPill / Field / Input / Select / Stat / BigChart / HealthBar）+ `frontend/theme/`（useTheme → C palette）。**不可** 寫 Tailwind utility class、不可硬寫 hex（chart event 標記色除外）。Modal 套既有 [WorkOrderDetailModal](frontend/components/WorkOrderDetailModal.tsx) 風格（Card padding=0 + DM Serif title + 底部 Btn）。
- **Description**:
  - `frontend/services/workOrderService.ts` (TypeScript API client)
  - `frontend/hooks/useWorkOrders.ts`
  - `frontend/components/WorkflowPage.tsx` 主入口
  - `frontend/components/workflow/WorkOrderListPanel.tsx` 列表（含 status filter + Hnumber search）
  - `frontend/components/workflow/CreateWorkOrderWizard.tsx` 建立精靈（多步：選風機 / 選故障代碼 / 派工人員 / 預估工時）
  - `frontend/components/workflow/WorkOrderDetailModal.tsx` 詳情 + 狀態 transition 按鈕

</details>

---

### WMOM-20260504-20 — `/admin/workflow/approval` frontend（待簽列表 + 簽核操作）

- **Status**: done（2026-05-09 完成；與 -19 同日 push）
- **Milestone**: M3
- **Priority**: high
- **Estimate**: 1 工作天 → **實際 ~半天**（service+hook+2 component+wire panel/tab）
- **Owner**: Claude (session 2026-05-09)
- **Completion summary**:
  - ✅ 擴充 `frontend/services/workOrderService.ts`：加 SignoffLevel/Status/SubjectType + 6 個 response/request interface + `signoffApi.{listPending, approve, reject}`
  - ✅ `frontend/hooks/usePendingApprovals.ts`：list state + approve/reject mutations + workOrderCache（`Promise.allSettled` 並行 fetch 對應工單 detail，給 UI 顯示 title/priority 用）+ AbortController race guard
  - ✅ `frontend/components/workflow/PendingApprovalPanel.tsx`：level selector（4 enum，default leader）+ subject_type filter + 列表（subject summary + step/chain progress + approve/reject 按鈕）
  - ✅ `frontend/components/workflow/ApprovalActionDialog.tsx`：兩模式 approve（comment 選填）/ reject（reason 必填）+ subject 摘要避免簽錯 + `subject_transition_error` warning 處理（chain 落地但工單 transition 失敗的 race case）
  - ✅ `frontend/components/workflow/statusUtils.ts`：加 `signoffLevelLabel` / `signoffStatusLabel` / `signoffStatusTone` / `subjectTypeLabel` zh/en helper
  - ✅ `frontend/components/workflow/WorkflowPage.tsx`：tab 從 dummy disabled 變真切換、render `<PendingApprovalPanel>` + `<ApprovalActionDialog>`；tab 顯示 pending count badge；approve/reject 後 `subject_status_changed === true` 自動 `wo.refresh()` 同步 orders list
  - ✅ Smoke test：tsc clean / vite build 成功（1067 kB / gzip 286 kB）/ dev 5179 回 200
  - ✅ UI directive 完整遵守：ui 元件庫 + theme palette / 無 Tailwind / 無 hex / dialog 套既有 modal 風格
- **Decisions made during impl**:
  - work order detail cache 走「list 拉到後並行 fetch 所有 unique subject_id」(`Promise.allSettled` 容忍個別 404)，避免每個 row 顯示 title 都要 hover-fetch；M4 領料單來時同邏輯擴充
  - default level = leader（工單 chain `[EMPLOYEE, LEADER]` 中 reviewer 最常出現的角色）
  - 工單 detail modal 的 approve 按鈕仍 disable — DN-02 設計上 approve 走 `/approvals/{step_id}/approve` 而非工單層 `/work-orders/{id}/approve`（後者是 server-side guard 副作用 endpoint，不是 user-facing action）
  - `subject_transition_error` 用 warning Card 顯示而非錯誤 — chain 已落地不能 retry，需要 ops 人工 backfill 工單 status
- **Reference**:
  - [`work-logs/2026-05/2026-05-09-approval-frontend.md`](work-logs/2026-05/2026-05-09-approval-frontend.md)
  - Backend: WMOM-20260504-18（signoff chain + 3 endpoints）

<details><summary>📜 原始 issue description</summary>

- **UI directive（WMOM-20260507-01 後）**：
  與 -19 同 — 使用 `frontend/components/ui/` + `frontend/theme/`，不可 Tailwind / 硬 hex。Approval action dialog 套 [DispatchModal](frontend/components/DispatchModal.tsx) 模式（Card padding=0 + grid 內 Btn 卡片選人 + 底部 primary 確認）。
- **Description**:
  - `frontend/components/workflow/PendingApprovalPanel.tsx` 待簽列表（badge 含工單摘要 + 簽核層級）
  - `frontend/components/workflow/ApprovalActionDialog.tsx` 簽核 / 駁回對話框（含意見輸入）
  - 整合進 `WorkflowPage.tsx`（tab 切換 orders / approval）
  - 全 zh / en i18n

</details>

---

## M3 衍生 issue（從 walkthrough Q6 / Q7 衍生 — 不在 M3 主線 7 sub-issue 內）

### WMOM-20260505-21 — `day_work_form` 員工日誌設計與實作

- **Status**: done（後端 2026-09-26 autonomous session 完成；前端 + work_order 整合
  hook + 讀取端點 ownership 限制拆成新 issue **WMOM-20260926-01**，該 issue 已於
  同日稍後 session 全數完成並標 done——本行 2026-09-26 稽核更正，此前過期未同步）
- **Milestone**: M3 後續 / M4 之間（不阻塞 M3 主線）
- **Priority**: medium
- **Estimate**: 1-1.5 工作天 → 後端實際約 1 session（含 code review 修復）；前端另計
- **Source**: DN-01 walkthrough Q6（劉老師 2026-05-05 確認）
- **UI directive（WMOM-20260507-01 後）**：frontend `/admin/workflow/daywork` 必須使用 `frontend/components/ui/` + `frontend/theme/`，不可 Tailwind / 硬 hex。
- **Description**:
  工單對象 = 風機；員工日誌對象 = 員工 × 當天。兩個 entity 不同，但有引用關係。
  日誌可包含「完成 1 張工單 + 完成 2 個定檢項 + 巡視 + 訓練」等 4 種 activity kind。
- **Deliverable**:
  - ✅ `modules/workflow/domain/day_work_form.py`：DayWorkForm + ActivityEntry + ActivityKind enum
  - ✅ `modules/workflow/repository/day_work_form_repository.py`
  - ✅ `modules/workflow/routers/day_work_form_router.py`：get-or-create + 「我今天做了什麼」
    query（`by-date`）+ append-activity + list/detail
  - frontend `/admin/workflow/daywork` 列表 + 個人填單頁 — 見 **WMOM-20260926-01**
  - 整合 work_order.finish() 時自動寫進當天 day_work_form — 見 **WMOM-20260926-01**
- **Reference**:
  - [`docs/design-notes/m3/DN-01-work-order-lifecycle.md`](docs/design-notes/m3/DN-01-work-order-lifecycle.md) §3.3
  - etech 對應：`server/dayworkForm.js` + `pages/dayworkForm.vue`
- **Completion summary（後端，2026-09-26 autonomous session）**：
  - ✅ `modules/workflow/domain/day_work_form.py`：`ActivityKind` enum（completed_wo /
    inspection_item / patrol / training）+ `ActivityEntry` dataclass（kind-specific 欄位皆
    optional，未使用的維持 `None`）+ `DayWorkForm` dataclass + `validate_activity_entry()`
    純函式（依 kind 驗證必填欄位，顯式呼叫、非 `__post_init__`，同 `recurrence_interval_days`
    慣例）+ `ACTIVITY_REQUIRED_FIELDS` 表（domain 與 schema 共用同一份，見 review 修復）
  - ✅ `modules/workflow/repository/day_work_form_orm.py` + `day_work_form_repository.py`：
    `DayWorkFormORM`（`wmom_day_work_forms` 表，`(farm_id, employee_id, work_date)` 唯一索引）+
    `DayWorkFormRepository`（`get_or_create_for_date` 為 natural-key idempotent get-or-create，
    靠 `work_order_repository` 既有的 `BEGIN IMMEDIATE` 序列化寫入 + `IntegrityError` fallback
    雙重防禦；`append_activity` 累加式寫入，JSON 序列化 `activities`；`get`/`get_by_date`/
    `list` 查詢），共用 `work_order_repository` 的 engine cache
  - ✅ `modules/workflow/routers/day_work_form_router.py`（5 endpoints）：
    `POST /day-work-forms`（get-or-create，EMPLOYEE/LEADER/SUPERVISOR）、
    `GET /day-work-forms`（列表，任何登入者）、`GET /day-work-forms/by-date`（「我今天做了
    什麼」單日 query）、`GET /day-work-forms/{id}`（detail）、
    `POST /day-work-forms/{id}/activities`（append，EMPLOYEE/LEADER/SUPERVISOR + ownership
    檢查，見 review must-fix）；employee 身分走 `resolve_actor_id` 雙模式解析（token 優先，
    過渡期 body fallback），同 `work_order_router._actor_uuid` 慣例
  - ✅ `modules/workflow/schemas/day_work_form_schemas.py`：request/response models
  - ✅ 已註冊進 `modules/monitoring/server/app.py`；`GET /openapi.json` 確認 5 個 endpoint 皆
    正確掛載、`by-date` 與 `{form_id}` 路由無順序衝突（reviewer 獨立核對 `router.routes`
    確認同一結論）
  - ✅ 55 個新測試（domain 14 + repository 19 + router 22），3 個新測試檔，皆
    mutation-verified
  - ✅ **code-reviewer subagent review 抓到 1 must-fix + 3 should-fix + 2 nice-to-have，
    must-fix 與 should-fix 皆已修復**：
    1. 🔴 **Must-fix**：`append_activity` 端點完全沒有驗證呼叫者是否為日誌本人——任何
       EMPLOYEE/LEADER/SUPERVISOR 角色的登入者只要知道別人的 `form_id`（可從無 ownership
       限制的 list 端點取得）就能把偽造的活動塞進「別人」的日誌，直接違反模組 docstring
       自己宣稱的「不支援代填」設計不變量；reviewer 更指出**我自己寫的測試
       `test_append_activity_enforced_employee_ok` 字面上用兩個不同的隨機 subject（建立者
       vs. append 呼叫者）卻斷言 200，等於把這個錯誤行為當預期通過鎖住**。修法：
       `append_day_work_form_activity` 內先 `repo.get(form_id)`（不存在 404 優先，不洩漏
       「日誌存在但不是你的」），再用 `_employee_uuid` 解出呼叫者身分比對
       `form.employee_id`，不同者一律 403（**不分角色**，LEADER/SUPERVISOR 也不能代填，
       只能查全員）；`AppendActivityRequest` 補 `employee_id` 選填欄位（過渡期 body
       fallback，同 `CreateDayWorkFormRequest`）。修正原本錯誤的測試斷言 + 新增 3 個
       regression test（過渡期換人 403 + enforce 換人 403 + SUPERVISOR 代填仍 403），
       mutation-verified（拔掉 ownership 比對 → 3 測如預期 fail）。
    2. 🟡 **Should-fix**（已修）：domain 與 schema 各自維護一份 `_REQUIRED_FIELDS` 逐字複製
       （非跨欄位邏輯，純資料重複），沒有測試鎖住兩者一致——已改成 domain 匯出公開的
       `ACTIVITY_REQUIRED_FIELDS`，schema 直接 import 同一份物件（`is` 比對確認同一物件，
       非各自一份），消除未來漂移風險。
    3. 🟡 **Should-fix**（已修）：`_select_by_natural_key` 的 `sess` 參數缺型別標註，補
       `Session` type hint（同檔案與姊妹 repository 慣例）。
    4. 🟡 **Should-fix**（記錄，未修，見 WMOM-20260926-01）：`list`/`by-date`/`{form_id}`
       三個查詢端點對任何登入角色開放（含 TREASURY 庫管），無 ownership 限制，可瀏覽任一
       員工任一天的完整日誌內容——reviewer 判定這是「非阻塞本次 PR 的 follow-up」，因為
       涉及更廣的角色可見性設計決策（EMPLOYEE 應只能查自己的 vs LEADER/SUPERVISOR 查
       全員的分界），與本次 must-fix 的「寫入偽造」風險層級不同，故拆進後續 issue 一併
       規劃。
    5. 🟢 **Nice-to-have**（已採納文件化，未改行為）：`work_date` 時區語意——domain
       docstring 補一句明文規定（建議前端以 Asia/Taipei 曆日換算「今天」，非 UTC 曆日，
       避免跨夜巡檢誤植隔天）。
    6. 🟢 **Nice-to-have**（已採納文件化，未改行為）：`AppendActivityRequest` 不會清空
       與 `kind` 無關的欄位——schema docstring 補充說明下游讀取須自行以 `kind` 過濾。
  - ✅ backend 1182→**1237 passed**（7 skipped, 1 xfailed，+55，零 regression）；frontend
    未動 1354 passed（63 files）不變、tsc 0、build OK
  - **決策**：`work_date` 不強制時區（純 `date`，由前端決定用哪個時區換算「今天」，建議
    Asia/Taipei）；append-activity 的 ownership 檢查**不分角色**、一律限本人（LEADER/
    SUPERVISOR 只能「查」全員，不能「代填」）——未寫入 `decision_log.md`（非架構層級變動，
    是單一 router 的授權範圍決策，已在程式碼註解 + 本 issue + work-log 記錄）。

---

### WMOM-20260926-01 — `WMOM-20260505-21` 前端 + work_order.finish() 整合 hook + 讀取端點 ownership 限制

- **Status**: done（三項全數完成，2026-09-26 第二、三、四個 autonomous session）
- **Milestone**: M3 後續 / M4 之間（不阻塞 M3 主線）
- **Priority**: medium（已完成）
- **Estimate**: 前端 0.5-1 工作天 → 實際約 1 session（含 code review 修復）；ownership
  限制 + hook 各約 0.5 工作天 → 實際各約 1 session（含 code review 修復）
- **Source**: WMOM-20260505-21 後端 code review（2026-09-26 autonomous session），拆分同
  `WMOM-20260505-22`→`WMOM-20260925-05` 前後端分兩 session 的先例
- **Description**:
  `day_work_form` 後端（domain + repository + router + schemas + 55 測）已於
  WMOM-20260505-21 完成並通過 code review must-fix 修復，API 已可直接串接。本 issue 收攏
  三項延後工作：
- **Deliverable**:
  1. ✅ **前端** `/admin/workflow` 新增「工作日誌」頁籤（比照 `inspection_schedule` 併入
     `WorkflowPage.tsx` 既有 tab 慣例，非獨立路由）：個人填單頁（選日期 get-or-create +
     append activity 表單，4 種 kind 各自欄位）+ 最近日誌歷史（僅本人；全員瀏覽需第 3 項
     決策後再定案）。走 `frontend/components/ui/` + `frontend/theme/`，未寫死 hex
     （`WMOM-20260507-01` UI directive）——見下方 completion summary。
  2. ✅ **`work_order.finish()` → day_work_form 自動寫入 hook**：工單完工（走既有簽核
     `approve_all` action 轉 `CLOSED`）後，自動幫該工單 `assignee_id` 對應員工當天日誌
     append 一筆 `completed_wo` activity。掛在 `WorkOrderRepository.transition()` 內部
     `action == "approve_all"`——這是唯一能同時覆蓋 `approval_router` 簽核鏈自動觸發與
     `work_order_router` 直接 `/approve` 入口兩條完工路徑的地方。見下方 completion
     summary（第 2 項）。
  3. ✅ **讀取端點 ownership 限制**（review should-fix #4）：`GET /day-work-forms`（list）/
     `GET /day-work-forms/by-date` / `GET /day-work-forms/{id}` 新增 enforce-aware
     ownership narrowing——`EMPLOYEE`/`TREASURY` 一律只能查自己（list 靜默覆寫
     `employee_id` filter、by-date 非本人 403、detail 404-before-403），
     `LEADER`/`SUPERVISOR`/`ADMIN` 維持可查全員。見下方 completion summary（第 3 項）。
- **Reference**:
  - [`docs/design-notes/m3/DN-01-work-order-lifecycle.md`](docs/design-notes/m3/DN-01-work-order-lifecycle.md) §3.3
  - `modules/workflow/routers/day_work_form_router.py`（現有 5 endpoints + `_employee_uuid`
    ownership pattern，第 2、3 項可沿用同一套比對邏輯）
  - `work-logs/2026-09/2026-09-26-day-work-form-backend.md`（後端前一 session 完整記錄）
  - `work-logs/2026-09/2026-09-26-day-work-form-frontend.md`（本次前端 completion summary
    + code review 完整記錄）
- **Completion summary（第 1 項前端，2026-09-26 第二個 autonomous session）**：
  - ✅ `frontend/services/dayWorkFormService.ts`（新檔）：API client，`readError` 比照
    `knowledgeService.ts` 手法解析 Pydantic v2 422 陣列 detail（review should-fix）
  - ✅ `frontend/hooks/useDayWorkForm.ts`（新檔）：`workDate` driver 查當日日誌 + 最近
    歷史（僅本人）；`appendActivity` 一律先 `getOrCreate` 取得正確 `form.id`；
    `latestWorkDateRef` 防「送出期間切日期」race（review must-fix，見下方）
  - ✅ `frontend/components/workflow/DayWorkFormPanel.tsx`（新檔）：日期選擇 + 當日活動
    列表 + 新增活動表單（4 kind + UUID 格式前置驗證 + 已記錄過工單自動排除選單）+
    最近日誌歷史
  - ✅ `frontend/components/workflow/statusUtils.ts`：新增 `activityKindLabel` +
    `todayAsiaTaipei`
  - ✅ `frontend/components/workflow/WorkflowPage.tsx`：新增 `daywork` tab，`completed_wo`
    工單選單走獨立 `useWorkOrders({ farmId })` instance（不共用 Orders tab 已過濾的
    `wo`，review should-fix）
  - ✅ **code-reviewer subagent review 抓到 1 must-fix + 3 should-fix + 3
    nice-to-have，must-fix 與 3 個 should-fix 全數已修復**：
    1. 🔴 **Must-fix**：`appendActivity` 完成時 `setForm(updated)` 沒有比照 `fetchForm`
       既有 `abortRef` 的對稱防護——使用者送出期間切換日期，較慢的 append 回應後到會
       蓋回舊日期資料且不自我修正。修法：`latestWorkDateRef` 比對送出當下捕捉的
       `workDate` 是否仍是目前最新值，不一致跳過 `setForm`。reviewer 判定
       `useInspectionSchedules` 的「無專屬 hook test」慣例不適用本 hook（有跨請求
       staleness + 日期綁定可變目標的組合），已補 `hooks/__tests__/useDayWorkForm.
       test.ts`（10 測，含精準重現此 race 的回歸測試）。
    2. 🟡 **Should-fix**：`myWorkOrderOptions` 原共用 Orders tab 已被 `statusFilter`/
       `search` 過濾的 `wo.items`，切 tab 時完成工單選單會悄悄變空/變少且無提示——
       改掛獨立 `useWorkOrders({ farmId })` instance。
    3. 🟡 **Should-fix**：`item_id` 無 UUID 格式驗證 + `readError` 對陣列 422 detail
       只會 `JSON.stringify` 丟原始 JSON 給現場工程師——補 UUID regex 前置驗證 +
       `readError` 改用 `knowledgeService.ts` 既有的陣列 detail 解析手法。
    4. 🟡 **Should-fix**：`workOrderOptions` 變動後過期 `woId` 未重新對齊——補
       `stillValid` 比對重選第一筆。**mutation test 過程中額外發現並修正**：①
       這個修法本身漏處理「清單變空」的邊界（`if (length===0) return` 未重置
       `woId`，導致誤判可送出）；②第一版回歸測試斷言 `select.value` 選錯了觀察
       channel（瀏覽器對過期 `<select>` value 的原生 DOM fallback 掩蓋了 React
       state 沒修好的事實），改斷言送出 payload 才真正鎖住。
    5. 🟢 **Nice-to-have（已採納，改行為）**：已在今天記錄過的 `completed_wo` 工單
       自動從選單排除，避免重複記同一張工單。
    6. 🟢 **Nice-to-have（已採納，文件化）**：`fmtDate` 補 docstring 說明其安全性
       僅因 Asia/Taipei 是正 UTC 偏移，未來勿照抄給負偏移時區。
    7. 🟢 **Nice-to-have（記錄，未修）**：送出中按鈕 `aria-label` 不隨忙碌狀態變化，
       需動共用 `Btn` primitive、blast radius 較大，本次不改。
  - reviewer 獨立核對「本人限定」scope-narrowing 前後端一致無漏洞（`WorkflowPage.tsx`
    一律傳 `currentUser.id`，UI 無覆寫路徑；後端 append 端點獨立 403 非本人）。
  - ✅ frontend 1354→**1402 passed**（63→65 files，+48：+33 首輪 +15 review 修復，
    零 regression）；tsc 0、build OK；backend 未動 1237 passed 不變。
  - **決策**：第 2、3 項（finish hook + 讀取端點 ownership）維持 open，設計待決，
    見上方 Deliverable 說明；未寫入 `decision_log.md`（非架構層級變動）。
- **Completion summary（第 3 項讀取端點 ownership 限制，2026-09-26 第三個 autonomous
  session）**：
  - ✅ `modules/auth/dependencies.py`：新增 `resolve_actor_when_enforced(request) ->
    Actor | None`（enforce=false → `None`，完全不解 token，比照 `require_role`/
    `require_authenticated` 的 enforce-aware gate 風格；與 `resolve_actor_id` 系列
    「無論 enforce 與否一律信任 token」的 identity-resolution 語意刻意區隔，見
    work-log 設計決策段落）。
  - ✅ `modules/workflow/routers/day_work_form_router.py`：
    - `_FULL_VISIBILITY_ROLES = {LEADER, SUPERVISOR, ADMIN}`（TREASURY 刻意不列入——
      issue 原文點名的問題案例，收窄成只能查自己，同 EMPLOYEE）
    - `list_day_work_forms`：非全視角角色靜默覆寫 `employee_id` filter 成自己
    - `get_day_work_form_by_date`：非全視角角色帶入非本人 `employee_id` → 403
    - `get_day_work_form`（detail）：404 優先於 403（同 `append_activity` 慣例）
    - `_to_uuid` 共用 helper（review nice-to-have，`_employee_uuid`/`_viewer_uuid`
      共用同一份 UUID 轉換 + 400 錯誤格式）
  - ✅ **code-reviewer subagent review：Approve，0 must-fix，2 should-fix + 2
    nice-to-have，皆已處理**：
    1. 🟡 **Should-fix**：新測試只用 TREASURY 驗證「非本人」路徑，EMPLOYEE（本次
       修法主要呼叫者）與別人交集的案例留白——補 3 個 EMPLOYEE 版本測試
       （list/by-date/detail），皆 mutation-verified（檔案覆寫回修法前版本確認
       如預期 fail）。
    2. 🟡 **Should-fix**：work-log「Mutation 驗證」「驗證」兩節原留 TODO——已回填
       具體數字與 mutation 驗證細節。
    3. 🟢 **Nice-to-have（已採納）**：`_viewer_uuid`/`_employee_uuid` 重複的
       try/UUID/400 pattern——抽出共用 `_to_uuid(label, value)`。
    4. 🟢 **Nice-to-have（記錄，非本次範圍）**：cutover 前建議確認前端無依賴
       TREASURY 舊行為畫面，記錄供 M6 部署前 checklist。
  - reviewer 獨立追蹤完整授權邏輯鏈路（`resolve_actor_when_enforced` →
    `get_current_actor` → `_FULL_VISIBILITY_ROLES` gating）+ repository 層查詢語意，
    確認 enforce=true 下無任何靜默失敗開放路徑、list 覆寫對「帶入」與「不帶」
    `employee_id` 皆無差別覆寫（無「不帶參數就能看全員」漏洞）、三端點的
    覆寫/403/404-403 行為差異是刻意設計非安全缺口。
  - ✅ 新增 13 測（10 首輪 + 3 review 補測）皆 mutation-verified；backend
    1237→**1250 passed**（+13，零 regression）；frontend 未動 1402 passed 不變、
    tsc 0、build OK。
  - **下次接手（item 2）**：已讀完 `state_machine.py` + `approval_router.py`，設計
    答案見 work-log——掛點在 `WorkOrderRepository.transition()` 內部
    `action == "approve_all"` 時觸發（唯一能同時覆蓋 `approval_router` 自動觸發與
    `work_order_router` 直接 `/approve` endpoint 兩條路徑的地方）。
- **Completion summary（第 2 項 `work_order.finish()` hook，2026-09-26 第四個
  autonomous session）**：
  - ✅ `modules/workflow/repository/work_order_repository.py`：`transition()` 收尾在
    `sess.commit()` 後**跳出 `with self._sessionmaker()` block** 才呼叫新增的
    `_record_completed_wo_activity(result)`（避免跟 day_work_form 自己的獨立 write
    transaction 疊在一起造成 SQLite `BEGIN IMMEDIATE` 自我鎖死）；`assignee_id is
    None` 時 no-op（防禦性，state machine 圖上理論不可達）；lazy import
    `DayWorkFormRepository`（module-level 會循環 import）；`work_date` 用
    `ZoneInfo("Asia/Taipei")` 曆日（新增 `_TAIPEI_TZ` 常數），比照前端
    `todayAsiaTaipei()`；整段包 `try/except Exception` 只 log 不 raise，day_work_form
    寫入失敗不影響已 commit 的工單關閉。
  - ✅ 新增 `modules/workflow/tests/test_work_order_finish_day_work_form_hook.py`
    （4 測，repository 層直接驗證 hook 邏輯）+ `test_approval_api.py` 新增 1 測
    （HTTP 層端到端整合，走真正的簽核鏈兩階簽核流程）。
  - ✅ **code-reviewer subagent review：Approve，0 must-fix，2 should-fix + 2
    nice-to-have，2 個 should-fix 皆已處理**：
    1. 🟡 **Should-fix**：`DayWorkFormORM.__table__.create(checkfirst=True)` 補建
       schema 的呼叫其實已多餘（reviewer 追出 `repository/__init__.py` 的 import
       順序保證 `DayWorkFormORM` 早已註冊在共用 `Base.metadata`），且在工單完工
       熱路徑上每次都多一次 engine 連線 + `BEGIN IMMEDIATE` 寫鎖 round trip——
       已刪除該呼叫，本 session 獨立重讀 `__init__.py` 確認 reviewer 論述無誤。
    2. 🟡 **Should-fix**：`test_approve_all_via_work_order_router_approve_endpoint_
       also_appends` 名稱宣稱測 router 直接入口，實際只是複製第一個測試直接呼叫
       `repo.transition()`，是誤導性假覆蓋——已刪除，改在 `test_approval_api.py`
       新增走完整 FastAPI `TestClient` + 簽核鏈 HTTP 流程的
       `test_approve_last_step_closes_work_order_also_appends_day_work_form_activity`。
    3. 🟢 **Nice-to-have（已採納）**：hook 建立日誌時補 `created_by=wo.assignee_id`
       （比照 router 慣例，純 audit trail 一致性，不影響 ownership 授權）。
    4. 🟢 **Nice-to-have（記錄，未修）**：`except Exception` 範圍較寬，與既有
       `approval_router.py` 慣例一致，維持不改。
  - ✅ 新增/調整測試皆 mutation-verified（含 review 修復後第三輪）；backend
    1250→**1255 passed**（+5，零 regression）；frontend 未動 1402 passed 不變、
    tsc 0、build OK。
  - `WMOM-20260926-01` **三項全數完成，本 issue 標 done**。

---

### WMOM-20260926-02 — PR C（情境掛載 app）子設計定案

- **Status**: done（2026-09-26 完成）
- **Milestone**: M5（DEC-20260720-02 情境比較分析 epic 收尾）
- **Priority**: high（解掉反覆 8+ session 被跳過的阻塞）
- **Estimate**: 1 session（純設計/文件，無程式碼變更）
- **Owner**: -
- **Description**: `WMOM-20260926-01` 完成後，`TODO.md`/`ISSUES.md` 唯一剩下的
  「可立即接手」項目是 **PR C — 檢視情境掛載 app**（DEC-20260720-01 §3、
  DEC-20260720-02 A2 epic 最後剩餘項目）。自 2026-07-20 立案後，至少 8 個
  autonomous session 都因「動核心來源模型、需獨立子設計」原地擱置未動工。本
  issue 就是把這個子設計寫完，解掉反覆被跳過的阻塞。
- **Deliverable**:
  - ✅ 用 Explore agent 徹底讀過現況（`data_broker.py` 全 1053 行、
    `routers/source.py` 全 94 行、`routers/turbines.py`、`app.py` WS
    broadcast、`routers/scenarios.py` 全 438 行、`decision_log.md`
    DEC-20260720-01/-02 全文、`ScenarioPage.tsx`/`App.tsx` 導覽），確認
    `DataBroker` 是單一 active source 模型、無既有可插抽象層、且掛載情境的
    核心風險與 `WMOM-20260720-04`/`-08` 剛硬化好的並發關鍵區直接衝突。
  - ✅ `docs/product/decision_log.md` 新增 `DEC-20260926-01`：拒絕 DEC-20260720-01
    原案（broker 新增情境檢視來源狀態），改採「與 broker 正交的唯讀端點 +
    前端 Context」；`view` mode 語意不變（不升級）；新增 2 個唯讀端點規格
    （`/api/scenarios/{id}/turbines`、`/api/scenarios/{id}/farm-status`）；
    範圍明確切成 Phase 1（FarmOverview + TurbineDetail 唯讀掛載，本次批准）
    / Phase 2（工單/維護 what-if 演練，deferred 不評估）。
  - ✅ 開新 follow-up `WMOM-20260926-03`（Phase 1 實作，open，deliverable
    已完整寫明）。
  - ✅ `work-logs/2026-09/2026-09-26-pr-c-scenario-mount-subdesign.md`。
  - **未做**：任何程式碼變更（本 issue 純設計）。backend 1255 passed / frontend
    1402 passed / tsc 0 / build OK 皆與變更前一致（零程式碼變更故不需要
    mutation-verify）。
- **Reference**: `docs/product/decision_log.md` `DEC-20260926-01`；
  `docs/product/decision_log.md` `DEC-20260720-01`/`DEC-20260720-02`（原始 epic）。

---

### WMOM-20260926-03 — PR C Phase 1 實作：情境掛載唯讀端點 + FarmOverview/TurbineDetail 接線

- **Status**: done（2026-09-26 第六個 autonomous session，見
  `work-logs/2026-09/2026-09-26-scenario-mount-phase1.md`）
- **Milestone**: M5（DEC-20260720-02 情境比較分析 epic 收尾，`PR C` 至此完整收尾——
  Phase 2 工單/維護 what-if 演練維持明確 deferred，未評估）
- **Priority**: medium
- **Estimate**: 1 session（後端 2 端點 + 前端 Context + 兩頁接線 + 測試）
- **Owner**: -
- **Completion summary**：後端新增 `Storage.scenario_turbine_ids()` + 2 個唯讀端點
  （`GET /api/scenarios/{id}/turbines`/`farm-status`，格式對齊即時
  `/api/turbines*`）；前端新增 `ScenarioMountContext`（內建
  `useScenarioMountData` 單次 fetch，`turbines`/`loading`/`error` 隨 context 分發）+
  `ScenarioMountBanner` + `ScenarioDetail`/`ScenarioPage`/`App.tsx` 掛載入口串接 +
  `FarmOverview`/`TurbineDetail` 停用所有即時資料/寫入子面板（含 `OperatorControlCard`
  整張替換、`TrendChartPanel`/farm-trend 停用——因情境機組 id 與即時機組 id 共用同一套
  `WT{n}` 命名，若不停用會讀到/能操作到真正的即時風機，見 work-log「設計判斷」段落）。
  **code-reviewer subagent review 抓到 1 must-fix + 3 should-fix + 2 nice-to-have，
  全數已修復並 mutation-verified**：①🔴 must-fix——情境掛載後永遠無法回報 FAULT 狀態
  （`_tur_state_to_str` 結構上不產生 FAULT，即時路徑的 FAULT 覆寫靠記憶體內
  `FaultEngine`，批次生成完就消失），改依已持久化的故障注入事件用與
  `FaultEngine.step()` 相同公式離線重算 tripped 狀態，不需新 schema；②🟡
  `turState` 的 `or 6` 誤把真實 `0` 捏造成 `6`；③🟡 `handleMountScenario` 「瀏覽總覽」
  分支未清 `pendingMountTurbineDataId` 導致競態；④🟡 `useScenarioMountData` 的
  `error` 從未浮現在畫面上，順便把 fetch 移進 Provider 內建、`turbines`/`loading`/
  `error` 隨 context 分發；⑤🟢 `handleOpenDispatchModal` 補獨立 mounted guard；⑥🟢
  異常 turbine_id 補 warning log。backend 1255→**1274 passed**（+19）；frontend
  tsc 0、1402→**1443 passed**（65→68 files，+41）、build OK，皆零 regression。
  **誠實揭露**：App.tsx 本身無 render 測試基礎設施（既有限制），`handleMountScenario`/
  `handleNavSelect` 的 unmount 清空邏輯/`liveTurbine` 衍生僅靠程式碼閱讀驗證；前端
  刻意不消費 `/farm-status` 端點（`FarmOverview` 本就從 `turbines` prop 自行加總，
  該端點仍完整測試於後端供未來使用）；FAULT 重算繼承 `history_events` 既有的
  「無 session_id、靠時間窗撈取」限制（`DEC-20260719-01`），非本次新引入風險。
- **Description**: `WMOM-20260926-02`（`DEC-20260926-01`）已定案設計，本 issue 是
  Phase 1 實作本體，**無需再重新調查或評估範圍**，直接照設計做：
  1. **後端**（`modules/monitoring/server/routers/scenarios.py`）新增 2 個唯讀端點
     （**code-reviewer subagent review 對本節架構有 1 must-fix + 1 should-fix，已修正
     於下方文字**）：
     - `GET /api/scenarios/{id}/turbines` — 該情境每台機組的最後一筆 reading，
       格式對齊 `server.models.TurbineReading`。查詢面重用 `get_history(limit=1,
       session_id=scenario_id)` 取末筆（`get_scenario_turbine_history` 已有
       同款查詢先例，line 408）。**⚠ should-fix**：`get_history()` 回傳的是
       storage 扁平 DB row（`current_amp`/`scada_json` 混合形狀），不是
       `_sim_output_to_reading()` 吃的即時 simulator 巢狀輸出——**需新寫一個
       row→`TurbineReading` 轉換 helper**（不是「重用」現成函式），且 DB
       `status` 欄位存的是原始 `operational_state` 字串（`RUNNING`/`STARTING`/
       `STOPPING`/`IDLE`/`FAULT`），必須重新套用等同 `_map_state()`
       （`data_broker.py:24-32`）的映射才能塞進 `TurbineReading.status`
       （`TurbineStatus` enum 僅 4 種值），否則會有 pydantic `ValidationError`。
       情境不存在回 404（比照既有端點）。
     - `GET /api/scenarios/{id}/farm-status` — 風場層 KPI，格式對齊
       `server.models.FarmStatus`。**🔴 must-fix（已修正）**：原設計文字誤寫
       「重用 `scenario_turbine_aggregates`」——**不可行**，該聚合是情境全程
       平均/累積值（`avg_power_mw`/`production_steps`/`estop_steps`...），
       完全沒有「機組最終 status 分類」「瞬時 windSpeed」這些 `FarmStatus`
       必需欄位（`operatingCount`/`idleCount`/`faultCount`/`offlineCount`
       在該聚合裡根本無對應資料可算）。**正確做法**：建立在上面 `/turbines`
       端點已經算出的「每機組最後一筆讀數」清單之上，套用與
       `data_broker.py::get_farm_status()`（1027-1046，按 status 計數 +
       sum powerOutput + avg windSpeed）相同的彙整邏輯——兩端點可共用同一份
       底層資料組裝。
     - 兩者皆 `require_authenticated()`（比照本檔案其餘檢視端點）。
     - **🟢 nice-to-have**：`/turbines` 若對每台機組各跑一次 `get_history` 是
       N 次查詢；`scenario_turbine_aggregates` 內部已示範
       `ROW_NUMBER() OVER (PARTITION BY turbine_id ORDER BY timestamp DESC)`
       一次查完所有機組末筆的寫法，若實測有感效能問題可參考同款改寫，非強制。
     - **🟢 nice-to-have**：情境掛載中被 `DELETE /api/scenarios/{id}` 刪除的
       邊界情況（WS 已停用，使用者要等下次操作才會看到 404）目前無特別處理，
       驗收時可一併確認前端如何呈現「情境已被移除」。
  2. **前端**：新增 `ScenarioMountContext`（React Context，非 URL route/
     `/api/source/select` mode）：
     - `ScenarioDetail.tsx` 新增「以此情境瀏覽總覽/機組細節」入口 → 設定
       `mountedScenarioId` + 導覽到 `FarmOverview`/`TurbineDetail`。
     - `FarmOverview.tsx`/`TurbineDetail.tsx` 在 context 有值時：改呼新端點
       （非既有 `/api/turbines*`）、**停用既有 WS 訂閱**（情境資料是凍結快照
       不會變，不需要即時更新）、頁面頂部常駐「情境檢視中：{name}（唯讀）」
       banner、**所有寫入操作一律 disabled**（curtail/dispatch/新工單...
       按鈕 + tooltip 說明「情境為唯讀回放」）。
     - 離開機制：導覽到其他非 FarmOverview/TurbineDetail 頁面時清空 context。
       **🟡 should-fix**：`App.tsx::handleNavSelect` 的 `inspectionDeepLinkTurbineId`
       單一 setState 寫法可參考（技術手法），但**不是**「用完即清的既有慣例」
       ——`App.tsx:151-153` 原始註解明確寫「不需要在切走後清空」，該欄位多留著
       也無妨。`ScenarioMountContext` 的清空是**正確性/資訊安全要求**（避免
       使用者切頁後仍背景殘留掛載中的凍結情境資料、混淆即時/回放），性質嚴肅
       得多，需要獨立測試覆蓋（含直接切換到非 mount 頁面、瀏覽器返回等路徑），
       不能只當作「已驗證過的既有慣例、照抄即可」。
     - 與目前是否有 live/simulation 來源在跑**正交**——掛載情境不需要先切走
       live／不呼叫 `/api/source/select`。
  3. **範圍邊界（明確不做，避免範圍蔓延）**：`MaintenanceHub`/`ReportsPage`/
     `CostPage` 不併入掛載模式；工單/維護 what-if 演練（Phase 2）不評估、
     不實作——寫入操作在掛載模式下就是單純 disabled，不是「演練後另存」。
  4. 每個關鍵分支（banner 顯示、寫入按鈕 disabled、context 清空、404/資料
     shape 換算）皆需 mutation-verified 測試（backend pytest + frontend
     vitest），比照近期同量級 session（`inspection_schedule`/`day_work_form`
     前端）慣例。
- **Deliverable**:
  - `modules/monitoring/server/routers/scenarios.py`
  - `modules/monitoring/server/tests/`（新測試涵蓋新端點）
  - `frontend/contexts/ScenarioMountContext.tsx`（或等效檔名）
  - `frontend/components/ScenarioDetail.tsx`
  - `frontend/components/FarmOverview.tsx`
  - `frontend/components/TurbineDetail.tsx`
  - `frontend/App.tsx`（context provider 掛載點 + `handleNavSelect` 清空邏輯）
- **Depends on**: WMOM-20260926-02（done，設計已定案）
- **Reference**: `docs/product/decision_log.md` `DEC-20260926-01`；
  `work-logs/2026-09/2026-09-26-pr-c-scenario-mount-subdesign.md`。

---

### WMOM-20260505-22 — `inspection_schedule` 定檢計畫 + scheduler auto-spawn

- **Status**: done（後端 + 前端皆完成，2026-09-25 兩個 autonomous session；前端見
  **WMOM-20260925-05** completion summary）
- **Milestone**: M3 後續 / M4 之間（不阻塞 M3 主線）
- **Priority**: medium
- **Estimate**: 1-1.5 工作天 → 後端實際約 1 session（含 code review 修復）；前端另計
- **Source**: DN-01 walkthrough Q7（劉老師 2026-05-05 確認）
- **Description**:
  定檢清單獨立 entity（如「每月一次塔筒螺栓檢查」「每季一次潤滑油檢查」）。
  Scheduler 把到期 inspection auto-spawn `work_order(type=INSPECTION)`，避免人工漏排。
- **Deliverable**:
  - ✅ `modules/workflow/domain/inspection_schedule.py`：InspectionSchedule + Recurrence enum
  - ✅ `modules/workflow/services/inspection_scheduler.py`：`run_inspection_scheduler()` 到期項
    → spawn WO（本次刻意設計為**手動觸發 API**而非背景 daily cron，見 completion summary 決策說明）
  - ✅ `modules/workflow/routers/inspection_router.py`：CRUD 定檢計畫 + query「下次檢查時間」
    （`GET /inspection-schedules` 依 `next_due_at` 升冪排序）+ `run-scheduler` 觸發端點
  - ✅ frontend `/admin/workflow` 定檢計畫頁籤（列表 + 建立 + 編輯 + 暫停/恢復 + 手動觸發
    scheduler）+ `TurbineDetail` 安排檢查鈕深連結 — 見 **WMOM-20260925-05**
- **Reference**:
  - [`docs/design-notes/m3/DN-01-work-order-lifecycle.md`](docs/design-notes/m3/DN-01-work-order-lifecycle.md) §3.3
  - etech 對應：`server/regularlistForm.js` + `server/regularSetting.js`
- **Completion summary（後端，2026-09-25 autonomous session）**：
  - ✅ `modules/workflow/domain/inspection_schedule.py`：`Recurrence` enum（monthly=30天 /
    quarterly=91天 / semi_annual=182天 / annual=365天 / custom_days=自訂天數）+
    `recurrence_interval_days()` / `compute_next_due()` 純函式 + `InspectionSchedule` dataclass
    + `is_due(as_of)` helper（沿襲 `work_order.py` 命名慣例）
  - ✅ `modules/workflow/repository/inspection_orm.py` + `inspection_repository.py`：
    `InspectionScheduleORM`（`wmom_inspection_schedules` 表）+
    `InspectionScheduleRepository`（`create`/`get`/`list`/`update_metadata`/`set_active`/
    `record_spawn`），共用 `work_order_repository.py` 的 engine cache（沿襲
    `InventoryRepository` 做法）
  - ✅ `modules/workflow/services/inspection_scheduler.py`（新 `services/` package）：
    `run_inspection_scheduler()` 找到期排程 → `WorkOrderRepository.create(type=INSPECTION)`
    → `record_spawn` 推進 `next_due_at`；冪等設計（spawn 成功立即推進，同週期不重複 spawn）；
    撞 multi-WO constraint 時 log + 跳過且不推進（下次重試，不漏排）
  - ✅ `modules/workflow/routers/inspection_router.py`（7 endpoints）：CRUD + activate/deactivate
    + `run-scheduler` 觸發；角色設計：CRUD = LEADER/SUPERVISOR（比照派工權限）、list/get = 任何
    登入者、`run-scheduler` = **SUPERVISOR only**（比同模組其他 WorkOrder 相關 endpoint 更嚴格，
    刻意決策：一次呼叫可能批次跨多風機建工單，見 code review nice-to-have 確認）
  - ✅ `modules/workflow/schemas/inspection_schemas.py`：request/response models，`custom_days`
    缺 `interval_days` 在 create 端點提早 422
  - ✅ 已註冊進 `modules/monitoring/server/app.py`；`GET /openapi.json` 確認 7 個 endpoint 皆
    正確掛載、無 route 順序衝突
  - ✅ 79 個新測試（domain 22 + repository 30 + service 11 + router 16），4 個新測試檔，皆
    mutation-verified（共 8 處關鍵邏輯逐一改回錯誤版本確認測試如預期 fail）
  - ✅ **code-reviewer subagent review 抓到 1 must-fix + 1 should-fix，皆已修復**：
    `UpdateInspectionScheduleRequest`（PATCH）缺少「`recurrence=custom_days` 必須帶
    `interval_days`」驗證，可寫入無效狀態，scheduler 到期時才炸開（工單已建、`next_due_at`
    沒推進，導致重複 spawn + 500，reviewer 有獨立 repro script 實測重現）；`create()` 同款
    驗證原本只在沒帶 `first_due_at` 時才會跑，帶了 `first_due_at` 會繞過。修法：三層防禦——
    `create()` 無條件驗證 + `update_metadata()` 驗證合併後最終狀態（commit 前）+ scheduler
    建工單前再驗證一次排程合法性（防未來繞過 repository 公開 API 的路徑）。新增 6 個
    regression test 逐一 mutation-verified，其中 scheduler 層 mutation 精確重現 reviewer
    repro script 的同一個 traceback，證實修法確實堵住那個洞。
  - ✅ backend 1103→**1182 passed**（7 skipped, 1 xfailed，零 regression）；frontend 未動
    1288 passed（60 files）不變、tsc 0、build OK
  - ✅ **前端已完成**（2026-09-25 第二個 autonomous session，**WMOM-20260925-05**）：
    `TurbineDetail.tsx` header『安排檢查』鈕接線（`WMOM-20260507-02` sub-task d 本體）+
    `/admin/workflow` 定檢計畫頁籤（列表/建立/編輯/暫停恢復/手動觸發 scheduler）
  - **決策**：`run-scheduler` 刻意設計為手動觸發 API 而非背景 daily cron（repo 目前無
    APScheduler 等排程框架；reporting/cost 模組既有週期性彙總也都是 on-demand 觸發模式；避免
    重蹈 WMOM-20260720-04/-08 那類背景執行緒生命週期硬化債）。未來若要自動觸發，可用
    OS-level cron 呼叫這支 API，不需應用層再造排程機制。未寫入 `decision_log.md`（非架構層級
    變動，純單一 service 的實作範圍決策）。

---

### WMOM-20260925-05 — `WMOM-20260505-22` 前端：定檢計畫管理頁 + `TurbineDetail` 安排檢查鈕

- **Status**: done（2026-09-25 完成，autonomous session）
- **Milestone**: 不卡 M2-M6 主線
- **Priority**: medium（`WMOM-20260507-02` sub-task d 最後一項阻塞已解除依賴，接手即可做）
- **Estimate**: 半天~1 天
- **Source**: `WMOM-20260505-22` 後端完成後拆分的前端 follow-up（2026-09-25 autonomous session）
- **Description**:
  後端 `inspection_schedule` API 已完整可用（見 `WMOM-20260505-22` completion summary），前端
  仍缺兩塊：
  1. `TurbineDetail.tsx` header『安排檢查』鈕（`WMOM-20260507-02` sub-task d 本體）——跳到
     `/maintenance` 或專屬頁面 + 預填 turbine，讓現場/管理層可以直接幫該風機建立/檢視定檢計畫
  2. `/admin/workflow/inspection` 定檢計畫管理頁——列表（依到期時間排序）+ 建立 + 編輯 +
     暫停/恢復 + 手動觸發 `run-scheduler`（目前完全無 UI，只有後端 API）
- **API 一覽**（供實作參考）：
  - `POST /api/workflow/inspection-schedules`（LEADER/SUPERVISOR）
  - `GET /api/workflow/inspection-schedules?farm_id=&turbine_id=&active_only=`（任何登入者，
    依 `next_due_at` 升冪）
  - `GET/PATCH /api/workflow/inspection-schedules/{id}`
  - `POST /api/workflow/inspection-schedules/{id}/{activate|deactivate}`
  - `POST /api/workflow/inspection-schedules/run-scheduler?farm_id=`（SUPERVISOR only）
- **Deliverable**:
  - `frontend/components/workflow/InspectionSchedulePage.tsx`（或併入既有 workflow 頁面架構，
    依實作時判斷）
  - `TurbineDetail.tsx` header『安排檢查』鈕接線
  - 走 `components/ui/` 元件庫 + `theme/`，不寫死 hex（比照全站慣例）
- **Reference**: `WMOM-20260505-22` completion summary、`DN-01` §3.3
- **Completion summary（2026-09-25 autonomous session）**：
  - ✅ **判定**：併入既有 `WorkflowPage.tsx` 頁面架構（新增第 5 個 tab「定檢計畫」），未獨立開
    `/admin/workflow/inspection` 路由——與既有 orders/material/inventory/approval 4 個 tab
    同一層級，沿用同一套 active-farm 載入 + tab 切換骨架，比照既有慣例（非架構決策，未寫
    decision_log）
  - ✅ `frontend/services/inspectionScheduleService.ts`：API client（沿用 `inventoryService.ts`
    fetch helper pattern），涵蓋 7 endpoints
  - ✅ `frontend/hooks/useInspectionSchedules.ts`：CRUD hook（沿用 `useInventory` 模式）；
    create/activate/deactivate/runScheduler 完成後皆 refetch 整個列表（而非 local patch）——
    因為列表依 `next_due_at` server-side 排序，local patch 無法正確插入新排序位置
  - ✅ `frontend/components/workflow/InspectionScheduleListPanel.tsx`：turbine filter +
    active-only toggle + row 顯示標題/風機/週期/下次到期/active·paused pill/最近派工時間
  - ✅ `frontend/components/workflow/CreateInspectionScheduleModal.tsx`：單頁表單（風機/標題/
    說明/週期/自訂天數），刻意不提供 `first_due_at` 輸入（交後端預設「現在起算一個週期後」，
    避免時區轉換複雜度）；本 modal 自己不呼叫 `onClose()`，比照 `CreateWorkOrderWizard` 慣例
    交呼叫端（`WorkflowPage.handleCreateInsp`）決定
  - ✅ `frontend/components/workflow/InspectionScheduleDetailModal.tsx`：編輯標題/說明/週期/
    自訂天數（Save → `PATCH`）+ Pause/Resume 切換（獨立於 Save，即時生效，比照 `CurtailModal`
    先例）
  - ✅ `TurbineDetail.tsx`：新增 optional prop `onNavigateInspection`，PageHeader『安排檢查』
    鈕 `onClick` 帶 `turbine.name`（workflow module 的 `turbine_id` 慣例，與
    `CreateWorkOrderWizard` 一致，非 monitoring/control API 專用的 `WT{padded id}` 格式）
  - ✅ `App.tsx`：新增 `inspectionDeepLinkTurbineId` state；`handleNavSelect` 簽章加
    optional 第二參數 `opts?: { inspectionTurbineId?: string }`，內部單一 `setState`
    呼叫 `setInspectionDeepLinkTurbineId(opts?.inspectionTurbineId)`——一般導覽零參數
    呼叫即自動清空，`onNavigateInspection` 呼叫 `handleNavSelect('workflow', {
    inspectionTurbineId: turbineId })` 一次呼叫直接帶對值（此設計是 code review
    must-fix #1 修復後的最終版本，見下方）。
  - ✅ 新增測試涵蓋 3 支新元件（`InspectionScheduleListPanel` 20 測 +
    `CreateInspectionScheduleModal` 19 測 + `InspectionScheduleDetailModal` 19
    測）+ `WorkflowPage` inspection tab wiring（8 測）+ `TurbineDetail` 安排檢查
    鈕接線（2 測），vitest 總數 1288→**1354 passed**（+66，零 regression），關鍵
    邏輯分支皆 mutation-verified（改回錯誤邏輯 → 確認新測會 fail → 還原）
  - ✅ backend 未動（零 Python 變更）；frontend tsc 0 error、`npx vitest run` 全套
    **1354 passed**（63 files，較前次基準 +66）、`npx vite build` OK
  - ✅ **code-reviewer subagent review 抓到 2 must-fix + 2 should-fix，must-fix
    與 should-fix 全數已修復**（should-fix #4 為記錄性、reviewer 標記非阻塞未修，
    nice-to-have 未採納）：
    1. **must-fix**：`onNavigateInspection` 呼叫順序寫反（先設值、後被
       `handleNavSelect` 內部無條件清空覆蓋），同一 event handler 內兩個 `setState`
       呼叫被 React batch，最終值恆為 `undefined`——本次新增功能的深連結整個是
       no-op（切到 workflow 頁但恆停在預設 tab、不帶風機過濾），`TurbineDetail
       .test.tsx`/`WorkflowPage.test.tsx` 皆測不到這層 `App.tsx` 接線問題。**修法**：
       結構性重構為 `handleNavSelect(id, opts)` 單一 setState 呼叫（見上方），
       非僅調換順序（避免同 bug class 換個方向再犯）。
    2. **must-fix**：`useInspectionSchedules.ts` 的 `activate`/`deactivate` 誤用
       `patchLocal`，與 hook 自己 docstring 宣稱的「完成後皆 refetch 整個列表」
       矛盾——`active_only` 是 server-side filter，暫停一筆計畫時若正在看「僅啟用
       中」列表，該筆不會依過濾條件消失。已改為 `fetchList()`，`patchLocal` 現在
       只留給 `updateMetadata`（不影響排序/filter 成員資格）使用。
    3. **should-fix**：`CreateInspectionScheduleModal` 的 `canSubmit` 只檢查
       `turbineId` 非空字串，未驗證是否仍在 `turbineOptions` 內（`preselectTurbineId`
       深連結帶入過期風機值的競態）。已改為 `turbineOptions.some(o => o.value ===
       turbineId)`，新增 1 個 regression test 並 mutation-verified。
    4. **should-fix（未修，reviewer 標記非阻塞）**：`handleRunScheduler` 等 async
       handler 直接綁 `onClick`，與檔案內既有其餘 handler 一致、錯誤已內部 catch，
       純 lint 風格提醒。
  - **誠實揭露自動化測試邊界**：
    - `App.tsx` 的 `inspectionDeepLinkTurbineId` 深連結 state 管理（`handleNavSelect
      (id, opts)` + `onNavigateInspection` callback）**沒有自動化測試保護**——本
      repo `App.tsx` 本身無任何 `App.test.tsx`（既有慣例，非本次引入的缺口，也判斷
      補一套涵蓋 15+ hook 的 App 層 mock 測試基礎設施超出本次 bug fix 的合理範圍）。
      這正是 review 抓到 must-fix #1 的根本原因：沒有任何測試能在這層抓到「呼叫
      順序寫反」的 bug，只能靠 code review 人工發現；修復後改成單一 setState 呼叫
      的結構性設計降低同類 bug 再發生的機率，但仍不等於有測試鎖住。
      `TurbineDetail.test.tsx` 只驗證 `onNavigateInspection` 被呼叫時帶對參數，不
      驗證 `App.tsx` 收到後實際導覽行為
    - `CreateInspectionScheduleModal`/`InspectionScheduleDetailModal` 的 `recurrence` Select
      下拉選項渲染（含 `<option>` 文字）有測試覆蓋，但 UI 視覺呈現（modal 定位、z-index 疊層
      是否真的蓋住背景）僅程式碼閱讀層級把關，未做瀏覽器視覺驗證
    - `useInspectionSchedules.ts` hook 本身無獨立單元測試（沿用 repo 既有慣例——
      `useInventory`/`useWorkOrders`/`useMaterialRequests` 等同款 workflow CRUD hook 也都
      只透過 `WorkflowPage.test.tsx` 的 mock 間接驗證接線，hook 內部的 fetch URL 組裝 /
      `patchLocal` 邏輯本身不是這次新引入的覆蓋缺口，是延續既有模式）

---

## M4 主線（2026-08）— Workflow Part 2: Inventory + Reporting

> ROADMAP 對應：[`docs/product/ROADMAP.md`](docs/product/ROADMAP.md) Month 4 段。
> 設計依據：[DN-03 Inventory ↔ Material Request](docs/design-notes/m3/DN-03-inventory-material-request.md)。
> Demo flow（M4 結束時）：「告警 → 工單 → 簽核 → 派工 → **領料簽核** → **庫存扣帳** → 完工 → **cost actual 寫入** → **月報 PDF 自動產出**」— 完整工作鏈閉環。
>
> 開工順序建議：**A1 (domain) → A2 (repo 雙寫) → A3 (material API) → A6 (material frontend) → A4 (inventory API) → A7 (inventory frontend) → A5 (cost ledger 整合) → A8 (reporting backend) → A9 (reporting frontend) → A10 (e2e test)**。
> Backend signoff `MATERIAL_REQUEST` enum + `build_chain_levels(MATERIAL_REQUEST) → 3 階 (employee/leader/treasury)` + frontend approval tab 的 `subject_type` filter 都已預留（M3 同步完成），M4 只要 wire 起來就行。

---

### WMOM-20260509-01 — Inventory + MaterialRequest domain（pure dataclass + state machine）

- **Status**: done（2026-05-09 完成；同日進場規劃 + 實作）
- **Milestone**: M4
- **Priority**: critical（M4 主菜的根基）
- **Estimate**: 0.5 工作天 → **實際 ~半天**（與規劃同日 push）
- **Owner**: Claude (session 2026-05-09)
- **Completion summary**:
  - ✅ `modules/workflow/domain/inventory.py`：3 enum（StockKind / MaterialRequestStatus 9 狀態 / ReturnReason 4 類）+ 7 dataclass（Warehouse / InventoryItem / MaterialRequest / MaterialRequestItem / MaterialReturn / MaterialRequestNotification / InventoryAdjustmentLog）+ helper（total_available / is_below_safety / get_stock）+ `Decimal` unit_cost + `__post_init__` qty>0 invariant
  - ✅ `modules/workflow/domain/inventory_state_machine.py`：8 transitions（submit_for_approval / approve_all / reject / dispatch / receive / mark_used / close / cancel）+ 5 guard funcs + side-effect dispatcher，與 work_order state_machine 同模式；共用 `InvalidTransition` exception；helper `open_states_mr()` / `terminal_states_mr()`
  - ✅ `modules/workflow/domain/__init__.py`：13 個新 export（10 inventory entity + 3 state machine helper）
  - ✅ `modules/workflow/tests/test_inventory_domain.py`（22 tests）+ `test_material_request_state_machine.py`（38 tests）
  - ✅ **60 inventory tests pass** in 0.10s；全 workflow suite **233 pass**（60 新 + 173 既有，0 regression）in 4.21s
  - ✅ AST-based import guard：domain 層 `import` 樹確認無 SQLAlchemy / FastAPI / pydantic 滲入
- **Decisions made during impl**:
  - **REJECTED 為終態**（vs DN-02 D2-Q3「reject → DRAFT」）：選乾淨 audit trail + 避免 ping-pong + 強制重整意圖；改回 DN-02 行為僅 1 行 + 2 test 影響，walkthrough 可再 confirm
  - **cancel 在 DISPATCHED 之後不允許**：物料已離庫，要退庫須走 `MaterialReturn` entity
  - **close 兩條 source state**：`USED → CLOSED`（正常）+ `RECEIVED → CLOSED`（沒實際用，跳過 USED）
  - **receive 用 dict 帶 actual_qty**：guard 強制 dict 涵蓋所有 items；允許單個 item actual=0（全退場景）
  - **dispatch 在 domain 層只動 status**：真正庫存扣帳 + ledger 寫入是 A2（repository 雙寫 transaction）的範圍
  - **AST import 防護**：第一版用 string contain 檢查誤判 docstring「SQLAlchemy mapping」字眼，改用 `ast.parse` 解析 import 樹
- **Reference**:
  - [`work-logs/2026-05/2026-05-09-inventory-domain.md`](work-logs/2026-05/2026-05-09-inventory-domain.md)
  - [`docs/design-notes/m3/DN-03-inventory-material-request.md`](docs/design-notes/m3/DN-03-inventory-material-request.md) §2

<details><summary>📜 原始 issue description</summary>

把 DN-03 §2.1-2.2 的 schema 寫成純 dataclass + Enum，與 SQLAlchemy 解耦。
  - `modules/workflow/domain/inventory.py`：
    - Enum：`StockKind ∈ {NEW, USED, REPAIRING}`、`MaterialRequestStatus ∈ {DRAFT/AWAITING_APPROVAL/APPROVED/DISPATCHED/RECEIVED/USED/CLOSED/CANCELLED/REJECTED}`、`ReturnReason ∈ {SURPLUS/WRONG_PART/FAILED_INSTALL/OTHER}`
    - Dataclass：`InventoryItem`、`Warehouse`、`MaterialRequest`、`MaterialRequestItem`、`MaterialReturn`、`MaterialRequestNotification`
  - `modules/workflow/domain/inventory_state_machine.py`：MaterialRequest state transitions（draft → awaiting → approved → dispatched → received → used → closed；cancel / reject 旁路）
  - tests/`test_inventory_domain.py` + `test_material_request_state_machine.py`（pure unit，不接 DB）

Acceptance：
  - 所有 dataclass 走 type hint + frozen 不變式
  - state machine 拒絕非法 transition（raise `InvalidTransition`）
  - 30+ unit test pass、無 SQLAlchemy import 漏進 domain 層

Depends on: -；Blocks: WMOM-20260509-02

</details>

---

### WMOM-20260509-02 — Inventory + MaterialRequest Repository（**雙寫交易模型** — M4 核心）

- **Status**: done（2026-05-09 完成；A1 同日接力）
- **Milestone**: M4
- **Priority**: critical（DN-03 §2.3 整個 issue 的關鍵不變式）
- **Estimate**: 1 工作天 → **實際 ~半天**（同 A1 session 內推完）
- **Owner**: Claude (session 2026-05-09)
- **Completion summary**:
  - ✅ `modules/workflow/repository/inventory_orm.py`：7 SQLAlchemy mapped class（WarehouseORM / InventoryItemORM / InventoryAdjustmentLogORM / MaterialRequestORM / MaterialRequestItemORM / MaterialReturnORM / MaterialRequestNotificationORM），與既有 work_order ORM 共用 `Base` + 共用 `_get_engine` cache
  - ✅ `modules/cost/repository/__init__.py` + `cost_ledger.py`：CostLedgerEntryORM 共用 workflow Base（atomic transaction 必要）+ 3 enum + pure dataclass + `insert_in_session()` helper
  - ✅ `modules/workflow/repository/inventory_repository.py`：InventoryRepository（CRUD / safety_stock filter / 手動 adjust + audit log）+ `apply_stock_delta_in_session()` helper（lock + 異動 stock，給 dispatch 用）
  - ✅ `modules/workflow/repository/material_request_repository.py`：MaterialRequestRepository — CRUD + state transition + **atomic `dispatch_request()`** + atomic `add_return()` + `list_for_work_order()` reverse-lookup（取代 work_order schema 內 list[UUID]）
  - ✅ `modules/workflow/repository/__init__.py`：13 個新 export
  - ✅ 3 test files / 58 new tests pass：
    - `test_inventory_repository.py`（21）：CRUD / safety stock filter / adjust + audit log / Decimal round-trip
    - `test_material_request_repository.py`（19）：CRUD / state transitions / business_key / signoff chain wiring / returns
    - `test_dispatch_atomic_transaction.py`（**18 — M4 核心**）：happy + multi-item / state mismatch / insufficient_stock 全 rollback / mid-transaction mock failure 全 rollback / round-trip / **2 個並發 dispatch 在 SQLite WAL 下序列化正確**
  - ✅ **全 workflow suite 291 pass**（M3 173 + A1 60 + A2 58）/ **cost+workflow combined 348 pass + 1 xfailed (existing) — 0 regression**
- **Decisions made during impl**:
  - **Cost ledger 共用 workflow Base**：atomic 雙寫必須跨 module 共用 Base metadata；替代方案（2PC / message queue / retry）違反 DN-03 §2.3 不變式
  - **SQLite SELECT FOR UPDATE no-op**：`with_for_update()` 在 SQLite 不真做 row-lock，但 BEGIN IMMEDIATE + WAL + busy_timeout 序列化寫入；test `test_concurrent_dispatch_*` 兩 thread 同 dispatch 同 item 驗證（5 stock × 2 個各要 4 → 1 成功 + 1 InsufficientStock，最終 stock=1，0 double-spend）。PostgreSQL 部署時 `with_for_update()` 才真做 row-lock
  - **`dispatch_request` 不走 `transition('dispatch')`**：domain state machine 的 `dispatch` action 只動 status；repository `transition('dispatch')` 明確 raise 提示 caller 改用 `dispatch_request()` 才會做 atomic 雙寫
  - **工單 material_request_ids 用 reverse-lookup**：`MaterialRequestRepository.list_for_work_order(wo_id)` 直接 query（不持久化 list[UUID] 欄位到 work_orders 表，避免 schema migration + FK 不同步風險）
  - **`add_return` 暫不寫 ledger 沖銷**：A5 cost ledger 整合會用 wo finish hook 一次到位（actual_qty vs estimated_qty 算差，把 estimated entry 翻 confirmed + 修正 amount），較精確
- **Reference**:
  - [`work-logs/2026-05/2026-05-09-inventory-repository.md`](work-logs/2026-05/2026-05-09-inventory-repository.md)
  - [`docs/design-notes/m3/DN-03-inventory-material-request.md`](docs/design-notes/m3/DN-03-inventory-material-request.md) §2.3

<details><summary>📜 原始 issue description</summary>

- `modules/workflow/repository/inventory_orm.py`：SQLAlchemy 2.0 mapped class
- `modules/workflow/repository/inventory_repository.py`：CRUD + safety_stock 計算 + adjust
- `modules/workflow/repository/material_request_repository.py`：CRUD + state transition + dispatch_request 雙寫
- 工單 material_request_ids 欄位回填邏輯

Acceptance：
- dispatch_request mid-transaction raise → 庫存 + ledger 同時 rollback
- SELECT FOR UPDATE 並行 dispatch 第二張等第一張 commit 後再讀
- 50+ tests

Depends on: WMOM-20260509-01；Blocks: -03/-04/-05

</details>

---

### WMOM-20260509-03 — MaterialRequest CRUD + state transitions API

- **Status**: done（2026-05-09 完成；A1+A2 同日接力第三輪）
- **Milestone**: M4
- **Priority**: high
- **Estimate**: 0.5 工作天 → **實際 ~半天**（同 A1/A2 session 連續）
- **Owner**: Claude (session 2026-05-09)
- **Completion summary**:
  - ✅ `modules/workflow/schemas/material_request_schemas.py`：8 request body + 3 response model + sub-models
  - ✅ `modules/workflow/routers/material_request_router.py`：9 endpoints + repo factory injection + error mapping helper
  - ✅ `modules/workflow/repository/signoff_repository.py`：加 `create_chain_for_material_request`（mirror work_order 版本）
  - ✅ `modules/workflow/routers/approval_router.py` 擴充：
    - `set_signoff_factories(...)` 加 `material_request` 第三 factory（向後相容預設 None）
    - `approve_step` MATERIAL_REQUEST branch：last step approve → `mr_repo.transition('approve_all')` → `dispatch_request()` atomic 雙寫
    - `reject_step` MATERIAL_REQUEST branch：→ `mr_repo.transition('reject', reject_reason)` 進 REJECTED 終態
  - ✅ `modules/monitoring/server/app.py`：mount `material_request_router`
  - ✅ `dispatch_request` error message 從「must be APPROVED」改為「cannot transition from {status} (must be APPROVED)」讓 router error mapping 正確 map 成 409 Conflict（vs 422）
  - ✅ **27 new tests pass** in 5.35s（含完整 approval auto-dispatch lifecycle / 簽核時 stock 抽走的 edge case / cancel 在 DISPATCHED 不允許 / receive 缺 actual_qty 422 / pagination / unknown 404）
  - ✅ 全 workflow suite 318 pass / cost+workflow 375 pass + 1 xfailed (existing) — **0 regression**
- **Decisions made during impl**:
  - **submit-for-approval 順序**：先建 chain（失敗 raise 422、MR 仍 DRAFT），再 transition MR，最後 backlink chain.id — 避免 inconsistent state
  - **Approval auto-dispatch 兩步**：`approve_all` 進 APPROVED → `dispatch_request()` atomic 雙寫；如 dispatch 失敗（最常見：簽核期間 stock 被別張單抽走），chain 已落地，MR 卡在 APPROVED，回 200 + `subject_transition_error` 訊息給 caller，operator 手動補（去 `/dispatch` endpoint 或 cancel）
  - **MATERIAL_REQUEST chain reject → REJECTED 終態**（vs work_order「reject 回 IN_PROGRESS」）：DN-03 設計 operator 須建新 MR，不就地 resubmit
  - **Error code 區分**：state 不對 → 409 Conflict（caller 改 state 即可恢復）vs request body 缺欄位 → 422 Unprocessable Entity；本 issue 統一用 `"cannot transition"` 字眼
  - **`set_signoff_factories` 加第三個 mr 參數預設 None**：向後相容既有 caller (test_work_order_api.py 兩參數) 不破
- **Reference**:
  - [`work-logs/2026-05/2026-05-09-material-request-api.md`](work-logs/2026-05/2026-05-09-material-request-api.md)
  - DN-03 §2.2 lifecycle + DN-02 D2-Q3 reject 行為差異點

<details><summary>📜 原始 issue description</summary>

- modules/workflow/schemas/material_request_schemas.py：CreateMaterialRequest / DispatchRequest / ReceiveRequest / ReturnRequest / response
- modules/workflow/routers/material_request_router.py：~9 endpoints
- Mount 進 modules/monitoring/server/app.py

Acceptance：
- 30+ pytest（API + repo 整合，含 422/409/404）
- approve last step → 自動觸發 dispatch（approval_router MATERIAL_REQUEST branch）

Depends on: WMOM-20260509-02；Blocks: WMOM-20260509-06

</details>

---

### WMOM-20260509-04 — Inventory query + adjustment API

- **Status**: done（2026-05-09 完成；A1+A2+A3 同日連續第四輪）
- **Milestone**: M4
- **Priority**: high
- **Estimate**: 0.5 工作天 → **實際 ~半天**
- **Owner**: Claude (session 2026-05-09)
- **Completion summary**:
  - ✅ `modules/workflow/schemas/inventory_schemas.py`：5 request body + 6 response model（含 `InventoryItemResponse` 的 `@computed_field` `below_safety` / `total_available`）
  - ✅ `modules/workflow/routers/inventory_router.py`：**8 endpoints**（6 inventory + 2 warehouse extra）+ repo factory injection
  - ✅ Mount 進 `monitoring/server/app.py`
  - ✅ `routers/__init__.py` + `schemas/__init__.py` export 補齊
  - ✅ **28 tests pass** in 1.76s（CRUD / safety filter / metadata partial update / adjust + audit log / 409 insufficient_stock / 404 unknown / 422 validation / pagination / decimal precision）
  - ✅ 全 workflow 346 pass / cost+workflow 403 pass + 1 xfailed (existing) — **0 regression**
- **8 endpoints**:
  - **Inventory (6)**: POST/GET/GET/{id}/PATCH/{id}/POST/{id}/adjust/GET/{id}/adjustments
  - **Warehouse (2 extra)**: POST/GET（給 frontend 建料件前先建倉用，repo 已有 helper 但 ISSUES spec 沒明列；trade-off：避免 ops 手動動 DB）
- **Decisions made during impl**:
  - `InventoryItemResponse` 用 `@computed_field` 計算 `below_safety` / `total_available` — 前端不重複邏輯，避免「frontend 計算 vs backend list 已 filter」不一致
  - PATCH 用 `model_dump(exclude_unset=True)` 配合 repo `update_metadata(**payload)` 乾淨支援 partial update
  - Adjust error mapping：`StockAdjustmentError("not found")` → 404 / 其他 StockAdjustmentError → 422 / `InsufficientStock` → 409（語意：404=不存在 / 422=請求格式錯 / 409=狀態衝突）
  - `list_warehouses` router 走 raw SQL（不另開 repo method） — 用量低，避免 over-engineering
  - SQLAlchemy `Numeric(12, 4)` 保留 4 位小數 → test 用 `Decimal(str) == Decimal("450.00")` 比值不比字串
- **Reference**:
  - [`work-logs/2026-05/2026-05-09-inventory-api.md`](work-logs/2026-05/2026-05-09-inventory-api.md)
  - DN-03 §2.1 + §2.4「歸還與報廢」（adjustment endpoint 支撐紙本流程數位化）

<details><summary>📜 原始 issue description</summary>

- modules/workflow/schemas/inventory_schemas.py：InventoryItemResponse / AdjustmentRequest / SafetyStockAlertResponse
- modules/workflow/routers/inventory_router.py：~6 endpoints
- safety_stock 警示：stock_new + stock_used < safety_stock

Acceptance：
- 25+ pytest pass
- adjustment endpoint 連同 audit log 落地

Depends on: WMOM-20260509-02；Blocks: WMOM-20260509-07

</details>

---

### WMOM-20260509-05 — Cost ledger material entry 整合（estimated → confirmed flow）

- **Status**: done（2026-05-09 完成；A1+A2+A3+A4 同日連續第五輪 — **M4 backend 收官**）
- **Milestone**: M4（部分覆蓋 [WMOM-20260504-11](#wmom-20260504-11--event-driven-cost-ledger-m4-增強) Phase A）
- **Priority**: high（M4 demo flow 的「cost actual 寫入」步驟）
- **Estimate**: 0.5 工作天 → **實際 ~半天**
- **Owner**: Claude (session 2026-05-09)
- **Completion summary**:
  - ✅ schema 擴充：`cost_ledger.py` 加 `source_item_id` (nullable) + `confirmed_at` 欄位 + 新 index `ix_cost_ledger_source_item`，給 confirm flow 精確 lookup
  - ✅ A2 dispatch_request 寫 ledger 時帶 `source_item_id=UUID(it.id)` 給 confirm flow 用
  - ✅ `cost_ledger_repository.py`：CostLedgerRepository（180 行）— get / list (filters + pagination) / find_for_mr_item / list_for_subject / **summary_by_category** (給 A8 月報) / **confirm_entry idempotent**
  - ✅ `cost_ledger_router.py`：2 read-only endpoints + factory injection
    - `GET /api/cost/ledger` — list + filters (farm/from/to/category/status/source_type) + pagination
    - `GET /api/cost/ledger/summary` — group by 4 大類（status=confirmed → actual cost for monthly_report）
  - ✅ Mount 進 `monitoring/server/app.py`
  - ✅ **WO finish hook**：`work_order_router.finish` 結束後呼叫 `_confirm_material_ledger_for_finished_wo` — loop linked MRs，對每個 actual_qty 已填的 line item 用 `actual_qty × current unit_cost` flip estimated → confirmed；hook 失敗不阻擋 finish；test override `set_finish_hook_db_path` 給 lifecycle test 用
  - ✅ Circular import 修：`material_request_repository` 對 cost_ledger imports 改成 lazy（搬進 `dispatch_request` 函式內）；test patch path 跟著改成 `cost_ledger.insert_in_session`
  - ✅ **32 new tests pass** in 3.12s（17 repo + 10 api + **5 lifecycle acceptance**）
  - ✅ 全 workflow + cost combined 435 pass + 1 xfailed (existing) — **0 regression**
  - ✅ **完整鏈路 acceptance test 過**：建料件 → 建工單 → MR linked to WO → submit + 3 階 approve（auto dispatch）→ ledger entry estimated（amount=900 = 2×450）→ receive actual_qty → finish WO → ledger entry confirmed
  - ✅ Edge cases 全測：actual ≠ estimated（amount 翻成 actual×unit_cost）/ MR 未 receive 時 finish（ledger 留 estimated）/ 沒 linked MR 的 finish 正常 / `summary_by_category(status=CONFIRMED)` 拿到 actual cost 給月報用
- **Decisions made during impl**:
  - 加 `source_item_id` 是 schema migration（nullable 安全）— 因為 dispatch 對 N items 寫 N entries，confirm 要 unique lookup
  - `confirm_entry` idempotent：已 confirmed → no-op return；防止 WO reject 後 re-finish 改回 amount
  - finish hook 寫在 router 而非 repository — cross-module concern（讀 MR + inv + ledger）寫 router 比較乾淨，避免 repository 層直接跨 module 耦合
  - finish hook test injection 用 `set_finish_hook_db_path(path)` 而非 factory 三聯（少 boilerplate）；既有 test 不破（override 未設 + FarmRegistry 沒 mock → hook 安靜跳過）
  - **不暴露 ledger POST/PATCH** — ledger 是「事實帳本」所有 mutation 必須走業務 atomic transaction
  - lazy import 解循環：`material_request_repository`→`cost_ledger`→`workflow.orm_models`→workflow.repository.__init__→material_request_repository 的循環
- **Reference**:
  - [`work-logs/2026-05/2026-05-09-cost-ledger-integration.md`](work-logs/2026-05/2026-05-09-cost-ledger-integration.md)
  - DN-03 §2.3「雙寫交易」+ §3.2「與 cost ledger 的綁定」
  - WMOM-20260504-11 (event-driven cost ledger) Phase A 部分覆蓋

<details><summary>📜 原始 issue description</summary>

- 新表 cost_ledger_entry：UUID id / farm_id / category / amount EUR / source_event_id / source_type / status / recorded_at / actor
- dispatch_request 在雙寫 transaction 內 insert(category=material, status=estimated, amount=estimated_qty × unit_cost)
- work_order finish hook：enumerate material_request_ids → 對每筆找對應 ledger entry → 用 actual_qty × unit_cost 改 amount + status=confirmed
- GET /api/cost/ledger?farm_id=...&from=...&to=...&category=...

Acceptance：
- 15+ pytest pass（含 estimated → confirmed transition + actual 與 estimated 差異率記錄）
- 完整鏈路：MR dispatch → estimated → wo finish → confirmed — 一次測過

Depends on: WMOM-20260509-03；Blocks: WMOM-20260509-08

</details>

---

### WMOM-20260509-06 — `/admin/workflow/material` 領料單 frontend

- **Status**: done（2026-05-18，PR pending）
- **Milestone**: M4
- **Priority**: high
- **Estimate**: 1 工作天 → **實際 1 天**
- **UI directive（WMOM-20260507-01 後）**：使用 `frontend/components/ui/` + `frontend/theme/`，不可 Tailwind / 硬 hex。Modal 套既有 [`WorkOrderDetailModal`](frontend/components/workflow/WorkOrderDetailModal.tsx) 風格（Card padding=0 + DM Serif title + 底部 Btn）。
- **Description**:
  - `frontend/services/materialService.ts`（API client，模式同 workOrderService）
  - `frontend/hooks/useMaterialRequests.ts`
  - `frontend/components/workflow/MaterialRequestListPanel.tsx`：列表 + status filter + 工單關聯 search
  - `frontend/components/workflow/CreateMaterialRequestWizard.tsx`：建單精靈（選工單 → 加料件明細 → 估計工時 → submit-for-approval）
  - `frontend/components/workflow/MaterialRequestDetailModal.tsx`：詳情 + state transition buttons（dispatch / receive / close / cancel / 建退料）
  - 改 [`WorkflowPage.tsx`](frontend/components/workflow/WorkflowPage.tsx)：加 `material` tab（與 orders / approval 並列；approval tab 已預留 subject_type filter 直接吃 material_request）
- **Acceptance**:
  - ✅ tsc clean / vite build pass（3.56s, 743 modules）
  - ✅ demo flow 已對齊 backend：建工單 → 開領料單 → submit → approval tab 用 LEADER / TREASURY 簽 → 領料單自動 DISPATCHED → 點 receive 填 actual_qty（每個 transition 對應的 backend endpoint 已驗證）
- **Depends on**: WMOM-20260509-03
- **Blocks**: -
- **Result**:
  - 8 new files：materialService / useMaterialRequests / useInventoryItems / MaterialRequestListPanel / CreateMaterialRequestWizard / MaterialRequestDetailModal / statusUtils 擴 + WorkflowPage 加 `material` tab
  - code-reviewer subagent 找出 2 must-fix + 4 should-fix + 3 nice-to-have：
    - Must #1: `fmtDateTime` / `fmtDate` 改用 `Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Taipei' })` 明確 Asia/Taipei format
    - Must #2: `selectedMR` sync 依賴 `mrHook.rawItems`（未 filter）避免 search 期間 stale
    - Should #1: backdrop click 在 cart 有料件時加 `window.confirm` 防誤關
    - Should #2: `mrStatusTone` 改進度感漸進色（dispatched=accent / received=accent / used=ok / closed=ok）
    - Should #3 / #4 + Nice #1 / #3：留 follow-up（fetch AbortController signal pass-through / SKU+name join / 排序意圖 comment / useCallback dep）
  - Follow-up issue：WMOM-20260518-01（MR detail modal 料件表加 SKU+name 顯示，需 backend join）
  - PR：claude/issue-WMOM-20260509-06-2026-05-18
  - Work-log：work-logs/2026-05/2026-05-18-material-request-frontend.md

---

### WMOM-20260509-07 — `/admin/workflow/inventory` 庫存 frontend

- **Status**: done（2026-05-18）
- **Milestone**: M4
- **Priority**: high
- **Estimate**: 0.5-1 工作天 → **實際 0.5 工作天**
- **UI directive**：同 -06。
- **Description**:
  - ✅ `frontend/services/inventoryService.ts`（完整 8 endpoint：6 inventory + 2 warehouse）
  - ✅ `frontend/hooks/useInventory.ts`（list + adjust + listAdjustments + warehouses sub-fetch）
  - ✅ `frontend/components/workflow/InventoryListPanel.tsx`：warehouse filter / below_safety toggle / 三欄 stock / LOW pill / border-left 4px warn 警示
  - ✅ `frontend/components/workflow/InventoryAdjustmentDialog.tsx`：delta_kind / 整數 delta / reason 必填 + 預覽顯示 `qty + delta = next` 含 negative 警告
  - ✅ `frontend/components/workflow/InventoryDetailDrawer.tsx`：右側 480px drawer + audit log + 觸發 adjust dialog（z=300 over drawer z=180）
  - ✅ 改 `WorkflowPage.tsx`：加 `inventory` tab + selectedInvItem rawItems sync + invHook 接合
  - ✅ 擴 `statusUtils.ts`：`locationKindLabel` for warehouse location enum
- **Acceptance**:
  - ✅ tsc clean / vite build pass（748 modules, 4.47s）
  - ✅ safety_stock 警示視覺正確：border-left 4px warn + LOW pill + filter toggle
- **Depends on**: WMOM-20260509-04（done）
- **Blocks**: -
- **Result**:
  - Backend 未動 — 512 passed + 1 xfailed + 3 pre-existing numpy drift（與 main baseline 一致 zero regression；今日 flaky concurrency test 通過）
  - PR：claude/issue-WMOM-20260509-07-2026-05-18
  - Work-log：work-logs/2026-05/2026-05-18-inventory-frontend.md

---

### WMOM-20260509-08 — Reporting backend（monthly_report.py PDF + annual_budget.py）

- **Status**: done（2026-05-10，PR pending merge）
- **Milestone**: M4（後半 — 不依賴 inventory，可平行）
- **Priority**: high（M6 客戶第一份月報沒被退是 done criteria）
- **Estimate**: 1.5 工作天 → **實際 1 天**
- **Description**:
  - `modules/reporting/services/monthly_report.py`：
    - 取資料：cost ledger（material/labour/equipment/revenue_loss 4 類加總）+ work order 完工統計（CORRECTIVE / PREVENTIVE / INSPECTION 計數）+ 物理模擬 availability（time / energy）
    - 渲染：HTML template（Jinja2 + inline CSS）→ PDF（**reportlab** — Windows weasyprint 撞 Pango DLL）
    - 內容：封面 + 摘要 KPI + 4 類成本明細 + 工單統計 + availability + 重大事件 timeline
  - `modules/reporting/services/annual_budget.py`：12 個月 forecast（過去用 actual / 當月 actual_partial / 未來月 historical_average rolling 3 月）
  - `modules/reporting/routers/reporting_router.py`：
    - `POST /api/reporting/monthly?farm_id=...&year=...&month=...&format=pdf|html|json` → returns PDF binary / HTML preview / JSON 結構化資料
    - `POST /api/reporting/annual-budget?farm_id=...&year=...&format=pdf|json`
    - `GET /api/reporting/templates` → 可用 template 列表
  - `modules/reporting/templates/monthly_report.html`（Jinja2）+ `static/reporting.css` + `services/_pdf_styles.py`（共用 reportlab style）
- **Acceptance**:
  - ✅ 跑得出真實 PDF（PDF magic bytes + ≥1KB + 重複 render size 一致 — `test_render_pdf_*` 4 個測試）
  - ✅ 月報內容 4 大區塊正確（KPI / cost / work orders / availability — `test_monthly_report_data_full_assembly`）
  - ✅ **56 pytest** pass（含 8 個 review fix regression test，超過 25 acceptance）
- **Depends on**: WMOM-20260509-05（要從 cost ledger 讀 confirmed material cost）
- **Blocks**: WMOM-20260509-09
- **Result**:
  - Backend 全 446 → **502 passed, 1 xfailed (zero regression)**
  - code-reviewer subagent 找出 4 must-fix + 4 should-fix 全修：
    - Must #1: `in_progress` WO 跨月雙計（用 `open_states()` + `closed_at` 上下界）
    - Must #2: annual budget current_month 區隔 `actual_partial` 與 `actual`，forecast 解耦
    - Must #3: Content-Disposition header injection 防護（`_safe_filename_token`）
    - Must #4: `compute_notable_events` 共用 WO snapshot 避免雙倍 query
    - Should #1: `history_window > 12` guard 給明確錯誤
    - Should #2: `_WO_FETCH_PAGE_SIZE` 抽常數
    - Should #3: `_pdf_styles.py` 共用 reportlab style
    - Should #4: HTML preview inline CSS（避免 API endpoint 載不到外部檔）
  - Nice-to-have 4 條留 follow-up（_month_period 兩處實作 / notable_events 加 stalled 類型 / `_jinja_env` thread race / `_FARM_REGISTRY` setter coupling）
  - PR：[claude/issue-WMOM-20260509-08-2026-05-10]
  - Work-log：work-logs/2026-05/2026-05-10-reporting-backend-monthly-pdf.md

---

### WMOM-20260509-09 — `/admin/reports` frontend（月報生成 + 年度預算）

- **Status**: done（2026-05-10，PR pending）
- **Milestone**: M4
- **Priority**: high
- **Estimate**: 1 工作天 → **實際 1 天**
- **UI directive**：同 -06（走 ui 元件庫 / 不硬寫 hex / 全 theme palette）
- **Description**:
  - ✅ `frontend/services/reportingService.ts`（typed client + downloadBlob helper）
  - ✅ `frontend/hooks/useReports.ts`（monthly + annual sub-state mgmt）
  - ✅ 新主頁 `frontend/components/reporting/ReportsPage.tsx`，nav 加 `reports` 主項 + NavIcon (document with mini bar chart)
  - 子元件：
    - ✅ `MonthlyReportPanel.tsx`：year/month picker → generate → KPI cards + cost breakdown table + iframe HTML preview + PDF download
    - ✅ `AnnualBudgetPanel.tsx`：year + current_month picker → KPI + recharts BarChart + 12-month table + PDF download
  - ✅ `formatters.ts` 共用 fmtMoneyDecimal / fmtPct
- **Acceptance**:
  - ✅ 點按鈕後 30 秒內拿到 PDF binary，瀏覽器自動下載（`downloadBlob` helper + 1s revoke timeout）
  - ✅ 走 ui 元件庫；NavIcon `reports` 加 document-with-bar-chart icon
- **Depends on**: WMOM-20260509-08
- **Blocks**: -
- **Result**:
  - `npx tsc --noEmit` → 0 errors；`npx vite build` → 5.29s，733 modules
  - code-reviewer subagent 找出 4 must + 6 should + 4 nice，採納 11 條全修：
    - Must #1: iframe `srcDoc` 加 `sandbox=""` 完全隔離（XSS 防護）
    - Must #2: `buildQuery` 型別簽章對齊 runtime guard（加 null）
    - Must #3: generate error / download error 拆兩個獨立顯示框
    - Must #4: `farmLoaded` state 區分 loading vs 無 active farm 避免無限 loading
    - Should #1: `formatters.ts` 抽共用 fmtMoneyDecimal（兩 panel 重複定義 + null 行為分歧）
    - Should #2: 移除 dead exports `ReportFormat` / `AnnualFormat`
    - Should #6: year range 擴 -4~+1（multi-year O&M）
    - Nice #1: recharts future months `actual=null` 不畫 0 bar
    - Nice #2: 移除未使用的 `useReports.reset`
    - Nice #3: 移除 PageHeader sub backend impl 細節 leak
  - PR：[claude/issue-WMOM-20260509-09-2026-05-10]
  - Work-log：work-logs/2026-05/2026-05-10-reports-frontend.md

---

### WMOM-20260509-10 — E2E lifecycle test（pytest 兩層 + demo orchestrator placeholder）

- **Status**: done（2026-05-13）
- **Milestone**: M4 收官（A6/A7/A9 done 後）
- **Priority**: high（**ROADMAP M4 demo flow 的 acceptance**）
- **Estimate**: 1-1.5 工作天 → **實際 0.5 工作天**
- **完成**:
  - Layer A：`tests/e2e/test_fault_to_signoff_lifecycle.py` 6 個 test（3 happy CORRECTIVE/PREVENTIVE/INSPECTION + 2 unhappy reject-retry + insufficient-stock + 1 timing sentinel），全 pass in 1.88s（acceptance < 60s 通過）
  - Layer B：`frontend/components/demo/DemoOrchestratorPage.tsx` skeleton placeholder（tsc clean）
  - Mock simulator/fault：暫以 `source_alarm_code` 字串模擬 fault trigger；真接 SCADA simulator 留 follow-up WMOM-20260513-02
  - Code review subagent 找 4 must-fix + 7 should-fix；must-fix 全修 + 多數 should-fix 採納
  - 關鍵驗證：3 階 approve 後 MR DISPATCHED + stock 扣 + ledger ESTIMATED 中間狀態（擋 dispatch guard regression）
  - PR：claude/issue-WMOM-20260509-10-2026-05-13
  - Work-log：work-logs/2026-05/2026-05-13-a10-e2e-lifecycle-test.md
- **Description**:
  把「運轉資料 → 故障觸發 → 派工 → 開單 → 領料 → 排除 → 紀錄 → 簽核」全鏈路串起來測。

  **Layer A — Pytest integration test**（每個 PR 自動跑）
  - `tests/e2e/test_fault_to_signoff_lifecycle.py`：
    - Step 1：啟動 simulator + 載 demo farm（fixture）
    - Step 2：注入 fault scenario（gearbox_temp_high）
    - Step 3：assert SCADA tag delta + alarm code 觸發
    - Step 4：建 corrective 工單（priority=high，from alarm code）
    - Step 5：dispatch → start_work
    - Step 6：建 material_request（gearbox bearing × 1）→ submit_for_approval
    - Step 7：approve 3 階 chain（employee → leader → treasury）→ 自動 dispatch
    - Step 8：assert inventory.stock_new -1 + ledger entry status=estimated
    - Step 9：work order update_progress + finish（actual_qty=1）
    - Step 10：assert ledger entry status=confirmed
    - Step 11：approve 工單 chain（employee → leader）
    - Step 12：assert wo=CLOSED + signoff chain=APPROVED
    - 跑 PREVENTIVE / INSPECTION 兩個變體 happy path

  **Layer B — Demo orchestrator placeholder**（M5/M6 時做完整 UI）
  - `frontend/components/demo/DemoOrchestratorPage.tsx`（**只放 skeleton + step list**，實作留 M5）
  - 標記 follow-up issue 給 M5 接力
- **Acceptance**:
  - Layer A：25+ pytest pass，覆蓋 corrective + preventive + inspection 三條 happy path + 2 條 unhappy path（簽核 reject 後重試 / dispatch 在 stock 不足下 fail）
  - Layer A 跑完 < 60 秒（in-memory SQLite + simulator 不寫 DB）
  - Layer B：skeleton 通 tsc，留下明確的 follow-up issue WMOM-2026XX-XX
- **Depends on**: WMOM-20260509-06、-07、-09
- **Blocks**: -
- **Reference**:
  - ROADMAP M4 demo flow
  - 前 issue 提的 [WMOM-20260507-02](#wmom-20260507-02) placeholder 按鈕清單（demo orchestrator 上線後可清掉「+ 新報告」入口）

---

## M4 backend 後續 follow-up（2026-05-09 code review 留下的 should-fix / nice-to-have）

> A1-A5 backend 5 issue 全 done 後，code-reviewer subagent 找出 3 must-fix（已在
> WMOM-20260509-review-fixes-2026-05-09 修完）+ 4 should-fix + 2 nice-to-have。
> Must-fix 已修；以下 6 項列為下次 session 接力處理的 follow-up issues。
> 優先級：A6 frontend 主線優先；以下若有空再插。

### WMOM-20260509-F1 — `add_return` 寫 ledger 沖銷

- **Status**: done（2026-05-19 完成；branch `claude/nice-brown-6DM0J`）
- **Milestone**: M4 後續（不阻塞 frontend）
- **Priority**: medium（demo 給客戶看月報時會被發現偏高）
- **Estimate**: 0.5 工作天 → **實際 ~3 小時**（含 code-review must-fix 採納）
- **Source**: 2026-05-09 code review Should-fix #2
- **Owner**: Claude（session 2026-05-19，autonomous daily worker）
- **Completion summary**:
  - ✅ Backend repo `add_return()` 升級為 atomic 三寫（stock + MaterialReturn + ledger offset entry）
  - ✅ 沖銷 entry 設計：`amount = -(qty × locked_unit_cost from dispatch entry)`；`status=CONFIRMED + confirmed_at=now`；`source_item_id = MaterialReturn.id` 區隔 dispatch entry 的 mr_item.id，避開 wo finish hook `find_for_mr_item` 撈出多筆 collision
  - ✅ 加 `_lookup_offset_unit_cost(sess, request_id, item_id, return_to_kind)` static method：
    - Step 1 找 dispatch ledger entry 取 `locked_unit_cost`（會計一致性原則 — dispatch 後漲價也用鎖定值）
    - Step 2 fallback 查當前 `inventory.unit_cost`
    - Step 3 都沒 → None（caller log warning + skip ledger entry，stock + MaterialReturn 仍寫）
  - ✅ Cross-kind return 語意（dispatch NEW → return USED）docstring 補強 + test 涵蓋
  - ✅ 月報 `summary_by_category(CONFIRMED)` 退料後不再偏高（測試驗證：dispatch confirmed +900 + return confirmed -450 = +450）
  - ✅ 新增 17 個 test（`test_add_return_ledger_offset.py`）：happy path 3 + 月報視角 3 + wo hook 互動 1 + fallback 3 + multi 2 + atomic 1 + cross-kind 1 + mid-state 1 + cross-cutting 2
  - ✅ Backend `python -m pytest modules/{workflow,cost,reporting}/tests/ tests/e2e/` → 551 passed (+17 new) + 1 xfailed + 3 pre-existing numpy drift — **zero regression**
  - ✅ Code-reviewer subagent 找 4 must-fix + 4 should-fix + 3 nice-to-have，**採納 10/11**（剩 1 nice-to-have lazy import 重構為 scope creep 不採納）：
    - MF#1 拿掉 `_ = CostLedgerEntryORM` over-import hack
    - MF#2 加 docstring 警示「超量退料」會計邊界 + 開 follow-up WMOM-20260519-01
    - MF#3 ISSUES.md / STATUS.yaml 同 commit 更新
    - MF#4 fallback test 加 assert 確認不產生 warning（caplog dead param 修正）
    - SF#1 cross-kind return 語意 docstring + 新 test
    - SF#2 REPAIRING 退料路徑同 USED 邏輯，cross-kind test 已涵蓋
    - SF#3 caplog 指定 logger name
    - SF#4 work-log §2.3 mid-state 描述修正 + 新 test
    - N#1 inventory fallback 月報視角新 test
    - N#3 work-log TODO 全勾
- **Files changed**:
  - `M modules/workflow/repository/material_request_repository.py` — `add_return` + `_lookup_offset_unit_cost`
  - `+ modules/workflow/tests/test_add_return_ledger_offset.py` — 19 tests, 600+ lines
  - `+ work-logs/2026-05/2026-05-19-f1-add-return-ledger-offset.md`
- **Reference**: code review subagent 報告 Should-fix #2
- **Blocks**: -
- **Spawns**: WMOM-20260519-01（超量退料 domain guard 評估）

---

### WMOM-20260519-01 — `add_return` 超量退料 domain guard 評估（F1 follow-up）

- **Status**: done（2026-06-08 完成；branch `claude/issue-followups-2026-06-08`）
- **Completion summary**:
  - ✅ `_assert_return_within_physical_ceiling`（採 PR #41 review-後 semantic）：`physical_ceiling = actual_qty if set else estimated_qty`，聚合 by (request_id, item_id) 跨 stock_kind；`max_returnable = Σ ceiling − 已退`，超量 → `MaterialRequestRuleViolation`（router 對映 422）
  - ✅ add_return MR row `with_for_update` 序列化並發退料；三寫前先擋（atomic rollback）
  - ✅ tests：`test_add_return_over_return_guard.py` 7（estimated/cumulative/received-actual 降上限/not-in-MR/atomic + 2 happy）；修 1 個編碼 F1-bug 的舊測試（estimated 1→2）
  - ✅ 全 backend 721 passed / 1 xfailed 零 regression
- **Reference**: [`work-logs/2026-06/2026-06-08-followups.md`](work-logs/2026-06/2026-06-08-followups.md)
- **Milestone**: M4 後續
- **Priority**: medium-low（影響月報極端場景；正常 lifecycle 不觸發）
- **Estimate**: 0.5-1 工作天
- **Source**: 2026-05-19 WMOM-20260509-F1 code review Must-fix #2
- **Description**:
  WMOM-20260509-F1 完成「add_return 寫 ledger offset entry」後，發現一個會計邊界：
  - dispatch estimated 2 件 @ 300 = 600 estimated entry
  - wo finish 填 actual=1 → confirm 翻 dispatch entry 為 confirmed 300
  - **若退料 2 件**（合法呼叫，但業務上不該；qty ≤ stock 可派出量，stock 加回未 guard）→ return entry -600 confirmed
  - confirmed 視角 = 300 + (-600) = **-300**（負值材料成本，月報異常）

  F1 scope 不加 guard，docstring 標註「caller 責任」。本 follow-up issue 評估：
  1. 是否要在 domain 層加 guard：`qty <= (estimated_qty or dispatched_qty - already_returned_qty - actual_consumed)`
  2. 或在 router 層擋
  3. 或保留現狀 + 在 UI 層擋（field engineer 介面禁止超量輸入）
  4. 是否要查 wo finish hook 後 actual_qty 才能驗證「actual_consumed」

  決策後實作 + 加 negative path test。

- **決策（2026-06-08，PR triage salvage）**：採 **PR #41**（branch `claude/nice-brown-KxhlK`）的 review-後 semantic，**不**採 #40 的 `dispatched−consumed` 版。#40/#41 兩條 stale PR 已關（帶 2-3 週前 stale 追蹤檔、與 main 79-commit 落差會衝突），邏輯收進本 issue 之後在最新 main 上**重做乾淨分支**：
  - guard 公式：`physical_ceiling per-line = (actual_qty if set else estimated_qty)`；`max_returnable = Σ physical_ceiling − already_returned`
  - 聚合 by `(request_id, item_id)`，跨 stock_kind / return_to_kind 支援 cross-kind return（dispatch NEW → return USED）
  - 實作位置：`add_return` 內先對 MR row `SELECT FOR UPDATE`（序列化）→ `_assert_return_within_physical_ceiling` static helper guard → 失敗回 422 繁中錯誤，stock/return/ledger 三邊 atomic rollback
  - tests：11 negative+happy（單次/累進/已簽收/未在MR/DRAFT/cross-kind/multi-line/atomic 累計不變）+ 修 2 個編碼 F1-bug 的舊 test
  - 衍生 follow-up **WMOM-20260519-02**（`_guard_receive` 加 `actual_qty ≤ estimated_qty` 上限校驗）
  - 來源完整 review 紀錄：已關閉的 PR #41 body（3 MF + 6 SF + 3 NH，採納 9/12）
- **Files候選**：
  - `modules/workflow/repository/material_request_repository.py:add_return`
  - 或 `modules/workflow/domain/inventory.py:MaterialRequest`（新 domain method）
- **Depends on**: WMOM-20260509-F1（done）
- **Blocks**: 月報極端場景 demo（如果客戶 demo 時操作「過度退料」會看到負值）

---

### WMOM-20260509-F2 — `list_items` / `list` 用 `func.count` 而非 Python `len`

- **Status**: done（2026-05-21 完成；F2-F5 cleanup batch；branch `claude/blissful-turing-nR5qR`）
- **Milestone**: M4 後續
- **Priority**: low（資料量 < 1000 不影響）
- **Estimate**: 0.5 小時
- **Source**: 2026-05-09 code review Should-fix #1
- **Description**:
  `inventory_repository.list_items` 與 `material_request_repository.list` 用
  `total = len(sess.execute(count_stmt).scalars().all())` 把所有 id 撈回 Python 才算 `len`。改為 SQL-side count：
  ```python
  from sqlalchemy import func, select
  count_stmt = select(func.count()).select_from(base.subquery())
  total = sess.execute(count_stmt).scalar_one()
  ```
- **Files**（已改）：
  - `modules/workflow/repository/inventory_repository.py`（list_items）
  - `modules/workflow/repository/material_request_repository.py`（list）

---

### WMOM-20260509-F3 — `list_warehouses` 加 repo method（移出 router raw SQL）

- **Status**: done（2026-05-21 完成；F2-F5 cleanup batch）
- **Milestone**: M4 後續
- **Priority**: low（cosmetic）
- **Estimate**: 0.5 小時
- **Source**: 2026-05-09 code review Should-fix #4
- **Description**:
  `inventory_router.list_warehouses` 直接用 `repo._sessionmaker()` query ORM，violates repository 封裝。已在 `InventoryRepository` 加 `list_warehouses(farm_id) -> list[Warehouse]`；router 改用該 method（兩行收尾）。

---

### WMOM-20260509-F4 — `_FARM_REGISTRY` lazy singleton 抽 shared

- **Status**: done（2026-05-21 完成；F2-F5 cleanup batch）
- **Milestone**: M4 後續
- **Priority**: low（cosmetic refactor）
- **Estimate**: 1 小時
- **Source**: 2026-05-09 code review Should-fix #5
- **Description**:
  4 個 routers 各自重複 `_FARM_REGISTRY` lazy singleton + `_resolve_farm_db_path`：
  - `inventory_router.py`
  - `material_request_router.py`
  - `approval_router.py`
  - `cost_ledger_router.py`
  抽成 `shared/farm_registry_provider.py` 一個共用 singleton（lazy import + cached + threading.Lock）。
- **Follow-up note**：實作過程中發現 `work_order_router.py` 與 `reporting/routers/reporting_router.py` 也有相似 pattern（不同 helper 名 `_get_default_farm_registry` / 同名 `_resolve_farm_db_path`）。本 issue scope 只列 4，未動那兩個；後續若再次 review 可一併收進來。

---

### WMOM-20260509-F5 — `InventoryAdjustmentLog.actor_id` 改 Optional

- **Status**: done（2026-05-21 完成；F2-F5 cleanup batch）
- **Milestone**: M4 後續
- **Priority**: low
- **Estimate**: 15 分鐘
- **Source**: 2026-05-09 code review Nice-to-have #1
- **Description**:
  原 `actor_id: UUID` 必填。系統自動 adjust（hook / scheduler）被迫塞 fake UUID。已改 Optional：
  - `InventoryAdjustmentLog.actor_id: UUID | None = None`（domain dataclass）
  - `InventoryAdjustmentLogORM.actor_id` 改 nullable
  - `AdjustInventoryRequest.actor_id` + `AdjustmentLogResponse.actor_id` 改 `Optional[UUID]`
  - `InventoryRepository.adjust()` 簽名 + `_log_to_domain` 加 None 分支
  - SQLite 自動生效；PostgreSQL ALTER 留 M6 部署（F6 PG issue）。

---

### WMOM-20260509-F6 — PostgreSQL row-lock integration test

- **Status**: deferred（2026-10-21 DEC-20261021-01：真實現場部署暫緩；原狀態 open 🟡 需劉老師決策，範圍已於 2026-09-23 重新調查並更正，見下方）
- **Milestone**: M6（生產部署前）
- **Priority**: medium
- **Estimate**: ~~0.5 工作天~~ → **更正：多天，且前提是先拍板架構決策**（見下方調查結果）
- **Source**: 2026-05-09 code review Nice-to-have #2
- **Description**:
  目前並發 dispatch SQLite test 只能驗 SQLite WAL 序列化行為，**無法驗 PostgreSQL `SELECT FOR UPDATE` 真實 row-lock 語意**。M6 客戶部署前如選 PostgreSQL backend，需補：
  - 起 docker postgres 跑 integration test
  - 兩 client 同時 dispatch 同 item，驗第二個被 block 直到第一個 commit/rollback
  - test 在 CI（GitHub Actions）上跑
- **2026-09-23 範圍重新調查**（本 sandbox 這次 docker daemon 可用，藉機重新評估這個先前多個
  session 都因「卡 docker daemon」擱置的候選，結果判定不接、僅更正紀錄）：
  - **已具備、零額外工作**：`inventory_repository.py::apply_stock_delta_in_session()`、
    `material_request_repository.py::dispatch_request()`/`add_return`、
    `signoff_repository.py` 皆已用 SQLAlchemy `.with_for_update()`／`with_for_update=True` 的
    dialect-agnostic ORM API，對 Postgres engine 會直接發出真正的 `SELECT ... FOR UPDATE`，
    lock 邏輯本身不用改。
  - **完全不存在、需要新建**：`work_order_repository.py::_get_engine()` 寫死
    `create_engine(f"sqlite:///{abs_path}")`；`_begin_immediate()`（SQLite `BEGIN IMMEDIATE`
    event listener）與 `_set_sqlite_pragmas()`（WAL/busy_timeout PRAGMA）皆 SQLite 專屬語法，
    對 Postgres 需要整套 dialect 分支；`requirements.txt`/`requirements-dev.txt` 完全沒有
    `psycopg2`/`psycopg`/`asyncpg`；`docker-compose.yml` 沒有 postgres service 可重用；
    `_migrate_completion_columns()` 用 SQLite 專屬 `PRAGMA table_info`，repo 內無 Alembic 或
    任何跨 dialect migration 工具。
  - `docs/product/decision_log.md` 全文 grep `postgres`（不分大小寫）**零命中**——M6 是否真的
    選 PostgreSQL backend 目前完全是「若選」的假設語氣，並非已拍板方向。
  - **結論**：本 issue 的真實範圍是「(a) 先決定 M6 客戶部署要不要上 PostgreSQL（CLAUDE.md
    §6.3 等級的架構決策）→ (b) 打通一條全新的 dialect-branch 連線層（engine 建構、
    transaction-begin 機制、migration 策略、新依賴）→ (c) 才輪到補這支 integration test」，
    不符合「單 session 可完工、無設計歧義」的 autonomous 挑題準則，本次**不接**，改標
    🟡 需劉老師決策 + 更正估時，避免未來 session 誤判成 0.5 天小題重工調查。
  - **Reference**: work-logs/2026-09/2026-09-23-footprint-cpu-torch-pin.md（同一 session，
    F6 調查記在「Claim」段落）
  - **2026-09-28 重驗（`WMOM-20260928-04`，第二十個 autonomous session）**：重新確認本
    sandbox docker daemon 需手動啟動（非硬限制，見 `WMOM-20260928-04` completion
    summary），但本 issue 的阻塞點原本就不是 docker 可用性，是上方「架構決策未拍板 +
    需全新 dialect 連線層」——docker 可用不改變此結論，維持 🟡 不接，避免未來 session
    誤以為「docker 現在能用了所以可以接」。

---

### WMOM-20260522-01 — F4 follow-up：`work_order_router` + `reporting_router` 也改用 shared FARM_REGISTRY

- **Status**: done（2026-05-22 完成；branch `claude/issue-WMOM-20260522-01-2026-05-22`）
- **Milestone**: M4 後續（F4 收尾）
- **Priority**: low（cosmetic refactor，純結構整理）
- **Estimate**: 0.5-1 小時 → **實際 ~1 小時**
- **Owner**: Claude（session 2026-05-22 autonomous daily worker）
- **Source**: WMOM-20260509-F4 follow-up note（2026-05-21 cleanup batch 實作時發現）
- **Completion summary**:
  - ✅ `work_order_router.py`：刪 `_FARM_REGISTRY` global + `_get_default_farm_registry()` 函式；
    `_default_repository_factory` 收成一行 `get_repository(resolve_farm_db_path(farm_id))`；
    `_resolve_db_path_for_finish_hook` 用 try/except HTTPException 包 shared 呼叫 — finish hook
    失敗（registry 不可用 / farm 不存在）安靜返回 None 不阻擋工單收尾；
    `set_repository_factory(None)` 改呼叫 `reset_farm_registry()`
  - ✅ `reporting_router.py`：刪 `_FARM_REGISTRY` global + `_resolve_farm_db_path()` 函式；
    `_get_ledger_repo` / `_get_wo_repo` 直接呼叫 shared；`set_ledger_factory(None)` /
    `set_work_order_factory(None)` 各自呼叫 `reset_farm_registry()`（與 4 個 F4 routers 對齊）；
    `set_availability_provider` **不** reset（與 farm 解析無關，已加 regression test 守住）
  - ✅ 10 個新 regression test（5 work_order + 5 reporting）：
    - setter None → shared singleton 被清
    - router 不再有 local `_FARM_REGISTRY` global（防止後續再加回 local cache）
    - finish hook 在 shared raise HTTPException(500) / 404 時安靜返回 None
    - finish hook override 仍優先於 shared lookup
    - reporting `set_availability_provider` 不動 shared registry
    - reporting `_get_ledger_repo` / `_get_wo_repo` 在 factory=None 真的走 shared 路徑（N1）
  - ✅ Backend baseline zero regression：715 passed + 1 xfailed + 3 pre-existing numpy drift（與 main 一致）；
    2 deselected = 環境 flaky concurrency dispatch tests（main baseline 也偶爾 fail，與本 PR 無關）
  - ✅ Code review 1 must + 2 should + 1 nice：採納 must（`__builtins__` patch 改 monkeypatch shared
    function）+ should-2（teardown 不重複 reset）+ nice-1（加 N1 test 驗 production code path）；
    should-1（HTTPException coupling 全 6 router 統一，shared 改 exception 需擴大 scope 到 F4 batch
    — 本 PR 不擴大）
- **Reference**:
  - [`work-logs/2026-05/2026-05-22-f4-followup-work-order-reporting.md`](work-logs/2026-05/2026-05-22-f4-followup-work-order-reporting.md)
  - WMOM-20260509-F4 follow-up note

---

## 物理模型強化（M3 並行 / 從 digiWT 階段延續未完工）

> 來源：`docs/physics_model_status.md` 「Still missing」段 + `examples/data_quality_report.txt` 3 項 fail + `docs/legacy/digiwt_TODO.md` 仍 open 項。
> 商業 demo 風險（P0）優先；學術深度（P2）可拖到 M5 之後。
> 開工順序建議：**-23（測試骨架）→ -24（data quality 修正）→ -25（前端可視化）→ 看 M3 frontend 進度再決定 -26/-27/-28**。

---

### WMOM-20260505-23 — Physics 自我驗證框架（self-validation framework）

- **Status**: done（Layer 1-7 全 2026-05-06 完成）
- **Milestone**: M3 並行（infrastructure，不卡 workflow）
- **Priority**: critical（**P0 — 物理正確性的根基；劉老師 2026-05-05 review 強調「不能只是說有採用，要知道結果是否準確」**）
- **Estimate**: 4-6 工作天 → **實際 1 天連跑完 7 layer**
- **Progress log**:
  - 2026-05-06：Layer 1（Conservation Laws）完成 — 36 tests pass（Betz / 能量 / 動量 / 角動量 / 熱平衡 / 質量守恆 + sentinel）；負向測試確認可 catch（將 `TurbineSpec.cp_max` 0.45→0.70 觸發 fail，回報 V=4.0 m/s 時 Cp=0.6270 > 0.5926）；`tests/physics/` 骨架（conftest.py + reports/README）就位
  - 2026-05-06：Layer 2（Literature/Standard Benchmarks）完成 — 35 tests pass（IEC 61400-1 Kaimal / Bastankhah-Niayifar wake / Glauert NTF / Tedric Harris BPFO/BPFI / ISO 10816-3 Class III / Walther viscosity decay / ISA air density）；負向測試 `_brg_n_elements` 23→30 → BPFO test 4 cases FAIL（rel_err 30%）。Layer 1+2 合計 71 tests pass in 1.45 s
  - 2026-05-06：Layer 3（Operating Envelope）完成 — 18 tests pass（cut-in/cut-out 行為、emergency stop 5s 衰減 50%、pitch rate ≤10°/s、yaw rate ≤0.5°/s、rotor overspeed software 保護、direct-drive + geared slip < 5%）。
  - 2026-05-06：Layer 4（Cross-module Consistency）完成 — 9 tests pass（Region 2 cubic R²>0.95 實測 0.99、stator-power lag-correlation 峰值在 240-600 s、inter-turbine spread > 0 且 < 50%、Region 3 power CV 結構性 bound、stability coupling 方向正確）。設計避開 calibration value（spread/CV）由 WMOM-24 收緊。
  - 2026-05-06：Layer 5（Fault Injection Signatures）完成 — 23 tests pass（11 個 fault scenarios 各驗 1-2 個 SCADA tag delta + healthy baseline ISO Zone A/B + power 偏離 lookup < 30%）。Layer 1-5 合計 121 tests pass。
  - 2026-05-06：Layer 6（Health Check CLI）完成 — `tools/physics_health_check.py` 一鍵體檢 entry，subprocess 跑 Layer 1-5 + 短模擬 5 turbines × 30 min（含 1 fault）+ 4 大健康分級 + markdown/JSON/figures 產出。Exit code 0/1 適合 CI。
  - 2026-05-06：code-reviewer subagent 對 Layer 1-6 做 review，找出 3 blockers + 6 suggestions；3 blockers + 3 suggestions 已修（B-1 Kaimal stable/unstable 重疊條件、B-2 settle_steps 不一致、B-3 mean_dict 缺 key 問題）。fix 後 121 tests 仍全 pass。
  - 2026-05-06：Layer 7（Test Report Persistence）完成 — `tests/physics/conftest.py` 加 pytest_sessionfinish hook，自動寫入 `reports/{YYYY}/{MM}/{ts}-pytest.{md,json}` 含 YAML metadata + baseline_drift 比對。`_baseline/pytest_baseline.{md,json}` 已建立。
  - **整體驗收**：121 pytest tests pass in ~25 s，health check CLI 4/4 PASS，Layer 1-7 全部 closed。
- **Source**:
  - 劉老師 2026-05-05 review：物理模型要有自我測試機制，要能驗證結果準確性
  - `docs/legacy/digiwt_TODO.md` Testing 段（issue #52 升級版）
- **Description**:
  既有物理模組 14 個 + 26 條進階修正（#61~#127），但只有 `examples/data_quality_analysis.py` 一個半自動 21 項 check。**痛點**：
  1. **不驗證物理定律 / 文獻 benchmark** — Betz 限、IEC 61400-1 Kaimal、ISO 10816、Bastankhah wake 文獻值都沒比對
  2. **不驗證故障注入 sanity** — `bearing_wear` 注入後 HF band 該升、`gearbox_overheat` 注入後 oil_temp 該升 — 沒人自動驗
  3. **不驗證跨模組一致性** — rotor power × η_drivetrain × η_converter ≈ P_elec 沒驗
  4. 改 physics 只能「憑感覺」 — 改完跑一次看儀表板，遺漏邊角 case 沒人發現
  
  **「regression test（鎖住現況）」與「validation（驗證物理正確）」是兩件事**，本 issue 兩者都要做，但**重點是後者**。

- **Deliverable**（6 層 validator，每層獨立 commit）：
  
  **Layer 1 — Conservation Laws / Physical Bounds（守恆律 + 物理上限）**
  - `tests/physics/test_invariants.py`
  - Betz 限：所有 (V, λ, β) 條件下 Cp ≤ 0.593
  - 能量守恆：P_aero × η_drivetrain × η_converter ≈ P_elec（容差 ±5%）
  - 動量平衡：thrust × V_∞ × A 與 aero power 透過動量定理對得上
  - 角動量：rotor_speed × gearbox_ratio ≈ generator_speed（含 slip 容差）
  - 熱平衡：input heat - removed heat = thermal mass × dT（熱慣性容差）
  - 質量守恆（冷卻液）：level decay 與 leak rate 對得上
  
  **Layer 2 — Literature / Standard Benchmarks（文獻 / 標準 benchmark）**
  - `tests/physics/test_benchmarks.py`
  - **IEC 61400-1 Kaimal**：σ_v / V_mean ≈ TI（強風下測）
  - **Bastankhah wake**：Ct=0.82, TI=8%, x=5D → deficit 落 25-35%（Niayifar & Porté-Agel 2016）
  - **Glauert NTF**：Region 2 a≈0.33 → V_raw/V_∞ ≈ 0.84（IEC 61400-12-1 Annex D）
  - **BPFO/BPFI**：n=23, d/D=0.18, α=10° → 計算值對應 Tedric Harris formula
  - **ISO 10816-3 Class III**：vibration RMS zone boundaries（A < 2.3, B 2.3-4.5, C 4.5-7.1, D > 7.1 mm/s）
  - **Walther viscosity**：cold-start 後 ~10 min decay 達 ~63% 穩態值
  - **Air density (ISA 15°C, dry)**：1.2250 kg/m³ ± 0.5%（WMOM #101）
  
  **Layer 3 — Operating Envelope（操作邊界）**
  - `tests/physics/test_envelope.py`
  - cut-in 以下 → power < 1 kW、rotor 漸停
  - cut-out 以上 → 30 s 內 power 歸零、進 stop 狀態
  - emergency stop → rotor speed 5 s 內降 50%、tower load 1.8× 衝擊出現
  - pitch rate ≤ 10 °/s（actuator 物理上限）
  - yaw rate ≤ 0.5 °/s
  - rotor overspeed margin：≤ rated × 1.2
  - generator slip：< 5%
  
  **Layer 4 — Cross-module Consistency（跨模組一致性）**
  - `tests/physics/test_consistency.py`
  - 風機個體 power spread 落 [10%, 25%]（與 -24 目標一致）
  - Region 3 power CV 落 [3%, 8%]
  - Region 2 power 對 wind 之 cubic fit R² > 0.95
  - Stator temp 與 power 之 lagged correlation：r > 0.5 但 lag > 60 s
  - 同一 grid event 下，不同 turbine 因 derate sensitivity 不同 → spread 在 [5%, 20%]
  - Atmospheric stability s × shear α 五重耦合：相關係數方向正確（#99/#109/#111/#113/#115）
  
  **Layer 5 — Fault Injection Signature（故障注入 sanity）**
  - `tests/physics/test_fault_signature.py`
  - 對 11 個 fault scenario 各跑短 sim，驗證 SCADA tag 該動的有動：
    - `bearing_wear` → HF band 升 ≥30%、crest factor ≥5
    - `gearbox_overheat` → oil_temp 升 ≥10°C、GMF sideband ratio 升
    - `pitch_imbalance` → 1P band 升、tower SS moment 升
    - `blade_icing` → 1P + 3P 都升、power 跌
    - `generator_overspeed` → HF band 升 + stator temp 升
    - `converter_cooling_fault` → power 跌 + cabin temp 升 + cooling level 降
    - `yaw_misalignment` → 3P band 升 + power 跌（cos³γ）
    - `stator_winding_degradation` → HF 升（電氣噪訊）
    - `hydraulic_leak` → broadband 升 + brake pressure 異常
    - `gearbox_oil_leak` → oil_level 降 + viscosity 異常
    - `grid_protection_trip`（如 -27 完成）→ relay status flip + emergency stop
  - 健康基線（無故障）：crest factor < 5, kurtosis < 4, RMS 落 ISO zone A/B
  
  **Layer 6 — Physics Health Check CLI（一鍵體檢報告）**
  - `tools/physics_health_check.py`：CLI 工具
    - 跑完 Layer 1-5 全 validator
    - 跑一次 30-min short sim 5 turbines（含 1 個 fault injection）
    - 產出 markdown 報告 + JSON + matplotlib 關鍵圖（Cp 曲面、wake deficit、ISO 10816 zones、fault signature）
    - exit code：失敗 → 1，全 pass → 0（適合 CI）
    - argparse `--save-report` (default on) / `--baseline-diff` / `--update-baseline`
  - 整進 [docs/routines/daily-workflow.md](docs/routines/daily-workflow.md)：每次改 physics 模組後 + 大版本發布前必跑
  - 寫入 README：`python tools/physics_health_check.py` 是「物理體檢」單一入口
  
  **Layer 7 — Test Report Persistence（測試紀錄保存機制）⭐ 劉老師 2026-05-05 要求**
  
  每次測試自動留下可追蹤的紀錄文件，避免「跑過就忘了」、無從查歷史軌跡。
  
  資料夾結構（**新增於 `tests/physics/reports/`**）：
  ```
  tests/physics/reports/
  ├── _baseline/                          ← 最新 baseline（人手動 review 後 commit）
  │   ├── pytest_baseline.md              ← 6 layer 全 pass 的 baseline 數值
  │   ├── pytest_baseline.json            ← machine-readable，diff 用
  │   └── health_baseline.md
  ├── 2026/05/                            ← 按月歸檔
  │   ├── 2026-05-05-1430-pytest.md       ← pytest 自動產
  │   ├── 2026-05-05-1430-pytest.json
  │   ├── 2026-05-06-0915-pytest.md
  │   └── 2026-05-06-1000-health/         ← health check CLI 產
  │       ├── report.md
  │       ├── report.json
  │       ├── baseline_diff.md
  │       └── figures/
  │           ├── cp_surface.png
  │           ├── wake_deficit.png
  │           ├── iso10816_zones.png
  │           └── fault_signatures.png
  └── README.md                           ← 怎麼讀報告 / 怎麼回滾 baseline / retention 規則
  ```
  
  每份紀錄頂端必含 YAML metadata：
  ```yaml
  ---
  timestamp: 2026-05-05T14:30:12+08:00
  git_commit: abc1234
  git_branch: claude/issue-20260505-23-2026-05-05
  git_dirty: false                        # working tree 是否有未 commit 變動
  python_version: 3.12.5
  test_type: pytest | health_check
  duration_sec: 42.3
  total_pass: 87
  total_fail: 0
  total_warn: 2
  baseline_compared: _baseline/pytest_baseline.json
  baseline_drift: see baseline_diff section below
  ---
  ```
  
  機制：
  - `tests/physics/conftest.py`：`pytest_sessionfinish` hook 自動產 `pytest-{ts}.md` + `.json`
  - `tools/physics_health_check.py`：CLI 預設寫入 `health-{ts}/` 子目錄
  - `tools/physics_baseline_update.py`：人手動 review 後 promote 為 baseline（**禁止自動 update**，避免 silent drift）
  - **Git 策略**：報告檔 commit 進 repo（這就是「紀錄」的意義）；`figures/*.png` 視大小決定（超過 1 MB 改 git-lfs 或 ignore）
  - **Retention**：保留近 6 個月每日；超過 6 個月只留每月最後一份；超過 1 年只留每年 release 對應的；baseline 永留
  - **README.md**：寫清楚「為什麼這個資料夾存在 / 怎麼比對兩份報告 / 怎麼決定該不該更新 baseline」
  
- **Acceptance**:
  - `pytest tests/physics/ -q` 100% PASS（7 層共 ~80-120 條 test）
  - 跑時間 < 60 s（不含 Layer 6 CLI 的 short sim）
  - `python tools/physics_health_check.py` 產出可讀的 markdown 體檢報告
  - **負向測試**：故意把 `power_curve.py` 一個常數改錯（例如把 Betz 限改成 0.7），framework 必須 catch 到並 fail
  - 既有 26 條物理修正（#61~#127）每條至少有 1 個 validator 對應
  - **Layer 7 驗收（測試紀錄保存）**：
    - 跑完 `pytest tests/physics/` → `tests/physics/reports/2026/MM/` 自動新增 `*-pytest.md` + `.json`
    - 跑完 `python tools/physics_health_check.py` → 自動新增 `health-{ts}/` 子目錄含 `report.md` + `report.json` + `figures/*.png`
    - 每份報告開頭都有 YAML metadata（timestamp / git_commit / git_branch / git_dirty / python_version / pass-fail counts）
    - `tests/physics/reports/_baseline/` 已 commit baseline，且 `baseline_diff` 段在新報告中能正確顯示「無漂移」或「漂移 X%」
    - `tests/physics/reports/README.md` 解釋資料夾用途 / 比對方法 / baseline update 流程
    - retention policy 至少寫成 docstring（實作可延到下次 cleanup）
  
- **Reference**:
  - 既有 `examples/data_quality_analysis.py`（21 check 已寫，可整合進 Layer 4/5）
  - `docs/physics_model_status.md`（每條 # issue 對應的 validation point 來源）
  - IEC 61400-1, IEC 61400-12-1/2, ISO 10816-3
  - Burton, Sharpe, Jenkins, Bossanyi (2011) *Wind Energy Handbook* 2nd ed.
  - Niayifar & Porté-Agel (2016) — wake deficit benchmark
  
- **Risk / Note**:
  - **不要過度收緊 acceptance** — 物理模型有隨機項（turbulence、AR(1)），驗證要用統計量（mean / std / 相關係數）+ 容差，不要硬 == 比對
  - 跑時間若爆掉 → Layer 5 fault sim 改成「先建 fixture 再跑 assertion」
  - 對應 -24 修正的目標（spread / CV）會在 Layer 4 體現，兩 issue 互相驗證

---

### WMOM-20260505-24 — Data quality 3 項 fail 修正（個體差異 spread + Region 3 CV）

- **Status**: done（2026-09-27 完成，第九個 autonomous session）
- **Milestone**: M3 並行（demo 必修）
- **Priority**: high（P0 — demo 被客戶質疑會傷信任）
- **Owner**: Claude (autonomous worker, session 2026-09-27)
- **Completion summary**:
  重跑官方 `examples/data_quality_analysis.py`（2 小時版，非 issue 建議的 0.17h 短版——
  短版連 20-25 m/s 都湊不到樣本無法驗證）後發現：**原文兩個 CV 太低項目這次完全沒有
  重現**（15-20/20-25 m/s CV 分別是 6.1%/2.3%，早已不低於 1% 門檻，判斷是後續多輪
  physics 強化間接解決，未修改任何 power curve/individuality 參數）；**個體差異 spread
  項目重跑得到 118%**（比原文 36.8% 更嚴重），但深挖後**根本原因跟 individuality 參數
  無關**——`data_quality_analysis.py` §7 直接對「發電中」列取平均功率算 spread，而
  `basic_validation` 測試計畫對 WT001/WT003 注入的故障一旦 severity 超過
  `auto_trip_severity` 便永久 `tripped=True`，`simulator/engine.py` 之後每步都對其呼叫
  `cmd_emergency_stop()`，導致這兩台機組 2 小時內大部分時間卡在 emergency/recovery
  迴圈（WT001 僅 399/7200 步在發電）——「平均功率」被故障期間的低產出嚴重污染，是
  測試方法論問題，不是 individuality 太誇張。修法：新增純函式
  `compute_healthy_individuality_spread()`，排除本次測試計畫中「曾經」（整台，不只
  當下）被標記故障的機組，只在真正健康機組間比較——spread 落到 **~13-15% 區間**
  （每次重跑數字略有浮動，見下方非決定性發現；最終 commit 的報告是 14.8%），遠低於
  30% 門檻，完全沒有改動任何物理模型參數即通過。**附帶修正**：重新產生報告過程中
  發現 §4（載荷/Fatigue）整節悄悄變空——引用的 `WFAT_TwrBsMy` 等 4 個 tag 在目前
  schema 已改名為 `WLOD_TwrFaMom` 等（`if tag in df.columns` guard 靜默跳過，無
  警訊），一併改名復原 §4/§5/§6/§8 對應檢查。`code-reviewer` subagent review：
  0 must-fix，5 should-fix 全數採納（NaN 平均功率的健康機組需一併 `dropna()` 排除，
  否則跟故障機組一樣是污染樣本；報告文字補印健康/已排除機組 ID 清單以利追溯；回傳型別
  由裸 `dict` 改 `@dataclass HealthyIndividualitySpread`；work-log 數字與最終報告
  不一致已更正；STATUS.yaml/TODO.md 已於 review 前同步完成）+ 3 nice-to-have（排除
  整台而非僅故障列的設計判斷獲確認合理；新增 empty-df 邊界測試；`fetch_scada_data.py`
  同款 stale tag 殘留記錄為新 follow-up，見下方）。should-fix 修復後新增至 6 測，NaN
  排除邏輯額外 mutation-verified（停用 `dropna()` → 新測如預期 fail → 已還原確認）。
  重新產生並 commit `data_quality_report.txt`：**20/20 全數 pass，0 項待改善**（原
  18 pass/3 fail）。刻意不 commit 同批 `simulated_scada_2h.csv`（`timestamp` 欄位含
  `datetime.now()`，每次重跑整份 36000 列 diff 全不同，純噪音，acceptance 未要求
  同步 CSV）。backend 1274→**1280 passed**（+6，零 regression）；frontend 未動
  1477 passed（70 files）不變、tsc 0、build OK。**誠實揭露/未修範圍**：①
  `fault.tripped` 恆真後每步觸發 `cmd_emergency_stop()` 造成機組在
  emergency/recovery 間反覆循環、產電時間暴跌，這本身是否為預期行為（重大故障後應
  完全停止 restart 嘗試 vs 持續嘗試）是行為設計決策，非本 issue 範圍，未展開處理，
  留待劉老師評估是否需要另開 issue。②**新發現（非決定性根因）**：spread 每次重跑
  數字略有浮動（12.5%/13.5%/13.6%/14.8% 皆出現過），追查發現 `simulator/grid_
  model.py`、`simulator/physics/yaw_model.py` 直接呼叫全域未種子化的
  `np.random.normal(...)`（其餘整個 codebase 一律用每台機組各自種子化的
  `self._rng`），導致 grid frequency/voltage/brake_pressure 噪聲每次進程啟動結果不同
  ——結論不變（皆穩定 <30%）但報告數字technically 不是 byte-for-byte 可重現，已登記
  **WMOM-20260927-01** 追蹤（非本 issue 範圍，未修）。③`fetch_scada_data.py`
  219/305 行仍引用已死的 `WFAT_TwrBsMy`/`WFAT_BldRtMy`（該腳本走 live server API，
  非 `generate_data()` 路徑，不影響本次修復，但同一根因〔tag 改名沒有全庫同步〕的
  另一處殘留），已登記 **WMOM-20260927-02** 追蹤（非本 issue 範圍，未修）。**上層
  摘要表提醒**：`WMOM-20260505-23~28` 群組被籠統標成「學術深度非商業 must-have」，
  但 -24 本文明寫 P0/demo 信任——之後評估這批 issue 建議逐一看本文 Priority 欄位，
  不要只看群組標籤。詳見
  `work-logs/2026-09/2026-09-27-individuality-spread-metric-fix.md`。
- **Source**: `examples/data_quality_report.txt` 「待改善列表」3 項
- **Reference**:
  - `modules/monitoring/examples/data_quality_report.txt`
  - `modules/monitoring/examples/_post_migration_quick_validate.py`
  - issue #61（Cp 模型升級 commit 應該已部分緩解，但 Region 3 仍偏平）

---

### WMOM-20260927-01 — 全域未種子化 RNG 造成模擬結果非決定性（`grid_model.py`/`yaw_model.py`）

- **Status**: done
- **Milestone**: 工程基礎設施 / 技術債
- **Priority**: low（不影響正確性，只影響「同一組種子重跑應得到 byte-identical 結果」這個
  可重現性保證；目前所有數值仍在合理物理範圍內，只是每次重跑的精確數字會微幅浮動）
- **Estimate**: 15-30 分鐘
- **Source**: WMOM-20260505-24 修復過程中發現（`data_quality_analysis.py` §7 spread 每次
  重跑得到略有不同的數字：12.5%/13.5%/13.6%/14.8% 皆出現過，結論不變但數字不穩定）
- **Description**:
  `simulator/grid_model.py`（grid frequency/voltage 噪聲）與
  `simulator/physics/yaw_model.py`（`brake_pressure` 噪聲）直接呼叫全域未種子化的
  `np.random.normal(...)`，跟其餘整個 codebase（`turbine_physics.py` 等）一律用
  `np.random.RandomState(seed)` 建立每台機組各自種子化的 `self._rng` 不一致——這兩處會
  受 Python 進程啟動時的全域 numpy RNG 狀態影響，導致同樣的 `WindFarmSimulator(seed=i)`
  重跑兩次得到不同的精確數值（不同的 wind/fault 排程仍是同一套，只有 grid 噪聲/煞車壓力
  噪聲不同）。
- **Deliverable**:
  - `grid_model.py`/`yaw_model.py` 改用建構子傳入的 `seed` 建立 `self._rng =
    np.random.RandomState(seed)`，比照 `turbine_physics.py`/`VibrationModel` 既有慣例
  - 確認 `WindFarmSimulator`/`TurbinePhysicsModel` 建構時有把對應 seed 傳遞過去
- **Acceptance**:
  - 同一組 seed 的兩個獨立 `WindFarmSimulator` 實例，對同一序列 `_run_one_step()`
    產生的 readings 逐欄逐列數值相同（byte-identical 或至少浮點誤差在 1e-9 內）
    ~~原文寫「`generate_data(...)`」，該方法在 `WindFarmSimulator` 不存在（code
    review nice-to-have 發現，已修正為實際存在的 `_run_one_step()`）~~
  - 既有 18/21（現 20/20）物理一致性 check 不受影響
- **Completion summary（2026-09-27，第十個 autonomous session）**：根因確認只有
  `grid_model.py`（`get_frequency`/`get_voltage` 共 6 處）與 `physics/yaw_model.py`
  （`_output()` 1 處）直接呼叫全域 `np.random.normal`，跟其餘全部種子化的模型不一致，
  與 issue 描述完全吻合。修法：兩者建構子新增 `seed` 參數 + `self._rng =
  np.random.RandomState(seed)`；`turbine_physics.py` 把既有 per-turbine `_seed`
  一併傳給 `YawModel(seed=_seed)`（沿用 `VibrationModel(seed=_seed)` 同款慣例）；
  `engine.py` 把 farm-level 共用的 `GridEnvironmentModel` 建構改為帶固定 seed。新增
  `test_rng_seeding_determinism.py`（5 測，含 farm-level 整合測試：兩個獨立
  `WindFarmSimulator` 對同一序列 `_run_one_step()` 逐欄逐列比對），皆
  mutation-verified（暫時改回 `np.random.normal` → 3 個 determinism 測試如預期
  fail、2 個 different-seed-diverges 測試維持 pass → 已還原）。**誠實揭露/範圍外
  發現**：寫測試時發現 `GridEnvironmentModel` 的 `recovery` grid profile 分支用
  `datetime.now()`（真實牆鐘時間）算 `elapsed`，是與 RNG 種子化完全獨立的另一種
  非決定性來源——測試刻意排除該分支，未修（可能是刻意設計，模擬「距真實 grid
  event 已過多少時間」，非本 issue 範圍）。**code-reviewer subagent
  review：Approve，0 must-fix，1 should-fix 已採納**（原本選的 farm-level 共用
  seed=7 落在逐風機 seed 範圍 1..14 內、與某風機撞號，雖不影響功能〔不同類別各自
  獨立 `RandomState` 不會真的產生相關輸出〕但違反「刻意避開風機 index 範圍」的
  設計意圖——改用具名常數 `WindFarmSimulator._GRID_MODEL_SEED = 1042` 並加註解
  說明必須落在風機 seed 範圍外的不變量）+ 2 nice-to-have（① issue 原文 acceptance
  誤引用不存在的 `generate_data(...)` 方法，已更正為實際使用的 `_run_one_step()`；
  ② `modules/monitoring/subsystems.py` 219/234 行〔legacy `WindTurbine`/
  `main.py` 路徑，非本 issue 針對的 `simulator/engine.py`/`TurbinePhysicsModel`〕
  仍有同類未種子化 `np.random.normal`，確認是完全獨立的 code path、非本 issue
  範圍，登記 **WMOM-20260927-03** 追蹤，未修）。backend
  1280→**1285 passed**（+5，零 regression）；frontend 未動，1477 passed
  （70 files）/tsc 0/build OK 不變。詳見
  `work-logs/2026-09/2026-09-27-rng-seeding-determinism.md`。

---

### WMOM-20260927-02 — `fetch_scada_data.py` 殘留已死的 `WFAT_*` tag 引用

- **Status**: done
- **Milestone**: 工程基礎設施 / 技術債
- **Priority**: low（該腳本走 live server API，非 `generate_data()` 路徑，不影響任何
  demo/測試流程，純粹是死碼）
- **Estimate**: 10 分鐘
- **Source**: WMOM-20260505-24 code review（code-reviewer subagent nice-to-have）
- **Description**:
  `modules/monitoring/examples/fetch_scada_data.py` 第 219、305 行仍引用
  `WFAT_TwrBsMy`/`WFAT_BldRtMy`——這兩個 tag 在目前 schema 已改名為
  `WLOD_TwrFaMom`/`WLOD_BldFlapMom`（見 WMOM-20260505-24 對 `data_quality_analysis.py`
  的同款修正）。跟 -24 是同一根因（tag 改名沒有全庫同步），只是這個檔案不在 -24
  的驗收範圍內（-24 只驗 `data_quality_analysis.py`/`generate_data()` 路徑）。
- **Deliverable**:
  - 把 `fetch_scada_data.py` 219/305 行的 `WFAT_TwrBsMy`/`WFAT_BldRtMy` 改成對應的
    `WLOD_TwrFaMom`/`WLOD_BldFlapMom`
- **Acceptance**:
  - 該腳本對 live server 實際回傳的 SCADA JSON 執行時，兩個 tag 能正確取到值
    （不再是 `if tag in df.columns` 靜默跳過）
- **Completion summary（2026-09-27，第十二個 autonomous session）**：先確認新舊 tag
  對應關係——`scada_registry.py`/`turbine_physics.py` 目前只實際產生 `WLOD_TwrFaMom`/
  `WLOD_BldFlapMom`（`turbine_physics.py:1382` 註解明講 `WFAT_TwrBs`/`WFAT_BldRt`
  是「legacy WFAT support if needed」，非現行 schema 產生的 tag），且
  `data_broker.py`/`models.py` 把兩者當成不同語意欄位（`WFAT_*` → `twrBsMy`/
  `bldRtMy`；`WLOD_*` → `towerFaMoment`/`bladeFlapMoment`）——但 WMOM-20260505-24
  的 completion summary 已確認同一份 `data_quality_analysis.py` §4 修正就是這組對應，
  沿用同一結論。219 行 f-string 印出的 `TwrMy=` 欄位、305 行 `numeric_cols` 清單皆已
  改成 `WLOD_TwrFaMom`/`WLOD_BldFlapMom`。**誠實揭露：本次修改無自動化測試保護**——
  `fetch_scada_data.py` 是獨立範例腳本（連 live/scenario server 走 REST/WebSocket），
  未被任何 pytest 匯入（`grep -rl fetch_scada_data --include=*.py` 除自身外零命中），
  acceptance 本文要求的「對 live server 實際回傳資料執行」需要真的起 server + WS
  連線，超出本次 10 分鐘小修的範圍，僅以讀原始碼層級（`ast.parse` 語法檢查 +
  對照 `scada_registry.py`/`data_broker.py` 確認新 tag 名稱正確）驗證，未做執行期
  驗證，人工用 live server 跑一次可以進一步確認。backend/frontend 全套測試零改動、
  零 regression（本次不影響任何 import 路徑）。**code-reviewer subagent
  review：Approve，0 must-fix，0 should-fix**——獨立重新驗證 tag 對應語意正確性
  （交叉比對 `simulated_scada_post_migration.csv`/`data_quality_report.txt` 皆已
  改用 `WLOD_*`，`_pre_migration_baseline` 版本才含舊版 `WFAT_*`，確認這是已完成
  的 schema migration）+ 確認全檔已無殘留 `WFAT_*` 引用。**1 nice-to-have 已採納**：
  建議把 `data_broker.py:189-195`（標註「WFAT — Fatigue / Load Monitoring
  (Legacy)」的區塊）登記為獨立 follow-up——已登記 **WMOM-20260927-04** 追蹤。

---

### WMOM-20260927-04 — `data_broker.py` 「WFAT (Legacy)」區塊 7 個欄位永遠回傳 `None`

- **Status**: done
- **Milestone**: 工程基礎設施 / 技術債
- **Priority**: low（API response model 多帶 7 個永遠 `None` 的欄位，若前端/報表
  未消費則無實際影響；若有消費則是隱性資料缺失，需先查證）
- **Estimate**: 20-30 分鐘（含查證前端/報表是否消費這 7 個欄位）
- **Source**: WMOM-20260927-02 code review（code-reviewer subagent nice-to-have）
- **Description**:
  `modules/monitoring/server/data_broker.py:188-195` 有一段明確標註
  `# ── WFAT — Fatigue / Load Monitoring (Legacy) ──` 的區塊，把 `twrBsMy`/
  `twrBsMx`/`bldRtMy`/`bldRtMx`/`delTwr`/`delBld`/`dmgAccum` 共 7 個 response 欄位
  對應到 `scada.get("WFAT_TwrBsMy")` 等 `WFAT_*` key——但現行 `scada_registry.py`/
  `turbine_physics.py` 的模擬器從未產生任何 `WFAT_*` tag（只產生 `WLOD_*`，緊接在
  下方的「WLOD — Structural Load & Fatigue (New Standard)」區塊已正確對應），所以
  這 7 個 `.get()` 呼叫永遠回傳 `None`。跟 `WMOM-20260927-02`（`fetch_scada_data.py`
  同款死碼）是同一根因，但這裡影響面更大——是 API response model（`models.py`
  對應欄位），下游若有 UI/報表實際消費這 7 個欄位會收到隱性資料缺失；如果從一開始
  就沒人消費，則單純是可清理的遺留欄位。
- **Deliverable**（二選一，需先查證）：
  - 若確認前端/報表完全未消費這 7 個欄位：從 `models.py`/`data_broker.py` 移除整段
    legacy 區塊
  - 若有消費：改連到正確的 `WLOD_*` 對應（可能需要前端跟著改欄位名稱，需評估
    break API contract 的影響範圍）
- **Acceptance**:
  - 移除或修正後，該 API response 不再含有永遠 `None` 的 legacy 欄位（除非查證後
    判定為刻意保留的 API 相容欄位，此時應在 `models.py` 加註解明講原因並改回
    `open` 狀態說明決策）
- **Completion summary（2026-09-27，第十三個 autonomous session）**：查證全庫
  `grep -rn` 這 7 個欄位名（`twrBsMy`/`twrBsMx`/`bldRtMy`/`bldRtMx`/`delTwr`/
  `delBld`/`dmgAccum`，排除 tests/node_modules）只出現在 5 個檔案（`models.py`/
  `data_broker.py`/`frontend/hooks/useRealtimeData.ts`/`frontend/types.ts`/
  `modules/monitoring/examples/fetch_scada_data.py`），且前端 UI 元件（排除
  `useRealtimeData.ts`/`types.ts` 本身的 interface 定義與 passthrough）零讀取，
  reporting/cost/workflow/knowledge modules 與所有測試零命中——確認完全未被消費，
  走「移除整段 legacy 區塊」路徑：`models.py`（`TurbineReading`）、
  `data_broker.py`、`frontend/hooks/useRealtimeData.ts`（interface +
  `apiToTurbineData()` passthrough）、`frontend/types.ts`（`TurbineData`）四處
  整組移除這 7 個欄位。順手修正 `fetch_scada_data.py` 範例 1（第 56/62 行）改讀
  實際會產生非零值的 `towerFaMoment`（`WLOD_TwrFaMom`）取代永遠是 0 的
  `twrBsMy`，欄位標題同步改 `TwrFa(kNm)`。**刻意不動**
  `simulator/physics/turbine_physics.py:1381-1383` 的 `WFAT_TwrBs`/`WFAT_BldRt`
  sensor noise config 死分支（屬物理模型檔案，超出本 issue「API response 欄位」
  範圍）。backend 1293 passed（零 regression，本次純刪除死碼未新增測試——
  acceptance「回應不再含有永遠 None 欄位」由型別/model 少了欄位直接保證）；
  frontend tsc 0 / vitest 1477 passed（70 files）/ build OK（零 regression）。
  **code-reviewer subagent review：Approve，0 must-fix**，獨立驗證確認查證方法
  無遺漏（`towerFaMoment`←`WLOD_TwrFaMom` 追蹤到 `turbine_physics.py:878`
  `fatigue_out["tower_fa_moment_knm"]` 真有物理賦值、非空殼；且已在
  `frontend/components/TrendChartPanel.tsx:44` 生產環境使用，非孤兒欄位）；
  1 should-fix（`docs/API_GUIDE.md` 仍教學查詢不存在的 `WFAT_TwrBsMy` 等 7 個
  tag，且第 149 行範例對 `scadaTags` dict 做直接 key 存取會 `KeyError`——判定
  範圍外〔本 issue 界定為「API response 扁平化欄位」，`scadaTags` 原始 dict 是
  不同資料面〕，登記 **WMOM-20260927-05** 追蹤，未修）；2 nice-to-have（同檔案
  `TwrMy`→`TwrFa` 標籤一致性已順手採納；API 相容性 changelog 記錄——產品仍在
  M5/M6 PoC 前無正式客戶合約，risk 可接受，未特別處理）。詳見
  `work-logs/2026-09/2026-09-27-data-broker-wfat-legacy-cleanup.md`。

---

### WMOM-20260927-05 — `docs/API_GUIDE.md` 仍教學查詢不存在的 `WFAT_*` SCADA tag

- **Status**: done（第十四個 autonomous session）
- **Milestone**: 工程基礎設施 / 技術債
- **Priority**: low（純文件修正，不影響任何程式行為；但範例程式碼會讓照著寫的人
  遇到 `KeyError`，優先序略高於單純的字面不一致）
- **Estimate**: 10-15 分鐘
- **Source**: WMOM-20260927-04 code review（code-reviewer subagent should-fix）
- **Description**:
  `docs/API_GUIDE.md` 第 108-114、149、202、278、397 行仍列出/使用
  `WFAT_TwrBsMy`/`WFAT_TwrBsMx`/`WFAT_BldRtMy`/`WFAT_BldRtMx`/`WFAT_DELTwr`/
  `WFAT_DELBld`/`WFAT_DmgAccum` 這 7 個 SCADA tag 名稱——但
  `scada_registry.py`/`turbine_physics.py` 的模擬器從未產生任何 `WFAT_*` tag
  （只產生 `WLOD_*`，見 `WMOM-20260927-02`/`WMOM-20260927-04` 已確認的同一根因）。
  這裡影響的是 `scadaTags`（原始 SCADA dict）這個資料面，跟 `WMOM-20260927-04`
  修的 `TurbineReading` 扁平化欄位（`twrBsMy` 等）是不同資料面，不在該 issue
  範圍內。第 149 行範例程式碼 `scada['WFAT_TwrBsMy']` 是**直接 key 存取**（非
  `.get()`），照著文件寫程式的人跑起來會直接 `KeyError`（比「靜默回傳 None」更糟）。
- **Deliverable**:
  把 `docs/API_GUIDE.md` 內這 5 處的 7 個 `WFAT_*` tag 名稱改成對應的 `WLOD_*`
  （`WFAT_TwrBsMy`→`WLOD_TwrFaMom`、`WFAT_BldRtMy`→`WLOD_BldFlapMom` 等，
  對應關係比照 `WMOM-20260927-02`/`-04` 已確認的欄位對應），含第 149 行範例的
  `scada['WFAT_TwrBsMy']`→`scada['WLOD_TwrFaMom']`。
- **Acceptance**:
  - `docs/API_GUIDE.md` 不再出現任何 `WFAT_*` tag 名稱
  - 範例程式碼裡的 tag 名稱與現行 `scada_registry.py` 實際註冊的 tag 一致
- **Completion summary**（2026-09-27，第十四個 autonomous session）：核對
  `scada_registry.py` 348-398 行發現現行 schema 實際登記 **16 個** `WLOD_*`
  tag（非原描述隱含的簡單 7 對 7 改名——`WFAT_DELTwr`/`WFAT_DELBld`/
  `WFAT_DmgAccum` 這 3 個舊 tag 在現行 schema 已各自拆成 Fore-Aft/Side-Side
  與 Flapwise/Edgewise 獨立 tag）。改法：「Fatigue / Load」參考清單區塊整段
  換成「Structural Load & Fatigue」，列出全部 16 個現行真實 tag（單位/中英文
  說明逐一核對 registry 原始定義）；4 處內嵌範例程式碼的 `WFAT_TwrBsMy` 改成
  `WLOD_TwrFaMom`（對應 `WMOM-20260927-02`/`-04` 已確認映射），順手把第 278 行
  f-string 標籤 `TwrMy=`→`TwrFa=`（與 `-04` 對 `fetch_scada_data.py` 的標籤
  一致性修正對齊）。`grep -n "WFAT_" docs/API_GUIDE.md` 確認全檔零殘留。**誠實
  揭露**：純 Markdown 文件修改，無自動化測試保護，僅讀原始碼層級核對
  `scada_registry.py` 定義驗證正確性。**code-reviewer subagent review：1
  must-fix 已修復，1 should-fix 已登記新 issue，1 nice-to-have 已記錄**——①🔴
  must-fix：`git diff` 只涵蓋 5 個既定位置，reviewer 用「裸 subsystem 代碼」
  正規表達式（非僅 tag-id 底線格式）額外掃出第 69 行 subsystem breakdown table
  仍有一列 `WFAT | 7 | Fatigue loads...`，緊接在剛修好的「Structural Load &
  Fatigue」段落正下方，會讓讀者看到自相矛盾的資訊——已修正為
  `WLOD | 7 | Structural load & fatigue...`（僅改 subsystem 代碼與敘述，維持
  count 數字不動，理由見下方 should-fix）；②🟡 should-fix（流程面）：reviewer
  獨立實測 `grep -c 'ScadaTag(' scada_registry.py` 目前是 **109**，且逐一比對
  per-subsystem 統計後發現本節整張 breakdown table（含「74 SCADA tags」表頭）
  多處與現行 registry 不符（`WVIB` 寫 20 實際 30、`WROT` 寫 9 實際 10、`WMET`
  寫 3 實際 14，且完全沒列 `WCOL`/`WDRV` 兩個 subsystem）——這是遠超本 issue
  「WFAT→WLOD 改名」範圍的全面重新盤點，reviewer 建議不要只在 work-log 私下
  記一筆，需正式登記可認領的 issue，已登記 **WMOM-20260927-06**（open，未修）；
  ③🟢 nice-to-have：`turbine_physics.py:1381-1383` 有一段對 `WFAT_TwrBs`/
  `WFAT_BldRt` 字首的死碼分支（`_get_sensor_config()` 內，因 registry 從不
  產生此字首而永遠打不到），記錄於 `WMOM-20260927-06` 供未來一併清理，非本次
  範圍。**誠實揭露**：code-reviewer subagent review 為非同步背景任務，本次
  session 收尾提交後才回報，must-fix 是以獨立 follow-up commit 補上同一 PR
  （非跳過 review，是驅動 PR 到綠燈的正常流程）。backend 未動 1293 passed（7
  skipped, 1 xfailed）不變；frontend 未動 1477 passed（70 files）/tsc 0/build
  OK 不變。詳見 `work-logs/2026-09/2026-09-27-api-guide-wfat-tag-fix.md`。

---

### WMOM-20260927-06 — `docs/API_GUIDE.md` SCADA Tag System 章節 tag 總數/subsystem breakdown 全面過時

- **Status**: done
- **Milestone**: 工程基礎設施 / 技術債
- **Priority**: low（純文件正確性，不影響任何程式行為）
- **Estimate**: 0.5-1 工作天（需逐一重新盤點全部 14 個 subsystem，非簡單改名）
- **Source**: WMOM-20260927-05 code review（code-reviewer subagent should-fix）
- **Description**:
  `docs/API_GUIDE.md` 第 56 行「The simulator outputs **74 SCADA tags** per
  turbine」+ 第 58-70 行 subsystem breakdown table，與現行
  `scada_registry.py` 實測結果差距很大：
  - `grep -c 'ScadaTag(' scada_registry.py` 實際 **109**（非 74）。
  - Per-subsystem 實測：WTUR 2, WGEN 7, WROT **10**（文件寫 9）, WCNV 16,
    WGDC 1, WMET **14**（文件寫 3）, WNAC 4, WYAW 3, WVIB **30**（文件寫
    20）, WLOD 16（文件已於 `WMOM-20260927-05` 修正代碼名稱但 count 沿用
    舊值 7）, WCOL 2, WDRV 2, WSRV 1, MBUS 1（合計 109）。
  - 文件完全沒有列出 **WCOL**、**WDRV** 這兩個現行 registry 已存在的
    subsystem。
- **Deliverable**:
  重新逐一核對 `scada_registry.py` 全部 14 個 subsystem 的實際 tag 數量與
  說明，更新第 56 行總數與第 58-70 行整張 breakdown table，含補上缺漏的
  `WCOL`/`WDRV` 兩列。
- **Nice-to-have（同批可一併處理，非必要）**：
  `modules/monitoring/simulator/physics/turbine_physics.py:1381-1383`
  `_get_sensor_config()` 內 `if tag.startswith("WFAT_TwrBs") or
  tag.startswith("WFAT_BldRt")` 是永遠打不到的死碼分支（registry 從不產生
  `WFAT_*` 字首的 tag），可順手清掉，但不影響本 issue 的文件正確性
  deliverable。
- **Acceptance**:
  - 文件開頭總數與 breakdown table 每一列數字皆與
    `grep -c 'ScadaTag(' scada_registry.py` + per-subsystem 逐一核對結果一致
  - 現行 registry 存在的全部 subsystem 皆列在 table 內，無遺漏
- **Completion summary**（2026-09-27，第十五個 autonomous session）：獨立重新
  執行 `grep -oP 'ScadaTag\("\K[A-Za-z0-9]+(?=_)' scada_registry.py | sort |
  uniq -c`，確認每項數字與 issue 描述完全吻合（總計 109）。第 56 行總數
  74→109；第 58-70 行 breakdown table 全數重寫為 14 列（原 11 列，`WSRV`/
  `MBUS` 從合併一列拆成各自獨立列），補上缺漏的 `WCOL`（coolant level & alarm）/
  `WDRV`（gearbox oil temp/tooth wear）；`WROT`/`WMET`/`WVIB`/`WLOD` 的描述文字
  一併核對 `scada_registry.py` 原始定義補齊（非只改數字，例如 `WMET` 原文字只提
  wind speed/direction/ambient temp，實際還有 humidity/wake effects/
  turbulence/shear/air density/pressure 等 11 項）。同檔案第 160 行另一處相同
  過時數字（`# dict of 74 tag_id -> float`）一併修正為 109。**Nice-to-have 一併
  處理**：`turbine_physics.py:1381-1383` 確認的死碼分支（`WFAT_TwrBs`/
  `WFAT_BldRt`，registry 從不產生此字首）已移除，全庫 grep 確認無其他引用、
  `modules/monitoring/tests/` 196 passed 零 regression。**誠實揭露**：純文件
  修改無自動化測試保護（Markdown 不被 pytest/vitest 解析），死碼移除因原本就
  無測試覆蓋，同樣無法 mutation-verify，改用全庫 grep 確認不可達的靜態驗證。
  backend 全套 1293 passed（7 skipped, 1 xfailed，零 regression）；frontend
  未動任何檔案（preflight baseline 1477 passed/70 files/tsc 0/build OK）。
  **code-reviewer subagent review：Approve，0 must-fix，1 should-fix 已修復，
  2 nice-to-have（1 已採納、1 已登記新 issue）**：①🟡 should-fix：reviewer
  獨立核對 registry 後發現 `WMET` 描述文字漏了仍存在的 `WMET_TmpOutside`
  （ambient temp）、`WMET_AtmStab`、`WMET_WSpeedRaw`，且與 work-log 自述「已
  補齊」不符——已修正描述文字補回這三項；②🟢 nice-to-have（已採納）：`WLOD`
  描述文字把 tower 的 fore-aft/side-side 與 blade 的 flapwise/edgewise 混用
  同一組形容詞，風電領域用語不精確——已拆開為「tower fore-aft/side-side &
  blade flapwise/edgewise moments」；③🟢 nice-to-have（已登記新 issue）：
  reviewer 額外發現 `scada_registry.py` 410-414 行 `WCOL_*` 兩個 tag 的
  `subsystem` 欄位誤植為 `WCNV`（應為 `WCOL`），超出本次純文件 diff 範圍，
  已登記 **WMOM-20260927-07**（open，未修）。應用 should-fix/nice-to-have
  修正後未變動任何測試涵蓋的邏輯（純文件文字），無需重跑 backend/frontend。
  詳見 `work-logs/2026-09/2026-09-27-api-guide-tag-count-audit.md`。

---

### WMOM-20260927-07 — `scada_registry.py` 內 `WCOL_*` 兩個 tag 的 `subsystem` 欄位誤植為 `WCNV`

- **Status**: done
- **Milestone**: 工程基礎設施 / 技術債
- **Priority**: low（目前全庫無任何呼叫端依賴 `subsystem` 欄位分組，不影響任何
  現有行為）
- **Estimate**: 10-15 分鐘
- **Source**: WMOM-20260927-06 code review（code-reviewer subagent
  nice-to-have，審查文件時額外發現的 registry 既有 bug，非本次 diff 範圍）
- **Description**:
  `modules/monitoring/simulator/physics/scada_registry.py` 410-414 行
  `WCOL_CoolantLvl`/`WCOL_CoolantAlm` 兩個 `ScadaTag(...)` 定義的第三個
  positional 參數（`subsystem` 欄位）誤寫成 `"WCNV"`，而非 `"WCOL"`——對照
  429-433 行 `WDRV_*` 兩個 tag 正確寫成 `"WDRV"` 可看出這是複製貼上時的疏漏。
  `ScadaTag` dataclass docstring（20-24 行）的 subsystem 列舉註解也還沒補上
  `WCOL`/`WDRV` 兩個現行存在的 subsystem。
  影響：`ScadaRegistry.by_subsystem("WCOL")` 目前會回傳空 list（因為底層是以
  `subsystem` 欄位分組，不是以 tag id 字首分組），但全庫目前沒有任何程式呼叫
  `by_subsystem()`，故不影響任何現有行為。
- **Deliverable**:
  - `scada_registry.py` 410/413 行 `subsystem` 欄位改為 `"WCOL"`
  - dataclass docstring（20-24 行附近）subsystem 列舉補上 `WCOL`、`WDRV`
- **Acceptance**:
  - `ScadaRegistry.by_subsystem("WCOL")` 回傳該兩個 tag
  - 現有 `modules/monitoring/tests/` 全數維持 pass（純資料修正，預期零 regression）
- **Completion（2026-09-27，第十六個 autonomous session）**：
  `scada_registry.py` 410/413 行 `subsystem` 欄位 `"WCNV"`→`"WCOL"`；dataclass
  docstring subsystem 列舉補上 `WCOL`、`WDRV`。新增 regression test
  `modules/monitoring/tests/test_scada_registry_subsystem.py`（2 tests：
  `SCADA_REGISTRY["WCOL_CoolantLvl"/"WCOL_CoolantAlm"].subsystem == "WCOL"`
  + `by_subsystem("WCOL")` 正確回傳兩個 tag 且不誤入 `WCNV` 分組）。
  **mutation-verify**：還原修正後兩個新測試皆 fail（`AssertionError:
  'WCNV' == 'WCOL'` / `by_subsystem` 回傳空 set），確認測試真的鎖住這個 bug；
  還原修正後測試皆綠。backend 全套 1295 passed（baseline 1293 + 新增 2），
  7 skipped、1 xfailed，零 regression；frontend 未動任何檔案，preflight
  baseline 已確認（tsc 0 error、vitest 1477 passed 70 files、build OK）。
  **code-reviewer subagent review：Approve，0 must-fix，1 should-fix 已修復**
  （reviewer 指出 20-24 行 subsystem 列舉註解雖然補了 `WCOL`/`WDRV`，卻仍漏掉
  同樣早已存在的 `WVIB`/`WLOD`——雖是本次 diff 前就存在的缺漏，但既然這行
  註解本身就是本次編輯目標，應一次補齊，已修正加入）。
  **修正 issue 描述的既有誤判**：reviewer 全庫 grep `.subsystem`/`by_subsystem()`
  用法後發現 `modules/monitoring/server/routers/i18n.py` 的
  `GET /api/i18n/tags/registry` 端點會逐 tag 讀取 `.subsystem` 欄位直接回傳給
  前端——這代表修正前該 API 對 `WCOL_CoolantLvl`/`WCOL_CoolantAlm` 兩個 tag
  會回傳錯誤的 `"WCNV"`，並非本 issue 原描述「全庫無任何呼叫端依賴」那樣完全
  無影響；本次修正一併糾正了這個 API 回應層級的既有錯誤。
  **已知限制**：`i18n.py` 端點回傳的 `subsystem` 欄位正確性目前無端對端測試
  覆蓋（只驗證 `ScadaRegistry` 本身），屬於讀原始碼交叉核對層級的把關。

---

### WMOM-20260928-01 — 同步 `docs/routines/autonomous-daily-worker-prompt.md` 為實際 cron 送出的 v4.1 內文

- **Status**: done
- **Milestone**: 工程基礎設施 / 技術債
- **Priority**: medium（至少 3 個具名 autonomous session work-log〔`-05`/
  `-06`/`-07`〕都提醒這個 drift，未逐一往前查證是否更早就有，卡著沒人修）
- **Estimate**: 20-30 分鐘
- **Source**: 本 session preflight 檢查（`docs/routines/autonomous-daily-worker-prompt.md`
  自述「本檔是 canonical 版本」，但實測其版本標記仍是 v3（2026-06-03），而
  cron trigger 實際每次注入的 prompt 內容（本 session 收到的任務描述）明確自稱
  v4.1，兩者差距很大：v3 只有 5-phase 開工 routine + 無「自我測試 baseline」章節
  + 無 mutation-verify 要求 + backend baseline 數字停留在 638（實際已到
  1295）+ 無 M6 critical path 決策樹細節 + 無降級模式（GitHub MCP 缺席時的
  git ls-remote 備援）說明。
- **Description**:
  `docs/routines/autonomous-daily-worker-prompt.md` 是 repo 內宣稱的「canonical
  版本」，理論上 cron trigger 設定內文應該與它同步，但實際運作方向是反過來
  的——trigger 送出的 v4.1 內容比 repo 內這份 v3 文件新且完整得多。這造成兩個
  問題：①任何人打開這份文件想了解 routine 實際在做什麼，看到的是過時資訊
  （backend baseline 638 vs 實際 1295、無 phase 6 code-reviewer subagent
  review 步驟、無「一日一項重要工作」哲學宣示等）；②每個 session 都要重複在
  work-log 留提醒「請劉老師同步」，但從未真的動手同步過（至少連續 5 個
  session：`-05`/`-06`/`-07` 三個 work-log 都提到，往前推更多），純提醒沒有
  行動不會自己解決。
- **Deliverable**:
  把本 session 實際收到的 v4.1 cron prompt 全文（開工 routine、環境限制、
  stack-aware 檢查、GitHub MCP 降級模式、8-phase 執行流程、mutation-verify
  要求、收尾策略等）整理進 `docs/routines/autonomous-daily-worker-prompt.md`
  的 fenced code block，取代舊 v3 內容；檔案頂部版本標記與「維護備註」章節
  同步更新為 v4.1，並列出本次 v3→v4.1 的重點差異（供未來比對）。**不改動**
  cron trigger 本身的設定（那是劉老師的操作，repo 側只能同步文件內容，不能
  代為觸發外部設定變更）。
- **Acceptance**:
  - 檔案版本標記從 v3 更新為 v4.1
  - fenced code block 內文與本 session 實際收到的 cron prompt 語意一致（開工
    routine 含自我測試 baseline、8-phase 含 mutation-verify、降級模式說明皆
    涵蓋）
  - 「維護備註」章節列出 v3→v4.1 差異摘要
  - 純文件修改，backend/frontend 全套測試維持零 regression（不需新增測試，
    Markdown 文件無法被 pytest/vitest 解析）
- **Completion summary（2026-09-28，第十七個 autonomous session）**：把本
  session 實際收到的 v4.1 cron prompt 全文（0. 兩個目的 / 1. 環境 + 1.1
  GitHub MCP 降級模式 / 2. 開工 routine 自我測試 / 3. 現況 / 4. 決策樹 / 5.
  8-phase / 6. 重要守則 / 7. 收尾策略 / 8. 已知環境限制）整理進檔案 fenced
  code block，取代舊 v3 內容；版本標記 v3→v4.1，「維護備註」章節新增
  v3→v4.1 差異摘要表。**設計選擇**：v4.1 prompt 內「## 3. 現況」章節列的
  M6 critical path 清單（`WMOM-20260720-04`/`-08`/`WMOM-20260716-06`）本次
  核對 `ISSUES.md` 發現皆已 done——代表 cron 設定本身的內容也會隨時間過時，
  不是每次都精準反映當下狀態。故**刻意不逐字照搬這份會過時的快照**，改為
  §3 加註解「本節是快照會過時，請以 ISSUES.md/STATUS.yaml 實際內容為準」，
  決策樹 §4 也改寫成「依 ISSUES.md/STATUS.yaml 實際 open 項目判斷」而非在
  canonical 文件內硬編 issue 清單，目的是避免未來又出現「canonical 文件裡的
  快照本身就是 drift 來源」的同款問題循環（這正是 v3 檔案本身這次會落後
  cron 實際內容超過 3 個月、至少被 3 個具名 session work-log〔`-05`/`-06`/
  `-07`〕重複提醒卻無人動手的根因：上次同步時寫進去的細節後來又過時了）。
  backend 全套 1295 passed（7 skipped, 1 xfailed，preflight baseline，本次
  未改動任何被測試涵蓋的程式碼，未重跑）；frontend tsc 0/vitest 1477
  passed（70 files）/build OK（preflight baseline，同理未重跑）。
  **code-reviewer subagent review：Needs revision，0 must-fix，3 should-fix
  皆已修復**——皆為 work-log/ISSUES.md 收尾敘述本身的落差（非 canonical 文件
  本體問題）：①work-log Wrap-up 統計描述與實際 diff 不符（`in_progress`
  誤寫成有變動、`total` 誤寫成不變）已更正；②`## Review` 段落原是佔位字
  「待補」卻已把本 issue 標 `done`，即本次「同步 8-phase 流程文件」的
  session 沒有走完剛同步進去的 Phase 6→7 順序，已回填實際 review 結果；
  ③`ISSUES.md`/`STATUS.yaml`/`TODO.md` 對「被幾個 session 提醒過」給出
  互相矛盾的數字（5+ vs 3+），已統一為有證據支撐的「至少 3 個具名
  work-log」。reviewer 獨立確認 canonical 文件本體（fenced code block +
  維護備註 + 版本標記）內部自洽、無矛盾版本號殘留。**誠實揭露**：純
  Markdown 文件修改無自動化測試保護，只能靠人工逐段比對本 session 實際收到
  的 v4.1 prompt 內容與寫入檔案的內容是否語意一致把關，無法
  mutation-verify。**已知限制**：本檔仍會隨開發推進持續過時（baseline 數字、
  §3 現況快照）——這不是
  一次性解決的問題，下個 session 若又發現版本標記落後於實際收到的 prompt，
  應直接動手同步，而非只在 work-log 留言提醒。詳見
  `work-logs/2026-09/2026-09-28-sync-autonomous-worker-prompt-v4.1.md`。

---

### WMOM-20260928-04 — Preflight 全綠；重新確認 docker daemon 可用性，逐一核對 8 個 open/in_progress issue 仍無單 session 可行候選

- **Status**: done
- **Milestone**: 工程基礎設施 / session 紀錄
- **Priority**: low（本次無程式碼變更，純稽核 + 環境假設重驗）
- **Estimate**: 30-45 分鐘
- **Source**: 第二十個 autonomous session 例行 preflight + claim 流程
- **Description**:
  依 routine §2 完整重跑一次自我測試 baseline，並額外重新驗證「本 sandbox 無
  docker」這個被 `WMOM-20260928-01`/`-02` 沿用的環境假設是否仍然成立（對照
  `WMOM-20260716-06` 2026-09-23 session 的既有發現：docker daemon 需手動
  `dockerd` 啟動，非環境硬限制）。
- **Acceptance**:
  - backend/frontend 自我測試全套重跑且與 baseline 一致
  - 明確驗證 docker daemon 是否真的不可用（而非僅憑 `docker ps` 單次失敗判定）
  - 依驗證結果重新檢視兩個標「需 docker」的 issue 是否因此變成單 session 可行候選
  - work-log 誠實記錄推導過程 + 列出建議劉老師決策的具體問題
- **Completion summary（2026-09-28，第二十個 autonomous session）**：preflight
  全綠——backend **1295 passed, 7 skipped, 1 xfailed**；frontend tsc 0 error /
  **vitest 1477 passed（70 files）**/ build OK，皆與 baseline 一致零
  regression；`mcp__github__list_pull_requests`（state=open）回傳空陣列，CI
  飛輪正常。用 Bash 工具 `run_in_background` 啟動 `dockerd` 後 `docker
  ps`/`docker info` 正常回應，確認 docker daemon 可用性取決於「這次 session
  有沒有手動啟動它」，不是環境層級硬限制。據此重新檢視：`WMOM-20260716-06`
  （footprint CPU-torch pin）查證後發現**早於 2026-09-23 已完成**（routine
  prompt §4 決策樹快照過時仍列著它，非真的還卡著）；`WMOM-20260509-F6`
  （PostgreSQL row-lock test）讀完整本文（含 2026-09-23「範圍重新調查」段落）
  確認即使 docker 可用，真正阻塞點是**架構決策未拍板**（M6 客戶部署是否選
  PostgreSQL，`decision_log.md` 全文 grep 零命中）+ **需要全新 dialect-branch
  連線層**（`work_order_repository.py::_get_engine()` 寫死 SQLite、缺
  `psycopg2` 依賴、無 migration 工具），docker 可用性非決定性因素，維持 🟡
  不接。其餘 6 個 open + 2 個 in_progress issue 逐一重新核對，結論與前三個
  連續 session（`-01`/`-02`/`-03`）一致，`WMOM-20260505-26-a` 降低版子項提案
  仍在等劉老師核准（本 session 是全自動排程觸發，過程無真人回覆，不可把前
  session 自己寫的提案當作使用者核准）。**未實作任何程式碼**，未開功能性
  PR，僅提交本次稽核結論文件更新。**誠實揭露**：臨時啟動的 `dockerd`
  背景程序未建立、未 pull 任何 image，未留下殘留資源；docker 可用性重驗證只
  用 `docker ps`/`docker info` 確認 API 可連線，未實際起 postgres container
  跑整合測試（`WMOM-20260509-F6` 本身已確認非本次範圍）。詳見
  `work-logs/2026-09/2026-09-28-docker-daemon-reconfirm-no-actionable-work.md`。

---

### WMOM-20260928-03 — Preflight 全綠；接續前一 session 建議，草擬 `WMOM-20260505-26` Service/Maintenance state 降低版子項提案

- **Status**: done
- **Milestone**: 工程基礎設施 / session 紀錄
- **Priority**: low（本次無程式碼變更，純調查 + 提案草擬）
- **Estimate**: 30-45 分鐘
- **Source**: 第十九個 autonomous session；`WMOM-20260928-02` work-log 明確交辦
  「下個 session 建議直接評估拆 `WMOM-20260505-26` Service/Maintenance state
  子項為獨立降低版 issue，打破僵局」
- **Description**:
  依 routine §2 完整重跑一次自我測試 baseline（與 `-01`/`-02` 一致，未重複第三次
  「逐一核對 7 個 open issue」流程），改為執行前一 session 交辦的具體任務：實地
  查證 `WMOM-20260505-26` 的 Service/Maintenance state 子項是否有真實狀態可映射
  （而非只重複判定「有歧義故不開工」），並把可行性調查結果整理成劉老師可一行
  核准的具體提案，寫入 `WMOM-20260505-26` 本文。
- **Acceptance**:
  - backend/frontend 自我測試全套重跑且與 baseline 一致
  - 提案本身要具體到「核准後下個 session 可直接單 session 完工、無需再展開設計」
  - 誠實記錄本次調查方法與限制
- **Completion summary（2026-09-28，第十九個 autonomous session）**：preflight
  全綠——backend **1295 passed, 7 skipped, 1 xfailed**；frontend tsc 0 error /
  **vitest 1477 passed（70 files）**/ build OK，皆與 baseline 一致零
  regression；`mcp__github__list_pull_requests`（state=open）回傳空陣列，CI
  飛輪正常。查證 `turbine_physics.py`/`scada_registry.py` 後發現母 issue
  `WMOM-20260505-26` 描述已過時：`WSRV_SrvOn`（service mode flag）已存在且由
  真實 `service_mode` 狀態驅動；`operator_stop`/`tur_state==7`（emergency
  stop）是既有真實狀態但未單獨暴露成 tag；`calibration mode`/`firmware
  version` 則零命中、無真實狀態可映射。據此草擬 `WMOM-20260505-26-a` 降低版
  提案（只做 `WSRV_ManualOverride`/`WSRV_LockoutState` 兩個新 tag，映射既有
  真實狀態，acceptance 改用「整合測試證明既有控制路徑觸發時 tag 同步翻轉」取代
  「fault scenario 下變化」，`calibration mode`/`firmware version` 留在母
  issue 不動），已寫入 `WMOM-20260505-26` 本文，並列出可一行回覆的核准問題。
  **未實作任何程式碼、未新增測試**——本 session 交付物是調查 + 提案文字，依
  routine §4 item 7「🟡 需劉老師決策的不要自己開工」，不可自行動工。**誠實
  揭露**：`operator_stop`/`tur_state==7` 對應關係僅透過讀原始碼 + grep 交叉
  驗證，未做端到端驗證（tag 尚未存在，這正是提案要交付的內容）。其餘 5 項
  open issue（cost ledger / PostgreSQL docker / 保護電驛 / 單齒缺陷 / UI v2）
  維持 `-01`/`-02` 既有結論，本次未重新展開。詳見
  `work-logs/2026-09/2026-09-28-scada-26-service-maintenance-subscope-proposal.md`。

---

### WMOM-20260928-02 — Preflight 全綠 + 逐一核對 7 個 open issue，本次無單 session 可行候選（乾淨收尾）

- **Status**: done
- **Milestone**: 工程基礎設施 / session 紀錄
- **Priority**: low（本次無程式碼變更，純 session 稽核記錄）
- **Estimate**: 30-45 分鐘
- **Source**: 第十八個 autonomous session 例行 preflight + claim 流程
- **Description**:
  依 routine §2 完整重跑一次自我測試 baseline，並依 §4 決策樹逐一重新核對
  `ISSUES.md` 全部 open/in_progress issue，記錄本次無單 session 可完工、無設計
  歧義候選的完整推導過程（避免下個 session 又要重新做一次同樣的排查）。
- **Acceptance**:
  - backend/frontend 自我測試全套重跑且與 baseline 一致
  - `ISSUES.md` 全部 7 個 open + 2 個 in_progress issue 逐一列出不可行原因
  - work-log 誠實記錄推導過程 + 列出建議劉老師決策的具體問題
- **Completion summary（2026-09-28，第十八個 autonomous session）**：`git
  checkout main && git pull` 快轉至 `24c9b04`；backend pytest 7 條路徑
  **1295 passed, 7 skipped, 1 xfailed**；frontend `npm ci && npx tsc --noEmit`
  （0 error）`&& npx vitest run`（**1477 passed，70 files**）`&& npx vite
  build`（成功）；皆與 baseline 完全一致，零 regression。
  `mcp__github__list_pull_requests`（state=open）回傳空陣列，CI 飛輪正常。
  逐一重新核對 `ISSUES.md` 全部 7 個 open issue（`WMOM-20260504-11`/
  `WMOM-20260509-F6`/`WMOM-20260505-25~28`/`WMOM-20260513-01`）：皆維持既有
  「多日工作 / 需劉老師決策或客戶素材 / 需 docker 環境」結論，非只沿用前一
  session 判斷而是重新核對 estimate/acceptance/依賴。`WMOM-20260505-26`
  額外深入評估「文內自稱可拆 4 個 sub-issue」是否可行——結論：即使挑最像純
  狀態旗標的 Service/Maintenance state 子項，母 issue acceptance 仍要求與既有
  fault scenario 物理耦合，要在單一 session 內自訂一份全新 sub-issue
  範圍/acceptance 且無前例可循，屬於會引入設計歧義的工作，故未動工、未自行
  開新 sub-issue。另核對 2 個 in_progress issue，皆等待劉老師/客戶端動作。
  **本次無單 session 可完工、無設計歧義的候選工作**，未開新 issue（本身除外）、
  未開 PR，僅同步 `STATUS.yaml`/`TODO.md`/`ISSUES.md` 紀錄本次結論。**誠實
  揭露**：本 issue 本身即是「本次無工作」的記錄性 issue，非傳統程式碼變更，
  無自動化測試保護（測試已於上方 preflight 全套驗證，但驗證對象是既有程式碼
  而非本 issue 新增內容）。詳見
  `work-logs/2026-09/2026-09-28-preflight-only-no-actionable-work.md`。

---

### WMOM-20260927-03 — `subsystems.py`（legacy `WindTurbine` 路徑）殘留未種子化 `np.random.normal`

- **Status**: done
- **Milestone**: 工程基礎設施 / 技術債
- **Priority**: low（該路徑是 `modules/monitoring/main.py` 用的 legacy `WindTurbine`/
  `subsystems.py`，非 `simulator/engine.py::WindFarmSimulator`/
  `TurbinePhysicsModel` 目前的主要模擬路徑，不影響任何 demo/測試流程）
- **Estimate**: 15-20 分鐘
- **Source**: WMOM-20260927-01 code review（code-reviewer subagent nice-to-have）
- **Description**:
  `modules/monitoring/subsystems.py` 第 102、234 行（`vibration_level = 0.5 +
  np.random.normal(0, 0.1) + ...`、`self.pressure += np.random.normal(0, 0.5)`）
  跟 WMOM-20260927-01 是同一類問題（全域未種子化 RNG），但這是完全獨立的 code
  path——只被 `main.py` 的 legacy `WindTurbine` 用到，不被 `simulator/engine.py`
  的 `WindFarmSimulator`/`TurbinePhysicsModel` 引用，故不在 -01 的驗收範圍內。
- **Deliverable**:
  - 確認該 legacy 路徑目前是否仍在任何 demo/deploy 流程中被實際呼叫到（若已完全
    死碼可考慮直接移除而非修種子化）
  - 若仍在用：比照 -01 的修法，建構子加 `seed` 參數 + `self._rng`
- **Acceptance**:
  - 若修：同一 seed 兩次建構 legacy `WindTurbine` 應得到可重現的數值序列
  - 若判定死碼：確認移除後不影響任何既有測試/API 路徑
- **Completion summary（2026-09-27，第十一個 autonomous session）**：先確認死碼範圍——
  全庫 grep `main.py`/`turbine_model.py`/`subsystems.py` 這條 legacy `WindFarmSimulator`/
  `WindTurbine` 鏈路，未被 `run.py`、`api/`、任何 Dockerfile/docker-compose、或既有測試
  引用（`docker-compose.yml`/`Dockerfile` 的 `CMD` 是 `python run.py`，不是這條路徑）；
  但因為刪除整條 legacy 檔案樹（`main.py`+`turbine_model.py`+`subsystems.py`+
  `wind_model.py`+`opcua_interface.py`+`scada_system.py`+`dashboard.py`+
  `main_architecture.py` 共 8 檔）遠超出本 issue「修 RNG 種子化」的範圍、風險與工作量
  不成比例，選擇 acceptance 允許的另一條路：比照 -01 修法，只種子化。
  `GearboxSystem`/`HydraulicSystem` 建構子新增 `seed: Optional[int] = None`
  參數 + `self._rng = np.random.RandomState(seed)`，兩處 `np.random.normal` 改用
  `self._rng.normal`；`WindTurbine.__init__` 新增同款 `seed` 參數往下傳，`main.py::
  add_turbine()` 維持不動（不傳 seed，預設 `None` 保留呼叫端既有未種子化行為）。新增
  `test_legacy_subsystems_rng_seeding.py`（初版 6 測），mutation-verified（暫時改回
  `np.random.normal` → 3 個 determinism 測試如預期 fail → 已還原）。**code-reviewer
  subagent review：Approve，0 must-fix，1 should-fix 已採納**（`WindTurbine.__init__`
  原本把同一個 `seed` 值同時餵給 `GearboxSystem(seed=seed)` 與
  `HydraulicSystem(seed=seed)`，reviewer 用兩個獨立 `RandomState(99)` 各自
  `.normal(0,0.1)`/`.normal(0,0.5)` 實測出固定比例 5.0——本 session 獨立重跑同一段
  程式碼確認無誤，這是比「完全不種子化」更糟的合成資料假象〔兩條物理上無關的噪聲會
  彼此鎖死成固定比例〕，且並非本次修法新發明的問題，`simulator/wind_field.py`
  早有 `seed+1000`/`seed+2000`/`seed+3000`/`seed+4000` 的既有偏移慣例可循，只是這條
  legacy 路徑先前沒有任何 seed 概念、無從沿用——已改成 `gearbox_seed = seed if seed
  is None else seed + 1`、`hydraulic_seed = seed if seed is None else seed + 2`
  比照該慣例。新增 2 測（`test_wind_turbine_different_seeds_diverge_end_to_end` +
  `test_gearbox_and_hydraulic_noise_are_not_correlated_when_sharing_one_wind_turbine_seed`，
  後者鎖住此 should-fix，mutation-verified：暫時改回共用同一 seed →
  比例斷言精準抓到 `5.0 != 5.0` fail → 已還原）+ 1 nice-to-have（`WindTurbine`
  層級 different-seed-diverges 測試，已採納）。**誠實揭露**：reviewer 同時指出
  `simulator/physics/turbine_physics.py`（**live** 路徑，非本 issue 範圍）現有
  `VibrationModel(seed=_seed)`/`YawModel(seed=_seed)` 也共用同一 `_seed`，因
  `VibrationModel.__init__` 建構時剛好先消耗 2 次 `self._rng.uniform(...)`
  才使兩者的 RNG stream 錯開、非刻意設計，屬於脆弱的巧合而非真正解耦——本次未動
  （超出本 issue 範圍，僅記錄提醒未來若有人重新檢視 `turbine_physics.py` 的 seed
  分配時留意這個既有 latent 風險，未另開新 issue：屬於 nice-to-have 層級的觀察，
  不影響任何既有測試或已知行為）。backend 1285→**1293 passed**（+8，零
  regression）；frontend 未動，1477 passed（70 files）/tsc 0/build OK 不變。詳見
  `work-logs/2026-09/2026-09-27-legacy-subsystems-rng-seeding.md`。

---

### WMOM-20260505-25 — Frontend：RUL 顯示 + 多 band alarm 視覺化（#57/#58 收尾）

- **Status**: done（2026-12-06。Part A〔RUL、累積損傷、疲勞警報 badge，-25-a〕、Part B〔振動頻譜，-25-b〕、
  Part C〔軸承 / 齒輪診斷，-25-c〕之後，剩下的 RUL 觸發時間軸這次補上：機組詳情頁「載荷 / 疲勞」分頁加上疲勞警報時間軸：塔架 / 葉片的警報等級什麼時候變的、前後等級、當時估的剩餘壽命，新的在前；新端點 `GET /api/turbines/{id}/fatigue-alarms`（任何登入者，只給管理端）、`query_events` 多一個 `event_type` 篩選；
  情境掛載中不讀〔紀錄屬於即時風場〕；目前的等級一變就重讀。**沒做、不再留在這個 issue**：各頻帶的 A–D 區
  門檻曲線與 crest / kurtosis 趨勢——後端只對外給 1P 的門檻，其餘在 `vibration_spectral.py` 內部，要做得先
  把門檻放進 SCADA tag，需要時另開；獨立的三個 panel 元件檔沒有拆，照 Part A–C 就地放在 `TurbineDetail.tsx`。
  畫面沒有在瀏覽器裡人工看過。紀錄 `work-logs/2026-12/2026-12-06-fatigue-alarm-timeline.md`）
- **✅ 2026-10-06 劉老師核准 Part B/C 開工**（autonomous 可直接認領，一 session 一個 Part）：
  Part B = `SpectralAlarmPanel`（5-band 頻譜 + crest/kurtosis）、Part C = `BearingDiagPanel`
  （BPFO/BPFI + GMF sideband）；RUL 觸發時間軸可併入其一或另拆。
- **Milestone**: M3 並行 / M5 demo 增值
- **Priority**: medium（P1 — M5 RAG demo 視覺化 PMF 關鍵）
- **Estimate**: 1.5-2 工作天
- **Source**: `docs/legacy/digiwt_TODO.md` Priority E + Priority F（issue #57 + #58 frontend 部分）
- **UI directive（WMOM-20260507-01 後）**：
  在 [TurbineDetail](frontend/components/TurbineDetail.tsx) 既有 8-tab 架構內加新 tab（建議 `health` 或擴充現有 `fatigue` tab）；多 band alarm 用 `<HealthBar>`（[Charts.tsx](frontend/components/ui/Charts.tsx)）；RUL 顯示用 `<Stat>` 大數字 + threshold 顏色（接 C.warn / C.amber / C.ok）。**不可** Tailwind / 硬 hex。
- **Description**:
  Backend 已完成：
  - #57：fatigue 4-level alarm + RUL（剩餘壽命）estimation + 自動寫進 history events
  - #58：vibration 5 band alarm（1P/3P/gear/HF/Bb）+ crest/kurtosis alarm + BPFO/BPFI + GMF sideband
  缺前端可視化 — M5 RAG demo 時客戶看不到「AI 預警」直觀畫面。
- **Deliverable**:
  - `frontend/components/turbine/RulPanel.tsx`：RUL 倒數（年/月/日）+ 4-level alarm badge（notice/warning/danger/shutdown）+ 觸發時間軸
  - `frontend/components/turbine/SpectralAlarmPanel.tsx`：5 band 動態 threshold curve（A/B/C/D zones）+ 即時 RMS 落在哪一區 + crest/kurtosis trend
  - `frontend/components/turbine/BearingDiagPanel.tsx`：BPFO/BPFI 即時頻率 + 軸承幾何來源說明 + GMF sideband ratio
  - 整合進既有 turbine detail page 為新 tab「Condition / RUL」
  - i18n（zh/en 雙語）
- **Acceptance**:
  - 3 個 panel 在 simulator 模式下能看到資料流動
  - 故障注入（bearing_wear / gearbox_overheat）時 alarm badge 會升級
  - M5 demo 時可直接 screenshot 進 pitch deck
- **Reference**:
  - 後端 API：`server/routers/turbines.py`（已 expose 對應 SCADA tag）
  - ~~既有 `frontend/components/turbine/LoadFatiguePanel.tsx`（pattern 參考）~~ ——
    **本文過時**：`frontend/components/turbine/` 目錄與該檔皆不存在；實際「載荷/疲勞」
    畫面是 `TurbineDetail.tsx` `DETAIL_TABS` 既有的 `fatigue` tab（inline `case
    'fatigue':` 分支，非獨立元件檔），`WMOM-20260505-25-a`（2026-09-28）已據實際
    程式碼位置修正並就地擴充。

---

### WMOM-20260505-25-b — Part B：振動頻譜 tab（5 頻帶 + crest/kurtosis 警報）

- **Status**: done（2026-10-06，劉老師同日核准 Part B/C）
- **Deliverable**：`frontend/components/TurbineDetail.tsx` 新增 `vibration`「振動頻譜」tab
  （就地擴充，不新增獨立元件檔，比照 Part A）：5 頻帶（1P/3P/gear/HF/Bb）RMS X/Y +
  0/1/2 警報 badge、1P 轉速縮放門檻、crest factor / kurtosis / overall 警報。純函式
  `vibAlarmInfo()` clamp+round 到 [0,2]。資料全來自既有 `scadaTags.WVIB_*`，零後端改動。
- **測試**：`TurbineDetail.test.tsx` +5（vitest 1492→1497）；mutation（移除 clamp、
  alarm tag 對調）皆被抓到。
- **未涵蓋**：HealthBar / 動態 A-D zone threshold curve / crest-kurtosis trend 未做（後端只
  對外提供 1P 門檻，其餘頻帶門檻在 `vibration_spectral.py` 內部、不在 scadaTags）；
  圖形呈現未做瀏覽器人工驗證。Part C（`BearingDiagPanel`）與 RUL 觸發時間軸仍待做。

---

### WMOM-20260505-25-c — Part C：軸承 / 齒輪診斷區塊（`BearingDiagPanel` 降級版）

- **Status**: done（2026-10-06）
- **Deliverable**：`TurbineDetail.tsx` 振動 tab 新增第三區塊「軸承 / 齒輪診斷」：BPFO/BPFI
  頻率+振幅、GMF、一/二階邊帶、邊帶能量比；缺值顯示「—」。就地擴充、零後端改動。
- **測試**：`TurbineDetail.test.tsx` +2；mutation（BPFO 讀成 BPFI tag）被抓到。
- **未涵蓋**：後端未對外提供這些項目的警報等級，故無 badge；RUL 觸發時間軸仍待做；
  版面未經瀏覽器人工驗證。

---

### WMOM-20260505-25-a — Part A：RUL 倒數 + 累積損傷 + 塔架/葉片疲勞警報 badge（`-25` 降低版子項）

- **Status**: done（2026-09-28 完成，第二十一個 autonomous session）
- **Milestone**: 同母 issue（M3 並行 / M5 demo 增值）
- **Priority**: medium（P1，同母 issue）
- **Owner**: Claude (autonomous worker, session 2026-09-28)
- **背景**：連續 4+ 個 session 判定 `ISSUES.md` 全部 7 open + 2 in_progress issue
  皆需劉老師決策或跨日大工，無單 session 可行候選。本 session 重新盤點時發現
  `WMOM-20260505-25` 母 issue 描述本身已過時且被低估複雜度——它假設「需要 3 個
  新元件 + 新 tab + 全套視覺化」，但實地查證 `data_broker.py::_sim_output_to_reading`
  發現 `TurbineReading.scadaTags`（"Raw SCADA dict, for advanced views"）**已經**
  逐筆帶著完整 `scada` dict 直達前端（`turbine_physics.py:891-893` 寫入
  `WLOD_AlmTwr`/`WLOD_AlmBld`/`WLOD_RulHours`），且 `frontend/types.ts` 的
  `TurbineData.scadaTags: Record<string, number>` 早已型別化可直接讀取——RUL/
  疲勞警報等級**不需要任何後端改動**就能顯示，純粹是既有 `fatigue` tab 一直沒有把
  這 3 個既有欄位（加上同樣已型別化但從未渲染的 `damageTowerFa`/`damageTowerSs`/
  `damageBladeFlap`/`damageBladeEdge`）畫出來。這使得「Part A」是零設計歧義、
  零後端風險、單 session 可完工的純前端顯示任務，不需要拆出降低版 acceptance 或
  等待劉老師核准（與 `WMOM-20260505-26-a` 需要劉老師拍板不同，此處無語意/範圍
  疑義）。
- **範圍取捨**：`-25` 完整範圍（3 個獨立 panel + 新 tab + 觸發時間軸 + 5-band 頻譜/
  BPFO 軸承診斷）估 1.5-2 工作天，一次做完風險高；本次只取「RUL + 疲勞警報 + 累積
  損傷比例」這塊——資料已 100% 到位、零後端變更、可直接就地擴充既有 `fatigue`
  tab（不新增 tab，不新增獨立元件檔，貼合實際程式碼結構而非過時的 issue 假設）。
  `SpectralAlarmPanel`（5-band 頻譜）、`BearingDiagPanel`（BPFO/BPFI）、獨立的
  RUL 觸發時間軸（需消費既有 `event_type="fatigue"` history events，屬於另一塊
  獨立資料流）留在母 issue 範圍內，未來另開 Part B/C。
- **Deliverable**：
  - `frontend/components/TurbineDetail.tsx`：`fatigue` tab 改為兩欄 grid，原
    `WLOD Load & Fatigue` section 不動，新增 `Cumulative Damage & RUL` section——
    4 個累積損傷比例（`damageTowerFa/Ss/BladeFlap/Edge` × 100%，`>=0.3`/`>=0.8`
    走 warn/alert 顏色，對齊 `fatigue_model.py::FatigueSpec` 真實 alarm 門檻
    `alarm_notice=0.30`/`alarm_danger=0.80`，而非任意經驗值）、塔架/葉片 2 個
    `DataRow`+`StatusPill` 疲勞警報 badge（0-4 級對應 `ok/info/warn/amber/danger`
    tone，中英文標籤對齊 `data_broker.py::alarm_names`）、RUL 倒數
    （`formatRul()` 把小時數換算成「年+月」/「月+日」/「日」，-1 或缺值顯示
    `—`，<1 年 warn、<30 天 alert；未滿 24 小時顯示「0天」為已知顯示粒度限制，
    已加註解說明）。
  - 新增純函式 `fatigueAlarmInfo()`/`formatRul()`（同檔案內，非跨檔匯出，因僅此
    一處消費）；`fatigueAlarmInfo()` 對輸入值 `Math.round` + clamp 到 [0,4] 後才
    當陣列索引（見下方 Review，code review must-fix）。
  - i18n（zh/en，沿用既有 `tr()` pattern）。
- **Acceptance**：
  - simulator 模式下 RUL/警報/累積損傷比例即時隨 `scadaTags` 更新（資料流已由既有
    WS/REST 管線保證，未額外驗證故障注入的長時間累積測試——見下方誠實揭露）。
  - 4/5 級警報 badge tone/標籤與 `fatigue_model.py::_damage_to_alarm` 語意一致。
  - 既有 8 個明細 tab、既有 `fatigue` tab 內容（載荷力矩/DEL/發電時數）零 regression。
- **測試**：`frontend/components/__tests__/TurbineDetail.test.tsx` 最終新增
  **9 測**（review 前 6 測 + review 後補 3 測）：無 scadaTags 預設正常/RUL `—`；
  警報等級中英標籤；跨年 RUL 換算；`rulHours=-1` 顯示 `—` 而非負數；累積損傷
  百分比換算；lang=en 全英文；**非整數/超出範圍警報等級 clamp+round 不拋錯**
  （code review must-fix 的 regression test）；負數警報等級 clamp 到 0；
  `rulHours` 介於 0-24 小時顯示「0天」的已知行為 pin 測試。皆
  mutation-verified（`git stash` 還原元件本體，確認新測試如預期全部 fail/
  crash，`stash pop` 還原；must-fix 那條精準重現 reviewer 回報的
  `TypeError: Cannot read properties of undefined (reading 'tone')`）。
  frontend 1477→**1486 passed**（+9，70 files 不變，零 regression）；tsc 0；
  build OK。backend 未動，1295 passed（7 skipped, 1 xfailed）不變。
- **誠實揭露 / 未驗證範圍**：①未實測「故障注入後 alarm badge 從 0 級隨時間累積升級
  到 4 級」的完整長時間 e2e 流程——`fatigue_model.py` 的損傷累積速率在 simulator
  1x 時間尺度下需要數小時模擬時間才會明顯變化，本次僅以 mock `scadaTags` 值驗證
  「給定等級 → 對應顯示正確」，未驗證「模擬過程中等級如何隨時間演變」這條路徑
  （母 issue acceptance 原文「故障注入時 alarm badge 會升級」嚴格來說未完整驗證，
  只驗證了顯示層邏輯，不是端到端物理模擬）。②RUL 觸發時間軸（母 issue 提到的
  「觸發時間軸」）未實作，只有當下瞬時值。③「負數警報等級 clamp 到 0」那條測試
  對修正前的舊碼其實也會通過（舊版三元判斷式對超出範圍值本就 fallback 到 0，只有
  「範圍內但非整數」才會踩雷）——誠實記錄：這條測試對舊碼而言不是 bug-pinning，
  是替未來重構留的防禦性回歸測試，非本次 review 抓到的真實 bug 症狀。
- **Reference**：
  - `modules/monitoring/simulator/physics/fatigue_model.py:311-330`（damage/alarm/RUL
    計算邏輯）
  - `modules/monitoring/simulator/physics/turbine_physics.py:891-893`（寫入 scada dict）
  - `modules/monitoring/server/data_broker.py:88-208`（`_sim_output_to_reading`，
    `scadaTags=scada` 完整透傳）、`data_broker.py:899-930`（既有 fatigue alarm
    history event 邏輯，供未來 Part B 觸發時間軸參考）
  - 詳見 `work-logs/2026-09/2026-09-28-rul-fatigue-alarm-frontend.md`

---

### WMOM-20260929-01 — `EventComparisonView` 事件類型篩選缺 `fatigue` 選項 + 徽章色

- **Status**: done（2026-09-29，autonomous session）
- **Milestone**: M5 並行 / 技術債（`WMOM-20260928-05` code review nice-to-have follow-up）
- **背景**：後端會記錄 `event_type="fatigue"`，`HistoryPage` 已於 -05 補齊，但情境/多機
  事件比較面板 `EventComparisonView.tsx` 的 Select 只有 fault/fault_lifecycle/grid/state/
  operator/wind，無法單獨篩疲勞事件；`eventTone` 對 fatigue 落入 `muted`，與 HistoryPage 的
  `danger` 不一致。
- **完成**：Select 新增「疲勞 / Fatigue」；`eventTone` fatigue → `danger`。新增 2 測
  （選項存在、選取後 compare 請求帶 `event_type=fatigue`），mutation-verified（還原元件本體
  → 2 測 fail）。frontend 1490→1492；backend 未動。
- **未保護**：徽章 tone 無測試斷言（StatusPill tone 為樣式，僅原始碼層級把關）。

### WMOM-20260928-05 — `HistoryPage.tsx` 事件類型登記表遺漏 `fatigue`/`fault_lifecycle`（真實後端事件整組隱形）

- **Status**: done（2026-09-28 完成，第二十二個 autonomous session）
- **Milestone**: M5 並行（RAG demo 事件可追溯性）/ 技術債
- **Priority**: medium（真實資料在 UI 隱形，非單純顯示瑕疵）
- **Owner**: Claude (autonomous worker, session 2026-09-28)
- **背景**：接續前一 session（`WMOM-20260505-25-a`）盤點 fatigue 資料流時，順藤摸瓜檢查
  `modules/monitoring/server/data_broker.py`：確認後端會記錄 `event_type="fatigue"`
  （疲勞警報升降級，`_record_fatigue_alarm_events` 內邏輯）與 `event_type="fault_lifecycle"`
  （故障開始/階段轉換/結束）兩種真實 history event，且 `GET /api/turbines/{id}/history`
  端點本就把 `events` 陣列完整回傳給前端（API 無需改動）。但 `frontend/components/
  HistoryPage.tsx` 的事件類型登記表 `EVENT_TYPES` 只認得 `grid/fault/operator/wind/state`
  五種；`visibleEvents` 的 filter 邏輯 `enabledEventTypes[e.event_type] ?? false` 對這兩型
  因從未登記進 `Record<EventType, boolean>` 而恆為 `undefined ?? false`——無論使用者怎麼調
  篩選 toggle，這兩種真實後端事件永遠從事件紀錄清單、圖表 `ReferenceLine` 標記、事件詳情
  面板整組消失，等同資料存在但 UI 永遠看不到，且無任何錯誤訊息提示（靜默失效）。
  全庫 `grep -rn 'event_type="'` 核對確認後端僅記錄 `fatigue/fault/fault_lifecycle/grid/
  operator/state/wind` 七種，登記表補齊後即涵蓋全部。
- **Deliverable**：`frontend/components/HistoryPage.tsx` 五處既有查表結構（`EVENT_TYPES`
  常數陣列、`eventTone()`、`EVENT_HEX`、`eventTypeLabel()` zh 分支、`enabledEventTypes`
  初始 state）各自補上 `fatigue`（tone=`danger`）/`fault_lifecycle`（tone=`muted`，
  review 後由初版 `warn` 修正，見下方 Review）兩個 entry，純粹補既有 pattern 的查表項，
  不新增邏輯分支、不動後端。
- **Acceptance**：
  - 兩型事件出現在事件紀錄清單，可點擊查看詳情（title/detail/payload）
  - 各自篩選 toggle 可獨立開關，不影響其餘既有 5 型
  - 既有 5 型行為/測試零 regression
- **測試**：`frontend/components/__tests__/HistoryPage.test.tsx` 新增 4 測（事件清單渲染
  兩型 title、詳情面板顯示中文 label 與 detail、`fatigue`/`fault_lifecycle` 各自 toggle
  獨立關閉互不影響），皆 mutation-verified（`git stash` 暫存 `HistoryPage.tsx` 本體、
  保留測試檔案，重跑確認 4 測如預期全部 fail、既有 23 測仍過，`stash pop` 還原後 27 測
  全過）。frontend 1486→**1490 passed**（70 files 不變，零 regression）；tsc 0；build OK。
  backend 未動，1295 passed（7 skipped, 1 xfailed）不變。
- **Review**：code-reviewer subagent（獨立 async review）：Approve，0 must-fix，
  3 should-fix + 3 nice-to-have，獨立重跑測試與 mutation-verify 完全重現、獨立
  re-grep 確認無第 6 個查表遺漏點。①work-log 對 `fault_lifecycle` `end_timestamp`
  的聲稱不準確已更正（其「start」事件故障清除時會被 `storage.py::close_open_events()`
  回填 `end_timestamp`，跟 `fatigue` 不同）；②`fault_lifecycle` 與 `fault` 共用
  `warn` tone 在徽章上撞色，已改 `muted` 修復；③`fatigue` tone 對所有嚴重度一律
  `danger`、未依 `payload.toLevel` 分級（跟 `TurbineDetail.tsx::FATIGUE_ALARM_LEVELS`
  的分級邏輯不完全一致，初版「保持跨頁一致」措辭過度宣稱已更正），reviewer 認同
  這需要改 `eventTone()` 簽名才能拿到 payload，超出本次刻意收斂範圍不強制修，列
  follow-up（見下方）。修復 should-fix #2 後重新跑 `npx vitest run
  components/__tests__/HistoryPage.test.tsx` 27 passed、`npx tsc --noEmit` 0 error。
- **Follow-up（未在本 issue 處理，供後續 session 接手）**：
  1. `frontend/components/HistoryPage.tsx::eventTone()` 的 `fatigue` 分支依
     `payload.toLevel` 分級（比照 `TurbineDetail.tsx::FATIGUE_ALARM_LEVELS`
     `ok/info/warn/amber/danger` 五級），需先把簽名從 `(et: string)` 改成能拿到
     完整事件物件。
  2. `frontend/components/EventComparisonView.tsx::eventTone()`（第 32-39 行，情境
     比較路徑，獨立一份查表、非本次 diff 觸碰）已有 `fault_lifecycle` 但漏了
     `fatigue`（fallback `muted`），且該檔 `Select` 篩選選項清單（約第 176-186 行）
     缺 `fatigue` 選項，無法單獨篩選。
  3. 圖表 `ReferenceArea` 色帶目前只認 `grid`/`wind`；`fault_lifecycle` 的
     `end_timestamp`（見上方 Review）具備真實區間語意，可考慮加入色帶渲染。
  4. `eventTypeLabel()` 英文分支技術債（全部 7 型皆是，非本次引入）：
     `EventComparisonView.tsx` 已有 `u('Fault lifecycle', '故障生命週期')` 可抄，
     一次補齊成本低。
- **Reference**：
  - `modules/monitoring/server/data_broker.py:895-925`（`fatigue` event 記錄邏輯）、
    `data_broker.py:839-891`（`fault_lifecycle` event 記錄邏輯）
  - `modules/monitoring/server/routers/turbines.py:163`（`get_turbine_history` 回傳
    `events` 陣列，API 本身無需改動）
  - 詳見 `work-logs/2026-09/2026-09-28-history-page-event-types.md`

---

### WMOM-20260505-26 — SCADA tag 深度擴充（protection / cooling loop / converter internal / service-state）

- **Status**: done（2026-12-06，DEC-20261206-02：範圍縮成真實 Z72 tag 清單裡有的 8 個——變頻器狀態 4 個、併網側電流 3 個、電網頻率；真實 PLC 沒有的 tag 不自創。合約 1.8。work-log `2026-12-06-relays-tags-tooth-defect.md`）
- **Milestone**: M3 後續 / M5 RAG 之前必須做
- **Priority**: medium（P1 — M5 RAG 警報多樣性的素材庫）
- **Estimate**: 3-5 工作天（可拆 4 個 sub-issue 分批）
- **Source**: `docs/physics_model_status.md` §3.5「Expanded SCADA Tag Set」
- **Description**:
  目前 104 SCADA tags 多在感測層（風速 / 溫度 / 振動 / 載荷）。M5 RAG demo 要對應 Z72 手冊的警報碼（數百條），但現況只有 ~20 種警報事件可觸發，警報 → 手冊 retrieval 的 demo 廣度不夠。
- **Deliverable**:
  - **Protection 層**：grid breaker status / under-voltage relay / over-current trip / earth fault relay / phase loss（5-8 tags）
  - **Cooling loop 深度**：3-way valve position / heat exchanger ΔT / coolant flow per branch / pump RPM / accumulator pressure（5-8 tags）
  - **Converter internal**：DC link voltage / IGBT junction temp / firing angle / harmonic distortion / common mode voltage（5-8 tags）
  - **Service / Maintenance state**：service mode flag / lockout-tagout state / manual override active / calibration mode / firmware version（4-6 tags）
  - 對應 OPC suffix 對齊 Bachmann Z72 命名規則
  - 寫進 `scada_registry.py` `_TAGS` + `turbine_physics.py::step()` 輸出
  - 物理耦合：能由現有 fault scenario（converter_cooling_fault / generator_overspeed / hydraulic_leak 等）自然觸發，不要手刻 mock
- **Acceptance**:
  - SCADA tag 從 104 擴到 ~125-130
  - 既有 18/21 quality check 不被破壞
  - 至少 5 條新 tag 能在 fault scenario 下看到變化
- **Reference**:
  - `docs/__Z72UserManual.pdf`（M5 餵 RAG，要先確認 tag 名稱對得上）
  - `docs/1040610-Z72_PLC_OPC_TAG_1040510.xlsx`
- **🟡 待劉老師核准的降低版子項提案（`WMOM-20260928-03`，2026-09-28 第十九個
  autonomous session 草擬，尚未開工）**：
  - **背景**：連續 2 個 session（`WMOM-20260928-01`/`-02`）判定「Service /
    Maintenance state」子項要求與母 issue acceptance「5 條新 tag 於 fault
    scenario 下變化」矛盾——這類 tag 是操作/管理狀態非感測讀數，本質上不會
    因物理故障變化，屬於會引入設計歧義的工作，未自行開工。本次實地查證程式碼
    後發現母 issue 描述已過時：`WSRV_SrvOn`（service mode flag）**已存在**
    於 [`scada_registry.py:420`](modules/monitoring/simulator/physics/scada_registry.py#L420)，
    由 `turbine_physics.py` 的 `self.service_mode` 真實狀態驅動；`operator_stop`
    （[`turbine_physics.py:294`](modules/monitoring/simulator/physics/turbine_physics.py#L294)）
    與 `tur_state==7`（emergency stop，
    [`turbine_physics.py:377`](modules/monitoring/simulator/physics/turbine_physics.py#L377)）
    亦是既有真實狀態但未單獨暴露成 tag，可分別對應「manual override active」
    「lockout-tagout state」。`calibration mode`/`firmware version` 則在現有
    程式碼零命中，無真實狀態可映射。
  - **提議新開 `WMOM-20260505-26-a`**（只做 `WSRV_ManualOverride` +
    `WSRV_LockoutState` 兩個新 tag，**不含** calibration mode / firmware
    version）：
    - Deliverable：兩個新 tag 對齊既有 `WSRV_*` 命名慣例，分別映射既有真實
      `operator_stop` / `tur_state==7` 狀態，寫入 `scada_registry.py` `_TAGS`
      + `turbine_physics.py::step()` 輸出（比照 `WSRV_SrvOn` 既有寫法）。
    - 提議的降低版 acceptance（只取代母 issue「5 條新 tag 於 fault scenario
      下變化」這一條，僅對此子項適用，母 issue 其餘 3 類 acceptance 不變）：
      ① 兩個新 tag 註冊在 `scada_registry.py`，schema/type/subsystem 正確；
      ② tag 值須直接映射既有真實狀態，不得手刻新的獨立布林旗標；
      ③ 整合測試證明呼叫既有真實控制路徑（`cmd_stop()`/`cmd_start()`/
      `cmd_emergency_stop()`）時對應 tag 值同步翻轉；④ 18/21 quality check
      不被破壞。
    - `calibration mode`/`firmware version` 留在母 issue 範圍內不動，未來
      若劉老師認為需要可另立提案（需先設計一套全新觸發機制或接受純靜態常數）。
  - ✅ **2026-10-06 劉老師核准，`WMOM-20260505-26-a` 已同日完成**（見下方條目）。
  - ~~**給劉老師的問題（可一行回覆）**：是否核准開 `WMOM-20260505-26-a`？~~
    核准後下個 autonomous session 可直接單 session 完工，範圍/acceptance 已
    無歧義。
  - 詳見
    `work-logs/2026-09/2026-09-28-scada-26-service-maintenance-subscope-proposal.md`。

---

### WMOM-20260505-26-a — Service/Maintenance state 降低版子項：`WSRV_ManualOverride` + `WSRV_LockoutState`

- **Status**: done（2026-10-06）
- **Milestone**: 同母 issue `WMOM-20260505-26`（M3 後續 / M5 RAG 素材）
- **Priority**: medium
- **Owner**: Claude (autonomous worker, session 2026-10-06)
- **核准**：劉老師 2026-10-06 於 session 內回覆「可以採納」（同時核准 `-25` Part B/C）。
- **Deliverable**（依 `WMOM-20260928-03` 提案範圍，不含 calibration mode / firmware version）：
  - `modules/monitoring/simulator/physics/scada_registry.py`：新增 `WSRV_ManualOverride`
    （人工操作停機中）、`WSRV_LockoutState`（緊急停機狀態）兩個 `SINT16` 0/1 tag。
  - `turbine_physics.py::step()`：直接映射 `self.operator_stop` / `self.tur_state == 7`，
    無新旗標；兩 tag 加入 `_integer_tags`（不加 sensor 雜訊）。
  - `server/routers/export.py`：歷史 CSV 匯出欄位加入兩 tag。
  - `docs/API_GUIDE.md`：SCADA tag 數 109→111、WSRV 列 1→3。
- **Acceptance（降低版，劉老師核准）**：① registry schema 正確 ✅ ② 直接映射既有真實狀態 ✅
  ③ 整合測試證明 `cmd_stop()`/`cmd_start()`/`cmd_reset()`/`cmd_emergency_stop()` 與引擎層故障
  跳機路徑下 tag 同步翻轉 ✅ ④ data quality 不被破壞（`examples/data_quality_analysis.py`
  20 通過/0 待改善，與 main 報告一致）✅
- **測試**：`modules/monitoring/tests/test_scada_service_state_tags.py` 10 測。mutation 驗證：
  移除 `_integer_tags` 項目→6 fail；映射改成常數/service_mode→5 fail；還原 registry→2 fail；
  還原 export.py→1 fail。
- **已知語意限制（code review should-fix，已在 registry 註解標明）**：
  - `WSRV_LockoutState` 鏡射 `tur_state==7`，**非 latched lockout**；故障持續時 state 在 7↔3
    間擺盪，tag 也隨之擺盪。label 因此定為「Emergency Stop State / 緊急停機狀態」而非「閉鎖」。
    若要真正 latch-until-reset 的 LOTO 語意需另開 issue（要新增狀態，違反本子項 acceptance ②）。
  - 兩個 OPC 名稱（`WSRV.Z72PLC__UI_Srv_State_ManualOverride` / `_Lockout`）為 simulator-only
    placeholder，Bachmann Z72 tag 表無對應項；`opc_adapter.py` 用自己的 `TAG_MAPS`，不讀 registry，
    故 live 模式不受影響。
- 詳見 `work-logs/2026-10/2026-10-06-scada-service-state-tags.md`。

---

### WMOM-20260505-27 — 保護電驛協調模型（51 / 27 / 59 / 81）

- **Status**: done（2026-12-06，DEC-20261206-02：`protection_relay.py` 的 27 / 59 / 81 / 51＋後備 51B，取代原本的累加器；事件碼用真實的 ARU 碼 481 / 482 / 475 / 476 / 489 / 465；電驛狀態 tag 不對外；`grid_protection_trip` 不另外登記成故障情境——電網擾動是風場事件）
- **Milestone**: M3 後續 / 也可 park 到 M5 後
- **Priority**: medium-low（P2 — academic paper 章節價值高，demo 直接價值中等）
- **Estimate**: 1-2 週
- **Source**: `docs/physics_model_status.md` §2.5「Still missing: protection coordination relay model」
- **Description**:
  既有 LVRT/HVRT envelope 是 ride-through curve 的 envelope 判定，沒有真實的保護電驛動作邏輯。發 paper 給 Applied Energy 的「grid integration」章節時，這層是 reviewer 通常會問的細節。
  四類保護電驛：
  - **51（過電流時間反延時）**：I × t curve，極反延時 / 一般反延時 / 中反延時
  - **27（低電壓）**：V < threshold + delay
  - **59（過電壓）**：V > threshold + delay
  - **81（頻率異常）**：df/dt + f range（U/F + O/F）
- **Deliverable**:
  - `simulator/physics/protection_relay.py`：4 個 relay class + coordination logic（main + backup + 動作時間 selectivity）
  - 與 `electrical_model.py` 串接：relay 動作 → trigger trip event → cascading 到 turbine state machine 的 emergency stop
  - 6-10 條新 SCADA tag（relay status / pickup current / trip count / last trip time）
  - 至少 3 個 demo grid event 能跑通（distant fault / nearby short circuit / frequency excursion）
  - 對應 fault scenario 至少 1 個（grid_protection_trip）
- **Acceptance**:
  - 4 relay 都有單元測試（依賴 -23 測試骨架）
  - 與 IEC 60255 / IEEE C37.112 inverse-time curve 標準對得上（不要求 bit-perfect）
  - 至少 2 種 selectivity 場景能驗證（main 先動 vs backup 接手）
- **Reference**:
  - IEC 60255 / IEEE C37.112（inverse-time overcurrent curve）
  - `simulator/physics/electrical_model.py` LVRT/HVRT 段是 baseline

---

### WMOM-20260505-28 — 單齒 pitting / spalling defect signature

- **Status**: done（2026-12-06，DEC-20261206-03：模型層＋`PUT /api/faults/gear-tooth-defect`，只對有齒輪箱的機型；Z72 是直驅，不登記成故障情境，等機型設定檔 WMOM-20261202-03）
- **Milestone**: park 到 M5 後（學術強化用）
- **Priority**: low（P2 — paper value 高，商業 demo value 低）
- **Estimate**: 1 工作週
- **Source**: `docs/physics_model_status.md` §2.2「Still missing: per-tooth pitting/spalling frequency model (individual tooth defect)」
- **Description**:
  目前 #76 已有 GMF + sideband + tooth wear scalar（aggregate），缺單顆齒缺陷的窄頻譜訊號。診斷論文裡軸承 BPFO/BPFI 已建（#58），齒輪單齒 defect 是配對的另一面。
- **Deliverable**:
  - `simulator/physics/drivetrain_model.py`：擴充 `tooth_defect` state（哪一階 / 哪一顆 / 缺陷嚴重度）
  - 對應頻譜 signature：GMF × shaft frequency 的 modulation pattern + envelope demodulation 可觀察的衝擊
  - 新 fault scenario：`gear_tooth_defect`（從 baseline 幾乎看不到，到 severe 時 GMF sideband 大幅升起 + crest factor 異常）
  - 1-2 條新 SCADA tag（`WDRV_TthDefSev` / `WDRV_TthDefHs`）
- **Acceptance**:
  - test_drivetrain.py 覆蓋（依 -23）
  - 與既有 11 fault scenario 相容（不破壞 fault_engine 邏輯）
  - 故障注入後 frontend SpectralAlarmPanel（依 -25）能看到 GMF 區段升起
- **Reference**:
  - Randall 2011 *Vibration-based Condition Monitoring* §6.4
  - 既有 #76 / #58 GMF sideband 為 baseline

---

## UX / Frontend revamp

### WMOM-20260507-01 — 前端 UI 改版（A · Calm Operator + 雙主題）

- **Status**: done（2026-05-07 完成）
- **Milestone**: M1 並行（前端基礎設施，不卡 M3 frontend issue -19/-20/-25）
- **Priority**: medium（劉老師對外 demo 與第一個客戶接觸需要更專業的視覺語言）
- **Estimate**: 1 工作天 → **實際 1 個 session**
- **Owner**: Claude (session 2026-05-07)
- **Source**: 劉老師提供 `WMOM 介面改版交接書.md` + `app/VA.jsx` design canvas（A · Calm Operator 風格 — 鼠尾草綠＋暖米白／雜誌式排版）
- **Description**:
  既有 frontend 是 dark cyan + Tailwind + Orbitron 風（從 digiWindTurbine 繼承），對運維廠商管理層而言過於「實驗室感」、與 v0.8.1 商業化定位不符。改版按交接書規範替換成：
  1. **220px 左 Sidebar**（5 主頁 nav + 工具區 secondary）取代頂部 header
  2. **雙主題系統**：日（鼠尾草綠 #3F6B53 + 暖米白 #F5F2EA）/ 夜（翡翠玻璃 #3DDC97 + 深森林 #0E1815）— 全元件走 theme palette，不寫死 hex
  3. **字型**：DM Serif Display（H1 38px）+ Manrope（內文）+ JetBrains Mono（數字 / SCADA tags）
  4. **5 大頁面重畫骨架**：FarmOverview / TurbineDetail / MaintenanceHub / CostPage / HistoryPage（按交接書 §4 規格）
  5. **保留全部 API / hooks 不動**：`useMockTurbineData` / `useRealtimeData` / `useMaintenanceData` / `useCostData` / `useI18n` / `useSettings` 全不動，OperatorControl 6 指令、AI fault diagnosis、Dispatch 流程、CSV 匯出、事件比較、4 個 cost endpoint 完全保留
- **Deliverable**:
  - `frontend/theme/` — `themes.ts`（兩套 palette）+ `ThemeProvider.tsx`（Context + localStorage + `data-theme` 同步）
  - `frontend/components/ui/` — `Card / Btn / PageHeader / StatusPill / Stat / Logo / NavIcon / Sidebar / BigChart / MiniSparkline / HealthBar / Field / Input / Select / ReadOnlyBox`（10 個共用元件 + index）
  - `frontend/App.tsx` — 重寫成 sidebar layout，包 ThemeProvider，保留所有 modal 與 view state
  - `frontend/components/{FarmOverview, TurbineDetail, MaintenanceHub, CostPage, HistoryPage}.tsx` — 5 大頁面照交接書規格重寫
  - `frontend/components/{FaultInjectionPanel, SettingsPage, DispatchModal, WorkOrderDetailModal, FarmSelector, TrendChartPanel, EventComparisonView}.tsx` — 沿用功能、套新樣式
  - `frontend/index.html` — 加 DM Serif / Manrope / JetBrains Mono CDN；移除 Tailwind CDN（已無使用）；CSS variable 預設值
  - 刪除 6 個孤兒：`DataCard / Gauge / StatusIndicator / MiniTrendChart / FarmTrendChart / icons.tsx`（被新 ui 元件取代）
- **驗收**：
  - ✅ `npx tsc --noEmit` 0 錯誤
  - ✅ Vite dev server 跑在 `http://127.0.0.1:5179/` 全 page module 200，5 大頁 + faults / settings 全可開
  - ✅ 劉老師於 5179 視覺 review 確認 OK（2026-05-07 截圖）
  - ✅ 響應式 grid 1280+ 4 欄 / 1024–1279 3 欄 / 1023– 2 欄 / 768– sidebar 收漢堡
  - ✅ 主題 ☀/☾ + EN/中切換寫 localStorage、reload 後狀態保留
  - ✅ 所有按鈕 `aria-label`、主題切換 `aria-pressed`
- **Decision**:
  - **Tailwind 全退**：原本規劃保留作 layout utility，但實作後發現所有 new code 都走 inline style + theme palette，Tailwind CDN 變成 dead weight，順手移除
  - **recharts 保留 in HistoryPage / CostPage / TrendChartPanel**：互動需求高（hover、zoom、reference line）走 recharts；overview / cost KPI 的趨勢圖改 SVG（跟 VA.jsx 一致）
  - **Faults / Settings 入 sidebar secondary group**：交接書 §6 only 列 5 主頁，但實際還是要保留入口；放在「工具」分組下方，與主題切換並列
- **Intentional placeholders（不是 bug，刻意保留）**：
  以下 7 個 PageHeader 按鈕**有 UI 但無 onClick**，作為設計稿視覺鷹架保留，等對應 API / 流程確定再逐步補上。劉老師 2026-05-07 確認「保留就好，之後一個一個補功能」。
  追蹤清單見 → `WMOM-20260507-02`。
  | 頁面 | 按鈕 | 設計稿來源 | 真實對應 |
  |---|---|---|---|
  | 維護中心 | `+ 新工單` | VA.jsx §4.3 | 風機細節 → AI 診斷 → 派遣技師（既有 dispatch flow） |
  | 風場總覽 | `匯出` / `+ 新報告` | VA.jsx §4.1 | `匯出` 可接 `/api/export/snapshot`；`+ 新報告` 暫無 API |
  | 風機細節 | `限載` / `停機` / `安排檢查` | VA.jsx §4.2 | 同頁右側「操作控制」卡片有完整 6 指令（重複入口） |
- **Reference**:
  - `docs/design/2026-05-07-ui-source/WMOM 介面改版交接書.md`（2026-05-12 歸檔保存）
  - `docs/design/2026-05-07-ui-source/app/VA.jsx`、`data.js`（design canvas）
  - `work-logs/2026-05/2026-05-07-ui-revamp-calm-operator.md`

---

### WMOM-20260507-02 — PageHeader placeholder 按鈕逐步補功能

- **Status**: done（2026-09-25 全部 6 個 sub-task a-f 完成，autonomous session 收尾 d）
- **Milestone**: 不卡 M2-M5 主線，可隨時挑著補
- **Priority**: low（UX polish；功能都可在 detail 頁完成）
- **Estimate**: 每個 0.5-2h，依 API 是否存在
- **Source**: WMOM-20260507-01 改版時依設計稿放上 UI 但無 handler
- **Description**:
  改版時依 VA.jsx 設計稿放了 7 個 PageHeader 裝飾按鈕，劉老師 2026-05-07 決定 placeholder 保留、之後逐項補功能。本 issue 作為清單追蹤；每個 sub-task 完成時直接打勾並 commit。
- **Sub-tasks**（按好做順序排）：
  - [x] ~~**a. 風場總覽 `匯出`**~~ — ✅ 2026-09-23 完成（WMOM-20260923-07）。`handleExportSnapshot`
    走 `authFetch` 打 `GET /api/export/snapshot`（後端 `require_authenticated()` 閘門，沿用既有
    `downloadBlob` 工具 + `Btn` `loading` state），成功以 Blob 觸發下載
    `farm-snapshot-{YYYY-MM-DD}.json`、失敗僅 `console.error`（沿用劉老師 2026-05-07 決定，不彈
    alert）。新增 4 測（happy path / auth header / loading 態 / 失敗態），皆 mutation-verified。
  - [x] ~~**b. 風機細節 `停機`**~~ — ✅ 2026-09-23 完成（WMOM-20260923-09）。`handleHeaderStop`
    走 `authFetch` 直接呼叫 `POST /api/control/command { command: 'stop' }`；同一次順帶修復
    `OperatorControlCard` 4 處既有 `fetch` 缺口（改 `authFetch`，該卡片指令端點皆
    `SUPERVISOR`-only 寫入）。新增 7 測皆 mutation-verified。
  - [x] ~~**c. 風機細節 `限載`**~~ — ✅ 2026-09-25 完成（**WMOM-20260925-02**）。`CurtailModal`
    inline modal（比照 `CreateFarmModal` 慣例）收 kW 值 → `authFetch POST /api/control/
    curtail`；PageHeader「限載」鈕是右欄 `OperatorControlCard` 限載輸入的重複入口，比照
    sub-task b 先例。新增 8 測皆 mutation-verified。
  - [x] ~~**d. 風機細節 `安排檢查`**~~ — ✅ 2026-09-25 完成（**WMOM-20260925-05**）。
    `TurbineDetail.tsx` header『安排檢查』鈕接上 `onNavigateInspection(turbine.name)`，
    導覽到 `/admin/workflow` 定檢計畫頁籤並預先過濾該風機；新增 `InspectionScheduleListPanel`
    + `CreateInspectionScheduleModal` + `InspectionScheduleDetailModal` 三支元件 +
    `useInspectionSchedules` hook + `inspectionScheduleService.ts` client，接上
    `WMOM-20260505-22` 後端 7 endpoints。新增 66 測皆 mutation-verified。
  - [x] ~~**e. 維護中心 `+ 新工單`**~~ — ✅ 2026-09-25 完成（**WMOM-20260925-03**）。
    `NewWorkOrderModal`（比照 `CurtailModal`/`DispatchModal`/`CreateFarmModal` 慣例）：
    選風機（新增 `turbines` prop）+ 描述 + 選技師（僅列 `ON_DUTY`）→ 既有
    `maintenanceData.createWorkOrder` 打 `POST /api/maintenance/work-orders`。新增
    11 測皆 mutation-verified（含 code review 抓到的技師過期選取校驗）。
  - [x] ~~**f. 風場總覽 `+ 新報告`**~~ — ✅ 2026-09-25 完成（**WMOM-20260925-04**）。
    **刻意偏離原文「開 modal 選報告類型」寫法**：`/admin/reports`
    （`ReportsPage.tsx`，M4 `WMOM-20260509-09` 早已完整實作 monthly/annual 兩 tab +
    HTML preview + PDF 下載）已涵蓋所需功能，重造 modal 只是功能較弱的重複子集。改把
    按鈕接到既有頁面導覽（`onClick={onNavigateReports}` → `App.tsx`
    `handleNavSelect('reports')`，與 sidebar nav 同路徑）。新增 2 測皆
    mutation-verified。
- **Deliverable**:
  - 每完成一項，更新本 issue checkbox + commit 訊息帶 `feat(#WMOM-20260507-02): wire {sub-task name}`
  - 全勾完後本 issue close
- **Decision**:
  - 不要把這些按鈕通通砍掉重畫（會破壞跟設計稿的對齊）
  - 不要做「dummy alert / TODO 訊息」假裝有功能（劉老師 2026-05-07：「沒作用沒關係，開發階段」）

---

### WMOM-20260925-04 — `FarmOverview.tsx` header『+ 新報告』鈕接線（WMOM-20260507-02 sub-task f）

- **Status**: done（2026-09-25 完成，autonomous session）
- **Milestone**: 不卡 M2-M6 主線，可隨時挑著補
- **Priority**: low（UX polish；報告本身已可透過側邊欄 `Reports` nav 項目完整使用，本
  issue 只補風場總覽 PageHeader 這個「快捷入口」）
- **Estimate**: 2-3h（issue 原估）；實作 30 min（判定不需重造 modal，比原估快很多）
- **Source**: `WMOM-20260507-02` sub-task f，autonomous session 認領
- **Description**:
  `frontend/components/FarmOverview.tsx` PageHeader actions 的「+ 新報告」鈕（約
  698 行）目前是零功能 placeholder（`<Btn variant="primary"
  ariaLabel={tr('New report', '新報告')}>`，無 `onClick`）。issue 原文建議「開 modal
  選報告類型（月報 / 年度預算 / custom range）」。認領前依 issue 建議先讀
  `modules/reporting/routers/reporting_router.py` 摸清可選類型（`GET /templates`
  回傳僅 2 種：`monthly_v1`/`annual_budget_v1`，無 custom range 支援），並發現
  `frontend/components/reporting/ReportsPage.tsx`（`/admin/reports`，M4
  `WMOM-20260509-09` 早已完整實作）**已是齊全功能頁**：monthly/annual 兩 tab、各自
  串好 `useReports` hook → 對應後端端點，含 HTML preview + PDF 下載。
- **Decision（刻意偏離 issue 原文）**：
  不重造一個功能較弱的子集 modal，改把「+ 新報告」鈕接到既有頁面導覽——`App.tsx`
  既有 `handleNavSelect('reports')`（sidebar nav 點擊也是呼叫它，對 `id='reports'`
  只會 `setView('reports')`，不觸發 `selectedTurbine` 相關副作用，讀過定義確認安全）。
  這是本次刻意偏離 issue 原文寫法的設計決策：**明確記錄於此，避免未來 session
  誤讀「開 modal」字面描述而重複開工**——`WMOM-20260507-02` sub-task f 視為已完工，
  不是「還沒做」。非架構層級變動（純 UI 路由選擇），未寫入
  `docs/product/decision_log.md`。
- **Deliverable**:
  - `FarmOverviewProps` 新增必填 prop `onNavigateReports: () => void`（比照
    `onSelectTurbine` 既有必填慣例）
  - 「+ 新報告」`Btn` 補上 `onClick={onNavigateReports}`
  - `App.tsx` `<FarmOverview>` 呼叫點補
    `onNavigateReports={() => handleNavSelect('reports')}`
  - `FarmOverview.test.tsx` 新增測試覆蓋點擊「+ 新報告」呼叫 `onNavigateReports`
    （zh/en aria-label 各一）
  - 完成後本 issue 標 done + 回頭勾選 `WMOM-20260507-02` sub-task f
- **Completion summary**:
  - ✅ `onNavigateReports` prop 新增 + 接線完成，`App.tsx` 補呼叫點
  - ✅ 新增 2 測（zh「新報告」+ en「New report」aria-label 點擊各一），皆
    mutation-verified（移除 `onClick` → 兩測如預期 fail `expected "spy" to be
    called 1 times, but got 0 times`，`cp` 備份 + md5sum 核對還原）
  - ✅ backend 未動 1103 passed 不變；frontend tsc 0、1286→1288 passed（60 files，
    +2 新測，零 regression）、build OK
  - ✅ code-reviewer subagent review：**Approve，0 must-fix，0 should-fix**。
    獨立核對：`onNavigateReports` 必填 prop 設計與 `onSelectTurbine` 慣例一致且
    `FarmOverview` 全站僅一處 render 呼叫點（tsc 已守住漏傳風險）；
    `handleNavSelect('reports')` 對 `selectedTurbine` 無副作用、行為與 sidebar nav
    完全一致；新測試非同義反覆（讀原始碼確認「+ 新報告」鈕在 cards/table 兩模式下
    皆只渲染一次，無 ambiguous match 風險）；`ReportsPage` 目的地本身不依賴
    `selectedTurbine`/route params，導頁乾淨無副作用。reviewer 額外提醒本次「導向
    既有頁面而非開 modal」的決策溝通風險為真實存在，已於本 issue + work-log 明確
    記錄化解（見上方 Decision 段落）。
  - ✅ `WMOM-20260507-02` 清單至此僅剩 sub-task d（依賴 `WMOM-20260505-22`
    `inspection_schedule` 尚未做，持續卡著）
- **Files changed**:
  - `M frontend/components/FarmOverview.tsx` — 新增 `onNavigateReports` prop + `onClick` 接線
  - `M frontend/App.tsx` — `FarmOverview` 呼叫點補 `onNavigateReports`
  - `M frontend/components/__tests__/FarmOverview.test.tsx` — +2 測 + helper 擴充
- **Reference**: `WMOM-20260507-02`、`WMOM-20260925-03`（modal 慣例先例，本次刻意
  不採用）、`WMOM-20260509-09`（`ReportsPage` 原始實作）

---

### WMOM-20260925-03 — `MaintenanceHub.tsx` header『+ 新工單』鈕接線（WMOM-20260507-02 sub-task e）

- **Status**: done（2026-09-25 完成，autonomous session）
- **Milestone**: 不卡 M2-M6 主線，可隨時挑著補
- **Priority**: low（UX polish；工單建立本身已可透過 `DispatchModal`（風機故障觸發流程）
  完成，本 issue 只補維護中心 PageHeader 這個「主動建單」入口）
- **Estimate**: 2h
- **Source**: `WMOM-20260507-02` sub-task e，autonomous session 認領
- **Description**:
  `frontend/components/MaintenanceHub.tsx` PageHeader actions 的「+ 新工單」鈕（約
  411 行）目前是零功能 placeholder。`frontend/hooks/useMaintenanceData.ts` 早已完整
  實作 `createWorkOrder(turbineId, turbineName, faultDescription, technicianId)`
  （打 `POST /api/maintenance/work-orders`，後端 `require_role(SUPERVISOR)`），但目前
  唯一呼叫方是 `DispatchModal`（`TurbineDetail.tsx` 風機故障當下的派工流程，風機已固定、
  無法自由選機）。本 issue 補一個通用入口：任選風機 + 自填描述 + 選技師。
- **Deliverable**:
  - 新增 `NewWorkOrderModal`（比照 `TurbineDetail.tsx` `CurtailModal` /
    `DispatchModal` / `FarmSelector.tsx` `CreateFarmModal` 遮罩 + `role="dialog"` +
    `Card` 樣式慣例）：風機 `Select`（選項來自新增的 `turbines` prop）+ 問題描述
    `textarea` + 技師 `Select`（僅列 `ON_DUTY`，比照 `DispatchModal` 既有規則，避免
    重複指派 `DISPATCHED`/`OFF_DUTY` 者）
  - 「建立工單」鈕 `disabled={!turbineIdStr || !description.trim()}`（比照
    `CreateFarmModal.handleCreate` 前例，必填欄位用 disable 擋）
  - 送出呼叫既有 `maintenanceData.createWorkOrder`（未選技師傳 `undefined`），成功後
    關窗（不額外維護送出狀態，比照 sub-task b/c 決策，`useMaintenanceData` 自身
    10s 輪詢會反映最新工單清單）
  - `MaintenanceHubProps` 新增必填 `turbines` prop；`App.tsx` 呼叫點補上
  - `MaintenanceHub.test.tsx` 新增測試覆蓋開關 dialog / 必填欄位擋送出 /
    `technicianId` undefined vs number / 技師下拉僅列 `ON_DUTY` / 風機選項來自 prop
  - 完成後本 issue 標 done + 回頭勾選 `WMOM-20260507-02` sub-task e
- **Completion summary**:
  - ✅ `NewWorkOrderModal` 新增（遮罩 + `role="dialog"` + `Card`，逐行比對
    code-reviewer 確認近乎逐行沿用 `CurtailModal` 既有慣例）+ PageHeader「+ 新工單」
    鈕接線
  - ✅ `useMaintenanceData.createWorkOrder` 第 4 參數 `technicianId` 型別由必填
    `number` 改選填 `number?`（對齊後端 `Optional[int] = None` 既有契約；全 repo
    僅 `DispatchModal`/`NewWorkOrderModal` 兩個呼叫方，前者一律有具體 id 不受影響）
  - ✅ `App.tsx` 補 `turbines` + `lang`（`lang` 為附帶發現的既有缺口，先前完全未傳，
    一併修正）
  - ✅ 新增 11 測（開關 dialog、取消/✕ 不呼叫 API、必填欄位擋送出、
    `technicianId=undefined`/number 兩路徑、技師下拉僅列 `ON_DUTY`、風機選項來自
    prop、lang=en 文案、`turbines=[]` 邊界、已選技師輪詢期間變成非 `ON_DUTY` →
    視同未指派），皆 mutation-verified（含 code review round-2 補的 2 測）
  - ✅ backend 未動 1103 passed 不變；frontend tsc 0、1275→1286 passed（60 files，
    +11 新測，零 regression）、build OK
  - ✅ code-reviewer subagent review：**Approve，0 must-fix**。2 should-fix
    （① 技師選取與 10s 輪詢資料脫節可能送出過期 id，已修＋補測；② 選擇沿用
    `DispatchModal` fire-and-forget 模式而非 `CurtailModal` 完整 error state 寫法，
    reviewer 確認屬已誠實揭露的既有系統性缺口，不阻塞，未修）+ 3 nice-to-have（
    `aria-label` 缺失為新舊 modal 慣例並存的既有現象未採納；`turbines=[]` 邊界測試
    已採納；死碼 `useMockMaintenanceData.ts` 型別未同步放寬，無呼叫方不影響，未採納）
  - `WMOM-20260507-02` 清單至此僅剩 sub-task d（依賴 `WMOM-20260505-22`）與 f（依賴
    確認 reporting module 報告類型）
- **Files changed**:
  - `M frontend/components/MaintenanceHub.tsx` — 新增 `NewWorkOrderModal` + prop + 接線
  - `M frontend/hooks/useMaintenanceData.ts` — `technicianId` 型別選填化
  - `M frontend/App.tsx` — `MaintenanceHub` 呼叫點補 `turbines`/`lang`
  - `M frontend/components/__tests__/MaintenanceHub.test.tsx` — +11 測 + `renderHub`
    fixture 擴充
  - `+ work-logs/2026-09/2026-09-25-maintenancehub-new-workorder-button.md`
- **Reference**: `WMOM-20260507-02`、`WMOM-20260923-09`（`DispatchModal` 在崗技師規則
  先例）、`WMOM-20260925-02`（modal 樣式慣例先例）

---

### WMOM-20260925-02 — `TurbineDetail.tsx` header『限載』鈕接線（WMOM-20260507-02 sub-task c）

- **Status**: done（2026-09-25 完成，autonomous session）
- **Milestone**: 不卡 M2-M6 主線，可隨時挑著補
- **Priority**: low（UX polish；限載功能本身已可從右欄「操作控制」卡片完整操作，本 issue
  只補 PageHeader 這個重複入口）
- **Estimate**: 1h
- **Source**: `WMOM-20260507-02` sub-task c，autonomous session 認領
- **Description**:
  `frontend/components/TurbineDetail.tsx` PageHeader actions 的「限載」鈕（約 1021 行）目前是
  零功能 placeholder（`<Btn ariaLabel={tr('Curtail', '限載')}>{tr('Curtail', '限載')}</Btn>`，
  無 `onClick`）。同頁右欄 `OperatorControlCard` 已有完整限載輸入（kW 值 + 設定/解除，走
  `authFetch` 打 `POST /api/control/curtail`，`SUPERVISOR`-only），比照 sub-task b（`停機`
  header 鈕）先例——同一支端點的重複入口，用 inline modal 收 kW 值後打同一支 API，不重寫
  `OperatorControlCard` 邏輯。
- **Deliverable**:
  - 新增 `CurtailModal`（比照 `FarmSelector.tsx` 的 `CreateFarmModal` 遮罩 + `role="dialog"`
    + `Card` 樣式慣例）：單一 kW 數字輸入框（留空 = 解除限載，語意與 `OperatorControlCard.
    setCurtail` 一致）+ 取消 / 設定按鈕，送出打 `authFetch POST /api/control/curtail`
    （`SUPERVISOR`-only，未授權會 403，於 modal 內顯示錯誤訊息不關窗）
  - PageHeader「限載」鈕 `onClick` 開啟 modal；成功送出後關閉 modal（`OperatorControlCard`
    自身 3s 輪詢會反映最新狀態，不在此另外維護狀態顯示，比照 sub-task b 決策）
  - `TurbineDetail.test.tsx` 新增測試：開/關 modal、送出 kW 值打對 endpoint/body、留空送出視同
    解除（`powerLimitKw: null`）、已登入時帶 `Authorization` header、非 2xx 顯示錯誤不關窗
  - 完成後本 issue 標 done + 回頭勾選 `WMOM-20260507-02` sub-task c
- **Completion summary**:
  - ✅ `CurtailModal` 新增（遮罩 + `role="dialog"` + `Card`，比照 `CreateFarmModal` 慣例）+
    PageHeader「限載」鈕接線，成功後關窗、`OperatorControlCard` 自身輪詢反映最新狀態
  - ✅ 新增 8 測（開關 dialog、送出 kW 值/留空解除、前端擋負值、後端非 2xx 顯示 `detail`、
    `authFetch` header），皆 mutation-verified；`stubFetch()` 共用 helper 補 `ok: true`
  - ✅ backend 未動 1103 passed 不變；frontend tsc 0、1267→1275 passed（60 files，+8 新測，
    零 regression）、build OK
  - ✅ code-reviewer subagent review：**Approve，0 must-fix**。1 should-fix（本 issue 狀態
    需同步收尾，已修正）；1 nice-to-have（`CurtailModal` 送出中 Cancel/✕ 未 disable，
    unmount 後 `setState` 可能觸發 console warning——**逐字複製 `CreateFarmModal.
    handleCreate` 既有相同結構，非本次新增問題**，未採納，留給未來若要一併重構兩個
    modal 時參考）。reviewer 獨立額外做 2 輪 mutation-verify（移除負值檢查、body 漏
    `turbineId` 欄位）皆如預期 fail，確認測試非同義反覆
  - `TurbineDetail.tsx` 全檔 PageHeader 三個 actions（限載/停機/安排檢查）至此僅剩
    `安排檢查`（sub-task d，依賴 `WMOM-20260505-22` `inspection_schedule`）為 placeholder
- **Files changed**:
  - `M frontend/components/TurbineDetail.tsx` — 新增 `CurtailModal` + 接線
  - `M frontend/components/__tests__/TurbineDetail.test.tsx` — +8 測 + `stubFetch()` 補 `ok: true`
  - `+ work-logs/2026-09/2026-09-25-turbinedetail-curtail-header-button.md`
- **Reference**: `WMOM-20260507-02`、`WMOM-20260923-09`（sub-task b 先例）

---

### WMOM-20260923-08 — `FarmOverview.tsx` farm-trend fetch 補 `authFetch`（一致性技術債）

- **Status**: done（2026-09-24 完成，autonomous session）
- **Milestone**: 不卡 M2-M6 主線，可隨時挑著補
- **Priority**: low（功能面不受影響——`WMOM_AUTH_ENFORCE=false` 過渡期兩種寫法行為相同；只在
  enforce=true 且未登入時才會看出差異：farm-trend 靜默 401 後 `.catch` 吞掉、UI 停在「資料收集
  中…」，而非導向登入頁）
- **Estimate**: 15 min
- **Source**: WMOM-20260923-07（sub-task a 匯出鈕接線）code-reviewer review 附帶發現（nice-to-have，
  非阻塞）
- **Description**:
  `frontend/components/FarmOverview.tsx` 的 `TrendCard` 內 `/api/turbines/farm-trend` fetch
  （約 174 行）仍用裸 `fetch`，未帶 `Authorization` header；但該端點（
  `modules/monitoring/server/routers/turbines.py`）與本次剛接好的 `/api/export/snapshot` 一樣
  掛 `Depends(require_authenticated())`。`WMOM_AUTH_ENFORCE=false` 過渡期兩者行為一致（無 token
  一樣放行），故非目前阻塞問題；但 enforce 開啟後未登入使用者打這條會收到 401、被
  `.catch(() => {/* ignore */})` 靜默吞掉，UI 卡在「資料收集中…」而非觸發 `authFetch` 的
  401 → 清 token → 導回登入頁流程，使用者不會意識到自己已被登出。
- **Deliverable**:
  - `frontend/components/FarmOverview.tsx`：`TrendCard` 的 `fetchData` 改用 `authFetch`
    （`import { authFetch } from '../services/authClient'`，已被本次匯出鈕改動引入同檔案）
  - 更新/新增對應 `FarmOverview.test.tsx` 斷言（比照 WMOM-20260923-07 的 auth header 測試手法）
- **Reference**: WMOM-20260923-07 work-log、code-reviewer review nice-to-have #3
- **Completion summary**:
  - ✅ `TrendCard` 的 `fetchData` 改用 `authFetch`（一行改動，import 已在同檔案由匯出鈕引入）
  - ✅ 新增 2 測（已登入 mount GET 帶 `Authorization` header / 未登入行為不變對照組），皆
    mutation-verified（authFetch 改回裸 fetch → 已登入測試如預期 fail，用 scratchpad 備份
    而非 `git checkout` 還原確認）
  - ✅ backend 未動 1103 passed 不變；frontend 1252→1254 passed（+2 新測）、tsc 0、build OK
  - ✅ code-reviewer subagent review：見 work-log
    `work-logs/2026-09/2026-09-24-farmoverview-farmtrend-authfetch.md`
  - `FarmOverview.tsx` 全檔至此無裸 `fetch` 殘留（匯出鈕 + farm-trend 皆已 authFetch 化）
- **Files changed**:
  - `M frontend/components/FarmOverview.tsx` — `TrendCard.fetchData` fetch→authFetch
  - `M frontend/components/__tests__/FarmOverview.test.tsx` — +2 tests
  - `+ work-logs/2026-09/2026-09-24-farmoverview-farmtrend-authfetch.md`

---

### WMOM-20260923-09 — `TurbineDetail.tsx` 停機鈕接線（WMOM-20260507-02 sub-task b）+ `OperatorControlCard` authFetch 補齊

- **Status**: done（2026-09-23 完成）
- **Milestone**: 不卡 M2-M6 主線；`OperatorControlCard` 部分屬 M6 auth cutover（-05i）前置檢查項
- **Priority**: medium（`OperatorControlCard` 4 處 fetch 呼叫的端點含 `SUPERVISOR`-only 寫入動作
  `/api/control/command`、`/api/control/curtail`——enforce 開啟後這是真正的操作控制面板會整面
  失效，比純讀取的 farm-trend 更高風險）
- **Estimate**: 30 min（原 sub-task b 估時）+ 實際因發現 authFetch 缺口追加 ~1h
- **Source**: `WMOM-20260507-02` sub-task b 認領時，追查 `OperatorControlCard` 實作發現同款
  `authFetch` 缺口（比 WMOM-20260923-08 更嚴重：此卡片的指令端點皆掛
  `require_role(SUPERVISOR)`，非僅 `require_authenticated`）
- **Description**:
  - PageHeader「停機」原是零功能 placeholder（VA.jsx 設計稿既有意圖：與右側「操作控制」卡片
    是重複入口），本次接上 `POST /api/control/command { command: 'stop' }`。
  - `OperatorControlCard`（`TurbineDetail.tsx`）先前 4 處 `fetch` 呼叫（GET status 輪詢 + POST
    command + POST curtail ×2 call site）全部裸 `fetch`、未帶 `Authorization` header，與
    WMOM-20260923-08 farm-trend 同款缺口，但風險更高：`/api/control/command`、
    `/api/control/curtail` 皆掛 `require_role(SUPERVISOR)`（非僅 `require_authenticated`），
    enforce 開啟後任何操作者（含 SUPERVISOR 本人若未帶 token）點擊啟動/停機/限載等指令都會
    靜默失敗（無 `resp.ok` 檢查、無錯誤提示），現場工程師會誤以為指令送出成功。
- **Deliverable**（已完成）：
  - `frontend/components/TurbineDetail.tsx`：新增 `authFetch` import；`OperatorControlCard` 的
    `refresh`/`sendCmd`/`setCurtail`/`clearCurtail` 4 處改用 `authFetch`；新增
    `handleHeaderStop`（走 `authFetch`，帶 `loading` state）並接上 PageHeader「停機」鈕。
  - `frontend/components/__tests__/TurbineDetail.test.tsx`：+7 測（header 停機鈕 3 測：點擊觸發
    POST/loading 態 disabled-恢復/auth header；`OperatorControlCard` 4 支 auth header 測：GET
    status 輪詢、指令(啟動)、限載設定、解除限載；既有 GET status 精確單參數斷言改
    `objectContaining` 因應 authFetch 恆傳第二參數）。**7 個關鍵路徑逐一 mutation-verified**
    （header 停機鈕 onClick 拿掉 → 3 測
    fail；`refresh`/`sendCmd`/`setCurtail`/`clearCurtail`/`handleHeaderStop` 各自退回裸
    `fetch` → 對應 auth header 測試逐一 fail，共 6 次獨立 mutation，逐次還原後
    `git diff --stat` 對 production 檔案確認乾淨）。
  - backend 未動；frontend 1220→1227 passed（+7 新測）、tsc 0、build OK（見 work-log）。
- **Reference**: `WMOM-20260507-02`、`docs/product/WMOM-20260716-05_auth_enforcement_plan.md`
  §6 cutover 檢查表「前端所有寫入 request 都帶 token」

---

### WMOM-20260923-10 — 前端 authFetch 稽核：其餘 7 支元件遺漏（M6 auth cutover 前置阻塞）

- **Status**: done（2026-09-24，`TrendChartPanel.tsx` WMOM-20260924-07 完成，7 支元件全數清空）
- **Milestone**: **M6 auth cutover（WMOM-20260716-05i）前置阻塞**——`docs/product/
  WMOM-20260716-05_auth_enforcement_plan.md` §6 cutover 檢查表明列「前端所有寫入 request 都帶
  token」，本次稽核發現此項目前**不成立**
- **Priority**: high（翻 `WMOM_AUTH_ENFORCE=true` 前必須清空，否則 cutover 當天大量功能靜默 401
  失效；目前 enforce 預設 false 尚未影響 production，故不算目前的 production bug，但是明確的
  cutover 阻塞項）
- **Estimate**: 每支元件 15 min–1h（依 fetch 呼叫數與是否為 SUPERVISOR/ADMIN-only 寫入而定，見下）
- **Source**: WMOM-20260923-09（`TurbineDetail.tsx` authFetch 修復）過程中，對全 `frontend/
  components/*.tsx` 跑 `grep -rn "await fetch(\|fetch(\`\${API_BASE}"` 排除 `authFetch`/測試檔，
  發現以下 7 支元件仍有裸 `fetch` 呼叫（`TurbineDetail.tsx` 已於 WMOM-20260923-09 修復、
  `FarmOverview.tsx` farm-trend 已登記 WMOM-20260923-08，皆不重複列入）：
- **Description**（逐檔盤點，行號為稽核當下，`FaultInjectionPanel` 已修復不再是當前行號）：
  - [x] ~~`FaultInjectionPanel.tsx:92,96,106,114,131,148`~~ — ✅ 2026-09-24 完成
    （WMOM-20260924-01）。`/api/faults/*` 6 處（**注入/清除故障、執行測試計畫皆 `SUPERVISOR`
    寫入**，風險高，`/admin` 故障模擬頁全面）全改 `authFetch`，新增 5 測（含 3 個
    SUPERVISOR-only 寫入端點 + mount 3 條 GET 的 header 斷言 + 未登入行為不變的對照組），皆
    mutation-verified。
  - [x] ~~`FarmSelector.tsx:71,85,287`~~ — ✅ 2026-09-24 完成（WMOM-20260924-02）。GET
    `/api/farms`、POST `/api/farms/{id}/activate`、POST `/api/farms`（**建立/切換 farm 皆
    `SUPERVISOR`/`ADMIN` 寫入**，風險同 `OperatorControlCard`）全改 `authFetch`，新增 4 測
    （mount GET + 切換 POST + 建立 POST 皆帶 header + 未登入行為不變對照組），皆
    mutation-verified。
  - [x] ~~`SettingsPage.tsx:134,143,151,170,187,198,216,239,250,264,294`~~ — ✅ 2026-09-24
    完成（WMOM-20260924-03）。`/api/config/*` 11 處（5 條 GET + **6 個 `SUPERVISOR`
    寫入**：wind/grid profile+自訂、turbine-spec preset+套用規格）全改 `authFetch`，
    新增 8 測（mount 5 條 GET 合併斷言 + 6 個 POST 各自斷言 header + 未登入行為不變對照組），
    皆 mutation-verified。
  - [x] ~~`CostPage.tsx:693`~~ — ✅ 2026-09-24 完成（WMOM-20260924-04）。GET `/api/farms`
    （讀取，任何登入者）改 `authFetch`，新增 2 測（已登入/未登入 header 斷言），
    mutation-verified。
  - [x] ~~`EventComparisonView.tsx:79`~~ — ✅ 2026-09-24 完成（WMOM-20260924-05）。GET
    `/api/maintenance/events/compare`（讀取）改 `authFetch`，新增 2 測（已登入/未登入 header
    斷言），mutation-verified。
  - [x] ~~`HistoryPage.tsx:145,158`~~ — ✅ 2026-09-24 完成（WMOM-20260924-06）。GET
    `/api/i18n/tags`、GET `/api/turbines/{id}/history`（讀取，含 `AbortController` signal）
    全改 `authFetch`，新增 2 測（mount 兩條 GET 合併斷言 header / 未登入行為不變對照組），
    mutation-verified。
  - [x] ~~`TrendChartPanel.tsx:61,69`~~ — ✅ 2026-09-24 完成（WMOM-20260924-07，清單收尾第七項）。
    GET `/api/i18n/tags`、GET `/api/turbines/{id}/trend`（讀取，含 2 秒輪詢）全改 `authFetch`，
    新增 2 測（mount 兩條 GET 合併斷言 header / 未登入行為不變對照組），mutation-verified。
  - 共 7 支檔案、約 20+ 處呼叫，**7 支全數完成**。已回頭勾掉
    `docs/product/WMOM-20260716-05_auth_enforcement_plan.md` §6 cutover 檢查表對應項。
- **Deliverable**：逐檔比照 WMOM-20260923-07/-08/-09/-20260924-01 手法——改 `authFetch` + 補 auth
  header 測試 + mutation-verified；拆成每檔一個 sub-issue（比照 `WMOM-20260507-02` 清單模式），
  一個 session 做一支避免單一 PR 範圍過大。全部完成後回頭勾掉
  `docs/product/WMOM-20260716-05_auth_enforcement_plan.md` §6 cutover 檢查表對應項。**（已完成）**
- **Reference**: WMOM-20260923-09 work-log、WMOM-20260924-01~-07、
  `docs/product/WMOM-20260716-05_auth_enforcement_plan.md`

---

### WMOM-20260924-01 — `FaultInjectionPanel.tsx` authFetch 補齊（WMOM-20260923-10 sub-task）

- **Status**: done
- **Milestone**: M6 auth cutover（`WMOM-20260716-05i`）前置阻塞——`WMOM-20260923-10` 稽核清單第一項
- **Priority**: high（`/admin` 故障模擬頁 6 處端點含 3 個 `SUPERVISOR`-only 寫入，enforce 開啟後
  裸 fetch 會整面 401 失效）
- **Estimate**: 45 min（實際）
- **Source**: `WMOM-20260923-10`（前端 authFetch 稽核，2026-09-23）稽核清單第一項，本次 autonomous
  session 接手
- **Description**:
  `frontend/components/FaultInjectionPanel.tsx`（`/admin` 故障模擬頁）6 處 fetch 呼叫（GET
  `/api/faults/scenarios`、GET `/api/faults/test-plans`、GET `/api/faults/active`、POST
  `/api/faults/inject`、POST `/api/faults/clear`、POST `/api/faults/test-plans/{id}/run`）全部
  裸 `fetch`，未帶 `Authorization` header。後端 6 端點皆掛 `require_authenticated()` 或
  `require_role(Role.SUPERVISOR)`（inject/clear/run-plan 三個 SUPERVISOR-only 寫入，風險最高）。
- **Deliverable**：
  - `FaultInjectionPanel.tsx`：`import { authFetch } from '../services/authClient'`，6 處
    `fetch(` → `authFetch(`（僅替換呼叫方式，method/headers/body 參數完全不動）。
  - `FaultInjectionPanel.test.tsx`：新增「authFetch 稽核」describe block，5 測——已登入時 mount
    3 條 GET + POST inject/clear/run-plan 皆帶 `Authorization: Bearer <token>`；未登入時 6 處皆
    不帶（驗證 `WMOM_AUTH_ENFORCE=false` 過渡期行為不變）。
- **Verify**：
  - Mutation-verified：暫時 sed 把 6 處 `authFetch(` 改回 `fetch(`，重跑此檔測試 → 4 個新測試
    （mount GET + inject + clear + run-plan）如預期 fail（「未登入」測試維持 pass，符合預期——
    該測試本就只驗證無 token 時兩種寫法行為一致，不區分 fetch vs authFetch），已還原確認
    `git diff` 乾淨、6 處 `authFetch` 呼叫皆在。
  - backend 未動（純 frontend 改動）1103 passed 不變；frontend `npx tsc --noEmit` 0 error、
    `npx vitest run` 1227→1232 passed（58 files 不變，+5 新測）、`npx vite build` OK。
- **Review**: code-reviewer subagent review：0 must-fix、0 should-fix、2 nice-to-have（「未登入」
  測試本就對 fetch/authFetch 不敏感，測試內註解已誠實揭露此侷限，不需改動；`authFetch` 在 GET
  場景固定傳入 `{headers: {}}` 第二參數，屬 wrapper 既有行為非本次引入，測試已正確適應），
  皆判定不需採納，Approve。獨立重跑 mutation test 確認一致。
- **Reference**: `WMOM-20260923-10`、`WMOM-20260923-09`/`-07` work-log（同款修法）

---

### WMOM-20260924-02 — `FarmSelector.tsx` authFetch 補齊（WMOM-20260923-10 sub-task）

- **Status**: done
- **Milestone**: M6 auth cutover（`WMOM-20260716-05i`）前置阻塞——`WMOM-20260923-10` 稽核清單第二項
- **Priority**: high（sidebar 底部風場切換器 + 建立風場 modal 共 3 處端點，切換/建立皆
  `SUPERVISOR`/`ADMIN`-only 寫入，enforce 開啟後裸 fetch 會使 farm 管理功能整面失效）
- **Estimate**: 40 min（實際）
- **Source**: `WMOM-20260923-10`（前端 authFetch 稽核，2026-09-23）稽核清單第二項，本次 autonomous
  session 接手
- **Description**:
  `frontend/components/FarmSelector.tsx`（sidebar 底部風場切換器）3 處 fetch 呼叫（GET
  `/api/farms`、POST `/api/farms/{farmId}/activate`、POST `/api/farms`）全部裸 `fetch`，未帶
  `Authorization` header。後端列表端點掛 `require_authenticated()`，切換/建立兩個寫入端點皆掛
  `require_role(Role.SUPERVISOR)`。
- **Deliverable**：
  - `FarmSelector.tsx`：`import { authFetch } from '../services/authClient'`，3 處
    `fetch(` → `authFetch(`（僅替換呼叫方式，method/headers/body 參數完全不動）。
  - `FarmSelector.test.tsx`：新增「authFetch 稽核」describe block，4 測——已登入時 mount GET +
    切換 POST activate + 建立 POST /api/farms 皆帶 `Authorization: Bearer <token>`；未登入時
    三處皆不帶（驗證 `WMOM_AUTH_ENFORCE=false` 過渡期行為不變）。
- **Verify**：
  - Mutation-verified：暫時 sed 把 3 處 `authFetch(` 改回 `fetch(`，重跑此檔測試 → 3 個「已登入」
    新測試如預期 fail（mount + 切換 + 建立），「未登入」測試維持 pass（符合預期——該測試本就只
    驗證無 token 時三種寫法行為一致，不區分 fetch vs authFetch），已還原確認 `git diff --stat`
    乾淨、3 處 `authFetch` 呼叫皆在。
  - backend 未動（純 frontend 改動）1103 passed 不變；frontend `npx tsc --noEmit` 0 error、
    `npx vitest run` 1232→1236 passed（58 files 不變，+4 新測）、`npx vite build` OK。
- **Review**: code-reviewer subagent review：0 must-fix、0 should-fix、2 nice-to-have（「未登入」
  測試對 fetch/authFetch 不敏感、`callsMatching`/`authHeaderOf` 與姊妹檔 `calls()` 邏輯些微重複，
  皆判定不需改動），Approve。獨立重新讀全檔 + grep 確認無遺漏裸 fetch、交叉核對後端
  `require_role` 標註、獨立重跑 vitest 確認測試數一致。
- **Reference**: `WMOM-20260923-10`、`WMOM-20260924-01` work-log（同款修法）

---

### WMOM-20260924-03 — `SettingsPage.tsx` authFetch 補齊（WMOM-20260923-10 sub-task）

- **Status**: done
- **Milestone**: M6 auth cutover（`WMOM-20260716-05i`）前置阻塞——`WMOM-20260923-10` 稽核清單第三項
- **Priority**: high（`/admin/settings` 系統設定面板 11 處端點，6 個為 `SUPERVISOR`-only 寫入
  ——風況/電網/機組規格設定變更，enforce 開啟後整頁設定會靜默 401 失效）
- **Estimate**: 45 min（實際）
- **Source**: `WMOM-20260923-10`（前端 authFetch 稽核，2026-09-23）稽核清單第三項，本次 autonomous
  session 接手
- **Description**:
  `frontend/components/SettingsPage.tsx` 11 處 fetch 呼叫（行號 134/143/151/170/187/198/216/
  239/250/264/294）全部裸 `fetch`，未帶 `Authorization` header。逐一交叉核對後端
  `modules/monitoring/server/routers/config.py`：5 條 GET（`/api/config/wind`、
  `/api/config/grid`、`/api/source/status`、`/api/config/turbine-spec`、
  `/api/config/turbine-spec/presets`）皆掛 `require_authenticated()`；6 個 POST
  （wind profile / 自訂風況、grid profile / 自訂電網、turbine-spec preset / 套用規格）皆掛
  `require_role(Role.SUPERVISOR)`。
- **Deliverable**：
  - `SettingsPage.tsx`：`import { authFetch } from '../services/authClient'`，11 處
    `fetch(` → `authFetch(`（僅替換呼叫方式，method/headers/body/既有錯誤處理完全不動）。
  - `SettingsPage.test.tsx`：新增「authFetch 稽核」describe block，8 測——已登入時 mount
    5 條 GET 合併一測逐一斷言 header、6 個 POST 各自斷言該次呼叫的 `Authorization` header；
    未登入時上述 5 GET + 6 POST 合併一測驗證皆不帶 header（`WMOM_AUTH_ENFORCE=false`
    過渡期行為不變）。
- **Verify**：
  - Mutation-verified：暫時 `sed -i 's/authFetch(/fetch(/g'` 全部改回裸 fetch，單獨跑
    `-t "authFetch"` 子集 → 8 測中 7 個「已登入」新測試如預期 fail，「未登入」對照組維持
    pass（該測試本質斷言 header 為 `undefined`，改回裸 fetch 仍為 undefined，非測試盲區），
    已用備份還原（`cp` 而非 `git checkout`，避免誤蓋未 commit 的新測試檔）確認 11 處
    `authFetch` 呼叫皆在。
  - backend 未動（純 frontend 改動）1103 passed, 7 skipped, 1 xfailed 不變；frontend
    `npx tsc --noEmit` 0 error、`npx vitest run` 1236→1244 passed（58 files 不變，+8
    新測）、`npx vite build` OK。
- **Review**: code-reviewer subagent review：0 must-fix、0 should-fix、2 nice-to-have
  （既有 `refreshWindStatus` 等 fetch effect 未檢查 `r.ok` 就解析 body，隨 M6 cutover
  逼近漸成真實缺口，非本次引入不修，建議 cutover 前另開一輪統一補 guard；ISSUES.md
  staging 時序提醒，已確認同 commit 一併送出），Approve。獨立交叉核對後端
  `require_authenticated`/`require_role` 標註、驗證新增測試非空泛斷言、確認 mutation
  結果與既有 24 測無迴歸風險。
- **Reference**: `WMOM-20260923-10`、`WMOM-20260924-01`/`-02` work-log（同款修法）

---

### WMOM-20260924-04 — `CostPage.tsx` authFetch 補齊（WMOM-20260923-10 sub-task）

- **Status**: done
- **Milestone**: M6 auth cutover（`WMOM-20260716-05i`）前置阻塞——`WMOM-20260923-10` 稽核清單第四項
- **Priority**: medium（純讀取端點，`WMOM_AUTH_ENFORCE=false` 過渡期不影響功能，但 cutover
  前必須清空）
- **Estimate**: 20 min（實際）
- **Source**: `WMOM-20260923-10`（前端 authFetch 稽核，2026-09-23）稽核清單第四項，本次
  autonomous session 接手
- **Description**:
  `frontend/components/CostPage.tsx:693` 僅 1 處裸 `fetch`（mount 時 `GET
  ${API_BASE}/api/farms`，供成本模型頁 dataset/farm selector 用）。交叉核對後端
  `modules/monitoring/server/routers/farms.py::list_farms` 掛 `require_authenticated()`
  （任何登入者可讀）。
- **Deliverable**：
  - `CostPage.tsx`：`import { authFetch } from '../services/authClient'`，1 處
    `fetch(` → `authFetch(`（僅替換呼叫方式，`!res.ok` early-return / payload 解析完全不動）。
  - `CostPage.test.tsx`：新增「authFetch 稽核」describe block，2 測——已登入時 mount GET
    帶 `Authorization` header、未登入時不帶 header（過渡期行為不變對照組）。
- **Verify**：
  - Mutation-verified：暫時把 `authFetch(...)` 改回 `fetch(...)`，單獨跑 `-t "authFetch"`
    子集 → 「已登入」新測試如預期 fail、「未登入」對照組維持 pass（本質斷言 undefined，
    非測試盲區），已用 `/tmp/CostPage.tsx.bak` 備份還原（非 `git checkout`）確認修復仍在。
  - backend 未動 1103 passed, 7 skipped, 1 xfailed 不變；frontend `npx tsc --noEmit`
    0 error、`npx vitest run` 1244→1246 passed（58 files 不變，+2 新測）、`npx vite build`
    OK。
- **Review**: code-reviewer subagent review：Approve，0 must-fix。獨立重跑 mutation-verify
  確認結果一致，交叉核對 `authFetch` 簽章與呼叫點吻合、新測試斷言真實
  `RequestInit.headers.Authorization` 非空泛斷言、對既有 15 測無迴歸風險。附帶說明：
  reviewer 過程中誤執行 `git checkout` 重置 working tree，已自行發現並手動重建，本 session
  事後獨立以 `git diff` + 全套重跑確認內容與行為未受影響。
- **Reference**: `WMOM-20260923-10`、`WMOM-20260924-01`/`-02`/`-03` work-log（同款修法）

---

### WMOM-20260924-05 — `EventComparisonView.tsx` authFetch 補齊（WMOM-20260923-10 sub-task）

- **Status**: done
- **Milestone**: M6 auth cutover（`WMOM-20260716-05i`）前置阻塞——`WMOM-20260923-10` 稽核清單第五項
- **Priority**: medium（純讀取端點，`WMOM_AUTH_ENFORCE=false` 過渡期不影響功能，但 cutover
  前必須清空）
- **Estimate**: 20 min（實際）
- **Source**: `WMOM-20260923-10`（前端 authFetch 稽核，2026-09-23）稽核清單第五項，本次
  autonomous session 接手
- **Description**:
  `frontend/components/EventComparisonView.tsx:79` 僅 1 處裸 `fetch`（mount + filter 變更時
  `GET ${API_BASE}/api/maintenance/events/compare`，供多風機事件比較用）。交叉核對後端該端點
  掛 `require_authenticated()`（任何登入者可讀）。（同檔案 `exportEvents()` 的
  `window.open(...)` 屬瀏覽器導覽下載、非 `fetch` 呼叫，無法附帶 header，不在本次範圍內，
  行為與既有 `FarmOverview.tsx` 匯出模式一致。）
- **Deliverable**：
  - `EventComparisonView.tsx`：`import { authFetch } from '../services/authClient'`，1 處
    `fetch(` → `authFetch(`（僅替換呼叫方式，`.then/.catch/.finally` 鏈完全不動）。
  - `EventComparisonView.test.tsx`：新增「authFetch 稽核」describe block，2 測——已登入時
    mount GET 帶 `Authorization` header、未登入時不帶 header（過渡期行為不變對照組）。
- **Verify**：
  - Mutation-verified：暫時用備份還原法（`/tmp/EventComparisonView.tsx.bak`，非
    `git checkout`）把 `authFetch(...)` 改回 `fetch(...)`，重跑此檔測試 → 「已登入」新測試如
    預期 fail（`expected undefined to be 'Bearer ...'`）、「未登入」對照組維持 pass（本質斷言
    undefined，非測試盲區），已還原確認修復仍在、`git diff --stat` 乾淨。
  - backend 未動（本次純前端變更，未安裝/重跑 Python 依賴的 session 中並行驗證 tsc/vitest/build，
    backend baseline 另行確認，見下方 Verify 完整記錄）；frontend `npx tsc --noEmit` 0 error、
    `npx vitest run` 1246→1248 passed（58 files 不變，+2 新測）、`npx vite build` OK。
- **Review**: 見 work-log（本次 session 執行 code-reviewer subagent review 後回填）。
- **Reference**: `WMOM-20260923-10`、`WMOM-20260924-01`~`-04` work-log（同款修法）

---

### WMOM-20260924-06 — `HistoryPage.tsx` authFetch 補齊（WMOM-20260923-10 sub-task）

- **Status**: done
- **Milestone**: M6 auth cutover（`WMOM-20260716-05i`）前置阻塞——`WMOM-20260923-10` 稽核清單第六項
- **Priority**: medium（純讀取端點，`WMOM_AUTH_ENFORCE=false` 過渡期不影響功能，但 cutover
  前必須清空）
- **Estimate**: 25 min（實際）
- **Source**: `WMOM-20260923-10`（前端 authFetch 稽核，2026-09-23）稽核清單第六項，本次
  autonomous session 接手
- **Description**:
  `frontend/components/HistoryPage.tsx:145,158` 2 處裸 `fetch`：
  1. mount 時（`useEffect([lang])`）GET `${API_BASE}/api/i18n/tags?lang=...`（標籤 i18n 對映）
  2. mount + 篩選條件變更時 GET `${API_BASE}/api/turbines/{id}/history?...`（帶
     `{ signal: ctrl.signal }`，`AbortController` 中止語意）。
  交叉核對後端兩端點皆掛 `require_authenticated()`（任何登入者可讀）。（同檔案
  `exportCsv()` 的兩處 `window.open(...)` 屬瀏覽器導覽下載、非 `fetch` 呼叫，無法附帶
  header，不在本次範圍內，行為與既有 `FarmOverview.tsx`/`EventComparisonView.tsx` 匯出模式
  一致。）
- **Deliverable**：
  - `HistoryPage.tsx`：`import { authFetch } from '../services/authClient'`，2 處
    `fetch(` → `authFetch(`（僅替換呼叫方式，`.then/.catch/.finally` 鏈與 `AbortController`
    完全不動）。
  - `HistoryPage.test.tsx`：新增「authFetch 稽核」describe block，2 測——已登入時兩條 mount
    GET 皆帶 `Authorization` header、未登入時皆不帶 header（過渡期行為不變對照組）。
- **Verify**：
  - Mutation-verified：暫時用備份還原法（`/tmp/HistoryPage.tsx.bak`，非 `git checkout`）把
    兩處 `authFetch(...)` 改回 `fetch(...)`，重跑此檔測試 → 「已登入」新測試如預期 fail
    （`expected undefined to be 'Bearer ...'`）、「未登入」對照組維持 pass（本質斷言
    undefined，非測試盲區），已還原確認修復仍在、全檔 23 測全數 pass。
  - backend 未動（本次純前端變更）：`1103 passed, 7 skipped, 1 xfailed`，與既有基準一致；
    frontend `npx tsc --noEmit` 0 error、`npx vitest run` 1248→1250 passed（58 files 不變，
    +2 新測）、`npx vite build` OK。
- **Review**: code-reviewer subagent review：Approve，0 must-fix、0 should-fix、2
  nice-to-have（CSV 匯出 `window.open` 無法附帶 auth header 屬另案；docstring 未提
  `authFetch` 依賴為既有慣例缺口），皆未採納（非阻塞，範圍與姊妹 PR 一致）。詳見 work-log。
- **Reference**: `WMOM-20260923-10`、`WMOM-20260924-01`~`-05` work-log（同款修法）

---

### WMOM-20260924-07 — `TrendChartPanel.tsx` authFetch 補齊（WMOM-20260923-10 sub-task，清單收尾）

- **Status**: done
- **Milestone**: M6 auth cutover（`WMOM-20260716-05i`）前置阻塞——`WMOM-20260923-10` 稽核清單第七項
  （最後一支），完成後 `WMOM-20260923-10` 整項可標 done
- **Priority**: medium（純讀取端點，`WMOM_AUTH_ENFORCE=false` 過渡期不影響功能，但 cutover
  前必須清空）
- **Estimate**: 20 min（實際）
- **Source**: `WMOM-20260923-10`（前端 authFetch 稽核，2026-09-23）稽核清單第七項，本次
  autonomous session 接手
- **Description**:
  `frontend/components/TrendChartPanel.tsx:61,69` 2 處裸 `fetch`：
  1. mount 時（`useEffect([lang])`）GET `${API_BASE}/api/i18n/tags?lang=...`（圖例 i18n 對映）
  2. mount + preset/自訂 tag/turbineId 變更時，且每 2 秒輪詢（`setInterval(fetchTrend, 2000)`）
     GET `${API_BASE}/api/turbines/{id}/trend?tags=...&limit=120`（趨勢資料）。
  交叉核對後端兩端點皆掛 `require_authenticated()`（任何登入者可讀）。
- **Deliverable**：
  - `TrendChartPanel.tsx`：`import { authFetch } from '../services/authClient'`，2 處
    `fetch(` → `authFetch(`（僅替換呼叫方式，`.then/.catch` 鏈完全不動）。
  - `TrendChartPanel.test.tsx`：新增「authFetch 稽核」describe block，2 測——已登入時兩條
    mount GET（含輪詢首發）皆帶 `Authorization` header、未登入時皆不帶 header（過渡期行為
    不變對照組）。
- **Verify**：
  - Mutation-verified：暫時用備份還原法（`/tmp/TrendChartPanel.tsx.bak`，非 `git checkout`）
    把兩處 `authFetch(...)` 改回 `fetch(...)`，重跑此檔測試 → 「已登入」新測試如預期 fail
    （`expected undefined to be 'Bearer test-token-trend'`）、「未登入」對照組維持 pass（本質
    斷言 undefined，非測試盲區），已還原確認修復仍在、全檔 29 測全數 pass。
  - backend 未動（本次純前端變更）：`1103 passed, 7 skipped, 1 xfailed`，與既有基準一致；
    frontend `npx tsc --noEmit` 0 error、`npx vitest run` 1250→1252 passed（58 files 不變，
    +2 新測）、`npx vite build` OK。
- **Review**: code-reviewer subagent review：Approve，0 must-fix、0 should-fix。確認
  `authFetch` 對兩處呼叫方的 `.then(r => r.json())`/`.catch(() => {})` 鏈無行為影響；2 秒輪詢
  下 `authFetch` 401 handler 重複觸發是既有跨元件已接受的特性（`TurbineDetail.tsx` 既有 3 秒
  輪詢同款模式），非本次引入的新問題；grep 確認無漏改。詳見 work-log。
- **Reference**: `WMOM-20260923-10`、`WMOM-20260924-01`~`-06` work-log（同款修法）

---

### WMOM-20260924-08 — `MyOrdersMode.tsx` authFetch 缺口（`WMOM-20260923-10` 稽核盲區）

- **Status**: done（2026-09-25）
- **Milestone**: M6 auth cutover（`WMOM-20260716-05i`）前置阻塞——`WMOM-20260923-10` 稽核清單
  原本標記「7 支元件全數清空」，但本次發現這支漏網之魚，故該清單並未真正窮盡
- **Priority**: medium（純讀取端點，`WMOM_AUTH_ENFORCE=false` 過渡期不影響功能；但現場工程師
  是 CLAUDE.md §15 明列的關鍵 persona，cutover 後靜默 401 體驗影響不小）
- **Estimate**: 15 min（同款修法：1 處 fetch→authFetch + 2 測）
- **Source**: `WMOM-20260923-08`（本次 farm-trend authFetch 修正）code-reviewer subagent review
  的 should-fix（範圍外發現，未阻塞本次 PR）
- **Description**:
  `frontend/components/field/MyOrdersMode.tsx:31` 的 `fetchActiveFarmId()`（GET
  `${API_BASE}/api/farms`，取目前 active farm_id，供「我的工單」列表過濾用）仍是裸 `fetch`，
  未帶 `Authorization` header；該端點與其他已修元件用的 `/api/farms` 端點相同，後端掛
  `require_authenticated()`。

  **根因**：`WMOM-20260923-10`（2026-09-23 稽核）掃描指令只對 `frontend/components/*.tsx`
  一層跑 grep，未遞迴進子目錄，導致 `components/field/` 子目錄下的檔案從一開始就不在掃描
  範圍內，`MyOrdersMode.tsx` 因此被漏掉且未被登記為 follow-up。本次（WMOM-20260923-08）
  review 時用 `grep -rln` 遞迴重掃 `frontend/components/` 全樹，確認**這是唯一一處**殘留的
  裸 fetch（`components/ui/`、`components/tour/`、`components/reporting/` 等其餘子目錄皆
  已清空）。
- **Deliverable**:
  - `MyOrdersMode.tsx`：`import { authFetch } from '../../services/authClient'`，
    `fetchActiveFarmId()` 內 `fetch(` → `authFetch(`
  - 對應 `MyOrdersMode.test.tsx`（若尚無測試檔需新建）新增 2 測（已登入帶 header / 未登入
    行為不變），比照 `FarmOverview.tsx`/`WMOM-20260924-01~07` 系列手法，mutation-verified
  - 完成後在本 issue 補 Completion summary + 標 done
- **Reference**: `WMOM-20260923-08` work-log（`work-logs/2026-09/
  2026-09-24-farmoverview-farmtrend-authfetch.md`）、`WMOM-20260923-10`（原稽核 issue，範圍
  界定教訓）
- **Completion summary（2026-09-25）**：`MyOrdersMode.tsx:31` `fetchActiveFarmId()` 的裸
  `fetch` 改 `authFetch`（import 同款 `../../services/authClient`）。`MyOrdersMode.test.tsx`
  新增 2 測（已登入時 mount GET `/api/farms` 帶 `Authorization` header；未登入時驗證過渡期
  行為不變），皆 mutation-verified（改回裸 fetch → 已登入測試如預期 fail
  `expected undefined to be 'Bearer test-token-myorders'`，用 scratchpad 備份而非
  `git checkout` 還原確認）。backend 未動 1103 passed 不變；frontend 1254→1256 passed（+2
  新測，58 files 不變）、tsc 0、build OK。

  **⚠ 但本次 review 過程中發現稽核範圍本身仍有更大缺口**：遞迴 grep `frontend/hooks/*.ts`
  （非 `components/`）發現至少 4 支 hook 內共數十處裸 `fetch`，其中
  `hooks/useMaintenanceData.ts`（`MaintenanceHub.tsx` 消費）與 `hooks/useSettings.ts`
  （`SettingsPage.tsx` 消費）內含對 `require_role(Role.SUPERVISOR)` 端點的**寫入**呼叫
  （分別是 `/api/maintenance/technicians/{id}/status` PATCH、`/api/maintenance/work-orders`
  POST/PATCH、`/api/config/simulation` POST、`/api/config/datasource` POST），全部未帶
  `Authorization` header——嚴重度等同已修復的 `FaultInjectionPanel`/`SettingsPage`
  元件層缺口，但因為呼叫藏在 `hooks/` 而非 `components/` 內，`WMOM-20260923-10` 系列稽核
  （皆只 grep `components/*.tsx`）完全沒掃到。已獨立開新 issue **WMOM-20260925-01**
  追蹤，並已回頭把 `docs/product/WMOM-20260716-05_auth_enforcement_plan.md` §6 cutover
  檢查表「前端所有寫入 request 都帶 token」項目**取消勾選**（該勾選宣稱現已證實不成立，
  cutover 前必須先處理 WMOM-20260925-01 否則翻 `WMOM_AUTH_ENFORCE=true` 後
  `MaintenanceHub`/`SettingsPage` 的寫入操作會整面靜默失敗）。

---

### WMOM-20260925-01 — `hooks/*.ts` authFetch 稽核缺口（`WMOM-20260923-10` 稽核未涵蓋 hooks 層）

- **Status**: done（2026-09-25）
- **Completion summary**：4 支 hook（`useSettings.ts`/`useMaintenanceData.ts`/
  `useRealtimeData.ts`/`useI18n.ts`）全部 sub-task + 額外發現的 `App.tsx:166` 一次做完
  （未依建議拆多 session，因修法完全一致、無設計歧義）。逐一重讀後端源碼核對角色設定
  （`config.py`/`maintenance.py`/`turbines.py`/`i18n.py`/`farms.py`）與 issue 描述一致。
  13 處 `fetch(` → `authFetch(`；新增/追加測試 11 個（`useSettings` +2、
  `useMaintenanceData` 新檔 +4、`useRealtimeData` +3、`useI18n` 新檔 +2），皆逐一
  mutation-verified（改回裸 fetch → 對應「已登入」header 斷言如預期 fail，用 scratchpad
  備份還原確認）。`frontend/` 全樹遞迴 grep 確認無裸 fetch 殘留（除 `authClient.ts` 自身
  wrapper 實作 + 刻意繞過 401 handler 的 `authApi.login`）。`App.tsx` 該處無自動化測試
  （元件零 render test 基礎設施，需 mock ~15 個子元件，判斷超出本次範圍），僅程式碼閱讀 +
  `tsc --noEmit` 驗證，已誠實記錄於 work-log。已回頭把 `docs/product/WMOM-20260716-05_
  auth_enforcement_plan.md` §6 cutover 檢查表該項目重新勾選。backend 未動 1103 passed
  不變；frontend tsc 0 error、1256→1267 passed（58→60 files，+11 新測，零 regression）、
  build OK。code-reviewer subagent review：**Approve，0 must-fix**，2 nice-to-have（皆
  pre-existing 或範圍確認性質，未採納：①`useSettings.ts` 兩個寫入呼叫是 fire-and-forget
  未把 401 錯誤浮到 UI，屬既有行為非本次引入，宜另開「UI 浮現 auth 錯誤」issue；②reviewer
  獨立確認 `frontend/` 全樹〔非僅 `hooks/`〕已無裸 fetch 殘留）。
- **Milestone**: M6 auth cutover（`WMOM-20260716-05i`）**前置阻塞**——比
  `WMOM-20260924-08` 更嚴重：本 issue 涵蓋的是**寫入端點**，且 cutover 檢查表原本已勾選
  「前端所有寫入 request 都帶 token」，此發現直接推翻該勾選（已於 WMOM-20260924-08
  completion summary 回頭取消勾選）
- **Priority**: high（`useMaintenanceData.ts`/`useSettings.ts` 內對 `SUPERVISOR`-only
  端點的寫入呼叫缺 auth header，`WMOM_AUTH_ENFORCE=true` 後會整面靜默 401 失敗，且無 UI
  錯誤提示——`MaintenanceHub`/`SettingsPage` 皆全站高頻使用頁面）
- **Estimate**: 需拆成多個 sub-task（每支 hook 各自的呼叫方數量與角色組合不同，估
  1-2 個 session）
- **Source**: `WMOM-20260924-08` review 過程中主動遞迴重掃 `frontend/hooks/` 全樹發現
  （`WMOM-20260923-10` 原稽核指令只掃 `components/*.tsx` 一層，完全未涵蓋 `hooks/`）
- **Description**：
  `grep -rn "fetch(" frontend/hooks/` 找到以下裸 fetch 呼叫，依風險排序：
  1. **`hooks/useSettings.ts`**（`SettingsPage.tsx` 消費）：`POST /api/config/simulation`
     +`POST /api/config/datasource`，後端皆 `require_role(Role.SUPERVISOR)`。⚠ 注意：
     `SettingsPage.tsx` 本身的裸 fetch 已在 `WMOM-20260924-03` 全數修復，但該元件透過
     `useSettings()` hook 呼叫這兩個端點，hook 內部呼叫並未被那次修復觸及——**同一頁面
     內兩種不同呼叫路徑，一種已修、一種未修**，需特別小心避免誤判「SettingsPage 已全修」。
  2. **`hooks/useMaintenanceData.ts`**（`MaintenanceHub.tsx` 消費）：3 個 GET（`/api/
     maintenance/technicians`、`/api/maintenance/work-orders` ×2 refresh 呼叫）+ 3 個
     寫入（`PATCH .../technicians/{id}/status`、`POST /work-orders`、
     `PATCH /work-orders/{id}`），寫入端點皆 `require_role(Role.SUPERVISOR)`。同款理由：
     `MaintenanceHub.tsx` 本身在 `WMOM-20260923-01` 只補了 render 測試（fetch 經 mock，
     未觸及 auth header），該元件的實際 fetch 呼叫其實全部委派給這支 hook。
  3. **`hooks/useRealtimeData.ts`**：2 處 `GET /api/turbines`（純讀取，`require_
     authenticated()`，風險同過往已修的純讀取元件）。
  4. **`hooks/useI18n.ts`**：1 處 `GET /api/i18n/tags/all`（純讀取，`require_
     authenticated()`）。

  **⚠ 補充（code-reviewer subagent 獨立驗證時發現，本次未列入原掃描）**：
  `frontend/App.tsx:166` 亦有一處裸 `fetch`，尚未核對對應端點與角色設定，下個 session
  接手時請一併確認並納入範圍。

  **務必先個別確認每個端點目前的 `dependencies=[Depends(...)]` 設定**（本次調查以
  2026-09-25 程式碼為準，逐一讀 `modules/monitoring/server/routers/config.py` +
  `modules/monitoring/server/routers/maintenance.py` 源碼核對，未假設）。
- **Deliverable**：
  - 4 支 hook 全數裸 `fetch` → `authFetch`（import `../services/authClient`）
  - 每支 hook 對應測試檔（若尚無需新建）補已登入/未登入對照測試，寫入端點另補
    SUPERVISOR 呼叫的 header 斷言，皆 mutation-verified
  - 全數完成後回頭把 `docs/product/WMOM-20260716-05_auth_enforcement_plan.md` §6
    checklist「前端所有寫入 request 都帶 token」重新勾選
  - 建議依風險排序拆 session：`useSettings.ts`（sub-task 1，SUPERVISOR 寫入且已知
    「同頁面兩種呼叫路徑」陷阱）→ `useMaintenanceData.ts`（sub-task 2，SUPERVISOR 寫入
    + 高頻使用頁面）→ `useRealtimeData.ts` + `useI18n.ts`（sub-task 3，純讀取，可合併
    一次做完）
- **Reference**: `WMOM-20260924-08` work-log（`work-logs/2026-09/
  2026-09-25-myordersmode-authfetch.md`）、`docs/product/WMOM-20260716-05_auth_
  enforcement_plan.md` §6

---

### WMOM-20260926-04 — `WorkOrderDetailModal.tsx`（legacy mock 版）component render 測試

- **Status**: done（2026-09-26 第七個 autonomous session）
- **Milestone**: 工程基礎設施 / 測試覆蓋擴大（EPIC-M5 測試覆蓋擴大系列延續）
- **Priority**: medium
- **Estimate**: 1 session
- **Source**: 逐檔盤點 `frontend/components/**/*.tsx` vs `__tests__/` 覆蓋率，找到
  `components/WorkOrderDetailModal.tsx`（315 行，`App.tsx` 'maintenance' 導覽路徑下
  真實可達的生產程式碼，經 `MaintenanceHub.onSelectWorkOrder` 觸發）先前零 component
  render 測試——**先確認非死碼/非與 `components/workflow/WorkOrderDetailModal.tsx`
  重複**（兩者是完全不同的兩支元件，服務不同資料模型：本檔是 legacy in-memory mock
  `WorkOrder`/`Technician`，workflow 版是 backend `WorkOrderResponse`）。
- **Completion summary**：新增 `frontend/components/__tests__/WorkOrderDetailModal.
  test.tsx`（新檔，18 tests），**未修改元件本體任何一行**。涵蓋標題/詳情/技師名稱
  fallback、狀態 pill 三態、關閉互動（遮罩/Close 鈕/內容區不冒泡）、備註編輯 + Save、
  照片上傳（jsdom 無原生 `DataTransfer`，手刻 `makeFileList()` stub 繞過）/ 移除、
  Complete 流程（無照片 disabled 阻擋 / 有照片送出正確更新後物件）、COMPLETED 唯讀
  模式（textarea disabled、無操作按鈕、空照片提示文案）。5 項關鍵邏輯 mutation-
  verified（disabled 屬性 / N/A fallback / stopPropagation / IN_PROGRESS 狀態文字
  映射逐一拔掉確認對應測試如預期 fail，再還原）。backend 1274 passed 不變；frontend
  tsc 0、1443→**1461 passed**（68→69 files，+18，零 regression）、build OK。
- **code-reviewer subagent review：Approve，0 must-fix，2 should-fix + 3
  nice-to-have，2 個 should-fix 全數已修復**：①reviewer 用獨立 mutation 實驗發現
  「At least one photo is required…」提示文字實際只受 `!isCompleted` 控制、與照片
  數量無關，原測試只在無照片情境驗證易誤導成「依數量 gating」——補 1 則測試鎖住「有
  照片時提示仍顯示」的真實行為；②「無照片時點擊 Complete 不觸發 onComplete」測試旁補
  程式碼註解，明講此測試只鎖住 DOM 層 `disabled` 屬性、內部邏輯層 guard 因 jsdom 對
  disabled button 不派發 click handler 而無法被此測試獨立驗證。3 個 nice-to-have
  （`technicianId: null` 型別分支、多檔上傳等邊界情境、Save 的反向斷言）未採納，留待
  未來第二輪測試。
- **誠實揭露**：`handleComplete` 內部 `if (photos.length > 0)` 邏輯層 guard 目前無法
  獨立於 DOM 層 `disabled` 屬性被測到——jsdom 對 `disabled` 的 `<button>` 不會派發
  `click` 事件的 React handler（瀏覽器原生行為），mutation-verify 與 reviewer 獨立
  實驗皆證實拿掉內部 guard（只留 `disabled`）測試仍全過。此邏輯層 guard 是防禦性重複
  （defense-in-depth），非本次新增缺口，已在測試檔對應 `it()` 名稱與程式碼註解誠實
  標註「disabled 阻擋」而非宣稱鎖住內部邏輯。
- **附帶 housekeeping（已更正）**：`WMOM-20260505-21` 的 `Status` 欄位過期未同步
  （其 follow-up `WMOM-20260926-01` 早已全數完成標 done），已更正為 done；`ISSUES.md`
  頂部「🎯 未來大目標」摘要表 M5-5 行「my work orders · completion（Part B-2 待續）」
  同樣過期（`WMOM-20260608-02` 早於 2026-06-08 完成），已更正為 done 敘述。
- **Reference**: [`work-logs/2026-09/2026-09-26-workorderdetailmodal-render-tests.md`](work-logs/2026-09/2026-09-26-workorderdetailmodal-render-tests.md)

---

### WMOM-20260926-05 — `ScenarioMountBanner.tsx` component render 測試

- **Status**: done（2026-09-26 第八個 autonomous session）
- **Milestone**: 工程基礎設施 / 測試覆蓋擴大（EPIC-M5 測試覆蓋擴大系列延續）
- **Priority**: medium
- **Estimate**: 1 session
- **Source**: `WMOM-20260926-04` work-log 建議下次候選——`components/ui/` 剩餘 7 支零測試
  primitive（`Btn`/`Card`/`Field`/`Logo`/`PageHeader`/`Stat`/`ScenarioMountBanner`），
  優先評估 `ScenarioMountBanner`（PR C Phase 1／`WMOM-20260926-03` 新增，較新較可能有
  值得鎖的分支邏輯）。開工前讀過元件源碼確認非純展示 wrapper：`error` 決定 `Card` tone/
  是否顯示錯誤說明、`loading && !error` 短路、lang en/zh 切換文案；並 grep 確認
  `FarmOverview.tsx`/`TurbineDetail.tsx` 兩處消費端既有測試從未餵過 `loading`/`error`
  props，這兩條分支完全零覆蓋，非為了補而補。
- **Completion summary**：新增 `frontend/components/ui/__tests__/
  ScenarioMountBanner.test.tsx`（新檔，16 tests，含 code review 後補的 1 則），**未修改
  元件本體任何一行**。涵蓋基本顯示（role=status/aria-label/情境名稱/唯讀說明）、lang
  en/zh 切換（含互斥驗證）、loading 分支（含與 error 同時為 true 時 error 優先的短路
  行為）、error 分支（Card tone accent/warn 切換、role=alert 錯誤說明 en/zh、error 為
  空字串的 falsy 邊界）、onExit 接線（zh/en/error 狀態下皆能觸發）。5 項關鍵邏輯
  mutation-verified（tone 三元 / loading&&!error 短路 / alert 區塊存在性 / lang 三元 /
  onClick 接線，逐一改回舊邏輯確認對應測試如預期 fail，再還原，用 `/tmp/wom-mutation-
  backup/` 備份而非 `git checkout`）。backend 1274 passed 不變；frontend tsc 0、
  1461→**1477 passed**（69→70 files，+16，零 regression）、build OK。
- **code-reviewer subagent review：Approve，0 must-fix，0 should-fix，2
  nice-to-have，1 個已採納**：①（已採納）`error?: string | null` 型別允許空字串，
  元件把空字串當 falsy 處理等同 `null`，原 15 測未鎖住此邊界（若上游未來用 `error: ''`
  表示「有錯誤但訊息未帶回」會靜默退回無錯誤 UI，正是元件 docstring 自己點名的風險）——
  新增 1 則測試明確鎖住此為既有/接受行為（15→16 tests）；②（未採納）單一測試同時斷言
  tone 顏色與無 alert 兩件事，純風格建議、因果關聯合理，維持現狀。reviewer 獨立核對
  `container.querySelector('[role="status"] > div')` 精準命中 `Card` 的 div（非內層
  flex-row div 或 alert div）、`hexToRgb` 手法對 `Card` 的 border shorthand 屬性同樣
  適用、無跨檔案 theme/localStorage 污染，並實際重跑測試檔確認全過。
- **誠實揭露**：本次是純測試新增，元件本體零修改，無新的生產邏輯風險；新增測試只鎖住
  `ScenarioMountBanner` 元件自身「收到 props 之後畫什麼」，不覆蓋
  `ScenarioMountContext`/`useScenarioMountData` 如何把 fetch 狀態往下傳這條路徑（該
  路徑已有既有 `contexts/__tests__/ScenarioMountContext.test.tsx` 涵蓋）。
- **Reference**: [`work-logs/2026-09/2026-09-26-scenariomountbanner-render-tests.md`](work-logs/2026-09/2026-09-26-scenariomountbanner-render-tests.md)

---

### WMOM-20260513-01 — UI 改版 v2（placeholder — 等劉老師補新設計交接書）

- **Status**: open (placeholder — **設計規範未提供前不開工**)
- **2026-12-23**：新的介面方向已經定了——windMindOM 前面做 3D 入口（DEC-20261223-01，`docs/architecture/3d-interface-evaluation.md`）。整個介面的改版以那一份為準；這一項留著，等劉老師決定現有頁面還要不要另外改版，不要就關掉。
- **Milestone**: 未排（待 spec 後決定 M4 後半 / M5）
- **Priority**: TBD（依劉老師對外 demo 與客戶溝通的時程急迫度決定）
- **Estimate**: TBD（依改版幅度 — 微調 1d / 重畫 3-5d / 換主題系統 1 週）
- **Source**: 2026-05-12 劉老師提及「想修改 UI」；2026-05-07 WMOM-20260507-01 完成 Calm Operator 後，劉老師可能想做 v2 iteration

#### 背景

- 2026-05-07 已完成 WMOM-20260507-01「前端 UI 改版（A · Calm Operator + 雙主題）」
- 既有設計 source 已歸檔在 [`docs/design/2026-05-07-ui-source/`](docs/design/2026-05-07-ui-source/)（WMOM 介面改版交接書 / app/VA-VC.jsx / variants/V1-V3.jsx / shared/MiniDashboard / 各 HTML mockup）
- 劉老師 2026-05-12 表示有新 UI 想法

#### Description（待補）

下列為 placeholder，**劉老師需補完才能開工**：

- [ ] 新版設計交接書（類似 2026-05-07 那份 markdown）
- [ ] 主要要改哪幾頁？（FarmOverview / TurbineDetail / MaintenanceHub / CostPage / HistoryPage / Workflow / Reports 全動還是局部）
- [ ] 主題系統異動嗎？（保留鼠尾草綠+翡翠玻璃 / 換新色 / 加第三主題）
- [ ] 字型異動嗎？（保留 DM Serif + Manrope + JetBrains Mono / 換）
- [ ] 元件庫 (`frontend/components/ui/`) 要新增哪些？或重做哪些？
- [ ] 是否影響 backend schema 或 API contract？（默認否）

#### Acceptance（待補）

- [ ] `npx tsc --noEmit` 0 errors
- [ ] `npx vite build` 成功
- [ ] 全頁面在 light + dark 兩主題下 visually consistent
- [ ] 不破壞既有 functionality（hooks / API / modal flow 全保留）
- [ ] 留新版交接書到 `docs/design/{YYYY-MM-DD}-ui-source/`

#### Depends on
- 劉老師補 spec

#### Blocks
- 無（純美術 polish，不卡主線功能）

#### Notes for daily routine
- **此 issue 因缺 spec 暫時跳過** — daily autonomous worker 不要 pick 起來做
- 等劉老師補完 description 區塊後改 status，再進排程

---

### WMOM-20260513-02 — app 內情境導覽模式（GuidedTourPage）

- **Status**: done（2026-07-17 完成）
- **Milestone**: M5（2026-09）
- **Priority**: medium（demo polish；對運維廠商展示時，以真實 UI 元件演練 5 個情境，跑通一條龍 demo）
- **Owner**: Claude (session 2026-07-17)
- **Completion summary**:
  - ✅ **`frontend/components/tour/GuidedTourPage.tsx`**：建立 app 內情境導覽頁面，使用真實 UI 元件庫（Card / Stat / StatusPill / Btn / MiniSparkline）與 sage/emerald 雙色主題。
  - ✅ **5 大導覽情境**：(1) 監控總覽 (2) 告警查手冊 (3) 工單閉環 (4) 安全庫存自動叫料 (5) 運維月報與 LCOE。
  - ✅ **鍵盤與按鈕前進**：支援鍵盤左右方向鍵與上方章節選單切換步驟。
  - ✅ **tests/vitest**：補上對應的 React components render 測試。

#### Description

A10 完成 Layer A pytest E2E（6 個 test 跑完整 lifecycle）+ Layer B 純靜態
`DemoOrchestratorPage.tsx` skeleton；此 follow-up 把兩個缺口補完：

**Part A — Demo Orchestrator UI 接 API（1-1.5d）**

- `frontend/components/demo/DemoOrchestratorPage.tsx` 從 skeleton 進化成可執行
- 「Run Full Demo」按鈕走 11 個 step：建單 → 派工 → 開始 → MR → 3 階 approve → receive → finish → 工單 2 階 approve → 月報
- 每 step 顯示 running / done / skipped + 可逐步暫停 / reset
- 確保 step list 與 `tests/e2e/test_fault_to_signoff_lifecycle.py::_walk_happy_lifecycle` 順序對齊（程式碼裡留 cross-reference comment）

**Part B — 真 simulator + canonical alarm code（1-1.5d）**

A10 為 mock 簡化用了字串 `"GBT_TEMP_HIGH"` 當 `source_alarm_code`，但 monitoring 層
（`modules/monitoring/simulator/physics/fault_engine.py`）的 alarm 結構是
`{type: "T1"|"T2"|"A", code: int}`。Follow-up：
- 抽 shared constant：`shared/alarm_codes.py` 定義 canonical Z72 alarm taxonomy
- E2E test 改用 canonical schema（e.g. `"T1:301"` for gearbox temp high）
- `tests/e2e/test_fault_to_signoff_lifecycle.py::_walk_happy_lifecycle` Step 1 改成
  真的呼叫 `simulator.inject_fault(scenario="gearbox_temp_high")` + assert SCADA tag delta
- 另加 INSPECTION over-use variant（`estimated_qty=1, actual_qty=2`），驗 receive
  endpoint 對「actual > estimated」的業務規則（cap at estimated vs allow over-use —
  需 product decision）

#### Acceptance
- [ ] DemoOrchestratorPage「Run Full Demo」按鈕端到端跑通 11 step → CLOSED + 月報
- [ ] Shared alarm code taxonomy 被 monitoring + workflow + E2E test 三方共用
- [ ] E2E test 改用真 simulator fault injection（不再用字串 mock）
- [ ] INSPECTION over-use variant 新增 1 個 test
- [ ] 全 backend + frontend 0 regression

#### Depends on
- WMOM-20260509-10（A10）已完成 ✓

#### Blocks
- 無（M5 demo polish）

---

### WMOM-20260526-01 — Frontend 測試基礎設施（vitest + RTL）導入 + 兩 hook 回歸測試

- **Status**: done（2026-05-26 完成 — autonomous daily worker）
- **Milestone**: M4 後續 / 工程基礎設施
- **Priority**: medium（不阻塞 demo，但是前 3 次 wrap-up 重複推薦的技術債）
- **Estimate**: 0.5 工作天 → **實際 ~0.5d**（frontend only）
- **Owner**: Claude（session 2026-05-26）
- **Branch**: `claude/upbeat-davinci-aDiqG`
- **Source**: 5/19 / 5/22 / 5/23 wrap-up 重複留的「建議另開 issue 導入 vitest+RTL」
- **Completion summary**:
  - ✅ 框架就位：`frontend/package.json` 加 `test` / `test:watch` script + devDeps
    （`vitest@^3` / `jsdom` / `@testing-library/react@^16` / `@testing-library/dom`，版本 pin 進
    `package-lock.json`）
  - ✅ `frontend/vitest.config.ts`（新）**刻意獨立於 vite.config.ts** → `vite build` 仍只讀
    vite.config.ts，production build 零變動；`globals: false` 讓 tsconfig 不需加
    `vitest/globals` types
  - ✅ `useCostData.test.ts`（5 tests）守 WMOM-20260504-13 AbortController 防 race：
    happy path / **race（舊 run 後到不蓋新結果）** / AbortError 不進 error / 一般 Error 進 error / reset 清空
  - ✅ `useRealtimeData.test.ts`（5 tests）守 WMOM-20260504-12 WS 殭屍重連洩漏：
    單一連線 / message 映射 / unmount 解除四 handler + close / **disposed guard（殭屍 onclose 不重連）** / 正常 3s 重連
  - ✅ Verify：`vitest run` 11 passed；`tsc --noEmit` 0 errors；`vite build` 748 modules / 0 errors
    （模組數與導入前一致 = 測試檔/設定未進 bundle）；backend frontend-only zero regression
  - ✅ Code review（code-reviewer subagent）0 must / 4 should / 4 nice：4 should 全採納
    （SF#1 拆出「reset 中止 in-flight」deferred 測試[原測試名稱聲稱守該路徑但 reset 時已無
    in-flight，abort 為 no-op]、SF#2 race 改 `await act(async)` 去 RTL warning、SF#3 補 race
    後 `loading===false` 斷言、SF#4 移除誤用 `waitFor`）+ 3 nice 採納（disposed StrictMode
    取捨註解 / fetch mock 去多餘 microtask / config setupFiles TODO）；#8 不採納（兩路徑各自有 test）
- **後續技術債（本 PR 觀察到）→ 已由 WMOM-20260527-01 解決（2026-05-27）**：
  1. ~~`requirements.txt` 未列 test deps~~ → 補 runtime 缺漏 + 新增 `requirements-dev.txt`
     （查證 openpyxl/aiosqlite 實際無 import，未列）
  2. ~~numpy 未 pin → cost pinned 測試 `!=` float drift~~ → 改 `math.isclose`/`pytest.approx`
     容差比對（pin numpy 不足以解決：實測跨平台 BLAS 在 numpy 1.x/2.x 下皆 drift）
- **Reference**:
  - [`frontend/vitest.config.ts`](frontend/vitest.config.ts)
  - [`frontend/hooks/__tests__/useCostData.test.ts`](frontend/hooks/__tests__/useCostData.test.ts)
  - [`frontend/hooks/__tests__/useRealtimeData.test.ts`](frontend/hooks/__tests__/useRealtimeData.test.ts)
  - [`work-logs/2026-05/2026-05-26-frontend-test-infra.md`](work-logs/2026-05/2026-05-26-frontend-test-infra.md)

---

### WMOM-20260528-01 — Frontend 元件層回歸測試擴充：workflow statusUtils + reporting formatters 純函式

- **Status**: done（2026-05-28 完成 — autonomous daily worker）
- **Milestone**: M4 後續 / 工程基礎設施（不阻塞 demo）
- **Priority**: medium（5/27-01 + 5/27-02 兩份 handoff + vitest.config.ts TODO 都列為候選的「擴大 frontend 元件層測試」）
- **Estimate**: 0.5 工作天 → **實際 ~0.4d**（frontend only）
- **Owner**: Claude（session 2026-05-28）
- **Branch**: `claude/upbeat-davinci-5K3LM`
- **Source**: WMOM-20260526-01（vitest+RTL 基礎設施）導入後的自然續作；handoff 反覆推薦
- **Completion summary**:
  - ✅ **切入點**：先測最高 ROI、零脆弱的**純函式層**（無 React / async / DOM → 確定性高、
    不脆弱），**不動 `vitest.config.ts`**（純函式不需 jsdom matcher / setupFiles → 基礎設施零變動）
  - ✅ `frontend/components/workflow/__tests__/statusUtils.test.ts`（**21 tests**）：
    - 10 個 label 函式 en/zh 雙語**窮舉**：用 service 匯出的 `*Values` runtime 陣列迭代 +
      `Record<Enum, [en, zh]>` 期望表 → **compile-time 窮舉**（新增 enum 漏補期望值 tsc 立刻紅）
    - 4 個 tone 函式窮舉（`Record<Enum, PillTone>`，確認 switch 無漏 case）
    - `fmtDateTime`/`fmtDate` 驗明確 Asia/Taipei（UTC+8）：`2026-01-15T18:30:00Z → 2026-01-16 02:30`
      （跨午夜進位證實套了時區、不隨 runner timezone 漂移；封存 WMOM-20260509-06 Must-fix #1）
      + null→「—」+ 無法解析→原樣回傳（附註解標明 source 現行 fallback）+ lang fallback 雙重 cast
  - ✅ `frontend/components/reporting/__tests__/formatters.test.ts`（**9 tests**）：
    `fmtMoneyDecimal` null/空/非有限→「—」契約、小額/千級/百萬級分級（含 1e3 / 1e6 上下界 +
    999_999.99 鄰界鎖門檻方向）、負值保留負號、parseFloat 寬鬆解析；`fmtPct` 百分比 + NaN 鎖現況
  - ✅ **Verify**：vitest 11→**39 passed**；`tsc --noEmit` 0 errors；`vite build` 918.27 kB
    （測試檔未進 production bundle、大小持平）；backend 未動 zero regression（baseline 570 passed / 1 xfailed）
  - ✅ **Code review**（code-reviewer subagent）2 must / 3 should / 2 nice → 全評估後採納：
    - MF#1 `fmtPct` NaN 無防禦 → 查 caller（MonthlyReportPanel KPI ratio 型別 `number`）確認
      null/undefined 被簽章擋住、非真 bug → **不動 source**（無真 bug + 無 product decision），
      補鎖現況 `NaN→'NaN%'` test + 註解使契約顯性
    - MF#2 `fmtDateTime` 原樣回傳 → 加註解說明為 source 現行 fallback（壞資料外顯）、鎖住防改動
    - SF#3 補負值 1e3 邊界 `-1000`；SF#4 lang fallback 雙重 cast 真正打退化分支；SF#5 補
      999_999.99 鄰界（k/M 分級方向）
    - SF#6 → reviewer 自降 nice（與既有 `useCostData.test.ts` describe 風格一致）；N#7 parseFloat
      副作用註解採納；N#8 environment pragma 不採納（與既有 hook 測試一致）
- **Reference**:
  - [`frontend/components/workflow/__tests__/statusUtils.test.ts`](frontend/components/workflow/__tests__/statusUtils.test.ts)
  - [`frontend/components/reporting/__tests__/formatters.test.ts`](frontend/components/reporting/__tests__/formatters.test.ts)
  - [`work-logs/2026-05/2026-05-28-frontend-statusutils-formatters-tests.md`](work-logs/2026-05/2026-05-28-frontend-statusutils-formatters-tests.md)
- **Depends on**: WMOM-20260526-01（done）
- **Blocks**: -

---

### WMOM-20260529-01 — Frontend mock login 身份核心回歸測試：mockUsers 純函式 + fixture 契約

- **Status**: done（2026-05-29 完成 — autonomous daily worker）
- **Milestone**: M4 後續 / 工程基礎設施（M6 demo-critical 身份層的測試守護）
- **Priority**: medium（mock login 是 M6 客戶 demo 跑完整 lifecycle 的關鍵，此前零測試）
- **Estimate**: 0.4 工作天 → **實際 ~0.4d**（frontend only）
- **Owner**: Claude（session 2026-05-29）
- **Branch**: `claude/kind-faraday-CWVM3`
- **Source**: WMOM-20260526-01（vitest+RTL 基礎設施）+ 5/28 純函式測試 pattern 的自然續作；挑 demo-critical 且零脆弱、零新依賴的目標
- **Completion summary**:
  - ✅ **切入點**：mock login 身份核心 `frontend/services/mockUsers.ts`（WMOM-20260510-01 Part B）。
    `getCurrentActorId()` 是**非 React 模組（service callback）唯一同步身份來源**，所有 dispatch /
    approve API call 的 actor_id 都從這裡來；M6 demo 三階簽核（employee→leader→treasury）全靠 4 個
    fixture user。此前零測試。只依賴 localStorage（vitest.config.ts `environment:'jsdom'` 已提供）→
    **零 DOM render、零新依賴、不動 `vitest.config.ts`**
  - ✅ `frontend/services/__tests__/mockUsers.test.ts`（**20 tests**，新建 `services/__tests__/` 目錄）：
    - **fixture 契約（8）**：4 user / id 唯一 / UUID 分段格式（placeholder） / 全 is_active（資料前提，
      非 UI） / email 唯一且 @wmom.dev / roles 用 `Record<string,ReadonlyArray<MockUserRole>>` 期望表
      窮舉（value=compile-time、key=runtime 兩層保護；sort 後比對鎖成員集合不鎖順序） /
      只有 Owner 標 dev_mode_only 且唯一含 owner role / 非 Owner 三人皆非 dev_mode_only
    - **DEFAULT_USER 與常數（2）**：DEFAULT_USER===MOCK_USERS[0]===Alice 且 roles 僅 `['employee']`
      （最低權限安全預設） / `ACTOR_ID_STORAGE_KEY==='wmom_actor_id'`（跨模組持久化契約）
    - **findMockUser（3）**：null/undefined/空字串→null / 每個合法 id→正確 user / 未知 id→null + 大小寫敏感
    - **getCurrentActorId（7）**：無值→Alice / 合法 id→原樣 / **Owner（dev_mode_only）id 仍回傳（不過濾）** /
      未知 id→fallback Alice（安全：拒絕非 fixture 身份進 API call） / 空字串→fallback / 回傳值恆為已知
      fixture id / **SSR（`typeof window==='undefined'`）→fallback（`vi.stubGlobal` 打到 source:95 guard）**
    - 型別層 sanity：`_typeGuard: MockUser` 編譯期鎖介面欄位結構
  - ✅ **Verify**：vitest 39→**59 passed**（+20）；`tsc --noEmit` 0 errors；`vite build` 918.27 kB
    （測試檔未進 production bundle、大小持平）；backend 未動 zero regression（baseline 570 passed / 1 xfailed）
  - ✅ **Code review**（code-reviewer subagent）1 must / 5 should / 3 nice → Needs revision → 全採納後 approve：
    - MF#1 SSR guard 不可達且零測試 → 加 `vi.stubGlobal('window',undefined)` test 真正打到分支
    - SF roles 順序過緊→改 sort 鎖集合；getCurrentActorId happy path 補 Owner 特例；is_active 命名改「資料前提」；
      expectedRoles 註解改正兩層保護描述；UUID_SHAPE→PLACEHOLDER_UUID_SHAPE 減混淆
    - nice：_typeGuard 限制註解、移除冗餘 afterEach（與 useCostData 風格對齊）
- **Reference**:
  - [`frontend/services/__tests__/mockUsers.test.ts`](frontend/services/__tests__/mockUsers.test.ts)
  - [`frontend/services/mockUsers.ts`](frontend/services/mockUsers.ts)（被測 source）
  - [`work-logs/2026-05/2026-05-29-mockusers-identity-tests.md`](work-logs/2026-05/2026-05-29-mockusers-identity-tests.md)
- **Depends on**: WMOM-20260526-01（done）/ WMOM-20260510-01 Part B（done — 被測 source）
- **Blocks**: -

---

### WMOM-20260529-02 — 專案文件大整理：清過時 digiWT 重複檔 + ISSUES changelog 抽 archive + M5/M6 epic + routine prompt

- **Status**: done（2026-05-29 完成 — 劉老師交辦）
- **Milestone**: 工程基礎設施 / 文件治理
- **Priority**: medium（文件債清理，提升新 session / 其他 AI 工具接手效率）
- **Estimate**: ~0.5 工作天
- **Owner**: Claude（session 2026-05-29，劉老師交辦）
- **Branch**: `claude/kind-faraday-CWVM3`
- **Source**: 劉老師 2026-05-29 交辦「重新整理專案文件」4 點需求
- **Completion summary**:
  - ✅ **清過時 digiWT 重複檔**（root 殘留未隨 windMindOM 更新者）：
    - `README.md` 重寫為 windMindOM（原標題還是 `# digiWindTurbine`、0 處提 WMOM）
    - `AGENTS.md` / `GEMINI.md` 改為指向 `CLAUDE.md` 的薄 pointer（原為 digiWT 描述、port 8000）
    - 刪 `project.md` / `idea.md`（digiWT 專案描述，被 PRODUCT_VISION 取代）
    - 刪 `docs/daily_report.md`（停 2026-05-01）/ `docs/session_handoff.md`（停 2026-05-07，被 work-logs 每日 wrapup 取代）
    - 刪 root `package-lock.json`（`{"name":"digiWindTurbine"}` 空殼 stray）/ `docs/product/pitch_deck_v0.4_todo_revise.pptx`（被 v0.8.1 取代且放錯層）
    - `TODO.md` 刷新為 M5 現況（原停在 2026-05-05「本月 M1」）
  - ✅ **移除外部專案 dump** `z72SCADA_New/`（13 tracked 檔，檔名帶 `(1)`/`(2)` 下載重複後綴，CLAUDE.md §12「不 fork 他 repo 程式」；M3 設計擷取已產出 `docs/design-notes/m3/`，raw dump 無用）+ 清 `.gitignore` 相關行
  - ✅ **`docs/design/2026-05-07-ui-source/`** 只留 `WMOM 介面改版交接書.md`（設計決策紀錄），刪 .jsx/.html/promo 原型（UI 已實作，WMOM-20260507-01 done）
  - ✅ **ISSUES.md 瘦身**：頂部累積 8 筆 session changelog → 抽最舊 7 筆到 `docs/legacy/issues_changelog_archive.md`、頂部只留最近 1-2 筆 + archive pointer
  - ✅ **新增「🎯 未來大目標（M5/M6 epics）」區塊**（維持 ISSUES.md 為 bot 友善 single source，大目標清晰拆解：M5-1~6 RAG + mobile、M6-1~6 PoC + 合約，標 🔵 autonomous / 🟡 需劉老師）
  - ✅ **routine prompt 更新**：新增 `docs/routines/autonomous-daily-worker-prompt.md`（修正 504→570 baseline、移除已 done 的 A6/A7/A10/WMOM-20260510-01、改讀最新 handoff 而非 5/10）+ 更新 `docs/routines/daily-workflow.md` 過時處
  - ✅ 清本機快取（`__pycache__`/`.pytest_cache`/`frontend/dist`，皆 gitignored、未進 repo）
  - ✅ **Verify**：backend 570 passed / 1 xfailed、frontend vitest 59 / tsc 0 / vite build OK（純文件 + 死碼移除，零 code regression）
- **Decision（劉老師 2026-05-29 回覆 Q1-Q4）**：Q1 移除 z72SCADA_New / Q2 只留交接書.md / Q3 維持 ISSUES.md + 加 epic 區塊 / Q4 changelog 抽 archive 留最近 1-2 筆
- **Reference**:
  - [`work-logs/2026-05/2026-05-29-docs-reorg.md`](work-logs/2026-05/2026-05-29-docs-reorg.md)
  - [`docs/legacy/issues_changelog_archive.md`](docs/legacy/issues_changelog_archive.md)
  - [`docs/routines/autonomous-daily-worker-prompt.md`](docs/routines/autonomous-daily-worker-prompt.md)

---

### WMOM-20260527-01 — CI/baseline 技術債清理：requirements-dev.txt + cost pinned 容差比對

- **Status**: done（2026-05-27 完成 — autonomous daily worker）
- **Milestone**: 工程基礎設施（不屬特定 milestone）
- **Priority**: high（known blocker — 擋住每個 daily session 的乾淨 baseline + 新 sandbox bootstrap）
- **Estimate**: 0.5 工作天 → **實際 ~0.5d**（測試 + 依賴宣告，未碰 production engine 邏輯）
- **Owner**: Claude（session 2026-05-27）
- **Branch**: `claude/upbeat-davinci-svpIQ`
- **Source**: WMOM-20260526-01 §後續技術債 1+2；STATUS.yaml next_milestone「requirements-dev.txt + numpy pin 小工」
- **Completion summary**:
  - ✅ **依賴宣告**：`requirements.txt` 補先前漏列、app 實際 import 的 runtime 依賴
    （`sqlalchemy>=2.0` / `pandas>=2.0` / `reportlab>=4.0` / `jinja2>=3.1`）；新增
    `requirements-dev.txt`（`-r requirements.txt` + `pytest>=8.0` / `pytest-asyncio>=0.23` /
    `httpx>=0.27`）。查證 `aiosqlite` / `openpyxl`（5/26 note 曾列）全 repo 無 import → 不列。
  - ✅ **root cause 確認**：cost 3 個 pinned 測試（var_fluct year_1 / monte_carlo percentiles /
    cost_api mc seed42）在本 sandbox 必紅，差異在 float64 最後一位。pin baseline 在 Windows
    量測、sandbox 為 Linux + OpenBLAS；**實測 numpy 1.26.4 與 2.4.6 在 Linux 下都與 Windows
    pin 差最後一位** → 是跨平台 BLAS 累加 ULP drift，非單純 numpy 版本（故「pin numpy」不足以解決）。
  - ✅ **修法**：新增 `modules/cost/tests/pin_tolerance.py`（`pin_approx` = `pytest.approx(rel=1e-9,
    abs=1e-6)` / `pin_equal` = `math.isclose(rel_tol=1e-9, abs_tol=1e-6)`，非數值退回 `==`）；
    5 個 cost 測試檔改容差比對（var_fluct / monte_carlo / k13_equivalence loop 用 `pin_equal`；
    cost_api / adapter direct-assert 用 `pin_approx`）。**刻意保留 exact `==`** 於整數
    （year/index/seed）、`failure_multiplier`（1.5/2.0/3.0）、engine round() 過的值
    （summary npv 2 位、lifetime_availability 6 位、整數值金額）—— 跨平台確定性。
    `rel_tol=1e-9` 仍守 **9 位有效數字** → 真 regression 攔截力不變，只吸收 ~1e-15 平台噪音。
  - ✅ **Verify**：cost 測試在 `numpy 1.26.4` 與 `numpy 2.4.6` 下**皆 84 passed / 1 xfailed**
    （證跨版本 robust）；完整 backend `pytest modules/{workflow,cost,reporting}/tests/`
    → **568 passed / 1 xfailed，3 個 numpy drift 消除**。唯一剩 fail
    `test_concurrent_dispatch_one_loses_when_stock_short` 是既有 SQLite WAL flaky concurrency
    （單跑通過已驗證，與本 PR 無關）→ 相較先前 baseline（本 sandbox 永遠 3 紅）**嚴格改善**。
  - ✅ Code review：code-reviewer subagent（採納情形見 work-log §4）
- **Reference**:
  - [`modules/cost/tests/pin_tolerance.py`](modules/cost/tests/pin_tolerance.py)
  - [`requirements-dev.txt`](requirements-dev.txt) / [`requirements.txt`](requirements.txt)
  - [`work-logs/2026-05/2026-05-27-ci-baseline-pin-tolerance.md`](work-logs/2026-05/2026-05-27-ci-baseline-pin-tolerance.md)

---

### WMOM-20260527-02 — 修復並發 dispatch flaky 測試：實作 BEGIN IMMEDIATE 寫入序列化

- **Status**: done（2026-05-27 完成 — autonomous daily worker，本日第二個 session）
- **Milestone**: 工程基礎設施 / M4 正確性（不屬特定 milestone）
- **Priority**: high（known blocker — baseline 唯一剩的 flaky 紅燈，污染每個 daily session preflight；同時是 single-farm 部署的庫存超扣正確性 bug）
- **Estimate**: 0.5 工作天 → **實際 ~0.4d**
- **Owner**: Claude（session 2026-05-27）
- **Branch**: `claude/upbeat-davinci-2imrR`
- **Source**: 開工 preflight — `test_concurrent_dispatch_one_loses_when_stock_short` 連跑 5 次 3 pass / 2 fail
- **Root cause**:
  - `dispatch_request()`（material_request_repository.py:355）對庫存做 read-modify-write：
    `SELECT stock` → Python 端算 → `UPDATE` 扣減 + 寫 cost_ledger → commit。
  - **`with_for_update()` 在 SQLite 是 no-op**；**pysqlite 預設 `BEGIN DEFERRED`**，寫鎖
    （RESERVED lock）延後到 transaction 內第一次寫才取得。
  - 兩個並發 dispatch 都先 SELECT 讀到同一份 `stock=5`、各扣 4 都通過 `≥0` 檢查、各自
    UPDATE commit → **lost update / 超扣**（兩個都成功，但庫存只夠一個）。
  - `inventory_repository.py:105` docstring + 本檔 A2 acceptance（line 1013）早已**聲稱**靠
    「BEGIN IMMEDIATE + WAL + busy_timeout 序列化」，但 `_get_engine` 從未真的接上 ——
    文件聲稱卻未實作的 invariant。
- **Completion summary**:
  - ✅ **修法**：`modules/workflow/repository/work_order_repository.py`（全 workflow repo:
    work_order / inventory / material_request / signoff 共用此單一 `_get_engine`）套 SQLAlchemy
    官方 pysqlite serializable recipe —— connect listener `_set_sqlite_pragmas` 加
    `dbapi_conn.isolation_level = None`（關掉 driver 自動 BEGIN，轉 autocommit，PRAGMA 仍生效）；
    新增 begin listener `_begin_immediate` 發 `BEGIN IMMEDIATE`（transaction 一開始 grab
    RESERVED 寫鎖）；`_get_engine` `sa_event.listen(eng, "begin", _begin_immediate)`。
    效果：第二個並發交易的 BEGIN 被 busy_timeout(5s) 擋到第一個 commit/rollback 後放行，
    屆時讀到已扣減的最新 stock → 正確 raise `InsufficientStock`。WAL 仍允許並發讀，只序列化寫入。
  - ✅ **regression test**：`test_dispatch_atomic_transaction.py` 新增
    `test_engine_serializes_writes_with_begin_immediate` —— 直接斷言 engine `isolation_level is None`
    + begin listener `_begin_immediate` 已註冊（不依賴 thread timing），防未來移掉 listener 又退回 flaky。
  - ✅ **Verify**：`test_concurrent_dispatch_one_loses_when_stock_short` 連跑 **20/20 pass**
    （改前約 60%）；dispatch 測試檔 15 passed（+1）；完整 backend
    `pytest modules/{workflow,cost,reporting}/tests/` → **569 passed / 1 xfailed 連跑 3 次確定性**；
    `tests/`（含 e2e + physics）→ **151 passed 零 regression**。baseline 自此完全綠且確定性。
  - ✅ Code review：code-reviewer subagent（採納情形見 work-log §4）
- **與 WMOM-20260509-F6 的關係**：F6 是 M6 若選 PostgreSQL backend 才補的「真實
  `SELECT FOR UPDATE` row-lock integration test」；本 issue 是 SQLite single-farm 路徑的
  正確性 + 測試確定性，兩者正交，本 PR 不碰 PG。
- **Reference**:
  - [`modules/workflow/repository/work_order_repository.py`](modules/workflow/repository/work_order_repository.py)
  - [`work-logs/2026-05/2026-05-27-dispatch-begin-immediate.md`](work-logs/2026-05/2026-05-27-dispatch-begin-immediate.md)

---

## 物理模型 parking lot（學術深度，等 M5 後再評估）

> 不開正式 issue，但記錄在這以避免反覆討論「為什麼還沒做」。
> 投入大、商業 demo 直接價值低；如果劉老師要投 paper 才考慮排期。

| Item | 為什麼 park | 投入估計 | 觸發條件 |
|------|------------|----------|----------|
| 完整 BEM aerodynamic loading distribution | Cp(λ,β) + tower shadow + wind shear + wind veer 已涵蓋 trend 級 demo；BEM 主要對應「葉片 root 細部載荷分布 paper」 | 2-3 週 | 投 Renewable Energy / Wind Energy 期刊章節需要時 |
| Curled-wake model（yaw skew 反向旋轉渦流對） | Bastankhah 2016 線性 deflection + DWM meander 已涵蓋 90% 場景；curled wake 補的是 yaw > 20° 時的細節 | 2 週 | 對齊 NREL FAST.Farm / Floris 比對驗證時 |
| Aeroelastic tower / blade FEM coupling | tower SDOF first-mode + blade 3P/1P modulation 已能看到關鍵特徵；FEM 是月級工程 | 1-2 個月 | 與材料力學 / 結構合作另開 paper 線時 |
| Cooling 系統 radiator fin 細部模型 | 整體換熱 + fouling 已能 demo cooling 故障；fin-level 細節是熱交換器論文用 | 1 週 | 投 Applied Thermal Engineering 時 |
| Sub-transient electrical X"d/X'd 行為 | LVRT/HVRT envelope + ride-through 已涵蓋 grid event；sub-transient 是 power system 細節 | 1 週 | 與 -27 保護電驛協調合併投 paper 時 |

---

## M5-M6 預留區

> ROADMAP 詳見 `docs/product/ROADMAP.md`。
> M4 已展開為 [WMOM-20260509-01..-10](#m4-主線2026-08-workflow-part-2-inventory--reporting)。

- M5 (2026-09)：RAG_Ultimate strategy 對接（Phase 3 ready 否則用 baseline placeholder）+ Demo Orchestrator UI 完整版（接 -10 placeholder）
- M6 (2026-10)：Friendly 廠商現場部署 + 第一份月報送業主沒被退件 + 簽 LOI/合約

---

### WMOM-20260518-01 — MR detail modal 料件表加 SKU+name 顯示（A6 follow-up）

- **Status**: done（2026-05-19 完成；branch `claude/nice-brown-kJDox`）
- **Milestone**: M4 後續 / M5 demo polish
- **Priority**: medium（demo 給現場工程師看更友善；不阻塞 M4 收官）
- **Estimate**: 0.5 工作天 → **實際 ~3 小時**（含 code-review must-fix 採納）
- **Source**: 2026-05-18 WMOM-20260509-06 code review Should-fix #4
- **Owner**: Claude（session 2026-05-19，autonomous daily worker）
- **Completion summary**:
  - ✅ Backend schema：`MaterialRequestItemResponse` 加 `sku/name/unit: Optional[str] = None`
  - ✅ Backend repo：`MaterialRequestRepository.resolve_item_metadata(item_ids)` batch SELECT FROM `inventory_items` WHERE id IN (...)，回 `dict[UUID, ItemMetadata]`；缺漏 item → key omit；空輸入 → `{}` 不打 SQL
  - ✅ Backend router：加 `_enrich_items` + `_build_mr_response` + `_build_mr_list_response` 三個 pure-function helper，用 pydantic v2 `model_copy(update=...)` 不可變 enrichment；9 個 endpoint call site 全切過去
  - ✅ Frontend types：`MaterialRequestItem` interface 加 `sku/name/unit?: string | null`
  - ✅ Frontend `MaterialRequestDetailModal` items table：4 欄改 6 欄 `SKU | Name | Stock kind | Est qty | Actual qty | Unit`，UUID fallback 保留 monospace title 顯示完整 ID
  - ✅ Frontend receive form：label 從 truncated UUID 改 `SKU · name (est. N unit)`
  - ✅ Frontend returns dropdown：item_id 選單從 UUID 切片改 `SKU · name · est. N unit`
  - ✅ Frontend wizard step 3 review：顯 `SKU · name × qty unit · stock_kind`
  - ✅ 新增 9 個 test（`test_mr_item_metadata.py`）：repo 3（resolve / empty / missing）+ router 3（create / get / list）+ transition smoke 2（dispatch+receive+close + cancel）+ data drift 1（item 刪除後 null fallback）
  - ✅ Backend `python -m pytest modules/{workflow,cost,reporting}/tests/ tests/e2e/` → 526 passed (+9 new) + 1 xfailed + 3 pre-existing numpy drift + 1 flaky concurrency — zero regression
  - ✅ Frontend `npx tsc --noEmit` exit=0；`npx vite build` 3.57s, 748 modules, 917.15 kB (gzip 264.94 kB)
  - ✅ Code-reviewer subagent 找 3 must-fix + 3 should-fix + 2 nice-to-have，**全採納**：
    - MF#1 改 `model_copy(update=...)` 而非 attribute mutation（pydantic frozen 安全）
    - MF#2 加 docstring 註明 enrichment 非 transactional（read-after-fetch 跨 session）
    - MF#3 補 dispatch/receive/close/cancel 4 transition smoke tests
    - SF#1 `Iterable[UUID]` docstring 註明「只消費一次」
    - SF#2 `sqlite3` import 移到頂層 + 註解 SQLite-only（PG 切換見 WMOM-20260509-F6）
    - SF#3 grid SKU 欄寬度 `1fr` → `1.2fr`
    - N#1 `_build_mr_list_response` 空 list 早 return
    - N#2 移除 wizard `InventoryItemSummary.name/unit` 多餘 null guard（types 已 required string）
- **Reference**:
  - [`work-logs/2026-05/2026-05-19-mr-item-sku-name.md`](work-logs/2026-05/2026-05-19-mr-item-sku-name.md)
- **Depends on**: WMOM-20260509-06（done）
- **Blocks**: -
- **Resolution**（2026-05-19 autonomous worker）：
  - Domain `MaterialRequestItem` dataclass 加 3 個 optional metadata 欄位（純 informational，不參與 state machine / dispatch）
  - ORM `MaterialRequestItemORM.inventory_item` viewonly + `lazy="joined"` 自動補 sku/name/unit
  - Repository `_to_domain` 經 relationship 填值，inventory_item None 時三欄保持 None（cross-DB defensive）
  - Schema + frontend TS type 3 欄全 optional 保證向後相容
  - 5 個新 backend test 涵蓋 get / list / transition / dispatch / cross-farm isolation；e2e 6 個全 pass；516 passed (= 511 baseline + 5) + 1 xfailed + 3 pre-existing numpy drift — zero regression
  - PR：claude/issue-WMOM-20260518-01-2026-05-19
  - Work-log：work-logs/2026-05/2026-05-19-mr-item-sku-name.md

---

### WMOM-20260510-01 — Identity / dev mode / mock login + farm `is_offshore` field

- **Status**: done（全 4 part 完成 2026-05-18）
- **Milestone**: M5（2026-09）
- **Priority**: high（demo-blocker — 沒有身份切換無法給客戶看完整 lifecycle）
- **Estimate**: 2-3 工作天
- **Source**: 劉老師 2026-05-10 操作 lifecycle UI 時提出的 3 個關連缺口
- **Progress**:
  - Part A — Backend dev mode：done（merged 2026-05-14, branch `claude/issue-WMOM-20260510-01A-2026-05-14`）
  - Part B — Frontend mock login：done（merged 2026-05-15, branch `claude/issue-WMOM-20260510-01B-2026-05-15`）
  - Part C — Farm `is_offshore` 後端欄位：done（2026-05-18, branch `claude/nice-brown-PTCla`）
  - Part D — Frontend auto-drive start_work weather_window：done（2026-05-18, 同 branch — Part C/D 合併 PR）

#### 背景

2026-05-10 dev session 中發現 3 個彼此相關的設計缺口：

1. **沒有 auth/login 系統** — 所有 actor / assignee / approver 都用 frontend hardcoded `DEV_ACTOR_ID = '00000000-...0001'`
2. **簽核流程需要多角色** — employee → leader → treasury 3 階，但目前同一 placeholder 無法扮多角（且 chain 設計上「同 actor 不能連簽 ≥ 1 階」會擋）
3. **離岸/陸上判斷 hardcoded 在 UI** — `start_work` 對話框讓 user 手動勾「需檢查氣象窗（離岸風場）」，反向 UX。Farm config 沒有 `is_offshore` 欄位

#### 目標

實作 **dev/owner mode + mock login** 讓劉老師（或任何 demo 操作者）可以一個人扮所有角色完整跑 lifecycle，並把 farm 屬性放回 farm config 自動驅動 UI。

#### Description

**Part A — Backend dev mode（0.5d）**
- 加環境變數 `WMOM_DEV_MODE=true` 進 backend
- 啟用時跳過：
  - signoff chain「同 actor 不能連簽 ≥ 1 階」guard
  - 任何「dispatcher 不可同時是 assignee」之類的職責分離 check
- 啟動時 log warning：`⚠ WMOM_DEV_MODE active — auth checks bypassed`
- Production 部署時必須 unset

**Part B — Mock login（1d）**
- 簡易 user table（無密碼）：`name / email / role(s) / is_active`
- 預載 4 fixture：`Alice (employee)` / `Bob (leader)` / `Carol (treasury)` / `Owner (all roles, dev mode only)`
- Frontend 加左下角 user switcher（取代 sidebar lang toggle 旁那個位置 OR 獨立 widget）
- 切換 user 後：`localStorage.actor_id` 換新值，所有後續 API call 帶新 actor_id
- **不做**：登入畫面 / 密碼驗證 / JWT — 那些留給 M5+ 真 auth (WMOM-20260510-02 placeholder)

**Part C — Farm `is_offshore` field（0.5d）**
- `FarmConfig` 加 `is_offshore: bool = False`
- `farms_router` POST/PATCH 接受此欄位
- Frontend：
  - 重新加回 `start_work` dialog 的 weather_window 邏輯 — **依 farm.is_offshore 自動決定**，不再讓 user 勾
  - Onshore：`require_weather_window=false` 直接送
  - Offshore：要求 user 先綁 weather_window_id（M3 設計但 frontend 沒接 — 此 issue 一併補上）

**Part D — Farm 設定頁加 is_offshore checkbox（0.5d）**
- `FarmManagementPage` 或 farm setting modal 加 toggle
- Migration：既有 3 個 farm 預設 false（劉老師 demo 用陸上）+ 「彰化離岸風場台電」手動切 true 驗證 offshore code path

#### Acceptance

- [ ] `WMOM_DEV_MODE=true python run.py`：劉老師一個 placeholder 跑完 corrective lifecycle（建單 → 派工 → 開始 → 領料 3 階簽核 → 完工 → 工單 2 階簽核 → 月報）成功
- [ ] Mock login user switcher 切換 user 後，dispatch / approve action 帶不同 actor_id
- [ ] Onshore farm 的 work order，`start_work` 不再顯示 weather_window 選項
- [ ] Offshore farm（彰化）`start_work` 提示「請先綁定 weather_window_id」並提供選擇 widget
- [ ] 全 backend tests + frontend build 0 regression

#### Depends on
- 無（純獨立功能）

#### Blocks
- M6 客戶 demo（沒有 mock login 給客戶看 demo 會看到「dev placeholder」很不專業）

#### Notes
- **不做** real JWT auth — 那是 WMOM-2026XX-XX（M6+ if customer 真要 PoC 上線）
- Mock login 的 4 fixture user 是 demo 用，production 模式應該被禁用
- Part C 也修「2026-05-10 hot fix 把 weather_window checkbox 拿掉」的暫時方案

---

## 廢棄 / 不做（避免反覆討論）

| Item | 為什麼不做 | 取代方案 |
|------|-----------|---------|
| windMindOM 整合容器（v0.5） | 過度工程；客戶要的是 working tool 不是 framework | Monolithic 5 modules（DEC-20260502-06） |
| Plugin SDK | 同上；M1-M6 內部就 5 個 module 不需要 plugin 抽象 | 直接寫進 `modules/` |
| 4 類 Turbine Adapter ABC | 第一個客戶只有 Z72；過早抽象 | M1 只做 Bachmann Z72；第二個 OEM 再考慮 |
| Workflow Hub 獨立 service | 一個 dev 維運不來 | 留在 monolith 內 `modules/workflow/` |

詳見 `docs/product/decision_log.md` DEC-20260502-06。
