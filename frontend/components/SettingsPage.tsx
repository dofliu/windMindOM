/**
 * SettingsPage — A · Calm Operator 改版（套新元件，所有 API 不動）。
 *
 * 條件區塊：
 *   - DataSource selector
 *   - SIMULATION：simulation params + turbine spec + wind control + grid control
 *   - OPC_DA：server / progId
 *   - MODBUS_TCP：ip / port / slaveId
 *   - API 端點資訊
 */

import React, { useEffect, useRef, useState } from 'react';
import { type AppSettings, DataSourceType } from '../types';
import { Btn, Card, Field, Input, PageHeader, Select, StatusPill } from './ui';
import { useTheme } from '../theme/ThemeProvider';
import type { SaveResult } from '../hooks/useSettings';
import type { SourceMode } from '../hooks/useSourceGate';
import { authFetch } from '../services/authClient';
import { responseErrorText } from '../utils/responseError';

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? 'http://localhost:8100';
/** 給人看的後端位址：正式版的 API_BASE 是空字串（和網頁同一個網址）。 */
const BACKEND = API_BASE || window.location.origin;

/**
 * 套用之後的訊息。後端會擋下範圍外、型別不對的值（WMOM-20261210-06）：擋下時以紅色顯示原因——以前電網
 * 照樣顯示「已套用」，風況則一律說「無法連線」。
 */
interface Notice {
  text: string;
  error: boolean;
}

const WIND_PROFILES = [
  { id: 'auto', en: 'Auto (daily pattern)', zh: '自動（日變化）' },
  { id: 'calm', en: 'Calm (2 m/s)', zh: '平靜 (2 m/s)' },
  { id: 'moderate', en: 'Moderate (8 m/s)', zh: '中等 (8 m/s)' },
  { id: 'rated', en: 'Rated (12 m/s)', zh: '額定 (12 m/s)' },
  { id: 'strong', en: 'Strong (18 m/s)', zh: '強風 (18 m/s)' },
  { id: 'storm', en: 'Storm (26 m/s)', zh: '暴風 (26 m/s)' },
  { id: 'gusty', en: 'Gusty (10 m/s)', zh: '陣風 (10 m/s)' },
  { id: 'ramp_up', en: 'Ramp up (3→15)', zh: '漸增 (3→15)' },
  { id: 'ramp_down', en: 'Ramp down (15→3)', zh: '漸減 (15→3)' },
];

const GRID_PROFILES = [
  { id: 'auto', en: 'Auto', zh: '自動' },
  { id: 'nominal', en: 'Nominal (50 Hz / 690 V)', zh: '標稱' },
  { id: 'low_freq', en: 'Low frequency', zh: '低頻' },
  { id: 'high_freq', en: 'High frequency', zh: '高頻' },
  { id: 'undervoltage', en: 'Undervoltage', zh: '欠壓' },
  { id: 'overvoltage', en: 'Overvoltage', zh: '過壓' },
  { id: 'weak_grid', en: 'Weak grid', zh: '弱電網' },
  { id: 'recovery', en: 'Recovery ramp', zh: '電網恢復' },
];

interface SettingsPageProps {
  settings: AppSettings;
  /** 儲存；模擬參數與資料源要送後端，可能被擋下（沒有回傳＝存好了）。 */
  onSave: (settings: AppSettings) => Promise<SaveResult> | void;
  /** 開頁時呼叫一次：把機組數換成這座風場現在的台數（瀏覽器存的不一定是）。 */
  onOpen?: () => void;
  lang?: 'en' | 'zh';
  /**
   * 顯不顯示風況 / 電網控制（並輪詢它們的狀態）。風況與電網的設定是模擬器的旋鈕，後端在要求登入時只給
   * 主管與管理員（WMOM-20261210-16）——其他角色不顯示這兩塊、也不每 5 秒去打會回 403 的端點。
   * 預設 true（沒有登入的伺服器照舊）。只是畫面，權限仍由後端擋。
   */
  showLiveTuning?: boolean;
}

interface WindStatus {
  mode?: string;
  profile?: string;
  override_wind_speed?: number;
}
interface GridStatus {
  mode?: string;
  profile?: string;
  override_frequency_hz?: number;
  override_voltage_v?: number;
  // 風場電網的額定值，跟著機型（WMOM-20261202-01）：Z72 是 60 Hz / 3500 V，690 V 的機型是 690 V
  nominal_frequency_hz?: number;
  nominal_voltage_v?: number;
}
interface TurbineSpec {
  rated_power_kw?: number;
  rotor_diameter?: number;
  cut_in_speed?: number;
  rated_speed?: number;
  cut_out_speed?: number;
  gear_ratio?: number;
  max_rotor_rpm?: number;
  nominal_voltage?: number;
  curtailment_kw?: number | null;
}

/**
 * Section — 卡片式區塊。**必須定義在 SettingsPage 之外**（module scope）。
 *
 * 若定義在 render body 內，每次 SettingsPage re-render（改任何設定的本地 state、或每 5 秒
 * 刷新 wind/grid 狀態）都會生出**新的元件 identity** → React 視為不同型別 → 卸載並重建整個
 * 表單 DOM → 捲動位置與輸入焦點被重置回頁頂。這正是使用者回報「改任何設定畫面就跳回 top、
 * 停不在原地」的根因（WMOM-20260720-05）。移到 module scope 後 identity 穩定，就地 reconcile、
 * 不再重建。
 */
const Section: React.FC<{
  title: React.ReactNode;
  tone?: 'accent' | 'amber' | 'info' | 'warn';
  children: React.ReactNode;
}> = ({ title, tone = 'accent', children }) => {
  const { C } = useTheme();
  const tonePalette = {
    accent: C.accent,
    amber: C.amber,
    info: C.info,
    warn: C.warn,
  };
  return (
    <Card style={{ marginBottom: 14, borderLeft: `4px solid ${tonePalette[tone]}` }}>
      <h3 style={{ margin: 0, fontSize: 15, fontWeight: 600, color: C.text, marginBottom: 14 }}>{title}</h3>
      {children}
    </Card>
  );
};

const SettingsPage: React.FC<SettingsPageProps> = ({ settings, onSave, onOpen, lang = 'zh', showLiveTuning = true }) => {
  const { C } = useTheme();
  const u = (en: string, zh: string) => (lang === 'zh' ? zh : en);

  const [formData, setFormData] = useState<AppSettings>(settings);
  const [saveMsg, setSaveMsg] = useState<Notice | null>(null);
  const [saving, setSaving] = useState(false);
  const [apiConnected, setApiConnected] = useState<boolean | null>(null);
  // 目前實際來源種類（WMOM-20260720-06 / DEC-20260720-01）：風況/電網/機組是「即時模擬」的即時
  // 調整，只在 simulation 來源下有作用。view/live/情境下應停用（情境風況於生成時就固定）。
  // undefined＝載入中；null＝查不到（fail-open，不因狀態查詢失敗就把控制藏起來）。
  const [sourceKind, setSourceKind] = useState<SourceMode | null | undefined>(undefined);

  // wind / grid state
  const [windStatus, setWindStatus] = useState<WindStatus | null>(null);
  const [windProfile, setWindProfile] = useState('auto');
  const [customWind, setCustomWind] = useState({ speed: '10', direction: '270', temp: '25', turbulence: '0.1' });
  const [windMsg, setWindMsg] = useState<Notice | null>(null);
  const [gridStatus, setGridStatus] = useState<GridStatus | null>(null);
  const [gridProfile, setGridProfile] = useState('auto');
  // 自訂電網的預設值＝這座風場的額定值。原本寫死 50 Hz / 690 V：在 Z72（60 Hz / 3500 V）的風場直接按「套用」
  // 會讓全場欠壓跳機。額定值變了（換風場、換機型）就重填——使用者之前打的是上一個機型的數字
  const [customGrid, setCustomGrid] = useState({ frequency: '', voltage: '' });
  const [gridMsg, setGridMsg] = useState<Notice | null>(null);

  // turbine spec
  const [, setTurbineSpec] = useState<TurbineSpec | null>(null);
  const [specPresets, setSpecPresets] = useState<Record<string, TurbineSpec>>({});
  const [specMsg, setSpecMsg] = useState<Notice | null>(null);
  const [editSpec, setEditSpec] = useState<Record<string, string>>({});

  // 設定換了（存好、開頁時問到這座風場的台數）就重填表單。等後端的時候又打了字的，留著打的字，只補上沒動過的機組數
  const filledFrom = useRef(settings);
  useEffect(() => {
    const before = filledFrom.current;
    filledFrom.current = settings;
    setFormData(now => {
      if (now === before) return settings;
      if (now.simulation.turbineCount !== before.simulation.turbineCount) return now;
      return { ...now, simulation: { ...now.simulation, turbineCount: settings.simulation.turbineCount } };
    });
  }, [settings]);
  useEffect(() => {
    onOpen?.();
  }, [onOpen]);

  const refreshWindStatus = () => {
    authFetch(`${API_BASE}/api/config/wind`)
      .then(r => {
        setApiConnected(true);
        // 被擋下（403、模擬器沒在跑的 400）時回的是 {detail}，不是狀態：不要當成狀態畫出來
        return r.ok ? r.json() : null;
      })
      .then(setWindStatus)
      .catch(() => setApiConnected(false));
  };
  // 只在額定值改變時執行：輪詢回來同樣的額定值不會蓋掉使用者正在輸入的數字
  useEffect(() => {
    if (gridStatus?.nominal_frequency_hz == null || gridStatus?.nominal_voltage_v == null) return;
    setCustomGrid({
      frequency: String(gridStatus.nominal_frequency_hz),
      voltage: String(gridStatus.nominal_voltage_v),
    });
  }, [gridStatus?.nominal_frequency_hz, gridStatus?.nominal_voltage_v]);
  const refreshGridStatus = () => {
    authFetch(`${API_BASE}/api/config/grid`)
      .then(r => (r.ok ? r.json() : null))
      .then(setGridStatus)
      .catch(() => {});
  };
  // 隨 wind/grid 一起每 5 秒輪詢：gate 是安全網，若使用者開著本頁期間來源被別處切換（如切到
  // live），這裡要能跟上、及時擋掉即時控制，而非停在 mount 當下的過期狀態（review Should-fix）。
  const refreshSourceKind = () => {
    authFetch(`${API_BASE}/api/source/status`)
      .then(r => {
        // 不輪詢風況時，「後端連不連得上」改由這一條回報
        if (!showLiveTuning) setApiConnected(true);
        return r.ok ? r.json() : null;
      })
      .then((data: { kind?: SourceMode | null } | null) => setSourceKind(data ? data.kind ?? null : null))
      .catch(() => {
        if (!showLiveTuning) setApiConnected(false);
        setSourceKind(null);
      });
  };

  useEffect(() => {
    const refresh = () => {
      if (showLiveTuning) {
        refreshWindStatus();
        refreshGridStatus();
      }
      refreshSourceKind();
    };
    refresh();
    const id = setInterval(refresh, 5000);
    return () => clearInterval(id);
  }, [showLiveTuning]);

  useEffect(() => {
    authFetch(`${API_BASE}/api/config/turbine-spec`)
      .then(r => r.json())
      .then((spec: TurbineSpec) => {
        setTurbineSpec(spec);
        setEditSpec({
          rated_power_kw: String(spec.rated_power_kw ?? 5000),
          rotor_diameter: String(spec.rotor_diameter ?? 126),
          cut_in_speed: String(spec.cut_in_speed ?? 3),
          rated_speed: String(spec.rated_speed ?? 12),
          cut_out_speed: String(spec.cut_out_speed ?? 25),
          gear_ratio: String(spec.gear_ratio ?? 100),
          max_rotor_rpm: String(spec.max_rotor_rpm ?? 15),
          nominal_voltage: String(spec.nominal_voltage ?? 690),
          curtailment_kw: spec.curtailment_kw != null ? String(spec.curtailment_kw) : '',
        });
      })
      .catch(() => {});
    authFetch(`${API_BASE}/api/config/turbine-spec/presets`)
      .then(r => r.json())
      .then(setSpecPresets)
      .catch(() => {});
  }, []);

  // ─── handlers (API 不動) ─────────────────────────────────

  const applied = (text: string): Notice => ({ text, error: false });
  // 後端回了（含擋下輸入的 400 / 422）＝連得上：顯示它擋下的原因
  const notApplied = async (res: Response): Promise<Notice> => ({
    text: u('Not applied: ', '沒有套用：') + (await responseErrorText(res)),
    error: true,
  });
  const unreachable = (): Notice => ({
    text: u(`Failed (${BACKEND} not responding)`, `無法連線 (${BACKEND})`),
    error: true,
  });

  const handleSetProfile = async (profile: string) => {
    setWindProfile(profile);
    try {
      const res = await authFetch(`${API_BASE}/api/config/wind`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ profile }),
      });
      setWindMsg(res.ok ? applied(u(`Switched to: ${profile}`, `已切換: ${profile}`)) : await notApplied(res));
      setApiConnected(true);
    } catch {
      setWindMsg(unreachable());
      setApiConnected(false);
    }
    refreshWindStatus();
    setTimeout(() => setWindMsg(null), 5000);
  };

  const handleSetCustomWind = async () => {
    try {
      const res = await authFetch(`${API_BASE}/api/config/wind`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          windSpeed: parseFloat(customWind.speed) || null,
          windDirection: parseFloat(customWind.direction) || null,
          ambientTemp: parseFloat(customWind.temp) || null,
          turbulence: parseFloat(customWind.turbulence) || null,
        }),
      });
      setWindMsg(res.ok ? applied(u('Custom wind applied', '已套用自訂風況')) : await notApplied(res));
      setApiConnected(true);
    } catch {
      setWindMsg(unreachable());
      setApiConnected(false);
    }
    refreshWindStatus();
    setTimeout(() => setWindMsg(null), 5000);
  };

  const handleSetGridProfile = async (profile: string) => {
    setGridProfile(profile);
    try {
      const res = await authFetch(`${API_BASE}/api/config/grid`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ profile }),
      });
      setGridMsg(res.ok ? applied(u(`Grid: ${profile}`, `電網: ${profile}`)) : await notApplied(res));
    } catch {
      setGridMsg(unreachable());
    }
    refreshGridStatus();
    setTimeout(() => setGridMsg(null), 3000);
  };

  const handleSetCustomGrid = async () => {
    try {
      const res = await authFetch(`${API_BASE}/api/config/grid`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          frequencyHz: parseFloat(customGrid.frequency) || null,
          voltageV: parseFloat(customGrid.voltage) || null,
        }),
      });
      // 頻率要在額定值 ±20 %、電壓 0 到額定值的 2 倍，範圍外後端回 422
      setGridMsg(res.ok ? applied(u('Custom grid applied', '已套用自訂電網')) : await notApplied(res));
    } catch {
      setGridMsg(unreachable());
    }
    refreshGridStatus();
    setTimeout(() => setGridMsg(null), 3000);
  };

  const handleSetPreset = async (preset: string) => {
    try {
      const res = await authFetch(`${API_BASE}/api/config/turbine-spec`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ preset }),
      });
      if (res.ok) {
        const data = await res.json();
        setTurbineSpec(data.spec);
        setEditSpec({
          rated_power_kw: String(data.spec.rated_power_kw),
          rotor_diameter: String(data.spec.rotor_diameter),
          cut_in_speed: String(data.spec.cut_in_speed),
          rated_speed: String(data.spec.rated_speed),
          cut_out_speed: String(data.spec.cut_out_speed),
          gear_ratio: String(data.spec.gear_ratio),
          max_rotor_rpm: String(data.spec.max_rotor_rpm),
          nominal_voltage: String(data.spec.nominal_voltage),
          curtailment_kw: data.spec.curtailment_kw != null ? String(data.spec.curtailment_kw) : '',
        });
        setSpecMsg(applied(u(`Applied: ${preset}`, `已套用: ${preset}`)));
      } else {
        setSpecMsg(await notApplied(res));
      }
    } catch {
      setSpecMsg(unreachable());
    }
    setTimeout(() => setSpecMsg(null), 3000);
  };

  const handleApplySpec = async () => {
    const payload: Record<string, number | null> = {};
    for (const [k, v] of Object.entries(editSpec)) {
      const s = String(v ?? '');
      payload[k] = s === '' ? null : parseFloat(s);
    }
    try {
      const res = await authFetch(`${API_BASE}/api/config/turbine-spec`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (res.ok) {
        const data = await res.json();
        setTurbineSpec(data.spec);
        setSpecMsg(applied(u('Turbine spec updated', '已更新風機規格')));
      } else {
        // 範圍外（例：額定功率 ≤ 0）或風速順序不對（切入 < 額定 < 切出），後端回 400、規格不改
        setSpecMsg(await notApplied(res));
      }
    } catch {
      setSpecMsg(unreachable());
    }
    setTimeout(() => setSpecMsg(null), 3000);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    // 防守（review Must-fix）：gate 只藏 UI，不擋「編輯到一半、來源在背景被別處切走（5 秒輪詢抓到
    // → liveTuningBlocked 翻真 → Section 隱藏）後，formData 仍留著剛才的 stale 編輯值」被儲存夾帶
    // 送出。若目前 blocked，送出時把模擬參數還原成 settings（＝未變動），避免 useSettings 偵測到
    // simChanged → POST /api/config/simulation → 後端 switch_mode 悄悄把來源切回 simulation（live
    // 時斷現場 SCADA）。註：只在送出當下還原，formData 本身保留使用者編輯值，來源切回即時模擬時
    // 編輯不遺失。
    const payload = liveTuningBlocked ? { ...formData, simulation: settings.simulation } : formData;
    setSaveMsg(null);
    setSaving(true); // 等後端回來之前不能再按：改機組數會重建模擬器，重送就重建兩次
    const result = await onSave(payload);
    setSaving(false);
    if (result && !result.ok) {
      // 留著不自動消失：以前不管後端有沒有套用都顯示「已儲存」
      setSaveMsg({ text: u('Not applied: ', '沒有套用：') + (result.reason ?? unreachable().text), error: true });
      return;
    }
    const saved = applied(u('Saved!', '已儲存'));
    setSaveMsg(saved);
    setTimeout(() => setSaveMsg((now) => (now === saved ? null : now)), 2000);
  };

  const isSim = formData.dataSource === DataSourceType.SIMULATION;
  // 只在「明確知道」目前來源是 view / live 時才擋（fail-open：載入中/查不到就照常顯示，
  // 不因狀態查詢失敗而把即時模擬使用者的控制藏掉）。
  // scenario（產生情境）也擋：情境風況於生成時（情境頁）設定，設定頁的即時調整在此無意義；且
  // 與 view/live 同理——在此改 sim 參數並儲存會觸發後端 switch_mode 把來源切回即時模擬（DEC-20260720-01）。
  const liveTuningBlocked =
    sourceKind === 'view' || sourceKind === 'live' || sourceKind === 'scenario';
  const sourceKindLabel = (kind: SourceMode | null | undefined): string => {
    if (kind === 'view') return u('a past scenario (view mode)', '調閱過去情境');
    if (kind === 'live') return u('the live data connection', '實際資料對接');
    if (kind === 'scenario') return u('scenario generation', '產生情境');
    // 防禦性 fallback：唯一呼叫點在 liveTuningBlocked（kind 必為 view/live/scenario），不會走到這裡。
    return u('the current source', '目前來源');
  };

  return (
    <form onSubmit={handleSubmit}>
      <PageHeader
        title={u('Settings', '系統設定')}
        sub={u(
          'Data source · simulation · wind / grid override · turbine spec',
          '資料源・模擬參數・風況/電網覆寫・風機規格',
        )}
        actions={
          <>
            {saveMsg && !saveMsg.error && <StatusPill tone="ok">{saveMsg.text}</StatusPill>}
            <Btn type="submit" variant="primary" loading={saving} ariaLabel={u('Save settings', '儲存設定')}>
              {u('Save settings', '儲存設定')}
            </Btn>
          </>
        }
      />

      {/* 沒有套用的原因：一整句話，放不進標題列的標籤 */}
      {saveMsg?.error && (
        <Card tone="warn" style={{ marginBottom: 14 }}>
          <div role="alert" style={{ fontWeight: 600, color: C.warn }}>
            {saveMsg.text}
          </div>
        </Card>
      )}

      {/* Backend warning */}
      {apiConnected === false && (
        <Card tone="warn" style={{ marginBottom: 14 }}>
          <div style={{ fontWeight: 600, color: C.warn }}>
            {u('Cannot connect to backend API', '無法連線到後端 API')}
          </div>
          <div style={{ fontSize: 12, color: C.sub, marginTop: 4 }}>
            {u(`Trying: ${BACKEND}`, `目前嘗試連線: ${BACKEND}`)}
          </div>
        </Card>
      )}

      {/* Data source */}
      <Section title={u('Data source', '資料源')}>
        <Field label={u('Data source', '資料源')}>
          <Select
            value={formData.dataSource}
            onChange={v => setFormData(prev => ({ ...prev, dataSource: v as DataSourceType }))}
            options={[
              { value: DataSourceType.MOCK, label: u('Mock (frontend only)', 'Mock（純前端）') },
              { value: DataSourceType.SIMULATION, label: u('Physics simulation', '物理模擬') },
              { value: DataSourceType.OPC_DA, label: u('OPC DA Server', 'OPC DA 伺服器') },
              { value: DataSourceType.MODBUS_TCP, label: u('Modbus TCP Gateway', 'Modbus TCP 閘道') },
            ]}
            ariaLabel={u('Data source', '資料源')}
            fullWidth
          />
        </Field>
        <p style={{ fontSize: 12, color: C.sub, marginTop: 8, marginBottom: 0 }}>
          {u(
            'Mock: random data; Simulation: physics model via backend; OPC DA / Modbus: real wind farm.',
            'Mock 為前端隨機資料；Simulation 走後端物理模型；OPC DA / Modbus 連線真實風場。',
          )}
        </p>
      </Section>

      {/* Simulation — 亦 gate：view/live 下按「儲存設定」若 sim 參數有變，useSettings 會
          POST /api/config/simulation → 後端 set_simulation 落到 switch_mode，把來源**悄悄切回
          simulation**（live 時等於斷現場 SCADA）。故一併藏起、不讓改（review Must-fix）。 */}
      {isSim && !liveTuningBlocked && (
        <Section title={u('Simulation', '模擬參數')} tone="accent">
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
              gap: 12,
            }}
          >
            <Field label={u('Turbine count', '風機數')}>
              <Input
                type="number"
                value={formData.simulation.turbineCount}
                onChange={v =>
                  setFormData(p => ({ ...p, simulation: { ...p.simulation, turbineCount: Number(v) || 0 } }))
                }
                min={1}
                max={100}
                fullWidth
              />
            </Field>
            <Field label={u('Base wind speed (m/s)', '基準風速 (m/s)')}>
              <Input
                type="number"
                step="0.5"
                value={formData.simulation.baseWindSpeed}
                onChange={v =>
                  setFormData(p => ({ ...p, simulation: { ...p.simulation, baseWindSpeed: Number(v) || 0 } }))
                }
                min={0}
                max={30}
                fullWidth
              />
            </Field>
            <Field label={u('Turbulence intensity', '湍流強度')}>
              <Input
                type="number"
                step="0.01"
                value={formData.simulation.turbulenceIntensity}
                onChange={v =>
                  setFormData(p => ({
                    ...p,
                    simulation: { ...p.simulation, turbulenceIntensity: Number(v) || 0 },
                  }))
                }
                min={0}
                max={0.5}
                fullWidth
              />
            </Field>
          </div>
        </Section>
      )}

      {/* OPC DA */}
      {formData.dataSource === DataSourceType.OPC_DA && (
        <Section title={u('OPC DA Server', 'OPC DA 伺服器')} tone="accent">
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 12 }}>
            <Field label={u('Server name / IP', '伺服器名稱 / IP')}>
              <Input
                value={formData.opcDa.server}
                onChange={v => setFormData(p => ({ ...p, opcDa: { ...p.opcDa, server: v } }))}
                placeholder="localhost"
                fullWidth
              />
            </Field>
            <Field label="ProgID">
              <Input
                value={formData.opcDa.progId}
                onChange={v => setFormData(p => ({ ...p, opcDa: { ...p.opcDa, progId: v } }))}
                placeholder="BACHMANN.OPCEnterpriseServer.2"
                fullWidth
                monospace
              />
            </Field>
          </div>
        </Section>
      )}

      {/* Modbus */}
      {formData.dataSource === DataSourceType.MODBUS_TCP && (
        <Section title={u('Modbus TCP Gateway', 'Modbus TCP 閘道')} tone="accent">
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 12 }}>
            <Field label="IP">
              <Input
                value={formData.modbusTcp.ip}
                onChange={v => setFormData(p => ({ ...p, modbusTcp: { ...p.modbusTcp, ip: v } }))}
                placeholder="10.128.1.12"
                fullWidth
                monospace
              />
            </Field>
            <Field label={u('Port', '埠號')}>
              <Input
                type="number"
                value={formData.modbusTcp.port}
                onChange={v => setFormData(p => ({ ...p, modbusTcp: { ...p.modbusTcp, port: Number(v) || 0 } }))}
                fullWidth
              />
            </Field>
            <Field label="Slave ID">
              <Input
                type="number"
                value={formData.modbusTcp.slaveId}
                onChange={v => setFormData(p => ({ ...p, modbusTcp: { ...p.modbusTcp, slaveId: Number(v) || 0 } }))}
                fullWidth
              />
            </Field>
          </div>
        </Section>
      )}

      {/* view/live 下：模擬參數 / 風況 / 電網 / 機組皆以說明取代互動控制（DEC-20260720-01 + review
          Must-fix）——不只是「無作用」，改了按儲存還會把來源切回 simulation（live 時斷現場連線）。 */}
      {isSim && liveTuningBlocked && (
        <Section title={u('Simulation settings unavailable here', '模擬設定目前不可調整')} tone="info">
          <div style={{ fontSize: 13, color: C.sub, lineHeight: 1.6 }}>
            {u(
              `You're currently on: ${sourceKindLabel(sourceKind)}. Simulation settings (parameters / wind / grid / turbine spec) apply only while the live simulation source is running — and saving a change here would switch the source back to simulation${sourceKind === 'live' ? ', disconnecting the live SCADA feed' : ''}. A scenario's wind is fixed at generation time.`,
              `目前來源：${sourceKindLabel(sourceKind)}。模擬設定（模擬參數 / 風況 / 電網 / 機組規格）只在「即時模擬」來源執行時有意義——在這裡改動並儲存會把來源切回「即時模擬」${sourceKind === 'live' ? '（實際對接時等於中斷現場 SCADA 連線）' : ''}。情境的風況於生成時就已固定。`,
            )}
          </div>
        </Section>
      )}

      {/* Turbine spec */}
      {isSim && !liveTuningBlocked && (
        <Section title={u('Turbine specification', '風機規格')} tone="info">
          <div style={{ marginBottom: 12 }}>
            <div style={{ fontSize: 11, color: C.sub, marginBottom: 6 }}>
              {u('Presets', '預設機型')}
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {Object.entries(specPresets).map(([name, spec]) => (
                <button
                  key={name}
                  type="button"
                  onClick={() => handleSetPreset(name)}
                  style={{
                    padding: '4px 10px',
                    fontSize: 12,
                    borderRadius: 6,
                    border: `1px solid ${C.border}`,
                    background: C.panelMuted,
                    color: C.sub,
                    cursor: 'pointer',
                    fontFamily: 'inherit',
                  }}
                >
                  {name} ({(spec as TurbineSpec).rated_power_kw}kW)
                </button>
              ))}
            </div>
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))',
              gap: 10,
              marginBottom: 12,
            }}
          >
            {[
              { key: 'rated_power_kw', en: 'Rated kW', zh: '額定功率 kW' },
              { key: 'rotor_diameter', en: 'Rotor diameter m', zh: '葉輪直徑 m' },
              { key: 'cut_in_speed', en: 'Cut-in m/s', zh: '切入風速 m/s' },
              { key: 'rated_speed', en: 'Rated m/s', zh: '額定風速 m/s' },
              { key: 'cut_out_speed', en: 'Cut-out m/s', zh: '切出風速 m/s' },
              { key: 'gear_ratio', en: 'Gear ratio', zh: '齒輪比' },
              { key: 'max_rotor_rpm', en: 'Max RPM', zh: '最大轉速' },
              { key: 'nominal_voltage', en: 'Nominal V', zh: '額定電壓' },
            ].map(f => (
              <Field key={f.key} label={u(f.en, f.zh)}>
                <Input
                  type="number"
                  step="any"
                  value={editSpec[f.key] ?? ''}
                  onChange={v => setEditSpec(p => ({ ...p, [f.key]: v }))}
                  fullWidth
                  monospace
                />
              </Field>
            ))}
          </div>

          <Card tone="warn" padding={14}>
            <Field
              label={u('Power curtailment (kW)', '功率限載 kW')}
              hint={u(
                'Empty = no curtailment. Pitch increases automatically to limit power.',
                '留空 = 不限載；限載時 pitch 自動加大限制功率。',
              )}
            >
              <Input
                type="number"
                step="100"
                value={editSpec.curtailment_kw ?? ''}
                onChange={v => setEditSpec(p => ({ ...p, curtailment_kw: v }))}
                placeholder={u('Empty = no curtailment', '留空 = 不限載')}
                width={200}
                monospace
              />
            </Field>
          </Card>

          <div style={{ marginTop: 12, display: 'flex', alignItems: 'center', gap: 10 }}>
            <Btn type="button" variant="primary" onClick={handleApplySpec} ariaLabel={u('Apply spec', '套用規格')}>
              {u('Apply turbine spec', '套用風機規格')}
            </Btn>
            {specMsg && <StatusPill tone={specMsg.error ? 'danger' : 'accent'}>{specMsg.text}</StatusPill>}
          </div>
        </Section>
      )}

      {/* Wind control */}
      {isSim && !liveTuningBlocked && showLiveTuning && (
        <Section title={u('Wind condition control', '風況控制')} tone="info">
          {windStatus && (
            <div style={{ fontSize: 12, color: C.sub, marginBottom: 10 }}>
              {u('Mode', '模式')}: <span style={{ color: C.text, fontWeight: 600 }}>{windStatus.mode}</span>
              {windStatus.profile && <span> ({windStatus.profile})</span>}
              {windStatus.override_wind_speed != null && (
                <span style={{ marginLeft: 10 }}>
                  {u('Wind', '風速')}:{' '}
                  <span style={{ color: C.accent, fontFamily: 'JetBrains Mono, monospace' }}>
                    {windStatus.override_wind_speed} m/s
                  </span>
                </span>
              )}
            </div>
          )}

          <div style={{ marginBottom: 12 }}>
            <div style={{ fontSize: 11, color: C.sub, marginBottom: 6 }}>
              {u('Quick profiles', '快速情境')}
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {WIND_PROFILES.map(p => {
                const active = windProfile === p.id || windStatus?.profile === p.id;
                return (
                  <button
                    key={p.id}
                    type="button"
                    onClick={() => handleSetProfile(p.id)}
                    aria-pressed={active}
                    style={{
                      padding: '4px 10px',
                      fontSize: 12,
                      borderRadius: 6,
                      border: `1px solid ${active ? C.info : C.border}`,
                      background: active ? C.infoSoft : C.panelMuted,
                      color: active ? C.info : C.sub,
                      cursor: 'pointer',
                      fontFamily: 'inherit',
                      fontWeight: active ? 600 : 500,
                    }}
                  >
                    {u(p.en, p.zh)}
                  </button>
                );
              })}
            </div>
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))',
              gap: 10,
              marginBottom: 10,
            }}
          >
            <Field label={u('Wind (m/s)', '風速 (m/s)')}>
              <Input
                type="number"
                step="0.5"
                value={customWind.speed}
                onChange={v => setCustomWind(p => ({ ...p, speed: v }))}
                fullWidth
                monospace
              />
            </Field>
            <Field label={u('Direction (°)', '風向 (°)')}>
              <Input
                type="number"
                step="5"
                value={customWind.direction}
                onChange={v => setCustomWind(p => ({ ...p, direction: v }))}
                fullWidth
                monospace
              />
            </Field>
            <Field label={u('Temp (°C)', '溫度 (°C)')}>
              <Input
                type="number"
                step="1"
                value={customWind.temp}
                onChange={v => setCustomWind(p => ({ ...p, temp: v }))}
                fullWidth
                monospace
              />
            </Field>
            <Field label={u('Turbulence', '湍流')}>
              <Input
                type="number"
                step="0.05"
                value={customWind.turbulence}
                onChange={v => setCustomWind(p => ({ ...p, turbulence: v }))}
                fullWidth
                monospace
              />
            </Field>
          </div>
          <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
            <Btn type="button" onClick={handleSetCustomWind} variant="primary">
              {u('Apply custom wind', '套用自訂風況')}
            </Btn>
            {windMsg && <StatusPill tone={windMsg.error ? 'danger' : 'info'}>{windMsg.text}</StatusPill>}
          </div>
        </Section>
      )}

      {/* Grid control */}
      {isSim && !liveTuningBlocked && showLiveTuning && (
        <Section title={u('Grid control', '電網控制')} tone="amber">
          {gridStatus && (
            <div style={{ fontSize: 12, color: C.sub, marginBottom: 10 }}>
              {u('Mode', '模式')}:{' '}
              <span style={{ color: C.text, fontWeight: 600 }}>{gridStatus.mode}</span>
              {gridStatus.profile && <span> ({gridStatus.profile})</span>}
              {gridStatus.nominal_frequency_hz != null && gridStatus.nominal_voltage_v != null && (
                <span style={{ marginLeft: 10 }}>
                  {u('Nominal', '額定')}:{' '}
                  <span style={{ fontFamily: 'JetBrains Mono, monospace' }}>
                    {gridStatus.nominal_frequency_hz} Hz / {gridStatus.nominal_voltage_v} V
                  </span>
                </span>
              )}
              {gridStatus.override_frequency_hz != null && (
                <span style={{ marginLeft: 10 }}>
                  {u('Freq', '頻率')}:{' '}
                  <span style={{ color: C.amber, fontFamily: 'JetBrains Mono, monospace' }}>
                    {gridStatus.override_frequency_hz} Hz
                  </span>
                </span>
              )}
              {gridStatus.override_voltage_v != null && (
                <span style={{ marginLeft: 10 }}>
                  {u('Voltage', '電壓')}:{' '}
                  <span style={{ color: C.amber, fontFamily: 'JetBrains Mono, monospace' }}>
                    {gridStatus.override_voltage_v} V
                  </span>
                </span>
              )}
            </div>
          )}

          <div style={{ marginBottom: 12 }}>
            <div style={{ fontSize: 11, color: C.sub, marginBottom: 6 }}>
              {u('Grid profiles', '電網情境')}
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {GRID_PROFILES.map(p => {
                const active = gridProfile === p.id || gridStatus?.profile === p.id;
                return (
                  <button
                    key={p.id}
                    type="button"
                    onClick={() => handleSetGridProfile(p.id)}
                    aria-pressed={active}
                    style={{
                      padding: '4px 10px',
                      fontSize: 12,
                      borderRadius: 6,
                      border: `1px solid ${active ? C.amber : C.border}`,
                      background: active ? C.amberSoft : C.panelMuted,
                      color: active ? C.amber : C.sub,
                      cursor: 'pointer',
                      fontFamily: 'inherit',
                      fontWeight: active ? 600 : 500,
                    }}
                  >
                    {u(p.en, p.zh)}
                  </button>
                );
              })}
            </div>
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))',
              gap: 10,
              marginBottom: 10,
            }}
          >
            <Field label={u('Frequency (Hz)', '頻率 (Hz)')}>
              <Input
                type="number"
                step="0.05"
                value={customGrid.frequency}
                onChange={v => setCustomGrid(p => ({ ...p, frequency: v }))}
                fullWidth
                monospace
              />
            </Field>
            <Field label={u('Voltage (V)', '電壓 (V)')}>
              <Input
                type="number"
                step="1"
                value={customGrid.voltage}
                onChange={v => setCustomGrid(p => ({ ...p, voltage: v }))}
                fullWidth
                monospace
              />
            </Field>
          </div>
          <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
            <Btn type="button" onClick={handleSetCustomGrid} variant="primary">
              {u('Apply custom grid', '套用自訂電網')}
            </Btn>
            {gridMsg && <StatusPill tone={gridMsg.error ? 'danger' : 'amber'}>{gridMsg.text}</StatusPill>}
          </div>
        </Section>
      )}

      {/* API endpoints info */}
      <Section title={u('API endpoints', 'API 端點')} tone="accent">
        <div
          style={{
            fontSize: 12,
            color: C.sub,
            fontFamily: 'JetBrains Mono, monospace',
            display: 'flex',
            flexDirection: 'column',
            gap: 4,
          }}
        >
          <div>GET /api/turbines — All turbines</div>
          <div>GET /api/turbines/farm-status — Farm KPIs</div>
          <div>GET /api/turbines/WT001/history — Historical data</div>
          <div>GET /api/export/snapshot — Current state</div>
          <div>GET /api/export/history?turbine_id=WT001&format=csv</div>
          <div>WS /ws/realtime — Real-time stream</div>
        </div>
      </Section>
    </form>
  );
};

export default SettingsPage;
