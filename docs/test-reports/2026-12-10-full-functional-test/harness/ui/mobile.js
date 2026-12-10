// 手機尺寸的一章：現場工程師用手機查警報。node mobile.js <baseUrl> <outDir> <user> <pass> <alarmCode> <WTG>
const fs = require('fs'); const path = require('path'); const { chromium } = require('playwright'); const { Recorder } = require('./rec.js');
const [base, out, user, pass, code, wtg] = process.argv.slice(2);
const VW = 412, VH = 892, PH = 984, PW = Math.round(VW * PH / VH / 2) * 2, PX = 300, PY = 48;
(async () => {
  fs.mkdirSync(path.join(out, 'shots'), { recursive: true });
  // 背景：左邊手機外框、右邊說明
  const b0 = await chromium.launch(); const bg = await b0.newPage({ viewport: { width: 1920, height: 1080 } });
  await bg.setContent(`<!doctype html><meta charset="utf-8"><style>html,body{margin:0;width:1920px;height:1080px;background:#f3f0e8;font-family:"Noto Sans TC","WenQuanYi Zen Hei",sans-serif;color:#1e2b24}
    .ph{position:absolute;left:${PX - 14}px;top:${PY - 14}px;width:${PW + 28}px;height:${PH + 28}px;border-radius:38px;background:#18261f;box-shadow:0 18px 50px rgba(0,0,0,.25)}
    .tx{position:absolute;left:${PX + PW + 130}px;top:250px;width:900px}.k{font-size:28px;letter-spacing:5px;color:#3f6b53;font-weight:700}
    h1{font-size:68px;line-height:1.2;margin:22px 0 26px;font-weight:800}.bar{width:130px;height:9px;background:#d9b65a;border-radius:5px;margin-bottom:34px}
    li{font-size:33px;line-height:1.75;color:#35443a}ul{margin:0;padding-left:36px}</style>
    <div class="ph"></div><div class="tx"><div class="k">現場工程師 · 手機</div><h1>在機艙裡用手機<br>查警報的處置</h1><div class="bar"></div>
    <ul><li>同一個網址，畫面依螢幕大小調整</li><li>用自己的帳號登入（員工角色）</li><li>輸入事件碼 ${code} 與機組代號</li><li>查到手冊的原因、處置與頁碼</li></ul></div>`);
  await bg.screenshot({ path: path.join(out, 'mobile_bg.png') }); await b0.close();
  const browser = await chromium.launch({ args: ['--force-device-scale-factor=2'] });
  const ctx = await browser.newContext({ viewport: { width: VW, height: VH }, deviceScaleFactor: 2, isMobile: true, locale: 'zh-TW', timezoneId: 'Asia/Taipei' });
  const page = await ctx.newPage(); const errors = [];
  page.on('response', r => { if (r.status() >= 400 && r.url().includes('/api/')) errors.push(`HTTP ${r.status()} ${r.request().method()} ${r.url().replace(base, '')}`); });
  await page.goto(base + '/', { waitUntil: 'networkidle' });
  const rec = new Recorder(page, path.join(out, 'frames_mobile')); rec.mouse = { x: 200, y: 500 };
  await rec.start(); await rec.overlay(); await rec.hold(1200);
  const step = { id: 'mobile-01', chapter: 'mobile', title: '手機：現場工程師查警報', sub: `員工帳號在手機尺寸的畫面登入，從選單進「現場查詢」，用事件碼 ${code} 查手冊的原因與處置`, status: 'pass', note: '' };
  try {
    await rec.type(page.getByLabel('帳號'), user); await rec.type(page.getByLabel('密碼'), pass);
    await rec.click(page.getByRole('button', { name: '登入' }).last()); await rec.hold(2500); await rec.overlay();
    await rec.click(page.getByText('☰', { exact: true }).first()); await rec.hold(1000);
    await rec.click(page.getByRole('button', { name: '現場查詢', exact: true }).first()); await rec.hold(1500);
    await rec.click(page.getByRole('button', { name: '警報檢索', exact: true })); await rec.hold(700);
    await rec.type(page.getByLabel('告警碼', { exact: true }), code);
    await rec.type(page.getByLabel('機組代號', { exact: true }), wtg);
    await rec.click(page.getByRole('button', { name: '檢索處置', exact: true })); await rec.hold(3000);
    await rec.scrollBy(380); await rec.hold(3200);
    const body = await page.locator('main').first().innerText();
    if (!new RegExp(code).test(body)) { step.status = 'fail'; step.note = '警報檢索沒有結果'; }
    const ov = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    if (ov > 2) { step.status = 'fail'; step.note += ` 畫面水平溢出 ${ov}px`; }
  } catch (e) { step.status = 'fail'; step.note = String(e).slice(0, 300); }
  step.shot = 'shots/mobile-01.png'; await page.screenshot({ path: path.join(out, step.shot) });
  const r = await rec.stop(path.join(out, 'seg_mobile.mp4'), { extraInputs: ['-loop', '1', '-i', path.join(out, 'mobile_bg.png')],
    filterComplex: `[0:v]fps=30,scale=${PW}:${PH}:flags=lanczos[p];[1:v]fps=30[b];[b][p]overlay=${PX}:${PY}:shortest=1,format=yuv420p[v]` });
  fs.rmSync(path.join(out, 'frames_mobile'), { recursive: true, force: true });
  fs.writeFileSync(path.join(out, 'steps_mobile.json'), JSON.stringify([step], null, 1)); fs.writeFileSync(path.join(out, 'errors_mobile.json'), JSON.stringify(errors, null, 1));
  console.log(`${step.status === 'pass' ? '✓' : '✗'} ${step.id} ${step.title} ${step.note}`); console.log(`  segment mobile: ${r.seconds.toFixed(1)} s, ${r.frames} frames; api errors ${errors.length}`);
  await browser.close();
})().catch(e => { console.error(String(e).slice(0, 600)); process.exit(1); });
