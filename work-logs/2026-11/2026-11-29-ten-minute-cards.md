# 2026-11-29 — 準備卡認得只有 10 分鐘資料（WMOM-20261127-09）

> Session 類型：實作
> 主導：Claude（劉老師：「這個 mcp 先不做 我們回到我們原本的工作就好」→ 接上次建議的 WMOM-20261127-09）
> 結果：done，DEC-20261129-01，卡片 1.4。

---

## 0. 之前的討論（沒有做）

劉老師問伺服器的資料能不能接 Claude 的儀表板（Data artifact）持續取最新資料。查了儀表板的資料來源：即時查詢只能是某個連接器（MCP 伺服器）的一次工具呼叫，在每個讀者的瀏覽器用他自己的連線跑，沒有計時器（打開時查，可設定資料最多多舊；分享連接器時最短 5 分鐘）。做法會是在對外唯讀 API（`/api/ext/v1`）前面包一層 MCP 伺服器（本機或遠端連接器），對外 API 本身不動。劉老師決定**先不做**，沒有開 issue。

## 1. 問題

WMOM-20261127-08（DEC-20261127-11）的重播：只有 10 分鐘統計時，重點訊號被標出的比例和原始資料差不多（71% vs 65%），但 76% 的卡標了資料有問題，其中 10 張是 `stale_data`。過期的規則（最後一筆讀值比截止點早 5 分鐘以上）是照 10 秒資料定的；10 分鐘統計標在每段的結束，最後一筆本來就可能比截止點早將近 10 分鐘。

## 2. 改了什麼

- `server/briefing.py`（卡片 1.4）：
  - `_Window` 記下讀值的時間；`_sampling_interval`＝相鄰兩筆時間差的中位數（重複的時間只算一次）；`signals.data_resolution_s` 取這台機組視窗內的，不到兩筆時看基準那段。
  - `stale_after(resolution)`＝一個取樣間隔＋5 分鐘（不知道間隔時 5 分鐘）。
  - `_reading_flags`：兩種卡共用的讀值旗標（`signal_data_missing`、`stale_data`、`too_few_peers`、新的 `coarse_data`）。取樣間隔 ≥ 60 秒（`COARSE_RESOLUTION_S`）標 `coarse_data`，不算降級（`_NOT_DEGRADING`）；`notes` 多一句說明（`_coarse_note`）。
- `server/briefing_replay.py`：逐筆結果多 `data_resolution_s`。
- `docs/integration/external_api_v1.md` §3.10：`data_resolution_s`、`stale_data` 的新門檻、`coarse_data`、版本說明與版本表。
- 前端：`briefingService.ts` 加 `signals.data_resolution_s`；`BriefingCard.tsx`：只有統計值時在訊號表上方（巡檢卡在順序說明下面）說明，`coarse_data` 不放進「資料不完整」的框；`stale_data` 的文字改成「比截止點早超過一個取樣間隔＋5 分鐘」。
- 決策：DEC-20261129-01（從讀值量取樣間隔，而不是由呼叫端告訴卡片；只有統計值不算降級）。
- ISSUES.md 的統計表原本停在 13 / 171 / 187，逐條核實後改正（與 STATUS.yaml 一致）。

## 3. 結果（重播，7 個範例資料包、29 次出勤）

| 資料條件 | 重點訊號被標出 | 沒有故障時誤判 | 電網事件列出同場同碼 | 卡片標示資料有問題 | 旗標 |
|---|---|---|---|---|---|
| 原始 10 秒資料 | 65% | 0% | 100% | 41% | too_few_peers 9、no_baseline 3 |
| 缺測兩成 | 59% | 0% | 100% | 45% | 不變 |
| 讀值晚 15 分鐘 | 47% | 0% | 100% | 100% | stale_data 29 |
| 一成讀值重複 | 65% | 0% | 100% | 41% | 不變 |
| 只有 10 分鐘統計 | 71% | 0% | 100% | **59%**（原 76%） | **stale_data 0**（原 10）、coarse_data 29、no_baseline 10、too_few_peers 8 |

- 只有 10 分鐘統計時剩下的「資料有問題」：資料包本身太短——跳機離資料包開始只有 1–2 小時（例：01 的 02:02:50 跳機、資料包 01:00:10 開始），基準窗（截止點前 7–1 小時）裡沒有完整的 10 分鐘一段（`no_baseline`）；以及同場機組太少（`too_few_peers`，原始資料也有）。不是卡片的問題。
- 其他四種資料條件的結果完全不變（取樣間隔都是 10 秒）。

## 4. 驗證

- `test_briefing_replay.py`：加 3 項（取樣間隔不受缺測 / 重複影響；過期門檻跟著取樣間隔：10 分鐘統計早 10 分鐘不算、16 分鐘算，10 秒資料 5 分鐘不算、6 分鐘算，不知道間隔時照 5 分鐘；10 分鐘的卡 `data_resolution_s`＝600、`coarse_data`、有說明、只有這個旗標時不降級，原始資料的卡沒有）；護欄加「只有 10 分鐘統計時每張卡都標 `coarse_data`、沒有一張過期」「其他資料條件取樣間隔都是 10 秒」。
- `test_briefing.py`：過期的界線改用 `stale_after(10.0)`，Live 的卡 `data_resolution_s`＝10、沒有 `coarse_data`。
- `test_inspection_card.py`：卡片版本 1.4。
- 前端 `BriefingCard.test.tsx` 加 4 項（故障出勤卡只有統計值時說明、不算資料不完整；降級時其他旗標照列、不列 `coarse_data`；10 秒資料與舊卡沒有說明；巡檢卡也說明）；14 → 18 項；`tsc` 無錯。
- briefing / replay / inspection 三個測試檔 63 passed。

## 5. Code review

（待補）

## 6. 下次接手

- 真實風場的 10 分鐘資料進來時（實測風況匯入之外，還沒有讀值的匯入路徑），卡片照這套就能用；但「最後一筆」是一段的平均，斷線、卡住這類突然的變化看不出來，卡上已說明。
- 出發前助理的階段 B 仍要授權的真實案例。
