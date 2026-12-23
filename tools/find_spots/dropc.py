import re
D={"バー":r"maid|girls|女優|しゃべり|syabere|サブカル|オタク|男キモノ|月夜の夢兎|Wine Planet|^Winelist|ワインショップ|エスポア|^旭屋|おそうざい|^HOME BAR$|^Crown$|^ANA Bar|Padma|^Ikuta$|セルフ|Self Bar|FLOWS GRILL|Restaurant Alpha|K-POP|Trailer|家庭料理",
"スイーツ":r"養蜂場|^洋菓子店$|^チーズ洋菓子店$|^デザートショップ$|バレンタイン|^新橋$|^菓子職人$|デリバリー|ピッツェリア|加工所$|おんねゆ|^machiya$|^gouter$|工場$|冷菓$|二子玉川|フルーツ&",
"カフェ・喫茶店":r"勉強|コワーキング|マッサージ|Pineapple Games|ペットサロン|太田スタジオ|おふろ|創業支援|起業家|Biz Cafe|おしごと|協同組合|珈琲と髪|学びのカフェ|SHOWROOM|^Cafe$|^city$|wawawade|ネット喫茶|コミック|カフェ・カンパニー|預言|レッスン|AIPCafe|CBD|アミューズメント|お宿|guesthouse|\+ stay|cafe&stay|トレカ|ダートコーヒー|Kids School|弁当|占い|そば処|タニタ|abflabo|あそびば|将棋|プロジェクト|情報発信|^珈琲豆直売所$|^焙煎研究所$|^つくる$|^カフェ$|^ベーシック$|染め工房|Cottage|カルフール|SUP Stand|オーガニック・プーアール|図書館|^カフェローカル$"}
D={k:re.compile(v,re.I) for k,v in D.items()}
def dropc(o): return bool(D[o['cat']].search(o['name']))
