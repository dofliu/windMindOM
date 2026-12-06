# 2026-12-06 — 保護電驛、SCADA tag 補齊、單齒缺陷（WMOM-20260505-27 / -26 / -28）

- **Issue**：WMOM-20260505-27、WMOM-20260505-26、WMOM-20260505-28（都 done，範圍有縮，見各節）
- **決定**：DEC-20261206-02（電驛與 tag）、DEC-20261206-03（單齒缺陷）
- **分支**：`claude/awesome-ritchie-zfcb7t`
- **起因**：劉老師 2026-12-06 指定做這三個較早的物理 issue

## 1. 保護電驛（-27）

原本的電網保護是 `turbine_physics._check_grid_trip` 裡兩個每步加一格的累加器：動作時間隨步長變，沒有過電流、頻率變化率、後備保護。

- 新檔 `simulator/physics/protection_relay.py`：
  - 27（欠壓兩段）、59（過壓兩段）、81U / 81O（頻率兩段）、81R（頻率變化率）：定時限。
  - 51：反時限，IEC 60255-151（SI / VI / EI / LTI）與 IEEE C37.112（MI / VI / EI），`t = TMS × (A / (M^p − 1) + B)`，圓盤式復歸。
  - 51B：饋線的後備過電流，始動值與 TMS 比機組的 51 大，協調時間間隔 ≥ 0.3 s。
  - `ProtectionRelaySet` 每台機組一組；累積的是時間，動作時間和步長無關。
  - `run_grid_event` 與三個示範事件：遠端故障、近端短路、頻率偏移。
- `turbine_physics`：`self.relays` 取代累加器；電驛只對連網中的機組要求停機，電網異常期間擋起動。
- 事件碼只用警報目錄的真實碼：481 / 482、475 / 476、489、465，加 021。476 與 465 是這次才會出現的，手冊 QA 補了這兩題（60 個碼、`check` 0 個問題）。
- 設定值沿用原本的門檻與延時，dt 1 s 時動作時刻不變；批次比原本早最多一個 5 s 子步。
- 電驛狀態 tag 6 個（`WGDC_Rly27St` / `59St` / `81St` / `51St`、`WGDC_Rly51Trv`、`WGDC_RlyTripCnt`）不對外。

順帶修掉的既有毛病：已停機的機組在電網異常時被反覆要求停機，在 SHUTDOWN 與停機狀態之間每 5 秒來回一次、還送出跳機碼。範例資料包 05 的 WT003 就是這樣（05:30 的頻率事件時它本來就停著）：重建之後那一段沒有事件了，跳機 25 → 23 筆、狀態轉換 139 → 104 筆。其他六個資料包的事件數不變。

沒有做：接地故障（51N / 64）、欠相、方向性元件；issue 寫的 `grid_protection_trip` 故障情境——電網擾動是風場事件（干擾），已經有了，不另外登記成機組故障。

## 2. SCADA tag（-26）

issue 要 20–30 個新 tag，多數真實的 Z72 PLC 沒有（三通閥、IGBT 接面溫度、觸發角、諧波失真、共模電壓、韌體版本）。只補真實清單裡有、模擬器有對應物理量的 8 個：

| tag | 內容 |
|---|---|
| `WCNV_CnvBrkClsd` | 主斷路器閉合 |
| `WCNV_CnvDClChrgd` | 直流鏈已充電 |
| `WCNV_CnvRdy2Strt` | 變頻器可啟動 |
| `WCNV_CnvPwrRed` | 降載中 |
| `WCNV_CurMsCnvGd1-3` | 併網側三相電流 |
| `WCNV_CnvGdFrq` | 電網側頻率 |

- 全部進資料包、回放、OPC UA、對外 API：113 個欄位（58 個真實、55 個自創），合約 1.7 → 1.8。
- 電網頻率原本在資料包裡看不到（`CnvGnFrq` 是發電機側），頻率事件的受測端沒有訊號可看；現在有了。
- 雜訊走新的 `_grid_rng`；狀態 tag 是整數、不抽樣。既有 tag 的健康輸出逐位元不變（改動前後 10 s / 1 s 兩份基準比對，差 0 個 tag）。
- 註冊表 121 → 138（8 個真實、6 個電驛內部量、3 個單齒缺陷內部量）。
- 準備卡：465 / 476 加進 `CODE_TAGS`，489 的相關訊號改成電網頻率；巡檢清單的量測不動，465 / 489 用 `extra_codes` 歸在「電網連接」。

## 3. 單齒缺陷（-28）

Z72 是直驅，題庫與警報目錄只支援 Z72，所以只做模型層，不登記成故障情境。

- `DrivetrainModel.set_tooth_defect(stage, tooth, severity)`：< 0.5 pitting、≥ 0.5 spalling；直驅丟錯。
- `vibration_spectral`：GMF 兩側以受損齒輪軸轉頻為間隔的平坦邊帶族、crest factor / kurtosis 升高、包絡譜線；不加亂數。
- `GET` / `PUT /api/faults/gear-tooth-defect`（主管；批次期間擋；直驅 409）。
- 3 個內部 tag 不對外。用 `vestas_v90_3mw` 參數組驗證。

## 4. 測試

- 新測試：`tests/physics/test_protection_relay.py`（40）、`tests/physics/test_gear_tooth_defect.py`（13）、`modules/monitoring/tests/test_gear_tooth_defect_endpoint.py`（3）、`test_fault_threshold_reach.py` 加 `_grid_rng` 的守門。
- 跟著改的：tag 數量（`test_plc_tags.py`、`test_scenario_pack.py`）、`CODE_TAGS` 的清單（`test_briefing.py`）、批次期間要擋的路由清單（`test_scenario_endpoints.py`）。
- 範例資料包重建（`python tools/build_rag_starter_kit.py`）。
- 整套後端測試的結果見 §5。

## 5. 結果

- 整套後端測試（`tests`＋`modules/monitoring/tests`）：第一輪 1963 通過、3 個失敗，都是連帶的數字——
  - 範例資料包 05 少了 WT003 那個「停著還被跳機」的干擾 case：基準的干擾 case 12 → 11（認出 8 → 7，辨識率 66.7 % → 63.6 %），事件題目 64 → 62 題。README、合約 §8、事件題目文件的基準數字跟著改。故障 case 的成績（偵測率 73.9 %、元件 60.9 %……）不變。
  - 頻率事件的重點訊號改成電網側頻率，`test_briefing_replay.py` 跟著改。
  改完後這三個檔 91 個通過；最後再跑相關的 604 個（physics、PLC tag、準備卡、巡檢卡、資料包、續跑、OPC UA、對外 API、批次路由）都通過。整套沒有再從頭跑一次，以 CI 為準。
- 健康機組的既有 tag：改動前後的基準（10 s 與 1 s）逐位元相同。
- 前端沒有改，沒有跑 vitest。
- code review（`code-reviewer`）找到的：
  - 單齒缺陷的狀態在 Live 執行緒讀兩次、API 執行緒可能在中間清掉 → 改成只讀一次。
  - 換額定頻率（50 ↔ 60 Hz）時 81R 會把那一跳當成頻率變化率 → `set_nominal_frequency` 重設頻率元件。
  - `update_spec` 重建傳動鏈時把注入的缺陷丟了 → 留著（換成直驅才沒有）。
  - 81R 量到的是一步之內的平均變化率，比步長快的變化在 1 s 與 5 s 的步長看到的不一樣——這是取樣解析度，寫進 docstring；模擬器的頻率事件是緩變，到不了 81R 的設定值。
  - 單齒缺陷的端點用的是 `require_role`（沒有強制登入時不擋），和其他 `/api/faults/*` 一樣——那一組本來就是出題用的後門，正式評測要伺服器強制登入。沒有改。

## 6. 下次

- 有齒輪箱的機型進來時（WMOM-20261202-03），把單齒缺陷登記成故障情境。
- 前端沒有做電驛狀態與單齒缺陷的畫面；內部 tag 從管理端的即時讀值看得到。
