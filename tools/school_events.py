# -*- coding: utf-8 -*-
# school_events.py — 大学の「だれでも入れる」催し（公開講座・一般公開日・演奏会・展示・学園祭など）と、高校・大学の文化祭を events.json に入れる
# （2026-12-23 ナギサ「全国の大学のイベントも載せるように」「文化祭以外にも、普段入れない大学に特別に誰でも入れる日とか」「高校は一般入場OKなところだけ」）
# 毎日 sync.yml が pref_events.py のあとに動かす。文化祭は school_fes.py（週1）が作った school_fes.json から
# 決まり
# - 取り先は大学の公式サイトのイベント一覧だけ（UNI の表）。robots.txt で断られている所は足さない（早稲田・山梨大は断っている）
# - ページに「一般・市民・どなたでも・入場無料」などの言葉があるものだけ。入試・オープンキャンパス・説明会・学位授与式・学内向け・専門の研究会は入れない
# - ID は「sc」で始まる。サイト（event-station-japan の index.html）はこの頭文字で「学校・大学」のしぼり込みを作る
# 使い方: python3 tools/school_events.py [名前 ...]   DRY=1 で書かずに中身を出す
import json, os, re, sys, time, datetime, hashlib, urllib.parse, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pref_events as P
import threading
from school_fes import get, body
# 1ページを1回だけ開く：P.detail が中で呼ぶ P.get に、開いたページをそのまま渡す
_L = threading.local()
P.get = lambda u, t=40: _L.page
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "school_events_cache.json")
FESJ = os.path.join(HERE, "school_fes.json")
# 短い名前: (大学の名前, 県コード, 市区町村, 一覧, 催しのページの形)
UNI = {
 "niigata-u": ("新潟大学", "15", "新潟市", "https://www.niigata-u.ac.jp/news/event/", r"niigata-u\.ac\.jp/news/event/\d+/\d+/$"),
 "okayama-u": ("岡山大学", "33", "岡山市", "https://www.okayama-u.ac.jp/tp/event/event.html", r"/tp/event/event_id\d+\.html$"),
 "tokushima-u": ("徳島大学", "36", "徳島市", "https://www.tokushima-u.ac.jp/event/", r"tokushima-u\.ac\.jp/docs/\d+\.html$"),
 "yamaguchi-u": ("山口大学", "35", "山口市", "https://www.yamaguchi-u.ac.jp/event/index.html", r"yamaguchi-u\.ac\.jp/event/\d+/index\.html$"),
 "jiu": ("城西国際大学", "12", "東金市", "https://www.jiu.ac.jp/events/", r"jiu\.ac\.jp/events/detail/id=\d+$"),
 "uec": ("電気通信大学", "13", "調布市", "https://www.uec.ac.jp/news/event/", r"uec\.ac\.jp/news/event/\d+/\d+_\d+\.html$"),
 "kanazawa-u": ("金沢大学", "17", "金沢市", "https://www.kanazawa-u.ac.jp/event", r"kanazawa-u\.ac\.jp/event/\d+/$"),
 "shizuoka-u": ("静岡大学", "22", "静岡市", "https://www.shizuoka.ac.jp/event/index.html", r"shizuoka\.ac\.jp/event/detail\.html\?CN=\d+$"),
 "mie-u": ("三重大学", "24", "津市", "https://www.mie-u.ac.jp/news/event/", r"mie-u\.ac\.jp/news/event/\d+/\d+/post-\d+\.html$"),
 "nagoya-cu": ("名古屋市立大学", "23", "名古屋市", "https://www.nagoya-cu.ac.jp/event-list/", r"nagoya-cu\.ac\.jp/event-list/\d+/index\.html$"),
 "aiit": ("東京都立産業技術大学院大学", "13", "品川区", "https://aiit.ac.jp/event/", r"aiit\.ac\.jp/event/AIIT_forum/\d+\.html$"),
 "kitakyu-u": ("北九州市立大学", "40", "北九州市", "https://www.kitakyu-u.ac.jp/news/event/", r"kitakyu-u\.ac\.jp/news/\d+/\d+/\d+\.html$"),
 "shoin": ("神戸松蔭大学", "28", "神戸市", "https://www.shoin.ac.jp/event/", r"shoin\.ac\.jp/event/\d+/\d+/\d+\.html$"),
 "teikyo-u": ("帝京大学", "13", "", "https://www.teikyo-u.ac.jp/topics", r"teikyo-u\.ac\.jp/topics/\d+/\d+$"),
 "ous": ("岡山理科大学", "33", "岡山市", "https://www.ous.ac.jp/event/", r"ous\.ac\.jp/event/detail\.php\?id=\d+$"),
 "kyushu-u": ("九州大学", "40", "福岡市", "https://www.kyushu-u.ac.jp/ja/events", r"kyushu-u\.ac\.jp/ja/events/view/\d+$"),
 "hiroshima-cu": ("広島市立大学", "34", "広島市", "https://www.hiroshima-cu.ac.jp/calendar", r"hiroshima-cu\.ac\.jp/news/c\d+/$"),
 "koyasan-u": ("高野山大学", "30", "高野町", "https://www.koyasan-u.ac.jp/notice/event/", r"koyasan-u\.ac\.jp/notice/event/detail/\d+/$"),
 "aichi-fam-u": ("愛知県立芸術大学", "23", "長久手市", "https://www.aichi-fam-u.ac.jp/event/index.html", r"aichi-fam-u\.ac\.jp/event/\d+\.html$"),
 "u-hyogo": ("兵庫県立大学", "28", "", "https://www.u-hyogo.ac.jp/event/", r"u-hyogo\.ac\.jp/event/\d+event\.html$"),
 "kochi-u": ("高知大学", "39", "高知市", "https://www.kochi-u.ac.jp/events/", r"kochi-u\.ac\.jp/events/\d+/\d+/$"),
 "gunma-u": ("群馬大学", "10", "前橋市", "https://www.gunma-u.ac.jp/event", r"gunma-u\.ac\.jp/information/\d+$"),
 "hirosaki-u": ("弘前大学", "02", "弘前市", "https://www.hirosaki-u.ac.jp/events/", r"hirosaki-u\.ac\.jp/events/\d+/$"),
 "u-shizuoka": ("静岡県立大学", "22", "静岡市", "https://www.u-shizuoka-ken.ac.jp/events/", r"u-shizuoka-ken\.ac\.jp/events/\d+/index\.html$"),
 "kuas": ("京都先端科学大学", "26", "京都市", "https://www.kuas.ac.jp/news/category/event/", r"kuas\.ac\.jp/news/\d+/$"),
 "ryukoku": ("龍谷大学", "26", "京都市", "https://www.ryukoku.ac.jp/nc/event/", r"ryukoku\.ac\.jp/nc/event/entry-\d+\.html$"),
 "musashino-music": ("武蔵野音楽大学", "13", "練馬区", "https://www.musashino-music.ac.jp/concert/", r"musashino-music\.ac\.jp/concert/[\w-]+/\d+-\d+-\d+/?$"),
 "ritsumei": ("立命館大学", "26", "京都市", "https://www.ritsumei.ac.jp/events/", r"ritsumei\.ac\.jp/events/detail/\?id=\d+$"),
 "kcua": ("京都市立芸術大学ギャラリー@KCUA", "26", "京都市", "https://gallery.kcua.ac.jp/", r"gallery\.kcua\.ac\.jp/archives/\d+/\d+/$"),
 "u-ryukyu": ("琉球大学", "47", "西原町", "https://www.u-ryukyu.ac.jp/event/", r"u-ryukyu\.ac\.jp/event/\d+/$"),
 "nagasaki-u": ("長崎大学", "42", "長崎市", "https://www.nagasaki-u.ac.jp/ja/event/", r"nagasaki-u\.ac\.jp/ja/event/event\d+\.html$"),
 "tsukuba-tech": ("筑波技術大学", "08", "つくば市", "https://www.tsukuba-tech.ac.jp/announcements/events/index.html", r"tsukuba-tech\.ac\.jp/announcements/\d+/\d+/\d+\.html$"),
}
# 題名がこれなら入れない
NG = re.compile(r"入試|入学式|入学者|学位記?授与|卒業式|修了式|オープンキャンパス|説明会|相談会|見学会.*受験|受験生|高校生(?:対象|向け|のため)|FD|ＦＤ|教職員|学内|在学生|留学(?:生|フェア|説明)|スタディツアー|ボランティア|就職|インターン|採用|公募|募集|MatchUp|マッチング|研究セミナー|マンスリー|成果報告|研究報告|学術講演|シンポジウム|コロキウム|研究会|学会|営業時間|事務|休業|授業について|法律相談|証明書|プレスリリース|支援協議|リカレント|ベンチャー|産学|起業|創業|オンライン開催|臨時的任用|Seminar|Symposium|Lecture on|報告会|終了しました|開催報告|開催しました|を開催しま?した|中止|延期|受賞|フォーラム|プログラム.*受講生|認証|研修|履修|ティーチング|セミナー(?!.*(?:市民|親子|一般))|Workshop on|JETRO|議員|会社|MBA|キャリア|を体験しよう|学部生|産学|大学院.*公開講義|コンテスト|作品大募集|PR動画")
# 本文にこの言葉が要る（だれでも行ける印）
OPEN = re.compile(r"一般(?:の方|の皆|公開|市民|向け|参加|観覧|来場|入場|[（(\s¶:：・、])|市民(?:公開|の方|の皆|対象|講座)|どなたでも|どなたも|誰でも|だれでも|入場無料|観覧無料|入場料|入館無料|入場自由|来場自由|地域の(?:方|皆|みな)|ご自由に(?:お|ご)|当日(?:受付|参加)|こども|子ども|小学生|親子|チケット|ご来場")
SHUT = re.compile(r"(?:対象|参加資格|参加対象)[者]?\s*[:：¶】]*\s*(?:本学|学内|在学|教職員|学生のみ|受験|高校生)|学内限定|学内者のみ|本学(?:学生|教職員|関係者)[^。¶]{0,12}(?:のみ|限定|に限)|一般公開(?:は|を)?\s*(?:いたしません|しません|行いません|なし)")
ONLINE = re.compile(r"(?:会場|場所|開催方法|開催形式)\s*[:：¶】]*\s*(?:オンライン|Zoom|ZOOM|zoom)(?!.{0,20}(?:対面|会場))")

def cat(t, v):
    if re.search(r"学園祭|大学祭|文化祭|[一-龠]{1,5}祭$", t):
        return "フェス・祭り"
    c = P.cat(t, v)
    if re.search(r"演奏|オーケストラ|吹奏楽|合唱|ブラス|バンド|音楽|オペラ|公演", t):
        return "ライブ"
    if re.search(r"(?:個展|展示|展覧|制作展|作品展|書道展|写真展|[^発]展)(?:\b|$|[「『（(!！|])|ミュージアム", t):
        return "展示会"
    return c

def title_of(t, u):
    t = P.tidy(t, "")
    t = re.sub(r"^(?:%s)\s*[|｜]\s*" % re.escape(u), "", t)
    t = re.split(r"\s*[|｜]\s*(?=[^|｜]*(?:大学|イベント|コンサート|お知らせ|Univ))|\s+-\s+(?=[^-]*(?:大学|ギャラリー))", t)[0]
    t = re.sub(r"\s*(?:点灯式)?を実施しました$|開催(?:のお知らせ)?$", "", t)
    t = re.sub(r"(?:を|が)?(?:開催(?:いたし|し|され)(?:ます|ています)|実施します)[!！。]*$|の開催について$|のお知らせ$|のご案内$|について$|(?:を)?開催します.*$", "", t)
    t = re.sub(r"(」(?:\(全\d+回\))?)を.{4,}と共同.*$", r"\1", t)
    return t.strip(" 　|｜-")[:80]

def uni(k, cache):
    name, pref, ar, lst, rx = UNI[k]
    base, h = get(lst)
    us = list(dict.fromkeys(u for u in (urllib.parse.urljoin(base, P.html.unescape(a).strip()).split("#")[0] for a in re.findall(r'href=["\']([^"\']+)', h)) if re.search(rx, u)))[:45]
    st, evs = {"link": len(us), "ng": 0, "nodate": 0, "old": 0, "notopen": 0, "err": 0}, []
    for u in us:
        c = cache.get(u)
        if not c or (P.TODAY - datetime.date.fromisoformat(c[0])).days >= (15 if c[1].get("skip") else 5):
            try:
                time.sleep(0.4)
                _L.page = get(u); d = P.detail(u); t = body(_L.page[1])
                c = [P.TODAY.isoformat(), {k2: d[k2] for k2 in ("title", "h1", "date", "ld", "venue", "addr")}]
                m = OPEN.search(re.sub(r"(?:地域|企業|社会人|受験生|卒業生)[・の]?一般の方|一般(?:選抜|入試|事業主|の方へ|・地域)|地域・一般", " ", t))
                c[1]["open"] = m.group(0) if m else ""
                c[1]["shut"] = bool(SHUT.search(t)) or bool(ONLINE.search(t))
            except Exception:
                st["err"] += 1
                if not c:
                    continue
            cache[u] = c
        d = c[1]
        ti = title_of(d["title"], name)
        if P.key(ti) in (P.key(name), P.key("国立大学法人" + name), "") or len(ti) < 5 or re.search(r"^(?:お知らせ|イベント|トピックス)", ti):      # どのページも題名が大学の名前だけ → 見出し
            ti = title_of(next((x for x in d["h1"] if len(x) > 8 and (P.key(name) not in P.key(x) or len(x) > len(name) + 8)), ""), name)
        y = re.search(r"(?<!\d)(20[23]\d)(?!\d)", P.nf(d["title"]))
        cut = re.split(r"会\s*場|場\s*所|対\s*象|〒|住所|申込|定員|主催|参加費", P.nf(d["date"]), maxsplit=1)      # 会場の番地「1-3-3」を日付と読まない（三重大で実際にあった）
        ds = P.dates(cut[0], int(y.group(1)) if y else None)
        if not d["venue"]:
            m = re.search(r"(?:会\s*場|場\s*所)\s*[:：】]?\s*([^¶※(（〒]{3,50})", P.nf(d["date"]))
            if m:
                d["venue"] = m.group(1).strip()
        if not ds:
            st["nodate"] += 1; d["skip"] = 1; continue
        if max(z for _, z in ds) < P.TODAY:
            st["old"] += 1; d["skip"] = 1; continue
        md = re.search(r"(\d{1,2})月(\d{1,2})日", ti)      # 題名の日付と、読み取った日付がちがうものは使わない
        if md and not any(a <= datetime.date(a.year if int(md[1]) >= a.month else z.year, int(md[1]), int(md[2])) <= z for a, z in ds if 1 <= int(md[1]) <= 12 and 1 <= int(md[2]) <= 28):
            st["ng"] += 1; continue
        if not ti or NG.search(ti) or re.search(r"University of \w+$", ti):
            st["ng"] += 1; continue
        if d["shut"] or not d["open"]:
            st["notopen"] += 1; continue
        v = re.split(r"\s¶\s|※|〒|住所\s*:", P.nf(d["venue"]))[0].strip()
        v = re.sub(r"^対面(?:受講)?\s*[:：(（]\s*", "", re.split(r"\s*(?:参加費|対象|定員|地図|\)\+オンライン|アクセス)", v)[0]).strip()[:50]
        if re.match(r"(?i)オンライン|zoom", v):
            st["notopen"] += 1; continue
        # 会場が大学の外（ホールなど）ならそのまま。学内なら大学名を頭に
        if not v:
            v = name
        elif name[:4] not in v and re.search(r"キャンパス|号館|講堂|教室|図書館|講義|棟|学部", v) and not re.search(r"会館|市民|市立|県立|ギャラリー|キャンパス外", v):
            v = name + " " + v
        p2 = next((i for i, pn in enumerate(P.PREFS, 1) if pn in P.nf(d["addr"] + d["venue"])), 0)
        pf = f"{p2:02d}" if p2 else pref
        P.city(pf, "")      # 市区町村の表を読ませる
        near = next((c2 for c2 in P.CITY.get(pf, []) if len(c2) >= 3 and (c2[:-1] + "キャンパス" in v or c2[:-1] + "連携" in ti or c2[:-1] in v and pf == pref and c2[:-1] not in name)), "")
        area = P.city(pf, d["venue"], ti) or near or (P.city(pf, d["addr"]) or (ar if pf == pref else "") if name[:4] in v or "キャンパス" in v else "")
        for a, z in ds[:4]:
            if z < P.TODAY or a > P.TODAY + datetime.timedelta(days=P.DAYS) or (z - a).days > 200:
                continue
            i = hashlib.md5((u + a.isoformat()).encode()).hexdigest()[:8]
            evs.append({"id": f"sc-{k}-{i}", "title": ti, "pref": pf, "area": area, "venue": v, "cat": cat(ti, v), "start": a.isoformat(), "end": z.isoformat(), "url": u.replace("http://", "https://"), "src": name})
    return evs, st

def fes():
    try:
        L = json.load(open(FESJ, encoding="utf-8"))["fes"]
    except Exception:
        return []
    out = []
    for f in L:
        if f["end"] < P.TODAY.isoformat() or not f["url"].startswith("http"):
            continue
        ti = f["fes"] if f["name"] in f["fes"] else f"{f['name']} {f['fes']}"
        out.append({"id": "sc-fes-" + hashlib.md5((f["name"] + f["start"]).encode()).hexdigest()[:8], "title": ti, "pref": f["pref"], "area": f["area"], "venue": f["name"], "cat": "フェス・祭り",
                    "start": f["start"], "end": f["end"], "url": f["url"].replace("http://", "https://"), "src": f["name"]})
    return out

def hand():
    """人が公式ページで日付と「だれでも入れる」を確かめた分（tools/school_hand.json）。美大の卒展など"""
    try:
        L = json.load(open(os.path.join(HERE, "school_hand.json"), encoding="utf-8"))["events"]
    except Exception:
        return []
    return [dict(e, id="sc-hand-" + hashlib.md5((e["title"] + e["start"]).encode()).hexdigest()[:8]) for e in L if e["end"] >= P.TODAY.isoformat()]

def main():
    want = [a for a in sys.argv[1:] if a in UNI] or list(UNI)
    try:
        cache = json.load(open(CACHE, encoding="utf-8"))
    except Exception:
        cache = {}
    cur = json.load(open(P.EVENTS, encoding="utf-8")); events = cur["events"]
    def run(k):
        try:
            return k, uni(k, cache)
        except Exception as ex:
            return k, ex
    with cf.ThreadPoolExecutor(16) as ex:
        res = {}
        for f in cf.as_completed([ex.submit(run, k) for k in want]):
            k, r = f.result(); res[k] = r
            print("  済", UNI[k][0], flush=True)
    new = {}
    for k in want:
        old = [e for e in events if e["id"].startswith(f"sc-{k}-")]
        r = res[k]
        if isinstance(r, Exception) or not r[1]["link"] or r[1]["err"] > r[1]["link"] * 0.5:
            print(f"{UNI[k][0]}：読めなかった（そのまま {len(old)} 件）", r if isinstance(r, Exception) else r[1]); continue
        en = {e["id"]: e["en"] for e in old if e.get("en")}
        for e in r[0]:
            if e["id"] in en:
                e["en"] = en[e["id"]]
        events = [e for e in events if not e["id"].startswith(f"sc-{k}-")]
        new[k] = r[0]
        print(f"{UNI[k][0]}：{len(r[0])} 件（前 {len(old)}）", r[1])
    if not sys.argv[1:]:
        F = fes(); events = [e for e in events if not e["id"].startswith(("sc-fes-", "sc-hand-"))]; new["hand"] = hand(); new["fes"] = F
        print("文化祭・学園祭：", len(F), "件")
    try:
        drop = set(json.load(open(os.path.join(HERE, "event_drop.json"), encoding="utf-8"))["drop"])
    except Exception:
        drop = set()
    n = 0
    for k, evs in new.items():
        for e in evs:
            if e["id"] in drop or any(P.same(e, x) for x in events):
                continue
            events.append(e); n += 1
            if os.environ.get("DRY"):
                print("  ", e["start"], e["end"], e["cat"], "|", e["title"], "|", e["venue"], "|", e["area"], "|", e["url"])
    print("学校・大学 合計", n)
    lim = (P.TODAY - datetime.timedelta(days=60)).isoformat()
    json.dump(dict(sorted((u, c) for u, c in cache.items() if c[0] >= lim)), open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    if os.environ.get("DRY"):
        return
    events.sort(key=lambda e: (e["start"], e["id"]))
    with open(P.EVENTS, "w", encoding="utf-8") as f:
        json.dump({"schema": 1, "updated": cur.get("updated", ""), "events": events}, f, ensure_ascii=False, indent=1); f.write("\n")

if __name__ == "__main__":
    main()
