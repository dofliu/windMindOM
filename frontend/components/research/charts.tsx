/**
 * 研究台的圖（WMOM-20270102-01 / -02）：每台機組的數字（地圖）、各風向的尾流損失（折線＋模型的範圍）、
 * 轉幾度多發多少（每個模型一條線）。
 *
 * 顏色用 dataviz 的驗證過的配色（淺色與深色各一組）：兩種排列、兩個引擎固定是藍與橘；損失的大小用單一藍色由淺到深；
 * 多發和少發用藍和紅，中間是灰。
 */

import React, { useState } from 'react';
import { useTheme } from '../../theme/ThemeProvider';
import type { WakeResult } from '../../services/researchService';
import { pick, type Lang } from '../operations/shared';

/** 兩種排列的顏色，依順序固定：第一座藍、第二座橘。 */
export const layoutColor = (index: number, dark: boolean): string =>
  (dark ? ['#519ced', '#d9722e'] : ['#2370cd', '#c2571a'])[index] ?? '#888888';

/** 排列的代號：A、B。 */
export const layoutLetter = (index: number): string => String.fromCharCode(65 + index);

const LIGHT_RAMP = ['#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e'];
const DARK_RAMP = [...LIGHT_RAMP].reverse();

const LIGHT_CHANGE = ['#b02a2e', '#ea8c89', '#efefef', '#84b9f3', '#1b64be'];
const DARK_CHANGE = ['#f2807d', '#94413f', '#383838', '#2a5f9e', '#73b2f6'];

/** 損失的顏色（`#rrggbb`）：0 接近底色，越大越明顯。 */
export const lossColor = (share: number, dark: boolean): string => rampColor(dark ? DARK_RAMP : LIGHT_RAMP, share);

/** 多發（藍）與少發（紅）的顏色；`share` 從 −1 到 1，0 是灰色。 */
export const changeColor = (share: number, dark: boolean): string => rampColor(dark ? DARK_CHANGE : LIGHT_CHANGE, (share + 1) / 2);

function rampColor(ramp: string[], share: number): string {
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

type Box = [left: number, top: number, right: number, bottom: number];
const apart = (a: Box, b: Box): boolean => a[2] <= b[0] || b[2] <= a[0] || a[3] <= b[1] || b[3] <= a[1];

/**
 * 每個點旁邊的字放哪裡：依序試右、左、上、下，不蓋到別的點和已經放好的字、不超出圖；都不行就放右邊。
 *
 * @param points 點的中心（圖上的座標）
 * @param gap 字離點的中心多遠
 */
export function placeLabels(points: [number, number][], texts: string[], gap: number, size: { w: number; h: number }): { x: number; y: number; anchor: 'start' | 'middle' | 'end' }[] {
  const taken: Box[] = points.map(([x, y]) => [x - gap + 3, y - gap + 3, x + gap - 3, y + gap - 3]);
  return points.map(([x, y], i) => {
    const wide = texts[i].length * 7; // 11 px 的數字大約這麼寬
    const choices = [
      { x: x + gap, y: y + 4, anchor: 'start' as const, left: x + gap },
      { x: x - gap, y: y + 4, anchor: 'end' as const, left: x - gap - wide },
      { x, y: y - gap, anchor: 'middle' as const, left: x - wide / 2 },
      { x, y: y + gap + 8, anchor: 'middle' as const, left: x - wide / 2 },
    ];
    const box = (c: (typeof choices)[number]): Box => [c.left, c.y - 9, c.left + wide, c.y + 1];
    const free = choices.find(c => {
      const b = box(c);
      return b[0] >= 0 && b[2] <= size.w && b[1] >= 0 && b[3] <= size.h && taken.every((t, j) => j === i || apart(b, t));
    }) ?? choices[0];
    taken.push(box(free));
    return { x: free.x, y: free.y, anchor: free.anchor };
  });
}

/** 一位小數；四捨五入成 0 的寫 0.0，不寫 -0.0。 */
export const oneDecimal = (value: number): string => (Math.abs(value) < 0.05 ? 0 : value).toFixed(1);
const pct = (value: number) => `${oneDecimal(value)} %`;

/** 地圖上的一台：顏色、完整的寫法、寫在旁邊的幾個字。 */
export interface MapMark {
  color: string;
  text: string;
  short: string;
  /** 機艙朝向幾度（從正北順時針）；有給的畫一條線代表葉輪。 */
  facing?: number;
}

interface MapProps {
  title: string;
  /** 顏色代表什麼（給螢幕報讀）。 */
  about: string;
  positions: [number, number][];
  marks: MapMark[];
  /** 沒有指著任何一台時，上面那一行寫什麼。 */
  headline: React.ReactNode;
  /** 風從幾度來；有給的畫箭頭。 */
  windFrom?: number;
  lang: Lang;
}

/** 從正上方看的風場：北在上，顏色是每台的數字。 */
export const FarmMap: React.FC<MapProps> = ({ title, about, positions, marks, headline, windFrom, lang }) => {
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
  const turning = marks.some(m => m.facing !== undefined);
  const labels = few
    ? placeLabels(positions.map(p => [x(p[0]), y(p[1])]), marks.map(m => m.short), radius + (turning ? 7 : 4), { w: box.w, h: box.h - 20 })
    : [];
  const bar = niceMax((60 / scale) / 2); // 比例尺：約 30–60 px
  return (
    <figure style={{ margin: 0 }}>
      <figcaption style={{ fontSize: 13, fontWeight: 600, color: C.text }}>{title}</figcaption>
      <div style={{ fontSize: 12, color: C.sub, minHeight: 18 }} role="status">
        {hover === null ? headline : <>{ui('Turbine', '機組')} {hover + 1}：<b style={{ color: C.text }}>{marks[hover].text}</b></>}
      </div>
      <svg viewBox={`0 0 ${box.w} ${box.h}`} style={{ width: '100%', display: 'block' }} role="img"
        aria-label={ui(`${title}: ${about}`, `${title}：${about}`)}>
        {positions.map((p, i) => (
          <g key={i} tabIndex={0} aria-label={`${i + 1}：${marks[i].text}`} style={{ outline: 'none' }}
            onPointerEnter={() => setHover(i)} onPointerLeave={() => setHover(null)} onFocus={() => setHover(i)} onBlur={() => setHover(null)}>
            <circle cx={x(p[0])} cy={y(p[1])} r={Math.min(radius + 5, radius * 2)} fill="transparent" />
            <circle cx={x(p[0])} cy={y(p[1])} r={radius} fill={marks[i].color}
              stroke={hover === i ? C.text : C.sub} strokeWidth={hover === i ? 2 : 0.5} />
            {marks[i].facing !== undefined && (
              <line x1={x(p[0]) - radius - 4} x2={x(p[0]) + radius + 4} y1={y(p[1])} y2={y(p[1])} stroke={C.text} strokeWidth={2}
                strokeLinecap="round" transform={`rotate(${marks[i].facing} ${x(p[0])} ${y(p[1])})`} pointerEvents="none" />
            )}
            {few && (
              <text x={labels[i].x} y={labels[i].y} textAnchor={labels[i].anchor} fontSize={11} fill={C.sub}>{marks[i].short}</text>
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
          {windFrom !== undefined && (
            <>
              <path d="M18 8v18m-4-6 4 6 4-6" fill="none" strokeWidth={1.5} transform={`rotate(${windFrom} 18 17)`} />
              <text x={34} y={21} fontSize={11} stroke="none">{ui('Wind', '風')}</text>
            </>
          )}
        </g>
      </svg>
    </figure>
  );
};

/** 多發與少發的色階；`dark` 沒給時跟著畫面的深淺色。 */
export const ChangeScale: React.FC<{ max: number; lang: Lang; dark?: boolean }> = ({ max, lang, dark }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const stops = [-1, -0.5, 0, 0.5, 1].map(s => changeColor(s, dark ?? C.isDark)).join(', ');
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, color: C.sub }}>
      {ui('Less', '少發')} {max} kW
      <span aria-hidden style={{ width: 120, height: 10, borderRadius: 4, border: `1px solid ${C.border}`, background: `linear-gradient(90deg, ${stops})` }} />
      {ui('More', '多發')} {max} kW
    </div>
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

/** 有正負號的數字，`−` 用真的減號。四捨五入之後是 0 的不寫正負號。 */
export function signed(value: number, digits = 1): string {
  const text = Math.abs(value).toFixed(digits);
  return Number(text) === 0 ? text : `${value > 0 ? '+' : '−'}${text}`;
}

/** 角度的寫法；從上往下看，順時針為正。 */
export function angleText(angle: number, lang: Lang): string {
  const ui = pick(lang);
  if (angle === 0) return ui('facing the wind', '對準風');
  return angle > 0 ? ui(`${angle}° clockwise`, `順時針 ${angle}°`) : ui(`${-angle}° counter-clockwise`, `逆時針 ${-angle}°`);
}

export interface GainSeries {
  name: string;
  /** 0＝藍、1＝橘（一個引擎一種顏色）。 */
  color: number;
  dashed: boolean;
  /** 每個角度多發多少（%）。 */
  values: number[];
}

/** 轉幾度、整座風場多發多少：每個模型一條線，按一下圖就看那個角度。 */
export const GainChart: React.FC<{ angles: number[]; series: GainSeries[]; angle: number; lang: Lang; onAngle: (angle: number) => void }> = ({ angles, series, angle, lang, onAngle }) => {
  const { C } = useTheme();
  const ui = pick(lang);
  const [hover, setHover] = useState<number | null>(null);
  const box = { w: 720, h: 250, left: 48, right: 14, top: 12, bottom: 38 };
  const all = series.flatMap(s => s.values);
  const top = niceMax(Math.max(...all));
  const bottom = -niceMax(-Math.min(...all));
  const x = (deg: number) => box.left + ((deg - angles[0]) / (angles[angles.length - 1] - angles[0])) * (box.w - box.left - box.right);
  const y = (v: number) => box.top + ((top - v) / (top - bottom)) * (box.h - box.top - box.bottom);
  const at = hover ?? angles.indexOf(angle);

  const nearestAngle = (event: React.MouseEvent<SVGSVGElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    const px = ((event.clientX - rect.left) / rect.width) * box.w;
    return angles.reduce((best, deg, i) => (Math.abs(x(deg) - px) < Math.abs(x(angles[best]) - px) ? i : best), 0);
  };
  const dash = (s: GainSeries) => (s.dashed ? '6 4' : undefined);

  return (
    <figure style={{ margin: 0 }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px 18px', fontSize: 12, color: C.sub, minHeight: 20 }}>
        <b style={{ color: C.text }}>{angleText(angles[at], lang)}</b>
        {series.map(s => (
          <span key={s.name}>
            <svg aria-hidden width={24} height={8} style={{ verticalAlign: 'middle', marginRight: 6 }}>
              <line x1={0} x2={24} y1={4} y2={4} stroke={layoutColor(s.color, C.isDark)} strokeWidth={2.5} strokeDasharray={dash(s)} />
            </svg>
            {s.name} <b style={{ color: C.text, fontVariantNumeric: 'tabular-nums' }}>{signed(s.values[at])} %</b>
          </span>
        ))}
      </div>
      <div style={{ overflowX: 'auto' }}>
        <svg viewBox={`0 0 ${box.w} ${box.h}`} style={{ width: '100%', minWidth: 520, display: 'block', cursor: 'pointer' }} role="img"
          aria-label={ui('Gain of the whole farm by yaw angle', '轉幾度、整座風場多發多少')}
          onPointerMove={event => setHover(nearestAngle(event))} onPointerLeave={() => setHover(null)}
          onClick={event => onAngle(angles[nearestAngle(event)])}>
          {[bottom, 0, top].map(v => (
            <g key={v}>
              <line x1={box.left} x2={box.w - box.right} y1={y(v)} y2={y(v)} stroke={v === 0 ? C.sub : C.border} />
              {(v === 0 || Math.abs(y(v) - y(0)) > 12) && (
                <text x={box.left - 6} y={y(v) + 4} fontSize={11} textAnchor="end" fill={C.sub}>{v === 0 ? '0' : `${v > 0 ? '+' : '−'}${Math.abs(v)}`}%</text>
              )}
            </g>
          ))}
          {angles.filter(deg => deg % 10 === 0).map(deg => (
            <text key={deg} x={x(deg)} y={box.h - 20} fontSize={11} textAnchor="middle" fill={C.sub}>{Math.abs(deg)}°</text>
          ))}
          <text x={box.left} y={box.h - 4} fontSize={11} fill={C.sub}>{ui('← counter-clockwise', '← 逆時針')}</text>
          <text x={box.w - box.right} y={box.h - 4} fontSize={11} textAnchor="end" fill={C.sub}>{ui('clockwise →', '順時針 →')}</text>
          <line x1={x(angles[at])} x2={x(angles[at])} y1={box.top} y2={box.h - box.bottom} stroke={C.sub} strokeDasharray="3 3" />
          {series.map(s => (
            <path key={s.name} d={s.values.map((v, i) => `${i ? 'L' : 'M'}${x(angles[i]).toFixed(1)} ${y(v).toFixed(1)}`).join('')}
              fill="none" stroke={layoutColor(s.color, C.isDark)} strokeWidth={2} strokeLinejoin="round" strokeDasharray={dash(s)} />
          ))}
          {series.map(s => (
            <circle key={s.name} cx={x(angles[at])} cy={y(s.values[at])} r={4.5} fill={layoutColor(s.color, C.isDark)} stroke={C.panel} strokeWidth={2} />
          ))}
        </svg>
      </div>
    </figure>
  );
};
