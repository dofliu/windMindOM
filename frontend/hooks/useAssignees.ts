/**
 * useAssignees — 建立工單與派工時可以選的人（WMOM-20261210-05，以前要填技師的 UUID）。
 *
 * - 有人登入：問後端 `GET /api/auth/assignees`（啟用中的員工與組長帳號）；換了登入的帳號就重問。
 * - 沒有登入（不要求登入的伺服器、開發用的模擬身分）：用模擬身分裡做現場工作的（員工、組長），
 *   和 `/field/` 的「我的工單」用同一組 id。
 *
 * 另外 `describeAssignee` 給「目前指派」顯示名字：不在清單裡的（例：模擬維修班、停用的帳號）也認得出來。
 */

import { useEffect, useState } from 'react';
import { authApi } from '../services/authClient';
import { MOCK_USERS } from '../services/mockUsers';
import { authRoleLabel } from '../utils/roleAccess';
import { useCurrentUser } from './useCurrentUser';

/** 一個可以被指派的人。 */
export interface AssigneeOption {
  id: string;
  name: string;
  /** 角色（`employee` / `leader`）。 */
  role: string;
}

/**
 * 模擬維修班的技師（`modules/monitoring/server/crew.py` 的 `CREW_TECH`）：維修班開工時把工單指派給它。
 * 它不是帳號，不會出現在清單裡；顯示「目前指派」時認得出來就好。
 */
export const SIMULATED_CREW_TECH_ID = '00000000-0000-4000-8000-00000000c0e2';

/** 模擬身分裡做現場工作的（員工、組長）。 */
const FIELD_MOCK_ROLES = ['employee', 'leader'] as const;

export function mockAssignees(): AssigneeOption[] {
  return MOCK_USERS.filter(user => user.is_active).flatMap(user => {
    const role = FIELD_MOCK_ROLES.find(r => user.roles.includes(r));
    return role ? [{ id: user.id, name: user.name, role }] : [];
  });
}

export interface AssigneesState {
  options: AssigneeOption[];
  loading: boolean;
  /** 查不到時的原因（例：這個角色不能查）；查到了是 null。 */
  error: string | null;
}

export function useAssignees(): AssigneesState {
  const { currentUser } = useCurrentUser();
  const simulated = currentUser.simulated;
  const accountId = simulated ? null : currentUser.id;
  const [state, setState] = useState<AssigneesState>(() =>
    simulated
      ? { options: mockAssignees(), loading: false, error: null }
      : { options: [], loading: true, error: null },
  );

  useEffect(() => {
    if (accountId === null) {
      setState({ options: mockAssignees(), loading: false, error: null });
      return;
    }
    let cancelled = false;
    setState({ options: [], loading: true, error: null });
    authApi.assignees().then(
      rows => {
        if (!cancelled) setState({ options: rows, loading: false, error: null });
      },
      (err: unknown) => {
        if (!cancelled) {
          setState({
            options: [],
            loading: false,
            error: err instanceof Error ? err.message : String(err),
          });
        }
      },
    );
    return () => {
      cancelled = true;
    };
  }, [accountId]);

  return state;
}

/**
 * 「目前指派」的顯示文字：清單裡有的寫名字與角色；模擬維修班寫「模擬維修班」；其他的寫 id 的開頭。
 *
 * @param id 工單的 `assignee_id`
 * @param options 可以選的人
 * @param lang 語系
 */
export function describeAssignee(
  id: string,
  options: ReadonlyArray<AssigneeOption>,
  lang: 'zh' | 'en',
): string {
  const known = options.find(option => option.id === id);
  if (known) {
    const role = authRoleLabel(known.role, lang);
    return lang === 'zh' ? `${known.name}（${role}）` : `${known.name} (${role})`;
  }
  if (id === SIMULATED_CREW_TECH_ID) return lang === 'zh' ? '模擬維修班' : 'Simulated crew';
  return lang === 'zh' ? `其他人（${id.slice(0, 8)}…）` : `Someone else (${id.slice(0, 8)}…)`;
}
