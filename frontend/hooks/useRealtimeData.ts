import { useState, useEffect, useCallback, useRef } from 'react';
import { type TurbineData, TurbineStatus, type FaultInfo } from '../types';
import {
  authFetch,
  getAuthToken,
  handleUnauthorized,
  onAuthTokenChange,
} from '../services/authClient';

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? 'http://localhost:8100';
const WS_ENV = import.meta.env.VITE_WS_URL as string | undefined;

/**
 * 即時資料的 WebSocket 位址。
 *
 * - 沒設 ``VITE_WS_URL``（開發時 ``npm run dev``）：直連本機後端 ``ws://localhost:8100``。
 * - 設成網址：用那個網址。
 * - 設成空字串（部署時經反向代理，前端與後端同一個網址）：和網頁同一個主機的 ``/ws/realtime``，
 *   網頁是 https 時用 wss。``VITE_API_BASE`` 也是同樣的規則（空字串＝同一個主機的 ``/api``）。
 */
export function realtimeWsUrl(env: string | undefined = WS_ENV, page: Location = window.location): string {
  if (env === undefined) return 'ws://localhost:8100/ws/realtime';
  if (env) return env;
  const scheme = page.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${scheme}//${page.host}/ws/realtime`;
}

/** 後端以這個碼關閉＝沒登入 / token 無效或到期（`server/realtime_access.py`，WMOM-20261210-02）。 */
export const WS_UNAUTHORIZED_CLOSE_CODE = 4401;

/**
 * 連上之後的第一則訊息：有登入就送 token（`{"type": "auth", "token": ...}`），沒有就送 `ping`。
 *
 * 登入的 token 不放進網址：伺服器會把 WebSocket 的網址（含查詢字串）寫進 log。後端強制登入時
 * 驗這則訊息；不強制登入時後端不看它。
 */
export function realtimeHello(token: string | null): string {
  return token ? JSON.stringify({ type: 'auth', token }) : 'ping';
}

export interface ApiTurbineReading {
  turbineId: string;
  name: string;
  timestamp: string;
  status: string;
  turState: number;
  windSpeed: number;
  powerOutput: number;
  rotorSpeed: number;
  bladeAngle: number;
  temperature: number;
  vibration: number;
  voltage: number;
  current: number;
  yawAngle: number;
  gearboxTemp: number;
  frequency: number | null;
  hydraulicPressure: number | null;
  history: { time: number; power: number }[] | null;
  // Extended SCADA fields
  genPower?: number;
  genSpeed?: number;
  genStatorTemp1?: number;
  genAirTemp1?: number;
  genBearingTemp1?: number;
  bladeAngle1?: number;
  bladeAngle2?: number;
  bladeAngle3?: number;
  rotorTemp?: number;
  hubCabinetTemp?: number;
  rotorLocked?: number;
  brakeActive?: number;
  cnvCabinetTemp?: number;
  cnvDcVoltage?: number;
  cnvGridPower?: number;
  cnvGenFreq?: number;
  cnvGenPower?: number;
  igctWaterCond?: number;
  igctWaterPres1?: number;
  igctWaterPres2?: number;
  igctWaterTemp?: number;
  transformerTemp?: number;
  windDirection?: number;
  outsideTemp?: number;
  nacelleTemp?: number;
  nacelleCabTemp?: number;
  vibrationX?: number;
  vibrationY?: number;
  yawError?: number;
  yawBrakePressure?: number;
  cableWindup?: number;
  // Electrical response
  reactivePower?: number;
  powerFactor?: number;
  apparentPower?: number;
  freqWattDerate?: number;
  inertiaPower?: number;
  converterMode?: number;
  rideThroughBand?: number;
  // Vibration spectral bands
  vibBand1pX?: number;
  vibBand1pY?: number;
  vibBand3pX?: number;
  vibBand3pY?: number;
  vibBandGearX?: number;
  vibBandGearY?: number;
  vibBandHfX?: number;
  vibBandHfY?: number;
  vibBandBbX?: number;
  vibBandBbY?: number;
  vibCrestFactor?: number;
  vibKurtosis?: number;
  // Vibration alarm thresholds (Operating point dependent)
  vibAlarm1p?: number;
  vibAlarm3p?: number;
  vibAlarmGear?: number;
  vibAlarmHf?: number;
  vibAlarmBb?: number;
  vibAlarmOverall?: number;
  vibThresh1pWarn?: number;
  vibThresh1pAlrm?: number;
  // Structural load & fatigue (New Cloud Standard)
  towerFaMoment?: number;
  towerSsMoment?: number;
  bladeFlapMoment?: number;
  bladeEdgeMoment?: number;
  delTowerFa?: number;
  delTowerSs?: number;
  delBladeFlap?: number;
  delBladeEdge?: number;
  damageTowerFa?: number;
  damageTowerSs?: number;
  damageBladeFlap?: number;
  damageBladeEdge?: number;
  productionHours?: number;
  activeFaults?: FaultInfo[];
  scadaTags?: Record<string, number>;
}

function mapStatus(status: string): TurbineStatus {
  switch (status) {
    case 'OPERATING': return TurbineStatus.OPERATING;
    case 'IDLE': return TurbineStatus.IDLE;
    case 'FAULT': return TurbineStatus.FAULT;
    case 'OFFLINE': return TurbineStatus.OFFLINE;
    default: return TurbineStatus.IDLE;
  }
}

/**
 * 把後端 TurbineReading 轉成前端 `TurbineData`（沿用 index+1 當 `id`，供其餘畫面/選取邏輯用）。
 *
 * 匯出供 `useScenarioMountData`（PR C Phase 1，WMOM-20260926-03）重用——情境掛載端點
 * `GET /api/scenarios/{id}/turbines` 回傳格式對齊即時 `GET /api/turbines`（同一份
 * `ApiTurbineReading` 形狀），避免重複維護這份龐大的欄位對應表。
 */
export function apiToTurbineData(api: ApiTurbineReading, index: number): TurbineData {
  return {
    id: index + 1,
    name: api.name,
    status: mapStatus(api.status),
    turState: api.turState,
    powerOutput: api.powerOutput,
    windSpeed: api.windSpeed,
    rotorSpeed: api.rotorSpeed,
    bladeAngle: api.bladeAngle,
    temperature: api.temperature,
    vibration: api.vibration,
    voltage: api.voltage,
    current: api.current,
    history: api.history || [],
    // Extended fields
    genPower: api.genPower,
    genSpeed: api.genSpeed,
    genStatorTemp1: api.genStatorTemp1,
    genAirTemp1: api.genAirTemp1,
    genBearingTemp1: api.genBearingTemp1,
    bladeAngle1: api.bladeAngle1,
    bladeAngle2: api.bladeAngle2,
    bladeAngle3: api.bladeAngle3,
    rotorTemp: api.rotorTemp,
    hubCabinetTemp: api.hubCabinetTemp,
    rotorLocked: api.rotorLocked,
    brakeActive: api.brakeActive,
    cnvCabinetTemp: api.cnvCabinetTemp,
    cnvDcVoltage: api.cnvDcVoltage,
    cnvGridPower: api.cnvGridPower,
    cnvGenFreq: api.cnvGenFreq,
    cnvGenPower: api.cnvGenPower,
    igctWaterCond: api.igctWaterCond,
    igctWaterPres1: api.igctWaterPres1,
    igctWaterPres2: api.igctWaterPres2,
    igctWaterTemp: api.igctWaterTemp,
    transformerTemp: api.transformerTemp,
    windDirection: api.windDirection,
    outsideTemp: api.outsideTemp,
    nacelleTemp: api.nacelleTemp,
    nacelleCabTemp: api.nacelleCabTemp,
    vibrationX: api.vibrationX,
    vibrationY: api.vibrationY,
    yawError: api.yawError,
    yawBrakePressure: api.yawBrakePressure,
    cableWindup: api.cableWindup,
    // Electrical response
    reactivePower: api.reactivePower,
    powerFactor: api.powerFactor,
    apparentPower: api.apparentPower,
    freqWattDerate: api.freqWattDerate,
    inertiaPower: api.inertiaPower,
    converterMode: api.converterMode,
    rideThroughBand: api.rideThroughBand,
    // Vibration spectral bands
    vibBand1pX: api.vibBand1pX,
    vibBand1pY: api.vibBand1pY,
    vibBand3pX: api.vibBand3pX,
    vibBand3pY: api.vibBand3pY,
    vibBandGearX: api.vibBandGearX,
    vibBandGearY: api.vibBandGearY,
    vibBandHfX: api.vibBandHfX,
    vibBandHfY: api.vibBandHfY,
    vibBandBbX: api.vibBandBbX,
    vibBandBbY: api.vibBandBbY,
    vibCrestFactor: api.vibCrestFactor,
    vibKurtosis: api.vibKurtosis,
    // Vibration alarm thresholds
    vibAlarm1p: api.vibAlarm1p,
    vibAlarm3p: api.vibAlarm3p,
    vibAlarmGear: api.vibAlarmGear,
    vibAlarmHf: api.vibAlarmHf,
    vibAlarmBb: api.vibAlarmBb,
    vibAlarmOverall: api.vibAlarmOverall,
    vibThresh1pWarn: api.vibThresh1pWarn,
    vibThresh1pAlrm: api.vibThresh1pAlrm,
    // Structural load & fatigue (New Standard)
    towerFaMoment: api.towerFaMoment,
    towerSsMoment: api.towerSsMoment,
    bladeFlapMoment: api.bladeFlapMoment,
    bladeEdgeMoment: api.bladeEdgeMoment,
    delTowerFa: api.delTowerFa,
    delTowerSs: api.delTowerSs,
    delBladeFlap: api.delBladeFlap,
    delBladeEdge: api.delBladeEdge,
    damageTowerFa: api.damageTowerFa,
    damageTowerSs: api.damageTowerSs,
    damageBladeFlap: api.damageBladeFlap,
    damageBladeEdge: api.damageBladeEdge,
    productionHours: api.productionHours,
    activeFaults: api.activeFaults,
    scadaTags: api.scadaTags,
  };
}

export const useRealtimeData = () => {
  const [turbines, setTurbines] = useState<TurbineData[]>([]);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Initial REST fetch
  useEffect(() => {
    let cancelled = false;
    const token = getAuthToken();
    authFetch(`${API_BASE}/api/turbines`)
      .then(res => res.json())
      .then((data: ApiTurbineReading[]) => {
        // 回來之前換了登入：這是上一個身分看得到的讀值，不用（WMOM-20261210-02）
        if (!cancelled && getAuthToken() === token) setTurbines(data.map(apiToTurbineData));
      })
      .catch(err => {
        console.warn('[useRealtimeData] Initial fetch failed, will retry via WebSocket:', err.message);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // WebSocket connection
  useEffect(() => {
    // disposed 標記 effect 是否已卸載。關鍵：ws.close() 會非同步觸發 onclose，
    // 若 onclose 無條件 setTimeout(connect) 重連，卸載後仍會排程一條重連，產生
    // 沒有人清理的「殭屍 WebSocket」；React 18 Strict Mode dev 的 mount→unmount→mount
    // 雙觸發會讓殭屍持續累積（每條都在每次 push 呼叫 setTurbines），即觀察到的
    // dev 環境記憶體 / CPU 緩慢成長。disposed guard + 卸載時解除 handler 即根治。
    let disposed = false;
    // 後端以 4401 拒絕之後在等登入：記的是那時候的 token（處理完一定是 null——帶了 token
    // 被拒會清掉，沒帶就本來沒有），token 換成別的值才再連；undefined＝沒有在等。
    let rejectedToken: string | null | undefined;

    const waitingForLogin = (): boolean =>
      rejectedToken !== undefined && getAuthToken() === rejectedToken;

    function clearReconnectTimer() {
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
        reconnectTimerRef.current = null;
      }
    }

    function scheduleReconnect() {
      clearReconnectTimer();
      reconnectTimerRef.current = setTimeout(() => {
        reconnectTimerRef.current = null;
        if (disposed) return;
        if (waitingForLogin()) {
          // 還沒登入：不連（連了也會被拒），3 秒後再看。登入時下面的 token listener
          // 會馬上重連，這裡只是它漏掉時（例如同一個分頁直接改 localStorage）的後備
          scheduleReconnect();
          return;
        }
        rejectedToken = undefined;
        connect();
      }, 3000);
    }

    /** 收掉目前的連線：先解除 handler 再 close，它之後的事件一律不管（不會排重連）。 */
    function dropConnection() {
      const ws = wsRef.current;
      if (!ws) return;
      ws.onopen = null;
      ws.onmessage = null;
      ws.onclose = null;
      ws.onerror = null;
      ws.close();
      wsRef.current = null;
    }

    /** 換了登入：關掉用舊 token 登入的連線，馬上用現在的 token 重連。 */
    function reconnectNow() {
      clearReconnectTimer();
      rejectedToken = undefined;
      dropConnection();
      connect();
    }

    function connect() {
      if (disposed) return;
      const url = realtimeWsUrl();
      const ws = new WebSocket(url);
      wsRef.current = ws;
      // 這條連線拿來登入的 token（連上時送出）
      let sentToken: string | null = getAuthToken();
      // 已經被換掉的連線（換了登入、卸載）晚到的事件一律不管：
      // 舊身分的讀值不能再進畫面，它被拒的 4401 也不能清掉新的登入
      const stale = (): boolean => disposed || wsRef.current !== ws;

      ws.onopen = () => {
        if (stale()) return;
        console.log('[WS] Connected to', url);
        sentToken = getAuthToken();
        ws.send(realtimeHello(sentToken));
      };

      ws.onmessage = (event) => {
        if (stale()) return;
        try {
          const data: unknown = JSON.parse(event.data);
          // 讀值是陣列；後端拒絕連線前送的 {"type": "error"} 不是（接著就會以 4401 關閉）
          if (!Array.isArray(data)) return;
          setTurbines((data as ApiTurbineReading[]).map(apiToTurbineData));
        } catch (e) {
          // ignore parse errors
        }
      };

      ws.onclose = (event?: CloseEvent) => {
        if (stale()) return; // 卸載後不再重連，避免殭屍 WebSocket
        wsRef.current = null;
        if (event?.code === WS_UNAUTHORIZED_CLOSE_CODE && getAuthToken() === sentToken) {
          // 用的就是現在的 token 還被拒＝沒登入 / 登入失效。先記下在等登入，
          // 再清 token（清的時候 token listener 會被叫到，它看到在等登入就不重連）
          rejectedToken = null;
          if (sentToken !== null) {
            // 帶了 token 被拒＝登入失效：和 REST 的 401 一樣清 token、導回登入
            console.log('[WS] 登入失效（4401），重新登入後再連線');
            handleUnauthorized();
          } else {
            // 沒登入（剛按了登出也是）：不另外彈登入頁，登入之後再連
            console.log('[WS] 需要登入（4401），登入後再連線');
          }
        } else {
          // 其他關閉碼；或 4401 但 token 已經換了（舊 token 被拒）：不動現在的登入，照常重連
          console.log('[WS] Disconnected, reconnecting in 3s...');
        }
        scheduleReconnect();
      };

      ws.onerror = () => {
        if (stale()) return;
        ws.close();
      };
    }

    connect();

    // 換了登入（登出、換人登入、別的分頁）：舊的連線照舊收上一個人看得到的讀值
    //（主管登出、員工登入之後還收得到 activeFaults）——馬上關掉、用新的 token 重連。
    // 畫面上的 activeFaults 先拿掉：新的身分不一定看得到，看得到的話新連線的下一批讀值會帶回來
    const stopListening = onAuthTokenChange(() => {
      if (disposed) return;
      if (waitingForLogin()) return; // 自己處理登入失效時清掉的 token：繼續等登入
      setTurbines(prev =>
        prev.some(t => t.activeFaults !== undefined)
          ? prev.map(t => (t.activeFaults === undefined ? t : { ...t, activeFaults: undefined }))
          : prev,
      );
      reconnectNow();
    });

    // Also poll REST as fallback every 5s
    const pollInterval = setInterval(() => {
      if (disposed) return;
      // 被以 4401 拒絕、還沒重新登入：REST 也會是 401（每 5 秒再彈一次登入頁），登入之後再輪詢
      if (waitingForLogin()) return;
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
        const token = getAuthToken();
        authFetch(`${API_BASE}/api/turbines`)
          .then(res => res.json())
          .then((data: ApiTurbineReading[]) => {
            // 回來之前換了登入：這是上一個身分看得到的讀值，不用
            if (!disposed && getAuthToken() === token) setTurbines(data.map(apiToTurbineData));
          })
          .catch(() => {});
      }
    }, 5000);

    return () => {
      disposed = true;
      stopListening();
      clearReconnectTimer();
      clearInterval(pollInterval);
      // 先解除 handler 再 close：避免 close() 觸發的 onclose 重新排程重連
      dropConnection();
    };
  }, []);

  const updateTurbineStatus = useCallback((turbineId: number, newStatus: TurbineStatus) => {
    setTurbines(prev => prev.map(t => t.id === turbineId ? { ...t, status: newStatus } : t));
  }, []);

  return { turbines, updateTurbineStatus };
};
