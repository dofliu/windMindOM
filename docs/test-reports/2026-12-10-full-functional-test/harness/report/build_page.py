"""把測試報告（markdown）做成可以發布的網頁：index.html＋圖片＋示範影片。

python build_page.py <reportDir（裡面有 README.md、screenshots/、charts/、影片）> <outDir>
"""
import html, re, shutil, sys
from pathlib import Path
from markdown_it import MarkdownIt

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
md_text = (src / "README.md").read_text()

# 圖片與影片照相對路徑複製過去
for sub in ("screenshots", "charts"):
    if (src / sub).exists():
        shutil.copytree(src / sub, out / sub, dirs_exist_ok=True)
video = next(iter(sorted(src.glob("*.mp4"))), None)
if video:
    shutil.copy(video, out / "demo.mp4")

title_m = re.search(r"^# (.+)$", md_text, re.M)
title = title_m.group(1).strip() if title_m else "測試報告"
body_md = md_text[title_m.end():] if title_m else md_text

md = MarkdownIt("commonmark", {"html": False}).enable("table")
tokens = md.parse(body_md)
toc, n = [], 0
for i, t in enumerate(tokens):
    if t.type == "heading_open" and t.tag in ("h2", "h3"):
        n += 1
        anchor = f"s{n}"
        t.attrSet("id", anchor)
        if t.tag == "h2":
            toc.append((anchor, tokens[i + 1].content))
content = md.renderer.render(tokens, md.options, {})
content = content.replace("<table>", '<div class="tw"><table>').replace("</table>", "</table></div>")
content = content.replace("<img ", '<img loading="lazy" ')
# 等級與結果的字樣加上標記（形狀＋字，不只靠顏色）
for word, cls in (("高", "sev-h"), ("中", "sev-m"), ("低", "sev-l")):
    content = content.replace(f"<td>{word}</td>", f'<td><span class="pill {cls}">{word}</span></td>')
content = content.replace("✅", '<span class="ok" aria-label="通過">✓</span>').replace("❌", '<span class="ng" aria-label="沒過">✗</span>')

video_html = ""
if video:
    video_html = ('<section class="video" id="demo"><h2>示範影片</h2>'
                  '<video controls preload="metadata" playsinline src="demo.mp4"></video>'
                  '<p class="note">1920×1080，沒有旁白；每一步的說明在畫面下方的字幕列。章節的時間在報告的「示範影片」一節。</p></section>')

toc_html = "".join(f'<a href="#{a}">{html.escape(t)}</a>' for a, t in toc)
page = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>windMindOM 完整功能測試報告</title>
<meta name="claude:search" content="windMindOM 仿真運維風場的完整功能測試報告。內容有自動化測試、API 功能測試、操作介面流程、長時間運轉測試的結果，發現的問題清單，以及一支操作示範影片與每一步的截圖。版面是一頁長文件，左側有目錄。也可以叫測試報告、驗收報告、QA report。">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Noto+Sans+TC:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root {{
  /* 版面：左側固定目錄＋一欄長文件；深藍灰底色系，青綠做重點色，狀態色另外定義 */
  --bg: #f4f6f8; --surface: #ffffff; --ink: #17212b; --ink-2: #51606f; --line: #d9e0e7;
  --accent: #0f6e7c; --accent-soft: #e2f1f3;
  --good: #1a7f47; --warn: #a15c00; --crit: #b3261e; --good-bg: #e3f4ea; --warn-bg: #fbefd9; --crit-bg: #fbe4e2;
  --font-body: "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", system-ui, sans-serif;
  --font-mono: "IBM Plex Mono", ui-monospace, "SFMono-Regular", Menlo, monospace;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    color-scheme: dark;
    --bg: #10161c; --surface: #18212a; --ink: #e8eef3; --ink-2: #9fb0bf; --line: #2b3945;
    --accent: #5cc3d1; --accent-soft: #17343a;
    --good: #5fd08f; --warn: #f0b45a; --crit: #ff8a80; --good-bg: #163524; --warn-bg: #3a2c10; --crit-bg: #3f1b18;
  }}
}}
:root[data-theme="dark"] {{
  color-scheme: dark;
  --bg: #10161c; --surface: #18212a; --ink: #e8eef3; --ink-2: #9fb0bf; --line: #2b3945;
  --accent: #5cc3d1; --accent-soft: #17343a;
  --good: #5fd08f; --warn: #f0b45a; --crit: #ff8a80; --good-bg: #163524; --warn-bg: #3a2c10; --crit-bg: #3f1b18;
}}
* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
@media (prefers-reduced-motion: reduce) {{ html {{ scroll-behavior: auto; }} }}
body {{ margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-body); font-size: 16px; line-height: 1.75; }}
.wrap {{ display: grid; grid-template-columns: 232px minmax(0, 1fr); gap: 40px; max-width: 1180px; margin: 0 auto; padding: 32px 24px 80px; }}
nav.toc {{ position: sticky; top: 24px; align-self: start; display: flex; flex-direction: column; gap: 2px; font-size: 14px; max-height: calc(100vh - 48px); overflow-y: auto; }}
nav.toc .brand {{ font-family: var(--font-mono); font-size: 12px; letter-spacing: .08em; color: var(--accent); margin-bottom: 10px; }}
nav.toc a {{ color: var(--ink-2); text-decoration: none; padding: 5px 10px; border-left: 2px solid var(--line); }}
nav.toc a:hover, nav.toc a:focus-visible {{ color: var(--ink); border-left-color: var(--accent); background: var(--accent-soft); outline: none; }}
main {{ min-width: 0; }}
header.top {{ border-bottom: 1px solid var(--line); padding-bottom: 20px; margin-bottom: 28px; }}
header.top .eyebrow {{ font-family: var(--font-mono); font-size: 13px; color: var(--accent); letter-spacing: .06em; }}
h1 {{ font-size: clamp(26px, 4vw, 38px); line-height: 1.25; margin: 6px 0 0; font-weight: 700; text-wrap: balance; }}
h2 {{ font-size: 24px; line-height: 1.35; margin: 56px 0 14px; padding-top: 18px; border-top: 1px solid var(--line); text-wrap: balance; }}
h3 {{ font-size: 18px; margin: 34px 0 8px; text-wrap: balance; }}
p, li {{ max-width: 46em; }}
a {{ color: var(--accent); }}
code {{ font-family: var(--font-mono); font-size: .88em; background: var(--accent-soft); padding: 1px 5px; border-radius: 4px; overflow-wrap: anywhere; }}
pre {{ background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 14px 16px; overflow-x: auto; }}
pre code {{ background: none; padding: 0; }}
blockquote {{ margin: 12px 0; padding: 4px 16px; border-left: 3px solid var(--warn); background: var(--warn-bg); border-radius: 0 6px 6px 0; }}
.tw {{ overflow-x: auto; margin: 14px 0 22px; border: 1px solid var(--line); border-radius: 8px; background: var(--surface); }}
table {{ border-collapse: collapse; width: 100%; font-size: 14.5px; font-variant-numeric: tabular-nums; }}
th, td {{ text-align: left; padding: 9px 12px; border-bottom: 1px solid var(--line); vertical-align: top; }}
th {{ font-weight: 700; color: var(--ink-2); font-size: 13px; white-space: nowrap; background: var(--bg); }}
tr:last-child td {{ border-bottom: none; }}
img {{ max-width: 100%; height: auto; border: 1px solid var(--line); border-radius: 8px; background: var(--surface); display: block; margin: 10px 0 26px; }}
.video video {{ width: 100%; border-radius: 10px; border: 1px solid var(--line); background: #000; display: block; }}
.video h2 {{ margin-top: 0; border-top: none; padding-top: 0; }}
.note {{ color: var(--ink-2); font-size: 14px; }}
.pill {{ display: inline-block; min-width: 2.2em; text-align: center; padding: 0 8px; border-radius: 999px; font-weight: 700; font-size: 13px; border: 1px solid currentColor; }}
.sev-h {{ color: var(--crit); background: var(--crit-bg); }}
.sev-m {{ color: var(--warn); background: var(--warn-bg); }}
.sev-l {{ color: var(--ink-2); background: var(--bg); }}
.ok {{ color: var(--good); font-weight: 700; }}
.ng {{ color: var(--crit); font-weight: 700; }}
@media (max-width: 860px) {{
  .wrap {{ grid-template-columns: minmax(0, 1fr); gap: 16px; padding: 20px 16px 60px; }}
  nav.toc {{ position: static; flex-direction: row; flex-wrap: wrap; max-height: none; }}
  nav.toc .brand {{ width: 100%; }}
  nav.toc a {{ border-left: none; border: 1px solid var(--line); border-radius: 999px; padding: 3px 10px; }}
}}
</style>
</head>
<body>
<div class="wrap">
<nav class="toc" aria-label="目錄"><div class="brand">WINDMINDOM · 測試報告</div>{'<a href="#demo">示範影片</a>' if video else ''}{toc_html}</nav>
<main>
<header class="top"><div class="eyebrow">2026-12-10 · WMOM-20261210-01</div><h1>{html.escape(title)}</h1></header>
{video_html}
{content}
</main>
</div>
</body>
</html>
"""
(out / "index.html").write_text(page)
files = [p for p in out.rglob("*") if p.is_file()]
print(f"index.html {len(page)/1024:.0f} KB; {len(files)} files, {sum(p.stat().st_size for p in files)/2**20:.1f} MB; toc {len(toc)}")
