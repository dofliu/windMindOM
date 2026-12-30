/**
 * 點了 3D 畫面上的機組之後的卡片（WMOM-20261229-01）：現在的讀值、成立中的事件碼、還沒結案的工單與出發前準備卡。
 *
 * 只放每個登入者都看得到的東西；細節與操作在原本的頁面做，這裡給連結。
 */

import React, { useState } from 'react';
import { Btn, StatusPill } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import { BriefingCard } from '../workflow/BriefingCard';
import type { SceneTurbine } from '../../services/farm3dService';
import type { WorkOrderResponse, WorkOrderStatus } from '../../services/workOrderService';
import { stateColor, stateName, type Lang } from './sceneState';

const ORDER_STATUS: Record<WorkOrderStatus, [string, string]> = {
  draft: ['Created', '已開單'],
  dispatched: ['Dispatched', '已派工'],
  in_progress: ['In progress', '施工中'],
  awaiting_signoff: ['Awaiting sign-off', '等待簽核'],
  closed: ['Closed', '已結案'],
  cancelled: ['Cancelled', '已取消'],
  reopened: ['Reopened', '重開'],
};

interface Props {
  turbine: SceneTurbine;
  /** 場址上的編號（3D 頁的場址資料）。 */
  siteName: string;
  orders: WorkOrderResponse[];
  farmId: string;
  lang: Lang;
  onOpenTurbine: (turbineId: string) => void;
  onOpenOrders: () => void;
}

const number = (value: number | null, digits: number): string => (value === null ? '—' : value.toFixed(digits));

const TurbinePanel: React.FC<Props> = ({ turbine, siteName, orders, farmId, lang, onOpenTurbine, onOpenOrders }) => {
  const { C } = useTheme();
  const [openOrder, setOpenOrder] = useState<string | null>(null);
  const ui = (en: string, zh: string) => (lang === 'zh' ? zh : en);
  const readings: [string, string, string][] = [
    [ui('Wind speed', '風速'), number(turbine.wind_m_s, 1), 'm/s'],
    [ui('Power', '功率'), number(turbine.power_mw, 2), 'MW'],
    [ui('Rotor speed', '轉速'), number(turbine.rotor_rpm, 1), 'rpm'],
    [ui('Blade pitch', '葉片角'), number(turbine.pitch_deg, 1), '°'],
    [ui('Wind from', '風向'), number(turbine.wind_from_deg, 0), '°'],
    [ui('Nacelle faces', '機艙方向'), number(turbine.heading_deg, 0), '°'],
  ];
  const heading: React.CSSProperties = { margin: '18px 0 8px', fontSize: 13, fontWeight: 600, color: C.sub };

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'baseline', gap: 8, flexWrap: 'wrap' }}>
        <h2 style={{ margin: 0, fontSize: 20, color: C.text }}>{turbine.turbine_id}</h2>
        {siteName && <span style={{ fontSize: 13, color: C.sub }}>{ui('site no. ', '場址編號 ')}{siteName}</span>}
        <span style={{ fontSize: 13, fontWeight: 600, color: stateColor(turbine.state, C) }}>
          ● {stateName(turbine.state, lang)}
        </span>
      </div>

      <dl style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '10px 14px', margin: '14px 0 0' }}>
        {readings.map(([label, value, unit]) => (
          <div key={label}>
            <dt style={{ fontSize: 12, color: C.sub }}>{label}</dt>
            <dd style={{ margin: 0, fontSize: 17, fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}>
              {value} <small style={{ fontSize: 12, fontWeight: 400, color: C.sub }}>{unit}</small>
            </dd>
          </div>
        ))}
      </dl>

      <h3 style={heading}>{ui('Active PLC codes', '成立中的 PLC 事件碼')}</h3>
      {turbine.codes.length === 0 ? (
        <div style={{ fontSize: 13, color: C.sub }}>{ui('None', '沒有')}</div>
      ) : (
        <ul style={{ margin: 0, padding: 0, listStyle: 'none', display: 'grid', gap: 6 }}>
          {turbine.codes.map(code => (
            <li key={`${code.level}-${code.code}`} style={{ fontSize: 13, display: 'flex', gap: 8, alignItems: 'baseline' }}>
              <StatusPill tone={code.level === 'A' ? 'amber' : 'danger'}>
                {code.level === 'A' ? ui('Alarm', '警報') : ui('Trip', '跳機')}
              </StatusPill>
              <b style={{ fontVariantNumeric: 'tabular-nums' }}>{String(code.code).padStart(3, '0')}</b>
              <span>{code.text ?? ''}</span>
            </li>
          ))}
        </ul>
      )}

      <h3 style={heading}>{ui('Open work orders', '還沒結案的工單')}</h3>
      {orders.length === 0 ? (
        <div style={{ fontSize: 13, color: C.sub }}>{ui('None', '沒有')}</div>
      ) : (
        orders.map(order => (
          <div key={order.id} style={{ borderTop: `1px solid ${C.border}`, padding: '8px 0' }}>
            <div style={{ display: 'flex', gap: 8, alignItems: 'baseline', flexWrap: 'wrap', fontSize: 13 }}>
              <b>{order.business_key}</b>
              <span style={{ color: C.sub }}>{(ORDER_STATUS[order.status] ?? [order.status, order.status])[lang === 'zh' ? 1 : 0]}</span>
              <Btn
                size="sm"
                variant="ghost"
                onClick={() => setOpenOrder(openOrder === order.id ? null : order.id)}
                ariaPressed={openOrder === order.id}
              >
                {ui('Briefing card', '出發前準備卡')}
              </Btn>
            </div>
            <div style={{ fontSize: 13, marginTop: 4 }}>{order.title}</div>
            {openOrder === order.id && (
              <div style={{ marginTop: 8 }}>
                <BriefingCard workOrderId={order.id} farmId={farmId} lang={lang} />
              </div>
            )}
          </div>
        ))
      )}

      <div style={{ display: 'flex', gap: 8, marginTop: 18, flexWrap: 'wrap' }}>
        <Btn variant="primary" onClick={() => onOpenTurbine(turbine.turbine_id)}>{ui('Turbine details', '風機細節')}</Btn>
        <Btn onClick={onOpenOrders}>{ui('Work orders', '工單管理')}</Btn>
      </div>
    </div>
  );
};

export default TurbinePanel;
