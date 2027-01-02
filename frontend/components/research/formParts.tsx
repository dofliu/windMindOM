/** 幾張題目卡共用的欄位（WMOM-20270102-02）：機型、固定的風。 */

import React from 'react';
import { Btn, Field, Input, Select } from '../ui';
import type { Named, ResearchFarm, ResearchOverview, ResearchTurbine, SteadyWind } from '../../services/researchService';
import { pick, type Lang } from '../operations/shared';

/** 沒有選。 */
export const NONE = '';

export const columns: React.CSSProperties = { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: 12 };

/** 欄位裡的字換成數字；空白不算數字。 */
export const toNumber = (text: string): number => (text.trim() === '' ? NaN : Number(text));

/** 這座風場原本的機型；沒有現成曲線的是 undefined。 */
export const ownTurbine = (overview: ResearchOverview, farm: ResearchFarm | null): ResearchTurbine | undefined =>
  overview.turbines.find(t => t.id === farm?.turbine);

export const farmOptions = (farms: ResearchFarm[], lang: Lang) =>
  farms.map(f => ({ value: f.id, label: `${lang === 'zh' ? f.name_zh : f.name_en}（${f.turbines} ${pick(lang)('turbines', '台')}）` }));

interface TurbineProps {
  overview: ResearchOverview;
  farm: ResearchFarm | null;
  value: string;
  lang: Lang;
  onChange: (id: string) => void;
}

export const TurbineField: React.FC<TurbineProps> = ({ overview, farm, value, lang, onChange }) => {
  const ui = pick(lang);
  const name = (item: Named) => (lang === 'zh' ? item.name_zh : item.name_en);
  const own = ownTurbine(overview, farm);
  return (
    <Field label={ui('Turbine type', '機型')}>
      <Select
        value={value}
        options={[
          { value: NONE, label: own ? ui(`This layout's own: ${own.name_en}`, `這座風場原本的：${own.name_zh}`) : ui('Choose…', '請選一個…') },
          ...overview.turbines.map(t => ({ value: t.id, label: name(t) })),
        ]}
        onChange={onChange}
        ariaLabel={ui('Turbine type', '機型')}
        fullWidth
      />
    </Field>
  );
};

/** 固定的風：四個欄位裡的字。 */
export interface SteadyText {
  direction: string;
  speed: string;
  ti: string;
  wobble: string;
}

/** 四個欄位換成後端要的風；有一個不是數字就是 null。 */
export function steadyWind(text: SteadyText): SteadyWind | null {
  const numbers = [text.direction, text.speed, text.ti, text.wobble].map(toNumber);
  if (!numbers.every(Number.isFinite)) return null;
  return { kind: 'steady', direction_deg: numbers[0], speed_m_s: numbers[1], ti: numbers[2] / 100, wobble_deg: numbers[3] };
}

export const SteadyFields: React.FC<{ value: SteadyText; lang: Lang; onChange: (next: SteadyText) => void }> = ({ value, lang, onChange }) => {
  const ui = pick(lang);
  const number = (key: keyof SteadyText, label: string, min: number, max: number) => (
    <Field label={label}>
      <Input type="number" value={value[key]} min={min} max={max} step="any" onChange={v => onChange({ ...value, [key]: v })} ariaLabel={label} fullWidth />
    </Field>
  );
  return (
    <div style={columns}>
      {number('direction', ui('Wind from (°)', '風從幾度來（270＝西風）'), 0, 360)}
      {number('speed', ui('Wind speed (m/s)', '風速（m/s）'), 4, 25)}
      {number('ti', ui('Turbulence (%)', '紊流強度（%）'), 2, 30)}
      {number('wobble', ui('Direction wobble (standard deviation, °)', '風向擺動（標準差，度）'), 0, 10)}
    </div>
  );
};

interface StartProps {
  title: string;
  lang: Lang;
  /** 還不能開始（沒填完、正在送出、沒有引擎）。 */
  disabled: boolean;
  onTitle: (title: string) => void;
}

/** 最後一列：名稱與開始的按鈕。 */
export const StartRow: React.FC<StartProps> = ({ title, lang, disabled, onTitle }) => {
  const ui = pick(lang);
  return (
    <div style={{ display: 'flex', gap: 10, alignItems: 'flex-end', flexWrap: 'wrap' }}>
      <div style={{ flex: '1 1 240px' }}>
        <Field label={ui('3. Name of this run (optional)', '3. 這次實驗的名稱（可以不填）')}>
          <Input value={title} onChange={v => onTitle(v.slice(0, 120))} ariaLabel={ui('Name of this run', '實驗名稱')} fullWidth />
        </Field>
      </div>
      <Btn type="submit" variant="primary" disabled={disabled}>{ui('Run', '開始計算')}</Btn>
    </div>
  );
};
