# windMindOM Roadmap v0.8.1 — 6 個月路線圖

> 版本：v0.8.1（2026-05-02）
> 目標：~~2026-Q4 第一個運維廠商客戶 PoC + 第一筆合約~~ → **2026-10-21 起暫停商業時程（DEC-20261021-01）**
> 節奏：一日一項重要工作，~~一月一 module~~（剩餘工作不再按月排程）

> **2026-12-23 再加一個方向（[DEC-20261223-01](decision_log.md)）**：在 windMindOM 前面做 3D 入口，分開發 / 運維 / 研究三種模式，研究用的引擎接在同一個後端，不另外做一個新系統。評估與分階段見 [`3d-interface-evaluation.md`](../architecture/3d-interface-evaluation.md)。第一步（尾流照風場的座標算，WMOM-20261223-02）、3D 入口（第 0、1 階段，WMOM-20261229-01）和研究台的第一張題目卡（第 2 階段的前半，WMOM-20270102-01）做完了；接著是第 2 階段剩下的兩張卡與 3D 上色（WMOM-20270102-02 ～ -05）。
>
> ⚠️ **2026-11-25 重新定位（[DEC-20261125-01](decision_log.md)）**：windMindOM 定位為**仿真運維風場**——像真實風場一樣持續運轉、資料循環保存、可設定故障與耗損、工單 / 定檢 / 可用率連動、成本、對外資料 API 給外部的 RAG 運維助理；出發前助理保留為工單上的準備卡。
> 現行主線為 **EPIC-SF**，見本檔末「現行主線（2026-11-25 起）」一節。EPIC-DS 已完成，保留為題庫。商業時程與真實風場介接仍暫緩。
>
> ⚠️ **2026-10-21 方向調整（[DEC-20261021-01](decision_log.md)）**：商業時程（Month 6 PoC / 合約 / 培訓 / 首份真實月報）與真實風場 / OPC 介接**暫緩**，先把功能完備。
> 新主線為 **EPIC-DS「擬真資料源」**：模擬器產生附標準答案的擬真 Z72 運轉資料，經 **檔案 / 串流 / 模仿 tag 的 OPC UA server** 餵給外部的 RAG 即時維修助手（學生專題）做驗證。
> 設計與分階段計畫見 [`EPIC-DS_realistic_data_source.md`](EPIC-DS_realistic_data_source.md)、本檔末「現行主線」一節。
> Month 1–6 各節保留為歷史紀錄。

---

## TL;DR — 6 個月里程碑

```
Month 1 (2026-05) — Setup：repo baseline、規劃文件就位、第一個 friendly 客戶接觸
Month 2 (2026-06) — Cost module（從 ECN 移植）
Month 3 (2026-07) — Workflow Part 1（Work Order + Approval）
Month 4 (2026-08) — Workflow Part 2（Inventory）+ Reporting
Month 5 (2026-09) — Knowledge / RAG module + mobile /field/ UI
Month 6 (2026-10) — 第一個運維廠商 PoC + 第一筆合約
```

每月有「可 demo 的交付」，避免到 Month 6 才發現方向錯了。

---

## Month 1（2026-05）— Setup baseline

### 主要交付

| 交付 | Sub-task |
|------|---------|
| Repo baseline 整理 | 把 digiWT 既有檔案搬到 `modules/monitoring/`；建 4 個空 module 占位 |
| 統一 pyproject.toml | 整合既有 digiWT deps + 預留 cost/workflow/RAG 用 lib |
| Root CLAUDE.md 改為 windMindOM 產品脈絡 | 既有 digiWT CLAUDE.md 移到 `docs/legacy/` 保留 |
| 搬入 v0.5 有用資產 | pitch_deck.md/.pptx、daily-workflow.md、claude-code-templates、templates |
| ISSUES.md / STATUS.yaml / TODO.md / CHANGELOG.md | 從零重新建立（v0.5 版本廢棄） |
| 接觸 1-2 個 friendly 運維廠商 | 透過學界人脈、demo simulator 給他們看 |
| Pitch deck v0.8.1 改版 | 主視覺改為「運維廠商工具」、套餐改為 Operator Basic / Pro / Enterprise |
| **前端 UI 改版**（WMOM-20260507-01）— **新增** | A · Calm Operator 設計（鼠尾草綠 / 翡翠玻璃雙主題）；220 px sidebar、5 大頁重畫；建立 `frontend/components/ui/` + `frontend/theme/` 共用元件庫；M3+ 所有 frontend issue 走新元件 |

### 「無實場 demo」可成立的標準

Month 1 結束時，要能對 friendly 客戶說：

> 「這是我們的產品，跑起來給你看。下面這 14 台風機是模擬的，但跟真實 SCADA 一模一樣。
> 你看：實時監控、歷史曲線、告警、power curve...
> 後面 5 個月會加上：庫存派工、成本、月報、警報查手冊。」

→ digiWT 既有功能 + 規劃故事，先行 sales 用。

### Issue 預估（第一週）

- WMOM-20260503-01 — repo baseline 整理
- WMOM-20260503-02 — 搬入 v0.5 有用資產
- WMOM-20260503-03 — root CLAUDE.md 改為產品脈絡
- WMOM-20260503-04 — pitch deck v0.8.1 改版
- WMOM-20260503-05 — Friendly 客戶接觸名單

---

## Month 2（2026-06）— Cost module

### 主要交付

| 交付 | Sub-task |
|------|---------|
| ECN backend 移植進 modules/cost/ | engine/{cost_cal, waiting_time, monte_carlo, var_fluct} |
| K13 demo dataset 跑通 | 驗證移植後的 ECN 計算結果與原 ECN tool 對得上（**第一週就要做**） |
| Cost adapter | windMindOM 內 schema ⇄ ECN 計算 schema 轉換 |
| /admin/cost/ frontend | budget view + ledger view + LCOE dashboard |
| API endpoint | POST /api/cost/forecast、GET /api/cost/ledger |

### Demo flow（Month 2 結束時）

> 「給定一年 SCADA + maintenance log → 算出 LCOE = X.X NT$/kWh + 成本拆解 → 顯示在 dashboard」

### Risk

- ECN 計算結果如果跟原 tool 對不上，第一週就要發現並修；不能拖到 Month 5
- 解法：第一週內把 K13 demo 跑通，數字一致才繼續

---

## Month 3（2026-07）— Workflow Part 1

### 主要交付

| 交付 | Sub-task |
|------|---------|
| 從 z72_etech 取設計 | dev team 讀 archive 程式碼 5-7 天，產出 3 份 design notes |
| 30 分鐘 user walkthrough | 跟 Dof 確認 design notes 沒誤解（[`decision_log.md`](decision_log.md) DEC-03） |
| Work Order CRUD + 狀態機 | modules/workflow/work_order.py + tests |
| Approval 多階簽核 | modules/workflow/approval.py + tests |
| /admin/workflow/orders frontend | 工單建立精靈 + 列表 + 詳情 |
| /admin/workflow/approval frontend | 我的待簽 + 簽核操作 |

### Demo flow

> 「告警 → 一鍵生工單 → 送多階簽核 → 班長核准 → 派工 → 完工」

（庫存還沒做，工單裡的料件先用文字記錄，Month 4 接 Inventory）

---

## Month 4（2026-08）— Workflow Part 2 + Reporting

### 主要交付

| 交付 | Sub-task |
|------|---------|
| Inventory 主檔 + 雙寫交易模型 | modules/workflow/inventory.py + tests |
| Inventory ↔ Work Order 整合 | 工單完工 → 庫存自動扣帳 |
| /admin/workflow/inventory frontend | 庫存查詢 + 出入庫 + 安全庫存告警 |
| Cost ↔ Workflow 雙向 | Work Order 完工 → cost ledger（actual） |
| Reporting module | monthly_report.py（PDF）+ annual_budget.py |
| /admin/reports frontend | 月報生成 + 年度預算 |

### Demo flow

> 「告警 → 工單 → 簽核 → 派工 → 完工 → 庫存扣帳 → cost actual 寫入 → 月底自動產 PDF 月報給業主」

→ 完整工作鏈閉環。

---

## Month 5（2026-09）— Knowledge / RAG + 現場 UI

### 主要交付

| 交付 | Sub-task |
|------|---------|
| Knowledge module 後端 | ingest.py、retrieve.py、strategy_loader.py、alert_handler.py |
| ChromaDB 整合 | 嵌入式模式、依 OEM 機型載入向量檔 |
| RAG_Ultimate strategy 對接 | 拿 Phase 3 提供的 strategy.yaml + z72_manual.parquet |
| 灌客戶手冊 + 一年警報 csv | 用 RAG_Ultimate 策略走 ingest pipeline |
| /field/ frontend（mobile-first） | alerts list、alert detail with RAG、my work orders、completion |
| Alert → RAG auto query | 警報事件觸發即查 retrieve，前端顯示 top-3 chunks |

### Demo flow（**Month 5 結束時是 PMF 關鍵時刻**）

> 「告警跳出 → 30 秒內現場工程師手機上看到：
> - 手冊 §4.3 段落（Z72 Bachmann gearbox temperature alarm 處理 SOP）
> - 過去 6 個月 5 次同類警報，3 次是冷卻液不足（建議先檢查）」

→ 找真實工程師試用，問「這比 LINE 群組問師傅快嗎？」

### Risk & 緩解

- Phase 3 strategy 如果還沒 ready：用 baseline（chunking=512、bge-small embedding、top-k=5）做 placeholder；等 Phase 3 升級
- 客戶手冊 PDF 解析品質不穩：先處理 Z72 手冊（已有 docs/__Z72UserManual.pdf），跑通流程再擴

---

## Month 6（2026-10）— 第一個 PoC + 第一筆合約（⏸️ deferred，DEC-20261021-01）

### 主要交付

| 交付 | Sub-task |
|------|---------|
| Friendly 運維廠商現場部署 | docker-compose 在客戶端跑起來 |
| Z72 PLC 連線測試 | 客戶端 OPC tunnel 正常運作 |
| 客戶手冊 + 歷史警報 csv 灌入 | 用 ingest pipeline 處理 |
| 培訓 | 老闆 + 主管 + 現場工程師各 1 場 |
| 第一個月運轉 | 收集使用反饋 + bug |
| 第一筆合約 | NT$2-4M（Operator Basic 或 Pro） |
| 第一份月報 | 由 windMindOM 自動產出，給該運維廠商交給業主 |

### Done criteria

✅ 客戶老闆說「下一個月也續用」
✅ 客戶現場工程師至少 80% 警報用 RAG 查詢（不是 LINE）
✅ 第一份月報送給業主沒被退件
✅ 收到合約金（簽 LOI 也算）

---

## Month 7+（2026-11 之後）— 規模化

不在本 ROADMAP 範圍，但建議方向：

- 第二、第三個運維廠商客戶（target NT$10-20M ARR）
- windAILab AI 介接（Enterprise 套餐）
- InduSpect 介接（如有客戶要）
- 第二個 OEM PLC adapter（依客戶需求 Vestas / SGRE）
- 國科會整合型計畫送審
- 第一篇期刊論文投稿

---

## 每月節奏（routine cadence）

每月內：

| 週 | 主要工作 |
|----|---------|
| Week 1 | 該月最關鍵的 spike / risk validation（如 ECN 數字驗證、RAG 策略對接） |
| Week 2-3 | 主開發 + test |
| Week 4 | 整合 + demo + 回顧、為下個月做準備 |

每週內依 [`docs/routines/daily-workflow.md`](../routines/daily-workflow.md)（從 v0.5 搬入）的 8 phase routine 跑：preflight → claim → branch → implement → verify → review → wrap-up → commit。

---

## 進度檢視 dashboard

> 狀態快照（2026-10-21 更新表格；以下敘述為 2026-07-20 歷史快照）：實際執行進度領先原訂月曆——M2–M5 提前於 6–7 月推進。以 [`STATUS.yaml`](../../STATUS.yaml) 為準。
>
> **2026-07-20 情境模式深化 arc**（實測驅動，跨 M5/monitoring）：DB-lock 根治（#142）→ **DEC-20260720-01 情境＝凍結資料集**（設定 gate #146 + 產生情境不自由跑 #147）→ **DEC-20260720-02 情境比較分析 epic**（B→A0→C 與 A1/A2 並進）：A0 摘要端點 #148 merged、A1 同情境內比較 PR #150 in review。詳見 [`decision_log.md`](decision_log.md) DEC-20260720-01/-02 與 [`ISSUES.md`](../../ISSUES.md) WMOM-20260720-*。

| Month | Module | Done criteria | Status |
|-------|--------|--------------|:------:|
| 1 (2026-05) | Setup | repo baseline + 規劃就位 + friendly 客戶接觸 | ✅ done（infra；客戶接觸持續中） |
| 2 (2026-06) | Cost | K13 demo 跑通 + LCOE dashboard | ✅ done |
| 3 (2026-07) | Workflow Part 1 | Work Order + Approval 跑通 | ✅ done |
| 4 (2026-08) | Workflow Part 2 + Reporting | Inventory + 月報 PDF | ✅ done |
| 5 (2026-09) | Knowledge / RAG | 警報 → 30 秒 RAG | 🟡 in_progress (~75%；剩客戶手冊 / 一年警報 csv，隨 M6 暫緩) |
| 6 (2026-10) | PoC + 合約 | 第一筆收入（M6-4 auth 全面完成） | ⏸️ deferred（DEC-20261021-01；M6-4 auth 已完成部分保留） |
| — | **EPIC-DS 擬真資料源** | 三條管道可餵外部 RAG 助手 + 學生 starter kit | 🟢 現行主線（2026-10-21 起） |

每月最後一個 session 更新本表 + work-log + STATUS.yaml。

---

## 現行主線（2026-11-25 起）— EPIC-SF 仿真運維風場

> 依 [DEC-20261125-01](decision_log.md)。不設日期，依序推進；順序由 Claude 建議、劉老師 2026-11-25 回覆「同意你的規劃」確認。研究架構圖見 [`../architecture/research-framework.md`](../architecture/research-framework.md)。Issue 規格見 [`ISSUES.md`](../../ISSUES.md) 的「2026-11-25 session 新增 issue」，狀態以 [`STATUS.yaml`](../../STATUS.yaml) 為準。

| 順序 | Issue | 交付 | 狀態 |
|---|---|---|---|
| 0 | WMOM-20261125-01 | 重新定位：DEC、EPIC 拆解、文件同步 | ✅ |
| 1 | WMOM-20261125-02 | 對外唯讀 API 與外部系統身分：只給可觀測資料與警報，不含故障注入資訊（`/api/ext/v1`、API 金鑰；[`external_api_v1.md`](../integration/external_api_v1.md)，DEC-20261126-01） | ✅ |
| 2 | WMOM-20261125-03 | 長時間運轉的基礎：**-03-a Live 時鐘只往前走、寫入對齊 10 秒 ✅**、**-03-b 重啟續跑 ✅**（DEC-20261126-02）、**-03-c 保留期可設定與分層儲存 ✅**（預設留半年：近 3 天 SQLite、較舊的每日 Parquet，DEC-20261126-03）。72 小時連續運轉測試與歷史回填另開 WMOM-20261126-01 / -02 | ✅ |
| 3 | WMOM-20261125-04 | 運維閉環 ✅：跳機自動開單、工單開工讓機組進維修模式、完工才修好（第一版完工即修好）、可用率由運轉狀態紀錄計算（DEC-20261126-04） | ✅ |
| 4 | WMOM-20261125-05 | 出發前準備卡 ✅：故障維修工單建立當下產生故障出勤卡（只用可觀測資料、不判定根因），對外 API 1.2 給同一張工單與同一張卡，規則版評分只給主管（DEC-20261126-05）。例行巡檢卡另開 WMOM-20261126-05 | ✅ |
| 5 | WMOM-20261125-06 | 機率式故障產生器、不對外的故障紀錄、模擬維修班 ✅；即時模擬裡跳過機的故障自動重啟再跳（DEC-20261126-07 / -08）。風場事件的機率觸發另開 WMOM-20261126-07 | ✅ |
| 6 | WMOM-20260504-11 | 成本模組吃模擬結果 ✅：收入與停機少收的錢由運轉狀態紀錄 × 電價、工單完工把人工與料件寫進帳本、`/api/operations/finance`、月報加發電收入（DEC-20261127-02）。設備與固定成本、前端畫面另開 WMOM-20261127-01 | ✅ |
| 7 | WMOM-20261125-07 | 實測風況匯入 ✅：CSV 匯入實測風速 / 風向 / 氣溫 / 紊流強度等，存在風場 DB，風場依序列運轉（重播 / 絕對時間、播完循環 / 停住 / 回到模型）（DEC-20261127-03）；物理加深持續進行 | ✅ |

為什麼是這個順序：

- 對外 API 最小、最快，外部的 RAG 運維助理可以立刻接上現有的 Live。
- 準備卡回看 7 到 30 天，而原始資料目前只留 3 天，所以長時間運轉的基礎先做。
- 機率式故障排在運維閉環之後：跳機的機組要等修復才解鎖，沒有修復路徑時，隨機故障只會讓機組一台一台停下來。

Done criteria：風場無人值守連續運轉一個月以上，自己發生故障、開單、修復；外部助理只靠對外 API 取得資料與警報；每張故障工單有準備卡，內容可用不對外的故障紀錄核對。

---

## 前一條主線（2026-10-21 至 10-26）— EPIC-DS 擬真資料源（已完成，保留為題庫）

> 依 [DEC-20261021-01](decision_log.md)；詳細設計見 [`EPIC-DS_realistic_data_source.md`](EPIC-DS_realistic_data_source.md)，介面合約 v1.6 見 [`rag_assistant_data_contract_v1.md`](../integration/rag_assistant_data_contract_v1.md)。不設日期，依序推進。狀態以 [`STATUS.yaml`](../../STATUS.yaml) 為準（2026-10-23：約 97%）。

| Phase | Issue | 交付 | 狀態 |
|---|---|---|---|
| 1a | WMOM-20261021-02 | Z72 真實警報目錄（xlsx 314 筆 + 手冊 Appendix C）→ `shared/alarm_codes.py`；11 個故障情境改用真實碼 | ✅ |
| 1b | WMOM-20261021-03（a / b / c） | 故障物理校正到真實保護設定值、PLC 保護層（警報 / 跳機由訊號觸發、鎖存與重啟上限、修 7↔3）、UTC tz-aware 時間戳 | ✅ |
| 1b | WMOM-20261021-10 / -11 / -12 | 切出風速依手冊（10 分鐘 / 5 秒平均）、風場時區、健康機組葉片同步誤差 | ✅ |
| 2 | WMOM-20261021-04 | 故障情境標準答案 metadata + 情境（bulk）路徑產生事件 + `session_id` + `scenario_ground_truth` | ✅ |
| 3a | WMOM-20261021-05 | ① 檔案：情境資料包匯出（含 10-min stats） | ✅ |
| 3d | WMOM-20261021-09 | 學生專題 starter kit：介面合約 v1 + 範例資料包 | ✅ |
| 3b | WMOM-20261021-06 | ② 串流：凍結情境 WebSocket 回放（含事件通道、單次正式評測） | ✅ |
| 3c | WMOM-20261021-07 | ③ OPC UA server：模仿 Bachmann Z72 tag（回放 + 即時模擬） | ✅ |
| 檢查 | WMOM-20261022-01 | 全面程式碼檢查 + 三條管道端到端驗證（DEC-20261022-05：正式評測強制登入、批次背景執行、總速率上限） | ✅ |
| 4 | WMOM-20261021-08 | 難度與多樣性：**-08-a 感測器故障 vs 真故障 ✅**、**-08-b 誤報 / 健康負樣本 ✅**（nuisance case、干擾評分、健康負樣本資料包，DEC-20261023-02）、**-08-c 故障庫擴充 ✅**（17 → 24 情境、沒有警報的故障、範例資料包 06，DEC-20261023-03）；剩多重故障 + 早期徵兆（同機組多 case 評分規則待定） | 🟡 ⏭️ 下一步 |
| 4 前 | WMOM-20261022-02 | 手冊保真度：Appendix D 延遲 / 範圍、A039、yaw drift 233（DEC-20261023-01） | ✅ |

Done criteria：學生端只靠介面合約 + 範例資料包，就能用三條管道任一條取得資料並以 `ground_truth.json` 評分。

---

## 路線圖修正機制

每月最後一個 session：

1. Review 該月 work-log，找出 bottleneck
2. 改進本檔（更新該月已完成、下月計畫微調）
3. 重大 scope 改動 → 開 DEC（[`decision_log.md`](decision_log.md)）

預期可能的修正點：
- ECN 移植比預期複雜 → Month 2 拉長 0.5 個月，Month 3-6 各延 0.5
- z72_etech 取設計困難 → Month 3 改採「自己設計簡化版」
- 找不到 friendly 客戶 → Month 4-5 改 plan B（學術市場 / 教育部門）
- 第一個客戶要 Vestas adapter → Month 6 加 1 個 sprint，第一筆合約延到 Month 7

**ROADMAP 不是契約，是預估。** 真實開發中允許每月微調，但每改動必須寫進 decision_log + 通知合作對象。
