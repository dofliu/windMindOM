// 操作示範：分章節錄影（每章一個 mp4）、每一步記錄字幕、截圖與檢查結果。
// node demo.js <baseUrl> <outDir> [--only=ch1,ch2] [--turbine=WT005]
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');
const { Recorder } = require('./rec');

const args = process.argv.slice(2);
const base = args[0] || 'http://127.0.0.1:8203';
const out = args[1] || 'demo_out';
const opt = Object.fromEntries(args.slice(2).map(a => a.replace(/^--/, '').split('=')));
const only = opt.only ? opt.only.split(',') : null;
const ADMIN = { user: 'admin', pass: process.env.DEMO_ADMIN_PW };
const ZOOM = 1.3333;
fs.mkdirSync(path.join(out, 'shots'), { recursive: true });

const steps = [];
let page, rec, errors = [], chapter = '', stepNo = 0;
const TID = opt.turbine || 'WT005';                 // 示範用的機組
const WTG = 'WTG-' + TID.slice(-2);

async function api(method, p, body) {
  return await page.evaluate(async ([method, p, body]) => {
    const tok = Object.keys(localStorage).map(k => localStorage.getItem(k)).find(v => v && v.startsWith('eyJ')) ||
      (() => { for (const k of Object.keys(localStorage)) { try { const o = JSON.parse(localStorage.getItem(k)); if (o && o.access_token) return o.access_token; if (o && o.token) return o.token; } catch (e) {} } return null; })();
    const r = await fetch(p, { method, headers: { 'Content-Type': 'application/json', ...(tok ? { Authorization: 'Bearer ' + tok } : {}) }, body: body ? JSON.stringify(body) : undefined });
    const t = await r.text(); try { return { status: r.status, body: JSON.parse(t) }; } catch (e) { return { status: r.status, body: t }; }
  }, [method, p, body]);
}

// 一個步驟：字幕 → 動作 → 檢查 → 截圖
async function step(title, sub, action, check) {
  stepNo += 1;
  const id = `${chapter}-${String(stepNo).padStart(2, '0')}`;
  const recd = { id, chapter, title, sub, status: 'pass', note: '' };
  await rec.cap(String(steps.length + 1 + Number(opt.offset || 0)), title, sub);
  await rec.hold(900);
  try {
    if (action) await action();
    if (check) { const r = await check(); if (r !== true) { recd.status = 'fail'; recd.note = String(r); } }
  } catch (e) { recd.status = 'fail'; recd.note = String(e).slice(0, 300); }
  await rec.hold(1100);
  recd.shot = `shots/${id}.png`;
  await page.screenshot({ path: path.join(out, recd.shot) });
  steps.push(recd);
  console.log(`${recd.status === 'pass' ? '✓' : '✗'} ${id} ${title}${recd.note ? ' — ' + recd.note : ''}`);
  fs.writeFileSync(path.join(out, 'steps.json'), JSON.stringify(steps, null, 1));
}

const btn = (name, exact = true) => page.getByRole('button', { name, exact });
const main = () => page.locator('main').first();
async function nav(name) { await rec.click(btn(name).first()); await rec.hold(1200); }
async function text(sel = 'body') { return (await page.locator(sel).first().innerText()).replace(/\n{2,}/g, '\n'); }
async function waitFor(fn, ms = 60000, every = 1000) { const t0 = Date.now(); while (Date.now() - t0 < ms) { const v = await fn().catch(() => null); if (v) return v; await page.waitForTimeout(every); } return null; }
async function selectLabel(label, option) { const l = page.getByLabel(label, { exact: true }).last(); await rec.moveTo(l); await l.selectOption(option); await rec.hold(500); }
async function turbine() { const r = await api('GET', '/api/turbines'); const ts = Array.isArray(r.body) ? r.body : r.body.turbines; return ts.find(t => t.turbineId === TID); }

const chapters = {};

chapters.login = async () => {
  await step('登入系統', '正式模式下必須先登入；帳號由管理員用 tools/manage_users.py 建立', async () => {
    await rec.type(page.getByLabel('帳號'), ADMIN.user);
    await rec.type(page.getByLabel('密碼'), ADMIN.pass, 35);
    await rec.click(btn('登入').last());
    await btn('風場總覽').first().waitFor({ timeout: 20000 });
  }, async () => (await btn('登出').count()) > 0 || '登入後找不到登出鈕');
};

chapters.overview = async () => {
  await nav('風場總覽');
  await step('風場總覽', '14 台 Z72 的即時功率、運轉台數、故障台數與平均風速，每秒更新', async () => { await rec.hold(2500); },
    async () => /風場功率/.test(await text()) && /WTG-14/.test(await text()) || '總覽缺少 KPI 或機組卡片');
  await step('風場功率趨勢', '切換 1H / 6H / 24H / 7D；長時間範圍讀的是 1 分鐘、10 分鐘彙整資料', async () => {
    for (const r of ['7D', '6H', '1H', '24H']) { await rec.click(page.getByText(r, { exact: true }).first()); await rec.hold(1600); }
  }, async () => !/資料收集中/.test(await text()) || '24H 趨勢沒有資料');
  await step('機組清單的三種檢視', '卡片、摘要、列表', async () => {
    await rec.click(page.getByText('列表', { exact: true }).first()); await rec.hold(1500); await rec.scrollBy(380); await rec.hold(900);
    await rec.click(page.getByText('卡片', { exact: true }).first()); await rec.hold(900); await rec.scrollBy(-600);
  });
};

chapters.turbine = async () => {
  await nav('風場總覽');
  await step('進入風機細節', `點選 ${WTG}：即時功率、風速、轉速、溫度與操作控制`, async () => {
    await rec.scrollBy(520);
    await rec.click(page.getByText(WTG, { exact: true }).first());
    await rec.hold(2500);
  }, async () => (new RegExp(WTG)).test(await text()) && /操作控制/.test(await text()) || '沒有進到風機細節');
  await step('即時趨勢圖', '預設組合：溫度監控、振動與轉速、葉片角度、變頻器…也可以自訂 SCADA 標籤', async () => {
    for (const p of ['溫度監控', '振動與轉速', '葉片角度', '功率與風速']) { await rec.click(btn(p).first()); await rec.hold(1700); }
  });
  await step('子系統健康與明細', '發電機、旋角系統、變頻器、轉向系統…每個子系統的即時讀值', async () => {
    await rec.scrollBy(520);
    for (const p of ['發電機', '變頻器', '轉向系統']) { const b = btn(p); if (await b.count()) { await rec.click(b.last()); await rec.hold(1300); } }
    await rec.scrollBy(-900);
  });
};

async function run() {
  const browser = await chromium.launch({ args: ['--force-device-scale-factor=1.3333'] });
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 810 }, deviceScaleFactor: 1.3333, locale: 'zh-TW', timezoneId: 'Asia/Taipei', acceptDownloads: true });
  page = await ctx.newPage();
  page.on('pageerror', e => errors.push({ chapter, text: 'pageerror: ' + String(e).slice(0, 300) }));
  page.on('response', r => { if (r.status() >= 400 && r.url().includes('/api/')) errors.push({ chapter, text: `HTTP ${r.status()} ${r.request().method()} ${r.url().replace(base, '')}` }); });
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  const list = Object.keys(chapters);
  const segs = [];
  for (const name of list) {
    chapter = name; stepNo = 0;
    const record = !only || only.includes(name);
    rec = new Recorder(page, path.join(out, 'frames_' + name));
    if (record) await rec.start(); else { rec.cap = async () => {}; rec.hold = async ms => page.waitForTimeout(Math.min(ms, 300)); }
    if (!record && name !== 'login') continue;
    try { await chapters[name](); } catch (e) { console.log('CHAPTER FAILED', name, String(e).slice(0, 400)); steps.push({ id: name + '-XX', chapter: name, title: '章節中斷', status: 'fail', note: String(e).slice(0, 300) }); }
    if (record) { await rec.cap(null); const r = await rec.stop(path.join(out, `seg_${name}.mp4`)); segs.push({ name, ...r }); console.log(`  segment ${name}: ${r.seconds.toFixed(1)} s, ${r.frames} frames`); fs.rmSync(path.join(out, 'frames_' + name), { recursive: true, force: true }); }
  }
  fs.writeFileSync(path.join(out, 'steps.json'), JSON.stringify(steps, null, 1));
  fs.writeFileSync(path.join(out, 'errors.json'), JSON.stringify(errors, null, 1));
  fs.writeFileSync(path.join(out, 'segments.json'), JSON.stringify(segs, null, 1));
  await browser.close();
}
module.exports = { chapters, step, nav, btn, text, waitFor, selectLabel, api, turbine, run, ctx: () => ({ page, rec, TID, WTG, out, base }) };
if (require.main === module) run();
