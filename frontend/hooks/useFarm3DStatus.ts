/**
 * 3D 頁能不能用（WMOM-20261229-01）：有沒有匯入、場址和目前的風場對不對得上。
 *
 * 查不到（舊的後端、網路不通）當作沒有 3D 頁：畫面維持原本的風場總覽。登出不重查（和 `useSourceGate` 一樣，
 * 免得 401 被當成登入過期）。
 */

import { useCallback, useEffect, useRef, useState } from 'react';
import { fetchFarm3DStatus, type Farm3DStatus } from '../services/farm3dService';

export interface Farm3DAvailability {
  /** `null`＝還沒查到、或沒有匯入 3D 頁。 */
  status: Farm3DStatus | null;
  /** 重新查一次（目前的風場換了）。 */
  refresh: () => void;
}

export function useFarm3DStatus(isAuthenticated: boolean): Farm3DAvailability {
  const [status, setStatus] = useState<Farm3DStatus | null>(null);
  const wasAuthenticated = useRef(isAuthenticated);
  const latest = useRef(0);

  const refresh = useCallback(() => {
    latest.current += 1;
    const mine = latest.current;
    fetchFarm3DStatus()
      .then(found => {
        if (latest.current === mine) setStatus(found.imported ? found : null);
      })
      .catch(() => {
        /* 維持原本的 */
      });
  }, []);

  useEffect(() => {
    const signedOut = wasAuthenticated.current && !isAuthenticated;
    wasAuthenticated.current = isAuthenticated;
    if (!signedOut) refresh();
    return () => {
      latest.current += 1; // 晚回來的不算
    };
  }, [isAuthenticated, refresh]);

  return { status, refresh };
}
