/**
 * authClient 單元測試（WMOM-20260716-05f）。
 *
 * 全程 mock `global.fetch` + 用 jsdom `window.localStorage`，零真連線、零新依賴
 * （與 mockUsers.test / knowledgeService.test 同精神：純邏輯層）。
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import {
  AUTH_TOKEN_STORAGE_KEY,
  getAuthToken,
  setAuthToken,
  clearAuthToken,
  isLoggedIn,
  authHeaders,
  authFetch,
  authApi,
  onUnauthorized,
  handleUnauthorized,
  onAuthTokenChange,
} from '../authClient';

const fetchMock = vi.fn();

function mockResp(status: number, body: unknown = {}): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as unknown as Response;
}

beforeEach(() => {
  window.localStorage.clear();
  onUnauthorized(null);
  fetchMock.mockReset();
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('token 存取', () => {
  it('set / get / clear round-trip', () => {
    expect(getAuthToken()).toBeNull();
    expect(isLoggedIn()).toBe(false);

    setAuthToken('tok123');
    expect(getAuthToken()).toBe('tok123');
    expect(isLoggedIn()).toBe(true);
    expect(window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)).toBe('tok123');

    clearAuthToken();
    expect(getAuthToken()).toBeNull();
    expect(isLoggedIn()).toBe(false);
  });
});

// 即時資料的 WebSocket 只在連上時送一次 token，換了登入要靠這個通知重連（WMOM-20261210-02）
describe('onAuthTokenChange', () => {
  it('登入、換人、登出都通知；值沒變不通知', () => {
    const listener = vi.fn();
    const stop = onAuthTokenChange(listener);

    setAuthToken('a');
    expect(listener).toHaveBeenCalledTimes(1);
    setAuthToken('a'); // 同一個 token 重存
    expect(listener).toHaveBeenCalledTimes(1);
    setAuthToken('b');
    expect(listener).toHaveBeenCalledTimes(2);
    clearAuthToken();
    expect(listener).toHaveBeenCalledTimes(3);
    clearAuthToken(); // 本來就沒有
    expect(listener).toHaveBeenCalledTimes(3);
    stop();
  });

  it('登入失效（authFetch 的 401 / handleUnauthorized）清掉 token 也通知', async () => {
    setAuthToken('stale');
    const listener = vi.fn();
    const stop = onAuthTokenChange(listener);
    fetchMock.mockResolvedValue(mockResp(401));

    await authFetch('/api/x');

    expect(listener).toHaveBeenCalledOnce();
    stop();
  });

  it('別的分頁換了登入（storage 事件）通知；別的 key 不通知；localStorage.clear()（key＝null）通知', () => {
    const listener = vi.fn();
    const stop = onAuthTokenChange(listener);

    window.dispatchEvent(new StorageEvent('storage', { key: AUTH_TOKEN_STORAGE_KEY }));
    expect(listener).toHaveBeenCalledTimes(1);
    window.dispatchEvent(new StorageEvent('storage', { key: 'wmom_auth_actor' }));
    expect(listener).toHaveBeenCalledTimes(1);
    window.dispatchEvent(new StorageEvent('storage', { key: null }));
    expect(listener).toHaveBeenCalledTimes(2);

    stop();
    window.dispatchEvent(new StorageEvent('storage', { key: AUTH_TOKEN_STORAGE_KEY }));
    expect(listener).toHaveBeenCalledTimes(2);
  });

  it('取消訂閱之後不再通知；同一個函式訂閱兩次各自取消', () => {
    const listener = vi.fn();
    const stopFirst = onAuthTokenChange(listener);
    const stopSecond = onAuthTokenChange(listener);

    setAuthToken('a');
    expect(listener).toHaveBeenCalledTimes(2);

    stopFirst();
    stopFirst(); // 呼叫兩次無妨
    setAuthToken('b');
    expect(listener).toHaveBeenCalledTimes(3);

    stopSecond();
    setAuthToken('c');
    expect(listener).toHaveBeenCalledTimes(3);
  });

  it('一個 listener 出錯不影響其他 listener，也不讓存 token 失敗', () => {
    const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
    const broken = vi.fn(() => {
      throw new Error('boom');
    });
    const ok = vi.fn();
    const stopBroken = onAuthTokenChange(broken);
    const stopOk = onAuthTokenChange(ok);

    expect(() => setAuthToken('a')).not.toThrow();
    expect(getAuthToken()).toBe('a');
    expect(ok).toHaveBeenCalledOnce();
    expect(errorSpy).toHaveBeenCalled();

    stopBroken();
    stopOk();
    errorSpy.mockRestore();
  });
});

describe('authHeaders', () => {
  it('有 token → Authorization header', () => {
    setAuthToken('abc');
    expect(authHeaders()).toEqual({ Authorization: 'Bearer abc' });
  });

  it('無 token → 空物件（過渡期未登入不帶）', () => {
    expect(authHeaders()).toEqual({});
  });
});

describe('authFetch', () => {
  it('有 token 時注入 Authorization，不覆蓋既有 Content-Type', async () => {
    setAuthToken('tok');
    fetchMock.mockResolvedValue(mockResp(200, { ok: true }));
    await authFetch('/api/x', { headers: { 'Content-Type': 'application/json' } });
    expect(fetchMock).toHaveBeenCalledWith('/api/x', {
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer tok' },
    });
  });

  it('無 token → 不帶 Authorization', async () => {
    fetchMock.mockResolvedValue(mockResp(200));
    await authFetch('/api/x');
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect((init.headers as Record<string, string>).Authorization).toBeUndefined();
  });

  it('401 → 清 token + 觸發 onUnauthorized handler', async () => {
    setAuthToken('stale');
    const handler = vi.fn();
    onUnauthorized(handler);
    fetchMock.mockResolvedValue(mockResp(401));

    await authFetch('/api/x');

    expect(getAuthToken()).toBeNull();
    expect(handler).toHaveBeenCalledOnce();
  });

  it('請求在路上時換了登入：舊 token 的 401 不清掉新的 token、不觸發 handler（2026-12-13 程式審查）', async () => {
    setAuthToken('old-token');
    const handler = vi.fn();
    onUnauthorized(handler);
    fetchMock.mockImplementation(async () => {
      setAuthToken('new-token'); // 回應回來之前重新登入了（或別的分頁登入）
      return mockResp(401);
    });

    const resp = await authFetch('http://x/api/y');

    expect(resp.status).toBe(401);
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect((init.headers as Record<string, string>).Authorization).toBe('Bearer old-token');
    expect(getAuthToken()).toBe('new-token');
    expect(handler).not.toHaveBeenCalled();
  });

  it('沒帶 token 送出、回來之前登入了：401 也不算登入失效', async () => {
    const handler = vi.fn();
    onUnauthorized(handler);
    fetchMock.mockImplementation(async () => {
      setAuthToken('fresh-token');
      return mockResp(401);
    });

    await authFetch('http://x/api/y');

    expect(getAuthToken()).toBe('fresh-token');
    expect(handler).not.toHaveBeenCalled();
  });

  it('handleUnauthorized（WebSocket 的 4401 也用）→ 清 token + 觸發 handler', () => {
    setAuthToken('expired');
    const handler = vi.fn();
    onUnauthorized(handler);

    handleUnauthorized();

    expect(getAuthToken()).toBeNull();
    expect(handler).toHaveBeenCalledOnce();
  });

  it('非 401 → 不動 token、不觸發 handler', async () => {
    setAuthToken('good');
    const handler = vi.fn();
    onUnauthorized(handler);
    fetchMock.mockResolvedValue(mockResp(200));

    await authFetch('/api/x');

    expect(getAuthToken()).toBe('good');
    expect(handler).not.toHaveBeenCalled();
  });
});

describe('authApi.login', () => {
  it('成功 → 存 token + 回 actor（走原生 POST /api/auth/login）', async () => {
    fetchMock.mockResolvedValue(
      mockResp(200, {
        access_token: 'jwt-xyz',
        token_type: 'bearer',
        actor: { id: 'u1', name: 'Alice', role: 'employee' },
      }),
    );

    const actor = await authApi.login('alice', 'pw');

    expect(actor).toEqual({ id: 'u1', name: 'Alice', role: 'employee' });
    expect(getAuthToken()).toBe('jwt-xyz');
    const [url, init] = fetchMock.mock.calls[0];
    expect(String(url)).toContain('/api/auth/login');
    expect((init as RequestInit).method).toBe('POST');
  });

  it('401 → throw（帶後端 detail）且不存 token', async () => {
    fetchMock.mockResolvedValue(mockResp(401, { detail: '帳號或密碼錯誤' }));
    await expect(authApi.login('x', 'y')).rejects.toThrow('帳號或密碼錯誤');
    expect(getAuthToken()).toBeNull();
  });

  it('login 的 401 不觸發 onUnauthorized（語意＝帳密錯，非 session 失效）', async () => {
    const handler = vi.fn();
    onUnauthorized(handler);
    fetchMock.mockResolvedValue(mockResp(401, { detail: 'bad' }));
    await expect(authApi.login('x', 'y')).rejects.toThrow();
    expect(handler).not.toHaveBeenCalled();
  });
});

describe('authApi.me', () => {
  it('帶 token 查身分 → 回 actor', async () => {
    setAuthToken('tok');
    fetchMock.mockResolvedValue(mockResp(200, { id: 'u2', name: 'Bob', role: 'leader' }));

    const actor = await authApi.me();

    expect(actor).toEqual({ id: 'u2', name: 'Bob', role: 'leader' });
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    expect((init.headers as Record<string, string>).Authorization).toBe('Bearer tok');
  });
});
