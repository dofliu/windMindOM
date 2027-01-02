/**
 * 偏航卡的結果（WMOM-20270102-02）：一句話的答案、每個模型的數字、轉幾度多發多少、每台多發還是少發。
 */

import React, { useState } from 'react';
import { Btn, Select } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import type { ResearchOverview, ResearchRun } from '../../services/researchService';
import { pick, useTableStyles, type Lang } from '../operations/shared';
import { angleText, ChangeScale, FarmMap, GainChart, oneDecimal, signed } from './charts';
import type { SceneLink } from './RunView';
import { bestOf, changeMarks, changeMax, turnedText, yawSentences } from './yawResult';

interface Props {
  run: ResearchRun;
  overview: ResearchOverview;
  lang: Lang;
  scene?: SceneLink;
  /** 重跑的比對、要注意的事：放在答案和數字之間。 */
  children: React.ReactNode;
}

const YawView: React.FC<Props> = ({ run, overview, lang, scene, children }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const { th, td, num, thNum } = useTableStyles();
  const { inputs } = run;
  const result = run.result!;
  const yaw = result.yaw!;
  const { angles_deg: angles, turned } = inputs.yaw!;
  const shown = scene?.shown?.run.id === run.id ? scene.shown : null;
  const [angle, setAngle] = useState(shown?.angle ?? yaw.angle_deg);
  const [modelId, setModelId] = useState(shown?.model ?? yaw.models[0].id);
  const at = angles.indexOf(angle);
  const model = yaw.models.find(m => m.id === modelId) ?? yaw.models[0];
  const info = (id: string) => overview.models.find(m => m.id === id);
  const modelName = (id: string) => { const m = info(id); return m ? (lang === 'zh' ? m.name_zh : m.name_en) : id; };
  const farm = inputs.farms[0];
  const marks = changeMarks(yaw, model, at, C.isDark);
  const from = inputs.wind.kind === 'steady' ? inputs.wind.direction_deg : 0;
  const onSite = scene?.isSite(farm.positions_m) ?? false;
  const engines = [...new Set(yaw.models.map(m => info(m.id)?.engine))];
  const where = angleText(angle, lang);

  return (
    <>
      <div style={{ fontSize: 15, lineHeight: 1.7, color: C.text }}>
        {yawSentences(run, lang).map(s => <div key={s}>{s}</div>)}
      </div>
      {children}

      <div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px 16px', flexWrap: 'wrap', marginBottom: 6 }}>
          <h3 style={{ margin: 0, fontSize: 14, color: C.text }}>{ui('Gain of the whole farm by angle', '轉幾度，整座風場多發多少')}</h3>
          <Select value={String(angle)} options={angles.map(a => ({ value: String(a), label: angleText(a, lang) }))} onChange={v => setAngle(Number(v))} ariaLabel={ui('Angle shown', '看哪個角度')} />
        </div>
        <GainChart
          angles={angles}
          series={yaw.models.map((m, i) => ({
            name: modelName(m.id),
            color: engines.indexOf(info(m.id)?.engine),
            dashed: yaw.models.findIndex(other => info(other.id)?.engine === info(m.id)?.engine) !== i,
            values: m.gain_pct,
          }))}
          angle={angle}
          lang={lang}
          onAngle={setAngle}
        />
        <div style={{ fontSize: 12, color: C.sub }}>
          {ui('Seen from above. Turned clockwise, the wake moves to the left (looking downwind). Click the chart to look at another angle.',
            '角度是從上往下看的。順時針轉，尾流往左邊移（順著風看）。在圖上按一下可以看別的角度。')}
        </div>
      </div>

      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr>
              <th style={th}>{ui('Model', '模型')}</th>
              <th style={thNum}>{ui('Wake loss, nobody turned', '都不轉時的尾流損失')}</th>
              <th style={thNum}>{ui(`Whole farm, ${where}`, `整座風場（${where}）`)}</th>
              <th style={thNum}>{ui('The turned turbines', '轉開的那幾台')}</th>
              <th style={thNum}>{ui('Best angle of this model', '這個模型自己最好的')}</th>
            </tr>
          </thead>
          <tbody>
            {yaw.models.map((m, i) => (
              <tr key={m.id}>
                <td style={td}>{modelName(m.id)}</td>
                <td style={num}>{oneDecimal(result.farms[0].models[i].loss_pct)} %</td>
                <td style={num}>{signed(m.gain_pct[at])} %</td>
                <td style={num}>{signed(m.turned_change_pct[at])} %</td>
                <td style={num}>{angleText(angles[bestOf(m, angles)], lang)}{angles[bestOf(m, angles)] !== 0 && `（${signed(m.gain_pct[bestOf(m, angles)])} %）`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px 16px', flexWrap: 'wrap', marginBottom: 10 }}>
          <h3 style={{ margin: 0, fontSize: 14, color: C.text }}>{ui(`Each turbine, ${where}`, `每台機組多發還是少發（${where}）`)}</h3>
          <Select value={model.id} options={yaw.models.map(m => ({ value: m.id, label: modelName(m.id) }))} onChange={setModelId} ariaLabel={ui('Model shown', '顯示哪個模型')} />
          <ChangeScale max={changeMax(yaw, at)} lang={lang} />
        </div>
        <div style={{ maxWidth: 460 }}>
          <FarmMap
            title={lang === 'zh' ? farm.name_zh : farm.name_en}
            about={ui('change of each turbine', '每台機組多發還是少發')}
            positions={farm.positions_m}
            marks={marks.map((mark, i) => ({ ...mark, short: mark.text.replace(' kW', ''), facing: turned.includes(i) ? from + angle : undefined }))}
            headline={ui(`Lines: the rotors of ${turnedText(run, lang)}`, `有線的是轉開的：${turnedText(run, lang)}`)}
            windFrom={from}
            lang={lang}
          />
          {scene && onSite && (
            <Btn size="sm" onClick={() => scene.show({ run, farm: 0, model: model.id, angle, models: overview.models })}>{ui('Show in 3D', '在 3D 上看')}</Btn>
          )}
          {scene && !onSite && (
            <div style={{ marginTop: 6, fontSize: 12, color: C.sub }}>
              {ui('Only a layout of the 3D site can be shown on the 3D turbines.', '排列是 3D 的那個場址時，才能畫在 3D 的風機上。')}
            </div>
          )}
        </div>
      </div>
    </>
  );
};

export default YawView;
