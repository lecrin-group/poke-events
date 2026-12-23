# -*- coding: utf-8 -*-
# link_check.py — スポットのリンクを、まだ見ていない所・前に見たのが古い所から順に開く（2026-12-23 ナギサ「同じところを2度3度チェックしても仕方がない。違うところをロールしていく」）
#   python3 tools/link_check.py            … どこまで見たかをジャンル別に出すだけ
#   python3 tools/link_check.py 3000       … まだの所 → 古い順に 3000件 開く。結果は tools/checked.json、読んだページは tools/.pref_cache/pages.jsonl（git には入れない）
#   python3 tools/link_check.py 3000 カフェ・喫茶店  … ジャンルをしぼる
# checked.json の links＝id → "見た日 結果"。結果：200など＝HTTPの番号、0＝つながらない、-1＝robots.txt で断られている（開かない）
# 403・-1 の所は回り道をしない。404・0 は2回目も同じだったときだけ「切れ」とみなし、spot_drop.json の drop（小さい店）か nourl（施設。リンクだけ外す）に入れる
import collections, concurrent.futures as cf, datetime, glob, html, json, os, re, sys, threading, time, urllib.error, urllib.parse as up, urllib.request, urllib.robotparser
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
LOG = os.path.join(HERE, "checked.json"); PAGES = os.path.join(HERE, ".pref_cache", "pages.jsonl")
UA = "Mozilla/5.0 (compatible; linkcheck/1.0)"
WARN = re.compile(r"閉店(?!時間|後|間際|の\d|\s*\d)|閉館(?:しました|いたしました|致しました|のお知らせ)|閉園(?:しました|いたしました|のお知らせ)|閉業|廃業|営業を?終了(?:しました|いたしました|致しました)|休業中|ドメイン.{0,10}(?:販売|期限)|domain is for sale")

def load():
    return json.load(open(LOG, encoding="utf-8")) if os.path.exists(LOG) else {"links": {}, "searched": {}}

def save(d):
    with open(LOG, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(json.dumps(k, ensure_ascii=False) + ": " + (("{\n" + ",\n".join(json.dumps(a, ensure_ascii=False) + ": " + json.dumps(b, ensure_ascii=False) for a, b in sorted(v.items())) + "\n}") if isinstance(v, dict) else json.dumps(v, ensure_ascii=False)) for k, v in d.items()) + "\n}\n")

def spots():
    return [s for f in sorted(glob.glob(os.path.join(ROOT, "spots", "[0-9][0-9].json"))) for s in json.load(open(f, encoding="utf-8"))["spots"]]

def get(u, n=400000):
    p = up.urlsplit(u)
    u = up.urlunsplit((p.scheme, p.netloc if p.netloc.isascii() else p.netloc.encode("idna").decode(), up.quote(p.path, safe="/%:@!$&'()*+,;=~-._"), up.quote(p.query, safe="/%:@!$&'()*+,;=~-._?"), ""))
    r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "ja"}), timeout=15)
    return r, r.read(n)

def dec(b, ct):
    m = re.search(r'charset=["\']?([\w-]+)', ct or "") or re.search(r'charset=["\']?([\w-]+)', b[:3000].decode("latin1"))
    for e in ([m.group(1)] if m else []) + ["utf-8", "cp932", "euc-jp"]:
        try:
            return b.decode("cp932" if e.lower() in ("shift_jis", "x-sjis", "shift-jis") else e)
        except Exception:
            pass
    return b.decode("utf-8", "replace")

def one(u):
    d = {"u": u}
    try:
        r, b = get(u); t = dec(b, r.headers.get("Content-Type"))
        g = lambda p: html.unescape(re.sub(r"\s+", " ", m.group(1))).strip()[:300] if (m := re.search(p, t, re.I | re.S)) else ""
        d.update(s=r.status, f=r.geturl(), t=g(r"<title[^>]*>(.*?)</title>"), d=g(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']') or g(r'property=["\']og:description["\'][^>]+content=["\'](.*?)["\']'))
        x = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", t, flags=re.I | re.S))); x = re.sub(r"\s+", " ", x).strip()
        d.update(x=x[:2500], c=[x[max(0, m.start() - 90):m.end() + 60] for m in WARN.finditer(x)][:5])
    except urllib.error.HTTPError as e:
        d["s"] = e.code
    except Exception as e:
        d.update(s=0, e=repr(e)[:150])
    return d

def crawl(by, put, workers=60):
    """by＝サイト → URLの並び。同じサイトは1つずつ、1秒あけて開く。robots.txt で断られた所は開かない"""
    def host(h):
        rp = None
        try:
            r, b = get(up.urlsplit(by[h][0]).scheme + "://" + h + "/robots.txt", 100000)
            if "text/plain" in (r.headers.get("Content-Type") or ""):
                rp = urllib.robotparser.RobotFileParser(); rp.parse(b.decode("utf-8", "replace").splitlines())
        except Exception:
            pass
        for u in by[h]:
            if rp and not (rp.can_fetch("linkcheck", u) and rp.can_fetch("ClaudeBot", u)):
                put({"u": u, "s": -1}); continue
            put(one(u)); time.sleep(1)
    with cf.ThreadPoolExecutor(workers) as ex:
        list(ex.map(host, sorted(by, key=lambda h: -len(by[h]))))

def run(n, cat=None):
    log = load(); L = threading.Lock(); today = datetime.date.today().isoformat(); by, ids = collections.OrderedDict(), collections.defaultdict(list)
    os.makedirs(os.path.dirname(PAGES), exist_ok=True)
    want = sorted((s for s in spots() if s.get("url") and (not cat or s["cat"] == cat)), key=lambda s: log["links"].get(s["id"], "")[:10])
    for s in want:
        if s["url"] not in ids and len(ids) >= n:
            continue
        if s["url"] not in ids:
            by.setdefault(up.urlsplit(s["url"]).netloc, []).append(s["url"])
        ids[s["url"]].append(s["id"])
    out = open(PAGES, "a", encoding="utf-8"); cnt = collections.Counter()
    def put(d):
        with L:
            out.write(json.dumps(d, ensure_ascii=False) + "\n"); out.flush(); cnt[d["s"]] += 1
            for i in ids[d["u"]]:
                log["links"][i] = f"{today} {d['s']}"
            if sum(cnt.values()) % 500 == 0:
                save(log); print(sum(cnt.values()), dict(cnt), flush=True)
    crawl(by, put)
    save(log); print("おわり", dict(cnt))

def report():
    log = load(); c = collections.defaultdict(lambda: [0, 0, 0, 0])
    for s in spots():
        r = c[s["cat"]]; r[0] += 1; r[1] += bool(s.get("url")); r[2] += bool(s.get("url")) and s["id"] in log["links"]; r[3] += s["id"] in log["searched"]
    print("ジャンル｜全部｜リンクあり｜リンク確認ずみ｜検索で確認ずみ")
    for k, r in sorted(c.items(), key=lambda x: -(x[1][1] - x[1][2])):
        print(k, *r, sep="｜")

if __name__ == "__main__":
    run(int(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else None) if len(sys.argv) > 1 else report()
