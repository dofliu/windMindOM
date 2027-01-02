/**
 * 測試用的假 3D 頁：和真的一樣公開 `__rp`、`__owf`，把被呼叫的東西記下來。
 *
 * 真的 3D 頁不在 repo 裡（檔案在部署的那台電腦上），這裡只模仿連接程式用到的部分。
 */

import type { PageWindow, SitePack } from '../farm3dDriver';

export const PACK: SitePack = {
  name: '示範場址',
  rated: 2,
  H: 8760,
  wt: [
    { n: 'A01', x: 0, z: 0 },
    { n: 'A02', x: 300, z: 0 },
    { n: 'A03', x: 600, z: 0 },
  ],
};

export interface PageFarm {
  wt: { n: string; x: number; z: number }[];
  H: number;
  T0: number;
  rated: number;
  WS: Uint8Array;
  P: Uint8Array;
  ST: Uint8Array;
  FWS: Uint8Array;
  FWD: Uint8Array;
  LV?: { rpm: number; pitch: number; head: number }[];
}

export interface FakePage {
  win: PageWindow;
  calls: string[];
  /** `__rp.start` 收到的場址資料。 */
  farms: PageFarm[];
  /** `LAND.state` 最後寫進去的狀態，依機組編號。 */
  rings: Record<number, string>;
  /** `LAND.paint` 最後寫進去的顏色，依機組編號；`null`＝原狀。 */
  paints: Record<number, number | null>;
  views: number[][];
  S: { h: number; hold: number; dirty: boolean };
  /** 讓 `start` 停住，直到呼叫回傳的函式。 */
  holdStart(): () => void;
  holdVan(): () => void;
  app: HTMLElement;
}

/** 3D 頁的 base64 陣列解開；場址資料沒有帶的是 0。 */
const bytes = (text: unknown, size: number): Uint8Array =>
  typeof text === 'string' ? Uint8Array.from(atob(text), c => c.charCodeAt(0)) : new Uint8Array(size);

export function fakePage(): FakePage {
  const doc = document.implementation.createHTMLDocument('3d');
  doc.body.innerHTML =
    '<div id="app"></div><div id="boot" hidden></div><div id="overlay"></div><button id="rpMapSkip"></button><button id="rpWake"></button>';
  const calls: string[] = [];
  const farms: PageFarm[] = [];
  const rings: Record<number, string> = {};
  const paints: Record<number, number | null> = {};
  const views: number[][] = [];
  const S = { h: 0, hold: 0, dirty: false };
  const WK = { on: false };
  let on = false;
  let startGate: Promise<void> = Promise.resolve();
  let vanGate: Promise<void> = Promise.resolve();
  const gate = (): [Promise<void>, () => void] => {
    let open = () => {};
    return [new Promise<void>(resolve => (open = resolve)), () => open()];
  };
  const identity = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  const rp = {
    get on() {
      return on;
    },
    starting: false,
    S,
    WK,
    WAKE: { Q: {}, sdir: (from: number) => [Math.sin((from * Math.PI) / 180), -Math.cos((from * Math.PI) / 180)] }, // 東＝+x、北＝−z
    async start(farm: PageFarm) {
      calls.push('start');
      farms.push(farm);
      await startGate;
      on = true;
      S.hold = 0;
    },
    stop() {
      calls.push('stop');
      on = false;
      WK.on = false;
    },
    PK: {
      b64e: (bytes: Uint8Array) => btoa(String.fromCharCode(...bytes)),
      load: (pack: SitePack): PageFarm => {
        const H = pack.H as number;
        const n = pack.wt.length;
        return {
          ...pack,
          H,
          T0: 0,
          rated: pack.rated as number,
          WS: bytes(pack.ws, n * H),
          P: bytes(pack.p, n * H),
          ST: bytes(pack.st, n * H),
          FWS: bytes(pack.fws, H),
          FWD: bytes(pack.fwd, H),
        };
      },
    },
    LAND: {
      hubY: 64,
      state: (turbine: number, state: string) => {
        rings[turbine] = state;
      },
      paint: (turbine: number, color: number | null) => {
        paints[turbine] = color;
      },
      clear: () => {
        calls.push('clear');
      },
      van: async (target: { pos: { x: number; z: number } }, quiet: boolean) => {
        calls.push(`van:${target.pos.x}:${quiet}`);
        await vanGate;
      },
    },
  };
  const owf = {
    camera: { projectionMatrix: { elements: identity }, matrixWorldInverse: { elements: identity } },
    cam: { az: 0 },
    flyCam: (view: number[]) => {
      views.push(view);
    },
    showMenu: () => {
      calls.push('menu');
    },
    setLang: (lang: string) => {
      calls.push(`lang:${lang}`);
    },
  };
  doc.getElementById('rpWake')?.addEventListener('click', () => {
    calls.push('wake');
    WK.on = true;
  });
  doc.getElementById('rpMapSkip')?.addEventListener('click', () => {
    calls.push('skip');
  });
  const win = {
    document: doc,
    __rp: rp,
    __owf: owf,
    setInterval: (fn: () => void, ms: number) => window.setInterval(fn, ms),
    clearInterval: (id: number) => window.clearInterval(id),
  } as unknown as PageWindow;
  return {
    win,
    calls,
    farms,
    rings,
    paints,
    views,
    S,
    holdStart() {
      const [wait, open] = gate();
      startGate = wait;
      return open;
    },
    holdVan() {
      const [wait, open] = gate();
      vanGate = wait;
      return open;
    },
    app: doc.getElementById('app') as HTMLElement,
  };
}
