"""把示範錄影的步驟截圖縮成 JPEG、產生「操作流程」那一節的 markdown。
python make_report_assets.py <demoDir> <reportDir>"""
import json, subprocess, sys
from pathlib import Path
demo, rep = Path(sys.argv[1]), Path(sys.argv[2])
shots = rep / "screenshots"; shots.mkdir(parents=True, exist_ok=True)
steps = json.loads((demo / "steps.json").read_text())
mob = demo / "steps_mobile.json"
if mob.exists():
    at = max((i for i, s in enumerate(steps) if s["chapter"] == "field"), default=len(steps) - 1) + 1
    steps[at:at] = json.loads(mob.read_text())
chap = json.loads((demo / "chapters.json").read_text()) if (demo / "chapters.json").exists() else []
start = {c["name"]: c["start"] for c in chap}
NAMES = {"login": "登入", "overview": "風場總覽", "turbine": "風機細節", "fault": "故障與保護", "workorder": "工單與出發前準備卡",
         "signoff": "簽核與結案", "field": "現場查詢", "mobile": "現場查詢（手機）", "operations": "營運", "reports": "報表與成本", "history": "歷史資料",
         "scenario": "情境模擬", "scenario_view": "情境模擬（觀察）", "wrap": "結尾"}
mmss = lambda s: f"{int(s)//60}:{int(s)%60:02d}"
out, cur = [], None
for i, s in enumerate(steps, 1):
    if s["chapter"] != cur:
        cur = s["chapter"]
        t = f"（影片 {mmss(start[cur])} 起）" if cur in start else ""
        out.append(f"\n### {NAMES.get(cur, cur)}{t}\n")
    src = demo / s["shot"]; dst = shots / (f"{i:02d}-" + Path(s["shot"]).stem + ".jpg")
    if src.exists():
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-vf", "scale=1280:-2", "-q:v", "4", str(dst)], check=True)
    mark = "✅" if s["status"] == "pass" else "❌"
    out.append(f"**步驟 {i}　{s['title']}**　{mark}\n\n{s['sub']}" + (f"\n\n> 檢查沒過：{s['note']}" if s.get("note") else "") + f"\n\n![步驟 {i}：{s['title']}](screenshots/{dst.name})\n")
(rep / "_steps.md").write_text("\n".join(out))
n_pass = sum(1 for s in steps if s["status"] == "pass")
print(f"{len(steps)} steps, {n_pass} pass; screenshots {sum(p.stat().st_size for p in shots.glob('*.jpg'))/2**20:.1f} MB")
