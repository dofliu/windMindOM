// 示範的其餘章節（接在 demo.js 的 login / overview / turbine 之後）
const D = require('./demo');
const { chapters, step, nav, btn, text, waitFor, selectLabel, api, turbine } = D;
const X = () => D.ctx();
const FAULT = { id: 'yaw_brake_pressure_sensor_fault', zh: '偏航煞車壓力感測器斷線', code: '229' };
let woKey = null;

chapters.fault = async () => {
  const { page, rec, TID, WTG } = X();
  await nav('故障模擬');
  await step('故障模擬：注入一個故障', `在 ${TID} 注入「${FAULT.zh}」——測試與教學用的後門，實際運轉由故障產生器依機率產生`, async () => {
    await selectLabel('故障場景', FAULT.id);
    await selectLabel('風機', TID);
    const rate = page.getByLabel('速率', { exact: true });
    await rec.click(rate); await rate.fill('0.05'); await rec.hold(500);
    await rec.click(btn('注入故障'));
    await rec.hold(2500);
  }, async () => { const r = await api('GET', '/api/faults/active'); return (r.body || []).some(f => f.turbine_id === TID && f.scenario_id === FAULT.id) || '注入後 /api/faults/active 沒有這個故障'; });
  await nav('風場總覽');
  await step('PLC 保護動作：機組跳機', `量測回路斷線 → PLC 送出手冊上的真實事件碼 T1 ${FAULT.code} → ${WTG} 停機，風場總覽的「故障中」多一台`, async () => {
    await waitFor(async () => { const t = await turbine(); return t && t.status === 'FAULT'; }, 180000, 1500);
    await rec.hold(2500);
    await rec.scrollBy(520); await rec.hold(1800); await rec.scrollBy(-520);
  }, async () => { const t = await turbine(); return (t && t.status === 'FAULT') || `機組狀態是 ${t && t.status}，沒有跳機`; });
};

chapters.workorder = async () => {
  const { page, rec, TID } = X();
  await nav('工單管理');
  await step('跳機自動開工單', '運維閉環：一次停機一張故障維修工單，工單上只寫看得到的事件碼與訊號值', async () => {
    const found = await waitFor(async () => {
      await btn('重新整理列表').click().catch(() => {});
      const r = await api('GET', '/api/workflow/work-orders?farm_id=' + D.farmId + '&limit=200');
      const w = (r.body.items || []).filter(w => w.turbine_id === TID && w.status === 'draft').sort((a, b) => (a.created_at < b.created_at ? 1 : -1))[0];
      return w ? w.business_key : null;
    }, 90000, 2000);
    woKey = found; D.woKey = found;
    await rec.hold(1500);
  }, async () => !!woKey || '跳機後 90 秒內沒有自動開出工單');
  await step('出發前準備卡', '工單建立當下自動產生：本次事件、近 7 天事件、相關訊號和同場比較、手冊原因與處置——只整理可觀測資料，不判定根因', async () => {
    const search = page.getByPlaceholder(/WO-/).first();
    if (await search.count()) { await rec.click(search); await search.fill(woKey); await rec.hold(1200); }
    await rec.click(btn(`開啟工單 ${woKey}`).first());
    await page.getByRole('dialog').first().waitFor();
    await waitFor(async () => /出發前準備卡/.test(await page.getByRole('dialog').first().innerText()) && /相關訊號/.test(await page.getByRole('dialog').first().innerText()), 60000, 1500);
    await rec.hold(2200);
    await rec.moveTo(page.getByText('出發前準備卡').first());
    await rec.scrollBy(330); await rec.hold(2600); await rec.scrollBy(330); await rec.hold(2600); await rec.scrollBy(400); await rec.hold(1800);
  }, async () => { const t = await page.getByRole('dialog').first().innerText(); return (/相關訊號/.test(t) && /手冊/.test(t) && new RegExp(FAULT.code).test(t)) || '工單詳情沒有完整的準備卡'; });
  await step('派工', '指派技師；工單狀態：草稿 → 已派工', async () => {
    await rec.click(btn('派工').last()); await rec.hold(1200);
    await rec.click(btn('確認派工')); await rec.hold(1800);
  }, async () => (await btn('開始作業').count()) > 0 || '派工後沒有出現「開始作業」');
  await step('開始作業：機組進維修模式', '開工後機組由運維閉環鎖在停機狀態，施工中不會自動重啟', async () => {
    await rec.click(btn('開始作業').last()); await rec.hold(1200);
    await rec.click(btn('開始作業').first()); await rec.hold(2200);
  }, async () => (await btn('完工').count()) > 0 || '開工後沒有出現「完工」');
  await step('完工：填工時與工作摘要', '完工這一刻故障才真的被修好（操作員按復位不等於修好）', async () => {
    await rec.click(btn('完工').last()); await rec.hold(1000);
    const h = page.getByLabel('實際工時', { exact: true }); await rec.click(h); await h.fill('2.5'); await rec.hold(400);
    await rec.type(page.getByLabel('工作摘要', { exact: true }), '重新接好偏航煞車壓力感測器的接線，量測值恢復正常。', 28);
    await rec.click(btn('完成')); await rec.hold(2500);
  }, async () => { const r = await api('GET', '/api/faults/active'); return !(r.body || []).some(f => f.turbine_id === TID) || '完工後故障還在'; });
  await step('完工摘要、等待簽核', '工單狀態：進行中 → 待簽核；人工與料件成本同時寫進成本帳本', async () => {
    await rec.scrollBy(900); await rec.hold(2200);
    await rec.click(btn('關閉').last()); await rec.hold(800);
  });
};

async function relogin(user, pass) {
  const { page, rec } = X();
  await rec.click(btn('登出').first()); await rec.hold(1200);
  await page.getByLabel('帳號').waitFor({ timeout: 15000 });
  await rec.type(page.getByLabel('帳號'), user);
  await rec.type(page.getByLabel('密碼'), pass, 35);
  await rec.click(btn('登入').last());
  await btn('風場總覽').first().waitFor({ timeout: 20000 });
  await rec.hold(1200);
}

chapters.signoff = async () => {
  const { page, rec, TID } = X();
  const approve = async (level, note) => {
    await selectLabel('我的簽核層級', { label: level });
    const row = page.locator('div', { hasText: D.woKey }).filter({ has: btn('通過') }).last();
    await row.waitFor({ timeout: 20000 });
    await rec.hold(900);
    await rec.click(row.getByRole('button', { name: '通過', exact: true })); await rec.hold(900);
    await rec.type(page.getByLabel('簽核備註', { exact: true }), note, 30);
    await rec.click(btn('確認通過')); await rec.hold(2000);
  };
  const status = async () => { const r = await api('GET', '/api/workflow/work-orders?farm_id=' + D.farmId + '&limit=200'); const w = (r.body.items || []).find(w => w.business_key === D.woKey); return w && w.status; };
  await step('簽核第一階：員工', '簽核頁依層級列出待簽項目；每一階的簽核人、時間與備註都寫進稽核紀錄', async () => {
    await rec.click(btn('簽核頁籤')); await rec.hold(1200);
    await approve('員工', '現場確認完成');
  }, async () => (await status()) === 'awaiting_signoff' || `第一階簽完後工單狀態是 ${await status()}`);
  await step('職責分離：換組長的帳號登入', '同一個人不能連簽兩階——登出，改用組長的帳號', async () => { await relogin('wang', process.env.DEMO_LEADER_PW); },
    async () => /王組長/.test(await text('aside, nav, body')) || '側欄沒有顯示組長的名字');
  await step('簽核第二階：組長 → 結案', '最後一階通過，工單自動結案', async () => {
    await nav('工單管理');
    await rec.click(btn('簽核頁籤')); await rec.hold(1200);
    await approve('組長', '同意結案');
  }, async () => (await status()) === 'closed' || `工單狀態是 ${await status()}，不是已結案`);
  await step('機組恢復發電', '故障修好 → PLC 鎖存解除 → 機組自動重啟、併網', async () => {
    await nav('風場總覽');
    await rec.hold(2500); rec.pause();   // 等機組重新啟動（約 1–2 分鐘），影片剪掉這段
    await waitFor(async () => { const t = await turbine(); return t && t.status !== 'FAULT' && t.powerOutput > 0.05; }, 300000, 2000);
    rec.resume();
    await rec.scrollBy(520); await rec.hold(2500); await rec.scrollBy(-520);
  }, async () => { const t = await turbine(); return (t && t.powerOutput > 0.05) || `機組還沒發電（status=${t && t.status}, P=${t && t.powerOutput}）`; });
  await step('換回管理員帳號', '收支、故障紀錄等管理功能只有主管以上的角色看得到', async () => { await relogin('admin', process.env.DEMO_ADMIN_PW); });
};

chapters.field = async () => {
  const { page, rec } = X();
  await nav('現場查詢');
  await step('現場查詢：用警報碼查手冊', `現場工程師輸入事件碼 ${FAULT.code}，查到手冊的原因與處置`, async () => {
    await rec.click(btn('警報檢索')); await rec.hold(800);
    await rec.type(page.getByLabel('告警碼', { exact: true }), FAULT.code);
    await rec.type(page.getByLabel('機組代號', { exact: true }), X().WTG);
    await rec.click(btn('檢索處置')); await rec.hold(3500);
    await rec.scrollBy(450); await rec.hold(2200); await rec.scrollBy(-450);
  }, async () => /229|Yaw brake|偏航/.test(await text('main')) || '警報檢索沒有結果');
  await step('現場查詢：我的工單', '現場路徑也看得到指派給自己的工單與出發前準備卡', async () => {
    await rec.click(btn('我的工單')); await rec.hold(2500);
  });
};

chapters.operations = async () => {
  const { page, rec } = X();
  await nav('營運');
  await step('營運：收支與可用率', '發電收入與停機少收的錢由運轉狀態紀錄 × 電價計算；支出來自工單的人工、料件與固定成本', async () => {
    await rec.click(btn('最近 7 天')); await rec.hold(3000);
    await rec.scrollBy(500); await rec.hold(2500); await rec.scrollBy(600); await rec.hold(2500); await rec.scrollBy(-1100);
  }, async () => /時間可用率/.test(await text('main')) && /發電收入/.test(await text('main')) || '收支面板沒有內容');
  await step('營運：自動運轉', '故障產生器、風場事件、歷史回填、持續警報開單、模擬維修班、自動定檢計畫——讓風場自己像真的一樣運轉', async () => {
    await rec.click(btn('自動運轉')); await rec.hold(2500);
    await rec.scrollBy(500); await rec.hold(2500); await rec.scrollBy(500); await rec.hold(2500); await rec.scrollBy(600); await rec.hold(2200); await rec.scrollBy(-1600);
  }, async () => /儲存產生器設定/.test(await text('main')) || '自動運轉面板沒有內容');
  await step('營運：實測風況', '匯入測風塔 / SCADA 的 CSV，風場就照實測序列運轉', async () => { await rec.click(btn('實測風況')); await rec.hold(3000); });
};

chapters.reports = async () => {
  const { page, rec } = X();
  await nav('報表');
  await step('月報', '選年月 → 生成月報：發電量、可用率、工單、成本與發電收入', async () => {
    await selectLabel('年份', { label: '2026' });
    await selectLabel('月份', { label: '十二月' });
    await rec.click(btn('生成月報')); await rec.hold(4000);
    await rec.scrollBy(500); await rec.hold(2500); await rec.scrollBy(-500);
  }, async () => !/請於上方選擇月份/.test(await text('main')) || '月報沒有生成');
  await nav('成本模型');
  await step('成本模型', 'ECN 運維成本模型：情境、LCOE、蒙地卡羅 20 年模擬；故障率可以用本風場的維修紀錄回饋', async () => {
    await rec.hold(2000); await rec.scrollBy(600); await rec.hold(2200); await rec.scrollBy(-600);
  });
};

chapters.history = async () => {
  const { page, rec, TID } = X();
  await nav('歷史資料');
  await step('歷史資料', `選機組與時間範圍，看 ${TID} 剛才那次跳機前後的訊號；可以匯出 CSV`, async () => {
    const sel = page.getByLabel('風機', { exact: true }).first();
    await rec.moveTo(sel); await sel.selectOption({ index: Number(TID.slice(-2)) - 1 }); await rec.hold(2500);
    for (const p of ['thermal', 'vibration', '故障']) { const b = btn(p); if (await b.count()) { await rec.click(b.first()); await rec.hold(1600); } }
    await rec.scrollBy(500); await rec.hold(2200); await rec.scrollBy(-500);
  });
  await step('匯出 CSV', '帶登入憑證下載（正式模式下直接開網址會被擋）', async () => {
    const [dl] = await Promise.all([page.waitForEvent('download', { timeout: 30000 }), rec.click(btn('下載 CSV (區間)'))]);
    D.download = { name: dl.suggestedFilename(), path: await dl.path() };
    await rec.hold(1500);
  }, async () => (D.download && /\.csv$/i.test(D.download.name)) || '沒有下載到 CSV');
};

async function hasDemoScenario() {
  const r = await api('GET', '/api/scenarios');
  const l = Array.isArray(r.body) ? r.body : (r.body.scenarios || []);
  return l.some(x => { try { return /示範/.test(JSON.parse(x.config_json || '{}').name || '') && !!x.ended_at; } catch (e) { return false; } });
}

chapters.scenario = async () => {
  const { page, rec } = X();
  await nav('情境模擬');
  await step('情境模擬：設定一個附標準答案的題目', '風況、時長、解析度與故障排程；生成的資料集可以匯出盲測版資料包給外部的 RAG 維修助理', async () => {
    await rec.type(page.getByLabel('情境名稱', { exact: true }), '示範：變壓器過熱', 40);
    const hrs = page.getByLabel('時長小時', { exact: true }); await rec.click(hrs); await hrs.fill('6'); await rec.hold(400);
    await rec.click(btn('新增故障')); await rec.hold(900);
    await selectLabel('故障場景', { label: '變壓器過熱' });
    const at = page.getByLabel('第幾小時', { exact: true }); await rec.click(at); await at.fill('1'); await rec.hold(300);
    const rate = page.getByLabel('發展速率', { exact: true }); await rec.click(rate); await rate.fill('0.02'); await rec.hold(600);
  });
  await step('生成情境', '批次在背景執行緒產生；期間即時風場暫停、結束後接著跑', async () => {
    await rec.click(btn('生成情境')); await rec.hold(3000); rec.pause();
    await waitFor(async () => (await hasDemoScenario()) && /示範：變壓器過熱/.test(await text('main')), 300000, 2000);
    rec.resume();
    await rec.hold(1500); await rec.scrollBy(500); await rec.hold(2500);
  }, async () => (await hasDemoScenario()) || '情境清單裡沒有剛生成的情境');
};

chapters.scenario_view = async () => {
  const { page, rec } = X();
  await nav('情境模擬');
  await step('觀察生成的情境', '趨勢圖上標出故障注入的時刻；標準答案與盲測版資料包由主管用 API 或 tools/export_scenario_pack.py 匯出', async () => {
    await rec.click(page.getByRole('button', { name: /觀察/ }).first());
    await page.mouse.move(900, 40);   // 真的滑鼠離開圖表（停在圖上時圖表一直重畫 tooltip）
    await rec.hold(3500);
    await rec.click(page.getByText('機組比較', { exact: true })); await rec.hold(3000);
  }, async () => /機組比較/.test(await text('main')) && (await btn('返回情境列表').count()) > 0 || '情境的觀察頁沒有打開');
  await rec.click(btn('返回情境列表')); await rec.hold(800);   // 截圖之後才回列表
};

chapters.wrap = async () => {
  const { page, rec } = X();
  await nav('風場總覽');
  await step('回到風場總覽', '風場持續運轉：資料循環保存、重啟後接著跑、對外 API 同步提供給外部的 RAG 運維助理', async () => { await rec.hold(3500); });
};

(async () => {
  // 目前啟用的風場 ID（工單 API 要帶）
  const base = process.argv[2] || 'http://127.0.0.1:8203';
  const h = await (await fetch(base + '/api/health')).json();
  D.farmId = h.activeFarmId;
  await D.run();
})();
