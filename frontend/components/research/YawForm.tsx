/**
 * 偏航卡要填的東西（WMOM-20270102-02）：風場、機型、固定的風、轉開哪幾台。
 */

import React, { useEffect, useState } from 'react';
import { Field, Input, Select } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import type { ResearchOverview, Turned, YawParams } from '../../services/researchService';
import { pick, type Lang } from '../operations/shared';
import { columns, farmOptions, NONE, ownTurbine, StartRow, steadyWind, SteadyFields, toNumber, TurbineField } from './formParts';

interface Props {
  overview: ResearchOverview;
  lang: Lang;
  busy: boolean;
  onStart: (title: string, params: YawParams) => void;
}

const YawForm: React.FC<Props> = ({ overview, lang, busy, onStart }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const { farms } = overview;
  const [farmId, setFarmId] = useState((farms.find(f => f.turbine !== null) ?? farms[0])?.id ?? NONE);
  const [turbine, setTurbine] = useState(NONE);
  const [steady, setSteady] = useState({ direction: '270', speed: '9', ti: '7', wobble: '3' });
  const [turned, setTurned] = useState<Turned>('front');
  const [exponent, setExponent] = useState('1.88');
  const [title, setTitle] = useState('');

  const farm = farms.find(f => f.id === farmId) ?? null;
  const along = farm?.row_direction_deg ?? null;
  // 風要沿著整排吹才有尾流可以推開：換風場時先填好那個風向
  useEffect(() => {
    if (along !== null) setSteady(s => ({ ...s, direction: String(along) }));
  }, [farmId, along]);

  const wind = steadyWind(steady);
  const power = toNumber(exponent);
  const ready = farm !== null && (turbine !== NONE || ownTurbine(overview, farm) !== undefined) && wind !== null && Number.isFinite(power);

  const submit = (event: React.FormEvent) => {
    event.preventDefault();
    if (!ready) return;
    onStart(title, { farm_id: farmId, turbine_id: turbine === NONE ? null : turbine, wind, turned, power_exponent: power });
  };

  return (
    <form onSubmit={submit} style={{ display: 'grid', gap: 14 }}>
      <div style={columns}>
        <Field label={ui('1. Wind farm', '1. 風場')}>
          <Select value={farmId} options={farmOptions(farms, lang)} onChange={setFarmId} ariaLabel={ui('Wind farm', '風場')} fullWidth />
        </Field>
        <TurbineField overview={overview} farm={farm} value={turbine} lang={lang} onChange={setTurbine} />
        <Field label={ui('Turn which turbines', '轉開哪幾台')}>
          <Select
            value={turned}
            options={[
              { value: 'front', label: ui('The first of each row', '每一排最上風的') },
              { value: 'all', label: ui('Every turbine with one behind it', '下風還有別台的每一台') },
            ]}
            onChange={v => setTurned(v === 'all' ? 'all' : 'front')}
            ariaLabel={ui('Turn which turbines', '轉開哪幾台')}
            fullWidth
          />
        </Field>
        <Field label={ui('Own loss when turned: cosine to the power of', '轉開的自己少發：cos 的幾次方')}>
          <Input type="number" value={exponent} min={1} max={5} step="any" onChange={setExponent} ariaLabel={ui('Power of the cosine', 'cos 的幾次方')} fullWidth />
        </Field>
      </div>
      <div style={{ fontSize: 12, color: C.sub }}>
        {ui('2. Wind', '2. 風')}
        {along !== null && ui(` (it blows along the rows from ${along}°; that is where the wakes hit the next turbines)`,
          `（從 ${along}° 來的風沿著整排吹，尾流最會打到下風的機組）`)}
      </div>
      <SteadyFields value={steady} lang={lang} onChange={setSteady} />
      <StartRow title={title} lang={lang} disabled={!ready || busy} onTitle={setTitle} />
    </form>
  );
};

export default YawForm;
