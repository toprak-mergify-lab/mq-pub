"""Test 1: build one OTLP upload (JSON is not accepted by the route, so protobuf written by hand, no library).
usage: traces.py <token-file> <path-owner/repo> <attr-owner/repo> <attr-repo-id> <marker> [--dry]
The path names our own repository; the resource attributes name another OWN repository (lab / lab2 only)."""
import sys,os,gzip,struct,time,secrets
if __name__=="__main__": sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def vi(n):
    o=b''
    while True:
        b=n&127; n>>=7
        o+=bytes([b|(128 if n else 0)])
        if not n: return o
def ld(f,b): return vi(f<<3|2)+vi(len(b))+b
def s(f,t): return ld(f,t.encode())
def val(v):
    if isinstance(v,bool): return vi(2<<3)+vi(int(v))
    if isinstance(v,int): return vi(3<<3)+vi(v)
    return s(1,v)
def kv(k,v): return s(1,k)+ld(2,val(v))
def fx(f,n): return vi(f<<3|1)+struct.pack('<Q',n)
def span(tr,sp,parent,name,attrs,status,t0,t1):
    b=ld(1,tr)+ld(2,sp)+(ld(4,parent) if parent else b'')+s(5,name)+vi(6<<3)+vi(1)+fx(7,t0)+fx(8,t1)
    for k,v in attrs.items(): b+=ld(9,kv(k,v))
    return b+ld(15,vi(3<<3)+vi(status))
def build(attr_repo,attr_id,marker,sha,branch='main',status='passed',run_id=1):
    res={'service.name':'pytest-mergify','test.framework':'pytest','test.framework.version':'8.4.0','cicd.provider.name':'github_actions',
     'cicd.pipeline.name':'g524','cicd.pipeline.task.name':'tests','cicd.pipeline.run.id':run_id,'cicd.pipeline.run.attempt':1,
     'vcs.ref.head.name':branch,'vcs.ref.head.type':'branch','vcs.ref.head.revision':sha,'vcs.repository.name':attr_repo,
     'vcs.repository.id':attr_id,'vcs.repository.url.full':'https://github.com/'+attr_repo,'test.run.id':secrets.token_hex(8)}
    t=time.time_ns(); tr=secrets.token_bytes(16); a=secrets.token_bytes(8)
    case={'test.scope':'case','test.case.name':marker,'test.case.result.status':status,'code.function':marker,'code.filepath':'tests/test_g524.py','code.file.path':'tests/test_g524.py','code.line.number':1,'code.namespace':''}
    sp=[span(tr,a,None,'pytest session start',{'test.scope':'session'},1,t-2*10**9,t),
        span(tr,secrets.token_bytes(8),a,marker,case,1 if status=='passed' else 2,t-10**9,t)]
    rs=ld(1,b''.join(ld(1,kv(k,v)) for k,v in res.items()))+ld(2,ld(1,s(1,'pytest-mergify'))+b''.join(ld(2,x) for x in sp))
    return ld(1,rs)
if __name__=='__main__':
    tf,path,ar,aid,marker=sys.argv[1:6]; sha=os.environ.get('SHA','0'*40)
    assert all(x.split('/')[0] in('toprak-mergify-lab','toprak-mergify-lab2') for x in(path,ar)),'own test organisations only'
    b=build(ar,int(aid),marker,sha,os.environ.get('BRANCH','main'),os.environ.get('STATUS','passed'))
    if '--dry' in sys.argv: open(sys.argv[-1] if sys.argv[-1]!='--dry' else 'dry.bin','wb').write(b); print(len(b)); sys.exit()
    import mg
    o,r=path.split('/')
    mg.call('POST',f'/ci/{o}/repositories/{r}/traces',mg.tok(tf),raw=gzip.compress(b),headers={'Content-Type':'application/x-protobuf','Content-Encoding':'gzip'},label='T1')
