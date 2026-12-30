/** 3D 畫面的狀態名稱、變化紀錄、總和與服務車目標（WMOM-20261229-01）。 */

import { describe, expect, it } from 'vitest';
import type { SceneSnapshot, SceneState, SceneTurbine } from '../../../services/farm3dService';
import type { WorkOrderResponse } from '../../../services/workOrderService';
import { sceneChanges, sceneTotals, shortTime, stateName, vanTarget } from '../sceneState';

const turbine = (id: string, state: SceneState, codes: number[] = [], wind: number | null = 8, power: number | null = 1): SceneTurbine => ({
  turbine_id: id, state, wind_m_s: wind, wind_from_deg: 0, power_mw: power, rotor_rpm: 15, pitch_deg: 0, heading_deg: 0,
  codes: codes.map(code => ({ code, level: 'T1', text: null })),
});
const scene = (time: string, turbines: SceneTurbine[]): SceneSnapshot => ({
  live: true, source: 'simulation', farm_id: 'f', farm_matches: true, time, local_time: time, turbines,
});
const order = (turbine_id: string, status: string, started_at: string | null) =>
  ({ id: `${turbine_id}-${started_at}`, turbine_id, status, started_at }) as unknown as WorkOrderResponse;

describe('sceneChanges', () => {
  it('第一次只列不正常的；之後只列有變的', () => {
    const first = scene('t1', [turbine('A', 'run'), turbine('B', 'trip', [242]), turbine('C', 'wait')]);
    expect(sceneChanges(null, first).map(e => [e.turbineId, e.state, e.codes])).toEqual([['B', 'trip', [242]]]);
    const next = scene('t2', [turbine('A', 'alarm', [336]), turbine('B', 'trip', [242]), turbine('C', 'run')]);
    expect(sceneChanges(first, next).map(e => [e.turbineId, e.state])).toEqual([['A', 'alarm'], ['C', 'run']]);
    expect(sceneChanges(next, next)).toEqual([]);
  });
});

describe('sceneTotals', () => {
  it('缺值不算進平均；停機自用的負功率不會讓總和變成負的', () => {
    expect(sceneTotals([turbine('A', 'run', [], 8, 1.5), turbine('B', 'alarm', [], 10, 0.5), turbine('C', 'trip', [], null, null)])).toEqual({
      wind: 9, power: 2, producing: 2,
    });
    expect(sceneTotals([turbine('A', 'wait', [], 2, -0.01)]).power).toBe(0);
    expect(sceneTotals([])).toEqual({ wind: null, power: 0, producing: 0 });
  });
});

describe('vanTarget', () => {
  const farm = [turbine('A', 'run'), turbine('B', 'service'), turbine('C', 'service')];

  it('最近開工、還在施工中的那一張', () => {
    expect(vanTarget([order('B', 'in_progress', '2026-01-01T01'), order('C', 'in_progress', '2026-01-01T02')], farm)).toBe(2);
  });

  it('只派工、等簽核、別的風場的機組都不出車', () => {
    expect(vanTarget([order('B', 'dispatched', null), order('C', 'awaiting_signoff', 'x'), order('Z', 'in_progress', 'y')], farm)).toBeNull();
  });
});

describe('名稱與時間', () => {
  it('不認得的狀態原樣顯示', () => {
    expect(stateName('trip', 'zh')).toBe('故障停機');
    expect(stateName('trip', 'en')).toBe('Fault stop');
    expect(stateName('new' as SceneState, 'zh')).toBe('new');
  });

  it('時間只留月日時分', () => {
    expect(shortTime('2026-01-05T08:30:12')).toBe('01-05 08:30');
    expect(shortTime(null)).toBe('—');
  });
});
