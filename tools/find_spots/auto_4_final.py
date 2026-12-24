import json,re,glob,sys,collections,urllib.parse as u
sys.path.insert(0,'.'); sys.argv=['x']; import ver
from concurrent.futures import ThreadPoolExecutor
ART=r"[!?！？。♪]|\d+選|選[!（(]|記事|Instagram|おすすめ|特集|一覧|更新し|まとめ|お知らせ|おしらせ|開催|休業|閉店|休館|ご注文|作り体験|体験$|めぐる|巡り旅|ツアー|ディナー|ティータイム|クリスマス|楽しむ|楽しめる|味わう|飲める|優しい味|いわれる|せんべい、|生きている|category|^(カフェ・スイーツ|スイーツ・カフェ|食べる・カフェ|洋食・(カフェ|喫茶)|軽食/カフェ|和菓子・洋菓子|ソフトクリーム・ジェラート|喫茶店|お菓子|菓子|餅・柏餅|アクセス|メニュー|フォト|南部せんべい|焼きまんじゅう|切り餅|お菓子が買える店|ギャラリー・カフェ|お庭カフェ|&sweets|近くの.*|(お菓子|スイーツ) アーカイブ)$"
OTH=r"ホテル|Hotel|HOSTEL|小さな宿|B&B|Guest House|ふれあいの宿|Dormitory|ベッド|グランドパーク|OMO|グランピング|茶舗|小籠包|鵬天閣|楊記工房|芳子のお茶|Boutique|ラクシス|推し土産|四季料理|プリンセス|ベストプランナーズ|呑み食い処|えちごトキめき|BLESS|福ふくろう|パン・ペルデュ|蜂巣小プリン|勘兵衛饅頭|与一力餅|七味せんべい|玄米煎餅|薯蕷饅頭|古墳まんじゅう|^かもめの玉子$|^猿沢羊羹$|かっこうだんご|あんころ柿|^くずまき高原アイス|^清水羊羹$|^もばら煎餅$|米粉かりんとう|花豆|くるみ餅|玉山|ボードゲーム|菓子王国|中央倉庫群|移動販売|レストラン ジェラ|大衆バル|杉養蜂園|売店|インドレストラン|古河ブランド|フィッシング|グリーンパレス|組合$|ももとせ|駄菓子百貨店|えごまのメニュー"
ART+=r"|検索する|所在地|^■|^お土産$|^おみやげ$|^こだわり$|フェ・軽食$|のいろいろ|食べ歩き|デジタル|グランプリ|感謝祭|特集|メニュー 提供|作り|づくり|part\d|グルメ旅|List\d|ホームページ$|^その他|^(お菓子|菓子|軽食|パン)[・ ]?(スイーツ|お菓子|カフェ)?\*?$|探して|どころ$|^ランチ処$|リーフレット|7選|観光情報サイト|ひと息|湯巡り|百年の夢|浄漸寺|周年|食べる・買う|老舗洋菓子店$|洋食屋|新境地|限定商品|隠れ家カフェ|癒しのカフェ|広がる|食べ放題|催行|について$|旅へ|店舗限定|共有|^洋食・カフェ|スタンプ|(菓子|スイーツ|カフェ)の?一覧"
OTH+=r"|予言カフェ|カラオケ|GUEST HOUSE|guesthouse|秩父飴|みそまんじゅう|みそせんべい|まんじゅう・みそ|茶まんじゅう|本庄だんご|はにわ煎餅|武州|本庄城クッキー|保木野プリン|零れ桜|くわつみ饅頭|ずんだ饅頭|田舎まんじゅう|^手焼き|ひまわり乳業|アンシャーリー|カルスター|美術館|パン・お菓子|^カステラ|薬局|バーガー|パンケーキカフェ|コナズ|佐世保店\)|しばつけ|そごう|焼 おおさか屋|KONNE|ジオパーク|フェ・スイーツ$"
OTH+=r"|^茶販売|^お茶|おかしのまちおか|^和菓子・スイーツ$|^カフェ・喫茶$|ハロウィン|^菓子\(|南九通信|^飫肥の?せんべい$|宮﨑茶房|イタリアン Bar DOMA|リストランテ|ぐりるるーむ|^せんべい工房$|古木家|じゃらんじゃらん|うれしのお茶|パーキング"
OTH+=r"|アラプランチャ|むらもと|^中島美香園$|Hungrybowl|新井園"
def cl(n):
    n=re.sub(r'\s*[:：]\s*(グルメ|観光スポット)\s*\[.*$','',n); n=re.sub(r'^♦カフェ♦\s*|^菓子販売 |^\d+\.|[-−]特産品を買う$','',n); n=re.sub(r'^(中山製菓舗|橋爪菓子舗|太田まんじゅう屋|末廣屋菓子舗|御歌屋菓子舗|風月堂) [A-Za-z ]+$',r'\1',n)
    n=re.sub(r'^[^】]{1,16}】\s*','',n); n=re.sub(r'\(グルメ・お土産\)|:今治のカフェ特集|^◆|^種子島みやげ |^種子島飲食店 |^種子島クラフトチョコレート|^株式会社 |^\(有\)|^\(資\)|\((かふぇ る ここん|おがわせいか)\)','',n)
    n=re.sub(r'^\(株\)|^株式会社|^浦安市優良名産品取扱店 |\s*\*\s*スポット$|\s*\((カフェ|グルメ)\)$','',n)
    if ' / ' in n: n=n.split(' / ')[0]
    if re.search(r'^[^/]+/(竹林堂|石谷|林盛堂|月世界本舗|つぼや)',n): a,b=n.split('/',1); n=b if re.search('本舗|本店',b) else a
    m=re.search(r'[「](.+?)[」]',n)
    if m and re.search('古民家カフェ「|職人の味・|手づくりの味・|チョコレート「',n): n=re.sub(r'.*味・(.+?)「.*',r'\1',n) if '味・' in n else m.group(1)
    return n.strip(' 「」　')
H={}
for f in glob.glob('t13/d2/*.json')+glob.glob('t13/d3/*.json'):
    for r in json.load(open(f)): H[r['url']]=r['h']
ok=json.load(open('t13/ok.json')); C=[];drop=[];seen=set()
for o in ok:
    n=cl(o['name'])
    if re.search('閉店|閉業|休館|休業|開催',o['name']) or 'KEY’S' in n or "KEY'S" in n: drop.append(o['name']); continue
    n=re.sub(r'^農事組合法人 |^創業文化元年 ','',n)
    if '「' in n and '」' not in n: n+='」'
    if re.search(ART,n) or re.search(OTH,n) or len(n)<2: drop.append(o['name']); continue
    k=(o['pref'],re.sub(r'\W','',n).lower().replace('髙','高').replace('é','e').replace('くだもの屋','くだものや'))
    if k in seen: continue
    seen.add(k); o['name']=re.sub(r'^1(?=パティスリー)','',n).replace('マメルド','マメルド')
    if re.search('万十|洋菓子店|けんぴ|まんじゅう|羊羹|煎餅|せんべい',n): o['cat']='スイーツ'
    C.append(o)
BAD=r'google|yahoo|facebook\.com/(sharer|share)|twitter|x\.com|line\.me|youtube|tabelog|hotpepper|jalan|gnavi|tripadvisor|\.go\.jp|\.lg\.jp|w3\.org|goo\.gl|gstatic|wp\.com|adobe|cloudflare|instagram|facebook'
cnt=collections.Counter(d for h in H.values() for d in {u.urlsplit(x).netloc for x in re.findall(r'href=["\'](https?://[^"\'\s]+)',h)})
key=lambda n:re.sub(r'\W','',n.lower())[:4]
def chk(o):
    if o['ov'] is not None: return o,'店データ'
    h=H.get(o['url'],''); t=ver.text(h); i=max(0,t.find(o['name'][:6])); host=u.urlsplit(o['url']).netloc
    if re.search(r'(更新日?|公開日?|投稿日?|掲載日?|LAST UPDATE)\s*[:：]?\s*(202[56])',t,re.I) or re.search(r'"(dateModified|article:modified_time)"\s*[:,]?\s*(content=)?\s*"202[56]',h) or re.search(r'modified_time"\s+content="202[56]',h): return o,'掲載ページが2025年以降に更新'
    L=[x for x in dict.fromkeys(re.findall(r'href=["\'](https?://[^"\'\s]+)',h)) if host not in x and not re.search(BAD,x) and cnt[u.urlsplit(x).netloc]<4]
    for x in L[:3]:
        try:
            fu,g=ver.get(x)
            if re.search(r'202[56]\s*[年./-]',g) and key(o['name']) in re.sub(r'\W','',ver.text(g).lower()): return o,'自分のサイト '+x
        except Exception: pass
    return o,None
out=[];hold=[]
with ThreadPoolExecutor(12) as ex:
    for o,w in ex.map(chk,C): (out if w else hold).append(dict(o,why=w))
json.dump(out,open('t13/final.json','w'),ensure_ascii=False,indent=0)
P={'42':'長崎','11':'埼玉','43':'熊本','45':'宮崎','41':'佐賀','35':'山口','39':'高知','44':'大分'}
print(len(ok),'→',len(C),'→',len(out),'保留',len(hold),collections.Counter((o['why'] or '')[:5] for o in out),collections.Counter(P[o['pref']] for o in out))
print('外した',drop); print('保留',[o['name'] for o in hold]); 
for p in P: print(P[p],'／'.join(f"{o['cat'][0]}{o['name']}" for o in out if o['pref']==p))
