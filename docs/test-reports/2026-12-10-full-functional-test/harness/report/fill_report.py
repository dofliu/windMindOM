"""把報告草稿的空格填上。python fill_report.py <demoDir> <reportDir> <fills.json> <lr_section.md>
先跑 make_report_assets.py（產生 _steps.md 與截圖），影片要已經放在 reportDir。"""
import json, subprocess, sys
from pathlib import Path
demo, rep, fills, lrmd = Path(sys.argv[1]), Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text()), Path(sys.argv[4]).read_text()
T = Path(__file__).with_name("report_template.md").read_text()
mp4 = rep / "windMindOM-demo-20261210.mp4"
secs = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)], capture_output=True, text=True).stdout.strip())
mmss = lambda s: f"{int(s)//60}:{int(s)%60:02d}"
steps = json.loads((demo / "steps.json").read_text())
mob = demo / "steps_mobile.json"
if mob.exists(): steps += json.loads(mob.read_text())
DESC = {
 "title": ("片頭", "—"),
 "login": ("登入", "正式模式的登入頁"),
 "overview": ("風場總覽", "14 台機組的即時狀態、風場趨勢（短時間與 7 天）、機組卡片"),
 "turbine": ("風機細節", "單一機組的即時量測、SCADA tag、振動與疲勞"),
 "fault": ("故障與保護", "注入故障 → PLC 依手冊設定值跳機"),
 "workorder": ("工單與出發前準備卡", "跳機自動開單、準備卡、派工、開工、完工"),
 "signoff": ("簽核與結案", "兩階簽核（員工 → 組長，兩個帳號）、結案、機組恢復發電"),
 "field": ("現場查詢", "用警報碼查手冊、我的工單"),
 "mobile": ("現場查詢（手機）", "現場工程師的帳號在手機尺寸的畫面查警報"),
 "operations": ("營運", "收支與可用率、自動運轉的設定、實測風況"),
 "reports": ("報表與成本", "月報、成本模型"),
 "history": ("歷史資料", "歷史趨勢與事件紀錄"),
 "scenario": ("情境模擬", "題庫：產生情境、資料包"),
 "scenario_view": ("情境模擬（觀察）", "打開一個情境看讀值與機組比較"),
 "api": ("對外 API", "用 API 金鑰實際呼叫 `/api/ext/v1` 的輸出"),
 "longrun": ("長時間運轉測試摘要", "這次長跑的數字"),
 "wrap": ("結尾", "回到風場總覽"),
 "end": ("片尾", "—"),
}
chap = json.loads((demo / "chapters.json").read_text())
table = "\n".join(f"| {mmss(c['start'])} | {DESC[c['name']][0]} | {DESC[c['name']][1]} |" for c in chap)
auto = {"VIDEO_LEN": f"{int(secs)//60} 分 {int(secs)%60:02d} 秒", "STEP_COUNT": str(len(steps)), "VIDEO_TABLE": table,
        "STEPS": (rep / "_steps.md").read_text(), "LR_SECTION": lrmd.strip()}
for k, v in {**auto, **fills}.items(): T = T.replace(f"<<{k}>>", v)
import re
left = re.findall(r"<<[A-Z_]+>>", T)
if left: sys.exit(f"unfilled: {left}")
(rep / "README.md").write_text(T); (rep / "_steps.md").unlink()
print("README.md", len(T), "chars;", auto["VIDEO_LEN"], auto["STEP_COUNT"], "steps")
