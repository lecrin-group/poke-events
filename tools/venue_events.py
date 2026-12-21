# -*- coding: utf-8 -*-
# venue_events.py — 大きな会場の公式スケジュールから、だれでも行ける（一般向けの）催しを events.json に入れる
# 2026-12-21 ナギサ「続けて足して」（東京・千葉など人口のわりにイベントが少ない県）。ビジネス向けは business_events.py の方
# 取り先（会場の公式だけ）
#   vn-bigsight- 東京ビッグサイト https://www.bigsight.jp/visitor/event/（入場区分が「一般」のもの）
#   vn-makuhari- 幕張メッセ https://www.m-messe.co.jp/event/（対象が「一般」のもの。試験・式典・入学試験は入れない）
# 決まり：取り先が取れなかったときは前回のまま。取れたときは、その取り先の前回分を入れ替える。ほかのやり方で入れた同じ催し（pref_events.same）は入れない
# sync.yml が pref_events.py のあとに毎日動かす
import json, os, re, sys, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import business_events as B, pref_events as P
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "events.json")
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

def main():
    cur = json.load(open(OUT, encoding="utf-8")); evs = cur["events"]
    for fn in (bigsight, makuhari):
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
