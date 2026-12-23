/**
 * App → 設定頁：整個 App 掛起來，存一次設定（WMOM-20261223-02）。
 *
 * 專案沒有裝 @types/react，`tsc` 不檢查元件的 props——App 把 saveSettings 的結果弄丟、機組數沒有接上，
 * 只有這裡看得到。全程假的 fetch。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import React from 'react';
import App from '../App';

const answer = (status: number, body: unknown) => new Response(JSON.stringify(body), { status });
const posts: Array<Record<string, unknown>> = [];
let refusal: string | null;

function server(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  const url = String(input);
  if (init?.method === 'POST' && url.endsWith('/api/config/simulation')) {
    posts.push(JSON.parse(String(init.body)));
    return Promise.resolve(refusal === null ? answer(200, { status: 'ok' }) : answer(409, { detail: refusal }));
  }
  if (url.endsWith('/api/auth/mode')) return Promise.resolve(answer(200, { login_required: false }));
  if (url.endsWith('/api/source/status')) return Promise.resolve(answer(200, { active: true, kind: 'simulation' }));
  if (url.endsWith('/api/config')) {
    return Promise.resolve(answer(200, { mode: 'simulation', turbineCount: 13, isRunning: true }));
  }
  return Promise.resolve(answer(404, {}));
}

class NoSocket {
  close() {}
  send() {}
}

describe('App → 設定頁', () => {
  beforeEach(() => {
    window.localStorage.clear();
    posts.length = 0;
    refusal = null;
    vi.stubGlobal('fetch', vi.fn(server));
    vi.stubGlobal('WebSocket', NoSocket);
    vi.spyOn(console, 'warn').mockImplementation(() => undefined);
  });
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  const open = async () => {
    await act(async () => { render(<App />); });
    await act(async () => { fireEvent.click(await screen.findByText('設定')); });
    return {
      count: screen.getByLabelText('風機數') as HTMLInputElement,
      wind: screen.getByLabelText('基準風速 (m/s)') as HTMLInputElement,
    };
  };
  const type = (input: HTMLInputElement, value: string) =>
    act(async () => { fireEvent.change(input, { target: { value } }); });
  const save = () => act(async () => { fireEvent.click(screen.getByRole('button', { name: '儲存設定' })); });

  it('被後端擋下 → 頁面說沒有套用、打的字留著；再按一次會再送', async () => {
    const { wind } = await open();
    refusal = '正在產生情境：結束後再操作模擬器';
    await type(wind, '12');
    await save();
    expect(screen.getByRole('alert')).toHaveTextContent('沒有套用：正在產生情境');
    expect(wind.value).toBe('12');
    refusal = null;
    await save();
    expect(screen.getByText('已儲存')).toBeInTheDocument();
    expect(posts).toEqual([{ baseWindSpeed: 12 }, { baseWindSpeed: 12 }]);
  });

  it('機組數顯示這座風場現在的台數，不是瀏覽器存的（預設 14）', async () => {
    const { count } = await open();
    expect(count.value).toBe('13');
    await type(count, '14');
    await save();
    expect(posts).toEqual([{ turbineCount: 14 }]);
  });
});
