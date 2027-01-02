/**
 * 一次實驗（WMOM-20270102-01）：狀態、重跑的比對、要注意的事、輸入與出處；結果本身每張題目卡各自的畫面。
 */

import React from 'react';
import { Btn, Card, StatusPill } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import type { Named, ResearchOverview, ResearchRun, RunWind, SceneResult, Source } from '../../services/researchService';
import { downloadBlob } from '../../services/reportingService';
import { pick, type Lang } from '../operations/shared';
import { layoutColor, layoutLetter } from './charts';
import WakeView from './WakeView';
import { turnedText } from './yawResult';
import YawView from './YawView';

export function windText(wind: RunWind, lang: Lang): string {
  const ui = pick(lang);
  if (wind.kind === 'year') {
    return ui(`${wind.name_en ?? wind.wind_id}, a year, every ${wind.step_deg}°`, `${wind.name_zh ?? wind.wind_id}，一整年，每 ${wind.step_deg}°`);
  }
  return ui(`From ${wind.direction_deg}°, wobble ${wind.wobble_deg}°, ${wind.speed_m_s} m/s, turbulence ${+(wind.ti * 100).toFixed(1)} %`,
    `風向 ${wind.direction_deg}°、擺動 ${wind.wobble_deg}°、${wind.speed_m_s} m/s、紊流 ${+(wind.ti * 100).toFixed(1)} %`);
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
  const name = (item: Named) => (lang === 'zh' ? item.name_zh : item.name_en);
  const { inputs, result } = run;
  const compared = inputs.farms.length > 1;
  const farmTitle = (i: number) => (compared ? `${layoutLetter(i)}：${name(inputs.farms[i])}` : name(inputs.farms[i]));

  const download = () =>
    downloadBlob(new Blob([JSON.stringify(run, null, 1)], { type: 'application/json' }), `research-${run.id}.json`);

  const same = result?.same_as;
  const remarks = (
    <>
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
    </>
  );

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
          {run.status === 'queued' ? ui('Waiting in the queue…', '排隊中…') : ui('Computing… a big farm takes up to a minute or two.', '計算中…大風場最多一兩分鐘。')}
        </div>
      )}

      {result && (
        <div style={{ display: 'grid', gap: 20 }}>
          {result.yaw
            ? <YawView run={run} overview={overview} lang={lang} scene={scene}>{remarks}</YawView>
            : <WakeView run={run} overview={overview} lang={lang} scene={scene}>{remarks}</WakeView>}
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
        {inputs.yaw && (
          <div>{ui('Turned', '轉開')}：{turnedText(run, lang)}{ui(`; a turned turbine itself loses cos to the power ${inputs.yaw.power_exponent}`, `；自己少發的照 cos 的 ${inputs.yaw.power_exponent} 次方`)}</div>
        )}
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

export default RunView;
