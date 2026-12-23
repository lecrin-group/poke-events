import json,re,sys,html,urllib.request,urllib.parse,urllib.error,urllib.robotparser,unicodedata,zlib,collections,socket,ssl,time,os
from concurrent.futures import ThreadPoolExecutor
socket.setdefaulttimeout(8)
sh,N=(int(sys.argv[1]),int(sys.argv[2])) if len(sys.argv)>2 else (0,1); LIM=int(sys.argv[3]) if len(sys.argv)>3 else 10**9
CF=os.environ.get('CF','cand.json'); OF=os.environ.get('OF','ver')
UA="Mozilla/5.0 (compatible; poke-events-official-spots)"
op=urllib.request.build_opener()
def get(u,mx=500000):
    p=urllib.parse.urlsplit(u); u=urllib.parse.urlunsplit((p.scheme,p.netloc.encode('idna').decode(),urllib.parse.quote(p.path,safe="/%:@~+,;=()!*'&$"),urllib.parse.quote(p.query,safe="=&%/:+,;~"),''))
    with op.open(urllib.request.Request(u,headers={"User-Agent":UA,"Accept-Language":"ja"}),timeout=8) as r:
        if 'text' not in r.headers.get('content-type','text') and 'html' not in r.headers.get('content-type',''): return r.url,''
        b=r.read(mx); m=re.search(rb'charset=["\']?([\w-]+)',(r.headers.get('content-type','')).encode()+b[:3000],re.I)
        try: return r.url,b.decode(m.group(1).decode() if m else 'utf-8','replace')
        except LookupError: return r.url,b.decode('utf-8','replace')
def curl(u,mx=500000):
    import subprocess
    r=subprocess.run(['curl','-sSL','--compressed','--max-time','10','--max-redirs','5','--proto','=http,https','-A',UA,'-w','\n%{http_code} %{url_effective} %{content_type}','--',u],capture_output=True,timeout=15)
    if r.returncode: raise OSError('curl %d'%r.returncode)
    b,_,w=r.stdout.rpartition(b'\n'); w=w.decode('utf-8','replace').split(' ',2)
    if int(w[0])>=400: raise urllib.error.HTTPError(u,int(w[0]),'',None,None)
    if len(w)>2 and w[2] and 'text' not in w[2] and 'html' not in w[2]: return w[1],''
    b=b[:mx]; m=re.search(rb'charset=["\']?([\w-]+)',(w[2] if len(w)>2 else '').encode()+b[:3000],re.I)
    try: return w[1],b.decode(m.group(1).decode() if m else 'utf-8','replace')
    except LookupError: return w[1],b.decode('utf-8','replace')
_get=get
def get(u,mx=500000):
    try: return _get(u,mx)
    except urllib.error.HTTPError as e:
        if e.code==308: return curl(u,mx)
        raise
    except urllib.error.URLError as e:
        if 'SSL' in repr(e): return curl(u,mx)
        raise
def robots(host):
    r=urllib.robotparser.RobotFileParser()
    try: r.parse(get(host+'/robots.txt',100000)[1].splitlines())
    except urllib.error.HTTPError as e: r.parse(["User-agent: *","Disallow: /"] if e.code in(401,403) else [])
    except Exception: r.parse([])
    return r
def text(h):
    h=re.sub(r"(?is)<(script|style|noscript).*?</\1>|<!--.*?-->"," ",h); return re.sub(r"\s+"," ",unicodedata.normalize("NFKC",html.unescape(re.sub(r"<[^>]+>"," ",h))))
def one(group):
    host,items=group; res=[]; rb=robots(host); cache={}
    ok=lambda u: all(rb.can_fetch(a,u) for a in(UA,"ClaudeBot","Claude-User"))
    for o in items[:25]:
        r=dict(o,pages=[]); 
        try:
            q=[o['url']]; i=0
            while i<len(q) and i<4:
                u=q[i]; i+=1
                if not ok(u): r['err']='robots'; break
                if u not in cache:
                    try: cache[u]=get(u); time.sleep(.3)
                    except Exception as e:
                        cache[u]=(u,''); 
                        if i==1: r['err']=repr(e)[:80]
                fu,h=cache[u]
                if not h: 
                    if i==1: break
                    continue
                t=text(h); 
                if i==1:
                    ti=re.search(r"(?is)<title[^>]*>(.*?)</title>",h); r['title']=re.sub(r"\s+"," ",html.unescape(ti.group(1))).strip()[:120] if ti else ''; r['final']=fu
                    L=[]
                    for a,x in re.findall(r'(?is)<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>',h):
                        v=urllib.parse.urljoin(fu,html.unescape(a).strip()); x=text(x)
                        if v.startswith('http') and urllib.parse.urlsplit(v).netloc==urllib.parse.urlsplit(fu).netloc and not re.search(r"\.(jpg|png|pdf|gif)$",v,re.I):
                            s=3 if re.search("アクセス|access|店舗情報|施設案内",x+v,re.I) else 2 if re.search("会社概要|概要|店舗|about|info|shop|company",x+v,re.I) else 0
                            if s and v not in q: L.append((-s,len(L),v))
                    q+=[v for _,_,v in sorted(L)][:3]
                r['pages'].append((fu,t[:6000]+(' … '+t[-2500:] if len(t)>8500 else t[6000:])))
                a=' '.join(p[1] for p in r['pages']); dg=re.sub(r"\D","",a); tel=[re.sub(r"\D","",re.sub(r"^\+81",'0',p)) for p in o['ph']]
                r['tel']=any(len(x)>8 and x in dg for x in tel)
                if r['tel'] and re.search(o['need'],a,re.I) and re.search(r"[都道府県].{1,8}[市区町村郡]",a): break
        except Exception as e: r['err']=repr(e)[:80]
        res.append(r)
    return res
if __name__=="__main__":
    C=json.load(open(''+CF+'')); g=collections.defaultdict(list)
    for o in C:
        p=urllib.parse.urlsplit(o['url']); g[p.scheme+'://'+p.netloc].append(o)
    k=[x for x in sorted(g.items(),key=lambda x:zlib.crc32(x[0].encode())) if zlib.crc32(x[0].encode())%N==sh][:LIM]
    n=0;t0=time.time()
    with open(f'{OF}{sh}.jsonl','w') as f, ThreadPoolExecutor(24) as ex:
        for res in ex.map(one,k):
            for r in res: f.write(json.dumps(r,ensure_ascii=False)+'\n'); n+=1
            f.flush()
    print(sh,n,round(time.time()-t0),'秒')
