/**
 * AuthGate — 登入的關卡（WMOM-20261210-05）。
 *
 * 伺服器要求登入（`WMOM_AUTH_ENFORCE=true`，`useAuth().loginRequired`）時，登入之前只顯示登入頁、不掛
 * `children`（App 的畫面）——畫面一掛上就抓即時資料、風場、工單、tag 名稱（以前登入前就送了 6 個 API，
 * 都是 401，登入框的標題還是「連線階段已過期」）。登出、登入失效（401）時回到登入頁，`children` 卸載。
 * 還沒問到要不要登入時顯示「載入中」；伺服器不要求登入時照舊直接顯示 `children`（可以選擇登入）。
 *
 * 要登入的伺服器、重新整理時手上有存著的登入：驗過（`sessionChecked`）才掛 `children`，驗的時候顯示「載入中」。
 * 登入的人換了（別的分頁登出再換人登入，這個分頁可能直接從 A 看到 B）：`children` 以登入的帳號為 key，
 * 換人就整個重新掛上，不留上一個人抓的資料（2026-12-13 程式審查）。
 *
 * 語系直接讀 localStorage（`readStoredLang`）：`useI18n` 一掛上就抓 tag 名稱，登入前會是 401。
 */

import React from 'react';
import { useTheme } from '../theme/ThemeProvider';
import { useAuth } from '../hooks/useAuth';
import { readStoredLang } from '../hooks/useI18n';
import LoginPage from './LoginPage';

/** 整頁的底色與一行訊息（載入中；登入頁的背景）。 */
const FullPage: React.FC<{ text?: string }> = ({ text }) => {
  const { C } = useTheme();
  return (
    <div
      style={{
        background: C.bg,
        color: C.sub,
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        fontFamily: 'Manrope, system-ui, sans-serif',
        fontSize: 14,
      }}
    >
      {text}
    </div>
  );
};

const AuthGate: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const auth = useAuth();
  const lang = readStoredLang();
  if (auth.loginRequired === null) {
    return <FullPage text={lang === 'zh' ? '載入中…' : 'Loading…'} />;
  }
  if (auth.loginRequired && !auth.isAuthenticated) {
    // 不傳 onClose：沒有「稍後再說」（不登入什麼都不能做）；只有真的因為 401 被導回才寫「連線階段已過期」
    return (
      <>
        <FullPage />
        <LoginPage lang={lang} onLogin={auth.login} sessionExpired={auth.sessionExpired} />
      </>
    );
  }
  if (auth.loginRequired) {
    if (!auth.sessionChecked) {
      return <FullPage text={lang === 'zh' ? '載入中…' : 'Loading…'} />;
    }
    return <React.Fragment key={auth.actor?.id}>{children}</React.Fragment>;
  }
  return <>{children}</>;
};

export default AuthGate;
