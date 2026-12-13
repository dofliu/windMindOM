/**
 * useAuth — 真登入 React Context（WMOM-20260716-05f-b）。
 *
 * 疊在 authClient（-05f-a）之上：持有目前登入者 `actor` + 登入頁 overlay 開關，
 * 並把「401 → 導回登入」handler 掛進 `authClient.onUnauthorized`。
 *
 * 過渡期（`WMOM_AUTH_ENFORCE=false`）：登入為 **opt-in** — 未登入 app 照跑
 * （走 mock `UserSwitcher` 的 body `actor_id`）。登入後 authClient 存 token、
 * `authFetch` 自動帶上；token 失效（401）→ 清 state + 彈登入頁。dev 的
 * `UserSwitcher` 保留（D6）。
 *
 * actor 持久化：登入者資訊（id/name/role）存 localStorage（key `wmom_auth_actor`），
 * 重整後還原顯示（僅在仍持有 token 時）。token 由 authClient 管；logout / 401 兩者同清。
 *
 * 要不要登入（WMOM-20261210-05）：mount 時問一次 `GET /api/auth/mode`（`loginRequired`，問到之前是
 * `null`）。要登入的伺服器（`WMOM_AUTH_ENFORCE=true`）由 App 先只顯示登入頁、登入之前不掛其他畫面
 *（以前登入前就送了 6 個 API，都是 401，登入框的標題還是「連線階段已過期」）。問不到當作不用登入（照舊：
 * 畫面照常掛、API 收到 401 再彈登入）；之後收到 401 時再問一次（開網頁時伺服器還沒起來的情況）。
 *
 * 2026-12-13 程式審查補的兩件事：
 *  - 別的分頁登入 / 登出 / 換人：`actor` 跟著 localStorage 改（token 與 actor 兩個 key 的 storage 事件都看，
 *    兩個 key 的事件不一定同時到），不會一邊用新的 token、一邊顯示上一個人。
 *  - 要登入的伺服器、重新整理時手上有存著的登入：先用 `GET /api/auth/me` 驗過（`sessionChecked`）才讓 App 掛上，
 *    token 過期或帳號被停用的話直接回登入頁，不會先掛上畫面、送出一串 401。
 */

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react';
import {
  authApi,
  clearAuthToken,
  getAuthToken,
  onAuthTokenChange,
  onUnauthorized,
  type AuthActor,
} from '../services/authClient';

const ACTOR_STORAGE_KEY = 'wmom_auth_actor';

function readStoredActor(): AuthActor | null {
  if (typeof window === 'undefined') return null;
  const raw = window.localStorage.getItem(ACTOR_STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthActor;
  } catch {
    return null;
  }
}

function writeStoredActor(actor: AuthActor | null): void {
  if (typeof window === 'undefined') return;
  if (actor === null) window.localStorage.removeItem(ACTOR_STORAGE_KEY);
  else window.localStorage.setItem(ACTOR_STORAGE_KEY, JSON.stringify(actor));
}

/** localStorage 裡目前的登入者：有 token 才算（token 清掉了、殘留的 actor 不算）。 */
function storedSession(): AuthActor | null {
  return getAuthToken() !== null ? readStoredActor() : null;
}

function sameActor(a: AuthActor | null, b: AuthActor | null): boolean {
  if (a === null || b === null) return a === b;
  return a.id === b.id && a.name === b.name && a.role === b.role;
}

interface AuthContextValue {
  /** 目前登入者；`null` = 未登入（過渡期仍可操作，走 body actor_id）。 */
  actor: AuthActor | null;
  isAuthenticated: boolean;
  /** 是否顯示登入頁 overlay。 */
  loginOpen: boolean;
  /** true = 因 401 被導回（vs 使用者主動開登入）；影響 overlay 標題文案。 */
  sessionExpired: boolean;
  /**
   * 這台伺服器要不要登入：`null`＝還在問；`true`＝要（登入之前只顯示登入頁）；`false`＝不用（或問不到）。
   */
  loginRequired: boolean | null;
  /**
   * 存著的登入驗過了沒（要登入的伺服器才驗，`GET /api/auth/me`）：`false` 的時候 App 先不掛上（顯示載入中）。
   * 沒有存著的登入、剛登入、不用登入的伺服器都是 `true`；驗的時候伺服器沒回應也當作驗完（照舊用存著的）。
   */
  sessionChecked: boolean;
  openLogin: () => void;
  closeLogin: () => void;
  /** 帳密登入；成功 set actor + 關 overlay，失敗 throw（caller 顯示錯誤）。 */
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  // 初值：僅在仍持有 token 時還原 actor（避免 token 已清但殘留 actor 的不一致）。
  const [actor, setActor] = useState<AuthActor | null>(storedSession);
  const [loginOpen, setLoginOpen] = useState(false);
  const [sessionExpired, setSessionExpired] = useState(false);
  const [loginRequired, setLoginRequired] = useState<boolean | null>(null);
  const [sessionChecked, setSessionChecked] = useState<boolean>(() => getAuthToken() === null);

  // 問伺服器要不要登入。卸載之後回來的結果不理；問不到當作不用登入（畫面照常掛，401 時再問）。
  const mounted = useRef(true);
  const askMode = useCallback(() => {
    authApi.mode().then(
      mode => {
        if (mounted.current) setLoginRequired(mode.login_required);
      },
      () => {
        if (mounted.current) setLoginRequired(prev => prev ?? false);
      },
    );
  }, []);
  useEffect(() => {
    mounted.current = true;
    askMode();
    return () => {
      mounted.current = false;
    };
  }, [askMode]);

  // 跟著 localStorage 的登入：別的分頁登入、登出、換人時 token 與 actor 會變（同一個分頁的登入 / 登出也會
  // 叫到這裡，結果和它們自己設的一樣）。token 與 actor 是兩個 key，storage 事件一個一個來：兩個都看，
  // 每次都從 localStorage 重新讀，不看事件帶的值。
  useEffect(() => {
    const sync = () => {
      const stored = storedSession();
      setActor(prev => (sameActor(prev, stored) ? prev : stored));
      if (stored !== null) {
        // 別的分頁登入了：這裡因為 401 打開的登入框不用再登入一次
        setLoginOpen(false);
        setSessionExpired(false);
      }
    };
    const unsubscribe = onAuthTokenChange(sync); // token：同一個分頁的改動與別的分頁的 storage 事件
    const onStorage = (event: StorageEvent) => {
      if (event.key === ACTOR_STORAGE_KEY) sync(); // actor：別的分頁的 storage 事件
    };
    window.addEventListener('storage', onStorage);
    return () => {
      unsubscribe();
      window.removeEventListener('storage', onStorage);
    };
  }, []);

  // 要登入的伺服器、手上有存著的登入：先問一次 /api/auth/me 才讓 App 掛上。401（過期、帳號停用、重設過密碼）
  // 由 authFetch 清掉 token、叫 401 handler 回登入頁；其他錯誤（伺服器沒回應）照舊用存著的。
  useEffect(() => {
    if (loginRequired === null || sessionChecked) return;
    if (loginRequired === false || getAuthToken() === null) {
      setSessionChecked(true); // 不用登入的伺服器不驗（不登入也能用，存著的登入失效時由 401 處理）
      return;
    }
    let cancelled = false;
    authApi.me().then(
      me => {
        if (cancelled || !mounted.current) return;
        writeStoredActor(me);
        setActor(prev => (sameActor(prev, me) ? prev : me));
        setSessionChecked(true);
      },
      () => {
        if (!cancelled && mounted.current) setSessionChecked(true);
      },
    );
    return () => {
      cancelled = true;
    };
  }, [loginRequired, sessionChecked]);

  // 掛 401 handler：authFetch 收到 401 已清 token → 這裡清 actor state + 彈登入頁，並再問一次要不要登入
  //（開網頁時問不到、當成不用登入的話，這時才知道其實要）
  useEffect(() => {
    onUnauthorized(() => {
      writeStoredActor(null);
      setActor(null);
      setSessionExpired(true);
      setLoginOpen(true);
      askMode();
    });
    return () => onUnauthorized(null);
  }, [askMode]);

  const login = useCallback(async (username: string, password: string) => {
    const a = await authApi.login(username, password); // 失敗 throw（帶後端 detail）
    writeStoredActor(a);
    setActor(a);
    setSessionChecked(true); // 剛登入：不用再驗
    setSessionExpired(false);
    setLoginOpen(false);
  }, []);

  const logout = useCallback(() => {
    clearAuthToken();
    writeStoredActor(null);
    setActor(null);
    setSessionExpired(false);
  }, []);

  const openLogin = useCallback(() => {
    setSessionExpired(false);
    setLoginOpen(true);
  }, []);

  const closeLogin = useCallback(() => setLoginOpen(false), []);

  const value = useMemo<AuthContextValue>(
    () => ({
      actor,
      isAuthenticated: actor !== null,
      loginOpen,
      sessionExpired,
      loginRequired,
      sessionChecked,
      openLogin,
      closeLogin,
      login,
      logout,
    }),
    [actor, loginOpen, sessionExpired, loginRequired, sessionChecked, openLogin, closeLogin, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

/**
 * 取 auth state。必須在 `<AuthProvider>` 內呼叫。
 *
 * @throws Error 若沒有 AuthProvider 包裹（fail-fast）
 */
export const useAuth = (): AuthContextValue => {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within <AuthProvider>');
  }
  return ctx;
};

/**
 * 同 {@link useAuth}，但沒有 `<AuthProvider>` 時回 `null`（不丟錯）。
 *
 * 給 `UserProvider` 用：有登入就以登入的帳號為目前的使用者；單獨測元件、沒包 AuthProvider 時照舊用模擬身分。
 */
export const useOptionalAuth = (): AuthContextValue | null => useContext(AuthContext);
