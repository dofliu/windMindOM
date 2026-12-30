/**
 * 3D 畫面上每台機組的標籤（WMOM-20261229-01）：編號＋狀態顏色，點了開機組卡片。
 *
 * 位置每一格由 3D 頁的鏡頭算出來，直接改 DOM（不經 React 重畫）；看不到 3D 時停下來。
 */

import React, { useEffect, useRef } from 'react';
import { useTheme } from '../../theme/ThemeProvider';
import type { SceneTurbine } from '../../services/farm3dService';
import type { Farm3DDriver } from './farm3dDriver';
import { stateColor, stateName, type Lang } from './sceneState';

interface Props {
  driver: Farm3DDriver;
  turbines: SceneTurbine[];
  selected: string | null;
  active: boolean;
  lang: Lang;
  onSelect: (turbineId: string) => void;
}

const SceneLabels: React.FC<Props> = ({ driver, turbines, selected, active, lang, onSelect }) => {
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
      {turbines.map(t => {
        const color = stateColor(t.state, C);
        const loud = t.state !== 'run' && t.state !== 'wait'; // 停著的都寫出原因：電網、強風、操作員不是機組的問題
        return (
          <button
            key={t.turbine_id}
            onClick={() => onSelect(t.turbine_id)}
            aria-label={`${t.turbine_id} ${stateName(t.state, lang)}`}
            aria-pressed={selected === t.turbine_id}
            title={stateName(t.state, lang)}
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
              border: `1px solid ${selected === t.turbine_id || loud ? color : C.border}`,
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
            {t.turbine_id}
            {loud && <span style={{ color, fontWeight: 600 }}>{stateName(t.state, lang)}</span>}
          </button>
        );
      })}
    </div>
  );
};

export default SceneLabels;
