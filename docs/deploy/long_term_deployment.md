# windMindOM 長期運轉的部署流程

> WMOM-20261207-02（2026-12-07）。把 windMindOM 裝在另一台電腦上，當成**一座一直在運轉的仿真風場**：開機自動跑、
> 重開機接著跑、資料循環保存半年、同網段的瀏覽器與外部系統（RAG 運維助理）連得到。
> 開發用的啟動方式（兩個終端機、示範帳號）見 [`docs/STARTUP_GUIDE.md`](../STARTUP_GUIDE.md)，這份是正式部署。

---

## 0. 做完之後會有什麼

```
┌──────────────────────── 部署的那台電腦 ────────────────────────┐
│                                                               │
│  Windows 服務「windMindOM」（或 Docker / systemd）              │
│    python run.py  ── 埠 8100 ── 前端網頁 + /api/ + /ws/          │
│      │                     （WMOM_FRONTEND_DIST：後端直接給網頁）│
│      ├─ 即時模擬（14 台 Z72，1 模擬秒 / 實際秒）                   │
│      ├─ 故障產生器、模擬維修班、自動定檢、跳機自動開單              │
│      └─ 每 30 秒存一次狀態；關機、重開機後接著跑                    │
│                                                               │
│  資料夾 C:\windMindOM-data\                                    │
│    farms.db、farms\<風場>\wind_farm.db（讀值、事件、工單、成本）   │
│    farms\<風場>\live_archive\（每日 Parquet，留 183 天）          │
│    farms\<風場>\live_checkpoint.pkl（即時模擬的存檔）             │
│    wmom_auth.db（帳號與 API 金鑰）                               │
└───────────────────────────────────────────────────────────────┘
        ▲ http://<這台的 IP>:8100              ▲ X-API-Key
   同網段的瀏覽器（管理端、現場頁）        外部 RAG 運維助理（/api/ext/v1）
```

- **一個服務就夠**：後端用 `WMOM_FRONTEND_DIST` 直接提供建好的前端，瀏覽器、外部系統都連同一個埠。
  要 80 埠、HTTPS 或前後端分開兩台時才加 nginx（§5.3）。
- 三種裝法擇一：**A. Windows**（§3，推薦，和開發環境一樣）、**B. Docker Compose**（§4）、**C. Linux systemd**（§5）。
  第一次設定（§6）、驗收（§7）、日常維運與備份（§8）、升級（§9）三種都一樣。

---

## 1. 準備電腦

| 項目 | 建議 | 說明 |
|------|------|------|
| CPU | 4 核以上 | 即時模擬 14 台約用 1 核；回填歷史或加速時會吃滿 1 核 |
| 記憶體 | 8 GB 以上（最少 4 GB） | 伺服器本身約 0.6–0.8 GB（14 台；72 小時長跑量到的最高 760 MB）。前 3–4 天跟著熱資料長，之後每天的保留期跑完會把空閒的記憶體還給系統（Linux / Docker）；長期的數字與怎麼量見 §10 |
| 磁碟 | SSD、資料夾所在的磁碟留 **30 GB** 以上 | 14 台：SQLite 熱資料每天約 0.5 GB × 3–4 天、停機事件的快照（留 7 天，依停機次數約 0.3–2 GB）、每日歸檔每天約 16 MB × 183 天 ≈ 3 GB，加 Python 套件約 3 GB 與備份（§8.3）；細目見 §8.2 |
| 作業系統 | Windows 10 / 11 64 位元、或 Ubuntu 22.04 / 24.04 | Docker 任何能跑 Docker 的都可以 |
| 網路 | **固定 IP**（路由器 DHCP 保留或手動設） | 別台電腦、RAG 助理用 IP 連過來；IP 變了大家就連不到 |
| 電源 | **不睡眠、不休眠** | 睡著時模擬停住；睡超過 6 小時，醒來後時鐘直接跳到現在、中間留下資料缺口（§11） |
| 時間 | 系統時間自動同步（Windows 預設就開） | 模擬時鐘跟實際時間走；不要手動把系統時間往前 / 往後調 |

> 資料夾不要放在 OneDrive / Google Drive / Dropbox 同步的資料夾裡（SQLite 被同步程式鎖住會出錯），
> 防毒軟體把資料夾加進排除清單（每 10 秒寫一次，即時掃描會拖慢）。

---

## 2. 取得程式

repo 是私人的，兩種方式擇一：

- **git clone**（之後升級最方便）：裝 Git 之後
  ```powershell
  cd C:\
  git clone https://github.com/dofliu/windMindOM.git
  ```
  第一次會跳出 GitHub 登入視窗（Git Credential Manager）。
- **下載 ZIP**：GitHub 網頁 → Code → Download ZIP，解壓到 `C:\windMindOM`（升級時要整包換，§9）。

以下以 Windows 的 `C:\windMindOM`（程式）與 `C:\windMindOM-data`（資料）為例；**程式和資料分開放**，
升級換程式時資料不會被動到。

---

## 3. 方法 A：Windows（推薦）

### 3.1 安裝軟體

| 軟體 | 版本 | 注意 |
|------|------|------|
| Python | **3.11**（3.12、3.13 也可以），64 位元 | 安裝時勾「Add python.exe to PATH」 |
| Node.js | 20 LTS 或 22 LTS | 只用來建前端（`npm run build`），服務本身不需要 |
| Git | 最新版 | 用 ZIP 的話可以不裝 |
| NSSM | 2.24 | 把 `python run.py` 變成 Windows 服務。從 <https://nssm.cc/download> 下載，把 `win64\nssm.exe` 放到 `C:\Tools\nssm\`，並把這個資料夾加進 PATH |

裝完開一個新的 PowerShell 確認：

```powershell
python --version
node --version
nssm version
```

### 3.2 Python 環境

```powershell
cd C:\windMindOM
python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements.txt
```

`requirements.txt` 會帶入 torch（knowledge 模組的向量檢索用），下載約 1–2 GB、要等一陣子。

### 3.3 建前端

```powershell
cd C:\windMindOM\frontend
npm ci
npm run build
```

產生 `frontend\dist\`。正式版建置讀 `frontend\.env.production`（已在 repo 裡）：前端與後端同一個網址，
不用改任何設定。

### 3.4 設定檔 `.env`

```powershell
cd C:\windMindOM
copy deploys\long_term.env.example .env
mkdir C:\windMindOM-data\logs
python -c "import secrets; print(secrets.token_urlsafe(48))"
notepad .env
```

在記事本裡（存檔時編碼選 **UTF-8**——檔案裡有中文註解，存成 ANSI 的話伺服器啟動時讀不了 `.env`；
Windows 11 的記事本預設就是 UTF-8）：

1. `WMOM_JWT_SECRET=` 後面貼上剛剛印出來的那串亂數（登入憑證的簽章金鑰；空著誰都登入不了）。
2. `WMOM_ADMIN_PASSWORD=` 後面填管理員密碼（至少 8 個字）。第一次啟動時建立 `admin` 帳號；建好之後把密碼這行刪掉。
3. 資料夾不是 `C:\windMindOM-data` 的話，改 `FARM_DATA_DIR`、`DB_PATH`、`WMOM_AUTH_DB_URL` 三行（路徑用正斜線、不加引號）。
4. 其他照預設：開機自動跑即時模擬（`WMOM_AUTOSTART_SOURCE=simulation`）、定期存檔接著跑（`WMOM_LIVE_RESUME=true`）、
   故障產生器 / 模擬維修班 / 自動定檢開著。每一行的意思寫在檔案裡。

> 已經設成系統環境變數的值優先於 `.env`。這台電腦以前跑過開發版、設過 `WMOM_DEV_MODE=true` 之類的環境變數，
> 先到「系統內容 → 環境變數」刪掉。

### 3.5 先手動跑一次

```powershell
cd C:\windMindOM
.\.venv\Scripts\python run.py
```

看到 `[frontend] 前端網頁由後端提供`、`Active farm: ... (autostart: live simulation, fresh state)` 之後，
在這台電腦開瀏覽器到 <http://localhost:8100>，用 `admin` 與剛剛的密碼登入，風場總覽有 14 台機組在動就對了。
在 PowerShell 按 **Ctrl+C** 停掉（會存好即時模擬的狀態再結束）。

### 3.6 裝成 Windows 服務

用**系統管理員**身分開 PowerShell：

```powershell
nssm install windMindOM C:\windMindOM\.venv\Scripts\python.exe run.py
```

```powershell
nssm set windMindOM AppDirectory C:\windMindOM
nssm set windMindOM DisplayName "windMindOM 仿真風場"
nssm set windMindOM Start SERVICE_DELAYED_AUTO_START
nssm set windMindOM AppEnvironmentExtra PYTHONUNBUFFERED=1 PYTHONUTF8=1
nssm set windMindOM AppStdout C:\windMindOM-data\logs\server.log
nssm set windMindOM AppStderr C:\windMindOM-data\logs\server.log
nssm set windMindOM AppRotateFiles 1
nssm set windMindOM AppRotateOnline 1
nssm set windMindOM AppRotateBytes 20971520
nssm set windMindOM AppStopMethodConsole 60000
nssm set windMindOM AppExit Default Restart
nssm set windMindOM AppRestartDelay 10000
```

```powershell
nssm start windMindOM
```

各設定的用意：

- `SERVICE_DELAYED_AUTO_START`：開機後自動啟動（延遲幾十秒，等網路好了再起來）。
- `PYTHONUTF8=1`：log 裡的中文寫成 UTF-8；不設的話遇到 Big5 沒有的字元會出錯。
- `AppStopMethodConsole 60000`：停止服務時先送 Ctrl+C、最多等 60 秒讓它存檔，不要直接砍掉。
- `AppExit Default Restart`：程式意外結束時 10 秒後自動重啟。
- log 滿 20 MB 換一個檔（`server-<時間>.log`）。

之後的操作：

```powershell
nssm status windMindOM
nssm restart windMindOM
nssm stop windMindOM
```

也可以在「服務」（`services.msc`）裡找「windMindOM 仿真風場」。改了 `.env` 要重啟服務才生效。

### 3.7 防火牆

讓同網段的電腦連 8100 埠（系統管理員 PowerShell）：

```powershell
New-NetFirewallRule -DisplayName "windMindOM 8100" -Direction Inbound -Protocol TCP -LocalPort 8100 -Action Allow -Profile Private,Domain
```

網路設定檔要是「私人」（設定 → 網路和網際網路 → 內容），公用網路不開放。**不要**在路由器上把 8100 轉到外網。

### 3.8 電源與 Windows Update

```powershell
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
```

Windows Update 會自動重開機：服務會自動起來，停機 6 小時內的那段模擬會全速補回來（資料連續）。
「使用時段」設成白天，讓更新在晚上重開機。

---

## 4. 方法 B：Docker Compose

適合已經在用 Docker 的電腦（Linux 伺服器、NAS、或 Windows 上的 Docker Desktop）。前端由 nginx 容器提供（埠 3100），
後端在 8100。

```bash
git clone https://github.com/dofliu/windMindOM.git
```

```bash
cd windMindOM
```

在 `docker-compose.yml` 旁邊建 `.env`（compose 讀這個檔來填變數；沒有 `WMOM_JWT_SECRET` 會拒絕啟動）：

```bash
python3 -c "import secrets; print('WMOM_JWT_SECRET=' + secrets.token_urlsafe(48))" > .env
```

```bash
printf 'WMOM_ADMIN_USER=admin\nWMOM_ADMIN_PASSWORD=請換成至少8個字的密碼\n' >> .env
```

```bash
docker compose up -d --build
```

- compose 的 `.env` 裡 `$` 有特別意思（變數），密碼含 `$` 時寫成 `$$`。
- 資料都在 named volume `db-data`（風場 DB、歸檔、存檔、帳號資料庫）；`docker compose down` 不會刪它，
  `docker compose down -v` 會——**不要加 `-v`**。
- 長期運轉的其他設定（故障產生器、保留天數…）的預設值寫在 `docker-compose.yml`，要改就加進 `.env`，
  名稱同 [`deploys/long_term.env.example`](../../deploys/long_term.env.example)。
- 帳號、金鑰、備份的工具都在容器裡：`docker compose exec backend python tools/manage_users.py list`。
  備份寫到 compose 旁邊的 `./backups`（掛在容器的 `/backup`）。
- 瀏覽器開 `http://<IP>:3100`。防火牆開 3100（給瀏覽器）與 8100（給外部系統直接打 API）。

---

## 5. 方法 C：Linux（systemd）

### 5.1 安裝

```bash
sudo apt update && sudo apt install -y python3 python3-venv git nodejs npm
```

（Ubuntu 22.04 內建的 Node 太舊時，從 NodeSource 裝 20 LTS。）

```bash
sudo useradd --system --no-create-home --home-dir /opt/windMindOM windmindom
```

```bash
sudo install -d -o windmindom -g windmindom /opt/windMindOM
```

```bash
sudo -u windmindom git clone https://github.com/dofliu/windMindOM.git /opt/windMindOM
```

（`git clone` 要一個空的資料夾，所以建使用者時不要讓它建家目錄。）

之後以 `windmindom` 使用者做 §3.2–3.4 的事（指令換成 Linux 版：`.venv/bin/python`、`cp deploys/long_term.env.example .env`），
`.env` 裡的路徑改成例如 `/var/lib/windmindom`：

```ini
FARM_DATA_DIR=/var/lib/windmindom
DB_PATH=/var/lib/windmindom/wind_farm_data.db
WMOM_AUTH_DB_URL=sqlite:////var/lib/windmindom/wmom_auth.db
```

（`sqlite:` 後面是四條斜線：三條是格式、第四條是絕對路徑的開頭。）

```bash
sudo mkdir -p /var/lib/windmindom && sudo chown windmindom: /var/lib/windmindom
```

### 5.2 systemd 服務

```bash
sudo cp /opt/windMindOM/deploys/systemd/windmindom.service /etc/systemd/system/
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now windmindom
```

看 log：`journalctl -u windmindom -f`。停止時送 SIGINT、最多等 60 秒存檔（unit 檔裡的 `KillSignal`、`TimeoutStopSec`）。

### 5.3 （選用）nginx

要用 80 埠、加 HTTPS、或前端與後端分開兩台時：拿掉 `.env` 的 `WMOM_FRONTEND_DIST`，
把 [`deploys/nginx/windmindom.conf`](../../deploys/nginx/windmindom.conf) 放進 nginx 的設定目錄（改 `root` 為 `frontend/dist` 的位置），
`.env` 的 `BACKEND_HOST` 改成 `127.0.0.1`（只讓 nginx 連）。Windows 也可以用 nginx for Windows，同一份設定。
外部系統要直接打 API 時 8100 仍然要開，或讓它們走 nginx 的 `/api/ext/v1`。

---

## 6. 第一次設定（三種裝法都一樣）

### 6.1 登入、建帳號

瀏覽器開 `http://<這台的 IP>:8100`（Docker 是 3100），用 `admin` 登入。系統沒有建帳號的畫面，用工具建
（在部署的那台電腦上、專案資料夾裡；Docker 前面加 `docker compose exec backend`）：

```powershell
.\.venv\Scripts\python tools\manage_users.py create wang --name "王小明" --role supervisor
```

會問兩次密碼。角色：`employee`（現場工程師）、`leader`（組長）、`supervisor`（主管，看得到收支、故障紀錄、評分）、
`treasury`（總務 / 庫管）、`admin`（全部）。其他指令：

```powershell
.\.venv\Scripts\python tools\manage_users.py list
.\.venv\Scripts\python tools\manage_users.py set-password wang
.\.venv\Scripts\python tools\manage_users.py deactivate wang
```

伺服器開著也可以執行，馬上生效：`deactivate` 與 `set-password` 讓這個帳號已經登入的地方全部要重新登入——網頁的下一個動作
就回到登入頁，即時資料的連線 15 秒內斷開；之後 `activate` 也不會讓停用前的登入又能用（WMOM-20261210-04）。

建好自己的帳號之後，把 `.env` 的 `WMOM_ADMIN_PASSWORD` 那行刪掉（帳號已經在資料庫裡，留著只是多一份明文密碼）。

### 6.2 給外部 RAG 運維助理一把 API 金鑰

```powershell
.\.venv\Scripts\python tools\external_api_keys.py create rag-assistant
```

金鑰只印這一次，交給助理的開發者。它在每個請求帶 `X-API-Key: <金鑰>`，只能讀
`http://<IP>:8100/api/ext/v1/...`（規格：[`docs/integration/external_api_v1.md`](../integration/external_api_v1.md)）。
不用了就 `list` 找 ID、`revoke <ID>`。

### 6.3 營運頁

側欄「營運」：

- **自動運轉**：故障產生器（平均幾天一次故障）、模擬維修班（幾組、多久到場、修多久）、自動定檢計畫（週期）。
  第一次啟動時的開關來自 `.env`，之後以這裡存的為準。
  維修班一組一張單約要「到場時間＋修理時間」（預設 2＋4 小時），一組一天大約做 6 張；工單來得比這個快就會排隊，
  排隊的機組算非計畫停機、可用率往下掉（72 小時長跑：2 組、定檢每 2 天、電網事件一天好幾次，一天約 20 張單，
  最後排了 24 張，見 §10）。工單依優先級再依先後做，T1 跳機與定檢都是一般優先級。
- **風場事件**（電網電壓驟降、頻率偏移、風向急變）預設關；要讓外部系統練習分辨「電網擾動」與「機組故障」時打開。
- **歷史回填**：想要一開始就有幾天的歷史，在這裡補（14 台約 65–70 倍速，補 7 天約 2.5 小時），
  或第一次啟動前在 `.env` 設 `WMOM_BACKFILL_DAYS`。要照自己場址的座標算尾流的話，歷史在建那座風場的時候一起補（§6.5）。
- **實測風況**：有風場的實測風速 CSV 可以匯入，風場就照實測序列運轉。

### 6.4 時間倍率保持 1

即時模擬的時間倍率預設是 1（1 模擬秒 / 實際秒），長期運轉時**不要改**（畫面上沒有這個設定，只有
`POST /api/config/simulation/time-scale`）。調大之後模擬時鐘會跑到實際時間前面、調回 1 也不會退回來——
工單、事件的時間會一直是「未來」；倍率也存在即時模擬的存檔裡，重啟之後還是那個倍率。要補歷史用回填，不要用加速。

### 6.5 （選用）照自己場址的座標算尾流

模擬器的尾流預設用內建的兩排排列。要照自己場址的座標算，**用座標另建一座風場**，機組數就是座標的筆數。目前沒有輸入座標的
畫面，把下面的程式存成檔案（例：`new_farm.py`），改好座標再執行（會問密碼，所以不要一行一行貼進 Python）：

```python
import getpass, json, urllib.error, urllib.request

BASE = "http://localhost:8100"

def call(method, path, body, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(BASE + path, json.dumps(body).encode(), headers, method=method)
    try:
        return json.load(urllib.request.urlopen(request))
    except urllib.error.HTTPError as error:
        raise SystemExit(f"{path} 沒有套用（{error.code}）：{error.read().decode()}")

token = call("POST", "/api/auth/login", {"username": "admin", "password": getpass.getpass()})["access_token"]
positions = [                       # 一台一筆，照 WT001、WT002……的順序；公尺（x_m 往東、y_m 往北）或 {"lat": ..., "lon": ...}
    {"x_m": 0, "y_m": 0},
    {"x_m": 0, "y_m": 400},
]
farm = {"name": "我的場址", "farm_id": "my-site", "preset": "z72_2mw", "layout": {"positions": positions}}
call("POST", "/api/farms", farm, token)
answer = call("POST", "/api/farms/my-site/activate", {"backfill_days": 7}, token)   # 補 7 天的歷史；不要歷史就寫 0
print(answer["status"], answer.get("backfill"))
```

- 執行完，服務跑的就是新的風場，重啟之後也是。原來那座停下來、資料都留著；兩座的資料分開，用畫面上的風場選單切換。
- **歷史要在第一次啟用時一起補**：風場一啟用就開始跑，有了資料就不能再往前補。
- **原來的風場也可以設座標**：`PATCH /api/farms/<風場>` 的 `layout`，筆數要等於它的機組數（一開始的那座是
  `default_z72_2mw`，14 台）。重啟服務之後的資料才照座標算，之前的不會重算。
- 座標登入的人都看得到（`GET /api/farms`），不會出現在對外 API 與資料包。格式和會被擋下的情況見
  [`docs/API_GUIDE.md`](../API_GUIDE.md) 的「Turbine coordinates」。

### 6.6 （選用）3D 風場入口

登入之後的第一個畫面可以是 3D 的風場（側欄「3D 風場」）。3D 頁的檔案不在 repo 裡，要在這台電腦匯入一次：

1. 從 claude.ai 下載 3D 頁的檔案（`index.html` 和它旁邊的資料檔），放在一個資料夾，或整包 zip。
2. 執行匯入（會下載三個程式庫並核對內容；這台電腦沒有外網時，先在別台下載好，用 `--lib-dir` 指定）：

   ```powershell
   cd C:\windMindOM
   .\.venv\Scripts\python tools\import_farm3d_page.py D:\下載\3D頁
   ```

   整理好的檔案放在 `<FARM_DATA_DIR>/farm3d_page`（要放別處時在 `.env` 設 `FARM3D_DIR`）。有密碼的資料檔不會複製。
   Docker：檔案先放進 `./backups/3d`，再 `docker compose exec backend python tools/import_farm3d_page.py /backup/3d`。
3. 瀏覽器重新整理，側欄出現「3D 風場」。伺服器不用重啟。
4. 目前的風場不是 3D 頁的那個場址時，畫面會說明；主管在那裡按「建立並切換過去」。**要歷史資料就在這一步選**
   （7 或 30 天），風場開始跑之後就不能再往前補。原來的風場停下來、資料都留著。

三種模式：**運維**是現在這座風場即時的樣子；**開發**是 3D 頁自己的建造流程；**研究**是 3D 頁自己的尾流研究，用的是它附的
示範風況，不是這座風場的資料。研究台（§6.7）算出來的結果，排列就是這個場址時可以按「在 3D 上看」，每台風機依少發多少上色；偏航卡的結果還會把轉開的機艙轉過去。

- 看的那台電腦要有一般的顯示功能，瀏覽器開著硬體加速；看的時候不需要外網。
- 換了新版的 3D 頁、或升級後畫面說「用舊版的匯入工具整理的」：再執行一次第 2 步。
- 備份不含這個資料夾：3D 頁的原始檔自己留著，換電腦時重新匯入。
- 3D 頁的檔案要登入才拿得到，內容（場址座標、地景）登入的人都看得到。

### 6.7 （選用）研究台的尾流引擎

側欄「研究台」用兩個開源引擎（PyWake、FLORIS）算尾流。它們裝在自己的 Python 環境，不動到伺服器的套件，約 1 GB：

```powershell
cd C:\windMindOM
.\.venv\Scripts\python tools\setup_research_engines.py
.\.venv\Scripts\python tools\research.py check
```

- 第一個指令要連外網，約幾分鐘；伺服器不用停，裝好之後重新整理畫面就有。
- 第二個指令檢查兩張題目卡：尾流卡四項（包含和公布值比）、偏航卡三項，都要「通過」（約半分鐘）。不跑也可以，第一次按「開始計算」時會自動檢查。
- 引擎放在程式資料夾的 `.research_engines\`；要放別處時在 `.env` 設 `WMOM_RESEARCH_ENGINES`，重啟服務。
- 實驗的紀錄在 `<FARM_DATA_DIR>\research.db`，備份工具會一起備份。引擎本身不備份，換電腦時重裝。
- 計算時用低優先權、最多四個執行緒，讓即時風場先用 CPU；兩座 74 台的風場算一整年約一分鐘。
- Docker：`docker compose exec backend python tools/setup_research_engines.py`（裝在 volume 裡，重建映像檔之後還在）。

---

## 7. 驗收清單

在**另一台**電腦（同網段）檢查：

| # | 檢查 | 應該看到 |
|---|------|----------|
| 1 | 瀏覽器開 `http://<IP>:8100` | 登入頁；登入後風場總覽 14 台在動，側欄左下「後端正常」 |
| 2 | `http://<IP>:8100/api/health` | `"sourceActive": true`、`"sourceKind": "simulation"`、`"turbineCount": 14` |
| 3 | 不登入打 `http://<IP>:8100/api/operations/fault-records` | 401（正式模式擋住） |
| 4 | 不登入連即時資料的 WebSocket（下面的指令） | 約 5 秒後印出 `關閉碼 4401`（正式模式擋住；沒擋的話會一直收到讀值，WMOM-20261210-02） |
| 5 | 帶金鑰打 `/api/ext/v1/status`（下面的指令） | 200，`other_endpoints_require_login: true` |
| 6 | 部署的電腦重開機，等 2 分鐘 | 服務自己起來；風場總覽接著跑，log 有 `resumed from checkpoint` |
| 7 | （有匯入 3D 頁時）側欄「3D 風場」 | 機組在轉，上方的風場時間往前走；點機組看得到讀值 |
| 8 | （有裝研究台的引擎時）側欄「研究台」按「開始計算」 | 約一分鐘後出現結果，卡片標「可以做」（偏航卡沒有公布值可以比，標「教學用」） |
| 9 | 隔天看 `C:\windMindOM-data\farms\<風場>\live_archive\` | 開始出現每日的 `.parquet`（熱資料天數過了之後） |

第 4 項：在另一台電腦的瀏覽器開 `http://<IP>:8100`（停在登入頁、不要登入；https 的網頁連不了 `ws://`），按 F12 →「Console」貼上：

```js
const ws = new WebSocket('ws://<IP>:8100/ws/realtime'); ws.onclose = (e) => console.log('關閉碼', e.code);
```

（登入的前端連上之後第一則訊息送 token；什麼都不送的連線 5 秒後被關。token 不放在網址裡——伺服器會把 WebSocket 的網址寫進 log。）

第 5 項（PowerShell）：

```powershell
Invoke-RestMethod http://<IP>:8100/api/ext/v1/status -Headers @{ "X-API-Key" = "<金鑰>" }
```

---

## 8. 日常維運

### 8.1 看狀態

- 營運頁：收支、可用率、故障產生器 / 維修班狀態。
- 工單管理：自動開的跳機工單、定檢工單、模擬維修班的進度。
- `GET /api/health`：伺服器與即時模擬有沒有在跑。
- log：Windows 在 `C:\windMindOM-data\logs\server.log`、Linux `journalctl -u windmindom`、Docker `docker compose logs -f backend`。
  正常運轉時大多是每次 API 請求一行；`Error`、`Traceback`、`存檔失敗` 才要注意。

### 8.2 磁碟

資料會自己循環（10 秒原始讀值留 183 天：最近 3 天在 SQLite、較舊的在每日 Parquet），不需要手動清。
用量大約穩定在（14 台，72 小時長跑量的）：

| 項目 | 大小 | 留多久 |
|------|------|--------|
| SQLite 原始讀值（10 秒一筆，一列約 4 KB） | 每天約 0.5 GB；保留期每天整理一次，所以最多約 3–4 天 ≈ 2 GB | `WMOM_RAW_HOT_DAYS`（預設 3） |
| 事件快照（每次停機存前後各 10 分鐘的每秒讀值） | 一台機組停一次約 5 MB；電網擾動全場跳機一次約 70 MB | 7 天 |
| 每日歸檔（Parquet） | 每天約 16 MB，滿 183 天約 3 GB | `WMOM_RAW_RETENTION_DAYS`（預設 183） |
| 1 分鐘 / 10 分鐘彙整、事件、工單、準備卡 | 每天幾 MB | 1 分鐘留 90 天，其餘一直留 |

SQLite 檔刪了資料不會變小，空出來的空間給之後寫入的用，所以檔案大小停在最高點附近。剩餘空間低於 5 GB 就該處理（§11）。

### 8.3 備份

`tools/backup_data.py` 伺服器跑著也能備（SQLite 線上備份，是某一刻的完整快照；歸檔日檔已經備過的不再複製）：

```powershell
cd C:\windMindOM
.\.venv\Scripts\python tools\backup_data.py --dest E:\windMindOM-backup\2026-12-07
```

備份的目的地放**另一顆磁碟**或網路磁碟。每天自動備份（系統管理員 PowerShell，每天 03:30，備到同一個資料夾——
資料庫每次整份換新、歸檔只多複製新的那幾天）：

```powershell
schtasks /Create /TN "windMindOM 備份" /SC DAILY /ST 03:30 /RU SYSTEM /TR "C:\windMindOM\.venv\Scripts\python.exe C:\windMindOM\tools\backup_data.py --dest E:\windMindOM-backup\daily"
```

`/RU SYSTEM` 看不到網路磁碟機代號（`Z:` 之類）：備到網路磁碟時寫完整路徑（`\\nas\backup\windMindOM`），
並把 `/RU SYSTEM` 換成有那個共用資料夾權限的帳號（`/RU <帳號> /RP`，會問密碼）。想留多個版本就每週手動備一份到新的資料夾。Docker：`docker compose exec backend python tools/backup_data.py --dest /backup/daily`
（在主機的 `./backups/daily`），排程用主機的 cron。

### 8.4 還原 / 搬到另一台

1. 新電腦照 §3（或 §4 / §5）裝好，**先不要啟動服務**。
2. 把備份資料夾裡 `data\` 的內容複製到新的 `FARM_DATA_DIR`（照範本設定時帳號資料庫 `wmom_auth.db` 也在裡面；
   備份資料夾最上層另外有 `wmom_auth.db` 的話，放到 `WMOM_AUTH_DB_URL` 指的位置）。新電腦的路徑不同時改 `.env` 的三行路徑。
3. `.env` 的 `WMOM_JWT_SECRET` 可以沿用舊的（大家不用重新登入）也可以換新的。
4. 啟動服務。帳號、金鑰、工單、歷史都在；即時模擬從存檔接著跑（存檔之後到現在的空檔在 6 小時內會補回來）。

---

## 9. 升級

```powershell
nssm stop windMindOM
```

```powershell
cd C:\windMindOM
.\.venv\Scripts\python tools\backup_data.py --dest E:\windMindOM-backup\before-upgrade
git pull
.\.venv\Scripts\python -m pip install -r requirements.txt
cd frontend
npm ci
npm run build
cd ..
```

```powershell
nssm start windMindOM
```

- 用 ZIP 的：停服務 → 備份 → 把新的 ZIP 解壓蓋過 `C:\windMindOM`（`.env` 與 `.venv` 留著）→ 同上裝套件、建前端 → 啟動。
- **模擬器的程式改過時，舊的存檔不還原**（程式指紋不同）：風場狀態重來（機組的疲勞、結垢、鎖存歸零），
  log 會說 `fresh state`；歷史讀值、事件、工單、帳號都還在，時間接著往下走。
- 有裝研究台的引擎時，再執行一次 `tools\setup_research_engines.py`（版本沒變的話幾秒就好）；下一次計算前會自動重新檢查。
- 升級後看一次 [`CLAUDE.md`](../../CLAUDE.md) §10 與 `docs/product/decision_log.md` 有沒有提到要改的設定。
- Docker：`git pull` 之後 `docker compose up -d --build`。

---

## 10. 長時間運轉測試量到的數字

WMOM-20261207-01（2026-12-07）：14 台 Z72、正式部署的設定（強制登入、續跑、開機自動啟動）、時間倍率 200 跑 72 模擬
小時，最後 10 分鐘倍率 1。故障產生器（平均 3 天一次）、模擬維修班 2 組、自動定檢（2 天）、持續警報開單、風場事件
（頻率調高，一天好幾次）都開著；旁邊用 API 金鑰扮演外部 RAG 助理每 5 秒輪詢事件、工單、準備卡。中途停了 5 次：
24 小時正常停止、48 小時強制砍掉（SIGKILL），另外執行環境的容器自己重啟了兩次（27.7、70.3 小時，等於斷電）。
詳細結果見 `work-logs/2026-12/2026-12-07-long-run-and-deployment.md`。

| 項目 | 結果 |
|------|------|
| 讀值 | 每台 26,022 筆、全部 10 秒一筆：5 次停機前後沒有缺口、沒有重複、時間沒有倒退 |
| 斷電 / 強制砍掉之後 | 資料庫 `quick_check` 都 ok；從存檔續跑，存檔之後已經寫過的那段（約 20 分鐘的模擬時間）重跑、去重 |
| 事件、工單 | 沒有重複；工單的建立時間沒有往回 |
| 外部 RAG 助理 | 收到的事件和資料庫依對外 API 同一套規則重建的逐筆相同、順序相同、沒有重複（只差關機那一秒寫進去的 2 筆）；61 張工單、61 張準備卡都收到；沒有帶到故障原因或答案；只有在重啟的那幾十秒連不上 |
| 電網保護電驛 | 18 次電網事件：沒有在停機中的機組被跳機、事件以外沒有電網跳機、51 反時限一直沒累積 |
| 伺服器記憶體 | 每段 600–760 MB，沒有越跑越多 |
| SQLite | 檔案最大 1.7 GB（原始讀值只留 1 天熱資料的設定）；其中事件快照 0.77 GB、原始讀值 0.51 GB；WAL 最大 14 MB |
| 每日歸檔 | 每天約 16 MB |
| 倍率 1 的最後 10 分鐘 | 模擬時間與實際時間 1:1 |
| log | 6 段都沒有錯誤、沒有 5xx |

找到並修掉的兩個錯誤：

1. **重啟後換成另一座空風場**：程式資料夾裡有沒設 `DB_PATH` 的測試或工具建出的 `modules/monitoring/wind_farm_data.db` 時，
   伺服器重啟把它當成舊版資料遷移、換成啟用中的風場。現在已經有風場時不理它（§11 常見問題）。
2. **事件快照不過期**：快照的 7 天保留期原本從實際時間往回算，時間倍率大於 1（風場時鐘跑在實際時間前面）時一列都不刪。
   現在看風場時鐘。時間倍率保持 1 的部署本來就不受影響。

觀察到、沒有改的：

- 電網擾動時全場跳機、每台都開故障維修工單，維修班到場「修」4 小時——既定設計（「派人去看了才知道沒事」）。
  加上這次的設定（2 組、定檢每 2 天、電網事件一天好幾次）工單比維修班做得快，最後排了 24 張，時間可用率 72 %。
  正式部署用預設（風場事件關）就不會這樣；要開風場事件時多給維修班幾組（§6.3）。
- 低風速時 SHUTDOWN（1）↔ STANDBY（2）每 1–2 秒來回、切入風速附近發電與停機反覆——另開 WMOM-20261207-03，2026-12-20 照手冊改了（DEC-20261220-01）：風小時不停機，待機的在待機等風、發電中的回到啟動發電（5）等風。
- `T_351 Software overspeed` 自動重啟 5 次、第 6 次由 A039 封鎖：照手冊這個碼每小時可以重啟 5 次，是正確的。

### 10.1 記憶體（WMOM-20261210-15，2026-12-17）

2026-12-10 的長跑裡，同一段不重啟時伺服器的記憶體隨資料日往上（每天 +3 ～ +68 MB）。2026-12-17 用兩台不重啟的伺服器
（每台 3 台機組、回填 16 個資料日）查過：**不是洩漏**——Python 的物件與 glibc 正在用的記憶體都持平，往上的是每天保留期
（歸檔一天的讀值）用過之後 glibc 留著沒還的空閒記憶體。現在保留期跑完會把它還給系統（`malloc_trim`），新舊同時跑的對照：

| 熱資料滿了之後（第 3–7 個資料日） | 每天的記憶體（中位數） |
|---|---|
| 修正之前 | 394 → 396 → 400 → 438 → 438 MB，一直往上 |
| 修正之後 | 337 → 335 → 344 → 335 → 361 MB，不往上 |

保留期進行中會暫時多約 80 MB，跑完就回來。設 `MALLOC_ARENA_MAX=2` 沒有幫助，範本不設。

**還沒量的，請在部署的電腦上記**：14 台、14 個資料日以上不重啟的數字（雲端的測試環境跑不了這麼久）。每天同一個時刻記一次
伺服器的記憶體：

- Windows：PowerShell `Get-Process python | Select-Object Id, WorkingSet64`（或工作管理員「詳細資料」的 python.exe）。
  **Windows 的記憶體配置和 Linux 不同，上面的修正在 Windows 上不做事**，這個數字更要記。
- Linux：`ps -o rss= -p $(systemctl show -p MainPID --value windmindom)`（KB）。
- Docker：`docker stats --no-stream`。

前 3–4 天會跟著熱資料長；之後每天還多 20 MB 以上、連續兩週，就開一個 issue、附上每天的數字。

---

## 11. 常見問題

| 狀況 | 原因與處理 |
|------|------------|
| 別台電腦連不到 | ① 防火牆（§3.7）② 網路設定檔是「公用」③ `.env` 的 `BACKEND_HOST` 不是 `0.0.0.0` ④ IP 變了（設固定 IP） |
| 打得開網頁、登入時說失敗 | `.env` 的 `WMOM_JWT_SECRET` 空著（log 有 `WMOM_JWT_SECRET 未設定`）；或帳號資料庫是空的又沒設 `WMOM_ADMIN_PASSWORD`（log 有「目前無人可登入」）→ 用 `manage_users.py create ... --role admin` 建一個 |
| 管理員忘記密碼 | `manage_users.py set-password admin`（在部署的電腦上執行） |
| 網頁一直轉圈、資料不動 | 看 `/api/health` 的 `sourceActive`；false 就看 log 的 `自動啟動即時模擬失敗` |
| 打開是空白頁 / 404 | 沒建前端：`frontend` 裡 `npm run build`，確認 `.env` 有 `WMOM_FRONTEND_DIST=frontend/dist`，重啟服務 |
| 3D 畫面說「網站沒有把 /farm3d 轉給後端」 | 用 nginx 提供前端、設定檔是舊的：照 `deploys/nginx/windmindom.conf` 加上 `location /farm3d/` 那一段，重新載入 nginx |
| 3D 畫面很頓或載入太久 | 瀏覽器的硬體加速沒開（Chrome：設定 → 系統 → 使用圖形加速功能）；或這台電腦的顯示功能不夠，改用風場總覽 |
| 電腦睡著或關機很久 | 6 小時內：重啟後全速補跑，資料連續。超過 6 小時：時鐘直接跳到現在，中間沒有資料（之後照常） |
| 埠 8100 被占用 | log 有 `Port 8100 appears to be in use`：`netstat -ano \| findstr :8100` 找到 PID 關掉，或 `.env` 改 `BACKEND_PORT` |
| 磁碟快滿 | 先清 log 與舊備份；不夠就把 `WMOM_RAW_RETENTION_DAYS` 調小（例：90）重啟，下一次保留期整理就刪掉較舊的日檔 |
| 想從頭開始一座新的風場 | 停服務、備份、刪掉 `FARM_DATA_DIR` 裡那座風場的資料夾（或整個資料夾，帳號資料庫留著）、啟動 |
| log 有「已經有風場，不遷移 …`wind_farm_data.db`」 | 有人在程式資料夾跑了測試或工具、又沒讀 `.env`，建出預設位置的資料庫。伺服器不理它，可以刪掉。（2026-12-07 以前的版本會把它當成舊版資料遷移、換成啟用中的風場，重啟後原本的風場不接著跑——WMOM-20261207-01 長跑測試找到、已修） |

---

## 12. 安全

- `WMOM_DEV_MODE=false`、`WMOM_AUTH_ENFORCE=true` 一定要這樣設：dev 模式有公開的示範帳號（`demo1234`），
  不強制登入時外部系統拿到 API 金鑰也等於看得到故障注入的答案。`/api/ext/v1/status` 的
  `other_endpoints_require_login` 可以確認。
- `WMOM_JWT_SECRET` 用自己產生的亂數，不要沿用範例或別台的；外洩了就換一串、重啟（大家重新登入）。
- 只開在教室 / 實驗室的網路，不要轉到網際網路；要給外面的人用，前面放 VPN 或有 HTTPS 的 nginx（§5.3）。
- OPC UA（`WMOM_OPCUA_ENABLE`）只收匿名、唯讀，只在實驗室網路打開。
- API 金鑰一個用途一把，不用了就 `revoke`；帳號離開了就 `deactivate`（工單與簽核的紀錄留著；他已經登入的地方馬上失效）。懷疑某個帳號的登入被別人拿到了，就 `set-password` 那個帳號。
- 備份裡有帳號資料庫（密碼只存雜湊、金鑰只存 sha256），仍然當成機密保管。
