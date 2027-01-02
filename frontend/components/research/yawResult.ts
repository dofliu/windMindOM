/** 偏航卡的結果怎麼說、怎麼上色（WMOM-20270102-02）；研究台的畫面與 3D 共用。 */

import type { ResearchRun, RunSummary, YawModel, YawResult } from '../../services/researchService';
import { pick, type Lang } from '../operations/shared';
import { angleText, changeColor, niceMax, signed } from './charts';

/** 多發不到這個比例（%）就說沒有用；和後端的 `WORTH_PCT` 一樣。 */
const WORTH_PCT = 0.05;

/** 範圍的寫法：「多發 0.6–4.1」「少發 1.1–2.0」；跨過 0 的寫「從少發 1.1 到多發 1.5」。 */
export function gainRange(values: number[], lang: Lang): string {
  const ui = pick(lang);
  const [low, high] = [Math.min(...values), Math.max(...values)];
  const size = (v: number) => Math.abs(v).toFixed(1);
  const span = (a: number, b: number) => (size(a) === size(b) ? size(a) : `${size(a)}–${size(b)}`);
  if (size(low) === '0.0' && size(high) === '0.0') return ui('no change', '沒有差別');
  if (low >= 0) return ui(`${span(low, high)} % more`, `多發 ${span(low, high)} %`);
  if (high <= 0) return ui(`${span(high, low)} % less`, `少發 ${span(high, low)} %`);
  return ui(`from ${size(low)} % less to ${size(high)} % more`, `從少發 ${size(low)} % 到多發 ${size(high)} %`);
}

/** 一個模型自己最好的角度（在 `angles` 的第幾個）；多發不到 0.05 % 的是對準風，一樣好的挑轉得少的。 */
export function bestOf(model: YawModel, angles: number[]): number {
  const best = Math.max(...model.gain_pct);
  if (best <= WORTH_PCT) return angles.indexOf(0);
  return angles.reduce((found, angle, i) => (model.gain_pct[i] === best && (found < 0 || Math.abs(angle) < Math.abs(angles[found])) ? i : found), -1);
}

/** 清單上的一句話。 */
export function yawSummary(yaw: NonNullable<RunSummary['yaw']>, lang: Lang): string {
  const ui = pick(lang);
  if (!yaw.any_gain) return ui('Turning does not help: no model gains', '轉開沒有用：沒有一個模型多發');
  const range = gainRange(Object.values(yaw.gain_pct), lang);
  return yaw.agreed
    ? ui(`${angleText(yaw.angle_deg, lang)}: ${range}`, `${angleText(yaw.angle_deg, lang)}：${range}`)
    : ui(`Models disagree (${angleText(yaw.angle_deg, lang)}: ${range})`, `看法不一（${angleText(yaw.angle_deg, lang)}：${range}）`);
}

/** 轉開的是哪幾台。 */
export function turnedText(run: ResearchRun, lang: Lang): string {
  const ui = pick(lang);
  const { turned, which } = run.inputs.yaw!;
  return which === 'front'
    ? ui(`the ${turned.length} first turbines of the rows`, `每一排最上風的機組（共 ${turned.length} 台）`)
    : ui(`the ${turned.length} turbines with one behind them`, `下風還有別台的機組（共 ${turned.length} 台）`);
}

/** 結果用幾句話說：每個模型都說會多發才說有用，否則只報範圍、不下結論。 */
export function yawSentences(run: ResearchRun, lang: Lang): string[] {
  const ui = pick(lang);
  const yaw = run.result!.yaw!;
  const at = run.inputs.yaw!.angles_deg.indexOf(yaw.angle_deg);
  const gains = yaw.models.map(m => m.gain_pct[at]);
  const own = yaw.models.map(m => m.turned_change_pct[at]);
  const count = yaw.models.length;
  const where = angleText(yaw.angle_deg, lang);
  const who = turnedText(run, lang);
  const ownLoss = ui(`The turned turbines themselves: ${gainRange(own, lang)}.`, `轉開的那幾台自己${gainRange(own, lang)}。`);
  if (yaw.agreed) {
    return [ui(`Turning ${who} ${where} makes the whole farm produce ${gainRange(gains, lang)} (all ${count} models agree that it gains).`,
      `把${who}${yaw.angle_deg > 0 ? '順' : '逆'}時針轉 ${Math.abs(yaw.angle_deg)}°，整座風場${gainRange(gains, lang)}（${count} 個模型都說會多發）。`), ownLoss];
  }
  if (yaw.models.every(m => Math.max(...m.gain_pct) <= WORTH_PCT)) {
    return [ui(`Turning ${who} does not help: no model gains at any angle.`, `把${who}轉開沒有用：不管轉幾度，${count} 個模型都沒有多發。`)];
  }
  return [
    ui('The models disagree, so this run does not show that turning helps.', '各模型的看法不一致，這次的結果不能說轉開有用。'),
    ui(`The best angle on average is ${where}: ${gainRange(gains, lang)}.`, `平均起來最好的是${where}：${gainRange(gains, lang)}。`),
    ownLoss,
  ];
}

/** 這個角度每台多發多少（kW）的色階上限：全部模型用同一個，換模型才能比。 */
export const changeMax = (yaw: YawResult, at: number): number =>
  niceMax(Math.max(...yaw.models.flatMap(m => m.turbine_change_kw[at].map(Math.abs))));

/** 這個角度每一台的顏色與寫法，依機組順序。 */
export function changeMarks(yaw: YawResult, model: YawModel, at: number, dark: boolean): { color: string; text: string }[] {
  const max = changeMax(yaw, at);
  return model.turbine_change_kw[at].map(kw => ({ color: changeColor(kw / max, dark), text: `${signed(kw, 0)} kW` }));
}
