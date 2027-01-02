#!/bin/bash
# 示範用伺服器：正式模式、全新資料夾
S=/path/to/scratch; W=$S/demo3; D=$W/data; mkdir -p $D; PY=$S/wake02/venv/bin/python
g(){ python3 -c "import json;print(json.load(open('$W/secrets.json'))['$1'])"; }
export BACKEND_PORT=8320 BACKEND_HOST=127.0.0.1 MODBUS_PORT=9320 FARM_DATA_DIR=$D DB_PATH=$D/wind_farm_data.db WMOM_AUTH_DB_URL=sqlite:///$D/auth.db
export WMOM_DEV_MODE=false WMOM_AUTH_ENFORCE=true WMOM_JWT_SECRET=$(g jwt) WMOM_ADMIN_USER=admin WMOM_ADMIN_PASSWORD=$(g admin)
export WMOM_LIVE_RESUME=true WMOM_OPCUA_ENABLE=true WMOM_RESEARCH_ENGINES=$S/engines FARM3D_DIR=$S/e3d/farm3d_page WMOM_FRONTEND_DIST=$S/e3d/dist_demo PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
cd /path/to/windMindOM
( for i in $(seq 100); do curl -s -o /dev/null http://127.0.0.1:8320/api/auth/mode && break; sleep .3; done
  for u in "wang 王組長 leader" "chen 陳工程師 employee" "boss 林主管 supervisor"; do set -- $u; g $1 | $PY tools/manage_users.py create $1 --name $2 --role $3 --password-stdin; done; echo USERS_READY ) &
exec $PY run.py
