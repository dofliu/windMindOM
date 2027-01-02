/**
 * 研究台（WMOM-20270102-01）：填條件送出什麼、算完自動更新、結果的一句話、沒裝引擎時的說明。
 *
 * global.fetch 用一個假的後端；沒預期的呼叫直接失敗。
 */

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import React from 'react';
import ResearchPage from '../ResearchPage';
import { resultSentences } from '../WakeView';
import { changeColor, lossColor, niceMax, oneDecimal, placeLabels, signed } from '../charts';
import { ThemeProvider } from '../../../theme/ThemeProvider';
import type { SceneResult, WakeResult } from '../../../services/researchService';

const source = { text: '公開資料', url: 'https://example.org/data', license: 'MIT' };
const named = (zh: string) => ({ name_zh: zh, name_en: `${zh} en` });
const MODELS = [
  { id: 'pywake_jensen', engine: 'pywake', ...named('PyWake Jensen') },
  { id: 'floris_gauss', engine: 'floris', ...named('FLORIS 高斯') },
];
const scope = { scope_zh: '只和參考風場比過', scope_en: 'reference only' };
const YAW_CARD = {
  id: 'yaw_steering', ...named('偏航'), question_zh: '轉開多發嗎？', question_en: 'Gain?', ...scope, state: 'teaching', baseline_model: null, check: null,
};

function overview(changes: object = {}) {
  return {
    cards: [{
      id: 'wake_layout', ...named('尾流與排列'), question_zh: '少發多少電？', question_en: 'How much?', ...scope, state: 'ready', baseline_model: 'pywake_jensen',
      check: { status: 'done', created_at: '2027-01-02T00:00:00+00:00', error: null, result: { checks: [{ id: 'published', ...named('和公布值的差'), worst_pct: 0.3, limit_pct: 0.5, passed: true }] } },
    }, YAW_CARD],
    engines: [{ id: 'pywake', versions: { py_wake: '2' }, error: null }, { id: 'floris', versions: { floris: '4' }, error: null }],
    models: MODELS,
    farms: [
      { id: 'ref', ...named('參考風場'), turbines: 2, turbine: 'pub', wind: 'sea', row_direction_deg: 314, source },
      { id: 'farm:mine', ...named('自己的風場'), turbines: 3, turbine: null, wind: null, row_direction_deg: null, source },
    ],
    turbines: [
      { id: 'pub', ...named('公開機型'), rated_kw: 2000, rotor_diameter_m: 80, citable: true, source },
      { id: 'guess', ...named('假設機型'), rated_kw: 2000, rotor_diameter_m: 71, citable: false, source },
    ],
    winds: [{ id: 'sea', ...named('北海'), source }, { id: 'land', ...named('陸上'), source }],
    ...changes,
  };
}

const wind = { kind: 'year', wind_id: 'sea', step_deg: 5, ...named('北海'), source };
const model = (id: string, loss: number) => ({ id, mean_mw: 1, gwh: 10, loss_pct: loss, turbine_loss_pct: [0, 2 * loss], direction_loss_pct: [loss, 0, loss, 0] });

function run(id: number, status: string, changes: object = {}) {
  return {
    id, card: 'wake_layout', title: '第一次', status, created_at: '2027-01-02T03:04:05+00:00', created_by: '小明', rerun_of: null, seconds: 3, error: null,
    versions: { pywake: { py_wake: '2' } },
    inputs: {
      farms: [{ id: 'ref', ...named('參考風場'), positions_m: [[0, 0], [500, 0]], source }],
      turbine: { id: 'pub', ...named('公開機型'), rotor_diameter_m: 80, rated_kw: 2000, citable: true, source },
      wind, models: MODELS.map(m => m.id), notes: [{ zh: '要注意的事', en: 'note' }],
    },
    result: status === 'done'
      ? { yearly: true, directions_deg: [0, 90, 180, 270], comparison: null, farms: [{ id: 'ref', turbines: 2, free_mw: 2, models: [model('pywake_jensen', 6), model('floris_gauss', 4)] }] }
      : null,
    ...changes,
  };
}
type Run = ReturnType<typeof run>;

const steady = { kind: 'steady', direction_deg: 270, speed_m_s: 9, ti: 0.07, wobble_deg: 3 };
const flat = (id: string) => ({ id, mean_mw: 1, loss_pct: 20, turbine_loss_pct: [0, 40] });

/** 偏航卡的一次結果：兩台，轉開第 1 台；`gains` 是每個模型在 −10°、0°、10° 的增益。 */
function yawRun(id: number, gains: number[][], angle: number, agreed: boolean): Run {
  const base = run(id, 'done', { card: 'yaw_steering' });
  return {
    ...base,
    inputs: { ...base.inputs, wind: steady, yaw: { angles_deg: [-10, 0, 10], turned: [0], which: 'front', power_exponent: 1.88 } },
    result: {
      yearly: false, directions_deg: null, comparison: null, farms: [{ id: 'ref', turbines: 2, free_mw: 2, models: MODELS.map(m => flat(m.id)) }],
      yaw: {
        angle_deg: angle, agreed,
        models: MODELS.map((m, i) => ({ id: m.id, gain_pct: gains[i], turned_change_pct: [-3, 0, -3 - i], turbine_change_kw: [[-50, 20], [0, 0], [-60, 150 + 30 * i]] })),
      },
    },
  } as unknown as Run;
}

const summary = (r: Run) => ({
  ...r, inputs: undefined, result: undefined, farms: r.inputs.farms, turbine: r.inputs.turbine, wind: r.inputs.wind,
  losses_pct: r.result ? r.result.farms.map(f => Object.fromEntries(f.models.map(m => [m.id, m.loss_pct]))) : null,
  yaw: yawSummaryOf(r),
});
/** 後端清單上的偏航欄位。 */
function yawSummaryOf(r: Run) {
  const { yaw } = (r.result ?? {}) as Partial<WakeResult>;
  const at = (r.inputs as { yaw?: { angles_deg: number[] } }).yaw?.angles_deg.indexOf(yaw?.angle_deg ?? 0) ?? 0;
  return yaw && { angle_deg: yaw.angle_deg, agreed: yaw.agreed, any_gain: yaw.models.some(m => Math.max(...m.gain_pct) > 0.05), gain_pct: Object.fromEntries(yaw.models.map(m => [m.id, m.gain_pct[at]])) };
}

let server: { overview: object; runs: Run[]; fail: string | null };
let posts: { method: string; path: string; body: unknown }[];

beforeEach(() => {
  server = { overview: overview(), runs: [], fail: null };
  posts = [];
  vi.stubGlobal('fetch', vi.fn(async (input: string, init: RequestInit = {}) => {
    const path = new URL(input).pathname.replace('/api/research', '');
    const reply = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });
    if (init.method !== 'GET') {
      posts.push({ method: init.method ?? '', path, body: init.body ? JSON.parse(String(init.body)) : undefined });
      if (server.fail) return reply({ detail: server.fail }, 422);
      if (init.method === 'DELETE') {
        server.runs = server.runs.filter(r => `/runs/${r.id}` !== path);
        return reply({ deleted: 1 });
      }
      if (path.endsWith('/check')) return reply({ id: 99 }, 202);
      const id = server.runs.length + 1;
      server.runs = [run(id, 'queued'), ...server.runs];
      return reply({ id }, 202);
    }
    if (path === '') return reply(server.overview);
    if (path === '/runs') return reply({ runs: server.runs.map(summary) });
    const found = server.runs.find(r => `/runs/${r.id}` === path);
    if (!found) throw new Error(`沒預期的呼叫 ${path}`);
    return reply(found);
  }));
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const show = (canDelete = true) => render(<ThemeProvider><ResearchPage lang="zh" canDelete={canDelete} /></ThemeProvider>);
const choose = (label: string, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });

describe('把結果畫到 3D', () => {
  const page = (isSite: boolean, shown: SceneResult | null = null) => {
    const scene = { isSite: vi.fn(() => isSite), show: vi.fn(), shown, deleted: vi.fn() };
    server.runs = [run(1, 'done')];
    render(<ThemeProvider><ResearchPage lang="zh" canDelete scene={scene} openRun={1} /></ThemeProvider>);
    return scene;
  };

  it('從 3D 回來時直接打開那一次；排列就是場址時可以畫，帶著現在選的模型', async () => {
    const scene = page(true);
    fireEvent.change(await screen.findByRole('combobox', { name: '顯示哪個模型' }), { target: { value: 'floris_gauss' } });
    fireEvent.click(screen.getByRole('button', { name: '在 3D 上看' }));
    expect(scene.isSite).toHaveBeenCalledWith([[0, 0], [500, 0]]);
    expect(scene.show).toHaveBeenCalledWith(expect.objectContaining({ farm: 0, model: 'floris_gauss', models: MODELS }));
    expect(scene.show.mock.calls[0]).toMatchObject([{ run: { id: 1 } }]);
  });

  it('回來看時接著用 3D 上的那個模型；刪掉時通知 3D', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    const scene = page(true, { run: run(1, 'done') as unknown as SceneResult['run'], farm: 0, model: 'floris_gauss', models: [] });
    expect(await screen.findByRole('combobox', { name: '顯示哪個模型' })).toHaveValue('floris_gauss');
    fireEvent.click(screen.getByRole('button', { name: '刪除' }));
    await waitFor(() => expect(scene.deleted).toHaveBeenCalledWith(1));
  });

  it('排列不是 3D 的場址：沒有按鈕，說明原因', async () => {
    page(false);
    expect(await screen.findByText(/排列是 3D 的那個場址時/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /在 3D 上看/ })).not.toBeInTheDocument();
  });

  it('沒有匯入 3D 頁：什麼都不提', async () => {
    server.runs = [run(1, 'done')];
    render(<ThemeProvider><ResearchPage lang="zh" canDelete={false} openRun={1} /></ThemeProvider>);
    await screen.findByText('每台機組少發多少');
    expect(screen.queryByText(/3D/)).not.toBeInTheDocument();
  });
});

describe('研究台', () => {
  it('送出全年的比較，算完自動顯示結果', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    show();
    await screen.findByText('可以做');
    choose('和另一種排列比', 'farm:mine');
    choose('風向間隔', '2');
    choose('實驗名稱', '第一次');
    fireEvent.click(screen.getByRole('button', { name: '開始計算' }));
    await waitFor(() => expect(posts).toHaveLength(1));
    expect(posts[0].body).toEqual({
      card: 'wake_layout', title: '第一次',
      params: { farm_ids: ['ref', 'farm:mine'], turbine_id: null, wind: { kind: 'year', wind_id: 'sea', step_deg: 2 } },
    });
    await screen.findByText('排隊中…');
    server.runs = [run(1, 'done')];
    await vi.advanceTimersByTimeAsync(3000);
    await screen.findByText('這種排列因為尾流少發 6.0 %（2 個模型：4.0–6.0 %）。');
    expect(screen.getByText('要注意的事')).toBeTruthy();
    expect(screen.getByText('尾流損失 6.0 %（4.0–6.0）')).toBeTruthy();
    // 算完就不再一直問
    const before = vi.mocked(fetch).mock.calls.length;
    await vi.advanceTimersByTimeAsync(10000);
    expect(vi.mocked(fetch).mock.calls.length).toBe(before);
  });

  it('固定的風：百分比換成小數；數字沒填完或沒有機型時不能送', async () => {
    show();
    await screen.findByText('可以做');
    fireEvent.click(screen.getByRole('button', { name: '固定的風向與風速' }));
    const start = () => screen.getByRole('button', { name: '開始計算' }) as HTMLButtonElement;
    choose('紊流強度（%）', '');
    expect(start().disabled).toBe(true);
    choose('紊流強度（%）', '12');
    choose('排列', 'farm:mine');
    expect(start().disabled).toBe(true); // 這座沒有現成的曲線
    choose('機型', 'guess');
    fireEvent.click(start());
    await waitFor(() => expect(posts).toHaveLength(1));
    expect(posts[0].body).toMatchObject({
      params: { farm_ids: ['farm:mine'], turbine_id: 'guess', wind: { kind: 'steady', direction_deg: 270, speed_m_s: 10, ti: 0.12, wobble_deg: 5 } },
    });
  });

  it('後端不收時說明原因', async () => {
    server.fail = '最近的兩台只隔 100 公尺';
    show();
    await screen.findByText('可以做');
    fireEvent.click(screen.getByRole('button', { name: '開始計算' }));
    expect((await screen.findByRole('alert')).textContent).toContain('只隔 100 公尺');
  });

  it('沒裝引擎時告訴使用者執行什麼，而且不能開始', async () => {
    server.overview = overview({ engines: [{ id: 'pywake', versions: null, error: null }, { id: 'floris', versions: null, error: null }] });
    show();
    expect(await screen.findByText('python tools/setup_research_engines.py')).toBeTruthy();
    expect((screen.getByRole('button', { name: '開始計算' }) as HTMLButtonElement).disabled).toBe(true);
  });

  it('只有一個引擎：可以開始，但說明檢查要兩個都有', async () => {
    const card = { ...overview().cards[0], state: 'unchecked', check: null };
    server.overview = overview({ cards: [card], engines: [{ id: 'pywake', versions: { py_wake: '2' }, error: null }, { id: 'floris', versions: null, error: '環境不能用' }] });
    show();
    await screen.findByText('還沒檢查');
    expect(screen.getByText('兩個引擎都裝好才能檢查。')).toBeTruthy();
    expect((screen.getByRole('button', { name: '重新檢查' }) as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByRole('button', { name: '開始計算' }) as HTMLButtonElement).disabled).toBe(false);
  });

  it('讀結果時剛好斷線：自己再試，不會停在計算中', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    server.runs = [run(1, 'done')];
    show();
    const open = await screen.findByRole('button', { name: '打開第 1 號' });
    vi.mocked(fetch).mockRejectedValueOnce(new Error('斷線'));
    fireEvent.click(open);
    await vi.advanceTimersByTimeAsync(3000);
    await screen.findByText(/這種排列因為尾流少發 6\.0 %/);
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('打開舊的：示範的標籤、失敗的原因、重跑的比對；刪除要確認、只給主管', async () => {
    const guess = run(1, 'done');
    guess.inputs.turbine.citable = false;
    Object.assign(guess.result as object, { same_as: { id: 7, identical: false, difference: 0.0123, same_versions: false } });
    server.runs = [run(2, 'failed', { error: '引擎壞了' }), guess];
    const { unmount } = show();
    fireEvent.click(await screen.findByRole('button', { name: '打開第 2 號' }));
    expect((await screen.findByRole('alert')).textContent).toContain('引擎壞了');
    fireEvent.click(screen.getByRole('button', { name: '打開第 1 號' }));
    await screen.findByText('示範');
    expect(screen.getByText(/照第 7 號重跑，數字最多差 1\.2 %。/).textContent).toContain('兩次的引擎版本不同');

    vi.stubGlobal('confirm', vi.fn(() => false));
    fireEvent.click(screen.getByRole('button', { name: '刪除' }));
    expect(posts).toHaveLength(0);
    vi.stubGlobal('confirm', vi.fn(() => true));
    fireEvent.click(screen.getByRole('button', { name: '刪除' }));
    await waitFor(() => expect(screen.queryByRole('button', { name: '打開第 1 號' })).toBeNull());
    expect(posts).toEqual([{ method: 'DELETE', path: '/runs/1', body: undefined }]);
    expect(screen.queryByText('示範')).toBeNull();
    unmount();

    server.runs = [run(1, 'done')];
    show(false);
    fireEvent.click(await screen.findByRole('button', { name: '打開第 1 號' }));
    await screen.findByRole('button', { name: '重跑' });
    expect(screen.queryByRole('button', { name: '刪除' })).toBeNull();
  });

  it('地圖：每台都讀得到，換模型就換數字', async () => {
    server.runs = [run(1, 'done')];
    show();
    fireEvent.click(await screen.findByRole('button', { name: '打開第 1 號' }));
    const map = await screen.findByRole('img', { name: '參考風場：每台機組的尾流損失' });
    expect(within(map).getByLabelText('2：12.0 %')).toBeTruthy();
    choose('顯示哪個模型', 'floris_gauss');
    expect(within(map).getByLabelText('2：8.0 %')).toBeTruthy();
  });
});

describe('偏航卡', () => {
  const openRun = async (r: Run, scene?: React.ComponentProps<typeof ResearchPage>['scene']) => {
    server.runs = [r];
    render(<ThemeProvider><ResearchPage lang="zh" canDelete scene={scene} openRun={r.id} /></ThemeProvider>);
    await screen.findByRole('img', { name: '轉幾度、整座風場多發多少' });
  };

  it('選題目：風向先填沿著整排吹的那一個，送出轉開哪幾台與 cos 的次方', async () => {
    show();
    fireEvent.click(await screen.findByRole('button', { name: '偏航' }));
    expect(screen.getByText('教學用')).toBeInTheDocument();
    expect(screen.getByLabelText('風從幾度來（270＝西風）')).toHaveValue(314);
    choose('轉開哪幾台', 'all');
    choose('cos 的幾次方', '');
    expect(screen.getByRole('button', { name: '開始計算' })).toBeDisabled();
    choose('cos 的幾次方', '3');
    fireEvent.click(screen.getByRole('button', { name: '開始計算' }));
    await waitFor(() => expect(posts).toHaveLength(1));
    expect(posts[0].body).toEqual({
      card: 'yaw_steering', title: '',
      params: { farm_id: 'ref', turbine_id: null, turned: 'all', power_exponent: 3, wind: { kind: 'steady', direction_deg: 314, speed_m_s: 9, ti: 0.07, wobble_deg: 3 } },
    });
  });

  it('每個模型都說會多發：說轉幾度、多發多少；清單上也是，題目跟著換過去', async () => {
    await openRun(yawRun(1, [[-2, 0, 1.2], [-1, 0, 4.1]], 10, true));
    expect(screen.getByText('把每一排最上風的機組（共 1 台）順時針轉 10°，整座風場多發 1.2–4.1 %（2 個模型都說會多發）。')).toBeInTheDocument();
    expect(screen.getByText('轉開的那幾台自己少發 3.0–4.0 %。')).toBeInTheDocument();
    expect(screen.getByText('順時針 10°：多發 1.2–4.1 %')).toBeInTheDocument();
    expect(screen.getByText('轉開多發嗎？')).toBeInTheDocument();
  });

  it('看法不一致、或都沒有用：不說轉開有用', async () => {
    await openRun(yawRun(1, [[-2, 0, -0.5], [-1, 0, 4.1]], 10, false));
    expect(screen.getByText('各模型的看法不一致，這次的結果不能說轉開有用。')).toBeInTheDocument();
    expect(screen.getByText('平均起來最好的是順時針 10°：從少發 0.5 % 到多發 4.1 %。')).toBeInTheDocument();
    expect(screen.getByText('看法不一（順時針 10°：從少發 0.5 % 到多發 4.1 %）')).toBeInTheDocument();
    cleanup();
    await openRun(yawRun(2, [[-2, 0, -0.5], [-1, 0, 0.04]], 10, false));
    expect(screen.getByText('把每一排最上風的機組（共 1 台）轉開沒有用：不管轉幾度，2 個模型都沒有多發。')).toBeInTheDocument();
    expect(screen.getByText('轉開沒有用：沒有一個模型多發')).toBeInTheDocument(); // 清單不能寫成看法不一
    expect(screen.getAllByText('對準風', { selector: 'td' })).toHaveLength(2); // 各模型自己最好的
  });

  it('地圖與表跟著選的角度和模型；帶著它們到 3D', async () => {
    const scene = { isSite: () => true, show: vi.fn(), shown: null, deleted: vi.fn() };
    await openRun(yawRun(1, [[-2, 0, 1.2], [-1, 0, 4.1]], 10, true), scene);
    const map = screen.getByRole('img', { name: '參考風場：每台機組多發還是少發' });
    expect(within(map).getByLabelText('2：+150 kW')).toBeInTheDocument();
    expect(map.querySelectorAll('line[transform]')).toHaveLength(1); // 只有轉開的那一台畫葉輪
    expect(map.querySelector('line[transform]')?.getAttribute('transform')).toMatch(/^rotate\(280 /); // 風從 270°、順時針 10°
    choose('顯示哪個模型', 'floris_gauss');
    choose('看哪個角度', '-10');
    expect(within(map).getByLabelText('2：+20 kW')).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: '整座風場（逆時針 10°）' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '在 3D 上看' }));
    expect(scene.show).toHaveBeenCalledWith(expect.objectContaining({ farm: 0, model: 'floris_gauss', angle: -10 }));
  });

  it('從 3D 回來接著看同一個角度與模型', async () => {
    const r = yawRun(1, [[-2, 0, 1.2], [-1, 0, 4.1]], 10, true);
    const shown = { run: r as unknown as SceneResult['run'], farm: 0, model: 'floris_gauss', angle: -10, models: [] };
    await openRun(r, { isSite: () => true, show: vi.fn(), shown, deleted: vi.fn() });
    expect(screen.getByLabelText('看哪個角度')).toHaveValue('-10');
    expect(screen.getByLabelText('顯示哪個模型')).toHaveValue('floris_gauss');
  });

  it('看結果時換了題目：那一次的狀態更新不會把填到一半的表單換掉', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    server.runs = [run(1, 'running')];
    render(<ThemeProvider><ResearchPage lang="zh" canDelete openRun={1} /></ThemeProvider>);
    await screen.findByText(/計算中…/);
    fireEvent.click(screen.getByRole('button', { name: '偏航' }));
    choose('cos 的幾次方', '2.5');
    server.runs = [run(1, 'done')];
    await vi.advanceTimersByTimeAsync(3000);
    await screen.findByText(/這種排列因為尾流少發/);
    expect(screen.getByLabelText('cos 的幾次方')).toHaveValue(2.5);
  });
});

describe('結果的一句話', () => {
  const result = (gains: number[]): WakeResult => ({
    yearly: false, directions_deg: null,
    farms: [0, 1].map(i => ({ id: String(i), turbines: 2, free_mw: 2, models: [{ id: 'a', mean_mw: 1, loss_pct: 5, turbine_loss_pct: [] }, { id: 'b', mean_mw: 1, loss_pct: 5, turbine_loss_pct: [] }] })),
    comparison: { gain_pct: { a: gains[0], b: gains[1] } },
  });
  const last = (gains: number[]) => resultSentences(result(gains), 'a', 'zh').at(-1);

  it('方向一致才說哪個好', () => {
    expect(last([1.5, 0.7])).toBe('平均每台，排列 B 發得比較多：B 比 A 多 1.5 %（各模型 0.7–1.5 %，方向一致）。');
    expect(last([-1.5, -0.7])).toContain('排列 A 發得比較多：B 比 A 少 1.5 %');
    expect(last([1.5, -0.2])).toContain('不能分出高低');
    expect(last([0, 0])).toBe('兩種排列發的電一樣多。');
  });
});

describe('圖的刻度與顏色', () => {
  it('上限取整齊的數字，色階兩端不同、超出範圍不會壞', () => {
    expect([0, 0.4, 10.3, 16, 27, 73, 100].map(niceMax)).toEqual([1, 1, 15, 20, 30, 80, 100]);
    expect(lossColor(0, false)).toBe('#cce3fd');
    expect(lossColor(0, true)).toBe(lossColor(1, false));
    expect(lossColor(-1, false)).toBe(lossColor(0, false));
  });

  it('地圖上的字不蓋到旁邊的機組、不超出圖', () => {
    const size = { w: 200, h: 200 };
    const at = (points: [number, number][]) => placeLabels(points, points.map(() => '+100'), 12, size).map(l => l.anchor);
    expect(at([[100, 100]])).toEqual(['start']);
    expect(at([[100, 100], [125, 100]])).toEqual(['end', 'start']); // 右邊有人就放左邊
    expect(at([[190, 100]])).toEqual(['end']); // 放右邊會被切掉
    expect(at([[100, 100], [125, 100], [75, 100]])[0]).toBe('middle');
  });

  it('計算誤差不寫成 -0.0', () => {
    expect([-1e-14, 0.04, -0.06].map(oneDecimal)).toEqual(['0.0', '0.0', '-0.1']);
  });

  it('多發藍、少發紅、沒變灰；0 不寫正負號', () => {
    expect([-1, 0, 1].map(v => changeColor(v, false))).toEqual(['#b02a2e', '#efefef', '#1b64be']);
    expect([0.04, -0.04, 1.25, -2].map(v => signed(v))).toEqual(['0.0', '0.0', '+1.3', '−2.0']);
  });
});
