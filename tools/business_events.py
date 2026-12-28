# -*- coding: utf-8 -*-
# business_events.py — ビジネスのイベント（セミナー・展示会/商談会・交流会・相談会）を business.json に作る
# 2026-12-21 ナギサ「よし、ビジネス系も入れよう、イベントとして」。遊びの events.json とは混ぜない（サイトでも入口を分ける）
# 取り先は主催者・会場の公式の一覧だけ（まとめサイトは使わない）。robots.txt で断っている所は読まない。申し込みが終わったもの・海外だけの会場は入れない
#   cci 各地の商工会議所・よろず支援拠点・県の産業支援センター（下の CCI の表。同じ形の一覧を1つの読み方で読む。2026-12-21 ナギサ「ビジネスのイベントも」）
#   jnet21 中小機構 J-Net21 のセミナー告知の新着 RSS（全国。前回分に足していく） / hub 東京都 Startup Hub Tokyo / bigsight 東京ビッグサイト（入場区分が商談） / makuhari 幕張メッセ（対象がビジネス） / osakacci 大阪商工会議所 / sapporocci 札幌商工会議所
# 使い方：python3 tools/business_events.py（全部。sync-events）／ local（Mac でしか読めない所だけ）
# 取れなかった取り先は、前回の分（まだ終わっていないもの）をそのまま残す
import collections, concurrent.futures, datetime, hashlib, html, json, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request, urllib.robotparser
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
    u = urllib.parse.quote(u, safe="%/:?&=#+,;@~!$'()*[]")      # 日本語の入ったアドレス（神戸・岐阜など）。もう直してある %E3… はそのまま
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
    raw = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25).read()
    m = re.search(rb'charset=["\']?([\w-]+)', raw[:3000])
    enc = m.group(1).decode().lower() if m else "utf-8"
    return raw.decode({"shift_jis": "cp932", "x-sjis": "cp932", "sjis": "cp932"}.get(enc, enc), "ignore")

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

# 各地の商工会議所（id, 名前, 県コード, 市, 一覧のページ）。一覧に並ぶリンクのうち、題名がセミナー・講座・交流会などで、日付が先のものを入れる
CCI = [("noshiro", "能代商工会議所", "05", "能代市", "https://www.noshiro-cci.jp/"), ("tottori", "鳥取商工会議所", "31", "鳥取市", "https://tottori-cci.or.jp/"),   # 2026-12-24
       ("sendai", "仙台商工会議所", "04", "仙台市", "https://www.sendaicci.or.jp/"), ("akita", "秋田商工会議所", "05", "秋田市", "https://www.akitacci.or.jp/"),
       ("yamagata", "山形商工会議所", "06", "山形市", "https://www.yamagata-cci.or.jp/seminar/"), ("utsunomiya", "宇都宮商工会議所", "09", "宇都宮市", "https://www.u-cci.or.jp/"),
       ("saitama", "さいたま商工会議所", "11", "さいたま市", "https://www.saitamacci.or.jp/"), ("chiba", "千葉商工会議所", "12", "千葉市", "https://chiba-cci.or.jp/"),
       ("yokohama", "横浜商工会議所", "14", "横浜市", "https://www.yokohama-cci.or.jp/event/"), ("kawasaki", "川崎商工会議所", "14", "川崎市", "https://www.kawasaki-cci.or.jp/"),
       ("kanazawa", "金沢商工会議所", "17", "金沢市", "https://www.kanazawa-cci.or.jp/"), ("kofu", "甲府商工会議所", "19", "甲府市", "https://www.kofucci.or.jp/seminar/"),
       ("nagano", "長野商工会議所", "20", "長野市", "https://www.nagano-cci.or.jp/"), ("shizuoka", "静岡商工会議所", "22", "静岡市", "https://www.shizuoka-cci.or.jp/"),
       ("hamamatsu", "浜松商工会議所", "22", "浜松市", "https://www.hamamatsu-cci.or.jp/events/"), ("nagoya", "名古屋商工会議所", "23", "名古屋市", "https://www.nagoya-cci.or.jp/event/"),
       ("tsu", "津商工会議所", "24", "津市", "https://www.tsucci.or.jp/"), ("sakai", "堺商工会議所", "27", "堺市", "https://sakaicci.or.jp/"),
       ("kobe", "神戸商工会議所", "28", "神戸市", "https://www.kobe-cci.or.jp/category/event/"), ("himeji", "姫路商工会議所", "28", "姫路市", "https://www.himeji-cci.or.jp/"),
       ("nara", "奈良商工会議所", "29", "奈良市", "https://www.nara-cci.or.jp/seminar"), ("wakayama", "和歌山商工会議所", "30", "和歌山市", "https://www.wakayama-cci.or.jp/"),
       ("okayama", "岡山商工会議所", "33", "岡山市", "https://www.okayama-cci.or.jp/"), ("hiroshima", "広島商工会議所", "34", "広島市", "https://www.hiroshimacci.or.jp/event/"),
       ("tokushima", "徳島商工会議所", "36", "徳島市", "https://www.tokushimacci.or.jp/seminar/"), ("fukuoka", "福岡商工会議所", "40", "福岡市", "https://www.fukunet.or.jp/jinzaisaiyo/training/tcci-list/"),
       ("kitakyushu", "北九州商工会議所", "40", "北九州市", "https://www.kitakyushucci.or.jp/seminar-event/seminar-event/"), ("saga", "佐賀商工会議所", "41", "佐賀市", "https://www.saga-cci.or.jp/seminar/"),
       ("oita", "大分商工会議所", "44", "大分市", "https://www.oita-cci.or.jp/"), ("kagoshima", "鹿児島商工会議所", "46", "鹿児島市", "https://www.kagoshima-cci.or.jp/"),
       ("naha", "那覇商工会議所", "47", "那覇市", "https://www.nahacci.or.jp/"),
       # 2026-12-22 ナギサ「ビジネスイベント 0件の県が11あります…強化して」：県の産業支援センターなど（各県の中小企業の支援機関）と前橋・高崎
       ("maebashi", "前橋商工会議所", "10", "前橋市", "https://www.maebashi-cci.or.jp/"), ("takasaki", "高崎商工会議所", "10", "高崎市", "https://www.takasakicci.or.jp/"),
       ("sc02", "21あおもり産業総合支援センター", "02", "", "https://www.21aomori.or.jp/category/seminar"),
       ("sc03", "いわて産業振興センター", "03", "", "https://www.joho-iwate.or.jp/"),
       ("sc05", "あきた企業活性化センター", "05", "", "https://www.bic-akita.or.jp/"),
       ("sc07", "福島県産業振興センター", "07", "", "https://www.f-open.or.jp/"),
       ("sc08", "いばらき中小企業グローバル推進機構", "08", "", "https://www.iis-net.or.jp/"),
       ("sc18", "ふくい産業支援センター", "18", "", "https://www.fisc.jp/"),
       ("sc24", "三重県産業支援センター", "24", "", "https://www.miesc.or.jp/"),
       ("sc31", "鳥取県産業振興機構", "31", "", "https://www.toriton.or.jp/"),
       ("sc32", "しまね産業振興財団", "32", "", "https://www.joho-shimane.or.jp/"),
       ("chuo42", "長崎県中小企業団体中央会", "42", "", "https://www.nagasaki-chuokai.or.jp/"),
       # 2026-12-22 ナギサ「その順で進めて」：人口の割にビジネスが少ない千葉・北海道・愛知・神奈川・埼玉と、1〜2件の滋賀・栃木
       ("sc12", "千葉県産業振興センター", "12", "", "https://www.ccjc-net.or.jp/"),
       ("noastec", "ノーステック財団", "01", "札幌市", "https://www.noastec.jp/"), ("obihiro", "帯広商工会議所", "01", "帯広市", "https://www.occi.or.jp/"),
       ("okazaki", "岡崎商工会議所", "23", "岡崎市", "https://www.okazakicci.or.jp/"), ("ichinomiya", "一宮商工会議所", "23", "一宮市", "https://www.ichinomiya-cci.or.jp/"),
       ("nipc", "名古屋産業振興公社", "23", "名古屋市", "https://www.nipc.or.jp/"),
       ("sc14", "神奈川産業振興センター", "14", "", "https://www.kipc.or.jp/"), ("idec", "横浜企業経営支援財団", "14", "横浜市", "https://www.idec.or.jp/"),
       ("fujisawa", "藤沢商工会議所", "14", "藤沢市", "https://www.fujisawa-cci.or.jp/"),
       ("sc11", "埼玉県産業振興公社", "11", "", "https://www.saitama-j.or.jp/"), ("kawaguchi", "川口商工会議所", "11", "川口市", "https://www.kawaguchicci.or.jp/"),
       ("koshigaya", "越谷商工会議所", "11", "越谷市", "https://www.koshigaya-cci.or.jp/"),
       ("sc25", "滋賀県産業支援プラザ", "25", "", "https://www.shigaplaza.or.jp/"), ("sc09", "栃木県産業振興センター", "09", "", "https://www.tochigi-iin.or.jp/"),
       # 2026-12-23 ナギサ「薄いところを」：0件の青森と、1〜3件の県の商工会議所・支援機関
       ("aomori", "青森商工会議所", "02", "青森市", "https://www.acci.or.jp/"), ("hachinohe", "八戸商工会議所", "02", "八戸市", "https://www.8cci.or.jp/"),
       ("morioka", "盛岡商工会議所", "03", "盛岡市", "https://www.ccimorioka.or.jp/"), ("yonezawa", "米沢商工会議所", "06", "米沢市", "https://www.ycci.or.jp/"),
       ("mito", "水戸商工会議所", "08", "水戸市", "https://mito.inetcci.or.jp/"), ("tci", "つくば研究支援センター", "08", "つくば市", "https://www.tsukuba-tci.co.jp/"),
       ("hakodate", "函館商工会議所", "01", "函館市", "https://www.hakodate.cci.or.jp/"), ("yokosuka", "横須賀商工会議所", "14", "横須賀市", "https://www.yokosukacci.com/"),
       ("nagaoka", "長岡商工会議所", "15", "長岡市", "https://www.nagaokacci.or.jp/"), ("tonio", "富山県新世紀産業機構", "16", "", "https://www.tonio.or.jp/"),
       ("komatsu", "小松商工会議所", "17", "小松市", "https://www.komatsu-cci.or.jp/"), ("takamatsu", "高松商工会議所", "37", "高松市", "https://www.takacci.or.jp/"),
       ("sc37", "かがわ産業支援財団", "37", "", "https://www.kagawa-isf.jp/"), ("sc45", "宮崎県産業振興機構", "45", "", "https://www.mepo.or.jp/"),
       # 国の中小企業の相談所「よろず支援拠点」（各県に1つ。一覧 https://yorozu.smrj.go.jp/base/）。2026-12-21 セミナーが取れた県だけ。秋田・広島・山口は robots で断っている
       ("yorozu06", "山形県よろず支援拠点", "06", "", "https://yorozu-yamagata.com/"),
       ("yorozu15", "新潟県よろず支援拠点", "15", "", "https://www.nico.or.jp/yorozu/"),
       ("yorozu19", "山梨県よろず支援拠点", "19", "", "https://yamanashiyorozu.go.jp/list/"),
       ("yorozu21", "岐阜県よろず支援拠点", "21", "", "https://www.gifu-yorozushien.go.jp/"),
       ("yorozu23", "愛知県よろず支援拠点", "23", "", "https://www.aibsc.jp/"),
       ("yorozu28", "兵庫県よろず支援拠点", "28", "", "https://web.hyogo-iic.ne.jp/keiei/yorozu"),
       ("yorozu36", "徳島県よろず支援拠点", "36", "", "https://yorozu-tokushima.go.jp/"),
       ("yorozu38", "愛媛県よろず支援拠点", "38", "", "https://yorozu-ehime.go.jp/"),
       ("yorozu39", "高知県よろず支援拠点", "39", "", "https://yorozu-kochi.go.jp/events/"),
       ("yorozu40", "福岡県よろず支援拠点", "40", "", "https://yorozu-fukuoka.go.jp/webinar/"),
       ("yorozu43", "熊本県よろず支援拠点", "43", "", "https://yorozu-kumamoto.go.jp/%e3%83%96%e3%83%ad%e3%82%b0/?cat=5"),
       ("yorozu44", "大分県よろず支援拠点", "44", "", "https://www.yorozu-oita.go.jp/"),
       ("yorozu47", "沖縄県よろず支援拠点", "47", "", "https://yorozu-okinawa.go.jp/?post_type=seminar_info")]
BIZ = re.compile(r"セミナー|ウェビナー|講座|講演|講習|研修|交流会|相談会|商談会|説明会|勉強会|フォーラム|展示会|見本市|ワークショップ|塾|ゼミナール|研究会|シンポジウム|マッチング|ピッチ|EXPO|ビジネスフェア", re.I)
NOT = re.compile(r"^終了|随時更新|開催中$|^ビジネスマッチング$|会報誌|^セミナー・イベント情報$|^最新のセミナー・部会情報$|【終了】|コーディネーター募集|公募|更新しました|お申込みページ|一覧はこちら|掲載企業募集|マッチングサイト|詳しく見る|ご相談ください|何でもご相談|主催オンライン講座$|日\s*時|^セミナー・イベント$|^セミナー/イベント$|各種セミナー|チケット|販売|検定|満席|定員に達|受付(を)?終了|締め?切|終了しました|中止|延期|入社式|採用|募集要項|アーカイブ|動画配信中|報告書|結果|一覧$|お知らせ$")
DR = re.compile(r"(?:(20\d\d)\s*[年./-]\s*|令和\s*(\d{1,2})\s*年\s*)?(\d{1,2})\s*[月./]\s*(\d{1,2})(?!\d|\s*(?:日程|コース))\s*日?\s*(?:[（(]\s*([月火水木金土日])|)")
OLD = re.compile(r"平成|令和\s*元年|令和\s*[1-7]年(?!度)|20(?:0\d|1\d|2[0-5])年")

def day(x):
    """文の最初の日付。年が無いときは近い先（120日以内）だけ。曜日が書いてあれば合うかも見る。古い年（平成など）が書いてあれば入れない"""
    if OLD.search(x):
        return ""
    for y, r, m, d, w in DR.findall(x):
        y = int(y) if y else (2018 + int(r) if r else 0)
        for yy in ([y] if y else [TODAY.year, TODAY.year + 1]):
            try:
                v = datetime.date(yy, int(m), int(d))
            except ValueError:
                continue
            if w and "月火水木金土日"[v.weekday()] != w:
                continue
            if v >= TODAY and (v - TODAY).days <= (300 if y else 120):
                return v.isoformat()
        return ""
    return ""

MAXOPEN = 25   # 1つの一覧で開く催しのページの数の上限
MAXOPENS = {"kobe": 60}   # 催しが多く、日付がページにしか無い所

# 2026-12-27 GitHub のサーバーからは時間切れで読めない6か所（日本の普通の回線なら読める。robots.txt でも断っていない）。
# Mac で `python3 tools/business_events.py local` を動かすと tools/business_local.json に置かれ、本番はそれを使う（動かさなければ新しい催しは増えない）。
# ノーステック財団はサーバーに 403（お断り）を返すので、ここには入れない
LOCAL = ("kanazawa", "tsu", "himeji", "saga", "obihiro", "takamatsu")
# 古いお知らせ（2014〜2025年）を年を書かずに残している一覧。題名か URL に今年度の年がはっきりあり、日付も題名か催しのページにあるものだけ入れる（津。2026-12-27。一覧の隣の文字は別の催しの日付のことがあった）
YEARLESS = ("tsu",)
def has_year(t, href):
    y = TODAY.year
    fy = y if TODAY.month >= 4 else y - 1
    pat = "|".join([str(y), str(y + 1), str(fy)] + [rf"(?:令和|R)\s*\.?{x - 2018}(?!\d)" for x in (y, y + 1, fy)])
    return bool(re.search(pat, t + " " + href))
# 一覧の題名の隣にある日付を使ってよい所（2026-12-28 催しのページの日付と1件ずつ比べて確かめた）。ほかの所は、題名か催しのページの日付だけ。
# 神戸・福岡県よろず・甲府・福岡と北九州の商工会議所は日付が題名の前にあるのに後ろを読み、次の催しの日付になっていた
AFTER = ("sendai", "fujisawa", "hachinohe", "yonezawa")
BEFORE = ("yorozu40", "kofu", "fukuoka", "kitakyushu")
def near(x):
    """題名の隣の日付。中止と書いてあれば入れない"""
    return "" if re.search(r"日\s*(?:[（(].[)）])?\s*(?:[\d:：~〜～\- ]*(?:[（(]会場[^)）]*[)）])?)?\s*【?中止", x) else day(x)
LOCAL_JSON = os.path.join(ROOT, "tools", "business_local.json")
LOCAL_RUN = False

def load_local():
    return json.load(open(LOCAL_JSON, encoding="utf-8")) if os.path.exists(LOCAL_JSON) else {}

def kept(sid, name):
    if sid in LOCAL and sid in load_local():
        return load_local()[sid]
    old = json.load(open(OUT, encoding="utf-8")).get("events", []) if os.path.exists(OUT) else []
    return [e for e in old if e["id"].startswith("bz-cci-") and e["src"] == name]

def local():
    """LOCAL の分だけ読んで business_local.json に。読めなかった所は前のまま。business.json は触らない"""
    global LOCAL_RUN
    LOCAL_RUN = True
    rows = [r for r in CCI if r[0] in LOCAL]
    d = load_local()
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        for r, got in zip(rows, ex.map(cci1, rows)):
            if got is not None:
                d[r[0]] = sorted((e for e in got if e["end"] >= T and e["url"].startswith("https://")), key=lambda e: (e["start"], e["id"]))
    d = {k: [e for e in d[k] if e["end"] >= T] for k in sorted(d) if k in LOCAL}
    with open(LOCAL_JSON, "w", encoding="utf-8") as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=0) + "\n")
    print("business_local.json", {k: len(v) for k, v in d.items()})

# 2026-12-27 1か所ずつだと30分の制限をこえるので、6か所ずつ同時に読む（サイトは全部別。1つのサイトは今までどおり間をあけて順番に読む）
def cci(city):
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        return [e for part in ex.map(cci1, CCI) for e in part]

def cci1(row):
    out = []
    sid, name, pref, cty, u = row
    try:
        h = get(u)
    except Exception as ex:
        if LOCAL_RUN:
            print("  ", name, "読めない", repr(ex)[:60]); return None
        out = kept(sid, name)      # 読めなければ、Mac で読んだ分か前回の分を残す
        print("  ", name, "読めない", repr(ex)[:60], "→ 残した", len(out)); return out
    dom = re.sub(r"^www\.", "", u.split("/")[2]); n = opened = 0; seen = set(); bad = []
    known = {re.sub(r"\W", "", x["title"]).lower() for x in (json.load(open(OUT, encoding="utf-8"))["events"] if os.path.exists(OUT) else []) if x["src"] == name and x["start"] == T}
    links = {urllib.parse.urljoin(u, x.strip()) for x in re.findall(r'<a\s[^>]*href="([^"#]+)"', h)}
    for m in re.finditer(r'<a\s[^>]*href="([^"#]+)"[^>]*>(.*?)</a>', h, re.S):
        t, href = TX(m.group(2).split("</li>")[0] if sid == "kofu" else m.group(2)), urllib.parse.urljoin(u, m.group(1).strip())      # 甲府はリンクに説明文と講師も入っている。最初の欄だけが題名
        host = href.split("/")[2] if href.startswith("http") else ""
        if not (8 <= len(t) <= 150) or href in seen or not (host.endswith(dom) or host.endswith((".lg.jp", ".go.jp", "nahacci.com"))) or not BIZ.search(t) or NOT.search(t) or OLD.search(t) or re.fullmatch(r"(?:他団体)?(?:セミナー|イベント)\s*(?:[&＆・]|&amp;)?\s*(?:イベント|情報)?\s*", t):
            continue
        if sid == "okazaki":      # 頭に「載せた日」と種類がいくつも付く
            t = re.sub(r"^(?:20\d\d年\d{1,2}月\d{1,2}日\s*)+(?:(?:セミナー|お知らせ)\s+)*", "", t) or t
        tt = re.sub(r"^20\d\d\s*[年./]\s*\d{1,2}\s*[月./]\s*\d{1,2}\s*日?\s+(?=.*(?:開催日|\d{1,2}\s*[/月]\s*\d{1,2}))", "", t)   # 頭の「載せた日」は飛ばす（長崎県中央会など）
        if sid in YEARLESS and not has_year(t, href):
            continue
        a = day(re.split(r"申込|締切|しめきり|受付|募集(?:期間|期限)?[:：]|まで", tt)[0])   # 題名の日付（申込しめ切りの日は使わない）
        if a == T and re.sub(r"\W", "", t).lower() not in known:      # 今日の日付は「載せた日」のことが多い。前から載っている催しだけ信じる
            a = ""
        if not a and sid in BEFORE:   # 一覧で題名のすぐ前に書いてある日付（前のリンクから後ろだけ）。ページは開かない
            b = TX(re.sub(r"^[^<]*>", "", h[max(0, m.start() - 1500):m.start()].rsplit("</a>", 1)[-1]))
            k = list(re.finditer(r"(?:20\d\d\s*年\s*)?\d{1,2}\s*[月/]\s*\d{1,2}\s*日?\s*[（(][月火水木金土日]", b))
            a = near(b[k[-1].start():]) if k else ""
            if not a:
                continue
        top = re.sub(r"index\.html?$", "", href)      # 下に催しのページがぶら下がる「一覧のページ」は、別の催しの日付を拾うので開かない
        if not a and top.endswith("/") and any(x != top and not x.startswith(top + "index.") for x in links if x.startswith(top)):
            continue
        if not a and not href.lower().endswith(".pdf") and opened < MAXOPENS.get(sid, MAXOPEN):   # 無ければページを開き「日時・開催日」の欄の日付
            opened += 1
            try:
                x = TX(get(href))
                lb = re.search(r"(?:日\s*時|開催日時?|開催期間|日\s*程|期\s*日|と\s*き)\s*[:：]?\s*(.{0,60})", x)
                a = day(lb.group(1)) if lb else ""
            except Exception as ex:
                bad.append(repr(ex)[:50])
        if not a and sid in AFTER:   # 一覧で題名のすぐ後ろに書いてある日付（すぐ後ろの45字だけ）
            a = near(re.split(r"申込|締切|まで", TX(h[m.end():m.end() + 300])[:45])[0])
            a = "" if a == T else a
        if not a:
            continue
        t = re.sub(r"^(?:20\d\d\s*[年./]\s*\d{1,2}\s*[月./]\s*\d{1,2}\s*日?\s*)?(?:New!?\s*|NEW\s*|イベント・セミナー\s*|セミナー・講習会\s*|販路開拓\s*|募集中\s*|講演会・セミナー\s*|公開\s+|会員情報\s*|イベント\s+(?:20\d\d/\d+/\d+(?:\([^)]*\))?\s*)?)*", "", t).strip() or t   # 頭の「載せた日」「New!」などを外す
        t = re.sub(r"^(セミナー|イベント|お知らせ|その他お知らせ|その他|経営|創業|セミナー・イベント|会員限定)\s+|^開催日[:：]\S+\s*|\s*開催[:：].*$|\s+(?:個別相談会|セミナー)?\s*開催日(?:程)?[:：].*$|\s*掲載日[:：].*$|\s+20\d\d\.\d\d?\.\d\d?$", "", t)
        for _ in range(4):      # 盛岡・高松・青森など：頭の「経営支援」「2026.12.14」「【1月27日開催】」と、後ろの「開催日 …」
            t = re.sub(r"^(?:募集中|受付中|経営支援|取引支援|経営相談|他機関より|20\d\d\s*[./]\s*\d{1,2}\s*[./]\s*\d{1,2}|【\d{1,2}月\d{1,2}日開催】)\s*|\s+開催日\s+(?:令和|20\d\d).*$", "", t).strip()
        if re.search(r"より】$|募集終了|受付終了|出展者募集|サプライヤー|各種講習会|^セミナー情報|^開催予定セミナー$", t) or re.match(r"\s*(?:募集|受付)終了", tt):
            continue
        if t in seen or NOT.search(t) or len(t) < 8 or re.fullmatch(r"(?:他団体)?(?:セミナー|イベント)\s*(?:[&＆・]|&amp;)?\s*(?:イベント|情報)?\s*", t):   # 見出しだけの題名は入れない。同じ一覧に同じ講座が2回出るときは最初の1つ
            continue
        t = re.sub(r"^「(.+)」の受付を開始しました$", r"\1", t).strip()      # 姫路
        on = bool(re.search(r"オンライン|Zoom|ウェビナー|Web配信|WEB", t, re.I))
        seen.add(href); seen.add(t); n += 1
        out.append(ev("cci", t, a, a, href.replace("http://", "https://"), name, pref, cty, name if not on else "オンライン", online=on))
    print("  ", name, n, f"（催しのページ {opened} のうち読めない {len(bad)}：{bad[0]}）" if bad else "")
    return out

# 2026-12-21 ナギサ「全部お願い」（東京・名古屋・横浜など大都市の商工会議所が読めない分）：国の中小企業基盤整備機構 J-Net21 の
# 「セミナー・イベント」の新着 RSS（https://j-net21.smrj.go.jp/snavi/event/event.xml）。全国の国・県・支援機関の告知が毎日入る
# RSS は新しい十数件だけなので、前回までの分（終わっていないもの）に足していく。リンクは主催者の公式ページ（「詳細情報を見る」）
def jnet21(city):
    old = json.load(open(OUT, encoding="utf-8")).get("events", []) if os.path.exists(OUT) else []
    out = [e for e in old if e["id"].startswith("bz-jnet21-")]
    have = {e.get("_a") for e in out}
    x = get("https://j-net21.smrj.go.jp/snavi/event/event.xml")
    for it in re.findall(r"<item>(.*?)</item>", x, re.S):
        link = re.search(r"<link>(.*?)</link>", it).group(1).strip(); a = link.rstrip("/").split("/")[-1]
        if a in have:
            continue
        title = TX(re.search(r"<title>(.*?)</title>", it, re.S).group(1))
        title = re.sub(r"^(?:【[^】]{1,12}】)?\s*(?:セミナー・イベント|イベント出展者募集)\s*[:：]\s*", "", title)
        title = title.strip()
        if title.startswith("「") and title.endswith("」"):
            title = title[1:-1]
        if title.count("」") > title.count("「") and title.endswith("」"):
            title = title[:-1]
        prefs = [l for l in re.findall(r"<rdf:label>(.*?)</rdf:label>", it) if l in PREFS]
        h = get(link)
        per = re.search(r"開催期間</dt>.*?<p[^>]*>(.*?)</p>", h, re.S)
        s, e = dates(TX(per.group(1))) if per else ("", "")
        off = re.search(r"詳細情報を見る</span></h3>.*?<a href=\"(https://[^\"]+)\"", h, re.S)
        desc = TX(re.search(r"<description>(.*?)</description>", it, re.S).group(1).replace("<![CDATA[", "").replace("]]>", ""))
        ven = re.search(r"会場\s*[:：]\s*([^\s　]+)", desc)
        if not s or NOTBIZ.search(title):
            continue
        v = ven.group(1) if ven else ""
        pc, ar = place(v, city) if v else ("", "")
        if len(prefs) == 1 and not pc:      # 会場の場所が分かればそちら（鳥取県の募集でも会場が東京ビッグサイトなら東京）
            pc = f"{PREFS.index(prefs[0]) + 1:02d}"
        e2 = ev("jnet21", title, s, e or s, off.group(1) if off else link, "J-Net21（中小機構）", pref=pc or "00", area=ar,
                venue=v, online=bool(re.search(r"オンライン|Zoom|ウェビナー|Webセミナー|ライブ配信", desc + title, re.I)))
        e2["_a"] = a; out.append(e2)
    return out

NOTBIZ = re.compile(r"^(?:他団体)?(?:セミナー|イベント)[&＆・]?(?:イベント|情報)?$|募集を終了|中止|延期|公募|補助金|助成金|in\s*(?:ハノイ|ホーチミン|バンコク|上海|北京|台北|香港|シンガポール|ジャカルタ|マニラ|ソウル|ニューヨーク|ロンドン|パリ|ドバイ)")  # 海外の会場は入れない

def main():
    old = json.load(open(OUT, encoding="utf-8")).get("events", []) if os.path.exists(OUT) else []
    city, out = cities(), []
    for fn in (jetro, hub, bigsight, makuhari, osakacci, sapporocci, cci, jnet21):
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
        e["url"] = e["url"].replace("&amp;", "&")      # &amp; のままだと開けない（千葉・埼玉など）。id は変えない
        seen.add(k); res.append(e)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write('{"schema":1,"updated":"%s","cats":%s,"events":[\n' % (T, json.dumps(CATS, ensure_ascii=False)) + ",\n".join(json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in res) + "\n]}\n")
    print("business.json", len(res), collections.Counter(e["cat"] for e in res), "オンライン", sum("online" in e for e in res))

if __name__ == "__main__":
    local() if "local" in sys.argv[1:] else main()
