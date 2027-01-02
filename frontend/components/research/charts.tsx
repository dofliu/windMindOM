/**
 * 研究台的兩張圖（WMOM-20270102-01）：每台機組的尾流損失（地圖）、各風向的尾流損失（折線＋模型的範圍）。
 *
 * 顏色用 dataviz 的驗證過的配色（淺色與深色各一組）：兩種排列固定是藍與橘；損失的大小用單一藍色由淺到深。
 */

import React, { useState } from 'react';
import { useTheme } from '../../theme/ThemeProvider';
import type { WakeResult } from '../../services/researchService';
import { pick, type Lang } from '../operations/shared';

/** 兩種排列的顏色，依順序固定：第一座藍、第二座橘。 */
export const layoutColor = (index: number, dark: boolean): string =>
  (dark ? ['#519ced', '#d9722e'] : ['#2370cd', '#c2571a'])[index] ?? '#888888';

const LIGHT_RAMP = ['#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e'];
const DARK_RAMP = [...LIGHT_RAMP].reverse();

/** 損失的顏色（`#rrggbb`）：0 接近底色，越大越明顯。 */
export function lossColor(share: number, dark: boolean): string {
  const ramp = dark ? DARK_RAMP : LIGHT_RAMP;
  const at = Math.min(1, Math.max(0, share)) * (ramp.length - 1);
  const low = Math.min(ramp.length - 2, Math.floor(at));
  const channel = (hex: string, i: number) => parseInt(hex.slice(1 + 2 * i, 3 + 2 * i), 16);
  const mix = [0, 1, 2].map(i => Math.round(channel(ramp[low], i) + (at - low) * (channel(ramp[low + 1], i) - channel(ramp[low], i))));
  return `#${mix.map(v => v.toString(16).padStart(2, '0')).join('')}`;
}

/** 座標軸用的整齊上限，至少 1。 */
export function niceMax(value: number): number {
  const power = 10 ** Math.floor(Math.log10(Math.max(value, 1e-9)));
  const step = [1, 1.5, 2, 3, 4, 6, 8, 10].find(s => s * power >= value) ?? 10;
  return Math.max(1, step * power);
}

/** 色階的最大值：這次計算全部排列、全部模型用同一個，地圖、3D、不同模型之間才能比。 */
export const lossMax = (result: WakeResult): number =>
  niceMax(Math.max(...result.farms.flatMap(f => f.models.flatMap(m => m.turbine_loss_pct))));

/** 最近的兩點相距多少；只有一點是無限大。 */
function nearest(points: [number, number][]): number {
  let best = Infinity;
  points.forEach((a, i) => points.slice(i + 1).forEach(b => { best = Math.min(best, Math.hypot(a[0] - b[0], a[1] - b[1])); }));
  return best;
}

const pct = (value: number) => `${value.toFixed(1)} %`;

interface MapProps {
  title: string;
  positions: [number, number][];
  losses: number[];
  /** 顏色的最大值；兩張地圖用同一個才能比。 */
  max: number;
  lang: Lang;
}

/** 從正上方看的風場：北在上，顏色是每台的尾流損失。 */
export const FarmMap: React.FC<MapProps> = ({ title, positions, losses, max, lang }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const [hover, setHover] = useState<number | null>(null);
  const xs = positions.map(p => p[0]);
  const ys = positions.map(p => p[1]);
  const width = Math.max(...xs) - Math.min(...xs);
  const height = Math.max(...ys) - Math.min(...ys);
  const box = { w: 340, h: 300, pad: 22 };
  const scale = Math.min((box.w - 2 * box.pad) / Math.max(width, 1), (box.h - 2 * box.pad - 14) / Math.max(height, 1), 0.5);
  const x = (v: number) => box.w / 2 + (v - (Math.min(...xs) + Math.max(...xs)) / 2) * scale;
  const y = (v: number) => (box.h - 14) / 2 - (v - (Math.min(...ys) + Math.max(...ys)) / 2) * scale;
  // 點最大 9；排得密的風場縮小，相鄰的兩點才不會疊在一起
  const radius = Math.max(3, Math.min(9, (nearest(positions) * scale) / 2 - 1));
  const few = positions.length <= 15;
  const bar = niceMax((60 / scale) / 2); // 比例尺：約 30–60 px
  const worst = losses.indexOf(Math.max(...losses));
  const shown = hover ?? worst;
  return (
    <figure style={{ margin: 0 }}>
      <figcaption style={{ fontSize: 13, fontWeight: 600, color: C.text }}>{title}</figcaption>
      <div style={{ fontSize: 12, color: C.sub, minHeight: 18 }} role="status">
        {hover === null ? ui('Highest', '最多的一台') : ui('Turbine', '機組')} {shown + 1}：<b style={{ color: C.text }}>{pct(losses[shown])}</b>
      </div>
      <svg viewBox={`0 0 ${box.w} ${box.h}`} style={{ width: '100%', display: 'block' }} role="img"
        aria-label={ui(`${title}: wake loss of each turbine`, `${title}：每台機組的尾流損失`)}>
        {positions.map((p, i) => (
          <g key={i} tabIndex={0} aria-label={`${i + 1}：${pct(losses[i])}`} style={{ outline: 'none' }}
            onPointerEnter={() => setHover(i)} onPointerLeave={() => setHover(null)} onFocus={() => setHover(i)} onBlur={() => setHover(null)}>
            <circle cx={x(p[0])} cy={y(p[1])} r={Math.min(radius + 5, radius * 2)} fill="transparent" />
            <circle cx={x(p[0])} cy={y(p[1])} r={radius} fill={lossColor(losses[i] / max, C.isDark)}
              stroke={hover === i ? C.text : C.sub} strokeWidth={hover === i ? 2 : 0.5} />
            {few && (
              <text x={x(p[0]) + radius + 4} y={y(p[1]) + 4} fontSize={11} fill={C.sub}>{losses[i].toFixed(0)}</text>
            )}
          </g>
        ))}
        <g stroke={C.sub} fill={C.sub}>
          <line x1={10} x2={10 + bar * scale} y1={box.h - 8} y2={box.h - 8} strokeWidth={2} />
          <text x={16 + bar * scale} y={box.h - 4} fontSize={11} stroke="none">
            {bar >= 1000 ? `${bar / 1000} km` : `${bar} m`}
          </text>
          <path d={`M${box.w - 14} 26V8m-4 6 4-6 4 6`} fill="none" strokeWidth={1.5} />
          <text x={box.w - 14} y={38} fontSize={11} textAnchor="middle" stroke="none">{ui('N', '北')}</text>
        </g>
      </svg>
    </figure>
  );
};

/** 地圖的色階；`dark` 沒給時跟著畫面的深淺色。 */
export const LossScale: React.FC<{ max: number; lang: Lang; dark?: boolean }> = ({ max, lang, dark }) => {
  const { C } = useTheme();
  const stops = [0, 0.25, 0.5, 0.75, 1].map(s => lossColor(s, dark ?? C.isDark)).join(', ');
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, color: C.sub }}>
      {pick(lang)('Wake loss', '尾流損失')} 0 %
      <span aria-hidden style={{ width: 120, height: 10, borderRadius: 4, border: `1px solid ${C.border}`, background: `linear-gradient(90deg, ${stops})` }} />
      {max} %
    </div>
  );
};

export interface DirectionSeries {
  name: string;
  /** 基準模型的損失（%），和 `directions` 一樣長。 */
  values: number[];
  low: number[];
  high: number[];
}

/** 各風向的尾流損失：線是基準模型，淡色的帶子是全部模型的範圍。 */
export const DirectionChart: React.FC<{ directions: number[]; series: DirectionSeries[]; lang: Lang }> = ({ directions, series, lang }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const [at, setAt] = useState<number | null>(null);
  const box = { w: 720, h: 240, left: 40, right: 12, top: 10, bottom: 34 };
  const top = niceMax(Math.max(...series.flatMap(s => s.high)));
  const x = (deg: number) => box.left + (deg / 360) * (box.w - box.left - box.right);
  const y = (v: number) => box.h - box.bottom - (v / top) * (box.h - box.top - box.bottom);
  const path = (values: number[]) => values.map((v, i) => `${i ? 'L' : 'M'}${x(directions[i]).toFixed(1)} ${y(v).toFixed(1)}`).join('');
  const band = (s: DirectionSeries) =>
    `${path(s.high)}${s.low.map((_, i) => s.low.length - 1 - i).map(i => `L${x(directions[i]).toFixed(1)} ${y(s.low[i]).toFixed(1)}`).join('')}Z`;
  const compass: [number, string, string][] = [[0, 'N', '北'], [90, 'E', '東'], [180, 'S', '南'], [270, 'W', '西'], [360, 'N', '北']];

  const pickDirection = (event: React.PointerEvent<SVGSVGElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    const deg = (((event.clientX - rect.left) / rect.width) * box.w - box.left) / (box.w - box.left - box.right) * 360;
    let best = 0;
    directions.forEach((d, i) => { if (Math.abs(d - deg) < Math.abs(directions[best] - deg)) best = i; });
    setAt(best);
  };

  return (
    <figure style={{ margin: 0 }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px 18px', fontSize: 12, color: C.sub, minHeight: 20 }}>
        {series.map((s, i) => (
          <span key={i}>
            <span aria-hidden style={{ display: 'inline-block', width: 16, height: 0, borderTop: `3px solid ${layoutColor(i, C.isDark)}`, verticalAlign: 'middle', marginRight: 6 }} />
            {s.name}
            {at !== null && <b style={{ color: C.text }}> {pct(s.values[at])}</b>}
            {at !== null && ui(` (models ${s.low[at].toFixed(1)}–${s.high[at].toFixed(1)})`, `（各模型 ${s.low[at].toFixed(1)}–${s.high[at].toFixed(1)}）`)}
          </span>
        ))}
        {at !== null && <span>{ui('Wind from', '風從')} {directions[at]}°</span>}
      </div>
      <div style={{ overflowX: 'auto' }}>
      <svg viewBox={`0 0 ${box.w} ${box.h}`} style={{ width: '100%', minWidth: 520, display: 'block' }} role="img"
        aria-label={ui('Wake loss by wind direction', '各風向的尾流損失')} onPointerMove={pickDirection} onPointerLeave={() => setAt(null)}>
        {[0, 0.5, 1].map(share => (
          <g key={share}>
            <line x1={box.left} x2={box.w - box.right} y1={y(top * share)} y2={y(top * share)} stroke={C.border} />
            <text x={box.left - 6} y={y(top * share) + 4} fontSize={11} textAnchor="end" fill={C.sub}>{+(top * share).toFixed(2)}%</text>
          </g>
        ))}
        {compass.map(([deg, en, zh]) => (
          <text key={deg} x={x(deg)} y={box.h - 16} fontSize={11} textAnchor="middle" fill={C.sub}>{ui(en, zh)}</text>
        ))}
        <text x={(box.left + box.w - box.right) / 2} y={box.h - 2} fontSize={11} textAnchor="middle" fill={C.sub}>{ui('Wind from', '風從哪裡來')}</text>
        {series.map((s, i) => <path key={`b${i}`} d={band(s)} fill={layoutColor(i, C.isDark)} opacity={0.18} />)}
        {series.map((s, i) => <path key={`l${i}`} d={path(s.values)} fill="none" stroke={layoutColor(i, C.isDark)} strokeWidth={2} strokeLinejoin="round" />)}
        {at !== null && <line x1={x(directions[at])} x2={x(directions[at])} y1={box.top} y2={box.h - box.bottom} stroke={C.sub} strokeDasharray="3 3" />}
        {at !== null && series.map((s, i) => (
          <circle key={`p${i}`} cx={x(directions[at])} cy={y(s.values[at])} r={4.5} fill={layoutColor(i, C.isDark)} stroke={C.panel} strokeWidth={2} />
        ))}
      </svg>
      </div>
    </figure>
  );
};
