/**
 * 運維模式要的即時資料（WMOM-20261229-01）：每 2 秒一次機組的樣子、每 5 秒一次還沒結案的工單。
 *
 * 上一次還沒回來就不送下一次；關著的時候（別的模式、切到別的頁面）不送。
 */

import { useEffect, useRef, useState } from 'react';
import { fetchScene, type SceneSnapshot } from '../../services/farm3dService';
import { workOrderApi, type WorkOrderResponse } from '../../services/workOrderService';
import { sceneChanges, type SceneLogEntry } from './sceneState';

export const SCENE_INTERVAL_MS = 2000;
export const ORDER_INTERVAL_MS = 5000;
const LOG_LENGTH = 100;

export interface LiveScene {
  scene: SceneSnapshot | null;
  orders: WorkOrderResponse[];
  /** 狀態的變化，新的在前（從打開這一頁開始記）。 */
  log: SceneLogEntry[];
  /** 最近一次讀取失敗的訊息；讀到就清掉。 */
  error: string | null;
}

/** 一直重複做一件事：做完才等下一次。回傳停止的函式。 */
function repeat(task: () => Promise<void>, every: number): () => void {
  let stopped = false;
  let timer = 0;
  const run = async () => {
    await task();
    if (!stopped) timer = window.setTimeout(run, every);
  };
  void run();
  return () => {
    stopped = true;
    window.clearTimeout(timer);
  };
}

export function useLiveScene(enabled: boolean): LiveScene {
  const [scene, setScene] = useState<SceneSnapshot | null>(null);
  const [orders, setOrders] = useState<WorkOrderResponse[]>([]);
  const [log, setLog] = useState<SceneLogEntry[]>([]);
  const [error, setError] = useState<string | null>(null);
  const last = useRef<SceneSnapshot | null>(null);

  useEffect(() => {
    if (!enabled) return;
    let stopped = false;
    const stop = repeat(async () => {
      try {
        const now = await fetchScene();
        if (stopped) return;
        const before = last.current;
        const sameFarm = before?.farm_id === now.farm_id;
        if (now.live) {
          const changes = sceneChanges(sameFarm ? before : null, now);
          if (!sameFarm) setLog(changes);
          else if (changes.length) setLog(entries => [...changes, ...entries].slice(0, LOG_LENGTH));
          last.current = now;
        }
        setScene(now);
        setError(null);
      } catch (err) {
        if (!stopped) setError(err instanceof Error ? err.message : String(err));
      }
    }, SCENE_INTERVAL_MS);
    return () => {
      stopped = true;
      stop();
    };
  }, [enabled]);

  const farmId = scene?.live ? scene.farm_id : null;
  useEffect(() => {
    if (!enabled || !farmId) return;
    let stopped = false;
    const stop = repeat(async () => {
      try {
        const list = await workOrderApi.list({ farm_id: farmId, only_open: true, limit: 200 });
        if (!stopped) setOrders(list.items);
      } catch {
        /* 工單讀不到時維持上一次的；機組資料那一邊會顯示連線問題 */
      }
    }, ORDER_INTERVAL_MS);
    return () => {
      stopped = true;
      stop();
    };
  }, [enabled, farmId]);

  return { scene, orders, log, error };
}
