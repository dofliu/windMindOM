#!/bin/bash
# 還原測試＋示範用伺服器：把回填結束那一刻的線上備份放進新的資料夾，照部署文件 §8.4 啟動（另一個 port）。
set -e
S=/tmp/claude-0/s/495216176644/scratchpad
B=$S/lr2/backup_at_backfill
D=$S/full2/demo/data
rm -rf "$D"; mkdir -p "$D"
cp -r "$B"/data/. "$D"/
[ -f "$B/wmom_auth.db" ] && cp "$B/wmom_auth.db" "$D/wmom_auth.db"
ls -la "$D" "$D"/farms/* | head -30
cd /workspace/windMindOM
export BACKEND_PORT=8205 BACKEND_HOST=127.0.0.1 MODBUS_PORT=5025 FARM_DATA_DIR="$D" DB_PATH="$D/wind_farm_data.db" \
  WMOM_AUTH_DB_URL="sqlite:///$D/wmom_auth.db" WMOM_FRONTEND_DIST=frontend/dist WMOM_DEV_MODE=false WMOM_AUTH_ENFORCE=true \
  WMOM_JWT_SECRET="$DEMO_JWT_SECRET" WMOM_ADMIN_USER=admin WMOM_ADMIN_PASSWORD="$DEMO_ADMIN_PW" \
  WMOM_AUTOSTART_SOURCE=simulation WMOM_LIVE_RESUME=true WMOM_RAW_RETENTION_DAYS=183 WMOM_RAW_HOT_DAYS=3 PYTHONUNBUFFERED=1
env | grep -E "^(BACKEND|MODBUS|FARM_DATA|DB_PATH|WMOM_)" > "$S/full2/demo/env.txt"
nohup python run.py > "$S/full2/demo/server.log" 2>&1 &
echo $! > "$S/full2/demo/server.pid"
echo started pid $(cat "$S/full2/demo/server.pid")
