import json,time
from api import c
W='/api/workflow/work-orders'
print(c('POST','/api/faults/inject',{'scenarioId':'yaw_brake_pressure_sensor_fault','turbineId':'WT005','severityRate':0.05})[0])
w=None
for _ in range(20):
    w=next((x for x in c('GET',W+'?farm_id=demo13&limit=50')[1]['items'] if x['turbine_id']=='WT005' and x['status']=='draft'),None)
    if w: break
    time.sleep(2)
print(w['business_key'] if w else None)
a=[x for x in c('GET','/api/auth/assignees')[1]]; a=a if isinstance(a,list) else a['assignees']; u=next(x for x in a if '陳' in str(x)); print(u)
s=json.load(open('/path/to/demo/openapi.json'))
for p in s['paths']:
    if 'work-orders/{' in p and ('dispatch' in p or 'start' in p or 'assign' in p): print(p, json.dumps(s['paths'][p])[:300])
json.dump({'id':w['id'],'u':u},open('/path/to/demo/nextwo.json','w'))
time.sleep(3)
print(c('POST',f"{W}/{w['id']}/dispatch",{'actor_id':u['id'],'assignee_id':u['id']})[0], c('POST',f"{W}/{w['id']}/start-work",{'require_weather_window':False},who='chen')[0])
