/**
 * 尾流與排列卡要填的東西（WMOM-20270102-01）：排列、機型、風。
 */

import React, { useEffect, useState } from 'react';
import { Btn, Field, Input, Select } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import type { Named, ResearchOverview, WakeParams } from '../../services/researchService';
import { pick, type Lang } from '../operations/shared';

interface Props {
  overview: ResearchOverview;
  lang: Lang;
  busy: boolean;
  onStart: (title: string, params: WakeParams) => void;
}

const NONE = '';
const steadyDefaults = { direction: '270', speed: '10', ti: '8', wobble: '5' };

const WakeForm: React.FC<Props> = ({ overview, lang, busy, onStart }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const name = (item: Named) => (lang === 'zh' ? item.name_zh : item.name_en);
  const { farms, turbines, winds } = overview;
  const firstPublished = farms.find(f => f.turbine !== null) ?? farms[0];
  const [first, setFirst] = useState(firstPublished?.id ?? NONE);
  const [second, setSecond] = useState(NONE);
  const [turbine, setTurbine] = useState(NONE);
  const [kind, setKind] = useState<'year' | 'steady'>('year');
  const [wind, setWind] = useState(firstPublished?.wind ?? winds[0]?.id ?? NONE);
  const [step, setStep] = useState<'5' | '2'>('5');
  const [steady, setSteady] = useState(steadyDefaults);
  const [title, setTitle] = useState('');

  const farm = farms.find(f => f.id === first) ?? null;
  // 換排列時跟著換成它當地的風；沒有當地風的保留原來選的
  useEffect(() => {
    if (farm?.wind) setWind(farm.wind);
  }, [farm?.wind]);

  const own = turbines.find(t => t.id === farm?.turbine);
  const numbers = [steady.direction, steady.speed, steady.ti, steady.wobble].map(v => (v.trim() === '' ? NaN : Number(v)));
  const ready = farm !== null && (turbine !== NONE || own !== undefined) && (kind === 'year' ? wind !== NONE : numbers.every(Number.isFinite));

  const submit = (event: React.FormEvent) => {
    event.preventDefault();
    if (!ready) return;
    onStart(title, {
      farm_ids: second === NONE ? [first] : [first, second],
      turbine_id: turbine === NONE ? null : turbine,
      wind: kind === 'year'
        ? { kind, wind_id: wind, step_deg: step === '2' ? 2 : 5 }
        : { kind, direction_deg: numbers[0], speed_m_s: numbers[1], ti: numbers[2] / 100, wobble_deg: numbers[3] },
    });
  };

  const farmOptions = farms.map(f => ({ value: f.id, label: `${name(f)}（${f.turbines} ${ui('turbines', '台')}）` }));
  const number = (key: keyof typeof steadyDefaults, label: string, min: number, max: number) => (
    <Field label={label}>
      <Input type="number" value={steady[key]} min={min} max={max} step="any" onChange={v => setSteady(s => ({ ...s, [key]: v }))} ariaLabel={label} fullWidth />
    </Field>
  );
  const columns: React.CSSProperties = { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))', gap: 12 };

  return (
    <form onSubmit={submit} style={{ display: 'grid', gap: 14 }}>
      <div style={columns}>
        <Field label={ui('1. Layout', '1. 排列')}>
          <Select value={first} options={farmOptions} onChange={setFirst} ariaLabel={ui('Layout', '排列')} fullWidth />
        </Field>
        <Field label={ui('Compare with (optional)', '和另一種排列比（可以不選）')}>
          <Select value={second} options={[{ value: NONE, label: ui('No comparison', '不比較') }, ...farmOptions]} onChange={setSecond} ariaLabel={ui('Compare with', '和另一種排列比')} fullWidth />
        </Field>
        <Field label={ui('Turbine type', '機型')}>
          <Select
            value={turbine}
            options={[
              { value: NONE, label: own ? ui(`This layout's own: ${own.name_en}`, `這座風場原本的：${own.name_zh}`) : ui('Choose…', '請選一個…') },
              ...turbines.map(t => ({ value: t.id, label: name(t) })),
            ]}
            onChange={setTurbine}
            ariaLabel={ui('Turbine type', '機型')}
            fullWidth
          />
        </Field>
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap', fontSize: 12, color: C.sub }}>
        <span style={{ marginRight: 6 }}>{ui('2. Wind', '2. 風')}</span>
        <Btn size="sm" variant={kind === 'year' ? 'primary' : 'ghost'} ariaPressed={kind === 'year'} onClick={() => setKind('year')}>{ui('A whole year', '一整年')}</Btn>
        <Btn size="sm" variant={kind === 'steady' ? 'primary' : 'ghost'} ariaPressed={kind === 'steady'} onClick={() => setKind('steady')}>{ui('One direction and speed', '固定的風向與風速')}</Btn>
      </div>
      {kind === 'year' ? (
        <div style={columns}>
          <Field label={ui('Wind climate', '哪裡的風')}>
            <Select value={wind} options={winds.map(w => ({ value: w.id, label: name(w) }))} onChange={setWind} ariaLabel={ui('Wind climate', '哪裡的風')} fullWidth />
          </Field>
          <Field label={ui('Direction step', '風向間隔')}>
            <Select value={step} options={[{ value: '5', label: ui('5° (quick)', '5°（快）') }, { value: '2', label: ui('2° (final figures)', '2°（定稿用，較慢）') }]}
              onChange={v => setStep(v === '2' ? '2' : '5')} ariaLabel={ui('Direction step', '風向間隔')} fullWidth />
          </Field>
        </div>
      ) : (
        <div style={columns}>
          {number('direction', ui('Wind from (°)', '風從幾度來（270＝西風）'), 0, 360)}
          {number('speed', ui('Wind speed (m/s)', '風速（m/s）'), 4, 25)}
          {number('ti', ui('Turbulence (%)', '紊流強度（%）'), 2, 30)}
          {number('wobble', ui('Direction wobble (standard deviation, °)', '風向擺動（標準差，度）'), 0, 10)}
        </div>
      )}
      <div style={{ display: 'flex', gap: 10, alignItems: 'flex-end', flexWrap: 'wrap' }}>
        <div style={{ flex: '1 1 240px' }}>
          <Field label={ui('3. Name of this run (optional)', '3. 這次實驗的名稱（可以不填）')}>
            <Input value={title} onChange={v => setTitle(v.slice(0, 120))} ariaLabel={ui('Name of this run', '實驗名稱')} fullWidth />
          </Field>
        </div>
        <Btn type="submit" variant="primary" disabled={!ready || busy}>{ui('Run', '開始計算')}</Btn>
      </div>
    </form>
  );
};

export default WakeForm;
