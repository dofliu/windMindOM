"""介面層的功能測試：每個 GET 用五種身分打一遍、對外 API、WebSocket、Modbus、OPC UA、錯誤輸入、備份。"""
import asyncio,json,os,re,subprocess,sys,time
from api import c,B,PW,T
S='/path/to/scratch'; W=S+'/demo3'; R='/path/to/windMindOM'; PY=S+'/wake02/venv/bin/python'; st=json.load(open(W+'/state.json')); out=[]
def ok(name,cond,note=''): out.append({'name':name,'pass':bool(cond),'note':str(note)[:400]}); print('✓' if cond else '✗',name,'' if cond else str(note)[:300])
ENV={**os.environ,'FARM_DATA_DIR':W+'/data','DB_PATH':W+'/data/wind_farm_data.db','WMOM_AUTH_DB_URL':f'sqlite:///{W}/data/auth.db'}
o=json.load(open(W+'/openapi.json')); F='demo13'
wo=[w for w in c('GET',f'/api/workflow/work-orders?farm_id={F}&limit=200')[1]['items']]; w0=next((w for w in wo if w['business_key']==st.get('wo')),wo[0])
def first(path,key,idk='id'):
    r=c('GET',path,who='admin')[1]; l=r if isinstance(r,list) else r.get(key) or next((v for v in r.values() if isinstance(v,list)),[]); return l[0][idk] if l else None
NO='00000000-0000-4000-8000-000000000000'
import datetime as dt
T1=c('GET','/api/operations/finance')[1]['end']; T0=(dt.datetime.fromisoformat(T1)-dt.timedelta(hours=6)).isoformat()
val={'farm_id':F,'turbine_id':'WT001','turbine_ids':'WT001,WT002','start':T0,'end':T1,'work_order_id':w0['id'],'business_key':w0['business_key'],
 'scenario_id':st['scenario'],'ids':str(st['scenario']),'level':'employee','employee_id':NO,'work_date':'2027-01-02','run_id':st['yawRun'],'name':'page.json','item_id':first(f'/api/workflow/inventory?farm_id={F}','items'),'material_request_id':NO,'schedule_id':NO,'form_id':NO,'chain_id':NO}
key=json.loads(json.dumps(subprocess.run([PY,'tools/external_api_keys.py','create','demo-check'],cwd=R,env=ENV,capture_output=True,text=True).stdout)); KEY=key.splitlines()[1].strip()
from urllib.parse import quote
table={}; five=[]; n=0
for p,d in o['paths'].items():
    if 'get' not in d or p=='/farm3d/{name}': continue
    prm=d['get'].get('parameters',[]); path=p; q=[]
    for x in prm:
        if x['in']=='path': path=path.replace('{'+x['name']+'}',quote(str(val.get(x['name'],'x')),safe=''))
        elif x['in']=='query' and x.get('required'): q.append(x['name']+'='+quote(str(val.get(x['name'],'x')),safe=''))
    if p.startswith('/api/maintenance/work-orders/{'): path='/api/maintenance/work-orders/1'
    if p.startswith('/api/replay-runs/'): path=path.replace(str(st['yawRun']),'999999')
    u=path+('?'+'&'.join(q) if q else ''); row={}
    for who in (None,'chen','wang','boss','admin'):
        ext=p.startswith('/api/ext/'); s,b=c('GET',u,who=who,hdr={'X-API-Key':KEY} if ext and who=='admin' else None) if not(ext and who=='admin') else c('GET',u,who=None,hdr={'X-API-Key':KEY})
        row[who or '-']=s; n+=1
        if s>=500: five.append((u,who,s,str(b)[:120]))
    table[p]=row
json.dump(table,open(W+'/out/get_matrix.json','w'),indent=1)
PUBLIC={'/api/auth/mode','/api/health'}
ok(f'{len(table)} 個 GET 端點 × 5 種身分（{n} 個請求）沒有 5xx',not five,five)
bad=[(p,r['-']) for p,r in table.items() if r['-'] not in(401,) and p not in PUBLIC]; ok('沒有登入時只有登入方式與健康檢查看得到',not bad,bad)
bad=[(p,r) for p,r in table.items() if not p.startswith('/api/ext/') and r['admin'] not in(200,404) and not(p=='/api/scenarios/compare' and r['admin']==400)]  # 比較要兩個以上的情境，只給一個時 400 是對的
print(bad); ok('管理員每個端點都拿得到（或查無這筆）',not bad,bad)
ans=['/api/faults/scenarios','/api/faults/test-plans','/api/operations/fault-records','/api/operations/live-ground-truth','/api/scenarios','/api/scenarios/{scenario_id}/ground-truth','/api/scenarios/{scenario_id}/pack/full','/api/config/wind','/api/config/grid','/api/operations/availability','/api/turbines/{turbine_id}/fatigue-alarms','/api/operations/fault-generator','/api/faults/active']
bad=[(p,table[p]) for p in ans if table[p]['chen']!=403 or table[p]['wang']!=403 or table[p]['boss']!=200]; ok('故障答案只有主管看得到（技師、組長 403）',not bad,bad)
ex={p:r for p,r in table.items() if p.startswith('/api/ext/')}; ok(f'對外 API 的 {len(ex)} 個端點：金鑰 200，登入的帳號不能用',all(r['admin']==200 and r['boss']==401 for r in ex.values()),ex)
sc=[x for x in c('GET','/api/faults/scenarios')[1]]; names=[s.get('id') or s.get('scenario_id') for s in (sc if isinstance(sc,list) else sc.get('scenarios',[]))]; H={'X-API-Key':KEY}; blob=''
for p in ('/status','/farm','/readings/latest','/events?limit=1000','/alarms/active','/work-orders',f"/work-orders/{w0['business_key']}/briefing"): blob+=json.dumps(c('GET','/api/ext/v1'+p,who=None,hdr=H)[1],ensure_ascii=False)
hit=[x for x in names if x and x in blob]+[k for k in ('fault_injected','maintenance_lock','WVIB_TthDef','示範風場') if k in blob]; ok(f'對外資料（{len(blob)//1024} KB）沒有故障情境、注入資訊、風場名稱',names and len(blob)>20000 and not hit,hit or names[:2])
staff=c('GET','/api/turbines',who='chen')[1]; boss=c('GET','/api/turbines')[1]; L=lambda r:r if isinstance(r,list) else r['turbines']; ok('技師的即時讀值裡沒有 activeFaults',all(not t.get('activeFaults') for t in L(staff)),'')
import websockets
async def ws(tok):
    async with websockets.connect(B.replace('http','ws')+'/ws/realtime') as w:
        await w.send(json.dumps({'type':'auth','token':tok}))
        try:
            for _ in range(4):
                d=json.loads(await asyncio.wait_for(w.recv(),15))
                if 'turbines' in json.dumps(d)[:400] or isinstance(d,list) or d.get('data'): return len(json.dumps(d)),d
            return 0,d
        except websockets.ConnectionClosed as e: return e.code,None
a=asyncio.run(ws(T['boss'])); z=asyncio.run(ws('bad')); ok('即時資料（WebSocket）：登入收得到、假的登入被關掉',a[0]>1000 and (z[0]==4401 or (z[1] or {}).get('code')==4401),(a[0],z))
from pymodbus.client import ModbusTcpClient
ms=c('GET','/api/modbus/status')[1]; mc=ModbusTcpClient('127.0.0.1',port=9320); mc.connect(); v=mc.read_holding_registers(224,count=1,slave=1).registers[0]; rest=L(c('GET','/api/turbines')[1])[0]['scadaTags']['WTUR_TurSt']; ok('Modbus：224 讀到的機組狀態和 REST 一樣',v==int(rest),(v,rest,ms)); mc.close()
sys.path[:0]=[R+'/modules/monitoring',R]; cwd=os.getcwd(); os.chdir('/path/to/demo')
from asyncua import Client,ua
from server import opcua_server as ou, scenario_pack as sp
ep=re.search(r'opc\.tcp://[^\s"\']+',open(W+'/server.log').read()); 
async def opc():
    async with Client(ep.group(0)) as k:
        i=await k.get_namespace_index(ou.NAMESPACE_URI); cols=sp.pack_columns(); good=0
        for col in cols:
            try: await k.get_node(ua.NodeId(ou.value_item_id('WT001',col),i)).read_data_value(raise_on_bad_status=False); good+=1
            except Exception: pass
        x=next(q for q in cols if q.name=='WTUR_TurSt' or 'WTUR_TurSt' in map(str,vars(q.tag).values())); node=k.get_node(ua.NodeId(ou.value_item_id('WT001',x),i)); val_=await node.read_value()
        try: await node.write_value(ua.DataValue(ua.Variant(1,ua.VariantType.Int16))); w='accepted'
        except Exception as e: w=type(e).__name__
        return good,len(cols),val_,w
if ep: g=asyncio.run(opc()); ok(f'OPC UA：{g[1]} 個欄位都讀得到、值一樣、不能寫',g[0]==g[1] and int(g[2])==int(rest) and g[3]!='accepted',g)
else: ok('OPC UA 有開',False,'log 裡沒有位址')
for nme,args,want in (('不存在的機組 → 404',('GET','/api/turbines/WT999'),404),('不存在的風場 → 404',('GET','/api/workflow/work-orders?farm_id=../x'),404),('風速 NaN → 擋下',('POST','/api/config/wind',{'windSpeed':'NaN'}),422),('研究台：風速太靠近切入 → 422',('POST','/api/research/runs',{'card':'yaw_steering','params':{'farm_id':'iea740_regular','turned':'front','wind':{'kind':'steady','direction_deg':270,'speed_m_s':4}}}),422),('技師不能注入故障 → 403',('POST','/api/faults/inject',{'turbine_id':'WT001','scenario_id':names[0]},'chen'),403)):
    s=c(*args); ok(nme,s[0]==want or (want==422 and s[0]==400),s)
import sqlite3,shutil,glob
bd=W+'/backup_out'; shutil.rmtree(bd,ignore_errors=True); t=time.time(); r=subprocess.run([PY,'tools/backup_data.py','--dest',bd,'--data-dir',W+'/data'],cwd=R,env=ENV,capture_output=True,text=True); sec=round(time.time()-t,1)
dbs=[x for x in glob.glob(bd+'/**/*.db',recursive=True)]; good=[]
for x in dbs:
    k=sqlite3.connect(x); good.append(k.execute('pragma integrity_check').fetchone()[0]); k.close()
ok(f'備份：伺服器運轉中複製 {len(dbs)} 個資料庫（{sec} 秒），完整性檢查都通過',r.returncode==0 and dbs and set(good)=={'ok'},(r.returncode,r.stderr[-300:],good))
json.dump(out,open(W+'/out/api_checks.json','w'),ensure_ascii=False,indent=1); print(sum(x['pass'] for x in out),'/',len(out))
