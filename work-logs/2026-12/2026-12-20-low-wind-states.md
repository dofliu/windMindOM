# 2026-12-20 — 低風速時的狀態來回（WMOM-20261207-03）：查手冊、照手冊改

- **Issue**：WMOM-20261207-03（done）；新開 WMOM-20261220-01（起動中自動偏航，low，open）
- **決定**：DEC-20261220-01（風小時不停機：STANDBY 在原地等風，起動中與發電中回到 START PRODUCTION 等風）
- **分支**：`claude/awesome-ritchie-zfcb7t`（#285 合併之後從 main `035af6b` 重開）
- **劉老師**：「WMOM-20261207-03：低風速時機組在 SHUTDOWN 和 STANDBY 之間來回，要先查手冊。」

## 1. 重現

`/tmp/…/lowwind/repro.py`（不進 repo）：4 台機組、`set_override` 平均風速（自動紊流）、dt 1 s、各跑 3 小時，數每台每小時的
狀態轉換、轉換的組合、各狀態的時間比例、發電量。改之前：

| 平均風速 | 每台每小時轉換 | 主要的轉換 | 時間比例 | 發電量（kWh／台／小時） |
|---|---|---|---|---|
| 2.5 m/s | 61.2 | 1→2 28.1、2→1 26.7、一套停機再起動 1.3 | 1：62 %、2：16 %、6：20 % | 11.3 |
| 3.0 m/s | 73.6 | 1→2 33.0、2→1 30.8、一套停機再起動 2.0 | 1：23 %、2：23 %、6：50 % | 26.3 |
| 3.5 m/s | 19.0 | 1→2 6.8、2→1 5.2 | 6：89 % | 59.0 |
| 4.0 m/s | 6.2 | 1→2 1.5 | 6：97 % | 88.8 |

原因：`_update_state` 的 1 → 2 只看「風速 ≥ 切入」、2 → 1 只看「風速 < 切入」，沒有遲滯也沒有計時；發電中風速低於
切入 − 0.3 m/s 就要求正常停機（6 → 9 → 1 → 2 → 4 → 5 → 6）。和 2026-12-07 長跑看到的一樣（WT010 一分鐘 13 次、WT011
每 2–3 分鐘一整套停機再起動）。

## 2. 手冊

`docs/__Z72UserManual.pdf`（經 `shared.manual_pdf.manual_page_texts` 讀）：

- **§6.8.1.1（p.39–40）各狀態**：SHUTDOWN＝跳機超過每小時自動重啟上限；**STANDBY＝跳機都已清除**（沒有風速條件）；
  WAIT RESTART＝風太大、解纜、安全檢查、上限內的跳機；PRE-PRODUCTION＝有效的 START 之後，變頻器待命、偏航自動；
  START PRODUCTION＝葉片到起動位置 30°，轉子 > 3.5 rpm 葉片往工作位置走；PRODUCTION＝變頻器開始發電（> 6.0 rpm）；
  NORMAL STOP＝回到 STANDBY 的過渡狀態。進 START PRODUCTION 的條件：Wind speed OK、Auto yaw active、Yaw angle OK、
  Converter switched on。
- **p.61–62 起停順序**：「轉子超過 3.5 rpm（風 > 4 m/s 時就會）葉片往工作位置走。風太小（< 4 m/s）轉不到 3.5 rpm 時，
  葉片留在起動位置，機組等風大到可以起動。」「起動完成後，機組一直運轉到操作員下停機命令或跳機。」手動停機在轉子
  < 2.5 rpm 時停在 STANDBY（有跳機則 SHUTDOWN）。（p.61 寫併網轉速 9 rpm、p.40 寫 6.0 rpm，手冊自己不一致；模擬器用
  6.0，沒動。）
- **Appendix D（p.132）**：低風速的設定值只有自動偏航的啟用條件（SDVw5sWndVnEn 3.5 m/s／5 s、SDVw60sWndVnEn 3 m/s／60 s）；
  p.102 切入 / 切出 3–25 m/s。
- 整本手冊沒有「風小 → 停機到 STANDBY / SHUTDOWN」的路。

## 3. 改了什麼

`modules/monitoring/simulator/physics/turbine_physics.py` 的 `_update_state`（只改風小的分支，風速 OK 時走的路逐位元不變、
不動亂數；`_enter_state` 不抽亂數）：

- **2（STANDBY）**：拿掉「風速不 OK → 1」。風小時在 STANDBY 等；起動照舊要「≥ 切入＋0.6 m/s 持續 10 秒」。
- **4（PRE-PRODUCTION）**：風速不 OK 時計時歸零、在原地等（以前要求正常停機，原因 `low_wind`）。
- **5（START PRODUCTION）**：風速不 OK 時計時歸零——`_sync_progress` 跟著歸零，`_calc_pitch` 把葉片帶回起動位置 30°；
  進 6 要風速 OK（以前要求正常停機）。
- **6（PRODUCTION）**：風速 < 切入 − 0.3 m/s → 回到 5，`_shutdown_cause = "below_cut_in"`（以前 `_request_stop("normal",
  "below_cut_in")` → 9 → 1）。`_request_stop` 的 `plc.note_protection_stop` 不需要（不是保護停機）。
- **`waiting_for_wind`**（新屬性；類別層預設 False，`__init__` 與 `reset` 也設）：起動或發電被風太小打斷時設（4 / 5 風速不
  OK、6 → 5），併網或離開 4 / 5 時由 `_enter_state` 清。`engine._scada_to_output` 這時給 `operational_state` IDLE——不然風小時
  整座風場在總覽是「運轉中、0 kW」（`STARTING` 對到前端的 OPERATING）。`WTUR_TurSt` 照手冊仍是 4 / 5，資料包、對外 API、
  OPC UA 只給 SCADA tag，不受影響。前端機組詳情的「為何不發電」：IDLE 而且在 4 / 5 寫「等風中 — 葉片在起動位置，轉速夠了就
  併網」（`TurbineDetail.noPowerReason`）。
- `server/data_broker.py` 的 `_state_transition_fields`：6 → 5 的標題是「Production paused: waiting for wind」（以前所有進 5
  的都叫「Startup / restart transition」）；`answer_access` 重組事件時走同一個函式。資料包的 `stop_reason` 只在進 7 / 9 時填，
  6 → 5 是 null。

沒變的：SHUTDOWN → STANDBY 照舊要風速 OK、沒有跳機、沒有操作員停機 / 維修模式（停機狀態守則）；暴風停機（`wind_ok` 含
`not _storm_stop`，暴風時 4 / 5 / 6 先被 `cut_out` 的正常停機帶走）；跳機、A039、維修鎖、電驛擋起動；可用率把 5 算可運轉
（和以前的 1 / 2 一樣，`OmLoop.classify`）。

## 4. 結果

同一段重現（改之後）：

| 平均風速 | 每台每小時轉換（前 → 後） | 剩下的 | 時間比例（後） | 發電量（前 → 後） |
|---|---|---|---|---|
| 2.5 m/s | 61.2 → 4.2 | 5↔6 3.3 | 5：67 %、6：33 % | 11.3 → 15.8 |
| 3.0 m/s | 73.6 → 6.8 | 5↔6 5.8 | 5：33 %、6：67 % | 26.3 → 34.1 |
| 3.5 m/s | 19.0 → 4.0 | 5↔6 3.0 | 6：92 % | 59.0 → 61.3 |
| 4.0 m/s | 6.2 → 2.6 | 5↔6 1.6 | 6：97 % | 88.8 → 90.1 |

（「後」含一開始的那一次起動 1→2→4→5，各 0.3／小時。）發電量變多：不用再跑一整套停機再起動、也不用等「切入＋0.6 m/s
持續 10 秒」，風回來時比較快回到發電。

## 5. 範例資料包

改的是狀態讀值與事件，不是 tag 註冊表或資料包格式；照物理改動守則把七個範例資料包重建到暫存資料夾比對：

- 01 / 02 / 04 / 05 / 06 / 07：除了 `generated_at` / `exported_at` 之外完全相同（這幾個情境的風況不會低於切入）。
- **03**（陣風、紊流 0.30、6 h）：事件 291 → 109 筆——低風速的正常停機 42 次 → 0，6 → 5 44 次、5 → 6 49 次；剩下的停機都是
  跳機（WT003 233、WT005 336）。標準答案除了 `generated_at` 之外相同。用 `python tools/build_rag_starter_kit.py --only
  z72-starter-03` 重建，結果和暫存的那一份逐位元相同。
- **故障出勤卡離線重播**（`tools/replay_fault_cards.py`）：只差一格——「只有 10 分鐘統計」的重點訊號被標出 71 % → 65 %
  （17 張少 1 張）。是 03 的 WT005（336 葉片 1-3 角度差異）：舊的資料包裡卡片的一小時窗（07:44:45–08:44:45）一開頭有一次
  低風速正常停機（07:44），葉片順槳到 86°，三支葉片的 10 分鐘平均一起偏高（+2.7° 對同場 +1.0°），所以被標「偏高」——不是
  看到了葉片之間的差異；新的資料包沒有那次停機，平均都正常（−0.08 / +0.01 / −0.15°）。原始 10 秒資料照樣標出（65 % 不變）。
  `test_briefing_replay.py` 20 個通過。
- kit README（03 的說明）、合約 §「健康機組也有事件」改了說明；合約欄位不變、不升版本（讀取端兩種資料包都要能接受）。

## 6. 測試

- **`modules/monitoring/tests/test_low_wind_states.py`（新，12 個）**：近切入快速擺動時 STANDBY 不退回 SHUTDOWN；
  PRE-PRODUCTION 風小時在原地等；START PRODUCTION 風小時葉片在 30° 等；發電中風小時 6 → 5、停機原因 `below_cut_in`→
  `low_wind`、`waiting_for_wind`；風剛過切入（3.1 m/s）轉子轉不到併網轉速時留在 5、一直算等風；6 → 5 的事件標題與資料包
  欄位；風夠時起動順序 1→2→4→5→6 不變；等風時操作員停機 / 維修模式照樣停在 SHUTDOWN；風場引擎 dt 5 s（批次子步）、平均
  3 m/s 自動紊流 2 小時與 dt 1 s（Live 步長）、平均 3.5 m/s 1 小時：每台每小時轉換有上限、沒有 2 → 1、沒有正常停機；等風的
  機組在總覽是 IDLE、`WTUR_TurSt` 是 5、pickle 之後旗標還在。**在舊的狀態機上 10 個失敗**，另外兩個（事件標題——用的是新的
  broker、風夠時的起動順序）兩版都該過。（第一次拿舊版跑時 `server` 是 symlink，`data_broker` 的 `sys.path`
  經 symlink 的實際路徑載到了新的 simulator，8 個全過——改成複製 `server` 才是真的舊版。）
- **`test_plc_integration.py::test_low_wind_start_stop_cycling_is_not_limited`**：以前數進 4 的次數（每個風速週期都重新起動）；
  現在數回到 6 的次數（≥ 15）並要求沒有正常停機（進 9 的次數 0）、沒有 A039、沒有非資訊事件。
- 狀態相關的一批（plc_integration、reset_keeps_fault、scada_service_state_tags、healthy_blade_sync、turbine_presets_in_farm、
  bulk_events、om_loop、alarm_work_orders、crew_and_records、nuisance_events、sensor_faults、scenario_pack）：294 passed、6 skipped。
- 全部後端：見 §8。

## 7. 審查

`code-reviewer`（repo 的審查代理）看了整份 diff：0 個必須改、2 個建議改、4 個可以改。

- **（中）風剛過切入時卡在 5、卻算運轉中**：等風旗標原本是「4 / 5 而且這一步風速不 OK」；6 → 5 之後風回到 3.0–3.2 m/s，
  風速 OK 了但轉子轉不到 6 rpm，機組留在 5（照手冊是對的：轉不到就在起動位置等）、旗標卻是 False，總覽算運轉中。改成起動或
  發電被風小打斷時設、併網或離開 4 / 5 才清，順便不會隨瞬間風速一下待機一下運轉；加測試（3.1 m/s 一直算等風）。
- **（中）6 → 5 看瞬間風速**：和以前 6 → 9 同一個條件；改成平均會動到健康機組在中等風速時的行為，沒改。加 Live 步長（dt 1 s）
  平均 3.5 m/s 的風場測試：新版每台每小時約 5 次（含一開始的起動），舊版約 14 次。
- **（低）停機原因回到發電之後仍是 `below_cut_in`**：以前停機再起動之後也留著（一直是「最近一次」的原因），沒改。
- **（低）每次 5 → 6 呼叫 `plc.on_restart`**：只清物理層保護停機的鎖存與切出的資訊旗標、不動每個碼的計數，沒改，寫進決策。
- **（低）類別層的預設值**：加了 `waiting_for_wind: bool = False`。
- **（低）前端「為何不發電」在 4 / 5 等風、風速 ≥ 3 m/s 時只寫「待機」**：加「等風中」的文案與測試。
- 測試的建議：加了維修模式（和操作員停機一起參數化）、tz-aware 的起點；「風夠時讀值逐位元不變」不寫成釘雜湊的測試（每次改
  物理都要更新），改成這次用舊版與新版各跑一次比：15 / 8 m/s、dt 1 / 5 s、3 台、1 小時，全部讀值（含 `operational_state`）的
  雜湊相同。審查說 CLAUDE.md 動到「歷史回填守則」——看過 diff，只有停機狀態守則與 §10 兩處，是誤讀。

## 8. 收尾

- **全部後端**（CI 的同一組目錄）：3616 passed / 13 skipped / 1 xfailed（19 分 47 秒；審查之前的程式——之後只改了等風旗標、
  加了 3 個測試）。審查的修正之後重跑 `modules/monitoring/tests/` 與 `tests/`：2572 passed / 6 skipped。合起來 3619 passed。
- **前端**：vitest 1661 passed（78 個檔，多 1 個「等風中」、1 個計時器，見下）、`tsc` 0、build OK。
- **PR #286 的 CI**：前端那一項第一次失敗——1660 個測試都過，但有一個 unhandled error（`window is not defined`，
  `TurbineDetail.tsx` 的 `setTimeout(() => setMsg(''), 2000)`）。操作控制卡的訊息 2 秒後清掉，計時器沒在卸載時取消；
  「解除限載」的測試離測試檔結尾不到 2 秒時，計時器在環境拆掉之後才觸發。這段程式之前就有，CI 機器的時間剛好碰到。
  改成計時器記在 ref、換下一則訊息或卸載時取消（`flashMsg`），加一個測試（舊程式失敗、新程式通過）。
- `ruff --select F,E9`：改到的檔案只有 `turbine_physics.py` 原本就有的兩個 F841（`induction_a_yawed`、`nac_vane_raw`，main 上就有）。
- 文件：DEC-20261220-01；ISSUES（-07-03 done、新開 WMOM-20261220-01；open 4 / in_progress 2 / deferred 2 / done 213 = 221）；
  STATUS；CLAUDE.md（停機狀態守則加「風小時不停機」、§10）；合約「健康機組也有事件」的說明；kit README 的 03；部署文件 §10。
- 中途的小插曲：全部測試在背景跑的時候用 `git stash` 比 ruff 的舊結果，工作目錄被換回去約一秒。那一次全部測試照樣全過，
  之後重跑的 `modules/monitoring/tests/` 與 `tests/`（stash 之後開始、讀資料包與模擬器的測試都在這兩個目錄）也全過，結果不受影響。

## 9. 下次怎麼接手

- WMOM-20261220-01（起動中自動偏航，low）：手冊說 PRE-PRODUCTION 起偏航就是自動的（有風速條件），模擬器只在 6 偏航。
  以前停在 1 / 2 時也不偏航，不是這次造成的；但現在等風時停在 5，等得比較久。改了會動到每一次起動的讀值，要照物理改動守則
  重新確認健康風場、偏航失準情境、3P 振動頻帶的巡檢卡門檻、範例資料包。
- 手冊 p.61（9 rpm）與 p.40（6.0 rpm）的併網轉速不一致，模擬器用 6.0，沒動。
- 其他 open：WMOM-20261206-01（回答文字的判定和人的判定對照，要有學生的回答）、WMOM-20261202-03（H127，等材料）；
  DEC-20261217-01 等劉老師確認。
