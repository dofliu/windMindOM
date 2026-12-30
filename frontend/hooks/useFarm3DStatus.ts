/**
 * 3D 頁能不能用（WMOM-20261229-01）：有沒有匯入、場址和目前的風場對不對得上。
 *
 * 查不到（舊的後端、網路不通）當作沒有 3D 頁：畫面維持原本的風場總覽。登出不重查（和 `useSourceGate` 一樣，
 * 免得 401 被當成登入過期）。
 */

import { useEffect, useRef, useState } from 'react';
import { fetchFarm3DStatus, type Farm3DStatus } from '../services/farm3dService';

/** `null`＝還沒查到、或沒有匯入 3D 頁。 */
export function useFarm3DStatus(isAuthenticated: boolean): Farm3DStatus | null {
  const [status, setStatus] = useState<Farm3DStatus | null>(null);
  const wasAuthenticated = useRef(isAuthenticated);

  useEffect(() => {
    const signedOut = wasAuthenticated.current && !isAuthenticated;
    wasAuthenticated.current = isAuthenticated;
    let stopped = false; // 晚回來的不算
    if (!signedOut) {
      fetchFarm3DStatus()
        .then(found => {
          if (!stopped) setStatus(found.imported ? found : null);
        })
        .catch(() => {
          /* 維持原本的 */
        });
    }
    return () => {
      stopped = true;
    };
  }, [isAuthenticated]);

  return status;
}
