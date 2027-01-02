/**
 * 3D 入口（WMOM-20261229-01，DEC-20261223-01 / DEC-20261229-01）：同一個 3D 場址，三種模式。
 *
 *   - 運維：目前的風場現在的樣子——每台機組自己的轉速、葉片角、機艙方向、狀態，點機組看讀值、事件碼、工單
 *   - 開發：3D 頁自己的建造流程與作業關卡
 *   - 研究：3D 頁自己的尾流研究（用場址資料附的示範風況），或研究台的一次結果（每台依少發多少上色）
 *
 * 3D 頁放在內嵌框裡，由 `Farm3DDriver` 操作。切到別的頁面時這個元件留著（`active` 是 false）、停止繪圖與讀資料，
 * 回來不用重新載入。
 */

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Btn, StatusPill } from '../ui';
import { useTheme } from '../../theme/ThemeProvider';
import { PAGE_BASE, fetchSitePack, requestPagePass, type Farm3DStatus } from '../../services/farm3dService';
import type { SceneResult } from '../../services/researchService';
import { Farm3DDriver, type PageWindow, type SitePack } from './farm3dDriver';
import ResultLegend from './ResultLegend';
import SceneLabels from './SceneLabels';
import SiteFarmPanel from './SiteFarmPanel';
import TurbinePanel from './TurbinePanel';
import { resultMarks, sceneHeads, sceneWind } from './sceneResult';
import { liveMarks, sceneTotals, shortTime, stateColor, stateName, vanTarget, type Lang } from './sceneState';
import { useLiveScene } from './useLiveScene';

export type Farm3DMode = 'dev' | 'om' | 'lab';

export interface Farm3DPanel {
  id: string;
  /** 在哪一種模式出現。 */
  mode: Farm3DMode;
  label: string;
  node: React.ReactNode;
}

interface Props {
  lang: Lang;
  /** 正在看這一頁；false＝藏起來、停止繪圖與讀資料。 */
  active: boolean;
  status: Farm3DStatus;
  farmName: string;
  /** 打開時的模式（還沒選資料來源時從開發模式開始）。 */
  initialMode?: Farm3DMode;
  /** 可以建立風場（主管、管理員，或不要求登入的伺服器）。 */
  canCreateFarm: boolean;
  /** 從 3D 直接打開的既有頁面（呼叫端已依角色挑過）。 */
  panels: Farm3DPanel[];
  /** 研究台要畫在風機上的那一次結果（排列已確認是這個場址）；給了就切到研究模式。 */
  result?: SceneResult | null;
  /** 換一個模型；`null`＝不看了。 */
  onResult?: (result: SceneResult | null) => void;
  onOpenTurbine: (turbineId: string) => void;
  onOpenOrders: () => void;
  /** 3D 打不開時改看原本的總覽。 */
  onOpenOverview: () => void;
}

const LOAD_TIMEOUT_MS = 90_000;
export const BENCH_PANEL = 'research'; // 研究台在 `panels` 裡的 id：從 3D 回到那次結果時打開它
const PASS_RENEW_MS = 30 * 60_000; // 通行證一小時到期；3D 頁有些檔案用到時才載入
const MODES: [Farm3DMode, string, string][] = [
  ['dev', 'Development', '開發'],
  ['om', 'Operations', '運維'],
  ['lab', 'Research', '研究'],
];

/** 換一張新的通行證；換不到就用手上的（登入真的失效時，讀即時資料那邊會處理）。 */
const renewPass = (): Promise<void> => requestPagePass().catch(() => {});

const Farm3DView: React.FC<Props> = ({
  lang,
  active,
  status,
  farmName,
  initialMode = 'om',
  canCreateFarm,
  panels,
  result = null,
  onResult,
  onOpenTurbine,
  onOpenOrders,
  onOpenOverview,
}) => {
  const { C } = useTheme();
  const ui = (en: string, zh: string) => (lang === 'zh' ? zh : en);
  const frame = useRef<HTMLIFrameElement>(null);
  const [mode, setMode] = useState<Farm3DMode>(initialMode);
  const [attempt, setAttempt] = useState(0);
  const [pageUrl, setPageUrl] = useState<string | null>(null);
  const [driver, setDriver] = useState<Farm3DDriver | null>(null);
  const [liveReady, setLiveReady] = useState(false);
  const [resultReady, setResultReady] = useState(false);
  const [failure, setProblem] = useState<string | null>(null);
  const modelChanged = useRef(false); // 說明卡換了模型：還是同一次結果，打開的研究台不收
  const [side, setSide] = useState<string | null>(null); // 'turbine'、'log' 或 panels 的 id
  const [selected, setSelected] = useState<string | null>(null);

  // ── 載入 3D 頁：換通行證 → 內嵌框載入 → 等場景建好 → 檢查要用的名字都在 ──
  useEffect(() => {
    if (!status.site_pack || status.outdated) return;
    let cancelled = false;
    let timer = 0;
    const sitePack = status.site_pack;
    const load = async () => {
      await requestPagePass();
      const pack = await fetchSitePack<SitePack>(sitePack);
      if (cancelled) return;
      setPageUrl(`${PAGE_BASE}index.html`);
      const until = Date.now() + LOAD_TIMEOUT_MS;
      const check = () => {
        const win = frame.current?.contentWindow as PageWindow | null | undefined;
        if (Farm3DDriver.isReady(win)) {
          const missing = Farm3DDriver.missingNames(win);
          if (missing.length) {
            console.error('[farm3d] missing', missing);
            setProblem(
              ui(
                'The 3D page has changed and this version cannot drive it. Import the page again.',
                `3D 頁改版了，少了連接程式要用的 ${missing.slice(0, 3).join('、')}。請重新匯入 3D 頁。`,
              ),
            );
          } else setDriver(new Farm3DDriver(win, pack));
        } else if (Date.now() > until) {
          setProblem(
            ui(
              'The 3D page did not finish loading. Check that hardware acceleration is on in this browser.',
              '3D 畫面載入太久。請確認瀏覽器有開啟硬體加速（圖形加速）。',
            ),
          );
        } else timer = window.setTimeout(check, 200);
      };
      check();
    };
    load().catch(err => {
      if (!cancelled) setProblem(err instanceof Error ? err.message : String(err));
    });
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
    // 語系只影響錯誤訊息，換語系不該重新載入
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status.site_pack, status.outdated, attempt]);

  const problem = status.outdated
    ? ui(
        'The 3D page was imported with an older version of the import tool. Run tools/import_farm3d_page.py again.',
        '3D 頁是用舊版的匯入工具整理的，請再執行一次 tools/import_farm3d_page.py。',
      )
    : failure;

  const retry = () => {
    setProblem(null);
    setDriver(null);
    setLiveReady(false);
    setResultReady(false);
    setPageUrl(null);
    setAttempt(n => n + 1);
  };

  // ── 模式 ──
  useEffect(() => {
    const sameRun = modelChanged.current;
    modelChanged.current = false;
    if (!result || sameRun) return;
    setMode('lab');
    setSide(null); // 右邊的研究台會蓋住半座風場
  }, [result]);
  const changeShown = (change: { model?: string; angle?: number }) => {
    if (!result) return;
    modelChanged.current = true;
    onResult?.({ ...result, ...change });
  };
  const labRun = mode === 'lab' && result ? `${result.run.id}/${result.farm}` : null; // 只換模型、換角度時場景不必重來
  useEffect(() => {
    if (!driver) return;
    let current = true;
    setLiveReady(false);
    setResultReady(false);
    const go = async () => {
      if (mode !== 'dev') await renewPass(); // 換模式時 3D 頁才去抓周邊地理
      if (!current) return;
      if (mode === 'dev') driver.showDevelopment();
      else if (mode === 'lab' && result) {
        if ((await driver.startResult(sceneWind(result))) && current) setResultReady(true);
      } else if (mode === 'lab') await driver.startResearch();
      else if ((await driver.startLive(farmName)) && current) setLiveReady(true);
    };
    go().catch(err => {
      if (current) setProblem(err instanceof Error ? err.message : String(err));
    });
    return () => {
      current = false;
    };
    // 風場改名不必重來（名稱只用在 3D 頁裡看不到的地方）；結果換了哪一次看 labRun
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [driver, mode, labRun]);

  /** 按上面的模式：正在看的結果也收掉（在研究模式再按一次「研究」＝回到 3D 頁自己的尾流研究）。 */
  const pickMode = (next: Farm3DMode) => {
    setMode(next);
    if (result) onResult?.(null);
  };

  useEffect(() => {
    if (!driver || !active) return;
    const timer = window.setInterval(renewPass, PASS_RENEW_MS);
    return () => window.clearInterval(timer);
  }, [driver, active]);

  useEffect(() => driver?.setLanguage(lang), [driver, lang]);
  useEffect(() => driver?.setVisible(active), [driver, active]);

  // ── 即時資料 ──
  const { scene, orders, log, error } = useLiveScene(active && mode === 'om');
  // 場址對不對得上看每次讀值帶的，不看打開時查的那一次：別人切換風場時，下一次讀值就停
  const matches = scene ? scene.farm_matches : status.farm_matches;
  const showLive = liveReady && matches && scene?.live === true;
  const turbines = showLive ? scene.turbines : [];
  useEffect(() => {
    if (!driver || !liveReady) return;
    if (showLive) driver.feed(scene);
    else driver.clearLive();
  }, [driver, liveReady, showLive, scene]);
  const van = showLive ? vanTarget(orders, turbines) : null;
  useEffect(() => {
    if (driver && liveReady) driver.sendVan(van);
  }, [driver, liveReady, van]);

  // ── 研究台的結果 ──
  const shownResult = resultReady && mode === 'lab' ? result : null;
  const painted = useMemo(() => (shownResult ? resultMarks(shownResult, lang) : []), [shownResult, lang]);
  useEffect(() => {
    if (driver && painted.length > 0) driver.paint(painted.map(mark => mark.color));
  }, [driver, painted]);
  useEffect(() => {
    if (driver && shownResult) driver.face(sceneHeads(shownResult), sceneWind(shownResult).speed);
  }, [driver, shownResult]);

  const select = useCallback(
    (turbineId: string) => {
      setSelected(turbineId);
      setSide('turbine');
      const index = turbines.findIndex(t => t.turbine_id === turbineId);
      if (index >= 0) driver?.lookAt(index);
    },
    [driver, turbines],
  );

  const showWholeFarm = () => {
    setSide(null); // 右邊的卡片會蓋住半座風場
    driver?.overview();
  };

  const totals = sceneTotals(turbines);
  const chosen = turbines.find(t => t.turbine_id === selected) ?? null;
  const shownPanels = panels.filter(p => p.mode === mode);
  const panel = shownPanels.find(p => p.id === side) ?? null;
  const sideOpen = active && (panel !== null || (mode === 'om' && ((side === 'turbine' && chosen !== null) || side === 'log')));

  const paused =
    mode !== 'om' || !liveReady || showLive || !matches
      ? null
      : error !== null
        ? null
        : ui('No live farm right now (no source selected, or a scenario is being generated).',
            '現在沒有即時的風場：還沒選資料來源，或正在產生情境。');

  const panelButtons = shownPanels.map(p => (
    <Btn key={p.id} size="sm" variant={side === p.id ? 'primary' : 'secondary'} ariaPressed={side === p.id} onClick={() => setSide(side === p.id ? null : p.id)}>
      {p.label}
    </Btn>
  ));

  const figure = (label: string, value: string, unit = '') => (
    <span style={{ fontSize: 12, color: C.sub, whiteSpace: 'nowrap' }}>
      {label}{' '}
      <b style={{ fontSize: 15, color: C.text, fontVariantNumeric: 'tabular-nums' }}>{value}</b> {unit}
    </span>
  );

  return (
    <div
      hidden={!active}
      style={{ display: active ? 'flex' : 'none', flexDirection: 'column', height: '100vh', overflow: 'hidden' }}
    >
      <header
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px 16px',
          flexWrap: 'wrap',
          padding: '8px 16px',
          background: C.panel,
          borderBottom: `1px solid ${C.border}`,
        }}
      >
        <div role="group" aria-label={ui('Mode', '模式')} style={{ display: 'flex', gap: 4 }}>
          {MODES.map(([id, en, zh]) => (
            <Btn key={id} size="sm" variant={mode === id ? 'primary' : 'ghost'} ariaPressed={mode === id} onClick={() => pickMode(id)}>
              {ui(en, zh)}
            </Btn>
          ))}
        </div>
        {mode === 'om' && (
          <>
            <b style={{ fontSize: 14, color: C.text }}>{farmName}</b>
            {showLive && (
              <>
                <StatusPill tone="info">{ui('Simulated farm', '模擬風場')}</StatusPill>
                {figure(ui('Farm time', '風場時間'), shortTime(scene.local_time))}
                {figure(ui('Wind', '平均風速'), totals.wind === null ? '—' : totals.wind.toFixed(1), 'm/s')}
                {figure(ui('Power', '發電'), totals.power.toFixed(1), 'MW')}
                {figure(ui('Producing', '發電中'), `${totals.producing}/${turbines.length}`, ui('', '台'))}
              </>
            )}
            <span style={{ flex: 1 }} />
            <Btn size="sm" onClick={showWholeFarm} disabled={!liveReady}>{ui('Whole farm', '全景')}</Btn>
            <Btn size="sm" variant={side === 'log' ? 'primary' : 'secondary'} ariaPressed={side === 'log'} onClick={() => setSide(side === 'log' ? null : 'log')}>
              {ui('Changes', '狀態變化')}
            </Btn>
            {panelButtons}
          </>
        )}
        {mode === 'dev' && (
          <span style={{ fontSize: 13, color: C.sub }}>
            {ui('How a wind farm is built and serviced, step by step (teaching scenes).', '風場怎麼建造、怎麼維修的分步示範（教學用，不是目前的風場）。')}
          </span>
        )}
        {mode === 'lab' && (
          <span style={{ fontSize: 13, color: C.sub }}>
            {result?.run.result?.yaw
              ? ui('A yaw study from the research bench: blue turbines produce more, red ones less than with everyone facing the wind — not the live farm.',
                '研究台的偏航試算畫在風機上：和全部對準風比，藍色多發、紅色少發。不是現在的風場。')
              : result
              ? ui('A result from the research bench, painted on the turbines: the darker, the more energy lost to wakes — not the live farm.',
                '研究台的計算結果畫在風機上：顏色越深，因為尾流少發越多。不是現在的風場。')
              : ui('Wake study on this site, using the demonstration wind that came with the 3D page — not the live farm.',
                '這個場址的尾流研究，用的是 3D 頁附的示範風況，不是現在的風場。')}
          </span>
        )}
        {mode === 'lab' && shownPanels.length > 0 && <><span style={{ flex: 1 }} />{panelButtons}</>}
      </header>

      <div style={{ position: 'relative', flex: 1, minHeight: 0, background: C.bg }}>
        {pageUrl && !problem && (
          <iframe
            ref={frame}
            key={attempt}
            src={pageUrl}
            title={ui('3D wind farm', '3D 風場')}
            style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', border: 0 }}
          />
        )}

        {driver && showLive && !problem && (
          <SceneLabels driver={driver} marks={liveMarks(turbines, lang, C)} selected={selected} active={active} onSelect={select} />
        )}
        {driver && shownResult && !problem && (
          <>
            <SceneLabels driver={driver} marks={painted} selected={null} active={active} onSelect={id => driver.lookAt(Number(id) - 1)} />
            <ResultLegend
              driver={driver}
              active={active}
              result={shownResult}
              lang={lang}
              onChange={changeShown}
              onBack={() => setSide(BENCH_PANEL)}
              onOverview={showWholeFarm}
              onClose={() => onResult?.(null)}
            />
          </>
        )}

        {(mode === 'om' || shownResult) && driver && !problem && (
          <small style={{ position: 'absolute', left: 8, bottom: 6, padding: '2px 8px', borderRadius: 6, background: C.panel, color: C.sub, fontSize: 11 }}>
            {ui('Surroundings: © OpenStreetMap contributors (ODbL)', '周邊地理：© OpenStreetMap 貢獻者（ODbL）')}
          </small>
        )}

        {problem ? (
          <div role="alert" style={{ position: 'absolute', inset: 0, display: 'grid', placeItems: 'center', padding: 24 }}>
            <div style={{ maxWidth: 480, fontSize: 14, color: C.text, lineHeight: 1.7 }}>
              <h2 style={{ margin: '0 0 8px', fontSize: 18 }}>{ui('The 3D view cannot be opened', '3D 畫面打不開')}</h2>
              <p style={{ margin: '0 0 16px' }}>{problem}</p>
              <div style={{ display: 'flex', gap: 8 }}>
                <Btn variant="primary" onClick={onOpenOverview}>{ui('Farm overview', '看風場總覽')}</Btn>
                <Btn onClick={retry}>{ui('Try again', '再試一次')}</Btn>
              </div>
            </div>
          </div>
        ) : (
          !driver && (
            <div role="status" style={{ position: 'absolute', left: 16, bottom: 16, padding: '6px 12px', borderRadius: 8, background: C.panel, color: C.sub, fontSize: 13 }}>
              {ui('Loading the 3D view…', '3D 畫面載入中…')}
            </div>
          )
        )}

        {mode === 'om' && !problem && (error || paused) && (
          <div role="status" style={{ position: 'absolute', top: 12, left: 16, maxWidth: 520, padding: '8px 14px', borderRadius: 8, background: C.amberSoft, border: `1px solid ${C.amber}`, color: C.text, fontSize: 13 }}>
            {error ? ui(`Live data stopped: ${error}`, `即時資料讀不到，畫面停在上一刻：${error}`) : paused}
          </div>
        )}

        {mode === 'om' && !problem && driver && !matches && (
          <SiteFarmPanel status={status} canCreate={canCreateFarm} lang={lang} onCreated={() => window.location.reload()} />
        )}

        {sideOpen && (
          <aside
            style={{
              position: 'absolute',
              top: 12,
              right: 12,
              bottom: 12,
              width: panel ? 'min(720px, 62%)' : 'min(400px, 90%)',
              overflow: 'auto',
              padding: 18,
              borderRadius: 12,
              background: panel ? C.bg : C.panel,
              color: C.text,
              border: `1px solid ${C.border}`,
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: -8 }}>
              <Btn size="sm" variant="ghost" onClick={() => setSide(null)}>{ui('Close', '關閉')}</Btn>
            </div>
            {panel?.node}
            {!panel && side === 'turbine' && chosen && scene?.farm_id && (
              <TurbinePanel
                key={chosen.turbine_id}
                turbine={chosen}
                siteName={driver?.siteName(turbines.indexOf(chosen)) ?? ''}
                orders={orders.filter(o => o.turbine_id === chosen.turbine_id)}
                farmId={scene.farm_id}
                lang={lang}
                onOpenTurbine={onOpenTurbine}
                onOpenOrders={onOpenOrders}
              />
            )}
            {!panel && side === 'log' && (
              <>
                <h2 style={{ margin: '0 0 10px', fontSize: 16 }}>{ui('State changes since opening', '打開這一頁之後的狀態變化')}</h2>
                {log.length === 0 && <div style={{ fontSize: 13, color: C.sub }}>{ui('Nothing yet', '還沒有')}</div>}
                <ul style={{ margin: 0, padding: 0, listStyle: 'none' }}>
                  {log.map(entry => (
                    <li key={entry.key} style={{ borderTop: `1px solid ${C.border}` }}>
                      <button
                        onClick={() => select(entry.turbineId)}
                        style={{ display: 'flex', gap: 10, width: '100%', padding: '8px 0', border: 0, background: 'none', color: C.text, font: 'inherit', fontSize: 13, textAlign: 'left', cursor: 'pointer' }}
                      >
                        <span style={{ color: C.sub, fontVariantNumeric: 'tabular-nums' }}>{shortTime(entry.localTime)}</span>
                        <b>{entry.turbineId}</b>
                        <span style={{ color: stateColor(entry.state, C) }}>{stateName(entry.state, lang)}</span>
                        <span>{entry.codes.map(c => String(c).padStart(3, '0')).join('、')}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              </>
            )}
          </aside>
        )}
      </div>
    </div>
  );
};

export default Farm3DView;
