import json,re,collections as C,unicodedata
import judge as J
AP=C.defaultdict(C.Counter)
for s in J.S: AP[s['area']][s['pref']]+=1
def fixpref(o):
    L=sorted(J.near(o['lat'],o['lon'],2),key=lambda s:J.dist(o['lat'],o['lon'],s['lat'],s['lon']))[:15]
    a=re.sub(r'^(北海道|東京都|大阪府|京都府|.{2,3}県)','',o['addr'])
    p=[s['pref'] for s in L if s['area']==a] or [s['pref'] for s in L if a and (a in s['area'] or s['area'] in a)]
    if p: return J.PR[int(C.Counter(p).most_common(1)[0][0])-1]+a
    return None
D=[dict(o,src='j') for o in json.load(open('deepv.json'))]
OKJ={6,47,192,217,240,250,366,394,61,229,92,432,118,134,350,63,436,485}; OKN={'有限会社ランドアース','Mapsパラグライダースクール','能登島ガラス工房','エコサーファー','どんぐり工房','Enjoy工房','海岸公園馬術場','海の遊び処 なかゆくい','株式会社 Jb北広島乗馬クラブ'}
OKB={'糸満マリンセンター','ベビーシャーク刈谷店','陶芸工房陶治','砂山ビーチ・マリンクラブ','パスキーダイブステーション','オープンゲート宮古島','ダイビングサービス mieux','パドリングアーキペラゴ'}
K=[dict(o,src='k') for i in(0,1) for o in json.load(open(f'k2/deep{i}.json'))]
NK=re.compile('^真木|東海汽船|グッドリバー|レッツ|Smile Bbq|ライダーズイン|バーベキュー・ジャパン|船宿縄定')
R=[];st=C.Counter()
for o in D+K:
    fr=o['fresh'] or o.get('y')
    if o['src']=='j':
        w=o['v']
        ok=w=='OK' or (o['i'] in OKJ and fr) or (o['i']=='n' and o['name'] in OKN and fr) or (w=='番地?' and o['name'] in OKB)
    else:
        if NK.search(o['name']): continue
        w='NG:'+o['st'][:10] if o['st']!='ok' else '更新不明' if not fr else '閉店?' if o['cl'] else '休止?' if o['off'] else '番地?' if o['i']=='n' and not o['num'] else 'OK'; ok=w=='OK'
    if w!='OK' and o['src']=='k' : print(w,o['i'],o['name'][:22],o.get('off','')[:36],o.get('y'))
    st[(o['src'],w)]+=1
    if not ok: continue
    a=fixpref(o)
    if not a: print('県不明',o['name'],o['addr']); continue
    if a!=o['addr']: print('県を直す',o['name'][:16],o['addr'],'→',a)
    R.append(dict(o,addr=a))
print(st); print(len(R),C.Counter(o['cat'] for o in R)); json.dump(R,open('fin1.json','w'),ensure_ascii=False)
