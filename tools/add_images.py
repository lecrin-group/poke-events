# add_images.py — イベントとスポットの「公式ページの画像（og:image）」の URL を集める
# 使い方: python3 tools/add_images.py [events|spots|all]（標準は all）
# 出力: images.json（{"events": {id: 画像URL}, "spots": {id: 画像URL}}）
# ⚠️ 画像そのものはコピーしない。公式サイトの画像の URL を記録して、サイトはそれを直接表示するだけ（2026-11-26 ナギサ決定）
# ⚠️ 権利者から「外して」と言われたら noimage.txt に id かドメインを1行足して push する（images.yml がすぐ動いて消える）
import sys, os, re, json, time, datetime, urllib.request, urllib.parse
import concurrent.futures as cf
from itertools import zip_longest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "images.json")
CACHE = os.path.join(ROOT, "tools", "images_cache.json")   # ページURL → [画像URL, 調べた日]
NOIMG = os.path.join(ROOT, "noimage.txt")
JST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = datetime.datetime.now(JST).date()
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
REFRESH_DAYS = 30

def load(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d

def blocked():
    out = set()
    if os.path.exists(NOIMG):
        for line in open(NOIMG, encoding="utf-8"):
            line = line.split("#")[0].strip()
            if line:
                out.add(line.lower())
    return out

def is_blocked(bl, key, page, img):
    if key.lower() in bl:
        return True
    for u in (page, img):
        try:
            host = urllib.parse.urlparse(u or "").hostname or ""
        except ValueError:
            host = ""
        if any(host == b or host.endswith("." + b) for b in bl):
            return True
    return False

GAMBLING = re.compile(r"[\u0e00-\u0e7f]{6}|casino|カジノ|ufabet|baccarat|バカラ|togel|gacor|slot ?online|オンラインスロット|pg ?slot|เว็บตรง|judi|bet ?online|sportsbook|オンカジ", re.I)

def img_ok(u):
    """画像が本当に表示できるか（404・リンク切れ・HTML が返るものは外す）"""
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA, "Range": "bytes=0-2047"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status in (200, 206) and (r.headers.get("Content-Type") or "").lower().startswith("image/") and not GAMBLING.search(r.geturl())
    except Exception:
        return False

def og_image(page):
    try:
        return _og_image(page)
    except Exception:
        return None

def _og_image(page):
    try:
        req = urllib.request.Request(page, headers={"User-Agent": UA, "Accept-Language": "ja"})
        with urllib.request.urlopen(req, timeout=15) as r:
            if "html" not in (r.headers.get("Content-Type") or "html"):
                return ""
            html = r.read(400000).decode("utf-8", "ignore")
            base = r.geturl()
    except Exception:
        return None   # 取れなかった（次の回にもう一度）
    head = html.split("</head>")[0]
    # ドメインが切れてカジノ業者などに取られたページは使わない（2026-11-27 赤坂サカスで発覚）
    if GAMBLING.search(head[:20000]):
        return ""
    for prop in ("og:image:secure_url", "og:image", "twitter:image", "twitter:image:src"):
        for m in re.finditer(r"<meta\b[^>]*>", head, re.I):
            tag = m.group(0)
            if re.search(r'(?:property|name)\s*=\s*["\']%s["\']' % re.escape(prop), tag, re.I):
                c = re.search(r'content\s*=\s*["\']([^"\']+)["\']', tag, re.I)
                if c:
                    u = urllib.parse.urljoin(base, c.group(1).strip().replace("&amp;", "&"))
                    # ロゴやアイコンっぽいもの・http のものは使わない
                    if u.startswith("https://") and not re.search(r"logo|favicon|icon|noimage|no_image|default|dummy|placeholder", u, re.I):
                        return u
                    return ""
    return ""

START, BUDGET = time.time(), int(os.environ.get("IMG_BUDGET", 1500))   # 秒。images.yml の timeout（40分）より短く
def collect(items, cache, bl, first=None):
    """items: [(id, ページURL)] → {id: 画像URL}"""
    todo = []
    for key, page in items:
        c = cache.get(page)
        if not c or (TODAY - datetime.date.fromisoformat(c[1])).days > REFRESH_DAYS:
            todo.append(page)
    # 2027-01-01 全部を調べきれずに時間切れになると、集めた分まで捨てていた（12/25 から）→ 先に調べたい順（first）に少しずつ調べ、時間が来たらそこまでを残す。残りは次の日に続きから
    first = {p: i for i, p in enumerate(first or [])}
    todo = sorted(set(todo), key=lambda p: (first.get(p, 1e9), p in cache, p))
    print(f"調べるページ {len(todo)} / 全体 {len(items)}", flush=True)
    def verify(pages):   # 画像が本当に表示できるかを確かめる（まだ確かめていないものだけ。サイトは「写真あり」を上に並べるので、リンク切れが上に来ないように）
        check = sorted({cache[p][0] for p in pages if p in cache and cache[p][0] and len(cache[p]) < 3})
        with cf.ThreadPoolExecutor(16) as ex:
            okmap = dict(zip(check, ex.map(img_ok, check)))
        for p in pages:
            if p in cache and cache[p][0] in okmap:
                cache[p] = [cache[p][0] if okmap[cache[p][0]] else "", cache[p][1], 1]
    verify({p for _, p in items})
    done = 0
    for i in range(0, len(todo), 100):
        if time.time() - START > BUDGET:
            break
        part = todo[i:i + 100]
        with cf.ThreadPoolExecutor(10) as ex:
            for page, img in zip(part, ex.map(og_image, part)):
                if img is not None:
                    cache[page] = [img, str(TODAY)]
        verify(part); done += len(part)
    print(f"調べた {done} / 残り {len(todo) - done}（次の回に続きから）", flush=True)
    # サイト共通の画像（ロゴなど）は使わない：同じ画像が2つ以上のちがうページで使われていたら外す
    from collections import Counter
    uses = Counter()
    for page, c in cache.items():
        img = "" if page.startswith("photo:") else c[0]
        if img:
            uses[img] += 1
    out = {}
    for key, page in items:
        img = (cache.get(page) or [""])[0]
        if img and uses[img] < 2 and not is_blocked(bl, key, page, img):
            out[key] = img
    return out

def hand(res, items, cache, bl):
    """og:image で取れなかった所を足す（2026-12-23 ナギサ「画像拾ってきてなくない？」）
    ・お店：目で見て選んだページの中の写真（tools/image_hand.json。id → 画像の URL）
    ・学校のイベント（sc-）と初詣（hm-）：ページの中のいちばん上の写真・ポスターを自動で（tools/page_photo.py）"""
    import page_photo
    ih = load(os.path.join(ROOT, "tools", "image_hand.json"), {})
    pick, ng = ih.get("images", {}), set(ih.get("none", []))
    for k in [k for k in res if res[k] in ng]:   # none：大学のロゴ・地図など、写真でないと目で見て分かったもの
        del res[k]
    todo = [(k, p) for k, p in items if k not in res or k in pick]   # 目で選んだ写真があれば og:image（大学のロゴなど）より先に使う
    n = 0
    for k, p in todo:
        if k in pick and not is_blocked(bl, k, p, pick[k]):
            res[k] = pick[k]; n += 1
    def one(p):
        try:
            r = page_photo.photos(p, 1)
            return r[0] if r else ""
        except Exception:
            return None
    pages = sorted({p for k, p in todo if k.startswith(("sc-", "hm-")) and k not in res})
    new = [p for p in pages if "photo:" + p not in cache or (TODAY - datetime.date.fromisoformat(cache["photo:" + p][1])).days > REFRESH_DAYS]
    with cf.ThreadPoolExecutor(8) as ex:
        for p, u in zip(new, ex.map(one, new)):
            if u is not None:
                cache["photo:" + p] = [u, str(TODAY), 1]
    for k, p in todo:
        u = (cache.get("photo:" + p) or [""])[0]
        if k.startswith(("sc-", "hm-")) and k not in res and u and not is_blocked(bl, k, p, u):
            res[k] = u; n += 1
    print("ページの中の写真で足した", n)

def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    cache, bl = load(CACHE, {}), blocked()
    res = load(OUT, {"events": {}, "spots": {}})
    if what in ("events", "all"):
        ev = load(os.path.join(ROOT, "events.json"), {"events": []})["events"]
        items = [(e["id"], e["url"]) for e in ev if e.get("url", "").startswith("http")]
        res["events"] = collect(items, cache, bl)
        hand(res["events"], items, cache, bl)
        for k in load(os.path.join(ROOT, "tools", "hatsumode_hand.json"), {}).get("noimage", {}):   # 初詣：目で見て、ロゴ・地図・別の写真だったもの
            res["events"].pop(k, None)
        print("イベントの画像", len(res["events"]), "/", len(ev))
    if what in ("spots", "all"):
        items = []
        sd = os.path.join(ROOT, "spots")
        for f in sorted(os.listdir(sd)) if os.path.isdir(sd) else []:
            if re.fullmatch(r"\d{2}\.json", f):
                for s in load(os.path.join(sd, f), {"spots": []})["spots"]:
                    if s.get("url"):
                        items.append((s["id"], s["url"]))
        top = [x[0] for l in zip_longest(*load(os.path.join(sd, "popular.json"), {}).values()) for x in l if x]   # トップに出る定番から先に
        url = dict(items)
        res["spots"] = collect(items, cache, bl, [url[i] for i in top if i in url])
        hand(res["spots"], items, cache, bl)
        print("スポットの画像", len(res["spots"]), "/", len(items))
    else:
        # events だけのときも、ブロックは spots にも当てる
        res["spots"] = {k: v for k, v in res.get("spots", {}).items() if not is_blocked(bl, k, "", v)}
    res["schema"] = 1
    res["updated"] = datetime.datetime.now(JST).isoformat(timespec="minutes")
    res["note"] = "画像は各公式サイトのもの（URL だけを記録して直接表示）。権利者の方からのご連絡で迅速に外します。"
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

if __name__ == "__main__":
    main()
