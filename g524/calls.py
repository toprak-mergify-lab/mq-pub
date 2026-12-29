"""Runs inside a job of our own repository: fixed list of requests with the job's own Mergify token, 2 s apart.
Prints status and the first characters of the answer, never the token. Own organisations only."""
import os,sys,json,gzip,time,urllib.request,urllib.error
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from traces import build
T=os.environ['MTOK']; OWN=('toprak-mergify-lab','toprak-mergify-lab2'); n=0
def call(m,p,body=None,raw=None,h=None,label=''):
    global n; time.sleep(2); n+=1
    assert any(f'/{o}/' in p.lower()+'/' for o in OWN),'own organisations only'
    d=json.dumps(body).encode() if body is not None else raw
    hd={'Authorization':'Bearer '+T,'Accept':'application/json','User-Agent':'hackerone-toprakekerr-test'}
    if body is not None: hd['Content-Type']='application/json'
    hd.update(h or {})
    try: x=urllib.request.urlopen(urllib.request.Request('https://api.mergify.com/v1'+p,data=d,method=m,headers=hd),timeout=40); st,b=x.status,x.read().decode('utf8','replace')
    except urllib.error.HTTPError as e: st,b=e.code,e.read().decode('utf8','replace')
    except Exception as e: st,b=0,type(e).__name__
    print(f'CALL {label} {m} {p} -> {st} {b[:LEN]}'.replace('\n',' '),flush=True)
    if st==429: print('INFO stop on 429'); sys.exit()
plan=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/plan.json')); LEN=plan.get('len',260)
sha=os.environ['GITHUB_SHA']
for c in plan['calls']:
    p=c['p'].replace('{sha}',sha)
    if 'trace' in c:
        t=c['trace']; b=gzip.compress(build(t['repo'],t['id'],t['name'],t.get('sha',sha).replace('{sha}',sha),t.get('branch','main'),t.get('status','passed'),int(os.environ['GITHUB_RUN_ID'])))
        call('POST',p,raw=b,h={'Content-Type':'application/x-protobuf','Content-Encoding':'gzip'},label=c['l'])
    else: call(c.get('m','GET'),p,json.loads(json.dumps(c['b']).replace('{sha}',sha)) if 'b' in c else None,label=c['l'],h=c.get('h'))
