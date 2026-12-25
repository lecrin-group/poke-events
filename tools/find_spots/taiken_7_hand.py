E=[]
def a(cat,name,addr,url,aka='',also=None): E.append(dict(cat=cat,name=name,addr=addr,url=url,aka=aka,**({'also':also} if also else {})))
J='人力車 観光人力車 じんりきしゃ rickshaw'
eb='https://www.ebisuya.com/branch/'
for n,ad,s in (('嵐山總本店','京都府京都市右京区嵯峨天龍寺芒ノ馬場町3-24','arashiyama'),('東山店','京都府京都市東山区遊行前町558-9','higashiyama'),('浅草店','東京都台東区浅草1-34-2','asakusa'),('小樽店','北海道小樽市色内2-8-7','otaru'),('函館店','北海道函館市豊川町7-24','hakodate'),('奈良店','奈良県奈良市高畑町714','nara'),('倉敷店','岡山県倉敷市本町8-21','kurashiki'),('湯布院店','大分県由布市湯布院町川上3731-1','yufuin')): a('人力車','人力車のえびす屋 '+n,ad,eb+s+'/',J)
a('人力車','人力車 俥天力','大阪府大阪市浪速区恵美須東3-5-12',eb+'shatenriki/',J)
a('人力車','飛騨高山の観光人力車 ごくらく舎','岐阜県高山市若達町1-31','https://www.gokurakuya-jinriki.com/',J)
a('人力車','道後人力車 元祖くるま屋さん','愛媛県松山市道後湯之町6-8','https://dougokurumaya.jp/',J)
a('人力車','東京力車（浅草）','東京都台東区雷門1-8-1','https://tokyo-rickshaw.tokyo/',J)
a('人力車','郡上八幡観光人力車 進風舎','岐阜県郡上市八幡町殿町69','https://sinpu-sha.com/gujo/',J)
a('人力車','名古屋人力車 進風舎','愛知県名古屋市中区三の丸1-2-3','https://sinpu-sha.com/nagoya/',J)
a('人力車','川越の観光人力車 いつき屋','埼玉県川越市幸町10-1','https://www.jinrikisha-itsukiya.com/',J)
W='わんこそば わんこ蕎麦 わんこそば体験'; F='寿司・料理体験'
a(F,'わんこそば 東家 本店','岩手県盛岡市中ノ橋通1-8-3','https://wankosoba.jp/',W)
a(F,'わんこそば 東家 駅前店','岩手県盛岡市盛岡駅前通8-11','https://wankosoba.jp/',W)
a(F,'直利庵','岩手県盛岡市中ノ橋通1-12-13','http://www.chokurian.com',W)
a(F,'わんこそば 初駒 本店','岩手県盛岡市八幡町10-21','http://hatsukoma-group.com/',W)
a(F,'わんこそば 初駒 盛岡インター店','岩手県滝沢市大釜上竹鼻75-5','http://hatsukoma-group.com/',W)
a(F,'わんこそば 嘉司屋','岩手県花巻市東町2-19','https://www.wankosoba-kajiya.jp',W)
a(F,'わんこそば やぶ屋 花巻総本店','岩手県花巻市吹張町7-17','https://yabuya.jp/',W)
a(F,'わんこそば やぶ屋 フェザン店','岩手県盛岡市盛岡駅前通1-44','https://yabuya.jp/free/fesan',W)
B='物を壊す ストレス発散 斧投げ 破壊体験 レイジルーム rage room 皿割り'; X='物を壊す・斧投げ'
a(X,'REEAST ROOM 池袋店','東京都豊島区東池袋1-44-17','https://reeastroom.com/store/ikebukuro/',B+' リーストルーム')
a(X,'REEAST ROOM 西新宿店','東京都新宿区西新宿1-15-9','https://reeastroom.com/store/nishishinjuku/',B+' リーストルーム')
C='斧投げ アックススロー ストレス発散 axe throwing'
for n,ad,s in (('浅草店','東京都台東区駒形1-2-13','asakusa'),('神田店','東京都千代田区鍛冶町2-1-13','tokyo-kanda'),('名古屋・錦店','愛知県名古屋市中区錦2-12-8','nagoya-nishiki'),('大阪・心斎橋店','大阪府大阪市中央区心斎橋筋1-3-13','osaka_shinsaibashi')): a(X,'THE AXE THROWING BAR '+n,ad,'https://theaxethrowingbar.com/store/'+s+'/',C)
a(X,'大阪ストレス発散施設 U2','大阪府大阪市中央区難波千日前1-22','https://unusual-underground.com/',B+' ちゃぶ台返し')
a(X,'ぱりんぱりんハウス','愛知県名古屋市北区平安2-2-8','https://parinparinhouse.com/',B)
S='相撲ショー 相撲体験 力士 sumo show'; M='相撲を見ながら食べる'
tj='https://travelingjapan.com/ja/experiences/'
a(M,'THE SUMO HALL 日楽座 OSAKA','大阪府大阪市浪速区難波中2-10-70','https://hirakuza.net/osaka/access/',S)
a(M,'京都相撲部屋 Kyoto Sumo Club','京都府京都市中京区東側町525-1','https://kyoto-sumo.com/ja/',S+' ちゃんこ')
a(M,'THE SUMO SHOW（横綱とんかつ どすこい田中）','東京都墨田区立川3-1-11','http://sumoexperience.com/',S)
a(M,'Sumo Studio Osaka','大阪府大阪市西成区旭1-5-1','https://sumowrestlingshow.jp/',S)
a(M,'大阪相撲部屋 Osaka Sumo Club','大阪府大阪市中央区安土町2-5-5',tj+'1321150/',S)
a(M,'Shinjuku Kabukicho Sumo Club','東京都新宿区大久保1-8-4',tj+'1319025/',S)
a(M,'新宿相撲部屋 Shinjuku Sumo Club','東京都新宿区大久保2-5-22',tj+'1241650/',S)
a(M,'渋谷相撲部屋 Shibuya Sumo Club','東京都渋谷区千駄ヶ谷5-20-11',tj+'1241750/',S)
a(M,'Asakusa Sumo Theater','東京都台東区花川戸1-2-6',tj+'1352781/',S+' 浅草')
O='お笑い お笑いライブ 漫才 コント'; L='お笑い劇場'
a(L,'心斎橋角座（松竹芸能）','大阪府大阪市中央区東心斎橋1-19-11','https://www.shochikugeino.co.jp/kadoza/shinsaibashi/',O)
a(L,'新宿永谷ホール（新宿Fu-）','東京都新宿区歌舞伎町2-45-5','http://www.ntgp.co.jp/engei/sinjuku/index.html',O,['劇場・ホール'])
a(L,'中野 Studio twl','東京都中野区新井3-16-7','https://www.studiotwl.com/',O)
a(L,'楽屋A','大阪府大阪市西区新町1-6-23','http://gakuya-a.com',O)
a('寄席・演芸場','天満天神繁昌亭','大阪府大阪市北区天神橋2-1-34','http://www.hanjotei.jp','上方落語 落語 お笑い',['お笑い劇場'])
Z='寿司体験 寿司作り 寿司握り体験 すし体験 sushi making'
a(F,'東京すし学校（寿司握り体験）','東京都豊島区東池袋2-60-21','https://sushi-school.tokyo/course/taiken.html',Z)
a(F,'SushiMaking ATO','大阪府大阪市浪速区恵美須西3-15-8','https://sushimaking-ato.com/',Z)
k='https://sushimaking.jp/shop/'
a(F,'Kakida 寿司作り体験 新宿','東京都渋谷区代々木2-2-1',k+'shinjuku/',Z)
a(F,'Kakida 寿司作り体験 汐留','東京都港区東新橋1-8-2',k+'shiodome/',Z)
a(F,'Kakida 寿司作り体験 京都四条河原町','京都府京都市中京区備前島町310-2',k+'kyoto-shijo-kawaramachi/',Z)
a(F,'Kakida 寿司作り体験 京都烏丸御池','京都府京都市中京区木之下町299',k+'kyoto-karasuma-oike/',Z)
a(F,'Tokyo Sushi-Making Tour','東京都足立区千住旭町12-2','https://www.tokyo-sushi-making-tour.com/',Z)
a(F,'河口湖の体験教室 富士家','山梨県南都留郡富士河口湖町船津3376-3','https://houtoutaiken.lp-web.net/','ほうとう作り そば打ち体験 うどん作り')
T='体験工房'; H='箸作り 箸づくり体験 マイ箸 chopsticks making'
a(T,'ZEN Chopsticks 新宿スタジオ','東京都新宿区西新宿7-4-5',tj+'1229530/',H)
a(T,'ZEN Chopsticks 浅草スタジオ','東京都台東区浅草1-27',tj+'1229578/',H)
a(T,'ZEN Chopsticks 祇園スタジオ','京都府京都市東山区玉水町71-13',tj+'1229839/',H)
a(T,'ZEN Chopsticks 渋谷スタジオ','東京都渋谷区道玄坂1-18-5',tj+'1353927/',H)
a(T,'ZEN Chopsticks 銀座スタジオ','東京都中央区銀座2-3-5',tj+'1354633/',H)
a(T,'ENNE RING 浅草','東京都台東区浅草1-27-2',tj+'1231330/','コインリング 指輪作り')
a(T,'ENNE RING 京都','京都府京都市下京区水銀屋町628-1',tj+'1231571/','コインリング 指輪作り')
K='鍛冶体験 刃物作り 包丁作り 小刀作り 刀作り'
a(T,'三条鍛冶道場','新潟県三条市元町11-53','https://kajidojo.com/',K)
a(T,'KRaft 燕三条クラフトツアー（包丁製作体験）','新潟県三条市西四日町1-16-22','https://kraft-ts.jp/knife/',K)
a(T,'刃物屋三秀 関刃物ミュージアム','岐阜県関市小瀬950-1','https://hamonoyasan.com/','鍛冶体験 刀鍛冶 刃物 日本刀')
import json,os
_d=os.path.dirname(os.path.abspath(__file__))
EXIST={'東栄町交流促進センター 千代姫荘','奥久慈茶の里公園','里美ふれあい館','そば道場 清貧庵','筑波ふれあいの里','道の駅みわ ふるさと館北斗星','小町の館'}
RN={'南郷温泉 しゃくなげの湯 曲屋':'そば打ち体験 曲屋（しゃくなげの湯）','白糸の滝 ふれあいの里':'そば打ち体験 ふれあいの里（糸島）','たくみの里 百姓体験屋敷 畊雲臺':'百姓体験屋敷 畊雲臺（たくみの里）','北東製粉株式会社':'北東製粉 そば打ち体験教室','三田 永沢寺 そば道場 花しょうぶ園':'永沢寺そば道場','そば切り発祥の地 本山そばの里':'本山そばの里','SOBAGIRI楽常～RAKUJYO～':'SOBAGIRI楽常'}
for o in json.load(open(_d+'/sobaA.json'))+json.load(open(_d+'/sobaB.json')):
    if o['name'] not in EXIST: a(F,RN.get(o['name'],o['name']),o['addr'].replace('−','-').replace('大字',''),o['url'],'そば打ち体験 手打ちそば体験 蕎麦打ち')
