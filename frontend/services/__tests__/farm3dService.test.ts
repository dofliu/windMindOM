/** 3D 入口的後端介面（WMOM-20261229-01）。 */

import { gzipSync } from 'node:zlib';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { activateFarm, createSiteFarm, decodePack, fetchSitePack, isSiteLayout, requestPagePass, type Farm3DStatus } from '../farm3dService';

const reply = (status: number, body: unknown = null) =>
  new Response(status === 204 ? null : typeof body === 'string' ? body : JSON.stringify(body), { status });
const packed = (value: unknown) => gzipSync(JSON.stringify(value)).toString('base64');

afterEach(() => vi.unstubAllGlobals());

describe('場址資料', () => {
  it('解開 gzip＋base64，中文不壞', async () => {
    expect(await decodePack(`${packed({ name: '場址', wt: [1, 2] })}\n`)).toEqual({ name: '場址', wt: [1, 2] });
  });

  it('從同一個網站讀，檔名裡的特殊字元會轉義', async () => {
    const fetchMock = vi.fn(async () => reply(200, packed({ ok: 1 })));
    vi.stubGlobal('fetch', fetchMock);
    expect(await fetchSitePack('geo/my site.txt')).toEqual({ ok: 1 });
    expect(fetchMock).toHaveBeenCalledWith('/farm3d/geo/my%20site.txt');
  });
});

describe('requestPagePass', () => {
  it('204 才算數：網站沒有轉給後端時會回 200 的網頁，要說清楚', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => reply(204)));
    await expect(requestPagePass()).resolves.toBeUndefined();
    vi.stubGlobal('fetch', vi.fn(async () => reply(200, '<!doctype html>')));
    await expect(requestPagePass()).rejects.toThrow('/farm3d');
  });
});

describe('建立場址的風場', () => {
  const positions = [{ lat: 20, lon: 125 }, { lat: 20.01, lon: 125 }];

  it('照座標建立、再切換過去；要補歷史才帶天數', async () => {
    const sent: [string, unknown][] = [];
    vi.stubGlobal('fetch', vi.fn(async (url: string, init: RequestInit) => {
      sent.push([url.replace(/^.*\/api/, '/api'), JSON.parse(init.body as string)]);
      return reply(200, { farm: { farm_id: '場 1' } });
    }));
    expect(await createSiteFarm('新風場', positions)).toBe('場 1');
    await activateFarm('場 1', 7);
    expect(sent).toEqual([
      ['/api/farms', { name: '新風場', preset: 'z72_2mw', turbine_count: 2, layout: { positions } }],
      [`/api/farms/${encodeURIComponent('場 1')}/activate`, { backfill_days: 7 }],
    ]);
    sent.length = 0;
    await activateFarm('場 1', 0);
    expect(sent[0][1]).toEqual({});
  });

  it('後端說明的原因原樣給出來', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => reply(409, { detail: '正在產生情境' })));
    await expect(createSiteFarm('x', positions)).rejects.toThrow('正在產生情境');
    await expect(activateFarm('x', 0)).rejects.toThrow('正在產生情境');
  });
});

describe('isSiteLayout', () => {
  const site: [number, number][] = [[-50, -250], [0, 0], [50, 250]];
  const status = { positions_m: site, same_place_m: 50 } as Farm3DStatus;
  const moved = (dx: number, dy: number) => site.map(([x, y]): [number, number] => [x + dx, y + dy]);

  it('原點不同、差一點點都算同一個排列', () => {
    expect(isSiteLayout(status, moved(500_000, 2_600_000))).toBe(true);
    expect(isSiteLayout(status, [[-50, -250], [30, 0], [50, 250]])).toBe(true);
  });

  it('順序不同、台數不同、位置不同、沒有場址都不算', () => {
    expect(isSiteLayout(status, [...site].reverse())).toBe(false);
    expect(isSiteLayout(status, site.slice(1))).toBe(false);
    expect(isSiteLayout(status, [[-50, -250], [200, 0], [50, 250]])).toBe(false);
    expect(isSiteLayout({ ...status, positions_m: [] }, [])).toBe(false);
  });
});
