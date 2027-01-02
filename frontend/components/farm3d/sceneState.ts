/**
 * 3D 畫面上機組狀態的名稱、顏色與變化（WMOM-20261229-01）。
 *
 * 狀態由後端決定（`scene_state`），只看 PLC 看得到的東西；這裡不看讀值的 `status` 與故障情境。
 */

import type { SceneSnapshot, SceneState, SceneTurbine } from '../../services/farm3dService';
import type { WorkOrderResponse } from '../../services/workOrderService';
import type { Palette } from '../../theme/themes';
import type { SceneMark } from './SceneLabels';

export type Lang = 'en' | 'zh';

const NAMES: Record<SceneState, [string, string]> = {
  run: ['Producing', '發電中'],
  alarm: ['Producing, alarm', '發電中，有警報'],
  service: ['Under maintenance', '維修中'],
  trip: ['Fault stop', '故障停機'],
  grid: ['Grid stop', '電網停機'],
  storm: ['High-wind stop', '強風停機'],
  operator: ['Stopped by operator', '操作員停機'],
  wait: ['Waiting for wind / starting', '等風或起動中'],
};

/** 狀態的名稱；不認得的狀態原樣顯示。 */
export function stateName(state: SceneState, lang: Lang): string {
  const names = NAMES[state] as [string, string] | undefined;
  return names ? names[lang === 'zh' ? 1 : 0] : state;
}

/** 狀態的顏色（和 3D 頁地面光圈同一個意思：紅＝故障、琥珀＝警報、藍＝維修、灰＝不是機組的問題）。 */
export function stateColor(state: SceneState, C: Palette): string {
  switch (state) {
    case 'run':
      return C.ok;
    case 'alarm':
      return C.amber;
    case 'service':
      return C.info;
    case 'trip':
      return C.danger;
    default:
      return C.sub;
  }
}

/** 即時風場每台機組的標籤；停著的都寫出原因：電網、強風、操作員不是機組的問題。 */
export function liveMarks(turbines: SceneTurbine[], lang: Lang, C: Palette): SceneMark[] {
  return turbines.map(t => {
    const loud = t.state !== 'run' && t.state !== 'wait';
    const title = stateName(t.state, lang);
    return { id: t.turbine_id, color: stateColor(t.state, C), title, loud, note: loud ? title : undefined };
  });
}

/** 一筆畫面上的紀錄。 */
export interface SceneLogEntry {
  key: string;
  localTime: string;
  turbineId: string;
  state: SceneState;
  codes: number[];
}

/**
 * 兩次資料之間哪些機組的狀態變了（新的在前）。沒有上一次時，列出現在不在發電、也不是在等風的機組。
 */
export function sceneChanges(before: SceneSnapshot | null, now: SceneSnapshot): SceneLogEntry[] {
  const known = new Map((before?.turbines ?? []).map(t => [t.turbine_id, t.state]));
  const changed = now.turbines.filter(t => {
    const old = known.get(t.turbine_id);
    return old === undefined ? t.state !== 'run' && t.state !== 'wait' : old !== t.state;
  });
  return changed.map(t => ({
    key: `${now.time ?? ''}-${t.turbine_id}-${t.state}`,
    localTime: now.local_time ?? '',
    turbineId: t.turbine_id,
    state: t.state,
    codes: t.codes.map(c => c.code),
  }));
}

/** 風場的總和：平均風速、總功率、在發電的台數。 */
export function sceneTotals(turbines: SceneTurbine[]): { wind: number | null; power: number; producing: number } {
  const winds = turbines.map(t => t.wind_m_s).filter((w): w is number => w !== null);
  return {
    wind: winds.length ? winds.reduce((sum, w) => sum + w, 0) / winds.length : null,
    // 停機的機組自己用一點電，讀值是很小的負值；加總後低於 0 就顯示 0
    power: Math.max(0, turbines.reduce((sum, t) => sum + (t.power_mw ?? 0), 0)),
    producing: turbines.filter(t => t.state === 'run' || t.state === 'alarm').length,
  };
}

/** 服務車該去哪一台：最近開工、還在施工中的工單；沒有就是 `null`。 */
export function vanTarget(orders: WorkOrderResponse[], turbines: SceneTurbine[]): number | null {
  const working = orders
    .filter(o => o.status === 'in_progress')
    .sort((a, b) => (b.started_at ?? '').localeCompare(a.started_at ?? ''));
  for (const order of working) {
    const index = turbines.findIndex(t => t.turbine_id === order.turbine_id);
    if (index >= 0) return index;
  }
  return null;
}

/** `2026-01-05T08:30:00` → `01-05 08:30`。 */
export function shortTime(local: string | null): string {
  return local ? local.slice(5, 16).replace('T', ' ') : '—';
}
