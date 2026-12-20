/**
 * TurbineDetail — A · Calm Operator 改版。
 *
 * 版面：
 *   - 麵包屑「← 風場總覽 / WTxx」
 *   - PageHeader：機名 + Production label + actions（Curtail / Stop / Inspect）
 *   - 警告 Banner（if FAULT）
 *   - 4 大數字（Power / Wind / RPM / GenTemp）
 *   - Grid 2/3 + 1/3：
 *       Left：**主圖＝發電量 vs 風速 隨時間**（TrendChartPanel，#5 拉到最上）、子系統健康 8 格、
 *             子系統 detail tabs、四通道即時趨勢（降級到最下方）
 *       Right：操作控制 / 即時告警 / 最近事件 / AI 故障診斷
 *
 * **保留功能**：start/stop/emergency/reset/service/curtail 全部 6 個指令；AI 故障診斷；8 子系統 detail。
 * **保留 API**：`/api/control/*`、`/api/turbines/:id/trend`、`analyzeTurbineFault` 全不動。
 */

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  type TurbineData,
  TurbineStatus,
  type WorkOrder,
  type FaultInfo,
} from '../types';
import { analyzeTurbineFault } from '../services/geminiService';
import { authFetch } from '../services/authClient';
import {
  Card,
  Btn,
  PageHeader,
  StatusPill,
  type PillTone,
  Stat,
  HealthBar,
  MiniSparkline,
  Field,
  Input,
  turbineStatusTone,
  ScenarioMountBanner,
} from './ui';
import { useTheme } from '../theme/ThemeProvider';
import TrendChartPanel from './TrendChartPanel';
import { useScenarioMount } from '../contexts/ScenarioMountContext';
import { useHasGearbox } from '../hooks/useHasGearbox';

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? 'http://localhost:8100';

const TUR_STATE_LABELS: Record<number, { en: string; zh: string }> = {
  1: { en: 'Shutdown', zh: '自動停機' },
  2: { en: 'Standby', zh: '待機中' },
  3: { en: 'Wait Restart', zh: '等待重啟' },
  4: { en: 'Pre-Production', zh: '發電準備' },
  5: { en: 'Start Production', zh: '啟動發電' },
  6: { en: 'Production', zh: '正常發電' },
  7: { en: 'Emergency Stop', zh: '緊急停機' },
  8: { en: 'Restart', zh: '重新啟動' },
  9: { en: 'Normal Stop', zh: '正常停機' },
};

const fmt = (v: number | undefined | null, digits = 1): string =>
  v != null && Number.isFinite(v) ? v.toFixed(digits) : '—';

/** 疲勞 0-4 級警報對應 StatusPill tone + 中英標籤（WMOM-20260505-25-a，對齊
 * `fatigue_model.py::_damage_to_alarm` / `data_broker.py` 的 alarm_names）。 */
const FATIGUE_ALARM_LEVELS: { en: string; zh: string; tone: Extract<PillTone, 'ok' | 'info' | 'warn' | 'amber' | 'danger'> }[] = [
  { en: 'Normal', zh: '正常', tone: 'ok' },
  { en: 'Notice', zh: '注意', tone: 'info' },
  { en: 'Warning', zh: '警告', tone: 'warn' },
  { en: 'Danger', zh: '危險', tone: 'amber' },
  { en: 'Shutdown', zh: '停機', tone: 'danger' },
];

/** `scadaTags` 是 `Record<string, number>`，無法在型別層保證整數/範圍——非整數
 * 或超出 0-4 的值需 clamp + round 後才能安全當陣列索引，否則會取到 `undefined`
 * 而讓整個 fatigue tab render 拋錯（code review must-fix，WMOM-20260505-25-a）。 */
const fatigueAlarmInfo = (level: number | undefined) => {
  const lvl = level != null && Number.isFinite(level)
    ? Math.min(4, Math.max(0, Math.round(level)))
    : 0;
  return FATIGUE_ALARM_LEVELS[lvl];
};

/** 振動 0-2 級警報（WMOM-20260505-25-b，對齊 `vibration_spectral.py`
 * `VibrationAlarms`：0=normal / 1=warning / 2=alarm）。同樣 clamp + round，
 * 避免 `scadaTags` 的非整數/越界值取到 `undefined` 讓 tab render 拋錯。 */
const VIB_ALARM_LEVELS: { en: string; zh: string; tone: Extract<PillTone, 'ok' | 'warn' | 'danger'> }[] = [
  { en: 'Normal', zh: '正常', tone: 'ok' },
  { en: 'Warning', zh: '警告', tone: 'warn' },
  { en: 'Alarm', zh: '警報', tone: 'danger' },
];

/** 缺值（離線 / 舊後端 / 部分 payload）回 muted「無資料」——「沒資料」不等於「健康」。 */
const VIB_NO_DATA = { en: 'No data', zh: '無資料', tone: 'muted' as const };

const vibAlarmInfo = (level: number | undefined) => {
  if (level == null || !Number.isFinite(level)) return VIB_NO_DATA;
  return VIB_ALARM_LEVELS[Math.min(2, Math.max(0, Math.round(level)))];
};

/** 5 個頻帶（1P/3P/gear/HF/Bb）對應的 SCADA tag 與中英標籤。 */
const VIB_BANDS: { key: string; en: string; zh: string; x: string; y: string; alarm: string }[] = [
  { key: '1p', en: '1P (rotor)', zh: '1P（轉子）', x: 'WVIB_Band1pX', y: 'WVIB_Band1pY', alarm: 'WVIB_Alarm1p' },
  { key: '3p', en: '3P (blade pass)', zh: '3P（葉片通過）', x: 'WVIB_Band3pX', y: 'WVIB_Band3pY', alarm: 'WVIB_Alarm3p' },
  { key: 'gear', en: 'Gear mesh', zh: '齒輪嚙合', x: 'WVIB_BandGearX', y: 'WVIB_BandGearY', alarm: 'WVIB_AlarmGear' },
  { key: 'hf', en: 'High freq', zh: '高頻', x: 'WVIB_BandHfX', y: 'WVIB_BandHfY', alarm: 'WVIB_AlarmHf' },
  { key: 'bb', en: 'Broadband', zh: '寬頻', x: 'WVIB_BandBbX', y: 'WVIB_BandBbY', alarm: 'WVIB_AlarmBb' },
];

/** RUL（剩餘壽命，小時）換算為「年/月/日」可讀字串。-1 或無值代表尚無足夠
 * 發電時數估算損傷速率（`fatigue_model.py` 的 sentinel）。已知顯示粒度限制：
 * 未滿 24 小時會顯示「0天」而非小時數（見 code review 討論，此欄位本就是
 * 「還有多久需要處置」的粗粒度倒數，非精確剩餘小時的即時儀表）。 */
const formatRul = (hours: number | undefined, tr: (en: string, zh: string) => string): string => {
  if (hours == null || !Number.isFinite(hours) || hours < 0) return '—';
  const totalDays = Math.floor(hours / 24);
  const years = Math.floor(totalDays / 365);
  const months = Math.floor((totalDays % 365) / 30);
  const days = (totalDays % 365) % 30;
  if (years > 0) return `${years}${tr('y', '年')} ${months}${tr('mo', '月')}`;
  if (months > 0) return `${months}${tr('mo', '月')} ${days}${tr('d', '天')}`;
  return `${days}${tr('d', '天')}`;
};

/**
 * 判斷「為何不發電」的原因（WMOM-20260718-04，#3 狀態可見性）。
 *
 * 使用者反映：機組沒發電時看不出原因（cut-out / 故障跳機 / 停機都長一樣）。此函式在
 * 幾乎不發電（<0.05 MW ≈ 50 kW）時回傳一個可讀原因，正常發電或資料未就緒回 `null`。
 *
 * 優先序（code review 後）：故障 > 緊急停機(7) > 正常停機(9) > 待機(2) > 切出風速 >
 * 低於切入 > 自動停機(1) > 等待重啟(3) > 離線 > 待命。**人為決定的停機（7/9/2）排在風速
 * 之前**——它們不是風況造成的，若恰逢高風而誤標「切出風速」比不解釋更糟；風速只解釋
 * turState 1(自動停機)/3(等待重啟) 這類與風況有因果的狀態。turState 文案複用
 * `TUR_STATE_LABELS` 保留細緻度。
 *
 * @param t 需含 powerOutput(MW) / windSpeed(m/s) / status / turState。
 * @returns 原因（en/zh + tone；OFFLINE 用 muted 與 turbineStatusTone 一致）或 null。
 */
export function noPowerReason(
  t: Pick<TurbineData, 'powerOutput' | 'windSpeed' | 'status' | 'turState'>,
): { en: string; zh: string; tone: 'warn' | 'amber' | 'muted' } | null {
  // 資料未就緒（NaN/未定義）不臆測原因，比照 fmt() 的有限值防禦。
  if (!Number.isFinite(t.powerOutput)) return null;
  if (t.powerOutput > 0.05) return null; // 有在發電（>50 kW）→ 不需解釋

  // turState 對應的細緻文案（複用 TUR_STATE_LABELS，避免另造一組更粗的分類）。
  const stateReason = (
    ts: number,
    tone: 'warn' | 'amber',
  ): { en: string; zh: string; tone: 'warn' | 'amber' } => {
    const l = TUR_STATE_LABELS[ts];
    return { en: l?.en ?? `State ${ts}`, zh: l?.zh ?? `狀態 ${ts}`, tone };
  };

  const hiWind = Number.isFinite(t.windSpeed) && t.windSpeed > 25;
  const loWind = Number.isFinite(t.windSpeed) && t.windSpeed < 3;

  if (t.status === TurbineStatus.FAULT)
    return { en: 'Fault trip — protective shutdown', zh: '故障跳機 — 保護停機中', tone: 'warn' };
  if (t.turState === 7) return stateReason(7, 'warn'); // 緊急停機
  if (t.turState === 9) return stateReason(9, 'amber'); // 正常停機（操作員主動）
  if (t.turState === 2) return stateReason(2, 'amber'); // 待機中
  if (hiWind)
    return { en: 'Cut-out wind (>25 m/s) — high-wind protection', zh: '切出風速（>25 m/s）— 高風保護停機', tone: 'amber' };
  if (loWind)
    return { en: 'Wind below cut-in (~3 m/s) — waiting for wind', zh: '風速低於切入（~3 m/s）— 待風中', tone: 'amber' };
  // 起動被風太小打斷、在發電準備 / 啟動發電等風（後端的 waiting_for_wind 把 status 給 IDLE，WMOM-20261207-03）：
  // 風速剛過切入、轉子還轉不到併網轉速時也是這樣（手冊 p.62：葉片留在起動位置，等風大到可以起動）
  if (t.status === TurbineStatus.IDLE && (t.turState === 4 || t.turState === 5))
    return {
      en: 'Waiting for wind — blades at start-up position, connects when the rotor is fast enough',
      zh: '等風中 — 葉片在起動位置，轉速夠了就併網',
      tone: 'amber',
    };
  if (t.turState === 1) return stateReason(1, 'amber'); // 自動停機
  if (t.turState === 3) return stateReason(3, 'amber'); // 等待重啟
  if (t.status === TurbineStatus.OFFLINE)
    return { en: 'Offline', zh: '離線', tone: 'muted' };
  if (t.status === TurbineStatus.IDLE)
    return { en: 'Idle', zh: '待機', tone: 'amber' };
  return { en: 'Not producing', zh: '目前未發電', tone: 'amber' };
}

interface TurbineDetailProps {
  turbine: TurbineData;
  onBack: () => void;
  onDispatch: (turbine: TurbineData, faultAnalysis: string) => void;
  activeWorkOrder?: WorkOrder;
  lang?: 'en' | 'zh';
  /**
   * PageHeader『安排檢查』鈕（`WMOM-20260507-02` sub-task d，WMOM-20260925-05）——
   * 導覽到 `/admin/workflow` 定檢計畫頁籤並預先過濾此風機。帶入的 turbineId 用
   * `turbine.name`（workflow module 的 turbine_id 慣例，與 `CreateWorkOrderWizard`
   * 一致，非 `WT{padded id}` 這個 monitoring/control API 專用格式）。未提供則按鈕
   * 不渲染 onClick（fallback no-op，避免舊呼叫端漏傳時整頁炸開）。
   */
  onNavigateInspection?: (turbineId: string) => void;
  /**
   * 顯不顯示模擬器的內部量（累積損傷、剩餘壽命、疲勞警報；WMOM-20261210-16）——登入的角色看不到答案時
   * App 傳 false（`canSeeAnswers`）。預設顯示。
   */
  showInternals?: boolean;
}

// ─── Operator Control Panel（保留所有指令）─────────────────────

interface ControlStatus {
  service_mode?: boolean;
  operator_stop?: boolean;
  curtailment_kw?: number | null;
  stop_mode?: string;
  shutdown_cause?: string;
}

const OperatorControlCard: React.FC<{
  turbineApiId: string;
  tr: (en: string, zh: string) => string;
}> = ({ turbineApiId, tr }) => {
  const { C } = useTheme();
  const [status, setStatus] = useState<ControlStatus | null>(null);
  const [curtailValue, setCurtailValue] = useState('');
  const [msg, setMsg] = useState('');
  // 操作結果的訊息 2 秒後清掉；計時器記著，換下一則或卡片卸載時取消——
  // 不取消的話卸載之後才觸發 setMsg（測試環境拆掉之後觸發會變成 unhandled error）
  const msgTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const flashMsg = useCallback((text: string) => {
    setMsg(text);
    if (msgTimer.current !== null) clearTimeout(msgTimer.current);
    msgTimer.current = setTimeout(() => {
      msgTimer.current = null;
      setMsg('');
    }, 2000);
  }, []);

  useEffect(() => () => {
    if (msgTimer.current !== null) clearTimeout(msgTimer.current);
  }, []);

  const refresh = useCallback(() => {
    authFetch(`${API_BASE}/api/control/${turbineApiId}/status`)
      .then(r => r.json())
      .then(setStatus)
      .catch(() => {});
  }, [turbineApiId]);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 3000);
    return () => clearInterval(id);
  }, [refresh]);

  const sendCmd = async (command: string) => {
    await authFetch(`${API_BASE}/api/control/command`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ turbineId: turbineApiId, command }),
    });
    flashMsg(`${command} OK`);
    refresh();
  };

  const setCurtail = async () => {
    const val = curtailValue === '' ? null : parseFloat(curtailValue);
    await authFetch(`${API_BASE}/api/control/curtail`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ turbineId: turbineApiId, powerLimitKw: val }),
    });
    flashMsg(val ? `${tr('Curtail', '限載')}: ${val} kW` : tr('Curtailment removed', '已解除限載'));
    refresh();
  };

  const clearCurtail = async () => {
    setCurtailValue('');
    await authFetch(`${API_BASE}/api/control/curtail`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ turbineId: turbineApiId, powerLimitKw: null }),
    });
    flashMsg(tr('Cleared', '已解除'));
    refresh();
  };

  const isServiceMode = !!status?.service_mode;
  const curtailKw = status?.curtailment_kw;

  return (
    <Card style={{ marginBottom: 14 }}>
      <div
        style={{
          fontSize: 14,
          fontWeight: 600,
          marginBottom: 12,
          color: C.text,
        }}
      >
        {tr('Operator control', '操作控制')}
      </div>

      {/* Status pills */}
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          gap: 6,
          marginBottom: 12,
          minHeight: 22,
        }}
      >
        {isServiceMode && (
          <StatusPill tone="amber">{tr('Service mode', '定檢模式')}</StatusPill>
        )}
        {status?.operator_stop && (
          <StatusPill tone="warn">{tr('Manual stop', '手動停機')}</StatusPill>
        )}
        {status?.stop_mode === 'emergency' && (
          <StatusPill tone="warn">{tr('Emergency stop', '緊急停機')}</StatusPill>
        )}
        {curtailKw != null && (
          <StatusPill tone="amber">
            {tr(`Curtail ${curtailKw} kW`, `限載 ${curtailKw} kW`)}
          </StatusPill>
        )}
        {status?.shutdown_cause && status.shutdown_cause !== 'idle' && (
          <StatusPill tone="muted">
            {tr(`Cause: ${status.shutdown_cause}`, `原因：${status.shutdown_cause}`)}
          </StatusPill>
        )}
        {msg && <StatusPill tone="accent">{msg}</StatusPill>}
      </div>

      {/* Buttons */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginBottom: 12 }}>
        <Btn variant="primary" onClick={() => sendCmd('start')} fullWidth>
          {tr('▶ Start', '▶ 啟動')}
        </Btn>
        <Btn variant="warn" onClick={() => sendCmd('stop')} fullWidth>
          {tr('■ Normal stop', '■ 正常停機')}
        </Btn>
        <Btn variant="danger" onClick={() => sendCmd('emergency_stop')} fullWidth>
          {tr('⚠ Emergency stop', '⚠ 緊急停機')}
        </Btn>
        <div style={{ display: 'flex', gap: 6 }}>
          <Btn onClick={() => sendCmd('reset')} fullWidth>
            {tr('Reset', '復位')}
          </Btn>
          <Btn
            variant={isServiceMode ? 'warn' : 'secondary'}
            onClick={() => sendCmd(isServiceMode ? 'service_off' : 'service_on')}
            fullWidth
          >
            {isServiceMode ? tr('Exit service', '結束定檢') : tr('Service mode', '進入定檢')}
          </Btn>
        </div>
      </div>

      {/* Curtail */}
      <div
        style={{
          borderTop: `1px solid ${C.border}`,
          paddingTop: 10,
        }}
      >
        <Field label={tr('Curtailment (kW)', '限載 (kW)')}>
          <div style={{ display: 'flex', gap: 6 }}>
            <Input
              type="number"
              value={curtailValue}
              onChange={setCurtailValue}
              placeholder={tr('kW limit', '限載 kW')}
              fullWidth
            />
            <Btn onClick={setCurtail} ariaLabel={tr('Set curtail', '設定限載')}>
              {tr('Set', '設定')}
            </Btn>
            {curtailKw != null && (
              <Btn onClick={clearCurtail} variant="ghost">
                {tr('Clear', '解除')}
              </Btn>
            )}
          </div>
        </Field>
      </div>
    </Card>
  );
};

/**
 * 情境掛載中的「操作控制」佔位卡（PR C Phase 1，WMOM-20260926-03）。
 *
 * 不可直接渲染真正的 `OperatorControlCard`：其 `turbineApiId`（`WT{id 補零}`）與情境內
 * 機組共用同一套命名（皆源自 simulator 的 `WT{i:03d}`），若情境掛載時仍照常打
 * `/api/control/{turbineApiId}/status` 輪詢 + 提供 start/stop/curtail 按鈕，會讀到並可能
 * 操作**剛好同 id 的真實即時風機**——使用者以為在唯讀檢視某個凍結情境，實際上看到/操作的是
 * 別的機組即時狀態，是嚴重的資料錯置。掛載中直接不建立這張卡片（不發任何 `/api/control/*`
 * 請求），改顯示停用說明。
 */
const DisabledOperatorControlCard: React.FC<{
  tr: (en: string, zh: string) => string;
}> = ({ tr }) => {
  const { C } = useTheme();
  return (
    <Card style={{ marginBottom: 14 }}>
      <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 6, color: C.text }}>
        {tr('Operator control', '操作控制')}
      </div>
      <div style={{ fontSize: 12, color: C.sub }}>
        {tr(
          'Disabled in scenario view (read-only playback of a frozen snapshot).',
          '情境唯讀檢視中停用（本頁為凍結快照回放，不提供操作指令）。',
        )}
      </div>
    </Card>
  );
};

// ─── Curtail modal（PageHeader『限載』鈕，WMOM-20260507-02 sub-task c）──────
// 與右欄 OperatorControlCard 的限載輸入是同一支 endpoint 的重複入口（比照 sub-task b
// 『停機』header 鈕先例），直接呼叫 `/api/control/curtail`；OperatorControlCard 自身
// 3s 輪詢會反映最新狀態，故此處不另外維護狀態顯示，成功即關窗。

const CurtailModal: React.FC<{
  turbineApiId: string;
  tr: (en: string, zh: string) => string;
  onClose: () => void;
}> = ({ turbineApiId, tr, onClose }) => {
  const { C } = useTheme();
  const [value, setValue] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async () => {
    const trimmed = value.trim();
    const powerLimitKw = trimmed === '' ? null : parseFloat(trimmed);
    if (powerLimitKw !== null && (!Number.isFinite(powerLimitKw) || powerLimitKw < 0)) {
      setError(tr('Enter a valid kW value', '請輸入有效的 kW 值'));
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const res = await authFetch(`${API_BASE}/api/control/curtail`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ turbineId: turbineApiId, powerLimitKw }),
      });
      if (!res.ok) {
        let detail = '';
        try {
          detail = (await res.json())?.detail ?? '';
        } catch {
          /* ignore parse error */
        }
        setError(detail || tr('Failed to set curtailment', '設定限載失敗'));
        return;
      }
      onClose();
    } catch {
      setError(tr('Network error', '網路錯誤'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      onClick={onClose}
      style={{
        position: 'fixed',
        inset: 0,
        background: 'rgba(0,0,0,0.55)',
        zIndex: 200,
        display: 'grid',
        placeItems: 'center',
        padding: 16,
      }}
    >
      <Card
        padding={0}
        onClick={undefined}
        style={{ width: '100%', maxWidth: 380, overflow: 'hidden' }}
      >
        <div onClick={e => e.stopPropagation()}>
          <div
            style={{
              padding: '14px 18px',
              borderBottom: `1px solid ${C.border}`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
            }}
          >
            <h2
              style={{
                margin: 0,
                fontFamily: '"DM Serif Display", serif',
                fontSize: 20,
                fontWeight: 400,
                color: C.text,
              }}
            >
              {tr('Set curtailment', '設定限載')}
            </h2>
            <button
              onClick={onClose}
              aria-label={tr('Close', '關閉')}
              style={{
                background: 'transparent',
                border: 'none',
                color: C.sub,
                fontSize: 18,
                cursor: 'pointer',
              }}
            >
              ✕
            </button>
          </div>

          <div style={{ padding: 18, display: 'flex', flexDirection: 'column', gap: 14 }}>
            <Field label={tr('Curtailment (kW)', '限載 (kW)')}>
              <Input
                type="number"
                value={value}
                onChange={setValue}
                placeholder={tr('Empty = remove curtailment', '留空 = 解除限載')}
                fullWidth
                ariaLabel={tr('Curtailment (kW)', '限載 (kW)')}
              />
            </Field>

            {error && (
              <div
                style={{
                  background: C.warnSoft,
                  color: C.warn,
                  border: `1px solid ${C.warn}`,
                  borderRadius: 8,
                  padding: '8px 12px',
                  fontSize: 13,
                }}
              >
                {error}
              </div>
            )}
          </div>

          <div
            style={{
              padding: '12px 18px',
              borderTop: `1px solid ${C.border}`,
              display: 'flex',
              justifyContent: 'flex-end',
              gap: 8,
            }}
          >
            <Btn onClick={onClose} ariaLabel={tr('Cancel', '取消')}>
              {tr('Cancel', '取消')}
            </Btn>
            <Btn
              variant="primary"
              onClick={handleSubmit}
              disabled={submitting}
              ariaLabel={tr('Confirm curtailment', '確認限載')}
            >
              {submitting ? tr('Setting…', '設定中…') : tr('Confirm', '確認')}
            </Btn>
          </div>
        </div>
      </Card>
    </div>
  );
};

// ─── Fault badge ───────────────────────────────────────────────

const FaultBanner: React.FC<{ faults: FaultInfo[]; tr: (en: string, zh: string) => string }> = ({
  faults,
  tr,
}) => {
  const { C } = useTheme();
  if (!faults.length) return null;
  const phaseTone = (phase: string) => {
    if (phase === 'critical' || phase === 'advanced') return C.warn;
    if (phase === 'developing') return C.amber;
    return C.amber;
  };
  return (
    <Card tone="warn" style={{ marginBottom: 14 }}>
      <div style={{ fontSize: 12, color: C.warn, fontWeight: 600, marginBottom: 8 }}>
        {tr('Active faults', '即時告警')}
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        {faults.map((f, i) => (
          <div
            key={i}
            style={{
              padding: '10px 12px',
              borderRadius: 8,
              border: `1px solid ${phaseTone(f.phase)}`,
              background: C.warnSoft,
            }}
          >
            <div style={{ fontWeight: 700, color: C.text }}>
              {/* fallback to en if zh missing */}
              {(typeof navigator !== 'undefined' && navigator.language?.startsWith('zh'))
                ? f.name_zh
                : f.name_en}
            </div>
            <div style={{ fontSize: 12, marginTop: 4, color: C.sub, display: 'flex', gap: 12, flexWrap: 'wrap' }}>
              <span>
                {tr('Severity', '嚴重度')}: {(f.severity * 100).toFixed(1)}%
              </span>
              <span style={{ textTransform: 'capitalize' }}>{f.phase}</span>
              {f.tripped && (
                <StatusPill tone="warn" size="sm">
                  TRIPPED
                </StatusPill>
              )}
            </div>
            {f.active_alarms.length > 0 && (
              <div style={{ marginTop: 6, fontSize: 11, color: C.sub }}>
                {f.active_alarms.map((a, j) => (
                  <div key={j}>
                    [{a.type}] {a.desc}
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </Card>
  );
};

// ─── Subsystem health (8) ───────────────────────────────────────

function score(value: number | undefined, opts: { warn: number; alert: number; ok?: number }): number {
  if (value == null || !Number.isFinite(value)) return 90;
  const { warn, alert, ok = 0 } = opts;
  if (value <= ok) return 100;
  if (value >= alert) return 30;
  if (value >= warn) return 60 + (1 - (value - warn) / (alert - warn)) * 25;
  return 90 - ((value - ok) / (warn - ok)) * 10;
}

/** 直驅機型（Z72）沒有齒輪箱：那一項不列（WMOM-20261202-02）。 */
const useSubsystemScores = (t: TurbineData, hasGearbox: boolean) =>
  useMemo(
    () => [
      { label_en: 'Generator', label_zh: '發電機', s: score(t.genStatorTemp1, { warn: 90, alert: 130, ok: 60 }) },
      ...(hasGearbox
        ? [{ label_en: 'Gearbox', label_zh: '齒輪箱', s: score(t.temperature, { warn: 75, alert: 95, ok: 45 }) }]
        : []),
      { label_en: 'Pitch', label_zh: '變槳', s: score(Math.abs(t.bladeAngle ?? 0), { warn: 25, alert: 45, ok: 0 }) },
      { label_en: 'Yaw', label_zh: '偏航', s: score(Math.abs(t.yawError ?? 0), { warn: 8, alert: 15, ok: 0 }) },
      { label_en: 'Tower', label_zh: '塔筒', s: score(t.delTowerFa, { warn: 4000, alert: 6000, ok: 1000 }) },
      { label_en: 'Blades', label_zh: '葉片', s: score(t.delBladeFlap, { warn: 2000, alert: 3000, ok: 500 }) },
      { label_en: 'Converter', label_zh: '變頻器', s: score(t.cnvCabinetTemp, { warn: 40, alert: 50, ok: 25 }) },
      { label_en: 'Cooling', label_zh: '冷卻', s: score(t.igctWaterTemp, { warn: 35, alert: 45, ok: 25 }) },
    ],
    [t, hasGearbox],
  );

// ─── Live trends (4 channels) ─────────────────────────────────

const LiveTrendsCard: React.FC<{
  t: TurbineData;
  tr: (en: string, zh: string) => string;
}> = ({ t, tr }) => {
  const { C } = useTheme();
  // pseudo time-series: prefer history, fallback to deterministic synth
  const baseHistory = (t.history ?? []).slice(-50).map(h => h.power);
  const synth = (offset: number, amp: number) =>
    Array.from({ length: 50 }).map((_, k) => Math.sin(k * 0.4 + offset) * amp + amp * 1.2);

  const channels: {
    label: React.ReactNode;
    color: string;
    values: number[];
    cur: string;
    unit: string;
  }[] = [
    {
      label: 'Power MW',
      color: C.accent,
      values: baseHistory.length > 4 ? baseHistory : synth(t.id, 0.8),
      cur: t.powerOutput.toFixed(2),
      unit: 'MW',
    },
    {
      label: 'Wind m/s',
      color: C.info,
      values: synth(t.id + 1, 1.5).map(v => v + t.windSpeed * 0.6),
      cur: t.windSpeed.toFixed(1),
      unit: 'm/s',
    },
    {
      label: tr('Gen °C', '發電機 °C'),
      color: C.amber,
      values: synth(t.id + 2, 4).map(v => v + (t.genStatorTemp1 ?? t.temperature)),
      cur: fmt(t.genStatorTemp1 ?? t.temperature, 0),
      unit: '°C',
    },
    {
      label: 'Vib mm/s',
      color: C.warn,
      values: synth(t.id + 3, 0.6).map(v => Math.max(0, v + (t.vibrationX ?? t.vibration))),
      cur: fmt(t.vibrationX ?? t.vibration, 1),
      unit: 'mm/s',
    },
  ];
  return (
    <Card style={{ marginBottom: 14 }}>
      <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: C.text }}>
        {tr('Live trends · 4 channels', '即時趨勢　四通道')}
      </div>
      {channels.map((ch, i) => (
        <div
          key={i}
          style={{
            display: 'grid',
            gridTemplateColumns: '110px 1fr 80px',
            alignItems: 'center',
            gap: 12,
            marginBottom: 8,
          }}
        >
          <div style={{ fontSize: 11, color: C.sub, fontFamily: 'JetBrains Mono, monospace' }}>
            {ch.label}
          </div>
          <MiniSparkline values={ch.values} color={ch.color} height={36} />
          <span
            style={{
              fontSize: 12,
              color: C.text,
              fontFamily: 'JetBrains Mono, monospace',
              textAlign: 'right',
            }}
          >
            {ch.cur} <span style={{ color: C.sub, fontSize: 10 }}>{ch.unit}</span>
          </span>
        </div>
      ))}
    </Card>
  );
};

// ─── Subsystem detail tabs（沿用既有資料）──────────────────

type DetailTab = 'overview' | 'generator' | 'pitch' | 'converter' | 'nacelle' | 'yaw' | 'grid' | 'fatigue' | 'vibration';

const DETAIL_TABS: { id: DetailTab; en: string; zh: string }[] = [
  { id: 'overview', en: 'Overview', zh: '總覽' },
  { id: 'generator', en: 'Generator', zh: '發電機' },
  { id: 'pitch', en: 'Pitch/Rotor', zh: '旋角系統' },
  { id: 'converter', en: 'Converter', zh: '變頻器' },
  { id: 'nacelle', en: 'Nacelle', zh: '機艙' },
  { id: 'yaw', en: 'Yaw', zh: '轉向系統' },
  { id: 'grid', en: 'Grid/Met', zh: '電網/氣象' },
  { id: 'fatigue', en: 'Load/Fatigue', zh: '載荷/疲勞' },
  { id: 'vibration', en: 'Vibration', zh: '振動頻譜' },
];

const DataRow: React.FC<{
  label: React.ReactNode;
  value: React.ReactNode;
  warn?: boolean;
  alert?: boolean;
}> = ({ label, value, warn, alert }) => {
  const { C } = useTheme();
  const color = alert ? C.warn : warn ? C.amber : C.text;
  return (
    <div
      style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'baseline',
        padding: '6px 0',
        borderBottom: `1px solid ${C.border}`,
      }}
    >
      <span style={{ fontSize: 12, color: C.sub }}>{label}</span>
      <span
        style={{
          fontSize: 13,
          fontWeight: 600,
          color,
          fontFamily: 'JetBrains Mono, monospace',
        }}
      >
        {value}
      </span>
    </div>
  );
};

const SubsystemSection: React.FC<{
  title: React.ReactNode;
  children: React.ReactNode;
}> = ({ title, children }) => {
  const { C } = useTheme();
  return (
    <div>
      <div
        style={{
          fontSize: 11,
          color: C.accent,
          textTransform: 'uppercase',
          letterSpacing: 1,
          fontWeight: 600,
          marginBottom: 8,
        }}
      >
        {title}
      </div>
      {children}
    </div>
  );
};

/** `GET /api/turbines/:id/fatigue-alarms` 的一筆：疲勞警報等級的一次變化。 */
interface FatigueAlarmChange {
  timestamp: string;
  component: 'tower' | 'blade';
  fromLevel: number;
  toLevel: number;
  rulHours: number | null;
}

/** 事件時間（風場時鐘，UTC）→ `YYYY-MM-DD HH:mm`；格式不對就原樣顯示。 */
const formatEventTime = (ts: string): string =>
  /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(ts) ? `${ts.slice(0, 10)} ${ts.slice(11, 16)}` : ts;

/**
 * 疲勞警報的觸發時間軸（WMOM-20260505-25）：這台機組的塔架 / 葉片疲勞警報等級什麼時候變的、
 * 當時估的剩餘壽命。資料來自歷史事件（`event_type="fatigue"`），新的在前。
 *
 * `turbineApiId` 沒給（情境掛載中：畫面上是情境的資料，歷史事件是即時風場的）時不讀、顯示說明。
 * 目前的等級一變就重讀一次，新的那筆才會出現。
 */
const FatigueAlarmTimeline: React.FC<{
  turbineApiId?: string;
  towerLevel: number | undefined;
  bladeLevel: number | undefined;
  tr: (en: string, zh: string) => string;
}> = ({ turbineApiId, towerLevel, bladeLevel, tr }) => {
  const { C } = useTheme();
  const [changes, setChanges] = useState<FatigueAlarmChange[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!turbineApiId) return undefined;
    let cancelled = false;
    authFetch(`${API_BASE}/api/turbines/${turbineApiId}/fatigue-alarms?limit=20`)
      .then(r => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((body: { events?: unknown }) => {
        if (cancelled) return;
        setChanges(Array.isArray(body?.events) ? (body.events as FatigueAlarmChange[]) : []);
        setFailed(false);
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, [turbineApiId, towerLevel, bladeLevel]);

  const note = (text: string) => <div style={{ fontSize: 12, color: C.sub, padding: '6px 0' }}>{text}</div>;
  let body: React.ReactNode;
  if (!turbineApiId) {
    body = note(tr('Not available while a scenario is mounted.', '情境掛載中不顯示（紀錄屬於即時風場）。'));
  } else if (failed && changes === null) {
    body = note(tr('Could not load the alarm history.', '讀不到警報紀錄。'));
  } else if (changes === null) {
    body = note(tr('Loading…', '讀取中…'));
  } else if (changes.length === 0) {
    body = note(tr('No fatigue alarm changes recorded.', '還沒有疲勞警報的紀錄。'));
  } else {
    body = changes.map((c, i) => {
      const from = fatigueAlarmInfo(c.fromLevel);
      const to = fatigueAlarmInfo(c.toLevel);
      const part = c.component === 'tower' ? tr('Tower', '塔架') : tr('Blade', '葉片');
      return (
        <DataRow
          key={`${c.timestamp}-${c.component}-${i}`}
          label={formatEventTime(c.timestamp)}
          value={
            <span style={{ display: 'inline-flex', gap: 8, alignItems: 'center', flexWrap: 'wrap', justifyContent: 'flex-end' }}>
              <span>{`${part} ${tr(from.en, from.zh)} →`}</span>
              <StatusPill tone={to.tone}>{tr(to.en, to.zh)}</StatusPill>
              <span style={{ color: C.sub, fontWeight: 400 }}>
                {`RUL ${formatRul(c.rulHours ?? undefined, tr)}`}
              </span>
            </span>
          }
        />
      );
    });
  }
  return <SubsystemSection title={tr('Fatigue Alarm Timeline', '疲勞警報時間軸')}>{body}</SubsystemSection>;
};

const SubsystemDetailCard: React.FC<{
  t: TurbineData;
  tr: (en: string, zh: string) => string;
  /** 機型有沒有齒輪箱；直驅（Z72）時齒輪嚙合頻帶與齒輪診斷不顯示。 */
  hasGearbox: boolean;
  /** 即時風場裡這台機組的 API ID；情境掛載中不給（疲勞警報時間軸不讀即時風場的紀錄）。 */
  turbineApiId?: string;
  /**
   * 顯不顯示模擬器的內部量（累積損傷、疲勞警報、剩餘壽命、警報的時間軸；WMOM-20261210-16）。
   * 後端只給主管與管理員，其他角色的讀值裡沒有這些，整塊不畫（不然會是一排 0% 與「正常」）。預設顯示。
   */
  showInternals?: boolean;
}> = ({ t, tr, hasGearbox, turbineApiId, showInternals = true }) => {
  const { C } = useTheme();
  const [tab, setTab] = useState<DetailTab>('overview');

  const renderTab = () => {
    switch (tab) {
      case 'overview':
        return (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 16 }}>
            <SubsystemSection title="WGEN">
              <DataRow label={tr('Power', '功率')} value={`${fmt(t.genPower)} kW`} />
              <DataRow label={tr('Speed', '轉速')} value={`${fmt(t.genSpeed, 0)} RPM`} />
              <DataRow
                label={tr('Stator °C', '定子溫度')}
                value={`${fmt(t.genStatorTemp1)}°C`}
                warn={(t.genStatorTemp1 || 0) > 100}
                alert={(t.genStatorTemp1 || 0) > 130}
              />
              <DataRow
                label={tr('Bearing °C', '軸承溫度')}
                value={`${fmt(t.genBearingTemp1)}°C`}
                warn={(t.genBearingTemp1 || 0) > 70}
                alert={(t.genBearingTemp1 || 0) > 90}
              />
            </SubsystemSection>
            <SubsystemSection title="WNAC">
              <DataRow label={tr('Nacelle °C', '機艙溫度')} value={`${fmt(t.nacelleTemp)}°C`} />
              <DataRow
                label={tr('Vib X/Y', '振動 X/Y')}
                value={`${fmt(t.vibrationX, 2)} / ${fmt(t.vibrationY, 2)} mm/s`}
                warn={(t.vibrationX || 0) > 4 || (t.vibrationY || 0) > 4}
              />
            </SubsystemSection>
            <SubsystemSection title="WROT">
              <DataRow
                label={tr('Blades', '葉片角度')}
                value={`${fmt(t.bladeAngle1)}° / ${fmt(t.bladeAngle2)}° / ${fmt(t.bladeAngle3)}°`}
              />
              <DataRow
                label={tr('Locked / Brake', '鎖固 / 剎車')}
                value={`${t.rotorLocked ? 'L' : '-'} / ${t.brakeActive ? 'A' : '-'}`}
              />
            </SubsystemSection>
          </div>
        );
      case 'generator':
        return (
          <SubsystemSection title="WGEN Generator">
            <DataRow label={tr('Power', '功率')} value={`${fmt(t.genPower)} kW`} />
            <DataRow label={tr('Speed', '轉速')} value={`${fmt(t.genSpeed, 0)} RPM`} />
            <DataRow label={tr('Voltage', '電壓')} value={`${fmt(t.voltage, 0)} V`} />
            <DataRow label={tr('Current', '電流')} value={`${fmt(t.current, 0)} A`} />
            <DataRow
              label={tr('Stator °C', '定子溫度')}
              value={`${fmt(t.genStatorTemp1)}°C`}
              warn={(t.genStatorTemp1 || 0) > 100}
              alert={(t.genStatorTemp1 || 0) > 130}
            />
            <DataRow
              label={tr('Air gap °C', '氣隙溫度')}
              value={`${fmt(t.genAirTemp1)}°C`}
              warn={(t.genAirTemp1 || 0) > 80}
            />
            <DataRow
              label={tr('Bearing °C', '軸承溫度')}
              value={`${fmt(t.genBearingTemp1)}°C`}
              warn={(t.genBearingTemp1 || 0) > 70}
              alert={(t.genBearingTemp1 || 0) > 90}
            />
          </SubsystemSection>
        );
      case 'pitch':
        return (
          <SubsystemSection title="WROT Rotor / Pitch">
            <DataRow label={tr('Rotor RPM', '葉輪轉速')} value={`${fmt(t.rotorSpeed, 2)} RPM`} />
            <DataRow label={tr('Blade 1°', '葉片1')} value={`${fmt(t.bladeAngle1)}°`} />
            <DataRow label={tr('Blade 2°', '葉片2')} value={`${fmt(t.bladeAngle2)}°`} />
            <DataRow label={tr('Blade 3°', '葉片3')} value={`${fmt(t.bladeAngle3)}°`} />
            <DataRow label={tr('Rotor °C', '轉子溫度')} value={`${fmt(t.rotorTemp)}°C`} />
            <DataRow label={tr('Hub Cabin °C', '輪轂櫃溫')} value={`${fmt(t.hubCabinetTemp)}°C`} />
          </SubsystemSection>
        );
      case 'converter':
        return (
          <SubsystemSection title="WCNV Converter">
            <DataRow label={tr('Gen power', '發電機功率')} value={`${fmt(t.cnvGenPower)} kW`} />
            <DataRow label={tr('Grid power', '電網功率')} value={`${fmt(t.cnvGridPower)} kW`} />
            <DataRow label={tr('Frequency', '頻率')} value={`${fmt(t.cnvGenFreq, 2)} Hz`} />
            <DataRow label={tr('DC voltage', 'DC 電壓')} value={`${fmt(t.cnvDcVoltage, 0)} V`} />
            <DataRow
              label={tr('Cabinet °C', '控制櫃溫度')}
              value={`${fmt(t.cnvCabinetTemp)}°C`}
              warn={(t.cnvCabinetTemp || 0) > 45}
            />
            <DataRow
              label={tr('IGCT water °C', 'IGCT 水溫')}
              value={`${fmt(t.igctWaterTemp)}°C`}
              warn={(t.igctWaterTemp || 0) > 40}
            />
            <DataRow label={tr('Reactive power', '無功功率')} value={`${fmt(t.reactivePower)} kvar`} />
            <DataRow label={tr('Power factor', '功率因數')} value={fmt(t.powerFactor, 3)} />
          </SubsystemSection>
        );
      case 'nacelle':
        return (
          <SubsystemSection title="WNAC Nacelle">
            <DataRow label={tr('Nacelle °C', '機艙溫度')} value={`${fmt(t.nacelleTemp)}°C`} />
            <DataRow label={tr('Cabinet °C', '控制櫃溫度')} value={`${fmt(t.nacelleCabTemp)}°C`} />
            <DataRow
              label={tr('Vib X', 'X 振動')}
              value={`${fmt(t.vibrationX, 2)} mm/s`}
              warn={(t.vibrationX || 0) > 4}
              alert={(t.vibrationX || 0) > 8}
            />
            <DataRow
              label={tr('Vib Y', 'Y 振動')}
              value={`${fmt(t.vibrationY, 2)} mm/s`}
              warn={(t.vibrationY || 0) > 4}
              alert={(t.vibrationY || 0) > 8}
            />
            <DataRow label={tr('Crest factor', '峰值因子')} value={fmt(t.vibCrestFactor, 2)} />
            <DataRow label={tr('Kurtosis', '峰度')} value={fmt(t.vibKurtosis, 2)} />
          </SubsystemSection>
        );
      case 'yaw':
        return (
          <SubsystemSection title="WYAW Yaw System">
            <DataRow
              label={tr('Yaw error', '風向誤差')}
              value={`${fmt(t.yawError)}°`}
              warn={Math.abs(t.yawError || 0) > 10}
            />
            <DataRow label={tr('Brake pressure', '剎車液壓')} value={`${fmt(t.yawBrakePressure, 0)} bar`} />
            <DataRow
              label={tr('Cable windup', '纜線圈數')}
              value={`${fmt(t.cableWindup, 2)} turns`}
              warn={Math.abs(t.cableWindup || 0) > 3}
            />
          </SubsystemSection>
        );
      case 'grid':
        return (
          <SubsystemSection title="WGDC / WMET">
            <DataRow
              label={tr('Transformer °C', '變壓器溫度')}
              value={`${fmt(t.transformerTemp)}°C`}
              warn={(t.transformerTemp || 0) > 80}
            />
            <DataRow label={tr('Wind speed', '風速')} value={`${fmt(t.windSpeed)} m/s`} />
            <DataRow label={tr('Wind dir', '風向')} value={`${fmt(t.windDirection, 0)}°`} />
            <DataRow label={tr('Outside °C', '室外溫度')} value={`${fmt(t.outsideTemp)}°C`} />
          </SubsystemSection>
        );
      case 'fatigue': {
        const almTwr = fatigueAlarmInfo(t.scadaTags?.WLOD_AlmTwr);
        const almBld = fatigueAlarmInfo(t.scadaTags?.WLOD_AlmBld);
        const rulHours = t.scadaTags?.WLOD_RulHours;
        return (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 16 }}>
            <SubsystemSection title="WLOD Load & Fatigue">
              <DataRow label={tr('Tower FA', '塔架 FA')} value={`${fmt(t.towerFaMoment, 1)} kNm`} />
              <DataRow label={tr('Tower SS', '塔架 SS')} value={`${fmt(t.towerSsMoment, 1)} kNm`} />
              <DataRow label={tr('Blade flap', '葉片揮舞')} value={`${fmt(t.bladeFlapMoment, 1)} kNm`} />
              <DataRow label={tr('Blade edge', '葉片擺振')} value={`${fmt(t.bladeEdgeMoment, 1)} kNm`} />
              <DataRow
                label={tr('DEL tower FA', 'DEL 塔架 FA')}
                value={fmt(t.delTowerFa, 1)}
                warn={(t.delTowerFa || 0) > 4000}
                alert={(t.delTowerFa || 0) > 6000}
              />
              <DataRow
                label={tr('DEL blade flap', 'DEL 葉片揮舞')}
                value={fmt(t.delBladeFlap, 1)}
                warn={(t.delBladeFlap || 0) > 2000}
                alert={(t.delBladeFlap || 0) > 3000}
              />
              <DataRow label={tr('Production hours', '發電時數')} value={`${fmt(t.productionHours, 1)} h`} />
            </SubsystemSection>
            {showInternals && (
            <SubsystemSection title={tr('Cumulative Damage & RUL', '累積損傷與剩餘壽命')}>
              {/* warn/alert 對齊 fatigue_model.py::FatigueSpec 的真實 alarm 門檻
                  （alarm_notice=0.30 / alarm_warning=0.60 / alarm_danger=0.80 /
                  alarm_shutdown=0.95），而非 DEL 欄位沿用的任意經驗值，讓百分比
                  數字與右側警報 badge 的顏色判斷一致。 */}
              <DataRow
                label={tr('Damage — tower FA', '累積損傷 — 塔架 FA')}
                value={`${fmt((t.damageTowerFa || 0) * 100, 2)}%`}
                warn={(t.damageTowerFa || 0) >= 0.3}
                alert={(t.damageTowerFa || 0) >= 0.8}
              />
              <DataRow
                label={tr('Damage — tower SS', '累積損傷 — 塔架 SS')}
                value={`${fmt((t.damageTowerSs || 0) * 100, 2)}%`}
                warn={(t.damageTowerSs || 0) >= 0.3}
                alert={(t.damageTowerSs || 0) >= 0.8}
              />
              <DataRow
                label={tr('Damage — blade flap', '累積損傷 — 葉片揮舞')}
                value={`${fmt((t.damageBladeFlap || 0) * 100, 2)}%`}
                warn={(t.damageBladeFlap || 0) >= 0.3}
                alert={(t.damageBladeFlap || 0) >= 0.8}
              />
              <DataRow
                label={tr('Damage — blade edge', '累積損傷 — 葉片擺振')}
                value={`${fmt((t.damageBladeEdge || 0) * 100, 2)}%`}
                warn={(t.damageBladeEdge || 0) >= 0.3}
                alert={(t.damageBladeEdge || 0) >= 0.8}
              />
              <DataRow
                label={tr('Tower alarm', '塔架警報')}
                value={<StatusPill tone={almTwr.tone}>{tr(almTwr.en, almTwr.zh)}</StatusPill>}
              />
              <DataRow
                label={tr('Blade alarm', '葉片警報')}
                value={<StatusPill tone={almBld.tone}>{tr(almBld.en, almBld.zh)}</StatusPill>}
              />
              <DataRow
                label={tr('Estimated RUL', '預估剩餘壽命')}
                value={formatRul(rulHours, tr)}
                warn={rulHours != null && rulHours >= 0 && rulHours < 8760}
                alert={rulHours != null && rulHours >= 0 && rulHours < 720}
              />
            </SubsystemSection>
            )}
            {showInternals && (
              <FatigueAlarmTimeline
                turbineApiId={turbineApiId}
                towerLevel={t.scadaTags?.WLOD_AlmTwr}
                bladeLevel={t.scadaTags?.WLOD_AlmBld}
                tr={tr}
              />
            )}
          </div>
        );
      }
      case 'vibration': {
        const tags = t.scadaTags;
        const overall = vibAlarmInfo(tags?.WVIB_AlarmOverall);
        const crest = vibAlarmInfo(tags?.WVIB_AlarmCrest);
        const kurt = vibAlarmInfo(tags?.WVIB_AlarmKurt);
        return (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 16 }}>
            <SubsystemSection title={tr('Spectral Bands (RMS X / Y)', '頻帶 RMS（X / Y）')}>
              {VIB_BANDS.filter(b => hasGearbox || b.key !== 'gear').map(b => {
                const info = vibAlarmInfo(tags?.[b.alarm]);
                return (
                  <DataRow
                    key={b.key}
                    label={tr(b.en, b.zh)}
                    value={
                      <span style={{ display: 'inline-flex', gap: 8, alignItems: 'center' }}>
                        <span>{`${fmt(tags?.[b.x], 3)} / ${fmt(tags?.[b.y], 3)} mm/s`}</span>
                        <StatusPill tone={info.tone}>{tr(info.en, info.zh)}</StatusPill>
                      </span>
                    }
                  />
                );
              })}
              {/* 警報由後端依 X/Y 較大值、轉速縮放且逐機差異的門檻判定，並帶遲滯與最短保持
                  時間，故 badge 可能與畫面數值不完全對應；僅 1P 門檻對外提供。 */}
              {/* 1P 門檻會隨轉速縮放（vibration_spectral.py thresh_1p_*），僅 1P 對外提供。 */}
              <DataRow
                label={tr('1P warn / alarm threshold', '1P 警告 / 警報門檻')}
                value={`${fmt(tags?.WVIB_Thresh1pWarn, 3)} / ${fmt(tags?.WVIB_Thresh1pAlrm, 3)} mm/s`}
              />
            </SubsystemSection>
            <SubsystemSection title={tr('Impulsiveness & Overall', '衝擊指標與整體警報')}>
              {/* 正常 crest≈3.0–3.5、kurtosis≈3.0（高斯）；warn/alarm 門檻 5/7、5/8
                  見 vibration_spectral.py，軸承缺陷造成衝擊時才會上升。 */}
              <DataRow
                label={tr('Crest factor', '波峰因數')}
                value={
                  <span style={{ display: 'inline-flex', gap: 8, alignItems: 'center' }}>
                    <span>{fmt(tags?.WVIB_CrestFactor, 2)}</span>
                    <StatusPill tone={crest.tone}>{tr(crest.en, crest.zh)}</StatusPill>
                  </span>
                }
              />
              <DataRow
                label={tr('Kurtosis', '峰度')}
                value={
                  <span style={{ display: 'inline-flex', gap: 8, alignItems: 'center' }}>
                    <span>{fmt(tags?.WVIB_Kurtosis, 2)}</span>
                    <StatusPill tone={kurt.tone}>{tr(kurt.en, kurt.zh)}</StatusPill>
                  </span>
                }
              />
              <DataRow
                label={tr('Overall vibration alarm', '整體振動警報')}
                value={<StatusPill tone={overall.tone}>{tr(overall.en, overall.zh)}</StatusPill>}
              />
            </SubsystemSection>
            {/* 軸承 / 齒輪診斷（WMOM-20260505-25-c）：BPFO/BPFI 缺陷頻率與振幅、GMF 與邊帶；
                後端未對外提供這些項目的警報等級，僅顯示數值，缺值顯示「—」。
                直驅機型沒有齒輪箱，GMF 與邊帶不顯示（WMOM-20261202-02）。 */}
            <SubsystemSection
              title={hasGearbox ? tr('Bearing & Gear Diagnostics', '軸承 / 齒輪診斷') : tr('Bearing Diagnostics', '軸承診斷')}
            >
              <DataRow
                label={tr('BPFO (outer race)', 'BPFO（外環）')}
                value={`${fmt(tags?.WVIB_BpfoFreq, 2)} Hz / ${fmt(tags?.WVIB_BpfoAmp, 3)} mm/s`}
              />
              <DataRow
                label={tr('BPFI (inner race)', 'BPFI（內環）')}
                value={`${fmt(tags?.WVIB_BpfiFreq, 2)} Hz / ${fmt(tags?.WVIB_BpfiAmp, 3)} mm/s`}
              />
              {hasGearbox && (
                <>
                <DataRow
                  label={tr('Gear mesh freq (GMF)', '齒輪嚙合頻率（GMF）')}
                  value={`${fmt(tags?.WVIB_GmfFreq, 1)} Hz`}
                />
                <DataRow
                  label={tr('Sideband 1st / 2nd', '邊帶 一階 / 二階')}
                  value={`${fmt(tags?.WVIB_Sideband1Amp, 3)} / ${fmt(tags?.WVIB_Sideband2Amp, 3)} mm/s`}
                />
                <DataRow
                  label={tr('Sideband energy ratio', '邊帶能量比')}
                  value={fmt(tags?.WVIB_SidebandRatio, 3)}
                />
                </>
              )}
            </SubsystemSection>
          </div>
        );
      }
    }
  };

  return (
    <Card>
      <div
        style={{
          fontSize: 14,
          fontWeight: 600,
          marginBottom: 12,
          color: C.text,
        }}
      >
        {tr('Subsystem detail', '子系統明細')}
      </div>
      <div
        style={{
          display: 'flex',
          gap: 4,
          flexWrap: 'wrap',
          marginBottom: 14,
          padding: 4,
          background: C.panelMuted,
          borderRadius: 8,
        }}
      >
        {DETAIL_TABS.map(t2 => {
          const active = tab === t2.id;
          return (
            <button
              key={t2.id}
              onClick={() => setTab(t2.id)}
              aria-pressed={active}
              style={{
                padding: '6px 12px',
                fontSize: 12,
                borderRadius: 6,
                border: 'none',
                background: active ? C.accent : 'transparent',
                color: active ? C.accentInk : C.sub,
                cursor: 'pointer',
                fontFamily: 'inherit',
                fontWeight: active ? 600 : 500,
              }}
            >
              {tr(t2.en, t2.zh)}
            </button>
          );
        })}
      </div>
      {renderTab()}
    </Card>
  );
};

// ─── Recent events (mock — backend 沒有 per-turbine event API)──

const RecentEventsCard: React.FC<{
  t: TurbineData;
  tr: (en: string, zh: string) => string;
}> = ({ t, tr }) => {
  const { C } = useTheme();
  // 從 turbine data 推導出可顯示事件（無事件就顯示 placeholder）
  const events = useMemo(() => {
    const out: { time: string; en: string; zh: string; tag: string; tone: 'accent' | 'warn' | 'amber' | 'ok' }[] = [];
    if (t.activeFaults && t.activeFaults.length > 0) {
      t.activeFaults.forEach(f => {
        out.push({
          time: '–:–',
          en: `${f.name_en} (${f.phase})`,
          zh: `${f.name_zh}（${f.phase}）`,
          tag: 'fault',
          tone: 'warn',
        });
      });
    }
    if (t.windSpeed > 12) {
      out.push({ time: '–:–', en: 'High wind', zh: '高風速', tag: 'wind', tone: 'accent' });
    }
    if (t.status === TurbineStatus.OPERATING) {
      out.push({ time: '–:–', en: 'Synchronized', zh: '併網中', tag: 'state', tone: 'ok' });
    } else if (t.status === TurbineStatus.IDLE) {
      out.push({ time: '–:–', en: 'Standby', zh: '待機', tag: 'state', tone: 'amber' });
    }
    return out.slice(0, 4);
  }, [t]);

  return (
    <Card style={{ marginBottom: 14 }}>
      <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 10, color: C.text }}>
        {tr('Recent events', '最近事件')}
      </div>
      {events.length === 0 ? (
        <div style={{ fontSize: 12, color: C.sub }}>{tr('No recent events.', '目前無事件。')}</div>
      ) : (
        events.map((e, i) => (
          <div
            key={i}
            style={{
              display: 'flex',
              gap: 10,
              padding: '8px 0',
              borderBottom: i < events.length - 1 ? `1px solid ${C.border}` : undefined,
              fontSize: 12,
              alignItems: 'center',
            }}
          >
            <span style={{ color: C.sub, fontFamily: 'JetBrains Mono, monospace', minWidth: 36 }}>
              {e.time}
            </span>
            <span style={{ flex: 1, color: C.text }}>{tr(e.en, e.zh)}</span>
            <StatusPill tone={e.tone}>{e.tag}</StatusPill>
          </div>
        ))
      )}
    </Card>
  );
};

// ─── AI fault diagnosis ────────────────────────────────────────

const AIDiagnosisCard: React.FC<{
  turbine: TurbineData;
  activeWorkOrder?: WorkOrder;
  onDispatch: (turbine: TurbineData, faultAnalysis: string) => void;
  tr: (en: string, zh: string) => string;
}> = ({ turbine, activeWorkOrder, onDispatch, tr }) => {
  const { C } = useTheme();
  const scenarioMount = useScenarioMount();
  const mounted = scenarioMount.mounted;
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const analyze = useCallback(async () => {
    setAnalyzing(true);
    setResult(null);
    setError(null);
    try {
      const r = await analyzeTurbineFault(turbine);
      setResult(r);
    } catch {
      setError(tr('Analysis failed. Please retry.', '分析失敗，請重試。'));
    } finally {
      setAnalyzing(false);
    }
  }, [turbine, tr]);

  // Auto analyze on first FAULT
  useEffect(() => {
    if (turbine.status === TurbineStatus.FAULT && !result && !analyzing) {
      analyze();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [turbine.status]);

  return (
    <Card tone="warn" style={{ marginBottom: 14 }}>
      <div
        style={{
          fontSize: 14,
          fontWeight: 600,
          marginBottom: 4,
          color: C.warn,
        }}
      >
        {tr('AI Fault Diagnosis', 'AI 故障診斷')}
      </div>
      <div style={{ fontSize: 12, color: C.sub, marginBottom: 12 }}>
        {tr('Experimental analysis to assist diagnosis.', '實驗性 AI 分析協助故障診斷。')}
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
        <Btn variant="secondary" onClick={analyze} disabled={analyzing} fullWidth>
          {analyzing ? tr('Analyzing…', '分析中…') : tr('Re-analyze', '重新分析')}
        </Btn>
        {activeWorkOrder ? (
          <StatusPill tone="amber" size="md" style={{ textAlign: 'center', justifyContent: 'center' }}>
            {tr(`WO #${activeWorkOrder.id.slice(-4)} in progress`, `工單 #${activeWorkOrder.id.slice(-4)} 處理中`)}
          </StatusPill>
        ) : (
          <Btn
            variant="warn"
            onClick={() => onDispatch(turbine, result || 'Awaiting analysis...')}
            disabled={analyzing || !result || !!mounted}
            title={
              mounted
                ? tr(
                    'Disabled in scenario view (read-only playback)',
                    '情境唯讀檢視中停用（唯讀回放）',
                  )
                : undefined
            }
            fullWidth
          >
            {tr('Dispatch technician', '派遣技術員')}
          </Btn>
        )}
      </div>
      {error && (
        <div
          style={{
            marginTop: 10,
            background: C.warnSoft,
            color: C.warn,
            padding: '8px 10px',
            borderRadius: 8,
            fontSize: 12,
          }}
        >
          {error}
        </div>
      )}
      {result && (
        <div
          style={{
            marginTop: 10,
            background: C.panelMuted,
            color: C.text,
            padding: 12,
            borderRadius: 8,
            fontSize: 12,
            fontFamily: 'JetBrains Mono, monospace',
            whiteSpace: 'pre-wrap',
            maxHeight: 280,
            overflowY: 'auto',
          }}
        >
          {result}
        </div>
      )}
    </Card>
  );
};

// ─── Main ──────────────────────────────────────────────────────

const TurbineDetail: React.FC<TurbineDetailProps> = ({
  turbine,
  onBack,
  onDispatch,
  activeWorkOrder,
  lang = 'zh',
  onNavigateInspection,
  showInternals = true,
}) => {
  const { C } = useTheme();
  const tr = (en: string, zh: string) => (lang === 'zh' ? zh : en);
  const scenarioMount = useScenarioMount();
  const mounted = scenarioMount.mounted;
  const readonlyTitle = tr(
    'Disabled in scenario view (read-only playback)',
    '情境唯讀檢視中停用（唯讀回放）',
  );
  const turbineApiId = `WT${String(turbine.id).padStart(3, '0')}`;
  const turStateLabel = TUR_STATE_LABELS[turbine.turState || 0];
  const turStateText = turStateLabel
    ? lang === 'zh'
      ? turStateLabel.zh
      : turStateLabel.en
    : `State ${turbine.turState}`;
  const hasFaults = turbine.activeFaults && turbine.activeFaults.length > 0;
  const hasGearbox = useHasGearbox();
  const subScores = useSubsystemScores(turbine, hasGearbox);

  // PageHeader「限載」（WMOM-20260507-02 sub-task c）：開 inline modal 收 kW 值後打
  // 同一支 `/api/control/curtail` endpoint，是右欄「操作控制」卡片限載輸入的重複入口。
  const [curtailModalOpen, setCurtailModalOpen] = useState(false);

  // PageHeader「停機」（WMOM-20260507-02 sub-task b）：右側「操作控制」卡片的重複入口
  // （設計稿既有意圖，見 docs/design 交接書），直接呼叫同一支 command endpoint，
  // 卡片自身 3s 輪詢會自然反映最新狀態，故不在此另外維護狀態顯示。
  const [headerStopPending, setHeaderStopPending] = useState(false);
  const handleHeaderStop = async () => {
    setHeaderStopPending(true);
    try {
      await authFetch(`${API_BASE}/api/control/command`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ turbineId: turbineApiId, command: 'stop' }),
      });
    } finally {
      setHeaderStopPending(false);
    }
  };

  return (
    <div>
      {mounted && (
        <ScenarioMountBanner
          scenarioName={mounted.name}
          onExit={scenarioMount.unmount}
          lang={lang}
          loading={scenarioMount.loading}
          error={scenarioMount.error}
        />
      )}
      <PageHeader
        breadcrumb={
          <button
            onClick={onBack}
            aria-label={tr('Back to farm overview', '返回風場總覽')}
            style={{
              background: 'transparent',
              border: 'none',
              color: C.sub,
              cursor: 'pointer',
              fontSize: 12,
              fontFamily: 'inherit',
              padding: 0,
            }}
          >
            ← {tr('Farm overview', '風場總覽')} / <span style={{ color: C.text }}>{turbine.name}</span>
          </button>
        }
        title={`${turbine.name} · ${turStateText}`}
        sub={
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            Bachmann Z72 · {tr('TurState', '狀態')} {turbine.turState ?? '—'}
            <StatusPill tone={turbineStatusTone(turbine.status)}>
              {turbine.status === TurbineStatus.OPERATING
                ? tr('OPERATING', '運轉中')
                : turbine.status === TurbineStatus.FAULT
                  ? tr('FAULT', '故障')
                  : turbine.status === TurbineStatus.IDLE
                    ? tr('IDLE', '待機')
                    : tr('OFFLINE', '離線')}
            </StatusPill>
            {turbine.outsideTemp != null && (
              <span style={{ color: C.sub }}>
                {tr('Outside', '室外')} {fmt(turbine.outsideTemp)}°C
              </span>
            )}
            {turbine.windDirection != null && (
              <span style={{ color: C.sub }}>
                {tr('Wind dir', '風向')} {fmt(turbine.windDirection, 0)}°
              </span>
            )}
          </span>
        }
        actions={
          <>
            <Btn
              ariaLabel={tr('Curtail', '限載')}
              onClick={() => setCurtailModalOpen(true)}
              disabled={!!mounted}
              title={mounted ? readonlyTitle : undefined}
            >
              {tr('Curtail', '限載')}
            </Btn>
            <Btn
              ariaLabel={tr('Stop', '停機')}
              onClick={handleHeaderStop}
              loading={headerStopPending}
              disabled={!!mounted}
              title={mounted ? readonlyTitle : undefined}
            >
              {tr('Stop', '停機')}
            </Btn>
            <Btn
              variant="primary"
              ariaLabel={tr('Inspect', '安排檢查')}
              onClick={() => onNavigateInspection?.(turbine.name)}
              disabled={!!mounted}
              title={mounted ? readonlyTitle : undefined}
            >
              {tr('Inspect', '安排檢查')}
            </Btn>
          </>
        }
      />

      {!mounted && curtailModalOpen && (
        <CurtailModal
          turbineApiId={turbineApiId}
          tr={tr}
          onClose={() => setCurtailModalOpen(false)}
        />
      )}

      {/* Active fault banner */}
      {hasFaults && <FaultBanner faults={turbine.activeFaults!} tr={tr} />}

      {/* 為何不發電（#3 狀態可見性）：功率≈0 時說明 cut-out / 跳機 / 停機 */}
      {(() => {
        const reason = noPowerReason(turbine);
        if (!reason) return null;
        return (
          <div style={{ marginBottom: 16 }} role="status">
            <StatusPill tone={reason.tone} size="md">
              {tr('Why no power', '為何不發電')}：{tr(reason.en, reason.zh)}
            </StatusPill>
          </div>
        );
      })()}

      {/* 4 hero metrics */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
          gap: 12,
          marginBottom: 16,
        }}
      >
        <Card padding={14}>
          <Stat label={tr('Power', '功率')} value={fmt(turbine.powerOutput, 2)} unit="MW" highlight size={28} />
        </Card>
        <Card padding={14}>
          <Stat label={tr('Wind', '風速')} value={fmt(turbine.windSpeed, 1)} unit="m/s" size={28} />
        </Card>
        <Card padding={14}>
          <Stat label="RPM" value={fmt(turbine.rotorSpeed, 1)} unit="rpm" size={28} />
        </Card>
        <Card padding={14}>
          <Stat
            label={tr('Gen °C', '發電機 °C')}
            value={fmt(turbine.genStatorTemp1 ?? turbine.temperature, 0)}
            unit="°C"
            size={28}
          />
        </Card>
      </div>

      {/* Main grid */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'minmax(0, 2fr) minmax(280px, 1fr)',
          gap: 16,
        }}
      >
        <div style={{ minWidth: 0, display: 'flex', flexDirection: 'column', gap: 14 }}>
          {/* 主圖：發電量 vs 風速 隨時間（#5 顯示重設計，WMOM-20260718-05）。
              看風機最直接的就是「過去到現在的發電量與風速關係」→ 拉到最上面當主視圖。
              TrendChartPanel 預設 preset 即 'power'（WTUR_TotPwrAt + WMET_WSpeedNac），
              下方 preset 鈕可切溫度/振動/葉片角等其他通道。 */}
          <Card padding={0}>
            <div
              style={{
                padding: '14px 18px',
                borderBottom: `1px solid ${C.border}`,
              }}
            >
              <div style={{ fontSize: 14, fontWeight: 600, color: C.text }}>
                {tr('Power vs Wind · over time', '發電量 vs 風速 · 過去到現在')}
              </div>
              <div style={{ fontSize: 11, color: C.sub, marginTop: 2 }}>
                {tr(
                  'The most direct view of a turbine. Switch presets below for temperature / vibration / other channels.',
                  '看風機最直接的視圖。切換下方預設可看溫度 / 振動 / 其他 SCADA 通道。',
                )}
              </div>
            </div>
            <div style={{ padding: 12 }}>
              {mounted ? (
                <div style={{ padding: '20px 4px', fontSize: 12, color: C.sub }}>
                  {tr(
                    'Not available in scenario view (this chart shows live data, ' +
                      'unrelated to the mounted scenario). See the Trend tab on the ' +
                      'scenario page for this scenario’s own history.',
                    '情境唯讀檢視不提供本圖（本圖是即時資料，與所掛載情境無關）。' +
                      '如需本情境的歷史趨勢，請至「情境模擬」頁該情境的「趨勢」頁籤查看。',
                  )}
                </div>
              ) : (
                <TrendChartPanel turbineId={turbineApiId} lang={lang} />
              )}
            </div>
          </Card>

          <Card>
            <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 14, color: C.text }}>
              {tr('Subsystem health', '子系統健康')}
            </div>
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(110px, 1fr))',
                gap: 14,
              }}
            >
              {subScores.map(s => (
                <HealthBar key={s.label_en} label={tr(s.label_en, s.label_zh)} value={s.s} />
              ))}
            </div>
          </Card>

          <SubsystemDetailCard
            t={turbine}
            tr={tr}
            hasGearbox={hasGearbox}
            turbineApiId={mounted ? undefined : turbineApiId}
            showInternals={showInternals}
          />

          {/* 四通道即時趨勢（降級到最下方；發電量/風速已在頂端主圖 + hero 數字呈現） */}
          <LiveTrendsCard t={turbine} tr={tr} />
        </div>

        <div style={{ minWidth: 0 }}>
          {mounted ? (
            <DisabledOperatorControlCard tr={tr} />
          ) : (
            <OperatorControlCard turbineApiId={turbineApiId} tr={tr} />
          )}
          <RecentEventsCard t={turbine} tr={tr} />
          {turbine.status === TurbineStatus.FAULT && (
            <AIDiagnosisCard
              turbine={turbine}
              activeWorkOrder={activeWorkOrder}
              onDispatch={onDispatch}
              tr={tr}
            />
          )}
        </div>
      </div>
    </div>
  );
};

export default TurbineDetail;
