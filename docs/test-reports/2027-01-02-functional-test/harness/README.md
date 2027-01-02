# 測試程式（存檔）

跑這次測試與錄影用的程式，留著下次改。路徑寫成 `/path/to/...`，要換成自己的。

| 檔案 | 做什麼 |
|---|---|
| `server.sh` | 開一台正式模式的示範伺服器（密碼從 `secrets.json` 讀，不在這裡） |
| `prep.py`、`nextwo.py` | 準備風場、回填、故障與維修班的設定；第二張工單 |
| `core.js`、`ui.js`、`mobile.js` | 走過每個頁面與手機，每一步檢查，同時錄影（`--dry` 只檢查） |
| `s3.js` | 3D 的段落，一張一張錄 |
| `apitest.py`、`stock.py`、`replay.py` | 端點權限與對外介面、領料流程、資料包與回放 |
| `slides.js`、`assemble.py` | 片頭片尾與結果頁、合成影片 |

`core.js` 用到 2026-12-10 那次的 `harness/ui/rec.js`。3D 段落要有匯入過的 3D 頁（`tools/import_farm3d_page.py`）。
