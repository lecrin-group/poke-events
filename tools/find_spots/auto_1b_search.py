import sys; sys.path.insert(0,'.'); A=sys.argv[1:]; sys.argv=['x']
import ver,re,html,json,time,collections,os,urllib.parse as u
from concurrent.futures import ThreadPoolExecutor
CF=r'カフェ|かふぇ|喫茶|スイーツ|甘味|菓子|cafe|café|珈琲|コーヒー|coffee|sweets|ケーキ|ジェラート'
GR=r'グルメ|食べ|飲食|gourmet|(?<![a-z])eat|food|(?<![a-z])taste|味わう|お土産|おみやげ|買う'
NO=r'イベント|event|news|ニュース|特集|feature|blog|ブログ|モデルコース|course|宿|hotel|stay|体験|/en/|/ko/|/cn/|/tw/|/zh|/th/|/fr/|\.(pdf|jpe?g|png|zip)|login|contact|privacy|calendar|tag/'
def key(x): return re.sub(r'\d+','N',u.unquote(u.urlsplit(x).path))
def shape(x):
    s=u.urlsplit(x); p=[a for a in s.path.split('/') if a]
    q=re.sub(r'=[^&]*','=*',s.query)
    return '/'.join(p[:-1])+('/*' if p and not s.query else '/'+(re.sub(r'\d+','*',p[-1]) if p else ''))+'?'+q
def links(fu,h,host):
    o=[]
    for a,b in re.findall(r'(?is)<a\s[^>]*?href=["\']([^"\'#]+)[^>]*>(.*?)</a>',h):
        try: v=u.urljoin(fu,html.unescape(a).strip())
        except ValueError: continue
        if u.urlsplit(v).netloc.replace('www.','')!=host: continue
        o.append((v,(ver.text(b)+' '+' '.join(re.findall(r'alt="([^"]*)"',b))).strip()[:200]))
    return o
def run(t):
    p,seed=t; host=u.urlsplit(seed).netloc.replace('www.',''); out='t13/d3/%s_%s_%s.json'%(p,host,__import__('hashlib').md5(seed.encode()).hexdigest()[:5])
    if os.path.exists(out): return
    t0=time.time(); res=[]; err=0; nl=0
    def get(x):
        nonlocal err
        try: return ver.get(x)
        except Exception: err+=1; return None,None
        finally: time.sleep(1)
    try:
        rb=ver.robots(seed.rstrip('/').split('/')[0]+'//'+u.urlsplit(seed).netloc); ok=lambda x:all(rb.can_fetch(a,x) for a in(ver.UA,'ClaudeBot','Claude-User'))
        fu,h=get(seed)
        if not h: raise OSError('トップが読めない')
        host=u.urlsplit(fu).netloc.replace('www.',''); L=links(fu,h,host); nav={v for v,_ in L} if not u.urlsplit(seed).path.strip('/') else set(); Q=[];seen={fu,seed};D={}
        def push(v,x,inh=0):
            if v in seen or not ok(v): return
            z=x+' '+u.unquote(v); y=re.sub(r'\s','',x)
            if len(y)<=14 and re.search(r'グルメ|食べる|食べ物|カフェ|スイーツ|飲食店|味わう|喫茶|菓子|福岡の食|^食',y) and not re.search(r'イベント|フェス|\.(pdf|jpe?g|png)',z): seen.add(v);Q.append((0 if re.search(CF,y,re.I) else 1,len(seen),v,int(bool(re.search(CF,y,re.I)))));return
            if re.search(r'^(観光)?スポット|スポット(一覧|検索|を探す)|施設(一覧|検索)|加盟店|会員(一覧|紹介|名簿)|店舗(一覧|検索|紹介)|お店|SHOP|見る',x.strip(' ー・'),re.I) and len(y)<=16 and not re.search(r'イベント|フェス',z): seen.add(v);Q.append((2,len(seen),v,0));return
            if re.search(CF,z,re.I) and len(x)<45 and not re.search(NO,z,re.I): seen.add(v);Q.append((0,len(seen),v,1))
            elif re.search(GR,z,re.I) and len(x)<45 and not re.search(NO,z,re.I): seen.add(v);Q.append((1,len(seen),v,0))
        for v,x in []: push(v,x)
        if u.urlsplit(seed).path.strip('/'): Q.append((0,0,seed,1))
        while Q and nl<34 and err<6 and time.time()-t0<240:
            Q.sort(); pr,_,x,tag=Q.pop(0); fu,h=get(x); nl+=1
            if not h: continue
            K=links(fu,h,host); g=collections.Counter(); sh={}
            for v,a in K:
                if (v in nav and not re.search(CF,a+u.unquote(v),re.I)) or (re.search(NO,v,re.I) and not re.search(r'/feature/|/gallery/',v)): continue
                if re.search(r'(page[/=_]?\d+|[?&](p|pg|paged|offset|start)=\d+|index_\d+\.\w+|index_\d+_[\d_-]*\.html|/\d{1,2}/?$)',v) and (a.strip().isdigit() or re.search('次|next|»|>|›',a,re.I) or len(a)<4):
                    if v not in seen and ok(v): seen.add(v);Q.append((pr,len(seen),v,tag)) 
                    continue
                if v not in sh: g[shape(v)]+=1
                sh[v]=(sh.get(v,'')+' '+a)[:260]
            for v,a in sh.items():
                if g[shape(v)]>=3 and ok(v) and v not in seen:
                    o=D.setdefault(v,[0,'']); o[0]|=tag; o[1]=max(o[1],a.strip(),key=len)
                elif 0: push(v,a)
            if len(re.findall(r'住所|所在地|〒|TEL|電話',ver.text(h)))>=5: res.append(dict(pref=p,url=fu,link='',tag=tag,h=h,multi=1))
        P=[(0 if a[0] else 1 if re.search(CF,a[1]+u.unquote(v),re.I) else 2,i,v,a) for i,(v,a) in enumerate(D.items())]; P.sort(key=lambda z:z[:2])
        n2=sum(z[0]==2 for z in P); P=[z for z in P if z[0]<2 or n2<=130]
        for pr,_,v,a in P[:230]:
            if err>12 or time.time()-t0>560: break
            fu,h=get(v)
            if h: res.append(dict(pref=p,url=v,link=a[1],tag=a[0],h=h))
        json.dump(res,open(out,'w'),ensure_ascii=False)
        print(p,host,'一覧',nl,'店らしい',len(D),'カフェ印',sum(z[0]<2 for z in P),'読めた',len(res),'失敗',err,round(time.time()-t0),'秒',flush=True)
    except Exception as e: print(p,host,'だめ',repr(e)[:80],flush=True)
def grp(g):
    h=u.urlsplit(g[0][1]).netloc.replace('www.','')
    while not(any(h in f for f in os.listdir('t13/d2')) or ' '+h+' ' in open('t13/a1.log').read() or 'owari' in open('t13/a1.log').read()): time.sleep(5)
    for t in g: run(t)
if __name__=='__main__':
    G=collections.defaultdict(list)
    for l in open(A[0]):
        if l.strip(): t=l.split(); G[u.urlsplit(t[1]).netloc].append(t)
    with ThreadPoolExecutor(20) as ex: list(ex.map(grp,G.values()))
