/**
 * 用真的瀏覽器檢查 3D 入口（WMOM-20261229-01）。匯入新版的 3D 頁之後、或改了連接程式之後跑一次，約一分鐘。
 *
 * 伺服器要先開著、提供建置好的前端（`WMOM_FRONTEND_DIST`），啟用中的風場就是 3D 頁的場址、而且正在即時模擬。
 * 只看不改：不注入故障、不動工單、不改設定。外網全部擋掉，等於拔掉網路線。
 *
 * 檢查：打得開、沒有程式錯誤；每台機組的轉速、葉片角、機艙方向、狀態和後端給的一樣；三種模式切過去再切回來；
 * 3D 頁少了連接程式要用的名字時畫面會說明。
 *
 * 需要 Playwright 與它的 Chromium（`npm i -D playwright && npx playwright install chromium`，裝在別的資料夾也可以，
 * 用 NODE_PATH 指過去）。有強制登入時用環境變數給帳號，不要寫在命令列：
 *
 *   FARM3D_USER=... FARM3D_PASSWORD=... node tools/check_farm3d.cjs http://127.0.0.1:8100 [放截圖的資料夾]
 */

const fs = require('fs');
const path = require('path');

const BASE = (process.argv[2] || 'http://127.0.0.1:8100').replace(/\/$/, '');
const SHOTS = process.argv[3] || null;
const USER = process.env.FARM3D_USER || '';
const PASSWORD = process.env.FARM3D_PASSWORD || '';
const WAIT_MS = 90_000;

// 後端的狀態 → 3D 頁裡的狀態碼（frontend/components/farm3d/farm3dDriver.ts 的 PAGE_STATE / PAGE_CODE）
const PAGE_CODE = { run: 0, alarm: 1, trip: 2, grid: 3, operator: 3, service: 4, storm: 5, wait: 0 };

let failed = 0;
const check = (ok, what, detail = '') => {
  if (!ok) failed += 1;
  console.log(`${ok ? '通過' : '沒過'}  ${what}${ok || !detail ? '' : `：${detail}`}`);
};
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

/** 3D 頁現在顯示的每台機組（從內嵌框裡讀）。 */
const readPage = () => {
  const rp = document.querySelector('iframe').contentWindow.__rp;
  if (!rp || !rp.on || !rp.D || !rp.D.LV) return null;
  const hour = Math.floor(rp.S.h);
  return rp.D.LV.map((t, i) => ({ ...t, code: rp.D.ST[i * rp.D.H + hour] }));
};

/** 兩邊是不是同一個樣子（同一筆資料，取整或四捨五入以內）。 */
function differences(shown, scene) {
  const out = [];
  scene.turbines.forEach((t, i) => {
    const page = shown[i];
    if (!page) return out.push(`${t.turbine_id} 沒有畫出來`);
    if (page.code !== PAGE_CODE[t.state]) out.push(`${t.turbine_id} 狀態 ${t.state} 畫成 ${page.code}`);
    for (const [mine, theirs] of [['rpm', 'rotor_rpm'], ['pitch', 'pitch_deg'], ['head', 'heading_deg']]) {
      if (t[theirs] !== null && Math.abs(page[mine] - t[theirs]) > 0.01) {
        out.push(`${t.turbine_id} ${theirs} ${t[theirs]} 畫成 ${page[mine]}`);
      }
    }
  });
  return out;
}

async function openApp(context) {
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', err => errors.push(err.message));
  const scenes = [];
  page.on('response', async response => {
    if (!response.url().includes('/api/farm3d/live') || !response.ok()) return;
    scenes.push(await response.json().catch(() => null));
  });
  await page.goto(BASE);
  if (USER) {
    const password = page.locator('input[type=password]');
    await password.waitFor({ timeout: 15_000 });
    await page.locator('form input').first().fill(USER);
    await password.fill(PASSWORD);
    await password.press('Enter');
  }
  return { page, errors, scenes };
}

const mode = (page, zh, en) => page.getByRole('button', { name: new RegExp(`^(${zh}|${en})$`) }).first();
const frameReady = (page, test) => page.waitForFunction(test, null, { timeout: WAIT_MS });
const isLive = () => {
  const rp = document.querySelector('iframe')?.contentWindow?.__rp;
  return Boolean(rp && rp.on && rp.D && rp.D.LV && rp.D.LV.length > 0);
};

async function main() {
  const { chromium } = require('playwright');
  const browser = await chromium.launch({
    args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  });
  const host = new URL(BASE).host;
  const newContext = async () => {
    const context = await browser.newContext({ viewport: { width: 1280, height: 760 }, deviceScaleFactor: 1, locale: 'zh-TW' });
    await context.route(/^https?:/, route => (new URL(route.request().url()).host === host ? route.continue() : route.abort()));
    return context;
  };
  const shot = async (page, name) => {
    if (!SHOTS) return;
    fs.mkdirSync(SHOTS, { recursive: true });
    await page.screenshot({ path: path.join(SHOTS, `${name}.png`) });
  };

  try {
    const { page, errors, scenes } = await openApp(await newContext());
    await frameReady(page, isLive);
    check(true, '外網擋掉時打得開，而且接上即時的風場');

    // 同一筆資料兩邊比：畫面每 2 秒換一次，讀到的頁面要和最近兩筆的其中一筆一樣
    let best = null; // 差異最少的一次；一直沒有資料時是 null
    for (let i = 0; i < 10 && best?.length !== 0; i += 1) {
      await sleep(700);
      const shown = await page.evaluate(readPage);
      for (const scene of scenes.slice(-2)) {
        if (!shown || !scene?.live) continue;
        const now = differences(shown, scene);
        if (best === null || now.length < best.length) best = now;
      }
    }
    check(best?.length === 0, '每台機組的轉速、葉片角、機艙方向、狀態和後端一樣', best ? best.slice(0, 3).join('；') : '沒有收到即時資料');
    await shot(page, '1_operations');

    await mode(page, '研究', 'Research').click();
    await frameReady(page, () => document.querySelector('iframe').contentWindow.__rp.WK.on);
    check(true, '研究模式打開尾流');
    await sleep(1500);
    await shot(page, '2_research');

    await mode(page, '開發', 'Development').click();
    await frameReady(page, () => {
      const win = document.querySelector('iframe').contentWindow;
      return !win.__rp.on && !win.document.getElementById('overlay').hidden;
    });
    check(true, '開發模式打開建造流程的選單');
    await shot(page, '3_development');

    await mode(page, '運維', 'Operations').click();
    await frameReady(page, isLive);
    check(true, '切回運維又接上即時的風場');
    check(errors.length === 0, '沒有程式錯誤', errors.slice(0, 3).join('；'));
    await page.close();

    // 3D 頁改版、少了連接程式要用的名字：畫面要說明，不能默默停著
    const context = await newContext();
    await context.addInitScript(() => {
      if (!window.location.pathname.startsWith('/farm3d/')) return;
      const timer = window.setInterval(() => {
        if (window.__owf) {
          delete window.__owf.flyCam;
          window.clearInterval(timer);
        }
      }, 1);
    });
    const broken = await openApp(context);
    const text = await broken.page.getByRole('alert').first().innerText({ timeout: WAIT_MS });
    check(/重新匯入|Import the page again/.test(text), '3D 頁少了要用的名字時畫面會說明', text.slice(0, 120));
  } finally {
    await browser.close();
  }
}

main()
  .catch(err => {
    failed += 1;
    console.error(`沒過  ${err.message.split('\n')[0]}`);
  })
  .finally(() => {
    console.log(failed ? `有 ${failed} 項沒過` : '全部通過');
    process.exitCode = failed ? 1 : 0;
  });
