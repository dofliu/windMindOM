/**
 * 尾流與排列卡的結果（WMOM-20270102-01）：一句話的答案、每個模型的數字、地圖、各風向。
 */

import React, { useState } from 'react';
import { Btn, Select, StatusPill } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import type { Named, ResearchOverview, ResearchRun, WakeResult } from '../../services/researchService';
import { pick, useTableStyles, type Lang } from '../operations/shared';
import { DirectionChart, FarmMap, layoutLetter, LossScale, lossColor, lossMax, oneDecimal, signed } from './charts';
import type { SceneLink } from './RunView';

const range = (values: number[]): string => {
  const low = oneDecimal(Math.min(...values));
  const high = oneDecimal(Math.max(...values));
  return low === high ? low : `${low}–${high}`;
};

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
    return ui(`${who} loses ${oneDecimal(main.loss_pct)} % to wakes (${losses.length} models: ${range(losses)} %).`,
      `${who}因為尾流少發 ${oneDecimal(main.loss_pct)} %（${losses.length} 個模型：${range(losses)} %）。`);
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

/** 地圖上面那一行：少發最多的是哪一台。 */
function worstTurbine(losses: number[], lang: Lang): string {
  const most = Math.max(...losses);
  return pick(lang)(`Highest: turbine ${losses.indexOf(most) + 1}, ${oneDecimal(most)} %`, `最多的是第 ${losses.indexOf(most) + 1} 台：${oneDecimal(most)} %`);
}

interface Props {
  run: ResearchRun;
  overview: ResearchOverview;
  lang: Lang;
  scene?: SceneLink;
  /** 重跑的比對、要注意的事：放在答案和數字之間。 */
  children: React.ReactNode;
}

const WakeView: React.FC<Props> = ({ run, overview, lang, scene, children }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const { th, td, num, thNum } = useTableStyles();
  const name = (item: Named) => (lang === 'zh' ? item.name_zh : item.name_en);
  const { inputs } = run;
  const result = run.result!;
  const modelName = (id: string) => {
    const model = overview.models.find(m => m.id === id);
    return model ? name(model) : id;
  };
  const [chosen, setChosen] = useState<string | null>(scene?.shown?.run.id === run.id ? scene.shown.model : null);
  const published = overview.cards.find(c => c.id === run.card)?.baseline_model ?? null;
  const baseline = published !== null && inputs.models.includes(published) ? published : inputs.models[0];
  const model = chosen ?? baseline;
  const compared = inputs.farms.length > 1;
  const farmTitle = (i: number) => (compared ? `${layoutLetter(i)}：${name(inputs.farms[i])}` : name(inputs.farms[i]));
  const of = (farm: WakeResult['farms'][number]) => farm.models.find(m => m.id === model) ?? farm.models[0];
  const mapMax = lossMax(result);
  const onSite = inputs.farms.map(f => scene?.isSite(f.positions_m) ?? false);

  return (
    <>
      <div style={{ fontSize: 15, lineHeight: 1.7, color: C.text }}>
        {resultSentences(result, baseline, lang).map(s => <div key={s}>{s}</div>)}
      </div>
      {children}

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
                <td style={td}>{modelName(id)}{id === published && <> <StatusPill tone="info">{ui('Baseline', '基準')}</StatusPill></>}</td>
                {result.farms.map((farm, i) => {
                  const answer = farm.models[row];
                  return (
                    <React.Fragment key={i}>
                      <td style={num}>{(answer.gwh ?? answer.mean_mw).toFixed(1)}</td>
                      <td style={num}>{oneDecimal(answer.loss_pct)} %</td>
                    </React.Fragment>
                  );
                })}
                {compared && <td style={num}>{signed(result.comparison?.gain_pct[id] ?? 0)} %</td>}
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
              <FarmMap
                title={farmTitle(i)}
                about={ui('wake loss of each turbine', '每台機組的尾流損失')}
                positions={inputs.farms[i].positions_m}
                marks={of(farm).turbine_loss_pct.map(loss => ({ color: lossColor(loss / mapMax, C.isDark), text: `${oneDecimal(loss)} %`, short: String(Math.round(loss)) }))}
                headline={worstTurbine(of(farm).turbine_loss_pct, lang)}
                lang={lang}
              />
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
    </>
  );
};

export default WakeView;
