# -*- coding: utf-8 -*-
# business_events.py — ビジネスのイベント（セミナー・展示会/商談会・交流会・相談会）を business.json に作る
# 2026-12-21 ナギサ「よし、ビジネス系も入れよう、イベントとして」。遊びの events.json とは混ぜない（サイトでも入口を分ける）
# 取り先は主催者・会場の公式の一覧だけ（まとめサイトは使わない）。robots.txt で断っている所は読まない。申し込みが終わったもの・海外だけの会場は入れない
#   jetro ジェトロ / hub 東京都 Startup Hub Tokyo / bigsight 東京ビッグサイト（入場区分が商談） / makuhari 幕張メッセ（対象がビジネス） / osakacci 大阪商工会議所 / sapporocci 札幌商工会議所
# 取れなかった取り先は、前回の分（まだ終わっていないもの）をそのまま残す
import collections, datetime, hashlib, html, json, os, re, time, unicodedata, urllib.error, urllib.parse, urllib.request, urllib.robotparser
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "business.json")
UA = {"User-Agent": "Mozilla/5.0 poke-events-business"}
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
T = TODAY.isoformat()
CATS = ["セミナー・講座", "展示会・商談会", "交流会", "相談会"]
PREFS = "北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県 鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県 福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県".split()
ROB = {}
TX = lambda s: re.sub(r"\s+", " ", unicodedata.normalize("NFKC", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).replace("\u200b", "")).strip()

def get(u):
    b = "/".join(u.split("/")[:3])
    if b not in ROB:
        r = urllib.robotparser.RobotFileParser()
        try:
            r.parse(urllib.request.urlopen(urllib.request.Request(b + "/robots.txt", headers=UA), timeout=30).read().decode("utf-8", "ignore").splitlines())
        except urllib.error.HTTPError as e:
            r.parse(["User-agent: *", "Disallow: /"] if e.code in (401, 403) else [])
        ROB[b] = r
    if not ROB[b].can_fetch(UA["User-Agent"], u):
        raise RuntimeError("robots.txt で断っている " + u)
    time.sleep(0.6)
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8", "ignore")

def iso(y, m, d):
    try:
        return datetime.date(int(y), int(m), int(d)).isoformat()
    except ValueError:
        return ""

def dates(t):
    """「2027年1月16日、17日」「2027.01.15(金) 〜 2027.01.17(日)」などから開始日と終了日"""
    ds = [iso(*x) for x in re.findall(r"(20\d\d)\s*[年./-]\s*(\d{1,2})\s*[月./-]\s*(\d{1,2})", t)]
    m = re.fullmatch(r".*?(20\d\d)年\s*(\d{1,2})月\s*\d{1,2}日((?:\s*[、,・~〜～-]\s*(?:\d{1,2}月)?\s*\d{1,2}日(?:\([^)]*\))?)+).*", t)
    if m:
        mo = int(m.group(2))
        for a, b in re.findall(r"(?:(\d{1,2})月)?\s*(\d{1,2})日", m.group(3)):
            mo = int(a) if a else mo
            ds.append(iso(m.group(1), mo, b))
    ds = [d for d in ds if d]
    return (min(ds), max(ds)) if ds else ("", "")

# 市の名前 → 県（スポットのデータから。2つ以上の県にある名前は使わない）
def cities():
    c = collections.defaultdict(set)
    for i in range(1, 48):
        for s in json.load(open(os.path.join(ROOT, "spots", f"{i:02d}.json"), encoding="utf-8"))["spots"]:
            m = re.match(r"(.{1,6}?市)", s.get("area", ""))
            if m:
                c[m.group(1)].add(f"{i:02d}")
    return {k: next(iter(v)) for k, v in c.items() if len(v) == 1}

def place(v, city):
    """会場の文字 → (県コード, 市)。分からなければ ("", "")"""
    for i, p in enumerate(PREFS):
        if p in v:
            m = re.search(re.escape(p) + r"\s*(\S{1,6}?[市区町村])", v)
            return f"{i + 1:02d}", m.group(1) if m else ""
    for k, p in city.items():
        if k in v:
            return p, k
    for i, p in enumerate(PREFS):
        if re.search(r"(?<![一-龥])" + p.rstrip("都府県" if p != "京都府" else "府") + r"(?![一-龥])", v):
            return f"{i + 1:02d}", ""
    for k, p in city.items():
        if re.search(r"(?<![一-龥])" + re.escape(k[:-1]) + r"(?![一-龥])", v):
            return p, k
    return "", ""

def kind(t, hint=""):
    x = t + " " + hint
    if re.search(r"相談会|個別相談|海外展開相談|event_advice", x) and not re.search(r"セミナー|講座", t):
        return "相談会"
    if re.search(r"交流会|ネットワーキング|ミートアップ|Meetup|名刺交換", x, re.I) and not re.search(r"セミナー|講座", t):
        return "交流会"
    if re.search(r"展示会|商談会|見本市|EXPO|フェア(?!ウェル)|event_tradefair|マッチング", x, re.I) and not re.search(r"セミナー|講座|ウェビナー", t):
        return "展示会・商談会"
    return "セミナー・講座"

def ev(sid, title, start, end, url, src, pref="", area="", venue="", cat="", online=False):
    e = dict(id=f"bz-{sid}-" + hashlib.md5((url + start + title).encode()).hexdigest()[:8], title=title[:160], pref=pref or "00", area=area, venue=venue[:80],
             cat=cat or kind(title), start=start, end=end, url=url, src=src)
    if online:
        e["online"] = True
    return e

def jetro(city):
    out = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", get("https://www.jetro.go.jp/events/"), re.S):
        m = re.search(r'<a href="(/events/[^"]+)"[^>]*>(.*?)</a>', r, re.S)
        td = [TX(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if not m or len(td) < 3 or "受付終了" in td[2]:
            continue
        t, (a, b) = TX(m.group(2)), dates(td[0])
        reg = re.findall(r'class="regions" value="([^"]+)"', r)
        online = "オンライン" in td[1] or "配信" in td[1] or reg == ["online"]
        if re.search(r"出展募集|ミッション|視察", t) or ("overseas" in reg and not online):
            continue
        v = re.sub(r"[/／]?同時ライブ配信", "", td[1])
        p, c = ("", "") if v.startswith("オンライン") or "overseas" in reg else place(v, city)
        if not p and not online:
            print("ジェトロ：場所が分からない", v, t); continue
        out.append(ev("jetro", t, a, b, "https://www.jetro.go.jp" + m.group(1), "ジェトロ", p, c, "オンライン" if not p else v, kind(t, " ".join(re.findall(r'class="cates" value="(event_tradefair|event_advice)"', r))), online))
    return out

def hub(city):
    out, seen = [], set()
    for n in range(1, 25):
        cards = get(f"https://startup-station.jp/eventseminar/TAA0102?page={n}").split('<div class="panel-group">')[1:]
        new = 0
        for x in cards:
            g = lambda pat: TX((re.search(pat, x, re.S) or [0, ""])[1])
            i = re.search(r"event_id=(E\d+)", x)
            if not i or i.group(1) in seen:
                continue
            seen.add(i.group(1)); new += 1
            t, v, st = g(r'lbl_event_name"[^>]*>(.*?)</span>'), g(r'lbl_venue_kbn">(.*?)</span>'), g(r'lbl_application_sts">状況</h4>(.*?)</div>')
            d = re.search(r"(20\d\d)/(\d\d)/(\d\d)", g(r'lbl_event_datetime">開催日時</h4>(.*?)</div>'))
            if not t or not d or "受付中" not in st or "キャンセル待ち" in st:
                continue
            a = "-".join(d.groups()); tag = " ".join(re.findall(r'class="category">(.*?)</p>', x))
            out.append(ev("hub", t, a, a, "https://startup-station.jp/eventseminar/TAA0103?event_id=" + i.group(1), "TOKYO創業ステーション", "13", {"丸の内": "千代田区", "多摩": "立川市"}.get(v, ""),
                          "TOKYO創業ステーション " + v if v in ("丸の内", "多摩") else v, "相談会" if tag == "相談会" else "交流会" if tag == "交流会" else kind(t), bool(re.search("オンライン", t))))
        if not new:
            break
    return out

def bigsight(city):
    out = []
    for n in range(1, 13):
        arts = re.findall(r'<article class="lyt-event-01">(.*?)</article>', get(f"https://www.bigsight.jp/visitor/event/search.php?page={n}"), re.S)
        for x in arts:
            d = {TX(k): v for k, v in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", x, re.S)}
            t = TX(re.sub(r"<svg.*?</svg>", "", re.search(r"<h3[^>]*>(.*?)</h3>", x, re.S).group(1), flags=re.S))
            u = re.search(r'href="(https?://[^"]+)"', d.get("URL", "") or x)
            a, b = dates(TX(d.get("開催期間")))
            if "商談" in TX(d.get("入場区分")) and a and t:
                out.append(ev("bigsight", t, a, b, u.group(1).replace("http://", "https://") if u else "https://www.bigsight.jp/visitor/event/", "東京ビッグサイト", "13", "江東区", "東京ビッグサイト " + TX(d.get("利用施設")), "展示会・商談会"))
        if not arts:
            break
    return out

def makuhari(city):
    out = []
    for x in re.findall(r'<li class="eventInr clear">(.*?)</li>', get("https://www.m-messe.co.jp/event/"), re.S):
        t = TX(re.search(r'eventTit">(.*?)</div>', x, re.S).group(1)); a, b = dates(TX(re.search(r'class="date">(.*?)</div>', x, re.S).group(1)))
        if re.search(r"ビジネス|商談|業界", TX(re.search(r'class="target">(.*?)</div>', x, re.S).group(1))):
            out.append(ev("makuhari", t, a, b, "https://www.m-messe.co.jp" + re.search(r'href="(/event/detail/\d+)"', x).group(1), "幕張メッセ", "12", "千葉市美浜区", "幕張メッセ", "展示会・商談会"))
    return out

def osakacci(city):
    out, base = [], "https://www.osaka.cci.or.jp/event/seminar/"
    for k in range(4):
        y, m = divmod(TODAY.year * 12 + TODAY.month - 1 + k, 12); m += 1
        for off in range(0, 120, 12):
            rs = re.findall(r'<tr>(.*?)</tr>', get(f"{base}index.php?offset={off}&mode=pc&search_type=menu&s_ym={y}{m:02d}"), re.S)
            rs = [r for r in rs if "td_day" in r]
            for r in rs:
                d, a = re.search(r'td_day">(.*?)</td>', r, re.S), re.search(r'td_tit[^>]*>.*?<a href="([^"]+)">(.*?)</a>', r, re.S)
                md = re.findall(r"(\d{1,2})/(\d{1,2})", TX(d.group(1)))
                t = TX(a.group(2)) if a else ""
                if not t or not md or int(md[0][0]) != m or re.search(r"のご案内|検定試験|オンデマンド|満席|受付終了", t):    # 通年のサービス案内・オンデマンド講座は入れない
                    continue
                s, e = iso(y, *md[0]), iso(y + (int(md[-1][0]) < m), *md[-1])
                if not s or not e or (datetime.date.fromisoformat(e) - datetime.date.fromisoformat(s)).days > 100:
                    continue
                v = re.search(r"場所[::]\s*(.*?)\s*時間[::]", TX(r)); v = v.group(1) if v else ""
                on = bool(re.search(r"オンライン|Zoom|配信|WEB", v + t, re.I))
                only = on and not re.search(r"会議所|ビル|会館|会場", v)
                out.append(ev("osakacci", t, s, e, urllib.parse.urljoin(base, a.group(1)), "大阪商工会議所", "" if only else "27", "" if only else "大阪市", v or "大阪商工会議所", online=on))
            if len(rs) < 12:
                break
    return out

def sapporocci(city):
    out = []
    h = get("https://www.sapporo-cci.or.jp/web/events/")
    for x in re.findall(r"<dl>\s*(<dd>.*?)</dl>", h[h.find("ev_list"):], re.S):
        dd = re.findall(r"<dd>(.*?)</dd>", x, re.S); a, b = dates(TX(dd[0]).replace(" ", "")) if dd else ("", "")
        m = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', dd[1], re.S) if len(dd) > 2 else None
        if not m or not a or re.search(r"スタンプラリー|ウォーク|検定試験", m.group(2)):
            continue
        v = re.search(r'class="location">(.*?)</div>', dd[2], re.S); v = TX(v.group(1)) if v else ""
        on = bool(re.search(r"オンライン|Zoom|配信|WEB", v + m.group(2), re.I))
        only = on and not re.search(r"センター|ビル|会館|階", v)
        out.append(ev("sapporocci", TX(m.group(2)), a, b, urllib.parse.urljoin("https://www.sapporo-cci.or.jp/web/events/", m.group(1).strip()).replace("http://", "https://"), "札幌商工会議所", "" if only else "01", "" if only else "札幌市", v, online=on))
    return out

def main():
    old = json.load(open(OUT, encoding="utf-8")).get("events", []) if os.path.exists(OUT) else []
    city, out = cities(), []
    for fn in (jetro, hub, bigsight, makuhari, osakacci, sapporocci):
        mine = [e for e in old if e["id"].startswith(f"bz-{fn.__name__}-")]
        try:
            got = [e for e in fn(city) if e["start"] and e["end"] >= T and e["title"] and e["url"].startswith("https://")]
        except Exception as ex:
            print(fn.__name__, "：取れなかった（前回のまま）", repr(ex)); got = mine
        print(fn.__name__, len(got)); out += got
    out += json.load(open(os.path.join(ROOT, "tools", "business_hand.json"), encoding="utf-8"))    # 掲載依頼など、手で足したもの（終わったら自動で消える）
    seen, res = set(), []
    for e in sorted(out, key=lambda e: (e["start"], e["id"])):
        k = (re.sub(r"\W", "", e["title"]).lower(), e["start"])
        if e["end"] < T or k in seen:
            continue
        seen.add(k); res.append(e)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write('{"schema":1,"updated":"%s","cats":%s,"events":[\n' % (T, json.dumps(CATS, ensure_ascii=False)) + ",\n".join(json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in res) + "\n]}\n")
    print("business.json", len(res), collections.Counter(e["cat"] for e in res), "オンライン", sum("online" in e for e in res))

if __name__ == "__main__":
    main()
