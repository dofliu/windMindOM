/**
 * 一次實驗的結果（WMOM-20270102-01）：一句話的答案、每個模型的數字、地圖、各風向，最後是輸入與出處。
 */

import React, { useState } from 'react';
import { Btn, Card, Select, StatusPill } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import type { Named, ResearchOverview, ResearchRun, RunWind, SceneResult, Source, WakeResult } from '../../services/researchService';
import { downloadBlob } from '../../services/reportingService';
import { pick, useTableStyles, type Lang } from '../operations/shared';
import { DirectionChart, FarmMap, LossScale, layoutColor, lossMax } from './charts';

const range = (values: number[], digits = 1): string => {
  const low = Math.min(...values).toFixed(digits);
  const high = Math.max(...values).toFixed(digits);
  return low === high ? low : `${low}–${high}`;
};

/** 排列的代號：A、B。 */
export const layoutLetter = (index: number): string => String.fromCharCode(65 + index);

export function windText(wind: RunWind, lang: Lang): string {
  const ui = pick(lang);
  if (wind.kind === 'year') {
    return ui(`${wind.name_en ?? wind.wind_id}, a year, every ${wind.step_deg}°`, `${wind.name_zh ?? wind.wind_id}，一整年，每 ${wind.step_deg}°`);
  }
  return ui(`From ${wind.direction_deg}°, wobble ${wind.wobble_deg}°, ${wind.speed_m_s} m/s, turbulence ${+(wind.ti * 100).toFixed(1)} %`,
    `風向 ${wind.direction_deg}°、擺動 ${wind.wobble_deg}°、${wind.speed_m_s} m/s、紊流 ${+(wind.ti * 100).toFixed(1)} %`);
}

/**
 * 結果用一兩句話說：基準模型的數字、全部模型的範圍；兩種排列比較時，模型之間正負不一致就不下結論。
 *
 * @param baseline 基準模型；這次沒有算它時用第一個。
 */
export function resultSentences(result: WakeResult, baseline: string, lang: Lang): string[] {
  const ui = pick(lang);
  const sentences = result.farms.map((farm, i) => {
    const main = farm.models.find(m => m.id === baseline) ?? farm.models[0];
    const losses = farm.models.map(m => m.loss_pct);
    const who = result.farms.length > 1 ? ui(`Layout ${layoutLetter(i)}`, `排列 ${layoutLetter(i)} `) : ui('This layout', '這種排列');
    return ui(`${who} loses ${main.loss_pct.toFixed(1)} % to wakes (${losses.length} models: ${range(losses)} %).`,
      `${who}因為尾流少發 ${main.loss_pct.toFixed(1)} %（${losses.length} 個模型：${range(losses)} %）。`);
  });
  if (!result.comparison) return sentences;
  const gains = Object.values(result.comparison.gain_pct);
  const main = result.comparison.gain_pct[baseline] ?? gains[0];
  const sizes = gains.map(Math.abs);
  if (Math.max(...sizes) < 0.05) {
    sentences.push(ui('The two layouts produce the same.', '兩種排列發的電一樣多。'));
  } else if (gains.every(g => g > 0) || gains.every(g => g < 0)) {
    const better = main > 0 ? 'B' : 'A';
    sentences.push(ui(
      `Per turbine, layout ${better} produces more: B is ${main > 0 ? '+' : '−'}${Math.abs(main).toFixed(1)} % against A (models: ${range(sizes)} %, all in the same direction).`,
      `平均每台，排列 ${better} 發得比較多：B 比 A ${main > 0 ? '多' : '少'} ${Math.abs(main).toFixed(1)} %（各模型 ${range(sizes)} %，方向一致）。`));
  } else {
    sentences.push(ui('The models disagree on which layout is better, so this run does not settle it.',
      '各模型對哪一種排列比較好看法不一致，這次的結果不能分出高低。'));
  }
  return sentences;
}

const SourceText: React.FC<{ source: Source }> = ({ source }) => {
  const { C } = useTheme();
  return source.url ? <a href={source.url} target="_blank" rel="noreferrer" style={{ color: C.accent }}>{source.text}</a> : <>{source.text}</>;
};

/** 把結果畫到 3D 的風機上；沒有匯入 3D 頁時沒有。 */
export interface SceneLink {
  /** 這個排列就是 3D 的那個場址。 */
  isSite: (positions: [number, number][]) => boolean;
  show: (result: SceneResult) => void;
  /** 現在畫在 3D 上的；回來看的時候接著用同一個模型。 */
  shown: SceneResult | null;
  /** 這一次刪掉了。 */
  deleted: (id: number) => void;
}

interface Props {
  run: ResearchRun;
  overview: ResearchOverview;
  lang: Lang;
  canDelete: boolean;
  scene?: SceneLink;
  onRerun: () => void;
  onDelete: () => void;
}

const RunView: React.FC<Props> = ({ run, overview, lang, canDelete, scene, onRerun, onDelete }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const { th, td, num, thNum } = useTableStyles();
  const name = (item: Named) => (lang === 'zh' ? item.name_zh : item.name_en);
  const modelName = (id: string) => {
    const model = overview.models.find(m => m.id === id);
    return model ? name(model) : id;
  };
  const { inputs, result } = run;
  const [chosen, setChosen] = useState<string | null>(scene?.shown?.run.id === run.id ? scene.shown.model : null);
  const baseline = inputs.models.includes(overview.baseline_model) ? overview.baseline_model : inputs.models[0];
  const model = chosen ?? baseline;
  const compared = inputs.farms.length > 1;
  const farmTitle = (i: number) => (compared ? `${layoutLetter(i)}：${name(inputs.farms[i])}` : name(inputs.farms[i]));

  const download = () =>
    downloadBlob(new Blob([JSON.stringify(run, null, 1)], { type: 'application/json' }), `research-${run.id}.json`);

  const of = (farm: WakeResult['farms'][number]) => farm.models.find(m => m.id === model) ?? farm.models[0];
  const mapMax = result ? lossMax(result) : 1;
  const onSite = inputs.farms.map(f => scene?.isSite(f.positions_m) ?? false);
  const same = result?.same_as;

  return (
    <Card>
      <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap', marginBottom: 10 }}>
        <h2 style={{ margin: 0, fontSize: 17, color: C.text }}>
          {ui('Run', '第')} {run.id}{ui('', ' 號')}{run.title && `：${run.title}`}
        </h2>
        {!inputs.turbine.citable && <StatusPill tone="amber">{ui('Demonstration', '示範')}</StatusPill>}
        <span style={{ flex: 1 }} />
        {result && <Btn size="sm" onClick={download}>{ui('Download record', '下載紀錄')}</Btn>}
        {run.status !== 'queued' && run.status !== 'running' && <Btn size="sm" onClick={onRerun}>{ui('Run again', '重跑')}</Btn>}
        {canDelete && run.status !== 'running' && <Btn size="sm" variant="ghost" onClick={onDelete}>{ui('Delete', '刪除')}</Btn>}
      </div>

      {run.status === 'failed' && <div role="alert" style={{ fontSize: 14, color: C.text }}>{ui('Not computed: ', '沒有算成：')}{run.error}</div>}
      {(run.status === 'queued' || run.status === 'running') && (
        <div role="status" style={{ fontSize: 14, color: C.sub }}>
          {run.status === 'queued' ? ui('Waiting in the queue…', '排隊中…') : ui('Computing… a whole year for a big farm takes a minute or two.', '計算中…大風場的一整年要一兩分鐘。')}
        </div>
      )}

      {result && (
        <div style={{ display: 'grid', gap: 20 }}>
          <div style={{ fontSize: 15, lineHeight: 1.7, color: C.text }}>
            {resultSentences(result, baseline, lang).map(s => <div key={s}>{s}</div>)}
          </div>
          {same && (
            <div style={{ fontSize: 13, color: C.text }}>
              {same.identical !== null && (
                <><StatusPill tone={same.identical ? 'ok' : 'amber'}>{same.identical ? ui('Same', '一樣') : ui('Not the same', '不一樣')}</StatusPill>{' '}</>
              )}
              {same.identical
                ? ui(`Repeats run ${same.id}: the numbers are the same.`, `照第 ${same.id} 號重跑，數字一樣。`)
                : same.difference === null
                  ? ui(`Repeats run ${same.id}, but there is no matching result to compare with.`, `照第 ${same.id} 號重跑，但那一次沒有可以比的結果。`)
                  : ui(`Repeats run ${same.id}: the largest difference is ${(same.difference * 100).toPrecision(2)} %.`, `照第 ${same.id} 號重跑，數字最多差 ${(same.difference * 100).toPrecision(2)} %。`)}
              {same.same_versions === false && ui(' The engine versions changed in between.', '兩次的引擎版本不同。')}
            </div>
          )}
          {inputs.notes.length > 0 && (
            <ul style={{ margin: 0, padding: '10px 14px 10px 30px', borderRadius: 8, background: C.amberSoft, color: C.text, fontSize: 13, lineHeight: 1.7 }}>
              {inputs.notes.map(note => <li key={note.en}>{lang === 'zh' ? note.zh : note.en}</li>)}
            </ul>
          )}

          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr>
                  <th style={th}>{ui('Model', '模型')}</th>
                  {inputs.farms.map((_, i) => (
                    <React.Fragment key={i}>
                      <th style={thNum}>{compared && `${layoutLetter(i)} `}{result.yearly ? ui('GWh / year', '年發電量（GWh）') : ui('Power (MW)', '發電（MW）')}</th>
                      <th style={thNum}>{compared && `${layoutLetter(i)} `}{ui('Wake loss', '尾流損失')}</th>
                    </React.Fragment>
                  ))}
                  {compared && <th style={thNum}>{ui('B against A, per turbine', '平均每台 B 比 A')}</th>}
                </tr>
              </thead>
              <tbody>
                {inputs.models.map((id, row) => (
                  <tr key={id}>
                    <td style={td}>{modelName(id)}{id === overview.baseline_model && <> <StatusPill tone="info">{ui('Baseline', '基準')}</StatusPill></>}</td>
                    {result.farms.map((farm, i) => {
                      const answer = farm.models[row];
                      return (
                        <React.Fragment key={i}>
                          <td style={num}>{(answer.gwh ?? answer.mean_mw).toFixed(1)}</td>
                          <td style={num}>{answer.loss_pct.toFixed(1)} %</td>
                        </React.Fragment>
                      );
                    })}
                    {compared && <td style={num}>{signed(result.comparison?.gain_pct[id] ?? 0)}</td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px 16px', flexWrap: 'wrap', marginBottom: 10 }}>
              <h3 style={{ margin: 0, fontSize: 14, color: C.text }}>{ui('Loss of each turbine', '每台機組少發多少')}</h3>
              <Select value={model} options={inputs.models.map(id => ({ value: id, label: modelName(id) }))} onChange={setChosen} ariaLabel={ui('Model shown', '顯示哪個模型')} />
              <LossScale max={mapMax} lang={lang} />
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: `repeat(auto-fit, minmax(260px, ${compared ? '1fr' : '460px'}))`, gap: 16 }}>
              {result.farms.map((farm, i) => (
                <div key={i}>
                  <FarmMap title={farmTitle(i)} positions={inputs.farms[i].positions_m} losses={of(farm).turbine_loss_pct} max={mapMax} lang={lang} />
                  {scene && onSite[i] && (
                    <Btn size="sm" onClick={() => scene.show({ run, farm: i, model, models: overview.models })}>
                      {compared ? ui(`Show layout ${layoutLetter(i)} in 3D`, `排列 ${layoutLetter(i)} 在 3D 上看`) : ui('Show in 3D', '在 3D 上看')}
                    </Btn>
                  )}
                </div>
              ))}
            </div>
            {scene && !onSite.includes(true) && (
              <div style={{ marginTop: 6, fontSize: 12, color: C.sub }}>
                {ui('Only a layout of the 3D site can be shown on the 3D turbines.', '排列是 3D 的那個場址時，才能畫在 3D 的風機上。')}
              </div>
            )}
          </div>

          {result.directions_deg && (
            <div>
              <h3 style={{ margin: '0 0 6px', fontSize: 14, color: C.text }}>{ui('Loss by wind direction', '各風向少發多少')}</h3>
              <DirectionChart
                directions={result.directions_deg}
                series={result.farms.map((farm, i) => {
                  const all = farm.models.map(m => m.direction_loss_pct ?? []);
                  const values = of(farm).direction_loss_pct ?? [];
                  return { name: farmTitle(i), values, low: values.map((_, d) => Math.min(...all.map(a => a[d]))), high: values.map((_, d) => Math.max(...all.map(a => a[d]))) };
                })}
                lang={lang}
              />
              <div style={{ fontSize: 12, color: C.sub }}>{ui('Line: the model chosen above. Band: all models.', '線是上面選的模型，淡色的帶子是全部模型的範圍。')}</div>
            </div>
          )}
        </div>
      )}

      <details style={{ marginTop: 16, fontSize: 13, color: C.sub, lineHeight: 1.8 }}>
        <summary style={{ cursor: 'pointer', color: C.text }}>{ui('What went in, and where it comes from', '用了什麼資料、出處')}</summary>
        {inputs.farms.map((farm, i) => (
          <div key={i}>
            {compared && <span aria-hidden style={{ display: 'inline-block', width: 8, height: 8, borderRadius: 4, marginRight: 6, background: layoutColor(i, C.isDark) }} />}
            {farmTitle(i)}，{farm.positions_m.length} {ui('turbines', '台')}：<SourceText source={farm.source} />
          </div>
        ))}
        <div>{ui('Turbine', '機型')}：{name(inputs.turbine)}（<SourceText source={inputs.turbine.source} />）</div>
        <div>{ui('Wind', '風')}：{windText(inputs.wind, lang)}{inputs.wind.source && <>（<SourceText source={inputs.wind.source} />）</>}</div>
        {run.versions && (
          <div>{ui('Engines', '引擎')}：{Object.values(run.versions).map(v => Object.entries(v).map(([k, n]) => `${k} ${n}`).join(', ')).join('；')}</div>
        )}
        <div>
          {run.created_at.slice(0, 16).replace('T', ' ')} UTC{run.created_by && `，${run.created_by}`}
          {run.seconds !== null && ui(`, ${run.seconds.toFixed(0)} s`, `，算了 ${run.seconds.toFixed(0)} 秒`)}
        </div>
      </details>
    </Card>
  );
};

const signed = (value: number): string => `${value > 0 ? '+' : value < 0 ? '−' : ''}${Math.abs(value).toFixed(1)} %`;

export default RunView;
