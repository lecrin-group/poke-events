# -*- coding: utf-8 -*-
# pref_events.py — 1都3県以外の各県の「公式観光サイト」のイベント一覧から、イベントを自動で取り込む
# （2026-12-20 ナギサ「福井も三重も0件。東京以外全然入ってない。関東以外を一気に増やして」）
# sync.yml が flea.py のあとに毎日動かして、events.json に直接入れる（AI・トークン不要）
# 決まり
# - 取り先は県の観光連盟などの公式サイトだけ（まとめサイトは使わない）。文章や写真は写さず、名前・日付・会場・リンクだけ
# - robots.txt で断られている所は読まない（福島 tif.ne.jp＝全面禁止、島根 kankou-shimane.com＝Claude 禁止。足さないこと）
# - 日付は「年」まで書いてあるものだけ。年が無い・「中旬」などあいまいなものは入れない（去年の日付のまま残っている行事を出さないため）
# - リンクは主催者の公式ページ（https で、トップページでないもの）があればそれ、無ければ観光サイトのページ。src は観光サイト
# - 前に入れたものが公式から消えたら外す（その県の一覧が取れたときだけ）。取れなかった県はそのまま
# - ほかのやり方で入れたもの（毎日のタスクなど）と同じイベントは入れない（same()）
# 使い方: python3 tools/pref_events.py [県コード ...]   県コードを付けるとその県だけ
#   DRY=1 を付けると events.json に書かない
import json, re, os, sys, time, zlib, html, datetime, unicodedata, urllib.request, urllib.parse
import concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVENTS = os.path.join(ROOT, "events.json")
CACHE = os.path.join(ROOT, "tools", "pref_events_cache.json")   # 詳細ページ → [読んだ日, 中身]
GEO = os.path.join(ROOT, "tools", "jp_geo.json")
JST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = datetime.datetime.now(JST).date()
DAYS = 120        # 何日先に始まるものまで入れるか
MAXSPAN = 300     # これより長いものは期間限定のイベントとみなさない
REFRESH = 5       # 詳細ページを読み直す間隔（日）
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36"
PREFS = ["北海道", "青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県", "茨城県", "栃木県", "群馬県", "埼玉県", "千葉県", "東京都", "神奈川県",
         "新潟県", "富山県", "石川県", "福井県", "山梨県", "長野県", "岐阜県", "静岡県", "愛知県", "三重県", "滋賀県", "京都府", "大阪府", "兵庫県",
         "奈良県", "和歌山県", "鳥取県", "島根県", "岡山県", "広島県", "山口県", "徳島県", "香川県", "愛媛県", "高知県", "福岡県", "佐賀県", "長崎県",
         "熊本県", "大分県", "宮崎県", "鹿児島県", "沖縄県"]

# 県コード: (サイト名, [一覧の1ページ目, 2ページ目からの形（{n}＝ページ番号。"auto" は index_1_2….html の形をページから探す）], 詳細ページの形, 最大ページ数)
LSC = r"/detail_\d+\.html$"
SITES = {
 "01": ("北海道観光機構 HOKKAIDO LOVE!", ["https://www.visit-hokkaido.jp/event/", "auto"], r"/event" + LSC, 12),
 "02": ("青森県観光情報サイト Amazing AOMORI", ["https://aomori-tourism.com/event/", "auto"], r"/event" + LSC, 12),
 "03": ("岩手県公式観光サイト いわての旅", ["https://iwatetabi.jp/events/", "https://iwatetabi.jp/events/page/{n}/"], r"iwatetabi\.jp/events/\d+/$", 12),
 "04": ("宮城まるごと探訪（宮城県観光連盟）", ["https://www.miyagi-kankou.or.jp/calendar/"], r"/kakikomi/detail\.php\?id=\d+", 1),
 "05": ("秋田県公式観光サイト アキタファン", ["https://akita-fun.jp/events", "https://akita-fun.jp/events?page={n}"], r"akita-fun\.jp/events/\d+$", 12),
 "06": ("山形県公式観光サイト やまがたへの旅", ["https://yamagatakanko.com/festivals/", "auto"], r"/festivals" + LSC, 12),
 "15": ("にいがた観光ナビ", ["https://niigata-kankou.or.jp/event/"], r"niigata-kankou\.or\.jp/(?:event|spot)" + LSC, 1),
 "16": ("とやま観光ナビ", ["https://www.info-toyama.com/events", "https://www.info-toyama.com/events?page={n}"], r"info-toyama\.com/events/\d+$", 14),
 "17": ("ほっと石川旅ねっと", ["https://www.hot-ishikawa.jp/event/", "auto"], r"/event" + LSC, 12),
 "18": ("ふくいドットコム（福井県観光連盟）", ["https://www.fuku-e.com/event/", "auto"], r"/event" + LSC, 12),
 "19": ("富士の国やまなし観光ネット", ["https://www.yamanashi-kankou.jp/search/event.php", "https://www.yamanashi-kankou.jp/search/event.php?mode=event&y={Y}&m={M}"], r"yamanashi-kankou\.jp/.*event/.+\.html$", 1),
 "20": ("長野県公式観光サイト Go NAGANO", ["https://db.go-nagano.net/event/", "https://db.go-nagano.net/event/tab_month={Y}-{M}&topics_ext_options_search=1&scope_search_ext_04_from={Y}-{MM}-01&scope_search_ext_02_to={Y}-{MM}-{L}"], r"db\.go-nagano\.net/topics_detail\d+/id=\d+", 1),
 "21": ("岐阜の旅ガイド", ["https://www.kankou-gifu.jp/event/", "auto"], r"/event" + LSC, 12),
 "23": ("Aichi Now（愛知県公式観光サイト）", ["https://aichinow.pref.aichi.jp/events/", "https://aichinow.pref.aichi.jp/events?page={n}"], r"/events/detail/\d+/?$", 12),
 "24": ("観光三重", ["https://www.kankomie.or.jp/event", "https://www.kankomie.or.jp/event?page={n}"], r"kankomie\.or\.jp/event/\d+$", 16),
 "25": ("滋賀・びわ湖観光情報", ["https://www.biwako-visitors.jp/event/", "https://www.biwako-visitors.jp/event/?page={n}"], r"/event/detail/\d+/?$", 14),
 "26": ("京都観光Navi（京都市観光協会）", ["https://ja.kyoto.travel/event/"], r"ja\.kyoto\.travel/event/single\.php\?event_id=\d+$", 1),
 "27": ("OSAKA-INFO（大阪観光局）", ["https://osaka-info.jp/event/article.json"], "", 1),   # 一覧が JSON（src_osaka）
 # 県の公式サイトが使えない・読めない県は、市や地域の観光協会の公式サイトから（コードのうしろに a・b…）
 "07a": ("会津若松観光ナビ", ["https://www.aizukanko.com/event", "https://www.aizukanko.com/event?page={n}"], r"aizukanko\.com/event/\d+$", 6),
 "07b": ("福島市観光ノート", ["https://www.f-kankou.jp/event", "https://www.f-kankou.jp/event/page/{n}"], r"f-kankou\.jp/event/\d+$", 6),
 "07c": ("いわき市観光サイト", ["https://kankou-iwaki.or.jp/event", "https://kankou-iwaki.or.jp/event?page={n}"], r"kankou-iwaki\.or\.jp/event/\d+$", 8),
 "22a": ("浜松・浜名湖だいすきネット", ["https://hamamatsu-daisuki.net/information/event/", "https://hamamatsu-daisuki.net/information/event/page/{n}/"], r"hamamatsu-daisuki\.net/information/\d+/$", 5),
 "22b": ("沼津観光ポータル", ["https://numazukanko.jp/event", "https://numazukanko.jp/event?page={n}"], r"numazukanko\.jp/event/\d+$", 6),
 "22c": ("あたみニュース（熱海市公式観光サイト）", ["https://www.ataminews.gr.jp/event"], r"ataminews\.gr\.jp/event/\d+$", 1),
 "22d": ("伊東観光協会", ["https://itospa.com/event/", "auto"], r"/event/detail_\d+\.html$", 5),
 "03a": ("花巻観光協会", ["https://www.kanko-hanamaki.ne.jp/event/"], r"event_detail\.php\?id=\d+&m=$", 1),
 "05a": ("アキタッチ＋（秋田市観光・イベント情報）", ["https://www.akita-yulala.jp/event", "https://www.akita-yulala.jp/event/page/{n}"], r"akita-yulala\.jp/event/\d+$", 8),
 "19a": ("甲府観光ナビ（甲府市観光協会）", ["https://www.kofu-tourism.com/event/"], r"kofu-tourism\.com/event/index\.php\?p=\d+$", 1),
 "19b": ("富士吉田市観光ガイド", ["https://fujiyoshida.net/event/"], r"fujiyoshida\.net/event/index\.php\?p=\d+$", 1),
 "20a": ("新まつもと物語（松本観光コンベンション協会）", ["https://visitmatsumoto.com/event/", "auto"], r"visitmatsumoto\.com/event" + LSC, 6),
 "20b": ("ながの観光net（ながの観光コンベンションビューロー）", ["https://www.nagano-cvb.or.jp/modules/event/"], r"nagano-cvb\.or\.jp/modules/event/page/\d+$", 1),
 "20c": ("信州上田観光協会", ["https://ueda-kanko.or.jp/event/", "https://ueda-kanko.or.jp/event/page/{n}/"], r"ueda-kanko\.or\.jp/event/(?!page/|feed)[^/&]+/$", 5),
 "29a": ("奈良市観光協会", ["https://narashikanko.or.jp/event/", "auto"], r"narashikanko\.or\.jp/event" + LSC, 8),
 "32b": ("益田市観光協会", ["https://masudashi.com/event/"], r"masudashi\.com/event/event-\d+$", 1),
 "32c": ("安来市観光協会", ["https://yasugi-kankou.com/event/"], r"yasugi-kankou\.com/event/(?!feed)[^/]+/$", 1),
 # 北関東（2026-12-20 ナギサ「北関東も足して」）。栃木県の公式 tochigiji.or.jp は自動では読めない（401）ので市の観光協会から
 "08": ("観光いばらき（茨城県観光物産協会）", ["https://www.ibarakiguide.jp/event.php", "https://www.ibarakiguide.jp/event.php?mode=&page={n}"], r"ibarakiguide\.jp/event\.php\?mode=detail&code=\d+$", 6),
 "08a": ("水戸観光コンベンション協会", ["https://mitokoumon.com/event/"], r"mitokoumon\.com/event/[^/]+/[^/]+/$", 1),
 "09a": ("宇都宮観光ナビ（宇都宮観光コンベンション協会）", ["https://www.utsunomiya-cvb.org/event/", "auto"], r"utsunomiya-cvb\.org/event" + LSC, 8),
 "09b": ("日光旅ナビ（日光市観光協会）", ["https://www.nikko-kankou.org/public/event", "https://www.nikko-kankou.org/public/event?page={n}"], r"nikko-kankou\.org/event/\d+$", 6),
 "10": ("心にググっと観光ぐんま（群馬県公式観光サイト）", ["https://gunma-kanko.jp/events", "https://gunma-kanko.jp/events?page={n}"], r"gunma-kanko\.jp/events/\d+$", 6),
 "10a": ("前橋まるごとガイド（前橋観光コンベンション協会）", ["https://www.maebashi-cvb.com/event"], r"maebashi-cvb\.com/event/\d+$", 1),
 # 2026-12-20 イベントが少ない県（ナギサ「その順で進めて」）。県公式に加えて、市や地域の観光協会
 "11": ("ちょこたび埼玉（埼玉県公式観光サイト）", ["https://chocotabi-saitama.jp/event/", "https://chocotabi-saitama.jp/event/page/{n}/"], r"chocotabi-saitama\.jp/event/\d+/$", 10),
 "11a": ("小江戸川越ウェブ（小江戸川越観光協会）", ["https://koedo.or.jp/event/"], r"koedo\.or\.jp/event/(?!page/|feed)[^/?]+/$", 1),
 "12": ("まるごとe! ちば（千葉県公式観光サイト）", ["https://maruchiba.jp/event/", "auto"], r"/event" + LSC, 14),
 "12a": ("銚子市観光協会", ["https://www.choshikanko.com/event/"], r"choshikanko\.com/event/\d+/$", 1),
 "34a": ("おのなび（尾道観光協会）", ["https://www.ononavi.jp/sightseeing/calendar/", "https://www.ononavi.jp/sightseeing/calendar/index.html?ym={Y}{MM}", "https://www.ononavi.jp/sightseeing/calendar/index2.html?ym={Y}{MM}"], r"ononavi\.jp/sightseeing/calendar/detail\.html\?detail_id=\d+", 1),
 "34b": ("みよし観光まちづくり機構（三次市）", ["https://www.miyoshi-dmo.jp/event", "https://www.miyoshi-dmo.jp/event/page/{n}/"], r"miyoshi-dmo\.jp/event/(?!page/|feed)[^/?]+/$", 4),
 "31b": ("とっとり市観光コンベンション協会", ["https://www.torican.jp/festival/index.html", "auto"], r"torican\.jp/festival" + LSC, 6),
 "03b": ("遠野時間（遠野市観光協会）", ["https://tonojikan.jp/event/"], r"tonojikan\.jp/event/(?!page/|feed)[^/?]+/$", 1),
 "03c": ("きたかみ観光コンベンション協会", ["https://kitakami-kanko.jp/event/"], r"kitakami-kanko\.jp/event/(?!page/|feed)[^/?]+/$", 1),
 "03d": ("宮古観光文化交流協会", ["https://kankou385.jp/news/category/news/", "https://kankou385.jp/news/category/news/page/{n}/"], r"kankou385\.jp/news/20\d\d/\d+/\d+/\d+/$", 3),
 "05b": ("田沢湖・角館観光協会", ["https://tazawako-kakunodate.com/events/"], r"tazawako-kakunodate\.com/events/\d+/$", 1),
 "19c": ("ほくとナビ（北杜市観光協会）", ["https://www.hokuto-kanko.jp/event/", "https://www.hokuto-kanko.jp/event/page/{n}/"], r"hokuto-kanko\.jp/event/event-\d+/$", 4),
 "19d": ("山中湖観光協会", ["https://lake-yamanakako.com/event"], r"lake-yamanakako\.com/event/\d+$", 1),
 "19e": ("笛吹市観光物産連盟", ["https://www.fuefuki-kanko.jp/event/"], r"fuefuki-kanko\.jp/event/\d+/$", 1),
 "32d": ("おおだ観光ナビ（大田市観光協会）", ["https://www.ginzan-wm.jp/events_ooda/"], r"ginzan-wm\.jp/events_post/[^/?]+/$", 1),
 "37a": ("丸亀市観光協会", ["https://www.love-marugame.jp/event"], r"love-marugame\.jp/event/\d+$", 1),
 "39a": ("四万十市観光協会", ["https://www.shimanto-kankou.com/news/latest-event/", "https://www.shimanto-kankou.com/news/latest-event/page/{n}"], r"shimanto-kankou\.com/news/[^/?]+\.html$", 3),
 "43a": ("熊本市観光ガイド", ["https://kumamoto-guide.jp/events/"], r"kumamoto-guide\.jp/events/detail/\d+$", 1),
 "43b": ("阿蘇市観光協会", ["https://www.asocity-kanko.jp/category/event/"], r"asocity-kanko\.jp/20\d\d/\d+/\d+/\d+/$", 1),
 "43c": ("天草宝島観光協会", ["https://www.t-island.jp/event", "https://www.t-island.jp/event?y={Y}&m={M}"], r"t-island\.jp/event/\d+$", 1),
 "44a": ("別府たび（別府市観光協会）", ["https://beppu-tourism.com/event", "https://beppu-tourism.com/event/?ym={Y}{MM}"], r"beppu-tourism\.com/event/\d+/$", 1),
 "44b": ("大分市観光協会", ["https://www.oishiimati-oita.jp/event"], r"oishiimati-oita\.jp/event/\d+$", 1),
 "44c": ("おいでひた（日田市観光協会）", ["https://oidehita.com/archives/category/events"], r"oidehita\.com/archives/\d+$", 1),
 "34c": ("くれトリップ（呉観光協会）", ["https://kure-trip.jp/events"], r"kure-trip\.jp/events/\d+$", 1),
 "34d": ("庄原観光ナビ（庄原観光推進機構）", ["https://www.shobara-info.com/event/133", "https://www.shobara-info.com/"], r"shobara-info\.com/event/\d+$", 2),
 "34e": ("竹原市観光協会", ["https://www.takeharakankou.jp/event/", "https://www.takeharakankou.jp/event/page/{n}/"], r"takeharakankou\.jp/event/\d+/$", 4),
 "05c": ("由利本荘市観光協会", ["https://yurihonjo-kanko.jp/event/"], r"yurihonjo-kanko\.jp/event/(?!page/|feed)[^/?]+/$", 1),
 "32e": ("津和野町観光協会", ["https://tsuwano-kanko.net/", "https://tsuwano-kanko.net/category/%e3%82%a4%e3%83%99%e3%83%b3%e3%83%88/"], r"tsuwano-kanko\.net/xo_event/[^/?]+/$", 2),
 "32f": ("島根県芸術文化センター グラントワ", ["https://www.grandtoit.jp/theater/events/", "https://www.grandtoit.jp/muthea/events/"], r"grandtoit\.jp/(?:theater|muthea)/event/[^/?]+/$", 2),
 "19f": ("都留市観光協会", ["https://tsurukankou.jp/info/", "https://tsurukankou.jp/info/page/{n}/"], r"tsurukankou\.jp/news/\d+/$", 2),
 "03f": ("さんりく旅しるべ（三陸ＤＭＯセンター）", ["https://sanriku-travel.jp/know/event_info", "https://sanriku-travel.jp/know/event_info?p_year={Y}&p_month={MM}"], r"sanriku-travel\.jp/archive/p\d+$", 1),
 "31a": ("とっとり旅（鳥取県観光連盟）", ["https://www.tottori-guide.jp/"], r"tottori-guide\.jp/\d+/\d+\.html$", 1),
 "32a": ("出雲観光ガイド（出雲観光協会）", ["https://izumo-kankou.gr.jp/event"], r"izumo-kankou\.gr\.jp/(?:event/)?\d+$", 1),
 "28": ("兵庫県公式観光サイト 兵庫観光ナビ", ["https://www.hyogo-tourism.jp/event/", "auto"], r"/event" + LSC, 14),
 "29": ("あをによし なら旅ネット（奈良県ビジターズビューロー）", ["https://yamatoji.nara-kankou.or.jp/003events/"], r"nara-kankou\.or\.jp/.+/event/[0-9a-z]+/$", 1),
 "30": ("和歌山県公式観光サイト", ["https://www.wakayama-kanko.or.jp/events/", "auto"], r"/events" + LSC, 12),
 "33": ("岡山観光WEB", ["https://www.okayama-kanko.jp/event/", "auto"], r"/event" + LSC, 12),
 "34": ("Dive! Hiroshima（広島県公式観光サイト）", ["https://dive-hiroshima.com/events/"], r"dive-hiroshima\.com/events/events-\d+/$", 1),
 "35": ("おいでませ山口へ（山口県観光連盟）", ["https://yamaguchi-tourism.jp/event/", "auto"], r"/event" + LSC, 12),
 "36": ("阿波ナビ（徳島県観光情報サイト）", ["https://www.awanavi.jp/event", "https://www.awanavi.jp/event/page/{n}"], r"awanavi\.jp/archives/event/\d+/?$", 20),
 "37": ("うどん県旅ネット（香川県観光協会）", ["https://www.my-kagawa.jp/event/list", "https://www.my-kagawa.jp/event/list/page:{n}"], r"my-kagawa\.jp/event/\d+$", 10),
 "38": ("いよ観ネット（愛媛県観光物産協会）", ["https://www.iyokannet.jp/event", "https://www.iyokannet.jp/event?page={n}"], r"iyokannet\.jp/event/\d+$", 12),
 "39": ("こうち旅ネット（高知県観光コンベンション協会）", ["https://kochi-tabi.jp/search_event.html", "https://kochi-tabi.jp/search_event.html?page={n}"], r"/search_event\.html\?id=\d+$", 12),
 "40": ("クロスロードふくおか（福岡県観光連盟）", ["https://www.crossroadfukuoka.jp/event", "https://www.crossroadfukuoka.jp/event?page={n}"], r"crossroadfukuoka\.jp/event/\d+$", 14),
 "41": ("あそぼーさが（佐賀県観光連盟）", ["https://www.asobo-saga.jp/events/list", "https://www.asobo-saga.jp/events/list?page={n}"], r"/events/detail/[-0-9a-f]{36}$", 12),
 "42": ("ながさき旅ネット（長崎県観光連盟）", ["https://www.nagasaki-tabinet.com/event", "https://www.nagasaki-tabinet.com/event?page={n}"], r"nagasaki-tabinet\.com/event/\d+$", 14),
 "43": ("もっと、もーっと！くまもっと。（熊本県観光連盟）", ["https://kumamoto.guide/events/", "https://kumamoto.guide/events?page={n}"], r"kumamoto\.guide/events/detail/\d+$", 10),
 "44": ("日本一のおんせん県 大分県の観光情報", ["https://www.visit-oita.jp/events/", "https://www.visit-oita.jp/events/index/page:{n}"], r"visit-oita\.jp/events/detail/\d+$", 12),
 "45": ("みやざき観光ナビ", ["https://www.kanko-miyazaki.jp/event", "https://www.kanko-miyazaki.jp/event?page={n}"], r"kanko-miyazaki\.jp/event/\d+$", 18),
 "46": ("かごしまの旅（鹿児島県観光連盟）", ["https://www.kagoshima-kankou.com/event", "https://www.kagoshima-kankou.com/event?page={n}"], r"kagoshima-kankou\.com/event/\d+$", 16),
 "47": ("おきなわ物語（沖縄観光コンベンションビューロー）", ["https://www.okinawastory.jp/event", "https://www.okinawastory.jp/event?page={n}"], r"okinawastory\.jp/event/\d+$", 12),
 # 2026-12-21 人口のわりにイベントが少ない県・大きな市（ナギサ「大都市以外のイベントとかもちょい弱めだよね」）
 # 札幌 sapporo.travel・神戸 feel-kobe.jp は robots.txt で Claude を断っているので足さないこと
 "14": ("神奈川県観光協会 観光かながわNOW", ["https://www.kanagawa-kankou.or.jp/event", "https://www.kanagawa-kankou.or.jp/event?page={n}"], r"kanagawa-kankou\.or\.jp/event/\d+$", 14),
 "14a": ("横浜市観光情報 Yokohama Official Visitors' Guide", ["https://www.welcome.city.yokohama.jp/eventinfo/", "https://www.welcome.city.yokohama.jp/eventinfo/?page={n}"], r"eventinfo/ev_detail\.php\?bid=yw\d+$", 10),
 "14b": ("鎌倉市観光協会", ["https://www.trip-kamakura.com/event/"], r"trip-kamakura\.com/event/detail\.php\?id=\d+$", 1),
 "14c": ("川崎市観光協会", ["https://www.k-kankou.jp/event/"], r"k-kankou\.jp/event/detail\.html\?CN=\d+$", 1),
 "01b": ("はこぶら（函館市公式観光情報）", ["https://www.hakobura.jp/events", "https://www.hakobura.jp/events?page={n}"], r"hakobura\.jp/events/\d+$", 6),
 "28b": ("姫路観光なび（姫路観光コンベンションビューロー）", ["https://www.himeji-kanko.jp/event/", "https://www.himeji-kanko.jp/event/page/{n}"], r"himeji-kanko\.jp/event/\d+/$", 5),
 "22": ("静岡県観光情報 ハローナビしずおか（静岡県観光協会）", ["https://www.visit-shizuoka.com/event/", "auto"], r"/event" + LSC, 12),
 "04a": ("せんだい旅日和（仙台観光国際協会）", ["https://www.sentabi.jp/events", "https://www.sentabi.jp/events?page={n}"], r"sentabi\.jp/events/\d+$", 8),
 "13a": ("東京国際フォーラム", ["https://www.t-i-forum.co.jp/visitors/event/", "https://www.t-i-forum.co.jp/visitors/event/?year={Y}&month={M}"], r"t-i-forum\.co\.jp/visitors/event/detail\.html\?id=[\w-]+$", 1),
 "13b": ("江東区観光協会", ["https://koto-kanko.jp/event/", "https://koto-kanko.jp/event/?page={n}"], r"koto-kanko\.jp/event/detail\.php\?eid=\d+$", 8),
 "13c": ("八王子観光コンベンション協会", ["https://www.hkc.or.jp/event/"], r"hkc\.or\.jp/event/detail\.php\?id=\d+$", 1),
 # 2026-12-21 ナギサ「東京もまだまだ足りてない」：東京の区・市の観光協会（gotokyo.org のリンク集から tools/find_event_sites.py で試し読み）
 "13d": ("千代田区観光協会", ["https://visit-chiyoda.tokyo/app/event"], r"visit-chiyoda\.tokyo/app/event/detail/\d+$", 1),
 "13e": ("中央区観光協会", ["https://www.chuo-kanko.or.jp/blogs/event"], r"chuo-kanko\.or\.jp/blogs/event/\d+$", 1),
 "13f": ("新宿観光振興協会", ["https://www.kanko-shinjuku.jp/event/-/index.html"], r"kanko-shinjuku\.jp/event/-/article_\d+\.html$", 1),
 "13g": ("文京区観光協会", ["https://b-kanko.jp/festival"], r"b-kanko\.jp/event/\d+$", 1),
 "13h": ("しながわ観光協会", ["https://shinagawa-kanko.or.jp/event/"], r"shinagawa-kanko\.or\.jp/event/[^/?#]+/$", 1),
 "13i": ("大田観光協会", ["https://www.o-2.jp/event/"], r"o-2\.jp/event/[^/?#]+/$", 1),
 "13j": ("世田谷まちなか観光交流協会", ["https://www.kanko-setagaya.jp/event/"], r"kanko-setagaya\.jp/event/\d+$", 1),
 "13k": ("板橋区観光協会", ["https://itabashi-kanko.jp/event/"], r"itabashi-kanko\.jp/event/detail\?id=\d+$", 1),
 "13l": ("ねりま観光センター", ["https://www.nerimakanko.jp/event/"], r"nerimakanko\.jp/event/detail\.php\?event_id=e\d+$", 1),
 "13m": ("立川観光協会", ["https://tokyo-tachikawa.org/event/"], r"tokyo-tachikawa\.org/event/\d+/$", 1),
 "13n": ("武蔵野市観光機構", ["https://musashino-kanko.com/musashino-event/"], r"musashino-kanko\.com/musashino-event/[^/?#]+/$", 1),
 "13o": ("青梅市観光協会", ["https://www.omekanko.gr.jp/"], r"omekanko\.gr\.jp/event/\d+/$", 1),
 # 2026-12-21 ナギサ「全国の観光地を順番に攻めてこう。鎌倉・箱根・軽井沢・宮古島・佐渡島とか」（宮古島・佐渡〔営業のお知らせだけ〕・滝川〔日付の読み違い〕は外した）・北海道の市町村の観光協会（visit-hokkaido.jp のリンク集から）
 "14e": ("箱根町観光協会", ["https://www.hakone.or.jp/22?gana=event"], r"hakone\.or\.jp/\d+\?gana=event$", 1),
 "20d": ("軽井沢観光協会", ["https://karuizawa-kankokyokai.jp/event/"], r"karuizawa-kankokyokai\.jp/event/\d+/$", 1),
 "01c": ("えべつ観光協会", ["https://www.ebetsu-kanko.jp/info/event.html"], r"ebetsu-kanko\.jp/archives/event_info/\d+\.html$", 1),
 "01e": ("砂川観光協会", ["https://sunagawa-kankou.com/"], r"sunagawa-kankou\.com/event/\d+/$", 1),
 "01f": ("倶知安観光協会", ["https://niseko.co.jp/events/"], r"niseko\.co\.jp/events/[^/?#]+/$", 1),
 "01g": ("稚内観光協会", ["https://www.north-hokkaido.com/event/index.html"], r"north-hokkaido\.com/event/detail_\d+\.html$", 1),
 "01h": ("北見市観光協会", ["https://kitamikanko.jp/"], r"kitamikanko\.jp/information/\d+/$", 1),
 "01i": ("阿寒観光協会まちづくり推進機構", ["http://ja.kushiro-lakeakan.com/"], r"kushiro-lakeakan\.com/things_to_do/\d+/$", 1),
 "27b": ("箕面市観光協会", ["https://minohkankou.net/"], r"minohkankou\.net/seasonalinfo/\d+/$", 1),
 "27c": ("泉南市観光協会", ["https://welcome-sennan.com/events"], r"welcome-sennan\.com/events/[^/?#]+$", 1),
 "27d": ("大阪市（イベントのお知らせ）", ["https://www.city.osaka.lg.jp/event/category/3027-1-0-0-0-0-0-0-0-0.html"], r"city\.osaka\.lg\.jp/(?!main/)[a-z_]+/page/\d+\.html$", 1),     # 2026-12-21 大阪の公園・施設20か所は取れず（梅田スカイビル1件のみ）、市の一覧を足した
 # 2026-12-21 ナギサ「イベントなら群馬・埼玉・茨城…次はここお願い」：3県の動物園・美術館・博物館など（市町村の観光協会・市役所のサイトはほとんど取れなかった）
 "10b": ("群馬県立館林美術館", ["https://gmat.pref.gunma.jp/event/ev/"], r"gmat\.pref\.gunma\.jp/event/ev/\d+/$", 1),
 "10d": ("片品村観光協会", ["https://oze-katashina.info/event/"], r"oze-katashina\.info/event/\d+/$", 1),
 "10e": ("前橋文学館", ["https://www.maebashibungakukan.jp/"], r"maebashibungakukan\.jp/kikaku/\d+\.html$", 1),     # 群馬はほかに県の美術館・博物館・会館20か所を試したが取れず。観光ぐんま自体も載っている催しが3件だけ
 "11b": ("埼玉県こども動物自然公園", ["https://www.parks.or.jp/sczoo/event/"], r"parks\.or\.jp/sczoo/event/\d+/\d+\.html$", 1),
 # 2026-12-22 ナギサ「イベントは群馬・静岡・大阪・北海道・兵庫…が薄い。強化して」
 "22e": ("グランシップ", ["https://www.granship.or.jp/visitors/"], r"www\.granship\.or\.jp/visitors/event/detail\.php\?id=\d+$", 1),
 "27e": ("天王寺動物園", ["https://www.tennojizoo.jp/"], r"www\.tennojizoo\.jp/event\-info/\d+/$", 1),
 "27f": ("万博記念公園", ["https://www.expo70-park.jp/events/during-events"], r"www\.expo\d+\-park\.jp/event/\d+/$", 1),
 "27g": ("花博記念公園鶴見緑地", ["https://www.tsurumi-ryokuchi.jp/events"], r"www\.tsurumi\-ryokuchi\.jp/events/\d+/$", 1),
 "01k": ("札幌芸術の森", ["https://artpark.or.jp/"], r"artpark\.or\.jp/tenrankai\-event/[^/?#]+/$", 1),
 "01l": ("サッポロファクトリー", ["https://sapporofactory.jp/event/"], r"sapporofactory\.jp/event/detail/\d+$", 1),
 "01m": ("札幌市青少年科学館", ["https://www.ssc.slp.or.jp/"], r"www\.ssc\.slp\.or\.jp/event/single/\d+$", 1),
 "28d": ("神戸須磨シーワールド", ["https://www.kobesuma-seaworld.jp/"], r"www\.kobesuma\-seaworld\.jp/guide/event/\d+/$", 1),
 "11d": ("ムーミンバレーパーク", ["https://metsa-hanno.com/"], r"metsa-hanno\.com/event/\d+/$", 1),
 "11e": ("東武動物公園", ["https://www.tobuzoo.com/event/"], r"tobuzoo\.com/event/\d+\.html$", 1),
 "08b": ("つくばエキスポセンター", ["https://www.expocenter.or.jp/event/list/"], r"expocenter\.or\.jp/event/detail/id=\d+\?prev_url=eventlist$", 1),
 "08c": ("茨城県近代美術館", ["https://www.modernart.museum.ibk.ed.jp/viewer/genre.html?id=3"], r"modernart\.museum\.ibk\.ed\.jp/viewer/info\.html\?id=\d+$", 1),
 "08d": ("茨城県陶芸美術館", ["https://www.tougei.museum.ibk.ed.jp/"], r"tougei\.museum\.ibk\.ed\.jp/viewer/info\.html\?id=\d+$", 1),
 # 2026-12-21 有名な観光地の観光協会（高山・金沢・伊勢志摩・犬山・野沢温泉・宮島）。会津若松・伊勢市・下呂・草津・伊香保・白川郷・倉敷・有馬・城崎・屋久島などは試したが、県のサイトと全部重なるか日付が読めず外した
 "24a": ("伊勢志摩観光コンベンション機構", ["https://www.iseshima-kanko.jp/event"], r"iseshima-kanko\.jp/event/\d+$", 1),
 "21a": ("飛騨高山観光コンベンション協会", ["https://www.hidatakayama.or.jp/event/index.html"], r"hidatakayama\.or\.jp/event/detail_\d+\.html$", 1),
 "17a": ("金沢市観光協会", ["https://www.kanazawa-kankoukyoukai.or.jp/event/index.html"], r"kanazawa-kankoukyoukai\.or\.jp/event/detail_\d+\.html$", 1),
 "34f": ("宮島観光協会", ["https://www.miyajima.or.jp/"], r"miyajima\.or\.jp/event/[^/?#]+$", 1),
 "23a": ("犬山市観光協会", ["https://inuyama.gr.jp/event/"], r"inuyama\.gr\.jp/event/detail/\d+/$", 1),
 "20e": ("野沢温泉観光協会", ["https://nozawakanko.jp/event/"], r"nozawakanko\.jp/event/event-\d+/$", 1),
 "11c": ("さいたま観光国際協会", ["https://visitsaitamacity.jp/events"], r"visitsaitamacity\.jp/events/\d+(?:\?from=index)?$", 1),
 "27a": ("堺観光コンベンション協会", ["https://www.sakai-tcb.or.jp/event", "https://www.sakai-tcb.or.jp/event?page={n}"], r"sakai-tcb\.or\.jp/event/detail/\d+$", 6),
 "28c": ("西宮観光協会", ["https://nishinomiya-kanko.jp/event/", "https://nishinomiya-kanko.jp/event/?paged={n}"], r"nishinomiya-kanko\.jp/event/\d+/$", 5),
 # 2026-12-23 ナギサ「どんどん新しいところを増やしていこう。薄いところを」：群馬・栃木・熊本・京都・兵庫・大阪・静岡・埼玉・広島の劇場・美術館・科学館・公園
 "10c": ("群馬県立近代美術館", ["https://mmag.pref.gunma.jp/event"], r"mmag\.pref\.gunma\.jp/event/event-\d+$", 1),
 "10f": ("群馬県立歴史博物館", ["https://grekisi.pref.gunma.jp/exhibition/history/"], r"grekisi\.pref\.gunma\.jp/event/\d+/$", 1),
 "10g": ("群馬県立自然史博物館", ["https://www.gmnh.pref.gunma.jp/event/"], r"gmnh\.pref\.gunma\.jp/event/id\d+/$", 1),
 "10h": ("ぐんまフラワーパーク", ["https://www.flower-park.jp/activity"], r"flower-park\.jp/activity/[^/?#]+/$", 1),
 "09c": ("栃木県総合文化センター", ["https://www.sobun-tochigi.jp/event.html"], r"sobun-tochigi\.jp/\d+\.html$", 1),
 "09d": ("栃木県立美術館", ["https://www.art.pref.tochigi.lg.jp/exhibition/index.html"], r"art\.pref\.tochigi\.lg\.jp/exhibition/t\d+/index\.html$", 1),
 "09e": ("那須塩原市観光局", ["https://nasushiobara-kanko.jp/events/"], r"nasushiobara-kanko\.jp/events/\d+/$", 1),
 "09f": ("佐野市観光協会", ["https://sano-kankokk.jp/"], r"sano-kankokk\.jp/\?p=\d+$", 1),
 "09g": ("那須ハイランドパーク", ["https://www.nasuhai.co.jp/event/"], r"nasuhai\.co\.jp/hotnews/\d+/$", 1),
 "43d": ("グランメッセ熊本", ["https://www.grandmesse.jp/dynamic/hpkiji/pub/calendar.aspx?c_id=3&class_id=3"], r"grandmesse\.jp/dynamic/hpkiji/pub/detail\.aspx\?c_id=3&id=\d+&class_set_id=1&class_id=\d+$", 1),
 "43e": ("湯前まんが美術館", ["https://yunomae-manga.com/"], r"yunomae-manga\.com/kiji\d+/index\.html$", 1),
 "26a": ("京都市京セラ美術館", ["https://kyotocity-kyocera.museum/exhibition"], r"kyotocity-kyocera\.museum/exhibition/\d+-\d+$", 1),
 "26b": ("海の京都（海の京都DMO）", ["https://www.uminokyoto.jp/event/"], r"uminokyoto\.jp/event/detail\.php\?eid=\d+$", 1),
 "26c": ("お茶の京都（お茶の京都DMO）", ["https://ochanokyoto.jp/event/"], r"ochanokyoto\.jp/event/detail\.php\?eid=\d+$", 1),
 "26d": ("福田美術館", ["https://fukuda-art-museum.jp/category/event-info"], r"fukuda-art-museum\.jp/info/\d+$", 1),
 "26e": ("細見美術館", ["http://www.emuseum.or.jp/exhibition/index.html"], r"emuseum\.or\.jp/exhibition/[^/?#]+$", 1),
 "26f": ("京都芸術センター", ["https://www.kac.or.jp/"], r"kac\.or\.jp/events/\d+/$", 1),
 "26g": ("京都水族館", ["https://www.kyoto-aquarium.com/"], r"kyoto-aquarium\.com/event/[^/?#]+/$", 1),
 "26h": ("京都国際マンガミュージアム", ["https://kyotomm.jp/"], r"kyotomm\.jp/ee/[^/?#]+/$", 1),
 "28a": ("兵庫県立美術館", ["https://www.artm.pref.hyogo.jp/"], r"artm\.pref\.hyogo\.jp/temp_news/\d+\.html$", 1),
 "28e": ("兵庫県立芸術文化センター", ["https://www1.gcenter-hyogo.jp/contents_parts/ConcertCalendar.aspx", "https://www1.gcenter-hyogo.jp/contents_parts/ConcertCalendar.aspx?md=0&ge=&ho=0&y={Y}&m={M}&"], r"www1\.gcenter-hyogo\.jp/contents_parts/ConcertDetail\.aspx\?kid=\d+&sid=\d+$", 1),
 "28f": ("神戸布引ハーブ園", ["https://www.kobeherb.com/"], r"kobeherb\.com/topics/\d+$", 1),
 "27h": ("大阪市立美術館", ["https://www.osaka-art-museum.jp/planned_exhibition"], r"osaka-art-museum\.jp/planned_exhibition/[^/?#]+$", 1),
 "27i": ("フェスティバルホール", ["https://www.festivalhall.jp/"], r"festivalhall\.jp/events/\d+/$", 1),
 "27j": ("フェニーチェ堺", ["https://www.fenice-sacay.jp/event/"], r"fenice-sacay\.jp/event/\d+/$", 1),
 "22f": ("はままつフラワーパーク", ["https://e-flowerpark.com/news/category/event/"], r"e-flowerpark\.com/news/event/\d+/$", 1),
 "22g": ("ふじのくに地球環境史ミュージアム", ["https://www.fujimu100.jp/event/function/"], r"fujimu100\.jp/event/\d+/$", 1),
 "22h": ("三島市観光協会", ["https://www.mishima-kankou.com/event/"], r"mishima-kankou\.com/event/\d+/$", 1),
 "22j": ("エコパ（小笠山総合運動公園）", ["https://www.ecopa.jp/event_list/"], r"ecopa\.jp/event_list/detail/\d+$", 1),
 "11f": ("所沢航空記念公園", ["https://www.parks.or.jp/tokorozawa-kokuu/event/"], r"parks\.or\.jp/tokorozawa-kokuu/event/\d+/\d+\.html$", 1),
 "11g": ("所沢市民文化センターミューズ", ["https://www.muse-tokorozawa.or.jp/"], r"muse-tokorozawa\.or\.jp/event/detail/\d+/$", 1),
 "11h": ("ウェスタ川越", ["https://www.westa-kawagoe.jp/"], r"westa-kawagoe\.jp/event/detail\.html\?id=\d+$", 1),
 "11i": ("川越市立美術館", ["https://www.city.kawagoe.saitama.jp/artmuseum/a-event/index.html"], r"city\.kawagoe\.saitama\.jp/artmuseum/a-event/\d+/\d+\.html$", 1),
 "11j": ("行田おもてなし観光局", ["https://www.gyoda-kankoukyoukai.jp/"], r"gyoda-kankoukyoukai\.jp/\d+$", 1),
 "11k": ("川口総合文化センター リリア", ["https://www.lilia.or.jp/sponsor"], r"lilia\.or\.jp/event/\d+$", 1),
 "11l": ("角川武蔵野ミュージアム", ["https://kadcul.com/"], r"kadcul\.com/event/\d+$", 1),
 "11m": ("ソニックシティ", ["https://www.sonic-city.or.jp/event.html"], r"sonic-city\.or\.jp/media/\d+$", 1),
 "34g": ("東広島芸術文化ホール くらら", ["https://kurara-hall.jp/event/"], r"kurara-hall\.jp/event/[^/?#]+/$", 1),
 "34h": ("広島市こども文化科学館", ["https://www.pyonta.city.hiroshima.jp/starrysky/schedule/"], r"pyonta\.city\.hiroshima\.jp/event_guide/list/detail\?id=\d+$", 1),
 "34i": ("広島市現代美術館", ["https://www.hiroshima-moca.jp/event_list/"], r"hiroshima-moca\.jp/event/\d+$", 1),
 # 2026-12-23 つづき：北海道・宮城・滋賀・山梨・高知・長崎・鹿児島など（100万人あたり20〜25件だった県）
 "01a": ("札幌市民交流プラザ（SCARTS）", ["https://www.sapporo-community-plaza.jp/event_scarts.php"], r"sapporo-community-plaza\.jp/event_scarts\.php\?num=\d+$", 1),
 "01d": ("北海道博物館", ["https://www.hm.pref.hokkaido.lg.jp/event"], r"hm\.pref\.hokkaido\.lg\.jp/event/\d+/$", 1),
 "01j": ("国営滝野すずらん丘陵公園", ["https://takinopark.com/event/"], r"takinopark\.com/event/[^/?#]+/$", 1),
 "01n": ("札幌市円山動物園", ["https://www.city.sapporo.jp/cgi-bin/event_cal_multi/calendar.cgi?type=1&site_category=1&siteid=1"], r"city\.sapporo\.jp/zoo/s\d+/\d+\.html$", 1),
 "03e": ("小岩井農場 まきば園", ["https://www.koiwaifarm.com/"], r"koiwaifarm\.com/event/[^/?#]+/$", 1),
 "04b": ("宮城県美術館", ["https://www.pref.miyagi.jp/site/mmoa/"], r"pref\.miyagi\.jp/site/mmoa/[^/?#]+$", 1),
 "04c": ("東京エレクトロンホール宮城", ["https://miyagi-hall.jp/event"], r"miyagi-hall\.jp/events/\d+/$", 1),
 "04d": ("仙台市科学館", ["https://www.kagakukan.sendai-c.ed.jp/guide/sintenji/"], r"kagakukan\.sendai-c\.ed\.jp/event_/\d+/$", 1),
 "04e": ("八木山動物公園", ["https://www.city.sendai.jp/zoo/event/index.html"], r"city\.sendai\.jp/zoo/event/day/\w+\.html$", 1),
 "19g": ("YCC県民文化ホール", ["https://www.yamanashi-kbh.jp/visitors/event-calendar/"], r"yamanashi-kbh\.jp/visitors/event-calendar/\d+/$", 1),
 "19h": ("萌木の村", ["https://www.moeginomura.co.jp/event/"], r"moeginomura\.co\.jp/event/detail/[^/?#]+/$", 1),
 "25a": ("滋賀県立美術館", ["https://www.shigamuseum.jp/exhibitions/"], r"shigamuseum\.jp/exhibitions/\d+/$", 1),
 "25b": ("長浜・米原を楽しむ観光情報サイト", ["https://kitabiwako.jp/"], r"kitabiwako\.jp/event/event_\d+$", 1),
 "25c": ("近江八幡観光物産協会", ["https://www.omi8.com/event/index.html"], r"omi8\.com/event/detail_\d+\.html$", 1),
 "25d": ("ブルーメの丘", ["https://www.blumenooka.jp/attraction/"], r"blumenooka\.jp/post-\d+/$", 1),
 "37b": ("四国水族館", ["https://shikoku-aquarium.jp/"], r"shikoku-aquarium\.jp/news/archive/\d+/$", 1),
 "38a": ("愛媛県立とべ動物園", ["https://www.tobezoo.com/event/"], r"tobezoo\.com/info/[^/?#]+$", 1),
 "39b": ("高知県立牧野植物園", ["https://www.makino.or.jp/event/list.php?cat_id=1"], r"makino\.or\.jp/event/detail\.php\?id=\d+$", 1),
 "39c": ("のいち動物公園", ["https://noichizoo.or.jp/event/"], r"noichizoo\.or\.jp/event/entry-\d+\.html$", 1),
 "42a": ("長崎県美術館", ["https://www.nagasaki-museum.jp/event"], r"nagasaki-museum\.jp/archives/event_post/\d+$", 1),
 "42b": ("佐世保観光情報センター", ["https://www.sasebo99.com/"], r"sasebo99\.com/event/\d+$", 1),
 "42c": ("長崎スタジアムシティ", ["https://www.nagasakistadiumcity.com/event/"], r"nagasakistadiumcity\.com/event/\d+/$", 1),
 "43f": ("熊本県立美術館", ["https://www.pref.kumamoto.jp/site/museum/"], r"pref\.kumamoto\.jp/site/museum/\d+\.html$", 1),
 "46a": ("宝山ホール", ["https://www.houzanhall.com/event/"], r"houzanhall\.com/event/\d+/$", 1),
 "46b": ("かごしま市観光ナビ", ["https://www.kagoshima-yokanavi.jp/event"], r"kagoshima-yokanavi\.jp/event/\d+$", 1),
 "46c": ("黎明館", ["https://www.pref.kagoshima.jp/reimeikan/"], r"pref\.kagoshima\.jp/reimeikan/[^/?#]+$", 1),
 "22i": ("三島市民文化会館 ゆうゆうホール", ["https://www.mishima-youyouhall.com/event/event.php"], r"mishima-youyouhall\.com/event/\d+/\d+\.php$", 1),
 "22k": ("浜松科学館 みらいーら", ["https://www.mirai-ra.jp/"], r"mirai-ra\.jp/event/\d+/$", 1),
 "22l": ("静岡ホビースクエア", ["https://www.hobbysquare.jp/archives/category/event"], r"hobbysquare\.jp/archives/\d+$", 1),
 "22m": ("駿府城公園", ["https://sumpu-castlepark.com/info/"], r"sumpu-castlepark\.com/info/archives/\d+$", 1),
 "22n": ("佐野美術館", ["https://sanobi.or.jp/"], r"sanobi\.or\.jp/information/[^/?#]+/$", 1),
 "27k": ("住友生命いずみホール", ["https://www.izumihall.jp/schedule-oc"], r"izumihall\.jp/schedule/\d+$", 1),
 "27l": ("豊中市立文化芸術センター", ["https://www.toyonaka-hall.jp/event/"], r"toyonaka-hall\.jp/event/event-\d+/$", 1),
 "27m": ("吹田市文化会館 メイシアター", ["https://maytheater.jp/schedule/"], r"maytheater\.jp/event/\d+/event-\d+/$", 1),
 "27n": ("サンケイホールブリーゼ", ["https://www.sankeihallbreeze.com/schedule/"], r"sankeihallbreeze\.com/schedule/\d+/\d+/$", 1),
 "27o": ("あべのハルカス美術館", ["https://www.aham.jp/"], r"aham\.jp/exhibition/future/[^/?#]+/$", 1),
 "43g": ("上天草市観光（天草四郎観光協会）", ["https://kami-amakusa.jp/archives/category/event"], r"kami-amakusa\.jp/archives/\d+$", 1),
 "38b": ("あかがねミュージアム", ["https://akaganemuseum.jp/event_calendar/"], r"akaganemuseum\.jp/events/mec-events-\d+$", 1),
 "38c": ("松山市立子規記念博物館", ["https://shiki-museum.com/event/"], r"shiki-museum\.com/event/\d+/$", 1),
 "11n": ("越谷コミュニティセンター サンシティホール", ["https://suncityhall.jp/event-list1"], r"suncityhall\.jp/k-ev/\d+$", 1),
 "11p": ("さいたま市大宮盆栽美術館", ["https://www.bonsai-art-museum.jp/event_cal/"], r"bonsai-art-museum\.jp/ja/exhibition/exhibition-\d+/$", 1),
}

# 市の観光協会など、その市町村の中のイベントだけを載せているサイト
HALL = {"22i", "27k", "27l", "27m", "27n", "11n", "46a", "19g", "11h", "11g", "27i", "28e", "27j", "04c", "11k", "34g", "09c", "11m"}      # 劇場・ホール。種類が決まらない催しは「ライブ」にする
LIMIT = {"39c": 60}      # 何年も前の催しまで並ぶ一覧は、新しい順の先頭だけ
FAC = {"22i": "三島市民文化会館 ゆうゆうホール", "22k": "浜松科学館 みらいーら", "22l": "静岡ホビースクエア", "22m": "駿府城公園", "22n": "佐野美術館", "27k": "住友生命いずみホール", "27l": "豊中市立文化芸術センター", "27m": "吹田市文化会館 メイシアター", "27n": "サンケイホールブリーゼ", "27o": "あべのハルカス美術館", "38b": "あかがねミュージアム", "38c": "松山市立子規記念博物館", "11n": "越谷コミュニティセンター サンシティホール", "11p": "さいたま市大宮盆栽美術館", "01a": "札幌市民交流プラザ（SCARTS）", "01d": "北海道博物館", "01j": "国営滝野すずらん丘陵公園", "01n": "札幌市円山動物園", "03e": "小岩井農場 まきば園", "04b": "宮城県美術館", "04c": "東京エレクトロンホール宮城", "04d": "仙台市科学館", "04e": "八木山動物公園", "19g": "YCC県民文化ホール", "19h": "萌木の村", "25a": "滋賀県立美術館", "25d": "ブルーメの丘", "37b": "四国水族館", "38a": "愛媛県立とべ動物園", "39b": "高知県立牧野植物園", "39c": "のいち動物公園", "42a": "長崎県美術館", "42c": "長崎スタジアムシティ", "43f": "熊本県立美術館", "46a": "宝山ホール", "46c": "黎明館", "10c": "群馬県立近代美術館", "10f": "群馬県立歴史博物館", "10g": "群馬県立自然史博物館", "10h": "ぐんまフラワーパーク", "09c": "栃木県総合文化センター", "09d": "栃木県立美術館", "09g": "那須ハイランドパーク", "43d": "グランメッセ熊本", "43e": "湯前まんが美術館", "26a": "京都市京セラ美術館", "26d": "福田美術館", "26e": "細見美術館", "26f": "京都芸術センター", "26g": "京都水族館", "26h": "京都国際マンガミュージアム", "28a": "兵庫県立美術館", "28e": "兵庫県立芸術文化センター", "28f": "神戸布引ハーブ園", "27h": "大阪市立美術館", "27i": "フェスティバルホール", "27j": "フェニーチェ堺", "22f": "はままつフラワーパーク", "22g": "ふじのくに地球環境史ミュージアム", "11f": "所沢航空記念公園", "11g": "所沢市民文化センターミューズ", "11h": "ウェスタ川越", "11i": "川越市立美術館", "11k": "川口総合文化センター リリア", "11l": "角川武蔵野ミュージアム", "11m": "ソニックシティ", "34g": "東広島芸術文化ホール くらら", "34h": "広島市こども文化科学館", "34i": "広島市現代美術館", "22e": "グランシップ", "27e": "天王寺動物園", "27f": "万博記念公園", "27g": "花博記念公園鶴見緑地", "01k": "札幌芸術の森", "01l": "サッポロファクトリー", "01m": "札幌市青少年科学館", "28d": "神戸須磨シーワールド", "10e": "前橋文学館", "10b": "群馬県立館林美術館", "11b": "埼玉県こども動物自然公園", "11d": "ムーミンバレーパーク", "11e": "東武動物公園", "08b": "つくばエキスポセンター", "08c": "茨城県近代美術館", "08d": "茨城県陶芸美術館"}
HOME = {"22i": "三島市", "22k": "浜松市", "22l": "静岡市", "22m": "静岡市", "22n": "三島市", "27k": "大阪市", "27l": "豊中市", "27m": "吹田市", "27n": "大阪市", "27o": "大阪市", "43g": "上天草市", "38b": "新居浜市", "38c": "松山市", "11n": "越谷市", "11p": "さいたま市", "01a": "札幌市", "01d": "札幌市", "01j": "札幌市", "01n": "札幌市", "03e": "雫石町", "04b": "仙台市", "04c": "仙台市", "04d": "仙台市", "04e": "仙台市", "19g": "甲府市", "19h": "北杜市", "25a": "大津市", "25b": "長浜市", "25c": "近江八幡市", "25d": "日野町", "37b": "宇多津町", "38a": "砥部町", "39b": "高知市", "39c": "香南市", "42a": "長崎市", "42b": "佐世保市", "42c": "長崎市", "43f": "熊本市", "46a": "鹿児島市", "46b": "鹿児島市", "46c": "鹿児島市", "10c": "高崎市", "10f": "高崎市", "10g": "富岡市", "10h": "前橋市", "09c": "宇都宮市", "09d": "宇都宮市", "09e": "那須塩原市", "09f": "佐野市", "09g": "那須町", "43d": "益城町", "43e": "湯前町", "26a": "京都市", "26d": "京都市", "26e": "京都市", "26f": "京都市", "26g": "京都市", "26h": "京都市", "28a": "神戸市", "28e": "西宮市", "28f": "神戸市", "27h": "大阪市", "27i": "大阪市", "27j": "堺市", "22f": "浜松市", "22g": "静岡市", "22h": "三島市", "22j": "袋井市", "11f": "所沢市", "11g": "所沢市", "11h": "川越市", "11i": "川越市", "11j": "行田市", "11k": "川口市", "11l": "所沢市", "11m": "さいたま市", "34g": "東広島市", "34h": "広島市", "34i": "広島市", "22e": "静岡市", "27e": "大阪市", "27f": "吹田市", "27g": "大阪市", "01k": "札幌市", "01l": "札幌市", "01m": "札幌市", "28d": "神戸市", "10e": "前橋市", "10b": "館林市", "10d": "片品村", "11b": "東松山市", "11d": "飯能市", "11e": "宮代町", "08b": "つくば市", "08c": "水戸市", "08d": "笠間市", "27d": "大阪市", "24a": "伊勢市", "21a": "高山市", "17a": "金沢市", "34f": "廿日市市", "23a": "犬山市", "20e": "野沢温泉村", "14e": "箱根町", "20d": "軽井沢町", "01c": "江別市", "01e": "砂川市", "01f": "倶知安町", "01g": "稚内市", "01h": "北見市", "01i": "釧路市", "27b": "箕面市", "27c": "泉南市", "13d": "千代田区", "13e": "中央区", "13f": "新宿区", "13g": "文京区", "13h": "品川区", "13i": "大田区", "13j": "世田谷区", "13k": "板橋区", "13l": "練馬区", "13m": "立川市", "13n": "武蔵野市", "13o": "青梅市", "13a": "千代田区", "13b": "江東区", "13c": "八王子市", "11c": "さいたま市", "27a": "堺市", "28c": "西宮市", "14a": "横浜市", "14b": "鎌倉市", "14c": "川崎市", "01b": "函館市", "28b": "姫路市", "04a": "仙台市", "09a": "宇都宮市", "09b": "日光市", "10a": "前橋市", "03a": "花巻市", "05a": "秋田市", "07a": "会津若松市", "07b": "福島市", "07c": "いわき市", "19a": "甲府市", "19b": "富士吉田市", "20a": "松本市", "20b": "長野市", "20c": "上田市",
        "22b": "沼津市", "22c": "熱海市", "22d": "伊東市", "26": "京都市", "29a": "奈良市", "32a": "出雲市", "32b": "益田市", "32c": "安来市",
        "11a": "川越市", "12a": "銚子市", "34a": "尾道市", "34b": "三次市", "34c": "呉市", "34d": "庄原市", "34e": "竹原市", "05c": "由利本荘市", "32e": "津和野町", "32f": "益田市", "19f": "都留市", "31b": "鳥取市", "03b": "遠野市", "03c": "北上市", "03d": "宮古市", "05b": "仙北市",
        "19c": "北杜市", "19d": "山中湖村", "19e": "笛吹市", "32d": "大田市", "37a": "丸亀市", "39a": "四万十市", "43a": "熊本市", "43b": "阿蘇市", "43c": "天草市", "44a": "別府市", "44b": "大分市", "44c": "日田市"}

# 2026-12-24 前に取れなかった施設。BOX の番号は、詳細ページを開かず一覧の中の「題名・日付・会場・リンク」を読む（詳細ページに日付の見出しが無い・一覧にしかない所）
NEW = {
 "01o": ("札幌コンサートホール Kitara", ["https://www.kitara-sapporo.or.jp/event/index.html", "https://www.kitara-sapporo.or.jp/event/index.html?month={Y}-{MM}"], r"kitara-sapporo\.or\.jp/event/event_detail\.php\?num=\d+$", 1, "札幌市"),
 "03f": ("岩手県民会館", ["https://www.iwate-kenmin.jp/events/", "https://www.iwate-kenmin.jp/events/page/{n}/"], r"iwate-kenmin\.jp/events/\d+$", 4, "盛岡市"),
 "03g": ("盛岡市民文化ホール", ["https://www.mfca.jp/"], r"mfca\.jp/shiminbunka/jigyo/[^/?#]+$", 1, "盛岡市"),
 "05d": ("あきた芸術劇場ミルハス", ["https://akiat.jp/"], r"akiat\.jp/events/\d+$", 1, "秋田市"),
 "10i": ("高崎芸術劇場", ["https://www.takasaki-foundation.or.jp/theatre/concert_calendar.php"], r"takasaki-foundation\.or\.jp/theatre/concert_detail\.php\?key=\d+$", 1, "高崎市"),
 "25e": ("びわ湖ホール", ["https://www.biwako-hall.or.jp/performance"], r"biwako-hall\.or\.jp/performance/[^/?#]+$", 1, "大津市"),
 "26q": ("ロームシアター京都", ["https://rohmtheatrekyoto.jp/program/"], r"rohmtheatrekyoto\.jp/event/\d+/$", 1, "京都市"),
 "26r": ("京都コンサートホール", ["https://www.kyotoconcerthall.org/calendar/", "https://www.kyotoconcerthall.org/calendar/?y={Y}&m={M}"], r"kyotoconcerthall\.org/calendar/", 1, "京都市"),
 "35c": ("ルネッサながと", ["https://www.renaissa-nagato.jp/events/"], r"renaissa-nagato\.jp/events/[^/?#]+$", 1, "長門市"),
 "35d": ("山口情報芸術センター YCAM", ["https://www.ycam.jp/"], r"ycam\.jp/events/\d+/[^/?#]+/$", 1, "山口市"),
 "35e": ("秋吉台国際芸術村", ["https://aiav.jp/"], r"aiav\.jp/\d+/$", 1, "美祢市"),
 "37c": ("サンポートホール高松", ["https://www.sunport-hall.jp/hall/", "https://www.sunport-hall.jp/hall/next.html"], r"sunport-hall\.jp/(?:hall|event)/\d+/\d+\.html$", 2, "高松市"),
 "37d": ("高松市美術館", ["https://www.city.takamatsu.kagawa.jp/museum/takamatsu/event/index.html"], r"museum/takamatsu/event/.+/[a-z]+_20\d{6}\.html$", 1, "高松市"),
 "37e": ("レクザムホール（香川県県民ホール）", ["https://kenminhall.com/"], r"kenminhall\.com/visitors/event_detail/\?id=\d+$", 1, "高松市"),
 "38d": ("愛媛県美術館", ["https://www.ehime-art.jp/exhibition"], r"ehime-art\.jp/(?:exhibition|event)/detail/[^/?#]+$", 1, "松山市"),
 "39d": ("高知県立県民文化ホール", ["https://kkb-hall.jp/"], r"kkb-hall\.jp/event/event_detail\.cgi\?event_id=\d+$", 1, "高知市"),
 "39e": ("高知県立美術館", ["https://moak.jp/event/exhibitions/"], r"moak\.jp/event/exhibitions/[^/?#]+\.html$", 1, "高知市"),
 "43h": ("熊本県立劇場", ["https://www.kengeki.or.jp/main_event", "https://www.kengeki.or.jp/main_event?ev_y={Y}&ev_m={MM}"], r"kengeki\.or\.jp/audienceperform/[^/?#]+\?ev_date=\d+$", 1, "熊本市"),
 "43i": ("熊本市現代美術館", ["https://www.camk.jp/exhibition/"], r"camk\.jp/exhibition/[^/?#]+$", 1, "熊本市"),
 "43j": ("熊本城ホール", ["https://www.kumamoto-jo-hall.jp/event/", "https://www.kumamoto-jo-hall.jp/event/{Y}{MM}.html"], r"kumamoto-jo-hall\.jp/event/\d{6}\.html#", 1, "熊本市"),
}
SITES.update({k: v[:4] for k, v in NEW.items()}); FAC.update({k: v[0] for k, v in NEW.items()}); HOME.update({k: v[4] for k, v in NEW.items()})
HALL |= {"01o", "03f", "03g", "05d", "10i", "25e", "26q", "26r", "37c", "37e", "39d", "43h", "43j"}
LIMIT["38d"] = 25
BOX = {      # 1件ぶんの形。u リンク・t 題名・d 日付・v 会場
 "10i": r'<a href="(?P<u>concert_detail\.php\?key=\d+)"[^>]*>(?:(?!</a>).)*?<div class="cat[^>]*>(?P<v>.*?)</div>(?:(?!</a>).)*?class="date">(?P<d>.*?)</div>\s*<div class="title">(?P<t>.*?)</div>',
 "26q": r'<a href="(?P<u>https://rohmtheatrekyoto\.jp/event/\d+/)">(?:(?!</a>).)*?<h3>(?P<t>.*?)</h3>\s*<p class="date">(?P<d>.*?)</p>',
 "37c": r'<h4><a href="(?P<u>[^"]+)">(?P<t>.*?)</a></h4>\s*<div>(?:(?!</div>).)*?<p>(?P<d>20\d\d年\d+月\d+日[^<）]*）)(?P<v>[^\s\u3000<]*)',
 "39e": r'class="archive__title">(?P<t>.*?)</h3>\s*<p class="archive__date">(?P<d>.*?)</p>.*?href="(?P<u>[^"]+)" class="link"',
 "43i": r'<a href="(?P<u>[\w-]+)" class="exhi-anchor">.*?exhi-place">(?P<v>.*?)</p>\s*<h3 class="exhi-title">(?P<t>.*?)</h3>\s*<p class="exhi-date[^>]*>(?P<d>.*?)</p>',
 "43j": r'<time class="date">(?P<d>.*?)</time>\s*<h4 class="ttl">(?P<t>(?:(?!</?h4|<p|<dl).)*)(?:</h4>)?\s*(?:<p class="sub-ttl">(?:(?!</p>).)*</p>\s*)?<p class="cate">(?P<v>.*?)</p>',
 "26r": r'<a class="event" href="(?P<u>#key\d+)">(?P<t>.*?)</a>',
 "37e": r"<span class='e_icon\d+'>(?P<v>[^<]*)</span><h3><a href='(?P<u>[^']+)'>(?P<t>.*?)</a></h3>",
}

# 2026-12-24 店データ（Overture Maps）から公式アドレスを拾い、find_event_sites.py で試し読みして取れたホール・施設（tools/hall_sites.json。足すときはこのファイルに1行）
CUT = {}
for _h in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hall_sites.json"), encoding="utf-8")):
    _c = _h["code"]
    SITES[_c] = (_h["name"], _h["list"] if isinstance(_h["list"], list) else [_h["list"]], _h["rx"], 1); FAC[_c] = _h["name"]; HOME[_c] = _h["city"]; LIMIT[_c] = 60; NEW[_c] = SITES[_c]
    if _h.get("cut"):      # 題名の後ろ（前）の飾り
        CUT[_c] = _h["cut"]
    if _h.get("hall"):
        HALL.add(_c)

def get(url, t=40):
    last = None
    for i in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ja"})
            with urllib.request.urlopen(req, timeout=t) as r:
                return r.geturl(), r.read().decode("utf-8", "replace")
        except Exception as ex:
            last = ex
            if getattr(ex, "code", 0) in (403, 404, 410):
                break
            time.sleep(2)
    raise last

def nf(s):
    return unicodedata.normalize("NFKC", s or "")

def text(h):
    h = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</div>", " ¶ ", h)
    s = html.unescape(re.sub(r"<[^>]+>", " ", h))
    s = re.sub(r"[\s\u3000]+", " ", s)
    return re.sub(r"(\s*¶\s*)+", " ¶ ", s).strip(" ¶")

# ---------- 日付 ----------
D = r"(?:(20\d\d)\s*[年./-]\s*)?(\d{1,2})\s*[月./-]\s*(\d{1,2})\s*日?"
PAREN = r"(?:\s*\([^()]*\))?"
def dates(s, hint=None):
    """文字 → [(始まり, 終わり), …]。年がどこにも無いものは空"""
    s = nf(s)
    s = re.sub(r"令和\s*(\d+|元)\s*年", lambda m: str(2018 + (1 if m.group(1) == "元" else int(m.group(1)))) + "年", s)
    s = re.sub(r"\[([月火水木金土日祝休・、\s]{1,6})\]", r"(\1)", s)      # 「1月23日[土]- 3月22日[月・祝]」（栃木県立美術館など）
    s = s.replace("〜", "~").replace("～", "~").replace("から", "~").replace("−", "~").replace("–", "~").replace("—", "~").replace("→", "~").replace("曜日", "")
    s = re.sub(r"(\d{1,2})\s*[-]\s*(?=(?:20\d\d/)?\d{1,2}/\d{1,2})", r"\1~", s)   # 2026/12/1-12/25
    s = re.sub(r"\s-\s|(?<=\))\s*-\s*(?=\d)", "~", s)
    T = r"(?:翌|午前|午後)?\s*\d{1,2}\s*(?::\s*\d\d|時(?:\s*\d{1,2}\s*分|半)?)"
    s = re.sub(T + r"(?:\s*~\s*" + T + r")?", " ", s)     # 時刻は消す
    s = re.split(r"※|応募締|締め?切|申込期間|申込期限|前売|点灯式|昨年|前回", s)[0] or ""
    if re.match(r"\s*~\s*\d", s):      # 「～2027年3月31日」＝始まりが分からないものは使わない（最後の日だけの催しに見えるため）
        return []
    out, y, mo = [], None, None
    tok = re.compile(r"(?:(20\d\d)\s*[年./-]\s*)?(?:(\d{1,2})\s*[月./-]\s*)?(\d{1,2})(?!\d)\s*(日(?!間))?" + PAREN)
    pos, prev_end = 0, None
    for m in tok.finditer(s):
        yy, mm, dd, nichi = m.group(1), m.group(2), int(m.group(3)), m.group(4)
        gap = s[pos:m.start()] if out else ""
        if not mm and (not nichi or mo is None or not out):
            continue
        if yy:
            y = int(yy)
        if y is None:
            m2 = re.match(r"\s*(?:\([^()]*\))?\s*~\s*(20\d\d)\s*[年./-]\s*(\d{1,2})", s[m.end():])
            if m2 and mm:      # 「11月1日～2027年2月15日」
                y = int(m2.group(1)) - (1 if int(mm) > int(m2.group(2)) else 0)
            elif hint:
                y = hint
            else:
                return []      # 最初の日付に年が無い
        if mm:
            nm = int(mm)
            if not yy and mo is not None and nm < mo:
                y += 1
            mo = nm
        try:
            d = datetime.date(y, mo, dd)
        except (ValueError, TypeError):
            continue
        g = re.sub(r"\([^()]*\)", "", gap)
        if out and "~" in g and len(g.strip()) <= 12 and out[-1][0] == out[-1][1]:
            if d >= out[-1][0]:
                out[-1] = (out[-1][0], d)
        elif out and re.sub(r"[\s・、,/&¶と及び並びに]", "", g) == "" and d == out[-1][1] + datetime.timedelta(days=1):
            out[-1] = (out[-1][0], d)
        elif not out or re.sub(r"[\s・、,/&¶と及び並びに]", "", g) == "":
            out.append((d, d))
        else:
            if re.search(r"日程|会場|[①-⑳]|第\d+", g) and len(g) < 40:
                out.append((d, d))
            else:
                break
        pos = m.end()
    # 「2026年12月1日～」だけで終わりが無いもの・「中旬」「下旬」は使わない
    if out and re.match(r"\s*~\s*(?!\d)", s[pos:pos + 4]) and out[-1][0] == out[-1][1]:
        out.pop()
    if re.search(r"[上中下]旬|未定|調整中|頃", s[:60]):
        return []
    out.sort()
    uni = []
    for x, z in out:           # 会場ごとに重なっている期間は1つに
        if uni and x <= uni[-1][1]:
            uni[-1] = (uni[-1][0], max(z, uni[-1][1]))
        else:
            uni.append((x, z))
    out = uni
    return out

# ---------- 詳細ページ ----------
K_DATE = r"^(開催期間|日付$|開催日時|開催日程|開催日|実施期間|期間|日程|日時|会期|イベント期間|イベント開催日|開催時期|営業時間/期間)"
K_VENUE = r"^(開催場所|会場名|会場|場所|開催地|実施場所|施設名)"
K_ADDR = r"^(住所|所在地|開催地住所|開催地|会場住所)"
K_URL = r"(公式|ウェブサイト|web|ホームページ|^hp$|関連リンク|関連サイト|関連url|^url|リンク|サイト)"
NO = re.compile(r"中止|延期|キャンペーン|クーポン|宿泊支援|補助|助成|割引|募集|通信販売|オンラインショップ|ふるさと納税|抽選販売|求人|休館|ビュッフェ|バイキング|ブッフェ|アフタヌーンティー|プラン(?!ト|ク)|日帰り.*昼食|コース料理|カニコース|イベントのご案内|イベント情報|イベントカレンダー|大売り?出し"
                r"|福袋|スタンプラリー参加店|営業時間|年末年始の|開催決定|参加者|出店者|アンケート|特典|リニューアルオープン|ニューオープン|フォトコン|投稿|コンテスト.*(?:はじまり|始まり|作品)|シンポジウム|検定|卸売市場|即売会|実証運行|二十歳の集い|出初式|活動報告|経済講演会|いつでもどこでも|余芸大会|\d+月の(?:おすすめ)?イベント|月に1度のイベント|解体|バス無料|こす割|防災体験|お城EXPO"
                r"|スマホ教室|婚活|避難訓練|レンタル|おせち|限定メニュー|特別メニュー|クリスマスメニュー|ランチコース|コースランチ|クリスマスケーキ|の販売について|宿泊者限定|店頭販売|優先乗車券|年賀状.*発売|終了しました|終了致|終了いたし|休業|お知らせ|開催終了|受付終了|プレミアム付|電子商品券|セミナー|説明会|相談会|講習会|入札")

def pairs(h):
    b = re.sub(r"(?s)<(script|style|svg|noscript|nav)\b.*?</\1>|<!--.*?-->", " ", h)
    kv = []
    for k, v in re.findall(r"(?s)<(?:dt|th)\b[^>]*>(.*?)</(?:dt|th)>\s*(?:<td\b[^>]*>\s*</td>\s*)?<(?:dd|td)\b[^>]*>(.*?)</(?:dd|td)>", b):
        kv.append((nf(text(k)).replace(" ", ""), v))
    # 表でなく「見出し＋文」で書いてあるページ（三重＝div が2つならぶ、沖縄＝h3 のあとに p など）
    for m in re.finditer(r"(?s)<(h\d|div|span|p|strong|b)\b[^>]*>\s*【?([^<>]{2,12}?)】?\s*[:：]?\s*</\1>", b):
        k = nf(html.unescape(m.group(2))).replace(" ", "").strip()
        if re.search(K_DATE + "|" + K_VENUE + "|" + K_ADDR + "|^エリア$", k):
            seg = [x for x in text(re.split(r"<h\d", b[m.end():m.end() + 1500])[0]).rsplit("<", 1)[0].split("¶") if x.strip(" :：")]
            if seg:
                kv.append((k, html.escape((" ¶ ".join(seg[:2]) if re.search(K_DATE, k) else seg[0]).strip(" :："))))
    return b, kv

def ld_event(h):
    for x in re.findall(r"(?s)<script[^>]*ld\+json[^>]*>(.*?)</script>", h):
        try:
            j = json.loads(x.strip(), strict=False)
        except Exception:
            continue
        for o in (j if isinstance(j, list) else j.get("@graph", [j]) if isinstance(j, dict) else []):
            if isinstance(o, dict) and "Event" in str(o.get("@type")):
                return o
    return {}

def detail(url):
    """詳細ページ → {title, date, venue, addr, link}（文字のまま。日付の読み取りは後で）"""
    _, h = get(url)
    b, kv = pairs(h)
    o = ld_event(h)
    def pick(rx):
        for k, v in kv:
            if re.search(rx, k, re.I) and text(v):
                return text(v)
        return ""
    title = str(o.get("name") or "")
    if not title:
        m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\'](.*?)["\']', h) or re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+property=["\']og:title["\']', h) or re.search(r"(?s)<title>(.*?)</title>", h)
        title = m.group(1) if m else ""
        if re.fullmatch(r"\s*(?:イベント|イベント情報|イベント一覧)\s*", title):     # 茨城：og:title がどのページも「イベント情報」
            m = re.search(r"(?s)<title>(.*?)</title>", h)
            title = m.group(1) if m else ""
    h1 = [x for x in (text(v).replace("¶", " ").strip() for v in re.findall(r"(?s)<h[1-4]\b[^>]*>(.*?)</h[1-4]>", b)) if 4 <= len(x) <= 90 and not re.fullmatch(r"(?i)(?:イベント|展覧会|企画展|特別展|展示|公演|催し物?|お知らせ|新着|開催日|会場|料金|問い合わせ先?|event|news|exhibition|information|情報|案内|一覧|詳細|カレンダー|これから|開催中|[の・/&\s])+", x)]
    loc = o.get("location") or {}
    if isinstance(loc, list):
        loc = loc[0] if loc else {}
    ad = loc.get("address") if isinstance(loc, dict) else ""
    if isinstance(ad, dict):
        ad = "".join(str(ad.get(k) or "") for k in ("addressRegion", "addressLocality", "streetAddress"))
    link = ""
    for k, v in kv:
        if re.search(K_URL, k, re.I):
            for a in re.findall(r'href=["\'](https://[^"\']+)["\']', v):
                a = html.unescape(a).strip()
                p = urllib.parse.urlparse(a)
                if re.search(r"instagram|facebook|twitter|//x\.com|youtube|youtu\.be|line\.me|tiktok|google\.|goo\.gl|forms\.gle|\.pdf$|\.jpe?g$|\.png$|jalan|rakuten|walkerplus|iko-yo", a) or re.sub(r"^(www|en|ja)\.", "", p.netloc) == re.sub(r"^(www|en|ja|db)\.", "", urllib.parse.urlparse(url).netloc) \
                        or p.path.strip("/") in ("", "index.html", "index.php") or re.search(r"/en(/|$)|/(19|20[01]\d|202[0-5])/", p.path):
                    continue
                link = a
                break
        if link:
            break
    m = re.search(r"開催期間\s*Date\s*(20[^¶]{8,60})", text(b)) if "aham.jp/" in url else None
    ds = m.group(1) if m else pick(K_DATE)      # ハルカス美術館：関連講座の「日時」より展覧会の「開催期間」
    if not ds:
        ds = pick(r"会場/日時")      # Kitara
    if not re.search(r"\d\s*[月/.]\s*\d", nf(ds)):      # 表になっていないページは、文の中の「開催日：…」から
        t = text(b)
        m = re.search(r"(?:開催期間|開催日時|開催日程|開催日|会期|期間|日\s*時|日程)】?\s*[:：¶]*\s*(?=(?:令和|20\d\d|２０))(.{5,160})", t)
        ds = m.group(1) if m else ds
    if not ds:                                           # 阿蘇など：名前の中に「（2026年12月1日〜2027年3月31日）」
        m = re.search(r"20\d\d年\s*\d+月\s*\d+日.*", nf(html.unescape(title)))
        ds = m.group(0)[:60] if m else ds
    m = re.search(r"[’'‘](\d\d)\.(\d.*)$", nf(html.unescape(title)).split("|")[0])
    if not ds and m:                                     # 宮城：名前のうしろに「'26.12.1(火)~'27.1.15(金)」
        ds = "20" + m.group(1) + "." + re.sub(r"[’'‘](?=\d\d\.)", "20", m.group(2))
    return {"title": html.unescape(title), "h1": h1[:3], "date": ds[:400], "ld": [str(o.get("startDate") or "")[:10], str(o.get("endDate") or "")[:10]],
            "venue": (pick(K_VENUE) or (str(loc.get("name") or "") if isinstance(loc, dict) else ""))[:200], "addr": (pick(K_ADDR) or str(ad or ""))[:200], "link": link, "area": pick(r"^エリア|^市町村|^地域")[:60]}

# ---------- まとめる ----------
CITY = {}
def city(pref, *texts):
    if not CITY:
        for p, s in json.load(open(GEO, encoding="utf-8")).items():
            CITY[p] = sorted({x.split(",")[0] for x in s.split(";") if x}, key=len, reverse=True)
    for t in texts:
        t = nf(t)
        hits = [(t.find(c), -len(c), c) for c in CITY.get(pref, []) if c in t]
        if hits:
            return min(hits)[2]
    for t in texts:          # 「市」「町」を省いた書き方
        t = nf(t)
        for c in CITY.get(pref, []):
            if len(c) >= 3 and c[-1] in "市町村" and t.strip() == c[:-1]:
                return c
    return ""

SPOT = {}
def by_venue(pref, venue):
    """会場の名前だけで住所が無いとき、常設スポット（spots/県.json）の同じ名前の場所から市区町村を"""
    v = key(venue)
    if len(v) < 4:
        return ""
    if pref not in SPOT:
        try:
            SPOT[pref] = [(key(x["name"]), x.get("area") or "") for x in json.load(open(os.path.join(ROOT, "spots", pref + ".json"), encoding="utf-8"))["spots"]]
        except Exception:
            SPOT[pref] = []
    hit = {a for n, a in SPOT[pref] if a and len(n) >= 4 and (n == v or (len(n) >= 5 and v.startswith(n)))}
    return hit.pop() if len(hit) == 1 else ""

def tidy(t, site):
    t = nf(html.unescape(re.sub(r"<[^>]+>", "", t)))
    t = re.split(r"\s*(?:\||｜| - | – |/ )\s*(?=[^|｜]*(?:公式|観光|スポット・体験|旅|ナビ|イベント|ネット|Dive|Visit|ドットコム|アキタファン|おきなわ物語|Go NAGANO|HOKKAIDO))", t)[0]
    t = re.sub(r"【(?:公式|終了|開催中|開催予告|イベント|\d{4}年?|[^】]{1,8}[市町村])】", "", t)
    t = re.sub(r"^(?:開催中|予告|終了)\s*[:：]\s*", "", t)   # 札幌芸術の森など
    t = re.sub(r"\s*['’‘′`]\s*\d\d\.\d{1,2}\.\d{1,2}.*$", "", t)      # 宮城：名前のうしろの日付
    t = re.sub(r"^【(?:\d{1,2}/\d{1,2}[^】]*|初詣|公式[^】]*)】|【(?:20\d\d年|\d{1,2}月\d{1,2}日)[^】]*】$|\|[^|]{2,14}【20\d\d年[^】]*】$", "", t)
    t = re.sub(r"\s*-\s*島根県芸術文化センター.*$|:\s*(?=$)", "", t)
    if "ちば" in site:                                   # 千葉：「名前/会場」
        t = re.sub(r"\s*/\s*[^/]+$", "", t)
    t = re.sub(r"\s*\|\s*(?:遠野時間|おしらせ).*$|\s*\(20\d\d年\s*\d+月[^)]*\)$|^\[?【\d+月(?:\d+日)?(?:開催)?】\]?", "", t)
    t = re.sub(r"(?:の開催について|が開催されます[!！]*|を実施(?:中[!！]*|します[!！]*)|を開催(?:します)?[!！]*|\s*開催[!！]+)$", "", t)
    t = re.sub(r"\s+", " ", t).strip(" 　|｜-")
    return t[:80]

def cat(title, venue):
    s = title + " " + venue
    if re.search(r"マラソン|駅伝|サッカー|野球|バスケ|バレーボール|ラグビー|競輪|競馬|トライアスロン|ウォーク大会|ウルトラ|ラン大会|選手権|スキー大会|カップ\b|トレイルラン|サイクリング|ロードレース|競走|\bRUN\b|ラン&|春季キャンプ|オープンゴルフ|ゴルフ|テニス|駆け足|元旦走|走ろう", title):
        return "スポーツ"
    if re.search(r"コンサート|(?<!ド)ライブ(?!ラリ|コマース)|LIVE|リサイタル|公演|音楽会|演奏会|オーケストラ|交響楽団|ミュージカル|歌舞伎|落語|寄席|ツアー2|(?<!GUIDED )TOUR(?!S)|ジャズ|第九|オペラ|バレエ", title, re.I):
        return "ライブ"
    if re.search(r"展$|展[「『\s(〜~\-]|展覧会|企画展|特別展|作品展|美術展|写真展|原画展|展示|巡回展|ミュージアム|コレクション展", title) or (re.search(r"美術館|博物館|資料館|記念館|文学館|ギャラリー|科学館", venue) and not re.search(r"祭|まつり|イルミ|ワークショップ|マルシェ", title)):
        return "展示会"
    if re.search(r"庭園|植物園|フラワーパーク|動物園|水族館|紅葉|梅|桜|さくら|つばき|椿|水仙|菜の花|ライトアップ|イルミ", title) or (re.search(r"公園|庭園|植物園|動物園|水族館|牧場", venue) and not re.search(r"祭|まつり|フェス|マルシェ|市$", title)):
        return "公園・庭園"
    if re.search(r"イオン|モール|アウトレット|百貨店|ショッピング|ららぽーと|商業施設", venue):
        return "商業施設"
    return "フェス・祭り"

def key(s):
    s = nf(s).lower()
    s = re.sub(r"20\d\d(?:\s*[-~/]\s*(?:20)?\d\d)?年?(?:度)?|令和\d+年度?|第\s*\d+\s*回|【[^】]*】|\([^)]*\)", "", s)
    return re.sub(r"[\W_]+", "", s)

def odd(t, a, z):
    """登録側の日付が機械的に入っているもの（三重の神社の「12/1〜12/25 祈年祭」、1月の「花まつり」「桜」など）"""
    if re.search(r"神社|大社|八幡宮|天神|寺|院", t) and re.search(r"祭|神事|祓|修祓|法会", t) and not re.search(r"まつり|イルミ|展", t) and a.day == 1 and 15 <= (z - a).days <= 60:
        return True
    if a.month in (12, 1) and z.month in (12, 1) and re.search(r"花まつり|佛生会|夏越|茅の輪|盆踊|花火大会.*夏|【花】|(?<!冬)(?<!寒)(?<!断)(?<!月)(?<!季)桜(?!木|井|島|川|田|山|台|坂)", t) and not re.search(r"イルミ|ライトアップ|展|イベント|冬", t):
        return True
    return False

def same(a, b):
    if a["pref"] != b["pref"] or a["start"] > b["end"] or b["start"] > a["end"]:
        return False
    if a.get("url") and a["url"].rstrip("/") == b.get("url", "").rstrip("/") and a["start"] == b["start"]:
        return True
    x, y = key(a["title"]), key(b["title"])
    if not x or not y:
        return False
    if x == y or (min(len(x), len(y)) >= 5 and (x in y or y in x)):
        return True
    X, Y = {x[i:i + 2] for i in range(len(x) - 1)}, {y[i:i + 2] for i in range(len(y) - 1)}
    sim = 2 * len(X & Y) / max(1, len(X) + len(Y))
    va, vb = key(a["venue"]), key(b["venue"])
    return sim >= 0.75 or (sim >= 0.45 and len(va) >= 3 and len(vb) >= 3 and (va in vb or vb in va) and a["end"] == b["end"])

def listing(code):
    name, pages, rx, maxp = SITES[code]
    links, tmpl = [], None
    base, h = get(pages[0])
    def add(base, h):
        n = 0
        for a in re.findall(r'href=["\']([^"\'#]+)', h):
            u = urllib.parse.urljoin(base, html.unescape(a).strip()).split("#")[0]
            if re.search(rx, u) and u.startswith("http"):
                if u not in links:
                    links.append(u); n += 1
        return n
    add(base, h)
    if len(pages) > 1:
        tmpl = pages[1]
        if tmpl == "auto":
            m = re.search(r'["\'/](index_)1(_\d_[0-9_]*\.html)', h)
            if not m:
                print(code, "ページ送りが見つからない"); return links
            tmpl = urllib.parse.urljoin(base, m.group(1) + "{n}" + m.group(2))
        if "{Y}" in tmpl:            # 月ごとの一覧（今月から5か月）
            for i in range(5):
                y, m = divmod(TODAY.year * 12 + TODAY.month - 1 + i, 12)
                last = (datetime.date(y + (m == 11), (m + 1) % 12 + 1, 1) - datetime.timedelta(days=1)).day
                v = {"{Y}": str(y), "{M}": str(m + 1), "{MM}": f"{m + 1:02}", "{L}": str(last)}
                time.sleep(0.4)
                try:
                    add(*get(re.sub(r"\{\w+\}", lambda k: v[k.group(0)], tmpl)))
                except Exception as ex:
                    print(code, "一覧", y, m + 1, ex)
            return links
        for n in range(2, maxp + 1):
            time.sleep(0.4)
            try:
                b2, h2 = get(tmpl.replace("{n}", str(n)))
            except Exception as ex:
                if getattr(ex, "code", 0) != 404:
                    print(code, "一覧", n, ex)
                break
            if not add(b2, h2):
                break
    return links

def osaka():
    d = json.loads(get(SITES["27"][1][0])[1])
    d = d if isinstance(d, list) else max((v for v in d.values() if isinstance(v, list)), key=len)
    evs, st = [], {"link": len(d), "nodate": 0, "old": 0, "err": 0, "long": 0, "ng": 0}
    for x in d:
        a, z = str(x.get("eventStartDate") or ""), str(x.get("eventEndDate") or "")
        if not re.fullmatch(r"20\d\d-\d\d-\d\d", a) or not re.fullmatch(r"20\d\d-\d\d-\d\d", z) or z < a:
            st["nodate"] += 1; continue
        title = tidy(re.sub(r"<br\s*/?>", " ", str(x.get("title") or "")), "")
        if x.get("cancel") or not x.get("ja_published") or not str(x.get("url", "")).startswith("https://") or not title or NO.search(title):
            st["ng"] += 1; continue
        if z < TODAY.isoformat() or a > (TODAY + datetime.timedelta(days=DAYS)).isoformat():
            st["old"] += 1; continue
        if (datetime.date.fromisoformat(z) - datetime.date.fromisoformat(a)).days > MAXSPAN:
            st["long"] += 1; continue
        ar = city("27", str(x.get("address") or ""), title)
        evs.append({"id": "pk27-%s" % x["id"], "title": title, "pref": "27", "area": ar, "venue": ar or str(x.get("area") or "大阪府"), "cat": cat(title, ""),
                    "start": a, "end": z, "url": x["url"], "src": SITES["27"][0]})
    return evs, st, len(d)

def boxes(code):
    """一覧の中だけで題名・日付・会場がそろう所 → {リンク: detail() と同じ形}。何日も続く催しは日ごとに並ぶので日付をつなげる"""
    pages, out = SITES[code][1], {}
    todo = [pages[0]]
    for p in pages[1:]:
        if "{Y}" in p:
            for i in range(5):
                y, m = divmod(TODAY.year * 12 + TODAY.month - 1 + i, 12)
                todo.append(p.replace("{Y}", str(y)).replace("{MM}", f"{m + 1:02}").replace("{M}", str(m + 1)))
        else:
            todo.append(p)
    one = {}      # 同じ題名・同じ会場は1件に（サンポートホールは日ごとに別のページ）
    for k, p in enumerate(todo):
        if code == "26r" and k == 0:      # 今月は月つきのアドレスで読む（リンクがいつも同じ月を開くように）
            continue
        try:
            base, h = get(p)
        except Exception as ex:
            if k == 0:
                raise
            continue      # まだ載っていない月
        part = re.findall(r'"(20\d\d/\d\d/\d\d)"\s*:\s*"((?:[^"\\]|\\.)*)"', h) if code == "37e" else [("", h)]
        if code == "26r":
            part = [(m.group(1), m.group(0)) for m in re.finditer(r'<td\b(?:(?!</td>).)*?aria-label="(20\d\d年\d+月\d+日)(?:(?!</td>).)*', h, re.S)]
        for day, x in part:
            for m in re.finditer(BOX[code], x.replace("\\/", "/").replace('\\"', '"') if day else x, re.S):
                g = m.groupdict(); t = text(g["t"]).replace("¶", " ").strip(); d = day or text(g["d"]).replace("¶", " ")
                if code == "43j":
                    u = base.split("#")[0] + "#" + "".join(re.findall(r"\d+", nf(d))[:3]) + "-" + str(zlib.crc32(t.encode()) % 10000)
                    if not re.search(r"/\d{6}\.html", u):
                        continue
                else:
                    u = urllib.parse.urljoin(base, html.unescape(g["u"]))
                if not t or "非公開" in t:
                    continue
                u = one.setdefault((t, text(g.get("v") or "")), u)
                if u in out:
                    if d not in out[u]["date"]:
                        out[u]["date"] += "、" + d
                    continue
                out[u] = {"title": t, "h1": [], "date": d, "ld": ["", ""], "venue": text(g.get("v") or "")[:200], "addr": "", "link": "", "area": ""}
    return out

def site(code, cache):
    name = SITES[code][0]
    if code == "27":
        return osaka()
    pre = boxes(code) if code in BOX else {}
    links = list(pre) or listing(code)[:LIMIT.get(code, 9999)] if code not in BOX else list(pre)
    # 何ページもある一覧は、たまに1ページ分（10件ほど）抜けて読める（福井・岐阜で確認）。前に読んだ催しがまだ終わっていなければ、
    # そのページを開き直して、生きていれば残す（消えていれば外す）。一覧が1件も読めなかった日は何もしない
    carry = set()
    if links and len(SITES[code][1]) > 1 and code not in LIMIT and code not in BOX:
        have, hosts = set(links), {urllib.parse.urlparse(x).netloc for x in links}      # 形が同じほかの県のサイトを混ぜない
        for u, c in cache.items():
            if u not in have and urllib.parse.urlparse(u).netloc in hosts and not c[1].get("skip") and re.search(SITES[code][2], u) and any(z >= TODAY for _, z in dates(c[1]["date"])):
                carry.add(u)
        links += sorted(carry)
    seen_link = {}       # 同じリンクが何ページにも出てくるもの（サイトの飾りのリンク・一覧ページ）は公式ページとみなさない
    evs, st = [], {"link": len(links), "nodate": 0, "old": 0, "err": 0, "long": 0, "ng": 0}
    for u in links:
        c = [TODAY.isoformat(), pre[u]] if u in pre else cache.get(u)
        # 終わったもの・日付が読めなかったものは読み直しを遅らせる
        wait = REFRESH * 3 if c and c[1].get("skip") else REFRESH
        if not c or u in carry or (TODAY - datetime.date.fromisoformat(c[0])).days >= wait:
            try:
                c = [TODAY.isoformat(), detail(u)]
                time.sleep(0.3)
            except Exception as ex:
                if u in carry:      # ページが無くなっていれば外す。つながらないだけなら前の分のまま
                    if getattr(ex, "code", 0) in (404, 410):
                        cache.pop(u, None); continue
                else:
                    st["err"] += 1
                if not c:
                    continue
        d = c[1]
        if d["link"]:
            seen_link.setdefault(d["link"], set()).add(u)
        d.pop("skip", None)
        cache[u] = c
        y = re.search(r"(?<!\d)(20[23]\d)(?!\d)", nf(d["title"]))     # 日付に年が無いとき、名前に「2026」とあればその年
        ds = dates(d["date"], int(y.group(1)) if y else None)
        if not ds and re.match(r"20\d\d-\d\d-\d\d$", d["ld"][0]):
            try:
                a = datetime.date.fromisoformat(d["ld"][0]); z = datetime.date.fromisoformat(d["ld"][1] or d["ld"][0])
                ds = [(a, z)] if z >= a else []
            except ValueError:
                pass
        if not ds:
            st["nodate"] += 1; d["skip"] = 1; continue
        live = [(a, z) for a, z in ds if z >= TODAY and a <= TODAY + datetime.timedelta(days=DAYS)]
        if not live:
            st["old"] += 1
            if max(z for _, z in ds) < TODAY:
                d["skip"] = 1
            continue
        title = tidy(d["title"], name)
        title = title.replace("│", "|")
        if code in FAC and (key(re.split(r"[|｜]", title)[0]) in (key(FAC[code]), key(name), "") or re.match(r"(?:公演|イベント)?(?:スケジュール|詳細情報|情報|一覧|詳細)\s*(?:[|｜]|$)", title)):      # 題名がどのページも施設名（リリア・大阪市立美術館など）→ ページの見出し
            title = tidy(next((x for x in d.get("h1", []) if key(x) not in key(FAC[code]) and not x.startswith("現在位置") and key(FAC[code]) != key(x)), ""), name)
        if code in FAC:      # 「催しの名前 - 施設名」「名前 | 最新情報」の後ろの飾りを取る
            fk = key(re.split(r"[ （(]", FAC[code])[0])
            for _ in range(3):
                m = re.search(r"\s*[|｜]\s*([^|｜]*)$|\s+[-–]\s+([^-–]*)$|/([^/]{2,8}[市県])$", title)
                tl = m and (m.group(1) or m.group(2) or m.group(3) or "").strip()
                if not m or not m.start() or not (re.fullmatch(r"(?i)最新情報|news|これからの展覧会|主催公演のご案内|トピックス|まきば園の楽しみ方|hobbysquare|公益財団法人.*|公演一覧|公演情報|館主催[^|]*|\S+[市県](?:ホームページ|公式サイト)?", tl) or (len(key(tl)) >= 3 and (key(tl) in key(FAC[code]) or fk in key(tl) or key(tl) in fk))):
                    break
                title = title[:m.start()].strip()
            title = re.sub(r"^\[20\d\d年[^\]]*\]\s*|^20\d\d年\d+月\d+日\([^)]*\)(?:・\d+日\([^)]*\))?\s*[|｜]?\s*|^【(?:予定枚数終了|完売)】\s*|【完売御礼】|\s*\(\d+/\d+掲載\)$", "", title).strip()
            if not title or re.search(r"イベントを探す|スマホ相談|年度 ロビーコンサート|総合案内|研修|トレーニング|はたちの集い|成人式|^キッズスタジオ$|入園|卒園|幼稚園|保育園|イベントガイド|進級式|入学式|卒業式|オーディション|内覧会|校内", title):
                st["ng"] += 1; continue
        if code in NEW:
            title = re.sub(r"^【(?:主催|共催|貸館)】\s*|\s*-\s*" + re.escape(FAC[code]) + "$", "", title.replace("||", " ")).strip()
            if re.search(r"採用|おゆうぎ会|入学試験|社員|総会|決起|就職|共催事業|休館|授与式|卒業|振袖|著作権講座|舞台技術|むらづくりフォーラム|依存症", title):
                st["ng"] += 1; continue
        if code in CUT:
            title = re.sub(CUT[code], "", title).strip()
        if code in FAC and re.search(r"自習室|保守点検|防災講演会|20歳の集い|ミュージアムショップ", title):
            st["ng"] += 1; continue
        title = re.split(r"\s+[|｜]\s+", title)[0].strip() if title else title     # 「題名 | えべつコレクション」の後ろの飾り
        if not title or NO.search(title):
            st["ng"] += 1; continue
        if code == "10h" and "スタジオ" in d["venue"]:      # 「葉っぱ柄のコマ」だけでは分からないので
            title += "（手作り体験）"
        live = [(a, z) for a, z in live if not odd(title, a, z)]
        if not live:
            st["ng"] += 1; continue
        live = [(a, z) for a, z in live if (z - a).days <= MAXSPAN]
        if not live:
            st["long"] += 1; continue
        venue = re.split(r"\s¶\s|※|〒|住所\s*:", nf(d["venue"]))[0].strip()
        venue = re.sub(r"^名称\s+|^未定.*|^各会場.*|^(?:%s).*[:：]\s*(?=未定)" % "会場", "", venue)
        venue = re.sub(r"^定\s*員.*|^集合.*|^【主催】.*|\s*グーグルマ.*$", "", venue)
        if code == "32f" and not venue.startswith("島根県"):
            venue = "グラントワ " + venue
        if code in FAC and venue and FAC[code].endswith(venue.split(" ")[0]) and " " in venue:      # 「芸術文化センター 大ホール」→「大ホール」
            venue = venue.split(" ", 1)[1]
        if code in NEW:
            venue = re.sub(r"\s*20\d\d年.*$|^\d+月\d+日\([^)]*\)\s*", "", venue)
        if code in NEW and re.search(r"\([^)]*[県市町村区]|^\S+市民(?:ホール|会館)", venue) or code == "43h" and not re.match(r"コンサートホール|演劇ホール|大会議室", venue):      # 出張公演（ほかの市のホール）は施設名を付けない
            pass
        elif code in FAC and FAC[code] not in venue:      # 施設の催しは「2階 多目的ホール」だけだと分からないので施設名を頭に
            venue = FAC[code] + (" " + venue if venue and venue != HOME.get(code) else "")
        venue = re.sub(r"^(?:会場|場所|開催場所)\s*[:：]?\s*", "", venue)[:60]
        if "z" in code:
            venue = re.sub(r"\s*(?:【料金】|演目).*$", "", venue)
        area = city(code[:2], d["addr"], d["venue"], d["area"], title, d["title"]) or HOME.get(code) or by_venue(code[:2], venue)
        if code == "43h":      # 県内のほかの市のホールでの公演が多い：「荒尾総合文化センター」→ 荒尾市
            city(code[:2], ""); area = next((x for x in CITY.get(code[:2], []) if len(x) >= 3 and x[:-1] in venue), area)
        num = re.findall(r"[0-9a-z]+", urllib.parse.urlparse(u).path + "?" + urllib.parse.urlparse(u).query)
        num = (re.sub(r"[^0-9a-z]", "", u.rstrip("/").split("/")[-1].replace("detail", "").replace("events", "").replace("html", "").replace("searchevent", "").replace("php", "")) or num[-1])[-24:]
        for a, z in live[:6]:
            evs.append({"id": f"pk{code}-{num}" + (f"-{a:%m%d}" if len(live) > 1 else ""), "title": title, "pref": code[:2], "area": area, "venue": venue or area or PREFS[int(code[:2]) - 1],
                        "cat": "ライブ" if code in HALL and cat(title, venue) in ("フェス・祭り", "公園・庭園") and "ホール" in venue and not re.search(r"講演|フォーラム|講座|大会|セミナー|教室|ツアー", title) else cat(title, venue), "start": a.isoformat(), "end": z.isoformat(), "url": d["link"] or u, "src": name, "_u": u})
    evs = list({e["id"]: e for e in sorted(evs, key=lambda e: "/event" in e["_u"])}.values())     # 新潟：同じ番号の spot と event があれば event
    for e in evs:
        u = e.pop("_u")
        if len(seen_link.get(e["url"], ())) > 1:
            e["url"] = u
    return evs, st, len(links)

def main():
    want = [a for a in sys.argv[1:] if a in SITES] or list(SITES)
    try:
        cache = json.load(open(CACHE, encoding="utf-8"))
    except Exception:
        cache = {}
    cur = json.load(open(EVENTS, encoding="utf-8"))
    events = cur["events"]
    subs = {c: {} for c in want}
    res = {}
    def run(c):
        local = dict(cache)
        try:
            r = site(c, local)
        except Exception as ex:
            r = ex
        return c, r, {u: v for u, v in local.items() if cache.get(u) is not v or True}
    with cf.ThreadPoolExecutor(12) as ex:
        for c, r, local in ex.map(run, want):
            res[c] = r
            rx = SITES[c][2]
            for u, v in local.items():
                if re.search(rx, u):
                    cache[u] = v
    total = 0
    for c in want:
        r = res[c]
        name = PREFS[int(c[:2]) - 1] + " " + SITES[c][0][:12]
        old = [e for e in events if e["id"].startswith(f"pk{c}-")]
        if isinstance(r, Exception):
            print(f"{c} {name}：取れなかった（そのまま {len(old)} 件）: {r}"); continue
        evs, st, n = r
        if n == 0 or (st["err"] and st["err"] > n * 0.5):
            print(f"{c} {name}：読めなかった（そのまま {len(old)} 件）", st); continue
        rest = [e for e in events if not e["id"].startswith(f"pk{c}-")]
        others = [e for e in rest if e["pref"] == c[:2]]
        keep = []
        en = {e["id"]: e["en"] for e in old if e.get("en")}
        for e in evs:
            if any(same(e, x) for x in others) or any(same(e, x) and e["start"] == x["start"] for x in keep):
                continue
            if e["id"] in en:
                e["en"] = en[e["id"]]
            keep.append(e)
        events = rest + keep
        total += len(keep)
        print(f"{c} {name}：{len(keep)} 件（前 {len(old)}） 一覧{st['link']} 日付なし{st['nodate']} 期間外{st['old']} 長い{st['long']} 除外{st['ng']} 失敗{st['err']} 重なり{len(evs) - len(keep)}")
    print("合計", total)
    # 60日さわっていない控えは捨てる
    lim = (TODAY - datetime.timedelta(days=60)).isoformat()
    cache = {u: v for u, v in cache.items() if v[0] >= lim}
    json.dump(dict(sorted(cache.items())), open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    if os.environ.get("DRY"):
        json.dump(events, open(os.environ.get("DRY_OUT", "/tmp/pref_dry.json"), "w"), ensure_ascii=False); return
    try:   # 手で外すと決めたイベント（リンク切れ・イベントでないもの。tools/event_drop.json）。毎日の差分で戻ってきても外す
        drop = json.load(open(os.path.join(ROOT, "tools", "event_drop.json"), encoding="utf-8"))["drop"]
        events = [e for e in events if e["id"] not in drop]
    except Exception as ex:
        print("event_drop.json が読めない:", ex)
    events.sort(key=lambda e: (e["start"], e["id"]))
    with open(EVENTS, "w", encoding="utf-8") as f:   # sync.py と同じ書き方
        json.dump({"schema": 1, "updated": cur.get("updated", ""), "events": events}, f, ensure_ascii=False, indent=1)
        f.write("\n")

if __name__ == "__main__":
    main()
