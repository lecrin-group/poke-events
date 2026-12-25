# -*- coding: utf-8 -*-
import duckdb,json,re,unicodedata,math,collections
P='./'   # poke-events のフォルダで動かす
nk=lambda n:re.sub(r'[\W_]|株式会社|有限会社','',unicodedata.normalize('NFKC',n)).lower()
SNS=re.compile(r'//(?:[\w-]+\.)*(instagram|facebook|twitter|x|tiktok|threads|threads)\.(?:com|net)/([^?#]+)',re.I)
c=duckdb.connect('ov.db',read_only=True)
rows=c.execute("select id,name,cat,conf,websites,phones,addresses[1].freeform,addresses[1].locality,addresses[1].region,lat,lng,[x.dataset for x in sources],[x.update_time for x in sources] from p where len(websites)>0 and (st is null or st not like '%closed%') and name is not null and list_any_value(list_filter(websites,x->regexp_matches(lower(x),'instagram|facebook|twitter|//x\\.com|tiktok|threads'))) is not null").fetchall()
print('SNSのある店',len(rows),collections.Counter(('SNSだけ' if all(SNS.search(w) for w in r[4]) else 'ほかも') for r in rows))
S=[s for p in range(1,48) for s in json.load(open(P+f'spots/{p:02d}.json'))['spots']]
G=collections.defaultdict(list)
for r in rows: G[(round(r[9],2),round(r[10],2))].append(r)
near=lambda la,ln:[r for i in(-1,0,1) for j in(-1,0,1) for r in G.get((round(round(la,2)+i*.01,2),round(round(ln,2)+j*.01,2)),[])]
D=lambda a,b,x,y:math.hypot((a-x)*111000,(b-y)*91000)
ex=json.load(open(P+'spots/taiken.json'))['spots']; fill=[]
for s in ex:
    if s.get('url'): continue
    k=nk(s['name'])
    for r in near(s['lat'],s['lon']):
        q=nk(r[1]); d=D(s['lat'],s['lon'],r[9],r[10])
        if d<500 and len(k)>2 and len(q)>2 and (k==q or (d<250 and (k in q or q in k) and min(len(k),len(q))/max(len(k),len(q))>.5)):
            fill.append(dict(id=s['id'],pref=s['pref'],name=s['name'],cat=s['cat'],n2=r[1],d=int(d),conf=r[3],web=r[4],src=r[11])); break
print('リンクなし→SNSが見つかった',len(fill)); json.dump(fill,open('sns_fill.json','w'),ensure_ascii=False)
for f in fill: print(f['pref'],f['name'],'|',f['n2'] if f['n2']!=f['name'] else '=',f['d'],round(f['conf'],2),f['web'][0][:75])
SG=collections.defaultdict(list)
for s in S: SG[(round(s['lat'],2),round(s['lon'],2))].append(s)
RX=re.compile(r'体験|陶芸|ろくろ|吹きガラス|ガラス工房|とんぼ玉|染め?工房|藍染|草木染|機織|手織|着物レンタル|レンタル着物|きものレンタル|浴衣レンタル|変身|コスプレ|人力車|そば打ち|蕎麦打ち|陶房|窯元|レンタサイクル|レンタル?サイクル|サイクリングツアー|乗馬|いちご狩|イチゴ狩|果物狩|ぶどう狩|シルバーアクセ.*(?:教室|体験)|キャンドル工房|金継ぎ|茶道|書道体験|忍者|侍|サムライ|和菓子作り|料理教室|クッキングスタジオ|カヌー|カヤック|SUP|ラフティング|パラグライダー|斧投げ|特殊メイク|ギャル|着付け体験|kimono rental|cooking class|pottery|samurai|ninja|bike tour',re.I)
new=[];st=collections.Counter();seen=set()
for r in rows:
    n=unicodedata.normalize('NFKC',r[1])
    if not RX.search(n): continue
    if not all(SNS.search(w) for w in r[4]): st['ほかのサイトもある']+=1; continue
    k=nk(n); hit=False
    for i in(-1,0,1):
        for j in(-1,0,1):
            for s in SG.get((round(round(r[9],2)+i*.01,2),round(round(r[10],2)+j*.01,2)),[]):
                q=nk(s['name'])
                if D(r[9],r[10],s['lat'],s['lon'])<600 and len(q)>2 and (k in q or q in k): hit=True
    if hit: st['もう載っている']+=1; continue
    if k in seen: continue
    seen.add(k); new.append(dict(name=n,cat=r[2],conf=r[3],web=r[4],ph=r[5] or [],ad=r[6],lo=r[7],rg=r[8],lat=r[9],lon=r[10],src=sorted(set(r[11])-{'Overture'}),up=max(x or '' for x in r[12])[:10]))
print('新しい候補',len(new),st,collections.Counter(int(x['conf']*10)/10 for x in new)); print(collections.Counter(tuple(x['src']) for x in new)); print(collections.Counter(x['cat'] for x in new).most_common(30))
json.dump(new,open('sns_new.json','w'),ensure_ascii=False)
