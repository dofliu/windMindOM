/**
 * responseErrorText 測試（WMOM-20261210-06）。
 *
 * 設定類端點擋下輸入時回 400（`detail` 是一句話）或 422（`detail` 是 Pydantic 的欄位錯誤陣列）；
 * 頁面要顯示原因，不是「已套用」或「無法連線」。
 */

import { describe, it, expect } from 'vitest';
import { responseErrorText } from '../responseError';

function jsonResponse(status: number, body: unknown): Response {
  return { ok: false, status, json: async () => body } as unknown as Response;
}

describe('responseErrorText', () => {
  it('400 的 detail 是一句話：照用', async () => {
    const res = jsonResponse(400, { detail: 'time_scale 必須不小於 1、不大於 86400（收到 0）' });
    expect(await responseErrorText(res)).toBe('time_scale 必須不小於 1、不大於 86400（收到 0）');
  });

  it('422 的 detail 是欄位錯誤：逐項寫成「欄位: 原因」，拿掉位置（body）', async () => {
    const res = jsonResponse(422, {
      detail: [
        { loc: ['body', 'voltageV'], msg: 'Input should be greater than or equal to 0', type: 'greater_than_equal' },
        { loc: ['body', 'frequencyHz'], msg: 'voltageV 必須不大於 7000', type: 'value_error' },
      ],
    });
    expect(await responseErrorText(res)).toBe(
      'voltageV: Input should be greater than or equal to 0; frequencyHz: voltageV 必須不大於 7000',
    );
  });

  it('只有位置沒有欄位的錯誤（整個 body 不對）：只留原因', async () => {
    const res = jsonResponse(422, { detail: [{ loc: ['body'], msg: 'Field required' }] });
    expect(await responseErrorText(res)).toBe('Field required');
  });

  it('不認得的格式：照 JSON 寫出來', async () => {
    expect(await responseErrorText(jsonResponse(409, { detail: { reason: 'busy' } }))).toBe('{"reason":"busy"}');
    expect(await responseErrorText(jsonResponse(422, { detail: [42] }))).toBe('42');
  });

  it('讀不到原因（不是 JSON、沒有 detail）：回狀態碼', async () => {
    const notJson = {
      ok: false,
      status: 502,
      json: async () => {
        throw new SyntaxError('Unexpected token <');
      },
    } as unknown as Response;
    expect(await responseErrorText(notJson)).toBe('HTTP 502');
    expect(await responseErrorText(jsonResponse(500, {}))).toBe('HTTP 500');
    expect(await responseErrorText(jsonResponse(500, null))).toBe('HTTP 500');
    expect(await responseErrorText(jsonResponse(400, { detail: '' }))).toBe('HTTP 400');
  });
});
