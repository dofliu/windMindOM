"""題庫對外交付：盲測版資料包不含答案；回放用一次性的 token 收得到、假的 token 連不上。"""
import asyncio,io,json,zipfile,urllib.request as u
from api import c,T,B
from websockets.asyncio.client import connect
S='/path/to/demo/'; sid=json.load(open(S+'state.json'))['scenario']; out=[]
def ok(n,x,note=''): out.append({'name':n,'pass':bool(x),'note':str(note)[:300]}); print('✓' if x else '✗',n,'' if x else str(note)[:600])
c('GET','/api/auth/me'); names=[s.get('id') or s.get('scenario_id') for s in c('GET','/api/faults/scenarios')[1]]
def get(p): return zipfile.ZipFile(io.BytesIO(u.urlopen(u.Request(B+p,headers={'authorization':'Bearer '+T['boss']}),timeout=100).read()))
blind,full=get(f'/api/scenarios/{sid}/pack'),get(f'/api/scenarios/{sid}/pack/full'); txt=b''.join(blind.read(n) for n in blind.namelist() if n.endswith(('.json','.jsonl'))).decode()
ok('盲測版資料包沒有答案、情境名稱、故障名稱；完整版有答案',not any('ground_truth' in n for n in blind.namelist()) and any('ground_truth' in n for n in full.namelist()) and names and not [n for n in names if n in txt] and '示範' not in txt,(blind.namelist(),[n for n in names if n in txt]))
r=c('POST',f'/api/scenarios/{sid}/replay-runs',{'mode':'practice','speed':600,'label':'demo'}); run=r[1]; ok('建立練習回放',r[0] in(200,201),r)
if r[0]<300:
    j=run.get('run',run); tok=run.get('token') or j.get('token'); rid=j.get('run_id') or j.get('id'); W=B.replace('http','ws')+'/ws/replay'
    async def go(t):
        m=[]
        async with connect(W,additional_headers={'Authorization':'Bearer '+t},max_size=2**26,proxy=None) as w:
            try:
                async with asyncio.timeout(8):
                    async for x in w:
                        m.append(json.loads(x))
                        if len(m)>40: break
            except TimeoutError: pass
        return m
    m=asyncio.run(go(tok)); k={}; [k.__setitem__(x.get('type'),k.get(x.get('type'),0)+1) for x in m]; ok('回放收得到讀值，內容沒有故障名稱',sum(v for a,v in k.items() if 'read' in str(a))>3 and not [n for n in names if n in json.dumps(m)],k); print(k)
    try: bad=asyncio.run(go('bad-token')); ok('假的回放 token 被擋',not [x for x in bad if 'read' in str(x.get('type'))],bad[:1])
    except Exception as e: ok('假的回放 token 被擋',True,e)
json.dump(out,open(S+'out/replay_checks.json','w'),ensure_ascii=False,indent=1); print(sum(x['pass'] for x in out),'/',len(out))
