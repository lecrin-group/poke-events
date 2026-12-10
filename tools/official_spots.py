# official_spots.py — 地図（OSM）に載っていないお店を、運営会社の公式の店舗一覧から足す
# 2026-12-06 ナギサ「猫カフェや犬カフェや小豚とか、全国の公式サイトから集めて増やして」
# 取り先（運営会社の公式サイトの店舗ページだけ。まとめサイトは使わない）
#   moff   株式会社MOFF https://moff-moff.jp/（アニマルカフェ・猫カフェ。イオンモール・ららぽーとなど全国）
#   mocha  猫カフェ MOCHA https://catmocha.jp/shoplist/
#   mipig  マイクロブタカフェ mipig cafe https://mipig.cafe/
#   harry  ハリネズミカフェ HARRY https://harinezumi-cafe.com/store/
#   teamlab チームラボの国内の常設展（https://www.teamlab.art/jp/e/ の「常設」）。2026-12-06 ナギサ「まさかのチームラボ入ってない」
#           地図（OSM）は英語名だけで「チームラボ」で探せなかった → 日本語名で入れて、近くの地図側の teamLab は外す
# しくみ
# - 店舗ページの「住所」を国土地理院の住所検索で緯度経度にする（結果は tools/official_geocache.json にためる）
# - 海外の店（住所が日本で見つからない）は入れない
# - spots/<県>.json に id「of-<取り先>-<店>」で入れる。同じ店が地図側（OSM）にもあれば（150m 以内の同じジャンル）地図側を外して公式を残す
# - 取り先が取れなかったときは、その取り先の前回の分をそのまま残す（tools/official_spots.json に前回の結果をためている）
# - sync.yml（毎日）と spots.yml（地図の作り直しのあと）で動く
# 取り先を足すときは SOURCES に足す
import json, os, re, sys, math, time, urllib.request, urllib.parse, html

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from flea import addr, get, text   # 住所 → (県コード, 市区町村) は flea.py と同じもの

UA = {"User-Agent": "Mozilla/5.0 poke-events-official-spots"}
PREF_RE = r"(北海道|東京都|京都府|大阪府|[^\s]{2,3}県)"

def page(url):
    try:
        h = get(url)
    except Exception as ex:
        print("店のページが取れなかった:", url, ex); return "", "", ""
    t = text(h)
    ti = re.search(r"<title>(.*?)</title>", h, re.S)
    return h, t, (re.sub(r"\s+", " ", ti.group(1)).strip() if ti else "")

def find_addr(t):
    t = re.sub(r"[‐‑‒–—―−－ー](?=\d)", "-", t)
    # 「住所」の後ろ → なければ県名で始まる住所。〒は外す。建物名（空白の後ろ）は外す
    m = re.search(r"(?:住所|所在地)\s*[：:]?\s*(?:〒?\s*\d{3}-?\d{4}\s*)?([^\s]{4,60})", t)
    if m and re.search(r"\d", m.group(1)):
        return m.group(1)
    for m in re.finditer(PREF_RE + r"[^\s]{2,50}", t):
        s = m.group(0)
        if re.search(r"\d", s) and not re.search(r"第\d|号証|許可|登録", s):
            return s
    return ""

def links(url, pat):
    h = get(url)
    base = url
    out = []
    for u in re.findall(r'href="([^"#?]+)"', h):
        u = urllib.parse.urljoin(base, u)
        if re.search(pat, u) and u not in out:
            out.append(u)
    return out

def name_of(title, prefix=""):
    n = re.split(r"[｜|]", title)[0].strip()
    n = re.sub(r"^店舗案内\s*", "", n)
    if prefix and prefix.lower().replace(" ", "") not in n.lower().replace(" ", ""):
        n = prefix + " " + n
    return n

# ---------- 取り先 ----------
def src_moff():
    out = []
    for u in links("https://moff-moff.jp/", r"^https://moff-moff\.jp/(animal-cafe|cat-cafe)/shop/[a-z0-9-]+/$"):
        _, t, ti = page(u)
        out.append({"key": u.rstrip("/").split("/")[-1], "name": name_of(ti), "addr": find_addr(t), "url": u})
    return out

def src_mocha():
    out = []
    for u in links("https://catmocha.jp/shoplist/", r"^https://catmocha\.jp/shop/[a-z0-9-]+/$"):
        _, t, ti = page(u)
        out.append({"key": u.rstrip("/").split("/")[-1], "name": name_of(ti, "猫カフェ MOCHA"), "addr": find_addr(t), "url": u})
    return out

def src_mipig():
    out = []
    for u in links("https://mipig.cafe/", r"^https://mipig\.cafe/locations/[a-z0-9-]+/$"):
        _, t, ti = page(u)
        out.append({"key": u.rstrip("/").split("/")[-1], "name": name_of(ti, "mipig cafe"), "addr": find_addr(t), "url": u})
    return out

def src_harry():
    out = []
    for u in links("https://harinezumi-cafe.com/store/", r"^https://harinezumi-cafe\.com/store/[a-z0-9-]+/$"):
        _, t, ti = page(u)
        out.append({"key": u.rstrip("/").split("/")[-1], "name": name_of(ti), "addr": find_addr(t), "url": u})
    return out

# チームラボ：公式サイトの展示ページの「住所」をそのまま書いた（2026-12-06 に確認）。常設が増えたら足す・終わったら消す
TEAMLAB = [
    ("planets", "チームラボプラネッツ TOKYO", "teamLab Planets TOKYO", "東京都江東区豊洲6-1-16", "https://www.teamlab.art/jp/e/planets/"),
    ("borderless", "チームラボボーダレス（麻布台ヒルズ）", "teamLab Borderless", "東京都港区虎ノ門5-9", "https://www.teamlab.art/jp/e/tokyo/"),
    ("kyoto", "チームラボ バイオヴォルテックス 京都", "teamLab Biovortex Kyoto", "京都府京都市南区東九条東岩本町21-5", "https://www.teamlab.art/jp/e/kyoto/"),
    ("botanical", "チームラボ ボタニカルガーデン 大阪", "teamLab Botanical Garden Osaka", "大阪府大阪市東住吉区長居公園1-23", "https://www.teamlab.art/jp/e/botanicalgarden/"),
    ("field", "チームラボ：風と雨と太陽の草原", "teamLab Field (Higashiosaka)", "大阪府東大阪市若江東町1-1-15", "https://www.teamlab.art/jp/e/field/"),
    ("forest", "チームラボフォレスト 福岡", "teamLab Forest Fukuoka", "福岡県福岡市中央区地行浜2-2-6", "https://www.teamlab.art/jp/e/forest/"),
    ("mifuneyama", "チームラボ 廃墟と遺跡：淋汗茶の湯（御船山楽園）", "teamLab Mifuneyama Rakuen", "佐賀県武雄市武雄町大字武雄4100", "https://www.teamlab.art/jp/e/mifuneyamarakuen-sauna/"),
    ("matama", "チームラボギャラリー真玉海岸", "teamLab Gallery Matama Beach", "大分県豊後高田市臼野4467-3", "https://www.teamlab.art/jp/e/flowers_bungotakada/"),
    ("okinawa", "チームラボ 学ぶ！未来の遊園地 沖縄", "teamLab Future Park Okinawa", "沖縄県那覇市おもろまち4-1", "https://www.teamlab.art/jp/e/futurepark-okinawa/"),
]
def src_teamlab():
    return [{"key": k, "name": n, "en": en, "addr": a, "url": u, "aka": "チームラボ teamLab"} for k, n, en, a, u in TEAMLAB]

# ボートレース場（全国24場）：BOAT RACE オフィシャル https://www.boatrace.jp/owpc/pc/site/place/stadium/ の各場の「所在地」と「WEBサイト」
# 2026-12-06 ナギサ「戸田ボートレースも入ってない」（地図側は 6 場だけ・「川遊び」「展望」に入っていた）
def src_boatrace():
    out = []
    for i in range(1, 25):
        u = f"https://www.boatrace.jp/owpc/pc/site/place/stadium/br{i:02d}/"
        h, t, _ = page(u)
        if not h:
            continue
        nm_ = re.search(r"([^\s]{1,6}ボートレース場)", t)
        ad = re.search(r"所在地\s*〒?\s*[\d‐-]+\s*([^\s]+)", t)
        web = re.search(r"WEBサイト\s*(https?://[^\s]+)", t)
        if not (nm_ and ad):
            print("boatrace：読めなかった", u); continue
        place = nm_.group(1).replace("ボートレース場", "")
        site = web.group(1) if web else u
        if site.startswith("http://"):
            site = "https://" + site[7:]
        out.append({"key": f"{i:02d}", "name": nm_.group(1), "en": f"Boat Race {place}", "addr": ad.group(1), "url": site,
                    "aka": f"ボートレース{place} 競艇 {place}競艇 BOAT RACE"})
    return out

# 有名なのに地図側に無い・名前が違う所（公式サイトの住所）。2026-12-06 ナギサ「ハワイアンズも入ってない」
MAJOR = [
    ("hawaiians", "スパリゾートハワイアンズ", "Spa Resort Hawaiians", "福島県いわき市常磐藤原町蕨平50", "https://www.hawaiians.co.jp/", "遊園地・テーマパーク", "ウォーターパーク", "ハワイアンズ 温泉 プール"),
]
def src_major():
    return [{"key": k, "name": n, "en": en, "addr": a, "url": u, "grp": g, "cat": c, "aka": aka} for k, n, en, a, u, g, c, aka in MAJOR]


# ---------- キャラクター・コンテンツの公式ショップ（2026-12-09 ナギサ「渋谷PARCOのポケモンセンター・CAPCOM・ゴジラ・Nintendo・ジャンプ…全国の入れといて」）
# どれも各ブランドの公式サイトの店舗ページ・店舗一覧から。ジャンル「公式キャラクターショップ」（ポップカルチャー）
CHARA = ("ポップカルチャー", "公式キャラクターショップ")

def lines_of(h):
    h = re.sub(r"(?s)<(script|style).*?</\1>", "", h)
    h = re.sub(r"<br\s*/?>", "\n", h, flags=re.I)
    t = re.sub(r"<[^>]+>", "\n", h).replace("&nbsp;", " ").replace("&amp;", "&")
    t = re.sub(r"[ \t　]+", " ", t)
    return [l.strip() for l in t.split("\n") if l.strip()]

LP_STOP = re.compile(r"住所|営業時間|定休日|電話|TEL|^〒|^※|\d{1,2}\s*[:：]\s*\d{2}|準じ|^[（(]|施設面積|坪|MORE|アプリ|^ジャンプショップ$|ADDRESS|ACCESS|^\d|年中無休|不定休|休み|Google|地図|MAP|^-|徒歩|分$")
LP_ADDR = re.compile(r"(?:〒\s*\d{3}-?\d{4}\s*)?((?:北海道|東京都|京都府|大阪府|[^\s\d]{2,3}県)[^\s]{2,}\d[^\s]*)")

def listpage(url, back=8):
    """店舗一覧ページ：住所の行の少し上にある店名をとる → [(店名, 住所, 住所の次の行=建物・階)]"""
    L = lines_of(get(url)); out = []
    for i, l in enumerate(L):
        m = LP_ADDR.search(l)
        if not m:
            continue
        nm_ = None
        for j in range(i - 1, max(-1, i - back), -1):
            c = L[j]
            if LP_ADDR.search(c):
                break
            if LP_STOP.search(c) or len(c) > 40:
                continue
            nm_ = c; break
        if nm_:
            rest = l[m.end():].strip() or (L[i + 1] if i + 1 < len(L) and len(L[i + 1]) < 40 and re.search(r"\d\s*[FＦ階]|館|ビル|モール|PARCO|パルコ", L[i + 1]) else "")
            out.append((nm_, m.group(1), rest))
    return out

def keyof(s):
    return re.sub(r"[^0-9a-z]+", "-", urllib.parse.quote(s).lower())[-40:].strip("-")

def chara(prefix, rows, url, aka, must=""):
    out, seen = [], set()
    for nm_, ad, bld in rows:
        n = nm_ if (must and re.search(must, nm_)) else f"{prefix} {nm_}"
        if bld:
            n += f"（{bld[:30]}）"
        if n in seen:
            continue
        seen.add(n)
        out.append({"key": keyof(nm_), "name": n, "addr": ad, "url": url, "aka": aka, "grp": CHARA[0], "cat": CHARA[1]})
    return out

def src_pokemon():
    out = []
    for u in links("https://www.pokemon.co.jp/shop/", r"^https://shop\.pokemon\.co\.jp/ja/shop/pokemon(center|store|cafe)-[a-z0-9-]+/$"):
        _, t, ti = page(u)
        out.append({"key": u.rstrip("/").split("/")[-1], "name": re.split(r"\s*[｜|]\s*", ti)[0], "addr": find_addr(t), "url": u,
                    "aka": "ポケモンセンター ポケセン ポケモン Pokemon Center", "grp": CHARA[0], "cat": CHARA[1]})
    return out

# 任天堂のオフィシャルストア（https://www.nintendo.com/jp/officialstore/index.html の ADDRESS）
NINTENDO = [("tokyo", "Nintendo TOKYO（渋谷PARCO 6F）", "東京都渋谷区宇田川町15-1"), ("osaka", "Nintendo OSAKA（ルクア サウス 13F）", "大阪府大阪市北区梅田3-1-1"),
            ("kyoto", "Nintendo KYOTO（京都髙島屋S.C.［T8］7F）", "京都府京都市下京区御旅町35"), ("fukuoka", "Nintendo FUKUOKA（アミュプラザ博多 8F）", "福岡県福岡市博多区博多駅中央街1-1")]
def src_nintendo():
    return [{"key": k, "name": n, "addr": a, "url": "https://www.nintendo.com/jp/officialstore/index.html", "aka": "ニンテンドー 任天堂 Nintendo マリオ", "grp": CHARA[0], "cat": CHARA[1]} for k, n, a in NINTENDO]

# ガンダムベース（https://www.gundam-base.net/ の施設案内）
GUNDAM = [("tokyo", "THE GUNDAM BASE TOKYO（ダイバーシティ東京 プラザ 7F）", "東京都江東区青海1-1-10"), ("fukuoka", "THE GUNDAM BASE FUKUOKA（キャナルシティ博多 サウスビル 1F）", "福岡県福岡市博多区住吉1-2"),
          ("chitose", "THE GUNDAM BASE 新千歳空港（国内線ターミナル 4F）", "北海道千歳市美々"), ("shizuoka", "THE GUNDAM BASE BHCPDII（バンダイホビーセンター新工場）", "静岡県静岡市葵区長沼500-15"),
          ("shibuya", "ガンダムベース渋谷（渋谷PARCO 5F）", "東京都渋谷区宇田川町15-1"), ("nagoya", "THE GUNDAM BASE SATELLITE NAGOYA（イオンモールナゴヤドーム前 3F）", "愛知県名古屋市東区矢田南4-102-3"),
          ("kyoto", "THE GUNDAM BASE SATELLITE KYOTO（イオンモールKYOTO Sakura館 4F）", "京都府京都市南区西九条鳥居口町1"), ("sendai", "THE GUNDAM BASE SATELLITE SENDAI（仙台PARCO1 7F）", "宮城県仙台市青葉区中央1-2-3"),
          ("hiroshima", "THE GUNDAM BASE SATELLITE HIROSHIMA（イオンモール広島府中 3F）", "広島県安芸郡府中町大須2丁目1-1"), ("kanazawa", "THE GUNDAM BASE SATELLITE KANAZAWA（金沢フォーラス 4F）", "石川県金沢市堀川新町3-1")]
def src_gundam():
    return [{"key": k, "name": n, "addr": a, "url": "https://www.gundam-base.net/", "aka": "ガンダムベース ガンダム ガンプラ GUNDAM BASE", "grp": CHARA[0], "cat": CHARA[1]} for k, n, a in GUNDAM]

# ゴジラ・ストア（東宝の公式 https://tohoentertainmentonline.com/shop/pages/godzilla-officialstore.aspx 。販売店・POPUP は入れない）
GODZILLA = [("tokyo", "ゴジラ・ストア Tokyo（新宿マルイ アネックス 1F）", "東京都新宿区新宿3丁目1-26"), ("daiba", "ゴジラ・ストア Daiba（ダイバーシティ東京 プラザ 5F）", "東京都江東区青海1丁目1-10"),
            ("shibuya", "ゴジラ・ストア Shibuya（渋谷PARCO 6F）", "東京都渋谷区宇田川町15-1"), ("nagoya", "ゴジラ・ストア Nagoya（名古屋パルコ 西館 8F）", "愛知県名古屋市中区栄3丁目29-1"),
            ("osaka", "ゴジラ・ストア Osaka（心斎橋PARCO 6F）", "大阪府大阪市中央区心斎橋筋1丁目8-3"), ("umeda", "ゴジラ・ストア Umeda（NU茶屋町 7F）", "大阪府大阪市北区茶屋町10-12"),
            ("hakata", "ゴジラ・ストア Hakata（博多マルイ 2F）", "福岡県福岡市博多区博多駅中央街9-1")]
def src_godzilla():
    return [{"key": k, "name": n, "addr": a, "url": "https://tohoentertainmentonline.com/shop/pages/godzilla-officialstore.aspx", "aka": "ゴジラストア ゴジラ GODZILLA", "grp": CHARA[0], "cat": CHARA[1]} for k, n, a in GODZILLA]

def src_jump():
    return chara("ジャンプショップ", listpage("https://jumpshop-online.com/pages/shop"), "https://jumpshop-online.com/pages/shop", "ジャンプショップ JUMP SHOP 少年ジャンプ ジャンプ")
def src_mugiwara():
    rows = [r for r in listpage("https://www.mugiwara-store.com/shop/") if "出張" not in r[0]]
    return chara("ONE PIECE 麦わらストア", rows, "https://www.mugiwara-store.com/shop/", "麦わらストア ワンピース ONE PIECE")
def src_donguri():
    return chara("どんぐり共和国", listpage("https://www.benelic.com/donguri/shop-list/"), "https://www.benelic.com/donguri/shop-list/", "どんぐり共和国 ジブリ トトロ", must="どんぐり")
def src_disney():
    out = []
    for u in links("https://www.disney.co.jp/store/storeinfo", r"^https://www\.disney\.co\.jp/store/storeinfo/\d+/?$"):
        try:
            h = get(u)
        except Exception as e:
            print("店のページが取れなかった:", u, e); continue
        ti = re.search(r"<title>(.*?)</title>", h, re.S)
        n = re.split(r"\s*[｜|]\s*", html.unescape(ti.group(1)).strip())[0] if ti else ""
        ad = bld = ""
        m = re.search(r"〒\s*\d{3}-?\d{4}(.{0,700}?)(?:</a>|\(外部リンク)", h, re.S)
        if m:
            ls = [html.unescape(x).strip() for x in re.split(r"<[^>]+>|\n", m.group(1))]
            ls = [x for x in ls if x]
            for i, x in enumerate(ls):
                if re.match(r"(北海道|東京都|京都府|大阪府|.{2,3}県)", x):
                    ad = re.sub(r"\s+", "", x)
                    bld = ls[i + 1] if i + 1 < len(ls) and len(ls[i + 1]) <= 40 else ""
                    break
        if not n:
            continue
        if "ディズニーストア" not in n:
            n = "ディズニーストア " + n
        if bld and not re.search(r"外部|※", bld):
            n += f"（{bld[:30]}）"
        out.append({"key": u.rstrip("/").split("/")[-1], "name": n, "addr": ad, "url": u, "aka": "ディズニーストア ディズニー Disney Store", "grp": CHARA[0], "cat": CHARA[1]})
    return out

# キデイランド（https://www.kiddyland.co.jp/shoplist/ の各店ページ。リラックマストア・すみっコぐらしショップなどキデイランドの専門店も。閉店のお知らせがある店は入れない）
KL_ADDR = re.compile(r"^(?:〒\s*\d{3}\s*[-‐−ー]\s*\d{4}\s*)?((?:北海道|東京都|京都府|大阪府|[^\s\d]{2,3}県)\S*?[市区町村郡]\s?\S*?\d[^\s]*)\s*(.*)$")
def src_kiddy():
    base = "https://www.kiddyland.co.jp"
    out, seen = [], set()
    for path in sorted(set(re.findall(r'href="(/shoplist/[a-z0-9_]+/+)"', get(base + "/shoplist/")))):
        u = base + re.sub(r"/+$", "/", path)
        try:
            h = get(u)
        except Exception as e:
            print("店のページが取れなかった:", u, e); continue
        ti = re.search(r"<title>(.*?)</title>", h, re.S)
        title = re.split(r"\s*[｜|]\s*", html.unescape(ti.group(1)).strip())[0] if ti else ""
        L = lines_of(h)
        for i, l in enumerate(L):
            m = KL_ADDR.match(l)
            if not m or len(l) > 90:
                continue
            prev = L[i - 1] if i else ""
            if prev == "住所":
                nm_ = title
                bld = L[i + 1] if i + 1 < len(L) and len(L[i + 1]) <= 40 and not re.match(r"TEL|電話|FAX", L[i + 1]) else ""
            elif re.search(r"店|ストア|ショップ|SHOP", prev) and len(prev) <= 40:
                nm_ = prev; bld = m.group(2)
            else:
                continue
            if not nm_ or "ショップリスト" in nm_ or any("閉店" in x for x in L[max(0, i - 3):i]):
                continue
            nm_ = re.sub(r"^【[^】]*】\s*", "", html.unescape(nm_))
            if nm_ in seen:
                continue
            seen.add(nm_)
            n = nm_ + (f"（{bld[:30]}）" if bld else "")
            out.append({"key": keyof(nm_), "name": n, "addr": re.sub(r"\s+", "", m.group(1)).replace("－", "-").replace("‐", "-"), "url": u,
                        "aka": "キデイランド キディランド KIDDY LAND", "grp": CHARA[0], "cat": CHARA[1]})
    return out

# サンリオの直営店（サンリオ公式の店舗検索 https://stores.sanrio.co.jp/ 。各店ページの店名と住所）
def src_sanrio():
    out = []
    sm = get("https://stores.sanrio.co.jp/sitemap1.xml")
    for u in sorted(set(re.findall(r"<loc>(https://stores\.sanrio\.co\.jp/[0-9a-z]{7})</loc>", sm))):
        try:
            h = get(u)
        except Exception as e:
            print("店のページが取れなかった:", u, e); continue
        m = re.search(r'"name":"([^"]+)","address":\{"@type":"PostalAddress","streetAddress":"([^"]*)","addressLocality":"([^"]*)","addressRegion":"([^"]*)"', h)
        if not m:
            continue
        n, st_, city, pref = (html.unescape(x) for x in m.groups())
        out.append({"key": u.rsplit("/", 1)[1], "name": n, "addr": pref + city + st_, "url": u,
                    "aka": "サンリオショップ サンリオ Sanrio ハローキティ キティちゃん", "grp": CHARA[0], "cat": CHARA[1]})
    return out

# ---------- 2026-12-10 街のダーツ・ビリヤード・シーシャ（ナギサ「街のダーツバー、ビリヤード、シーシャも」）----------
# 地図（OSM）には全国で 200 件ほどしか無いので、チェーンの公式の店舗一覧から足す
#   bagus   BAGUS（バグース）https://www.bagus-99.com/shops/ のうち b_（ビリヤード・ダーツの店。bb_ はレストラン）
#   dartsup Darts UP（ダーツアップ）https://dartsup.co.jp/store
#   cstand  シーシャ カフェ&バー C.STAND https://c-stand-shisha.com/（地方ごとの店舗ページ）
def src_bagus():
    out, keys = [], []
    for pg in (1, 2, 3, 4, 5):
        try:
            h = get(f"https://www.bagus-99.com/shops/index.php?page={pg}")
        except Exception:
            break
        for k in re.findall(r"shops/(b_[a-z0-9_]+)/", h):
            if k not in keys:
                keys.append(k)
    for k in keys:
        u = f"https://www.bagus-99.com/shops/{k}/"
        _, t, ti = page(u)
        if "閉店" in ti:   # 閉店のお知らせのページは入れない
            continue
        n = re.split(r"\s*BAGUS\s*[|｜]|[|｜]", ti)[0].strip()
        out.append({"key": k, "name": n or "バグース", "addr": find_addr(html.unescape(t)), "url": u, "also": ["ダーツ"], "aka": "バグース BAGUS ビリヤード ダーツ"})
    return out

def src_dartsup():
    out = []
    for u in sorted(set(re.findall(r"https://dartsup\.co\.jp/store/[a-z0-9_-]+", get("https://dartsup.co.jp/store")))):
        _, t, ti = page(u)
        n = re.split(r"[｜|]", ti)[0].strip()
        out.append({"key": u.rsplit("/", 1)[1], "name": "Darts UP " + n, "addr": find_addr(t), "url": u, "aka": "ダーツアップ ダーツ"})
    return out

CSTAND_SKIP = {"about", "about_shisha", "about_shisha2", "drinkfood", "faq", "flavor", "gallery", "shop-list", "system", "bar", "news", "recruit", "contact", "company", "privacy"}
def src_cstand():
    keys = []
    for a in ("tokyo", "kanto", "kansai", "tokai", "kyushu", "koushinetsu", "chugoku-shikoku", "hokkaido", "tohoku"):
        try:
            h = get(f"https://c-stand-shisha.com/{a}-area/")
        except Exception:
            continue
        for k in re.findall(r"https://c-stand-shisha\.com/([a-z0-9_-]+)/", h):
            if k not in keys and k not in CSTAND_SKIP and not k.endswith("-area") and not k.startswith("wp-"):
                keys.append(k)
    out = []
    for k in keys:
        u = f"https://c-stand-shisha.com/{k}/"
        _, t, ti = page(u)
        n = re.sub(r"^【公式】\s*", "", re.split(r"\s[|｜]\s|[｜]", ti)[0]).strip()
        if "C.STAND" not in n:
            continue
        r = {"key": k, "name": n, "addr": find_addr(t), "url": u, "aka": "シースタンド シーシャ"}
        if "ダーツ" in n:
            r["also"] = ["ダーツ"]
        out.append(r)
    return out

SOURCES = [("moff", src_moff, "生きもの", "動物カフェ"), ("mocha", src_mocha, "生きもの", "動物カフェ"),
           ("mipig", src_mipig, "生きもの", "動物カフェ"), ("harry", src_harry, "生きもの", "動物カフェ"),
           ("teamlab", src_teamlab, "見る・学ぶ", "美術館・ギャラリー"),
           ("boatrace", src_boatrace, "スポーツ・体を動かす", "競馬・競輪・競艇"),
           ("major", src_major, "", ""),
           ("pokemon", src_pokemon, "", ""), ("nintendo", src_nintendo, "", ""), ("gundam", src_gundam, "", ""), ("godzilla", src_godzilla, "", ""),
           ("jump", src_jump, "", ""), ("mugiwara", src_mugiwara, "", ""), ("donguri", src_donguri, "", ""), ("disney", src_disney, "", ""),
           ("kiddy", src_kiddy, "", ""), ("sanrio", src_sanrio, "", ""),
           ("bagus", src_bagus, "夜・大人の遊び", "ビリヤード"), ("dartsup", src_dartsup, "夜・大人の遊び", "ダーツ"),
           ("cstand", src_cstand, "夜・大人の遊び", "シーシャ")]
# 近くの地図側（OSM）の同じ所を外すときの名前（ジャンルが違っていても外す）
DEDUPE = {"teamlab": (r"team ?lab|チームラボ", 600), "boatrace": (r"ボートレース|競艇|BOAT ?RACE|Boat ?Race|ボート ?レース", 900),
          "major": (r"ハワイアンズ$|^スパリゾートハワイアンズ$|Spa Resort Hawaiians", 500),
          "pokemon": (r"ポケモン|Pok[eé]mon", 200), "nintendo": (r"Nintendo|任天堂", 200), "gundam": (r"GUNDAM BASE|ガンダムベース", 200),
          "godzilla": (r"ゴジラ|Godzilla", 200), "jump": (r"ジャンプ ?ショップ|JUMP ?SHOP", 200), "mugiwara": (r"麦わら|ONE PIECE", 200),
          "donguri": (r"どんぐり", 200), "disney": (r"ディズニー|Disney", 200),
          "kiddy": (r"キデイランド|キディランド|KIDDY ?LAND|リラックマストア|すみっコ", 200), "sanrio": (r"サンリオ|Sanrio|SANRIO|キティ", 200),
          "bagus": (r"バグース|BAGUS|Bagus", 200), "dartsup": (r"Darts ?UP|ダーツ ?アップ|DARTS ?UP", 200), "cstand": (r"C\.? ?STAND|シースタンド", 200)}

# 別名（呼び名・カタカナ・略称）。地図側の名前がぴったり同じスポットに aka として付ける → 検索で当たる
# 2026-12-06 ナギサ「宮下パークも英語で検索しないと出ない」「アメ横もない」
ALIAS_P = os.path.join(HERE, "aliases.json")

# ---------- 住所 → 緯度経度 ----------
GC_PATH = os.path.join(HERE, "official_geocache.json")
GC = json.load(open(GC_PATH, encoding="utf-8")) if os.path.exists(GC_PATH) else {}

def geocode(a):
    if a in GC:
        return GC[a]
    r = None
    try:
        req = urllib.request.Request("https://msearch.gsi.go.jp/address-search/AddressSearch?q=" + urllib.parse.quote(a), headers=UA)
        res = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
        if res:
            lon, lat = res[0]["geometry"]["coordinates"]
            r = {"lat": round(lat, 5), "lon": round(lon, 5), "title": res[0]["properties"]["title"]}
        time.sleep(0.3)
    except Exception as ex:
        print("住所検索できなかった:", a, ex)
        return None
    if r is None and re.search(r"(東|西)入|[上下]ル|[上下]る", a):   # 京都の「〇〇通△△東入」は国土地理院で引けない → 町名だけで引き直す
        b = re.sub(r"(?<=[区市])[^区市]*?通[^区市]*?(?:東入|西入|上ル|下ル|上る|下る)(?:\d+丁目)?", "", a, count=1)
        if b != a:
            r = geocode(b)
    GC[a] = r
    return r

def dist(a, b):
    return math.hypot((a["lat"] - b["lat"]) * 111000, (a["lon"] - b["lon"]) * 91000)

def dup_named(o, s):
    sid = o["id"].split("-")[1]
    if sid not in DEDUPE:
        return False
    rx, m = DEDUPE[sid]
    return bool(re.search(rx, s["name"] + " " + s.get("en", ""), re.I)) and dist(o, s) < m

def main():
    store_p = os.path.join(HERE, "official_spots.json")
    store = json.load(open(store_p, encoding="utf-8")) if os.path.exists(store_p) else {}
    for sid, fn, grp, cat in SOURCES:
        try:
            raw = fn()
        except Exception as ex:
            print(f"{sid}：取れなかった（前回のまま）:", ex); continue
        spots = []
        for r in raw:
            if not r["addr"]:
                print(f"{sid}：住所が読めなかった", r["url"]); continue
            g = geocode(r["addr"])
            if not g:
                print(f"{sid}：日本の住所で見つからない（海外の店かも）", r["addr"], r["url"]); continue
            pref, area = addr(g["title"])
            # 住所検索は似た地名に当ててしまうことがある（台北の店が岩手県に、など）。元の住所に県名か市区町村名が入っていなければ入れない
            city = re.sub(r"^.+?[郡市](?=.+[区町村]$)", "", area) if area else ""
            if not pref or not (g["title"][:3] in r["addr"] or (city and city in r["addr"])):
                print(f"{sid}：住所が合わない（入れない）", r["addr"], "→", g["title"]); continue
            spots.append({"id": f"of-{sid}-{r['key']}", "name": r["name"], "grp": r.get("grp") or grp, "cat": r.get("cat") or cat, "pref": pref, "area": area,
                          "lat": g["lat"], "lon": g["lon"], "url": r["url"]})
            if r.get("en"):
                spots[-1]["en"] = r["en"]
            if r.get("aka"):
                spots[-1]["aka"] = r["aka"]
            if r.get("also"):   # ほかのジャンルにも出す（2026-12-10。例：バグース → ビリヤード＋ダーツ）
                spots[-1]["also"] = r["also"]
        if len(spots) < len(store.get(sid, [])) * 0.5:
            print(f"{sid}：{len(spots)} 件しか取れない（前回 {len(store[sid])} 件）→ 前回のまま"); continue
        store[sid] = spots
        print(f"{sid}：{len(spots)} 件")
    json.dump(GC, open(GC_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    json.dump(store, open(store_p, "w", encoding="utf-8"), ensure_ascii=False, indent=0)

    # spots/<県>.json に入れる
    allo = [s for v in store.values() for s in v]
    global ALIAS
    ALIAS = {k: v for k, v in json.load(open(ALIAS_P, encoding="utf-8")).items() if not k.startswith("_")} if os.path.exists(ALIAS_P) else {}
    by = {}
    for s in allo:
        by.setdefault(s["pref"], []).append(s)
    idx_p = os.path.join(ROOT, "spots", "index.json")
    idx = json.load(open(idx_p, encoding="utf-8"))
    for s in allo:   # 公式の店だけのジャンル（公式キャラクターショップなど）も、大分類と絞り込みに出す
        g = idx["groups"].setdefault(s["grp"], [])
        if s["cat"] not in g:
            g.append(s["cat"])
        if s["cat"] not in idx["genres"]:
            idx["genres"].append(s["cat"])
    removed = 0
    for f in sorted(os.listdir(os.path.join(ROOT, "spots"))):
        if not re.fullmatch(r"\d\d\.json", f):
            continue
        pref = f[:2]
        p = os.path.join(ROOT, "spots", f)
        d = json.load(open(p, encoding="utf-8"))
        mine = by.get(pref, [])
        keep = []
        for s in d["spots"]:
            if s["id"].startswith("of-"):
                continue
            # 同じ店（150m 以内の同じジャンル）。チームラボは地図側のジャンルがばらばらなので、名前に teamLab があれば 600m 以内で外す
            if any((o["cat"] == s["cat"] and dist(o, s) < 150) or dup_named(o, s) for o in mine):
                removed += 1; continue
            keep.append(s)
        for s in keep:
            a = ALIAS.get(s["name"])
            if a:
                s["aka"] = a
            elif "aka" in s:
                del s["aka"]
        lst = sorted(keep + mine, key=lambda s: (s.get("area", ""), s["cat"], s["name"]))
        if lst == d["spots"]:
            continue
        with open(p, "w", encoding="utf-8") as fo:   # build_spots.py と同じ書き方
            fo.write('{"schema":1,"updated":"%s","source":"%s","spots":[\n' % (d.get("updated", ""), d.get("source", "")))
            fo.write(",\n".join(json.dumps(s, ensure_ascii=False, separators=(",", ":")) for s in lst))
            fo.write("\n]}\n")
        cats = {}
        for s in lst:
            cats[s["cat"]] = cats.get(s["cat"], 0) + 1
        idx["prefs"][pref] = {"n": len(lst), "url": sum(1 for s in lst if "url" in s), "cats": cats}
    with open(idx_p, "w", encoding="utf-8") as fo:
        json.dump(idx, fo, ensure_ascii=False, indent=1)
    print(f"公式の店 {len(allo)} 件を入れた（地図側の同じ店 {removed} 件を外した）")

if __name__ == "__main__":
    main()
