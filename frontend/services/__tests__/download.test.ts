/**
 * 帶登入憑證的下載（WMOM-20261207-02）：window.open 不帶 Authorization，要登入的部署會 401。
 */
import { describe, it, expect, afterEach, vi, type Mock } from 'vitest';

import { setAuthToken, clearAuthToken } from '../authClient';
import { downloadBlob } from '../reportingService';
import { downloadWithAuth, filenameFromDisposition } from '../download';

vi.mock('../reportingService', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../reportingService')>();
  return { ...actual, downloadBlob: vi.fn() };
});
const downloadBlobMock = downloadBlob as unknown as Mock;

afterEach(() => {
  vi.unstubAllGlobals();
  downloadBlobMock.mockClear();
  clearAuthToken();
});

describe('filenameFromDisposition', () => {
  it('取後端給的檔名', () => {
    expect(filenameFromDisposition('attachment; filename=WT001_history.csv')).toBe('WT001_history.csv');
    expect(filenameFromDisposition('attachment; filename="a b.csv"')).toBe('a b.csv');
    expect(filenameFromDisposition("attachment; filename*=UTF-8''%E9%A2%A8.csv")).toBe('風.csv');
  });

  it('沒有檔名回 null', () => {
    expect(filenameFromDisposition(null)).toBeNull();
    expect(filenameFromDisposition('attachment')).toBeNull();
  });
});

describe('downloadWithAuth', () => {
  it('帶 Authorization 取回內容，存成後端給的檔名', async () => {
    setAuthToken('tok');
    const fetchMock = vi.fn(async () => new Response('a,b\n', {
      status: 200, headers: { 'Content-Disposition': 'attachment; filename=events_export.csv' },
    }));
    vi.stubGlobal('fetch', fetchMock);
    await downloadWithAuth('/api/export/events?format=csv', 'fallback.csv');
    const init = (fetchMock.mock.calls[0] as unknown[])[1] as RequestInit;
    expect((init.headers as Record<string, string>).Authorization).toBe('Bearer tok');
    expect(downloadBlobMock).toHaveBeenCalledTimes(1);
    expect(downloadBlobMock.mock.calls[0][1]).toBe('events_export.csv');
  });

  it('沒有檔名用預設的；不是 2xx 丟錯、不下載', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response('x', { status: 200 })));
    await downloadWithAuth('/api/export/history', 'WT001_history.csv');
    expect(downloadBlobMock.mock.calls[0][1]).toBe('WT001_history.csv');
    vi.stubGlobal('fetch', vi.fn(async () => new Response('no', { status: 401 })));
    await expect(downloadWithAuth('/api/export/history', 'x.csv')).rejects.toThrow('401');
    expect(downloadBlobMock).toHaveBeenCalledTimes(1);
  });
});
