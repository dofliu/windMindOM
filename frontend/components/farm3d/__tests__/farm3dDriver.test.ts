/** 連接程式的測試（WMOM-20261229-01）：用假的 3D 頁，看寫進去的值與換模式的順序。 */

import { describe, expect, it, vi } from 'vitest';
import type { SceneSnapshot, SceneState, SceneTurbine } from '../../../services/farm3dService';
import { Farm3DDriver, farmSpread, fitDistance, meanDirection } from '../farm3dDriver';
import { PACK, fakePage } from './fakePage';

const turbine = (id: string, state: SceneState = 'run', more: Partial<SceneTurbine> = {}): SceneTurbine => ({
  turbine_id: id,
  state,
  wind_m_s: 10,
  wind_from_deg: 20,
  power_mw: 1,
  rotor_rpm: 18,
  pitch_deg: 2,
  heading_deg: 22,
  codes: [],
  ...more,
});
const snapshot = (local_time: string | null, turbines: SceneTurbine[]): SceneSnapshot => ({
  live: true,
  source: 'simulation',
  farm_id: 'f1', farm_matches: true,
  time: null,
  local_time,
  turbines,
});
const three = () => [turbine('WT001'), turbine('WT002'), turbine('WT003')];
const flush = () => new Promise(resolve => setTimeout(resolve, 0));

async function liveDriver() {
  const page = fakePage();
  const driver = new Farm3DDriver(page.win, PACK);
  expect(await driver.startLive('風場')).toBe(true);
  return { page, driver, farm: page.farms[0] };
}

describe('Farm3DDriver.missingNames', () => {
  it('要用的名字都在時是空的', () => {
    expect(Farm3DDriver.missingNames(fakePage().win)).toEqual([]);
  });

  it.each([
    ['__rp', 'PK', '__rp.PK'],
    ['__owf', 'flyCam', '__owf.flyCam'],
  ] as const)('%s 少了 %s 會列出來', (holder, name, expected) => {
    const { win } = fakePage();
    delete (win[holder] as unknown as Record<string, unknown>)[name];
    expect(Farm3DDriver.missingNames(win)).toContain(expected);
  });

  it('LAND 裡面的名字與頁面上的元素也檢查', () => {
    const { win } = fakePage();
    delete (win.__rp?.LAND as unknown as Record<string, unknown>).van;
    win.document.getElementById('rpMapSkip')?.remove();
    expect(Farm3DDriver.missingNames(win)).toEqual(['__rp.LAND.van', '#rpMapSkip']);
  });

  it('上色的函式與風向的換算也檢查（舊版匯入工具整理的沒有）', () => {
    const { win } = fakePage();
    delete (win.__rp?.LAND as unknown as Record<string, unknown>).paint;
    delete (win.__rp?.WAKE as unknown as Record<string, unknown>).sdir;
    expect(Farm3DDriver.missingNames(win)).toEqual(['__rp.WAKE.sdir', '__rp.LAND.paint']);
  });

  it('整個物件都沒有時不會出錯', () => {
    const { win } = fakePage();
    delete win.__rp;
    expect(Farm3DDriver.missingNames(win)).toContain('__rp.start');
  });
});

describe('Farm3DDriver.isReady', () => {
  it('載入畫面收起來才算好了', () => {
    const { win } = fakePage();
    expect(Farm3DDriver.isReady(win)).toBe(true);
    (win.document.getElementById('boot') as HTMLElement).hidden = false;
    expect(Farm3DDriver.isReady(win)).toBe(false);
    expect(Farm3DDriver.isReady(null)).toBe(false);
  });
});

describe('運維模式', () => {
  it('用沒有紀錄的場址開始，停住 3D 頁自己的時鐘，收起它自己的介面，鏡頭看整座風場', async () => {
    const { page, farm, driver } = await liveDriver();
    expect(farm.H).toBe(72);
    expect((farm as unknown as { ev: unknown[] }).ev).toEqual([]);
    expect(page.S.hold).toBe(1);
    expect(page.app.classList.contains('wmom-live')).toBe(true);
    expect(driver.live).toBe(true);
    expect(page.views).toHaveLength(1);
  });

  it('把風、功率、狀態、轉速、葉片角、機艙方向寫到現在這個小時', async () => {
    const { page, driver, farm } = await liveDriver();
    driver.feed(snapshot('2026-01-05T08:30:00', [turbine('WT001'), turbine('WT002', 'trip', { power_mw: 0 }), turbine('WT003', 'service')]));
    const hour = 24 + 8;
    expect(page.S.h).toBeCloseTo(32.5, 6);
    expect(farm.T0).toBe(Date.UTC(2026, 0, 4)); // 前一天的零點；小時從 24 開始算
    expect(farm.WS[hour]).toBe(50);
    expect(farm.P[hour]).toBe(50);
    expect(farm.LV?.[0]).toEqual({ rpm: 18, pitch: 2, head: 22 });
    expect([farm.ST[hour], farm.ST[farm.H + hour], farm.ST[2 * farm.H + hour]]).toEqual([0, 2, 4]);
    expect(page.rings).toEqual({ 1: 'run', 2: 'stop', 3: 'crew' });
    expect(farm.FWS[hour]).toBe(50);
    expect(farm.FWD[hour]).toBe(10);
  });

  it.each([
    ['run', 'run'],
    ['alarm', 'derate'],
    ['service', 'crew'],
    ['trip', 'stop'],
    ['grid', 'grid'],
    ['storm', 'storm'],
    ['operator', 'grid'],
    ['wait', 'wait'],
  ] as [SceneState, string][])('狀態 %s 畫成 %s', async (state, shown) => {
    const { page, driver } = await liveDriver();
    driver.feed(snapshot('2026-01-05T08:30:00', [turbine('WT001', state)]));
    expect(page.rings[1]).toBe(shown);
  });

  it('過了一天就換起點，時刻永遠在陣列裡面', async () => {
    const { page, driver, farm } = await liveDriver();
    for (let day = 5; day < 12; day += 1) {
      driver.feed(snapshot(`2026-01-${String(day).padStart(2, '0')}T23:59:50`, three()));
      expect(page.S.h).toBeGreaterThan(47);
      expect(page.S.h).toBeLessThan(48);
      expect(farm.T0).toBe(Date.UTC(2026, 0, day - 1));
    }
  });

  it('缺的讀值當 0（機艙方向用風向），負的功率不會變成很大的數字', async () => {
    const { driver, farm } = await liveDriver();
    driver.feed(
      snapshot('2026-01-05T00:00:00', [
        turbine('WT001', 'wait', { wind_m_s: null, power_mw: -0.02, rotor_rpm: null, pitch_deg: null, heading_deg: null }),
      ]),
    );
    expect(farm.WS[24]).toBe(0);
    expect(farm.P[24]).toBe(0);
    expect(farm.LV?.[0]).toEqual({ rpm: 0, pitch: 0, head: 20 });
  });

  it('沒有時間、沒有機組、時間看不懂時不動畫面', async () => {
    const { page, driver } = await liveDriver();
    driver.feed(snapshot(null, three()));
    driver.feed(snapshot('不是時間', three()));
    driver.feed(snapshot('2026-01-05T08:00:00', []));
    expect(page.rings).toEqual({});
  });
});

describe('換模式', () => {
  it('開發模式：停掉回放、打開 3D 頁自己的選單，之後的即時資料不再寫進去', async () => {
    const { page, driver } = await liveDriver();
    page.calls.length = 0;
    driver.showDevelopment();
    expect(page.calls).toEqual(['stop', 'menu']);
    expect(page.app.classList.contains('wmom-live')).toBe(false);
    driver.feed(snapshot('2026-01-05T08:30:00', three()));
    expect(page.rings).toEqual({});
  });

  it('研究模式：用場址原本的資料，打開尾流，不收起 3D 頁自己的介面', async () => {
    const page = fakePage();
    const driver = new Farm3DDriver(page.win, PACK);
    expect(await driver.startResearch()).toBe(true);
    expect(page.farms[0].H).toBe(8760);
    expect(page.calls).toContain('wake');
    expect(page.app.classList.contains('wmom-live')).toBe(false);
  });

  it('還在開始時就換走：舊的那一次回報 false，不會停住新模式的時鐘', async () => {
    const page = fakePage();
    const open = page.holdStart();
    const driver = new Farm3DDriver(page.win, PACK);
    const live = driver.startLive('風場');
    driver.showDevelopment();
    open();
    expect(await live).toBe(false);
    expect(page.S.hold).toBe(0);
    expect(driver.live).toBe(false);
  });

  it('開場的地圖動畫自動略過，開始之後就不再按', async () => {
    vi.useFakeTimers();
    try {
      const page = fakePage();
      const open = page.holdStart();
      const started = new Farm3DDriver(page.win, PACK).startLive('風場');
      await vi.advanceTimersByTimeAsync(350);
      expect(page.calls.filter(c => c === 'skip')).toHaveLength(3);
      open();
      await started;
      await vi.advanceTimersByTimeAsync(1000);
      expect(page.calls.filter(c => c === 'skip')).toHaveLength(3);
    } finally {
      vi.useRealTimers();
    }
  });
});

describe('研究台的一次結果', () => {
  const wind = { from: 119, speed: 9 };

  it('每台都在轉、吹這次的風、停在中午；3D 頁自己的尾流研究不開', async () => {
    const page = fakePage();
    const driver = new Farm3DDriver(page.win, PACK);
    expect(await driver.startResult(wind)).toBe(true);
    const farm = page.farms[0];
    expect([...new Set(farm.WS)]).toEqual([45]);
    expect([...new Set(farm.FWS)]).toEqual([45]);
    expect([...new Set(farm.FWD)]).toEqual([60]); // 每 2 度一格
    expect([...new Set(farm.ST)]).toEqual([0]);
    expect(farm.LV).toBeUndefined();
    expect(page.S).toMatchObject({ h: 36, hold: 1 });
    expect(page.calls).not.toContain('wake');
    expect(page.app.classList.contains('wmom-live')).toBe(true);
    expect(page.views).toHaveLength(1);
  });

  it('依場址的順序上色；沒有顏色的恢復原狀', async () => {
    const page = fakePage();
    const driver = new Farm3DDriver(page.win, PACK);
    await driver.startResult(wind);
    driver.paint(['#cce3fd', '#0e3d7e']);
    expect(page.paints).toEqual({ 1: 0xcce3fd, 2: 0x0e3d7e, 3: null });
  });

  it('機艙照給的方向轉開；沒有給就全部對準風，離開後不再改', async () => {
    const page = fakePage();
    const driver = new Farm3DDriver(page.win, PACK);
    await driver.startResult(wind);
    const farm = page.farms[0];
    driver.face([139, 119, 119], 9);
    expect(farm.LV).toEqual([139, 119, 119].map(head => ({ rpm: 18, pitch: 0, head })));
    driver.face([139, 119, 119], 20);
    expect(farm.LV?.[0].rpm).toBe(22);
    driver.face(null, 9);
    expect(farm.LV).toBeUndefined();
    driver.showDevelopment();
    driver.face([1, 2, 3], 9);
    expect(farm.LV).toBeUndefined();
  });

  it.each([
    ['運維', (driver: Farm3DDriver) => driver.startLive('風場')],
    ['研究', (driver: Farm3DDriver) => driver.startResearch()],
    ['開發', (driver: Farm3DDriver) => driver.showDevelopment()],
  ])('換到%s時顏色拿掉', async (_, leave) => {
    const page = fakePage();
    const driver = new Farm3DDriver(page.win, PACK);
    await driver.startResult(wind);
    driver.paint(['#cce3fd', '#0e3d7e', '#0e3d7e']);
    await leave(driver);
    expect(page.paints).toEqual({ 1: null, 2: null, 3: null });
  });

  it('即時資料不會寫進結果的畫面', async () => {
    const page = fakePage();
    const driver = new Farm3DDriver(page.win, PACK);
    await driver.startResult(wind);
    driver.feed(snapshot('2026-01-05T08:30:00', [turbine('WT001', 'trip'), turbine('WT002'), turbine('WT003')]));
    expect(page.rings).toEqual({});
    expect(page.S.h).toBe(36);
  });

  it('風的箭頭跟著鏡頭轉，和鏡頭在哪裡無關', () => {
    const page = fakePage();
    const driver = new Farm3DDriver(page.win, PACK);
    const camera = page.win.__owf?.camera as unknown as { matrixWorldInverse: { elements: number[] } };
    // 從正上方往下看、北在上：西風往右、北風往下
    camera.matrixWorldInverse.elements = [1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, -500, 1];
    expect(driver.windAngle(270)).toBeCloseTo(0);
    expect(driver.windAngle(0)).toBeCloseTo(90);
    camera.matrixWorldInverse.elements[12] = 9000; // 移開，方向不變
    camera.matrixWorldInverse.elements[14] = 500;
    expect(driver.windAngle(0)).toBeCloseTo(90);
    // 鏡頭轉 90 度（東在上）：西風往上
    camera.matrixWorldInverse.elements = [0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, -500, 1];
    expect(driver.windAngle(270)).toBeCloseTo(-90);
    (page.win.__rp as unknown as { WAKE: { Q: unknown } }).WAKE.Q = null;
    expect(driver.windAngle(270)).toBeNull();
  });
});

describe('服務車', () => {
  it('開到施工中的那一台，沒有工單就收回去', async () => {
    const { page, driver } = await liveDriver();
    page.calls.length = 0;
    driver.sendVan(1);
    await flush();
    driver.sendVan(null);
    await flush();
    expect(page.calls).toEqual(['clear', 'van:300:true', 'clear']);
  });

  it('車還在路上時換目標：做完這一趟才去最後要的那一台', async () => {
    const { page, driver } = await liveDriver();
    page.calls.length = 0;
    const arrive = page.holdVan();
    driver.sendVan(0);
    driver.sendVan(1);
    driver.sendVan(2);
    await flush();
    expect(page.calls).toEqual(['clear', 'van:0:true']);
    arrive();
    await flush();
    expect(page.calls).toEqual(['clear', 'van:0:true', 'clear', 'van:600:true']);
  });

  it('同一台不重複出車', async () => {
    const { page, driver } = await liveDriver();
    page.calls.length = 0;
    driver.sendVan(1);
    await flush();
    driver.sendVan(1);
    await flush();
    expect(page.calls).toEqual(['clear', 'van:300:true']);
  });

  it('離開運維再回來，車會重新出發', async () => {
    const { page, driver } = await liveDriver();
    driver.sendVan(1);
    await flush();
    driver.showDevelopment();
    await driver.startLive('風場');
    page.calls.length = 0;
    driver.sendVan(1);
    await flush();
    expect(page.calls).toEqual(['clear', 'van:300:true']);
  });
});

describe('中途換模式', () => {
  it('車開到一半換模式再回來：照樣出得了車（3D 頁不會通知那一趟到了）', async () => {
    const { page, driver } = await liveDriver();
    page.holdVan(); // 永遠不會到
    driver.sendVan(0);
    await flush();
    driver.showDevelopment();
    await driver.startLive('風場');
    page.calls.length = 0;
    driver.sendVan(1);
    await flush();
    expect(page.calls).toEqual(['clear', 'van:300:true']);
  });

  it('3D 頁的開始永遠不結束時，略過地圖的按鈕也會停', async () => {
    vi.useFakeTimers();
    try {
      const page = fakePage();
      page.holdStart();
      const driver = new Farm3DDriver(page.win, PACK);
      void driver.startLive('風場');
      await vi.advanceTimersByTimeAsync(150);
      driver.showDevelopment();
      page.calls.length = 0;
      await vi.advanceTimersByTimeAsync(1000);
      expect(page.calls).not.toContain('skip');
      expect(vi.getTimerCount()).toBe(0);
    } finally {
      vi.useRealTimers();
    }
  });
});

describe('沒有即時資料可畫了', () => {
  it('機組停下、狀態顏色拿掉、車收回去；資料回來就恢復', async () => {
    const { page, driver } = await liveDriver();
    driver.feed(snapshot('2026-01-05T08:30:00', [turbine('WT001'), turbine('WT002', 'trip'), turbine('WT003')]));
    driver.sendVan(1);
    await flush();
    page.calls.length = 0;
    driver.clearLive();
    await flush();
    expect(page.rings).toEqual({ 1: 'wait', 2: 'wait', 3: 'wait' });
    expect(page.farms[0].LV?.map(t => t.rpm)).toEqual([0, 0, 0]);
    expect(page.calls).toEqual(['clear']);
    driver.feed(snapshot('2026-01-05T08:30:00', [turbine('WT001'), turbine('WT002', 'trip'), turbine('WT003')]));
    expect(page.rings[2]).toBe('stop');
  });

  it('不在運維模式時什麼都不做', () => {
    const page = fakePage();
    new Farm3DDriver(page.win, PACK).clearLive();
    expect(page.calls).toEqual([]);
  });
});

describe('聲音', () => {
  it('藏起來、或在運維模式時停掉（聲音的按鈕收起來了），回到開發模式恢復', async () => {
    const page = fakePage();
    const state: string[] = [];
    class FakeAudio {
      suspend = async () => void state.push('off');
      resume = async () => void state.push('on');
    }
    const win = page.win as unknown as { AudioContext: new () => unknown; speechSynthesis: { cancel: () => void } };
    win.AudioContext = FakeAudio;
    const cancel = vi.fn();
    win.speechSynthesis = { cancel };
    const driver = new Farm3DDriver(page.win, PACK);
    driver.showDevelopment();
    new win.AudioContext(); // 有人按了聲音的按鈕
    driver.setVisible(false);
    expect(state.at(-1)).toBe('off');
    expect(cancel).toHaveBeenCalled();
    driver.setVisible(true);
    expect(state.at(-1)).toBe('on');
    await driver.startLive('風場');
    expect(state.at(-1)).toBe('off');
    driver.showDevelopment();
    expect(state.at(-1)).toBe('on');
  });
});

describe('鏡頭與標籤', () => {
  it('整座風場：看向中間、從排列的側面看', () => {
    const line = farmSpread([{ x: 0, z: 0 }, { x: 1000, z: 0 }, { x: 2000, z: 0 }]);
    expect(line.center).toEqual({ x: 1000, z: 0 });
    expect(line.far).toBe(1000);
    expect(Math.abs(Math.cos(line.side))).toBeLessThan(1e-9); // 排成東西向：從南北向看
    expect(farmSpread([]).center).toEqual({ x: 0, z: 0 });
  });

  it.each([
    ['一排', [0, 300, 600, 900, 1800].map(x => ({ x, z: 0.4 * x }))],
    ['兩排', [0, 400, 800, 1200].flatMap(x => [{ x, z: 0 }, { x: x + 200, z: 500 }])],
    ['直的一排', [0, 500, 1000].map(z => ({ x: 40, z }))],
  ])('全景看得到每一台，連標籤的位置（%s）', async (_, sites) => {
    const page = fakePage();
    const driver = new Farm3DDriver(page.win, { ...PACK, wt: sites.map((s, i) => ({ n: `T${i}`, ...s })) });
    await driver.startLive('風場');
    // 照 3D 頁的 updCam 把鏡頭擺到 flyCam 給的位置，再用標籤的算法投影
    const [tx, ty, tz, azDeg, polDeg, d] = page.views.at(-1)!;
    const [az, pol] = [(azDeg * Math.PI) / 180, (polDeg * Math.PI) / 180];
    const out = [Math.sin(pol) * Math.cos(az), Math.cos(pol), Math.sin(pol) * Math.sin(az)];
    const eye = [tx + d * out[0], ty + d * out[1], tz + d * out[2]];
    const right = [Math.sin(az), 0, -Math.cos(az)];
    const up = [out[1] * right[2] - out[2] * right[1], out[2] * right[0] - out[0] * right[2], out[0] * right[1] - out[1] * right[0]];
    const seen = sites.flatMap(({ x, z }) => [0, 110].map(y => {
      const v = [x - eye[0], y - eye[1], z - eye[2]];
      const along = (axis: number[]) => v[0] * axis[0] + v[1] * axis[1] + v[2] * axis[2];
      return Math.max(Math.abs(along(right)), Math.abs(along(up))) / -along(out); // 假鏡頭的投影係數是 1
    }));
    expect(Math.max(...seen)).toBeLessThanOrEqual(0.861);
    expect(Math.max(...seen)).toBeGreaterThan(0.8); // 也不會離得太遠
  });

  it('只有一台時不會貼上去', () => {
    expect(fitDistance([[5, 0, 5]], [5, 0, 5], 0, 1, [1, 1])).toBe(320);
  });

  it('點一台機組就飛過去；沒有那一台就不動', async () => {
    const { page, driver } = await liveDriver();
    page.views.length = 0;
    driver.lookAt(1);
    driver.lookAt(9);
    expect(page.views).toHaveLength(1);
    expect(page.views[0].slice(0, 1)).toEqual([300]);
  });

  it('標籤照鏡頭的投影放；在鏡頭後面或畫面外的不顯示', () => {
    const page = fakePage();
    const driver = new Farm3DDriver(page.win, { ...PACK, wt: [{ n: 'A', x: 0, z: -100 }, { n: 'B', x: 0, z: 100 }, { n: 'C', x: 900, z: -100 }] });
    // 透視投影：w = −z（鏡頭在原點往 −z 看），視角 90°
    const elements = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1, -1, 0, 0, -2, 0];
    (page.win.__owf as unknown as { camera: { projectionMatrix: { elements: number[] } } }).camera.projectionMatrix.elements = elements;
    const [front, behind, outside] = driver.labels(800, 600);
    expect(front.visible).toBe(false); // 輪轂上方 110 m、距離 100 m：在視野上緣外
    expect(front.x).toBeCloseTo(400, 6);
    expect(behind.visible).toBe(false);
    expect(outside.visible).toBe(false);
    const far = new Farm3DDriver(page.win, { ...PACK, wt: [{ n: 'A', x: 110, z: -220 }] }).labels(800, 600)[0];
    expect(far).toEqual({ x: 600, y: 150, visible: true });
  });

  it('語言與停止繪圖', () => {
    const page = fakePage();
    const driver = new Farm3DDriver(page.win, PACK);
    driver.setLanguage('en');
    driver.setVisible(false);
    expect(page.calls).toEqual(['lang:en']);
    expect(page.win.__NORENDER).toBe(true);
    driver.setVisible(true);
    expect(page.win.__NORENDER).toBe(false);
  });
});

describe('meanDirection', () => {
  it('跨過北方時平均不會變成南方', () => {
    const mean = meanDirection([350, 10]) ?? NaN;
    expect(Math.min(mean, 360 - mean)).toBeCloseTo(0, 6);
    expect(meanDirection([80, null, 100])).toBeCloseTo(90, 6);
    expect(meanDirection([null])).toBeNull();
  });
});
