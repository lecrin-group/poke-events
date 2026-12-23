import json,re,collections,unicodedata,html
P={'45':'宮崎県','42':'長崎県','11':'埼玉県','35':'山口県','41':'佐賀県','43':'熊本県'}
CAFE=r'カフェ|かふぇ|(?<![a-z])cafe|café|珈琲|コーヒー|coffee|喫茶|茶房|茶寮|roaster|ロースター|焙煎|甘味'
SW=r'スイーツ|sweets|菓子|ケーキ|パティ|patis|pâtis|ジェラ|gelat|アイス|ソフトクリーム|チョコ|choco|ショコラ|ドーナツ|かき氷|だんご|団子|饅頭|まんじゅう|せんべい|煎餅|カステラ|パンケーキ|プリン|羊羹|羊かん|(?:製菓|菓舗|菓庵|餅)'
NG=r'居酒屋|スナック|焼肉|焼き?鳥|寿司|鮨|ラーメン|うどん|そば|蕎麦|ホテル|旅館|民宿|ゲストハウス|道の駅|ちゃんぽん|中華|食堂|ガールズ|直売所|イオン|酒造|ネットカフェ|勉強|体験教室|イベント|公園|温泉$|キッチンカー|ステイ|割烹|海鮮|弁当|鉄板|ステーキ|餃子'
CH=r'スターバックス|スタバ|ドトール|タリーズ|コメダ|星乃|サンマルク|プロント|ガスト|珈琲館|倉式|むさしの森|シャトレーゼ|不二家|サーティワン|31アイス|ミスタード|ミスド|シアトルズ|ルピシア|ジョイフル|ゴンチャ|上島|カルディ|モスバーガー|マクドナルド|元町珈琲|さかい珈琲|銀座コージー|starbucks|tully|ルノアール|蜂楽|梅月堂|びっくり'
GEN=r'^(グルメ|食べる|目的から探す|施設情報.*|スポット.*|観光スポット|店舗情報.*|和牛|カフェ|スイーツ|.*(?:観光協会|公式|オフィシャル|ガイド|商店街|コンベンション).*|HAGI.*|基本情報|観光情報|Pickup|Area.*|Spot.*|Shopping|SPOT.*|SNS|TOP|ホーム|お知らせ|MENU|検索|食べる:.*|カテゴリー.*|オススメ.*|観光地情報|.*検索|ショップ.*)$'
CATP=[r'nanavi\.jp',r'genre06|saitama-wassyoi',r'himawari-kankou']
R=json.load(open('six/ext.json'));C=[];st=collections.Counter();skip=collections.defaultdict(list)
def clean(x):
    x=unicodedata.normalize('NFKC',html.unescape(x)); x=re.sub(r'\s*もっと見る|詳細を見る|お気に入り 解除する','',x)
    return x.strip(' 　・|｜-–')
for r in R:
    if re.search(r'/(cn|en|ko|tw|zh[-\w]*|kr|th|fr)/',r['url']): continue
    host=r['url'].split('/')[2]; cand=[]
    if 'hirado-net' in host or 'hamanmachi' in host or 'ichibangai' in host or 'spa-u' in host or 'nobekan' in host: cand=[re.split(r' 電話| 住所',r['link'])[0]] if 'nobekan' not in host else []
    for x in re.split(r'\s*[|｜]\s*|\s+[-–—]\s+',r['title'])+r['h']: cand.append(x)
    if 'hagishi' in host and r['h']: cand=[r['h'][-1]]+cand
    n=next((clean(x) for x in cand if clean(x) and not re.match(GEN,clean(x),re.I) and len(clean(x))<=40),'')
    t=r['t']; pf=P[r['pref']]
    m=re.search(r'(?:住所|所在地|〒\s?\d{3}-?\d{4})\s*[:：]?\s*(?:〒?\s?\d{3}-?\d{4})?\s*((?:'+pf+r')?\s*[^\s\d]{1,6}(?:市|郡|町|村)[^\s]{0,24}?\s?\d[\d\-－−‐番地丁目の号]*)',t)
    if not m and 'ichibangai' in host:
        m=re.search(r'住所 ((?:川越市)?[^\s\d]{1,6}\d[\d\-]*)',t)
    if not m and 'hofu' in host: m=re.search(r'基本情報.{0,160}?(防府市[^\s\d]{1,16}[\d\-丁目番地号]*)',t)
    if not n: st['名前なし']+=1; skip['名前なし'].append(r['url']); continue
    if not m: st['住所なし']+=1; skip['住所なし'].append(n); continue
    body=n+' '+r['link'][:200]+' '+(' '.join(r['h'][1:3]))
    i=t.find(n[:8]); near=t[m.start()-0:m.end()+260]
    pre=any(re.search(p,r['url']) for p in CATP)
    cat='カフェ・喫茶店' if re.search(CAFE,n,re.I) else 'スイーツ' if re.search(SW,n,re.I) else 'カフェ・喫茶店' if re.search(CAFE,r['link'],re.I) else 'スイーツ' if re.search(SW,r['link'],re.I) else 'カフェ・喫茶店' if pre else None
    if 'karatsu' in host:
        k=t.find('お気に入りから削除'); g=t[k+9:k+9+len(n)+45]; cat='カフェ・喫茶店' if 'カフェ' in g else 'スイーツ' if 'スイーツ' in g and re.search(SW,n+t[k:k+300]) else None
    if 'chocotabi' in host:
        k=t.find('お気に入り お気に入りに追加'); g=t[max(0,k-70):k]; cat=None if 'カフェ・スイーツ' not in g else 'カフェ・喫茶店' if re.search(CAFE,n,re.I) or not re.search(SW,n,re.I) and re.search(CAFE,t[max(0,k-400):k-30],re.I) else 'スイーツ' if re.search(SW,n+t[max(0,k-400):k-30],re.I) else 'カフェ・喫茶店'
        if cat and re.search('道の駅|いちご園|農園$|そば|うどん',n): cat=None
    if 'hofu' in host: g=t[t.find(n)+len(n):][:120]; cat='カフェ・喫茶店' if 'カフェ' in g else 'スイーツ' if '菓子' in g else None
    if not cat: st['カフェでない']+=1; continue
    if re.search(NG,n) or re.search(CH,n,re.I): st['ほかの店・チェーン']+=1; skip['NG'].append(n); continue
    if re.search(r'閉店(し|いた|の)|閉業(し|いた)|営業(を)?終了(し|いた)|廃業|【閉店】',n+t[max(0,m.start()-250):m.end()+250]): st['閉店・休業']+=1; skip['閉店'].append(n); continue
    a=re.sub(r'\s','',m.group(1)); a='川越市'+a if 'ichibangai' in host and not re.search('川越市',a) else a; a=a if a.startswith(pf) else pf+a
    tel=re.search(r'0\d{1,4}[-(]\d{1,4}[-)]\d{3,4}',t[max(0,m.start()-250):m.end()+300])
    C.append(dict(pref=r['pref'],cat=cat,name=n,addr=a,url=r['url'],tel=tel.group(0) if tel else '',link=r['link'][:120]))
for p,x,(n,tel,a) in json.load(open('six/single.json')):
    n=n.split('Google Map ')[-1].split('詳しくは ')[-1].split('カフェ・軽食 ')[-1].split('公式サイト ')[-1].strip()
    if p=='11' and not a: a=tel;tel=''
    if re.search(r'喫茶|かふぇ|cafe|カフェ|ケーキ|菓子',n,re.I) and not re.search(NG,n): C.append(dict(pref=p,cat='スイーツ' if re.search('ケーキ|菓子',n) else 'カフェ・喫茶店',name=re.sub(r'\((喫茶店|菓子製造|カフェ・予約ランチ)\)','',n),addr=P[p]+(tel if p=='11' and re.match('飯能',tel) else a),url=x,tel=tel,link=''))
U={}
for o in C: U.setdefault((o['pref'],re.sub(r'\W','',o['name']).lower()),o)
C=list(U.values())
json.dump(C,open('six/cand.json','w'),ensure_ascii=False,indent=0)
print(len(R),st,len(C),collections.Counter((o['pref'],o['cat']) for o in C))
print({k:v[:40] for k,v in skip.items()})
