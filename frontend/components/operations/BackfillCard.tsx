/**
 * 歷史回填（WMOM-20261126-02，DEC-20261129-02）：新風場先補出一段歷史，再接著即時運轉。
 *
 * 回填走的就是即時模擬：時鐘從過去起跑、全速補到現在，讀值、事件、工單、故障紀錄都和即時運轉一樣產生。開始回填
 * 會重新啟動即時模擬、丟掉目前的風場狀態；已經存下的資料都留著，回填只補最後一筆之後的空白。補的期間每 10 秒
 * 更新一次進度。
 */

import React, { useEffect, useState } from 'react';
import { Btn, Card, Field, Input } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import { fetchBackfill, startBackfill, type BackfillStatus } from '../../services/operationsService';
import { ErrorNote, explainError, fmtTime, pick, type Lang } from './shared';

interface Props {
  lang: Lang;
  /** 進度更新的間隔（毫秒）；測試用 */
  pollMs?: number;
}

function fmtDuration(seconds: number | null | undefined, lang: Lang): string {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds)) return '—';
  const ui = pick(lang);
  if (seconds >= 86400) return ui(`${(seconds / 86400).toFixed(1)} days`, `${(seconds / 86400).toFixed(1)} 天`);
  if (seconds >= 3600) return ui(`${(seconds / 3600).toFixed(1)} h`, `${(seconds / 3600).toFixed(1)} 小時`);
  return ui(`${Math.max(1, Math.round(seconds / 60))} min`, `${Math.max(1, Math.round(seconds / 60))} 分鐘`);
}

const BackfillCard: React.FC<Props> = ({ lang, pollMs = 10000 }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const [status, setStatus] = useState<BackfillStatus | null>(null);
  const [days, setDays] = useState('7');
  const [error, setError] = useState<unknown>(null);
  const [starting, setStarting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetchBackfill()
      .then(s => !cancelled && setStatus(s))
      .catch(e => !cancelled && setError(e));
    return () => {
      cancelled = true;
    };
  }, []);

  const active = status?.active ?? false;
  useEffect(() => {
    if (!active) return undefined;
    const timer = window.setInterval(() => {
      fetchBackfill()
        .then(next => {
          setStatus(next);
          setError(null);
        })
        .catch(setError);
    }, pollMs);
    return () => window.clearInterval(timer);
  }, [active, pollMs]);

  const start = async () => {
    const value = Number(days.trim());
    if (!Number.isFinite(value) || value <= 0) {
      setError(new Error(ui('Days must be a positive number', '天數要是正數')));
      return;
    }
    const sure =
      typeof window !== 'undefined' && typeof window.confirm === 'function'
        ? window.confirm(
            ui(
              `Restart the live farm from scratch and backfill ${value} days? The current farm state (latched trips, wear, active faults) is discarded; stored data is kept.`,
              `風場從頭開始並回填 ${value} 天？目前的風場狀態（鎖存的跳機、耗損、進行中的故障）會丟掉，已存的資料都留著。`,
            ),
          )
        : true;
    if (!sure) return;
    setStarting(true);
    setError(null);
    try {
      setStatus(await startBackfill(value));
    } catch (e) {
      setError(e);
    } finally {
      setStarting(false);
    }
  };

  return (
    <Card padding={20}>
      <div data-testid="backfill" style={{ display: 'grid', gap: 12 }}>
        <div>
          <div style={{ fontSize: 15, fontWeight: 600, color: C.text }}>{ui('History backfill', '歷史回填')}</div>
          <div style={{ fontSize: 12, color: C.sub, marginTop: 4 }}>
            {ui(
              'A new farm has no history. Backfill runs the live farm from a past time at full speed until it catches up with now: readings, events, work orders and the fault record are produced exactly as in live running. 14 turbines fill about 74 simulated seconds per real second (7 days ≈ 2.3 h); the server stays usable meanwhile.',
              '新風場沒有歷史。回填讓即時風場從過去的時刻起跑、全速補到現在：讀值、事件、工單、故障紀錄都和即時運轉一樣產生。14 台每實際秒約補 74 個模擬秒（7 天約 2.3 小時），期間伺服器照常可用。',
            )}
          </div>
        </div>
        {error !== null && <ErrorNote>{explainError(error, lang)}</ErrorNote>}
        {status && (status.start || status.note) && (
          <div style={{ fontSize: 12, color: C.sub, display: 'grid', gap: 2 }}>
            {status.start && (
              <div>
                {ui('Backfilled from', '回填起點')} <span style={{ color: C.text }}>{fmtTime(status.start)}</span>
                {status.finished_at ? (
                  <>
                    {' · '}
                    {ui('caught up at', '追上現在的時刻')}{' '}
                    <span style={{ color: C.text }}>{fmtTime(status.finished_at)}</span>
                  </>
                ) : null}
              </div>
            )}
            {status.active && !status.running && (
              <div>
                {ui(
                  'Paused (the live farm is stopped, e.g. while a scenario is generated); it carries on when the live farm runs again.',
                  '暫停中（即時模擬停著，例如正在產生情境）；即時模擬再跑起來就接著補。',
                )}
              </div>
            )}
            {status.active && status.running && (
              <div data-testid="backfill-progress">
                {ui('Farm clock', '風場時鐘')} <span style={{ color: C.text }}>{fmtTime(status.sim_clock)}</span>
                {' · '}
                {ui('behind now by', '還差')} {fmtDuration(status.behind_s, lang)}
                {status.rate !== null && (
                  <>
                    {' · '}
                    {ui(`${status.rate}× real time`, `每實際秒補 ${status.rate} 秒`)}
                    {' · '}
                    {ui('about', '約再')} {fmtDuration(status.eta_s, lang)}
                  </>
                )}
              </div>
            )}
            {status.note && <div>{status.note}</div>}
          </div>
        )}
        <div style={{ display: 'flex', gap: 10, alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <Field
            label={ui('Days to backfill', '回填幾天')}
            hint={
              status
                ? ui(`At most ${status.max_days} (raw data retention)`, `最多 ${status.max_days} 天（原始讀值的保留天數）`)
                : undefined
            }
          >
            <Input type="number" value={days} onChange={setDays} ariaLabel={ui('Days to backfill', '回填幾天')} />
          </Field>
          <Btn variant="primary" onClick={start} loading={starting} disabled={active}>
            {ui('Restart the farm and backfill', '風場從頭開始並回填')}
          </Btn>
        </div>
      </div>
    </Card>
  );
};

export default BackfillCard;
