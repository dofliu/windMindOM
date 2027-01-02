/**
 * Logo / NavIcon — 改版後的 sidebar 圖示。
 * 全部 stroke 走 currentColor，外部用 color prop 控制即可（保留 hex 例外只給 chart）。
 */

import React from 'react';

export const Logo: React.FC<{ color?: string; size?: number }> = ({ color = 'currentColor', size = 18 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden>
    <circle cx="12" cy="12" r="2.5" fill={color} />
    <ellipse cx="12" cy="6" rx="1.6" ry="5" fill={color} />
    <ellipse cx="12" cy="6" rx="1.6" ry="5" fill={color} transform="rotate(120 12 12)" />
    <ellipse cx="12" cy="6" rx="1.6" ry="5" fill={color} transform="rotate(240 12 12)" />
  </svg>
);

export type NavIconId =
  | 'farm3d'
  | 'overview'
  | 'turbine'
  | 'maintenance'
  | 'workflow'
  | 'cost'
  | 'reports'
  | 'operations'
  | 'research'
  | 'history'
  | 'field'
  | 'faults'
  | 'scenario'
  | 'tour'
  | 'settings';

export const NavIcon: React.FC<{ id: NavIconId; color?: string; size?: number }> = ({
  id,
  color = 'currentColor',
  size = 18,
}) => {
  const stroke = color;
  const common = { stroke, strokeWidth: 1.6, fill: 'none' } as const;
  const cap = { ...common, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const };
  const m: Record<NavIconId, React.ReactNode> = {
    farm3d: (
      <g {...cap}>
        <path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z" />
        <path d="M4 7.5l8 4.5 8-4.5M12 12v9" />
      </g>
    ),
    overview: (
      <g {...common}>
        <rect x="3" y="3" width="7" height="7" rx="1" />
        <rect x="14" y="3" width="7" height="7" rx="1" />
        <rect x="3" y="14" width="7" height="7" rx="1" />
        <rect x="14" y="14" width="7" height="7" rx="1" />
      </g>
    ),
    turbine: (
      <g {...common}>
        <circle cx="12" cy="9" r="2" />
        <path d="M12 11v10M12 9V3M12 9l5-3M12 9l-5-3" />
      </g>
    ),
    maintenance: (
      <g {...cap}>
        <path d="M14 4l-3 3 5 5 3-3a3.5 3.5 0 1 0-5-5z" />
        <path d="M11 7L4 14l3 3 7-7" />
      </g>
    ),
    workflow: (
      <g {...cap}>
        <rect x="3" y="6" width="18" height="14" rx="2" />
        <path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" />
        <path d="M3 12h18" />
        <path d="M12 12v2" />
      </g>
    ),
    cost: (
      <g {...cap}>
        <path d="M12 4v16M8 8h6a2 2 0 1 1 0 4H10a2 2 0 1 0 0 4h7" />
      </g>
    ),
    reports: (
      <g {...cap}>
        {/* document outline */}
        <path d="M6 3h9l4 4v14a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z" />
        <path d="M14 3v5h5" />
        {/* mini bar chart inside */}
        <path d="M9 17v-3M12 17v-6M15 17v-4" />
      </g>
    ),
    operations: (
      // 儀表：仿真風場自己運轉時的收支、可用率與自動運轉設定（WMOM-20261127-01）
      <g {...cap}>
        <path d="M4 16a8 8 0 1 1 16 0" />
        <path d="M12 16l4-5" />
        <path d="M4 20h16" />
      </g>
    ),
    research: (
      // 風機後面的尾流：研究台的試算（WMOM-20270102-01）
      <g {...cap}>
        <path d="M5 4v16" />
        <path d="M9 8c3-2 4 2 7 0 1.5-1 2.5-1 4 0M9 12c3-2 4 2 7 0 1.5-1 2.5-1 4 0M9 16c3-2 4 2 7 0 1.5-1 2.5-1 4 0" />
      </g>
    ),
    tour: (
      <g {...cap}>
        <circle cx="12" cy="12" r="9" />
        <path d="M10 8.5l5.5 3.5-5.5 3.5z" />
      </g>
    ),
    history: (
      <g {...cap}>
        <circle cx="12" cy="12" r="8" />
        <path d="M12 7v5l3 2" />
      </g>
    ),
    field: (
      // 手機 + 放大鏡：現場 mobile 知識查詢。
      <g {...cap}>
        <rect x="5" y="3" width="9" height="18" rx="2" />
        <path d="M5 17h9" />
        <circle cx="17" cy="9" r="2.5" />
        <path d="M19 11l2 2" />
      </g>
    ),
    faults: (
      <g {...cap}>
        <path d="M12 3l9 16H3z" />
        <path d="M12 10v4M12 17h.01" />
      </g>
    ),
    scenario: (
      // 燒瓶：情境批次生成（設定風況/時長/故障 → 一次產出可重現資料集）。
      <g {...cap}>
        <path d="M9 3h6M10 3v6l-5 8.5A2 2 0 0 0 6.7 21h10.6a2 2 0 0 0 1.7-3.5L14 9V3" />
        <path d="M7.5 14h9" />
      </g>
    ),
    settings: (
      <g {...cap}>
        <circle cx="12" cy="12" r="3" />
        <path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 0 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 0 1-4 0v-.1A1.7 1.7 0 0 0 9 19.4a1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 0 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 0 1 0-4h.1A1.7 1.7 0 0 0 4.6 9a1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 0 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9A1.7 1.7 0 0 0 10 3.1V3a2 2 0 0 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 0 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 0 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z" />
      </g>
    ),
  };
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden>
      {m[id]}
    </svg>
  );
};

export default Logo;
