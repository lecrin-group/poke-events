import sys,json,re,duckdb,collections,time
sys.path.insert(0,'.');sys.path.insert(0,'poke-events/tools');sys.argv=['x']
from judge import dist,nk,near,S
import official_spots as O
C=json.load(open('t12/cand.json')); P={'14':'神奈川県','15':'新潟県','09':'栃木県','03':'岩手県','32':'島根県','01':'北海道','08':'茨城県','12':'千葉県','10':'群馬県'}
gc=json.load(open('t12/gc.json' if __import__('os').path.exists('t12/gc.json') else 't11/gc.json'))
import urllib.request,urllib.parse
def geo(a):
    if a in gc: return gc[a]
    try:
        r=json.load(urllib.request.urlopen(urllib.request.Request('https://msearch.gsi.go.jp/address-search/AddressSearch?q='+urllib.parse.quote(a),headers=O.UA if isinstance(O.UA,dict) else {'User-Agent':O.UA}),timeout=15)); time.sleep(.25)
    except Exception as e: return None
    gc[a]=[r[0]['geometry']['coordinates'][1],r[0]['geometry']['coordinates'][0],r[0]['properties']['title']] if r else None
    return gc[a]
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(3) as ex: G=list(ex.map(lambda o:geo(o['addr']),C))
json.dump(gc,open('t12/gc.json','w'),ensure_ascii=False)
c=duckdb.connect('ov.db',read_only=True)
ov=collections.defaultdict(list)
rough=lambda g:len(g[2])<8 or bool(re.search('[市町村区]$',g[2]))
cells={(round(round(x[0],2)+i*.01,2),round(round(x[1],2)+j*.01,2)) for x in G if x for R in [range(-6,7) if rough(x) else range(-1,2)] for i in R for j in R}
c.execute("create temp table z(a int,b int)"); c.executemany("insert into z values(?,?)",[(round(a*100),round(b*100)) for a,b in cells]) if cells else 0
for n,cf,ph,la,ln,st,cat in c.execute("select name,conf,phones,lat,lng,st,cat from p where name is not null and (cast(round(lat*100) as int),cast(round(lng*100) as int)) in (select (a,b) from z)").fetchall(): ov[(round(la,2),round(ln,2))].append((n,cf,ph or [],la,ln,st,cat))
dg=lambda x:re.sub(r'\D','',re.sub(r'^\+81','0',x or ''))
drop=json.load(open('poke-events/tools/spot_drop.json')); dn=set()
def w(o):
    if isinstance(o,str): dn.add(nk(o.split('|')[-1]))
    elif isinstance(o,dict): [(dn.add(nk(k.split('|')[-1])),w(v)) for k,v in o.items()]
    elif isinstance(o,list): [w(x) for x in o]
w(drop)
ok=[];st=collections.Counter();show=collections.defaultdict(list)
def srt(o): return re.sub(r'(店|本店)$','',nk(re.sub(r'[(（].*?[)）]|【.*?】','',o)))
for o,g in zip(C,G):
    if not g or not g[2].startswith(P[o['pref']]) and not o['addr'].startswith(g[2][:4]): st['場所が引けない']+=1; show['場所'].append(o['name']+o['addr']+str(g and g[2])); continue
    la,ln=g[0],g[1]; k=srt(o['name'])
    if rough(g):
        T=[x for i in range(-6,7) for j in range(-6,7) for x in ov.get((round(round(la,2)+i*.01,2),round(round(ln,2)+j*.01,2)),[]) if o['tel'] and dg(o['tel']) in {dg(p) for p in x[2]} and len(srt(x[0]))>1 and (k in srt(x[0]) or srt(x[0]) in k)]
        if not T: st['場所があらい']+=1; show['あらい'].append(o['name']+'|'+o['addr']+'|'+g[2]); continue
        la,ln=T[0][3],T[0][4]; st['電話で位置が決まった']+=1
    M=[x for i in(-1,0,1) for j in(-1,0,1) for x in ov.get((round(round(la,2)+i*.01,2),round(round(ln,2)+j*.01,2)),[]) if dist(la,ln,x[3],x[4])<900 and (o['tel'] and dg(o['tel']) in {dg(p) for p in x[2]} or len(k)>1 and len(srt(x[0]))>1 and (k in srt(x[0]) or srt(x[0]) in k))]
    b=max(M,key=lambda x:x[1]) if M else None; o['ov']=round(b[1],2) if b else None
    if b and b[5] and 'closed' in b[5]: st['店データで閉店']+=1; show['閉店'].append(o['name']); continue
    if b: la,ln=b[3],b[4]
    o['ovcat']=b[6] if b else None
    if not o['sure'] and not re.search('caf(e|é)|coffee|tea|dessert|ice_cream|patis|choco|confec|cake|candy',str(o['ovcat'])): st['業種がカフェでない']+=1; show['業種'].append(o['name']+':'+str(o['ovcat'])); continue
    if not o['sure'] and re.search('dessert|ice_cream|patis|choco|confec|cake|candy',str(o['ovcat'])): o['cat']='スイーツ'
    if nk(o['name']) in dn: st['外した店']+=1; show['外した'].append(o['name']); continue
    if any(dist(la,ln,s['lat'],s['lon'])<700 and min(len(k),len(srt(s['name'])))>1 and (k in srt(s['name']) or srt(s['name']) in k) for s in near(la,ln)) : st['もう載っている']+=1; show['載'].append(o['name']); continue
    if any(s['cat']==o['cat'] and dist(la,ln,s['lat'],s['lon'])<25 for s in near(la,ln)): st['すぐ隣に同じジャンル']+=1; show['隣'].append(o['name']); continue
    if any(dist(la,ln,x['lat'],x['lon'])<500 and (srt(x['name']) in k or k in srt(x['name'])) for x in ok): st['二重']+=1; continue
    ok.append(dict(o,lat=round(la,5),lon=round(ln,5))); 
json.dump(ok,open('t12/ok.json','w'),ensure_ascii=False,indent=0)
print(st,len(ok),collections.Counter(o['pref'] for o in ok),'店データに在る',sum(o['ov'] is not None for o in ok)); 
for k,v in show.items(): print(k,v[:45] if k in('業種','載') else v[:150])
for p in P: print(p,'／'.join(f"{o['cat'][0]}{o['name']}{'' if o['ov'] else '*'}" for o in ok if o['pref']==p))
