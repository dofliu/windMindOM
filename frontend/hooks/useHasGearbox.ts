/**
 * 目前風場的機型有沒有齒輪箱（WMOM-20261202-02）。
 *
 * 讀 `GET /api/config/turbine-spec` 的 `gear_ratio`：大於 1 才有齒輪箱。參考機型 Z72 是直驅，
 * 所以還沒讀到、讀不到（模擬器沒在跑、真實 SCADA）時當作沒有——齒輪箱的分數與診斷不顯示，
 * 不要把別的量測冒充成齒輪箱的讀值。
 */
import { useEffect, useState } from 'react';
import { authFetch } from '../services/authClient';

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? 'http://localhost:8100';

export function useHasGearbox(): boolean {
  const [hasGearbox, setHasGearbox] = useState(false);

  useEffect(() => {
    let cancelled = false;
    authFetch(`${API_BASE}/api/config/turbine-spec`)
      .then(r => (r.ok ? r.json() : null))
      .then((spec: { gear_ratio?: unknown } | null) => {
        if (!cancelled) setHasGearbox(typeof spec?.gear_ratio === 'number' && spec.gear_ratio > 1);
      })
      .catch(() => {
        if (!cancelled) setHasGearbox(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return hasGearbox;
}
