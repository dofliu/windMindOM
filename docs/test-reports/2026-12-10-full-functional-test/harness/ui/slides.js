// 片頭 / 對外 API / 長跑摘要 / 片尾：HTML → PNG（1920×1080）
// node slides.js <outDir> <data.json>
const fs = require('fs'); const path = require('path');
const { chromium } = require('playwright');
const out = process.argv[2]; const data = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const base = `<style>
*{box-sizing:border-box}html,body{margin:0;width:1920px;height:1080px}
body{font-family:"Noto Sans TC","WenQuanYi Zen Hei",system-ui,sans-serif;background:#f3f0e8;color:#1e2b24;display:flex;flex-direction:column;justify-content:center;padding:0 150px}
.k{font-size:30px;letter-spacing:6px;color:#3f6b53;font-weight:700;margin-bottom:26px}
h1{font-size:104px;line-height:1.15;margin:0 0 30px;font-weight:800;letter-spacing:2px}
h2{font-size:64px;line-height:1.2;margin:0 0 34px;font-weight:800}
p{font-size:36px;line-height:1.6;margin:0 0 14px;color:#4a5a50}
.bar{width:150px;height:10px;background:#d9b65a;border-radius:5px;margin:26px 0 40px}
.foot{position:absolute;left:150px;bottom:70px;font-size:26px;color:#7b877f}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:26px;margin-top:10px}
.card{background:#fff;border:1px solid #ddd6c6;border-radius:22px;padding:30px 32px}
.card .v{font-size:60px;font-weight:800;color:#3f6b53;line-height:1.1}
.card .l{font-size:25px;color:#5b6a60;margin-top:10px;line-height:1.4}
ul{font-size:32px;line-height:1.7;color:#35443a;margin:26px 0 0;padding-left:38px}
.term{background:#18261f;color:#e6efe8;border-radius:20px;padding:34px 40px;font:24px/1.55 "DejaVu Sans Mono","WenQuanYi Zen Hei Mono",monospace;white-space:pre-wrap;word-break:break-all;margin-top:8px}
.term .c{color:#d9b65a}.term .d{color:#8fa698}
</style>`;
const pages = {
  title: () => `${base}<div class="k">WINDMINDOM · 仿真運維風場</div><h1>操作示範</h1><div class="bar"></div>
    <p>監控 · 故障與保護 · 工單與出發前準備卡 · 簽核 · 營運收支 · 報表 · 情境題庫 · 對外 API</p>
    <p>14 台 Bachmann Z72（2 MW）· 正式部署設定（強制登入、自動續跑）</p><div class="foot">${esc(data.date)} · 完整功能測試的操作紀錄</div>`,
  api: () => `${base}<div class="k">對外唯讀 API · /api/ext/v1</div><h2>外部的 RAG 運維助理用 API 金鑰讀同一份資料</h2>
    <div class="term">${data.api.map(a => `<span class="c">$ curl -H "X-API-Key: wmk_…" ${esc(a.cmd)}</span>\n<span class="d">${esc(a.out)}</span>`).join('\n\n')}</div>
    <p style="margin-top:26px;font-size:30px">只給看得到的資料：讀值、可觀測事件、工單、準備卡——不帶故障原因或注入資訊。</p>`,
  longrun: () => `${base}<div class="k">長時間運轉測試</div><h2>${esc(data.longrun.headline)}</h2>
    <div class="grid">${data.longrun.cards.map(c => `<div class="card"><div class="v">${esc(c.v)}</div><div class="l">${esc(c.l)}</div></div>`).join('')}</div>
    <ul>${data.longrun.points.map(p => `<li>${esc(p)}</li>`).join('')}</ul>`,
  end: () => `${base}<div class="k">WINDMINDOM</div><h1>示範結束</h1><div class="bar"></div>
    <p>完整的測試結果、操作步驟與發現的問題見測試報告。</p><p>${esc(data.report)}</p><div class="foot">${esc(data.date)}</div>`,
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const [name, html] of Object.entries(pages)) { await page.setContent(`<!doctype html><meta charset="utf-8">${html()}`); await page.screenshot({ path: path.join(out, `slide_${name}.png`) }); }
  await browser.close();
})();
