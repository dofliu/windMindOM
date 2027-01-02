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
  state: CardState;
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
  baseline_model: string;
  models: (Named & { id: string; engine: string })[];
  farms: ResearchFarm[];
  turbines: ResearchTurbine[];
  winds: (Named & { id: string; source: Source })[];
}

export type WakeWind =
  | { kind: 'year'; wind_id: string; step_deg: 5 | 2 }
  | { kind: 'steady'; direction_deg: number; speed_m_s: number; ti: number; wobble_deg: number };

export interface WakeParams {
  farm_ids: string[];
  turbine_id: string | null;
  wind: WakeWind;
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
}

export interface ModelResult {
  id: string;
  mean_mw: number;
  gwh?: number;
  loss_pct: number;
  turbine_loss_pct: number[];
  direction_loss_pct?: number[];
}

export interface WakeResult {
  yearly: boolean;
  directions_deg: number[] | null;
  farms: { id: string; turbines: number; free_mw: number; free_gwh?: number; models: ModelResult[] }[];
  comparison: { gain_pct: Record<string, number> } | null;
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
    notes: { zh: string; en: string }[];
  };
  result: WakeResult | null;
}

/** 畫在 3D 風機上的那一次結果：哪一次、哪一個排列、哪一個模型。 */
export interface SceneResult {
  run: ResearchRun;
  farm: number;
  model: string;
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

export const startRun = async (card: string, title: string, params: WakeParams): Promise<number> =>
  (await request<{ id: number }>('POST', '/runs', { card, title, params })).id;

export const rerun = async (id: number): Promise<number> =>
  (await request<{ id: number }>('POST', `/runs/${id}/rerun`)).id;

export const requestCheck = async (card: string): Promise<void> => {
  await request('POST', `/cards/${card}/check`);
};

export const deleteRun = async (id: number): Promise<void> => {
  await request('DELETE', `/runs/${id}`);
};
