import json,re,glob,sys,urllib.parse as u
sys.path.insert(0,'.'); sys.argv=['x']; import ver
from concurrent.futures import ThreadPoolExecutor
DROP=r'ポンポコ村|メルキュール|ドルフィンクルーズ|てっぱん屋 待夢|いけす ろばた|ルルサス防府|^志$|パン職人|えきマチ|ダンテ大丸|上里サービス|シズキ|城の茶屋|お食事・喫茶 みなみ|八木牧|Pine house|ママ・キッズ|珈琲屋OB|三ツ和荘|おにっこ|おいもの|鎌倉 小江戸|原田商店|薩拉|抹茶ステーション|コーヒーボーイ|玄蕃|パン工房 ハイジ|そらコッペ|Bakery & Caf|川越パターテ|作業所|着物レンタル|^道灌$|リビスコ|Guesthouse Cafe|大丸|百足屋'
REN={'日本初の木造空間で木の香りに包まれる至福の時間!':'D・Dカフェ（睦モクヨンビル）','中屋菓子舗 有限会社':'中屋菓子舗','(有)あかね':'御菓子司 あかね','ゆかりや (アートFALSH)':'ゆかりや','SASEBO スィーツ プティ イクタ':'SASEBOスイーツ プティイクタ','唐津市 ふるさと会館 アルピノ':'唐津市ふるさと会館アルピノ カフェコーナー','CAFE・KIKI カフェ・キキ':'CAFE・KIKI','藍染めの体験AIMA(藍間) 藍染工房/旅籠/カフェ/ギャラリー':'AIMA（藍間）カフェ・ギャラリー','毛利ミュージアムショップ・ギャラリー舞衣':'ギャラリー舞衣','カフェまいん(秩父ふるさと館)':'カフェまいん（秩父ふるさと館）','スイーツラボボングー/ベーカリーキッチンスリーピース':'スイーツラボ ボングー','LAPPY CAFE/GUEST HOUSE LAPPY':'LAPPY CAFE'}
KEEPHOST=r'nanavi\.jp|takachiho-kanko|t-island|chocotabi|koedo\.or|spa-u\.net/facility/202[456]'
H={}
for f in glob.glob('six/p_*.json')+glob.glob('six/p2*.json'):
    for r in json.load(open(f)): H[r['url']]=r['h']
ok=json.load(open('six/ok.json')); out=[];hold=[]
BAD=r'google|yahoo|facebook\.com/(sharer|share)|twitter|x\.com|line\.me|youtube|tabelog|hotpepper|jalan|gnavi|tripadvisor|\.go\.jp|\.lg\.jp|w3\.org|goo\.gl|gstatic|wp\.com|adobe|cloudflare'
import collections
cnt=collections.Counter(d for h in H.values() for d in {u.urlsplit(x).netloc for x in re.findall(r'href=["\'](https?://[^"\']+)',h)})
def chk(o):
    host=u.urlsplit(o['url']).netloc
    if o['ov'] is not None or re.search(KEEPHOST,o['url']): return o,'店データ' if o['ov'] else '今も直されている公式一覧'
    L=[x for x in dict.fromkeys(re.findall(r'href=["\'](https?://[^"\']+)',H.get(o['url'],''))) if host not in x and not re.search(BAD,x) and (cnt[u.urlsplit(x).netloc]<4)]
    for x in L[:3]:
        try:
            fu,h=ver.get(x); t=ver.text(h)
            if fu and re.search(r'202[56]\s*[年./-]',h) and re.search(re.escape(o['name'][:3]),t): return o,'自分のサイト '+x
        except Exception: pass
    return o,None if not L else 'NG '+L[0]
C=[o for o in ok if not re.search(DROP,o['name'])]
with ThreadPoolExecutor(8) as ex:
    for o,w in ex.map(chk,C):
        o['name']=REN.get(o['name'],o['name']); o['name']=re.sub(r'【.*?】','',o['name']).strip()
        (hold if not w or w.startswith('NG') else out).append(dict(o,why=w))
json.dump(out,open('six/final.json','w'),ensure_ascii=False,indent=0)
print(len(ok),'→',len(C),'→',len(out),'保留',len(hold))
print('保留：',[(o['name'],o['why']) for o in hold]); print('自分のサイトで確認：',[(o['name'],o['why']) for o in out if o['why'].startswith('自')])
