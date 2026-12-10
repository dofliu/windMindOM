# 測試程式的存檔

這次完整功能測試（WMOM-20261210-01）實際執行的程式，照原樣存檔，供下一次測試參考。

| 資料夾 | 內容 |
|--------|------|
| `long_run/` | 長時間運轉：`phases.py`（起伺服器、依模擬小時數停機 / 重啟 / 備份）、`assistant.py`（用 API 金鑰扮演外部 RAG 助理輪詢對外 API）、`monitor.py`（每 30 秒記一次記憶體、磁碟、風場時鐘）、`rescale.py`（每次重新開機後把時間倍率設回 200）、`backup_at_backfill.py`、`analyze.py`（跑完後的分析）、`plots.js`（三張圖） |
| `ui/` | 操作介面：`rec.js`（Playwright＋CDP screencast 錄影）、`demo.js`＋`chapters2.js`（示範的各章節，每一步有檢查）、`mobile.js`（手機尺寸的一章）、`slides.js`、`assemble.py`（接成一支 MP4）、`tour.js`（13 個頁面走查）、`verify_opcua.py`（即時 OPC UA 的檢查）、`restore_and_start.sh`＋`prepare_demo.py`＋`make_api_slide.py`＋`make_slides_data.py`（還原備份、起示範伺服器、示範前置、投影片的數字） |
| `report/` | 報告：`make_report_assets.py`（截圖）、`lr_numbers.py`＋`make_lr_section.py`（長跑那一節的數字與文字）、`fill_report.py`、`build_page.py`（做成網頁） |

重跑之前要知道的事：

- 程式裡的路徑與 port 是這次執行環境的，要改成自己的。
- 伺服器從存檔還原之後時間倍率回到 1（設計如此）。長跑的控制程式一開始沒有處理這件事，210 h 那次重新開機後風場用實際時間跑了 26 分鐘；之後加了 `rescale.py`。再跑時把它併進 `phases.py`，每次重新開機後就設定倍率。
- 帳號密碼與 JWT 金鑰不寫在程式裡，從環境變數讀：`DEMO_ADMIN_PW`、`DEMO_LEADER_PW`、`DEMO_ENGINEER_PW`、`DEMO_JWT_SECRET`（自己設一組測試用的值）。
- 兩套 API 功能測試（監控面 74 個案例、運維面 96 個案例）的程式沒有放進 repo：它們要建很多測試帳號，測試用的密碼寫在各個案例裡，會被 repo 的秘密掃描當成外洩的憑證。逐案的結果、涵蓋清單與發現在 `../results/`。
