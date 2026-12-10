/**
 * useRealtimeData 回歸測試 — 守護 WMOM-20260504-12 的 WS 殭屍重連洩漏修法。
 *
 * 核心情境：`ws.close()` 會非同步觸發 `onclose`；若 `onclose` 無條件
 * `setTimeout(connect, 3000)` 重連，unmount 後仍會排一條清不到的重連 timer →
 * 殭屍 WebSocket 無限累積。修法用 `disposed` 旗標 + cleanup 先解除四個 handler
 * 再 close()（雙保險）。本測試同時驗「handler 被解除」與「殭屍 onclose 不重連」。
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
// cleanup：vitest 不開 globals，RTL 不會自己在每個測試後卸載。這個檔一定要卸載——
// 掛著的 hook 會訂閱 token 變更，下一個測試換 token 時它會跟著重連、多出 WebSocket
import { renderHook, act, cleanup } from '@testing-library/react';
import {
  realtimeHello,
  realtimeWsUrl,
  useRealtimeData,
  WS_UNAUTHORIZED_CLOSE_CODE,
} from '../useRealtimeData';
import { TurbineStatus, type FaultInfo } from '../../types';
import {
  AUTH_TOKEN_STORAGE_KEY,
  setAuthToken,
  clearAuthToken,
  getAuthToken,
  onUnauthorized,
} from '../../services/authClient';

type Handler = ((ev?: unknown) => void) | null;

/** 最小 WebSocket 替身：記錄所有 instance、close 次數，並允許手動觸發 handler。 */
class MockWebSocket {
  static instances: MockWebSocket[] = [];
  static readonly CONNECTING = 0;
  static readonly OPEN = 1;
  static readonly CLOSING = 2;
  static readonly CLOSED = 3;

  url: string;
  readyState: number = MockWebSocket.CONNECTING;
  onopen: Handler = null;
  onmessage: Handler = null;
  onclose: Handler = null;
  onerror: Handler = null;
  sent: string[] = [];
  closeCalls = 0;

  constructor(url: string) {
    this.url = url;
    MockWebSocket.instances.push(this);
  }

  send(data: string): void {
    this.sent.push(data);
  }

  // 真瀏覽器 close() 後會非同步 fire onclose；這裡只記次數，onclose 由測試手動觸發
  // 以精準驗證 disposed guard 行為。
  close(): void {
    this.closeCalls++;
    this.readyState = MockWebSocket.CLOSED;
  }
}

/** 一筆通過 apiToTurbineData 的最小 turbine payload。 */
function makeReading(name: string) {
  return {
    turbineId: name,
    name,
    timestamp: '2026-05-26T00:00:00Z',
    status: 'OPERATING',
    turState: 5,
    windSpeed: 8.2,
    powerOutput: 3.1,
    rotorSpeed: 12.0,
    bladeAngle: 1.5,
    temperature: 40,
    vibration: 0.2,
    voltage: 690,
    current: 100,
    yawAngle: 180,
    gearboxTemp: 55,
    frequency: 50,
    hydraulicPressure: 200,
    history: null,
  };
}

/** 帶一個進行中故障的讀值（`activeFaults` 是答案，只給主管與管理員）。 */
function withFault(reading: ReturnType<typeof makeReading>) {
  const fault: FaultInfo = {
    scenario_id: 'converter_cooling_fault',
    turbine_id: reading.turbineId,
    name_en: 'Converter cooling fault',
    name_zh: '變頻器冷卻故障',
    severity: 0.6,
    phase: 'developing',
    tripped: false,
    active_alarms: [],
  };
  return { ...reading, activeFaults: [fault] };
}

describe('useRealtimeData WebSocket 生命週期', () => {
  beforeEach(() => {
    MockWebSocket.instances = [];
    vi.useFakeTimers();
    // jsdom 無原生 WebSocket；注入替身。
    vi.stubGlobal('WebSocket', MockWebSocket);
    // 初始 REST fetch + poll fallback 都打 fetch，給一個空陣列。
    // json 用同步回傳（hook 的 .then(res => res.json()) 會自動包 Promise），
    // 避免額外 microtask tick 讓 flush 順序隱性依賴 act() 深度。
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({ json: () => [] }),
    );
  });

  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });

  it('mount 後建立單一 WebSocket 連線', () => {
    renderHook(() => useRealtimeData());
    expect(MockWebSocket.instances).toHaveLength(1);
    expect(MockWebSocket.instances[0].url).toContain('/ws/realtime');
  });

  it('收到 message 後把 payload 映射進 turbines', () => {
    const { result } = renderHook(() => useRealtimeData());
    const ws = MockWebSocket.instances[0];

    act(() => {
      ws.readyState = MockWebSocket.OPEN;
      ws.onopen?.();
      ws.onmessage?.({ data: JSON.stringify([makeReading('WTG-01'), makeReading('WTG-02')]) });
    });

    // setTurbines 在 act() 內同步完成，毋須 waitFor（fake timer 下 waitFor 會卡住）。
    expect(result.current.turbines).toHaveLength(2);
    expect(result.current.turbines[0].name).toBe('WTG-01');
    expect(result.current.turbines[0].status).toBe(TurbineStatus.OPERATING);
    expect(ws.sent).toContain('ping');
  });

  it('unmount 解除四個 handler 並 close（不留殭屍 handler）', () => {
    const { unmount } = renderHook(() => useRealtimeData());
    const ws = MockWebSocket.instances[0];

    unmount();

    expect(ws.closeCalls).toBe(1);
    expect(ws.onopen).toBeNull();
    expect(ws.onmessage).toBeNull();
    expect(ws.onclose).toBeNull();
    expect(ws.onerror).toBeNull();
  });

  it('unmount 後即使殘留的 onclose 被觸發也不重連（disposed guard）', () => {
    // 註：原始 bug 在 React StrictMode dev 的 mount→unmount→remount 雙觸發下累積殭屍。
    // vitest 預設不啟動 StrictMode double-invoke，故本測試改以「擷取 onclose closure →
    // unmount → 手動觸發」模擬殭屍 onclose 後到。守護目標是 disposed guard 的語意
    // （unmount 後 onclose 不得重連），與雙觸發路徑語意等價；非疏漏而是刻意取捨。
    const { unmount } = renderHook(() => useRealtimeData());
    const ws = MockWebSocket.instances[0];

    // 在 cleanup 解除 handler 前先擷取 onclose 參考，模擬「殭屍 onclose 後到」。
    const capturedOnclose = ws.onclose;
    expect(capturedOnclose).toBeTypeOf('function');

    unmount();

    // 殭屍 onclose 後到 → disposed guard 應使其變成 no-op，不排重連 timer。
    act(() => {
      capturedOnclose?.();
      vi.advanceTimersByTime(10_000);
    });

    expect(MockWebSocket.instances).toHaveLength(1);
  });

  it('連線斷開（仍掛載）會在 3 秒後重連一條新連線', () => {
    renderHook(() => useRealtimeData());
    const ws = MockWebSocket.instances[0];

    act(() => {
      ws.onclose?.();
      vi.advanceTimersByTime(3000);
    });

    expect(MockWebSocket.instances).toHaveLength(2);
  });
});

// ─── authFetch 稽核（WMOM-20260925-01）───────────────────────────────────────
//
// 初始 REST fetch + WS 斷線輪詢 fallback 皆打 `GET /api/turbines`（後端
// `require_authenticated()`），先前是裸 fetch。本組鎖住兩處都已改 authFetch。

function authHeaderOf(init: RequestInit | undefined): string | undefined {
  return (init?.headers as Record<string, string> | undefined)?.Authorization;
}

describe('useRealtimeData — authFetch 稽核（WMOM-20260925-01）', () => {
  const fetchMock = vi.fn().mockResolvedValue({ json: () => [] });

  beforeEach(() => {
    MockWebSocket.instances = [];
    vi.useFakeTimers();
    vi.stubGlobal('WebSocket', MockWebSocket);
    fetchMock.mockClear();
    vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch);
  });

  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
    vi.useRealTimers();
    clearAuthToken();
  });

  it('已登入 → 初始 REST fetch 帶 Authorization header', () => {
    setAuthToken('test-token-realtime');
    renderHook(() => useRealtimeData());
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(authHeaderOf(fetchMock.mock.calls[0][1] as RequestInit | undefined)).toBe(
      'Bearer test-token-realtime',
    );
  });

  it('未登入 → 初始 REST fetch 不帶 Authorization header（過渡期行為不變）', () => {
    renderHook(() => useRealtimeData());
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(authHeaderOf(fetchMock.mock.calls[0][1] as RequestInit | undefined)).toBeUndefined();
  });

  it('已登入 → WS 斷線輪詢 fallback（5 秒）帶 Authorization header', () => {
    setAuthToken('test-token-realtime');
    renderHook(() => useRealtimeData());
    fetchMock.mockClear();
    // WS readyState 停在 CONNECTING（非 OPEN）→ 輪詢 fallback 條件成立。
    act(() => {
      vi.advanceTimersByTime(5000);
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(authHeaderOf(fetchMock.mock.calls[0][1] as RequestInit | undefined)).toBe(
      'Bearer test-token-realtime',
    );
  });
});

// ─── 即時資料的登入（WMOM-20261210-02）────────────────────────────────────────
//
// 後端強制登入時 `/ws/realtime` 要 token：瀏覽器連上之後第一則訊息送
// `{"type": "auth", "token": ...}`（token 不放網址——伺服器會把網址寫進 log）；
// 沒登入 / token 無效或到期時後端以 4401 關閉 → 和 REST 的 401 一樣清 token、導回登入，
// 重新登入之後才再連。

describe('useRealtimeData — 即時資料的登入（WMOM-20261210-02）', () => {
  beforeEach(() => {
    MockWebSocket.instances = [];
    vi.useFakeTimers();
    vi.stubGlobal('WebSocket', MockWebSocket);
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ json: () => [] }));
  });

  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
    vi.useRealTimers();
    clearAuthToken();
    onUnauthorized(null);
  });

  it('已登入 → 連上後第一則訊息送 token，網址裡沒有 token', () => {
    setAuthToken('jwt-abc');
    renderHook(() => useRealtimeData());
    const ws = MockWebSocket.instances[0];
    act(() => {
      ws.readyState = MockWebSocket.OPEN;
      ws.onopen?.();
    });
    expect(ws.sent).toEqual([JSON.stringify({ type: 'auth', token: 'jwt-abc' })]);
    expect(ws.url).not.toContain('jwt-abc');
    expect(ws.url).not.toContain('token');
  });

  it('未登入 → 送 ping（不強制登入的後端照舊）', () => {
    renderHook(() => useRealtimeData());
    const ws = MockWebSocket.instances[0];
    act(() => {
      ws.onopen?.();
    });
    expect(ws.sent).toEqual(['ping']);
  });

  it('後端拒絕前送的 error 訊息不當成讀值', () => {
    const { result } = renderHook(() => useRealtimeData());
    const ws = MockWebSocket.instances[0];
    act(() => {
      ws.onmessage?.({ data: JSON.stringify([makeReading('WTG-01')]) });
      ws.onmessage?.({ data: JSON.stringify({ type: 'error', code: 4401, message: '需要登入' }) });
    });
    expect(result.current.turbines).toHaveLength(1);
    expect(result.current.turbines[0].name).toBe('WTG-01');
  });

  it('以 4401 關閉 → 清 token、導回登入，重新登入之前不重連', () => {
    setAuthToken('expired-jwt');
    const handler = vi.fn();
    onUnauthorized(handler);
    renderHook(() => useRealtimeData());
    const ws = MockWebSocket.instances[0];

    act(() => {
      ws.onclose?.({ code: WS_UNAUTHORIZED_CLOSE_CODE });
    });
    expect(getAuthToken()).toBeNull();
    expect(handler).toHaveBeenCalledOnce();

    act(() => {
      vi.advanceTimersByTime(30_000);
    });
    expect(MockWebSocket.instances).toHaveLength(1);
    expect(handler).toHaveBeenCalledOnce();

    // 重新登入 → 馬上用新的 token 再連（不必等 3 秒的檢查）
    act(() => {
      setAuthToken('fresh-jwt');
    });
    expect(MockWebSocket.instances).toHaveLength(2);
    const second = MockWebSocket.instances[1];
    act(() => {
      second.onopen?.();
    });
    expect(second.sent).toEqual([JSON.stringify({ type: 'auth', token: 'fresh-jwt' })]);
    // 3 秒的檢查不會再多開一條
    act(() => {
      vi.advanceTimersByTime(10_000);
    });
    expect(MockWebSocket.instances).toHaveLength(2);
  });

  it('以 4401 關閉之後、重新登入之前不輪詢 REST（不會每 5 秒再彈一次登入頁）', () => {
    const fetchMock = vi.fn().mockResolvedValue({ json: () => [] });
    vi.stubGlobal('fetch', fetchMock);
    setAuthToken('expired-jwt');
    renderHook(() => useRealtimeData());
    fetchMock.mockClear(); // mount 時的那一次

    act(() => {
      MockWebSocket.instances[0].onclose?.({ code: WS_UNAUTHORIZED_CLOSE_CODE });
    });
    act(() => {
      vi.advanceTimersByTime(20_000);
    });
    expect(fetchMock).not.toHaveBeenCalled();

    // 重新登入 → 再連（新的連線還在 CONNECTING），輪詢跟著恢復
    act(() => {
      setAuthToken('fresh-jwt');
      vi.advanceTimersByTime(5000);
    });
    expect(MockWebSocket.instances).toHaveLength(2);
    expect(fetchMock).toHaveBeenCalled();
  });

  it('其他關閉碼照舊 3 秒後重連、不動登入', () => {
    setAuthToken('jwt-abc');
    const handler = vi.fn();
    onUnauthorized(handler);
    renderHook(() => useRealtimeData());
    act(() => {
      MockWebSocket.instances[0].onclose?.({ code: 1006 });
      vi.advanceTimersByTime(3000);
    });
    expect(MockWebSocket.instances).toHaveLength(2);
    expect(getAuthToken()).toBe('jwt-abc');
    expect(handler).not.toHaveBeenCalled();
  });

  // ─── 換了登入：舊的連線用的是上一個人的權限 ────────────────────────────────
  //
  // 連線只在連上時送一次 token；主管登出、員工登入之後，舊的連線照舊收主管看得到的
  // activeFaults。token 一變就要關掉舊的連線、用新的 token 重連，畫面上的答案先拿掉。

  it('換人登入 → 關掉舊的連線、馬上用新的 token 重連，畫面上的 activeFaults 先拿掉', () => {
    setAuthToken('supervisor-jwt');
    const { result } = renderHook(() => useRealtimeData());
    const first = MockWebSocket.instances[0];
    act(() => {
      first.readyState = MockWebSocket.OPEN;
      first.onopen?.();
      first.onmessage?.({ data: JSON.stringify([withFault(makeReading('WTG-01'))]) });
    });
    expect(result.current.turbines[0].activeFaults).toHaveLength(1);

    act(() => {
      setAuthToken('employee-jwt');
    });
    // 舊的連線收掉、handler 解除（之後的事件都不管）
    expect(first.closeCalls).toBe(1);
    expect(first.onmessage).toBeNull();
    expect(first.onclose).toBeNull();
    // 答案先從畫面拿掉，其他讀值留著
    expect(result.current.turbines).toHaveLength(1);
    expect(result.current.turbines[0].activeFaults).toBeUndefined();
    expect(result.current.turbines[0].name).toBe('WTG-01');
    // 新的連線用新的 token 登入
    expect(MockWebSocket.instances).toHaveLength(2);
    const second = MockWebSocket.instances[1];
    act(() => {
      second.onopen?.();
    });
    expect(second.sent).toEqual([JSON.stringify({ type: 'auth', token: 'employee-jwt' })]);
  });

  it('登出 → 用沒有 token 的連線重連；被拒（4401）時不另外彈登入頁，登入後才再連', () => {
    setAuthToken('supervisor-jwt');
    const handler = vi.fn();
    onUnauthorized(handler);
    renderHook(() => useRealtimeData());
    act(() => {
      MockWebSocket.instances[0].onopen?.();
    });

    act(() => {
      clearAuthToken(); // 按登出
    });
    expect(MockWebSocket.instances).toHaveLength(2);
    const second = MockWebSocket.instances[1];
    act(() => {
      second.onopen?.();
    });
    expect(second.sent).toEqual(['ping']);

    // 強制登入的後端拒絕：剛按了登出，不是登入失效——不彈「登入已過期」
    act(() => {
      second.onclose?.({ code: WS_UNAUTHORIZED_CLOSE_CODE });
      vi.advanceTimersByTime(30_000);
    });
    expect(handler).not.toHaveBeenCalled();
    expect(MockWebSocket.instances).toHaveLength(2);

    act(() => {
      setAuthToken('employee-jwt');
    });
    expect(MockWebSocket.instances).toHaveLength(3);
  });

  it('已經換掉的連線晚到的事件不管：讀值不進畫面、4401 不清新的 token、不多開連線', () => {
    setAuthToken('old-jwt');
    const handler = vi.fn();
    onUnauthorized(handler);
    const { result } = renderHook(() => useRealtimeData());
    const first = MockWebSocket.instances[0];
    act(() => {
      first.onopen?.();
    });
    // 換掉之前先拿住 handler，模擬事件已經排進佇列、換掉之後才到
    const lateMessage = first.onmessage;
    const lateClose = first.onclose;

    act(() => {
      setAuthToken('new-jwt');
    });
    expect(MockWebSocket.instances).toHaveLength(2);

    act(() => {
      lateMessage?.({ data: JSON.stringify([withFault(makeReading('WTG-01'))]) });
      lateClose?.({ code: WS_UNAUTHORIZED_CLOSE_CODE });
      vi.advanceTimersByTime(10_000);
    });
    expect(result.current.turbines).toHaveLength(0);
    expect(getAuthToken()).toBe('new-jwt');
    expect(handler).not.toHaveBeenCalled();
    expect(MockWebSocket.instances).toHaveLength(2);
  });

  it('token 被換掉卻沒有通知時，舊 token 被拒的 4401 也不清新的 token', () => {
    setAuthToken('old-jwt');
    const handler = vi.fn();
    onUnauthorized(handler);
    renderHook(() => useRealtimeData());
    const first = MockWebSocket.instances[0];
    act(() => {
      first.onopen?.();
    });

    // 同一個分頁直接改 localStorage：沒有 storage 事件、authClient 也不知道
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, 'new-jwt');
    act(() => {
      first.onclose?.({ code: WS_UNAUTHORIZED_CLOSE_CODE });
    });
    expect(getAuthToken()).toBe('new-jwt');
    expect(handler).not.toHaveBeenCalled();

    // 照常 3 秒後重連，用現在的 token
    act(() => {
      vi.advanceTimersByTime(3000);
    });
    expect(MockWebSocket.instances).toHaveLength(2);
    act(() => {
      MockWebSocket.instances[1].onopen?.();
    });
    expect(MockWebSocket.instances[1].sent).toEqual([
      JSON.stringify({ type: 'auth', token: 'new-jwt' }),
    ]);
  });

  it('別的分頁換了登入（storage 事件）也馬上重連', () => {
    setAuthToken('tab-a-jwt');
    renderHook(() => useRealtimeData());
    expect(MockWebSocket.instances).toHaveLength(1);

    act(() => {
      window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, 'tab-b-jwt');
      window.dispatchEvent(new StorageEvent('storage', { key: AUTH_TOKEN_STORAGE_KEY }));
    });
    expect(MockWebSocket.instances).toHaveLength(2);
    act(() => {
      MockWebSocket.instances[1].onopen?.();
    });
    expect(MockWebSocket.instances[1].sent).toEqual([
      JSON.stringify({ type: 'auth', token: 'tab-b-jwt' }),
    ]);
  });

  it('換了登入之前送出、之後才回來的 REST 讀值不用', async () => {
    let resolveFetch: (value: { json: () => unknown }) => void = () => {};
    vi.stubGlobal(
      'fetch',
      vi.fn().mockReturnValue(
        new Promise(resolve => {
          resolveFetch = resolve;
        }),
      ),
    );
    setAuthToken('supervisor-jwt');
    const { result } = renderHook(() => useRealtimeData());

    act(() => {
      clearAuthToken(); // 初始 REST 讀值還在路上就登出
    });
    await act(async () => {
      resolveFetch({ json: () => [withFault(makeReading('WTG-01'))] });
    });
    expect(result.current.turbines).toHaveLength(0);
  });

  it('卸載後不再訂閱 token 變更', () => {
    setAuthToken('jwt-abc');
    const { unmount } = renderHook(() => useRealtimeData());
    unmount();
    act(() => {
      setAuthToken('jwt-other');
    });
    expect(MockWebSocket.instances).toHaveLength(1);
  });

  it('realtimeHello：有 token 送 auth 訊息，沒有送 ping', () => {
    expect(JSON.parse(realtimeHello('t1'))).toEqual({ type: 'auth', token: 't1' });
    expect(realtimeHello(null)).toBe('ping');
    expect(realtimeHello('')).toBe('ping');
  });
});

describe('realtimeWsUrl（部署：VITE_WS_URL 設成空字串＝同一個主機）', () => {
  const page = (protocol: string, host: string) => ({ protocol, host }) as Location;

  it('沒設定時直連本機後端（開發）', () => {
    expect(realtimeWsUrl(undefined, page('http:', 'example:3100'))).toBe('ws://localhost:8100/ws/realtime');
  });

  it('設成網址時照用', () => {
    expect(realtimeWsUrl('ws://10.0.0.5:8100/ws/realtime', page('http:', 'x'))).toBe(
      'ws://10.0.0.5:8100/ws/realtime',
    );
  });

  it('空字串時用網頁的主機，https 用 wss', () => {
    expect(realtimeWsUrl('', page('http:', '192.168.1.20:3100'))).toBe('ws://192.168.1.20:3100/ws/realtime');
    expect(realtimeWsUrl('', page('https:', 'farm.example.org'))).toBe('wss://farm.example.org/ws/realtime');
  });
});
