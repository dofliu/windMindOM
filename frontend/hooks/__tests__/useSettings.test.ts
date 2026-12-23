/**
 * useSettings — baseWindSpeed 同步回歸測試（WMOM-20260718-01）。
 *
 * bug：`simChanged` 的變更偵測漏掉 `baseWindSpeed`，只改風速時不會 POST 到後端，
 * 導致 Settings 改風速對 sim 無反應。本測試守住「只改 baseWindSpeed 也要同步」。
 * 全程 mock `fetch`，零真連線。
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { type SaveResult, useSettings } from '../useSettings';
import { DataSourceType } from '../../types';
import { setAuthToken, clearAuthToken } from '../../services/authClient';

const fetchMock = vi.fn();

beforeEach(() => {
  window.localStorage.clear();
  fetchMock.mockReset();
  fetchMock.mockResolvedValue({ ok: true, json: async () => ({}) } as unknown as Response);
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

function simCall() {
  return fetchMock.mock.calls.find(c => String(c[0]).includes('/api/config/simulation'));
}

describe('useSettings — baseWindSpeed sync', () => {
  it('只改 baseWindSpeed 也會 POST /api/config/simulation（帶新風速）', () => {
    const { result } = renderHook(() => useSettings());
    const base = result.current.settings;
    const newSpeed = base.simulation.baseWindSpeed + 8;

    act(() => {
      result.current.saveSettings({
        ...base,
        simulation: { ...base.simulation, baseWindSpeed: newSpeed },
      });
    });

    const call = simCall();
    expect(call).toBeTruthy();
    const body = JSON.parse((call![1] as RequestInit).body as string);
    expect(body.baseWindSpeed).toBe(newSpeed);
  });

  it('turbineCount 改變仍會同步（未回歸）', () => {
    const { result } = renderHook(() => useSettings());
    const base = result.current.settings;
    act(() => {
      result.current.saveSettings({
        ...base,
        simulation: { ...base.simulation, turbineCount: base.simulation.turbineCount + 1 },
      });
    });
    expect(simCall()).toBeTruthy();
  });

  it('simulation 參數皆未變 → 不呼叫後端', () => {
    const { result } = renderHook(() => useSettings());
    const base = result.current.settings;
    act(() => {
      result.current.saveSettings({ ...base, simulation: { ...base.simulation } });
    });
    expect(simCall()).toBeFalsy();
  });
});

// ─── 後端有沒有套用（WMOM-20261223-02）───────────────────────────────────────
//
// 設了機組座標的風場不能改機組數（409）。以前送出去就不管結果：畫面顯示「已儲存」、瀏覽器記住沒有套用的數字，
// 而且只改風速也會送這個瀏覽器記住的機組數（預設 14），把別的台數的風場重建成 14 台。

describe('useSettings — 後端的答覆', () => {
  type Hook = { current: ReturnType<typeof useSettings> };

  async function save(result: Hook, simulation: Partial<ReturnType<typeof useSettings>['settings']['simulation']>) {
    let answer: SaveResult | undefined;
    const base = result.current.settings;
    await act(async () => {
      answer = await result.current.saveSettings({ ...base, simulation: { ...base.simulation, ...simulation } });
    });
    return answer;
  }

  const stored = () => JSON.parse(window.localStorage.getItem('windFarmAppSettings_v2') ?? 'null');

  const refuse = (detail: string) =>
    fetchMock.mockResolvedValue({ ok: false, status: 409, json: async () => ({ detail }) } as unknown as Response);

  const bodies = () => fetchMock.mock.calls.map(c => JSON.parse((c[1] as RequestInit).body as string));

  it('只改風速不送機組數；改了機組數才送', async () => {
    const { result } = renderHook(() => useSettings());
    expect(await save(result, { baseWindSpeed: 7 })).toEqual({ ok: true });
    expect(await save(result, { turbineCount: 20 })).toEqual({ ok: true });
    expect(await save(result, { turbulenceIntensity: 0.12 })).toEqual({ ok: true });
    expect(bodies()).toEqual([
      { baseWindSpeed: 7, turbulenceIntensity: 0.1 },
      { turbineCount: 20, baseWindSpeed: 7, turbulenceIntensity: 0.1 },
      { baseWindSpeed: 7, turbulenceIntensity: 0.12 },
    ]);
    expect(stored().simulation).toEqual({ turbineCount: 20, baseWindSpeed: 7, turbulenceIntensity: 0.12 });
  });

  it('被後端擋下 → 回報原因、留原本的數字；再存一次會再送', async () => {
    const { result } = renderHook(() => useSettings());
    const before = result.current.settings.simulation;
    refuse('這座風場設了 3 台機組的座標');
    const refused = { ok: false, reason: '這座風場設了 3 台機組的座標' };
    expect(await save(result, { turbineCount: 5 })).toEqual(refused);
    expect(result.current.settings.simulation).toEqual(before);
    expect(stored().simulation).toEqual(before);
    expect(await save(result, { turbineCount: 5 })).toEqual(refused);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it('連不上後端 → reason 是 null、一樣留原本的數字', async () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => undefined);
    const { result } = renderHook(() => useSettings());
    const before = result.current.settings.simulation;
    fetchMock.mockRejectedValue(new Error('down'));
    expect(await save(result, { baseWindSpeed: 9 })).toEqual({ ok: false, reason: null });
    expect(result.current.settings.simulation).toEqual(before);
    warn.mockRestore();
  });

  it('其他欄位照樣存；不是即時模擬、不是 OPC 的來源不打後端', async () => {
    const { result } = renderHook(() => useSettings());
    const base = result.current.settings;
    refuse('no');
    await act(async () => {
      await result.current.saveSettings({
        ...base,
        modbusTcp: { ...base.modbusTcp, port: 1502 },
        simulation: { ...base.simulation, turbineCount: 5 },
      });
    });
    expect(stored()).toMatchObject({ modbusTcp: { port: 1502 }, simulation: base.simulation });
    fetchMock.mockClear();
    await act(async () => {
      expect(await result.current.saveSettings({ ...base, dataSource: DataSourceType.MOCK })).toEqual({ ok: true });
    });
    expect(fetchMock).not.toHaveBeenCalled();
    expect(stored().dataSource).toBe(DataSourceType.MOCK);
  });
});

// ─── authFetch 稽核（WMOM-20260925-01）───────────────────────────────────────
//
// `POST /api/config/simulation` / `POST /api/config/datasource` 後端皆
// `require_role(SUPERVISOR)`——先前是裸 fetch，未帶 Authorization header 會被 401
// 靜默拒絕（catch 吞掉，UI 無提示）。本組鎖住 authFetch 化後 header 有正確帶入。

function authHeaderOf(init: RequestInit | undefined): string | undefined {
  return (init?.headers as Record<string, string> | undefined)?.Authorization;
}

describe('useSettings — authFetch 稽核（WMOM-20260925-01）', () => {
  afterEach(() => {
    clearAuthToken();
  });

  it('已登入 → POST /api/config/simulation 帶 Authorization header', () => {
    setAuthToken('test-token-settings');
    const { result } = renderHook(() => useSettings());
    const base = result.current.settings;
    act(() => {
      result.current.saveSettings({
        ...base,
        simulation: { ...base.simulation, baseWindSpeed: base.simulation.baseWindSpeed + 1 },
      });
    });
    const call = simCall();
    expect(call).toBeTruthy();
    expect(authHeaderOf(call![1] as RequestInit)).toBe('Bearer test-token-settings');
  });

  it('未登入 → POST /api/config/simulation 不帶 Authorization header（過渡期行為不變）', () => {
    const { result } = renderHook(() => useSettings());
    const base = result.current.settings;
    act(() => {
      result.current.saveSettings({
        ...base,
        simulation: { ...base.simulation, baseWindSpeed: base.simulation.baseWindSpeed + 1 },
      });
    });
    const call = simCall();
    expect(call).toBeTruthy();
    expect(authHeaderOf(call![1] as RequestInit)).toBeUndefined();
  });
});
