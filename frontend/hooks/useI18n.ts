import { useState, useEffect, useCallback } from 'react';
import type { ScadaTagI18n } from '../types';
import { authFetch } from '../services/authClient';

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? 'http://localhost:8100';
const STORAGE_KEY = 'windFarmLang';

export type Lang = 'en' | 'zh';

/**
 * 存在 localStorage 的語系（沒有就中文）。不呼叫 API：登入之前的畫面（登入頁）也用它（WMOM-20261210-05——
 * `useI18n` 一掛上就抓 tag 名稱，要登入的伺服器在登入前會回 401）。
 */
export const readStoredLang = (): Lang => (localStorage.getItem(STORAGE_KEY) as Lang) || 'zh';

export const useI18n = () => {
  const [lang, setLangState] = useState<Lang>(readStoredLang);
  const [tagLabels, setTagLabels] = useState<ScadaTagI18n>({});

  useEffect(() => {
    authFetch(`${API_BASE}/api/i18n/tags/all`)
      .then(res => res.json())
      .then(setTagLabels)
      .catch(() => {});
  }, []);

  const setLang = useCallback((newLang: Lang) => {
    setLangState(newLang);
    localStorage.setItem(STORAGE_KEY, newLang);
  }, []);

  const t = useCallback((tagId: string): string => {
    const entry = tagLabels[tagId];
    if (!entry) return tagId;
    return lang === 'zh' ? entry.zh : entry.en;
  }, [tagLabels, lang]);

  // UI labels (non-SCADA)
  const ui = useCallback((en: string, zh: string): string => {
    return lang === 'zh' ? zh : en;
  }, [lang]);

  return { lang, setLang, t, ui };
};
