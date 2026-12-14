/**
 * responseError — 從失敗的回應讀出給使用者看的訊息（WMOM-20261210-06）。
 *
 * 設定類端點會檢查輸入（範圍、型別、不存在的機組），擋下來時：
 *   - 手寫的檢查回 400，`detail` 是一句話（例：`time_scale 必須不小於 1、不大於 86400（收到 0）`）；
 *   - Pydantic 模型的檢查回 422，`detail` 是欄位錯誤的陣列（`[{loc: ['body', 'voltageV'], msg, ...}]`）。
 * 頁面以前不看回應（設定頁的電網照樣顯示「已套用」）或一律說「無法連線」；改成顯示這裡讀出的原因。
 */

interface FieldError {
  loc?: unknown;
  msg?: unknown;
}

function fieldErrorText(item: unknown): string {
  if (item && typeof item === 'object') {
    const { loc, msg } = item as FieldError;
    if (typeof msg === 'string') {
      // loc 的第一段是位置（body / query / path），留欄位名稱
      const field = Array.isArray(loc) ? loc.slice(1).map(String).join('.') : '';
      return field ? `${field}: ${msg}` : msg;
    }
  }
  return JSON.stringify(item);
}

/**
 * 讀出失敗的原因：`detail` 是字串就照用、是欄位錯誤的陣列就逐項寫成「欄位: 原因」；
 * 讀不到（不是 JSON、沒有 detail）時回 `HTTP {狀態碼}`。
 */
export async function responseErrorText(res: Response): Promise<string> {
  try {
    const data = (await res.json()) as { detail?: unknown } | null;
    const detail = data?.detail;
    if (typeof detail === 'string') {
      if (detail) return detail;
    } else if (Array.isArray(detail)) {
      if (detail.length) return detail.map(fieldErrorText).join('; ');
    } else if (detail !== undefined && detail !== null) {
      return JSON.stringify(detail);
    }
  } catch {
    // 不是 JSON：留狀態碼
  }
  return `HTTP ${res.status}`;
}
