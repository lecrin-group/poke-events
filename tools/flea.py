# flea.py — フリーマーケットを主催者の公式スケジュールから自動で取り込む（2026-12-07 ナギサ「フリマが0件。大井競馬場のが入ってない」→「全国にあるっしょ」）
# sync.yml が sync.py のあとに毎日動かして、events.json に直接入れる（AI・トークン不要）
# 取り先（主催者の公式だけ。まとめサイトは使わない）
#   trx-  東京リサイクル運動市民の会 https://trx.jp/schejule（大井競馬場 TokyoCityFleaMarket・イケ・サンパーク・中野セントラルパークなど。東京）
#   fj-   フリマジャパン https://www.fmfm-king.com/（大阪・京都・兵庫・奈良・滋賀・和歌山・三重・愛知・岐阜・香川・長野・富山の公園やモール）
#   rec-  リサイクル運動市民の会 https://www2.recycler.jp/（味の素スタジアム・東京国際フォーラム・世田谷公園・木場公園・錦糸公園・光が丘公園など。東京）2026-12-06 足した
# 決まり
# - 60日先まで。同じ会場で日付がつづいていたら1件にまとめる
# - 中止（canceled・中止）は入れない。前に入れたものが公式から消えたら外す（その取り先が取れたときだけ）
# - 取り先が取れなかったときは、その取り先のイベントはそのまま
# 取り先を足すときは SOURCES に (id の頭, 関数) を足す
import json, re, sys, datetime, hashlib, urllib.request, urllib.parse

JST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = datetime.datetime.now(JST).date()
DAYS = 60
PREFS = ["北海道", "青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県", "茨城県", "栃木県", "群馬県", "埼玉県", "千葉県", "東京都", "神奈川県",
         "新潟県", "富山県", "石川県", "福井県", "山梨県", "長野県", "岐阜県", "静岡県", "愛知県", "三重県", "滋賀県", "京都府", "大阪府", "兵庫県",
         "奈良県", "和歌山県", "鳥取県", "島根県", "岡山県", "広島県", "山口県", "徳島県", "香川県", "愛媛県", "高知県", "福岡県", "佐賀県", "長崎県",
         "熊本県", "大分県", "宮崎県", "鹿児島県", "沖縄県"]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 poke-events-flea"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def text(h):
    h = re.sub(r"(?s)<(script|style).*?</\1>", "", h)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))

def year_of(mo):
    return TODAY.year + (1 if mo < TODAY.month - 1 else 0)

CITY_PREF = {"札幌市": "01", "仙台市": "04", "さいたま市": "11", "千葉市": "12", "横浜市": "14", "川崎市": "14", "相模原市": "14", "新潟市": "15",
             "静岡市": "22", "浜松市": "22", "名古屋市": "23", "京都市": "26", "大阪市": "27", "堺市": "27", "神戸市": "28", "岡山市": "33",
             "広島市": "34", "北九州市": "40", "福岡市": "40", "熊本市": "43"}

def addr(s):
    # 住所 → (県コード, 市区町村)
    s = re.sub(r"〒?\s*\d{3}-?\d{4}\s*", "", s).strip()
    for i, p in enumerate(PREFS):
        if s.startswith(p):
            rest = s[len(p):].strip()
            while rest.startswith(p):   # 「神奈川県神奈川県横浜市…」のように県名が2回ある住所（2026-12-28）
                rest = rest[len(p):].strip()
            m = re.match(r"(.+?市.+?区|.+?郡.+?[町村]|.+?[市区町村])", rest)
            a = m.group(1) if m else ""
            if a.endswith("市") and rest[len(a):len(a) + 1] == "市":   # 四日市市・廿日市市・野々市市
                a += "市"
            return "%02d" % (i + 1), a
    # 県名が書いていない住所（「京都市下京区…」など）は政令市から決める
    for city, code in CITY_PREF.items():
        if s.startswith(city):
            m = re.match(r"(.+?市.+?区|.+?市)", s)
            return code, (m.group(1) if m else city)
    return None, ""

def key(s):
    return hashlib.md5(s.encode()).hexdigest()[:6]

# ---------- 東京リサイクル運動市民の会 ----------
TRX = "https://trx.jp/schejule"
TRX_PREF = {"品川区": "13", "豊島区": "13", "中野区": "13", "武蔵野市": "13", "武蔵村山市": "13"}
TRX_EN = {"大井競馬場": "Tokyo City Flea Market (Oi Racecourse)"}

def trx_title(name):
    n = re.sub(r"^【[^】]*】\s*", "", name)
    n = n.replace("TokyoCityFleaMarket", " 東京シティフリーマーケット")
    if "フリーマーケット" not in n and "フリマ" not in n:
        n = re.sub(r"(〈[^〉]*〉)?$", lambda m: " フリーマーケット" + (m.group(1) or ""), n, count=1)
    return re.sub(r"\s+", " ", n).strip()

def src_trx():
    t = text(get(TRX)).split("イベント一覧", 1)[-1]
    out = []
    for m in re.finditer(r"(\d{2})/(\d{2})（.）\s+(\S+?[区市町村])\s+(.+?)(?=\s+\d{2}/\d{2}（|\s+フリーマーケット開催情報|$)", t):
        mo, da, area, name = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4).strip()
        try:
            d = datetime.date(year_of(mo), mo, da)
        except ValueError:
            continue
        if re.search(r"cancel|中止", name, re.I):
            continue
        venue = re.sub(r"\s*(TokyoCityFleaMarket|〈[^〉]*〉)", "", re.sub(r"^【[^】]*】\s*", "", name)).strip()
        if area not in TRX_PREF:
            print("trx：県が分からない開催地（東京として入れた）:", area, name)
        e = {"title": trx_title(name), "pref": TRX_PREF.get(area, "13"), "area": area, "venue": venue, "url": TRX, "dates": [d]}
        for k, v in TRX_EN.items():
            if k in venue:
                e["en"] = v
        out.append(e)
    return out

# ---------- フリマジャパン ----------
FJ = "https://www.fmfm-king.com"
FJ_AREAS = ["", "osaka", "kyoto", "hyogo", "nara", "shiga", "wakayama", "mie", "aichi", "gifu", "kagawa", "nagano", "toyama"]

def fj_dates(s):
    # 「2026年12月19日（土）・20日（日）」「2026年12月26日（土）・1月9日（土）」などを日付の並びに
    m = re.match(r"\s*(20\d\d)年\s*(\d{1,2})月\s*(\d{1,2})日", s)
    if not m:
        return []
    y, mo, da = int(m.group(1)), int(m.group(2)), int(m.group(3))
    ds = [datetime.date(y, mo, da)]
    rest = s[m.end():]
    while True:
        m2 = re.match(r"\s*（[^）]*）\s*[・、,]\s*(?:(\d{1,2})月)?\s*(\d{1,2})日", rest)
        if not m2:
            break
        if m2.group(1):
            nmo = int(m2.group(1)); y = y + (1 if nmo < mo else 0); mo = nmo
        try:
            ds.append(datetime.date(y, mo, int(m2.group(2))))
        except ValueError:
            break
        rest = rest[m2.end():]
    return ds

def src_fj():
    links = set()
    ok = 0
    for a in FJ_AREAS:
        try:
            h = get(f"{FJ}/{a}/" if a else FJ + "/")
            ok += 1
        except Exception as ex:
            print("fj：一覧が取れなかった", a, ex); continue
        links |= set(re.findall(r'href="(?:https://www\.fmfm-king\.com)?/([a-z0-9_-]*?\d{1,2}-\d{1,2}(?:-\d{1,2})*)/"', h))
    if not ok:
        raise RuntimeError("フリマジャパンの一覧が1つも取れなかった")
    out = []
    for p in sorted(links):
        u = f"{FJ}/{p}/"
        try:
            h = get(u)
        except Exception as ex:
            print("fj：取れなかった", u, ex); continue
        t = text(h)
        i = t.find("イベント情報詳細")
        if i < 0:
            continue
        t = t[i:i + 600]
        g = lambda k: (re.search(k + r"\s*[：:]\s*(.+?)\s+(?=開催場所|会場住所|開催日時|《|※|$)", t) or [None, ""])[1].strip()
        place, ad, when = g("開催場所"), g("会場住所"), (re.search(r"開催日時\s*[：:]\s*(.+?)(?:《|$)", t) or [None, ""])[1]
        pref, area = addr(ad)
        ds = [d for d in fj_dates(when)]
        head = h[:h.find("イベント情報詳細")] if "イベント情報詳細" in h else ""
        if not pref or not ds or re.search(r"【[^】]*(中止|延期)[^】]*】|開催中止|中止となりました|中止になりました", text(head) + when.split("※")[0], re.I):
            print("fj：読めなかった", u, ad[:30], when[:40]); continue
        ti = re.search(r"<title>(.*?)</title>", h, re.S)
        title = re.sub(r"\s*-\s*フリマジャパン\s*$", "", ti.group(1).strip()) if ti else place
        title = re.sub(r"\s+", " ", re.sub(r"【[^】]*】", " ", title).replace("｜", " ")).strip()
        venue = re.sub(r"\s*[（(][^）)]*[）)]\s*$", "", place).strip() or title
        out.append({"title": title, "pref": pref, "area": area, "venue": venue, "url": u, "dates": ds})
    return out

# ---------- リサイクル運動市民の会 ----------
REC = "https://www2.recycler.jp/"

def src_rec():
    ids = set()
    for u in (REC, REC + "schedule.php"):
        ids |= set(re.findall(r"eventautonum=(\d{9})", get(u)))
    if not ids:
        raise RuntimeError("リサイクル運動市民の会の予定が読めなかった")
    out = []
    for i in sorted(ids):
        y, mo, da = 2000 + int(i[3:5]), int(i[5:7]), int(i[7:9])
        try:
            d = datetime.date(y, mo, da)
        except ValueError:
            continue
        u = f"{REC}hall_detail.php?eventautonum={i}"
        try:
            h = get(u)
        except Exception as ex:
            print("rec：取れなかった", u, ex); continue
        h1 = re.search(r"<h1>(.*?)</h1>", h, re.S)
        venue = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h1.group(1))).strip() if h1 else ""
        t = text(h)
        m0 = re.search(r"開催日[:：]\s*(\d{4}-\d{2}-\d{2})", t)
        if m0 and m0.group(1) != d.isoformat():
            continue   # 雨の日の順延日のページ（本当の開催日は別）
        m = re.search(r"住所\s+(?:〒?\s*\d{3}-?\d{4}\s*)?(\S+)", t)
        ad = m.group(1) if m else ""
        if ad and not ad.startswith(tuple(PREFS)) and re.match(r"[^\s]{1,5}?[区市町村]", ad):
            ad = "東京都" + ad   # この会は東京の会。県名なしの「江東区…」「福生市…」は東京都
        pref, area = addr(ad)
        if not venue or not pref or re.search(r"【[^】]*(中止|延期)[^】]*】|開催中止", venue):
            print("rec：読めなかった", u, venue[:30], ad[:30]); continue
        place = re.sub(r"^＜([^＞]+)＞.*$", r"\1", venue)
        title = venue if re.search(r"フリマ|フリーマーケット|マーケット|蚤の市", venue) else place + " フリーマーケット"
        out.append({"title": title, "pref": pref, "area": area, "venue": place, "url": u, "dates": [d]})
    return out

SOURCES = [("trx", src_trx), ("fj", src_fj), ("rec", src_rec)]

def build(prefix, raw):
    end = TODAY + datetime.timedelta(days=DAYS)
    one = []
    for r in raw:
        for d in r["dates"]:
            if TODAY <= d <= end:
                one.append((r, d))
    one.sort(key=lambda x: (x[0]["title"], x[0]["venue"], x[1]))
    evs = []
    for r, d in one:
        if evs and evs[-1]["title"] == r["title"] and evs[-1]["venue"] == r["venue"] and datetime.date.fromisoformat(evs[-1]["end"]) + datetime.timedelta(days=1) == d:
            evs[-1]["end"] = d.isoformat(); continue
        if evs and evs[-1]["title"] == r["title"] and evs[-1]["venue"] == r["venue"] and evs[-1]["end"] >= d.isoformat():
            continue
        e = {"id": f"{prefix}-{key(r['venue'])}-{d.strftime('%Y%m%d')}", "title": r["title"], "pref": r["pref"], "area": r["area"], "venue": r["venue"],
             "cat": "フェス・祭り", "start": d.isoformat(), "end": d.isoformat(), "url": r["url"], "src": r["url"]}
        if r.get("en"):
            e["en"] = r["en"]
        evs.append(e)
    return evs

def main():
    cur = json.load(open("events.json", encoding="utf-8"))
    events = cur["events"]
    changed = False
    for prefix, fn in SOURCES:
        try:
            raw = fn()
        except Exception as ex:
            print(f"{prefix}：取れなかった（そのまま）:", ex); continue
        if not raw:
            print(f"{prefix}：0件（読めなかったかも。そのまま）"); continue
        evs = build(prefix, raw)
        old = [e for e in events if e["id"].startswith(prefix + "-")]
        if sorted(old, key=lambda e: e["id"]) == sorted(evs, key=lambda e: e["id"]):
            print(f"{prefix}：{len(evs)} 件（変わりなし）"); continue
        events = [e for e in events if not e["id"].startswith(prefix + "-")] + evs
        changed = True
        print(f"{prefix}：{len(evs)} 件（新しく {len({e['id'] for e in evs} - {e['id'] for e in old})}・外した {len({e['id'] for e in old} - {e['id'] for e in evs})}）")
        for e in sorted(evs, key=lambda e: e["start"]):
            print("  ", e["start"], e["end"], e["pref"], e["area"], e["title"])
    if not changed:
        return
    events.sort(key=lambda e: (e["start"], e["id"]))
    with open("events.json", "w", encoding="utf-8") as f:   # sync.py と同じ書き方
        json.dump({"schema": 1, "updated": cur.get("updated", ""), "events": events}, f, ensure_ascii=False, indent=1)
        f.write("\n")

if __name__ == "__main__":
    main()
