# flea.py — フリーマーケットを主催者の公式スケジュールから自動で取り込む（2026-12-07 ナギサ「フリマが0件。大井競馬場のが入ってない」）
# 今は 東京リサイクル運動市民の会（https://trx.jp/schejule）だけ：大井競馬場 TokyoCityFleaMarket（ほぼ毎週土日）・イケ・サンパーク・中野セントラルパークなど
# sync.yml が sync.py のあとに毎日動かして、events.json に直接入れる（AI・トークン不要）
# - id は trx-<会場>-<開始日>。土日つづけて同じ会場なら1件にまとめる
# - 【canceled】は入れない。前に入れた trx- のイベントが公式から消えたら（中止など）外す
# - 取れなかったときは何もしない（今のデータはそのまま）
import json, re, sys, datetime, hashlib, urllib.request

SRC = "https://trx.jp/schejule"
JST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = datetime.datetime.now(JST).date()
DAYS = 60   # 60日先まで
PREF = {"品川区": "13", "豊島区": "13", "中野区": "13", "武蔵野市": "13", "武蔵村山市": "13"}   # 開催地 → 県（無い市区町村は東京として扱い、ログに出す）
EN = {"大井競馬場": "Tokyo City Flea Market (Oi Racecourse)"}

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 poke-events-flea"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def text(h):
    h = re.sub(r"(?s)<(script|style).*?</\1>", "", h)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))

def rows():
    t = text(get(SRC))
    t = t.split("イベント一覧", 1)[-1]
    out = []
    for m in re.finditer(r"(\d{2})/(\d{2})（.）\s+(\S+?[区市町村])\s+(.+?)(?=\s+\d{2}/\d{2}（|\s+フリーマーケット開催情報|$)", t):
        mo, da, area, name = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4).strip()
        y = TODAY.year + (1 if mo < TODAY.month - 1 else 0)
        try:
            d = datetime.date(y, mo, da)
        except ValueError:
            continue
        out.append((d, area, name))
    return out

def title_of(name):
    n = re.sub(r"^【[^】]*】\s*", "", name)
    n = n.replace("TokyoCityFleaMarket", " 東京シティフリーマーケット")
    if "フリーマーケット" not in n and "フリマ" not in n:
        n = re.sub(r"(〈[^〉]*〉)?$", lambda m: " フリーマーケット" + (m.group(1) or ""), n, count=1)
    return re.sub(r"\s+", " ", n).strip()

def main():
    try:
        rs = rows()
    except Exception as ex:
        print("trx.jp が取れなかった（何もしない）:", ex); return
    if not rs:
        print("trx.jp の表が読めなかった（何もしない）"); return
    end = TODAY + datetime.timedelta(days=DAYS)
    live = [(d, a, n) for d, a, n in rs if TODAY <= d <= end and not re.search(r"cancel|中止", n, re.I)]
    # 同じ会場で日付がつづいていたら1件にまとめる
    live.sort(key=lambda r: (title_of(r[2]), r[0]))
    evs = []
    for d, a, n in live:
        t = title_of(n)
        if evs and evs[-1]["title"] == t and datetime.date.fromisoformat(evs[-1]["end"]) + datetime.timedelta(days=1) == d:
            evs[-1]["end"] = d.isoformat(); continue
        venue = re.sub(r"\s*(TokyoCityFleaMarket|〈[^〉]*〉)", "", re.sub(r"^【[^】]*】\s*", "", n)).strip()
        if a not in PREF:
            print("県が分からない開催地（東京として入れた）:", a, n)
        key = hashlib.md5(venue.encode()).hexdigest()[:6]
        e = {"id": f"trx-{key}-{d.strftime('%Y%m%d')}", "title": t, "pref": PREF.get(a, "13"), "area": a, "venue": venue,
             "cat": "フェス・祭り", "start": d.isoformat(), "end": d.isoformat(), "url": SRC, "src": SRC}
        for k, v in EN.items():
            if k in venue:
                e["en"] = v
        evs.append(e)
    cur = json.load(open("events.json", encoding="utf-8"))
    keep = [e for e in cur["events"] if not e["id"].startswith("trx-")]
    old = {e["id"] for e in cur["events"] if e["id"].startswith("trx-")}
    new = {e["id"] for e in evs}
    allev = sorted(keep + evs, key=lambda e: (e["start"], e["id"]))
    if old == new and all(e in cur["events"] for e in evs):
        print(f"フリマ {len(evs)} 件（変わりなし）"); return
    with open("events.json", "w", encoding="utf-8") as f:   # sync.py と同じ書き方
        json.dump({"schema": 1, "updated": cur.get("updated", ""), "events": allev}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"フリマ {len(evs)} 件（新しく {len(new - old)}・外した {len(old - new)}）")
    for e in evs:
        print(" ", e["start"], e["end"], e["title"])

if __name__ == "__main__":
    main()
