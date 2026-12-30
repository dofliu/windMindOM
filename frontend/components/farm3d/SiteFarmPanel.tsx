/**
 * 目前的風場不是 3D 頁的那個場址時的說明，主管可以在這裡建立那座風場（WMOM-20261229-01）。
 *
 * 位置不同就不接即時資料：尾流是照風場的座標算的，把別的排列的資料畫在這個場址上會看錯。
 */

import React, { useRef, useState } from 'react';
import { Btn, Field, Input } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import { activateFarm, createSiteFarm, type Farm3DStatus } from '../../services/farm3dService';
import type { Lang } from './sceneState';

interface Props {
  status: Farm3DStatus;
  /** 可以建立風場（主管、管理員，或不要求登入的伺服器）。 */
  canCreate: boolean;
  lang: Lang;
  /** 建立並切換好了。 */
  onCreated: () => void;
}

const BACKFILL_CHOICES = [0, 7, 30];

const SiteFarmPanel: React.FC<Props> = ({ status, canCreate, lang, onCreated }) => {
  const { C } = useTheme();
  const ui = (en: string, zh: string) => (lang === 'zh' ? zh : en);
  const [name, setName] = useState(ui('3D site', '3D 場址風場'));
  const [days, setDays] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const created = useRef<string | null>(null); // 建好了、但切換失敗：再按一次只重試切換，不會多建一座

  const create = async () => {
    setBusy(true);
    setError('');
    try {
      created.current ??= await createSiteFarm(name.trim(), status.positions);
      await activateFarm(created.current, days);
      onCreated();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setBusy(false);
    }
  };

  return (
    <section
      aria-label={ui('This farm is not the 3D site', '目前的風場不是 3D 的場址')}
      style={{
        position: 'absolute',
        left: 20,
        bottom: 36,
        maxWidth: 440,
        padding: 18,
        borderRadius: 12,
        background: C.panel,
        border: `1px solid ${C.border}`,
        color: C.text,
        fontSize: 13,
        lineHeight: 1.6,
      }}
    >
      <h2 style={{ margin: '0 0 6px', fontSize: 16 }}>
        {ui('The active farm is not the site shown here', '目前的風場不是這個 3D 場址')}
      </h2>
      <p style={{ margin: 0, color: C.sub }}>
        {ui(
          `The 3D site has ${status.turbine_count} turbines at fixed coordinates, so live data is not shown. Switch to the farm of this site with the farm selector at the bottom left`,
          `3D 場址是 ${status.turbine_count} 台固定座標的機組，和目前風場的位置不同，所以不顯示即時資料。已經建立過的話，用左下角的風場選單切換過去`,
        )}
        {canCreate ? ui(', or create it here.', '；還沒有的話在這裡建立。') : ui('; a supervisor can create it.', '；還沒有的話請主管建立。')}
      </p>
      {canCreate && (
        <div style={{ display: 'grid', gap: 12, marginTop: 14 }}>
          <Field label={ui('Farm name', '風場名稱')}>
            <Input value={name} onChange={setName} fullWidth ariaLabel={ui('Farm name', '風場名稱')} />
          </Field>
          <div>
            <div style={{ fontSize: 12, color: C.sub, marginBottom: 4 }}>{ui('History to simulate first', '先補出多少歷史')}</div>
            <div style={{ display: 'flex', gap: 6 }}>
              {BACKFILL_CHOICES.map(choice => (
                <Btn
                  key={choice}
                  size="sm"
                  variant={days === choice ? 'primary' : 'secondary'}
                  ariaPressed={days === choice}
                  onClick={() => setDays(choice)}
                >
                  {choice === 0 ? ui('None', '不補') : ui(`${choice} days`, `${choice} 天`)}
                </Btn>
              ))}
            </div>
            <div style={{ fontSize: 12, color: C.sub, marginTop: 4 }}>
              {ui('Only possible when the farm starts for the first time.', '只有第一次啟用時能補；補的時候畫面的時間會很快往前跑。')}
            </div>
          </div>
          {error && <div role="alert" style={{ color: C.danger }}>{error}</div>}
          <Btn variant="primary" onClick={create} disabled={busy || !name.trim()}>
            {busy ? ui('Creating…', '建立中…') : ui('Create and switch to it', '建立並切換過去')}
          </Btn>
        </div>
      )}
    </section>
  );
};

export default SiteFarmPanel;
