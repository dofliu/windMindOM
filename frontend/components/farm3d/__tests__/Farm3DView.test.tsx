/** 3D 入口的畫面（WMOM-20261229-01）：載入、模式、機組卡片、場址不同、打不開時的說明。 */

import React from 'react';
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ThemeProvider } from '../../../theme/ThemeProvider';
import * as service from '../../../services/farm3dService';
import type { SceneResult } from '../../../services/researchService';
import { workOrderApi } from '../../../services/workOrderService';
import Farm3DView, { BENCH_PANEL } from '../Farm3DView';
import { PACK, fakePage, type FakePage } from './fakePage';

const status = (more: Partial<service.Farm3DStatus> = {}): service.Farm3DStatus => ({
  imported: true, outdated: false, imported_at: null, site_pack: 'site.txt', turbine_count: 3,
  positions: [{ lat: 20, lon: 125 }], positions_m: [[0, 0], [300, 0], [600, 0]], same_place_m: 50, farm_matches: true, ...more,
});
const turbine = (id: string, state: service.SceneState, codes: service.SceneCode[] = []): service.SceneTurbine => ({
  turbine_id: id, state, wind_m_s: 9, wind_from_deg: 30, power_mw: 1.2, rotor_rpm: 17, pitch_deg: 1, heading_deg: 31, codes,
});
const live = (): service.SceneSnapshot => ({
  live: true, source: 'simulation', farm_id: 'f1', farm_matches: true, time: 't1', local_time: '2026-01-05T08:30:00',
  turbines: [turbine('WT001', 'run'), turbine('WT002', 'trip', [{ code: 42, level: 'T1', text: 'Some PLC text' }]), turbine('WT003', 'run')],
});
const orders = [{ id: 'o1', business_key: 'WO-1', turbine_id: 'WT002', status: 'in_progress', started_at: '2026-01-05', title: '工單標題' }];

const pass = vi.spyOn(service, 'requestPagePass');
const pack = vi.spyOn(service, 'fetchSitePack');
const scene = vi.spyOn(service, 'fetchScene');
const list = vi.spyOn(workOrderApi, 'list');
let page: FakePage;
let content: { get: () => unknown };

type Props = React.ComponentProps<typeof Farm3DView>;
const props = (more: Partial<Props> = {}): Props => ({
  lang: 'zh', active: true, status: status(), farmName: '示範風場', canCreateFarm: true, panels: [],
  onOpenTurbine: vi.fn(), onOpenOrders: vi.fn(), onOpenOverview: vi.fn(), ...more,
});
const named = (zh: string) => ({ name_zh: zh, name_en: `${zh} en` });
const source = { text: '', url: null, license: null };
const lossOf = (id: string, losses: number[]) => ({ id, mean_mw: 1, loss_pct: 8, turbine_loss_pct: losses });
const result = (more: Partial<SceneResult> = {}): SceneResult => ({
  farm: 0, model: 'a', models: [{ id: 'a', ...named('模型甲') }, { id: 'b', ...named('模型乙') }],
  run: {
    id: 7, card: 'wake_layout', title: '西風', status: 'done', created_at: '', created_by: null, rerun_of: null, seconds: 1, error: null, versions: null,
    inputs: {
      farms: [{ id: 'f', ...named('場址'), positions_m: [[0, 0], [300, 0], [600, 0]], source }],
      turbine: { id: 't', ...named('假設機型'), rotor_diameter_m: 71, rated_kw: 2000, citable: false, source },
      wind: { kind: 'steady', direction_deg: 270, speed_m_s: 9, ti: 0.1, wobble_deg: 3 }, models: ['a', 'b'], notes: [],
    },
    result: { yearly: false, directions_deg: null, comparison: null, farms: [{ id: 'f', turbines: 3, free_mw: 3, models: [lossOf('a', [0, 20, 40]), lossOf('b', [0, 10, 20])] }] },
  },
  ...more,
});
const view = (p: Props) => <ThemeProvider><Farm3DView {...p} /></ThemeProvider>;

beforeEach(() => {
  page = fakePage();
  content = { get: () => page.win };
  // jsdom 的內嵌框不會真的載入 3D 頁：換成假的
  vi.spyOn(HTMLIFrameElement.prototype, 'contentWindow', 'get').mockImplementation(() => content.get() as Window);
  pass.mockReset().mockResolvedValue();
  pack.mockReset().mockResolvedValue(PACK);
  scene.mockReset().mockResolvedValue(live());
  list.mockReset().mockResolvedValue({ items: orders, total: 1 } as unknown as Awaited<ReturnType<typeof workOrderApi.list>>);
});
afterEach(() => cleanup());

describe('運維', () => {
  it('換通行證 → 載入 → 顯示風場的數字，機組寫進 3D，施工中的工單出車', async () => {
    render(view(props()));
    expect(await screen.findByText('模擬風場')).toBeInTheDocument();
    expect(pass).toHaveBeenCalled();
    expect(screen.getByTitle('3D 風場')).toHaveAttribute('src', '/farm3d/index.html');
    expect(screen.getByText('01-05 08:30')).toBeInTheDocument();
    expect(screen.getByText('2/3')).toBeInTheDocument();
    await waitFor(() => expect(page.rings).toEqual({ 1: 'run', 2: 'stop', 3: 'run' }));
    await waitFor(() => expect(page.calls).toContain('van:300:true'));
  });

  it('點機組：鏡頭飛過去，卡片列出事件碼（三位數）與工單，可以打開細節', async () => {
    const p = props();
    render(view(p));
    page.views.length = 0;
    // 先等畫面好再找一次：標籤每一格都在動，用 findByRole 等的話每動一次就重找一次，慢的電腦會來不及
    await screen.findByText('模擬風場');
    // 標籤的位置由 3D 的鏡頭決定，假的鏡頭看不到它，所以要連藏起來的一起找
    fireEvent.click(screen.getByRole('button', { name: 'WT002 故障停機', hidden: true }));
    expect(page.views.at(-1)?.[0]).toBe(300);
    const card = screen.getByRole('complementary');
    expect(within(card).getByText('042')).toBeInTheDocument();
    expect(within(card).getByText('Some PLC text')).toBeInTheDocument();
    expect(within(card).getByText(/A02/)).toBeInTheDocument();
    expect(await within(card).findByText('WO-1')).toBeInTheDocument();
    fireEvent.click(within(card).getByRole('button', { name: '風機細節' }));
    expect(p.onOpenTurbine).toHaveBeenCalledWith('WT002');
  });

  it('呼叫端給的頁面才有按鈕（依角色挑過）；全景會把右邊的卡片收起來', async () => {
    render(view(props({ panels: [{ id: 'ops', mode: 'om', label: '營運', node: <p>收支內容</p> }] })));
    await screen.findByText('模擬風場');
    fireEvent.click(screen.getByRole('button', { name: '營運' }));
    expect(screen.getByText('收支內容')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '全景' }));
    expect(screen.queryByText('收支內容')).not.toBeInTheDocument();
  });

  it('研究模式只有研究的頁面；換模式時另一種模式的頁面收起來', async () => {
    render(view(props({ panels: [
      { id: 'ops', mode: 'om', label: '營運', node: <p>收支內容</p> },
      { id: 'bench', mode: 'lab', label: '研究台', node: <p>題目卡</p> },
    ] })));
    await screen.findByText('模擬風場');
    expect(screen.queryByRole('button', { name: '研究台' })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '研究' }));
    fireEvent.click(await screen.findByRole('button', { name: '研究台' }));
    expect(screen.getByText('題目卡')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '營運' })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '運維' }));
    expect(screen.queryByText('題目卡')).not.toBeInTheDocument();
  });

  it('藏起來時停止繪圖、不讀資料，也不重新載入', async () => {
    const p = props();
    const { rerender } = render(view(p));
    await screen.findByText('模擬風場');
    rerender(view({ ...p, active: false }));
    expect(page.win.__NORENDER).toBe(true);
    const read = scene.mock.calls.length;
    await act(async () => void (await new Promise(resolve => setTimeout(resolve, 50))));
    expect(scene.mock.calls.length).toBe(read);
    rerender(view(p));
    expect(page.win.__NORENDER).toBe(false);
    expect(pack).toHaveBeenCalledTimes(1);
  });

  it('沒有即時的風場時說明原因', async () => {
    scene.mockResolvedValue({ live: false, source: null, farm_id: null, farm_matches: true, time: null, local_time: null, turbines: [] });
    render(view(props()));
    expect(await screen.findByText(/還沒選資料來源，或正在產生情境/)).toBeInTheDocument();
  });

  it('別人切換到別座風場：那座的資料一筆都不畫上來，原本的也清掉', async () => {
    const p = props();
    const { rerender } = render(view(p));
    await screen.findByText('模擬風場');
    const other = live();
    other.turbines.forEach(t => (t.state = 'trip'));
    scene.mockResolvedValue({ ...other, farm_id: 'f2', farm_matches: false });
    rerender(view({ ...p, active: false }));
    rerender(view(p));
    expect(await screen.findByRole('button', { name: '建立並切換過去' })).toBeInTheDocument();
    expect(screen.queryByText('模擬風場')).not.toBeInTheDocument();
    expect(page.rings).toEqual({ 1: 'wait', 2: 'wait', 3: 'wait' });
    scene.mockResolvedValue({ ...live(), farm_id: 'f1' });
    rerender(view({ ...p, active: false }));
    rerender(view(p));
    expect(await screen.findByText('模擬風場')).toBeInTheDocument();
    await waitFor(() => expect(page.rings).toEqual({ 1: 'run', 2: 'stop', 3: 'run' }));
  });

  it('藏起來時右邊的頁面也收掉（它自己會一直讀資料）', async () => {
    const p = props({ panels: [{ id: 'ops', mode: 'om', label: '營運', node: <p>收支內容</p> }] });
    const { rerender } = render(view(p));
    await screen.findByText('模擬風場');
    fireEvent.click(screen.getByRole('button', { name: '營運' }));
    rerender(view({ ...p, active: false }));
    expect(screen.queryByText('收支內容')).not.toBeInTheDocument();
    rerender(view(p));
    expect(screen.getByText('收支內容')).toBeInTheDocument();
  });

  it('換模式之前換一張新的通行證（一小時會到期）', async () => {
    render(view(props({ initialMode: 'dev' })));
    await waitFor(() => expect(page.calls).toContain('menu'));
    expect(pass).toHaveBeenCalledTimes(1);
    pass.mockRejectedValue(new Error('暫時換不到')); // 手上的那張可能還能用，照樣往下做
    fireEvent.click(screen.getByRole('button', { name: '運維' }));
    expect(await screen.findByText('模擬風場')).toBeInTheDocument();
    expect(pass).toHaveBeenCalledTimes(2);
  });
});

describe('目前的風場不是這個場址', () => {
  beforeEach(() => void scene.mockResolvedValue({ ...live(), farm_matches: false }));

  it('切換失敗時再按一次只重試切換，不會多建一座', async () => {
    const create = vi.spyOn(service, 'createSiteFarm').mockResolvedValue('new');
    const activate = vi.spyOn(service, 'activateFarm').mockRejectedValue(new Error('正在產生情境'));
    render(view(props()));
    for (const times of [1, 2]) {
      fireEvent.click(await screen.findByRole('button', { name: '建立並切換過去' }));
      await waitFor(() => expect(activate).toHaveBeenCalledTimes(times));
      expect(await screen.findByRole('alert')).toHaveTextContent('正在產生情境');
    }
    expect(create).toHaveBeenCalledTimes(1);
  });

  it('不把資料畫上去；主管可以建立', async () => {
    render(view(props({ status: status({ farm_matches: false }) })));
    expect(await screen.findByRole('button', { name: '建立並切換過去' })).toBeInTheDocument();
    expect(screen.queryByText('模擬風場')).not.toBeInTheDocument();
    expect(page.rings).toEqual({});
  });

  it('其他人只看到說明', async () => {
    render(view(props({ status: status({ farm_matches: false }), canCreateFarm: false })));
    expect(await screen.findByText(/請主管建立/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '建立並切換過去' })).not.toBeInTheDocument();
  });
});

describe('開發與研究', () => {
  it('切過去就停止讀即時資料，切回來重新開始', async () => {
    render(view(props()));
    await screen.findByText('模擬風場');
    fireEvent.click(screen.getByRole('button', { name: '研究' }));
    await waitFor(() => expect(page.calls).toContain('wake'));
    expect(screen.getByText(/示範風況，不是現在的風場/)).toBeInTheDocument();
    expect(screen.queryByText('模擬風場')).not.toBeInTheDocument();
    page.calls.length = 0;
    fireEvent.click(screen.getByRole('button', { name: '開發' }));
    await waitFor(() => expect(page.calls).toEqual(['stop', 'menu']));
    fireEvent.click(screen.getByRole('button', { name: '運維' }));
    expect(await screen.findByText('模擬風場')).toBeInTheDocument();
  });

  it('還沒選資料來源時從開發模式開始', async () => {
    render(view(props({ initialMode: 'dev' })));
    await waitFor(() => expect(page.calls).toContain('menu'));
    expect(scene).not.toHaveBeenCalled();
  });
});

describe('研究台的結果畫在風機上', () => {
  const bench = { id: BENCH_PANEL, mode: 'lab' as const, label: '研究台', node: <p>題目卡</p> };
  const legend = () => screen.findByRole('region', { name: '畫在上面的結果' });
  const starts = () => page.calls.filter(call => call === 'start').length;

  it('從運維切到研究、停掉即時資料，每台依少發多少上色並寫出數字', async () => {
    const p = props();
    const { rerender } = render(view(p));
    await screen.findByText('模擬風場');
    rerender(view({ ...p, result: result() }));
    const card = await legend();
    expect(card).toHaveTextContent('第 7 號：西風');
    expect(card).toHaveTextContent('示範'); // 沒有出處的機型
    expect(card).toHaveTextContent('整座風場少發 8.0 %；最多的是第 3 台，40.0 %');
    expect(card).toHaveTextContent('風往這個方向吹');
    await waitFor(() => expect(page.paints).toEqual({ 1: 0xcce3fd, 2: 0x338ced, 3: 0x0e3d7e }));
    expect(screen.queryByText('模擬風場')).not.toBeInTheDocument();
    expect(screen.getByText(/不是現在的風場/)).toBeInTheDocument();
    expect(page.calls).not.toContain('wake');
    page.views.length = 0;
    fireEvent.click(screen.getByRole('button', { name: '3 因為尾流少發 40.0 %', hidden: true }));
    expect(page.views.at(-1)?.[0]).toBe(600);
  });

  it('換模型只換顏色，場景不重來；色階不變，兩個模型才能比', async () => {
    const onResult = vi.fn();
    const p = props({ initialMode: 'lab', result: result(), onResult });
    const { rerender } = render(view(p));
    fireEvent.change(within(await legend()).getByRole('combobox'), { target: { value: 'b' } });
    const next = onResult.mock.lastCall?.[0] as SceneResult;
    expect(next).toMatchObject({ model: 'b', farm: 0 });
    const before = starts();
    rerender(view({ ...p, result: next }));
    await waitFor(() => expect(page.paints[3]).toBe(0x338ced));
    expect(starts()).toBe(before);
  });

  it('右邊開著研究台時在說明卡換模型，研究台留著；再送一次結果才收起來', async () => {
    const onResult = vi.fn();
    const p = props({ initialMode: 'lab', panels: [bench], result: result(), onResult });
    const { rerender } = render(view(p));
    const card = await legend();
    fireEvent.click(within(card).getByRole('button', { name: '回到結果' }));
    fireEvent.change(within(card).getByRole('combobox'), { target: { value: 'b' } });
    rerender(view({ ...p, result: onResult.mock.lastCall?.[0] as SceneResult }));
    expect(screen.getByText('題目卡')).toBeInTheDocument();
    rerender(view({ ...p, result: result() }));
    expect(screen.queryByText('題目卡')).not.toBeInTheDocument();
  });

  it('沒有一台被尾流影響時不寫「最多的是」，也不會出現 -0.0', async () => {
    const calm = result();
    calm.run.result = { yearly: false, directions_deg: null, comparison: null, farms: [{ id: 'f', turbines: 3, free_mw: 3, models: [{ ...lossOf('a', [-0.0001, 0, 0]), loss_pct: -0.0001 }] }] };
    render(view(props({ result: calm })));
    const card = await legend();
    expect(card).toHaveTextContent('整座風場少發 0.0 %；沒有一台被尾流影響');
    expect(screen.getByRole('button', { name: '1 因為尾流少發 0.0 %', hidden: true })).toBeInTheDocument();
  });

  it('回到結果打開研究台；不看了、換模式都把結果收掉', async () => {
    const onResult = vi.fn();
    const p = props({ initialMode: 'lab', panels: [bench], result: result(), onResult });
    const { rerender } = render(view(p));
    const card = await legend();
    expect(screen.queryByText('題目卡')).not.toBeInTheDocument();
    fireEvent.click(within(card).getByRole('button', { name: '回到結果' }));
    expect(screen.getByText('題目卡')).toBeInTheDocument();
    fireEvent.click(within(card).getByRole('button', { name: '不看了' }));
    fireEvent.click(screen.getByRole('button', { name: '研究' }));
    expect(onResult.mock.calls).toEqual([[null], [null]]);
    rerender(view({ ...p, result: null }));
    await waitFor(() => expect(page.calls).toContain('wake')); // 回到 3D 頁自己的尾流研究
    expect(page.paints).toEqual({ 1: null, 2: null, 3: null });
    expect(screen.queryByRole('region', { name: '畫在上面的結果' })).not.toBeInTheDocument();
  });

  it('偏航卡：藍色多發、紅色少發，轉開的那台機艙真的轉開；換角度場景不重來', async () => {
    const yawed = result();
    yawed.run.inputs.yaw = { angles_deg: [-20, 0, 20], turned: [0], which: 'front', power_exponent: 1.88 };
    yawed.run.result!.yaw = {
      angle_deg: 20, agreed: false,
      models: ['a', 'b'].map((id, i) => ({ id, gain_pct: [-3, 0, 2.5 - 4 * i], turned_change_pct: [-11, 0, -11], turbine_change_kw: [[-100, -40, 0], [0, 0, 0], [-100, 200, 0]] })),
    };
    const onResult = vi.fn();
    const p = props({ initialMode: 'lab', result: yawed, onResult });
    const { rerender } = render(view(p));
    const card = await legend();
    expect(card).toHaveTextContent('轉開每一排最上風的機組（共 1 台）');
    expect(card).toHaveTextContent('整座風場 +2.5 %');
    expect(card).toHaveTextContent('2 個模型：從少發 1.5 % 到多發 2.5 %'); // 看法不一時，3D 上也要看得到
    await waitFor(() => expect(page.paints).toEqual({ 1: 0xea8c89, 2: 0x1b64be, 3: 0xefefef }));
    expect(page.farms.at(-1)?.LV?.map(t => t.head)).toEqual([290, 270, 270]);
    expect(screen.getByRole('button', { name: '1 −100 kW，轉開的', hidden: true })).toBeInTheDocument();

    fireEvent.change(within(card).getByRole('combobox', { name: '看哪個角度' }), { target: { value: '-20' } });
    const before = starts();
    rerender(view({ ...p, result: onResult.mock.lastCall?.[0] as SceneResult }));
    await waitFor(() => expect(page.farms.at(-1)?.LV?.[0].head).toBe(250));
    expect(card).toHaveTextContent('整座風場 −3.0 %');
    expect(starts()).toBe(before);
  });

  it('一整年的結果：沒有風的箭頭，風機面向最常見的風向', async () => {
    const yearly = result();
    yearly.run.inputs.wind = { kind: 'year', wind_id: 'sea', step_deg: 5, ...named('北海'), sector_probability: [0.1, 0.2, 0.5, 0.2] };
    render(view(props({ result: yearly })));
    expect(await legend()).toHaveTextContent('風機面向最常見的風向 180°');
    expect(screen.queryByText('風往這個方向吹')).not.toBeInTheDocument();
    expect(page.farms.at(-1)?.FWD[36]).toBe(90);
  });
});

describe('打不開', () => {
  it('舊版匯入工具整理的：說明要重新匯入，不載入', async () => {
    const p = props({ status: status({ outdated: true }) });
    render(view(p));
    expect(screen.getByRole('alert')).toHaveTextContent('import_farm3d_page.py');
    expect(pass).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: '看風場總覽' }));
    expect(p.onOpenOverview).toHaveBeenCalled();
  });

  it('3D 頁改版、少了要用的名字：列出少了什麼', async () => {
    delete (page.win.__owf as unknown as Record<string, unknown>).flyCam;
    vi.spyOn(console, 'error').mockImplementation(() => {});
    render(view(props()));
    expect(await screen.findByRole('alert')).toHaveTextContent('__owf.flyCam');
  });

  it('通行證拿不到時顯示原因，再試一次會重新載入', async () => {
    pass.mockRejectedValueOnce(new Error('沒有轉給後端'));
    render(view(props()));
    expect(await screen.findByRole('alert')).toHaveTextContent('沒有轉給後端');
    fireEvent.click(screen.getByRole('button', { name: '再試一次' }));
    expect(await screen.findByText('模擬風場')).toBeInTheDocument();
  });
});
