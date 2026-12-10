// 逐頁截圖：登入 → 13 個頁面。node tour.js <baseUrl> <outDir>
const { chromium } = require('playwright');
const base = process.argv[2] || 'http://127.0.0.1:8203';
const out = process.argv[3] || 'shots';
const VIEWS = ['風場總覽','風機細節','維護中心','工單管理','成本模型','報表','營運','歷史資料','情境模擬','現場查詢','故障模擬','情境導覽','設定'];
(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'zh-TW', timezoneId: 'Asia/Taipei' });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (m.type() === 'error') errors.push({ view: page._view, text: m.text().slice(0, 300) }); });
  page.on('pageerror', e => errors.push({ view: page._view, text: 'pageerror: ' + String(e).slice(0, 300) }));
  page.on('response', r => { if (r.status() >= 400 && r.url().includes('/api/')) errors.push({ view: page._view, text: `HTTP ${r.status()} ${r.request().method()} ${r.url().replace(base, '')}` }); });
  page._view = 'login';
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  await page.screenshot({ path: `${out}/00_first.png` });
  const user = page.getByLabel('帳號');
  if (await user.count()) {
    await user.fill('admin');
    await page.getByLabel('密碼').fill(process.env.DEMO_ADMIN_PW);
    await page.screenshot({ path: `${out}/01_login.png` });
    await page.getByRole('button', { name: '登入' }).last().click();
    await page.waitForTimeout(3000);
  }
  let i = 2;
  for (const v of VIEWS) {
    page._view = v;
    const nav = page.getByRole('button', { name: v, exact: true });
    const n = await nav.count();
    if (!n) { errors.push({ view: v, text: 'nav item not found' }); continue; }
    await nav.first().click();
    await page.waitForTimeout(3500);
    await page.screenshot({ path: `${out}/${String(i).padStart(2, '0')}_${v}.png`, fullPage: true });
    i++;
  }
  console.log(JSON.stringify(errors, null, 1));
  await browser.close();
})();
