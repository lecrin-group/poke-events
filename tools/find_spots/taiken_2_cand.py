import duckdb,json,re,glob,math,unicodedata,urllib.parse,collections,sys
sys.path.insert(0,'.')
from themes import T
src=open('poke-events/tools/find_spots/2_cand.py').read()
exec(src[src.index('BADH='):src.index("c=duckdb")].replace('株式会社|有限会社|\\(株\\)|（株）|','').replace('協会$|連盟$|部$|',''))
c=duckdb.connect('ov.db',read_only=True)
rows=c.execute("select id,name,cat,conf,websites,phones,addresses[1].freeform,addresses[1].locality,lat,lng from p where len(websites)>0 and conf>=0.4 and (st is null or st not like '%closed%') and name is not null").fetchall()
C={g:(set(v[1].split()),re.compile(v[2],re.I)) for g,v in T.items()}
NEED='|'.join('(?:%s)'%v[3] for v in T.values())
out=[];old=[];st=collections.Counter();seen=set()
# カフェ・美容など、名前に「工房」などがあっても体験ではない種類
NC=re.compile(r"hair|beauty|nail|dent|clinic|doctor|hospital|real_estate|school$|preschool|gas_station|convenience|supermarket|hotel|lodging|ryokan|pharmacy|bank|car_|auto|insurance|cemetery|funeral|government|train|bus_|parking|contractor|construction|printing|lawyer|accountant|veterin|pet_")
for id,n,cat,cf,ws,ph,ad,lo,la,ln in rows:
    n2=unicodedata.normalize("NFKC",n)
    gs=[g for g,(cs,rx) in C.items() if cat in cs or rx.search(n2)]
    if not gs or (NC.search(cat or '') and not re.search('体験',n2)): continue
    w=[x for x in ws if x.startswith('http') and not BADH.search(x.lower()) and not any(b in x for b in bad)]
    if not w: st['サイト無し']+=1; continue
    if BADN.search(n2) or nk(n) in dropn: st['bad']+=1; continue
    k=nk(n); near=[s for i in(-1,0,1) for j in(-1,0,1) for s in G.get((round(round(la,2)+i*.01,2),round(round(ln,2)+j*.01,2)),[])]
    hit=None
    for s in near:
        q=nk(s['name'])
        if dist(la,ln,s['lat'],s['lon'])<600 and len(k)>2 and len(q)>2 and (k in q or q in k): hit=s;break
    if hit: st['もう載っている']+=1; continue
    key=(k,round(la,3),round(ln,3))
    if key in seen: continue
    seen.add(key); st.update(gs)
    out.append(dict(g=gs[0],gs=gs,name=n2,cat=cat,conf=cf,url=w[0],ph=ph or [],ad=ad,lo=lo,lat=la,lon=ln,need=NEED))
# もう載っている所のうち、体験のありそうな種類
OC={"体験工房","道の駅","お土産・物産館","工場見学","観光名所","酒蔵・ワイナリー・ブルワリー","博物館・記念館","歴史的建造物","寿司・料理体験","茶道・書道・和菓子体験","忍者・侍体験","着物・浴衣レンタル","テーマパーク・遊園地","観光牧場","果物狩り・観光農園","人力車","相撲を見ながら食べる","キャンプ・グランピング","古い町並み","市場・朝市","スイーツ","美術館・ギャラリー","カフェ・喫茶店"}
allrx=re.compile('|'.join(v[2] for v in T.values()),re.I)
for s in S:
    if s['cat'] not in OC or not s.get('url') or BADH.search(s['url'].lower()): continue
    if s['cat'] in("スイーツ","カフェ・喫茶店","美術館・ギャラリー","博物館・記念館","歴史的建造物","観光名所","キャンプ・グランピング") and not allrx.search(s['name']): continue
    old.append(dict(g='載',sid=s.get('id'),name=s['name'],cat=s['cat'],pref=s['pref'],area=s.get('area'),conf=1,url=s['url'],ph=[],ad='',lo='',lat=s['lat'],lon=s['lon'],need=NEED))
json.dump(out+old,open('cand.json','w'),ensure_ascii=False)
H=collections.Counter(urllib.parse.urlparse(o['url']).netloc for o in out+old)
print(len(rows),len(out),len(old),len(H)); print(st); print(H.most_common(25)); print(collections.Counter(o['cat'] for o in out).most_common(40))
