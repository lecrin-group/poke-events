import json,re,glob,sys,collections,urllib.parse as u
sys.path.insert(0,'.'); sys.argv=['x']; import ver
from concurrent.futures import ThreadPoolExecutor
ART=r'[!?！？。]$|\d+選|選[!（(]|記事|Instagram|おすすめ|特集|一覧|更新し|まとめ|モーニング4|美味しい|巡り$|巡り気分|ページ|スイーツを紹介|旅する富山|ラテアート|レッスン|手作り体験|特別な|の糀スイーツ|求めて|レトロ喫茶店$|クーポン|舌鼓|女子散歩|後押し|鑑賞と|ワンシーン|につい|カフェ・スイーツ$|^スイーツ・カフェ$|軽食・ファス|^和菓子・洋菓子$|^銘菓・|喫茶・カフェ$|^カフェ・|Gourmet MAP|のお菓子$|オンラインショップ|過ごす|楽しんで|味わ[うっ]|梅ヶ枝餅|いただく|絶品|NAVI|^屋久島のカフェ$|2024|空間$|外観|住所/|出会う|旅行|昼飲み|隠れ家カフェ&|旅先|ジェラート街道|暮らし|ミュージアムカフェ$|^ガーデンカフェ$|^芋菓子$|朝食を'
OTH=r'明太子|タクシー|一蘭|鰻|コロッケ|ビームス|びいどろ|やまや|雑貨店|絣会館|牧場マルシェ|城井ふる里村|お茶村|茶舗|nana|茶和々|龗|YUZU PREMIUM|太宰府ことりこ|宰府の飛行船|玩具店|ジム&|ペンション|ピーナッツ|水族館|三十三茶屋|リブラン$|マリーナ|伝統産業会館|黒ノ壽|後藤ベーカリー|SURF&CAFE|竹細工|YKK|セレネ|イソップ|ドッグカフェ$|元氣拠点|宿カリ|お好み|友浦サイト|しまのダイニング|湯の花まんじゅう$|幻のチーズケーキ$|池川茶園$|SAKE LAB|Shisha|いわきあられ|根本商店|さくらじま$|TEARLAN|池田選茶堂|IBU CAFE$|^潮風$|貸|スパーク|厳選野菜料理|麦芽水飴|とうふ&|HOSTEL|地獄蒸し®|とり天せんべい|Oxford|高知アイス売店|猫カフェ|食べる生活|ベーカリーカフェ イワゴー|^カフェページ|千葉県の|Dining Cafe & Bar オリーブ|スイーツパーク|どこでもかふぇ|みんなのカフェ|まる。|KOJIYA|旧竹村呉服店|^ムーンロード|CARVAAN|宿$|ホテル|スターバ|珈琲館|21時に|新宿中村屋'
def cl(n):
    n=re.sub(r'^[^】]{1,16}】\s*','',n); n=re.sub(r'\(グルメ・お土産\)|:今治のカフェ特集|^◆|^種子島みやげ |^種子島飲食店 |^種子島クラフトチョコレート|^株式会社 |^\(有\)|^\(資\)|\((かふぇ る ここん|おがわせいか)\)','',n)
    if ' / ' in n: n=n.split(' / ')[0]
    if re.search(r'^[^/]+/(竹林堂|石谷|林盛堂|月世界本舗|つぼや)',n): a,b=n.split('/',1); n=b if re.search('本舗|本店',b) else a
    m=re.search(r'[「](.+?)[」]',n)
    if m and re.search('古民家カフェ「|職人の味・|手づくりの味・|チョコレート「',n): n=re.sub(r'.*味・(.+?)「.*',r'\1',n) if '味・' in n else m.group(1)
    return n.strip(' 「」　')
H={}
for f in glob.glob('t11/d2/*.json')+glob.glob('t11/d3/*.json'):
    for r in json.load(open(f)): H[r['url']]=r['h']
ok=json.load(open('t11/ok.json')); C=[];drop=[];seen=set()
for o in ok:
    n=cl(o['name'])
    if re.search(ART,n) or re.search(OTH,n) or len(n)<2: drop.append(o['name']); continue
    k=(o['pref'],re.sub(r'\W','',n).lower())
    if k in seen: continue
    seen.add(k); o['name']=n; C.append(o)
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
json.dump(out,open('t11/final.json','w'),ensure_ascii=False,indent=0)
P={'08':'茨城','12':'千葉','10':'群馬','40':'福岡','07':'福島','44':'大分','46':'鹿児島','39':'高知','16':'富山','34':'広島','38':'愛媛'}
print(len(ok),'→',len(C),'→',len(out),'保留',len(hold),collections.Counter((o['why'] or '')[:5] for o in out),collections.Counter(P[o['pref']] for o in out))
print('外した',drop); print('保留',[o['name'] for o in hold]); 
for p in P: print(P[p],'／'.join(f"{o['cat'][0]}{o['name']}" for o in out if o['pref']==p))
