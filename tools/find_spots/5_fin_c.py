import json,re,collections,unicodedata,urllib.parse,sys
from judgec import *
O=json.load(open('okc.json'))
STR={"バー":(None,r"(?<![ァ-ン])バー(?![ァ-ンー])|(?<![a-z])(bar|pub)(?![a-z])|パブ"),"酒蔵・ワイナリー・ブルワリー":(r"ワイナリー|ブルワリー|ブリュワリー|ブリューイング|brew|winery|蒸[留溜]所|distill|酒造|醸造|酒蔵|蔵元",None),
"ライブハウス":(None,r"ライブハウス|live ?house|ライブスペース|ライブホール"),
"スパ・岩盤浴":(None,r"岩盤浴"),"個室サウナ":(None,r"個室サウナ|プライベートサウナ|貸切サウナ|private sauna|完全個室"),
"観光牧場":(r"牧場|ファーム|farm|ランド|パーク|酪農",r"ふれあい|乳しぼり|乳搾り|えさやり|エサやり|体験|観光牧場"),
"横丁・飲み屋街":(r"横丁|横町|屋台村",None),"ダーツ":(r"ダーツ|darts|bar|バー",None),
"体験工房":(None,r"(陶芸|ガラス|とんぼ玉|藍染|染物|染め|手作り|手づくり|製作|制作|工房|ろくろ|サンプル).{0,8}体験|体験.{0,6}(教室|工房|メニュー|コース|プラン)"),
"果物狩り・観光農園":(None,r"狩り|摘み取り|もぎ取り|観光農園"),
"忍者・侍体験":(None,r"(忍者|侍|サムライ|殺陣|samurai|ninja).{0,8}(体験|experience)"),
"遊覧船・水上バス":(r"遊覧|観光船|クルー|cruise|汽船|船|川下り|丸|ボート|boat",None),
"動物カフェ":(r"カフェ|cafe|café|喫茶|ねこ|猫|ネコ|ふくろう|フクロウ|cat",r"カフェ|cafe"),
"キッズパーク・屋内遊び場":(None,r"遊び場|あそび場|キッズパーク|キッズランド|プレイ(ランド|ルーム|パーク)|屋内"),
"卓球":(None,r"卓球(場|台|バー|カフェ|スタジオ|センター)|レンタル|一般"),
"着物・浴衣レンタル":(None,r"(着物|浴衣).{0,6}レンタル|レンタル.{0,6}(着物|浴衣)|kimono rental"),
"カート・サーキット":(None,r"カート|サーキット"),"サーフィン":(None,r"サーフィン(スクール|体験|教室)|サーフスクール|体験サーフィン")}
NG=re.compile(r"^(株式会社|有限会社)|事務所|葬|専門学校|高等学校|高校|大学|保育|幼稚園|塾$|ピアノ教室|音楽教室|メディカル|美容室|ネイル|エステ|脱毛|求人|本社$|営業所|倉庫|レンタルスペース",re.I)
ADULT=re.compile(r"18歳未満.{0,10}(禁止|お断り)|アダルト|風俗|キャバ|ハプニング|ストリップ|メンズエステ|コンカフェ|コンセプトカフェ|ガールズバー|ボーイズバー|女装|SMバー|フェティッシュ|キャストの|キャスト募集|カジュアルガールズ",re.I)
FR=re.compile(r"(?<!\d)202[56](?!\d)|令和[78七八]年|R[78]\.\d|(?<!\d)2027(?!\d)")
def clean(n):
    n=re.sub(r"^【[^】]*】|【[^】]*】$|〔[^〕]*〕|\(?公式\)?$","",n).strip()
    m=re.split(r"\s[-–|｜/]\s|[｜|]",n)[0].strip(); n=m if len(m)>=3 else n
    n=re.sub(r"\s*[(（][^)）]{12,}[)）]","",n)
    n=n.strip("~〜 　・-"); return n
st=collections.Counter();U={};out=[];hold=[]
O.sort(key=lambda o:(not re.search(r"[ぁ-んァ-ン一-龥]",o['name']),-o['conf']))
pos=collections.defaultdict(list)
for o in O:
    g=o['g'];t=' '.join(p[1] for p in o['pages'])+' '+o['title'];n=clean(o['name']);nr,pr=STR.get(g,(None,None))
    if NG.search(n) or len(n)>38 or len(nk(n))<2: st['名前NG']+=1;continue
    if ADULT.search(t): st['大人向け']+=1;continue
    if nr and not re.search(nr,n+' '+o['title'],re.I) or pr and not re.search(pr,t,re.I): st['ジャンル違い']+=1;continue
    k=nk(n)
    # 載っている所と重なり（近くの同じ名前、または同じ公式URL）
    L=near(o['lat'],o['lon'])
    u0=lambda u:re.sub(r"^https?://(www\.)?|/+$|index\.\w+$","",u or '').lower()
    if any(dist(o['lat'],o['lon'],s['lat'],s['lon'])<700 and (min(len(k),len(nk(s['name'])))>2 and (k in nk(s['name']) or nk(s['name']) in k) or u0(s.get('url'))==u0(o['url'])) or s['cat']==g and dist(o['lat'],o['lon'],s['lat'],s['lon'])<(60 if g not in('ダイビング','シーシャ','ライブハウス','ライブバー・ジャズバー','ダーツ') else 25) for s in L): st['もう載っている']+=1;continue
    tel=[re.sub(r"\D","",re.sub(r"^\+81",'0',p)) for p in o['ph']]
    if any(dist(o['lat'],o['lon'],x['lat'],x['lon'])<400 and (set(x['_t'])&set(tel) or u0(x['url'])==u0(o['url']) or k in nk(x['name']) or nk(x['name']) in k) for x in pos[g]) or any(dist(o['lat'],o['lon'],x['lat'],x['lon'])<60 for g2 in pos for x in pos[g2] if set(x['_t'])&set(tel) or u0(x['url'])==u0(o['url'])): st['二重']+=1;continue
    same=sum(1 for x in pos[g] if u0(x['url'])==u0(o['url']))
    if same>=1 : st['同じURLの別の場所']+=1;continue
    r=dict(cat=g,name=n,addr=o['addr'],url=o['url'],lat=round(o['lat'],5),lon=round(o['lon'],5),_t=tel,title=o['title'],conf=o['conf'],pref=o['pref'],area=o['area'],tel=o['tel'])
    pos[g].append(r)
    (out if FR.search(t) else hold).append(r)
print(len(O),st,'新しさあり',len(out),'なし',len(hold))
json.dump(out,open('outc.json','w'),ensure_ascii=False);json.dump(hold,open('holdc.json','w'),ensure_ascii=False)
c=collections.Counter(o['cat'] for o in out);print(c.most_common())
