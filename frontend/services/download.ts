/**
 * 帶登入憑證的檔案下載（WMOM-20261207-02）。
 *
 * `window.open(url)` 開新分頁時瀏覽器不帶 `Authorization` header：要登入的部署（`WMOM_AUTH_ENFORCE=true`，
 * 長期運轉一律這樣設）會拿到 401。改用 `authFetch` 取回內容、再用 `downloadBlob` 觸發下載。
 */
import { authFetch } from './authClient';
import { downloadBlob } from './reportingService';

/** 從 `Content-Disposition` 取檔名；沒有時回 null。 */
export function filenameFromDisposition(disposition: string | null): string | null {
  if (!disposition) return null;
  const match = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(disposition);
  if (!match) return null;
  try {
    return decodeURIComponent(match[1].trim());
  } catch {
    return match[1].trim();
  }
}

/**
 * 帶登入憑證下載 `url`，存成後端給的檔名（沒有就用 `fallbackName`）。
 *
 * @throws 回應不是 2xx 時丟錯（呼叫端決定怎麼顯示）。
 */
export async function downloadWithAuth(url: string, fallbackName: string): Promise<void> {
  const resp = await authFetch(url);
  if (!resp.ok) {
    throw new Error(`下載失敗：HTTP ${resp.status}`);
  }
  const blob = await resp.blob();
  downloadBlob(blob, filenameFromDisposition(resp.headers.get('Content-Disposition')) ?? fallbackName);
}
