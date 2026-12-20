# build_spots.py — 全国の常設スポット（spots/）を OpenStreetMap から作る
# 使い方: python3 tools/build_spots.py --pbf japan-latest.osm.pbf   （2026-12-03〜 いつもはこれ。Geofabrik の日本全体のファイルを読む・tools/osm_pbf.py）
#         python3 tools/build_spots.py [OSMのJSON]   （引数が無ければ Overpass から取る。Overpass は混んでいて全国分は取れないことが多い）
# 出力: spots/<県コード>.json（その県のスポット）と spots/index.json（県ごとの件数・ジャンル）
# データの出典: © OpenStreetMap contributors（ODbL 1.0）。spots/ は ODbL で公開する（spots/LICENSE.md）
# 月1回くらい回せば、閉店（OSM から消えたもの）と新規開店（OSM に増えたもの）が入れかわる
import sys, os, re, json, math, time, datetime, subprocess, urllib.request, urllib.parse
import concurrent.futures as cf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "spots")
JST = datetime.timezone(datetime.timedelta(hours=9))
# 2026-12-02 混んでいて1回目は全部失敗しがち。2回目以降は mail.ru で取れていたので mail.ru を先頭に。private.coffee は予備で最後
MIRRORS = ["https://maps.mail.ru/osm/tools/overpass/api/interpreter",
           "https://overpass-api.de/api/interpreter",
           "https://overpass.kumi.systems/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]
# ジャンルと取り方は spot_genres.py（2026-11-26 ナギサの ○△× に合わせて約100ジャンル・16大分類）
sys.path.insert(0, HERE)
from spot_genres import QUERIES, GROUPS, R as GENRE_RULES, classify, also, MINOR, minor_ng

def fetch():
    els = []
    for q in QUERIES:
        for u in MIRRORS * 3:
            r = subprocess.run(["curl", "-sS", "-m", "420", u, "--data-urlencode", "data=" + q], capture_output=True)
            try:
                els += json.loads(r.stdout)["elements"]; break
            except Exception:
                body = r.stdout.decode("utf-8", "replace")
                msg = " ".join((re.findall(r"<strong[^>]*>(.*?)</strong>\s*([^<]*)", body) or [("", body[:120].replace("\n", " "))])[0])
                print("取れなかった:", u, r.stderr.decode()[:120], msg, flush=True)
                time.sleep(30)   # 混んでいるときは少し待つ
        else:
            sys.exit("Overpass から取れなかった（今のデータはそのまま）")
    return els

def load_geo():
    g = json.load(open(os.path.join(HERE, "jp_geo.json"), encoding="utf-8"))
    pts = []
    for pref, s in g.items():
        for row in s.split(";"):
            n, la, lo = row.split(",")
            pts.append((float(la), float(lo), pref, n))
    return pts

def nearest(pts, la, lo):
    best, bd = None, 1e9
    c = math.cos(math.radians(la))
    for p in pts:
        d = (p[0] - la) ** 2 + ((p[1] - lo) * c) ** 2
        if d < bd:
            best, bd = p, d
    return best

UA = "esj-spots-builder/1.0 (+https://github.com/lecrin-group/poke-events)"

def get(url, t=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
    with urllib.request.urlopen(req, timeout=t) as r:
        return r.read().decode("utf-8")

def muni_table():
    js = get("https://maps.gsi.go.jp/js/muni.js")
    m = {}
    for code, v in re.findall(r'MUNI_ARRAY\["(\d+)"\] = \'([^\']+)\'', js):
        f = v.split(",")
        m[int(code)] = ("%02d" % int(f[0]), f[3].replace("\u3000", ""))
    return m

def geocode(rows):
    # 国土地理院の住所検索（逆ジオコーダ）で市区町村を決める。結果は tools/spots_geocache.json にためて次から聞かない
    path = os.path.join(HERE, "spots_geocache.json")
    cache = json.load(open(path)) if os.path.exists(path) else {}
    try:
        muni = muni_table()
    except Exception as e:
        print("市区町村表が取れなかった（近い役所で代用）:", e); return
    def ask(key):
        la, lo = key.split(",")
        for _ in range(3):
            try:
                return key, json.loads(get(f"https://mreversegeocoder.gsi.go.jp/reverse-geocoder/LonLatToAddress?lat={la}&lon={lo}"))["results"]["muniCd"]
            except Exception:
                pass
        return key, None
    keys = {f"{s['lat']:.4f},{s['lon']:.4f}" for s in rows} - set(cache)
    with cf.ThreadPoolExecutor(4) as ex:
        for k, v in ex.map(ask, sorted(keys)):
            if v:
                cache[k] = v
    json.dump(cache, open(path, "w"), separators=(",", ":"))
    hit = 0
    for s in rows:
        c = cache.get(f"{s['lat']:.4f},{s['lon']:.4f}")
        if c and int(c) in muni:
            s["pref"], s["area"] = muni[int(c)]; hit += 1
    print(f"市区町村：地理院で {hit}/{len(rows)} 件")

def wikidata_urls(rows):
    # OSM に公式サイトが無くても、Wikidata（CC0）に公式サイト（P856）があれば使う
    need = [s for s in rows if "url" not in s and s.get("wd")]
    got = {}
    for i in range(0, len(need), 200):
        ids = " ".join("wd:" + s["wd"] for s in need[i:i + 200] if re.match(r"^Q\d+$", s["wd"]))
        q = "SELECT ?i ?w WHERE { VALUES ?i {%s} ?i wdt:P856 ?w }" % ids
        for t in range(3):   # 混んでいると 1分に1回まで（429）になるので、待ってやり直す
            try:
                r = json.loads(get("https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": q}), 60))
                for b in r["results"]["bindings"]:
                    got.setdefault(b["i"]["value"].rsplit("/", 1)[1], b["w"]["value"])
                break
            except Exception as e:
                print("Wikidata 失敗（待ってやり直す）:", e, flush=True)
                time.sleep(65)
    n = 0
    for s in need:
        u = got.get(s["wd"])
        if u and official({"website": u}) and "url" not in s:
            s["url"] = official({"website": u}); n += 1
    print(f"公式サイト：Wikidata から {n} 件足した")

# 2026-12-13 ナギサ「現在地から近い順で探すと、ちっちゃい神社や神社にも満たない施設が多い。あまりにもちっちゃい神社系は消していい」
# 神社・お寺は「公式サイトがある」「Wikipedia などの記事が2つ以上（Wikidata の sitelinks ≧ 2）」「名前が〇〇神宮・〇〇大社・〇〇八幡宮など」だけ残す
# 本殿・拝殿・祠・鳥居など、神社の中の建物だけのものは消す。大仏・観音像は「公式サイトか Wikidata がある」か名前が大仏・大観音だけ（道ばたの馬頭観音などを消す）
# sitelinks は tools/wd_sitelinks.json にためておく（Wikidata が混んでいて聞けないときはそれを使う。そこにも無いものは残す）
BIG_WORSHIP = r"神宮|大社|八幡宮|天満宮|天満神社|東照宮|稲荷大社|大神宮|一宮|一之宮|総本山|大本山|本山|護国神社|国分寺|大仏|大観音"
PART_WORSHIP = r"(本殿|拝殿|社殿|神殿|幣殿|祠|随神門?|随身門|鳥居|神楽殿|手水舎|摂社|末社|境内社)[)）]?$"

def worship_sitelinks(rows):
    p = os.path.join(HERE, "wd_sitelinks.json")
    try:
        cache = json.load(open(p, encoding="utf-8"))
    except Exception:
        cache = {}
    if os.environ.get("SKIP_WIKIDATA"):
        return cache
    ids = sorted({s["wd"] for s in rows if s["cat"] in ("神社", "お寺") and re.match(r"^Q\d+$", s.get("wd", ""))})
    got = 0
    for i in range(0, len(ids), 300):
        q = "SELECT ?i ?n WHERE { VALUES ?i {%s} ?i wikibase:sitelinks ?n }" % " ".join("wd:" + x for x in ids[i:i + 300])
        for t in range(3):
            try:
                r = json.loads(get("https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": q}), 90))
                for b in r["results"]["bindings"]:
                    cache[b["i"]["value"].rsplit("/", 1)[1]] = int(b["n"]["value"]); got += 1
                break
            except Exception as e:
                print("Wikidata（記事の数）失敗（待ってやり直す）:", e, flush=True)
                time.sleep(65)
    print(f"神社・お寺の記事の数：Wikidata から {got}/{len(ids)} 件", flush=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(cache.items())), f, separators=(",", ":"))
    return cache

def small_worship(s, links):
    c = s["cat"]
    if c not in ("神社", "お寺", "大仏・観音像"):
        return False
    nm = s["name"]
    if c != "大仏・観音像" and re.search(PART_WORSHIP, nm):
        return True
    if "url" in s or re.search(BIG_WORSHIP, nm):
        return False
    if c == "大仏・観音像":
        return not s.get("wd")
    n = links.get(s.get("wd", ""))
    if n is None:
        return not s.get("wd")   # Wikidata も無い → 小さい。Wikidata はあるが数が分からない → 残す
    return n < 2

def drop_small_worship(rows):
    links = worship_sitelinks(rows)
    before = len(rows)
    rows[:] = [s for s in rows if not small_worship(s, links)]
    print(f"小さい神社・お寺・観音像を {before - len(rows)} 件外した", flush=True)

def bad_sites():
    # ドメインが切れて別の業者（オンラインカジノなど）に取られた公式サイト。ここに載せたドメインは公式URLにしない
    p = os.path.join(HERE, "bad_sites.txt")
    if not os.path.exists(p):
        return set()
    return {l.split("#")[0].strip().lower() for l in open(p, encoding="utf-8") if l.split("#")[0].strip()}
BAD = bad_sites()
# 公式サイトの差しかえ（OSM の URL が古いとき）。id → URL
FIX_URL = {"n5471047452": "https://www.tbs.co.jp/sacas/"}   # 赤坂サカス（sacas.net は他人に取られた）

def official(t):
    u = t.get("website") or t.get("contact:website") or t.get("url") or ""
    u = u.split(";")[0].strip()
    if u and not re.match(r"^https?://", u):
        u = "https://" + u
    # SNS やまとめは公式サイト扱いしない
    host = (urllib.parse.urlparse(u).hostname or "").lower() if u else ""
    if host and any(host == b or host.endswith("." + b) for b in BAD):
        return ""
    if re.search(r"facebook\.com|twitter\.com|x\.com/|instagram\.com|tabelog|jalan\.net|walkerplus|wikipedia", u):
        return ""
    return u

def keep(t, gid):
    if not t.get("name"):
        return False
    if t.get("disused") or t.get("abandoned") or t.get("access") == "private":
        return False
    notable = bool(official(t) or t.get("wikidata") or t.get("wikipedia"))
    # 庭園・展望台・ボウリングは数が多くて個人の庭や小さいものも入るので、有名なものだけ
    if gid in ("garden", "tower") and not (notable or t.get("tourism") == "attraction"):
        return False
    if t.get("leisure") == "bowling_alley" and not notable:
        return False
    return True

def norm(s):
    return re.sub(r"[\s・･()（）「」『』]", "", s).lower()

def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--pbf":
        from osm_pbf import fetch_pbf
        els = fetch_pbf(sys.argv[2], QUERIES)
    elif len(sys.argv) > 1:
        els = json.load(open(sys.argv[1]))["elements"]
    else:
        els = fetch()
    print("OSM", len(els), "件", flush=True)
    pts = load_geo()
    rows = []
    for e in els:
        t = e.get("tags", {})
        g = classify(t)
        if not g:
            continue
        ha = None
        b = e.get("bounds")
        if b:
            h = (b["maxlat"] - b["minlat"]) * 111000
            w = (b["maxlon"] - b["minlon"]) * 111000 * math.cos(math.radians(b["minlat"]))
            ha = round(h * w / 10000, 1)
        # 公園は大きいものだけ（2026-11-27 ナギサ：駒沢公園みたいな大きい公園が小さい公園に埋もれる）
        # 外枠の四角で約 5ha 未満は外す。点だけの公園は Wikidata があるものだけ残す
        if g[1] == "大きな公園" and ((ha is not None and ha < 5) or (ha is None and not t.get("wikidata"))):
            continue
        bd = e.get("bounds") or {}
        la = e.get("lat") or (e.get("center") or {}).get("lat") or (bd and (bd["minlat"] + bd["maxlat"]) / 2)
        lo = e.get("lon") or (e.get("center") or {}).get("lon") or (bd and (bd["minlon"] + bd["maxlon"]) / 2)
        if la is None:
            continue
        p = nearest(pts, la, lo)
        name = t["name"]
        # チェーン店は名前が「ビックカメラ」だけのことが多いので、支店名（branch）があれば付ける（2026-12-03）
        br = (t.get("branch") or "").strip()
        if br and br not in name:
            name = f"{name} {br}"
        s = {"id": f"{e['type'][0]}{e['id']}", "name": name, "grp": g[0], "cat": g[1],
             "pref": p[2], "area": p[3], "lat": round(la, 5), "lon": round(lo, 5)}
        ax = also(t, g[1])   # ほかのジャンルにも出す（2026-12-04）
        if ax:
            s["also"] = ax
        en = t.get("name:en")
        if en and en != t["name"]:
            s["en"] = en
        u = official(t)
        if u:
            s["url"] = u
        if t.get("opening_hours"):
            s["hours"] = t["opening_hours"]
        if t.get("wikidata"):
            s["wd"] = t["wikidata"]
        elif not u and g[1] in MINOR:
            if minor_ng(g[1], name):
                continue
            s["m"] = 1   # 小さめ・情報が少ないもの（2026-12-20）
        if ha is not None and g[1] in ("大きな公園", "ショッピングセンター（中規模）"):
            s["ha"] = ha   # 広さの目安（並び順に使う）
        if s["id"] in FIX_URL:
            s["url"] = FIX_URL[s["id"]]
        rows.append(s)
    geocode(rows)
    if os.environ.get("SKIP_WIKIDATA"):   # Wikidata が混んでいて1分1回に絞られているときは飛ばす（月1回の自動更新で足す）
        print("Wikidata は飛ばした")
    else:
        wikidata_urls(rows)
    drop_small_worship(rows)
    # 同じ名前で 400m 以内は1つにまとめる（点と建物の両方が登録されていることがある）
    rows.sort(key=lambda s: (0 if "url" in s else 1, s["id"]))
    seen, out = {}, []
    for s in rows:
        k = norm(s["name"])
        dup = any(abs(a - s["lat"]) < 0.004 and abs(b - s["lon"]) < 0.005 for a, b in seen.get(k, []))
        if dup:
            continue
        seen.setdefault(k, []).append((s["lat"], s["lon"]))
        out.append(s)
    # 前より半分未満に減ったら、取り方がおかしいので書きかえない（2026-12-03 地図ファイル方式に変えたときの安全装置）
    try:
        prev = sum(v["n"] for v in json.load(open(os.path.join(OUT, "index.json"), encoding="utf-8"))["prefs"].values())
    except Exception:
        prev = 0
    if prev and len(out) < prev * 0.5 and not os.environ.get("FORCE_SPOTS"):
        sys.exit(f"スポットが {prev} → {len(out)} 件に減りすぎ。取り方を確かめる（今のデータはそのまま。わざとなら FORCE_SPOTS=1）")
    os.makedirs(OUT, exist_ok=True)
    now = datetime.datetime.now(JST).isoformat(timespec="minutes")
    by = {}
    for s in out:
        by.setdefault(s["pref"], []).append(s)
    index = {"schema": 1, "updated": now, "source": "© OpenStreetMap contributors (ODbL 1.0)",
             "groups": {gr: [c for g2, c, _ in GENRE_RULES if g2 == gr and c not in []] for gr in GROUPS}, "prefs": {}}
    for gr in index["groups"]:
        index["groups"][gr] = list(dict.fromkeys(index["groups"][gr]))
    index["genres"] = [c for gr in GROUPS for c in index["groups"][gr]]
    for pref in sorted(by):
        lst = sorted(by[pref], key=lambda s: (s["area"], s["cat"], s["name"]))
        with open(os.path.join(OUT, f"{pref}.json"), "w", encoding="utf-8") as f:
            f.write('{"schema":1,"updated":"%s","source":"© OpenStreetMap contributors (ODbL 1.0)","spots":[\n' % now)
            f.write(",\n".join(json.dumps(s, ensure_ascii=False, separators=(",", ":")) for s in lst))
            f.write("\n]}\n")
        cats = {}
        for s in lst:
            cats[s["cat"]] = cats.get(s["cat"], 0) + 1
        index["prefs"][pref] = {"n": len(lst), "url": sum(1 for s in lst if "url" in s), "cats": cats}
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    tot = len(out)
    print(f"スポット {tot} 件（公式URLあり {sum(1 for s in out if 'url' in s)} 件）・{len(by)} 都道府県")
    c = {}
    for s in out:
        c[s["cat"]] = c.get(s["cat"], 0) + 1
    ca = {}
    for s in out:
        for x in s.get("also", []):
            ca[x] = ca.get(x, 0) + 1
    print("ほかのジャンルにも出す（also）:", " / ".join(f"{k} +{v}" for k, v in sorted(ca.items(), key=lambda x: -x[1])))
    print(" / ".join(f"{k} {v}" for k, v in sorted(c.items(), key=lambda x: -x[1])))

if __name__ == "__main__":
    main()
