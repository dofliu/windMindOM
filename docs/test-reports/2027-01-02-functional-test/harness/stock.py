"""庫存與領料：建料件 → 領料單 → 送簽 → 兩階簽核 → 發料 → 領收 → 結案，核對庫存真的少了。"""
import json,uuid
from api import c
S='/path/to/demo/'; W='/api/workflow/'; F='demo13'; Q='?farm_id='+F; out=[]
def ok(n,x,note=''): out.append({'name':n,'pass':bool(x),'note':str(note)[:300]}); print('✓' if x else '✗',n,'' if x else str(note)[:500])
u={x:c('GET','/api/auth/me',who=x)[1]['id'] for x in ('chen','wang','boss','store')}; wh=str(uuid.uuid4()); have={i['sku']:i for i in c('GET',W+'inventory'+Q)[1]['items']}
for sku,name,unit,cost,new,safe in (('PS-250','煞車液壓壓力感測器','個',180,6,2),('CA-012','感測器接線 5 m','條',25,20,5),('FL-077','液壓油濾芯','個',60,1,4)):
    if sku not in have: r=c('POST',W+'inventory',{'sku':sku,'name':name,'unit':unit,'farm_id':F,'warehouse_id':wh,'unit_cost':cost,'stock_new':new,'safety_stock':safe},who='store'); print(sku,r[0], '' if r[0]<300 else r[1])
have={i['sku']:i for i in c('GET',W+'inventory'+Q)[1]['items']}; it=have['PS-250']; wo=json.load(open(S+'nextwo.json'))['id']; M=W+'material-requests'
def stock(): return next(i for i in c('GET',W+'inventory'+Q)[1]['items'] if i['sku']=='PS-250')['stock_new']
n0=stock(); body={'farm_id':F,'requester_id':u['chen'],'work_order_id':wo,'items':[{'item_id':it['id'],'estimated_qty':1}]}
r=c('POST',M,body,who='chen'); m=r[1]; ok('領料單：技師建得起來',r[0]==201 or r[0]==200,r)
st=lambda: c('GET',f"{M}/{m['id']}{Q}")[1]['status']
r=c('POST',M,{**body,'items':[{'item_id':str(uuid.uuid4()),'estimated_qty':1}]},who='chen'); ok('料件不在主檔 → 422，什麼都不建',r[0]==422,r)
r=c('POST',f"{M}/{m['id']}/dispatch{Q}",{},who='store'); ok('還沒簽完不能發料',r[0]==409,r)
r=c('POST',f"{M}/{m['id']}/submit-for-approval{Q}",{'actor_id':u['chen']},who='chen'); ok('送簽',r[0]==200,r)
def sign(who,level):
    l=c('GET',f"{W}approvals/pending{Q}&level={level}",who=who)[1]; l=l if isinstance(l,list) else l.get('items',[]); x=next((i for i in l if m['id'] in json.dumps(i)),None)
    return c('POST',f"{W}approvals/{x['step']['id']}/approve{Q}",{'actor_id':u[who],'comment':'同意'},who=who) if x else ('沒有待簽',l)
done=[]
for who,level in (('chen','employee'),('wang','leader'),('store','treasury')):
    r=sign(who,level); done.append((level,r[0])); 
ok('三階簽完 → 自動發料，庫存少 1',st()=='dispatched' and stock()==n0-1,(st(),done,n0,stock()))
before=stock(); r=c('POST',f"{M}/{m['id']}/dispatch{Q}",{'actor_id':u['store'] if 'store' in u else None},who='chen'); ok('技師不能發料（403）',r[0]==403,r)
r=c('POST',f"{M}/{m['id']}/dispatch{Q}",{},who='store'); ok('不能重複發料（409），庫存不再少',r[0]==409 and stock()==before,(r,before,stock()))
line=(c('GET',f"{M}/{m['id']}{Q}")[1]['items'])[0]; r=c('POST',f"{M}/{m['id']}/receive{Q}",{'actor_id':u['chen'],'actual_quantities':{line['id']:1}},who='chen'); ok('技師領收',r[0]==200,(r,line))
r=c('POST',f"{M}/{m['id']}/close{Q}",{'actor_id':u['wang']},who='wang'); ok('組長結案',r[0]==200 and st()=='closed',(r,st()))
a=c('GET',f"{W}inventory/{it['id']}/adjustments{Q}"); ok('庫存異動有紀錄',a[0]==200,a)
json.dump(out,open(S+'out/stock_checks.json','w'),ensure_ascii=False,indent=1); print(sum(x['pass'] for x in out),'/',len(out))
