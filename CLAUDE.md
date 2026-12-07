# CLAUDE.md — windMindOM 開發守則

> 給 Claude（與其他 AI 助理）在這個 repo 工作時用的精簡指引。
> 完整產品脈絡見 [`docs/product/PRODUCT_VISION.md`](docs/product/PRODUCT_VISION.md)。
> 任何新 session 開工前**必讀本檔**。

---

## 1. 專案一句話

**離岸風場運維廠商工具**：監控 + 庫存派工 + 成本計算 + 報表 + 警報手冊查詢，給運維廠商管理層 + 現場工程師雙 persona 用。
從 digiWindTurbine（物理模擬器 + SCADA 平台）商業化升級而來。

**2026-11-25 起的定位（DEC-20261125-01）：仿真運維風場**——像真實風場一樣持續運轉、資料循環保存、可設定故障與耗損、工單 / 定檢 / 可用率連動、成本計算，並提供對外資料 API 給外部的 RAG 運維助理做測試驗證；出發前助理保留為工單上的準備卡。上面那句運維廠商的商業定位保留為歷史，五個模組都留用。

---

## 2. 任何 session 接手的 3 步必做

1. **讀本檔 CLAUDE.md** — 知道工作守則
2. **讀 [`docs/product/PRODUCT_VISION.md`](docs/product/PRODUCT_VISION.md)** — 產品定位、ICP、5 大功能
3. **讀 [`docs/product/ROADMAP.md`](docs/product/ROADMAP.md)** + [`STATUS.yaml`](STATUS.yaml) — 知道現在進到哪個 month / module
4. （如有 ISSUES.md）從 `ISSUES.md` 找 `status: open` 的 WMOM-* 認領

---

## 3. 文件入口（按閱讀順序）

| 檔案 | 用途 | 何時讀 |
|------|------|--------|
| **本檔 `CLAUDE.md`** | 工作守則、repo 角色、commit 規範 | 任何新 session 第一個讀 |
| [`docs/architecture/windMindOM-architecture.md`](docs/architecture/windMindOM-architecture.md) | **一張圖看全貌** + 8 張細節圖（EPIC-DS 資料流與盲測邊界 / monitoring 內部 / 模組分層 / 工單狀態機 / 簽核 / repo 關係 / 儲存結構 / 時程與現況）；2026-10-22 更新 | **第一次接觸 / 對外 demo / partner 對接** |
| [`docs/architecture/research-framework.md`](docs/architecture/research-framework.md) | **仿真運維風場研究架構圖**（2026-11-26 定稿）：仿真風場、對外 API、運維閉環、出發前準備卡、自動評分的關係與建置順序 | **了解現行主線 EPIC-SF 時先看** |
| [`docs/architecture/turbine-type-profile.md`](docs/architecture/turbine-type-profile.md) | **機型設定檔的設計**（2026-12-02，DEC-20261202-02）：換機型時要換什麼、Z72 專屬的東西在哪裡、分階段的做法、新機型要準備的材料 | **要支援 Z72 以外的機型、或動到機型專屬的資料時** |
| [`docs/deploy/long_term_deployment.md`](docs/deploy/long_term_deployment.md) | **在另一台電腦長期運轉的部署流程**（2026-12-07，DEC-20261207-01）：Windows＋NSSM / Docker Compose / Linux systemd、第一次設定、驗收、備份與還原、升級；範本在 `deploys/` | **要部署、動到啟動設定 / 資料位置 / 前端的後端位址時** |
| [`docs/product/PRODUCT_VISION.md`](docs/product/PRODUCT_VISION.md) | 產品願景、ICP（運維廠商）、5 大功能、商業模式、競品 | 對齊產品方向時 |
| [`docs/product/MVP_ARCHITECTURE.md`](docs/product/MVP_ARCHITECTURE.md) | 5 modules 設計、外部介接、技術選型 | 設計與實作時 |
| [`docs/product/ROADMAP.md`](docs/product/ROADMAP.md) | M1-M6 6 個月路線圖、每月主要交付 | 規劃 sprint 時 |
| [`docs/product/decision_log.md`](docs/product/decision_log.md) | 重大決策 ADR 紀錄（含 v0.5 → v0.8.1 pivot） | 想改變方向前必讀 |
| [`docs/legacy/digiwt_project_notes.md`](docs/legacy/digiwt_project_notes.md) | 既有 digiWT 物理模型 / SCADA 技術筆記 | 動 monitoring 層時讀 |
| [`docs/API_GUIDE.md`](docs/API_GUIDE.md) | digiWT 既有 40+ REST/WS endpoints 規格 | 動 API 時讀 |
| [`docs/physics_model_status.md`](docs/physics_model_status.md) | 物理模型完成度 | 動物理模型時讀 |
| `STATUS.yaml` / `ISSUES.md` / `TODO.md` | （將於 M1 第一週重建為 windMindOM 版本） | 接手 + 找事做時 |

## 4. Repo 結構與角色

```
windMindOM/                          ← 本 repo（從 digiWindTurbine 進化）
├── api/                             ← FastAPI（既有 + 擴充）
├── modules/                         ← 6 大功能 module（M1 起逐月建立）
│   ├── monitoring/                  ← digiWT 既有 SCADA + simulator（M1 搬入）
│   ├── workflow/                    ← 庫存 + 派工 + 簽核（M3-M4 新做）
│   ├── cost/                        ← ECN 移植（M2）
│   ├── reporting/                   ← 報表生成（M4）
│   ├── knowledge/                   ← RAG 警報查手冊（M5）
│   └── auth/                        ← JWT + RBAC 授權（M6-4，純 stdlib）
├── shared/                          ← canonical schema、PLC clients、共用 domain model、Z72 警報 / tag 清單
├── examples/rag_starter_kit/        ← 給學生 RAG 專題的 starter kit（範例資料包、讀取 / 基準 / 評分程式、WS 回放客戶端、事件題目的基準與評分、回答的文字用 Claude 評）
├── frontend/                        ← React + responsive design（admin + field 雙路徑 + 真登入頁）
├── opc_bachmann/                    ← Z72 OPC client（既有，M1 抽到 shared/plc_clients/）
├── tests/                           ← pytest
├── docs/
│   ├── product/                     ← v0.8.1 產品文件 ★ 主要 source of truth
│   ├── integration/                 ← 對外介面合約（RAG 助手資料介面合約 v1.8、對外唯讀 API v1.2、事件題目 1.1）
│   ├── legacy/                      ← digiWT 既有技術筆記
│   ├── routines/                    ← daily-workflow.md（M1 從 v0.5 搬入）
│   ├── API_GUIDE.md                 ← digiWT 既有 API 規格（沿用）
│   ├── physics_model_status.md      ← digiWT 既有物理模型狀態（沿用）
│   └── __Z72UserManual.pdf          ← Z72 手冊（M5 餵 RAG）
├── work-logs/                       ← 每日 routine 紀錄（M1 起每日新建）
├── templates/                       ← work-log / issue / decision 模板
├── deploys/                         ← 長期運轉的部署範本（.env、systemd、nginx；docker-compose.yml 在根目錄）
└── (root 既有 digiWT 檔案)            ← M1 第一週搬到 modules/monitoring/
```

## 5. 與其他 7 個 repo 的關係

| Repo | windMindOM 對它做什麼 |
|------|---------------------|
| **digiWindTurbine**（原 repo） | 不動，留作研究 / 教學版本；windMindOM 是它的商業化 fork |
| **ECN** | M2 移植進 `modules/cost/`，原 repo archive |
| **z72_etech** | M3-M4 取設計重寫進 `modules/workflow/`（**僅取設計、不取程式**），原 repo archive |
| **z72hmiNew** | 留外面（Z72 服務性 repo） |
| **windAILab** | 留外面（**另一公司業務**）；M6+ HTTP API 介接 AI 故障診斷 |
| **RAG_Ultimate** | 留外面（research line）；M5 提供「策略檔 + 預計算向量檔」給 windMindOM/modules/knowledge/ |
| **InduSpect** | 留外面（independent product）；M6+ HTTP API 介接 AI 視覺定檢 |

## 6. 工作流（每個 session）

### 6.1 開工

```
1. 讀 CLAUDE.md（本檔）+ PRODUCT_VISION + ROADMAP + STATUS.yaml + ISSUES.md
2. 從 ISSUES.md 認領一個 issue（或從 ROADMAP 該月 deliverable 拆 sub-issue）
3. 開新 git 分支：claude/issue-{N}-YYYY-MM-DD
4. 開新 work-log：work-logs/YYYY-MM/YYYY-MM-DD-{slug}.md
5. 進 routine（見 docs/routines/daily-workflow.md）
```

### 6.2 結尾

```
1. work-log 收尾（完成什麼、卡在哪、下次怎麼接手）
2. 更新 STATUS.yaml + ISSUES.md
3. Commit：type(#WMOM-{N}): 描述
4. （人工確認後）git push
```

### 6.3 重大決策

任何「動到架構 / 改變方向 / 重新定位」必須寫進 `docs/product/decision_log.md` 為 DEC-{YYYYMMDD}-{NN}。

## 7. Coding 規範

- **Python**：型別標註必加；docstring Google style；繁中說明
- **命名**：snake_case 變數函式、PascalCase class、UPPER_SNAKE 常數
- **不用 `Any`**（必要時 `# type: ignore[原因]` 並註明）
- **對使用者輸出繁體中文，技術術語保留英文**
- **編輯前先 Read**；CRLF 行尾保留原樣
- **Test-first 原則**（不嚴格 TDD，但每個 module 都要有 test）

## 8. Git / commit 規範

- 主分支：`main`（單 dev 階段直接 push）
- Feature 分支：`claude/issue-{N}-YYYY-MM-DD`
- Commit 訊息：`type(#WMOM-{N}): 描述`
- type ∈ feat / fix / docs / refactor / chore / test
- 帶 `#WMOM-{N}` 編號自動關聯本 repo 的 ISSUES.md

## 9. 任務 ID 格式

- Issue：`WMOM-{YYYYMMDD}-{NN}` （例：WMOM-20260503-01）
- Work-log：`work-logs/YYYY-MM/YYYY-MM-DD-{slug}.md`
- Decision：`docs/product/decision_log.md` 內以 `## DEC-{YYYYMMDD}-{NN}` 標號

WMOM = WindMindOM 縮寫。

## 10. 目前狀態（簡要）

> 進度以 [`STATUS.yaml`](STATUS.yaml) 為準；本節為快照，更新時請同步。

- **產品版本**：v0.8.1（2026-05-02 baseline）
- **方向（2026-11-25 DEC-20261125-01）**：重新定位為**仿真運維風場**，現行主線 = **EPIC-SF**。六項：擬真物理、持續運轉與資料循環保存、可設定的故障與耗損、工單 / 定檢 / 可用率連動、成本、對外資料 API 給外部的 RAG 運維助理；出發前助理保留為工單上的準備卡（故障出勤卡先做），只用可觀測資料、不判定根因，用不對外的故障紀錄核對。順序（劉老師 2026-11-25 確認）：WMOM-20261125-02 對外唯讀 API → -03 長時間運轉的基礎 → -04 運維閉環 → -05 出發前準備卡 → -06 機率式故障產生器 → WMOM-20260504-11 成本 → -07 實測風況匯入。已確認的預設：10 秒原始資料保留半年、對外以 REST 為主、OPC UA 並存、外部系統用長效 API 金鑰對應唯讀角色。研究架構圖已定稿：[`docs/architecture/research-framework.md`](docs/architecture/research-framework.md)。商業時程與真實風場 / OPC 介接仍暫緩；RAG 運維助理本身仍在 windMindOM 之外；EPIC-DS 已完成、保留為題庫，它的守則（盲測、資料包、合約、回放、OPC UA）照舊，對外 API 與準備卡給出去的資料同樣不得帶故障原因或注入資訊
- **前一次方向（2026-10-21 DEC-20261021-01）**：商業時程（M6 PoC / 合約 / 客戶接觸）與真實風場 / OPC 介接**暫緩**，先把功能完備。**現行主線 = EPIC-DS 擬真資料源**：模擬器產生附標準答案（ground truth）的擬真 Z72 運轉資料，經 ① 檔案 ② WebSocket 串流 ③ 模仿 Bachmann tag 的 OPC UA server 餵給外部 **RAG 即時維修助手**（學生專題建立，windMindOM 不實作）做驗證。設計與介面合約 v0：[`docs/product/EPIC-DS_realistic_data_source.md`](docs/product/EPIC-DS_realistic_data_source.md)
- **EPIC-SF 進度**：第 1 項 done（WMOM-20261125-02，2026-11-26：對外唯讀 API `/api/ext/v1` 九個 `GET` ＋ 外部系統的 API 金鑰，DEC-20261126-01；文件 [`docs/integration/external_api_v1.md`](docs/integration/external_api_v1.md)，管理用 `tools/external_api_keys.py` 或 `/api/auth/api-keys`）；第 2 項 done（WMOM-20261125-03，2026-11-26：-03-a Live 時鐘單調 / 固定取樣間隔、-03-b 重啟續跑，DEC-20261126-02；-03-c 保留期可設定與分層儲存——原始讀值預設留半年，最近 3 天在 SQLite、較舊的在每日 Parquet 檔，DEC-20261126-03；72 小時連續運轉測試與歷史回填另開 WMOM-20261126-01 / -02）；第 3 項 done（WMOM-20261125-04，2026-11-26：運維閉環——跳機自動開單、工單開工讓機組進維修模式、完工才修好、可用率由運轉狀態紀錄計算，DEC-20261126-04）；第 5 項 done（WMOM-20261125-06，2026-11-26：-06-a 即時模擬裡跳過機的故障不鎖機組、自動重啟再跳，DEC-20261126-07；-06-b 機率式故障產生器、-06-c 不對外的故障紀錄、-06-d 模擬維修班，DEC-20261126-08；產生器與維修班預設關，`PUT /api/operations/fault-generator` / `/crew` 打開；風場事件的機率觸發另開 WMOM-20261126-07）；第 4 項 done（WMOM-20261125-05，2026-11-26：出發前準備卡——故障維修工單建立當下產生故障出勤卡，管理端與 `/field/` 都看得到，對外 API 1.2 給同一張工單與同一張卡，規則版評分只給主管，DEC-20261126-05；例行巡檢卡另開 WMOM-20261126-05）；第 6 項 done（WMOM-20260504-11，2026-11-27：仿真風場的收支——收入與少收的錢由運轉狀態紀錄 × 電價、工單完工把人工與料件寫進成本帳本、`GET /api/operations/finance`、月報加發電收入，DEC-20261127-02；設備與固定成本、前端畫面另開 WMOM-20261127-01）；第 7 項 done（WMOM-20261125-07，2026-11-27：實測風況匯入——CSV 匯入、存在風場 DB、`/api/config/wind/series`，套用後風場依實測序列運轉，DEC-20261127-03）。**EPIC-SF 七項全部完成**
- **Milestone**：M1–M4 done；M5 ~75%（剩客戶手冊 / 一年警報 csv，隨 M6 暫緩）；M6 deferred（auth 全面完成部分保留）；**EPIC-DS Phase 1a done**（WMOM-20261021-02：Z72 真實警報目錄 `shared/alarm_codes.py` + 11 故障情境改用真實碼）；**Phase 1b-a done**（WMOM-20261021-03-a：故障物理校正到真實保護設定值，`TurbineSpec` 設定值、+5 真實 tag 111→116）；**Phase 1b-b done**（WMOM-20261021-03-b：PLC 保護層 `simulator/physics/plc_protection.py`，警報 / 跳機由訊號觸發、T1/T2 停機、鎖存與重啟上限、修 7↔3）；**Phase 1b-c done**（WMOM-20261021-03-c：monitoring 時間戳全面 UTC tz-aware，既有 DB 開檔一次性轉換）；**-10 done**（切出風速依手冊事件 201：10 分鐘 / 5 秒平均判定、正常停機、20 m/s 回切）；**-11 done**（風場時區 `FarmConfig.timezone`，日夜 / 季節循環依風場當地時刻，資料可跨機器重現）；**Phase 2 done**（WMOM-20261021-04：故障情境標準答案 metadata、批次路徑可觀測事件、`history_events.session_id`、標準答案 `scenario_ground_truth` 表與 `GET /api/scenarios/{id}/ground-truth`）；**Phase 3a done**（WMOM-20261021-05：情境資料包匯出 `server/scenario_pack.py`、`GET /api/scenarios/{id}/pack` / `pack/full`、CLI `tools/export_scenario_pack.py`）；**-12 done**（健康機組偶發 T2 336：修葉片同步誤差、規則照手冊，DEC-20261022-01）；**Phase 3b done**（WMOM-20261021-06：WebSocket 回放 `server/replay.py` + `/ws/replay`、回放 token、單次直播＋練習、伺服器蓋預測 ts，DEC-20261022-02；合約 v1.1 §12）；**Phase 3c done**（WMOM-20261021-07：模仿 Bachmann Z72 tag 的 OPC UA server `server/opcua_server.py`，回放 CLI `tools/opcua_server.py` ＋ 即時模擬 `WMOM_OPCUA_ENABLE`，DEC-20261022-03；合約 v1.2 §13）；**Phase 4 in_progress**（-08 拆子項；**-08-a done**：感測器故障 vs 真故障，PLC 只對注入的感測器看量測值、5 個感測器故障情境、新增真實 tag `WGEN_GnBrgTmp2` / `GnStaTmp2`，DEC-20261022-04；合約 v1.3；**-08-b done**：誤報 / 健康負樣本——風場事件〔電網擾動、風向快速變化〕、PLC 偏航逾時 223、nuisance 情境 Pt100 接點鬆動、標準答案 nuisance case、評分加干擾辨識率 / 把干擾當故障 / 誤報率、健康負樣本資料包 05，DEC-20261023-02；合約 v1.5；**-08-c done**：故障庫擴充 17 → 24——變槳驅動過載 381 → 367〔新增真實 tag `WROT_PtMotCurBl1-3`〕、冷卻水泵磨耗 422 → 439、去離子樹脂耗盡 423 → 440、轉速感測器 029 / 風速計 230 / 風向標 1 卡住 231、沒有警報的靜態偏航失準；刪 `gearbox_overheat`；`WCNV_IGCTWtrCond` 改正為導電度；範例資料包 06，DEC-20261023-03；合約 v1.6；**-08-d done**：多重故障＋早期徵兆——同機組多 case 歸屬不變＋新指標診斷精確率、早期徵兆 case〔有預期碼、情境內沒到警報〕分開列、排程 `max_severity` 把故障壓在警報門檻下、範例資料包 07，DEC-20261026-01；合約 v1.7；**-08 母 issue done**）；**WMOM-20261023-01 done**（直驅 `WGEN_GnSpd` 偏離轉子轉速：傳動鏈扭轉的顯式 Euler 在批次子步 5 s 數值不穩定，改以 ≤ 1 s 子步積分，dt 1 s 逐位元不變、範例資料包重建，DEC-20261025-01）；**手冊保真度 done**（WMOM-20261022-02，DEC-20261023-01：手冊 Appendix C / D 衝突以 D 為準——液壓 170 / 150 bar、30 s、190 bar 解除，233 延時 60 s＋60 s 平均風速，Pt100 10 s 濾波，切出陣風 3 s，273 為 45 °C，編碼器 −5–95°；自動重啟被封鎖改送 A039、拿掉全域每小時 3 次啟動上限；`yaw_sensor_drift` 每台機組都跳 233；合約 v1.4）；**全面檢查 done**（WMOM-20261022-01：三路 code review＋真伺服器端到端三條管道；DEC-20261022-05：正式評測要伺服器強制登入、批次生成移到背景執行緒、建立正式評測檢查總速率、手冊保真度另開 -02）；**Phase 3d done**（WMOM-20261021-09：介面合約 v1 定稿 [`docs/integration/rag_assistant_data_contract_v1.md`](docs/integration/rag_assistant_data_contract_v1.md)、學生 starter kit `examples/rag_starter_kit/`）
- **警報碼守則**：模擬器、語料、前端用到的 Z72 警報碼一律以 `shared/data/z72_alarm_catalog.json`（xlsx 314 筆 + 手冊 Appendix C；手冊獨有的 A039 也收錄、標 `manual_only`，共 315 筆）為準，不自創碼或描述；`tests/test_alarm_codes.py`、`modules/monitoring/tests/test_fault_alarm_codes.py` 會擋
- **物理改動守則補充**：新增感測器 / tag 的隨機數不可動既有的 RNG 序列——主 `_rng`（所有已校準的健康輸出）與 `_aux_rng`（風向標 2、電網電壓）都不行；新的感測器開自己的 stream（例：-08-a 的第二支 Pt100 用 `_rtd_rng`、-08-c 的變槳馬達電流與導電度基準用 `_ext_rng`、WMOM-20260505-26 的併網側電流與電網頻率用 `_grid_rng`），`test_fault_threshold_reach.py` 的守門測試要涵蓋；改既有 tag 的讀值（例：-08-c 的 `WCNV_IGCTWtrCond`）時感測器模型的抽樣次數不可變（`_get_sensor_config` 的 drift > 0、stuck_prob 照舊）；物理積分的穩定性要在**批次子步 dt 5 s**（`engine._MAX_PHYSICS_DT`）驗證，不只 Live 的 1 s——二階 / 剛性的動態（例：傳動鏈扭轉）在模型內再切子步（`drivetrain_model._TORSION_MAX_DT`），不要放寬 `_MAX_PHYSICS_DT`（`test_invariants.py` 14 種子 × dt 2.5 / 5 守門）；熱模型的發熱以 Z72 額定功率正規化（`thermal_heat_scale`，Z72＝1.0）：非 Z72 機型共用 Z72 的 PLC 設定值與警報目錄（簡化），健康機組不得被跳機（`test_plc_integration.py`）；**換整座風場的機型參數一律走 `WindFarmSimulator.apply_turbine_spec`**（WMOM-20261202-01）——它套每台機組的規格、也把風場電網的額定電壓與頻率改成那個機型的（`GridEnvironmentModel.set_nominal`；profile 與風場事件都相對於額定值），不要自己逐台 `update_spec`；即時模擬在跑時它不在呼叫的執行緒上動手，記下來由 Live 迴圈在下一步的開頭套（機組與電網要在同一步換）；建模擬器的每一條路（啟動、切換風場、改機組數量、重選模擬來源）都用這座風場存的規格——broker 的 `_start_simulator` 沒給規格時讀 `_active_farm_spec()`，新增會重建模擬器的路不必、也不要自己決定規格；`update_spec` 要帶到每一個依機型參數定的子模型（電氣的視在功率上限、頻譜振動的齒輪比、疲勞的額定功率 / 轉子直徑 / 輪轂高度——只改數值、不重建物件、不動亂數），新增依機型參數建構的子模型時要補進去（`test_turbine_presets_in_farm.py`：每組參數在風場引擎裡跑 1.5 小時要發電、沒有 PLC 事件，`update_spec` 和直接用該機型建構的要一樣）；機組裡以伏特寫死的量（電壓的個體差、波動、雜訊、跳機裕度、停機時的下降速度）乘 `_volt_scale()`＝額定電壓 ÷ Z72 的 3500 V，Z72 是 1.0、輸出逐位元不變；機型參數組的名稱不另存，由存的參數比對回來（`preset_name_of`，不看 `rotor_diameter_m` 這個別名與存進風場時不保留的 PLC 設定值）
- **保護電驛守則**（WMOM-20260505-27 / -26，DEC-20261206-02）：電網的欠壓 / 過壓 / 頻率 / 過電流保護只在 `simulator/physics/protection_relay.py`（`ProtectionRelaySet`，每台機組一組 `model.relays`：27、59、81U / 81O / 81R 定時限，51 反時限＋饋線後備 51B）判定——累積的是**時間**不是步數，動作時間和步長無關，不要改回每步加一格；`ElectricalModel` 的 LVRT / HVRT 穿越不動；電驛只對連網中的機組要求停機，電網異常期間擋起動（`relays.grid_abnormal`），不要讓已停機的機組再被要求停機（會在 SHUTDOWN 與停機狀態之間來回、送出跳機碼）；事件碼只用警報目錄的真實碼（`plc_protection.RELAY_TRIP_CODES`：481 / 482、475 / 476、489、465，加 021），新增保護功能時碼要列進 `PROTECTION_TRIP_CODES`、`farm_events` 的 `event_codes`、準備卡的 `CODE_TAGS`、巡檢清單（`extra_codes` 或量測）與手冊 QA；電驛狀態 tag（`WGDC_Rly*`）是模擬器內部量、在 `MODEL_INTERNAL_TAGS`，不對外；設定值沿用原本累加器的門檻與延時（含每台機組的個體差，`RelaySettings.for_turbine`），dt 1 s 時動作時刻不變；併網側電流與電網頻率（`WCNV_CurMsCnvGd1-3`、`WCNV_CnvGdFrq`）的雜訊走 `_grid_rng`；**SCADA tag 只加真實清單 `z72_plc_tags.json` 裡有的**，真實 PLC 沒有的量要輸出就當內部量、不對外
- **單齒缺陷**（WMOM-20260505-28，DEC-20261206-03）：`DrivetrainModel.set_tooth_defect` 與 `PUT /api/faults/gear-tooth-defect` 只對有齒輪箱的機型（直驅丟錯 / 回 409），不是故障情境——沒有標準答案、沒有事件碼，3 個 tag（`WDRV_TthDefSev`、`WVIB_GearEnvFreq`、`WVIB_GearEnvAmp`）不對外；振動模型裡不加亂數抽樣；有齒輪箱的機型與它的警報目錄進來時（WMOM-20261202-03）才登記成故障情境
- **批次守則**：產生情境 / 測試計畫在背景執行緒跑（`asyncio.to_thread`），`server/batch_state.py` 同時只允許一個；批次期間會改到模擬器的路由要掛 `reject_during_batch`（新增這類路由要加，`test_scenario_endpoints.py` 鎖住清單）；命名情境 / 測試計畫開頭用 `WindFarmSimulator.start_clean_scenario()`（清故障＋重設帶 Live 殘留 PLC 狀態的機組，乾淨的機組不動 RNG）
- **PLC 保護層守則**：警報 / 跳機只由 `PlcProtection` 依 `TurbineSpec` 設定值判定**製程值**（感測器模型之前）送出——唯一例外是注入的感測器故障（`_get_fault_physics` 的 `sensor_faults`），那支感測器的故障讀值同時給 PLC 與 SCADA，製程與其他感測器不得改變（`test_fault_threshold_reach.py` 逐位元比對）；讀值超出有效範圍只送感測器故障碼、不參與越限判定；不是 SCADA tag 的 PLC 輸入走 `evaluate(..., internal=)`（-08-c：029 比對的變頻器轉速＝轉子實際轉速——模擬的 `WGEN_GnSpd` 有扭轉暫態，不拿它比；ABB 冷卻水流量；風向標凍結 231 / 232 看的是含雜訊的 I/O 讀值，製程值在固定風向下本來就不變）；設定值與延時以手冊 Appendix D 為準（與 Appendix C 衝突時，DEC-20261023-01），PLC 的溫度（Pt100）先過 10 s 濾波、斷線判定用未濾波讀值；每小時重啟上限是**每個跳機碼**各自計數（訊號判定與物理層保護停機共用），超過送 A039、機組進 SHUTDOWN 等操作員復位——沒有全域啟動次數上限，不要再送 `restart_blocked`；PLC 設定值是 Z72 手冊常數，載入風場用 `TurbineSpec.from_farm_dict`（存檔裡的舊設定值不覆寫，`Z72_PLC_SETPOINT_FIELDS`）；`FaultEngine.alarm_codes` 是情境的預期碼（ground truth），不再有 severity 門檻；故障 tripped 期間以 `model.maintenance_lock` 擋重啟，復位不等於修好（`test_reset_keeps_fault.py`）；操作員復位時有判定窗的規則（`producing_only` / `gate`）重新判定、窗開了延時到了才再跳，沒有判定窗的規則條件仍成立就下一步再跳（DEC-20261126-09：停機時解不掉的 439 讓修好的機組一復位就再跳）；改規則或物理後須確認健康風場無訊號事件（`test_plc_integration.py`；12 h 長時間、多起點與 14 種子葉片同步機制見 `test_healthy_blade_sync.py`——健康誤差要遠小於手冊設定值，不靠放寬規則）
- **時間戳守則**：monitoring 一律用 `simulator/time_utils.py`——內部 `utc_now()`（不要再寫 naive 的 `datetime.now()`）、落庫 / API 字串用 `iso_utc()`（固定 `...ffffff+00:00`，SQLite 靠字串字典序比較時間）、外部傳入的字串用 `normalize_iso` / `parse_iso`（naive＝伺服器本地時間）；需要當地時刻的物理輸入（日夜 / 季節循環）用 `to_site_naive(ts, site_tz)`——風場時區（`FarmConfig.timezone`，預設 Asia/Taipei），不是伺服器時區；它把 naive 輸入視為已是風場牆鐘時間（例外於上一條）；建模擬器要帶 `site_timezone=`（broker / 資料集產生都要）
- **風況設定守則**（WMOM-20261126-03）：`wind_model.py` 不讀實際時間（不匯入 `utc_now`），它知道的時間只有引擎傳給 getter 的模擬時間；`set_override` / `set_profile` 需要「現在的自動風況」或 profile 的起點時只標記待定（`_transition_from_pending`、`_profile_start_pending`），由下一次 `get_wind_speed` 用那一步的模擬時間定下來——批次與 Live 走同一條路；取自動風況會讓天氣系統與中尺度狀態前進一步，抽樣次數不可變；設定在 API 執行緒、`get_wind_speed` 在 Live 執行緒，物件會進狀態存檔所以不放鎖——設定的一方先寫待定旗標才寫終點與開始，`get_wind_speed` 先讀開始與終點、再定起點、最後才讀起點，這個順序不要改；同樣的設定在任何實際時間產生的批次要逐位元相同（`test_wind_setting_sim_time.py`：用替換 `simulator.time_utils` 的 `datetime` 來改實際時間，新增會影響讀值的風況設定方式要加進它的 `SETTINGS`）；要產生可重產的資料只需要釘批次起點（`simulator.engine.utc_now`）；實測風況序列（`simulator/wind_series.py`，WMOM-20261125-07）也照這套：`set_measured` / `clear_measured` 把變更 append 進 deque（`_measured_changes`，API 執行緒 append、Live 執行緒 popleft，不用鎖），由下一步的 `_resolve_pending` 依序套用、用模擬時間定開始播的時刻並從上一步的輸出漸變；批次開始時 `replay` 的序列從批次的第一步重新播（`restart_measured_replay`）；序列在播時 `_get_auto_wind` 每步照樣呼叫一次（抽樣次數不變）、風向 / 氣溫 / 濕度用實測值時抽一樣多的雜訊；優先順序手動 ＞ 實測 ＞ 模型；序列名稱是自訂文字，不進資料包 / 回放 / 對外 API，情境的 `wind_profile_applied` 記 null；電網模型（`simulator/grid_model.py`）也照這套（WMOM-20261126-04）：profile / 手動覆寫的起點只標記待定（`_profile_start_pending`），由下一次 `get_frequency` / `get_voltage` 用那一步的模擬時間定（`_profile_and_start`：先讀 profile、再定起點、最後讀起點；設定的一方先寫待定旗標才改 profile）；故障引擎的注入時間 `started_at` 也是模擬時間——批次排程給排程的時刻，其他（Live 的 API、故障產生器）由下一步的 `FaultEngine.step(at=)` 補上；電網模型與故障引擎不匯入 `utc_now`（`test_wind_setting_sim_time.py` 會擋，新增電網的設定方式要加進它的 `GRID_SETTINGS`）
- **盲測守則**：故障根因 / 注入資訊只能進標準答案（`scenario_ground_truth`）；給外部 RAG 的事件一律以 `storage.is_observable_event` 過濾（白名單：PLC 事件與運轉狀態轉換，新事件來源預設不可觀測）；答案卷端點用永遠強制的 `require_roles`；新增故障情境要補 `FaultScenario` 的答案欄位（`test_fault_ground_truth.py` 會擋），`key_signals` 要真的偏離健康機組（`test_fault_threshold_reach.py`）
- **資料包守則**：給受測端的資料只走盲測版資料包（`/pack`，不含 `ground_truth.json`），以檔案交付、受測端不開帳號；manifest 不得帶情境名稱 / 故障排程 / 自訂文字；資料包的 tag 真實性以 `shared/data/z72_plc_tags.json`（`tools/build_z72_plc_tags.py` 從 xlsx 產生）為準；會透露劣化程度或模型參數的模擬量加進 `scenario_pack.MODEL_INTERNAL_TAGS`，key signal 不能選它們（DEC-20261021-03，測試會擋）；Z72 是直驅、沒有齒輪箱——齒輪箱的 8 個欄位（`scenario_pack.GEARBOX_TAGS`，WMOM-20261202-02，DEC-20261206-01）留在資料包 / OPC UA 裡但不帶資訊，tag 字典的 `note` 與 OPC UA 的說明有註明，合約下一次升主版本時拿掉；key signal 不能選它們，註冊表裡新增名稱像齒輪箱的 tag 要加進 `GEARBOX_TAGS` 或不對外（`test_every_gearbox_tag_is_flagged_and_never_a_key_signal`）；前端用 `useHasGearbox`（`/api/config/turbine-spec` 的 `gear_ratio` > 1）決定顯不顯示齒輪箱的東西，讀不到當作沒有
- **干擾守則**（-08-b，DEC-20261023-02）：風場事件（`simulator/farm_events.py`）只在批次套用，事件前的資料不得改變（電網覆寫維持同樣的亂數抽樣次數）、批次結束電網 / 風向要復原；新干擾來源的事件碼要列進 `FARM_EVENT_KINDS.event_codes`，否則標準答案會把它們歸成環境性 case；nuisance 情境用 `category="nuisance"` ＋ `nuisance_cause`（先加進詞彙的 `nuisance_causes`），不鎖機組（`mark_tripped` 不轉 tripped）；`healthy_turbines` 只看故障 case；評分的故障指標只算故障 case，干擾指標另列；風場事件排程只進情境設定與標準答案，不進資料包 / 回放 / OPC UA；**即時模擬的風場事件**（WMOM-20261126-07，DEC-20261127-10）：`simulator/farm_event_generator.py` 和故障產生器同一套規則（自己的亂數、每次檢查每種事件固定抽三個數、關著不抽、要能 pickle、在 `_CHECKPOINT_FIELDS`），由 `WindFarmSimulator._apply_live_farm_events` 在 `_run_one_step` 一開頭（讀風向與電網之前）套用，只在不是批次時；沒有事件時什麼都不動（讀值逐位元不變，`test_a_quiet_generator_leaves_the_readings_unchanged`）；`generate_bulk` 開頭拿掉 Live 的覆寫，批次不看 Live 的狀態；答案記在不對外的故障紀錄（每台機組一筆、`origin="farm_event"`、情境欄位＝事件種類、nuisance，結束後 `RECORD_GRACE_S` 內的碼算事件的；開關依產生器的狀態對帳——`FaultRecorder.reconcile_farm_events`，事件開始 / 結束那一步與每 60 模擬秒，不要改回只靠「這一步開始 / 結束」的通知；同一種事件在記錄期間內不重開），評分答案的 `farm_events` 只給主管——事件種類不進可觀測事件、對外 API、準備卡、工單；設定 `farm_events` 存在風場 DB，`PUT /api/operations/farm-events` 掛 `reject_during_batch`
- **合約守則**：資料包 / 事件 / 標準答案 / 預測格式以合約 v1 為準；同機組多 case 的評分規則與早期徵兆 case 見合約 §8 規則 7 / 8（DEC-20261026-01：歸屬不變、診斷精確率抓亂槍打鳥；出題端用 `max_severity` 壓在門檻下，範例資料包同機組兩個故障不得共用預期碼——`check_pack` 擋）；加欄位升次版本（`CONTRACT_VERSION`）、改名 / 刪欄位升主版本並更新合約文件；新增故障情境的 `component` / `category` 要先加進 `shared/data/rag_assistant_vocabulary.json`（唯一來源；kit 的 `vocabulary.json` 由 `tools/build_rag_starter_kit.py` 同步，`tests/test_rag_starter_kit.py` 會擋）；改了 tag 註冊表或資料包格式要重建範例（`python tools/build_rag_starter_kit.py`）
- **回放守則**：正式評測要伺服器 `WMOM_AUTH_ENFORCE=true`（REST / `tools/replay_runs.py` / `tools/opcua_server.py` 都擋，DEC-20261022-05）；建立正式評測時檢查整台伺服器未結束正式評測的總速率（≤ 1000 筆 / 秒）；受測端只用回放 token 連 `/ws/replay`（不開帳號、看不到情境清單）；回放訊息與盲測版資料包逐筆相同，新增訊息內容要走 `ScenarioReplay` 並維持「與資料包相同、不含答案」（`test_replay.py` 會擋）；預測的 `ts` 一律由伺服器蓋，不接受受測端給的時間；正式評測與練習回放不要開在同一個情境（建回放時預設擋下，`allow_overlap` 才放行）；正式評測的速度受「機組數 × 速度 ÷ 取樣週期 ≤ 1000 筆 / 秒」限制
- **OPC UA 守則**：節點 ID＝真實 OPC DA item ID（`opc_data_reader.py` 的 `BASE_TAGS` 每個都要讀得到，`test_opcua_server.py` 會擋）；讀值欄位與盲測版資料包同一組、值逐位元相同，不加答案或模型內部量；事件碼陣列（`ActiveEventLists`）即時模擬與回放同一套規則，且每一步等於 `PlcProtection.active_codes()`（操作員復位當下到下一步之間除外；解除鎖存一律送 `trip_cleared`，不要在復位時清清單）；只收匿名、關閉 asyncua 內建 admin、唯讀（`test_opcua_server.py` 會擋），只開在教室 / 實驗室網路，即時模擬的 OPC UA 預設只聽 `127.0.0.1`、批次期間不發布；正式評測在 server 建好節點並開始監聽後才開播（`tools/opcua_server.py` 的 `load_run` → `start` → `start_clock`），練習回放的 WS `stream=false` 以 OPC UA 記下的起點對時
- **對外 API 守則**（WMOM-20261125-02，DEC-20261126-01）：`/api/ext/v1` 只收 API 金鑰（`X-API-Key`，`modules/auth/api_keys.py`）、一律強制、只有 `GET`——金鑰不是角色，不要讓 `get_current_actor` / `require_role` 認它，也不要讓對外端點改收 JWT；新增對外端點掛在 `external.router` 上（router 層的 dependency 會帶到金鑰），並加進 `test_external_api.py` 的 `_ENDPOINTS`（測試鎖住清單與方法）；給出去的東西與盲測版資料包同一套——讀值欄位＝`pack_columns()`、事件逐筆過 `is_observable_event` 再 `pack_event`、不給風場名稱 / 情境名稱 / 風況設定等自訂文字；只取 Live（`storage.live_readings` / `live_events` 排除情境 session），最新讀值取自 `broker.latest_stored_readings()`（最近一次寫進 storage 的那一批），不讀 simulator 記憶體；目前成立的警報在即時模擬沒跑或批次期間不給；游標依寫入順序（id），不要改成依時間；10 分鐘統計的窗「收齊了沒」看 `storage.last_live_reading_timestamp` / broker 記下的最新讀值時間，不看實際時間；`/status`、`/farm` 的欄位是白名單（測試鎖住），不回報管理端在做什麼；端點與參數的版本是 `EXTERNAL_API_VERSION`，資料格式跟著 `CONTRACT_VERSION`，改了要更新 `docs/integration/external_api_v1.md`；盲測要伺服器開 `WMOM_AUTH_ENFORCE=true`（`/status` 的 `other_endpoints_require_login` 回報）
- **Live 時鐘與續跑守則**（WMOM-20261125-03-a / -b，DEC-20261126-02）：即時模擬只有一個時間——`WindFarmSimulator.sim_clock`，每步推進剛好一個 `time_step`、只往前走；Live 迴圈裡不要再用 `utc_now()` 當讀值或事件的時間，Live 的事件走 `DataBroker.record_event`（沒給時間時用 `live_clock()`）；寫進 storage 依讀值的模擬時間對齊 10 秒時段（`_write_slot`），不要改回依實際時間節流；callback 每一步都會被呼叫（加速與補跑時也是），裡面不要做依實際時間計數的事；會隨時間演變的新狀態要掛在 `_CHECKPOINT_FIELDS` 列的物件底下、而且要能 pickle（不要放執行緒、鎖、lambda、開著的檔案）——`test_live_resume.py` 檢查還原後接著跑與沒有中斷的那一份逐位元相同；存檔格式改了升 `CHECKPOINT_VERSION`；還原時「存檔後、關閉前已寫過」的重跑段範圍是 `_MAX_REPLAY_S` × 存檔時的時間倍率，改倍率會要求盡快存檔（DEC-20261126-09：倍率 200 被強制關閉時讀值重寫了 9 分鐘）；模擬器程式一改，舊存檔就不還原（程式指紋），風場狀態重來、`live_epoch` 改變；會重建子模型的操作（`update_spec`）不要對還原出來的機組無條件呼叫；批次端點一律包在 `pause_live_for_batch` 裡（它在批次前後保存 / 還原 Live 的狀態）；存檔與開機自動啟動預設關（`WMOM_LIVE_RESUME`、`WMOM_AUTOSTART_SOURCE`），測試不要依賴預設路徑的存檔；Live 執行緒送出的事件，內容與時間都要只由模擬狀態決定（事件參照用 `_live_stamp()`，不要用 `iso_utc()` 的現在時刻）——伺服器被強制關閉後重跑同一步要得到同一筆，去重才對得上（`storage.live_event_exists`）；快照的視窗用 `_snapshot_clock()`；批次端點要回報批次結束時的模擬器狀態，就在 `pause_live_for_batch` 的區塊裡面取
- **歷史回填守則**（WMOM-20261126-02，DEC-20261129-02）：回填走 Live 迴圈本身——`WindFarmSimulator.begin_backfill(start)` 把模擬時鐘設在過去，`_loop` 在回填中落後多少都全速補（不受 `MAX_CATCH_UP_S`、不看時間倍率）、追上現在就結束（`BackfillState.finished_at`）；**每步照樣是 Live 的 `time_step`，不要加大步長**：風況模型的天氣狀態是每次取值走一步（`_weather.step(1.0)`、中尺度狀態每次衰減），步長變大天氣就變慢，回填的歷史會和之後的即時資料不一樣；不要另寫一條產生歷史的路（批次接 Live、直接寫日檔）——讀值、事件、工單、故障紀錄、準備卡、可用率都要走即時運轉原本的路、依時間順序寫進去，歸檔、`live_epoch`、依寫入順序的游標才不用另外處理；broker 只在風場從頭開始（沒有還原存檔）時回填，起點不早於已存的東西（最後一筆 Live 讀值＋一個寫入間隔、`archived_through`、`hot_from`、模擬時鐘，`_begin_backfill`）；`backfill` 在 `_CHECKPOINT_FIELDS`，還原時回填中的重跑段上限放寬到 `MAX_CATCH_UP_S`（全速補跑時存檔間隔裡可能補了好幾個模擬小時）；保留期資料時鐘每往前一天也跑一次（`_retention_due`），回填中 maintenance 每 `BACKFILL_MAINTENANCE_S`（30 實際秒）醒一次；機組規格在 Live 迴圈起跑前套上（`turbine_spec` 傳進 broker 的 `start`，不要改回起跑後才 `update_spec`——回填一起跑就是全速，前面那段會用預設規格、PLC 會在 Live 執行緒跑到一半時被重建）；要回填卻沒有回填時實測風況不套用；實測風況要在起跑前套用（`measured_wind`，`POST /api/operations/backfill` 的 `wind_series_id`），事件記在回填的起點；回填中 `POST /api/config/simulation/time-scale` 回 409；工單的時間也是風場時鐘（WMOM-20261129-01，見工單時間守則）
- **分層儲存守則**（WMOM-20261125-03-c，DEC-20261126-03）：Live 的原始讀值分兩層——最近幾天在 SQLite（`turbine_data`），較舊的在每日 Parquet 檔（`server/live_archive.py`，風場 DB 旁邊的 `live_archive/`）。要讀 Live 的歷史用 `broker.live_history.readings(...)`，不要直接查 `storage.live_readings`（只有最近幾天）；兩層給的值都經過 `server/plc_types.py` 的同一套轉換（REAL＝float32、整數取整、超出型別範圍＝缺值），新增讀取或寫入路徑時不要讓兩層的值不同；`turbine_data` 只有 `(turbine_id, timestamp)` 與 `(session_id)` 索引，時間範圍的查詢要帶機組（`live_span`、`delete_live_readings_before` 的寫法），不帶機組會掃整張表（14 台一天約 0.5 GB）；刪 Live 讀值只走 `run_retention`（有鎖，同一時間只有一方）：先歸檔（`sync`）、再記界線（`mark_hot_from`）、最後才刪，而且每一天只刪 id 不大於該日檔最大 id 的列（`delete_ranges` → `delete_archived_live_readings`）；歸檔的索引讀不出來時丟 `ArchiveIndexError`，不要當成「沒有歸檔」（寫的一方會把舊日檔丟掉、讀的一方會漏掉整段）——`sync` 從日檔重建，對外 API 回 503；保留期看資料時鐘（即時模擬在跑時是模擬時鐘，否則是最近寫入的 Live 讀值時間），不看實際時間；歸檔留全部 tag 與 `session_id`，給出去時由呼叫端挑欄位（對外仍只給 `pack_columns()`）；只歸檔 Live，情境 session 的讀值不進歸檔；Live 的歷史在時間上不往回（`_continue_after_stored_data`）——新增會寫 Live 讀值的路徑時，時間早於 `hot_from` 的列不會進歸檔；**刪 Live 讀值一律分批**（WMOM-20261126-11，DEC-20261203-02，`Storage._delete_live_readings`）：每個交易每台機組各刪最舊的幾列、全部機組一起往前走，合計最多 `LIVE_DELETE_BATCH_ROWS`（2000）列——不要改回逐台機組各一個交易（各機組同一刻的讀值交錯在同一批頁面上，同一段頁面會重寫 14 次；交易一大、又有別人在寫，WAL 沒有機會從頭重用，量到過和 DB 一樣大的 1108 MB），新增會大量刪 `turbine_data` 的路徑走它；開風場 DB 的每條 connection 都要設 `journal_size_limit`（`sqlite_utils.open_sqlite` 與 workflow 的 `_set_sqlite_pragmas`，兩邊的 `WAL_SIZE_LIMIT_BYTES` 要相等——這個設定只對設定它的 connection 有效），新增另一種開風場 DB 的方式時要補；保留期裡不要加 `wal_checkpoint(TRUNCATE)`（它等讀寫的人時佔著寫入鎖，即時風場的寫入會被擋）；`test_wal_size.py` 的 WAL 大小斷言用的是 SQLite 的預設值（4 KB 的頁、滿 1000 頁自動 checkpoint）
- **彙整表守則**（WMOM-20261126-08 / WMOM-20261203-01，DEC-20261203-01）：`turbine_data_1m` / `turbine_data_10m` 只收**即時風場**的讀值（情境 session 不進，產生情境之後不要呼叫彙整）；`Storage.run_downsampling(clock)` 依**資料時鐘**（broker 給 `_retention_clock`：即時模擬的模擬時鐘，否則最近寫入的 Live 讀值時間），只彙整已經收齊的時段，不看實際時間；一台機組一個時段一列——時間戳是時段的起點、`(turbine_id, timestamp)` 唯一、重算是覆寫（upsert），不要改回 `INSERT`；10 分鐘列由 1 分鐘列依樣本數加權算；原始讀值的查詢照樣要帶機組；沒有唯一索引的舊表開檔時整張丟掉重建（舊資料同一個時段好幾列、混了情境）；1 分鐘彙整的保留期看資料時鐘（`run_cleanup(aggregate_clock=)`），事件快照（`turbine_snapshots`，7 天）也是——快照的時間戳是風場時鐘，用實際時間算時倍率大於 1 的快照永遠不過期（WMOM-20261207-01 長跑：3 個模擬天 19 萬列，`test_snapshot_retention_follows_the_data_clock`）；maintenance 每 `MAINTENANCE_INTERVAL_S`（60 實際秒）彙整一次；風場趨勢的長時間範圍（`/api/turbines/farm-trend` 的 6h / 12h / 1d / 7d）讀彙整表（`Storage.aggregate_trend`：各機組的平均功率相加，不是把每一筆相加），視窗的終點是 `DataBroker.farm_clock()`，讀之前先在背景執行緒把彙整補到現在（時間倍率大時 maintenance 的一分鐘是好幾個模擬小時）——新增長時間的圖表時讀彙整表，不要對 `turbine_data` 下不帶機組的時間範圍查詢
- **停機狀態守則**（WMOM-20261126-06）：操作員停機 / 維修模式的機組停好之後留在 SHUTDOWN（1）不動——`turbine_physics` 只在還沒停好時要求停機、而且 1 → 2 要擋住；不要改回每一步都 `_request_stop`，機組會在 SHUTDOWN 與 NORMAL STOP 之間每 13 秒來回，事件流多出一串狀態轉換（`test_a_turbine_held_for_service_stays_shut_down`）；跳機的鎖存在條件消失後由 PLC 自動解除是照手冊的行為（軸承溫度跳機後約 100 秒降回來）。之後怎麼走分兩種（WMOM-20261125-06-a，DEC-20261126-07）：**即時模擬**（`simulator.retrip_after_restart`，伺服器依 `WMOM_LIVE_RETRIP` 預設開）跳過機的故障照樣作用在機組上、不擋重啟——機組自動重啟，故障還在就再跳，同一個碼一小時內第二次由 A039 封鎖等人處理；**批次情境**（題庫）維持原樣，`maintenance_lock` 擋著重啟到維護清除。`maintenance_lock` 的意思仍是「有跳過機、還沒修的故障」，擋不擋重啟看 `lock_blocks_restart`；判斷機組停不停不要只看它（帶著故障重啟的那幾分鐘機組在發電）。跳機與 A039 開單前都先看那台機組有沒有未結案的故障維修工單，有就不另開——一次停機一張工單（DEC-20261126-09：同一個故障常同時送兩個跳機碼）
- **故障產生器守則**（WMOM-20261125-06-b，DEC-20261126-08）：`simulator/fault_generator.py` 只作用在即時模擬（`engine._run_one_step` 在批次期間不呼叫）；亂數用它自己的 `random.Random`，不要借用模擬器的任何 RNG；每次檢查每台機組固定抽三個數，不論有沒有發生、設定怎麼改——加新的隨機決定時固定多抽、放在同一個地方，不要寫成「發生了才抽」（`test_draw_count_does_not_depend_on_the_outcome_or_the_settings`）；關著時完全不抽；物件在 `_CHECKPOINT_FIELDS` 裡、要能 pickle；耗損用「累積量 ÷ 參考值」（`fatigue_reference` / `fouling_reference`），不要直接拿 0–1 的原始值（幾個月內幾乎是 0）；沒有工單修得掉的情境（沒有警報的、nuisance）預設不產生（`DEFAULT_EXCLUDED`），新增這類情境要加進去；潛伏的故障（嚴重度到頂、沒跳過機、沒有預期碼成立，`is_latent`）不佔 `max_active_per_turbine`（DEC-20261127-01：在當下條件到不了門檻的故障修不掉，不能讓機組從此不再發生故障），故障照樣留著、由定檢工單修掉；設定存在風場 DB（`farm_settings`），改設定的路由要掛 `reject_during_batch`
- **故障紀錄守則**（WMOM-20261125-06-c）：`fault_records` 是 Live 版的標準答案，和 `scenario_ground_truth` 同等級——只能經永遠強制的主管端點（`/api/operations/fault-records`）出去，不得進對外 API、準備卡、可觀測事件、工單的任何欄位；只記即時模擬，重啟後重跑與去重的那幾步不記（`_recording_faults`）；工單修掉故障時由 `OmLoop._finish` 直接帶工單編號結束紀錄；即時模擬的風場事件也記在這裡（`origin="farm_event"`，`cleared_by="farm_event_end"`，不是維修、不算進故障率）
- **模擬維修班守則**（WMOM-20261125-06-d）：`server/crew.py` 只走工單 repository 的狀態機，不直接動模擬器（機組的停機與修復是運維閉環的事）；時間算風場時鐘，狀態存在風場 DB（`crew_state`）；人開工的、有簽核鏈的工單不碰，維修班開工之後離開施工中的工單要放手（清 `started`）；維修班不是真人——結案不寫當日工作表（`skip_day_form_for`），新增其他以被派工者為對象的副作用時要一併排除
- **自動定檢計畫守則**（WMOM-20261127-03，DEC-20261127-05）：`server/inspection_plan.py` 用 workflow 現成的定檢排程表，每台機組一個（`created_by=PLAN_ACTOR`），依**風場時鐘**到期、開 `INSPECTION` 工單；只在 `OmLoop.account` 裡跑（即時模擬寫進歷史之後，批次與重跑段不跑），排在維修班之前；workflow 的人工排程器（實際時間）跳過這些排程（建立者 ID `SIMULATED_FARM_PLAN_OWNER` 定在 workflow、載入時就登記，不靠 monitoring 的模組有沒有被 import），自動計畫也只跑自己的——不要讓兩個時鐘跑同一個排程；到期時那台機組已有未結案的定檢 / 預防保養工單就算那張（`record_spawn` 指向它；人開的用畫面名稱也算），不另開，上限擋下不推進（`overdue` 看得到）；既有的排程只在設定（開關、週期、機組清單）和上次整理時不同才動——上次整理的設定存在風場 DB（`inspection_plan_state`），重啟 / 批次結束 / 存同樣的設定不算改，人暫停個別排程留著，少了的排程隨時補建；改週期與暫停過期後重新啟用都重新錯開（`reschedule`），不要讓全場同時到期；工單只寫週期，不寫故障；設定 `inspection_plan` 存在風場 DB，改設定的路由掛 `reject_during_batch`
- **工單時間守則**（WMOM-20261129-01，DEC-20261202-04）：工單的建立 / 派工 / 開工 / 完工 / 結案時間、事件紀錄、進度備註、業務編號的年月一律是**風場時鐘**，不分誰開的單；workflow 不 import monitoring——時間來源在 `modules/workflow/clock.py`，伺服器登記（`set_farm_clock`，`app.py` 的 `_farm_clock_for_workflow`：只給啟用中的風場），沒有登記就是實際時間；repository 在一次操作開始時把時間釘住（`clock.pinned`），domain 層照常呼叫 `_utc_now()`——新增會寫工單時間的 repository 方法要照 `_creation_moment` / `_transition_moment` 釘住，不要直接 `datetime.now()`；風場時鐘的來源是 `DataBroker.farm_clock()`（即時模擬在跑＝模擬時鐘；仿真風場但沒在跑＝最後一筆 Live 讀值的時間，不是實際時間；真實 SCADA 或沒有資料＝None）；**時間不往回**：新工單的建立時間不早於這座風場最後一張工單（對外 API 的工單游標依建立時間翻頁，往回會讓輪詢的外部系統漏掉工單），每次轉換不早於這張工單上一次改變的時間；測試用的風場（`test_om_loop.Farm`）照伺服器接線，`modules/monitoring/tests/conftest.py` 每個測試後取消登記；領料單、庫存、簽核步驟仍是實際時間，當日工作表照實際的日期（人的工作日誌，前端開的是實際今天的那一張）；準備卡的「以前的工單」在建立時間相同時以工單編號分先後
- **運維閉環守則**（WMOM-20261125-04，DEC-20261126-04）：即時風場和工單的連動都在 `server/om_loop.py`（`OmLoop`）；workflow 不 import monitoring——要在工單建立 / 狀態改變時做事，用 `modules/workflow/hooks.py` 登記 listener（寫進資料庫之後才通知，listener 出錯不影響工單）；自動開的工單只寫看得到的東西（事件碼、PLC 文字、訊號值與設定值），不寫故障情境——它之後會給外部；修了哪些故障只記在 `source="workflow"` 的事件，這個來源不可加進可觀測事件的白名單；完工修什麼由 `FaultScenario.alarm_codes` 決定（帶警報碼的工單只修預期會送出那個碼的故障），新增故障情境時預期碼要列全；「復位不等於修好」不變，`/api/faults/*` 是出題用的後門；閉環只作用在即時模擬——批次期間的工單動作先記在 `_pending`、批次結束後才套用，重跑段不開單；可用率只由 `availability_hourly`（運轉狀態紀錄）計算，分類用到 `maintenance_lock` 這個內部狀態，所以 `/api/operations/availability` 不對外；伺服器預設開（`WMOM_OM_LOOP`），直接建立的 broker 預設關、沒開就不載入工單模組（熱路徑用 `_om_loop_if_enabled()`）；舊的 `/api/maintenance/*` 工單表是舊介面，新功能不要接；**持續的警報也開單**（WMOM-20261126-10，DEC-20261202-06，`ensure_alarm_work_orders`）：PLC 目前成立的 A 級警報（不含 A039）在過去 24 小時（`ALARM_WINDOW_S`）內成立的時間累計 ≥ `alarm_orders.hours`（預設 4）、那台機組沒有任何未結案的工單、同一個警報碼這段時間沒開過 → 一般優先的故障維修工單，一台機組一次一張；成立了多久由歷史裡的 PLC 事件算（`_alarm_spans`，和對外給出去的同一批），不要改成在模擬器裡計時（模擬器程式一改狀態存檔就不還原），也不要看故障引擎決定開不開（開單的時機會洩漏「這個警報是不是故障」）；用累計不用連續——隨負載反覆響的警報連續的條件等不到；警報的工單還沒有人接手（系統開的、還在已開單）機組就跳機時，`on_plc_event` 先撤掉它（`_supersede_alarm_orders`）再照常開跳機的工單——跳機要有自己的工單、優先級與準備卡，「一次停機一張」不變；有人派過工或開了工的、人開的不撤；系統靠說明開頭的 `_ALARM_ORDER_INTRO` 認自己開的警報工單，那一句不要改；設定存在風場 DB（`alarm_orders`），`PUT /api/operations/alarm-orders` 掛 `reject_during_batch`
- **準備卡守則**（WMOM-20261125-05，DEC-20261126-05）：出發前準備卡（`server/briefing.py`）會原樣給外部，卡上只能放對外 API 本來就給得出去的東西——事件逐筆過 `is_observable_event` 再 `pack_event`、讀值只取 `pack_columns()` 的欄位、工單只取結構化欄位（`public_work_order`；標題、說明、施工摘要不給）、手冊只引警報目錄（`find_alarm`）；**不要接 knowledge 模組的語料**（目前是對照故障情境寫的佔位內容，`test_briefing.py` 會擋），等真的手冊語料進來再說；相關訊號由 PLC 的判定規則挑（`build_rules` ＋ `SIGNAL_TAGS`；沒有訊號判定規則的碼才寫進 `CODE_TAGS`），`build_fault_card` / `related_tags` 不得讀 `FAULT_SCENARIOS` 或 `key_signals`——新增 PLC 規則用到新訊號時要補 `SIGNAL_TAGS`（測試會擋）；卡片不判定根因、不列料件（沒有對應表時寫 `no_mapping`，不要自己編）；一切以資料截止點為界，截止點之後的事件與讀值不得進卡片；截止點＝建單之後第一批寫進歷史的讀值的時間（`_brief_on_create` → `_flush_awaiting`，最多晚一個取樣週期；歷史已經涵蓋到現在就是建單當下），答案仍在建單當下取——不要改回建單當下馬上做，幾秒內就跳機的故障（量測回路斷線）異常讀值還沒進歷史，卡上會全是「相近」（`test_wire_break_card_points_at_the_sensor_reading`）；訊號的視窗含截止點那一筆，每個訊號給 `last_value`；卡片存了就不換（`save_briefing` 已有就不動），補的卡標 `generated_late`，已完工的不補；評分用的答案（`answer_json`）只能經永遠強制的主管端點（`/briefing/score`）出去，讀卡片的端點回白名單欄位（`_CARD_FIELDS`）；讀卡片的 `GET` 只讀、不順手產生；不能停下來等的執行緒（即時模擬、asyncio 事件迴圈——API 建單的路由是 `async def`）開的單，卡片排到背景執行緒做（`make_briefing` 的 `wait=None` 會自己判斷，`_must_not_block`），截止點、答案、要讀寫的那座風場在排進去當下記在 `_BriefingJob`，做的時候不要再讀 `self._broker` 的現況；同一張工單不重複排（`_briefing_queued`）；「以前的工單」只列這張工單之前開的、警報碼只給純數字的（`alarm_code_of`）；卡上加欄位升 `CARD_VERSION` 並更新 `external_api_v1.md` §3.10 與前端 `briefingService.ts`；**例行巡檢卡**（WMOM-20261126-05，DEC-20261127-04，`kind=routine_inspection`，定檢 / 預防保養工單；`card_kind_for` 決定卡種，試運轉沒有卡）同一套邊界與流程：檢查清單在 `server/inspection_checklist.py`，事件碼屬於哪一項由 PLC 規則推出來（`code_items`，新增 PLC 規則要對得到一項，測試會擋），清單的 `components` 只給評分、不進卡片，`build_inspection_card` 不得讀 `FAULT_SCENARIOS` / `key_signals` / `components`；沒有證據時順序不動；卡片 1.3（WMOM-20261127-04，DEC-20261127-06）的比法只用在巡檢卡（`_signal_items(normalize=True)`，故障出勤卡維持直接比、看最近一段）：平均只算發電中的讀值、直接比與扣掉運轉點（同場的 Theil–Sen 直線；`_REGRESSOR_OVERRIDES` 決定每個量測看功率、風速或功率的立方根，新增量測時挑和它大致成直線的）之後比都偏同一邊、6 小時與 1 小時都偏同一邊才算，風向標對準在偏航死區（`YAW_DEAD_BAND_DEG`，和 `YawModel.dead_band` 一致、測試會擋）內算正常；對風看 3P 振動頻帶（`WVIB_Band3pX/Y` 在清單的 `met_sensors`「…與對風」，DEC-20261127-07），不要改用功率曲線（健康機組彼此差 ±5–10%，幾小時的時間窗分不出偏航失準）；已處理過的事件（之後有同一項目的故障維修、或定檢 / 預防保養完工）列出來但不算分——完工時刻讀運維閉環的 `Work finished` 事件，只能讀時間、工單編號、類型與警報碼，**不得讀 `repaired`**；等簽核的故障維修工單已經修好、不算未結案的證據；`no_evidence`＝沒有任何算分的證據；評分走 `score_any_card`；**離線重播**（WMOM-20261127-08，DEC-20261127-11）：`server/briefing_replay.py` 用即時風場同一個 `build_fault_card`，資料包只換掉 `live_events` / `readings` 兩個介面——不要為重播另寫一份卡片規則；改了卡片的規則或資料包格式要跑 `python tools/replay_fault_cards.py` 看報告，`test_briefing_replay.py` 守門檻（重建範例資料包後數字會動，跌破門檻先查原因、不要直接放寬）；答案歸屬照合約 §8 的時間窗；評分的 `false_escalation` 不算干擾 / 風場事件自己的重點訊號（`score_card`，即時風場同一套）；葉片項的 1P 振動（卡片 1.5，WMOM-20261127-06，DEC-20261129-03）不和同場比、和自己 7 天前比（`OWN_BASELINE_TAGS`，`_own_baseline`）：每筆發電中、轉速 ≥ `OWN_BASELINE_MIN_RPM` 的讀值除以（轉速 ÷ 最高轉速）²，6 小時與最後 1 小時都 ≥ `OWN_BASELINE_HIGH_RATIO` 才算偏高、只看偏高——門檻由 8.5 天回填定（健康 0/160、故障 57/57），不要改回和同場比（固有不平衡 ±25%，健康機組彼此就差很多）；讀值的資料品質旗標兩種卡共用 `_reading_flags`（WMOM-20261127-09，DEC-20261129-01）：取樣間隔由讀值自己量（`signals.data_resolution_s`，視窗與基準那段的讀值一起量、相鄰兩筆時間差的中位數、不到 3 個間隔不量——只看兩三筆會把斷線的那段當成取樣間隔），過期＝最後一筆比截止點早超過一個取樣間隔＋5 分鐘（`stale_after`）——不要改回固定 5 分鐘，只有 10 分鐘統計時每張卡都會喊過期；取樣間隔 ≥ 60 秒標 `coarse_data`、不算降級（`_NOT_DEGRADING`）；對外的工單清單走 `WorkOrderRepository.list_forward`（排序、游標、筆數都在 SQL），游標只含可以直接放進網址的字元
- **外部 RAG 驗證守則**（DEC-20261129-04）：每次警報事件＝一題，答案分兩份——手冊（第 1 層，依警報碼，`shared/data/z72_manual_qa.json`，涵蓋整本手冊、每個要點附原文摘錄與頁碼）與實際狀況（第 2 層，故障紀錄 / 標準答案，系統自動記）；手冊 QA 答案檔用 `tools/build_z72_manual_qa.py check` 核對（摘錄真的在那一頁、章節存在、涵蓋模擬器會送出的每個碼——新增 PLC 規則或保護停機的碼要補答案，`test_manual_qa.py` 會擋），章節索引 `shared/data/z72_manual_sections.json` 由 `tools/build_z72_manual_index.py` 產生；答案的對錯由劉老師在確認頁確認（https://claude.ai/artifact/12hdiMdTadnuAGZfa2cBh4 ，回覆在頁面資料庫的 `decisions` / `missing`），`review` 欄記狀態；手冊內容不藏，對外 API 照舊；**事件題目**（WMOM-20261129-03，DEC-20261202-01）：題目的鍵＝來源（`pack_id`，即時風場是 `live`）、機組、事件時間、事件碼，算一題的事件種類（`alarm_raised` / `trip` / `info`）在 `score_events.py`、`baseline_event_answers.py`、`server/live_answers.py` 三處要一致（測試會擋）；受測系統交 `event_answers.jsonl`（`docs/integration/event_questions_v1.md`，版本 `EVENT_ANSWERS_VERSION`——加選填欄位 / 指標升次版本，改既有指標的定義升主版本），評分程式 `examples/rag_starter_kit/score_events.py` 只用標準函式庫（不要讓它 import `anthropic`）；第 1 層自動評的是「答案要點的出處那一頁有沒有被找到」（前 10 個不同的頁），回答的文字它不評、只出對照表（由 `grade_event_answers.py` 評，見下一條）；第 2 層不另寫規則——每一題採用的那一行（兩層都以檔案裡最後一行為準）轉成合約 §6 的預測交給 `score.py`；**手冊 QA 答案檔給學生**（劉老師 2026-12-02，DEC-20261202-03）：kit 帶一份副本 `examples/rag_starter_kit/z72_manual_qa.json`，所以「找到的頁」那幾項指標是開發用的，正式評分看回答的文字（用 Claude 評，見下一條）；答案檔的檔頭 `event_list_pages` 與每題的 `event_list_page` 由 `tools/build_z72_manual_qa.py refresh` 重寫、同時同步 kit 的副本（改了答案之後跑，`check` 與測試會擋過期的）；即時風場的標準答案只走主管端點 `GET /api/operations/live-ground-truth`（`server/live_answers.py`，永遠強制的 `require_roles`）——它出自故障紀錄，不得進對外 API；匯出的事件逐筆過 `is_observable_event` 再 `pack_event`（和對外 API 的 `/events` 同一批，題目的鍵才對得上）；同機組各 case 的時間窗不重疊（環境性 case 遇到別的 case 就切開）；事件或故障紀錄超過上限時回 422、不默默截斷
- **回答文字的評分守則**（WMOM-20261202-04，DEC-20261202-05）：`examples/rag_starter_kit/grade_event_answers.py` 把每一題採用的回答（`score_events.choose_answers`，和兩層評分同一份）交給 Claude，每個答案要點判定 covered / partial / missing / wrong；提示（`SYSTEM_PROMPT`）、輸出格式（`OUTPUT_SCHEMA`）、彙整規則任何一個改了就升 `GRADER_VERSION`（快取的鍵含它，舊的判定不沿用）；回答是受測端給的文字——只能出現在使用者訊息的資料區塊（`user_message`：JSON 字串、`<` `>` 跳脫），不要放進系統提示、不要拼進規則的句子裡（`test_the_answer_only_appears_as_escaped_data`）；輸出用結構化輸出（`output_config.format`），不要改成強制的 `tool_choice`、不要送 `thinking` / `temperature`（預設的模型會回 400）；評不出來的（拒答、格式不對、API 失敗、回答太長）不算 0 分、不列入平均、不進快取，沒有回答文字的才算 0；講錯不倒扣、分開列；要點以外的說法不判對錯（評分者看不到整本手冊）；測試不連線——評分者與 SDK 的 client 用假的，`test_the_sdk_accepts_the_request_shape` 用真的 SDK、假的傳輸層核對送出去的請求（`requirements-dev.txt` 的 `anthropic`）；真的 API 跑過了（WMOM-20261202-05，2026-12-06：`--self-check` 12/12、基準回答 19.6 %、一份約 0.03 美元、重評一次 237/239 個判定相同），改提示之後要重跑 `--self-check` 與基準（基準的要點答對率應該在兩成上下）；和人的判定對照還沒做（WMOM-20261206-01，要有學生的回答）；在 Claude Code 的雲端環境跑：金鑰在環境變數 `WMON_ANTHROPIC_API_KEY`（名稱就是這樣拼）或 `WMOM_ANTHROPIC_API_KEY`，執行時設給 `ANTHROPIC_API_KEY`，`ANTHROPIC_BASE_URL` 要是 `https://api.anthropic.com`
- **收支守則**（WMOM-20260504-11，DEC-20261127-02）：收入與停機少收的錢不寫進成本帳本，一律由 `availability_hourly`（運轉狀態紀錄）× 電價算（`modules/cost/services/simulation_costs.py`）——不要另存一份；帳本的 `revenue_loss` 不算支出；工單完工的人工與料件由 `OmLoop._post_costs` 寫進帳本，每張工單一次（`CostLedgerRepository.add_once_for_subject`）、時間用風場時鐘、有領料單時料件不另算、寫不進去不影響完工；帳本與 `/api/operations/finance` 只給主管，備註不寫故障情境；費率讀成本模組的農場設定（`farm_rates`，要傳 broker 的 `farm_registry`，不要讓它自己建預設的 registry）；新增故障情境要補 `modules/cost/data/z72_repair_classes.json`（測試會擋）；固定成本（WMOM-20261127-02，DEC-20261127-08）：技師年薪＋設備年費由 `fixed_costs` 依運轉狀態紀錄涵蓋的天數攤（`recorded_farm_days`：紀錄最長的那台機組的時數，不是平均），不進帳本；收支端點與月報都經 `OmLoop.fixed_costs` 取（機組數依序看風場登錄的、即時模擬的、有紀錄的），不要各自算；年薪只有一個來源（`_yearly_salary`，`farm_rates` 的時薪也用它）；技師領年薪，有運轉紀錄的時段帳本裡工單的人工分錄不另算（`summarize` 的 `work_order_labour`，月報同一套）——不要再把工單工時加回支出，沒有運轉紀錄的時段（攤 0 天）工單人工照算；要拆大件的修復等級（`crane_cost().ftc`）完工時記一筆吊車動員（`equipment`，一張工單一次）；陸域假設值在 `modules/cost/data/z72_onshore_costs.json`，風場的 `cost_inputs.json` 有技師人數 / 年薪時用風場的；故障率回饋（WMOM-20261127-07，DEC-20261127-09）：本風場的年故障率＝（K13 × 先驗機組年＋修過的次數）÷（先驗機組年＋運轉機組年）（`modules/cost/services/failure_rates.py`），修過的次數只算由工單修好、故障產生器產生的（`Storage.repaired_fault_counts`，手動注入的是題目），依 `z72_repair_classes.json` 的 `k13_components` 對到元件（新增故障情境要補，測試會擋）、只改有對應情境的元件、三角分布比例不變；它讀不對外的故障紀錄，所以 `/api/operations/failure-rates` 與 `/api/cost/monte-carlo/empirical` 是永遠強制的主管（`require_roles`），不得進對外 API 或準備卡；成本模組不 import 監控，維修紀錄由伺服器開機時登記（`set_observation_provider`），要讀風場時傳伺服器的 `farm_registry`；換零件（同一個 DEC）：工單修掉故障時 `OmLoop._finish` 呼叫 `FaultGenerator.record_replacement`，零件（`part_of`：真故障換元件、感測器故障只換感測器、結冰 / 電網 / 干擾不換）的耗損從換新起算，物理狀態不改、不加亂數抽樣，`_replaced` 整份換掉不就地改（API 執行緒寫、Live 執行緒讀）
- **部署守則**（WMOM-20261207-02，DEC-20261207-01）：前端呼叫後端一律 `import.meta.env.VITE_API_BASE ?? 'http://localhost:8100'`——不要寫 `||`（空字串＝和後端同一個網址，`||` 會把它退回 localhost，部署到別台電腦時瀏覽器連不到）；即時資料的 WebSocket 用 `realtimeWsUrl`；下載檔案用 `services/download.ts` 的 `downloadWithAuth`，不要 `window.open` API 的網址（新分頁不帶登入憑證，正式模式 401）；正式版建置讀 `frontend/.env.production`（空字串）。後端 `WMOM_FRONTEND_DIST` 提供前端（`server/app.py` 的 `mount_frontend` 一定在檔案最後、所有路由之後），`/api/`、`/ws/` 底下沒有的路徑回 JSON 404；新增路由時不要用結尾斜線（掛了前端之後不會轉址）。要留下來的資料都在 `FARM_DATA_DIR`（帳號資料庫照範本也在裡面，docker-compose 在 volume 裡）；新增要長期保存的檔案放進這個資料夾，並確認 `tools/backup_data.py` 備得到（它備資料夾裡所有 `*.db`、每座風場的 `live_checkpoint.pkl` 與 `live_archive/`）。備份用 SQLite 一次複製的線上備份（`pages=-1`；分段的話持續寫入會讓它一直重來，`test_a_large_database_finishes_while_writes_never_stop`），每座風場先複製存檔再備 DB。帳號用 `tools/manage_users.py`、API 金鑰用 `tools/external_api_keys.py`，兩支都讀 `.env`；開機時的舊資料庫遷移（`FarmRegistry.migrate_legacy_db`）只在登錄裡還沒有風場時做——`DataBroker` 一建立就開預設路徑的 `Storage`，沒設 `DB_PATH` 的測試或工具會在程式目錄建出 `wind_farm_data.db`，以前重啟時被遷移、換成啟用中的風場（WMOM-20261207-01 長跑的 24 小時重啟碰到，`test_legacy_db_migration.py`），不要再讓它換掉已經有的風場
- **營運頁**（WMOM-20261127-01，2026-11-27）：`frontend/components/operations/`＋`services/operationsService.ts`，側欄「營運」——收支與可用率、自動運轉（故障產生器 / 維修班 / 自動定檢計畫）、實測風況；只呼叫既有端點。區間依風場時鐘：先不帶時間問一次 `/finance`，其他區間從回傳的 `end` 往前算（時間倍率大時實際時間對不上）；產生器 / 維修班的 PUT 沒給的欄位會被重設成預設值，存的時候一律送完整的設定
- **下次工作**：EPIC-SF 七項已全部完成（2026-11-27），營運頁也做了。例行巡檢卡（`WMOM-20261126-05`）與依風場時鐘定期開定檢工單（`WMOM-20261127-03`，潛伏故障由自動定檢修掉）也做了。2026-11-27 完整測試檢查（48 模擬小時長跑，`work-logs/2026-11/2026-11-27-full-check.md`）通過，例行巡檢卡的誤報（`WMOM-20261127-04`）的 1–4 點已修（卡片 1.3），第 5 點（看不到偏航失準）也做了（`WMOM-20261127-05`，DEC-20261127-07：功率曲線在卡片的時間窗分不出來，改用 3P 振動頻帶）。設備與固定成本也做了（`WMOM-20261127-02`，DEC-20261127-08）。RUL 回饋與成本表確認也做了（`WMOM-20261127-07`，DEC-20261127-09）；成本假設的確認頁（https://claude.ai/artifact/MxC1AaPVnhaCoJrj3GvSup ，回覆存在頁面資料庫的 `decisions` collection，文件 ID＝列 ID）劉老師 2026-11-27 全部同意，`z72_onshore_costs.json` / `z72_repair_classes.json` 的值不變；之後要再請老師確認成本假設時沿用這一頁。風場事件的機率觸發也做了（`WMOM-20261126-07`，DEC-20261127-10，預設關）。故障出勤卡的階段 A（題庫離線重播與自動評分）也做了（`WMOM-20261127-08`，DEC-20261127-11）；卡片認得只有 10 分鐘資料也做了（`WMOM-20261127-09`，DEC-20261129-01，卡片 1.4）。葉片 1P 和自己的基準比也做了（`WMOM-20261127-06`，DEC-20261129-03，卡片 1.5；用回填產生 8.5 天的資料驗證）。外部 RAG 驗證（DEC-20261129-04）：手冊 QA 答案草稿（`WMOM-20261129-02`）等劉老師在確認頁確認，確認後讀回 `decisions` / `missing` 改答案檔、跑 `refresh` 與 `check`、再擴到全部 315 個碼；事件題目與評分工具也做了（`WMOM-20261129-03`，DEC-20261202-01，2026-12-02）。機型設定檔的設計也寫了（`WMOM-20261129-04`，DEC-20261202-02，`docs/architecture/turbine-type-profile.md`）；劉老師 2026-12-02 決定下一個機型是 H127（DEC-20261202-03；下風式 5.2 MW，原型是日立的機型——下風式的塔影與偏航是模擬器現在沒有的物理，見設計文件 §8「H127」）——要先確認有哪些材料、做到哪個等級、陸域或離岸，材料到了才開始階段 1 的重構（`WMOM-20261202-03`）。回答的文字用 Claude 評也做了（`WMOM-20261202-04`，DEC-20261202-05，2026-12-02），真的 API 的驗證與費用也做了（`WMOM-20261202-05`，2026-12-06）。直驅的 Z72 輸出齒輪箱的 tag 也處理了（`WMOM-20261202-02`，DEC-20261206-01，2026-12-06：欄位留著並註明、前端在直驅機型不顯示）。非 Z72 的機型參數組在風場裡跑不起來也修了（`WMOM-20261202-01`，2026-12-02：電網的額定值跟著機型、`update_spec` 補上電氣 / 振動 / 疲勞三個子模型）。工單時間用風場時鐘也做了（`WMOM-20261129-01`，DEC-20261202-04）。持續的警報開工單也做了（`WMOM-20261126-10`，DEC-20261202-06，2026-12-02）。彙整表修好、風場總覽的長時間趨勢改讀它也做了（`WMOM-20261126-08`、`WMOM-20261203-01`，DEC-20261203-01，2026-12-03）。WAL 不縮也修了（`WMOM-20261126-11`，DEC-20261203-02，2026-12-03：保留期的刪除分批、每條 connection 設 WAL 大小上限）——72 小時長跑找到的問題都處理完了。較早的物理 issue 也做了（2026-12-06，`WMOM-20260505-27` / `-26` / `-28`，DEC-20261206-02 / -03：保護電驛、8 個真實 tag〔合約 1.8〕、單齒缺陷的模型層）。長期運轉的部署流程與保護電驛合併後的 72 小時長跑也做了（2026-12-07，`WMOM-20261207-02` / `-01`，DEC-20261207-01：部署文件 `docs/deploy/long_term_deployment.md`；長跑 5 次停機〔含兩次容器重啟＝斷電〕前後資料連續，找到並修了重啟後換成空風場、事件快照不過期）。接下來從 `ISSUES.md` 的 open 挑：低風速時 1 ↔ 2 來回（`WMOM-20261207-03`，low，先查手冊）；回答文字的判定和人的判定對照（`WMOM-20261206-01`，要有學生的回答）；H127 的機型設定檔（`WMOM-20261202-03`，等材料）；（`-25` 的疲勞警報時間軸 2026-12-06 做了，`GET /api/turbines/{id}/fatigue-alarms`——疲勞警報是模擬器內部量，這個端點只給管理端，不要接進對外 API 或準備卡）；以前的紀錄：72 小時連續運轉測試已做（`WMOM-20261126-01` done，報告 `work-logs/2026-11/2026-11-26-long-run-test.md`），潛伏故障不佔名額已做（`WMOM-20261126-09` done，DEC-20261127-01；巡檢發現潛伏故障併進 `WMOM-20261126-05`），彙整表 / 持續警報開單 / WAL 不縮（-08 / -10 / -11）都做了；風場事件的機率觸發在 `WMOM-20261126-07`；例行巡檢卡在 `WMOM-20261126-05`。電網 recovery profile 的起點讀實際時間的小修也做了（`WMOM-20261126-04`，2026-11-29）。歷史回填也做了（`WMOM-20261126-02`，DEC-20261129-02：Live 迴圈從過去起跑、全速補到現在，14 台約 65–70 倍；營運頁「歷史回填」卡、`WMOM_BACKFILL_DAYS`）；工單時間用風場時鐘另開 `WMOM-20261129-01`。順序與各 issue 規格見 [`ISSUES.md`](ISSUES.md) 的「2026-11-25 session 新增 issue」。EPIC-DS 全部 phase 已完成（-08 四個子項 done）
- **測試**：本機 backend 2633 passed / 7 skipped / 1 xfailed、frontend vitest 1538 passed（2026-11-27 完整測試檢查；本機沒裝 chromadb / sentence-transformers，knowledge 的部分測試整檔略過；完整數字以 CI 為準）。以各 module `tests/` 為準

## 11. v0.5 → v0.8.1 重大轉變（必知）

2026-05-02 經過 1 天 5 輪規劃迭代，最終決定：

- ❌ **廢棄**：v0.5 的「windMindOM 整合容器」「Plugin SDK」「4 類 Turbine Adapter ABC」「Workflow Hub 獨立 service」等過度工程
- ✅ **採納**：windMindOM = digiWT 商業化升級版，monolithic 5 modules，外部介接走 API/artifact

詳見 [`docs/product/decision_log.md`](docs/product/decision_log.md) DEC-20260502-06。

## 12. 不要做的事

- **不要在 master/main 直接做 risky 工作**（建分支再合）
- **不要修改其他 7 個來源 repo 的 master 分支**（windMindOM 是獨立 fork）
- **不要 fork 其他 repo 的程式碼進 windMindOM**（用 git submodule / pip install / npm link）
- **不要創建沒列在 ISSUES.md 的工作**（除非開新 issue + 寫進 work-log）
- **不要跳過 work-log**（即使是「只討論不寫 code」的 session 也要有紀錄）
- **不要在 monitoring 層動物理模型而不參考 [`docs/legacy/digiwt_project_notes.md`](docs/legacy/digiwt_project_notes.md)**（避免破壞既有 18/21 quality check 通過的物理一致性）
- **不要動 `geminiService.ts`** ← 但這是 RAG_Ultimate 的事，與本 repo 無關（提醒避免混淆）

## 13. Daily Routine

完整 routine 在 [`docs/routines/daily-workflow.md`](docs/routines/daily-workflow.md)（已於 M1 從 v0.5 搬入）。
精簡版 8 phase：Preflight → Claim → Branch+Log → Implement → Verify → Review → Wrap-up → Commit。

哲學：**一日一項重要工作**。不貪多。

## 14. Claude Code 專屬

如果在 Claude Code 內工作（推薦）：

- 啟動：`cd D:\Project_CodingSimulation\researchTopic\windMindOM && claude`
- Slash commands（`.claude/commands/`，已就緒）：`/daily-start`、`/claim-issue {ID}`、`/review`、`/daily-wrapup`
- Sub-agents（`.claude/agents/`，已就緒）：`code-reviewer`（Python async + 風電領域 + FastAPI 專長）

範本在 `docs/claude-code-templates/`（已就緒）。

## 15. 小提醒

- **參考機型定 Z72** — 設計時先以 Z72 為 reference；EPIC-DS 資料源只支援 Z72（手冊與真實警報清單都是 Z72）
- **Simulator-first** — 任何功能都要能在純 simulator 模式下 demo（無實場是 sales killer feature）
- **RAG 走「研究端策略檔 + 預計算向量檔」** — windMindOM 內只負責載入 + query，不重新 embed
- **z72_etech 取材選 A** — dev team 自己讀程式產出 design notes（M3-M4 排定）
- **windAILab 是另一公司業務** — AI 故障診斷透過 API 介接，不要嘗試把它整進 windMindOM 內部
- **現場工程師也是 user** — 警報 RAG 與 mobile UI 是 PMF 關鍵，不是 nice-to-have
