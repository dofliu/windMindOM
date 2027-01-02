/** 3D 入口的畫面（WMOM-20261229-01）：載入、模式、機組卡片、場址不同、打不開時的說明。 */

import React from 'react';
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ThemeProvider } from '../../../theme/ThemeProvider';
import * as service from '../../../services/farm3dService';
import { workOrderApi } from '../../../services/workOrderService';
import Farm3DView from '../Farm3DView';
import { PACK, fakePage, type FakePage } from './fakePage';

const status = (more: Partial<service.Farm3DStatus> = {}): service.Farm3DStatus => ({
  imported: true, outdated: false, imported_at: null, site_pack: 'site.txt', turbine_count: 3,
  positions: [{ lat: 20, lon: 125 }], farm_matches: true, ...more,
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
