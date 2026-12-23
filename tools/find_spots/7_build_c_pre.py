import json,re,hashlib,collections,unicodedata,os
import drops
W2={"カフェ・喫茶店":r"カフェ|かふぇ|cafe|café|珈琲|コーヒー|coffee|喫茶|roaster|焙煎","スイーツ":r"ケーキ|菓子|スイーツ|パティス|patisserie|ジェラ|gelat|アイス|チョコ|choco|ドーナツ|かき氷|パンケーキ|餅|だんご|団子|せんべい|sweets|プリン|cake",
"美術館・ギャラリー":r"ギャラリー|gallery|美術|芸術館|アートスペース|アートルーム","キャンプ・グランピング":r"キャンプ|グランピング|camp|glamping|アウトドア"}
NG2=re.compile(r"家族葬|葬|傾聴|出張カフェ|買取|売却|ホテル|hotel|不動産|眼科|英会話|書道教室|スタジオde|株式会社|開発$|受付|協会|フォトスタジオ|工務店|リフォーム|アウトレット|通販|NPO|社会福祉|レンタルスタジオ|サンガ|パチンコ|海ぶどう|土井貴裕|料理 |合宿|専門学校|デイサービス|就労|コミュニティ",re.I)
CHAIN=re.compile(r"key'?s cafe|キーズカフェ|スターバックス|starbucks|ドトール|タリーズ|コメダ|星乃|サンマルク|プロント|ガスト|元町珈琲|倉式|むさしの森|珈琲館|上島|ベローチェ|高倉町",re.I)
C=[]
W2["バー"]=r"バー|(?<![a-z])(bar|pub)(?![a-z])|パブ|ワイン|wine|beer|ビア|ビール|whisk|ウイスキー|ウィスキー|カクテル|cocktail"
NG3=re.compile(r"居酒屋|スナック|焼き?鳥|やきとり|串|寿司|鮨|ラーメン|お好み|食堂|キャバ|ラウンジ|ホテル|hotel|barber|理容|美容|hub |プロント|pronto|鉄板|焼肉|ホルモン|カラオケ|karaoke|日本酒|酒店|酒販|リカー|ゴルフ|脱毛|ネイル|レンタルスペース|貸切専門|ガールズ|定食|食事処|うどん|そば|蕎麦|和食|割烹|中華|海鮮|惣菜",re.I)
NG4=re.compile(r"定食|食堂|居酒屋|ラーメン|うどん|蕎麦|焼肉|寿司|スナック|美容室|ヘアサロン|整体|エステ|ヨガ|ジム$|歯科|薬局|旅館|民宿|ゲストハウス|hostel|宿泊|問屋|工業|製麺|コンビニ|ネットカフェ|漫画喫茶|まんが喫茶|インターネットカフェ|メイド|執事|コンカフェ|カラオケ|結婚|ウェディング|保険|住宅|自動車|車検|保育|介護|福祉|病院|キッチンカー|移動販売|出張|スクール|教室|レンタル",re.I)
CH2=re.compile(r"シャトレーゼ|不二家|サーティワン|baskin|ミスタードーナツ|mister ?donut|クリスピー|krispy|銀座コージー|コージーコーナー|ゴディバ|godiva|リンツ|lindt|モロゾフ|ユーハイム|文明堂|とらや|鶴屋吉信|源吉兆庵|叶匠|たねや|cafe de crie|カフェ・ド・クリエ|カフェドクリエ|エクセルシオール|猿田彦|ブルーボトル|blue bottle|さかい珈琲|ミヤマ|支留比亜|椿屋|veloce|ハーゲン|ルピシア|lupicia|カルディ|ゴンチャ|gong ?cha|bull ?pulu|チャタイム|イケア|ikea|無印|cafe ?& ?meal|ツタヤ|tsutaya|イオン|むか新|柿安|口福堂|御座候|サンデーブランチ|アフタヌーンティー|afternoon tea|hub$|びっくりドンキー|ココス|デニーズ|ロイヤルホスト|マクドナルド|ルノアール|らんぷ|丸福珈琲|伊右衛門|ホリーズ|holly'?s|セガフレード|segafredo|英國屋|白十字|シャノアール|ビアードパパ|beard papa|マリオンクレープ|ディッパーダン|おかしのまちおか|福砂屋|一六本舗|六花亭|柳月|ロイズ|royce|きのとや|北菓楼",re.I)
rej=collections.defaultdict(list)
for f in('outc.json','holdc_ok.json'):
    for o in json.load(open(f)):
        x=o['name']+' '+o['title']
        why='混入' if NG2.search(x) or drops.drop(o) else 'チェーン' if CHAIN.search(o['name']) or CH2.search(o['name']) else '言葉なし' if not re.search(W2[o['cat']],x,re.I) else 'バー以外' if o['cat']=='バー' and NG3.search(x) else 'ほかの店' if o['cat']!='バー' and NG4.search(x) else ''
        if why: rej[why].append(o['name'])
        else: C.append(o)
if __name__=='__main__': print({k:len(v) for k,v in rej.items()}, len(C)); print('除外例',{k:v[:25] for k,v in rej.items()})
