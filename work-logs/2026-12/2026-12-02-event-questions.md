# 2026-12-02 — 事件題目與評分工具（WMOM-20261129-03）

> Session 類型：實作
> 主導：劉老師（「在我還未完成 QA 前 妳可以繼續往下做其他項目嗎」）＋ Claude
> 結果：WMOM-20261129-03 done；DEC-20261202-01。手冊 QA 答案草稿（-02）仍等劉老師在確認頁確認，這一項不必等它。

---

## 1. 做了什麼

每次警報事件＝一題（DEC-20261129-04）。這次把「受測系統交什麼、怎麼評」做出來：

- **格式** `docs/integration/event_questions_v1.md`（答案檔格式 1.0）：題目的鍵＝來源（`pack_id`，即時風場是 `live`）、機組、事件時間、事件碼——都是事件本身的欄位，受測系統原樣抄回。算一題的事件：`alarm_raised` / `trip` / `info`。受測系統每答一題在 `event_answers.jsonl` 寫一行：找到的手冊段落（頁碼必填、章節與段落文字選填）、回答、判斷的原因，選填第 2 層的 `category` / `component`。
- **評分程式** `examples/rag_starter_kit/score_events.py`（只用標準函式庫）：
  - 第 1 層（手冊）：答案要點的出處那一頁有沒有在受測系統列出的前 10 頁裡。報要點涵蓋率（逐題、依事件碼平均）、**Appendix C 以外的要點**、意思 / 處置 / 復位三類都有的比例、各類要點、找到的頁相關的比例、MRR；有附段落文字時另報原文摘錄出現在段落裡的比例。
  - 回答的文字不自動評分：`--sheet` 出對照表（每個碼的答案要點旁邊列受測系統的回答），給人或 LLM 評。
  - 第 2 層（實際狀況）：每一題採用的那一行有 `category` 的轉成合約 §6 的預測，交給 `score.py` 照合約 §8 評。
- **基準** `baseline_event_answers.py`：每題只查事件清單（資料包的 `alarm_catalog.json` → Appendix C 的那一頁）。
- **即時風場的標準答案** `server/live_answers.py` ＋ `GET /api/operations/live-ground-truth?start=&end=`（主管，永遠強制）：那段時間的可觀測事件，加上故障紀錄整理成資料包 `ground_truth.json` 的格式。故障紀錄一筆一個 case（範圍前就開始的標 `pre_existing`）、風場事件只算有反應的機組（時間窗到事件結束後 30 分鐘）、沒有 case 涵蓋的題目歸成環境性 nuisance case。
- **手冊 QA 答案檔**加兩個欄位給評分程式用：檔頭 `event_list_pages`（Appendix C＝104–130 頁）、每題 `event_list_page`（條目從哪一頁開始，取自警報目錄）。`tools/build_z72_manual_qa.py refresh` 重寫、`check` 核對。答案內容沒動。

## 2. 數字

基準在七個範例資料包上（64 題、26 個事件碼；手冊答案是草稿，確認後會變）：

| | 基準（只查 Appendix C） |
|---|---|
| 要點涵蓋率 | 20.6 %（依事件碼平均 22.2 %） |
| Appendix C 以外的要點 | 0 % |
| 意思、處置、復位都有 | 3.1 % |
| 找到的頁相關的比例 / MRR | 100 % / 1.0 |
| 找到的頁全在 Appendix C | 64 / 64 題 |
| 第 2 層 | 和 `baseline_assistant.py` 完全相同（偵測 17 / 23） |

找到的頁都對，但每題平均九個要點只找到兩個——判定條件在 Appendix D，機組的反應、復位、安全、功能描述在其他章節。這就是劉老師說的「不能只是附錄」要量的東西。

## 3. 驗證

- 新測試：`tests/test_event_scoring.py`（23）、`modules/monitoring/tests/test_live_answers.py`（8）、`test_manual_qa.py`（4）。
- **真伺服器端到端**（強制登入、14 台、回填 6 小時、故障產生器高發生率）：外部系統用 API 金鑰輪詢 `/api/ext/v1/events`、查 `/alarm-catalog` 作答 → 主管登入取匯出檔 → `score_events.py` 評分。108 筆事件、11 題、12 個故障 case；**金鑰取到的題目和匯出檔的題目完全相同**；沒登入與只有金鑰都拿不到匯出檔；匯出的事件裡沒有故障情境的名稱。
- 完整 backend 測試：見 PR 的 CI。

## 4. Code review（code-reviewer subagent）

3 個必修、6 個應修，都修了並補測試：

1. 同一題答了不只一次時，第 1 層只看最後一行、第 2 層卻每一行都算（先答錯再改對會被記誤診）→ 兩層都只看最後一行，一題一筆診斷。
2. 環境性 case 的時間窗會蓋住夾在中間的故障 case → 遇到別的 case 就切開，同機組的時間窗不重疊。
3. 故障紀錄超過上限時舊的被默默丟掉、它的事件變成錯的環境性 case → SQL 加時間條件只取有重疊的（`Storage.fault_records(overlapping=)`），超過 20,000 筆回 422。
4. 必要三類的判斷在答案少一類時永遠不成立 → 以答案有的為準。
5. 原文摘錄比對對連字號 / CRLF 不一致 → 連字號兩邊都去掉。
6. 段落文字和頁碼的「前 10」基準不同 → 都用前 10 個不同的頁。
7. 作答時間 `ts` 是受測系統自己填的 → 文件寫明（同合約 §6 的檔案交付）。
8. 環境性 case 對每個事件掃全部時間窗 → 合併區間＋二分搜尋。
9. 壞掉的匯出檔 / 資料包丟 traceback → 錯誤訊息、exit 2。
另外：對照表的回答過長截斷並註明是受測端的文字；文字報告的不計分行只列前 20 行。

## 5. 留給劉老師決定的

- **手冊 QA 答案檔要不要給學生**：預設不放進 kit（同一個碼的答案每次都一樣，拿到就能照抄頁碼）。可以給幾個碼做自我檢查，或整份都給、正式評分以回答的文字為主。
- **回答的文字要不要用 LLM 自動評**：目前出對照表給人或 LLM 評；等有實際的受測系統再決定要不要把 LLM 評分做進工具。

## 6. 下次接手

- 劉老師確認手冊 QA 之後：讀回確認頁的 `decisions` / `missing` → 改 `shared/data/z72_manual_qa.json`（`review` 改 confirmed / revised）→ `python tools/build_z72_manual_qa.py refresh` → `check`。基準的數字會變，`event_questions_v1.md` §7 與這份 work-log 的表跟著改（測試只守不會變的性質）。
- 接著：WMOM-20261129-04（機型設定檔設計）、WMOM-20261129-01（工單時間用風場時鐘）、-08 / -10 / -11。

---

## 7. 補記：劉老師的決定（2026-12-02 稍晚，DEC-20261202-03）

- **手冊 QA 答案檔給學生**：放進 kit（`examples/rag_starter_kit/z72_manual_qa.json`）。`tools/build_z72_manual_qa.py` 的 `merge` / `refresh` 會同步副本、`check` 與 `test_manual_qa.py` 擋過期；`tools/build_rag_starter_kit.py` 重建 kit 時也會複製。評分程式沒給 `--manual-qa` 時用 kit 的那一份。文件（`event_questions_v1.md` §6、kit 的 README）改成：「找到的頁」那幾項是開發用的，正式評分看回答的文字。
- **回答的文字用 LLM 自動評**：新開 WMOM-20261202-04（還沒做）。
- 第 5 節「留給劉老師決定的」兩件事都有答案了。
