"""產生報告 §7（長時間運轉）的 markdown 與報告其他地方要填的長跑數字。

python3 make_lr_section.py <lr_numbers.json> <restore_check.json> <out_section.md> <out_fills.json>
"""
import json
import sys
from datetime import datetime

N = json.load(open(sys.argv[1]))
RC = json.load(open(sys.argv[2]))
P = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
fmt = lambda n: f"{n:,}"
pct = lambda x: f"{x * 100:.1f}%"

seg = {s["segment"]: s for s in N["segments"]}
rpt = N["readings_per_turbine"]
per_turbine = fmt(rpt[0]) if len(rpt) == 1 else f"{fmt(min(rpt))}–{fmt(max(rpt))}"
iv = N["intervals"]
others = {k: v for k, v in iv.items() if k != "10"}
odd = "、".join(f"{k} 秒 {v} 筆" for k, v in others.items())
days = N["span"]["days"]
sim_h = N["sim_hours"]
wo = N["work_orders"]
br = N["briefings"]
av = N["availability"]
loops = N["retrip_after_finish"] or {}
wt12 = loops.get("WT012", {})
fe = N["farm_event_list"]
kinds_zh = {"grid_voltage_dip": "電壓驟降", "grid_frequency_excursion": "頻率偏移", "rapid_wind_direction_change": "風向快速變化"}
fe_count = {}
for x in fe:
    fe_count[x["kind"]] = fe_count.get(x["kind"], 0) + 1
fe_txt = "、".join(f"{kinds_zh.get(k, k)} {v}" for k, v in fe_count.items())
grid = N["grid_events"]
back = sorted({b for g in grid for b in g["back_min"]})
plc = N["plc_kinds"]
asst = N["assistant"]
faults = N["faults"]
unpl = N["unplanned_by_turbine_h"]
wt12_unpl = unpl.get("WT012", 0)
wt12_share = wt12_unpl / av["unplanned_h"] if av["unplanned_h"] else 0
rss = N["rss_mb"]
dbd = N["db_mb_by_day"]
d_keys = sorted(int(k) for k in dbd)
late = [dbd[str(k)] for k in d_keys if k >= 4]
late_growth = round((late[-1] - late[0]) / max(len(late) - 1, 1)) if len(late) > 1 else 0
r200 = N["scale200_rate"]
bf = N["backfill_rate"]
hot = N["hot_store"]
snap = N["snapshots"]
agg = N["aggregates"]
logs = N["logs"]
log_bad = sum(v["errors"] + v["warnings"] + v["status_5xx"] for v in logs.values())
wo_n_by = N["work_orders_by_turbine"]
restore_wo = RC["work_orders"]["by_status"]

timeline = f"""| 實際時間（UTC） | 風場時鐘 | 發生什麼 | 重新開機花的時間 |
|------|------|------|------|
| 06:05 | 0 h | 全新的資料夾起跑，從 8 天前開始回填 | {seg[1]['up_s']} 秒 |
| 06:53 | 約 36.7 h | **非預期**：測試用的容器整個重啟，所有程序被砍掉，伺服器 log 沒有關閉的紀錄——等於斷電 | — |
| 10:52 | {seg[2]['h']:.1f} h | 4 小時後在同一個資料夾重新開機：從存檔續跑，回填接著補 | {seg[2]['up_s']} 秒 |
| 11:07 | 48 h | 正常停止（SIGTERM） | {seg[3]['up_s']} 秒 |
| 12:46 | 120 h | 強制砍掉（SIGKILL） | {seg[4]['up_s']} 秒 |
| 14:38 | 200.5 h | 回填追上現在。線上備份一份（示範影片用的風場就是這份還原的），時間倍率改成 200 | — |
| 14:44 | 204 h | 線上備份（伺服器照常運轉） | — |
| 14:55 | 210 h | 正常停止 | {seg[5]['up_s']} 秒 |
| 15:31 | 216 h | 強制砍掉 | {seg[6]['up_s']} 秒 |
| 15:41 | 222 h | 時間倍率改回 1，用實際時間運轉 10 分鐘 | — |
| 15:51 | {sim_h:.1f} h | 正常停止，結束 | — |"""

wt12_n = wt12.get("n", 0)
wt12_wos = wo_n_by.get("WT012", 0)

section = f"""### 7.1 做法

用正式部署的設定（§2）在全新的資料夾起一台伺服器，另外打開四個自動運轉的功能，讓風場自己出事、自己派工：

- 故障產生器：平均每台機組 10 天一次故障，耗損加速 4 倍
- 模擬維修班：2 班，到場 2 小時、修理 4 小時，完工後自動結案
- 自動定檢計畫：每台機組每 7 天一次
- 風場事件：電壓驟降平均 5 天一次、頻率偏移 10 天、風向快速變化 4 天

Live 讀值保留 183 天，但 SQLite 只留 3 天（`WMOM_RAW_HOT_DAYS=3`）。這樣 8 天的資料會走完「SQLite → 每日 Parquet 歸檔 → 從 SQLite 刪掉」整條路，事件快照的 7 天保留期也會碰到。

`WMOM_BACKFILL_DAYS=8`：風場從 8 天前開始，用 Live 迴圈全速回填到現在，接著用時間倍率 200 往前跑。旁邊同時跑三支程式：

| 程式 | 做什麼 |
|------|--------|
| `assistant.py` | 外部 RAG 助理的替身：用 API 金鑰每 5 秒輪詢對外 API 的事件、工單、準備卡，存下收到的每一筆 |
| `monitor.py` | 每 30 秒記一次伺服器的記憶體、資料庫 / WAL / 歸檔的大小、風場時鐘、回填速度 |
| `phases.py` | 依風場時鐘在預定的時間點停機、重新開機、備份、改倍率 |

結束後 `analyze.py` 直接讀資料庫、歸檔與 log 做檢查。程式都在 [`harness/long_run/`](harness/long_run/)。

### 7.2 時程

{timeline}

- 合計 {days:.2f} 個模擬天（{sim_h:.1f} 模擬小時），實際約 9 小時 45 分鐘，其中 4 小時是容器重啟後停著。原本的計畫在回填結束後再跑久一點；容器重啟用掉 4 小時，後段縮短成 210 / 216 / 222 h。
- 回填速度：中位數 {bf['median']:.0f} 倍（{bf['min']:.0f}–{bf['max']:.0f}）。時間倍率 200 實際只跑到 {r200['median']:.0f} 倍左右（{r200['min']:.0f}–{r200['max']:.0f}）——這台 4 核的機器追不上 200，風場時鐘照樣每步走一個 `time_step`，只是比設定的慢。
- 重新開機之後時間倍率回到 1，這是設計的行為（存檔還原後倍率不沿用）。210 h 那次控制程式沒有重新設定，風場用實際時間跑了 26 分鐘（210.0 → 210.45 h），之後補上一支每次重啟後自動設回 200 的小程式。再跑長跑的人要注意。

### 7.3 結果

| 檢查 | 結果 |
|------|------|
| 讀值連續 | 14 台各 {per_turbine} 筆，共 {fmt(N['readings_total'])} 筆。相鄰兩筆的間隔都是 10 秒（例外只有每台第一筆：{odd}），沒有重複、倒退、缺漏——包括非預期的容器重啟與兩次強制砍掉 |
| 事件 | 同一台機組、同一時刻、同內容的重複 0 筆。PLC 跳機 {plc.get('trip', 0)} 次、警報 {plc.get('alarm_raised', 0)} 次、操作員復位 {plc.get('operator_reset', 0)} 次 |
| 工單與準備卡 | {wo['n']} 張工單（故障維修 {wo['by_type'].get('corrective', 0)}、定檢 {wo['by_type'].get('inspection', 0)}），建立時間沒有往回；每張都有準備卡（故障出勤卡 {br.get('fault_dispatch', 0)}、例行巡檢卡 {br.get('routine_inspection', 0)}）。結束時 {wo['by_status'].get('closed', 0)} 張結案、{wo['by_status'].get('in_progress', 0)} 張施工中、{wo['by_status'].get('draft', 0)} 張待處理 |
| 故障與修復 | 故障產生器產生 {faults['n']} 個故障（{len(faults['scenarios'])} 種情境），{faults['tripped']} 個造成跳機；{faults['cleared_by_work_order']} 個由工單修好。還在的 {faults['open']} 個是結束前 2.5 小時才跳機的 WT013 轉速感測器故障：那台機組還有一張電壓驟降留下、排隊中的工單，照「一次停機一張工單」沒有另開 |
| 風場事件 | {len(fe)} 次（{fe_txt}）。電網保護電驛的跳機只出現在電網事件期間（事件之外 {len(N['grid_trips_outside_events'])} 次），沒有對沒連網的機組跳機；事件結束後約 {('、'.join(str(b) for b in back) or '—')} 分鐘回到發電 |
| 對外 API（助理的替身） | 收到 {fmt(asst['events'])} 筆事件。和資料庫用對外端點同一條路重建的事件逐筆比對（兩邊都涵蓋的 {fmt(asst['expected_events'])} 筆）：少 {asst['missing_vs_db']}、多 {asst['extra_vs_db']}、重複 {asst['dup']}。工單 {asst['work_orders']} 張、準備卡都拿到（工單少 {len(asst['work_orders_missing'])} 張）。收到的內容裡沒有故障情境名稱、注入資訊或電驛內部量。{N['assistant_errors']['before_end']} 次連線失敗都在重新開機的那幾秒 |
| 可用率 | 時間可用率 {pct(av['time'])}、能量可用率 {pct(av['energy'])}；非計畫停機 {av['unplanned_h']:.1f} h，其中 WT012 一台就 {wt12_unpl:.0f} h（{pct(wt12_share)}，見 §7.5） |
| 分層儲存與保留期 | SQLite 裡最舊的讀值是 {hot['age_days']:.1f} 天前（設定 3 天）；每日歸檔 {len(N['archive_days'])} 個檔、{N['archive_mb_last']} MB；事件快照最舊 {snap['oldest_age_days']:.1f} 天（保留 7 天）；1 分鐘與 10 分鐘彙整表一個時段一列（{fmt(agg['turbine_data_1m'][0])} / {fmt(agg['turbine_data_10m'][0])} 列，沒有重複） |
| 資源 | 記憶體最高 {N['rss_max']} MB，同一段裡隨資料日慢慢上升（每天 +3 到 +68 MB，見 §7.5，WMOM-20261210-15）；資料庫最大 {N['db_mb_max'] / 1024:.1f} GB：前 4 天（約 100 模擬小時）跟著 SQLite 裡的讀值長大（SQLite 留 3 天，第 4 天開始刪舊的），第 4–8 天每天多 40–70 MB（事件快照在累積，保留 7 天），第 8 天之後不再長大；WAL 最大 {N['wal_mb_max']} MB、結束時 {N['wal_mb_last']} MB |
| 伺服器 log | {len(logs)} 段 log 的 error、warning、5xx 合計 {log_bad} |
| 資料庫完整性 | `PRAGMA quick_check`：{N['quick_check']} |

### 7.4 圖

![風場時鐘的進度](charts/lr_clock.png)

回填那段的斜率約 {bf['median']:.0f} 倍，倍率 200 那段約 {r200['median']:.0f} 倍。0.8–4.8 小時之間沒有線，是容器重啟後停著的 4 小時（監看程式也一起停了）；210 h 之後平的那一小段是控制程式沒有把倍率設回 200 的 26 分鐘，最後一小段是刻意用 1 倍速跑的 10 分鐘。

![伺服器記憶體](charts/lr_rss.png)

每次重新開機後從頭算。開機後幾個模擬小時升到 600–750 MB，之後呈階梯狀慢慢往上（第 4 段的 90 個模擬小時從 750 升到 860 MB），階梯大多出現在每個資料日的保留期執行時（WMOM-20261210-15）。

![磁碟用量](charts/lr_disk.png)

SQLite 在第 4 天（約 100 模擬小時）之後幾乎不再長大：較舊的讀值歸檔之後刪掉，空出來的頁給新的讀值用；之後的小階梯是事件快照（保留 7 天）在累積，第 8 天之後持平。Parquet 歸檔每過一天多一個檔。

### 7.5 長跑找到的問題與其他觀察

**WT012 的冷卻故障修好之後一直再跳（WMOM-20261210-13，高）**

1. 12-05 01:43（風場時鐘）故障產生器在 WT012 產生變頻器冷卻故障：冷卻水慢慢漏掉
2. 10:32 跳機（021＋439，冷卻水流量太低），自動開單
3. 12-06 00:45 第一張工單完工（它的警報碼是 489，沒有修到這個故障——帶警報碼的工單只修會送出那個碼的故障，這是設計的行為）
4. 12:45:10 第二張工單完工，故障清除；18 秒後機組一進入發電就再跳 439：「Cooling water flow very low（訊號值 0.05、設定值 0.75）」
5. 之後每張工單完工都一樣——完工後 2 分鐘內再跳的有 {wt12_n} 次；維修班每次再開一張，到結束時 WT012 有 {wt12_wos} 張工單（其他機組 {min(v for k, v in wo_n_by.items() if k != 'WT012')}–{max(v for k, v in wo_n_by.items() if k != 'WT012')} 張）
6. 讀值：12-09 12:00 WT012 的冷卻液位 `WCOL_CoolantLvl` 約 0、`WCNV_IGCTWtrPres1` 0.08 bar；同一刻 WT004 是 100 與 3.28 bar

原因：這個故障讓冷卻水漏掉，修掉故障只是不再漏，沒有把水補回去——模擬器裡有補水的函式，但沒有任何地方呼叫它，液位就一直停在 0。影響：WT012 非計畫停機 {wt12_unpl:.0f} 小時，可用率、收支、故障率跟著錯；工單與準備卡的數量也被灌水。只有這一台出現這種迴圈。

**回填中途重新開機之後，回填狀態的說明寫錯（WMOM-20261210-14，低）**

回填中停止再開機，伺服器從存檔接著回填，狀態端點的 `active`、速度、剩餘時間都對，但說明文字是「還原了存檔……沒有回填」，營運頁的「歷史回填」卡會顯示這句話。

**同一段運轉裡伺服器記憶體慢慢上升（WMOM-20261210-15，低）**

第 3 段（48 → 120 h）與第 4 段（120 → 210 h）都沒有重啟。每天同一個時刻取樣，第 3 段 727 → 786 → 813 MB，第 4 段 749 → 769 → 837 → 840 MB——每個資料日 +3 到 +68 MB，平均約 35 MB，階梯大多出現在保留期執行時。最後一天只多 3 MB，可能快要停了，但每一段最長 90 個模擬小時，判斷不了。時間倍率 1 的實際部署一天就是一個資料日，如果不會停，半年會多好幾 GB，所以開了 issue：下一次長跑要有一段 14 個資料日以上不重啟。

**查過不是新問題：工單只修跟它的警報碼對得上的故障**

WT011 也有 1 次完工後馬上再跳：那張工單是風向快速變化時的偏航逾時（223），完工時機組另有一個偏航感測器漂移的故障（233）。帶警報碼的工單只修會送出那個碼的故障（DEC-20261126-04），所以這張沒修到；機組再跳 233，下一張工單修好了，不是迴圈。代價是停機變長——從 233 跳機到修好 32 小時。要不要讓到場的人順便處理同一台機組上的其他故障，是設計的選擇，這次沒有改。

**已知的問題這次也看到：低風速時 SHUTDOWN（1）↔ STANDBY（2）來回（WMOM-20261207-03）**

10 分鐘內狀態轉換超過 8 次的機組有 {len(N['flapping_turbines'])} 台。

**做對的地方：非預期的斷電**

容器重啟砍掉所有程序、伺服器沒有機會收尾。4 小時後開機，風場從最後一份存檔續跑，存檔之後已經寫過的那段重跑一次、去重；讀值沒有缺漏也沒有重複，事件沒有重複，資料庫 `quick_check` 正常。這比計畫裡的 SIGKILL 更接近真的斷電。

### 7.6 備份與還原

| 項目 | 結果 |
|------|------|
| 回填結束時（200.5 h）線上備份 | 成功，9.2 秒。4 個資料庫＋10 個檔（存檔、歸檔索引與 8 個日檔）。備份時風場照常往前走（風場時鐘 14:38:17 → 14:40:20） |
| 204 h 線上備份 | 成功，6.6 秒 |
| 還原 | 把回填結束的那份放進新的資料夾、起另一台伺服器（正式模式）：{RC['up_seconds']} 秒開好，從存檔續跑（存檔時刻 14:38:15）。{RC['work_orders']['n']} 張工單（結案 {restore_wo.get('closed', 0)}、待處理 {restore_wo.get('draft', 0)}、施工中 {restore_wo.get('in_progress', 0)}）、{fmt(RC['db']['events'])} 筆事件、{RC['db']['briefings']} 張準備卡、{len(RC['archive_files'])} 個歸檔日檔都在；帳號只有原本的 admin（示範用的兩個帳號是之後建的）。長跑的 API 金鑰在還原的伺服器上照樣能用，歸檔裡 12-02 的讀值從 `/api/ext/v1/readings` 讀得到 |
| 還原之後 | 示範影片整段在這台伺服器上錄（§10），操作過程沒有發現資料不一致 |
"""

open(sys.argv[3], "w").write(section)

fills = {
    "LR_SCALE": f"{days:.1f} 個模擬天（回填 8 天＋時間倍率 200），停機 5 次（含 1 次非預期的容器重啟）",
    "LR_DAYS": f"{days:.1f}",
    "FLAP_N": str(len(N["flapping_turbines"])),
    "LR_RESULT": (f"讀值沒有缺漏、重複、倒退，事件沒有重複；對外 API 收到的事件和資料庫逐筆相同；log 沒有錯誤；"
                  f"資料庫大小持平。找到 1 個高（WT012 冷卻故障修好後一直再跳）、2 個低（含記憶體在同一段裡緩升，要再確認）"),
    "LR_VERDICT": (f"{days:.1f} 個模擬天、5 次停機（2 次正常停止、2 次強制砍掉、1 次非預期的容器重啟＝斷電），"
                   f"每次都從存檔接著跑，讀值沒有缺漏、重複或倒退，事件沒有重複，對外 API 給出去的事件和資料庫逐筆相同，"
                   f"log 沒有錯誤，資料庫大小持平（記憶體在同一段運轉裡隨資料日慢慢上升，要更長的連續運轉確認會不會停，WMOM-20261210-15）。但運維閉環有一個會累積的錯：WT012 的冷卻故障修好之後冷卻水沒有補回，"
                   f"機組從此每次重啟就再跳、維修班無止境地開單（WMOM-20261210-13），非計畫停機有 {pct(wt12_share)} 來自這一台。"),
    "BACKUP_RESULT": f"兩次都成功（9.2 秒、6.6 秒），備份時伺服器照常運轉；還原到新資料夾 {RC['up_seconds']} 秒開好、從存檔續跑，工單、事件、準備卡、歸檔都在",
}
json.dump(fills, open(sys.argv[4], "w"), ensure_ascii=False, indent=1)
print(section[:400])
print(json.dumps(fills, ensure_ascii=False, indent=1))
