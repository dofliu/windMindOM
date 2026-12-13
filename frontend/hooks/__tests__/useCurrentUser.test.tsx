/**
 * useCurrentUser / useAssignees：有人登入時目前的使用者是登入的帳號（WMOM-20261210-05）。
 *
 * 以前正式模式下工單頁仍用開發用的模擬身分（Alice），工作日誌用 Alice 的 id 查、員工帳號得到 403；
 * 派工要填技師的 UUID。這裡用真的 AuthProvider、stub `fetch`。
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { render, screen, fireEvent, cleanup, waitFor, act } from '@testing-library/react';
import React from 'react';
import { AuthProvider, useAuth } from '../useAuth';
import { UserProvider, useCurrentUser } from '../useCurrentUser';
import {
  describeAssignee,
  mockAssignees,
  SIMULATED_CREW_TECH_ID,
  useAssignees,
} from '../useAssignees';
import { MOCK_USERS } from '../../services/mockUsers';

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

function stubFetch(routes: Record<string, () => Response | Promise<Response>>) {
  const requested: string[] = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: string) => {
      const path = new URL(input).pathname;
      requested.push(path);
      const route = routes[path];
      return route ? route() : jsonResponse({ detail: 'not stubbed' }, 404);
    }),
  );
  return requested;
}

function Probe() {
  const { currentUser, canSwitchUser, setCurrentUser } = useCurrentUser();
  const auth = useAuth();
  const assignees = useAssignees();
  return (
    <div>
      <div data-testid="user">{`${currentUser.id}|${currentUser.name}|${currentUser.simulated}`}</div>
      <div data-testid="switch">{String(canSwitchUser)}</div>
      <div data-testid="assignees">
        {assignees.loading ? 'loading' : assignees.error ?? assignees.options.map(o => o.name).join(',')}
      </div>
      <button onClick={() => setCurrentUser(MOCK_USERS[1])}>pick-bob</button>
      <button onClick={auth.logout}>sign-out</button>
    </div>
  );
}

function renderWithAuth() {
  return render(
    <AuthProvider>
      <UserProvider>
        <Probe />
      </UserProvider>
    </AuthProvider>,
  );
}

function storeLogin(actor: { id: string; name: string; role: string }) {
  window.localStorage.setItem('wmom_auth_token', 'token-1');
  window.localStorage.setItem('wmom_auth_actor', JSON.stringify(actor));
}

beforeEach(() => {
  window.localStorage.clear();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('useCurrentUser', () => {
  it('沒包 AuthProvider（單獨測元件）→ 模擬身分、可以切換', () => {
    function Bare() {
      const { currentUser, canSwitchUser } = useCurrentUser();
      return <div data-testid="bare">{`${currentUser.name}|${currentUser.simulated}|${canSwitchUser}`}</div>;
    }
    render(
      <UserProvider>
        <Bare />
      </UserProvider>,
    );
    expect(screen.getByTestId('bare').textContent).toBe('Alice Chen|true|true');
  });

  it('有人登入 → 目前的使用者是登入的帳號、不能切換；切換模擬身分不影響它', async () => {
    storeLogin({ id: 'acc-9', name: '陳工程師', role: 'employee' });
    stubFetch({
      '/api/auth/mode': () => jsonResponse({ login_required: true }),
      '/api/auth/assignees': () => jsonResponse([{ id: 'acc-9', name: '陳工程師', role: 'employee' }]),
    });
    renderWithAuth();
    expect(screen.getByTestId('user').textContent).toBe('acc-9|陳工程師|false');
    await waitFor(() => expect(screen.getByTestId('switch').textContent).toBe('false'));
    fireEvent.click(screen.getByText('pick-bob'));
    expect(screen.getByTestId('user').textContent).toBe('acc-9|陳工程師|false');
  });

  it('登出（伺服器不要求登入）→ 回到模擬身分、可以切換', async () => {
    storeLogin({ id: 'acc-9', name: '陳工程師', role: 'employee' });
    stubFetch({
      '/api/auth/mode': () => jsonResponse({ login_required: false }),
      '/api/auth/assignees': () => jsonResponse([]),
    });
    renderWithAuth();
    await waitFor(() => expect(screen.getByTestId('assignees').textContent).toBe(''));
    expect(screen.getByTestId('switch').textContent).toBe('false');
    fireEvent.click(screen.getByText('sign-out'));
    expect(screen.getByTestId('user').textContent).toBe(`${MOCK_USERS[0].id}|Alice Chen|true`);
    expect(screen.getByTestId('switch').textContent).toBe('true');
  });

  it('伺服器要求登入（沒有登入）或還在問 → 不能切換模擬身分', async () => {
    let answer: (r: Response) => void = () => {};
    stubFetch({
      '/api/auth/mode': () =>
        new Promise<Response>(resolve => {
          answer = resolve;
        }),
    });
    renderWithAuth();
    expect(screen.getByTestId('switch').textContent).toBe('false');
    await act(async () => answer(jsonResponse({ login_required: true })));
    expect(screen.getByTestId('switch').textContent).toBe('false');
  });
});

describe('useAssignees', () => {
  it('有人登入 → 問後端的帳號清單', async () => {
    storeLogin({ id: 'acc-lead', name: '王組長', role: 'leader' });
    const requested = stubFetch({
      '/api/auth/mode': () => jsonResponse({ login_required: true }),
      '/api/auth/assignees': () =>
        jsonResponse([
          { id: 'acc-a', name: '陳技師', role: 'employee' },
          { id: 'acc-lead', name: '王組長', role: 'leader' },
        ]),
    });
    renderWithAuth();
    await waitFor(() => expect(screen.getByTestId('assignees').textContent).toBe('陳技師,王組長'));
    expect(requested).toContain('/api/auth/assignees');
  });

  it('查不到（角色不能查）→ 帶後端的訊息', async () => {
    storeLogin({ id: 'acc-t', name: '林總務', role: 'treasury' });
    stubFetch({
      '/api/auth/mode': () => jsonResponse({ login_required: true }),
      '/api/auth/assignees': () => jsonResponse({ detail: '角色 treasury 無此操作權限' }, 403),
    });
    renderWithAuth();
    await waitFor(() =>
      expect(screen.getByTestId('assignees').textContent).toBe('角色 treasury 無此操作權限'),
    );
  });

  it('沒有登入 → 模擬身分裡做現場工作的人，不問後端', async () => {
    const requested = stubFetch({ '/api/auth/mode': () => jsonResponse({ login_required: false }) });
    renderWithAuth();
    await waitFor(() => expect(screen.getByTestId('switch').textContent).toBe('true'));
    expect(screen.getByTestId('assignees').textContent).toBe('Alice Chen,Bob Lin,Owner (dev)');
    expect(requested).not.toContain('/api/auth/assignees');
  });

  it('mockAssignees 只列員工與組長（總務 Carol 不列）', () => {
    expect(mockAssignees().map(o => `${o.name}:${o.role}`)).toEqual([
      'Alice Chen:employee',
      'Bob Lin:leader',
      'Owner (dev):employee',
    ]);
  });

  it('describeAssignee：清單裡的寫名字與角色、模擬維修班、其他人寫 id 的開頭', () => {
    const options = [{ id: 'acc-a', name: '陳技師', role: 'employee' }];
    expect(describeAssignee('acc-a', options, 'zh')).toBe('陳技師（員工）');
    expect(describeAssignee('acc-a', options, 'en')).toBe('陳技師 (Employee)');
    expect(describeAssignee(SIMULATED_CREW_TECH_ID, options, 'zh')).toBe('模擬維修班');
    expect(describeAssignee('12345678-aaaa', options, 'zh')).toBe('其他人（12345678…）');
  });
});
