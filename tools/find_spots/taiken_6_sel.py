import json,re
FULL=json.load(open("full.json")); P=json.load(open('pick.json')); D=json.load(open('dyesel.json')); drop=set(D['drop']); food=set(D['food'])
KIMG=re.compile("青山きもの学院|はん和|きもの永見|KIMONO21舞ん|きもの ?HAUS|ジェンヌ|いせやきもの|きもの六花|^外与|着物興栄|うめこ|着付け・さくら|Shanari|たちばな|橿原衣裳|京都きもの町|KIMONO-PRO|きもの円居")
KEEPK=re.compile("金澤着楽々|Kyoto和Style|花乃和服|Sunny Kimono|京あるき|加賀結衣")
K=re.compile(r"散策|街歩き|町歩き|まち歩き|観光|手ぶら|旅行|日帰りレンタル|[1一]日レンタル|変身|舞妓体験|花魁|着物体験|街着|sightseeing|stroll|Kimono Experience|着物で(お出|おで|巡|歩)|城下町|古都",re.I)
KEEP={ # 種類 → 残す名前
'そば打ち':"浅原体験村|ゆうり庵|あらかわ亭|手打ち蕎麦もんど|諏訪そば打ち|あがたの里|楽土|CHIHANA|うさぎ庵|座・蕎麦|紅葉庵|まぎの|おにひら|中山邸|福玄|陽ざ志|山の幸館|十音|神明そば慶|はやうち|鹿野そば処|髙橋そば製粉|^越前そば|宝谷",
'うどん作り':"中野うどん学校|さぬき麺業",'食べ物作り':"沢屋ジャムファクトリー|薪窯ピザ庵|湯来交流|ふらのジャム園|渡辺体験牧場|宮古島チーズ|のぐち屋|奥松瀬川|Patina|南宗味噌|四時農場|アヲハタ|湯浅醤油|たつご|小川の庄|海鮮せんべい塩竈|おこんにゃく茶屋|わさびの駅|野村醤油|Oyaki Farm|えびせんべいの里|福慶|ちむら|福いち|蔵代味噌|明治屋醤油|アメシン|大文字飴|森こん|Obubu",
'和菓子・茶道':"庵 an|千穂菴|蘭華|皐盧庵|野畑茶舗|椿堂|暗香庵|如春園|芭蕉園|茶論|菓子処花月|勉強堂|青栁|菓子処手毬|美好園|Hotei|shin-shin-an",
'忍者・侍':"札幌忍者|風魔|からくり屋敷|Ninja Tokyo|Ninja Shinjuku",'箸作り':"箸屋一膳|あづみの木箸|せいわ|FEEL J|唐木木工",'刀・鍛冶':"五香刃物|藤井刃物",
'寿司作り':"ますのすしミュージアム|Coccole|Umemori|福寿司|二葉鮨三苫|まさ希|だるま鮨|八千代四ツ谷|寿司活LAB|北浜寿司 観音崎|亀八寿司|うどん職人",'相撲':"日楽座|Sumo Hall",'人力車':"昭和レトロ館",'お笑い':"^$",'壊す・斧投げ':"^$",'わんこそば':"^$"}
NGO={'陶芸':"シュクルヴァン|ひなちゃん|絵画・造形|敏右衛門窯\\(|山口堂|食祭",'ガラス':"Ipada|横内ガラス店|紙屋ガラス|グラスアートクラス|満る大|清水硝子|井阪硝子"}
out=[];seen=set()
def clean(n):
    n=re.sub(r"\s*[(（][^)）]*(公式|専門店|ろくろ体験|Kadota|Photo)[^)）]*[)）]?","",n); return n.strip()
import unicodedata
for o in P:
    key=o['name']+'|'+o['addr']; g=o['main']
    if g=='染め・織り' and key in drop: continue
    if g=='着物着付け':
        t=H0=None
        if KIMG.search(o['name']): continue
        t=FULL.get(f"{o['url']}|{round(o['lat'],4)}",'') if 'FULL' in globals() else ''
        if not KEEPK.search(o['name']) and len(K.findall(t))<2: continue
    if g in KEEP and not re.search(KEEP[g],o['name']): continue
    if g in NGO and re.search(NGO[g],o['name']): continue
    if (o['name'],o['addr'][:3]) in seen: continue
    seen.add((o['name'],o['addr'][:3]))
    o=dict(o)
    if key in food: o['cat'],o['grp']='寿司・料理体験','体験・インバウンド'
    if 'Kimono Tea House Maikoya' in o['name']: o['cat']='茶道・書道・和菓子体験'
    out.append(o)
import collections
json.dump(out,open('sel.json','w'),ensure_ascii=False)
print(len(out),collections.Counter(o['main'] for o in out).most_common(),'更新の印なし',sum(not o['fresh'] for o in out))
json.dump([o for o in out if not o['fresh']],open('hold.json','w'),ensure_ascii=False)
