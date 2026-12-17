/**
 * 登入角色看得到哪些頁面、角色的顯示名稱（WMOM-20261210-05）。
 *
 * 以前員工帳號看得到全部 13 個選單：成本模型點進去是 403、營運頁只有一段提示。這幾頁的 API 只給主管
 *（後端 `require_role(Role.SUPERVISOR)` / `require_roles(Role.SUPERVISOR)`），其他角色的選單就不列。
 * 其他頁面每個登入者都看得到（裡面個別的動作仍由後端依角色擋）。
 *
 * 沒有登入（不要求登入的伺服器、開發用的模擬身分）時照舊全部顯示。
 */

import type { AuthRole } from '../services/authClient';

/**
 * 只有主管與管理員看得到的頁面：成本模型、報表、營運、故障模擬、情境庫——它們的 API 只給主管。
 * 情境庫（題庫：故障排程就是答案）是 WMOM-20261210-16 加的。
 */
export const SUPERVISOR_ONLY_VIEWS: ReadonlySet<string> = new Set([
  'cost',
  'reports',
  'operations',
  'faults',
  'scenario',
]);

/** 看得到全部頁面的角色（管理員全權，和後端一樣）。 */
const ALL_VIEW_ROLES: ReadonlySet<AuthRole> = new Set<AuthRole>(['supervisor', 'admin']);

/**
 * 這個角色看不看得到這一頁。
 *
 * @param viewId 側欄的頁面 id（App 的 `ViewId`）
 * @param role 登入的角色；`null`＝沒有登入（照舊全部顯示）
 * @returns 看得到 → true
 */
export function canSeeView(viewId: string, role: AuthRole | null): boolean {
  if (role === null || ALL_VIEW_ROLES.has(role)) return true;
  return !SUPERVISOR_ONLY_VIEWS.has(viewId);
}

/**
 * 這個角色看不看得到答案（故障情境、模擬器的內部量：疲勞損傷、剩餘壽命、疲勞警報紀錄；WMOM-20261210-16）。
 * 和後端的 `answer_access.sees_answers` 同一條線：主管、管理員，或沒有登入（不要求登入的伺服器照舊全部顯示）。
 * 只是畫面——看不到的角色，後端本來就不給這些資料。
 *
 * @param role 登入的角色；`null`＝沒有登入
 */
export function canSeeAnswers(role: AuthRole | null): boolean {
  return role === null || ALL_VIEW_ROLES.has(role);
}

const ROLE_LABELS: Record<AuthRole, [string, string]> = {
  employee: ['Employee', '員工'],
  leader: ['Leader', '組長'],
  supervisor: ['Supervisor', '主管'],
  treasury: ['Treasury', '總務'],
  admin: ['Admin', '管理員'],
};

/**
 * 登入角色的顯示名稱（和工單簽核的層級名稱一致：員工 / 組長 / 主管 / 總務）。
 *
 * @param role 角色；不認得的原樣回傳
 * @param lang 語系
 */
export function authRoleLabel(role: string, lang: 'zh' | 'en'): string {
  const labels = (ROLE_LABELS as Record<string, [string, string] | undefined>)[role];
  if (!labels) return role;
  return lang === 'zh' ? labels[1] : labels[0];
}
