// 長跑的三張圖（PNG）：風場時鐘的進度、伺服器記憶體、磁碟用量。node plots.js <outDir>
const fs = require('fs'); const path = require('path'); const { chromium } = require('playwright');
const out = process.argv[2] || 'plots'; fs.mkdirSync(out, { recursive: true });
const st = JSON.parse(fs.readFileSync('state.json', 'utf8')); const t0 = Date.parse(st.t0);
const mon = fs.readFileSync('monitor.jsonl', 'utf8').trim().split('\n').map(l => JSON.parse(l)).filter(m => m.clock);
const phases = fs.readFileSync('phases.log', 'utf8');
for (const m of mon) m.h = (Date.parse(m.clock) - t0) / 3.6e6;
const real0 = mon[0].t; for (const m of mon) m.rh = (m.t - real0) / 3600;
// 每一段的結束＝一次停機
const stops = []; for (let i = 1; i < mon.length; i++) if (mon[i].segment !== mon[i - 1].segment) {
  const seg = mon[i - 1].segment; const mm = phases.match(new RegExp(`segment ${seg} stopped with (SIG\\w+)`));
  stops.push({ h: mon[i - 1].h, rh: mon[i - 1].rh, rh2: mon[i].rh, label: mm ? mm[1] : '容器重啟' });
}
const C = { s1: '#257de0', s2: '#f47230', text: '#191919', sub: '#666666', grid: '#e6e6e6', axis: '#bdbdbd', surface: '#ffffff' };
const W = 900, H = 330, M = { l: 64, r: 150, t: 64, b: 46 };
const nice = (max) => { const p = Math.pow(10, Math.floor(Math.log10(max))); const f = max / p; const step = f <= 2 ? 0.5 * p : f <= 5 ? p : 2 * p; const ticks = []; for (let v = 0; v <= max * 1.0001; v += step) ticks.push(+v.toFixed(6)); if (ticks[ticks.length - 1] < max) ticks.push(ticks[ticks.length - 1] + step); return ticks; };
function chart({ title, sub, xKey, xLabel, xMax, series, yUnit, stopKey, note }) {
  const yMaxData = Math.max(...series.flatMap(s => mon.map(m => m[s.key] || 0)));
  const yt = nice(yMaxData); const yMax = yt[yt.length - 1];
  const xt = nice(xMax); const xM = Math.max(xMax, 0.0001);
  const X = v => M.l + (v / xM) * (W - M.l - M.r), Y = v => H - M.b - (v / yMax) * (H - M.t - M.b);
  let g = '';
  for (const v of yt) g += `<line x1="${M.l}" x2="${W - M.r}" y1="${Y(v)}" y2="${Y(v)}" stroke="${C.grid}" stroke-width="1"/><text x="${M.l - 8}" y="${Y(v) + 4}" text-anchor="end" class="tick">${v.toLocaleString()}</text>`;
  for (const v of xt) if (v <= xM) g += `<text x="${X(v)}" y="${H - M.b + 18}" text-anchor="middle" class="tick">${v}</text>`;
  g += `<line x1="${M.l}" x2="${W - M.r}" y1="${Y(0)}" y2="${Y(0)}" stroke="${C.axis}" stroke-width="1"/>`;
  g += `<text x="${(M.l + W - M.r) / 2}" y="${H - 8}" text-anchor="middle" class="axis">${xLabel}</text><text x="${M.l}" y="${M.t - 10}" class="axis">${yUnit}</text>`;
  // 停機標記（灰色虛線＋文字；不用顏色區分）
  stops.forEach((s, i) => { const x = X(s[stopKey]); g += `<line x1="${x}" x2="${x}" y1="${M.t}" y2="${Y(0)}" stroke="${C.sub}" stroke-width="1" stroke-dasharray="3 4"/><text x="${x + 3}" y="${M.t + 11 + (i % 3) * 12}" class="stop">${s.label}</text>`; });
  series.forEach((s, si) => {
    let d = '', prevSeg = null;
    for (const m of mon) { if (m[s.key] == null) continue; d += `${prevSeg === m.segment ? 'L' : 'M'}${X(m[xKey]).toFixed(1)},${Y(m[s.key]).toFixed(1)}`; prevSeg = m.segment; }
    g += `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="2" stroke-linejoin="round"/>`;
    const last = [...mon].reverse().find(m => m[s.key] != null);
    g += `<circle cx="${X(last[xKey])}" cy="${Y(last[s.key])}" r="4" fill="${s.color}" stroke="${C.surface}" stroke-width="2"/><text x="${X(last[xKey]) + 9}" y="${Y(last[s.key]) + 4 + (s.dy || 0)}" class="lab">${s.name} ${Math.round(last[s.key]).toLocaleString()}</text>`;
  });
  const legend = series.length > 1 ? `<g>${series.map((s, i) => `<rect x="${M.l + i * 150}" y="${M.t - 30}" width="14" height="3" y1="0" fill="${s.color}" rx="1.5"/><text x="${M.l + 20 + i * 150}" y="${M.t - 24}" class="tick">${s.name}</text>`).join('')}</g>` : '';
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><rect width="${W}" height="${H}" fill="${C.surface}"/>
    <text x="${M.l}" y="22" class="title">${title}</text><text x="${M.l + 0}" y="${series.length > 1 ? 22 : 40}" ${series.length > 1 ? `text-anchor="end" x="${W - 12}"` : ''} class="subt">${sub || ''}</text>${legend}${g}
    ${note ? `<text x="${W - 12}" y="${H - 8}" text-anchor="end" class="subt">${note}</text>` : ''}</svg>`;
}
const hMax = Math.max(...mon.map(m => m.h)), rhMax = Math.max(...mon.map(m => m.rh));
for (const m of mon) { m.total_mb = null; }
const charts = {
  clock: chart({ title: '風場時鐘的進度', sub: '模擬小時（從回填起點算）對實際經過的時間；虛線＝停機', xKey: 'rh', xLabel: '實際經過的時間（小時）', xMax: rhMax, yUnit: '模擬小時', stopKey: 'rh', series: [{ key: 'h', name: '', color: C.s1 }] }),
  rss: chart({ title: '伺服器記憶體（RSS）', sub: '每 30 秒取樣；每次重啟後從頭算', xKey: 'h', xLabel: '模擬小時', xMax: hMax, yUnit: 'MB', stopKey: 'h', series: [{ key: 'rss_mb', name: '', color: C.s1 }] }),
  disk: chart({ title: '磁碟用量：風場資料庫與每日歸檔', sub: '', xKey: 'h', xLabel: '模擬小時', xMax: hMax, yUnit: 'MB', stopKey: 'h', series: [{ key: 'db_mb', name: 'SQLite', color: C.s1 }, { key: 'archive_mb', name: 'Parquet 歸檔', color: C.s2 }], note: `WAL 最大 ${Math.max(...mon.map(m => m.wal_mb || 0)).toFixed(1)} MB` }),
};
const css = `<style>body{margin:0;background:#fff}svg{display:block;font-family:"Noto Sans TC","WenQuanYi Zen Hei",system-ui,sans-serif}.title{font-size:17px;font-weight:700;fill:${C.text}}.subt{font-size:12px;fill:${C.sub}}.tick{font-size:11.5px;fill:${C.sub}}.axis{font-size:12px;fill:${C.sub}}.lab{font-size:12px;fill:${C.text};font-weight:600}.stop{font-size:10.5px;fill:${C.sub}}</style>`;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 2 });
  for (const [k, svg] of Object.entries(charts)) { await p.setContent(`<!doctype html><meta charset="utf-8">${css}${svg}`); await p.screenshot({ path: path.join(out, `lr_${k}.png`) }); fs.writeFileSync(path.join(out, `lr_${k}.svg`), svg.replace('<svg ', `<svg `).replace('</svg>', `${css}</svg>`)); }
  await b.close(); console.log('stops', JSON.stringify(stops.map(s => [s.label, +s.h.toFixed(1)])), 'points', mon.length);
})();
