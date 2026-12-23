import duckdb,json,re,glob,math,unicodedata,urllib.parse,collections
# ジャンル: (Overtureの種類, 名前の印, 公式ページに必要な言葉)
R={
"サバゲー":("paintball","サバゲ|サバイバルゲーム|シューティングレンジ|シューティングバー|エアガン","サバゲ|サバイバルゲーム|シューティング"),
"スポーツバー":("sports_bar","スポーツバー|sports ?bar","スポーツバー|スポーツ観戦|sports ?bar"),
"茶道・書道・和菓子体験":("japanese_confectionery_shop","茶道|茶の湯|書道体験|和菓子|茶室|tea ceremony|抹茶体験",r"(茶道|抹茶|茶の湯|書道|和菓子|お点前)(作り|づくり|手作り|の)?.{0,4}体験|tea ceremony experience"),
"寿司・料理体験":("cooking_school","寿司.{0,4}体験|cooking class|料理体験|そば打ち体験",r"寿司.{0,6}体験|料理体験|cooking class|そば打ち体験|うどん.{0,4}体験"),
"謎解き・脱出ゲーム":("escape_room","謎解き|脱出ゲーム|escape room","謎解き|脱出"),
"トランポリンパーク":("","トランポリン","トランポリン"),
"スパ・岩盤浴":("day_spa health_spa","岩盤浴","岩盤浴"),
"個室サウナ":("","個室サウナ|プライベートサウナ|private sauna|サウナ|sauna","個室サウナ|プライベートサウナ|貸切サウナ|完全個室.{0,20}サウナ"),
"酵素風呂":("","酵素風呂|酵素浴|酵素温浴","酵素"),
"ボルダリング・クライミング":("rock_climbing_spot rock_climbing_gym","ボルダリング|クライミング|climbing","ボルダリング|クライミング|climbing"),
"ドッグラン":("dog_park","ドッグラン|dog ?run","ドッグラン|dog ?run"),
"卓球":("","卓球(場|センター|サロン|スタジオ|カフェ|バー|ハウス)|table tennis|ping ?pong","卓球"),
"バッティングセンター":("batting_cage","バッティング(センター|スタジアム|ドーム|パーク)","バッティング"),
"ボードゲームカフェ":("","ボードゲーム|board ?game|ボドゲ","ボードゲーム|ボドゲ"),
"ビリヤード":("pool_billiards pool_hall","ビリヤード|billiard","ビリヤード|billiard"),
"ダーツ":("","ダーツ|darts","ダーツ|darts"),
"シーシャ":("hookah_bar","シーシャ|shisha|水タバコ|水たばこ","シーシャ|shisha|水タバコ|水たばこ"),
"マジックバー":("","マジックバー|magic ?bar|マジックレストラン","マジック"),
"ポーカー・アミューズメントカジノ":("","ポーカー|poker|アミューズメントカジノ","ポーカー|poker"),
"ライブバー・ジャズバー":("jazz_and_blues_venue piano_bar","ジャズ|jazz|ライブバー|live ?bar","ジャズ|jazz|ライブ|live"),
"ライブハウス":("music_venue","ライブハウス|live ?house","ライブハウス|live ?house"),
"乗馬":("equestrian_facility horse_riding horseback_riding_service","乗馬|ライディング(クラブ|パーク)|ホースパーク","乗馬|ホース"),
"ダイビング":("scuba_diving_center scuba_diving_instruction diving_center dive_store","ダイビング|diving","ダイビング|diving"),
"カート・サーキット":("go_kart_club go_kart_track","カート(場|ランド|サーキット)|サーキット","カート|サーキット"),
"サーフィン":("surfing","サーフィンスクール|サーフスクール|surf ?school","サーフィンスクール|サーフィン体験|サーフィン教室|サーフスクール|体験サーフィン"),
"パラグライダー":("hang_gliding_center","パラグライ","パラグライ"),
"川遊び・カヌー":("canoe_and_kayak_hire_service rafting_kayaking_area paddleboarding_center","カヌー|カヤック|ラフティング|キャニオニング","カヌー|カヤック|ラフティング|SUP|キャニオニング"),
"動物カフェ":("animal_cafe cat_cafe","猫カフェ|ねこカフェ|犬カフェ|フクロウカフェ|ふくろうカフェ|保護猫|小動物カフェ","猫|ねこ|ネコ|犬|ふくろう|フクロウ|うさぎ|爬虫類|小動物"),
"釣り・釣り堀":("","釣り?堀|管理釣り?場|フィッシング(パーク|エリア|センター|フィールド)|海釣り(公園|施設)|つり(堀|ぼり)|ます釣り?場","釣|フィッシング"),
"バーベキュー場":("","(バーベキュー|BBQ)(場|ガーデン|パーク|テラス|広場|ビーチ|ヴィレッジ)","バーベキュー|BBQ"),
"着物・浴衣レンタル":("clothing_rental","着物レンタル|レンタル着物|kimono rental|浴衣レンタル","着物.{0,3}レンタル|レンタル.{0,3}着物|浴衣レンタル|kimono rental"),
"人力車":("","人力車","人力車"),
"忍者・侍体験":("","忍者|ninja|samurai|サムライ|侍","(忍者|侍|サムライ|殺陣|samurai|ninja).{0,12}(体験|experience)"),
"コスプレスタジオ":("","コスプレ|cosplay","コスプレ"),
"体験工房":("glass_blowing_venue","陶芸(体験|教室|工房|館)|ガラス(工房|体験)|とんぼ玉|藍染|染物体験|手作り(体験|工房)|体験工房|食品サンプル","体験"),
"果物狩り・観光農園":("orchard","観光農園|いちご(狩り|園|農園)|イチゴ(狩り|園|農園)|苺園|ぶどう園|ブドウ園|ブルーベリー(園|農園|ファーム)|りんご園|梨園|果樹園","狩り|摘み取り|もぎ取り|観光農園"),
"観光牧場":("","牧場|ファームパーク","(ふれあい|乳しぼり|乳搾り|えさやり|エサやり|バター作り|アイス作り).{0,10}|観光牧場"),
"遊覧船・水上バス":("boat_tour","遊覧船|観光船|クルージング|クルーズ船|水上バス|川下り","遊覧|観光船|クルー[ズジ]|水上バス|川下り"),
"屋形船":("","屋形船","屋形船"),
"キッズパーク・屋内遊び場":("indoor_playcenter","キッズパーク|キッズランド|屋内遊び場|室内遊園地|あそびパーク|キッズプレイ","遊び場|あそび|キッズ"),
"プラネタリウム":("planetarium","プラネタリウム","プラネタリウム"),
"酒蔵・ワイナリー・ブルワリー":("winery brewery distillery","ワイナリー|ブルワリー|ブリューイング|brewing|brewery|蒸留所|蒸溜所|酒蔵","見学|試飲|テイスティング|タップルーム|taproom|直売所|直営|併設"),
"工場見学":("","工場見学|見学工場","工場見学|見学"),
"横丁・飲み屋街":("","(横丁|横町|屋台村)$","横丁|横町|屋台村"),
}
BADH=re.compile(r"facebook|instagram|twitter|//x\.com|tabelog|hotpepper|gnavi|gurunavi|google|goo\.gl|ameblo|line\.me|lin\.ee|youtube|tiktok|wikipedia|jalan|retty|tripadvisor|bit\.ly|linktr|lit\.link|yelp|foursquare|ekiten|navitime|mapion|yahoo|rakuten|epark|asoview|activityjapan|veltra|note\.com|blog|livedoor|fc2web|4travel|goguynet|walkerplus|itp\.ne|pokepara|sauna-ikitai|dartslive|airbnb|booking\.com|beauty\.|loco\.|minkara|jimoty|peatix|tiget|connpass|amazon|eparkgourmet|ikyu|ubereats|demae|hitosara|navi\.|coubic|stores\.jp|base\.shop|thebase")
BADN=re.compile(r"跡地?$|閉店|駐車場|バス停|レンタカー|カートリッジ|ソープ|デリヘル|ヘルス(?!ケア)|不動産|整骨|コンカフェ|ガールズ|協会$|連盟$|部$|株式会社|有限会社|\(株\)|（株）|店舗用|歯科|クリニック|ホテル|旅館|民宿|ペンション|イオンシネマ|ラウンドワン|ROUND ?1",re.I)
nk=lambda t:re.sub(r"[\W_]+","",unicodedata.normalize("NFKC",t or "").lower())
def dist(a,b,c,d): return math.hypot((a-c)*111000,(b-d)*111000*math.cos(math.radians(a)))
S=[]; 
for f in glob.glob('poke-events/spots/[0-9][0-9].json'): S+=json.load(open(f))['spots']
G=collections.defaultdict(list)
for s in S: G[(round(s['lat'],2),round(s['lon'],2))].append(s)
drop=json.load(open('poke-events/tools/spot_drop.json')); dropn=set()
def walk(o):
    if isinstance(o,str): dropn.add(nk(o.split('|')[-1]))
    elif isinstance(o,dict):
        for k,v in o.items(): dropn.add(nk(k.split('|')[-1])); walk(v) if not isinstance(v,str) else None
    elif isinstance(o,list): [walk(v) for v in o]
walk(drop)
bad=[l.strip() for l in open('poke-events/tools/bad_sites.txt') if l[0]!='#' and l.strip()]
c=duckdb.connect('ov.db',read_only=True)
rows=c.execute("select id,name,cat,conf,websites,phones,addresses[1].freeform,addresses[1].locality,lat,lng from p where len(websites)>0 and conf>=0.5 and (st is null or st not like '%closed%') and name is not null").fetchall()
C={g:(set(a.split()),re.compile(b,re.I),p) for g,(a,b,p) in R.items()}
out=[];seen=set();st=collections.Counter()
for id,n,cat,cf,ws,ph,ad,lo,la,ln in rows:
    n2=unicodedata.normalize("NFKC",n)
    w=[x for x in ws if x.startswith('http') and not BADH.search(x.lower()) and not any(b in x for b in bad)]
    for g,(cs,rx,p) in C.items():
        if not (cat in cs or rx.search(n2)): continue
        st[g,'all']+=1
        if not w: st[g,'nosite']+=1; break
        if BADN.search(n2) or nk(n) in dropn: st[g,'bad']+=1; break
        k=nk(n); near=[s for i in(-1,0,1) for j in(-1,0,1) for s in G.get((round(round(la,2)+i*.01,2),round(round(ln,2)+j*.01,2)),[])]
        dup=False
        for s in near:
            d=dist(la,ln,s['lat'],s['lon']); q=nk(s['name'])
            if d<200 and s['cat']==g or d<600 and len(k)>2 and len(q)>2 and (k in q or q in k): dup=True;break
        if dup: st[g,'have']+=1; break
        key=(g,round(la,3),round(ln,3))
        if key in seen: break
        seen.add(key)
        out.append(dict(g=g,name=n2,cat=cat,conf=cf,url=w[0],ph=ph or [],ad=ad,lo=lo,lat=la,lon=ln,need=p)); st[g,'cand']+=1; break
json.dump(out,open('cand.json','w'),ensure_ascii=False)
print(len(out),len({urllib.parse.urlparse(o['url']).netloc for o in out}))
for g in R: print(g,{k:st[g,k] for k in('all','nosite','bad','have','cand')})
