# -*- coding: utf-8 -*-
# pref_spots_fetch.py — 県の公式観光サイトのスポットを読んで tools/pref_spots.json を作る（2026-12-21）
# 人口のわりに少ない県（埼玉・千葉・神奈川・愛知・福岡）。相手に負担をかけないよう、1サイト1秒ほどに1ページ。全部で約1時間
# 毎日は動かさない。ときどき手で：python3 tools/pref_spots_fetch.py → pref_spots.json を push（毎日の sync が pref_spots.py で spots に入れる）
# 途中で止まっても tools/.pref_cache/ に読んだ分が残り、続きから読む（.gitignore 済み）
import gzip, json, os, re, sys, threading, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chain_spots as c
from pref_spots_classify import classify
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, ".pref_cache"); os.makedirs(D, exist_ok=True)
S = {"11": (lambda n: "https://chocotabi-saitama.jp/spot/" + (f"page/{n}/" if n > 1 else ""), r"https://chocotabi-saitama\.jp/spot/(\d+)/", "https://chocotabi-saitama.jp/spot/%s/"),
     "40": (lambda n: f"https://www.crossroadfukuoka.jp/spot?st=acs&vw=tile&page={n}", r"crossroadfukuoka\.jp/spot/(\d+)", "https://www.crossroadfukuoka.jp/spot/%s"),
     "12": (lambda n: f"https://maruchiba.jp/spot/index_{n}_2____0__.html", r'"(?:/spot/)?detail_(\d+)\.html', "https://maruchiba.jp/spot/detail_%s.html"),
     "14": (lambda n: f"https://www.kanagawa-kankou.or.jp/spot?page={n}", r'href="/spot/(\d+)"', "https://www.kanagawa-kankou.or.jp/spot/%s"),
     "23": (lambda n: f"https://aichinow.pref.aichi.jp/spots?page={n}", r"/spots/detail/(\d+)/", "https://aichinow.pref.aichi.jp/spots/detail/%s/"),
     # 2026-12-21 つぎに少ない県（熊本・宮崎・三重）。茨城は 403、広島は一覧が見つからず未
     "43": (lambda n: f"https://kumamoto.guide/spots?page={n}", r"/spots/detail/(\d+)", "https://kumamoto.guide/spots/detail/%s"),
     "45": (lambda n: f"https://www.kanko-miyazaki.jp/spot?st=acs&vw=tile&page={n}", r"kanko-miyazaki\.jp/spot/(\d+)", "https://www.kanko-miyazaki.jp/spot/%s"),
     "24": (lambda n: f"https://www.kankomie.or.jp/spot/index?page={n}", r'href="/spot/(\d+)"', "https://www.kankomie.or.jp/spot/%s"),
     # 2026-12-21 ナギサ「常設なら埼玉・茨城・千葉・広島…次はここお願い」。茨城は入口は断られるが spot.php は読める。広島は一覧ページが無く、サイトの地図（sitemap.xml）から
     "08": (lambda n: f"https://www.ibarakiguide.jp/spot.php?page={n}", r"spot\.php\?mode=detail&(?:amp;)?code=(\d+)", "https://www.ibarakiguide.jp/spot.php?mode=detail&code=%s"),
     # 市の観光サイト（キーは県コード＋1文字）。秩父観光協会は1ページに何か所もまとめて載る作りで読めず外した
     "11s": (lambda n: f"https://visitsaitamacity.jp/spots?page={n}", r'href="/spots/(\d+)"', "https://visitsaitamacity.jp/spots/%s"),
     "12c": (lambda n: "https://www.choshikanko.com/category/spot/" if n == 1 else f"https://www.choshikanko.com/category/spot/page/{n}/", r"choshikanko\.com/kankoDB/(\d+)/", "https://www.choshikanko.com/kankoDB/%s/"),     # 銚子市観光協会。千葉市の観光協会はボット除けで読めない
     # 2026-12-22 ナギサ「常設…強化して」：名古屋観光コンベンションビューロー（名古屋コンシェルジュ）・福岡市の観光サイト（よかなび）
     "23n": (lambda n: f"https://www.nagoya-info.jp/spot/?page={n}", r'href="/spot/detail/(\d+)/"', "https://www.nagoya-info.jp/spot/detail/%s/"),
     "40f": (lambda n: f"https://yokanavi.com/spots?page={n}", r'href="/spots/(\d+)"', "https://yokanavi.com/spots/%s"),
     "34": (lambda n: "https://dive-hiroshima.com/sitemap.xml" if n == 1 else "https://dive-hiroshima.com/sitemap.xml?n=%d" % n, r"dive-hiroshima\.com/explore/(\d+)/", "https://dive-hiroshima.com/explore/%s/")}
PN = {"11": "埼玉県", "12": "千葉県", "14": "神奈川県", "23": "愛知県", "40": "福岡県", "43": "熊本県", "45": "宮崎県", "24": "三重県", "08": "茨城県", "34": "広島県"}

def fetch(k):
    lst, rx, det = S[k]; ids, seen, n, miss = [], set(), 1, 0
    while n < 400 and miss < 2:
        try:
            new = [i for i in dict.fromkeys(re.findall(rx, c.get(lst(n)))) if i not in seen]
        except urllib.error.HTTPError as e:
            print(k, "一覧", n, e, flush=True); break
        except Exception as e:
            print(k, "一覧", n, repr(e)[:80], flush=True); new = []
        seen.update(new); ids += new; miss = 0 if new else miss + 1; n += 1
    print(k, "一覧", len(ids), flush=True)
    json.dump(ids, open(os.path.join(D, k + "_ids.json"), "w"))
    bad = 0
    for i in ids:
        f = os.path.join(D, f"{k}_{i}.gz")
        if os.path.exists(f):
            continue
        try:
            h = c.get(det % i); gzip.open(f + ".tmp", "wt", encoding="utf-8").write(h); os.replace(f + ".tmp", f); bad = 0
        except Exception as e:
            bad += 1; print(k, i, repr(e)[:80], flush=True)
            if bad >= 8:
                print(k, "続けて失敗したので止める", flush=True); return
    print(k, "おわり", flush=True)

def parse(k, i, h):
    if not re.search("<title>.*?</title>", h, re.S):
        return None, "題名なし"
    t = c.TX(h)
    n = re.split(r" ?[|｜] ?| [–—] ", c.N(re.search("<title>(.*?)</title>", h, re.S).group(1)))[0]     # 「秩父神社 – 秩父観光協会」
    n = re.sub(r"^【[^】]*】|【[^】]*】$|<[^>]*>$|〔[^〕]*〕$", "", n).strip() or n
    cat = ""
    if k == "11":
        m = re.search(r"(.{0,90}?) \S+エリア \S+ お気に入り", t)
        cat = " ".join(re.findall("飲食店|物産品・直売所|お酒|美術館・博物館|日帰り入浴|レジャー施設|見学・体験施設|お菓子・スイーツ|お寺・神社|景観|宿泊施設|公園|歴史|自然|温泉", m.group(1)[-60:])) if m else ""
    if k == "14":
        cat = " ".join(re.findall(r'<span class="category">(#[^<]+)</span>', h))
    if k in ("40", "45"):
        cat = " ".join(c.TX(x) for x in re.findall(r"spot\?rtc[^>]*>(.*?)</a>", h[h.find("o-detail-contents__tag-box"):][:2500], re.S))
    ad = re.search(r"(?:住所|所在地) 〒?\s*(?:\d{3}-?\d{4})?\s*(\S+(?: ?[\d-]+)?)", t)
    if not ad:
        return None, "住所なし"
    g = classify(n, cat)
    if not g:
        return None, "入れない"
    m = re.search(r'(?:q=|destination=|latitude": ?)(3[0-9]\.\d{3,}),(?:"longitude": ?)?\s*(1[234]\d\.\d{3,})', h)
    a = ad.group(1); a = a if a.startswith(PN[k[:2]]) else PN[k[:2]] + a
    if m:
        la, lo = float(m.group(1)), float(m.group(2))
    else:
        import official_spots
        q = official_spots.geocode(a)
        if not q or not q["title"].startswith(PN[k[:2]]) or q["title"] == PN[k[:2]]:
            return None, "位置なし"
        la, lo = q["lat"], q["lon"]
    return dict(pref=k[:2], name=n, cat=g, addr=a, lat=round(la, 5), lon=round(lo, 5), url=S[k][2] % i), "ok"

def main():
    ks = sys.argv[1:] or list(S)
    if "--parse" not in ks:
        T = [threading.Thread(target=fetch, args=(k,)) for k in ks]
        [t.start() for t in T]; [t.join() for t in T]
    out, st = [], {}
    for k in S:
        p = os.path.join(D, k + "_ids.json")
        for i in (json.load(open(p)) if os.path.exists(p) else []):
            f = os.path.join(D, f"{k}_{i}.gz")
            if not os.path.exists(f):
                continue
            r, why = parse(k, i, gzip.open(f, "rt", encoding="utf-8").read())
            st[k + why] = st.get(k + why, 0) + 1
            if r:
                out.append(r)
    print(st)
    old = os.path.join(HERE, "pref_spots.json")
    if os.path.exists(old) and len(out) < len(json.load(open(old, encoding="utf-8"))) * 0.7:
        print("前回より少なすぎるので書きかえない", len(out)); return
    with open(old, "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n]\n")
    print("pref_spots.json", len(out))

if __name__ == "__main__":
    main()
