/**
 * 3D 畫面上每台機組的標籤（WMOM-20261229-01）：顏色＋編號，可以再加幾個字；點了由呼叫端決定做什麼。
 *
 * 位置每一格由 3D 頁的鏡頭算出來，直接改 DOM（不經 React 重畫）；看不到 3D 時停下來。
 */

import React, { useEffect, useRef } from 'react';
import { useTheme } from '../../theme/ThemeProvider';
import type { Farm3DDriver } from './farm3dDriver';

/** 一台機組的標籤，依場址的順序。 */
export interface SceneMark {
  id: string;
  color: string;
  /** 滑鼠停著、螢幕報讀時的說明。 */
  title: string;
  /** 寫在編號後面的字。 */
  note?: string;
  /** 那幾個字用同一個顏色、外框也是（狀態異常）。 */
  loud?: boolean;
}

interface Props {
  driver: Farm3DDriver;
  marks: SceneMark[];
  selected: string | null;
  active: boolean;
  onSelect: (id: string) => void;
}

const SceneLabels: React.FC<Props> = ({ driver, marks, selected, active, onSelect }) => {
  const { C } = useTheme();
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!active) return;
    let frame = 0;
    const place = () => {
      const host = box.current;
      if (host) {
        const spots = driver.labels(host.clientWidth, host.clientHeight);
        Array.from(host.children).forEach((child, index) => {
          const spot = spots[index];
          const style = (child as HTMLElement).style;
          style.visibility = spot?.visible ? 'visible' : 'hidden';
          if (spot?.visible) style.transform = `translate(${spot.x.toFixed(1)}px, ${spot.y.toFixed(1)}px) translate(-50%, -100%)`;
        });
      }
      frame = window.requestAnimationFrame(place);
    };
    place();
    return () => window.cancelAnimationFrame(frame);
  }, [driver, active]);

  return (
    <div ref={box} style={{ position: 'absolute', inset: 0, overflow: 'hidden', pointerEvents: 'none' }}>
      {marks.map(({ id, color, title, note, loud }) => (
        <button
          key={id}
          onClick={() => onSelect(id)}
          aria-label={`${id} ${title}`}
          aria-pressed={selected === id}
          title={title}
          style={{
            position: 'absolute',
            left: 0,
            top: 0,
            visibility: 'hidden',
            pointerEvents: 'auto',
            display: 'inline-flex',
            alignItems: 'center',
            gap: 5,
            padding: '3px 8px',
            borderRadius: 999,
            border: `1px solid ${selected === id || loud ? color : C.border}`,
            background: C.panel,
            color: C.text,
            font: 'inherit',
            fontSize: 11,
            fontWeight: 600,
            whiteSpace: 'nowrap',
            cursor: 'pointer',
          }}
        >
          <span aria-hidden style={{ width: 8, height: 8, borderRadius: '50%', background: color }} />
          {id}
          {note && <span style={{ color: loud ? color : C.text, fontVariantNumeric: 'tabular-nums' }}>{note}</span>}
        </button>
      ))}
    </div>
  );
};

export default SceneLabels;
