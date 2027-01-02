/**
 * 研究台的一次結果畫在 3D 的風機上（WMOM-20270102-04）：每台少發多少 → 顏色與標籤，這次的風 → 畫面上的風。
 */

import type { SceneResult } from '../../services/researchService';
import { lossColor, lossMax } from '../research/charts';
import type { SceneWind } from './farm3dDriver';
import type { SceneMark } from './SceneLabels';
import type { Lang } from './sceneState';

const SHOWN_SPEED = 9; // 全年的結果沒有一個風速：風機照常轉就好（m/s）

/** 這一個模型的答案；沒有結果時是 `null`。 */
export function chosenModel({ run, farm, model }: SceneResult) {
  const models = run.result?.farms[farm]?.models ?? [];
  return models.find(m => m.id === model) ?? models[0] ?? null;
}

/** 損失的寫法；接近 0 的計算誤差不寫成「-0.0」。 */
export const lossText = (loss: number): string => (Math.abs(loss) < 0.05 ? 0 : loss).toFixed(1);

/**
 * 畫面上吹什麼風。固定的風就是那一個；一整年的用最常見的風向，只決定風機朝哪裡，和數字無關。
 */
export function sceneWind({ run }: SceneResult): SceneWind {
  const { wind } = run.inputs;
  if (wind.kind === 'steady') return { from: wind.direction_deg, speed: wind.speed_m_s };
  const sectors = wind.sector_probability ?? [1];
  return { from: (sectors.indexOf(Math.max(...sectors)) * 360) / sectors.length, speed: SHOWN_SPEED };
}

/** 每台機組的顏色與標籤，依場址的順序。3D 的場景固定是白天，所以一律用淺色背景的那一組顏色。 */
export function resultMarks(result: SceneResult, lang: Lang): SceneMark[] {
  const max = result.run.result ? lossMax(result.run.result) : 1;
  return (chosenModel(result)?.turbine_loss_pct ?? []).map((loss, index) => ({
    id: String(index + 1),
    color: lossColor(loss / max, false),
    title: lang === 'zh' ? `因為尾流少發 ${lossText(loss)} %` : `${lossText(loss)} % lost to wakes`,
    note: `${lossText(loss)} %`,
  }));
}
