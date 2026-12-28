# -*- coding: utf-8 -*-
# 13回目：保留の合格分・街を回るバス・BBQ場0の県・体験が少ない4県（git の版から作り直すので、何度やっても同じ）
import json,re,subprocess,hashlib,collections as C,sys
R=(sys.argv[1:] or ['u1'])[0]; G0='poke-events/'
raw=lambda p: subprocess.run(['git','-C',G0,'show','HEAD:'+p],capture_output=True,check=True).stdout.decode()
hs=json.loads(raw('tools/hand_spots.json')); ss=json.loads(raw('tools/site_spots.json')); K={r['key'] for r in hs+ss}
md=lambda s,n: hashlib.md5(s.encode()).hexdigest()[:n]
import cand13,bus13
nh=[]
for e in cand13.L+bus13.B:
    e={k:v for k,v in e.items() if k in('cat','name','addr','url','aka','also') and v}; e['aka']=e.get('aka','')
    if not e['aka']: e.pop('aka')
    e['key']='tk'+md('t13'+e['name']+e['addr'],8); assert e['key'] not in K,e; K.add(e['key']); nh.append(e)
assert len({e['name'] for e in nh})==len(nh); assert all(e.get('url') for e in nh)
GRP={'体験工房':'体験・つくる','乗馬':'スポーツ・体を動かす','サーフィン':'スポーツ・体を動かす','ダイビング':'スポーツ・体を動かす','川遊び・カヌー':'公園・自然','寿司・料理体験':'体験・インバウンド','キャンプ・グランピング':'公園・自然','バーベキュー場':'公園・自然','屋形船':'夜・大人の遊び','遊覧船・水上バス':'乗る・移動を楽しむ'}
AKA={'遊覧船・水上バス':'クルーズ クルージング 観光船 cruise','屋形船':'やかたぶね クルーズ 船上宴会 yakatabune','バーベキュー場':'BBQ バーベキュー 手ぶらBBQ','ダイビング':'体験ダイビング シュノーケリング','サーフィン':'サーフィン体験 サーフィンスクール','乗馬':'乗馬体験 ホースライディング','川遊び・カヌー':'カヌー カヤック SUP ラフティング','キャンプ・グランピング':'グランピング キャンプ'}
DROP={96,35,56,88,42,48,204}
FIX={185:'東京都江戸川区',195:'東京都江戸川区',37:'三重県尾鷲市',33:'愛知県蒲郡市',207:'神奈川県横浜市中区'}
NAME={5:'丸兄商社 有田焼ろくろ体験',9:'アトリエ陶',13:'レゼール（ウィングサーフィン・カイト）',38:'竹ネイチャーアカデミー',55:'ウェーブG グラス工房',57:'ベアキャッツ ウインドサーフィン 大阪淀川',58:'シーモンキー 石垣島',70:'ガラス工房やまむら',76:'OCEANS 逗子SUP体験',95:'グレア サーフショップ',114:'あそび屋 長良川ラフティング',118:'No Limit サーフショップ',149:'SUPERB',150:'チャーリーズサーフ',171:'川平湾グラスボート 海邦マリン',173:'屋形船 鈴木屋',175:'海鮮BBQ 竈(かまど)',176:'LUMP COURT ISUMI',177:'駅近バーベキュー 楽園タウン池袋',179:'まるのもり Glamping with Dog',182:'グランピングビレッジ シーグラン',183:'横濱和洋屋形船 ピアフォー',184:'屋形船 太田屋（金沢八景）',185:'屋形船 船宿 あみ武',187:'TERRACE GARDEN 8848 新大久保',194:'与板 中川清兵衛記念BBQビール園',197:'船宿 さわ浦',202:'門司港レトロクルーズ',203:'天草 イルカクラブ',211:'Villa Stella グランピング 備前日生',212:'THE BBQ BEACH THE LIVE',214:'美浜キャンプ場',171:'川平湾グラスボート 海邦マリン'}
ns=[]
for o in json.load(open('acc2.json')):
    i=o['i']
    if i in DROP: continue
    n=re.sub(r'\s{2,}',' ',NAME.get(i,o['name'])).strip('” '); c=o['cat']; assert o['lat'],n
    r=dict(grp=GRP[c],cat=c,name=n,addr=FIX.get(i,o['addr']),url=o['url'],lat=round(o['lat'],5),lon=round(o['lon'],5),key='ov'+md('t13'+n+o['url'],9))
    k=AKA.get(c,'')
    if i in(187,194): r['also']=['ビアガーデン']
    if i in(214,): r['also']=['キャンプ・グランピング']
    if o['name']!=n and i not in(37,): k=(k+' '+re.sub(r'\s+',' ',o['name'])).strip()
    if k: r['aka']=k
    assert r['key'] not in K,n; K.add(r['key']); ns.append(r)
def dump(p,old,new,f=lambda t:t):
    t=f(raw(p)); old=json.loads(t); b=t.rstrip()[:-2]+',\n'+',\n'.join(json.dumps(r,ensure_ascii=False) for r in new)+'\n]'+t[len(t.rstrip()):]
    assert json.loads(b)==old+new; open(R+'/'+p,'w').write(b)
PF='北海道|東京都|京都府|大阪府|[一-龥]{2,3}県'
fx=lambda t:re.sub(r'("addr": ")('+PF+r')\s*\2',r'\1\2',t)
dump('tools/hand_spots.json',hs,nh,fx); dump('tools/site_spots.json',ss,ns,fx)
print('住所の県名二重',len(re.findall(r'"addr": "('+PF+r')\s*\1',raw('tools/site_spots.json')+raw('tools/hand_spots.json'))))
print('手',len(nh),'保留から',len(ns),C.Counter(r['cat'] for r in nh+ns).most_common())
