# -*- coding: utf-8 -*-
# 12回目：ヘリ・クルーズ・屋形船・高級車とバイクのレンタル・グランピング・BBQ と、じゃらんを手がかりにした体験を足す（git の版から作り直すので、何度やっても同じ）
import json,re,subprocess,hashlib,unicodedata,collections as C,math,sys
sys.path.insert(0,'.')
R='poke-events/'
raw=lambda p: subprocess.run(['git','-C',R,'show','HEAD:'+p],capture_output=True,check=True).stdout.decode()
hs=json.loads(raw('tools/hand_spots.json')); ss=json.loads(raw('tools/site_spots.json')); K={r['key'] for r in hs+ss}
md=lambda s,n: hashlib.md5(s.encode()).hexdigest()[:n]
F=json.load(open('fin1.json')); RT=json.load(open('rent.json'))
HELI,CAR='ヘリコプター・遊覧飛行','高級車・バイクのレンタル'
GRP={HELI:'乗る・移動を楽しむ',CAR:'乗る・移動を楽しむ','遊覧船・水上バス':'乗る・移動を楽しむ','屋形船':'夜・大人の遊び','バーベキュー場':'公園・自然','キャンプ・グランピング':'公園・自然','ビアガーデン':'カフェ・食べる'}
AKA={HELI:'ヘリ ヘリコプター遊覧 遊覧飛行 ヘリクルージング helicopter',CAR:'レンタル レンタカー rental','遊覧船・水上バス':'クルーズ クルージング 観光船 cruise','屋形船':'やかたぶね クルーズ 船上宴会 yakatabune','バーベキュー場':'BBQ バーベキュー 手ぶらBBQ','ダイビング':'体験ダイビング シュノーケリング','サーフィン':'サーフィン体験 サーフィンスクール','乗馬':'乗馬体験 ホースライディング','川遊び・カヌー':'カヌー カヤック SUP ラフティング'}
# 目で見て外す：場所がちがう・2回出ている・体験の店ではない・閉店
DROP={1,5,59,213,333,364,421,422,464,30,68,77,138,142,143,144,173,248,253,262,120,283,284,291,297,307,318,321,336,359,380,387,398,402,409,414,428,451,460,491,492,496}
NAME={1:'光風窯',5:'九つ井 陶郷',16:'革と珈琲 ファンファン',17:'NAOC 日光・鬼怒川',27:'馬森牧場',28:'ヨウテイアウトドア',41:'アンプラグド',45:'アクティビティ奥会津',50:'瑞光窯 京都清水店',57:'アドベンチャークリエイトショップ コンパス',60:'ナル 長良川ラフティング',71:'エバーグリーンホースガーデン',86:'冒険島',88:'若狭高浜ダイビングサービス 遊Dive',93:'伊豆ダイビングスクール',96:'さんご礁の海から',97:'ガイドの山小屋',98:'コアジロサップツアー',104:'ホースランドわたり',105:'雪国アウトドアガイドクラブ',109:'スロフサーフデザイン',112:'宮古島SUP Smile Sunny',
119:'マリンハウスシーサー 那覇店',129:'スッゴイスポーツ',151:'オハナウィズ',158:'ブルーコーラル 石垣島',159:'モオサップ 宮古島',172:'ラブリーホースガーデン',174:'五島ダイビングセンター ナイスばでぃー',176:'MalDive 沖縄',179:'海風だいばーず',186:'奏絲綴苑',188:'バックス おんもし店',189:'HARIOランプワークファクトリー小高',
194:'ダイブハウス コーコス',213:'タスクサーフボード仙台',226:'ダイビングショップ ビーチタイム',229:'水野染工場 日比谷OKUROJI店',230:'マリンハウスシーサー 阿嘉島店',234:'サーフボードバンク',244:'ダイビングスクールサンズ 大阪天王寺',251:'トータルマリンスポット ニューズ',255:'ウォータードア',287:'リープスクーバアマミ',296:'なかゆくい',
299:'つりぼり&バーベキューガーデン 清流',301:'難波 ザ ルーフトップ バーベキュー',308:'丸文松島汽船',309:'温泉グランピング シマブルー',313:'郷音-G.O.A.T.-',314:'泉大津なぎさ公園 BBQ N GRILL',316:'富士山清水港クルーズ',319:'woody garden バーベキュー場',322:'GLAGANA(グラガナ)',328:'岡山グランピング Setorini Bizen',330:'船宿 釣新',334:'ナプーカラビーチリゾート',337:'河口湖バーベキュー glow',340:'キャプテンズ バーベキューテラス',347:'レンタルバイク route・419',
351:'BBQ&CAMP THE B’NC イオンモール幕張新都心',352:'エクセル航空 那覇',356:'アートパーク 伊勢志摩グランピング&バーベキュー',362:'ざうお Harbor House BBQガーデン',363:'舞鶴公園BBQガーデン',364:'TENT 一宮グランピングリゾート',365:'グランピング船 メリーグリーン',366:'BALCONIWA 千駄ヶ谷',367:'グランエレメント',369:'ソラニワ CAFE&BBQ',371:'シンフォニー 東京湾クルージング',372:'グランピング&リゾート ウッドデザインパーク知多',374:'トライアンフ沖縄',376:'グランオーシャンリュクス海熊野',377:'numatana glamping resort',378:'シーサイドバーベキュー',379:'WILD BEACH 木更津',382:'富士公園バーベキュー THE BBQ POINT',383:'佐渡BBQガーデン',385:'川とBBQのキャンプフィールド',386:'ファミリーキャンプ場やまびこ',390:'グランピングカシマ753',392:'桜井サイクルセンター レンタルバイク熊野',394:'BBQ Village 多度峡',
404:'グランピングカフェ&BBQ たき火',407:'ザランタン三瀬高原',408:'ザランタン東かがわ',410:'キャンプグラウンド ブリーズ館山',411:'葛西臨海公園 ソラミドBBQ',413:'シーサイドグランピングヴィレッジ呼子',418:'KYOWAクラシックカー&ライフステーション',419:'エス・ジー・シー佐賀航空',420:'小川航空',422:'ラクスマリーナ',423:'ゑびや芝浦',426:'SUPREME 琵琶湖BBQ',429:'BBQ PARK THE B’NC 上大岡京急店',430:'屋上×BBQ×鍋 うめだ一丁目スカイビア',431:'ドッグランピング suiya',432:'井の頭テラス&BBQビアガーデン HONOO',433:'BBQ&CAMP うみともり',438:'グリーンプラザみやま コテージ村',442:'東京夢の島マリーナ',445:'FARM BBQ もりのもり',446:'舟宿 小松屋',447:'Ihana フォレストグランピング&ヴィラリゾート',450:'江ノ島湘南海岸BBQテラス',
452:'サウナ&グランピング ととのい',464:'ザランタン芦別',467:'鯨波 サンセット・ビーチ・パーキング',468:'旅するビアガーデン Hello',469:'原池公園BBQ matoi',471:'おはなキャンプ場',472:'京都岡崎 カフェ&BBQテラス Aburu',474:'エイトモーターサイクル',475:'ブルータープ 名栗BBQ&キャンプ',476:'金岡フィッシングパーク&BBQ',477:'BBQ SPOT KASUGAI',478:'センス・オブ・ワンダー 湯布院塚原高原',479:'プライベートヴィラグランピング山中湖',480:'築地魚河岸 浜焼きBBQテラス',481:'季美の森 The Forest Garden',482:'北海道留寿都グランピング スノーポッド',483:'Ankr Village 九十九里',484:'BBQペンション サイドワインダー',
487:'MAGONOTE VILLAGE',490:'BBQテラス×ビアガーデン ゴライコ',493:'下町探検クルーズ ガレオン',494:'BBQ MAGIC 桑名',495:'ベイクルーズ宮古島 モンブラン',497:'小樽グラスボート'}
CAMP=set('300 302 303 304 305 306 384 385 391 396 397 399 401 405 410 413 416 417 438 440 441 458 461 462 463 466 471 475 487 488'.split())
ADDR={390:'茨城県鹿嶋市',384:'群馬県片品村',391:'福島県二本松市'}
CATX={365:'屋形船',366:'バーベキュー場',
404:'バーベキュー場',448:'バーベキュー場',356:'バーベキュー場'}
BEER={430,432,448,468,490}
dup=lambda n:unicodedata.normalize('NFKC',n)
ns=[];seen=set()
for i,o in enumerate(F):
    if i in DROP: continue
    c=CATX.get(i,'キャンプ・グランピング' if str(i) in CAMP else o['cat']); n=re.sub(r'\s{2,}',' ',NAME.get(i,o['name'])).strip()
    if c==CAR: n=n
    a=ADDR.get(i,o['addr']); a=re.sub(r'^(.{2,3}[県府都])\1',r'\1',a)
    r=dict(grp=GRP.get(c,o['grp']),cat=c,name=n,addr=a,url=o['url'],lat=o['lat'],lon=o['lon'],key='ov'+md('t12'+n+o['url']+str(o['lat']),9))
    k=AKA.get(c,'')
    if c=='キャンプ・グランピング':
        k=('グランピング ' if re.search('グラ|glamp|Glamp|GLAMP|ザランタン|TOMORI|VILLA|WILD',n+(o['title'] or '')) else '')+'キャンプ'
        if str(i) in CAMP: r['also']=['バーベキュー場']; k+=' BBQ バーベキュー'
    if i in BEER: r['also']=['ビアガーデン']
    if o['name']!=n and re.search('[ぁ-んァ-ン一-龥A-Za-z]',o['name']): k=(k+' '+re.sub(r'\s+',' ',o['name'])).strip()
    if k: r['aka']=k
    assert r['key'] not in K,n; K.add(r['key']); ns.append(r)
# ---- 番地が公式の文でそのまま読めなかっただけの所（名前と電話は公式と同じ）と、「営業終了」が冬の休みだった所
for i in(0,1):
    for o in json.load(open(f'k2/deep{i}.json')):
        for w,c,n,also in (('八戸屋形船新井田丸','屋形船','八戸屋形船 新井田丸',0),('屋形船網さだ','屋形船','屋形船 網さだ',0),('ピーカンBBQ','バーベキュー場','ピーカンBBQ',0),('暮坂高原','キャンプ・グランピング','暮坂高原オートキャンプ場',1),('天川村オート','キャンプ・グランピング','天川村オートキャンプ あしの瀬',1),('BBQ Canvas','バーベキュー場','BBQ CANVAS 庄内緑地公園',0),('白樺リゾート','キャンプ・グランピング','白樺リゾート キャンピングヴィレッジ',1),('舞子高原','キャンプ・グランピング','舞子高原オートキャンプ場',1),('Rooftop Lounge','バーベキュー場','アークヒルズサウスタワー ルーフトップラウンジBBQ',0),('Oze-Hoshi','キャンプ・グランピング','OZE-HOSHISORA GLAMPING',0),('グランピングガーデン日高','キャンプ・グランピング','グランピングガーデン日高 鹿の郷',0),('板取キャンプ場','キャンプ・グランピング','板取キャンプ場',1),('Mokki','キャンプ・グランピング','mokki スターダストグランピング',0)):
            if o['name'].startswith(w) and n not in seen:
                seen.add(n); r=dict(grp=GRP[c],cat=c,name=n,addr=o['addr'],url=o['url'],lat=o['lat'],lon=o['lon'],key='ov'+md('t12'+n+o['url'],9),aka=AKA.get(c,'キャンプ'+(' グランピング' if not also else ' BBQ バーベキュー')))
                if also: r['also']=['バーベキュー場']
                assert r['key'] not in K; K.add(r['key']); ns.append(r)
print('冬の休みなどで生かした',len(seen))
# ---- 手で確かめた所（番地まで公式で確認）
E=[]
def H(cat,name,addr,url,aka=''): E.append(dict(cat=cat,name=name,addr=addr,url=url,aka=(AKA.get(cat,'')+' '+aka).strip()))
A='https://skyview.airos.jp/'
H(HELI,'AIROS Skyview 東京ヘリポート','東京都江東区新木場4-7-28',A,'エアロス スカイビュー 東京 夜景 プロポーズ')
H(HELI,'AIROS Skyview 船橋ヘリポート','千葉県船橋市金杉1丁目44',A,'エアロス スカイビュー 幕張 夜景')
H(HELI,'AIROS Skyview 御殿場','静岡県御殿場市深沢1312',A+'caravans/gotemba','エアロス 富士山')
H(HELI,'Space Aviation（旧 匠航空）京都','京都府京都市伏見区向島柳島1','https://aviation.co.jp/activity/','匠航空 スペースアビエーション 京都 遊覧')
H(HELI,'ニセコヘリポート','北海道虻田郡ニセコ町曽我870-6','https://nisekoheliport.jp/helicopter-services','羊蹄山')
H(HELI,'第一航空 八尾空港（遊覧飛行）','大阪府八尾市空港2-12','http://www.dai1air.com/','セスナ 大阪')
H(HELI,'富良野ネイチャークラブ（熱気球）','北海道富良野市北の峰町10-22','https://alpn.co.jp/balloon/','熱気球 気球 balloon')
S='遊覧船・水上バス'
H(S,'ジール 東京湾クルーズ','東京都港区海岸3-33-17','https://www.zeal.ne.jp/charter/','貸切クルーズ 東京湾 芝浦')
H(S,'浦富海岸遊覧船','鳥取県岩美郡岩美町大谷2182','https://www.yourun1000.com/','島めぐり')
H(S,'桜島フェリー（クルーズ・貸切船）','鹿児島県鹿児島市桜島横山町61-4','https://www.city.kagoshima.lg.jp/sakurajima-ferry/','錦江湾 よりみちクルーズ')
H(S,'マリンパル呼子（イカ丸・ジーラ）','佐賀県唐津市呼子町呼子4185-27','http://www.marinepal-yobuko.co.jp/','七ツ釜 海中展望船')
H(S,'イカの駅つくモール（イカす丸）','石川県鳳珠郡能登町字越坂18-18-1','https://ikanoeki.com/marine-leisure/','九十九湾 イカの駅')
H(S,'THE KOBE DINING CRUISE コンチェルト','兵庫県神戸市中央区東川崎町1-6-1','https://thekobecruise.com/concerto/','神戸港 レストランクルーズ')
H(S,'ザ・クルーズクラブ東京 レディクリスタル','東京都品川区東品川2-3-16','https://cctokyo.co.jp/','天王洲アイル 東京湾 レストランクルーズ')
H('屋形船','屋形船 晴海屋','東京都江東区東砂6-16-9','https://www.harumiya.co.jp/','お台場 隅田川')
H('屋形船','嵐山通船','京都府京都市西京区嵐山中尾下町61','https://arashiyama-yakatabune.com/','嵐山 鵜飼')
H('屋形船','ぎふ長良川の鵜飼 観覧船','岐阜県岐阜市湊町1-2','https://www.ukai-gifucity.jp/ukai/','鵜飼 長良川')
B='バーベキュー場'
H(B,'いじみのバーベキュー王国','新潟県新発田市五十公野4498-1','https://bbq-kingdom.com/')
H(B,'紫雲寺記念公園 バーベキュー','新潟県新発田市藤塚浜299','https://shiunjikinen-park.jp/bbq')
H(B,'BBQ PARK THE B’NC 荻窪タウンセブン店','東京都杉並区上荻1-9-1','http://seaside-creations.co.jp/shop-list/ogikubo/','ビーンク 屋上')
H('キャンプ・グランピング','ASKIA(アスキア)','香川県綾歌郡綾川町山田下字高鷲1154-3','https://www.askia.jp/','グランピング 日帰りBBQ'); E[-1]['also']=[B]
W='川遊び・カヌー'
H(W,'ODSS四国','徳島県三好市山城町西宇639-5','http://www.odss-shikoku.jp/','吉野川')
H(W,'ハッピーラフト','高知県長岡郡大豊町筏木221-1','http://www.happyraft.com','吉野川')
H(W,'グッドリバー','愛媛県北宇和郡松野町目黒2885-5','http://goodriver.jp/','キャニオニング 滑床渓谷')
#H(W,'四万十塾','高知県四万十市楠24','http://www.40010.net','四万十川')
H('ダイビング','海の学校 ダイビングリバティ','鹿児島県肝属郡南大隅町佐多伊座敷4047','https://www.divingliberty.com/','佐多岬')
# 高級車・スーパーカー・オープンカー
X='高級車 スーパーカー 外車 オープンカー '
H(CAR,'Fun2Drive 箱根','神奈川県足柄下郡箱根町仙石原1143','https://fun2drive.co.jp/',X+'スポーツカー 旧車 GT-R')
H(CAR,'Noleggio','東京都港区白金6-5-9','https://noleggio.jp/',X+'ノレッジオ フェラーリ')
for n,a in (('西宮','兵庫県西宮市久保町3-4'),('東京','東京都江戸川区中央1-18-20'),('横浜','神奈川県横浜市都筑区南山田町3976-1'),('名古屋','愛知県名古屋市中川区笈瀬町2-27'),('福岡','福岡県福岡市博多区東光寺町2-2-23')): H(CAR,'ネクスト・ワン '+n,a,'https://www.next-rent.net/access/',X)
H(CAR,'北海道高級レンタカー','北海道札幌市東区北8条東1丁目1-40','https://luxrentacar.jp/',X+'レクサス')
H(CAR,'ヒートスポーツレンタカー','沖縄県那覇市赤嶺1丁目11-14','https://www.heatsports.jp/',X)
H(CAR,'ユニバースレンタカー 那覇空港店','沖縄県豊見城市伊良波518-1','https://www.universe-rentacar.jp/',X)
H(CAR,'ユニバースレンタカー 宮古島空港店','沖縄県宮古島市平良字西里1276','https://www.universe-rentacar.jp/',X)
H(CAR,'セレブレンタカー','沖縄県那覇市山下町1-11','https://celeb-r.com/',X)
H(CAR,'オープンカーレンタルHABA','沖縄県豊見城市上田358-1','https://okinawa-haba.com/',X+'ハバ')
H(CAR,'ハイクラスレンタカー33','沖縄県豊見城市字瀬長174-5','https://highclass33.com/',X)
H(CAR,'SSレンタカー','大阪府堺市西区太平寺163','https://ss-rentacar.com/',X+'ロールスロイス')
for u,n,a in RT['o']:
    a=re.sub(r'(【|\(|（).*$','',a); a=re.sub(r'(パートナー|ケントマンション|ドーム|カーサ|丸恵).*$','',a); H(CAR,n.replace('おもしろレンタカー','おもしろレンタカー '),a,u,'スポーツカー オープンカー 高級車 外車')
# バイク
import judge as J
CP=C.defaultdict(C.Counter)
for s in J.S:
    CP[s['area']][s['pref']]+=1
    m=re.match(r'.+?郡(.+)',s['area'])
    if m: CP[m.group(1)][s['pref']]+=1
def pref(a):
    a=a.replace('竜ヶ崎市','龍ケ崎市')
    if a.startswith(('府中市','東村山市')): return '東京都'+a
    if re.match(r'(港|大田|台東|杉並|板橋|葛飾|世田谷|豊島)区',a): return '東京都'+a
    b=re.sub(r'^.{1,5}?郡(?=.+[町村])','',a)
    for t in (a,b):
        m=re.match(r'(.+?市.{1,4}?区|.+?[市町村])',t)
        for L in ([m.group(1)] if m else [])+[t[:k] for k in range(8,1,-1)]:
            if L in CP: return J.PR[int(CP[L].most_common(1)[0][0])-1]+a
    raise SystemExit('県が分からない '+a)
for u,n,a in RT['a']:
    h='H-D' in n; b=pref(a.split('(')[0].strip()); b=re.sub(r'\s.*$','',b); b=re.sub(r'-\s*J?$','',b)
    H(CAR,'レンタル819 '+re.sub(r'\(.*?\)','',n)+('（ハーレー）' if h else ''),b,u,'レンタルバイク バイクレンタル ツーリング motorcycle'+(' ハーレーダビッドソン' if h else ''))
for u,n,a in RT['y']:
    a=re.sub(r'\s*登録T\d+','',a).replace('北海道札幌市 ','北海道札幌市').replace('丁目-','-').replace('永島','永島')
    n=re.sub(r'^ヤマハ バイクレンタル\s*','',n); H(CAR,'ヤマハ バイクレンタル '+n,a,u,'レンタルバイク YAMAHA ツーリング motorcycle')
nh=[]
for e in E:
    e['key']='tk'+md('t12'+e['name']+e['addr'],8); assert e['key'] not in K,e; K.add(e['key'])
    if not e['aka']: e.pop('aka')
    nh.append(e)
assert len({e['name'] for e in nh})==len(nh),[n for n,c in C.Counter(e['name'] for e in nh).items() if c>1]
# 手の一覧と同じサイト・近い所は site 側をやめる（店の多いサイトは除く）
dom=lambda u:re.sub(r'^https?://(www\.)?','',u).split('/')[0]
HD={dom(e['url']) for e in nh}-{'bike-rental.yamaha-motor.co.jp','rental819.com','seaside-creations.co.jp','yourun1000.com'}
ov=[r['name'] for r in ns if dom(r['url']) in HD]; ns=[r for r in ns if dom(r['url']) not in HD]; print('手と重なり',ov)
def dump(p,old,new):   # 前からある所は1文字も変えず、末尾に1行ずつ足す
    t=raw(p); assert t.rstrip().endswith('}\n]')
    b=t.rstrip()[:-2]+',\n'+',\n'.join(json.dumps(r,ensure_ascii=False) for r in new)+'\n]'+t[len(t.rstrip()):]
    assert json.loads(b)==old+new; open(R+p,'w').write(b)
dump('tools/hand_spots.json',hs,nh); dump('tools/site_spots.json',ss,ns)
print('手',len(nh),'店データ',len(ns),C.Counter(r['cat'] for r in nh+ns).most_common())
print([e['addr'] for e in nh if '819' in e['name']][:103])
