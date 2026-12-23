import sys,json,re,duckdb,collections,time
sys.path.insert(0,'.');sys.path.insert(0,'poke-events/tools');sys.argv=['x']
from judge import dist,nk,near,S
import official_spots as O
C=json.load(open('six/cand.json')); P={'45':'宮崎県','42':'長崎県','11':'埼玉県','35':'山口県','41':'佐賀県','43':'熊本県'}
gc=json.load(open('six/gc.json')) if __import__('os').path.exists('six/gc.json') else {}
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
json.dump(gc,open('six/gc.json','w'),ensure_ascii=False)
c=duckdb.connect('ov.db',read_only=True)
ov=collections.defaultdict(list)
for n,cf,ph,la,ln,st,cat in c.execute("select name,conf,phones,lat,lng,st,cat from p where name is not null and ((lat between 31.3 and 34.8 and lng between 128.5 and 132.6) or (lat between 35.7 and 36.3 and lng between 138.7 and 139.95))").fetchall(): ov[(round(la,2),round(ln,2))].append((n,cf,ph or [],la,ln,st,cat))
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
    if len(g[2])<8 or re.search('[市町村区]$',g[2]): st['場所があらい']+=1; show['あらい'].append(o['name']+'|'+o['addr']+'|'+g[2]); continue
    M=[x for i in(-1,0,1) for j in(-1,0,1) for x in ov.get((round(round(la,2)+i*.01,2),round(round(ln,2)+j*.01,2)),[]) if dist(la,ln,x[3],x[4])<900 and (o['tel'] and dg(o['tel']) in {dg(p) for p in x[2]} or len(k)>1 and len(srt(x[0]))>1 and (k in srt(x[0]) or srt(x[0]) in k))]
    b=max(M,key=lambda x:x[1]) if M else None; o['ov']=round(b[1],2) if b else None
    if b and b[5] and 'closed' in b[5]: st['店データで閉店']+=1; show['閉店'].append(o['name']); continue
    if b: la,ln=b[3],b[4]
    if 'saitama-wassyoi' in o['url'] and (o['ov'] or 0)<.6: st['古い一覧で裏付けなし']+=1; show['古い'].append(o['name']); continue
    if nk(o['name']) in dn: st['外した店']+=1; show['外した'].append(o['name']); continue
    if any(dist(la,ln,s['lat'],s['lon'])<700 and min(len(k),len(srt(s['name'])))>1 and (k in srt(s['name']) or srt(s['name']) in k) for s in near(la,ln)) : st['もう載っている']+=1; show['載'].append(o['name']); continue
    if any(s['cat']==o['cat'] and dist(la,ln,s['lat'],s['lon'])<25 for s in near(la,ln)): st['すぐ隣に同じジャンル']+=1; show['隣'].append(o['name']); continue
    if any(dist(la,ln,x['lat'],x['lon'])<500 and (srt(x['name']) in k or k in srt(x['name'])) for x in ok): st['二重']+=1; continue
    ok.append(dict(o,lat=round(la,5),lon=round(ln,5))); 
json.dump(ok,open('six/ok.json','w'),ensure_ascii=False,indent=0)
print(st,len(ok),collections.Counter(o['pref'] for o in ok),'店データに在る',sum(o['ov'] is not None for o in ok)); 
for k,v in show.items(): print(k,v[:45])
for p in P: print(p,'／'.join(f"{o['cat'][0]}{o['name']}{'' if o['ov'] else '*'}" for o in ok if o['pref']==p))
