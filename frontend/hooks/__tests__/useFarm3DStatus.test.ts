/** 3D 頁能不能用（WMOM-20261229-01）：沒匯入、查不到、登出。 */

import { act, cleanup, renderHook, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import * as service from '../../services/farm3dService';
import { useFarm3DStatus } from '../useFarm3DStatus';

const status = (more: Partial<service.Farm3DStatus> = {}): service.Farm3DStatus => ({
  imported: true, outdated: false, imported_at: null, site_pack: 'site.txt', turbine_count: 3, positions: [], farm_matches: false, ...more,
});
const fetchStatus = vi.spyOn(service, 'fetchFarm3DStatus');

beforeEach(() => void fetchStatus.mockReset().mockResolvedValue(status()));
afterEach(() => cleanup());

describe('useFarm3DStatus', () => {
  it('匯入過就給狀態，重新查得到新的', async () => {
    const { result } = renderHook(() => useFarm3DStatus(true));
    await waitFor(() => expect(result.current.status?.farm_matches).toBe(false));
    fetchStatus.mockResolvedValue(status({ farm_matches: true }));
    act(() => result.current.refresh());
    await waitFor(() => expect(result.current.status?.farm_matches).toBe(true));
  });

  it('沒有匯入、或後端沒有這個端點時是 null', async () => {
    fetchStatus.mockResolvedValue(status({ imported: false }));
    const { result, rerender } = renderHook(({ auth }) => useFarm3DStatus(auth), { initialProps: { auth: false } });
    await waitFor(() => expect(fetchStatus).toHaveBeenCalledTimes(1));
    fetchStatus.mockRejectedValue(new Error('404'));
    rerender({ auth: true });
    await waitFor(() => expect(fetchStatus).toHaveBeenCalledTimes(2));
    expect(result.current.status).toBeNull();
  });

  it('登出不重查（401 會被當成登入過期）', async () => {
    const { rerender } = renderHook(({ auth }) => useFarm3DStatus(auth), { initialProps: { auth: true } });
    await waitFor(() => expect(fetchStatus).toHaveBeenCalledTimes(1));
    rerender({ auth: false });
    await act(async () => {});
    expect(fetchStatus).toHaveBeenCalledTimes(1);
  });
});
