/** 運維模式的即時資料（WMOM-20261229-01）：間隔、停止、錯誤、換風場。 */

import { act, cleanup, renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import * as service from '../../../services/farm3dService';
import { workOrderApi } from '../../../services/workOrderService';
import { ORDER_INTERVAL_MS, SCENE_INTERVAL_MS, useLiveScene } from '../useLiveScene';

const scene = (more: Partial<service.SceneSnapshot> = {}, state: service.SceneState = 'run'): service.SceneSnapshot => ({
  live: true, source: 'simulation', farm_id: 'f1', farm_matches: true, time: 't', local_time: 't',
  turbines: [{ turbine_id: 'A', state, wind_m_s: 8, wind_from_deg: 0, power_mw: 1, rotor_rpm: 1, pitch_deg: 0, heading_deg: 0, codes: [] }],
  ...more,
});
const fetchScene = vi.spyOn(service, 'fetchScene');
const list = vi.spyOn(workOrderApi, 'list');
const tick = (ms: number) => act(async () => void (await vi.advanceTimersByTimeAsync(ms)));

beforeEach(() => {
  vi.useFakeTimers();
  fetchScene.mockReset().mockResolvedValue(scene());
  list.mockReset().mockResolvedValue({ items: [], total: 0 } as unknown as Awaited<ReturnType<typeof workOrderApi.list>>);
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

describe('useLiveScene', () => {
  it('關著時什麼都不讀；打開後照間隔讀，關掉就停', async () => {
    const { rerender, result } = renderHook(({ on }) => useLiveScene(on), { initialProps: { on: false } });
    await tick(10_000);
    expect(fetchScene).not.toHaveBeenCalled();
    rerender({ on: true });
    await tick(0);
    expect(result.current.scene?.farm_id).toBe('f1');
    await tick(SCENE_INTERVAL_MS * 2);
    expect(fetchScene).toHaveBeenCalledTimes(3);
    expect(list).toHaveBeenCalledTimes(1);
    await tick(ORDER_INTERVAL_MS);
    expect(list).toHaveBeenCalledTimes(2);
    expect(list).toHaveBeenLastCalledWith({ farm_id: 'f1', only_open: true, limit: 200 });
    const read = fetchScene.mock.calls.length;
    rerender({ on: false });
    await tick(10_000);
    expect(fetchScene).toHaveBeenCalledTimes(read);
  });

  it('上一次還沒回來就不送下一次', async () => {
    fetchScene.mockReturnValue(new Promise(() => {}));
    renderHook(() => useLiveScene(true));
    await tick(20_000);
    expect(fetchScene).toHaveBeenCalledTimes(1);
  });

  it('讀不到時留著上一次的畫面並說明，恢復後訊息消失', async () => {
    const { result } = renderHook(() => useLiveScene(true));
    await tick(0);
    fetchScene.mockRejectedValueOnce(new Error('斷線'));
    await tick(SCENE_INTERVAL_MS);
    expect(result.current.error).toBe('斷線');
    expect(result.current.scene?.live).toBe(true);
    await tick(SCENE_INTERVAL_MS);
    expect(result.current.error).toBeNull();
  });

  it('狀態變了記一筆；換了風場重新開始記', async () => {
    const { result } = renderHook(() => useLiveScene(true));
    await tick(0);
    expect(result.current.log).toEqual([]);
    fetchScene.mockResolvedValue(scene({ time: 't2' }, 'trip'));
    await tick(SCENE_INTERVAL_MS * 3);
    expect(result.current.log.map(e => e.state)).toEqual(['trip']);
    fetchScene.mockResolvedValue(scene({ farm_id: 'f2' }));
    await tick(SCENE_INTERVAL_MS);
    expect(result.current.log).toEqual([]);
  });

  it('換了風場，還沒讀到新的工單之前不拿舊的（機組編號會一樣）', async () => {
    list.mockResolvedValue({ items: [{ id: 'o1' }], total: 1 } as unknown as Awaited<ReturnType<typeof workOrderApi.list>>);
    const { result } = renderHook(() => useLiveScene(true));
    await tick(0);
    expect(result.current.orders).toHaveLength(1);
    list.mockRejectedValue(new Error('讀不到'));
    fetchScene.mockResolvedValue(scene({ farm_id: 'f2' }));
    await tick(SCENE_INTERVAL_MS + ORDER_INTERVAL_MS);
    expect(result.current.orders).toEqual([]);
  });

  it('沒有即時的風場時不讀工單', async () => {
    fetchScene.mockResolvedValue({ live: false, source: null, farm_id: null, farm_matches: false, time: null, local_time: null, turbines: [] });
    renderHook(() => useLiveScene(true));
    await tick(10_000);
    expect(list).not.toHaveBeenCalled();
  });
});
