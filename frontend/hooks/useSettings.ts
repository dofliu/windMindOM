import { useCallback, useState } from 'react';
import { type AppSettings, DataSourceType } from '../types';
import { authFetch } from '../services/authClient';
import { responseErrorText } from '../utils/responseError';

const SETTINGS_KEY = 'windFarmAppSettings_v2';
const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? 'http://localhost:8100';

const defaultSettings: AppSettings = {
    dataSource: DataSourceType.SIMULATION,
    opcDa: { server: 'localhost', progId: 'BACHMANN.OPCEnterpriseServer.2' },
    modbusTcp: { ip: '10.128.0.1', port: 502, slaveId: 1 },
    simulation: { turbineCount: 14, baseWindSpeed: 10.0, turbulenceIntensity: 0.1 },
};

/**
 * 儲存的結果。`ok: false`＝後端沒有套用：`reason` 是它擋下的原因，`null`＝連不上後端。
 */
export type SaveResult = { ok: true } | { ok: false; reason: string | null };

const SAVED: SaveResult = { ok: true };

async function post(path: string, body: Record<string, unknown>): Promise<SaveResult> {
    try {
        const res = await authFetch(`${API_BASE}${path}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        return res.ok ? SAVED : { ok: false, reason: await responseErrorText(res) };
    } catch (err) {
        console.warn(`Failed to sync ${path}:`, err instanceof Error ? err.message : err);
        return { ok: false, reason: null };
    }
}

/** 把改過的設定送到後端；沒有東西要送時當作存好了。 */
async function syncToBackend(prev: AppSettings, next: AppSettings): Promise<SaveResult> {
    if (next.dataSource === DataSourceType.OPC_DA) {
        return post('/api/config/datasource', {
            mode: 'opc_da',
            opcServer: next.opcDa.server,
            opcProgId: next.opcDa.progId,
            opcHost: next.opcDa.server,
        });
    }
    if (next.dataSource !== DataSourceType.SIMULATION) return SAVED;
    // 只送改過的，其他的後端照現在的跑（WMOM-20261223-02）。這裡的數字存在瀏覽器，不一定是這座風場現在的：以前
    // 一起送，只改風速會把別的台數的風場重建成 14 台，只改湍流會把自動風況換成固定的 10 m/s
    const { turbineCount, baseWindSpeed, turbulenceIntensity } = next.simulation;
    const changed = {
        ...(turbineCount !== prev.simulation.turbineCount ? { turbineCount } : {}),
        ...(baseWindSpeed !== prev.simulation.baseWindSpeed ? { baseWindSpeed } : {}),
        ...(turbulenceIntensity !== prev.simulation.turbulenceIntensity ? { turbulenceIntensity } : {}),
    };
    return Object.keys(changed).length > 0 ? post('/api/config/simulation', changed) : SAVED;
}

/** 這座風場現在跑幾台；連不上、沒在跑時是 null。 */
async function runningTurbineCount(): Promise<number | null> {
    try {
        const res = await authFetch(`${API_BASE}/api/config`);
        if (!res.ok) return null;
        const { turbineCount } = (await res.json()) as { turbineCount?: unknown };
        return typeof turbineCount === 'number' && turbineCount > 0 ? turbineCount : null;
    } catch {
        return null;
    }
}

export const useSettings = () => {
    const [settings, setSettings] = useState<AppSettings>(() => {
        try {
            const item = window.localStorage.getItem(SETTINGS_KEY);
            const storedSettings = item ? JSON.parse(item) : {};
            return { ...defaultSettings, ...storedSettings };
        } catch (error) {
            console.error("Error reading settings from localStorage", error);
            return defaultSettings;
        }
    });

    const saveSettings = async (newSettings: AppSettings): Promise<SaveResult> => {
        const result = await syncToBackend(settings, newSettings);
        // 沒有套用＝什麼都不存：不然每一頁顯示的都是沒有套用的資料源與數字，再按一次儲存也不會再送
        if (!result.ok) return result;
        setSettings(newSettings);
        try {
            window.localStorage.setItem(SETTINGS_KEY, JSON.stringify(newSettings));
        } catch (error) {
            console.error('Error saving settings to localStorage', error);
        }
        return result;
    };

    /** 機組數以後端為準：開設定頁時換成這座風場現在的台數，頁面顯示的才對，「有沒有改」也才比得對。 */
    const syncTurbineCount = useCallback(async (): Promise<void> => {
        const turbineCount = await runningTurbineCount();
        if (turbineCount === null) return;
        setSettings(now => (now.simulation.turbineCount === turbineCount
            ? now : { ...now, simulation: { ...now.simulation, turbineCount } }));
    }, []);

    return { settings, saveSettings, syncTurbineCount };
};
