// 共用：登入、切頁、文字傾印
const { chromium } = require('playwright');
const ADMIN = { user: 'admin', pass: process.env.DEMO_ADMIN_PW };
async function open(base, opts = {}) {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 810 }, locale: 'zh-TW', timezoneId: 'Asia/Taipei', acceptDownloads: true, ...opts });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push('pageerror: ' + String(e).slice(0, 300)));
  page.on('response', r => { if (r.status() >= 400 && r.url().includes('/api/')) errors.push(`HTTP ${r.status()} ${r.request().method()} ${r.url().replace(base, '')}`); });
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  return { browser, ctx, page, errors };
}
async function login(page, who = ADMIN) {
  await page.getByLabel('帳號').fill(who.user);
  await page.getByLabel('密碼').fill(who.pass);
  await page.getByRole('button', { name: '登入' }).last().click();
  await page.getByRole('button', { name: '風場總覽', exact: true }).first().waitFor({ timeout: 15000 });
}
async function nav(page, name) {
  await page.getByRole('button', { name, exact: true }).first().click();
  await page.waitForTimeout(1500);
}
async function dump(page, sel = 'main') {
  const loc = (await page.locator(sel).count()) ? page.locator(sel).first() : page.locator('body');
  return (await loc.innerText()).replace(/\n{2,}/g, '\n');
}
async function buttons(page) {
  return await page.evaluate(() => [...document.querySelectorAll('button, [role=button], select, input, textarea, a')].filter(e => e.offsetParent !== null).map(e => `${e.tagName.toLowerCase()}${e.type ? '[' + e.type + ']' : ''} | ${(e.getAttribute('aria-label') || '')} | ${(e.innerText || e.value || e.placeholder || '').slice(0, 40).replace(/\n/g, ' ')}`));
}
module.exports = { open, login, nav, dump, buttons, ADMIN };
