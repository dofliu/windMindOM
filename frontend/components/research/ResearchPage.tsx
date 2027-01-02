/**
 * 研究台（WMOM-20270102-01）：選一張題目卡——填條件、開跑、看結果；每次都留在下面的清單，可以重跑。
 *
 * 計算在伺服器排隊（`/api/research/*`），和即時風場互不影響。卡片標「可以做」要兩關檢查都過。
 */

import React, { useCallback, useEffect, useState } from 'react';
import { Btn, Card, PageHeader, StatusPill, type PillTone } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import {
  deleteRun, fetchOverview, fetchRun, fetchRuns, requestCheck, rerun, startRun,
  type CardState, type Named, type ResearchCard, type ResearchOverview, type ResearchRun, type RunStatus, type RunSummary, type WakeParams, type YawParams,
} from '../../services/researchService';
import { pick, useTableStyles, type Lang } from '../operations/shared';
import WakeForm from './WakeForm';
import YawForm from './YawForm';
import RunView, { windText, type SceneLink } from './RunView';
import { oneDecimal } from './charts';
import { yawSummary } from './yawResult';

const POLL_MS = 2500;
const waiting = (status: RunStatus | undefined): boolean => status === 'queued' || status === 'running';

const STATES: Record<CardState, { tone: PillTone; en: string; zh: string }> = {
  ready: { tone: 'ok', en: 'Ready', zh: '可以做' },
  teaching: { tone: 'amber', en: 'Teaching only', zh: '教學用' },
  unchecked: { tone: 'muted', en: 'Not checked yet', zh: '還沒檢查' },
  failed: { tone: 'danger', en: 'Check failed', zh: '檢查沒過' },
};
const RUN_STATES: Record<RunStatus, [string, string]> = {
  queued: ['Waiting', '排隊中'], running: ['Computing', '計算中'], done: ['Done', '完成'], failed: ['Failed', '沒算成'],
};

interface FormProps {
  overview: ResearchOverview;
  lang: Lang;
  busy: boolean;
  onStart: (title: string, params: WakeParams | YawParams) => void;
}
/** 每張題目卡要填的東西。 */
const FORMS: Record<string, React.FC<FormProps>> = { wake_layout: WakeForm, yaw_steering: YawForm };

interface Props {
  lang: Lang;
  /** 可以刪除實驗（主管）。 */
  canDelete: boolean;
  scene?: SceneLink;
  /** 一打開就看這一次（從 3D 回來）。 */
  openRun?: number;
}

const ResearchPage: React.FC<Props> = ({ lang, canDelete, scene, openRun }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const { th, td } = useTableStyles();
  const wrap: React.CSSProperties = { ...td, whiteSpace: 'normal', minWidth: 110 };
  const name = (item: Named) => (lang === 'zh' ? item.name_zh : item.name_en);
  const [overview, setOverview] = useState<ResearchOverview | null>(null);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [cardId, setCardId] = useState<string | null>(null);
  const [selected, setSelected] = useState<number | null>(openRun ?? null);
  const [run, setRun] = useState<ResearchRun | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    const [nextOverview, nextRuns] = await Promise.all([fetchOverview(), fetchRuns()]);
    setOverview(nextOverview);
    setRuns(nextRuns);
  }, []);

  const report = (err: unknown) => setError(err instanceof Error ? err.message : String(err));

  useEffect(() => {
    refresh().catch(report);
  }, [refresh]);

  // 有東西在算的時候定時更新；讀不到時下一次再試
  const working = runs.some(r => waiting(r.status)) || (overview?.cards.some(c => waiting(c.check?.status)) ?? false);
  useEffect(() => {
    if (!working) return undefined;
    const timer = window.setInterval(() => { refresh().catch(() => undefined); }, POLL_MS);
    return () => window.clearInterval(timer);
  }, [working, refresh]);

  // 選的那一次：狀態變了（算完、失敗）就重讀
  const status = runs.find(r => r.id === selected)?.status;
  useEffect(() => {
    if (selected === null) {
      setRun(null);
      return undefined;
    }
    let current = true;
    let retry = 0;
    const read = (left: number) => {
      fetchRun(selected).then(r => {
        if (!current) return;
        setRun(r);
        setCardId(c => c ?? r.card); // 從 3D 回來時，上面的題目跟著那一次
      }).catch(err => {
        if (!current) return;
        if (left > 0) retry = window.setTimeout(() => read(left - 1), POLL_MS); // 剛好斷線：不再試的話會一直停在「計算中」
        else report(err);
      });
    };
    read(3);
    return () => { current = false; window.clearTimeout(retry); };
  }, [selected, status]);

  /** 做一件事、更新清單；錯誤顯示在上面。 */
  const act = async (action: () => Promise<number | null | void>) => {
    setBusy(true);
    setError(null);
    try {
      const next = await action();
      await refresh();
      if (next !== undefined) setSelected(next);
    } catch (err) {
      report(err);
    } finally {
      setBusy(false);
    }
  };

  const card = overview?.cards.find(c => c.id === cardId) ?? overview?.cards[0];
  const missing = overview?.engines.filter(e => e.versions === null) ?? [];

  return (
    <>
      <PageHeader title={ui('Research bench', '研究台')} sub={ui('Pick a question, change one thing, run it, compare. Nothing here touches the live farm.', '選一個題目、改一個條件、開跑、比較。這裡的計算不會動到即時風場。')} />
      {error && (
        <div role="alert" style={{ marginBottom: 14, padding: '10px 14px', borderRadius: 8, background: C.dangerSoft, color: C.text, fontSize: 13 }}>{error}</div>
      )}
      {!overview && !error && <div role="status" style={{ color: C.sub, fontSize: 13 }}>{ui('Loading…', '載入中…')}</div>}
      {overview && card && (
        <div style={{ display: 'grid', gap: 16, gridTemplateColumns: 'minmax(0, 1fr)' }}>
          <Card>
            <div role="group" aria-label={ui('Question', '題目')} style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 14 }}>
              {overview.cards.map(c => (
                <Btn key={c.id} size="sm" variant={c.id === card.id ? 'primary' : 'ghost'} ariaPressed={c.id === card.id} onClick={() => setCardId(c.id)}>{name(c)}</Btn>
              ))}
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 4 }}>
              <h2 style={{ margin: 0, fontSize: 17, color: C.text }}>{name(card)}</h2>
              <StatusPill tone={STATES[card.state].tone}>{ui(STATES[card.state].en, STATES[card.state].zh)}</StatusPill>
            </div>
            <p style={{ margin: '0 0 14px', fontSize: 14, color: C.sub }}>{ui(card.question_en, card.question_zh)}</p>
            {missing.length > 0 && (
              <div role="status" style={{ marginBottom: 14, padding: '10px 14px', borderRadius: 8, background: C.amberSoft, color: C.text, fontSize: 13, lineHeight: 1.7 }}>
                {ui(`Wake engine not available: ${missing.map(e => e.id).join(', ')}. On the server, in the project folder, run `,
                  `尾流引擎還不能用：${missing.map(e => e.id).join('、')}。在伺服器那台電腦的專案資料夾執行 `)}
                <code>python tools/setup_research_engines.py</code>
                {missing.map(e => e.error && <div key={e.id}>{e.error}</div>)}
              </div>
            )}
            {React.createElement<FormProps>(FORMS[card.id] ?? WakeForm, {
              key: card.id, overview, lang, busy: busy || missing.length === overview.engines.length,
              onStart: (title, params) => void act(() => startRun(card.id, title, params)),
            })}
            <CheckDetails card={card} lang={lang} disabled={busy} enginesReady={missing.length === 0} onCheck={() => void act(() => requestCheck(card.id))} />
          </Card>

          {run && run.id === selected && (
            <RunView key={run.id} run={run} overview={overview} lang={lang} canDelete={canDelete} scene={scene}
              onRerun={() => void act(() => rerun(run.id))}
              onDelete={() => {
                if (window.confirm(ui(`Delete run ${run.id}?`, `刪除第 ${run.id} 號實驗？刪掉就找不回來。`))) {
                  void act(async () => { await deleteRun(run.id); scene?.deleted(run.id); return null; });
                }
              }} />
          )}

          <Card>
            <h2 style={{ margin: '0 0 8px', fontSize: 15, color: C.text }}>{ui('Runs', '做過的實驗')}</h2>
            {runs.length === 0 && <div style={{ fontSize: 13, color: C.sub }}>{ui('None yet.', '還沒有。填好上面的條件，按「開始計算」。')}</div>}
            {runs.length > 0 && (
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                  <thead>
                    <tr>
                      {[ui('No.', '編號'), ui('Name', '名稱'), ui('Layout', '排列'), ui('Turbine', '機型'), ui('Wind', '風'), ui('Result', '結果'), ''].map((h, i) => <th key={i} style={th}>{h}</th>)}
                    </tr>
                  </thead>
                  <tbody>
                    {runs.map(r => (
                      <tr key={r.id} style={{ background: r.id === selected ? C.accentSoft : undefined }}>
                        <td style={td}>{r.id}</td>
                        <td style={wrap}>{r.title || '—'}{r.rerun_of !== null && ui(` (repeats ${r.rerun_of})`, `（重跑 ${r.rerun_of}）`)}</td>
                        <td style={wrap}>{r.farms.map(name).join(ui(' / ', '／'))}</td>
                        <td style={wrap}>{name(r.turbine)}</td>
                        <td style={wrap}>{windText(r.wind, lang)}</td>
                        <td style={{ ...wrap, fontVariantNumeric: 'tabular-nums' }}>
                          {r.yaw ? yawSummary(r.yaw, lang)
                            : r.losses_pct ? ui('Wake loss ', '尾流損失 ') + r.losses_pct.map(l => lossText(l, overview.cards.find(c => c.id === r.card)?.baseline_model)).join(ui(' / ', '／'))
                              : RUN_STATES[r.status][lang === 'zh' ? 1 : 0]}
                        </td>
                        <td style={td}><Btn size="sm" ariaLabel={ui(`Open run ${r.id}`, `打開第 ${r.id} 號`)} onClick={() => { setSelected(r.id); setCardId(r.card); }}>{ui('Open', '打開')}</Btn></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </div>
      )}
    </>
  );
};

/** 清單上的尾流損失：基準模型，括號裡是全部模型的範圍。 */
function lossText(losses: Record<string, number>, baseline: string | null | undefined): string {
  const values = Object.values(losses);
  return `${oneDecimal(losses[baseline ?? ''] ?? values[0])} %（${oneDecimal(Math.min(...values))}–${oneDecimal(Math.max(...values))}）`;
}

interface CheckProps {
  card: ResearchCard;
  lang: Lang;
  disabled: boolean;
  /** 兩個引擎都能用（檢查要兩個都有）。 */
  enginesReady: boolean;
  onCheck: () => void;
}

/** 這張卡的兩關檢查：標「可以做」的根據。 */
const CheckDetails: React.FC<CheckProps> = ({ card, lang, disabled, enginesReady, onCheck }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const { check } = card;
  const rows = check?.result?.checks ?? [];
  return (
    <details style={{ marginTop: 14, fontSize: 13, color: C.sub, lineHeight: 1.8 }}>
      <summary style={{ cursor: 'pointer', color: C.text }}>{ui('Can this card be trusted? The checks', '這張卡可不可信：檢查的結果')}</summary>
      {waiting(check?.status) && <div role="status">{ui('Checking… about half a minute.', '檢查中…約半分鐘。')}</div>}
      {check === null && <div>{ui('Not checked yet.', '還沒檢查過。')}</div>}
      {check?.status === 'done' && card.state === 'unchecked' && <div>{ui('The program or the engines changed after this check.', '檢查之後程式或引擎換過版本。')}</div>}
      {check?.error && <div>{ui('The last check did not finish: ', '上一次檢查沒有做完：')}{check.error}</div>}
      {card.state === 'unchecked' && !waiting(check?.status) && (
        <div>{enginesReady
          ? ui('The next run checks the card first, which takes about half a minute.', '下一次開始計算時會先檢查，約半分鐘。')
          : ui('Both engines are needed for the checks.', '兩個引擎都裝好才能檢查。')}</div>
      )}
      <ul style={{ margin: '4px 0', paddingLeft: 20 }}>
        {rows.map(row => (
          <li key={row.id}>
            {row.passed ? '✓' : '✗'} {lang === 'zh' ? row.name_zh : row.name_en}：{Math.abs(row.worst_pct) < 0.01 ? row.worst_pct.toFixed(4) : row.worst_pct.toFixed(2)} %
            （{ui('limit', '上限')} {row.limit_pct} %）
          </li>
        ))}
      </ul>
      <div>{ui('What this covers: ', '檢查的範圍：')}{lang === 'zh' ? card.scope_zh : card.scope_en}</div>
      <Btn size="sm" disabled={disabled || !enginesReady || waiting(check?.status)} onClick={onCheck}>{ui('Check again', '重新檢查')}</Btn>
    </details>
  );
};

export default ResearchPage;
