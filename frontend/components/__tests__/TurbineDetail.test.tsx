/**
 * TurbineDetail component render 測試（WMOM-20260606-05，EPIC-M5 測試覆蓋擴大）。
 *
 * `components/TurbineDetail.tsx`（1056 行）是 `/admin` 風機詳情頁（A · Calm Operator 改版）：
 *   - PageHeader 麵包屑（返回風場總覽）+ 機名 · TurState label + 狀態 pill + Curtail/Stop/Inspect actions
 *   - 故障 banner（僅 activeFaults 非空才渲染）
 *   - 4 大 hero 數字（Power / Wind / RPM / Gen °C）
 *   - 左欄：主圖（TrendChartPanel，發電量 vs 風速）、子系統健康 8 格、子系統明細 8 tabs、
 *     四通道即時趨勢（LiveTrendsCard，降級到最下方）
 *   - 右欄：OperatorControlCard（6 指令 + 限載）、最近事件、AI 故障診斷（僅 FAULT 才渲染）
 *
 * 本元件先前零 component 測試。延續既有 render 測試範式（ThemeProvider 包裹 +
 * jest-dom matcher + afterEach cleanup + async act flush）。
 *
 * 外部依賴的隔離策略：
 *   - `useTheme` → ThemeProvider 包裹。
 *   - `analyzeTurbineFault`（services/geminiService）→ `vi.mock` 注入可控 spy，
 *     避免真的打 Gemini API；驗 AI 診斷卡的 analyze / dispatch 流程。
 *   - `TrendChartPanel`（recharts + 多支 fetch 的重元件）→ `vi.mock` 換成輕量 stub，
 *     只驗「有掛載 + 收到 turbineId prop」，不重測它自身的 SCADA 圖表行為。
 *   - `global.fetch` → OperatorControlCard 掛載即 GET `/api/control/:id/status` + 每 3s 輪詢、
 *     指令走 POST。以 `vi.fn()` stub 接管：預設回空 status，個別測試覆寫回特定 status 驗 pill。
 *
 * ⚠️ OperatorControlCard 的 mount effect 會觸發 fetch→setState；所有 render 一律以
 * `await renderDetail(...)`（內部 `act(async)` 包 render + flush microtask）收尾，
 * 避免「state update not wrapped in act()」警告污染輸出。3s 輪詢用 real timer，
 * 快速測試內不會二次觸發；cleanup 卸載時 clearInterval。
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { render, screen, fireEvent, cleanup, act, within, waitFor } from '@testing-library/react';
import React from 'react';
import {
  TurbineStatus,
  type TurbineData,
  type FaultInfo,
  type WorkOrder,
  WorkOrderStatus,
} from '../../types';

// ─── mock：AI 診斷服務（避免真打 Gemini）──────────────────────────────────
const mockAnalyze = vi.fn<(t: TurbineData) => Promise<string>>();
vi.mock('../../services/geminiService', () => ({
  analyzeTurbineFault: (t: TurbineData) => mockAnalyze(t),
}));

// ─── mock：TrendChartPanel（recharts + fetch 重元件）換輕量 stub ──────────
vi.mock('../TrendChartPanel', () => ({
  default: ({ turbineId, lang }: { turbineId: string; lang?: string }) => (
    <div data-testid="trend-chart-panel" data-turbine={turbineId} data-lang={lang ?? 'zh'}>
      trend-stub
    </div>
  ),
}));

import TurbineDetail, { noPowerReason } from '../TurbineDetail';
import { ThemeProvider } from '../../theme/ThemeProvider';
import { ScenarioMountProvider } from '../../contexts/ScenarioMountContext';
import { setAuthToken, clearAuthToken } from '../../services/authClient';

type Lang = 'en' | 'zh';

// ─── 工廠 ──────────────────────────────────────────────────────────────────

/** 結構完整的 TurbineData（不用 `as` 強轉），overrides 末尾 spread。 */
function makeTurbine(over: Partial<TurbineData> = {}): TurbineData {
  return {
    id: 7,
    name: 'WTG-07',
    status: TurbineStatus.OPERATING,
    turState: 6,
    powerOutput: 2.34,
    windSpeed: 8.5,
    rotorSpeed: 12.3,
    bladeAngle: 4,
    temperature: 48,
    vibration: 1.2,
    voltage: 690,
    current: 110,
    history: [],
    ...over,
  };
}

function makeFault(over: Partial<FaultInfo> = {}): FaultInfo {
  return {
    scenario_id: 'sc-gearbox-wear',
    turbine_id: 'WT007',
    name_en: 'Gearbox bearing wear',
    name_zh: '齒輪箱軸承磨損',
    severity: 0.62,
    phase: 'developing',
    tripped: false,
    active_alarms: [{ type: 'WARN', code: 4011, desc: 'Bearing temp high' }],
    ...over,
  };
}

function makeWorkOrder(over: Partial<WorkOrder> = {}): WorkOrder {
  return {
    id: 'wo-abcd1234',
    turbineId: 7,
    turbineName: 'WTG-07',
    technicianId: null,
    status: WorkOrderStatus.IN_PROGRESS,
    createdAt: 0,
    faultDescription: '齒輪箱異音',
    notes: '',
    photos: [],
    ...over,
  };
}

// ─── fetch stub helper ──────────────────────────────────────────────────────

interface ControlStatus {
  service_mode?: boolean;
  operator_stop?: boolean;
  curtailment_kw?: number | null;
  stop_mode?: string;
  shutdown_cause?: string;
}

/**
 * 接管 global.fetch。GET status 回 `status`，其餘（POST 指令 / 限載）回空物件。
 * 回傳 spy 供斷言呼叫 body。
 */
/**
 * `GET /api/config/turbine-spec` 回的齒輪比（WMOM-20261202-02）。預設 1＝直驅的 Z72（沒有齒輪箱）；
 * 要測齒輪箱的畫面時在 render 前設成大於 1 的值。`beforeEach` 會設回 1。
 */
let specGearRatio = 1;
const GEARED_RATIO = 104.5;

/**
 * `GET /api/turbines/:id/fatigue-alarms` 回的內容（WMOM-20260505-25 的時間軸）。
 * `null`＝回 500。`beforeEach` 會設回空的紀錄。
 */
let fatigueAlarms: unknown[] | null = [];

function stubFetch(status: ControlStatus = {}): ReturnType<typeof vi.fn> {
  const spy = vi.fn((url: string) => {
    if (typeof url === 'string' && url.includes('/fatigue-alarms')) {
      return fatigueAlarms === null
        ? Promise.resolve({ ok: false, status: 500, json: () => Promise.resolve({}) })
        : Promise.resolve({ ok: true, json: () => Promise.resolve({ turbineId: 'WT001', events: fatigueAlarms }) });
    }
    if (typeof url === 'string' && url.endsWith('/api/config/turbine-spec')) {
      return Promise.resolve({ ok: true, json: () => Promise.resolve({ gear_ratio: specGearRatio }) });
    }
    if (typeof url === 'string' && url.includes('/api/control/') && url.endsWith('/status')) {
      return Promise.resolve({ ok: true, json: () => Promise.resolve(status) });
    }
    // `ScenarioMountProvider` 內建的 `useScenarioMountData` 在「情境掛載中」測試 render 時
    // 會自動打這支——預設回空陣列（合法 TurbineReading[] 形狀），避免與非陣列的 `{}` fallback
    // 撞出 `data.map is not a function` 而讓每個掛載測試都意外帶著 error 狀態。
    if (typeof url === 'string' && url.includes('/api/scenarios/') && url.includes('/turbines')) {
      return Promise.resolve({ ok: true, json: () => Promise.resolve([]) });
    }
    return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
  });
  // 以 vi.stubGlobal 注入，afterEach 的 vi.unstubAllGlobals() 才能正確還原
  // （直接 `global.fetch = spy` 不受 restoreAllMocks 管理、會跨檔洩漏）。
  vi.stubGlobal('fetch', spy);
  return spy;
}

// ─── render helper（async act flush 掉 control status fetch effect）─────────

async function renderDetail(
  opts: {
    turbine?: TurbineData;
    lang?: Lang;
    activeWorkOrder?: WorkOrder;
    onBack?: () => void;
    onDispatch?: (t: TurbineData, fa: string) => void;
    onNavigateInspection?: (turbineId: string) => void;
    /**
     * PR C Phase 1（WMOM-20260926-03）：以 `ScenarioMountProvider` 的 `initialMounted`
     * seed 讓初次 render 就是「已掛載」狀態，避免 post-mount `useEffect` 補呼叫
     * `mount()` 造成的「先跑一次未掛載 render」競態（見 `ScenarioMountContext.tsx`
     * `initialMounted` docstring，`FarmOverview.test.tsx` 同款先例）。
     */
    mountedScenario?: { id: number; name: string };
    /** 顯不顯示模擬器的內部量（WMOM-20261210-16）；不給＝元件的預設（顯示）。 */
    showInternals?: boolean;
  } = {},
) {
  const onBack = opts.onBack ?? vi.fn();
  const onDispatch = opts.onDispatch ?? vi.fn();
  const onNavigateInspection = opts.onNavigateInspection ?? vi.fn();
  let utils!: ReturnType<typeof render>;
  await act(async () => {
    utils = render(
      <ThemeProvider>
        <ScenarioMountProvider initialMounted={opts.mountedScenario ?? null}>
          <TurbineDetail
            turbine={opts.turbine ?? makeTurbine()}
            onBack={onBack}
            onDispatch={onDispatch}
            activeWorkOrder={opts.activeWorkOrder}
            lang={opts.lang ?? 'zh'}
            onNavigateInspection={onNavigateInspection}
            showInternals={opts.showInternals}
          />
        </ScenarioMountProvider>
      </ThemeProvider>,
    );
  });
  return { ...utils, onBack, onDispatch, onNavigateInspection };
}

beforeEach(() => {
  specGearRatio = 1;
  fatigueAlarms = [];
  stubFetch();
  mockAnalyze.mockReset();
  mockAnalyze.mockResolvedValue('診斷結果：建議檢查 NDE 側軸承潤滑。');
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

// ─── 殼層 / header ──────────────────────────────────────────────────────────

describe('TurbineDetail — 殼層與 header', () => {
  it('渲染機名 + TurState label（正常發電）於標題', async () => {
    await renderDetail({ turbine: makeTurbine({ name: 'WTG-07', turState: 6 }) });
    expect(screen.getByText(/WTG-07 · 正常發電/)).toBeInTheDocument();
  });

  it('麵包屑返回鈕 aria-label 正確，點按呼 onBack', async () => {
    const { onBack } = await renderDetail({});
    const back = screen.getByRole('button', { name: '返回風場總覽' });
    fireEvent.click(back);
    expect(onBack).toHaveBeenCalledTimes(1);
  });

  it('header 三個 action 按鈕（限載 / 停機 / 安排檢查）皆渲染', async () => {
    await renderDetail({});
    expect(screen.getByRole('button', { name: '限載' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '停機' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '安排檢查' })).toBeInTheDocument();
  });

  // ─── header「安排檢查」接線（WMOM-20260507-02 sub-task d，WMOM-20260925-05）───
  // 導覽到 workflow 定檢計畫頁籤並帶入 turbine_id；workflow module 的 turbine_id
  // 慣例用 `turbine.name`（與 CreateWorkOrderWizard 一致），非 monitoring/control
  // API 專用的 `WT{padded id}` 格式，故明確斷言帶的是 name 而非 id。
  it('點 header 安排檢查鈕 → onNavigateInspection 帶 turbine.name（非 WT{id} 格式）', async () => {
    const { onNavigateInspection } = await renderDetail({
      turbine: makeTurbine({ id: 7, name: 'WTG-07' }),
    });
    fireEvent.click(screen.getByRole('button', { name: '安排檢查' }));
    expect(onNavigateInspection).toHaveBeenCalledWith('WTG-07');
    expect(onNavigateInspection).not.toHaveBeenCalledWith('WT007');
  });

  it('未傳入 onNavigateInspection（optional prop 未接線的舊呼叫端）→ 點擊安排檢查鈕不拋錯', async () => {
    // 直接 render，不透過 renderDetail 的預設 vi.fn() 補全，驗證 fallback no-op 真的生效。
    await act(async () => {
      render(
        <ThemeProvider>
          <ScenarioMountProvider>
            <TurbineDetail
              turbine={makeTurbine()}
              onBack={vi.fn()}
              onDispatch={vi.fn()}
              lang="zh"
            />
          </ScenarioMountProvider>
        </ThemeProvider>,
      );
    });
    expect(() => {
      fireEvent.click(screen.getByRole('button', { name: '安排檢查' }));
    }).not.toThrow();
  });

  // ─── header「停機」接線（WMOM-20260507-02 sub-task b + WMOM-20260923-09）───
  // 同「操作控制」卡片正常停機是重複入口（設計稿既有意圖），直接呼叫同一支
  // `/api/control/command` endpoint；卡片自身 3s 輪詢會反映最新狀態，故此處
  // 只驗證有打對 endpoint/body，不重複驗證狀態顯示（OperatorControlCard 已測）。
  it('點 header 停機鈕 → POST stop 指令到 /api/control/command', async () => {
    const spy = stubFetch({});
    await renderDetail({ turbine: makeTurbine({ id: 7 }) });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: '停機' }));
    });
    expect(spy).toHaveBeenCalledWith(
      'http://localhost:8100/api/control/command',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ turbineId: 'WT007', command: 'stop' }),
      }),
    );
  });

  it('header 停機鈕點擊期間 disabled，完成後恢復可點擊', async () => {
    let resolveFetch!: (v: unknown) => void;
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string) => {
        if (typeof url === 'string' && url.includes('/api/control/command')) {
          return new Promise(resolve => {
            resolveFetch = resolve;
          });
        }
        return Promise.resolve({ json: () => Promise.resolve({}) });
      }),
    );
    await renderDetail({});
    const btn = screen.getByRole('button', { name: '停機' });
    fireEvent.click(btn);
    await waitFor(() => expect(btn).toBeDisabled());
    await act(async () => {
      resolveFetch({ json: () => Promise.resolve({}) });
    });
    await waitFor(() => expect(btn).not.toBeDisabled());
  });

  it('已登入（有 token）→ header 停機鈕走 authFetch 帶 Authorization header', async () => {
    const spy = stubFetch({});
    setAuthToken('test-token-xyz');
    try {
      await renderDetail({});
      await act(async () => {
        fireEvent.click(screen.getByRole('button', { name: '停機' }));
      });
      const call = spy.mock.calls.find(([url]: [string]) => String(url).includes('/api/control/command'));
      expect(call).toBeDefined();
      const [, init] = call as [string, RequestInit];
      expect((init.headers as Record<string, string>).Authorization).toBe('Bearer test-token-xyz');
    } finally {
      clearAuthToken();
    }
  });

  // ─── header「限載」接線（WMOM-20260507-02 sub-task c + WMOM-20260925-02）───
  // 與右欄「操作控制」卡片的限載輸入是同一支 `/api/control/curtail` endpoint 的重複入口，
  // 此處只驗證 modal 開關 + 送出的 endpoint/body/header，不重複驗證狀態顯示
  // （OperatorControlCard 自身輪詢已測，見下方「操作控制卡」describe）。
  it('點 header 限載鈕 → 開啟設定限載 dialog', async () => {
    await renderDetail({});
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '限載' }));
    expect(screen.getByRole('dialog')).toBeInTheDocument();
    expect(screen.getByText('設定限載')).toBeInTheDocument();
  });

  it('限載 dialog 點取消 → 關閉不打 API', async () => {
    const spy = stubFetch({});
    await renderDetail({});
    fireEvent.click(screen.getByRole('button', { name: '限載' }));
    const dialog = screen.getByRole('dialog');
    fireEvent.click(within(dialog).getByRole('button', { name: '取消' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(spy.mock.calls.some(([url]) => String(url).includes('/api/control/curtail'))).toBe(false);
  });

  it('限載 dialog 點 ✕ 關閉鈕 → 關閉不打 API', async () => {
    await renderDetail({});
    fireEvent.click(screen.getByRole('button', { name: '限載' }));
    const dialog = screen.getByRole('dialog');
    fireEvent.click(within(dialog).getByRole('button', { name: '關閉' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('限載 dialog 輸入 kW 值送出 → POST /api/control/curtail 帶正確 body，成功後關窗', async () => {
    const spy = stubFetch({});
    await renderDetail({ turbine: makeTurbine({ id: 7 }) });
    fireEvent.click(screen.getByRole('button', { name: '限載' }));
    const dialog = screen.getByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText('限載 (kW)'), { target: { value: '1500' } });
    await act(async () => {
      fireEvent.click(within(dialog).getByRole('button', { name: '確認限載' }));
    });
    expect(spy).toHaveBeenCalledWith(
      'http://localhost:8100/api/control/curtail',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ turbineId: 'WT007', powerLimitKw: 1500 }),
      }),
    );
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('限載 dialog 留空送出 → powerLimitKw 為 null（語意同解除限載）', async () => {
    const spy = stubFetch({});
    await renderDetail({ turbine: makeTurbine({ id: 7 }) });
    fireEvent.click(screen.getByRole('button', { name: '限載' }));
    const dialog = screen.getByRole('dialog');
    await act(async () => {
      fireEvent.click(within(dialog).getByRole('button', { name: '確認限載' }));
    });
    expect(spy).toHaveBeenCalledWith(
      'http://localhost:8100/api/control/curtail',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ turbineId: 'WT007', powerLimitKw: null }),
      }),
    );
  });

  it('限載 dialog 輸入負值 → 前端擋下不送出，顯示錯誤訊息', async () => {
    const spy = stubFetch({});
    await renderDetail({});
    fireEvent.click(screen.getByRole('button', { name: '限載' }));
    const dialog = screen.getByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText('限載 (kW)'), { target: { value: '-5' } });
    await act(async () => {
      fireEvent.click(within(dialog).getByRole('button', { name: '確認限載' }));
    });
    expect(screen.getByText('請輸入有效的 kW 值')).toBeInTheDocument();
    expect(spy.mock.calls.some(([url]) => String(url).includes('/api/control/curtail'))).toBe(false);
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  });

  it('限載 dialog 送出後端非 2xx → 顯示後端 detail 訊息，dialog 不關', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string) => {
        if (typeof url === 'string' && url.includes('/api/control/curtail')) {
          return Promise.resolve({
            ok: false,
            status: 403,
            json: () => Promise.resolve({ detail: 'Supervisor role required' }),
          });
        }
        if (typeof url === 'string' && url.endsWith('/status')) {
          return Promise.resolve({ json: () => Promise.resolve({}) });
        }
        return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
      }),
    );
    await renderDetail({});
    fireEvent.click(screen.getByRole('button', { name: '限載' }));
    const dialog = screen.getByRole('dialog');
    fireEvent.change(within(dialog).getByLabelText('限載 (kW)'), { target: { value: '1000' } });
    await act(async () => {
      fireEvent.click(within(dialog).getByRole('button', { name: '確認限載' }));
    });
    expect(screen.getByText('Supervisor role required')).toBeInTheDocument();
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  });

  it('已登入（有 token）→ header 限載送出走 authFetch 帶 Authorization header', async () => {
    const spy = stubFetch({});
    setAuthToken('test-token-header-curtail');
    try {
      await renderDetail({});
      fireEvent.click(screen.getByRole('button', { name: '限載' }));
      const dialog = screen.getByRole('dialog');
      fireEvent.change(within(dialog).getByLabelText('限載 (kW)'), { target: { value: '800' } });
      await act(async () => {
        fireEvent.click(within(dialog).getByRole('button', { name: '確認限載' }));
      });
      const call = spy.mock.calls.find(([url]: [string]) => String(url).includes('/api/control/curtail'));
      expect(call).toBeDefined();
      const [, init] = call as [string, RequestInit];
      expect((init.headers as Record<string, string>).Authorization).toBe(
        'Bearer test-token-header-curtail',
      );
    } finally {
      clearAuthToken();
    }
  });

  it('狀態 pill 依 status 顯示對應文字（運轉中）', async () => {
    await renderDetail({ turbine: makeTurbine({ status: TurbineStatus.OPERATING }) });
    expect(screen.getByText('運轉中')).toBeInTheDocument();
  });

  it('狀態 pill：FAULT → 故障', async () => {
    await renderDetail({ turbine: makeTurbine({ status: TurbineStatus.FAULT }) });
    expect(screen.getByText('故障')).toBeInTheDocument();
  });

  it('狀態 pill：IDLE → 待機', async () => {
    await renderDetail({ turbine: makeTurbine({ status: TurbineStatus.IDLE }) });
    // IDLE 下「待機」會出現兩處：header status pill + 最近事件卡的待機事件。
    // 斷言 >=2 同時守住兩處渲染（若 header pill 退化成別字，count 掉到 1 即抓到）。
    expect(screen.getAllByText('待機').length).toBeGreaterThanOrEqual(2);
  });

  it('狀態 pill：OFFLINE → 離線', async () => {
    await renderDetail({ turbine: makeTurbine({ status: TurbineStatus.OFFLINE }) });
    expect(screen.getByText('離線')).toBeInTheDocument();
  });

  it('未知 turState → fallback「State {n}」', async () => {
    await renderDetail({ turbine: makeTurbine({ turState: 99 }) });
    expect(screen.getByText(/State 99/)).toBeInTheDocument();
  });

  it('室外溫 / 風向有值時於 sub 顯示', async () => {
    await renderDetail({ turbine: makeTurbine({ outsideTemp: 18.4, windDirection: 230 }) });
    expect(screen.getByText(/室外/)).toBeInTheDocument();
    expect(screen.getByText(/風向/)).toBeInTheDocument();
  });

  it('lang=en → header 與 actions 走英文', async () => {
    await renderDetail({ lang: 'en', turbine: makeTurbine({ turState: 6 }) });
    expect(screen.getByText(/WTG-07 · Production/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Curtail' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Inspect' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Back to farm overview' })).toBeInTheDocument();
  });
});

// ─── 4 hero 數字 ────────────────────────────────────────────────────────────

describe('TurbineDetail — hero 數字', () => {
  it('Power / Wind / RPM / Gen °C 四格皆渲染並格式化', async () => {
    await renderDetail({
      turbine: makeTurbine({ powerOutput: 2.34, windSpeed: 8.5, rotorSpeed: 12.3, genStatorTemp1: 95 }),
    });
    // 4 個 hero Stat label 皆在（功率 與 overview 明細 DataRow 同字 → getAllByText）
    expect(screen.getAllByText('功率').length).toBeGreaterThan(0);
    expect(screen.getByText('風速')).toBeInTheDocument();
    expect(screen.getByText('RPM')).toBeInTheDocument();
    // 格式化後的值（hero 與 live-trends / 明細可能同值 → getAllByText 容許多處）
    expect(screen.getAllByText('2.34').length).toBeGreaterThan(0); // Power MW（2 位）
    expect(screen.getAllByText('8.5').length).toBeGreaterThan(0); // Wind（1 位）
    expect(screen.getAllByText('12.3').length).toBeGreaterThan(0); // RPM（1 位）
    expect(screen.getAllByText('95').length).toBeGreaterThan(0); // Gen °C（0 位）
  });

  it('genStatorTemp1 缺漏時 Gen °C 退回 temperature', async () => {
    await renderDetail({ turbine: makeTurbine({ genStatorTemp1: undefined, temperature: 48 }) });
    // hero Gen °C 以 0 位顯示 → 48
    expect(screen.getAllByText('48').length).toBeGreaterThan(0);
  });
});

// ─── 故障 banner ────────────────────────────────────────────────────────────

describe('TurbineDetail — 故障 banner', () => {
  it('無 activeFaults → 不渲染「即時告警」banner', async () => {
    await renderDetail({ turbine: makeTurbine({ activeFaults: [] }) });
    expect(screen.queryByText('即時告警')).not.toBeInTheDocument();
  });

  it('有 activeFaults → 渲染 banner 含故障名稱 + 嚴重度百分比 + phase', async () => {
    await renderDetail({
      turbine: makeTurbine({
        activeFaults: [makeFault({ name_en: 'Gearbox bearing wear', severity: 0.62, phase: 'developing' })],
      }),
    });
    expect(screen.getByText('即時告警')).toBeInTheDocument();
    // FaultBanner 以 navigator.language 決定名稱語系；jsdom 預設 'en-US' → 顯示 name_en
    expect(screen.getByText('Gearbox bearing wear')).toBeInTheDocument();
    expect(screen.getByText(/62\.0%/)).toBeInTheDocument();
    expect(screen.getByText('developing')).toBeInTheDocument();
  });

  it('tripped 故障 → 顯示 TRIPPED pill', async () => {
    await renderDetail({ turbine: makeTurbine({ activeFaults: [makeFault({ tripped: true })] }) });
    expect(screen.getByText('TRIPPED')).toBeInTheDocument();
  });

  it('active_alarms 逐筆顯示 type + desc', async () => {
    await renderDetail({
      turbine: makeTurbine({
        activeFaults: [makeFault({ active_alarms: [{ type: 'WARN', code: 4011, desc: 'Bearing temp high' }] })],
      }),
    });
    expect(screen.getByText(/\[WARN\] Bearing temp high/)).toBeInTheDocument();
  });
});

// ─── 子系統健康 + 明細 tabs ─────────────────────────────────────────────────

describe('TurbineDetail — 子系統健康與明細', () => {
  it('直驅機型（Z72，齒輪比 1）：子系統健康沒有「齒輪箱」這一格', async () => {
    await renderDetail({});
    const healthCard = screen.getByText('子系統健康').parentElement as HTMLElement;
    ['發電機', '變槳', '偏航', '塔筒', '葉片', '變頻器', '冷卻'].forEach(l => {
      expect(within(healthCard).getByText(l)).toBeInTheDocument();
    });
    expect(within(healthCard).queryByText('齒輪箱')).not.toBeInTheDocument();
  });

  it('有齒輪箱的機型：子系統健康 8 格 label 皆渲染', async () => {
    specGearRatio = GEARED_RATIO;
    await renderDetail({});
    const healthCard = screen.getByText('子系統健康').parentElement as HTMLElement;
    // HealthBar label：發電機 / 齒輪箱 / 變槳 / 偏航 / 塔筒 / 葉片 / 變頻器 / 冷卻
    // （發電機·變頻器 與明細 tab 按鈕同字 → 必須 scope 在健康卡內查）
    ['發電機', '齒輪箱', '變槳', '偏航', '塔筒', '葉片', '變頻器', '冷卻'].forEach(l => {
      expect(within(healthCard).getByText(l)).toBeInTheDocument();
    });
  });

  it('明細 8 個 tab 皆渲染，預設「總覽」aria-pressed', async () => {
    await renderDetail({});
    const overviewTab = screen.getByRole('button', { name: '總覽' });
    expect(overviewTab).toHaveAttribute('aria-pressed', 'true');
    ['發電機', '旋角系統', '變頻器', '機艙', '轉向系統', '電網/氣象', '載荷/疲勞'].forEach(l => {
      expect(screen.getByRole('button', { name: l })).toBeInTheDocument();
    });
  });

  it('點明細 tab → 切換 aria-pressed + 顯示該 tab 內容', async () => {
    await renderDetail({ turbine: makeTurbine({ genSpeed: 1500, voltage: 690 }) });
    const genTab = screen.getByRole('button', { name: '發電機' });
    fireEvent.click(genTab);
    expect(genTab).toHaveAttribute('aria-pressed', 'true');
    // generator tab 標題（SubsystemSection title）
    expect(screen.getByText('WGEN Generator')).toBeInTheDocument();
    // 轉速值（0 位）
    expect(screen.getByText(/1500 RPM/)).toBeInTheDocument();
  });

  it('明細缺值 → DataRow 顯示「—」fallback', async () => {
    await renderDetail({ turbine: makeTurbine({ genPower: undefined, genSpeed: undefined }) });
    // overview WGEN Power（fmt undefined → —）
    expect(screen.getAllByText(/—/).length).toBeGreaterThan(0);
  });

  it('lang=en → 明細 tab 走英文', async () => {
    await renderDetail({ lang: 'en' });
    expect(screen.getByRole('button', { name: 'Overview' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Load/Fatigue' })).toBeInTheDocument();
  });
});

// ─── 載荷/疲勞 tab：疲勞警報時間軸（WMOM-20260505-25）──────────────────────

describe('TurbineDetail — Load/Fatigue tab 疲勞警報時間軸', () => {
  const openFatigue = async () => {
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: '載荷/疲勞' }));
    });
  };

  it('列出等級變化：時間、部位、前後等級、當時的 RUL，新的在前', async () => {
    fatigueAlarms = [
      { timestamp: '2026-03-02T05:30:00.000000+00:00', component: 'tower', fromLevel: 1, toLevel: 2, rulHours: 4000 },
      { timestamp: '2026-03-01T22:10:00.000000+00:00', component: 'blade', fromLevel: 0, toLevel: 1, rulHours: null },
    ];
    const spy = stubFetch();
    await renderDetail({ turbine: makeTurbine({ id: 3 }) });
    await openFatigue();
    const first = (await screen.findByText('2026-03-02 05:30')).closest('div') as HTMLElement;
    expect(within(first).getByText('塔架 注意 →')).toBeInTheDocument();
    expect(within(first).getByText('警告')).toBeInTheDocument();
    expect(within(first).getByText('RUL 5月 16天')).toBeInTheDocument();
    const second = screen.getByText('2026-03-01 22:10').closest('div') as HTMLElement;
    expect(within(second).getByText('葉片 正常 →')).toBeInTheDocument();
    expect(within(second).getByText('注意')).toBeInTheDocument();
    expect(within(second).getByText('RUL —')).toBeInTheDocument();
    const rows = screen.getAllByText(/^2026-03-0\d \d\d:\d\d$/).map(n => n.textContent);
    expect(rows).toEqual(['2026-03-02 05:30', '2026-03-01 22:10']);
    expect(spy.mock.calls.some(c => String(c[0]).includes('/api/turbines/WT003/fatigue-alarms'))).toBe(true);
  });

  it('看不到答案的角色（showInternals=false）→ 沒有累積損傷 / 剩餘壽命 / 警報時間軸，也不讀警報紀錄', async () => {
    const spy = stubFetch();
    await renderDetail({ turbine: makeTurbine({ id: 3 }), showInternals: false });
    await openFatigue();
    // 量得到的載荷與 DEL 照舊
    expect(screen.getByText('WLOD Load & Fatigue')).toBeInTheDocument();
    expect(screen.getByText('DEL 塔架 FA')).toBeInTheDocument();
    // 模擬器的內部量整塊不畫（後端也不給這些資料）
    expect(screen.queryByText('累積損傷與剩餘壽命')).not.toBeInTheDocument();
    expect(screen.queryByText('預估剩餘壽命')).not.toBeInTheDocument();
    expect(screen.queryByText('塔架警報')).not.toBeInTheDocument();
    expect(screen.queryByText('還沒有疲勞警報的紀錄。')).not.toBeInTheDocument();
    expect(spy.mock.calls.some(c => String(c[0]).includes('/fatigue-alarms'))).toBe(false);
  });

  it('預設（主管、管理員、沒有登入）→ 累積損傷與剩餘壽命照舊顯示', async () => {
    stubFetch();
    await renderDetail({ turbine: makeTurbine({ id: 3 }) });
    await openFatigue();
    expect(screen.getByText('累積損傷與剩餘壽命')).toBeInTheDocument();
    expect(screen.getByText('預估剩餘壽命')).toBeInTheDocument();
  });

  it('沒有紀錄 → 顯示說明，不多出警報 badge', async () => {
    await renderDetail({ turbine: makeTurbine({}) });
    await openFatigue();
    expect(await screen.findByText('還沒有疲勞警報的紀錄。')).toBeInTheDocument();
    expect(screen.getAllByText('正常')).toHaveLength(2);
  });

  it('讀取失敗 → 顯示讀不到，不拋錯', async () => {
    fatigueAlarms = null;
    stubFetch();
    await renderDetail({ turbine: makeTurbine({}) });
    await openFatigue();
    expect(await screen.findByText('讀不到警報紀錄。')).toBeInTheDocument();
  });

  it('目前的警報等級變了 → 重讀一次紀錄', async () => {
    const spy = stubFetch();
    const calls = () => spy.mock.calls.filter(c => String(c[0]).includes('/fatigue-alarms')).length;
    const { rerender } = await renderDetail({ turbine: makeTurbine({ scadaTags: { WLOD_AlmTwr: 0 } }) });
    await openFatigue();
    await waitFor(() => expect(calls()).toBe(1));
    await act(async () => {
      rerender(
        <ThemeProvider>
          <ScenarioMountProvider initialMounted={null}>
            <TurbineDetail turbine={makeTurbine({ scadaTags: { WLOD_AlmTwr: 1 } })} onBack={() => {}} onDispatch={() => {}} />
          </ScenarioMountProvider>
        </ThemeProvider>,
      );
    });
    await waitFor(() => expect(calls()).toBe(2));
  });

  it('情境掛載中 → 不讀即時風場的紀錄，顯示說明', async () => {
    const spy = stubFetch();
    await renderDetail({ mountedScenario: { id: 7, name: '颱風測試' } });
    await openFatigue();
    expect(screen.getByText('情境掛載中不顯示（紀錄屬於即時風場）。')).toBeInTheDocument();
    expect(spy.mock.calls.some(c => String(c[0]).includes('/fatigue-alarms'))).toBe(false);
  });

  it('lang=en → 英文標籤', async () => {
    fatigueAlarms = [
      { timestamp: '2026-03-02T05:30:00.000000+00:00', component: 'blade', fromLevel: 2, toLevel: 3, rulHours: 100 },
    ];
    stubFetch();
    await renderDetail({ turbine: makeTurbine({}), lang: 'en' });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: 'Load/Fatigue' }));
    });
    expect(screen.getByText('Fatigue Alarm Timeline')).toBeInTheDocument();
    const row = (await screen.findByText('2026-03-02 05:30')).closest('div') as HTMLElement;
    expect(within(row).getByText('RUL 4d')).toBeInTheDocument();
  });
});

// ─── 載荷/疲勞 tab：累積損傷 / RUL / 疲勞警報（WMOM-20260505-25-a）───────────

describe('TurbineDetail — Load/Fatigue tab 累積損傷 / RUL / 疲勞警報', () => {
  it('無 scadaTags → 兩個警報 badge 皆顯示「正常」，RUL 顯示「—」', async () => {
    await renderDetail({ turbine: makeTurbine({}) });
    fireEvent.click(screen.getByRole('button', { name: '載荷/疲勞' }));
    expect(screen.getAllByText('正常')).toHaveLength(2);
    // 「—」在其他既有 DataRow（DEL tower FA/DEL blade flap 缺值 fallback）也會出現，
    // 需 scope 在 RUL 那一列才不誤判其他列。
    const rulRow = screen.getByText('預估剩餘壽命').closest('div');
    expect(within(rulRow!).getByText('—')).toBeInTheDocument();
  });

  it('scadaTags 帶塔架/葉片警報等級 → 顯示對應中文標籤與正確 RUL 換算', async () => {
    await renderDetail({
      turbine: makeTurbine({
        scadaTags: { WLOD_AlmTwr: 3, WLOD_AlmBld: 1, WLOD_RulHours: 4000 },
      }),
    });
    fireEvent.click(screen.getByRole('button', { name: '載荷/疲勞' }));
    expect(screen.getByText('危險')).toBeInTheDocument();
    expect(screen.getByText('注意')).toBeInTheDocument();
    // 4000h ÷ 24 = 166 天 → 5 月 16 天
    expect(screen.getByText('5月 16天')).toBeInTheDocument();
  });

  it('rulHours 跨年 → 換算成年+月（不顯示日）', async () => {
    await renderDetail({ turbine: makeTurbine({ scadaTags: { WLOD_RulHours: 40000 } }) });
    fireEvent.click(screen.getByRole('button', { name: '載荷/疲勞' }));
    // 40000h ÷ 24 = 1666 天 → 4 年 6 月
    expect(screen.getByText('4年 6月')).toBeInTheDocument();
  });

  it('rulHours = -1（尚無足夠發電時數估算損傷速率）→ 顯示「—」而非負數', async () => {
    await renderDetail({ turbine: makeTurbine({ scadaTags: { WLOD_RulHours: -1 } }) });
    fireEvent.click(screen.getByRole('button', { name: '載荷/疲勞' }));
    const rulRow = screen.getByText('預估剩餘壽命').closest('div');
    expect(within(rulRow!).getByText('—')).toBeInTheDocument();
  });

  it('累積損傷比例（damageTowerFa/damageBladeFlap）正確換算成百分比', async () => {
    await renderDetail({
      turbine: makeTurbine({ damageTowerFa: 0.1234, damageBladeFlap: 0.9 }),
    });
    fireEvent.click(screen.getByRole('button', { name: '載荷/疲勞' }));
    expect(screen.getByText('12.34%')).toBeInTheDocument();
    expect(screen.getByText('90.00%')).toBeInTheDocument();
  });

  it('lang=en → 警報 badge 與 RUL 標籤走英文', async () => {
    await renderDetail({
      lang: 'en',
      turbine: makeTurbine({ scadaTags: { WLOD_AlmTwr: 4, WLOD_RulHours: 4000 } }),
    });
    fireEvent.click(screen.getByRole('button', { name: 'Load/Fatigue' }));
    expect(screen.getByText('Shutdown')).toBeInTheDocument();
    expect(screen.getByText('Estimated RUL')).toBeInTheDocument();
    // 4000h → 166 天 → 5mo 16d
    expect(screen.getByText('5mo 16d')).toBeInTheDocument();
  });

  it('警報等級為非整數或超出 0-4 範圍 → clamp + round，不拋錯（scadaTags 型別無法保證乾淨整數）', async () => {
    await renderDetail({
      turbine: makeTurbine({ scadaTags: { WLOD_AlmTwr: 2.5, WLOD_AlmBld: 5 } }),
    });
    fireEvent.click(screen.getByRole('button', { name: '載荷/疲勞' }));
    // 2.5 四捨五入 → 3「危險」
    expect(screen.getByText('危險')).toBeInTheDocument();
    // 5 clamp → 4「停機」——「停機」同時是 header 停機鈕文字，須 scope 在
    // 「葉片警報」那一列才不誤判 header 按鈕。
    const bladeAlarmRow = screen.getByText('葉片警報').closest('div');
    expect(within(bladeAlarmRow!).getByText('停機')).toBeInTheDocument();
  });

  it('警報等級為負數 → clamp 到 0「正常」', async () => {
    await renderDetail({ turbine: makeTurbine({ scadaTags: { WLOD_AlmTwr: -1 } }) });
    fireEvent.click(screen.getByRole('button', { name: '載荷/疲勞' }));
    expect(screen.getAllByText('正常')).toHaveLength(2);
  });

  it('rulHours 介於 0-24 小時（未滿 1 天）→ 顯示「0天」（已知顯示粒度限制，非負數/非「—」）', async () => {
    await renderDetail({ turbine: makeTurbine({ scadaTags: { WLOD_RulHours: 5 } }) });
    fireEvent.click(screen.getByRole('button', { name: '載荷/疲勞' }));
    const rulRow = screen.getByText('預估剩餘壽命').closest('div');
    expect(within(rulRow!).getByText('0天')).toBeInTheDocument();
  });
});

// ─── 振動頻譜 tab：5 頻帶 / crest / kurtosis 警報（WMOM-20260505-25-b）────────

describe('TurbineDetail — Vibration tab 頻譜警報', () => {
  const openVib = () => fireEvent.click(screen.getByRole('button', { name: '振動頻譜' }));

  it('無 scadaTags → 8 個 badge 皆「無資料」（不可誤報正常），數值「—」', async () => {
    specGearRatio = GEARED_RATIO;
    await renderDetail({ turbine: makeTurbine({}) });
    openVib();
    expect(screen.getAllByText('無資料')).toHaveLength(8);
    expect(screen.queryByText('正常')).not.toBeInTheDocument();
    const hfRow = screen.getByText('高頻').closest('div');
    expect(within(hfRow!).getByText('— / — mm/s')).toBeInTheDocument();
    expect(screen.getByText('1P（轉子）')).toBeInTheDocument();
    expect(screen.getByText('寬頻')).toBeInTheDocument();
  });

  it('直驅機型（Z72）：齒輪嚙合頻帶、GMF 與邊帶不顯示，軸承診斷照常', async () => {
    await renderDetail({
      turbine: makeTurbine({
        scadaTags: { WVIB_BandGearX: 0.01, WVIB_BandGearY: 0.0, WVIB_AlarmGear: 0, WVIB_BpfoFreq: 5.0, WVIB_BpfoAmp: 0.05 },
      }),
    });
    openVib();
    expect(screen.getByText('1P（轉子）')).toBeInTheDocument();
    expect(screen.queryByText('齒輪嚙合')).not.toBeInTheDocument();
    expect(screen.getByText('軸承診斷')).toBeInTheDocument();
    expect(screen.queryByText('軸承 / 齒輪診斷')).not.toBeInTheDocument();
    expect(screen.getByText('BPFO（外環）')).toBeInTheDocument();
    expect(screen.queryByText('齒輪嚙合頻率（GMF）')).not.toBeInTheDocument();
    expect(screen.queryByText('邊帶 一階 / 二階')).not.toBeInTheDocument();
    expect(screen.queryByText('邊帶能量比')).not.toBeInTheDocument();
  });

  it('頻帶 RMS 與警報等級依 tag 顯示，且各自對應正確的列', async () => {
    specGearRatio = GEARED_RATIO;
    await renderDetail({
      turbine: makeTurbine({
        scadaTags: {
          WVIB_BandGearX: 0.6123, WVIB_BandGearY: 0.4, WVIB_AlarmGear: 1,
          WVIB_Band1pX: 1.0, WVIB_Band1pY: 2.0, WVIB_Alarm1p: 2,
          WVIB_Thresh1pWarn: 0.8, WVIB_Thresh1pAlrm: 1.5,
        },
      }),
    });
    openVib();
    const gearRow = screen.getByText('齒輪嚙合').closest('div');
    expect(within(gearRow!).getByText('0.612 / 0.400 mm/s')).toBeInTheDocument();
    expect(within(gearRow!).getByText('警告')).toBeInTheDocument();
    const onePRow = screen.getByText('1P（轉子）').closest('div');
    expect(within(onePRow!).getByText('警報')).toBeInTheDocument();
    expect(screen.getByText('0.800 / 1.500 mm/s')).toBeInTheDocument();
  });

  it('crest / kurtosis / overall 警報各自獨立顯示', async () => {
    await renderDetail({
      turbine: makeTurbine({
        scadaTags: {
          WVIB_CrestFactor: 7.5, WVIB_AlarmCrest: 2,
          WVIB_Kurtosis: 5.5, WVIB_AlarmKurt: 1,
          WVIB_AlarmOverall: 2,
        },
      }),
    });
    openVib();
    const crestRow = screen.getByText('波峰因數').closest('div');
    expect(within(crestRow!).getByText('7.50')).toBeInTheDocument();
    expect(within(crestRow!).getByText('警報')).toBeInTheDocument();
    const kurtRow = screen.getByText('峰度').closest('div');
    expect(within(kurtRow!).getByText('警告')).toBeInTheDocument();
    const overallRow = screen.getByText('整體振動警報').closest('div');
    expect(within(overallRow!).getByText('警報')).toBeInTheDocument();
  });

  it('警報等級非整數 / 越界 → clamp + round，不拋錯', async () => {
    await renderDetail({
      turbine: makeTurbine({ scadaTags: { WVIB_Alarm1p: 1.6, WVIB_AlarmHf: 9, WVIB_AlarmBb: -3 } }),
    });
    openVib();
    const onePRow = screen.getByText('1P（轉子）').closest('div');
    expect(within(onePRow!).getByText('警報')).toBeInTheDocument(); // 1.6 → 2
    const hfRow = screen.getByText('高頻').closest('div');
    expect(within(hfRow!).getByText('警報')).toBeInTheDocument(); // 9 → 2
    const bbRow = screen.getByText('寬頻').closest('div');
    expect(within(bbRow!).getByText('正常')).toBeInTheDocument(); // -3 → 0
    // 其餘未帶值的列為「無資料」
    const threePRow = screen.getByText('3P（葉片通過）').closest('div');
    expect(within(threePRow!).getByText('無資料')).toBeInTheDocument();
  });

  it('軸承/齒輪診斷：BPFO/BPFI/GMF/邊帶各自對應正確的列與格式', async () => {
    specGearRatio = GEARED_RATIO;
    await renderDetail({
      turbine: makeTurbine({
        scadaTags: {
          WVIB_BpfoFreq: 5.123, WVIB_BpfoAmp: 0.0456,
          WVIB_BpfiFreq: 7.891, WVIB_BpfiAmp: 0.0789,
          WVIB_GmfFreq: 123.46,
          WVIB_Sideband1Amp: 0.111, WVIB_Sideband2Amp: 0.222,
          WVIB_SidebandRatio: 0.3333,
        },
      }),
    });
    openVib();
    const outer = screen.getByText('BPFO（外環）').closest('div');
    expect(within(outer!).getByText('5.12 Hz / 0.046 mm/s')).toBeInTheDocument();
    const inner = screen.getByText('BPFI（內環）').closest('div');
    expect(within(inner!).getByText('7.89 Hz / 0.079 mm/s')).toBeInTheDocument();
    const gmf = screen.getByText('齒輪嚙合頻率（GMF）').closest('div');
    expect(within(gmf!).getByText('123.5 Hz')).toBeInTheDocument();
    const sb = screen.getByText('邊帶 一階 / 二階').closest('div');
    expect(within(sb!).getByText('0.111 / 0.222 mm/s')).toBeInTheDocument();
    const ratio = screen.getByText('邊帶能量比').closest('div');
    expect(within(ratio!).getByText('0.333')).toBeInTheDocument();
  });

  it('軸承/齒輪診斷：部分缺值 → 僅缺的欄位顯示「—」，Freq/Amp 不互換', async () => {
    specGearRatio = GEARED_RATIO;
    await renderDetail({
      turbine: makeTurbine({ scadaTags: { WVIB_BpfoFreq: 5.0, WVIB_BpfiAmp: 0.05, WVIB_GmfFreq: NaN } }),
    });
    openVib();
    const outer = screen.getByText('BPFO（外環）').closest('div');
    expect(within(outer!).getByText('5.00 Hz / — mm/s')).toBeInTheDocument();
    const inner = screen.getByText('BPFI（內環）').closest('div');
    expect(within(inner!).getByText('— Hz / 0.050 mm/s')).toBeInTheDocument();
    const gmf = screen.getByText('齒輪嚙合頻率（GMF）').closest('div');
    expect(within(gmf!).getByText('— Hz')).toBeInTheDocument();
  });

  it('軸承/齒輪診斷：無 scadaTags → 全部顯示「—」不拋錯', async () => {
    specGearRatio = GEARED_RATIO;
    await renderDetail({ turbine: makeTurbine({}) });
    openVib();
    const outer = screen.getByText('BPFO（外環）').closest('div');
    expect(within(outer!).getByText('— Hz / — mm/s')).toBeInTheDocument();
    const gmf = screen.getByText('齒輪嚙合頻率（GMF）').closest('div');
    expect(within(gmf!).getByText('— Hz')).toBeInTheDocument();
    const ratio = screen.getByText('邊帶能量比').closest('div');
    expect(within(ratio!).getByText('—')).toBeInTheDocument();
  });

  it('lang=en → tab 與標籤走英文', async () => {
    await renderDetail({
      lang: 'en',
      turbine: makeTurbine({ scadaTags: { WVIB_AlarmOverall: 1 } }),
    });
    fireEvent.click(screen.getByRole('button', { name: 'Vibration' }));
    expect(screen.getByText('Crest factor')).toBeInTheDocument();
    const overallRow = screen.getByText('Overall vibration alarm').closest('div');
    expect(within(overallRow!).getByText('Warning')).toBeInTheDocument();
  });
});

// ─── TrendChartPanel 接線 ───────────────────────────────────────────────────

describe('TurbineDetail — 詳細趨勢面板接線', () => {
  it('TrendChartPanel 收到 padding 後的 turbineApiId（WT007）', async () => {
    await renderDetail({ turbine: makeTurbine({ id: 7 }) });
    const panel = screen.getByTestId('trend-chart-panel');
    expect(panel).toHaveAttribute('data-turbine', 'WT007');
  });

  it('id padding 至三位（id=12 → WT012）', async () => {
    await renderDetail({ turbine: makeTurbine({ id: 12 }) });
    expect(screen.getByTestId('trend-chart-panel')).toHaveAttribute('data-turbine', 'WT012');
  });

  it('lang prop 傳遞給 TrendChartPanel', async () => {
    await renderDetail({ lang: 'en' });
    expect(screen.getByTestId('trend-chart-panel')).toHaveAttribute('data-lang', 'en');
  });
});

// ─── OperatorControlCard ────────────────────────────────────────────────────

describe('TurbineDetail — 操作控制卡', () => {
  it('掛載即以 padding 後 id GET 控制狀態', async () => {
    const spy = stubFetch({});
    await renderDetail({ turbine: makeTurbine({ id: 7 }) });
    // 走 authFetch（WMOM-20260923-09）：第二參數恆存在（至少帶 headers 物件），
    // 故用 objectContaining 而非精確單參數比對；header 內容由下方專測驗證。
    expect(spy).toHaveBeenCalledWith(
      'http://localhost:8100/api/control/WT007/status',
      expect.any(Object),
    );
  });

  it('已登入（有 token）→ GET 控制狀態走 authFetch 帶 Authorization header（WMOM-20260923-09）', async () => {
    // 驗證真的走 authFetch 而非裸 fetch：`expect.any(Object)` 無法區分兩者，
    // 必須實際檢查 header 內容（比照 WMOM-20260923-07 匯出鈕的驗證手法）。
    const spy = stubFetch({});
    setAuthToken('test-token-ctrl');
    try {
      await renderDetail({ turbine: makeTurbine({ id: 7 }) });
      const call = spy.mock.calls.find(([url]: [string]) => String(url).endsWith('/status'));
      expect(call).toBeDefined();
      const [, init] = call as [string, RequestInit];
      expect((init.headers as Record<string, string>).Authorization).toBe('Bearer test-token-ctrl');
    } finally {
      clearAuthToken();
    }
  });

  it('6 個指令按鈕 + 限載設定鈕皆渲染', async () => {
    await renderDetail({});
    expect(screen.getByRole('button', { name: '▶ 啟動' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '■ 正常停機' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '⚠ 緊急停機' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '復位' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '進入定檢' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '設定限載' })).toBeInTheDocument();
  });

  it('service_mode=true → 顯示定檢模式 pill + 按鈕變「結束定檢」', async () => {
    stubFetch({ service_mode: true });
    await renderDetail({});
    expect(screen.getByText('定檢模式')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '結束定檢' })).toBeInTheDocument();
  });

  it('operator_stop=true → 手動停機 pill', async () => {
    stubFetch({ operator_stop: true });
    await renderDetail({});
    expect(screen.getByText('手動停機')).toBeInTheDocument();
  });

  it('stop_mode=emergency → 緊急停機 pill', async () => {
    stubFetch({ stop_mode: 'emergency' });
    await renderDetail({});
    expect(screen.getByText('緊急停機')).toBeInTheDocument();
  });

  it('curtailment_kw 有值 → 限載 pill + 解除鈕', async () => {
    stubFetch({ curtailment_kw: 1500 });
    await renderDetail({});
    expect(screen.getByText('限載 1500 kW')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '解除' })).toBeInTheDocument();
  });

  it('shutdown_cause 非 idle → 顯示原因 pill', async () => {
    stubFetch({ shutdown_cause: 'grid_loss' });
    await renderDetail({});
    expect(screen.getByText('原因：grid_loss')).toBeInTheDocument();
  });

  it('shutdown_cause=idle → 不顯示原因 pill', async () => {
    stubFetch({ shutdown_cause: 'idle' });
    await renderDetail({});
    expect(screen.queryByText(/原因：/)).not.toBeInTheDocument();
  });

  it('點啟動 → POST start 指令 + 顯示 OK 訊息 pill', async () => {
    const spy = stubFetch({});
    await renderDetail({ turbine: makeTurbine({ id: 7 }) });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: '▶ 啟動' }));
    });
    expect(spy).toHaveBeenCalledWith(
      'http://localhost:8100/api/control/command',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ turbineId: 'WT007', command: 'start' }),
      }),
    );
    expect(screen.getByText('start OK')).toBeInTheDocument();
  });

  it('點緊急停機 → POST emergency_stop 指令', async () => {
    const spy = stubFetch({});
    await renderDetail({ turbine: makeTurbine({ id: 7 }) });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: '⚠ 緊急停機' }));
    });
    expect(spy).toHaveBeenCalledWith(
      'http://localhost:8100/api/control/command',
      expect.objectContaining({
        body: JSON.stringify({ turbineId: 'WT007', command: 'emergency_stop' }),
      }),
    );
  });

  it('進入定檢 → POST service_on（service_mode=false 時）', async () => {
    const spy = stubFetch({ service_mode: false });
    await renderDetail({ turbine: makeTurbine({ id: 7 }) });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: '進入定檢' }));
    });
    expect(spy).toHaveBeenCalledWith(
      'http://localhost:8100/api/control/command',
      expect.objectContaining({
        body: JSON.stringify({ turbineId: 'WT007', command: 'service_on' }),
      }),
    );
  });

  it('設定限載 → POST curtail 帶 parseFloat 後的 powerLimitKw', async () => {
    const spy = stubFetch({});
    await renderDetail({ turbine: makeTurbine({ id: 7 }) });
    const input = screen.getByPlaceholderText('限載 kW');
    fireEvent.change(input, { target: { value: '1200' } });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: '設定限載' }));
    });
    expect(spy).toHaveBeenCalledWith(
      'http://localhost:8100/api/control/curtail',
      expect.objectContaining({
        body: JSON.stringify({ turbineId: 'WT007', powerLimitKw: 1200 }),
      }),
    );
  });

  it('空限載值設定 → powerLimitKw 送 null（解除）', async () => {
    const spy = stubFetch({});
    await renderDetail({ turbine: makeTurbine({ id: 7 }) });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: '設定限載' }));
    });
    expect(spy).toHaveBeenCalledWith(
      'http://localhost:8100/api/control/curtail',
      expect.objectContaining({
        body: JSON.stringify({ turbineId: 'WT007', powerLimitKw: null }),
      }),
    );
  });

  it('點解除限載 → POST curtail null', async () => {
    const spy = stubFetch({ curtailment_kw: 1500 });
    await renderDetail({ turbine: makeTurbine({ id: 7 }) });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: '解除' }));
    });
    expect(spy).toHaveBeenCalledWith(
      'http://localhost:8100/api/control/curtail',
      expect.objectContaining({
        body: JSON.stringify({ turbineId: 'WT007', powerLimitKw: null }),
      }),
    );
  });

  // ─── authFetch 稽核（WMOM-20260923-09）：sendCmd/setCurtail 亦需帶 Authorization ──
  // 上方既有指令測試只驗 method/body（objectContaining 對 headers 不敏感，不會因
  // 退回裸 fetch 而 fail），故另補這兩支直接檢查 header 內容，鎖住 sendCmd/setCurtail
  // 走 authFetch（而非只鎖 refresh 的 GET）。
  it('已登入（有 token）→ 指令（啟動）走 authFetch 帶 Authorization header', async () => {
    const spy = stubFetch({});
    setAuthToken('test-token-cmd');
    try {
      await renderDetail({ turbine: makeTurbine({ id: 7 }) });
      await act(async () => {
        fireEvent.click(screen.getByRole('button', { name: '▶ 啟動' }));
      });
      const call = spy.mock.calls.find(([url]: [string]) => String(url).endsWith('/control/command'));
      expect(call).toBeDefined();
      const [, init] = call as [string, RequestInit];
      expect((init.headers as Record<string, string>).Authorization).toBe('Bearer test-token-cmd');
    } finally {
      clearAuthToken();
    }
  });

  it('已登入（有 token）→ 限載設定走 authFetch 帶 Authorization header', async () => {
    const spy = stubFetch({});
    setAuthToken('test-token-curtail');
    try {
      await renderDetail({ turbine: makeTurbine({ id: 7 }) });
      await act(async () => {
        fireEvent.click(screen.getByRole('button', { name: '設定限載' }));
      });
      const call = spy.mock.calls.find(([url]: [string]) => String(url).endsWith('/control/curtail'));
      expect(call).toBeDefined();
      const [, init] = call as [string, RequestInit];
      expect((init.headers as Record<string, string>).Authorization).toBe('Bearer test-token-curtail');
    } finally {
      clearAuthToken();
    }
  });

  it('已登入（有 token）→ 解除限載走 authFetch 帶 Authorization header', async () => {
    const spy = stubFetch({ curtailment_kw: 1500 });
    setAuthToken('test-token-clear');
    try {
      await renderDetail({ turbine: makeTurbine({ id: 7 }) });
      await act(async () => {
        fireEvent.click(screen.getByRole('button', { name: '解除' }));
      });
      const call = spy.mock.calls.find(([url]: [string]) => String(url).endsWith('/control/curtail'));
      expect(call).toBeDefined();
      const [, init] = call as [string, RequestInit];
      expect((init.headers as Record<string, string>).Authorization).toBe('Bearer test-token-clear');
    } finally {
      clearAuthToken();
    }
  });

  // 操作結果的訊息 2 秒後清掉；卡片卸載時要取消那個計時器——以前沒取消，
  // 測試檔結束、環境拆掉之後計時器才觸發 setMsg，CI 報 unhandled error（window is not defined）
  it('操作結果的訊息：卡片卸載時取消 2 秒後清訊息的計時器', async () => {
    stubFetch({ curtailment_kw: 1500 });
    const setSpy = vi.spyOn(globalThis, 'setTimeout');
    const clearSpy = vi.spyOn(globalThis, 'clearTimeout');
    const { unmount } = await renderDetail({ turbine: makeTurbine({ id: 7 }) });
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: '解除' }));
    });
    expect(screen.getByText('已解除')).toBeInTheDocument();
    const idx = setSpy.mock.calls.findIndex((call) => call[1] === 2000);
    expect(idx).toBeGreaterThanOrEqual(0);
    const timerId = setSpy.mock.results[idx].value;
    expect(clearSpy).not.toHaveBeenCalledWith(timerId);
    unmount();
    expect(clearSpy).toHaveBeenCalledWith(timerId);
  });
});

// ─── 最近事件 ────────────────────────────────────────────────────────────────

describe('TurbineDetail — 最近事件', () => {
  it('OPERATING + 無故障 + 低風速 → 顯示「併網中」事件', async () => {
    await renderDetail({
      turbine: makeTurbine({ status: TurbineStatus.OPERATING, windSpeed: 6, activeFaults: [] }),
    });
    expect(screen.getByText('併網中')).toBeInTheDocument();
  });

  it('IDLE → 顯示「待機」事件', async () => {
    await renderDetail({
      turbine: makeTurbine({ status: TurbineStatus.IDLE, windSpeed: 6, activeFaults: [] }),
    });
    // header pill +「最近事件」待機事件兩處皆「待機」→ 斷言 >=2 同時守住事件卡渲染
    expect(screen.getAllByText('待機').length).toBeGreaterThanOrEqual(2);
  });

  it('高風速（>12）→ 顯示「高風速」事件', async () => {
    await renderDetail({ turbine: makeTurbine({ windSpeed: 14, activeFaults: [] }) });
    expect(screen.getByText('高風速')).toBeInTheDocument();
  });

  it('OFFLINE + 無故障 + 低風速 → 無事件 placeholder', async () => {
    await renderDetail({
      turbine: makeTurbine({ status: TurbineStatus.OFFLINE, windSpeed: 5, activeFaults: [] }),
    });
    expect(screen.getByText('目前無事件。')).toBeInTheDocument();
  });
});

// ─── AI 故障診斷卡 ───────────────────────────────────────────────────────────

describe('TurbineDetail — AI 故障診斷卡', () => {
  it('非 FAULT → 不渲染 AI 診斷卡', async () => {
    await renderDetail({ turbine: makeTurbine({ status: TurbineStatus.OPERATING }) });
    expect(screen.queryByText('AI 故障診斷')).not.toBeInTheDocument();
  });

  it('FAULT → 渲染 AI 診斷卡並自動分析（呼 analyzeTurbineFault）', async () => {
    const t = makeTurbine({ status: TurbineStatus.FAULT });
    await renderDetail({ turbine: t });
    expect(screen.getByText('AI 故障診斷')).toBeInTheDocument();
    expect(mockAnalyze).toHaveBeenCalledTimes(1);
    expect(mockAnalyze).toHaveBeenCalledWith(t);
    // 自動分析結果回填
    expect(screen.getByText(/建議檢查 NDE 側軸承潤滑/)).toBeInTheDocument();
  });

  it('點重新分析 → 再呼 analyze 並更新結果', async () => {
    mockAnalyze.mockResolvedValueOnce('第一次結果').mockResolvedValueOnce('第二次結果');
    await renderDetail({ turbine: makeTurbine({ status: TurbineStatus.FAULT }) });
    expect(screen.getByText('第一次結果')).toBeInTheDocument();
    await act(async () => {
      fireEvent.click(screen.getByRole('button', { name: '重新分析' }));
    });
    expect(mockAnalyze).toHaveBeenCalledTimes(2);
    expect(screen.getByText('第二次結果')).toBeInTheDocument();
  });

  it('分析失敗 → 顯示錯誤訊息', async () => {
    mockAnalyze.mockRejectedValue(new Error('boom'));
    await renderDetail({ turbine: makeTurbine({ status: TurbineStatus.FAULT }) });
    expect(screen.getByText('分析失敗，請重試。')).toBeInTheDocument();
  });

  it('有結果且無 activeWorkOrder → 派遣鈕可用，點按帶結果呼 onDispatch', async () => {
    mockAnalyze.mockResolvedValue('診斷：軸承磨損');
    const t = makeTurbine({ status: TurbineStatus.FAULT });
    const { onDispatch } = await renderDetail({ turbine: t });
    const dispatchBtn = screen.getByRole('button', { name: '派遣技術員' });
    // 派遣鈕在 auto-analyze 結果寫入 state 後才解除 disabled → waitFor 等 effect 鏈 settle
    await waitFor(() => expect(dispatchBtn).not.toBeDisabled());
    fireEvent.click(dispatchBtn);
    expect(onDispatch).toHaveBeenCalledWith(t, '診斷：軸承磨損');
  });

  it('有 activeWorkOrder → 顯示「工單處理中」pill 取代派遣鈕', async () => {
    await renderDetail({
      turbine: makeTurbine({ status: TurbineStatus.FAULT }),
      activeWorkOrder: makeWorkOrder({ id: 'wo-abcd1234' }),
    });
    expect(screen.getByText(/工單 #1234 處理中/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '派遣技術員' })).not.toBeInTheDocument();
  });

  it('lang=en → AI 卡走英文標題與按鈕', async () => {
    await renderDetail({ turbine: makeTurbine({ status: TurbineStatus.FAULT }), lang: 'en' });
    expect(screen.getByText('AI Fault Diagnosis')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Dispatch technician' })).toBeInTheDocument();
  });
});

// ─── 為何不發電（#3 狀態可見性，WMOM-20260718-04）───────────────────────────

describe('noPowerReason（純函式）', () => {
  const base = { powerOutput: 0, windSpeed: 10, status: TurbineStatus.IDLE, turState: 1 };

  it('有發電（>0.05 MW）→ null（不解釋）', () => {
    expect(noPowerReason({ ...base, powerOutput: 1.5 })).toBeNull();
  });

  it('故障 → warn「故障跳機」（優先於風速/狀態）', () => {
    const r = noPowerReason({ ...base, status: TurbineStatus.FAULT, windSpeed: 27 });
    expect(r?.tone).toBe('warn');
    expect(r?.zh).toContain('故障跳機');
  });

  it('緊急停機（turState 7）→ warn', () => {
    const r = noPowerReason({ ...base, turState: 7 });
    expect(r?.tone).toBe('warn');
    expect(r?.zh).toContain('緊急停機');
  });

  it('切出風速（>25）→ amber「切出風速」', () => {
    const r = noPowerReason({ ...base, windSpeed: 27 });
    expect(r?.tone).toBe('amber');
    expect(r?.zh).toContain('切出風速');
  });

  it('低於切入（<3）→ amber「待風」', () => {
    const r = noPowerReason({ ...base, windSpeed: 2 });
    expect(r?.tone).toBe('amber');
    expect(r?.zh).toContain('待風');
  });

  it('正常停機（turState 9）→ amber「正常停機」，且優先於高風（不誤標切出）', () => {
    const r = noPowerReason({ ...base, turState: 9, windSpeed: 27 });
    expect(r?.tone).toBe('amber');
    expect(r?.zh).toContain('正常停機');
    expect(r?.zh).not.toContain('切出');
  });

  it('啟動發電等風（IDLE + turState 5，風速剛過切入）→ amber「等風中」（WMOM-20261207-03）', () => {
    const r = noPowerReason({ ...base, turState: 5, windSpeed: 3.1 });
    expect(r?.tone).toBe('amber');
    expect(r?.zh).toContain('等風中');
    // 發電準備（4）一樣；真的在起動（OPERATING）不算等風
    expect(noPowerReason({ ...base, turState: 4, windSpeed: 3.2 })?.zh).toContain('等風中');
    expect(noPowerReason({ ...base, turState: 5, windSpeed: 6, status: TurbineStatus.OPERATING })?.zh).toBe('目前未發電');
  });

  it('待機（turState 2）→ amber「待機中」', () => {
    expect(noPowerReason({ ...base, turState: 2 })?.zh).toContain('待機中');
  });

  it('自動停機（turState 1，正常風速）→ amber「自動停機」', () => {
    expect(noPowerReason({ ...base, turState: 1, windSpeed: 10 })?.zh).toContain('自動停機');
  });

  it('離線（status OFFLINE，無其他線索）→ muted「離線」（與 turbineStatusTone 一致）', () => {
    const r = noPowerReason({ ...base, status: TurbineStatus.OFFLINE, turState: 6, windSpeed: 10 });
    expect(r?.tone).toBe('muted');
    expect(r?.zh).toContain('離線');
  });

  it('待機（IDLE，turState undefined）→ amber「待機」', () => {
    const r = noPowerReason({ powerOutput: 0, windSpeed: 10, status: TurbineStatus.IDLE, turState: undefined });
    expect(r?.tone).toBe('amber');
    expect(r?.zh).toBe('待機');
  });

  it('generic fallback（OPERATING 但 power 0、turState undefined、風速正常）→「目前未發電」', () => {
    const r = noPowerReason({ powerOutput: 0, windSpeed: 10, status: TurbineStatus.OPERATING, turState: undefined });
    expect(r?.zh).toBe('目前未發電');
  });

  it('資料未就緒（powerOutput NaN）→ null（不臆測）', () => {
    expect(noPowerReason({ ...base, powerOutput: Number.NaN })).toBeNull();
  });
});

describe('TurbineDetail — 為何不發電 chip', () => {
  it('正常發電 → 不顯示 chip', async () => {
    await renderDetail({ turbine: makeTurbine({ powerOutput: 2.34 }) });
    expect(screen.queryByText(/為何不發電/)).not.toBeInTheDocument();
  });

  it('切出風速（power 0 + wind 27）→ 顯示 chip 說明', async () => {
    await renderDetail({ turbine: makeTurbine({ powerOutput: 0, windSpeed: 27, status: TurbineStatus.IDLE }) });
    expect(screen.getByText(/為何不發電/)).toBeInTheDocument();
    expect(screen.getByText(/切出風速/)).toBeInTheDocument();
  });

  it('故障跳機（power 0 + FAULT）→ 顯示 chip', async () => {
    await renderDetail({ turbine: makeTurbine({ powerOutput: 0, status: TurbineStatus.FAULT }) });
    expect(screen.getByText(/故障跳機/)).toBeInTheDocument();
  });

  it('lang=en cut-out → 英文說明', async () => {
    await renderDetail({ turbine: makeTurbine({ powerOutput: 0, windSpeed: 27, status: TurbineStatus.IDLE }), lang: 'en' });
    expect(screen.getByText(/Why no power/)).toBeInTheDocument();
    expect(screen.getByText(/Cut-out wind/)).toBeInTheDocument();
  });
});

// ─── 顯示重設計（#5，WMOM-20260718-05）───────────────────────────────────────

describe('TurbineDetail — 顯示重設計', () => {
  it('主圖「發電量 vs 風速」置頂，四通道趨勢降級到其後（DOM 順序）', async () => {
    await renderDetail({});
    const primary = screen.getByText('發電量 vs 風速 · 過去到現在');
    const fourCh = screen.getByText(/四通道/); // 全形空格易致 exact 比對失敗，用 regex
    expect(primary).toBeInTheDocument();
    expect(fourCh).toBeInTheDocument();
    // 主圖在四通道之前 → primary.compareDocumentPosition(fourCh) 含 FOLLOWING(4)
    expect(primary.compareDocumentPosition(fourCh) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('主圖區塊掛載 TrendChartPanel（且位於主圖標題之後、四通道之前 → 屬主圖區）', async () => {
    await renderDetail({});
    const primary = screen.getByText('發電量 vs 風速 · 過去到現在');
    const stub = screen.getByTestId('trend-chart-panel');
    const fourCh = screen.getByText(/四通道/);
    expect(stub).toBeInTheDocument();
    // stub 在主圖標題之後、四通道之前 → 確實掛在主圖區（而非頁面他處）
    expect(primary.compareDocumentPosition(stub) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(stub.compareDocumentPosition(fourCh) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('lang=en 主圖標題 = Power vs Wind · over time', async () => {
    await renderDetail({ lang: 'en' });
    expect(screen.getByText('Power vs Wind · over time')).toBeInTheDocument();
  });
});

// ─── 情境掛載（PR C Phase 1，DEC-20260926-01 / WMOM-20260926-03）───────────────

describe('TurbineDetail — 情境掛載中', () => {
  it('顯示「情境檢視中」banner 含情境名稱', async () => {
    await renderDetail({ mountedScenario: { id: 7, name: '颱風測試' } });
    const banner = screen.getByRole('status');
    expect(banner).toHaveTextContent('情境檢視中');
    expect(banner).toHaveTextContent('颱風測試');
  });

  it('未掛載時不顯示 banner', async () => {
    await renderDetail({});
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });

  it('header 限載/停機/安排檢查三鈕皆 disabled 並帶說明 title', async () => {
    await renderDetail({ mountedScenario: { id: 7, name: '颱風測試' } });
    for (const label of ['限載', '停機', '安排檢查']) {
      const btn = screen.getByRole('button', { name: label });
      expect(btn).toBeDisabled();
      expect(btn).toHaveAttribute('title', expect.stringContaining('情境唯讀檢視'));
    }
  });

  it('點停機鈕不觸發 /api/control 指令（disabled 阻擋，不是只是視覺灰階）', async () => {
    const spy = stubFetch({});
    await renderDetail({ turbine: makeTurbine({ id: 7 }), mountedScenario: { id: 7, name: 'x' } });
    // 情境掛載本身會打 /api/scenarios/7/turbines（ScenarioMountProvider 內建的
    // useScenarioMountData）——這是預期中的合法 fetch，此測試只驗證點擊被 disabled 的
    // 停機鈕不會另外觸發 /api/control/* 寫入指令。
    fireEvent.click(screen.getByRole('button', { name: '停機' }));
    expect(
      spy.mock.calls.some(([url]) => typeof url === 'string' && url.includes('/api/control/')),
    ).toBe(false);
  });

  it('不渲染 TrendChartPanel，改顯示情境唯讀說明', async () => {
    await renderDetail({ mountedScenario: { id: 7, name: '颱風測試' } });
    expect(screen.queryByTestId('trend-chart-panel')).not.toBeInTheDocument();
    expect(screen.getByText(/情境唯讀檢視不提供本圖/)).toBeInTheDocument();
  });

  it('操作控制卡改顯示停用說明，不發起 /api/control 輪詢', async () => {
    const spy = stubFetch({});
    await renderDetail({ mountedScenario: { id: 7, name: '颱風測試' } });
    expect(screen.getByText(/情境唯讀檢視中停用/)).toBeInTheDocument();
    expect(
      spy.mock.calls.some(([url]) => typeof url === 'string' && url.includes('/api/control/')),
    ).toBe(false);
  });

  it('FAULT 狀態下 AI 診斷卡仍會自動分析（唯讀分析非寫入），但派遣鈕 disabled', async () => {
    mockAnalyze.mockResolvedValue('診斷結果');
    await renderDetail({
      turbine: makeTurbine({ status: TurbineStatus.FAULT }),
      mountedScenario: { id: 7, name: '颱風測試' },
    });
    await waitFor(() => expect(mockAnalyze).toHaveBeenCalled());
    await waitFor(() => {
      const btn = screen.getByRole('button', { name: '派遣技術員' });
      expect(btn).toBeDisabled();
    });
  });

  // code review should-fix：情境掛載 fetch 失敗時 banner 原本從未顯示任何錯誤提示。
  it('情境 fetch 失敗（404，如已被刪除）→ banner 顯示錯誤說明', async () => {
    vi.stubGlobal('fetch', vi.fn((url: string) => {
      if (typeof url === 'string' && url.includes('/api/scenarios/') && url.includes('/turbines')) {
        return Promise.resolve({ ok: false, status: 404 });
      }
      return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
    }));
    await renderDetail({ mountedScenario: { id: 999, name: '已刪除情境' } });
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument());
    expect(screen.getByRole('alert')).toHaveTextContent(/載入這個情境失敗/);
  });
});
