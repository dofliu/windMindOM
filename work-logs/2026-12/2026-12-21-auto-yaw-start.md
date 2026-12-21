# 2026-12-21 — 自動偏航從 PRE-PRODUCTION 起就開（WMOM-20261220-01）

- **Issue**：WMOM-20261220-01（done）；新開 WMOM-20261221-01（偏航在差約 4° 時就停，low，open）
- **決定**：DEC-20261221-01（自動偏航從 PRE-PRODUCTION 起就開，對準了才進 START PRODUCTION）
- **分支**：`claude/awesome-ritchie-zfcb7t`（#286 合併之後從 main `e974c05` 重開）
- **劉老師**：「機組在 PRE-PRODUCTION 和 START PRODUCTION 時不會自動偏航；這兩個狀態現在等風會等比較久。」

## 1. 手冊

`docs/__Z72UserManual.pdf`（經 `shared.manual_pdf.manual_page_texts` 讀）：

- **§6.8.1.1（p.39–40）**：PRE-PRODUCTION「the converter is switched to STANDBY and the yaw control is switched to AUTO
  YAW」；進 START PRODUCTION 的條件：Wind speed OK、Auto yaw active、**Yaw angle OK**、Converter switched on。
- **p.46「Yaw auto」**：開始對風——自動偏航開著（START 之後的預設）、5 秒平均風速 ≥ 3.5 m/s、60 秒平均 ≥ 3.0 m/s、偏差
  （和延遲過的風向標比）超出 ±15°；停止——5 秒平均偏差在 ±2° 內。p.47 偏航煞車 0 / 20 / 210 bar。
- **p.61**：「When the rotor is aligned upwind, the Start Production state is entered.」
- **Appendix D（p.132）**：SDVw5sWndVnEn 3.5、SDVw60sWndVnEn 3、SDYawTmOutFact 5（偏航逾時 223）。

## 2. 改之前

`YawModel.step(wind_direction, is_producing, dt)` 只在 6 對風；起動時機艙沒對準也照樣約 14 秒就併網、偏著發電，發電 60 秒
（延時）後才開始轉。DEC-20261220-01 之後風小時在 5 等風，風向轉了也不動，風回來時偏著併網。

`TurbinePhysicsModel.step` 裡 `_update_state` 在 `yaw.step` 之前跑；故障的偏移（風向標漂移、安裝偏差、打滑）在 `yaw.step`
之後才加上去，偏航控制器追的是真風向（漂移的情境是控制器追偏了的風向標 1，見 `turbine_physics` 那段註解）。

## 3. 改了什麼

- **`simulator/physics/yaw_model.py`**：
  - `step(wind_direction, auto_yaw, dt, wind_ok=True)`——`is_producing` 改名 `auto_yaw`；`wind_ok` 只擋「開始轉」，已經在轉的
    轉到對準為止（手冊的停止條件只有對準）；延時風小時照樣累積（延時模擬的是延遲過的風向標，和風速無關）。
  - `angle_ok`：偏差在死區（±15°）內而且沒有在轉向對準（`_is_yawing` 且偏差 > 2°）；解纜時 False；`auto_yaw` 關著時只看
    偏差。建構時當作對準。
  - `is_yawing` 屬性。常數 `AUTO_YAW_MIN_WIND_5S`（3.5）、`AUTO_YAW_MIN_WIND_60S`（3.0）、`ALIGNED_DEG`（2.0）。
  - 不動亂數：`_output` 每次呼叫都抽一次煞車壓力雜訊，每條路都一樣。
- **`simulator/physics/turbine_physics.py`**：
  - `yaw.step(..., self.tur_state in (4, 5, 6), dt, wind_ok=self._yaw_wind_ok)`。
  - `_update_yaw_wind`：5 秒 / 60 秒滾動平均（`_RollingMean`，和切出判定一樣用本步的有效風速），在 `_update_state` 一開頭
    更新；跟著 `_reset_wind_averages` 重來。
  - 4 → 5：`self._state_timer >= 3.0 and self.yaw.angle_ok`（看上一步的偏航）。
  - 4 裡偏差超出死區、風速條件不夠、沒有在轉、沒有在解纜 → `waiting_for_wind`（風場總覽算待機）；在 4 開始對風時清。風在
    3.0–3.5 m/s 時機組會在 4 等很久（風速 OK、但不夠開始偏航），不設的話總覽一直是起動中。
  - **對風中轉子不轉起來**（審查之後）：`rotor_starting = is_starting and not (tur_state == 4 and not yaw.angle_ok)` 傳給
    `RotorSpeedModel.step`——還沒對準時走 STANDBY 的路（不加速、往 0 減）。轉速模型不看葉片角度，在 4 / 5 一律往運轉轉速
    加速；以前 4 只停 3 秒看不出來，現在強風時葉片還在 76°、機艙偏 90° 的轉子在 4 的幾分鐘就空轉到額定 22.5 rpm。偏差在
    死區內的起動不受影響。

沒改：偏航轉速、死區、延時 60 秒、`post_hold_time`、解纜、煞車壓力的走法；發電中的偏航逐步相同。

## 4. 量測

`/tmp/…/yaw/measure.py`（不進 repo）：舊版是 main 的 `modules/monitoring` + `shared` 用 `git archive` 取出的一份，dt 1 s。

| 情境 | 舊 | 新 |
|---|---|---|
| 6 m/s、偏 90°、4 台 | 4 → 6 約 14 秒、併網時偏 90° | 約 199 秒、偏約 4° |
| 6 m/s、偏 30°、4 台 | 14 秒、偏 30° | 123 秒、偏約 2.4° |
| 自動風況、6 台、6 小時 | 起動 11 秒；轉換 0.67／台／時；發電中 \|風向標 2\| 8.81°；754.6 kWh／台／時 | 起動 116 秒；0.67；8.81°；750.5（−0.5 %，一開始多等的那段） |
| 等風時風向轉 50°、4 台 | 回到發電時偏 50°，發電 60 秒後才轉；30 分鐘 607.0 kWh | 風回來馬上轉，回到發電時偏 42–46°；607.5 kWh |
| 平均 2.5 / 3.0 / 3.5 / 4.0 m/s、4 台、各 3 小時 | 轉換 4.25 / 6.83 / 4.00 / 2.58；15.8 / 34.1 / 61.4 / 90.2 kWh | 4.08 / 6.50 / 4.00 / 2.58；15.3 / 33.3 / 60.5 / 89.0 |
| 12 / 18 / 22 m/s × 偏 90° / 180° × dt 1 / 5 s、各 3 台（`strong.py`） | 4 → 6 約 10–20 秒，併網前轉子 7–10 rpm | 約 190–300 秒，併網前 6–8 rpm（修轉子之前：4 裡就到 22.5 rpm） |

（表中「新」是審查之後的最終版本。）全部沒有 PLC 事件（舊、新都是），不超速。22 m/s、dt 5 s 跑到最後停在 SHUTDOWN 舊版也一樣，
和這次無關。低風速時 4 → 6 的中位數變長（3.0 m/s：210 → 861 秒）：風在 3.0–3.5 m/s 時能起動、但不夠開始偏航，要等風大一點
先對風。

## 5. 範例資料包與出勤卡重播

七個範例資料包重建到暫存資料夾（`/tmp/…/yaw/kit`）比對：

- **01 / 04 / 06 / 07**：除了 manifest 的匯出時間完全相同，沒換檔。06（靜態偏航失準）不變：偏移在 `yaw.step` 之後加，
  情境裡的機組一開始就在發電。
- **02**：WT001 / WT002 / WT004 的 4 → 5 與 5 → 6 各晚 5 秒（一個批次步）——起動時風向和機艙差 15–20°，剛好在死區邊上，雜訊
  讓前一步超出死區；事件數 25 不變。審查之後修了轉子，02 / 05 的讀值再變一次（對風那段轉子不轉），事件、標準答案、出勤卡
  重播都和第一次重建相同；03 不變。
- **03**：讀值變了（等風時也對風），事件 109 筆、內容相同。
- **05**：事件 150 → 142——WT001 在風向快速變化的風場事件裡偏航逾時（223）跳機 3 → 2 次：跳機重啟後在 4 先對風約 4 分鐘
  （07:06:35 → 07:10:25），不再偏著併網馬上又跳。
- 七個資料包的標準答案除了產生時間都相同（`gtdiff.py`）。02 / 03 / 05 與它們的答案檔從暫存資料夾複製進 repo（02 / 05 用審查
  之後重建的 `/tmp/…/yaw/kit2`）。
- **事件題目 62 → 61 題**（05 少一次 223）：全部後端第一次跑時 `tests/test_event_scoring.py::test_baseline_only_reads_the_event_list`
  失敗（寫死 62），改成 61；`docs/integration/event_questions_v1.md` §7 的題數跟著改。基準的第 1 層要點涵蓋率 20.8 %（依事件碼
  22.2 %、三類都有 3.3 %），第 2 層偵測 73.9 %、元件 60.9 % 不變——文件的「約 21 %、約 22 %、約 3 %」不用改。
- **故障出勤卡離線重播**（`tools/replay_fault_cards.py`）：重點訊號被標出 65 / 59 / 47 / 65 / 65 % → 71 / 65 / 53 / 71 /
  71 %（五種資料條件各多 1 張），沒有故障卻標偏高 / 偏低 0 % 不變。多的是 03 的 WT003（233 偏航感測器漂移）：卡片比同場的
  風向標 2 對準偏差（`WYAW_YwVn2AlgnAvg5s`），窗裡（06:30–07:30）WT005 的平均 \|偏差\| 12.0° → 4.2°（以前起動後偏著發電，
  現在起動前就對準），同場的基準不再被拉高，WT003 的 14.0° 就顯出來了。
- `tests/test_rag_starter_kit.py`、`test_event_scoring.py`、`test_briefing_replay.py`、`test_scenario_pack*`：143 passed。
- 合約「健康機組也有事件」補一句：起動時偏差超過 15° 的會在 4 先對風，4 → 5 可能要幾分鐘；之前的資料包 4 → 5 一律約 3 秒。
  欄位不變、不升版本。kit README 沒有寫到受影響的數字，不用改。

## 6. 測試

- **`modules/monitoring/tests/test_auto_yaw_start.py`（新，18 個）**：偏 90° 時 PRE-PRODUCTION 先對風、對準才進 5（t5 − t4 ≥
  60 + 90 / 0.9 秒、進 5 與 6 時偏差 ≤ 5°、沒有 PLC 事件）；偏 10°（死區內）4 → 5 照舊 3 秒、不轉；等風時風向轉 60°，
  2 m/s 與 3.2 m/s 不轉、6 m/s 10 秒內轉；卡在 4 等風夠開始轉算等風、風來了起動、併網時清；已經在轉的風小了照樣轉完（和風
  一直夠的那一份逐步相同）；`wind_ok=False` 不轉、亂數抽樣次數一樣；SHUTDOWN / STANDBY 不偏航；風場引擎 dt 5 s（批次子步）
  3 台偏 90°：先對風再併網、偏差 ≤ 15°、沒有 PLC 事件。審查之後加：在 4 解纜時不算等風、解完照樣起動；對風途中操作員停機
  （正常停機、機艙停在原地、再起動時延時重新算、對準了才起動、沒有 223——操作員起動是 1 → 4 直接起）；強風 12 / 18 m/s ×
  偏 90° / 180° × dt 1 / 5 s（4 裡轉子 < 0.5 rpm、不超速、沒有 PLC 事件；拿掉轉子的修正時 8 個都失敗）。
- **改了的既有測試**（都是起動靠「偏 90° 照樣 14 秒併網」，現在要先對風約 3 分鐘）：
  - `tests/physics/test_envelope.py`：`_spin_up_to_production` 先把機艙對準（陣風的測試要 100 秒內進發電）；兩處
    `is_producing=True` → `auto_yaw=True`。
  - `test_low_wind_states.py`：START PRODUCTION 等風時葉片在起動位置的那個測試先對準。
  - `tests/physics/test_fault_signature.py`：沒有故障時的功率基準先對準。
  - `test_plc_integration.py::test_repeated_protection_trips_block_with_a039_until_operator_reset`：先對準——超速故障在 4 對風
    的那段把轉子帶起來，dt 5 s 時硬體 320 也跳（320 的上限是每小時 1 次），第 2 次跳機就 A039。
  - `test_rng_seeding_determinism.py`：`is_producing=True` → `auto_yaw=True`。
  - 修了轉子之後（起動再慢約 10 秒，轉子從 0 起動）又有三個：`tests/physics/test_consistency.py` 的 V³（10 / 5 m/s 的功率比
    17 倍）、`test_invariants.py` 的能量守恆（量測窗落在起動前，停機中 `WTUR_TotPwrAt` 本來就有 6–26 kW 的雜訊、氣動功率 0
    ——舊版也一樣，對準時新舊逐位元相同）與直驅轉速。都是固定跑 180 秒就開始量，改成先對準。
- 偏航失準情境與巡檢卡：`test_fault_threshold_reach.py`（含 `yaw_misalignment`、`yaw_sensor_drift`）、`test_inspection_card*`
  （3P 振動頻帶、`YAW_DEAD_BAND_DEG` 和 `YawModel().dead_band` 一致）都過。
- 全部後端：見 §8。

## 7. 審查

`code-reviewer` 看了整份 diff（只讀程式、沒跑測試）：0 個必須改、4 個建議改、2 個可以改。它回答的問題：不會永遠卡在 4（解纜
最久約 44 分鐘；死區邊上只要一步落在死區內就進；故障的偏移在 `yaw.step` 之後加，不影響「Yaw angle OK」）；`_yaw_wind_ok` 每步
都在 `yaw.step` 之前重算，不會過期；RNG 抽樣次數不變；223 的允許時間（5 × 偏差 ÷ 0.5 秒）遠大於對風的時間。

- **（建議）解纜時算成等風** → 加 `YawModel.is_unwinding`，解纜時不設；加測試。解纜也可能發生在 4，解完才進 5——手冊的 WAIT
  RESTART 本來就包含解纜，記在決策裡。
- **（建議）風來了、開始對風還算等風** → 在 4 開始對風時清（開始轉之後轉到對準為止，不會來回）。
- **（建議）強風起動沒有測試** → 加了；**做實驗時發現轉子在 4 空轉到額定轉速**，改了（§3「對風中轉子不轉起來」），量測、資料包、
  重播都重跑。
- **（建議）對風途中被中斷沒有測試** → 加操作員停機再起動的測試。
- **（可以改，沒改）**：自動偏航的風速門檻在 `YawModel`（和死區、延時一樣）；起動時也要等 60 秒延時（延遲是風向標的濾波）。
- 可用率：4 照舊算「可運轉」，對風的幾分鐘不影響可用率、也不算進停機少收的錢。

## 8. 收尾

- **全部後端**（CI 的同一組目錄）：
  - 第一次（審查之前的程式）：1 failed / 3625 passed / 13 skipped / 1 xfailed——`test_event_scoring.py` 寫死 62 題（§5）。
  - 第二次（審查之後、修了轉子）：3 failed / 3634 passed——`tests/physics` 的三個（§6），改了之後 `tests/physics/` 327 passed。
    之後只改了這三個測試檔，合起來 3637 passed / 13 skipped / 1 xfailed。
- 前端沒有改，沒有重跑（1661）。
- `ruff --select F,E9`：改到的檔案只有 `turbine_physics.py` 原本就有的兩個 F841。
- 文件：DEC-20261221-01；ISSUES（-20-01 done、新開 WMOM-20261221-01；open 4 / in_progress 2 / deferred 2 / done 214 = 222）；
  STATUS；CLAUDE.md（停機狀態守則加自動偏航、§10）；合約「健康機組也有事件」加一句；`event_questions_v1.md` 的題數。

## 9. 下次怎麼接手

- WMOM-20261221-01（low）：`post_hold_time` 從偏差進入死區算起，轉到差約 4° 就停（手冊是 ±2°）；發電中也一樣、以前就是這樣。
  改了會動到發電中每一次偏航的讀值，照物理改動守則重新確認健康風場、偏航失準情境、3P 門檻、範例資料包、出勤卡重播。
- 其他 open：WMOM-20261206-01（回答文字的判定和人的判定對照，要有學生的回答）、WMOM-20261202-03（H127，等材料）；
  DEC-20261217-01 等劉老師確認。
