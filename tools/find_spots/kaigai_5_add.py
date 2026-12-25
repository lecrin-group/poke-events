# -*- coding: utf-8 -*-
import json,hashlib,re,sys
sys.argv=sys.argv[:1]
import hand2
R='/Users/nagisa/Documents/GitHub/poke-events/tools/'
O=json.load(open('pick.json')); O.sort(key=lambda o:(o['main'],not o['fresh']))
# もう載っている所・更新の印が無い所・番地を公式で確かめられなかった所は足さない
SKIP=('両足院','東光禅寺','MAIKOYA','NINJA DOJO','デザインポケット','さんぷる工房','春花園','安達くみひも','Simply Oishii','たこ昌')
hs=json.load(open(R+'hand_spots.json')); ss=json.load(open(R+'site_spots.json')); K={r['key'] for r in hs+ss}
nh=[]
for e in hand2.E:
    if e['name'].startswith(SKIP): continue
    r=dict(cat=e['cat'],name=e['name'],addr=e['addr'],url=e['url'],aka=e['aka'],key='tk'+hashlib.md5((e['name']+e['url']).encode()).hexdigest()[:8])
    if e.get('also'): r['also']=e['also']
    assert r['key'] not in K; K.add(r['key']); nh.append(r)
J='和太鼓・坐禅・日本文化体験'; T='体験工房'; S='忍者・侍体験'; C='茶道・書道・和菓子体験'
z='坐禅体験 座禅 写経体験 禅 zazen'; w='和太鼓体験 太鼓体験 太鼓教室 taiko'
P={0:(J,'三線体験 三味線 沖縄の楽器 sanshin'),1:(J,'尺八体験 和楽器 shakuhachi'),4:(J,'三味線体験 和楽器 shamisen'),8:(J,'三味線体験 小唄 和楽器 shamisen'),
 16:(T,'シーサー作り シーサー色塗り 沖縄 工芸体験'),17:(T,'七宝焼体験 七宝焼 cloisonne'),18:(T,'七宝焼体験 尾張七宝 cloisonne'),33:(T,'江戸小紋 染め体験 染物体験'),
 39:(J,w+' ミニ太鼓作り'),40:(J,w),45:(J,w),52:(J,z+' 宿坊 念珠作り',['お寺']),55:(J,z,['お寺']),58:(J,z,['お寺']),60:(J,z,['お寺']),
 71:(J,'茶道体験 書道体験 着物 日本文化体験',[C]),73:('着物・浴衣レンタル','着物レンタル 着付け体験 kimono 茶道体験',[C]),
 79:(T,'陶芸体験 絵付け体験 有田焼 トレジャーハンティング pottery'),80:(S,'居合体験 試し斬り 日本刀 侍体験 samurai'),87:(T,'盆栽体験 盆栽作り bonsai'),93:(T,'盆栽体験 盆栽作り bonsai'),103:(T,'金継ぎ体験 金継ぎ教室 kintsugi')}
G={T:'体験・つくる'}; ns=[]
for i,v in P.items():
    o=O[i]; r=dict(grp=G.get(v[0],'体験・インバウンド'),cat=v[0],name=o['name'].strip(),addr=o['addr'],url=o['url'],lat=o['lat'],lon=o['lon'],key='ov'+hashlib.md5(('en'+o['name']+o['url']).encode()).hexdigest()[:9],aka=v[1])
    if len(v)>2: r['also']=v[2]
    assert r['key'] not in K; K.add(r['key']); ns.append(r); print(i,r['name'],'|',r['addr'],'|',r['cat'],o['fresh'])
open(R+'hand_spots.json','w').write('[\n'+',\n'.join(json.dumps(r,ensure_ascii=False) for r in hs+nh)+'\n]\n')
open(R+'site_spots.json','w').write(json.dumps(ss+ns,ensure_ascii=False,indent=0))
raw=open(R+'aliases.json').read(); al=json.loads(raw)
add={'14|建長寺':z,'14|円覚寺':z,'18|永平寺':z+' 参禅','14|總持寺':'写経体験 禅','26|妙心寺':z,'26|両足院':z,'14|東光禅寺':z,
 '26|Ninja dojo and store':'忍者体験 手裏剣 ニンジャ道場','27|デザインポケット':'食品サンプル作り体験 food sample','21|さんぷる工房':'食品サンプル作り体験 food sample','13|春花園BONSAI美術館':'盆栽体験 盆栽 bonsai'}
for k,v in add.items(): assert k not in al; al[k]=v
open(R+'aliases.json','w').write(json.dumps(al,ensure_ascii=False,indent=1)+('\n' if raw.endswith('\n') else ''))
p=R+'spot_fix.py'; t=open(p).read()
A={('14','建長寺'):J,('14','円覚寺'):J,('18','永平寺'):J,('14','總持寺'):J,('26','妙心寺'):J,('26','両足院'):J,('14','東光禅寺'):J,('26','Ninja dojo and store'):S,('27','デザインポケット'):T,('21','さんぷる工房'):T,('13','春花園BONSAI美術館'):T}
t=t.replace('ALSO = {   # ほかのジャンルにも出す\n','ALSO = {   # ほかのジャンルにも出す\n    # 2026-12-26 海外の日本案内を手がかりに、公式で坐禅・写経・忍者・食品サンプル・盆栽の体験を確かめた所（検索の言葉は aliases.json の「県|名前」）\n'+''.join(f'    ("{a}", "{b}"): ["{c}"],\n' for (a,b),c in A.items()),1)
t=t.replace('''    if _al.get(s["name"]):
        s["aka"] = _al[s["name"]]''','''    a = _al.get(s["pref"] + "|" + s["name"]) or _al.get(s["name"])   # 同じ名前のお寺が別の県にもあるので「県|名前」が先
    if a:
        s["aka"] = a''')
open(p,'w').write(t)
p=R+'spot_genres.py'; t=open(p).read()
l='    ("体験・インバウンド", "寿司・料理体験", '; assert t.count(l)==1
t=t.replace(l,'    ("体験・インバウンド", "和太鼓・坐禅・日本文化体験", lambda t: has(r"太鼓体験|坐禅体験|座禅体験|写経体験|三線体験|三味線体験|日本文化体験", nm(t))),   # 2026-12-26 海外の日本案内によく出る体験\n'+l); open(p,'w').write(t)
p=R+'official_spots.py'; t=open(p).read()
l='         "茶道・書道・和菓子体験": "体験・インバウンド",'; assert t.count(l)==1
t=t.replace(l,'         "和太鼓・坐禅・日本文化体験": "体験・インバウンド",   # 2026-12-26 海外の日本案内を手がかりに、公式で体験と住所を確かめた所\n'+l); open(p,'w').write(t)
print(len(nh),len(ns))
