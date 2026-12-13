/**
 * useAuth / AuthProvider 測試（WMOM-20260716-05f-b）。
 *
 * mock authClient（login / clearAuthToken / getAuthToken / onUnauthorized），
 * 用 harness 元件把 context 值投影成 DOM 來斷言。零真連線。
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { render, screen, fireEvent, cleanup, waitFor, act } from '@testing-library/react';
import React from 'react';
import { AuthProvider, useAuth, useOptionalAuth } from '../useAuth';
import * as authClient from '../../services/authClient';

vi.mock('../../services/authClient', async importOriginal => {
  const actual = await importOriginal<typeof import('../../services/authClient')>();
  return {
    ...actual,
    authApi: {
      login: vi.fn(),
      me: vi.fn(),
      mode: vi.fn(() => Promise.resolve({ login_required: false })),
    },
    clearAuthToken: vi.fn(),
    getAuthToken: vi.fn(() => null),
    onUnauthorized: vi.fn(),
  };
});

function Harness() {
  const auth = useAuth();
  return (
    <div>
      <div data-testid="actor">{auth.actor ? auth.actor.name : 'none'}</div>
      <div data-testid="authed">{String(auth.isAuthenticated)}</div>
      <div data-testid="open">{String(auth.loginOpen)}</div>
      <div data-testid="expired">{String(auth.sessionExpired)}</div>
      <div data-testid="required">{String(auth.loginRequired)}</div>
      <div data-testid="checked">{String(auth.sessionChecked)}</div>
      <button onClick={() => void auth.login('u', 'p')}>do-login</button>
      <button onClick={auth.logout}>do-logout</button>
      <button onClick={auth.openLogin}>do-open</button>
      <button onClick={auth.closeLogin}>do-close</button>
    </div>
  );
}

const renderProvider = () =>
  render(
    <AuthProvider>
      <Harness />
    </AuthProvider>,
  );

/** 取回 AuthProvider 於 mount 時註冊進 onUnauthorized 的 401 handler。 */
function getRegisteredHandler(): (() => void) | undefined {
  const mock = vi.mocked(authClient.onUnauthorized);
  const call = mock.mock.calls.find(c => typeof c[0] === 'function');
  return call?.[0] as (() => void) | undefined;
}

beforeEach(() => {
  window.localStorage.clear();
  vi.mocked(authClient.getAuthToken).mockReturnValue(null);
  vi.mocked(authClient.authApi.login).mockReset();
  vi.mocked(authClient.clearAuthToken).mockReset();
  vi.mocked(authClient.onUnauthorized).mockReset();
  vi.mocked(authClient.authApi.mode).mockReset();
  vi.mocked(authClient.authApi.mode).mockResolvedValue({ login_required: false });
  vi.mocked(authClient.authApi.me).mockReset();
});

const BOB = { id: 'u9', name: 'Bob', role: 'leader' } as const;
const CAROL = { id: 'u7', name: 'Carol', role: 'supervisor' } as const;

/** 別的分頁改了 localStorage：值先改好，再送 storage 事件（同一個分頁的改動不會有這個事件）。 */
function otherTab(token: string | null, actor: object | null, keys: Array<string | null>) {
  vi.mocked(authClient.getAuthToken).mockReturnValue(token);
  if (actor === null) window.localStorage.removeItem('wmom_auth_actor');
  else window.localStorage.setItem('wmom_auth_actor', JSON.stringify(actor));
  act(() => {
    for (const key of keys) window.dispatchEvent(new StorageEvent('storage', { key }));
  });
}

afterEach(cleanup);

describe('AuthProvider / useAuth', () => {
  it('初始未登入', () => {
    renderProvider();
    expect(screen.getByTestId('authed').textContent).toBe('false');
    expect(screen.getByTestId('actor').textContent).toBe('none');
    expect(screen.getByTestId('open').textContent).toBe('false');
  });

  it('login 成功 → set actor + 關 overlay', async () => {
    vi.mocked(authClient.authApi.login).mockResolvedValue({
      id: 'u1',
      name: 'Alice',
      role: 'employee',
    });
    renderProvider();
    fireEvent.click(screen.getByText('do-open'));
    expect(screen.getByTestId('open').textContent).toBe('true');

    fireEvent.click(screen.getByText('do-login'));

    await waitFor(() => expect(screen.getByTestId('actor').textContent).toBe('Alice'));
    expect(screen.getByTestId('authed').textContent).toBe('true');
    expect(screen.getByTestId('open').textContent).toBe('false');
  });

  it('logout → 清 actor + 呼叫 clearAuthToken', async () => {
    vi.mocked(authClient.authApi.login).mockResolvedValue({
      id: 'u1',
      name: 'Alice',
      role: 'employee',
    });
    renderProvider();
    fireEvent.click(screen.getByText('do-login'));
    await waitFor(() => expect(screen.getByTestId('actor').textContent).toBe('Alice'));

    fireEvent.click(screen.getByText('do-logout'));

    expect(screen.getByTestId('actor').textContent).toBe('none');
    expect(screen.getByTestId('authed').textContent).toBe('false');
    expect(vi.mocked(authClient.clearAuthToken)).toHaveBeenCalled();
  });

  it('openLogin / closeLogin 切換 overlay', () => {
    renderProvider();
    expect(screen.getByTestId('open').textContent).toBe('false');
    fireEvent.click(screen.getByText('do-open'));
    expect(screen.getByTestId('open').textContent).toBe('true');
    fireEvent.click(screen.getByText('do-close'));
    expect(screen.getByTestId('open').textContent).toBe('false');
  });

  it('401 handler → 清 actor + 開 overlay + 標記 sessionExpired', () => {
    renderProvider();
    const handler = getRegisteredHandler();
    expect(handler).toBeTypeOf('function');

    act(() => handler!());

    expect(screen.getByTestId('authed').textContent).toBe('false');
    expect(screen.getByTestId('open').textContent).toBe('true');
    expect(screen.getByTestId('expired').textContent).toBe('true');
  });

  it('仍持有 token 時，mount 還原 localStorage 的 actor', () => {
    vi.mocked(authClient.getAuthToken).mockReturnValue('tok');
    window.localStorage.setItem(
      'wmom_auth_actor',
      JSON.stringify({ id: 'u9', name: 'Bob', role: 'leader' }),
    );
    renderProvider();
    expect(screen.getByTestId('actor').textContent).toBe('Bob');
    expect(screen.getByTestId('authed').textContent).toBe('true');
  });

  // ── 要不要登入（WMOM-20261210-05）────────────────────────────────────────

  it('mount 時問伺服器要不要登入：問到之前是 null，之後是伺服器的答案', async () => {
    let answer: (mode: { login_required: boolean }) => void = () => {};
    vi.mocked(authClient.authApi.mode).mockReturnValue(
      new Promise(resolve => {
        answer = resolve;
      }),
    );
    renderProvider();
    expect(screen.getByTestId('required').textContent).toBe('null');
    await act(async () => answer({ login_required: true }));
    expect(screen.getByTestId('required').textContent).toBe('true');
    expect(vi.mocked(authClient.authApi.mode)).toHaveBeenCalledTimes(1);
  });

  it('問不到 → 當作不用登入（畫面照常掛）', async () => {
    vi.mocked(authClient.authApi.mode).mockRejectedValue(new Error('down'));
    renderProvider();
    await waitFor(() => expect(screen.getByTestId('required').textContent).toBe('false'));
  });

  it('收到 401 → 再問一次（開網頁時問不到，這時才知道要登入）', async () => {
    vi.mocked(authClient.authApi.mode)
      .mockRejectedValueOnce(new Error('down'))
      .mockResolvedValueOnce({ login_required: true });
    renderProvider();
    await waitFor(() => expect(screen.getByTestId('required').textContent).toBe('false'));

    act(() => getRegisteredHandler()!());

    await waitFor(() => expect(screen.getByTestId('required').textContent).toBe('true'));
    expect(vi.mocked(authClient.authApi.mode)).toHaveBeenCalledTimes(2);
  });

  it('401 之後再問也問不到 → 保留原本的答案（不會從「要登入」退回「不用」）', async () => {
    vi.mocked(authClient.authApi.mode)
      .mockResolvedValueOnce({ login_required: true })
      .mockRejectedValueOnce(new Error('down'));
    renderProvider();
    await waitFor(() => expect(screen.getByTestId('required').textContent).toBe('true'));

    act(() => getRegisteredHandler()!());

    await waitFor(() => expect(vi.mocked(authClient.authApi.mode)).toHaveBeenCalledTimes(2));
    await act(async () => {});
    expect(screen.getByTestId('required').textContent).toBe('true');
  });

  // ── 別的分頁的登入 / 登出（2026-12-13 程式審查）──────────────────────────────

  it('別的分頁登出 → 這裡也登出；換人登入 → 這裡跟著換', () => {
    vi.mocked(authClient.getAuthToken).mockReturnValue('tok-bob');
    window.localStorage.setItem('wmom_auth_actor', JSON.stringify(BOB));
    renderProvider();
    expect(screen.getByTestId('actor').textContent).toBe('Bob');

    otherTab(null, null, ['wmom_auth_token', 'wmom_auth_actor']);
    expect(screen.getByTestId('actor').textContent).toBe('none');
    expect(screen.getByTestId('authed').textContent).toBe('false');

    otherTab('tok-carol', CAROL, ['wmom_auth_token', 'wmom_auth_actor']);
    expect(screen.getByTestId('actor').textContent).toBe('Carol');
  });

  it('token 的事件先到、actor 還沒改：等 actor 的事件到了才換人（不會一直顯示上一個人）', () => {
    vi.mocked(authClient.getAuthToken).mockReturnValue('tok-bob');
    window.localStorage.setItem('wmom_auth_actor', JSON.stringify(BOB));
    renderProvider();

    vi.mocked(authClient.getAuthToken).mockReturnValue('tok-carol');
    act(() => {
      window.dispatchEvent(new StorageEvent('storage', { key: 'wmom_auth_token' }));
    });
    expect(screen.getByTestId('actor').textContent).toBe('Bob');

    otherTab('tok-carol', CAROL, ['wmom_auth_actor']);
    expect(screen.getByTestId('actor').textContent).toBe('Carol');
  });

  it('因為 401 打開的登入框：別的分頁登入了就關掉', () => {
    renderProvider();
    act(() => getRegisteredHandler()!());
    expect(screen.getByTestId('open').textContent).toBe('true');
    expect(screen.getByTestId('expired').textContent).toBe('true');

    otherTab('tok-carol', CAROL, ['wmom_auth_token', 'wmom_auth_actor']);

    expect(screen.getByTestId('actor').textContent).toBe('Carol');
    expect(screen.getByTestId('open').textContent).toBe('false');
    expect(screen.getByTestId('expired').textContent).toBe('false');
  });

  // ── 開網頁時先驗存著的登入（2026-12-13 程式審查）────────────────────────────

  it('要登入的伺服器、手上有存著的登入：/api/auth/me 回來之前 sessionChecked 是 false，回來之後用伺服器的身分', async () => {
    vi.mocked(authClient.getAuthToken).mockReturnValue('tok-bob');
    window.localStorage.setItem('wmom_auth_actor', JSON.stringify(BOB));
    vi.mocked(authClient.authApi.mode).mockResolvedValue({ login_required: true });
    let answer: (actor: authClient.AuthActor) => void = () => {};
    vi.mocked(authClient.authApi.me).mockReturnValue(
      new Promise(resolve => {
        answer = resolve;
      }),
    );
    renderProvider();
    await waitFor(() => expect(vi.mocked(authClient.authApi.me)).toHaveBeenCalledTimes(1));
    expect(screen.getByTestId('checked').textContent).toBe('false');

    await act(async () => answer({ id: 'u9', name: 'Bob Lin', role: 'leader' }));

    expect(screen.getByTestId('checked').textContent).toBe('true');
    expect(screen.getByTestId('actor').textContent).toBe('Bob Lin');
    expect(JSON.parse(window.localStorage.getItem('wmom_auth_actor')!).name).toBe('Bob Lin');
  });

  it('驗的時候伺服器沒回應 → 照舊用存著的登入（不卡在載入中）', async () => {
    vi.mocked(authClient.getAuthToken).mockReturnValue('tok-bob');
    window.localStorage.setItem('wmom_auth_actor', JSON.stringify(BOB));
    vi.mocked(authClient.authApi.mode).mockResolvedValue({ login_required: true });
    vi.mocked(authClient.authApi.me).mockRejectedValue(new Error('down'));
    renderProvider();
    await waitFor(() => expect(screen.getByTestId('checked').textContent).toBe('true'));
    expect(screen.getByTestId('actor').textContent).toBe('Bob');
  });

  it('不用登入的伺服器、或沒有存著的登入：不驗', async () => {
    vi.mocked(authClient.getAuthToken).mockReturnValue('tok-bob');
    window.localStorage.setItem('wmom_auth_actor', JSON.stringify(BOB));
    renderProvider();
    await waitFor(() => expect(screen.getByTestId('checked').textContent).toBe('true'));
    cleanup();

    vi.mocked(authClient.getAuthToken).mockReturnValue(null);
    vi.mocked(authClient.authApi.mode).mockResolvedValue({ login_required: true });
    renderProvider();
    await waitFor(() => expect(screen.getByTestId('required').textContent).toBe('true'));
    expect(screen.getByTestId('checked').textContent).toBe('true');
    expect(vi.mocked(authClient.authApi.me)).not.toHaveBeenCalled();
  });

  it('useOptionalAuth：沒有 AuthProvider 時回 null（不丟錯）', () => {
    function Probe() {
      const auth = useOptionalAuth();
      return <div data-testid="probe">{auth === null ? 'none' : 'some'}</div>;
    }
    render(<Probe />);
    expect(screen.getByTestId('probe').textContent).toBe('none');
  });
});
