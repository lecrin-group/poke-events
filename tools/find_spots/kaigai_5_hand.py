E=[]
def a(cat,name,addr,url,aka='',also=None): E.append(dict(cat=cat,name=name,addr=addr,url=url,aka=aka,**({'also':also} if also else {})))
J='和太鼓・坐禅・日本文化体験'; F='寿司・料理体験'; T='体験工房'; S='忍者・侍体験'
w='和太鼓体験 太鼓体験 太鼓教室 taiko'
hb='https://www.hibikus.com/'
a(J,'和太鼓教室 HIBIKUS 浅草','東京都台東区浅草6-1-15',hb,w)
a(J,'和太鼓教室 HIBIKUS 横浜','神奈川県横浜市中区山吹町1-7',hb+'#yokohama',w)
a(J,'和太鼓教室 HIBIKUS 福岡天神','福岡県福岡市中央区天神3-11-24',hb+'#fukuoka',w)
a(J,'TAIKO-LAB 青山','東京都渋谷区神宮前3-1-30','https://taiko-reserve.com/en/company-en/',w)
a(J,'太鼓センター 京都スタジオ','京都府京都市下京区高辻大宮町113-4','https://taiko-reserve.com/',w)
z='坐禅体験 座禅 写経 禅 zazen'
a(J,'両足院（坐禅体験）','京都府京都市東山区小松町591','https://ryosokuin.com/',z,['お寺'])
a(J,'東光禅寺（坐禅・写経体験）','神奈川県横浜市金沢区釜利谷南2-40-8','https://www.tokozenji.or.jp/',z,['お寺'])
a(J,'耕雲寺（坐禅）','東京都世田谷区砧7-12-22','https://www.kouunji.or.jp/',z,['お寺'])
a(J,'MAIKOYA 京都（着物・茶道体験）','京都府京都市下京区糸屋町220','https://mai-ko.com/','茶道体験 着物 舞妓 tea ceremony maikoya',['茶道・書道・和菓子体験'])
a(J,'MAIKOYA 浅草（着物・茶道体験）','東京都台東区浅草1-12-2','https://mai-ko.com/access/','茶道体験 着物 tea ceremony maikoya',['茶道・書道・和菓子体験'])
a(S,'サムライ剣舞シアター','京都府京都市東山区三町目35-7','https://samurai-kembu.jp/','侍体験 剣舞体験 samurai kembu')
a(S,'HISUI TOKYO（抜刀・茶道・書道）','東京都中央区銀座4-3-13','https://hisui-tokyo.com/','侍体験 抜刀体験 居合 茶道体験 書道体験 samurai',['茶道・書道・和菓子体験'])
a(S,'NINJA DOJO and STORE','京都府京都市下京区白楽天町528','https://www.ninjadojoandstore.com/','忍者体験 手裏剣 ninja')
f='食品サンプル作り体験 食品サンプル food sample'
a(T,'元祖食品サンプル屋 合羽橋店','東京都台東区西浅草3-7-6','https://www.ganso-sample.com/experience/',f)
a(T,'デザインポケット 大阪本店（食品サンプル）','大阪府大阪市中央区難波千日前10-11','https://www.designpocket.net/access',f)
a(T,'さんぷる工房（食品サンプル創作館）','岐阜県郡上市八幡町橋本町956','https://www.samplekobo.com/',f)
a(T,'サンプルビレッジ・いわさき','岐阜県郡上市八幡町城南町250','https://www.iwasakimokei.com/',f)
a(T,'森野サンプル 本店','大阪府大阪市平野区加美北6-1-19','http://morino-sample.jp/',f)
g='金継ぎ体験 金継ぎ教室 kintsugi'
a(T,'つぐつぐ 恵比寿（金継ぎ）','東京都渋谷区恵比寿2-21-2','https://kintsugi-girl.com/',g)
a(T,'つぐつぐ 浅草（金継ぎ）','東京都台東区雷門1-1-2','https://eng.kintsugi-girl.com/',g)
a(T,'春花園BONSAI美術館','東京都江戸川区新堀1-29-16','https://kunio-kobayashi.com/','盆栽体験 盆栽 bonsai')
a(T,'舞扇堂 祇園店（扇子の絵付け体験）','京都府京都市東山区祇園町南側579','https://www.maisendo.co.jp/','扇子作り体験 扇子 絵付け体験')
a(T,'小津和紙（手漉き和紙体験）','東京都中央区日本橋本町3-6-2','https://ozuwashi.net/','和紙作り体験 紙すき washi')
a(T,'安達くみひも館','京都府京都市上京区中出水町390','https://www.adachikumihimokan.com/','組紐体験 くみひも kumihimo')
k='刀作り 刀鍛冶体験 小刀作り 日本刀 鍛冶体験 katana sword making'
a(T,'淺野鍛冶屋（刀鍛冶体験）','岐阜県羽島市江吉良町454-1','https://asanokajiya.com/',k+' 包丁作り')
a(T,'将大鍛刀場（刀づくり体験）','京都府亀岡市本梅町西加舎石敷32-1','https://morinokyoto.jp/masahiro/',k)
c='料理体験 料理教室 cooking class'
a(F,'Tsukiji Cooking（築地クッキング）','東京都中央区築地4-13-8','https://tsukiji-cooking.com/',c+' 寿司作り')
a(F,'Haru Cooking Class Kyoto','京都府京都市左京区下鴨宮崎町166-32','https://www.kyoto-cooking-class.com/',c)
a(F,'EAT OSAKA（料理教室）','大阪府大阪市東成区東中本1-2-10','https://www.eatosaka.com/kitchen',c+' たこ焼き お好み焼き ラーメン作り')
a(F,'Sakura Cook 大阪','大阪府大阪市中央区西心斎橋1-5-12','https://www.sakuracook.jp/',c)
a(F,'Simply Oishii 和菓子教室','東京都目黒区目黒1-3-16','https://www.simplyoishii.com/','和菓子作り体験 wagashi',['茶道・書道・和菓子体験'])
a(F,'サンフーズ お好み焼体験教室','広島県広島市南区出島1-26-1','http://www.sunfoods.net/taiken/','お好み焼き作り体験 広島お好み焼き okonomiyaki')
a(F,'道頓堀たこ八 総本店（たこ焼き体験）','大阪府大阪市中央区道頓堀1-5-10','https://www.takohachi.jp/','たこ焼き作り体験 takoyaki')
a(F,'たこ昌 道頓堀（たこ焼体験）','大阪府大阪市中央区道頓堀1-4-15','http://www.takomasa.co.jp/2/takoyaki-taiken.html','たこ焼き作り体験 takoyaki')
