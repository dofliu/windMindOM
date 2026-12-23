import { useState } from 'react';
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
    const countChanged = prev.simulation.turbineCount !== next.simulation.turbineCount;
    if (
        !countChanged &&
        prev.simulation.baseWindSpeed === next.simulation.baseWindSpeed &&
        prev.simulation.turbulenceIntensity === next.simulation.turbulenceIntensity
    ) {
        return SAVED;
    }
    return post('/api/config/simulation', {
        // 機組數沒改就不送：這裡的數字存在瀏覽器（預設 14），不一定是現在這座風場的，送出去會把風場重建成它
        ...(countChanged ? { turbineCount: next.simulation.turbineCount } : {}),
        baseWindSpeed: next.simulation.baseWindSpeed,
        turbulenceIntensity: next.simulation.turbulenceIntensity,
    });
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
        // 後端沒有套用的模擬參數不留：留著的話，畫面顯示的不是實際在跑的，再按一次儲存也不會再送
        const kept = result.ok ? newSettings : { ...newSettings, simulation: settings.simulation };
        setSettings(kept);
        try {
            window.localStorage.setItem(SETTINGS_KEY, JSON.stringify(kept));
        } catch (error) {
            console.error('Error saving settings to localStorage', error);
        }
        return result;
    };

    return { settings, saveSettings };
};
