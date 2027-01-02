/**
 * 研究台的一次結果畫在 3D 的風機上（WMOM-20270102-04 / -02）：每台的數字 → 顏色與標籤，這次的風 → 畫面上的風，
 * 偏航卡再加上機艙轉開。
 */

import type { SceneResult, YawModel, YawResult } from '../../services/researchService';
import { lossColor, lossMax, oneDecimal } from '../research/charts';
import { changeMarks } from '../research/yawResult';
import type { SceneWind } from './farm3dDriver';
import type { SceneMark } from './SceneLabels';
import type { Lang } from './sceneState';

const SHOWN_SPEED = 9; // 全年的結果沒有一個風速：風機照常轉就好（m/s）

/** 這一個模型的答案；沒有結果時是 `null`。 */
export function chosenModel({ run, farm, model }: SceneResult) {
  const models = run.result?.farms[farm]?.models ?? [];
  return models.find(m => m.id === model) ?? models[0] ?? null;
}

/** 偏航卡現在看的是哪個模型、哪個角度（`at` 是第幾個角度）；不是偏航卡時是 `null`。 */
export function chosenYaw({ run, model, angle }: SceneResult): { yaw: YawResult; model: YawModel; at: number; angle: number } | null {
  const yaw = run.result?.yaw;
  const angles = run.inputs.yaw?.angles_deg;
  if (!yaw || !angles) return null;
  const shown = angle ?? yaw.angle_deg;
  return { yaw, model: yaw.models.find(m => m.id === model) ?? yaw.models[0], at: angles.indexOf(shown), angle: shown };
}

/** 損失的寫法；接近 0 的計算誤差不寫成「-0.0」。 */
export const lossText = oneDecimal;

/**
 * 畫面上吹什麼風。固定的風就是那一個；一整年的用最常見的風向，只決定風機朝哪裡，和數字無關。
 */
export function sceneWind({ run }: SceneResult): SceneWind {
  const { wind } = run.inputs;
  if (wind.kind === 'steady') return { from: wind.direction_deg, speed: wind.speed_m_s };
  const sectors = wind.sector_probability ?? [1];
  return { from: (sectors.indexOf(Math.max(...sectors)) * 360) / sectors.length, speed: SHOWN_SPEED };
}

/** 偏航卡：每台的機艙朝哪裡（度，從正北順時針），依場址的順序；其他題目是 `null`（全部對準風）。 */
export function sceneHeads(result: SceneResult): number[] | null {
  const chosen = chosenYaw(result);
  if (!chosen) return null;
  const { from } = sceneWind(result);
  const { turned } = result.run.inputs.yaw!;
  return chosen.model.turbine_change_kw[chosen.at].map((_, i) => (turned.includes(i) ? (from + chosen.angle + 360) % 360 : from));
}

/** 每台機組的顏色與標籤，依場址的順序。3D 的場景固定是白天，所以一律用淺色背景的那一組顏色。 */
export function resultMarks(result: SceneResult, lang: Lang): SceneMark[] {
  const zh = lang === 'zh';
  const chosen = chosenYaw(result);
  if (chosen) {
    const { turned } = result.run.inputs.yaw!;
    return changeMarks(chosen.yaw, chosen.model, chosen.at, false).map(({ color, text }, index) => ({
      id: String(index + 1),
      color,
      title: `${text}${turned.includes(index) ? (zh ? '，轉開的' : ', turned') : ''}`,
      note: text,
    }));
  }
  const max = result.run.result ? lossMax(result.run.result) : 1;
  return (chosenModel(result)?.turbine_loss_pct ?? []).map((loss, index) => ({
    id: String(index + 1),
    color: lossColor(loss / max, false),
    title: zh ? `因為尾流少發 ${lossText(loss)} %` : `${lossText(loss)} % lost to wakes`,
    note: `${lossText(loss)} %`,
  }));
}
