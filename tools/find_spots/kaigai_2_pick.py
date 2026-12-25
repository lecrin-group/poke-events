import json,re,collections,unicodedata
from themes import T
from judge import near,dist,nk
O=json.load(open('new.json'))
NR={g:re.compile(v[2],re.I) for g,v in T.items()}
CATG={"和太鼓・坐禅・日本文化体験":"体験・インバウンド","寿司・料理体験":"体験・インバウンド","茶道・書道・和菓子体験":"体験・インバウンド","体験工房":"体験・つくる","着物・浴衣レンタル":"体験・インバウンド","人力車":"体験・インバウンド","忍者・侍体験":"体験・インバウンド","相撲を見ながら食べる":"体験・インバウンド","物を壊す・斧投げ":"ゲーム・アミューズメント","お笑い劇場":"観る・聴く"}
BADC=re.compile(r"^(inn|lodge|hostel|hotel|resort|bed_and|lodging|guest|ryokan|travel_|tour_op|tour_ag|sightseeing_tour|wedding|computer|it_serv|software|information_tech|water_h|garbage|employment|medical|hospital|real_est|event_photo|photog|advert|marketing|industrial|industrial_equip|martial_arts_club|college|high_school|elementary|elder|child_care|day_care|funeral|driving|language|music_|dance|sports_club|gym|yoga|gas|electr|bank|sake_bar|motorcycle|sporting|storage|luggage|laundry|dry_clean|barber|massage|spa$|internet|broadcast|newspaper|book|publisher|geographic)")
NGN=re.compile(r"忍者ナイン|ナイン|葬|^(NPO|社団|協議会)|協会|連盟|事務所|本社|支社|営業所|組合連合|専門学校|高等学校|高校|大学|中学|小学校|保育|幼稚園|塾$|音楽教室|ピアノ|美容|ネイル|エステ|買取|質屋|リフォーム|塗装|不動産|歯|整体|整骨|ホテル|旅館|民宿|ペンション|ゲストハウス|Guest ?house|Hostel|ツアー|トラベル|観光協会|観光公社|商工会|観光案内|案内所|パソコン|システム|印刷|看板|ネットワーク|介護|デイサービス|就労|生命|社会福祉|郵便|ストレスチェック|カウンセリング|クリーニング|振袖(?!.*レンタル)|フォトスタジオ(?!.*(甲冑|侍|SAMURAI))|写真館|ブライダル|フィットネス|スポーツクラブ|空手|柔道|合気道",re.I)
STRICT={"お笑い":re.compile(r"お笑い|漫才|演芸|寄席|comedy|コメディ|劇場",re.I),"人力車":re.compile(r"人力車|力車|俥|rickshaw|えびす屋",re.I),"相撲":re.compile(r"相撲|sumo|日楽座|hirakuza",re.I),"着物着付け":re.compile(r"着物|きもの|kimono|キモノ|レンタル|変身|舞妓|舞子|花魁|浴衣|和装|ゆかた",re.I),"忍者・侍":re.compile(r"忍|ninja|samurai|サムライ|侍|刀|剣|殺陣|甲冑|鎧",re.I)}
BREAK=re.compile(r"物を(壊|破壊|ぶっ)|破壊体験|皿割り|斧投げ|アックススロー|axe throwing|rage room|ブレイクルーム",re.I)
MIN={'料理教室':2,'伝統工芸':2,'日本文化':2,'坐禅・写経':2,'殺陣・居合・弓道':2,'三味線・三線・箏':2,'生け花・折り紙・盆栽':2,'漫画・アニメ体験':2,"食べ物作り":2,"寿司作り":2,"染め・織り":2,"和菓子・茶道":2,"ガラス":2,"陶芸":2,"着物着付け":3}
WEEK=re.compile(r"(茶道|書道|習字|着付け?|いけばな|華道|陶芸|料理|そば打ち)?教室|塾|サロン")
clean=lambda n:(lambda m:m if len(m)>=3 else n)(re.split(r"\s[-–|｜/]\s|[｜|]",re.sub(r"^【[^】]*】|【[^】]*】$|\(?公式\)?$","",n).strip())[0].strip().strip("~〜 　・-"))
u0=lambda u:re.sub(r"^https?://(www\.)?|/+$|index\.\w+$","",u or '').lower()
st=collections.Counter();out=[];pos=[]
O.sort(key=lambda o:(not re.search(r"[ぁ-んァ-ン一-龥]",o['name']),-o['conf']))
for o in O:
    n=clean(o['name'])
    th={}
    for g,(k,s) in o['th'].items():
        s2=[x for x in s if not re.search(r'#\S*$',x[:35].split(' ')[-1]) ]
        if g in STRICT and not STRICT[g].search(n+' '+o['title']): continue
        if g=='壊す・斧投げ' and not any(BREAK.search(x) for x in s): continue
        if g=='お笑い' and k<3: continue
        nm=bool(NR[g].search(n)); 
        if k<MIN.get(g,1)-(1 if nm else 0): continue
        if g in('そば打ち','箸作り','刀・鍛冶','うどん作り','わんこそば') and k<2 and not nm: continue
        th[g]=(nm*3+min(k,12),k,s)
    if not th: st['弱い']+=1; continue
    if BADC.search(o['cat'] or '') and not (o['cat']=='martial_arts_club' and '殺陣・居合・弓道' in th or (o['cat'] or '').startswith('music') and ('和太鼓' in th or '三味線・三線・箏' in th)): st['業種']+=1; continue
    if NGN.search(n) or len(n)>42: st['名前']+=1; continue
    if re.search('教室|塾$',n) and not re.search('体験|陶芸|ガラス|そば|蕎麦|寿司|料理|太鼓|三味線|三線|食品サンプル|金継',n) : st['習いごと']+=1; continue
    if o['off']: st['休止の文']+=1; continue
    m=max(th,key=lambda g:th[g][0]); cat=T[m][0]
    L=near(o['lat'],o['lon']); k=nk(n)
    if any(dist(o['lat'],o['lon'],s['lat'],s['lon'])<700 and (min(len(k),len(nk(s['name'])))>2 and (k in nk(s['name']) or nk(s['name']) in k) or u0(s.get('url'))==u0(o['url'])) for s in L): st['もう載っている']+=1; continue
    tel=[re.sub(r"\D","",re.sub(r"^\+81",'0',p)) for p in o['ph']]
    if any(u0(x['url'])==u0(o['url']) and (dist(o['lat'],o['lon'],x['lat'],x['lon'])<1500 or len(u0(o['url']).split('/'))==1) or dist(o['lat'],o['lon'],x['lat'],x['lon'])<400 and (set(tel)&set(x['tel']) or k in nk(x['name']) or nk(x['name']) in k) for x in pos): st['二重']+=1; continue
    r=dict(grp=CATG[cat],cat=cat,name=n,addr=o['pref']+o['area'],url=o['url'],lat=round(o['lat'],5),lon=round(o['lon'],5),tel=tel,th={g:v[1] for g,v in th.items()},main=m,s=th[m][2][0],fresh=o['fresh'],title=o['title'],oc=o['cat'],conf=o['conf'],ad=o['addr'])
    pos.append(r); out.append(r)
json.dump(out,open('pick.json','w'),ensure_ascii=False)
print(len(O),dict(st),len(out),'新しさあり',sum(o['fresh'] for o in out)); print(collections.Counter(o['main'] for o in out).most_common()); print(collections.Counter(o['cat'] for o in out).most_common())
