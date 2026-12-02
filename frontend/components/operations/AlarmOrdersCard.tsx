/**
 * 持續的警報開單（WMOM-20261126-10，DEC-20261202-06）。
 *
 * 警報（A 級）不會讓機組停機，沒有人處理就一直響。同一個警報在過去一天內成立的時間累計超過設定的時數、
 * 那台機組又沒有未結案的工單時，運維閉環開一張一般優先的故障維修工單。這張卡只有開關與時數。
 */

import React, { useEffect, useState } from 'react';
import { Btn, Card, Field, Input } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import { fetchAlarmOrders, saveAlarmOrders, type AlarmOrderState } from '../../services/operationsService';
import { ErrorNote, explainError, pick, Toggle, type Lang } from './shared';

interface Props {
  lang: Lang;
}

const AlarmOrdersCard: React.FC<Props> = ({ lang }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const [state, setState] = useState<AlarmOrderState | null>(null);
  const [enabled, setEnabled] = useState(true);
  const [hours, setHours] = useState('');
  const [error, setError] = useState<unknown>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const show = (next: AlarmOrderState) => {
    setState(next);
    setEnabled(next.config.enabled);
    setHours(String(next.config.hours));
  };

  useEffect(() => {
    let cancelled = false;
    fetchAlarmOrders()
      .then(s => !cancelled && show(s))
      .catch(e => !cancelled && setError(e));
    return () => {
      cancelled = true;
    };
  }, []);

  const save = async () => {
    if (!state) return;
    const value = Number(hours.trim());
    if (hours.trim() === '' || !Number.isFinite(value) || value <= 0 || value > state.window_hours) {
      setError(
        new Error(
          ui(
            `Hours must be greater than 0 and at most ${state.window_hours}`,
            `時數要大於 0、不超過 ${state.window_hours}`,
          ),
        ),
      );
      return;
    }
    setSaving(true);
    setError(null);
    setSaved(false);
    try {
      show(await saveAlarmOrders({ enabled, hours: value }));
      setSaved(true);
    } catch (e) {
      setError(e);
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card padding={20}>
      <div data-testid="alarm-orders" style={{ display: 'grid', gap: 12 }}>
        <div>
          <div style={{ fontSize: 15, fontWeight: 600, color: C.text }}>
            {ui('Work orders for standing alarms', '持續的警報開工單')}
          </div>
          <div style={{ fontSize: 12, color: C.sub, marginTop: 4 }}>
            {ui(
              'An alarm does not stop the turbine, so nobody is sent unless it trips. When the same alarm has been active for the set number of hours within the last day and the turbine has no open work order, a normal-priority corrective order is opened. The same alarm on the same turbine gets at most one order a day.',
              '警報不會讓機組停機，沒有跳機就沒有人去看。同一個警報在過去一天內成立的時間累計超過設定的時數、那台機組又沒有未結案的工單時，開一張一般優先的故障維修工單。同一台機組同一個警報一天最多一張。',
            )}
          </div>
        </div>
        {error !== null && <ErrorNote>{explainError(error, lang)}</ErrorNote>}
        {state && (
          <>
            <Toggle
              checked={enabled}
              onChange={v => {
                setEnabled(v);
                setSaved(false);
              }}
              label={ui('Open work orders for standing alarms', '開啟持續警報開單')}
            />
            <div style={{ maxWidth: 320 }}>
              <Field
                label={ui('Hours the alarm has been active (farm clock)', '警報成立累計幾小時就開單（風場時鐘）')}
                hint={ui(
                  `Counted over the last ${state.window_hours} hours`,
                  `在過去 ${state.window_hours} 小時內累計`,
                )}
              >
                <Input
                  type="number"
                  value={hours}
                  onChange={v => {
                    setHours(v);
                    setSaved(false);
                  }}
                  ariaLabel={ui('Hours before a standing alarm gets a work order', '警報成立累計幾小時就開單')}
                  fullWidth
                />
              </Field>
            </div>
            <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
              <Btn variant="primary" onClick={save} loading={saving}>
                {ui('Save standing alarm settings', '儲存持續警報設定')}
              </Btn>
              {saved && <span style={{ fontSize: 12, color: C.ok }}>{ui('Saved', '已儲存')}</span>}
            </div>
          </>
        )}
      </div>
    </Card>
  );
};

export default AlarmOrdersCard;
