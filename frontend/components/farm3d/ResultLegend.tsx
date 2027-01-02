/** 3D 上正在看哪一次計算（WMOM-20270102-04）：色階、模型、風，和回到結果、離開的按鈕。 */

import React, { useEffect, useRef } from 'react';
import { Btn, Select, StatusPill } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import type { Named, SceneResult } from '../../services/researchService';
import { angleText, ChangeScale, layoutLetter, LossScale, lossMax, signed } from '../research/charts';
import { windText } from '../research/RunView';
import { changeMax, gainRange, turnedText } from '../research/yawResult';
import type { Farm3DDriver } from './farm3dDriver';
import { chosenModel, chosenYaw, lossText, sceneWind } from './sceneResult';
import type { Lang } from './sceneState';

/** 風往畫面上的哪裡吹；鏡頭轉的時候跟著轉。 */
const WindArrow: React.FC<{ driver: Farm3DDriver; from: number; active: boolean }> = ({ driver, from, active }) => {
  const arrow = useRef<SVGSVGElement>(null);
  useEffect(() => {
    if (!active) return undefined;
    let frame = 0;
    const turn = () => {
      const angle = driver.windAngle(from);
      if (arrow.current && angle !== null) arrow.current.style.transform = `rotate(${angle.toFixed(0)}deg)`;
      frame = window.requestAnimationFrame(turn);
    };
    turn();
    return () => window.cancelAnimationFrame(frame);
  }, [driver, from, active]);
  return (
    <svg ref={arrow} viewBox="0 0 32 32" width={32} height={32} aria-hidden style={{ flex: 'none' }}>
      <path d="M3 16h24M19 8l8 8-8 8" fill="none" stroke="currentColor" strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
};

interface Props {
  driver: Farm3DDriver;
  active: boolean;
  result: SceneResult;
  lang: Lang;
  /** 換模型或換角度。 */
  onChange: (change: { model?: string; angle?: number }) => void;
  onBack: () => void;
  onOverview: () => void;
  onClose: () => void;
}

const ResultLegend: React.FC<Props> = ({ driver, active, result, lang, onChange, onBack, onOverview, onClose }) => {
  const { C } = useTheme();
  const ui = (en: string, zh: string) => (lang === 'zh' ? zh : en);
  const name = (item: Named) => (lang === 'zh' ? item.name_zh : item.name_en);
  const { run, farm } = result;
  const answer = chosenModel(result);
  if (!run.result || !answer) return null;
  const { inputs } = run;
  const most = lossText(Math.max(...answer.turbine_loss_pct));
  const worst = answer.turbine_loss_pct.indexOf(Math.max(...answer.turbine_loss_pct));
  const modelName = (id: string) => { const model = result.models.find(m => m.id === id); return model ? name(model) : id; };
  const yaw = chosenYaw(result);
  const layout = inputs.farms.length > 1 ? ui(`, layout ${layoutLetter(farm)}`, `，排列 ${layoutLetter(farm)}`) : '';
  return (
    <section
      aria-label={ui('Result shown', '畫在上面的結果')}
      style={{ position: 'absolute', top: 12, left: 16, width: 'min(330px, 90%)', display: 'grid', gap: 8, padding: '12px 14px', borderRadius: 10, background: C.panel, border: `1px solid ${C.border}`, color: C.text, fontSize: 13, lineHeight: 1.6 }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
        <h2 style={{ margin: 0, fontSize: 15 }}>{ui(`Run ${run.id}${layout}`, `第 ${run.id} 號${layout}`)}{run.title && ui(`: ${run.title}`, `：${run.title}`)}</h2>
        {!inputs.turbine.citable && <StatusPill tone="amber">{ui('Demonstration', '示範')}</StatusPill>}
      </div>
      {yaw ? (
        <>
          <div>{lang === 'zh' ? `轉開${turnedText(run, lang)}。` : `Turned: ${turnedText(run, lang)}.`}</div>
          <Select
            value={String(yaw.angle)}
            options={inputs.yaw!.angles_deg.map(a => ({ value: String(a), label: angleText(a, lang) }))}
            onChange={v => onChange({ angle: Number(v) })}
            ariaLabel={ui('Angle shown', '看哪個角度')}
          />
          <div>{ui('Compared with everyone facing the wind, the whole farm: ', '和全部對準風比，整座風場 ')}<b>{signed(yaw.model.gain_pct[yaw.at])}&nbsp;%</b></div>
          {yaw.yaw.models.length > 1 && (
            <div style={{ color: C.sub }}>
              {ui(`All ${yaw.yaw.models.length} models: `, `${yaw.yaw.models.length} 個模型：`)}{gainRange(yaw.yaw.models.map(m => m.gain_pct[yaw.at]), lang)}
            </div>
          )}
          <ChangeScale max={changeMax(yaw.yaw, yaw.at)} lang={lang} dark={false} />
        </>
      ) : (
        <>
          <div>
            {ui('The whole farm loses', '整座風場少發')} <b>{lossText(answer.loss_pct)}&nbsp;%</b>
            {most === '0.0'
              ? ui('; no turbine stands in a wake', '；沒有一台被尾流影響')
              : <>{ui(`; turbine ${worst + 1} loses most, `, `；最多的是第 ${worst + 1} 台，`)}<b>{most}&nbsp;%</b></>}
          </div>
          <LossScale max={lossMax(run.result)} lang={lang} dark={false} />
        </>
      )}
      <Select
        value={answer.id}
        options={run.result.farms[farm].models.map(m => ({ value: m.id, label: modelName(m.id) }))}
        onChange={model => onChange({ model })}
        ariaLabel={ui('Model shown', '顯示哪個模型')}
      />
      {inputs.wind.kind === 'steady' && (
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <WindArrow driver={driver} from={inputs.wind.direction_deg} active={active} />
          {ui('The wind blows this way', '風往這個方向吹')}
        </div>
      )}
      <div style={{ fontSize: 12, color: C.sub }}>
        <div>{windText(inputs.wind, lang)}{inputs.wind.kind === 'year' && ui(
          ` (the turbines face the most common wind, ${sceneWind(result).from}°)`, `（風機面向最常見的風向 ${sceneWind(result).from}°）`)}</div>
        <div>{ui(`Turbine: ${name(inputs.turbine)}. The ones drawn here keep their shape.`, `機型：${name(inputs.turbine)}。畫面上的外形不會跟著變。`)}</div>
      </div>
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        <Btn size="sm" onClick={onBack}>{ui('Back to the result', '回到結果')}</Btn>
        <Btn size="sm" onClick={onOverview}>{ui('Whole farm', '全景')}</Btn>
        <Btn size="sm" variant="ghost" onClick={onClose}>{ui('Stop showing', '不看了')}</Btn>
      </div>
    </section>
  );
};

export default ResultLegend;
