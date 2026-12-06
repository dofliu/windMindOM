# 2026-12-06 — 直驅的 Z72 輸出齒輪箱的 tag（WMOM-20261202-02）

- **Issue**：WMOM-20261202-02（done）
- **決定**：DEC-20261206-01（劉老師：「照你建議，解決掉」）
- **分支**：`claude/awesome-ritchie-zfcb7t`

## 1. 問題

Z72 是直驅、沒有齒輪箱，但給受測端的讀值有齒輪箱的欄位，前端也有齒輪箱的健康分數與齒輪診斷。

盤點的結果比 issue 寫的多：一共 8 個欄位（issue 列了 4 個）。範例資料包 01 的值：

| tag | 讀值 |
|---|---|
| `WDRV_GbxOilTmp` | 24–26 °C，等於氣溫 |
| `WVIB_BandGearX` / `BandGearY` | 0–0.04 mm/s，感測器雜訊 |
| `WVIB_AlarmGear` | 0 |
| `WVIB_GmfFreq`、`WVIB_Sideband1Amp` / `Sideband2Amp`、`WVIB_SidebandRatio` | ±0.08 以內，感測器雜訊 |

沒有故障情境的 `key_signals` 用到它們，PLC 規則、準備卡、巡檢清單也沒有。

## 2. 做法

不刪欄位——刪欄位要升合約主版本（1.7 → 2.0），為了 8 個不帶資訊的欄位不值得。改成講明白：

- `server/scenario_pack.py`：`GEARBOX_TAGS`、`NO_GEARBOX_NOTE`，併進 `TAG_NOTES` → 資料包的 `tag_dictionary.json` 與對外 API `/tags` 的 `note`。
- `server/opcua_server.py`：這 8 個節點的說明加一句。
- 合約文件 §「模擬與真實不同之處」加一條。`CONTRACT_VERSION` 不變（`note` 是既有欄位）。
- 範例資料包重建：`timeseries_raw.parquet` 逐欄比對相同，變的只有 tag 字典、產生時間、manifest 的雜湊。
- 前端：`hooks/useHasGearbox.ts` 讀 `/api/config/turbine-spec` 的 `gear_ratio`；≤ 1 或讀不到時，機組詳情頁不顯示「齒輪箱」健康分數、齒輪嚙合頻帶、GMF、邊帶，區塊標題改成「軸承診斷」。有齒輪箱的機型參數組照舊。

## 3. 測試

- 後端：`test_scenario_pack.py`（字典的註記、註冊表裡名稱像齒輪箱的對外 tag 剛好是 `GEARBOX_TAGS`、key signal 不選它們）、`test_opcua_server.py`（節點說明）。相關的 pack / OPC UA / 對外 API / 準備卡 / 回放 / 標準答案 / kit 測試共 401 個通過。
- 前端：`TurbineDetail.test.tsx` 加直驅的兩個測試，原本看齒輪箱的測試改成明確設有齒輪箱的機型；全部 1559 個通過，`tsc --noEmit` 沒有錯。
- 整套後端測試沒有在本機跑完，以 CI 為準。

## 4. 沒有動的

- `storage` / `models` 的 `gearbox_temp`（舊的管理端 API，填機艙溫度）、即時讀值的 `vibBandGear*`：管理端自己的介面，不給受測端。
- 有齒輪箱的機型，「齒輪箱」分數讀的仍是 `temperature`、不是油溫。
- 這兩件留到機型設定檔（WMOM-20261202-03）一起整理；合約下一次升主版本時把 8 個欄位從 Z72 拿掉。
