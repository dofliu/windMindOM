/**
 * useCurrentUser — React Context + hook 管「目前的使用者」。
 *
 * 兩種來源（WMOM-20261210-05）：
 *   - **登入的帳號**：有人登入時一律用它（`AuthProvider` 的 actor）。後端寫入也是以 token 的身分為準，
 *     畫面上的「目前身份」、工作日誌查誰的、「我的工單」都要跟它一致（以前正式模式下工單頁仍用開發用的
 *     模擬身分 Alice，員工帳號查工作日誌得到 403）。
 *   - **開發用的模擬身分**（WMOM-20260510-01 Part B）：沒有登入、伺服器也不要求登入時，demo 操作者可在
 *     4 個 fixture user 之間切換來扮不同簽核階級；選擇存在 localStorage（key = `wmom_actor_id`）。
 *
 * 用法：
 *   - App 根包 `<AuthProvider><UserProvider>...</UserProvider></AuthProvider>`
 *   - 任何子元件 `const { currentUser } = useCurrentUser()`（`currentUser.simulated` 分辨兩種來源）
 *   - 切換器用 `mockUser` / `setCurrentUser` / `availableUsers`，只在 `canSwitchUser` 時顯示
 *
 * 沒包 `<AuthProvider>`（單獨測元件）時照舊只用模擬身分。
 */

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import {
  ACTOR_ID_STORAGE_KEY,
  DEFAULT_USER,
  MOCK_USERS,
  type MockUser,
  findMockUser,
} from '../services/mockUsers';
import { useOptionalAuth } from './useAuth';

/** 目前的使用者：登入的帳號，或沒有登入時的開發用模擬身分。 */
export interface CurrentUser {
  /** UUID：登入的帳號是帳號 id（token 的 `sub`），模擬身分是 fixture 的 id。 */
  id: string;
  /** 顯示名稱。 */
  name: string;
  /** true＝開發用的模擬身分（沒有登入）；false＝登入的帳號。 */
  simulated: boolean;
}

interface UserContextValue {
  /** 目前的使用者。永遠非 null（沒有登入時是模擬身分，fallback DEFAULT_USER）。 */
  currentUser: CurrentUser;
  /** 選的模擬身分（切換器顯示用）；有人登入時不是目前的使用者。 */
  mockUser: MockUser;
  /** 切換模擬身分。同步寫 localStorage。 */
  setCurrentUser: (user: MockUser) => void;
  /** 4 個 fixture user 列表（給 switcher render dropdown 用）。 */
  availableUsers: ReadonlyArray<MockUser>;
  /** 能不能切換模擬身分：沒有登入、伺服器也不要求登入時才能（其他時候切換器不顯示）。 */
  canSwitchUser: boolean;
}

const UserContext = createContext<UserContextValue | null>(null);

/**
 * 從 localStorage 讀初始 user（找不到 fallback 到 DEFAULT_USER）。
 *
 * 包成函式給 `useState(initFn)` lazy 初始化用，避免 SSR / 第一次 render 時
 * window 不存在或 localStorage 空導致錯誤。
 */
const readInitialUser = (): MockUser => {
  if (typeof window === 'undefined') return DEFAULT_USER;
  const stored = window.localStorage.getItem(ACTOR_ID_STORAGE_KEY);
  return findMockUser(stored) ?? DEFAULT_USER;
};

interface UserProviderProps {
  children: React.ReactNode;
}

export const UserProvider: React.FC<UserProviderProps> = ({ children }) => {
  const [mockUser, setMockUser] = useState<MockUser>(readInitialUser);
  const auth = useOptionalAuth();
  const actor = auth?.actor ?? null;
  // 沒包 AuthProvider（單獨測元件）＝照舊可切換；有的話要確定伺服器不要求登入
  const loginNotRequired = auth === null || auth.loginRequired === false;

  const setCurrentUser = useCallback((user: MockUser) => {
    setMockUser(user);
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(ACTOR_ID_STORAGE_KEY, user.id);
    }
  }, []);

  // 確保 localStorage 與 state 一致（例如初次 mount 但 localStorage 無值時）
  useEffect(() => {
    if (typeof window === 'undefined') return;
    const stored = window.localStorage.getItem(ACTOR_ID_STORAGE_KEY);
    if (stored !== mockUser.id) {
      window.localStorage.setItem(ACTOR_ID_STORAGE_KEY, mockUser.id);
    }
  }, [mockUser.id]);

  const actorId = actor?.id ?? null;
  const actorName = actor?.name ?? null;
  const currentUser = useMemo<CurrentUser>(
    () =>
      actorId !== null
        ? { id: actorId, name: actorName ?? '', simulated: false }
        : { id: mockUser.id, name: mockUser.name, simulated: true },
    [actorId, actorName, mockUser.id, mockUser.name],
  );

  const canSwitchUser = actorId === null && loginNotRequired;

  const value = useMemo<UserContextValue>(
    () => ({
      currentUser,
      mockUser,
      setCurrentUser,
      availableUsers: MOCK_USERS,
      canSwitchUser,
    }),
    [currentUser, mockUser, setCurrentUser, canSwitchUser],
  );

  return <UserContext.Provider value={value}>{children}</UserContext.Provider>;
};

/**
 * 取目前 user state。必須在 `<UserProvider>` 內呼叫。
 *
 * @throws Error 若沒有 UserProvider 包裹（fail-fast 比 silent fallback 好）
 */
export const useCurrentUser = (): UserContextValue => {
  const ctx = useContext(UserContext);
  if (!ctx) {
    throw new Error('useCurrentUser must be used within <UserProvider>');
  }
  return ctx;
};
