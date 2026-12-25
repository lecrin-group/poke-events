# 選んだ所を hand_spots / site_spots に足す（何度やっても同じになるよう、git の版から作り直す）
import json,re,subprocess,hashlib,sys,unicodedata,collections
import hand_new
R='poke-events/'
git=lambda p: json.loads(subprocess.run(['git','-C',R,'show','HEAD:'+p],capture_output=True,check=True).stdout)
hs=git('tools/hand_spots.json'); ss=git('tools/site_spots.json'); K={r['key'] for r in hs+ss}
def key(s,n):
    k=hashlib.md5(s.encode()).hexdigest()[:n]
    return k
nh=[]
for e in hand_new.E:
    e=dict(e); e['key']='tk'+key(e['name']+e['addr'],8); assert e['key'] not in K; K.add(e['key']); nh.append(e)
WORDS={ # ジャンルごとの、検索で当てる言葉。公式の文章にある物だけ付ける
 'そば打ち':[('そば打ち体験 手打ちそば体験 蕎麦打ち','')], 'うどん作り':[('うどん打ち体験 うどん作り体験','')],
 '寿司作り':[('寿司体験 寿司作り 寿司握り体験 sushi making','')], '箸作り':[('箸作り体験 箸づくり マイ箸','')],
 '刀・鍛冶':[('刀作り 鍛冶体験 刃物作り 包丁作り','')], '忍者・侍':[('忍者体験','忍者|ninja|手裏剣'),('侍体験 甲冑','甲冑|samurai|サムライ')],
 '相撲':[('相撲ショー sumo','')], '人力車':[('観光人力車 rickshaw','')], '着物着付け':[('着物レンタル 着付け体験 kimono','')],
 '和菓子・茶道':[('茶道体験','茶道|tea ceremony'),('抹茶体験','抹茶'),('和菓子作り体験','和菓子'),('書道体験','書道')],
 '陶芸':[('陶芸体験','陶芸|ろくろ|手びねり|作陶'),('ろくろ体験','ろくろ|ロクロ'),('絵付け体験','絵付')],
 'ガラス':[('ガラス作り体験','ガラス|硝子|切子|glass'),('吹きガラス','吹きガラス'),('切子','切子'),('とんぼ玉','とんぼ玉|トンボ玉'),('ステンドグラス','ステンドグラス'),('キャンドル作り','キャンドル|candle'),('サンドブラスト','サンドブラスト')],
 '食べ物作り':[('食べ物作り体験 料理体験','')]+[(w+'作り体験',w) for w in ('ジャム','ピザ','チーズ','味噌','醤油','おやき','こんにゃく','ちくわ','ソーセージ','飴','せんべい','わさび漬')],
 '染め・織り':[('手作り体験 ものづくり体験','')]+[(a,b) for a,b in (('藍染め体験','藍染'),('染め物体験','友禅|型染|草木染|染色体験|染め体験'),('機織り体験','機織|はた織|手織'),('指輪作り ペアリング','指輪(作|手作|づくり|制作)|リング(作|手作|制作|体験)|ペアリング'),('アクセサリー作り','アクセサリー'),('レザークラフト 革細工','レザークラフト|革細工|革小物'),('木工体験','木工'),('和紙 紙すき体験','紙漉|紙すき'),('水引体験','水引'),('食品サンプル作り','食品サンプル'),('漆 蒔絵体験','蒔絵|沈金'),('絵付け体験','絵付'))]}
FULL=json.load(open('full.json')); P=json.load(open('final.json')); ns=[]
DUP={'着物レンタル 浅草愛和服/和服出租 淺草愛和服','アヲハタ株式会社 ジャム工場','なかむら硝子工房(株)'}; P=[o for o in P if o['name'] not in DUP]
NAME={'Sakura Kimono Kyoto,桜きもの京都、さくらきものレンタル':'桜きもの京都 奈良店','金澤着楽々(金沢 着物 レンタル)':'金澤着楽々','Jaちちぶ、そば道場あらかわ亭':'そば道場あらかわ亭','越前そば':'越前そばの里','エ・マーサ(貸衣装・写真スタジオ・舞妓変身・Weddingプロデュース)':'エ・マーサ（舞妓変身・貸衣装）','きものレンタルwargo 金沢香林坊店 着物で金沢観光':'きものレンタルwargo 金沢香林坊店','御崎ガラス舎 (兵庫県)':'御崎ガラス舎','着物レンタル 浅草愛和服/和服出租 淺草愛和服':'着物レンタル 浅草愛和服','天然石工房cue(新潟競馬場入口角)':'天然石工房cue','atelier ROE 大阪店 ふたりで作る結婚指輪 婚約指輪':'atelier ROE 大阪店','アトリエパティオ・フラワーデザインスクール/レッスン体験':'アトリエパティオ','ますまる ますのすしミュージアム':'ますのすしミュージアム','蜩窯(ひぐらしがま)/ ヒグラシ Cafe & Pizza':'蜩窯（ひぐらしがま）','札幌で吹きガラス  硝子工房 Glow':'硝子工房 Glow','きものレンタル・都(Kimono rental shop Miyako)':'きものレンタル・都'}
for o in P: o['name']=re.sub(r'\s{2,}',' ',NAME.get(o['name'],o['name']))
for o in P:
    t=FULL.get(f"{o['url']}|{round(o['lat'],4)}",'')+' '+o['name']+' '+o['s']; ak=[]
    for g in sorted(o['th'],key=lambda g:g!=o['main']):
        if g!=o['main'] and o['th'][g]<3 or g not in WORDS or g in('お笑い','壊す・斧投げ','人力車') and g!=o['main']: continue
        for a,b in WORDS[g]:
            if not b or len(re.findall(b,t,re.I))>=2: ak+= [w for w in a.split() if w not in ak]
    r=dict(grp=o['grp'],cat=o['cat'],name=o['name'],addr=o['addr'],url=o['url'],lat=o['lat'],lon=o['lon'],key='ov'+key('taiken'+o['name']+o['url']+str(o['lat']),9),aka=' '.join(ak[:12]))
    if r['name']=='菓子処手毬': r['also']=['スイーツ']
    if r['name']=='ますのすしミュージアム': r['also']=['美術館・ギャラリー']
    assert r['key'] not in K,r; K.add(r['key']); ns.append(r)
# 手で確かめた所と重なる物は site 側をやめる
nk=lambda s:re.sub(r"[\W_]+","",unicodedata.normalize('NFKC',s).lower())
dom=lambda u:re.sub(r'^https?://(www\.)?','',u).split('/')[0]
HD={dom(e['url']) for e in nh}-{'travelingjapan.com'}
ov=[r['name'] for r in ns if dom(r['url']) in HD]; ns=[r for r in ns if dom(r['url']) not in HD]
def dump(p,old,new):
    raw=subprocess.run(['git','-C',R,'show','HEAD:'+p],capture_output=True).stdout.decode()
    for kw in (dict(indent=0),dict(indent=1),dict(indent=2),dict(),dict(separators=(',',':'))):
        for nl in ('','\n'):
            if json.dumps(old,ensure_ascii=False,**kw)+nl==raw: open(R+p,'w').write(json.dumps(old+new,ensure_ascii=False,**kw)+nl); return
    if raw.startswith('[\n'):
        L='[\n'+',\n'.join(json.dumps(r,ensure_ascii=False) for r in old)+'\n]\n'
        if L==raw or L.strip()==raw.strip(): open(R+p,'w').write('[\n'+',\n'.join(json.dumps(r,ensure_ascii=False) for r in old+new)+'\n]\n'); return
    raise SystemExit('書き方が合わない '+p+repr(raw[:80]))
dump('tools/hand_spots.json',hs,nh); dump('tools/site_spots.json',ss,ns)
print('手',len(nh),'店データ',len(ns),'重なりでやめた',ov,collections.Counter(r['cat'] for r in nh+ns).most_common())
