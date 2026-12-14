/**
 * authClient — 真登入的最底層 client（WMOM-20260716-05f，D1：localStorage token）。
 *
 * 純邏輯、無 React 依賴，職責：
 *  - token 存取（localStorage，key `wmom_auth_token`）
 *  - `onAuthTokenChange()`：token 變了（登入、登出、失效、別的分頁）通知訂閱者
 *  - `authHeaders()`：有 token → `{ Authorization: 'Bearer <token>' }`，否則 `{}`
 *  - `authFetch()`：包 `fetch`，注入 auth header + 攔 401（清 token + 呼叫已註冊 handler）
 *  - `authApi.login` / `me`：打 `/api/auth/*`
 *
 * 非破壞（對應計畫 §1 P2）：`WMOM_AUTH_ENFORCE=false` 過渡期，未登入 → 無 token →
 * `authHeaders()` 空 → 行為同以往（後端仍收 body `actor_id`）。登入後才帶 token。
 * 401（cutover 後未登入 / token 失效）→ 清 token + 觸發 handler（AuthProvider 註冊為
 * 「導回登入頁」）。此模組**只管 client 行為**，UI 導向由 `onUnauthorized` 掛入。
 */

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? 'http://localhost:8100';

/** localStorage key — 存 JWT access token。 */
export const AUTH_TOKEN_STORAGE_KEY = 'wmom_auth_token';

/** 與後端 `modules/auth/roles.py` 的 Role value 對齊。 */
export type AuthRole = 'employee' | 'leader' | 'supervisor' | 'treasury' | 'admin';

export interface AuthActor {
  id: string;
  name: string;
  role: AuthRole;
}

interface LoginResult {
  access_token: string;
  token_type: string;
  actor: AuthActor;
}

/** `GET /api/auth/mode`：這台伺服器要不要登入（WMOM-20261210-05）。 */
export interface AuthMode {
  login_required: boolean;
}

// ─── token 變更通知（WMOM-20261210-02）──────────────────────────────────────
//
// 即時資料的 WebSocket 只在連上時送一次 token，之後換了登入（登出、換人登入、
// 別的分頁登入 / 登出）它不會知道：舊的連線會照舊用上一個人的權限收讀值
//（主管登出、員工登入之後還收得到 activeFaults）。所以 token 一變就通知訂閱者重連。

type TokenListener = () => void;
const _tokenListeners = new Set<TokenListener>();

function _notifyTokenChange(): void {
  // 複製一份再逐一呼叫：listener 可能在回呼裡取消訂閱；一個 listener 出錯不影響其他的
  //（也不影響呼叫 setAuthToken 的登入流程）
  for (const listener of Array.from(_tokenListeners)) {
    try {
      listener();
    } catch (err) {
      console.error('[authClient] token listener failed:', err);
    }
  }
}

function _onStorage(event: StorageEvent): void {
  // 別的分頁換了登入（localStorage.clear() 時 key 是 null）；同一個分頁的改動不會有這個事件
  if (event.key === AUTH_TOKEN_STORAGE_KEY || event.key === null) _notifyTokenChange();
}

/**
 * 訂閱 token 的變更：登入、登出、登入失效清掉 token、別的分頁換了登入。
 *
 * 只在值真的變了才通知（重存同一個 token、清掉本來就沒有的 token 不算）。
 * listener 不帶參數，要看新的值就呼叫 `getAuthToken()`。
 *
 * @param listener token 變更時呼叫
 * @returns 取消訂閱的函式（呼叫多次無妨）
 */
export function onAuthTokenChange(listener: TokenListener): () => void {
  // 每次訂閱包一層：同一個函式訂閱兩次也各自取消、互不影響
  const entry: TokenListener = () => listener();
  if (_tokenListeners.size === 0 && typeof window !== 'undefined') {
    window.addEventListener('storage', _onStorage);
  }
  _tokenListeners.add(entry);
  return () => {
    if (!_tokenListeners.delete(entry)) return;
    if (_tokenListeners.size === 0 && typeof window !== 'undefined') {
      window.removeEventListener('storage', _onStorage);
    }
  };
}

// ─── token 存取 ─────────────────────────────────────────────────────────────

export function getAuthToken(): string | null {
  if (typeof window === 'undefined') return null;
  return window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY);
}

export function setAuthToken(token: string): void {
  if (typeof window === 'undefined') return;
  const changed = window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY) !== token;
  window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token);
  if (changed) _notifyTokenChange();
}

export function clearAuthToken(): void {
  if (typeof window === 'undefined') return;
  const had = window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY) !== null;
  window.localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
  if (had) _notifyTokenChange();
}

/** 目前是否持有 token（≠ token 一定有效；有效性由後端驗）。 */
export function isLoggedIn(): boolean {
  return getAuthToken() !== null;
}

/** 有 token → Authorization header；否則空物件（過渡期未登入不帶）。 */
export function authHeaders(): Record<string, string> {
  const token = getAuthToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

// ─── 401 handler 註冊（AuthProvider 掛：清 state + 導回登入頁）──────────────

type UnauthorizedHandler = () => void;
let _unauthorizedHandler: UnauthorizedHandler | null = null;

/**
 * 註冊 401 回呼（傳 null 取消）。`authFetch` 收到 401 時，先清 token 再呼叫此 handler。
 * 用於「session 失效 → 導回登入頁」；由 AuthProvider 於 mount 時掛入。
 */
export function onUnauthorized(handler: UnauthorizedHandler | null): void {
  _unauthorizedHandler = handler;
}

/**
 * 登入失效的共同處理：清 token，再呼叫 `onUnauthorized` 註冊的 handler（導回登入）。
 * `authFetch` 收到 401、即時資料的 WebSocket 被以 4401 關閉（WMOM-20261210-02）時呼叫。
 */
export function handleUnauthorized(): void {
  clearAuthToken();
  _unauthorizedHandler?.();
}

// ─── authFetch：所有業務 API 走此，統一帶 token + 攔 401 ──────────────────

/**
 * `fetch` 包裝：merge `authHeaders()`（不覆蓋既有 Content-Type / Accept），
 * 並在 401 時清 token + 觸發 `onUnauthorized` handler。回傳原始 `Response`
 * 讓 caller 既有的 `resp.ok` 錯誤處理照舊運作（不吞錯）。
 */
export async function authFetch(input: string, init: RequestInit = {}): Promise<Response> {
  const sentToken = getAuthToken();
  const merged: RequestInit = {
    ...init,
    headers: {
      ...(init.headers as Record<string, string> | undefined),
      ...(sentToken ? { Authorization: `Bearer ${sentToken}` } : {}),
    },
  };
  const resp = await fetch(input, merged);
  // token 失效 / cutover 後未登入 → 清 token 並通知 handler（導回登入）。只在送出時的 token 還是目前的
  // 才算：請求在路上時已經換了登入（重新登入、別的分頁登入），舊 token 的 401 不該清掉新的 token、
  // 把剛登入的人導回登入頁（2026-12-13 程式審查）
  if (resp.status === 401 && getAuthToken() === sentToken) {
    handleUnauthorized();
  }
  return resp;
}

// ─── auth API（login / me）──────────────────────────────────────────────────

async function _readDetail(resp: Response): Promise<string | null> {
  try {
    const body = await resp.json();
    if (body && typeof body.detail === 'string') return body.detail;
  } catch {
    /* ignore parse error */
  }
  return null;
}

export const authApi = {
  /**
   * 帳密登入。成功 → 存 token 並回主體資訊；失敗 → throw（帶後端 detail 訊息）。
   *
   * 刻意走原生 `fetch`（非 `authFetch`）：登入的 401 語意是「帳密錯」，不該觸發
   * 「session 失效 → 導回登入」的 handler（我們本來就在登入頁）。
   */
  async login(username: string, password: string): Promise<AuthActor> {
    const resp = await fetch(`${API_BASE}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    if (!resp.ok) {
      const detail = await _readDetail(resp);
      throw new Error(detail ?? `登入失敗（HTTP ${resp.status}）`);
    }
    const data = (await resp.json()) as LoginResult;
    setAuthToken(data.access_token);
    return data.actor;
  },

  /** 查目前 token 對應的已驗證身分（有效 → actor；否則 throw）。 */
  async me(): Promise<AuthActor> {
    const resp = await authFetch(`${API_BASE}/api/auth/me`);
    if (!resp.ok) {
      throw new Error(`身分查詢失敗（HTTP ${resp.status}）`);
    }
    return (await resp.json()) as AuthActor;
  },

  /**
   * 這台伺服器要不要登入（WMOM-20261210-05）。開網頁時先問：要登入就先只顯示登入頁，登入之前不送其他 API。
   *
   * 刻意走原生 `fetch`、不帶 token：這個端點不用登入；手上的舊 token 過期了也不該在這裡觸發「登入失效」。
   */
  async mode(): Promise<AuthMode> {
    const resp = await fetch(`${API_BASE}/api/auth/mode`);
    if (!resp.ok) {
      throw new Error(`登入模式查詢失敗（HTTP ${resp.status}）`);
    }
    const data = (await resp.json()) as Partial<AuthMode>;
    if (typeof data.login_required !== 'boolean') {
      throw new Error('登入模式查詢失敗（回應格式不對）');
    }
    return { login_required: data.login_required };
  },

  /**
   * 建立工單與派工時可以選的人：啟用中的員工與組長帳號（id、名字、角色，WMOM-20261210-05）。
   * 員工、組長、主管、管理員可以查（和建立工單一樣），其他角色 throw（帶後端的訊息）。
   */
  async assignees(): Promise<AuthActor[]> {
    const resp = await authFetch(`${API_BASE}/api/auth/assignees`);
    if (!resp.ok) {
      const detail = await _readDetail(resp);
      throw new Error(detail ?? `派工對象查詢失敗（HTTP ${resp.status}）`);
    }
    return (await resp.json()) as AuthActor[];
  },
};
