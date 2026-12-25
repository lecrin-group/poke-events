# spot_genres.py — スポットのジャンル（ナギサが ○ を付けたもの。シート「ESJ スポットのジャンル案（202）」2026-11-26）
# build_spots.py が読む。QUERIES で OpenStreetMap から取り、classify() でジャンルを決める
# 大分類（grp）→ ジャンル（cat）の2段。サイトの絞り込みも2段
# 家電量販店は 2026-12-01 ナギサ決定で「ターミナル駅の大型店だけ」○に変更（ヨドバシ・ビックカメラ・ヤマダの LABI。郊外店は入れない）
# ×（図書館・銭湯・ゴルフ練習場・ドンキ・マッサージ・フィットネス・写真館・音楽スタジオ・
#     ビジターセンター・レンタサイクル・カプセルホテル・旅館）は入れない
# △ テニスコート・市民プールは保留（入れない）。ブックカフェはカフェ併設の大型書店だけ、ネカフェは大型の複合店だけ
# 数がとても多いもの（神社・お寺・カフェ・バー・公園など）は「公式サイトか Wikidata があるもの」だけ
import re

HEAD = '[out:json][timeout:300];area["ISO3166-1"="JP"]->.jp;('
NOTE = '[~"^(website|contact:website|wikidata)$"~"."]'   # 公式サイトか Wikidata がある
Q = lambda body: HEAD + body + ');out tags bb;'   # bb：公園の広さを見るため（中心は build_spots.py が外枠から出す）
QUERIES = [
    Q('nwr[tourism~"^(aquarium|theme_park|zoo|museum|gallery)$"](area.jp);'
      'nwr[amenity~"^(cinema|theatre|planetarium|music_venue|nightclub|exhibition_centre|karaoke_box|hookah_lounge|biergarten|food_court|marketplace)$"][name](area.jp);'),
    Q('nwr[leisure~"^(water_park|stadium|bowling_alley|amusement_arcade|escape_game|indoor_play|trampoline_park|ice_rink|miniature_golf|dog_park|horse_riding|fishing|spa|sauna|beach_resort)$"][name](area.jp);'
      'nwr[leisure=garden][name](area.jp);nwr[man_made~"^(tower|lighthouse|observatory)$"][name](area.jp);'),
    Q('nwr[tourism~"^(viewpoint|camp_site|attraction)$"][name](area.jp);'
      'nwr[historic~"^(castle|archaeological_site|manor|monument|district)$"][name](area.jp);'
      'nwr[waterway=waterfall][name](area.jp);nwr[natural~"^(beach|hot_spring|valley)$"][name](area.jp);'),
    Q('nwr[amenity=place_of_worship][religion~"^(shinto|buddhist|christian)$"][name]' + NOTE + '(area.jp);'
      'nwr[leisure=park][name](area.jp);nwr[leisure=park][name]' + NOTE + '(area.jp);nwr[natural=peak][name][wikidata](area.jp);nwr[natural=peak][name][ele](area.jp);'),
    Q('nwr[amenity=cafe][name][!brand](area.jp);nwr[amenity=cafe][name~"猫|ねこ|ネコ|フクロウ|ふくろう|うさぎ|ハリネズミ|アニマル|メイド|コンセプト|ボードゲーム|蔦屋|ドッグ|犬|わんこ|豆柴|柴犬|ペンギン|カワウソ|小鳥|インコ|爬虫類|マイクロブタ|ミニブタ|チンチラ|[Cc]at [Cc]af|[Dd]og [Cc]af|[Oo]wl"](area.jp);'
      'nwr[amenity=public_bath][name](area.jp);'
      'nwr[landuse=retail][name~"ショッピングセンター|ショッピングプラザ|ショッピングモール|ショッピングタウン|SC$|モール|プラザ|タウン|ガーデン|テラス|パーク|PARK|ウォーク|WALK|スクエア|ヒルズ|モリタウン|ららぽーと|LaLaport|イオン"](area.jp);'
      'nwr[~"^(landuse|building)$"~"^(retail|commercial)$"][name]' + NOTE + '(area.jp);'
      'nwr[building=retail][name~"ショッピングセンター|ショッピングプラザ|ショッピングモール|ショッピングタウン|SC$"](area.jp);'
      'nwr[amenity=bar][name][!brand](area.jp);nwr[amenity=bar][name~"ダーツ|ビリヤード|シーシャ|ポーカー|ジャズ|スポーツバー"](area.jp);'),
    Q('nwr[shop~"^(mall|department_store)$"][name](area.jp);nwr[shop~"^(confectionery|pastry)$"][name][!brand](area.jp);nwr[craft=confectionery][name][!brand](area.jp);'
      'nwr[shop~"^(anime|games|model)$"][name](area.jp);nwr[shop][name~"ヨドバシ|ビックカメラ|LABI|Yodobashi|YODOBASHI|Bic ?Camera|BIC ?CAMERA"](area.jp);nwr[shop=gift][name~"物産|土産|みやげ"](area.jp);'
      'nwr[name~"アウトレット|OUTLET|Outlet"][~"^(shop|landuse|building)$"~"^(mall|department_store|retail|commercial|outlet)$"](area.jp);'
      'nwr[shop][name~"IKEA|イケア|ロフト|LOFT|Loft|ハンズ|HANDS|Hands"](area.jp);'
      'nwr[craft~"^(winery|brewery|distillery|sake_brewery|pottery|glassblower)$"][name](area.jp);'),
    Q('nwr[sport~"^(darts|billiards|climbing|surfing|scuba_diving|canoe|karting|motor|free_flying|airsoft|paintball|table_tennis)$"][name](area.jp);'
      'nwr[leisure=sports_centre][name](area.jp);nwr[leisure=golf_course][name](area.jp);nwr[landuse=winter_sports][name](area.jp);'
      'nwr[leisure=pitch][sport~"^(baseball|soccer)$"][name](area.jp);nwr[amenity=bbq][name](area.jp);nwr[highway=services][name](area.jp);'
      'nwr[aerialway~"^(cable_car|gondola)$"][name](area.jp);nwr[railway=funicular][name](area.jp);nwr[amenity=internet_cafe][name~"ダーツ|カラオケ|ビリヤード|快活|自遊空間"](area.jp);'),
    Q('nwr[name~"猫カフェ|ねこカフェ|ネコカフェ|猫喫茶|ねこ喫茶|保護猫|保護ねこ|保護ネコ|キャットカフェ|[Cc]at ?[Cc]af|CAT ?CAF|ふくろうカフェ|フクロウカフェ|[Oo]wl ?[Cc]af|うさぎカフェ|ウサギカフェ|ドッグカフェ|犬カフェ|[Dd]og ?[Cc]af|ハリネズミカフェ|豆柴カフェ|柴犬カフェ|カワウソカフェ|小動物カフェ"](area.jp);'
      'nwr[name~"商店街|横丁|道の駅|中華街|屋形船|水上バス|遊覧船|足湯|いちご狩り|ぶどう狩り|果物狩り|観光農園|着物レンタル|レンタル着物|浴衣レンタル|きものレンタル|人力車|忍者|NINJA|Ninja|侍|サムライ|SAMURAI|Samurai|茶道体験|書道体験|和菓子作り|和菓子づくり|寿司体験|寿司教室|料理体験|相撲|SUMO|Sumo|ちゃんこ|公道カート|ストリートカート|ストリート カート|STREET KART|Street Kart|カート体験|寄席|演芸場|能楽堂|コスプレ|バッティングセンター|ラウンドワン|脱出ゲーム|謎解き|牧場|工場見学|大仏|観音"](area.jp);'),
    # 2026-12-10 防災体験館・個室サウナ・酵素風呂・マジックバー・お笑い劇場・イケメン/執事カフェ・ガチャガチャ専門店・ゲイバー/ショーパブ（ナギサ決定）
    Q('nwr[name~"防災館|防災センター|防災体験|防災学習|防災教育|そなエリア|個室サウナ|プライベートサウナ|貸切サウナ|PRIVATE ?SAUNA|Private ?Sauna|酵素風呂|酵素浴|マジックバー|マジック ?バー|MAGIC ?BAR|Magic ?Bar|漫才劇場|よしもと|吉本|花月|お笑い|執事喫茶|執事カフェ|イケメンカフェ|男装カフェ|男装喫茶|スワロウテイル|ガチャガチャ|ガシャポン|カプセルトイ|C-pla|C-PLA|ショーパブ|ニューハーフ|ゲイバー|ゲイ ?バー|GAY ?BAR|Gay ?Bar|ドラァグ"](area.jp);'
      'nwr[lgbtq~"^(primary|only)$"][name](area.jp);'),
    # 2026-12-10 名前にシーシャ・ダーツ・ビリヤードがあれば、カフェ・レストラン・パブ・お店など種類を問わず取る（地図の登録がばらばらなため）
    Q('nwr[name~"シーシャ|SHISHA|[Ss]hisha|[Hh]ookah|水たばこ|水タバコ|ダーツ|DARTS|[Dd]arts|ビリヤード|プールバー|[Bb]illiard|BILLIARD"](area.jp);'
      'nwr[sport~"^(darts|billiards|snooker|8pool|9pool)$"][name](area.jp);'),
    # 2026-12-20 ナギサ「他のジャンルも都道府県増やしてほしい。あと5万件くらい」：今あるジャンルの条件をゆるめて増やした分
    Q('nwr[historic=tomb][name~"古墳"](area.jp);nwr[historic~"^(building|ruins)$"][name](area.jp);'
      'nwr[shop~"^(gift|toys|video_games|collector)$"][name][!brand](area.jp);'
      'nwr[name~"酒造|酒蔵|ワイナリー|ブルワリー|ブリュワリー|ブルーイング|醸造所|蒸溜所|蒸留所|[Ww]inery|WINERY|[Bb]rewery|BREWERY|[Dd]istillery"][~"^(shop|craft|man_made|industrial|tourism|building|landuse)$"~"."](area.jp);'
      'nwr[amenity=arts_centre][name](area.jp);nwr[amenity~"^(community_centre|events_venue|conference_centre)$"][name~"文化会館|市民会館|町民会館|県民会館|文化ホール|市民ホール|文化センター|芸術劇場|コンサートホール|音楽ホール|市民文化|芸術文化"](area.jp);'
      'nwr[name~"りんご園|リンゴ園|ぶどう園|ブドウ園|いちご園|イチゴ園|いちご農園|苺園|みかん園|梨園|なし園|さくらんぼ園|ブルーベリー|果樹園|観光農園"][~"^(shop|tourism|landuse|leisure)$"~"."](area.jp);'),
]

def nm(t):
    return t.get("name", "")

ANIMAL_CAFE = (r"(猫|ねこ|ネコ|にゃん|ニャン|キャット|\b[Cc]at ?|CAT ?)(と?カフェ|cafe|Cafe|CAFE|喫茶|茶房|時間|の(家|部屋|時間|森|館|しっぽ|手ハウス))|保護(猫|ねこ|ネコ|犬)"
    r"|(ふくろう|フクロウ|梟|\b[Oo]wl ?)(カフェ|cafe|Cafe|の(森|家|杜|時間))|アキバフクロウ|(うさぎ|ウサギ|兎)(カフェ|cafe|Cafe)|ハリネズミ|ハリネZOO"
    r"|(犬|いぬ|イヌ|ドッグ|わんこ|ワンコ|\b[Dd]og ?)(カフェ|cafe|Cafe)|豆柴|柴犬|ペンギン(カフェ|cafe)|カワウソ|小鳥(カフェ|cafe)|インコ|爬虫類|マイクロブタ|ミニブタ|mipig|チンチラ|小動物|アニマル(カフェ|cafe|Cafe)")
# 全国チェーンのカフェ（OSM に brand が付いていないことがあるので名前でも外す。2026-12-02 ナギサ「チェーン以外のお洒落カフェ」）
CHAIN_CAFE = (r"スターバックス|[Ss]tarbucks|ドトール|[Dd]outor|タリーズ|[Tt]ully|コメダ|星乃珈琲|上島珈琲|エクセルシオール|サンマルク|プロント|PRONTO|ルノアール|ベローチェ|"
    r"カフェ・?ド・?クリエ|^珈琲館|^珈琲館 |ブルーボトル|[Bb]lue [Bb]ottle|高倉町珈琲|むさしの森珈琲|倉式珈琲|椿屋|カフェ・?ベローチェ|ミスタードーナツ|コーヒーショップ ?ギャラン|"
    r"喫茶室ルノアール|シアトルズベスト|セガフレード|ニューヨーカーズ|ハートブレッド|ウエシマ|UCC|猿田彦珈琲|ストリーマー|コナズ珈琲|ホノルルコーヒー|ゴンチャ|貢茶|[Gg]ong ?[Cc]ha|ネットカフェ|まんが喫茶|漫画喫茶")

OUTLET_MALL = (r"アウトレットパーク|プレミアム・?アウトレット|[Pp]remium [Oo]utlets|PREMIUM OUTLETS|アウトレット ?モール|[Oo]utlet [Mm]all|OUTLET MALL|[Oo]utlet [Pp]ark|OUTLET PARK|"
    r"ジャズドリーム|リゾートアウトレット|レイクタウン ?(アウトレット|OUTLET)|ふかや花園プレミアム|酒々井プレミアム|マリノアシティ")
ZAKKA = r"^(IKEA|イケア)|^(ロフト|LOFT|Loft)(\b|\s|$|[^a-zA-Z])|(ロフト|LOFT)$|^(東急)?ハンズ|^(Tokyu )?Hands|^HANDS"
# ドン・キホーテ・無印良品は百貨店（shop=department_store）で登録されていることがあるが、ジャンル表で×・対象外なので百貨店から外す
NOT_DEPT = r"ドン・?キホーテ|ドンキ|無印良品|MUJI|ロフト|LOFT|ディスクユニオン|ダイソー|DAISO|しまむら|ユニクロ|UNIQLO|ニトリ"

# 2026-12-20 条件をゆるめて増やしたときに外すもの
NG_BAR = r"スナック|[Ss]nack|SNACK|ガールズ|[Gg]irls|GIRLS|キャバ|ホスト|ラウンジ|[Ll]ounge|LOUNGE|セクシー|風俗|熟女|人妻|コンカフェ|パブクラブ"
NG_CAFE = r"ネットカフェ|インターネット|マンガ喫茶|コインランドリー|社員|学食|オレンジカフェ|認知症|子ども食堂|こども食堂|マクドナルド|マックカフェ|[Mm]c ?[Cc]af"
NG_SWEETS = r"不二家|シャトレーゼ|コージーコーナー|おかしのまちおか|まちおか|よしや$|サーティワン|ミスタードーナツ|ゴディバ|GODIVA|工場$|駄菓子のデパート"
SCHOOL = r"学校|小学|中学|高校|高等|大学|学園|学院|校庭|幼稚園|保育|こども園|教習"
NG_SPORTS = SCHOOL + r"|練習場|打ちっぱなし|ゴルフ|フィットネス|スイミング|スクール|ジム|[Gg]ym|GYM|テニス|プール|ヨガ|ダンス|バレエ|道場|ライザップ|カーブス|エニタイム|ゲートボール|寮|社宅"

def has(rx, s):
    return re.search(rx, s) is not None

# (大分類, ジャンル, 当てはまるか)。上から順に最初に当たったものを使う
R = [
    # ---- 名前で決まるもの（先に見る）
    ("買う・街歩き", "商店街", lambda t: has(r"商店街", nm(t)) and not t.get("amenity") and not t.get("shop") or has(r"商店街$", nm(t))),
    ("カフェ・食べる", "道の駅", lambda t: has(r"^道の駅", nm(t))),
    ("カフェ・食べる", "横丁・飲み屋街", lambda t: has(r"横丁$|横町$", nm(t)) and not t.get("shop")),
    ("買う・街歩き", "中華街", lambda t: has(r"中華街$", nm(t)) and not t.get("amenity")),
    ("夜・大人の遊び", "屋形船", lambda t: has(r"屋形船", nm(t))),
    ("乗る・移動を楽しむ", "遊覧船・水上バス", lambda t: has(r"水上バス|遊覧船", nm(t))),
    ("温泉・リラックス", "足湯", lambda t: has(r"足湯", nm(t)) or t.get("bath:type") == "foot"),
    ("体験・つくる", "果物狩り・観光農園", lambda t: has(r"いちご狩り|ぶどう狩り|果物狩り|観光農園", nm(t)) or (has(r"(りんご|リンゴ|ぶどう|ブドウ|いちご|イチゴ|みかん|さくらんぼ|なし|果樹)園|梨園|苺園|いちご農園|ブルーベリー", nm(t)) and (t.get("shop") in ("farm", "greengrocer") or t.get("tourism") or t.get("landuse") == "orchard"))),
    # ---- 体験・インバウンド（2026-11-27 ナギサ決定で新設。OSM には少ないので、あとで公式サイトを確かめたリストでも足す）
    ("体験・インバウンド", "着物・浴衣レンタル", lambda t: has(r"着物レンタル|レンタル着物|浴衣レンタル|きものレンタル", nm(t))),
    ("体験・インバウンド", "人力車", lambda t: has(r"人力車", nm(t)) and not has(r"ラーメン|らーめん|食堂", nm(t)) and t.get("amenity") not in ("restaurant", "fast_food", "cafe", "bar", "pub") and not t.get("tourism") == "museum"),   # 2026-12-25「信州ラーメン 人力車」が4件入っていた
    ("体験・インバウンド", "相撲を見ながら食べる", lambda t: has(r"相撲|SUMO|Sumo", nm(t)) and (t.get("amenity") in ("restaurant", "bar", "pub", "theatre") or has(r"ショー|SHOW|Show|レストラン|ちゃんこ", nm(t)))),
    ("体験・インバウンド", "忍者・侍体験", lambda t: has(r"忍者|NINJA|Ninja|侍|サムライ|SAMURAI|Samurai", nm(t)) and has(r"体験|道場|DOJO|Dojo|ショー|SHOW|Show|レストラン|ミュージアム|MUSEUM|Museum|EXPERIENCE|Experience|屋敷", nm(t)) and t.get("highway") != "services"),
    ("体験・インバウンド", "茶道・書道・和菓子体験", lambda t: has(r"茶道体験|書道体験|和菓子作り|和菓子づくり", nm(t))),
    ("体験・インバウンド", "和太鼓・坐禅・日本文化体験", lambda t: has(r"太鼓体験|坐禅体験|座禅体験|写経体験|三線体験|三味線体験|日本文化体験", nm(t))),   # 2026-12-26 海外の日本案内によく出る体験
    ("体験・インバウンド", "寿司・料理体験", lambda t: has(r"寿司体験|寿司教室|料理体験", nm(t))),
    ("体験・インバウンド", "公道カート", lambda t: has(r"公道カート|ストリートカート|ストリート カート|STREET KART|Street Kart|カート体験", nm(t))),
    ("観る・聴く", "寄席・演芸場", lambda t: has(r"寄席|演芸場", nm(t))),
    ("観る・聴く", "能楽堂", lambda t: has(r"能楽堂", nm(t))),
    ("ポップカルチャー", "コスプレスタジオ", lambda t: has(r"コスプレ", nm(t))),
    ("ゲーム・アミューズメント", "バッティングセンター", lambda t: has(r"バッティングセンター", nm(t))),
    ("ゲーム・アミューズメント", "複合アミューズメント", lambda t: has(r"ラウンドワン|ROUND1|Round1", nm(t))),
    # 2026-12-10 シーシャ・ダーツ・ビリヤードは前のほうへ（ナギサ「街のダーツバー・ビリヤード・シーシャも」）。
    # 後ろにあると「カフェ・喫茶店」「バー」などに先に取られて、名前に「シーシャ」「ダーツ」があっても出なかった
    ("夜・大人の遊び", "シーシャ", lambda t: t.get("amenity") == "hookah_lounge" or has(r"シーシャ|SHISHA|[Ss]hisha|[Hh]ookah|水たばこ|水タバコ", nm(t))),
    ("夜・大人の遊び", "ダーツ", lambda t: t.get("sport") == "darts" or has(r"ダーツ|DARTS|[Dd]arts", nm(t))),
    ("夜・大人の遊び", "ビリヤード", lambda t: t.get("sport") in ("billiards", "snooker", "8pool", "9pool") or has(r"ビリヤード|ビリヤ－ド|プールバー|[Bb]illiard|BILLIARD", nm(t))),
    ("遊園地・テーマパーク", "謎解き・脱出ゲーム", lambda t: t.get("leisure") == "escape_game" or has(r"脱出ゲーム|謎解き", nm(t))),
    ("生きもの", "観光牧場", lambda t: has(r"牧場$|ファーム$", nm(t)) and (t.get("tourism") or t.get("website") or t.get("wikidata"))),
    ("見る・学ぶ", "工場見学", lambda t: has(r"工場見学|見学センター|なるほどファクトリー|うなぎパイファクトリー|ヌードルファクトリー|霧島ファクトリーガーデン", nm(t)) and (t.get("tourism") or t.get("website"))),
    # 2026-12-07 ナギサ「三井アウトレットパークが1か所しかない。IKEA・ロフトもない」
    # アウトレットは shop=mall 以外（百貨店・landuse=retail など）で登録されていることが多いので、名前で先に拾う（中のお店「○○ アウトレット」は入れない）
    ("買う・街歩き", "アウトレット", lambda t: has(OUTLET_MALL, nm(t)) and (t.get("shop") in ("mall", "department_store", "outlet") or t.get("landuse") in ("retail", "commercial") or t.get("building") in ("retail", "commercial"))),
    # 雑貨・インテリア（大型）：IKEA・ロフト・ハンズ
    ("買う・街歩き", "雑貨・インテリア（大型）", lambda t: bool(t.get("shop")) and has(ZAKKA, nm(t)) and not has(r"ディスクユニオン|セカンドハンズ|ハンズオン", nm(t))),
    # 家電量販店（大型）：ターミナル駅の大型店だけ（ヨドバシ全店・ビックカメラ・ヤマダの LABI）。コジマ×ビックカメラ（郊外）・空港やアウトレットの小さい店は入れない
    ("買う・街歩き", "家電量販店（大型）", lambda t: bool(t.get("shop")) and has(r"ヨドバシ|ビックカメラ|LABI|Yodobashi|YODOBASHI|Bic ?Camera|BIC ?CAMERA", nm(t)) and not has(r"コジマ|空港|アウトレット|ビックカメラ.*(店内|内)$|ソフマップ", nm(t))),
    ("神社・お寺", "大仏・観音像", lambda t: has(r"大仏$|観音$|観音像", nm(t)) and not t.get("amenity")),
    # ---- 2026-12-10 ナギサ決定で追加（アイデア掛け合わせマシンの話から）
    ("見る・学ぶ", "防災体験館", lambda t: has(r"防災(館|体験|学習|教育|センター|ミュージアム)|そなエリア", nm(t)) and (t.get("tourism") in ("museum", "attraction") or has(r"体験|学習|館|そなエリア|ミュージアム", nm(t))) and not has(r"消防署|役所|役場|倉庫|備蓄", nm(t))),
    ("温泉・リラックス", "個室サウナ", lambda t: has(r"個室サウナ|プライベートサウナ|貸切サウナ|PRIVATE ?SAUNA|Private ?Sauna", nm(t))),
    ("温泉・リラックス", "酵素風呂", lambda t: has(r"酵素風呂|酵素浴|米ぬか酵素|ぬか酵素", nm(t))),
    ("夜・大人の遊び", "マジックバー", lambda t: has(r"マジック ?バー|MAGIC ?BAR|Magic ?Bar", nm(t)) and not t.get("shop")),
    ("観る・聴く", "お笑い劇場", lambda t: has(r"漫才劇場|よしもと.*(劇場|ホール)|吉本.*(劇場|ホール)|なんばグランド花月|ルミネtheよしもと|お笑い(劇場|ライブ)", nm(t)) and not t.get("shop") and t.get("amenity") not in ("restaurant", "cafe", "fast_food")),
    ("カフェ・食べる", "イケメン・執事カフェ", lambda t: has(r"執事喫茶|執事カフェ|イケメンカフェ|男装カフェ|男装喫茶|スワロウテイル|Swallowtail", nm(t))),
    ("ポップカルチャー", "ガチャガチャ専門店", lambda t: has(r"ガチャガチャの森|ガシャポンのデパート|ガシャポン ?バンダイ ?オフィシャル|ガシャポンバンダイ|ガチャ(ガチャ)?(専門店|ショップ|ランド|パーク|ストア|ステーション|ワールド)|カプセルトイ(専門店|ショップ|ストア)|C-pla|C-PLA", nm(t)) and not t.get("amenity")),
    ("夜・大人の遊び", "ゲイバー・ショーパブ", lambda t: (t.get("lgbtq") in ("primary", "only") and t.get("amenity") in ("bar", "pub", "nightclub", "cafe")) or (has(r"ショーパブ|ニューハーフ|ゲイ ?バー|GAY ?BAR|Gay ?Bar|ドラァグ", nm(t)) and not t.get("shop"))),
    # ---- 遊園地・テーマパーク
    ("遊園地・テーマパーク", "テーマパーク・遊園地", lambda t: t.get("tourism") == "theme_park"),
    ("遊園地・テーマパーク", "ウォーターパーク", lambda t: t.get("leisure") == "water_park"),
    ("遊園地・テーマパーク", "キッズパーク・屋内遊び場", lambda t: t.get("leisure") == "indoor_play"),
    ("遊園地・テーマパーク", "トランポリンパーク", lambda t: t.get("leisure") == "trampoline_park"),
    # ---- 生きもの
    # 2026-12-06 ナギサ「サファリパーク系も入ってない」：zoo=safari_park が付いていない所が多い（那須・群馬・東北・岩手・アフリカンサファリ・秋吉台）→ 名前でも拾う
    ("生きもの", "サファリパーク", lambda t: t.get("tourism") == "zoo" and (t.get("zoo") == "safari_park" or has(r"サファリ|[Ss]afari", nm(t)))),
    ("生きもの", "ふれあい動物園", lambda t: t.get("tourism") == "zoo" and t.get("zoo") == "petting_zoo"),
    ("生きもの", "動物園", lambda t: t.get("tourism") == "zoo"),
    ("生きもの", "水族館", lambda t: t.get("tourism") == "aquarium"),
    # 2026-12-02 動物カフェは「本当に動物とふれあえる店」だけに絞った（前は「喫茶カネコ」「黒猫珈琲店」「カラオケ喫茶まねきねこ」なども入っていた）。犬・小動物も足した
    ("生きもの", "動物カフェ", lambda t: t.get("amenity") == "cafe" and not has(r"カラオケ|漫画|まんが|ボードゲーム|養蜂", nm(t)) and has(ANIMAL_CAFE, nm(t))),
    # 2026-12-07 ナギサ「猫カフェが全国4件」：amenity=cafe 以外（shop=pet・建物だけ など）で登録された動物カフェも名前で拾う
    ("生きもの", "動物カフェ", lambda t: has(r"(猫|ねこ|ネコ)(カフェ|喫茶)|保護(猫|ねこ|ネコ)(カフェ|の家|ハウス)|キャットカフェ|[Cc]at ?[Cc]af|CAT ?CAF|(ふくろう|フクロウ|うさぎ|ウサギ|ハリネズミ|豆柴|柴犬|カワウソ|小動物|ドッグ|犬)カフェ|[Oo]wl ?[Cc]af|[Dd]og ?[Cc]af", nm(t)) and not has(r"カラオケ|漫画|まんが", nm(t)) and t.get("amenity") not in ("veterinary", "animal_shelter") and t.get("shop") not in ("pet_grooming",)),
    ("生きもの", "釣り・釣り堀", lambda t: t.get("leisure") == "fishing"),
    ("公園・自然", "ドッグラン", lambda t: t.get("leisure") == "dog_park"),
    # ---- 見る・学ぶ
    ("見る・学ぶ", "プラネタリウム", lambda t: t.get("amenity") == "planetarium"),
    ("見る・学ぶ", "科学館", lambda t: t.get("tourism") == "museum" and (t.get("museum") == "science" or has(r"科学館|サイエンス", nm(t)))),
    ("見る・学ぶ", "美術館・ギャラリー", lambda t: t.get("tourism") == "gallery" or (t.get("tourism") == "museum" and (t.get("museum") == "art" or has(r"美術館|アート|ミュージアム", nm(t))))),
    ("見る・学ぶ", "博物館・記念館", lambda t: t.get("tourism") == "museum"),
    ("見る・学ぶ", "天文台", lambda t: t.get("man_made") == "observatory" and (t.get("website") or t.get("wikidata") or t.get("tourism"))),
    ("見る・学ぶ", "城・城跡", lambda t: t.get("historic") == "castle"),
    ("見る・学ぶ", "史跡・遺跡", lambda t: t.get("historic") == "archaeological_site" and True),
    ("見る・学ぶ", "史跡・遺跡", lambda t: (t.get("historic") == "tomb" and has(r"古墳", nm(t))) or (t.get("historic") == "ruins" and has(r"跡|址|遺構|遺跡|古墳|窯|台場|砲台|関所|陣屋|城|館", nm(t)))),
    ("見る・学ぶ", "歴史的建造物", lambda t: (t.get("historic") in ("manor", "monument") and (t.get("wikidata") or t.get("tourism"))) or (t.get("historic") in ("manor", "monument", "building") and not has(r"碑|塔婆|供養|慰霊|忠魂|墓|地蔵|庚申|道標|祠", nm(t)))),
    ("買う・街歩き", "古い町並み", lambda t: t.get("historic") == "district"),
    ("体験・つくる", "体験工房", lambda t: t.get("craft") in ("pottery", "glassblower")),
    # ---- 展望・景色
    ("展望・景色", "展望台・タワー", lambda t: t.get("man_made") == "tower" and (t.get("tourism") or t.get("wikidata") or t.get("website") or has(r"タワー|展望", nm(t)))),
    ("展望・景色", "展望スポット・夜景", lambda t: t.get("tourism") == "viewpoint"),
    ("展望・景色", "滝", lambda t: t.get("waterway") == "waterfall"),
    ("展望・景色", "渓谷", lambda t: t.get("natural") == "valley" and (t.get("wikidata") or t.get("tourism"))),
    # 2026-12-11 ナギサ「山梨の昇仙峡も」：地図で神社（place_of_worship）として登録されている渓谷（名前が〇〇峡・〇〇渓谷）は渓谷に
    ("展望・景色", "渓谷", lambda t: t.get("amenity") == "place_of_worship" and has(r"(峡|渓谷|峡谷)$", nm(t))),
    ("展望・景色", "海水浴場", lambda t: t.get("leisure") == "beach_resort" or (t.get("natural") == "beach" and has(r"海水浴場", nm(t)))),
    ("展望・景色", "海岸・ビーチ", lambda t: t.get("natural") == "beach"),
    ("展望・景色", "灯台", lambda t: t.get("man_made") == "lighthouse" and (t.get("wikidata") or t.get("tourism") or t.get("website") or (has(r"灯台$|燈台$", nm(t)) and not has(r"堤|突堤|桟橋|港口|導灯|照射", nm(t))))),
    ("展望・景色", "ロープウェイ・ケーブルカー", lambda t: t.get("aerialway") in ("cable_car", "gondola") or t.get("railway") == "funicular"),
    # ---- 公園・自然
    ("公園・自然", "植物園・フラワーパーク", lambda t: t.get("leisure") == "garden" and (t.get("garden:type") == "botanical" or has(r"植物園|フラワー|花の", nm(t)))),
    ("公園・自然", "日本庭園", lambda t: t.get("leisure") == "garden" and (t.get("wikidata") or t.get("website") or t.get("tourism") or t.get("garden:style") == "japanese" or has(r"庭園", nm(t)))),
    ("公園・自然", "大きな公園", lambda t: t.get("leisure") == "park"),
    ("公園・自然", "キャンプ・グランピング", lambda t: t.get("tourism") == "camp_site"),
    ("公園・自然", "バーベキュー場", lambda t: t.get("amenity") == "bbq"),
    ("公園・自然", "山", lambda t: t.get("natural") == "peak"),
    ("公園・自然", "川遊び・カヌー", lambda t: t.get("sport") == "canoe"),
    # ---- 神社・お寺
    ("神社・お寺", "神社", lambda t: t.get("amenity") == "place_of_worship" and t.get("religion") == "shinto"),
    ("神社・お寺", "お寺", lambda t: t.get("amenity") == "place_of_worship" and t.get("religion") == "buddhist"),
    ("神社・お寺", "教会・聖堂", lambda t: t.get("amenity") == "place_of_worship" and t.get("religion") == "christian" and (t.get("wikidata") or t.get("tourism"))),
    # ---- 温泉・リラックス
    ("温泉・リラックス", "温泉", lambda t: t.get("natural") == "hot_spring" or (t.get("amenity") == "public_bath" and t.get("bath:type") == "onsen" and not has(r"スーパー銭湯|健康ランド|日帰り|の湯$|湯処|SPA|スパ", nm(t)) and has(r"温泉", nm(t)) and (t.get("tourism") or t.get("wikidata")))),
    ("温泉・リラックス", "スーパー銭湯・日帰り温泉", lambda t: t.get("amenity") == "public_bath" and (t.get("bath:type") == "onsen" or t.get("website") or t.get("wikidata") or has(r"温泉|スーパー銭湯|健康ランド|日帰り|湯処|天然温泉|SPA|スパ", nm(t)))),
    ("温泉・リラックス", "スパ・岩盤浴", lambda t: t.get("leisure") == "spa" and not has(r"サウナ|SAUNA|Sauna", nm(t))),
    ("温泉・リラックス", "サウナ", lambda t: t.get("leisure") in ("sauna", "spa")),
    # ---- カフェ・食べる
    ("カフェ・食べる", "コンセプトカフェ・メイドカフェ", lambda t: t.get("amenity") == "cafe" and has(r"メイド|コンセプト", nm(t))),
    ("ゲーム・アミューズメント", "ボードゲームカフェ", lambda t: has(r"ボードゲーム", nm(t))),
    ("カフェ・食べる", "ブックカフェ（大型書店）", lambda t: t.get("amenity") == "cafe" and has(r"蔦屋|ブックカフェ|BOOK", nm(t))),
    ("カフェ・食べる", "カフェ・喫茶店", lambda t: t.get("amenity") == "cafe" and not t.get("brand") and not has(CHAIN_CAFE, nm(t)) and not has(NG_CAFE, nm(t))),
    ("カフェ・食べる", "スイーツ", lambda t: (t.get("shop") in ("confectionery", "pastry") or t.get("craft") == "confectionery") and not has(NG_SWEETS, nm(t))),
    ("カフェ・食べる", "フードコート・屋台村", lambda t: t.get("amenity") == "food_court"),
    ("カフェ・食べる", "ビアガーデン", lambda t: t.get("amenity") == "biergarten"),
    ("カフェ・食べる", "酒蔵・ワイナリー・ブルワリー", lambda t: t.get("craft") in ("winery", "brewery", "distillery", "sake_brewery") or (has(r"酒造|酒蔵|ワイナリー|ブルワリー|ブリュワリー|ブルーイング|醸造所|蒸溜所|蒸留所|[Ww]inery|WINERY|[Bb]rewery|BREWERY|[Dd]istillery", nm(t)) and not has(r"駐車場|跡$|倉庫|社宅|寮$", nm(t)) and not t.get("amenity") and not t.get("highway") and t.get("shop") not in ("clothes", "supermarket"))),
    ("カフェ・食べる", "市場・朝市", lambda t: t.get("amenity") == "marketplace"),
    ("カフェ・食べる", "サービスエリア", lambda t: t.get("highway") == "services"),
    # 2026-12-25 ナギサ「物壊すところとかあったよね。ストレス発散する」
    ("ゲーム・アミューズメント", "物を壊す・斧投げ", lambda t: has(r"REEAST ?ROOM|AXE THROWING|斧投げ|(?i:rage ?room)|物を壊す", nm(t))),
    # ---- 夜・大人の遊び
    ("夜・大人の遊び", "ポーカー・アミューズメントカジノ", lambda t: has(r"ポーカー|カジノ", nm(t)) and t.get("leisure") != "adult_gaming_centre"),
    ("夜・大人の遊び", "クラブ", lambda t: t.get("amenity") == "nightclub"),
    ("夜・大人の遊び", "ライブバー・ジャズバー", lambda t: t.get("amenity") == "bar" and (t.get("live_music") == "yes" or has(r"ジャズ|JAZZ|Jazz|ライブ", nm(t)))),
    ("夜・大人の遊び", "スポーツバー", lambda t: t.get("amenity") == "bar" and has(r"スポーツバー|SPORTS", nm(t))),
    ("夜・大人の遊び", "バー", lambda t: t.get("amenity") == "bar" and not has(NG_BAR, nm(t))),
    # ---- ゲーム・アミューズメント
    ("ゲーム・アミューズメント", "複合アミューズメント", lambda t: t.get("amenity") == "internet_cafe"),
    ("ゲーム・アミューズメント", "ゲームセンター", lambda t: t.get("leisure") == "amusement_arcade"),
    ("ゲーム・アミューズメント", "カラオケ", lambda t: t.get("amenity") == "karaoke_box"),
    ("ゲーム・アミューズメント", "ボウリング", lambda t: t.get("leisure") == "bowling_alley"),
    ("ゲーム・アミューズメント", "卓球", lambda t: t.get("sport") == "table_tennis"),
    ("ゲーム・アミューズメント", "ミニゴルフ", lambda t: t.get("leisure") == "miniature_golf"),
    ("ゲーム・アミューズメント", "サバゲー", lambda t: t.get("sport") in ("airsoft", "paintball")),
    # ---- スポーツ
    ("スポーツ・体を動かす", "競馬・競輪・競艇", lambda t: has(r"競馬場|競輪場|競艇|ボートレース|オートレース", nm(t))),
    ("スポーツ・体を動かす", "スタジアム", lambda t: t.get("leisure") == "stadium"),
    ("スポーツ・体を動かす", "野球場・サッカー場", lambda t: t.get("leisure") == "pitch" and t.get("sport") in ("baseball", "soccer") and (t.get("wikidata") or (has(r"球場|サッカー場|スタジアム|フィールド|グラウンド|グランド|運動場|パーク|競技場", nm(t)) and not has(SCHOOL + r"|[A-Za-zＡ-Ｚ0-9０-９一二三四]面|練習|少年", nm(t))))),
    ("スポーツ・体を動かす", "ボルダリング・クライミング", lambda t: t.get("sport") == "climbing"),
    ("スポーツ・体を動かす", "スケートリンク", lambda t: t.get("leisure") == "ice_rink"),
    ("スポーツ・体を動かす", "スキー場", lambda t: t.get("landuse") == "winter_sports"),
    ("スポーツ・体を動かす", "ゴルフ場", lambda t: t.get("leisure") == "golf_course" and not has(r"練習|打ちっぱなし", nm(t))),
    ("スポーツ・体を動かす", "サーフィン", lambda t: t.get("sport") == "surfing"),
    ("スポーツ・体を動かす", "ダイビング", lambda t: t.get("sport") == "scuba_diving"),
    ("スポーツ・体を動かす", "乗馬", lambda t: t.get("leisure") == "horse_riding"),
    ("スポーツ・体を動かす", "カート・サーキット", lambda t: t.get("sport") in ("karting", "motor")),
    ("スポーツ・体を動かす", "パラグライダー", lambda t: t.get("sport") == "free_flying"),
    ("スポーツ・体を動かす", "アリーナ・体育館", lambda t: t.get("leisure") == "sports_centre" and (t.get("wikidata") or t.get("website") or t.get("contact:website") or (t.get("sport") not in ("tennis", "golf", "fitness", "swimming", "yoga", "martial_arts", "karate", "judo", "kendo", "dance", "gateball") and not has(NG_SPORTS, nm(t))))),
    # ---- 観る・聴く
    ("観る・聴く", "映画館", lambda t: t.get("amenity") == "cinema"),
    ("観る・聴く", "ライブハウス", lambda t: t.get("amenity") == "music_venue"),
    ("観る・聴く", "劇場・ホール", lambda t: t.get("amenity") in ("theatre", "arts_centre", "community_centre", "events_venue", "conference_centre")),
    ("観る・聴く", "イベントホール・展示場", lambda t: t.get("amenity") == "exhibition_centre"),
    # ---- 買う・街歩き
    ("買う・街歩き", "アウトレット", lambda t: t.get("shop") == "mall" and has(r"アウトレット|OUTLET|Outlet", nm(t))),
    ("買う・街歩き", "ショッピングモール", lambda t: t.get("shop") == "mall" and not has(r"ドン・?キホーテ|ドンキ", nm(t))),
    # 2026-12-07 ナギサ「中央林間のグランベリーパークが出ない」：大きな商業施設は landuse=retail だけで登録されていることがある。Wikidata があるものはショッピングモール扱い
    ("買う・街歩き", "ショッピングモール", lambda t: (t.get("landuse") in ("retail", "commercial") or t.get("building") in ("retail", "commercial")) and t.get("wikidata") and not has(r"ドン・?キホーテ|ドンキ|商店街", nm(t))),
    ("買う・街歩き", "ショッピングセンター（中規模）", lambda t: (t.get("landuse") == "retail" or t.get("building") == "retail" or ((t.get("landuse") == "commercial" or t.get("building") == "commercial") and (t.get("website") or t.get("contact:website")))) and not has(r"ドン・?キホーテ|ドンキ", nm(t))),
    ("買う・街歩き", "百貨店", lambda t: t.get("shop") == "department_store" and not has(NOT_DEPT, nm(t))),
    ("ポップカルチャー", "アニメ・ホビーショップ", lambda t: t.get("shop") in ("anime", "games", "model", "toys", "video_games", "collector") and not has(r"ゲオ|GEO|TSUTAYA|ツタヤ|西松屋|トイザ|ブックオフ", nm(t))),
    ("買う・街歩き", "お土産・物産館", lambda t: t.get("shop") == "gift"),
    # ---- 観光名所（どれにも当たらない tourism=attraction）
    ("展望・景色", "観光名所", lambda t: t.get("tourism") == "attraction" and (t.get("wikidata") or t.get("website") or (not t.get("attraction") and not t.get("roller_coaster") and not t.get("historic") in ("memorial", "wayside_shrine", "boundary_stone", "milestone") and not has(r"碑$|記念碑|地蔵|道祖神|案内|入口|出口|駐車場|トイレ|受付|売場|乗り場|のりば", nm(t))))),
]
# 2026-12-20 上の条件をゆるめて増えたもの（公式サイトも Wikidata も無い）には m:1 を付ける。サイトは「近い順」で、ジャンルを選んでいないときに少し後ろへ回す
MINOR = {"カフェ・喫茶店", "バー", "スイーツ", "山", "アリーナ・体育館", "野球場・サッカー場", "観光名所", "史跡・遺跡", "歴史的建造物", "お土産・物産館", "アニメ・ホビーショップ", "灯台", "酒蔵・ワイナリー・ブルワリー"}
# m:1 のうち、名前だけでは何か分からないもの・ジャンルと中身が合わないものは入れない（build_spots.py が使う）
NG_GENERIC = (r"^(市民|町民|村民|総合|第[一二三1-3]|屋内|多目的)?(体育館|野球場|サッカー場|球場|グラウンド|グランド|運動場|多目的グラウンド|アリーナ|売店|主屋|母屋|書院|大書院|唐門|正門|表門|土蔵.?|蔵|長屋門|古墳|円墳|方墳|墓|遺跡|貝塚|馬屋跡|井戸|石垣|櫓跡?|門跡?|写真スポット|撮影スポット|フォトスポット|灯台|展望台|カフェ|喫茶|喫茶店|喫茶室|喫茶コーナー|軽食|[Cc]af[eé]|CAFE|[Bb]ar|BAR|バー|お?土産(屋|物店?|店)?|お?みやげ(屋|処|店)?|ギフトショップ|[Gg]ift ?[Ss]hop|和菓子屋?|洋菓子|ケーキ屋?|おもちゃ屋?|Monument|モニュメント|国標|休憩所|東屋|広場)$")
BAR_WORD = r"バー|[Bb][Aa][Rr]|[Pp][Uu][Bb]|パブ|バル|酒場|ワイン|[Ww]ine|WINE|ビア|ビール|[Bb]eer|BEER|カクテル|ウイスキー|ウィスキー|[Ww]hisk|WHISK|立ち?[呑飲]み|角打ち|ダイニング|[Dd]ining|DINING|TAP|[Tt]ap|[Tt]avern"
def minor_ng(cat, n):
    n = n.strip()
    if len(n) < 2 or has(NG_GENERIC, n):
        return True
    if cat == "バー":
        return not has(BAR_WORD, n) or has(r"居酒屋|[Gg][Ii][Rr][Ll]|カラオケ|白木屋|魚民|笑笑|鳥貴族|バーバー|[Bb]arber|バーガー|[Bb]urger|愛", n)
    if cat == "カフェ・喫茶店":
        return has(r"カラオケ|スナック|居酒屋|ラーメン|パチンコ", n)
    if cat == "史跡・遺跡":
        return has(r"\d+号[墳墓窯]|[一二三四五六七八九十]号[墳墓窯]|出土地", n)
    if cat == "お土産・物産館":
        return has(r"ドン・?キホーテ|シャディ|サラダ館|サラダかん|ギフトプラザ|ハリカ|売店|納経所|案内所|仏壇|香典", n)
    if cat == "観光名所":
        return has(r"駐屯地|基地$|カラオケ|の墓$|墓所$|体験ブース|控室|診療所|事務所", n)
    if cat == "アリーナ・体育館":
        return has(r"スポーツクラブ|メガロス|セントラルスポーツ|コナミ|ルネサンス|ティップネス|球場$|棟$", n)
    if cat == "灯台":
        return has(r"漁港|飛行場|^[赤白]灯台", n)
    return False
# 画面に並べる順（大分類）
GROUPS = ["遊園地・テーマパーク", "生きもの", "見る・学ぶ", "展望・景色", "公園・自然", "神社・お寺",
          "温泉・リラックス", "カフェ・食べる", "夜・大人の遊び", "ゲーム・アミューズメント", "スポーツ・体を動かす",
          "観る・聴く", "買う・街歩き", "体験・インバウンド", "体験・つくる", "ポップカルチャー", "乗る・移動を楽しむ"]
for g, c, _ in R:
    assert g in GROUPS, g

# 2026-12-04 1つのスポットを、ほかのジャンルの絞り込みにも出す（ナギサ決定。ラウンドワンが「ボウリング」で探しても出なかった）
# ・ALSO_OK のジャンルは、R の条件に当たれば本来のジャンル（cat）とは別に also に入れる（例：「カラオケ＆ダーツ」→ カラオケ＋ダーツ）
# ・CHAIN_ALSO は、中身が決まっているチェーン店（名前で判断）
# ・サイト（event-station-japan の index.html）は cat か also に当たれば、そのジャンル・大分類で出す
ALSO_OK = {"シーシャ", "ダーツ", "ビリヤード", "カラオケ", "ボウリング", "ゲームセンター", "卓球", "バッティングセンター",
           "ボルダリング・クライミング", "スケートリンク", "ミニゴルフ", "ポーカー・アミューズメントカジノ", "スポーツバー", "ライブバー・ジャズバー"}
CHAIN_ALSO = [
    (r"ラウンドワン|ROUND1|Round1", ["ボウリング", "カラオケ", "ゲームセンター", "ダーツ", "ビリヤード"]),
    (r"(ラウンドワン|ROUND1|Round1).*スタジアム|スポッチャ|SPO-CHA", ["バッティングセンター", "卓球"]),
]
ALL_CATS = {c for _, c, _ in R}
for _rx, _cs in CHAIN_ALSO:
    for _c in _cs:
        assert _c in ALL_CATS, _c

def also(t, cat):
    out = []
    for g, c, f in R:
        if c == cat or c not in ALSO_OK or c in out:
            continue
        try:
            if f(t):
                out.append(c)
        except Exception:
            pass
    for rx, cs in CHAIN_ALSO:
        if has(rx, nm(t)):
            out += [c for c in cs if c != cat and c not in out]
    return out

CVS = r"ローソン|セブン-?イレブン|セブンイレブン|ファミリーマート|ファミマ|ミニストップ|デイリーヤマザキ|ヤマザキショップ|ポプラ(?!並木)|セイコーマート|NewDays|ニューデイズ|サークルK|サンクス|LAWSON|Lawson|FamilyMart|7-Eleven|7-ELEVEN|MINISTOP"

def classify(t):
    if not t.get("name"):
        return None
    if t.get("disused") or t.get("abandoned") or t.get("access") == "private":
        return None
    # 2026-12-06 コンビニ（ローソン・セブン など 約590件）が「ショッピングセンター」や「映画館」に入っていた → どのジャンルにも入れない
    if t.get("shop") == "convenience" or has(CVS, nm(t)):
        return None
    for g, c, f in R:
        try:
            if f(t):
                return g, c
        except Exception:
            pass
    return None
