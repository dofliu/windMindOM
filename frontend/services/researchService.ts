/**
 * 研究台的後端介面（WMOM-20270102-01）：`/api/research/*`。
 *
 * 一次實驗送出後在伺服器排隊計算，結果用編號取回；每次都留著完整的輸入，可以重跑或下載。
 */

import { authFetch } from './authClient';

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? 'http://localhost:8100';

export interface Named {
  name_zh: string;
  name_en: string;
}

export interface Source {
  text: string;
  url: string | null;
  license: string | null;
}

/** ready＝兩關都過、可以做；teaching＝只能比較；unchecked＝目前的版本還沒檢查；failed＝檢查沒過。 */
export type CardState = 'ready' | 'teaching' | 'unchecked' | 'failed';
export type RunStatus = 'queued' | 'running' | 'done' | 'failed';

export interface CheckRow extends Named {
  id: string;
  worst_pct: number;
  limit_pct: number;
  passed: boolean;
}

export interface ResearchCard extends Named {
  id: string;
  question_zh: string;
  question_en: string;
  /** 檢查的範圍：比過什麼、沒比過什麼。 */
  scope_zh: string;
  scope_en: string;
  state: CardState;
  /** 報一個數字時用哪個模型；null＝沒有基準，只報範圍。 */
  baseline_model: string | null;
  check: {
    status: RunStatus;
    created_at: string;
    error: string | null;
    result: { checks: CheckRow[] } | null;
  } | null;
}

export interface ResearchFarm extends Named {
  id: string;
  turbines: number;
  /** 這座風場原本的機型與風；null＝要自己選。 */
  turbine: string | null;
  wind: string | null;
  /** 沿著整排吹的風向（度）；null＝任何風向都沒有一台在別台的尾流裡。 */
  row_direction_deg: number | null;
  source: Source;
}

export interface ResearchTurbine extends Named {
  id: string;
  rated_kw: number;
  rotor_diameter_m: number;
  /** false＝曲線沒有公開的出處，結果只能當示範。 */
  citable: boolean;
  source: Source;
}

export interface ResearchOverview {
  cards: ResearchCard[];
  engines: { id: string; versions: Record<string, string> | null; error: string | null }[];
  models: (Named & { id: string; engine: string })[];
  farms: ResearchFarm[];
  turbines: ResearchTurbine[];
  winds: (Named & { id: string; source: Source })[];
}

export interface SteadyWind {
  kind: 'steady';
  direction_deg: number;
  speed_m_s: number;
  ti: number;
  wobble_deg: number;
}

export type WakeWind = { kind: 'year'; wind_id: string; step_deg: 5 | 2 } | SteadyWind;

export interface WakeParams {
  farm_ids: string[];
  turbine_id: string | null;
  wind: WakeWind;
}

/** 轉開哪幾台：front＝每一排最上風的；all＝每一台下風還有別台的。 */
export type Turned = 'front' | 'all';

export interface YawParams {
  farm_id: string;
  turbine_id: string | null;
  wind: SteadyWind;
  turned: Turned;
  /** 轉開的那一台自己少發多少：功率隨 cos 的幾次方下降。 */
  power_exponent: number;
}

/** 實際算的風：填的那幾個數字，全年的再加上名稱、出處與各扇區的機率（第一個是正北，順時針）。 */
export type RunWind = WakeWind & Partial<Named> & { source?: Source; sector_probability?: number[] };

export interface RunSummary {
  id: number;
  card: string;
  title: string;
  status: RunStatus;
  created_at: string;
  created_by: string | null;
  rerun_of: number | null;
  seconds: number | null;
  error: string | null;
  farms: (Named & { id: string })[];
  turbine: Named & { id: string; citable: boolean };
  wind: RunWind;
  /** 每座風場、每個模型的尾流損失（%）；還沒算完是 null。 */
  losses_pct: Record<string, number>[] | null;
  /** 偏航卡：先看的那個角度，每個模型的整座風場多發多少（%）；any_gain＝有沒有哪個模型、哪個角度算出多發。 */
  yaw?: { angle_deg: number; agreed: boolean; any_gain: boolean; gain_pct: Record<string, number> };
}

export interface ModelResult {
  id: string;
  mean_mw: number;
  gwh?: number;
  loss_pct: number;
  turbine_loss_pct: number[];
  direction_loss_pct?: number[];
}

/** 偏航卡一個模型的答案：每個角度一個值（和 `inputs.yaw.angles_deg` 同順序），負的是少發。 */
export interface YawModel {
  id: string;
  gain_pct: number[];
  /** 轉開的那幾台合計，和它們自己對準風時比。 */
  turned_change_pct: number[];
  /** 每個角度、每一台多發多少（kW）。 */
  turbine_change_kw: number[][];
}

export interface YawResult {
  /** 先看的角度；從上往下看，順時針為正。 */
  angle_deg: number;
  /** 這個角度每個模型都說整座風場會多發。 */
  agreed: boolean;
  models: YawModel[];
}

export interface WakeResult {
  yearly: boolean;
  directions_deg: number[] | null;
  farms: { id: string; turbines: number; free_mw: number; free_gwh?: number; models: ModelResult[] }[];
  comparison: { gain_pct: Record<string, number> } | null;
  /** 只有偏航卡有；這時 `farms` 是全部對準風的那一次。 */
  yaw?: YawResult;
  /** 重跑時和原來那一次的比對。 */
  same_as?: { id: number; identical: boolean | null; difference: number | null; same_versions: boolean | null };
}

export interface ResearchRun {
  id: number;
  card: string;
  title: string;
  status: RunStatus;
  created_at: string;
  created_by: string | null;
  rerun_of: number | null;
  seconds: number | null;
  error: string | null;
  versions: Record<string, Record<string, string>> | null;
  inputs: {
    farms: (Named & { id: string; positions_m: [number, number][]; source: Source })[];
    turbine: Named & { id: string; rotor_diameter_m: number; rated_kw: number; citable: boolean; source: Source };
    wind: RunWind;
    models: string[];
    /** 只有偏航卡有；`turned` 是轉開的那幾台，從 0 起算。 */
    yaw?: { angles_deg: number[]; turned: number[]; which: Turned; power_exponent: number };
    notes: { zh: string; en: string }[];
  };
  result: WakeResult | null;
}

/** 畫在 3D 風機上的那一次結果：哪一次、哪一個排列、哪一個模型（偏航卡再加哪一個角度）。 */
export interface SceneResult {
  run: ResearchRun;
  farm: number;
  model: string;
  angle?: number;
  /** 模型的名稱。 */
  models: (Named & { id: string })[];
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const init: RequestInit = { method };
  if (body !== undefined) {
    init.headers = { 'Content-Type': 'application/json' };
    init.body = JSON.stringify(body);
  }
  const resp = await authFetch(`${API_BASE}/api/research${path}`, init);
  const data = (await resp.json().catch(() => null)) as (T & { detail?: unknown }) | null;
  if (!resp.ok || data === null) {
    const detail = data?.detail;
    throw new Error(typeof detail === 'string' ? detail : detail ? JSON.stringify(detail) : `HTTP ${resp.status}`);
  }
  return data;
}

export const fetchOverview = (): Promise<ResearchOverview> => request('GET', '');

export const fetchRuns = async (): Promise<RunSummary[]> =>
  (await request<{ runs: RunSummary[] }>('GET', '/runs')).runs;

export const fetchRun = (id: number): Promise<ResearchRun> => request('GET', `/runs/${id}`);

export const startRun = async (card: string, title: string, params: WakeParams | YawParams): Promise<number> =>
  (await request<{ id: number }>('POST', '/runs', { card, title, params })).id;

export const rerun = async (id: number): Promise<number> =>
  (await request<{ id: number }>('POST', `/runs/${id}/rerun`)).id;

export const requestCheck = async (card: string): Promise<void> => {
  await request('POST', `/cards/${card}/check`);
};

export const deleteRun = async (id: number): Promise<void> => {
  await request('DELETE', `/runs/${id}`);
};
