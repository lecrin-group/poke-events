# -*- coding: utf-8 -*-
# chain_spots.py — 店の多い全国チェーンを、公式の店舗一覧から tools/chain_spots.json に書き出す（2026-12-21）
# 毎日は動かさない（相手のサイトに負担をかけないため）。official_spots.py の src_chain がこの結果を読む。
# 使い方：python3 tools/chain_spots.py   robots.txt で断っているサイトは読まない（ジャンカラ・ラウンドワンは対象外）
import html, json, os, re, time, unicodedata, urllib.error, urllib.parse, urllib.request, urllib.robotparser
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "chain_spots.json")
UA = {"User-Agent": "Mozilla/5.0 poke-events-official-spots"}
ROB = {}
N = lambda s: re.sub(r"\s+", " ", unicodedata.normalize("NFKC", html.unescape(s or ""))).strip()
TX = lambda s: N(re.sub(r"<[^>]+>", " ", s or ""))
PREF = r"(?:北海道|東京都|京都府|大阪府|[一-龥]{2,3}県)"
SLUG = ("hokkaido aomori iwate miyagi akita yamagata fukushima ibaraki tochigi gunma saitama chiba tokyo kanagawa niigata toyama ishikawa "
        "fukui yamanashi nagano gifu shizuoka aichi mie shiga kyoto osaka hyogo nara wakayama tottori shimane okayama hiroshima yamaguchi "
        "tokushima kagawa ehime kochi fukuoka saga nagasaki kumamoto oita miyazaki kagoshima okinawa").split()

def allowed(u):
    b = "/".join(u.split("/")[:3])
    if b not in ROB:
        r = urllib.robotparser.RobotFileParser()
        try:
            r.parse(urllib.request.urlopen(urllib.request.Request(b + "/robots.txt", headers=UA), timeout=30).read().decode("utf-8", "ignore").splitlines())
        except urllib.error.HTTPError as e:
            r.parse(["User-agent: *", "Disallow: /"] if e.code in (401, 403) else [])
        ROB[b] = r
    return ROB[b].can_fetch(UA["User-Agent"], u)

def get(u, data=None):
    if not allowed(u):
        raise RuntimeError("robots.txt で断っている：" + u)
    time.sleep(0.6)
    return urllib.request.urlopen(urllib.request.Request(u, data=data, headers=UA), timeout=40).read().decode("utf-8", "ignore")

def row(cat, name, addr, url, **k):
    a = re.sub(r"^〒?\s*\d{3}-?\d{4}\s*", "", N(addr))
    a = re.sub(r"^(" + PREF + r") +(\S+?[市区町村]) +", r"\1\2", a)
    return dict(cat=cat, name=N(name), addr=a, url=url, **k)

def manekineko():
    out = []
    for p in SLUG:
        base = f"https://www.karaokemanekineko.jp/locations/{p}/"
        h = get(base)
        nonce = re.search(r'"nonce":"(\w+)"', h).group(1)
        ajax = re.search(r'LOC_AJAX = \{"ajax_url":"([^"]+)"', h).group(1).replace("\\/", "/")
        page, buf, seen = 1, h[h.find("js-store-list"):], set()
        while page < 60:
            new = 0
            # 1店ぶん＝「カラオケまねきねこ / 店名 / 営業時間 / 住所 / 店舗詳細のリンク」
            prev = 0
            for m in re.finditer(r'<a[^>]*content__unit-detailBtn[^>]*>', buf):
                u = re.search(r'href="([^"]+)"', m.group(0))
                t = TX(buf[prev:m.start()]); prev = m.end()
                n = re.findall(r"カラオケまねきねこ (\S.*?) (?:営業中|営業時間外|準備中|営業終了|休業|本日|[0-9]|24時間)", t)
                ad = re.findall(r"(?<= )" + PREF + r" ?\S.+$", t)
                if not u or u.group(1) in seen:
                    continue
                seen.add(u.group(1)); new += 1
                if n and ad:
                    out.append(row("カラオケ", "カラオケまねきねこ " + n[-1], ad[-1], u.group(1)))
                else:
                    print("まねきねこ：読めない", u.group(1), t[-160:])
            if not new:
                break
            page += 1
            d = json.loads(get(ajax, urllib.parse.urlencode({"action": "loc_load_more", "nonce": nonce, "pref": p, "page": page, "per_page": 5}).encode()))
            buf = (d.get("data") or {}).get("html", "") if d.get("success") else ""
    return out

def joysound():
    rows = []
    for a in "hokkaido-tohoku kanto koshinetsu-hokuriku tokai kansai chugoku shikoku kyushu-okinawa".split():
        try:
            h = get("https://shop.joysound.com/area/" + a)
        except urllib.error.HTTPError as e:
            print("JOYSOUND", a, e); continue
        h = h.replace('href="/joysound-shinagawa/"', 'href="https://shop.joysound.com/shop/joysound-shinagawakonanguchi/"')   # この店だけリンクの形が違う
        for m in re.finditer(r'href="(https://shop\.joysound\.com/shop/[^/"?]+/)"[^>]*>(.*?)</a>(.*?)(?=href="https://shop\.joysound\.com/shop/[^/"?]+/"|$)', h, re.S):
            n, ad = TX(m.group(2)), re.search(r"(?:" + PREF + r"|(?<=[>\s])名古屋市)[^<]{4,}", m.group(3))
            r = re.search(r"\((カラオケ GLANZA.+?)へリニューアル\)", n)   # 名前が変わった店
            n = r.group(1) + "店" if r else n
            if n.endswith("店") and ad:
                rows.append(row("カラオケ", n, re.sub("^(?=名古屋市)", "愛知県", ad.group(0)), m.group(1)))
    return rows

def karaokekan():
    rows = []
    for a in range(1, 9):
        page, n0, total = 1, len(rows), None
        while page < 20:   # 1ページ20店まで（2026-12-21 に2ページ目からを読んでいなかったのを直した）
            h = get(f"https://karaokekan.jp/shop?area_group_id={a}&page={page}")
            total = total or int((re.findall(r"(\d+) ?件", TX(h)) or ["0"])[0])
            for c in h.split('class="shop-card-head"')[1:]:
                n, ad = TX(re.match(r"[^>]*>(.*?)</h2>", c, re.S).group(1)), re.search(r"住所</dt>\s*<dd>(.*?)</dd>", c, re.S)
                u = re.search(r"/shop/detail/\d+", c)
                if ad and u:
                    rows.append(row("カラオケ", n if "カラオケ館" in n else "カラオケ館 " + n, TX(ad.group(1)), "https://karaokekan.jp" + u.group(0)))
            if f"page={page + 1}" not in h:
                break
            page += 1
        if len(rows) - n0 != total:
            print("karaokekan 公式の件数と合わない", a, total, len(rows) - n0)
    return rows

def banban():
    rows = []
    for i in range(1, 48):
        try:
            h = get(f"https://karaoke-shin.jp/shop-area/{i:02d}.html")
        except urllib.error.HTTPError:
            continue
        for m in re.finditer(r'class="shopname">\s*<a href="([^"]+)">(.*?)</a>.*?(〒.*?)<br', h, re.S):
            rows.append(row("カラオケ", TX(m.group(2)), TX(m.group(3)), m.group(1)))
    return rows

PLAY = re.compile(r"スキッズ|キッズーナ|にこはぴ|ちきゅうのにわ|のびっこ|わいわいぱーく")
GAME = re.compile(r"モーリーファンタジー|PALO|クレーン横丁|Feedy|ゲームカレッジ")
def fantasy():
    rows = []
    for p in SLUG:
        page, total, seen = 1, None, set()
        while page < 20:   # 1ページ20店まで
            try:
                h = get(f"https://www.fantasy.co.jp/shoplist/page/{page}/?area%5B0%5D={p}" if page > 1 else f"https://www.fantasy.co.jp/shoplist/?area%5B%5D={p}")
            except urllib.error.HTTPError as ex:
                print("fantasy", p, page, ex); break
            total = total or int((re.findall(r"(\d+) ?件", TX(h)) or ["0"])[0])
            for m in re.finditer(r'<a href="(https://www\.fantasy\.co\.jp/shoplist/shop-\d+/)" class="c-card03">(.*?)</a>', h, re.S):
                seen.add(m.group(1))
                n = re.search(r'c-card03__title">(.*?)</span>', m.group(2), re.S)
                t = TX(m.group(2)); ad = re.search(PREF + r" .+?(?= 現在地から|$)", t)
                n = TX(n.group(1)) if n else ""
                cat = "キッズパーク・屋内遊び場" if PLAY.search(n) else "ゲームセンター" if GAME.search(n) else ""
                if cat and ad:
                    rows.append(row(cat, n, ad.group(0), m.group(1)))
            if f"/page/{page + 1}/" not in h:
                break
            page += 1
        if len(seen) != total:
            print("fantasy 公式の件数と合わない", p, total, len(seen))
    return rows

def bigecho():
    # 公式の店舗地図が読むデータ。広い範囲をいちどに頼むと503になる（重い）ので、県→市区町村の順に、店のある所だけ小さい範囲で読む
    ks, got, total, done = urllib.parse.quote(json.dumps(["短縮ＵＲＬ"], ensure_ascii=False)), {}, 0, []
    area = lambda a="": json.loads(get("https://shop.big-echo.jp/api/area?" + ("a=" + urllib.parse.quote(a) if a else "")))["data"]
    for p in area():
        total += p["count"]
        for c in area(p["name"]):
            la, lo = c["lat"], c["lng"]
            if any(abs(la - a) < 0.02 and abs(lo - b) < 0.02 for a, b in done):
                continue
            done.append((la, lo))
            j = json.loads(get(f"https://shop.big-echo.jp/api/point?b={la - 0.09:.4f},{lo - 0.11:.4f},{la + 0.09:.4f},{lo + 0.11:.4f}&f={ks}&np=%7B%7D"))
            for x in j["items"]:
                got[x["key"]] = x
    print("bigecho 公式の総数", total, "読めた", len(got))
    return [row("カラオケ", re.sub(r"^カラオケ ", "", N(x["name"])), x["address"], x.get("短縮ＵＲＬ") or "https://shop.big-echo.jp/#" + x["key"], lat=x["latitude"], lon=x["longitude"]) for x in got.values()]

def karatetsu():
    h, out = get("https://www.karatetsu.com/tenpo/"), []
    for slug, n in dict(re.findall(r'<a[^>]*href="(?:/tenpo/)?([a-z0-9-]+)/"[^>]*>\s*(?:[\d/]+OPEN! ?)?([^<]*店)\s*<', h)).items():
        # ふつうの店は basic_data の住所、コラボミックスの店はページの「住所」から読む
        m = re.search(r"住所 〒?\s*\d{3}-?\d{4}\s+(.+?) 電話番号", TX(get(f"https://www.karatetsu.com/tenpo/{slug}/")))
        try:
            ad = m.group(1) if m else N(json.loads(get(f"https://www.karatetsu.com/tenpo/basic_data/{slug}.json").lstrip("\ufeff")).get("address"))
        except Exception as ex:
            print("karatetsu 読めない", slug, ex); continue
        if ad:
            ad = ad if re.match(PREF, ad) else ("東京都" if re.match(r"\S{1,4}区", ad) else "京都府" if ad.startswith("京都市") else "") + ad
            out.append(row("カラオケ", "カラオケの鉄人 " + n, ad, f"https://www.karatetsu.com/tenpo/{slug}/"))
        else:
            print("karatetsu 住所なし", slug)
    return out

def utahiroba():
    out, p = [], 1
    while p < 30:
        h = get(f"https://www.utahiro.com/shops/search?page={p}")
        ms = re.findall(r'<a href="(/shops/st_[^"#]+)"[^>]*><h2[^>]*>(.*?)</h2></a>.*?<p>(.*?)</p>', h, re.S)
        for u, n, a in ms:
            out.append(row("カラオケ", "カラオケルーム歌広場 " + TX(n), TX(a), "https://www.utahiro.com" + u))
        if not ms or f"page={p + 1}" not in h:
            break
        p += 1
    return out

def kidokid():
    # ボーネルンド（キドキド・あそびのせかい・プレイヴィル）。名前は一覧、住所は店のページから
    h, out = get("https://kidokid.bornelund.co.jp/shop.html"), []
    for u, n in dict(re.findall(r'<a[^>]*href="(https://(?:kidokid|playville)\.bornelund\.co\.jp/[a-z0-9-]+)/?"[^>]*>(.*?)</a>', h, re.S)).items():
        n = TX(n)
        if not re.search("店|プレイヴィル|PLAYLOT", n):
            continue
        t = re.sub(r"(" + PREF + r") ?(\S+?[市区]) (?=\S+[町村] ?\d)", r"\1\2", TX(get(u + "/"))).replace("町 ", "町")
        ad = re.search(r"(?:" + PREF + r" ?|(?<=住所 )(?=さいたま市))[^ ]+?[市区町村郡][^ ]*?\d[\d丁目番号‐-]*", t)
        if ad:
            out.append(row("キッズパーク・屋内遊び場", n if "PLAYLOT" in n or "プレイヴィル" in n or "キドキド" in n else n + "（キドキド）", re.sub("^(?=さいたま市)", "埼玉県", ad.group(0)), u + "/"))
        else:
            print("kidokid 住所なし", n, u)
    return out

def adores():
    # アドアーズ（ワイドレジャー）。閉店した店も一覧に残っているので、住所の無いものは入れない
    h, out = get("https://www.adores.jp/tenpo/"), []
    for b in re.sub(r"<!--.*?-->", "", h, flags=re.S).split('class="storeblock"')[1:]:
        n, ad, u = re.search(r"<h3[^>]*>(.*?)</h3>", b, re.S), re.search(r"〒\s*\d{3}-?\d{4}[\s　]*(.*?)</p>", b, re.S), re.search(r'href="([\w-]+\.html)"', b)
        if n and ad and u and "閉店" not in b:
            out.append(row("ゲームセンター", TX(n.group(1)), TX(ad.group(1)), "https://www.adores.jp/tenpo/" + u.group(1)))
    return out

def main():
    import sys
    only = sys.argv[1:]
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    for k, fn in (("manekineko", manekineko), ("joysound", joysound), ("karaokekan", karaokekan), ("banban", banban), ("fantasy", fantasy),
                  ("bigecho", bigecho), ("karatetsu", karatetsu), ("utahiroba", utahiroba), ("kidokid", kidokid), ("adores", adores)):
        if only and k not in only:
            continue
        try:
            rs = list({r["url"]: r for r in fn()}.values())
        except Exception as ex:
            print(k, "：取れなかった（前回のまま）", repr(ex)); continue
        if len(rs) < len(old.get(k, [])) * 0.6:
            print(k, "：少なすぎる（前回のまま）", len(rs)); continue
        old[k] = rs
        print(k, len(rs), rs[:2], flush=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(json.dumps(k) + ":[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in v) + "\n]" for k, v in old.items()) + "\n}\n")

if __name__ == "__main__":
    main()
