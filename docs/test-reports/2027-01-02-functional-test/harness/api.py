import json,os,sys,time,urllib.request as u
W=os.path.dirname(os.path.abspath(__file__)); B='http://127.0.0.1:8320'; PW=json.load(open(W+'/secrets.json')); T={}
def c(m,p,b=None,who='boss',hdr=None):
    if who and who not in T: T[who]=c('POST','/api/auth/login',{'username':who,'password':PW[who]},None)[1]['access_token']
    h={'content-type':'application/json',**(hdr or {})}
    if who: h['authorization']='Bearer '+T[who]
    try: r=u.urlopen(u.Request(B+p,json.dumps(b).encode() if b is not None else None,h,method=m),timeout=180); d=r.read(); s=r.status
    except u.HTTPError as e: d=e.read(); s=e.code
    try: return s,json.loads(d or b'null')
    except ValueError: return s,d
