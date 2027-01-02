/**
 * 把 windMindOM 的即時資料接進 3D 頁的連接程式（WMOM-20261229-01，DEC-20261229-01）。
 *
 * 3D 頁是另一個專案做的單一網頁，放在內嵌框裡；它自己有一套「依紀錄回放」的功能，沒有即時的輸入。這裡從外面
 * 操作它公開出來的物件（`window.__rp`、`window.__owf`）：給它一份只有場址、沒有紀錄的資料，把它的時鐘停住，
 * 每次收到即時資料就把時刻、風、轉速、葉片角、機艙方向與狀態寫進去。
 *
 * 用到的名字都列在 `RP_NAMES` / `OWF_NAMES`，開始之前先檢查（`missingNames`）：3D 頁改版後少了哪一個，畫面會
 * 說明，不會默默停在舊的樣子。匯入工具（`tools/import_farm3d_page.py`）在匯入時也檢查一次。
 */

import type { SceneSnapshot, SceneState } from '../../services/farm3dService';

/** 場址資料裡這裡用到的欄位；其他原樣交給 3D 頁。 */
export interface SitePack {
  wt: { n: string; x: number; z: number }[];
  [key: string]: unknown;
}

/** 3D 頁載入後的場址資料：每個欄位是「機組 × 小時」的陣列。 */
interface PageFarm {
  wt: { n: string; x: number; z: number }[];
  H: number;
  T0: number;
  rated: number;
  WS: Uint8Array;
  P: Uint8Array;
  ST: Uint8Array;
  FWS: Uint8Array;
  FWD: Uint8Array;
  /** 匯入工具加的：每台機組現在的轉速、葉片角、機艙方向。 */
  LV?: { rpm: number; pitch: number; head: number }[];
}

interface ReplayApi {
  start(farm: PageFarm): Promise<void>;
  stop(): void;
  readonly on: boolean;
  starting?: boolean;
  S: { h: number; hold: number; dirty: boolean };
  WK: { on: boolean };
  /** `sdir`：風從這個方位來時，在場景裡是哪個方向（x、z）；`Q` 還沒有時不能問。 */
  WAKE: { Q: unknown; sdir(from: number): [number, number] };
  PK: { load(pack: SitePack): PageFarm; b64e(bytes: Uint8Array): string };
  LAND: {
    state(turbine: number, state: string): void;
    /** 匯入工具加的：機身與地面光圈換成這個顏色；`null`＝恢復原狀。 */
    paint(turbine: number, color: number | null): void;
    van(target: { pos: { x: number; z: number } }, quiet: boolean): Promise<void>;
    clear(): void;
    hubY: number;
  };
}

interface Matrix {
  elements: ArrayLike<number>;
}

interface PageApi {
  camera: { projectionMatrix: Matrix; matrixWorldInverse: Matrix };
  /** 鏡頭繞著目標轉的方位角（rad）。 */
  cam: { az: number };
  flyCam(view: number[], seconds?: number): void;
  showMenu(): void;
  setLang(lang: string): void;
}

/** 內嵌框的 window。 */
export type PageWindow = Window & { __rp?: ReplayApi; __owf?: PageApi; __NORENDER?: boolean };

export const RP_NAMES = ['start', 'stop', 'S', 'WK', 'WAKE', 'PK', 'LAND'] as const;
export const OWF_NAMES = ['camera', 'cam', 'flyCam', 'showMenu', 'setLang'] as const;
const WAKE_NAMES = ['Q', 'sdir'] as const;
const LAND_NAMES = ['state', 'paint', 'van', 'clear', 'hubY'] as const;
const ELEMENT_IDS = ['app', 'boot', 'overlay', 'rpMapSkip'] as const;

const HOURS = 72;
const DAY_MS = 86_400_000;
const FIRST_HOUR = 24; // 3D 頁要 1 < 小時 < 最後一小時，畫面的天色才跟著時刻走
const NOON = FIRST_HOUR + 12;
const TOP_RPM = 22; // Z72 的最高轉速
const LABEL_ABOVE_HUB = 46; // 葉尖上方一點（Z72 的葉輪半徑 35 m）
const HIDDEN_CLASS = 'wmom-live';
const OVERVIEW_POLAR = 68; // 全景的俯角（和正上方的夾角，度）
const VIEW_FILL = 0.86; // 最邊上的機組離畫面邊緣留一點，標籤才放得下
const MIN_REACH = 320; // 風場很小時也不會貼到機組上（m）

/** 我們的狀態 → 3D 頁的狀態（決定轉不轉、地面光圈的顏色）。3D 頁沒有的寫 `wait`：停著、沒有光圈。 */
const PAGE_STATE: Record<SceneState, string> = {
  run: 'run',
  alarm: 'derate', // 琥珀色
  service: 'crew', // 藍
  trip: 'stop', // 紅
  grid: 'grid', // 灰
  storm: 'storm', // 灰
  operator: 'grid', // 灰
  wait: 'wait',
};
const PAGE_CODE: Record<string, number> = { run: 0, derate: 1, stop: 2, grid: 3, crew: 4, storm: 5, wait: 0 };

const LIVE_STYLE = `
.${HIDDEN_CLASS} header.top,.${HIDDEN_CLASS} #levels,.${HIDDEN_CLASS} #tools,.${HIDDEN_CLASS} #card,
.${HIDDEN_CLASS} #rpP,.${HIDDEN_CLASS} #toast,.${HIDDEN_CLASS} #ro,.${HIDDEN_CLASS} .om-mks{display:none!important}`;

/** 整座風場吹同一個風：從哪裡來（度）、多大（m/s）。 */
export interface SceneWind {
  from: number;
  speed: number;
}

/** 一台機組的標籤在畫面上的位置（px，相對內嵌框左上角）；看不到時 `visible` 是 false。 */
export interface LabelPosition {
  x: number;
  y: number;
  visible: boolean;
}

const finite = (value: number | null | undefined, fallback = 0): number =>
  typeof value === 'number' && Number.isFinite(value) ? value : fallback;
/** 3D 頁記風向的方式：每 2 度一格。 */
const directionCode = (degrees: number): number => Math.round(degrees / 2) % 180;
const byte = (value: number, max: number): number => Math.min(max, Math.max(0, Math.round(value)));

/** 風向的平均（向量平均；359° 和 1° 的平均是 0°）。沒有風向時是 null。 */
export function meanDirection(degrees: (number | null)[]): number | null {
  let x = 0;
  let y = 0;
  let count = 0;
  for (const deg of degrees) {
    if (deg === null || !Number.isFinite(deg)) continue;
    x += Math.sin((deg * Math.PI) / 180);
    y += Math.cos((deg * Math.PI) / 180);
    count += 1;
  }
  return count === 0 ? null : ((Math.atan2(x, y) * 180) / Math.PI + 360) % 360;
}

/** 機組排列的中心、最遠一台離中心多遠、排列側面的方位角（rad）。 */
export function farmSpread(sites: { x: number; z: number }[]): {
  center: { x: number; z: number };
  far: number;
  side: number;
} {
  const n = Math.max(1, sites.length);
  const center = {
    x: sites.reduce((sum, s) => sum + s.x, 0) / n,
    z: sites.reduce((sum, s) => sum + s.z, 0) / n,
  };
  let xx = 0;
  let zz = 0;
  let xz = 0;
  let far = 0;
  for (const s of sites) {
    const dx = s.x - center.x;
    const dz = s.z - center.z;
    xx += dx * dx;
    zz += dz * dz;
    xz += dx * dz;
    far = Math.max(far, Math.hypot(dx, dz));
  }
  const along = 0.5 * Math.atan2(2 * xz, xx - zz); // 排列的長軸，從 +x 往 +z 量（和 3D 頁鏡頭的方位角一樣）
  return { center, far, side: along + Math.PI / 2 };
}

type Point = [number, number, number];

/**
 * 鏡頭要離目標多遠，這些點才全部在畫面裡。
 *
 * @param points 要看到的點
 * @param target 鏡頭看的地方
 * @param az 方位角（rad）
 * @param polar 和正上方的夾角（rad）
 * @param zoom 投影矩陣的水平與垂直係數（1 ÷ tan(視角的一半)）
 */
export function fitDistance(points: Point[], target: Point, az: number, polar: number, zoom: [number, number]): number {
  const [sa, ca, sp, cp] = [Math.sin(az), Math.cos(az), Math.sin(polar), Math.cos(polar)];
  const out: Point = [sp * ca, cp, sp * sa]; // 從目標往鏡頭
  const right: Point = [sa, 0, -ca];
  const up: Point = [-cp * ca, sp, -cp * sa];
  const dot = (a: Point, b: Point): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  let distance = MIN_REACH;
  for (const point of points) {
    const from: Point = [point[0] - target[0], point[1] - target[1], point[2] - target[2]];
    const wide = (Math.abs(dot(from, right)) * zoom[0]) / VIEW_FILL;
    const high = (Math.abs(dot(from, up)) * zoom[1]) / VIEW_FILL;
    distance = Math.max(distance, dot(from, out) + Math.max(wide, high));
  }
  return distance;
}

export class Farm3DDriver {
  private farm: PageFarm | null = null;
  private resultFarm: PageFarm | null = null; // 正在看的研究結果
  private round = 0; // 換模式就加一：還在等的舊動作回來後發現不是自己的就不做了
  private day = NaN;
  private vanWanted: number | null = null;
  private vanAt: number | null = null;
  private vanBusy = false;
  private visible = true;
  private sounds: AudioContext[] = [];

  constructor(
    private readonly win: PageWindow,
    private readonly pack: SitePack,
  ) {
    this.watchSound();
  }

  /** 記下 3D 頁之後開的音訊，畫面藏起來時才停得下來（它第一次有人按聲音的按鈕才開）。 */
  private watchSound(): void {
    const page = this.win as unknown as { AudioContext?: typeof AudioContext };
    const Native = page.AudioContext;
    if (!Native) return;
    const { sounds } = this;
    page.AudioContext = class extends Native {
      constructor(options?: AudioContextOptions) {
        super(options);
        sounds.push(this);
      }
    };
  }

  /** 聲音只在看得到、而且有聲音按鈕的模式（運維模式把那排按鈕收起來了）。 */
  private applySound(): void {
    const audible = this.visible && !this.element('app')?.classList.contains(HIDDEN_CLASS);
    for (const sound of this.sounds) void (audible ? sound.resume() : sound.suspend()).catch(() => {});
    if (!audible) this.win.speechSynthesis?.cancel(); // 旁白
  }

  /** 3D 頁少了哪些要用的東西；空的＝可以用。 */
  static missingNames(win: PageWindow): string[] {
    const missing: string[] = [];
    const look = (label: string, holder: unknown, names: readonly string[]): void => {
      for (const name of names) {
        if (typeof holder !== 'object' || holder === null || !(name in holder)) missing.push(`${label}.${name}`);
      }
    };
    look('__rp', win.__rp, RP_NAMES);
    look('__owf', win.__owf, OWF_NAMES);
    look('__rp.WAKE', win.__rp?.WAKE, WAKE_NAMES);
    look('__rp.LAND', win.__rp?.LAND, LAND_NAMES);
    for (const id of ELEMENT_IDS) if (!win.document.getElementById(id)) missing.push(`#${id}`);
    return missing;
  }

  /** 3D 頁建好場景了沒有。 */
  static isReady(win: PageWindow | null | undefined): win is PageWindow {
    const boot = win?.__rp && win.__owf ? win.document.getElementById('boot') : null;
    return boot !== null && boot.hidden;
  }

  get turbineCount(): number {
    return this.pack.wt.length;
  }

  /** 場址上這台機組的名稱（現場用的編號）。 */
  siteName(index: number): string {
    return this.pack.wt[index]?.n ?? '';
  }

  /** 正在顯示即時的風場。 */
  get live(): boolean {
    return this.farm !== null && (this.win.__rp?.on ?? false);
  }

  private get rp(): ReplayApi {
    if (!this.win.__rp) throw new Error('3D 頁還沒載入');
    return this.win.__rp;
  }

  private get owf(): PageApi {
    if (!this.win.__owf) throw new Error('3D 頁還沒載入');
    return this.win.__owf;
  }

  private element(id: string): HTMLElement | null {
    return this.win.document.getElementById(id);
  }

  /** 開發模式：3D 頁自己的主選單（安裝流程、作業關卡）。 */
  showDevelopment(): void {
    this.leave();
    this.owf.showMenu();
  }

  /** 只有場址、沒有紀錄的資料：每台都在運轉，從頭到尾吹同一個風。 */
  private emptyRecord(name: string, wind: SceneWind): SitePack {
    const fill = (size: number, value = 0): string => this.rp.PK.b64e(new Uint8Array(size).fill(value));
    const size = this.turbineCount * HOURS;
    const speed = byte(wind.speed * 5, 255);
    return {
      ...this.pack,
      name,
      name_en: name,
      t0: 0,
      H: HOURS,
      days: HOURS / 24,
      ws: fill(size, speed),
      p: fill(size),
      st: fill(size),
      fws: fill(HOURS, speed),
      fwd: fill(HOURS, directionCode(wind.from)),
      ev: [],
      lt: [],
      hl: [],
      demo: true,
      demoFn: ['windMindOM 的即時風場。', 'The live windMindOM farm.'],
      demoNote: null,
      id: 'wmom-live',
    };
  }

  /** 運維模式：場址加上即時資料。`false`＝還沒開始就換到別的模式了。 */
  async startLive(farmName: string): Promise<boolean> {
    const farm = await this.start(this.emptyRecord(farmName, { from: 0, speed: 0 }), true);
    if (!farm) return false;
    this.rp.S.hold += 1; // 3D 頁自己的時鐘停住，時刻由 feed 給
    this.farm = farm;
    this.overview();
    return true;
  }

  /**
   * 研究模式：看一次計算的結果（顏色由 `paint` 上）。3D 頁自己的尾流研究收起來——那是另一個模型、另一種風，
   * 混在同一個畫面會以為是同一次計算。時間停在中午，顏色才看得清楚。
   */
  async startResult(wind: SceneWind): Promise<boolean> {
    const farm = await this.start(this.emptyRecord('', wind), true);
    if (!farm) return false;
    this.rp.S.hold += 1;
    this.rp.S.h = NOON;
    this.rp.S.dirty = true;
    this.resultFarm = farm;
    this.overview();
    return true;
  }

  /**
   * 看研究結果時，每台的機艙朝哪裡（度，從正北順時針），依場址的順序；`null`＝全部對準風。
   * 轉速照風速給，只是看得出在轉——和結果的數字無關。
   */
  face(heads: number[] | null, speed: number): void {
    const farm = this.resultFarm;
    if (!farm) return;
    const rpm = Math.min(TOP_RPM, 2 * speed);
    farm.LV = heads?.map(head => ({ rpm, pitch: 0, head }));
    this.rp.S.dirty = true;
  }

  /** 每台機組的顏色（`#rrggbb`），依場址的順序；`null`＝全部恢復原狀。 */
  paint(colors: string[] | null): void {
    this.pack.wt.forEach((_, index) => {
      const color = colors?.[index];
      this.rp.LAND.paint(index + 1, color === undefined ? null : parseInt(color.slice(1), 16));
    });
  }

  /** 研究模式：3D 頁自己的尾流研究。用場址資料附的示範年——全年的分析要一整年的風，即時的沒有。 */
  async startResearch(): Promise<boolean> {
    const farm = await this.start(this.pack, false);
    if (!farm) return false;
    if (!this.rp.WK.on) this.element('rpWake')?.click();
    return true;
  }

  private async start(pack: SitePack, live: boolean): Promise<PageFarm | null> {
    this.leave();
    const round = this.round;
    this.owf.showMenu(); // 收掉開發模式還沒做完的流程
    this.element('app')?.classList.toggle(HIDDEN_CLASS, live);
    this.applySound();
    if (live && !this.element('wmom-live-style')) {
      const style = this.win.document.createElement('style');
      style.id = 'wmom-live-style';
      style.textContent = LIVE_STYLE;
      this.win.document.head.append(style);
    }
    const farm = this.rp.PK.load({ ...pack });
    // 開頭的地圖動畫每次都略過（按鈕要等地圖出來才有作用，所以一直按到開始為止）
    // 中途換模式時 3D 頁的 start 可能永遠不會結束（它的計時跟著選單一起清掉），所以輪次不同就自己停
    const skip = this.win.setInterval(() => {
      if (this.round === round) this.element('rpMapSkip')?.click();
      else this.win.clearInterval(skip);
    }, 100);
    this.rp.starting = true;
    try {
      await this.rp.start(farm);
    } finally {
      this.win.clearInterval(skip);
      if (this.round === round) this.rp.starting = false;
    }
    return this.round === round ? farm : null;
  }

  private leave(): void {
    this.round += 1;
    this.farm = null;
    this.resultFarm = null;
    this.day = NaN;
    this.vanWanted = null;
    this.vanAt = null;
    this.vanBusy = false; // 開到一半的車跟著選單一起清掉，不會有「到了」的通知
    this.rp.starting = false;
    this.paint(null);
    this.rp.stop();
    this.element('app')?.classList.remove(HIDDEN_CLASS);
    this.applySound();
  }

  /** 沒有即時資料可畫了（換到別座風場、開始產生情境）：機組全部停著、沒有狀態顏色，車收回去。 */
  clearLive(): void {
    const farm = this.farm;
    if (!farm) return;
    this.sendVan(null);
    farm.LV?.forEach((turbine, index) => {
      turbine.rpm = 0;
      this.rp.LAND.state(index + 1, 'wait');
    });
    farm.P.fill(0);
    farm.ST.fill(0);
    this.rp.S.dirty = true;
  }

  /** 把一次即時資料寫進 3D 頁（機組依順序對應場址上的機組）。 */
  feed(snapshot: SceneSnapshot): void {
    const farm = this.farm;
    if (!farm || !this.live || !snapshot.local_time || snapshot.turbines.length === 0) return;
    const now = Date.parse(`${snapshot.local_time}Z`); // 3D 頁把風場的牆鐘時間當成 UTC
    if (!Number.isFinite(now)) return;
    const day = Math.floor(now / DAY_MS) * DAY_MS;
    if (day !== this.day) {
      this.day = day;
      farm.T0 = day - FIRST_HOUR * 3_600_000; // 每天重新對一次起點，跑多久都不會跑出陣列
    }
    const hours = FIRST_HOUR + (now - day) / 3_600_000;
    const hour = Math.floor(hours);
    const shown = snapshot.turbines.slice(0, farm.wt.length);
    const winds: number[] = [];
    farm.LV ??= [];
    shown.forEach((turbine, index) => {
      const at = index * farm.H + hour;
      const state = PAGE_STATE[turbine.state] ?? 'wait';
      farm.WS[at] = byte(finite(turbine.wind_m_s) * 5, 255);
      farm.P[at] = byte((finite(turbine.power_mw) / farm.rated) * 100, 100);
      farm.ST[at] = PAGE_CODE[state] ?? 0;
      farm.LV![index] = {
        rpm: finite(turbine.rotor_rpm),
        pitch: finite(turbine.pitch_deg),
        head: finite(turbine.heading_deg, finite(turbine.wind_from_deg)),
      };
      if (turbine.wind_m_s !== null) winds.push(turbine.wind_m_s);
      this.rp.LAND.state(index + 1, state);
    });
    const wind = winds.length ? winds.reduce((sum, w) => sum + w, 0) / winds.length : 0;
    farm.FWS[hour] = byte(wind * 5, 255);
    farm.FWD[hour] = directionCode(meanDirection(shown.map(t => t.wind_from_deg)) ?? 0);
    this.rp.S.h = hours;
    this.rp.S.dirty = true;
  }

  /** 服務車該在哪一台（施工中的工單）；`null`＝收回去。動畫一次只有一台車，做完才換下一個。 */
  sendVan(index: number | null): void {
    this.vanWanted = index;
    if (!this.vanBusy) void this.driveVan();
  }

  private async driveVan(): Promise<void> {
    const round = this.round;
    this.vanBusy = true;
    try {
      while (this.round === round && this.farm && this.vanWanted !== this.vanAt) {
        const farm = this.farm;
        const next = this.vanWanted;
        this.vanAt = next;
        this.rp.LAND.clear();
        const target = next === null ? undefined : farm.wt[next];
        if (target) await this.rp.LAND.van({ pos: { x: target.x, z: target.z } }, true);
      }
    } catch (err) {
      console.warn('[farm3d] van', err); // 只是動畫，不影響畫面其他部分
    } finally {
      if (this.round === round) this.vanBusy = false;
    }
  }

  /** 整座風場都在畫面裡的鏡頭：從機組排列的側面看過去。 */
  overview(): void {
    const { center, far, side } = farmSpread(this.pack.wt);
    // 側面有兩邊，選和 3D 頁原本看的方向比較接近的那一邊（背景的地景是照那個方向做的）
    const now = this.owf.cam.az;
    const az = Math.cos(side - now) >= 0 ? side : side + Math.PI;
    // 看向風場後面一點的地方：風場落在畫面中間偏下，不會留一大塊空的前景
    const back = far * 0.28;
    const at: Point = [center.x - Math.cos(az) * back, this.rp.LAND.hubY * 0.5, center.z - Math.sin(az) * back];
    const top = this.rp.LAND.hubY + LABEL_ABOVE_HUB;
    const points = this.pack.wt.flatMap(({ x, z }): Point[] => [[x, 0, z], [x, top, z]]);
    const lens = this.owf.camera.projectionMatrix.elements;
    const reach = fitDistance(points, at, az, (OVERVIEW_POLAR * Math.PI) / 180, [lens[0], lens[5]]);
    this.owf.flyCam([...at, (az * 180) / Math.PI, OVERVIEW_POLAR, reach], 2.4);
  }

  /** 鏡頭飛到一台機組前面。 */
  lookAt(index: number): void {
    const target = this.pack.wt[index];
    if (target) this.owf.flyCam([target.x, this.rp.LAND.hubY * 0.78, target.z, 35, 78, 215], 1.8);
  }

  /** 每台機組的標籤現在該放在畫面上的哪裡。 */
  labels(width: number, height: number): LabelPosition[] {
    const { projectionMatrix, matrixWorldInverse } = this.owf.camera;
    const p = projectionMatrix.elements;
    const v = matrixWorldInverse.elements;
    const y = this.rp.LAND.hubY + LABEL_ABOVE_HUB;
    return this.pack.wt.map(({ x, z }) => {
      const eye = [0, 1, 2, 3].map(r => v[r] * x + v[r + 4] * y + v[r + 8] * z + v[r + 12]);
      const clip = [0, 1, 3].map(r => p[r] * eye[0] + p[r + 4] * eye[1] + p[r + 8] * eye[2] + p[r + 12] * eye[3]);
      const [cx, cy, w] = clip;
      if (!(w > 0)) return { x: 0, y: 0, visible: false };
      const sx = ((cx / w + 1) / 2) * width;
      const sy = ((1 - cy / w) / 2) * height;
      return { x: sx, y: sy, visible: sx >= 0 && sx <= width && sy >= 0 && sy <= height };
    });
  }

  /**
   * 風現在往畫面上的哪個方向吹（度，0＝往右、順時針）；3D 頁還沒準備好時是 `null`。
   * 只看鏡頭朝哪裡，不看它在哪裡：拉近某一台時風場中心在鏡頭後面，從位置算會反過來。
   */
  windAngle(from: number): number | null {
    if (!this.rp.WAKE.Q) return null;
    const [x, z] = this.rp.WAKE.sdir(from).map(part => -part); // 往哪裡吹
    const v = this.owf.camera.matrixWorldInverse.elements;
    return (Math.atan2(-(v[1] * x + v[9] * z), v[0] * x + v[8] * z) * 180) / Math.PI;
  }

  /** 3D 頁的畫面語言。 */
  setLanguage(lang: 'zh' | 'en'): void {
    this.owf.setLang(lang);
  }

  /** 看不到 3D 的時候不畫、也不出聲。 */
  setVisible(visible: boolean): void {
    this.visible = visible;
    this.applySound();
    this.win.__NORENDER = !visible;
  }
}
