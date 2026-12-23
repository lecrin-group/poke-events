src=open('cand.py').read(); a,b=src.split("rows=c.execute(")
exec(a)
R={"カフェ・喫茶店":("cafe coffee_shop tea_room coffee_roastery","カフェ|cafe|珈琲|コーヒー|coffee|喫茶"),
"スイーツ":("dessert_shop candy_store chocolatier gelato_shop ice_cream_shop cupcake_shop japanese_confectionery_shop donut_shop patisserie_cake_shop shaved_ice_shop pancake_house","ケーキ|菓子|スイーツ|パティス|ジェラート|アイス|チョコ|ドーナツ|かき氷|パンケーキ"),
"美術館・ギャラリー":("art_gallery art_museum","ギャラリー|gallery|美術館|展覧会"),
"キャンプ・グランピング":("campground","キャンプ|グランピング"),
"雑貨・インテリア（大型）":("","")}
CAT={c:g for g,(cs,_) in R.items() for c in cs.split()}
rows=c.execute("select id,name,cat,conf,websites,phones,addresses[1].freeform,addresses[1].locality,lat,lng from p where len(websites)>0 and conf>=0.77 and (st is null or st not like '%closed%') and name is not null").fetchall()
H=collections.Counter()
hs=lambda u:re.sub(r'^www\.','',urllib.parse.urlsplit(u).netloc.lower())
for r in rows:
    for h in {hs(x) for x in r[4]}: H[h]+=1
out=[];seen=set();st=collections.Counter()
P4={'11','12','14','23'}
for id,n,cat,cf,ws,ph,ad,lo,la,ln in rows:
    g=CAT.get(cat)
    if not g: continue
    L=[s for i in(-1,0,1) for j in(-1,0,1) for s in G.get((round(round(la,2)+i*.01,2),round(round(ln,2)+j*.01,2)),[])]
    if not L: continue
    s0=min(L,key=lambda s:dist(la,ln,s['lat'],s['lon']))
    if g in("カフェ・喫茶店","スイーツ") and s0['pref'] not in P4: continue
    n2=unicodedata.normalize("NFKC",n); k=nk(n)
    w=[x for x in ws if x.startswith('http') and not BADH.search(x.lower()) and not any(b in x for b in bad) and H[hs(x)]<=3]
    if not w: st[g,'nosite']+=1; continue
    if BADN.search(n2) or k in dropn: continue
    if any(dist(la,ln,s['lat'],s['lon'])<(30 if s['cat']==g else 0) or dist(la,ln,s['lat'],s['lon'])<600 and len(k)>2 and len(nk(s['name']))>2 and (k in nk(s['name']) or nk(s['name']) in k) for s in L): st[g,'have']+=1; continue
    if w[0] in seen: continue
    seen.add(w[0]); st[g,'cand']+=1
    out.append(dict(g=g,name=n2,cat=cat,conf=cf,url=w[0],ph=ph or [],ad=ad,lo=lo,lat=la,lon=ln,need=R[g][1]))
json.dump(out,open('cand2.json','w'),ensure_ascii=False);print(len(out),dict(st))
