/**
 * 尾流與排列卡要填的東西（WMOM-20270102-01）：排列、機型、風。
 */

import React, { useEffect, useState } from 'react';
import { Btn, Field, Select } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import type { ResearchOverview, WakeParams, WakeWind } from '../../services/researchService';
import { pick, type Lang } from '../operations/shared';
import { columns, farmOptions, NONE, ownTurbine, StartRow, steadyWind, SteadyFields, TurbineField } from './formParts';

interface Props {
  overview: ResearchOverview;
  lang: Lang;
  busy: boolean;
  onStart: (title: string, params: WakeParams) => void;
}

const WakeForm: React.FC<Props> = ({ overview, lang, busy, onStart }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const { farms, winds } = overview;
  const firstPublished = farms.find(f => f.turbine !== null) ?? farms[0];
  const [first, setFirst] = useState(firstPublished?.id ?? NONE);
  const [second, setSecond] = useState(NONE);
  const [turbine, setTurbine] = useState(NONE);
  const [kind, setKind] = useState<'year' | 'steady'>('year');
  const [climate, setClimate] = useState(firstPublished?.wind ?? winds[0]?.id ?? NONE);
  const [step, setStep] = useState<'5' | '2'>('5');
  const [steady, setSteady] = useState({ direction: '270', speed: '10', ti: '8', wobble: '5' });
  const [title, setTitle] = useState('');

  const farm = farms.find(f => f.id === first) ?? null;
  // 換排列時跟著換成它當地的風；沒有當地風的保留原來選的
  useEffect(() => {
    if (farm?.wind) setClimate(farm.wind);
  }, [farm?.wind]);

  const year: WakeWind | null = climate === NONE ? null : { kind: 'year', wind_id: climate, step_deg: step === '2' ? 2 : 5 };
  const wind = kind === 'year' ? year : steadyWind(steady);
  const ready = farm !== null && (turbine !== NONE || ownTurbine(overview, farm) !== undefined) && wind !== null;

  const submit = (event: React.FormEvent) => {
    event.preventDefault();
    if (!ready) return;
    onStart(title, { farm_ids: second === NONE ? [first] : [first, second], turbine_id: turbine === NONE ? null : turbine, wind });
  };

  const options = farmOptions(farms, lang);
  return (
    <form onSubmit={submit} style={{ display: 'grid', gap: 14 }}>
      <div style={columns}>
        <Field label={ui('1. Layout', '1. 排列')}>
          <Select value={first} options={options} onChange={setFirst} ariaLabel={ui('Layout', '排列')} fullWidth />
        </Field>
        <Field label={ui('Compare with (optional)', '和另一種排列比（可以不選）')}>
          <Select value={second} options={[{ value: NONE, label: ui('No comparison', '不比較') }, ...options]} onChange={setSecond} ariaLabel={ui('Compare with', '和另一種排列比')} fullWidth />
        </Field>
        <TurbineField overview={overview} farm={farm} value={turbine} lang={lang} onChange={setTurbine} />
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap', fontSize: 12, color: C.sub }}>
        <span style={{ marginRight: 6 }}>{ui('2. Wind', '2. 風')}</span>
        <Btn size="sm" variant={kind === 'year' ? 'primary' : 'ghost'} ariaPressed={kind === 'year'} onClick={() => setKind('year')}>{ui('A whole year', '一整年')}</Btn>
        <Btn size="sm" variant={kind === 'steady' ? 'primary' : 'ghost'} ariaPressed={kind === 'steady'} onClick={() => setKind('steady')}>{ui('One direction and speed', '固定的風向與風速')}</Btn>
      </div>
      {kind === 'year' ? (
        <div style={columns}>
          <Field label={ui('Wind climate', '哪裡的風')}>
            <Select value={climate} options={winds.map(w => ({ value: w.id, label: lang === 'zh' ? w.name_zh : w.name_en }))} onChange={setClimate} ariaLabel={ui('Wind climate', '哪裡的風')} fullWidth />
          </Field>
          <Field label={ui('Direction step', '風向間隔')}>
            <Select value={step} options={[{ value: '5', label: ui('5° (quick)', '5°（快）') }, { value: '2', label: ui('2° (final figures)', '2°（定稿用，較慢）') }]}
              onChange={v => setStep(v === '2' ? '2' : '5')} ariaLabel={ui('Direction step', '風向間隔')} fullWidth />
          </Field>
        </div>
      ) : <SteadyFields value={steady} lang={lang} onChange={setSteady} />}
      <StartRow title={title} lang={lang} disabled={!ready || busy} onTitle={setTitle} />
    </form>
  );
};

export default WakeForm;
