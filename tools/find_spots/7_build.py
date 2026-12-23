import json,re,hashlib,collections,unicodedata,os
import drops
W2={"カフェ・喫茶店":r"カフェ|かふぇ|cafe|café|珈琲|コーヒー|coffee|喫茶|roaster|焙煎","スイーツ":r"ケーキ|菓子|スイーツ|パティス|patisserie|ジェラ|gelat|アイス|チョコ|choco|ドーナツ|かき氷|パンケーキ|餅|だんご|団子|せんべい|sweets|プリン|cake",
"美術館・ギャラリー":r"ギャラリー|gallery|美術|芸術館|アートスペース|アートルーム","キャンプ・グランピング":r"キャンプ|グランピング|camp|glamping|アウトドア"}
NG2=re.compile(r"家族葬|葬|傾聴|出張カフェ|買取|売却|ホテル|hotel|不動産|眼科|英会話|書道教室|スタジオde|株式会社|開発$|受付|協会|フォトスタジオ|工務店|リフォーム|アウトレット|通販|NPO|社会福祉|レンタルスタジオ|サンガ|パチンコ|海ぶどう|土井貴裕|料理 |合宿|専門学校|デイサービス|就労|コミュニティ",re.I)
CHAIN=re.compile(r"key'?s cafe|キーズカフェ|スターバックス|starbucks|ドトール|タリーズ|コメダ|星乃|サンマルク|プロント|ガスト|元町珈琲|倉式|むさしの森|珈琲館|上島|ベローチェ|高倉町",re.I)
A=[o for f in('out.json','hold_ok.json') for o in json.load(open(f)) if not drops.drop(o)]
B=[o for f in('outb.json','holdb_ok.json') if os.path.exists(f) for o in json.load(open(f)) if not drops.drop(o) and re.search(W2[o['cat']],o['name']+' '+o['title'],re.I) and not NG2.search(o['name']+' '+o['title']) and not CHAIN.search(o['name'])]
from judge import dist,nk
IX=json.load(open('poke-events/spots/index.json')); G={c:g for g,cs in IX['groups'].items() for c in cs}
out=[];keys=set()
for o in A+B:
    if any(dist(o['lat'],o['lon'],x['lat'],x['lon'])<300 and (o['url'].rstrip('/')==x['url'].rstrip('/') or nk(o['name'])==nk(x['name'])) for x in out): continue
    k='ov'+hashlib.md5((o['cat']+o['url']+o['name']).encode()).hexdigest()[:9]
    if k in keys: continue
    keys.add(k); n=re.sub(r"[\U0001F000-\U0001FAFF\u200d\ufe0f]","",o['name']).strip()
    out.append(dict(grp=G[o['cat']],cat=o['cat'],name=n,addr=o['pref']+o['area'],url=o['url'],lat=o['lat'],lon=o['lon'],key=k))
out.sort(key=lambda o:(o['cat'],o['addr'],o['name']))
json.dump(out,open('site_spots.json','w'),ensure_ascii=False,indent=0)
print(len(out),collections.Counter(o['cat'] for o in out).most_common())
