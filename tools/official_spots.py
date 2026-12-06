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
import json, os, re, sys, math, time, urllib.request, urllib.parse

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
    return [{"key": k, "name": n, "en": en, "addr": a, "url": u} for k, n, en, a, u in TEAMLAB]

SOURCES = [("moff", src_moff, "生きもの", "動物カフェ"), ("mocha", src_mocha, "生きもの", "動物カフェ"),
           ("mipig", src_mipig, "生きもの", "動物カフェ"), ("harry", src_harry, "生きもの", "動物カフェ"),
           ("teamlab", src_teamlab, "見る・学ぶ", "美術館・ギャラリー")]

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
    GC[a] = r
    return r

def dist(a, b):
    return math.hypot((a["lat"] - b["lat"]) * 111000, (a["lon"] - b["lon"]) * 91000)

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
            spots.append({"id": f"of-{sid}-{r['key']}", "name": r["name"], "grp": grp, "cat": cat, "pref": pref, "area": area,
                          "lat": g["lat"], "lon": g["lon"], "url": r["url"]})
            if r.get("en"):
                spots[-1]["en"] = r["en"]
        if len(spots) < len(store.get(sid, [])) * 0.5:
            print(f"{sid}：{len(spots)} 件しか取れない（前回 {len(store[sid])} 件）→ 前回のまま"); continue
        store[sid] = spots
        print(f"{sid}：{len(spots)} 件")
    json.dump(GC, open(GC_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    json.dump(store, open(store_p, "w", encoding="utf-8"), ensure_ascii=False, indent=0)

    # spots/<県>.json に入れる
    allo = [s for v in store.values() for s in v]
    by = {}
    for s in allo:
        by.setdefault(s["pref"], []).append(s)
    idx_p = os.path.join(ROOT, "spots", "index.json")
    idx = json.load(open(idx_p, encoding="utf-8"))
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
            if any((o["cat"] == s["cat"] and dist(o, s) < 150) or (o["id"].startswith("of-teamlab-") and re.search(r"team ?lab|チームラボ", s["name"] + " " + s.get("en", ""), re.I) and dist(o, s) < 600) for o in mine):
                removed += 1; continue
            keep.append(s)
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
