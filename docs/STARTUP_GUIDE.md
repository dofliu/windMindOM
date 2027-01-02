# windMindOM 服務啟動與測試指南

本文件介紹如何在 Windows 環境下啟動 **windMindOM（風心智運維平台）** 的後端及前端服務以進行測試。

> 這份是開發 / 測試用的啟動方式（示範帳號、兩個終端機）。要在另一台電腦**長期運轉**（開機自動跑、資料保存半年、正式登入），
> 照 [`docs/deploy/long_term_deployment.md`](deploy/long_term_deployment.md)。

---

## ⚡ 一鍵啟動 (推薦)

我們提供了一個 PowerShell 腳本，分別在獨立的新視窗中啟動後端與前端服務。埠號（預設 `8100` 與 `3100`）被佔用時，會先列出是哪個程式、問過才關掉它。
第一次使用前，先照下面「手動啟動步驟」建好 `.env`、裝好 Python 與 Node.js 的依賴。

### 使用步驟：
1. 以系統管理員或一般使用者開啟 PowerShell。
2. 進入專案根目錄：
   ```powershell
   cd d:\Project_CodingSimulation\researchTopic\windMindOM
   ```
3. 執行啟動腳本：
   ```powershell
   ./start_servers.ps1
   ```
   *註：如果因 Windows 執行原則限制而無法執行，可以執行 `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` 以暫時解除限制，再執行腳本。*

---

## 🛠 手動啟動步驟

如果您偏好手動在終端機中啟動服務，請按照以下步驟操作：

### 1. 配置環境變數與環境檔
在專案根目錄下確認 `.env` 檔案存在。如果不存在，可從 `.env.example` 複製一份：
```powershell
copy .env.example .env
```
再加上這兩行開發測試的設定（`.env.example` 裡沒有）：
```ini
WMOM_DEV_MODE=true
WMOM_JWT_SECRET=super_secret_dev_key_for_wind_mind_om
```

### 2. 啟動後端伺服器 (Backend)
1. 開啟一個新的終端機視窗，進入專案根目錄。
2. 安裝 Python 依賴（若尚未安裝）：
   ```bash
   pip install -r requirements.txt -r requirements-dev.txt
   ```
3. 執行後端伺服器：
   ```bash
   python run.py
   ```
   * 伺服器預設會啟動在 `http://localhost:8100`。
   * 資料來源選了即時模擬之後，Modbus TCP 會在 `5020` 埠提供即時讀值（`MODBUS_PORT` 可改；暫存器位址從 0 起算，見 [`API_GUIDE.md`](API_GUIDE.md) 的 Modbus TCP 一節）。
   * 若要自動尋找可用埠號，可以加上參數：`python run.py --auto-port`。

### 3. 啟動前端開發伺服器 (Frontend)
1. 開啟另一個新的終端機視窗，進入 `frontend` 資料夾。
2. 安裝 Node.js 依賴（若尚未安裝）：
   ```bash
   npm install
   ```
3. 啟動開發伺服器：
   ```bash
   npm run dev
   ```
   * 前端開發伺服器會啟動於 `http://localhost:3100`。
   * 前端會自動代理 API 請求至 `http://localhost:8100` 後端。

---

## 🔑 測試登入帳號

開發模式（`.env` 有 `WMOM_DEV_MODE=true`）不登入也能用。要用帳號測試時有四個示範帳號，**密碼都是 `demo1234`**：

| 帳號 (Username) | 密碼 (Password) | 角色 (Role) | 用途說明 |
| :--- | :--- | :--- | :--- |
| `alice` | `demo1234` | EMPLOYEE | 現場工程師 (Field Engineer) |
| `bob` | `demo1234` | LEADER | 班長 (Work Order Dispatcher) |
| `carol` | `demo1234` | TREASURY | 總務 / 庫管 |
| `owner` | `demo1234` | ADMIN | 系統管理員，看得到只給主管的畫面 |

沒有設 `WMOM_DEV_MODE=true` 時沒有這些帳號。

---

## 🌬 測試尾流

伺服器開著時，另開一個終端機，在專案根目錄執行（約一分鐘）：

```powershell
python tools/wake_test.py
```

它會另建一座 5 台排成東西向一排的風場，比較西風（沿著整排吹）和北風（橫著吹）：西風時後面四台的風速約少 15–18 %，
北風時都是 0 %。原來的風場資料不會動到；測完用畫面左下的風場選單切回去。要換成自己的場址，改檔案開頭的 `POSITIONS`。

---

## 🧊 3D 風場

3D 頁的檔案不在 repo 裡。從 claude.ai 下載 3D 頁的檔案（`index.html` 和它旁邊的資料檔），放在一個資料夾，在專案根目錄執行一次：

```powershell
python tools/import_farm3d_page.py D:\下載\3D頁
```

瀏覽器重新整理，左邊最上面就有「3D 風場」（選了資料來源之後；選之前也可以按「先看 3D 畫面」）。第一次打開運維模式時，
照畫面上的說明按「建立並切換過去」。說明見[部署流程 §6.6](deploy/long_term_deployment.md)。

---

## 🔬 研究台

側欄「研究台」可以比較不同排列的尾流損失。第一次用之前，在專案根目錄裝兩個開源引擎（要外網，約 1 GB，不影響伺服器的套件）：

```powershell
python tools/setup_research_engines.py
```

重新整理瀏覽器，選排列、機型、風，按「開始計算」。說明見[部署流程 §6.7](deploy/long_term_deployment.md)。

---

## ⚙ 疑難排解 (Troubleshooting)

### 1. 埠號衝突 (Address already in use / Port in use)
若啟動時提示埠號已佔用，可使用一鍵啟動腳本 `./start_servers.ps1`（問過才關掉佔用的程式），或者在 PowerShell 中執行以下命令手動強制關閉程序：
* **找出佔用埠號的 PID**（以 8100 為例）：
  ```powershell
  netstat -ano | findstr 8100
  ```
* **關閉該 PID**（假設 PID 為 12345）：
  ```powershell
  taskkill /F /PID 12345
  ```

### 2. UnicodeEncodeError
Windows 系統在 CMD/PowerShell 終端機預設編碼不為 UTF-8 時可能會發生編碼錯誤，專案內部之列印已全面 ASCII 化。若仍遇到編碼錯誤，請在啟動前執行：
```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```
