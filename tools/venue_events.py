# -*- coding: utf-8 -*-
# venue_events.py — 大きな会場の公式スケジュールから、だれでも行ける（一般向けの）催しを events.json に入れる
# 2026-12-21 ナギサ「続けて足して」（東京・千葉など人口のわりにイベントが少ない県）。ビジネス向けは business_events.py の方
# 取り先（会場の公式だけ）
#   vn-bigsight- 東京ビッグサイト https://www.bigsight.jp/visitor/event/（入場区分が「一般」のもの）
#   vn-johall- 大阪城ホール https://www.osaka-johall.com/event/?ym=YYYYMM（半年先まで）
#   vn-portmesse- ポートメッセなごや https://portmesse.com/events
#   vn-gmoarena- GMOアリーナさいたま https://arena.gmo/schedule/（集会・式典は入れない）
#   vn-makuhari- 幕張メッセ https://www.m-messe.co.jp/event/（対象が「一般」のもの。試験・式典・入学試験は入れない）
# 決まり：取り先が取れなかったときは前回のまま。取れたときは、その取り先の前回分を入れ替える。ほかのやり方で入れた同じ催し（pref_events.same）は入れない
# sync.yml が pref_events.py のあとに毎日動かす
import json, os, re, sys, hashlib, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import business_events as B, pref_events as P
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "events.json")
TODAY_Y, TODAY_M = datetime.date.today().year, datetime.date.today().month
SKIP = re.compile(r"試験|入学|入社式|二十歳|成人式|視閲|卒業|総会|説明会|就活|就職|採用|関係者")

def cat(t, v):
    if re.search(r"EXPO|エキスポ|サロン|メッセ|ショー|バザール|フェア|見本市|骨董|即売会|COMIC|コミック|同人", t, re.I):
        return "展示会"
    return P.cat(t, v)

def ev(src, name, t, a, b, url, pref, area, venue):
    return dict(id=f"vn-{src}-" + hashlib.md5((t + a).encode()).hexdigest()[:8], title=t[:160], pref=pref, area=area, venue=venue, cat=cat(t, venue), start=a, end=b or a, url=url, src=name)

def bigsight():
    out = []
    for n in range(1, 13):
        arts = re.findall(r'<article class="lyt-event-01">(.*?)</article>', B.get(f"https://www.bigsight.jp/visitor/event/search.php?page={n}"), re.S)
        for x in arts:
            d = {B.TX(k): v for k, v in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", x, re.S)}
            t = B.TX(re.sub(r"<svg.*?</svg>", "", re.search(r"<h3[^>]*>(.*?)</h3>", x, re.S).group(1), flags=re.S)).replace(" 新規タブで開きます", "")
            u = re.search(r'href="(https?://[^"]+)"', d.get("URL", "") or x)
            a, b = B.dates(B.TX(d.get("開催期間")))
            if "一般" in B.TX(d.get("入場区分")) and a and t and not SKIP.search(t):
                out.append(ev("bigsight", "東京ビッグサイト", t, a, b, u.group(1).replace("http://", "https://") if u else "https://www.bigsight.jp/visitor/event/", "13", "江東区", "東京ビッグサイト " + B.TX(d.get("利用施設"))))
        if not arts:
            break
    return out

def makuhari():
    out = []
    for x in re.findall(r'<li class="eventInr clear">(.*?)</li>', B.get("https://www.m-messe.co.jp/event/"), re.S):
        t = B.TX(re.search(r'eventTit">(.*?)</div>', x, re.S).group(1)); a, b = B.dates(B.TX(re.search(r'class="date">(.*?)</div>', x, re.S).group(1)))
        tg = B.TX(re.search(r'class="target">(.*?)</div>', x, re.S).group(1))
        if "一般" in tg and a and not SKIP.search(t) and not re.search(r"ビジネス|商談|業界", tg):
            out.append(ev("makuhari", "幕張メッセ", t, a, b, "https://www.m-messe.co.jp" + re.search(r'href="(/event/detail/\d+)"', x).group(1), "12", "千葉市美浜区", "幕張メッセ"))
    return out

# 2026-12-21 ナギサ「全部お願い」：大阪城ホール・ポートメッセなごや・GMOアリーナさいたま（さいたまスーパーアリーナ）を足した
# マリンメッセ福岡は画面を JavaScript で作っていて読めない。インテックス大阪・Aichi Sky Expo・パシフィコ横浜は一覧の場所が見つからず未
NOTPUB = re.compile(r"インターン|キャリア|就職|採用|合同企業|入学|試験|式典|卒業|総会|株主")

def johall():
    out = []
    y, m = TODAY_Y, TODAY_M
    for k in range(6):
        h = B.get(f"https://www.osaka-johall.com/event/?ym={y}{m:02d}")
        h = h[h.find("evevnt-detail-list") - 200:] if "evevnt-detail-list" in h else ""
        for x in re.split(r'<li class="event-detail', h)[1:]:
            d = re.search(r'date-num">(\d+)<', x); t = re.search(r'class="event-ttl">(?:<a href="([^"]+)"[^>]*>)?(.*?)<', x, re.S)
            if not (d and t):
                continue
            a = f"{y}-{m:02d}-{int(d.group(1)):02d}"; title = B.TX(t.group(2))
            if title and not NOTPUB.search(title) and not SKIP.search(title):
                out.append(ev("johall", "大阪城ホール", title, a, a, t.group(1) or f"https://www.osaka-johall.com/event/?ym={y}{m:02d}", "27", "大阪市中央区", "大阪城ホール"))
        m += 1
        if m > 12:
            y, m = y + 1, 1
    # 同じ名前で続く日は1つにまとめる
    by = {}
    for e in sorted(out, key=lambda e: e["start"]):
        p = by.get(e["title"])
        if p and (datetime.date.fromisoformat(e["start"]) - datetime.date.fromisoformat(p["end"])).days <= 1:
            p["end"] = e["start"]
        else:
            by[e["title"] + ("#" + e["start"] if p else "")] = e
    return list(by.values())

def portmesse():
    out = []
    t = B.TX(B.get("https://portmesse.com/events")); t = t[t.find("ホーム > イベント"):]
    for a, b, v, title, rest in re.findall(r"(20\d\d年\d{1,2}月\d{1,2}日)(?:\s*[–-]\s*(20\d\d年\d{1,2}月\d{1,2}日))?\s*会場:\s*(\S+)\s+(.+?)\s+お問合せ:(.*?)(?=20\d\d年\d{1,2}月\d{1,2}日\s*(?:[–-]|会場)|$)", t):
        s, _ = B.dates(a); e, _ = B.dates(b) if b else (s, "")
        u = re.search(r"https?://\S+", rest)
        if s and not title.startswith("お問合せ") and not NOTPUB.search(title) and not SKIP.search(title) and not re.search(r"商談|業界|ビジネス|BtoB", title):
            out.append(ev("portmesse", "ポートメッセなごや", title, s, e, u.group(0) if u else "https://portmesse.com/events", "23", "名古屋市港区", "ポートメッセなごや " + v))
    return out

def gmoarena():
    out = []
    y, m = TODAY_Y, TODAY_M
    for k in range(6):
        h = B.get("https://arena.gmo/schedule/" if k == 0 else f"https://arena.gmo/schedule/{y}/{m:02d}/")
        for x in re.split(r"<li id=event\d+", h)[1:]:
            x = x.split("</li>")[0] if "</li>" in x else x
            cl = re.match(r'\s*class="([^"]*)"', x); cl = cl.group(1) if cl else ""
            d = re.search(r"開催日：</dt>\s*<dd>(.*?)</dd>", x, re.S); t = re.search(r'<h3>(?:<a href="([^"]+)"[^>]*>)?(.*?)<', x, re.S)
            if not (d and t) or "meeting" in cl:
                continue
            a, b = B.dates(B.TX(d.group(1))); title = B.TX(t.group(2))
            if a and title and not NOTPUB.search(title) and not SKIP.search(title):
                out.append(ev("gmoarena", "GMOアリーナさいたま", title, a, b, t.group(1) or "https://arena.gmo/schedule/", "11", "さいたま市中央区", "GMOアリーナさいたま（さいたまスーパーアリーナ）" + (" けやきひろば" if "keyaki" in cl else "")))
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return list({e["id"]: e for e in out}.values())

def main():
    cur = json.load(open(OUT, encoding="utf-8")); evs = cur["events"]
    for fn in (bigsight, makuhari, johall, portmesse, gmoarena):
        pre = f"vn-{fn.__name__}-"
        try:
            got = [e for e in fn() if e["end"] >= B.T]
        except Exception as ex:
            print(fn.__name__, "取れなかった（前回のまま）", repr(ex)[:80]); continue
        rest = [e for e in evs if not e["id"].startswith(pre)]
        en = {e["id"]: e["en"] for e in evs if e["id"].startswith(pre) and e.get("en")}
        keep = []
        for e in got:
            if any(P.same(e, x) for x in rest) or any(x["id"] == e["id"] for x in keep):
                continue
            if e["id"] in en:
                e["en"] = en[e["id"]]
            keep.append(e)
        print(fn.__name__, "取れた", len(got), "入れた", len(keep))
        evs = rest + keep
    cur["events"] = sorted(evs, key=lambda e: (e["start"], e["id"]))
    if os.environ.get("DRY"):
        return
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(cur, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
