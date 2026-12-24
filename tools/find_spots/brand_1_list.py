# 名前|住所|URL|種類(c=カフェ s=スイーツ b=ボドゲ)|場所の合言葉（同じ建物の位置をまとめて引く）
RP='東京都港区六本木6-10-1'; AZ='東京都港区麻布台1-3-1'; AK='東京都港区赤坂1-12-32'
R='https://www.roppongihills.com/gourmet_shops/%s.html'; T='https://www.toranomonhills.com/gourmet_shops/%s.html'; A='https://www.arkhills.com/gourmet_shops/%s.html'; Z='AZ%s'
TM='東京都港区虎ノ門1-23-1'; TS='東京都港区虎ノ門2-6-1'; TB='東京都港区虎ノ門1-17-1'; TG='東京都港区虎ノ門1-22-1'; TR='東京都港区愛宕1-1-1'
MT='東京都港区赤坂9-7-1'; M='https://www.tokyo-midtown.com/jp/restaurants/%s/'; HB='東京都千代田区有楽町1-1-2'; H='https://www.hibiya.tokyo-midtown.com/jp/restaurants/%s/'
HK='大阪府大阪市北区角田町8-7'; K='https://www.hankyu-dept.co.jp/honten/restaurant/detail/%s_2073.html'
DT='東京都千代田区丸の内1-9-1'; D='https://www.daimaru.co.jp/tokyo/restaurant/%s.html'; DS='大阪府大阪市中央区心斎橋筋1-7-1'; S='https://www.daimaru.co.jp/shinsaibashi/restaurant/%s.html'
JR='愛知県名古屋市中村区名駅1-1-4'; J='https://www.jr-takashimaya.co.jp/restaurant/detail/%s.html'; JG='愛知県名古屋市中村区名駅1-1-3'; G='https://www.jr-tgm.com/shops/detail/%s'
MN='東京都中央区日本橋室町1-4-1'; MNU='https://www.mistore.jp/store/nihombashi/restaurant_search.html'; IS='東京都新宿区新宿3-14-1'; ISU='https://www.mistore.jp/store/shinjuku/restaurant_search.html'
TN='東京都中央区日本橋2-4-1'; TNU='https://www.takashimaya.co.jp/nihombashi/specialtystores/restaurant/'; MZ='東京都中央区銀座3-6-1'; MZU='https://www.matsuyaginza.com/jp/ginza/restaurant'
F='https://www.fujiya-peko.co.jp/restaurant/shop-list/'; Q='https://www.toraya-group.co.jp/shops/shop-%s'
L=[]
def a(ad,pat,cat,*xs):
    for x in xs:
        n,i=(x if isinstance(x,tuple) else (x,None)); L.append((n,ad,pat%i if i else pat,cat))
a(RP,R,'c',('アンティコ カフェ アル アビス','0103'),('EX GARDEN CAFE','0322'),('THE SUN & THE MOON','0182'),('ハーブス','0160'),('ヒルズ カフェ','0167'),('NINE9+','0461'),('PUBLISH CAFE & DINING','0564'),('茶の庭','0550'),('ブリコラージュ ブレッド アンド カンパニー','0287'))
a(RP,R,'s',('ラ ブティック ドゥ ジョエル・ロブション','0187'),('ラ・メゾン・デュ・ショコラ','0189'),('菓子の記録帖','0350'),('和菓子 結／両口屋是清','0352'),('マムアンドポップス ジェラート','0422'),('メレ・ド・ショコラ','0482'),('福砂屋','0537'),('ニュウスタイル銀座千疋屋','0346'),('パティスリー パブロフ','0347'))
a(AZ,Z,'c',('ルノートル','7029'),('スローページ','5803'),('ペリカンカフェ','0021'),('ハーブス','0005'),('日本橋 千疋屋総本店','0004'),('Hills House Sky Room Cafe & Bar','2007'),('麻布台ヒルズギャラリーカフェ','2004'),('麻布台ヒルズカフェ','2002'),('パティスリー＆カフェ デリーモ','0105'),('ニコライ バーグマン ノム','0084'),('％ アラビカ','0078'),('ミニマル ザ スペシャルティ','0057'),('オガワコーヒーラボラトリー 麻布台','1027'),('カフェアンドバー ビー','3586'))
a(AZ,Z,'s',('Dining33 Pâtisserie à la maison','9671'),('鈴懸','0044'),('ショウダイビオナチュール','0016'),('パティスリーGIN NO MORI','0012'),('ヒサヤ キョウト','0106'),('クリオロ','0061'),('マッテ','1022'))
a(TS,T,'c',('Le Pristine Café Tokyo','3539'),('TOKYO NODE CAFE','3544'),('虎ノ門ヒルズカフェ','3548'),('RITUEL 虎ノ門','3593'),('Espresso D Works 虎ノ門','3596'),('CAFE & BAR CROISEE','3588')); a(TS,T,'s',('DOLCE TACUBO CAFFE','3607'))
a(TM,T,'c',('THE 3RD CAFE by Standard Coffee','0003'),('OVAL CAFE','0002')); a(TG,T,'s',('BENOIT NIHANT','6838')); a(TR,T,'s',('La maison JOUVAUD','0091'))
a(TB,T,'c',('LE CAFÉ LA BOUTIQUE de Joël Robuchon','0031'),('Allpress Coffee Roasters Toranomon','0029'),('ARCH CAFE & BAR','0040')); a(TB,T,'s',('LA MAISON DU CHOCOLAT','0046'),('beillevaire 虎ノ門','0045'),('パティスリー パブロフ','0042'),('京菓匠 鶴屋吉信','0041'))
a(AK,A,'c',('アークヒルズカフェ','0030')); a(AK,A,'s',('Pâtisserie I griega','0107'))
a(MT,M,'c',('ANTICO CAFFÈ AL AVIS','SOP0000323'),('ukafe','SOP0000120'),('KINEEL','SOP00210007'),('IDÉE CAFÉ PARC','SOP00230004'),('HARBS','SOP0018004'),('FUKAGAWA-SEIJI 1894 ROYAL KILN & TEA','SOP00230005'),('サン・フルーツ','SOP0000030')); a(MT,M,'s',('JEAN-PAUL HÉVIN','SOP0000060'),('pâtisserie Sadaharu AOKI paris','SOP0000048'),('ラ・ブティック','SOP0018006'))
a(HB,H,'c',('TEA ROOM KIKI 紅茶＆スコーン専門店','80301'),('林屋新兵衛','21300'),('Pâtisserie & Café DEL’IMMO','85500'),('LEXUS MEETS...','10110'),('Royal Garden Cafe','60200'),('Buvette','10800')); a(HB,H,'s',('鈴懸','80400'),('Beurre Vérité','80501'),('リンツ ショコラ ブティック','85401'),('MAISON CRÊPE','80610'))
a(HK,K,'c',('カフェ ロカンダ','1200779'),('アフタヌーンティー・ティールーム','1201014'),('マルニ フラワー カフェ','1201015'),('ビチェリン','1201049'),('ブルガリ オオサカ カフェ','1201051'),('アラン・デュカス・サロン・デ・マニュファクチュール・パリ','1201053'),('マイセン カフェ','1201162'),('かんみこより','1201197'),('ア・ル・ロイック','1201043'),('丸福珈琲店','1201198'),('スペシャルティコーヒー ウニール','1198728'),('たねや茶屋','1201200'))
a(DT,D,'c',('茶寮 都路里','10f_cafe_tsujiri'),('イノダコーヒ','8f_cafe_inodacoffee'),('カフェ 英國屋','7f_cafe_eikokuya'),('ブルディガラ カフェ','5f_cafe_burudigara'),('デリーモ東京カフェ','de-limmo-tokyo-cafe'),('京橋千疋屋 フルーツパーラー','3f_cafe_sembikiya'))
a(DS,S,'c',('お茶屋バー 近江榮','oumie'),('祇園辻利／茶寮都路里','tsujiri'),('Délices tarte&café','delices'),('SALON de thé VORIES','vories'),('MARIEBELLE the LOUNGE','mariebelle'),('Coffee Taster HAMAYA','hamaya'),('PAUL','paul'))
a(JR,J,'c',('赤福','akafuku'),('タカノフルーツパーラー','takano'),('カフェ メノレ','menore'),('京甘味 文の助茶屋','bunnosuke'),('ハンバーガー＆カフェ ルイス','louis'),('カフェ・ド・サリュー','salut'),('カフェ ド シエル','ciel')); a(JG,G,'c',('BLUE LEAF CAFE','314'),('ハーブス','322'),('デリス タルト＆カフェ','304'))
a(MN,MNU,'c','イクアリー','カフェ＆レストラン ランドマーク','ジャン=ポール・エヴァン バー ア ショコラ','フォートナム・アンド・メイソン','ベルヴィル ブリュルリー トウキョウ','四季茶寮 えど','喫茶 宮越屋珈琲','日本橋珈琲館','カフェ ウィーン')
a(IS,ISU,'c','カフェ リジーグ','ジャン＝ポール・エヴァン バー ア ショコラ','ビストロカフェ レディース アンド ジェントルメン','親子カフェ ラッテ チャノママ'); a(IS,Q%'20','c','虎屋菓寮 TORAYA CAFE'); a(IS,ISU,'s','プレミアム マリオジェラテリア')
a(TN,TNU,'c','梅園','カフェ ヴァヴァ','カフェ オデュール','日本橋 千疋屋フルーツパーラー','ピコティ ピコタ','ポケモンカフェ TOKYO','薔薇窓','フィール グリーン カフェ','メゾン ド エル','ル・カフェ・ドゥ・ジョエル・ロブション'); a(TN,TNU,'s','ヴェンキ','茶の環')
a(MZ,MZU,'c','MGカフェ','万田発酵「発酵カフェ」','カフェ キャンティ','茶の葉')
a('東京都中央区銀座7-8-17',Q%'6','c','TORAYA GINZA'); a('東京都千代田区内幸町1-1-1',Q%'12','c','虎屋菓寮 帝国ホテル店')
for x in '''数寄屋橋店|東京都中央区銀座4-2-12
池袋東武店|東京都豊島区西池袋1-1-25
渋谷店|東京都渋谷区宇田川町26-2
アルカキット錦糸町店|東京都墨田区錦糸2-2-1
福生田園店|東京都福生市北田園1-7-7
西永福店|東京都杉並区永福4-19-15
世田谷砧店|東京都世田谷区鎌田4-1-11
浦和田島店|埼玉県さいたま市桜区田島4-41-18
大宮北袋店|埼玉県さいたま市大宮区北袋町1-216-1
川口青木店|埼玉県川口市中青木5-4-16
川口領家店|埼玉県川口市領家3-5-17
狭山根岸店|埼玉県狭山市根岸1-7-11
船橋東武店|千葉県船橋市本町7-1-1
成田国際空港店|千葉県成田市三里塚御料牧場1-1
千葉作草部店|千葉県千葉市稲毛区作草部1-17-15
イオンモール幕張新都心店|千葉県千葉市美浜区豊砂1-5
横浜センター店|神奈川県横浜市中区伊勢佐木町1-6-6
秦野河原町店|神奈川県秦野市河原町1155
善行店|神奈川県藤沢市立石1-3-1
津久井浜店|神奈川県横須賀市津久井1-3-1
瀬谷店|神奈川県横浜市瀬谷区下瀬谷2-20-1
川崎京町店|神奈川県川崎市川崎区京町2-9-2
戸塚モディ店|神奈川県横浜市戸塚区戸塚町10
ららぽーと湘南平塚店|神奈川県平塚市天沼10-1
古河東本町店|茨城県古河市東本町4-1-18
前橋中央大橋店|群馬県前橋市石倉町5-11-11'''.split('\n'): n,ad=x.split('|'); L.append(('不二家レストラン '+n,ad,F,'c'))
for x in '''遊べるカフェTriple|青森県弘前市百石町32-9|https://cafe-triple.com/
Meeats BoardGame&Kitchen|岩手県盛岡市大通2-2-15|https://meeats-bgk.com/
ボードゲームカフェ&バー PANI|秋田県秋田市大町3-2-27|https://boardgamepani.com/
喫茶andBG POTJAM|福島県郡山市麓山1-4-7|https://page.line.me/061tnwci
ボードゲームカフェ キャット|栃木県宇都宮市雀宮1-22-17|https://cafecat.firebaseapp.com/
JELLY JELLY STATION 小山ロブレ店|栃木県小山市中央町3-7-1|https://station.jellyjellycafe.com/oyama
ジョコタスカフェ 新前橋店|群馬県前橋市新前橋町18-11|https://giocotasucaffe.crayonsite.com/
ボードゲームカフェ バンキッシュ 船橋店|千葉県船橋市本町4-41-29|https://bg-vqs.com/funabashi
ボードゲームカフェ バンキッシュ 千葉店|千葉県千葉市中央区富士見1-9-1|https://bg-vqs.com/chiba
ミステリープラス|千葉県船橋市本町4-5-21|https://bg-vqs.com/mysteryplus
JELLY JELLY STATION 柏駅前店|千葉県柏市柏1-2-31|https://station.jellyjellycafe.com/kashiwa
エンゲームズ ボードゲームスタジオ|富山県射水市流通センター水戸田2-3-1|https://engames.jp/
Koma Board Game Café|石川県金沢市桜町22-28|https://komagamecafe.com/
ヘクス・イン・ゲームズ|福井県敦賀市本町2-12-3|https://hexingames007.wixsite.com/toppage
ボードゲームスペース あめかえる|山梨県甲府市貢川本町13-1|https://amekaerugames.jp/
大垣のボードゲームカフェ 黒やぎさん|岐阜県大垣市荒川町470-2|https://ogakiboardgamekuroyagi.jimdofree.com/
TABLE TOP GAMES SCREEN|愛知県春日井市若草通3-53|http://screengames.net/
ボードゲームカフェ Spla|奈良県奈良市西大寺北町1-6-10|https://splabodoge.com/bodogecafespla/
ボドゲのム|鳥取県鳥取市栄町654|https://bodogenome.com/
ボードゲームハウス・さんちゃご|島根県浜田市朝日町70-10|https://kankou-hamada.or.jp/guidepost/6555
ホワイエ ピッコリーノ|島根県松江市大草町1050-9|https://foyerpikkorino.com/
ボードゲームプレイスペース るすと|島根県出雲市斐川町荘原3843|https://bgps-lust.com/
ボードゲームカフェ サボタージュ|岡山県岡山市北区表町1-3-12|https://bgcsabotage.wixsite.com/my-site
ぬるまゆ堂|岡山県倉敷市中央1-10-16|https://nurumayudou.com/
ボードゲームカフェJOGO|大分県大分市寿町8-11|https://jogo-oita.com/
ボードゲームカフェ ドリトッツ|鹿児島県鹿児島市鴨池1-11-9|https://bgc-dritotz.jimdofree.com/'''.split('\n'): n,ad,u=x.split('|'); L.append((n,ad,u,'b'))
