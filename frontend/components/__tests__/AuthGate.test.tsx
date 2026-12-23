/**
 * AuthGate：伺服器要求登入時，登入之前只顯示登入頁、不掛 App 的畫面（WMOM-20261210-05）。
 *
 * 以前正式模式下登入前就送了 6 個 API（都是 401），第一次開網頁的登入框標題是「連線階段已過期」，
 * 底下還寫「過渡期未強制登入，可先稍後再說」。這裡用真的 AuthProvider、stub `fetch`，確認：
 *   - 問到要不要登入之前顯示「載入中」、畫面不掛；
 *   - 要登入、沒有登入：只顯示登入頁（標題「登入 windMindOM」、沒有「稍後再說」），只送了 `/api/auth/mode`；
 *   - 登入之後才掛畫面；登出回登入頁；登入失效（401）回登入頁並寫「連線階段已過期」；
 *   - 不要求登入：直接掛畫面。
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { render, screen, fireEvent, cleanup, waitFor, act } from '@testing-library/react';
import React, { useEffect } from 'react';
import AuthGate from '../AuthGate';
import { AuthProvider, useAuth } from '../../hooks/useAuth';
import { ThemeProvider } from '../../theme/ThemeProvider';
import { authFetch } from '../../services/authClient';

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

let shellMounts = 0;

/**
 * 代替 App 的畫面：記下掛了幾次。
 *
 * 次數在 `useEffect` 裡加，比畫面晚一步才跑：`findByTestId` 看到畫面就回來，機器忙的時候次數還沒加上去。
 * 所以掛上之後要用 `waitFor` 等次數，不要直接檢查（WMOM-20261223-09）。
 */
function Shell() {
  const auth = useAuth();
  useEffect(() => {
    shellMounts += 1;
  }, []);
  return (
    <div data-testid="shell">
      shell:{auth.actor?.name ?? 'anonymous'}
      <button onClick={auth.logout}>sign-out</button>
    </div>
  );
}

function renderGate() {
  return render(
    <ThemeProvider>
      <AuthProvider>
        <AuthGate>
          <Shell />
        </AuthGate>
      </AuthProvider>
    </ThemeProvider>,
  );
}

type Route = (url: string, init?: RequestInit) => Response | Promise<Response>;

/** stub fetch：依網址結尾回應；記下每一個請求的路徑。 */
function stubFetch(routes: Record<string, Route>) {
  const requested: string[] = [];
  const fetchMock = vi.fn(async (input: string, init?: RequestInit) => {
    const path = new URL(input).pathname;
    requested.push(path);
    const route = routes[path];
    if (!route) return jsonResponse({ detail: 'not stubbed' }, 404);
    return route(input, init);
  });
  vi.stubGlobal('fetch', fetchMock);
  return requested;
}

const LOGIN_OK = (): Response =>
  jsonResponse({
    access_token: 'token-1',
    token_type: 'bearer',
    actor: { id: 'acc-1', name: '陳工程師', role: 'employee' },
  });

async function signIn() {
  fireEvent.change(screen.getByLabelText('帳號'), { target: { value: 'engineer' } });
  fireEvent.change(screen.getByLabelText('密碼'), { target: { value: 'secret-pw' } });
  fireEvent.click(screen.getByRole('button', { name: '登入' }));
}

beforeEach(() => {
  window.localStorage.clear();
  shellMounts = 0;
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('AuthGate', () => {
  it('問到要不要登入之前：載入中，畫面不掛', async () => {
    let answer: (r: Response) => void = () => {};
    stubFetch({
      '/api/auth/mode': () =>
        new Promise<Response>(resolve => {
          answer = resolve;
        }),
    });
    renderGate();
    expect(screen.getByText('載入中…')).toBeInTheDocument();
    expect(screen.queryByTestId('shell')).not.toBeInTheDocument();
    await act(async () => answer(jsonResponse({ login_required: false })));
    expect(screen.getByTestId('shell')).toBeInTheDocument();
  });

  it('要登入、沒有登入：只顯示登入頁，只送了 /api/auth/mode', async () => {
    const requested = stubFetch({ '/api/auth/mode': () => jsonResponse({ login_required: true }) });
    renderGate();
    expect(await screen.findByText('登入 windMindOM')).toBeInTheDocument();
    expect(screen.queryByText('連線階段已過期')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '稍後再說' })).not.toBeInTheDocument();
    expect(screen.queryByText(/過渡期|不要求登入/)).not.toBeInTheDocument();
    expect(screen.queryByTestId('shell')).not.toBeInTheDocument();
    expect(shellMounts).toBe(0);
    expect(requested).toEqual(['/api/auth/mode']);
  });

  it('登入之後才掛畫面；登出回登入頁、畫面卸載', async () => {
    const requested = stubFetch({
      '/api/auth/mode': () => jsonResponse({ login_required: true }),
      '/api/auth/login': LOGIN_OK,
    });
    renderGate();
    await screen.findByText('登入 windMindOM');
    await signIn();
    expect(await screen.findByTestId('shell')).toHaveTextContent('shell:陳工程師');
    await waitFor(() => expect(shellMounts).toBe(1));
    expect(requested).toEqual(['/api/auth/mode', '/api/auth/login']);

    fireEvent.click(screen.getByRole('button', { name: 'sign-out' }));
    expect(await screen.findByText('登入 windMindOM')).toBeInTheDocument();
    expect(screen.queryByTestId('shell')).not.toBeInTheDocument();
  });

  it('登入失效（API 回 401）→ 回登入頁，標題「連線階段已過期」', async () => {
    window.localStorage.setItem('wmom_auth_token', 'stale-token');
    window.localStorage.setItem(
      'wmom_auth_actor',
      JSON.stringify({ id: 'acc-1', name: '陳工程師', role: 'employee' }),
    );
    stubFetch({
      '/api/auth/mode': () => jsonResponse({ login_required: true }),
      '/api/auth/me': () => jsonResponse({ id: 'acc-1', name: '陳工程師', role: 'employee' }),
      '/api/turbines': () => jsonResponse({ detail: 'invalid token' }, 401),
    });
    renderGate();
    expect(await screen.findByTestId('shell')).toHaveTextContent('shell:陳工程師');

    await act(async () => {
      await authFetch('http://localhost:8100/api/turbines');
    });

    expect(await screen.findByText('連線階段已過期')).toBeInTheDocument();
    expect(screen.queryByTestId('shell')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '稍後再說' })).not.toBeInTheDocument();
  });

  // ── 重新整理時手上有存著的登入（2026-12-13 程式審查）────────────────────────

  function storeSession(token: string, actor: object) {
    window.localStorage.setItem('wmom_auth_token', token);
    window.localStorage.setItem('wmom_auth_actor', JSON.stringify(actor));
  }

  it('存著的登入：/api/auth/me 驗過才掛畫面，驗的時候載入中', async () => {
    storeSession('good-token', { id: 'acc-1', name: '陳工程師', role: 'employee' });
    let answer: (r: Response) => void = () => {};
    const requested = stubFetch({
      '/api/auth/mode': () => jsonResponse({ login_required: true }),
      '/api/auth/me': () =>
        new Promise<Response>(resolve => {
          answer = resolve;
        }),
    });
    renderGate();
    await waitFor(() => expect(requested).toEqual(['/api/auth/mode', '/api/auth/me']));
    expect(screen.getByText('載入中…')).toBeInTheDocument();
    expect(shellMounts).toBe(0);

    await act(async () => answer(jsonResponse({ id: 'acc-1', name: '陳工程師', role: 'employee' })));

    expect(await screen.findByTestId('shell')).toHaveTextContent('shell:陳工程師');
    expect(requested).toEqual(['/api/auth/mode', '/api/auth/me']);
  });

  it('存著的登入已經失效（帳號停用、過期）：直接回登入頁、畫面從沒掛上，只送了登入相關的請求', async () => {
    storeSession('revoked-token', { id: 'acc-1', name: '陳工程師', role: 'employee' });
    const requested = stubFetch({
      '/api/auth/mode': () => jsonResponse({ login_required: true }),
      '/api/auth/me': () => jsonResponse({ detail: '帳號已停用' }, 401),
    });
    renderGate();
    expect(await screen.findByText('連線階段已過期')).toBeInTheDocument();
    expect(shellMounts).toBe(0);
    // 401 之後照舊再問一次要不要登入；沒有送任何業務的 API
    expect(requested).toEqual(['/api/auth/mode', '/api/auth/me', '/api/auth/mode']);
    expect(window.localStorage.getItem('wmom_auth_token')).toBeNull();
  });

  it('別的分頁換了人（這個分頁直接從 A 看到 B）：畫面整個重新掛上', async () => {
    storeSession('token-a', { id: 'acc-1', name: '陳工程師', role: 'employee' });
    stubFetch({
      '/api/auth/mode': () => jsonResponse({ login_required: true }),
      '/api/auth/me': () => jsonResponse({ id: 'acc-1', name: '陳工程師', role: 'employee' }),
    });
    renderGate();
    expect(await screen.findByTestId('shell')).toHaveTextContent('shell:陳工程師');
    await waitFor(() => expect(shellMounts).toBe(1));

    storeSession('token-b', { id: 'acc-2', name: '王主管', role: 'supervisor' });
    act(() => {
      window.dispatchEvent(new StorageEvent('storage', { key: 'wmom_auth_token' }));
      window.dispatchEvent(new StorageEvent('storage', { key: 'wmom_auth_actor' }));
    });

    expect(await screen.findByTestId('shell')).toHaveTextContent('shell:王主管');
    await waitFor(() => expect(shellMounts).toBe(2));
  });

  it('不要求登入：直接掛畫面（沒有登入頁）', async () => {
    stubFetch({ '/api/auth/mode': () => jsonResponse({ login_required: false }) });
    renderGate();
    expect(await screen.findByTestId('shell')).toHaveTextContent('shell:anonymous');
    expect(screen.queryByText('登入 windMindOM')).not.toBeInTheDocument();
  });

  it('問不到要不要登入（後端沒開）→ 照舊掛畫面', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => {
        throw new TypeError('Failed to fetch');
      }),
    );
    renderGate();
    await waitFor(() => expect(screen.getByTestId('shell')).toBeInTheDocument());
  });
});
