/**
 * 3D 入口的後端介面（WMOM-20261229-01）：`/api/farm3d/*`、`/farm3d/*`。
 *
 * 3D 頁本身（`/farm3d/index.html`）一律用相對網址：前端要操作內嵌框裡的頁面，兩邊必須是同一個來源——
 * 開發時由 Vite 轉給後端（`vite.config.ts`），部署時由後端或 nginx 提供。
 */

import { authFetch } from './authClient';

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? 'http://localhost:8100';

/** 3D 頁檔案的位置（同一個來源）。 */
export const PAGE_BASE = '/farm3d/';

export interface Farm3DStatus {
  imported: boolean;
  /** 用舊版的匯入工具整理的，要重新匯入一次。 */
  outdated: boolean;
  imported_at: string | null;
  /** 場址資料的檔名（在 `/farm3d/` 底下）。 */
  site_pack: string | null;
  turbine_count: number;
  positions: { lat: number; lon: number }[];
  /** 同一批座標換成公尺（東、北），原點在風場中心。 */
  positions_m: [number, number][];
  /** 兩座風場的每一台都差這麼多以內（公尺），就是同一個排列。 */
  same_place_m: number;
  /** 目前的風場就是 3D 頁的那個場址（座標相同）。 */
  farm_matches: boolean;
}

/** 這個排列（公尺，原點任意）就是 3D 頁的那個場址；和後端的 `same_layout` 同一個規則。 */
export function isSiteLayout(status: Farm3DStatus, positions: [number, number][]): boolean {
  const site = status.positions_m;
  if (site.length === 0 || site.length !== positions.length) return false;
  const centred = (points: [number, number][]) => {
    const [x, y] = [0, 1].map(i => points.reduce((sum, p) => sum + p[i], 0) / points.length);
    return points.map(p => [p[0] - x, p[1] - y]);
  };
  const [a, b] = [centred(site), centred(positions)];
  return a.every((p, i) => Math.hypot(p[0] - b[i][0], p[1] - b[i][1]) <= status.same_place_m);
}

/** 一台機組在 3D 畫面上的狀態；只由 PLC 看得到的東西決定（後端 `scene_state`）。 */
export type SceneState = 'run' | 'alarm' | 'service' | 'trip' | 'grid' | 'storm' | 'operator' | 'wait';

export interface SceneCode {
  code: number;
  level: 'A' | 'T1' | 'T2';
  text: string | null;
}

export interface SceneTurbine {
  turbine_id: string;
  state: SceneState;
  wind_m_s: number | null;
  wind_from_deg: number | null;
  power_mw: number | null;
  rotor_rpm: number | null;
  pitch_deg: number | null;
  heading_deg: number | null;
  codes: SceneCode[];
}

export interface SceneSnapshot {
  /** false＝現在沒有即時的風場（沒選來源、正在產生情境、只調閱情境、接實際的 PLC）。 */
  live: boolean;
  source: 'simulation' | null;
  farm_id: string | null;
  /** 這座風場就是 3D 頁的那個場址；不是的話不能畫上去。 */
  farm_matches: boolean;
  time: string | null;
  /** 風場當地時刻，沒有時區。 */
  local_time: string | null;
  turbines: SceneTurbine[];
}

async function detail(resp: Response, what: string): Promise<Error> {
  try {
    const body = (await resp.json()) as { detail?: unknown };
    if (typeof body.detail === 'string') return new Error(body.detail);
  } catch {
    /* 不是 JSON */
  }
  return new Error(`${what}（HTTP ${resp.status}）`);
}

/** 3D 頁匯入了沒有、場址和目前的風場對不對得上。 */
export async function fetchFarm3DStatus(): Promise<Farm3DStatus> {
  const resp = await authFetch(`${API_BASE}/api/farm3d/status`);
  if (!resp.ok) throw await detail(resp, '3D 頁的狀態查詢失敗');
  return (await resp.json()) as Farm3DStatus;
}

/** 每台機組現在的樣子。 */
export async function fetchScene(): Promise<SceneSnapshot> {
  const resp = await authFetch(`${API_BASE}/api/farm3d/live`);
  if (!resp.ok) throw await detail(resp, '3D 的即時資料查詢失敗');
  return (await resp.json()) as SceneSnapshot;
}

/**
 * 換一張看 3D 頁檔案的通行證（cookie）。內嵌框載入檔案時帶不了登入的 token，所以每次載入前先換。
 *
 * 不是 204 就是前端這一側沒有把 `/farm3d` 轉給後端——這時內嵌框會載入 App 自己，所以要先擋下來。
 */
export async function requestPagePass(): Promise<void> {
  const resp = await authFetch(`${PAGE_BASE}pass`, { method: 'POST' });
  if (resp.status !== 204) throw await detail(resp, '3D 頁打不開：網站沒有把 /farm3d 轉給後端');
}

/** 場址資料（gzip 的 JSON 再 base64）解開。 */
export async function decodePack<T>(text: string): Promise<T> {
  const bytes = Uint8Array.from(atob(text.trim()), c => c.charCodeAt(0));
  const body = new Response(bytes).body;
  if (!body) throw new Error('3D 頁的場址資料是空的');
  return JSON.parse(await new Response(body.pipeThrough(new DecompressionStream('gzip'))).text()) as T;
}

/** 讀 3D 頁的場址資料。 */
export async function fetchSitePack<T>(name: string): Promise<T> {
  const resp = await fetch(PAGE_BASE + name.split('/').map(encodeURIComponent).join('/'));
  if (!resp.ok) throw await detail(resp, '3D 頁的場址資料讀取失敗');
  return decodePack<T>(await resp.text());
}

/** 建立 3D 頁那個場址的風場（主管）；還沒切換過去。回傳新風場的 ID。 */
export async function createSiteFarm(
  name: string,
  positions: Farm3DStatus['positions'],
): Promise<string> {
  const created = await authFetch(`${API_BASE}/api/farms`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    // 3D 頁的場址是 Z72 陸域風場；機組數由座標決定
    body: JSON.stringify({ name, preset: 'z72_2mw', turbine_count: positions.length, layout: { positions } }),
  });
  if (!created.ok) throw await detail(created, '建立風場失敗');
  return ((await created.json()) as { farm: { farm_id: string } }).farm.farm_id;
}

/** 切換到這座風場；`backfillDays` 大於 0 時先補出歷史（只有第一次啟用時可以）。 */
export async function activateFarm(farmId: string, backfillDays: number): Promise<void> {
  const activated = await authFetch(`${API_BASE}/api/farms/${encodeURIComponent(farmId)}/activate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(backfillDays > 0 ? { backfill_days: backfillDays } : {}),
  });
  if (!activated.ok) throw await detail(activated, '風場建立了，但切換過去失敗');
}
