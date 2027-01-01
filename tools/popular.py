#!/usr/bin/env python3
# 2027-01-01 ナギサ「東京都の人気スポットがずっと変わらない。ラーメンクッキング東京なんて誰も知らない」
# トップの「人気のスポット」の並び順を、数字で決めて spots/popular.json に作る。
#   点数 ＝ Wikidata の sitelinks（Wikipedia などの記事が何言語にあるか）。有名な所ほど多い。
#   だれでも知っている定番は tools/popular_hand.json に有名な順で書いてあり、いつも数字より上。出したくない所は同じファイルの "no" に書く。
# 形：{"13": [[id, 点数], …多い順に最大24]}。サイトは上の所ほど出やすくして、毎日入れかえる。
# 点数は tools/popular_links.json にためる。聞けなかったときは前の数字のまま（空にはしない）。古い順に1回5,000件だけ聞き直す。
import json, os, sys, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
# 分類ごとの重み。博物館・寺社は百科事典の記事が多くつきやすいので下げ、遊びに行く所は上げる。会社ビルが混ざるショッピングモールは手書きの分だけ
CATS = {"テーマパーク・遊園地": 2, "動物園": 1.6, "水族館": 2, "展望台・タワー": 1.5, "展望スポット・夜景": 1.5, "城・城跡": 1, "神社": .8, "お寺": .7, "博物館・記念館": .5, "美術館・ギャラリー": .6,
        "観光名所": 1, "歴史的建造物": .6, "大きな公園": .7, "日本庭園": 1, "植物園・フラワーパーク": 1.2, "市場・朝市": 1, "温泉": 1.2, "滝": 1, "渓谷": 1, "海岸・ビーチ": 1, "ロープウェイ・ケーブルカー": 1.2,
        "サファリパーク": 2, "ウォーターパーク": 1.5, "商店街": 1, "横丁・飲み屋街": 1, "中華街": 1.5, "大仏・観音像": 1, "観光牧場": 1, "教会・聖堂": .6, "科学館": .6, "史跡・遺跡": .6, "灯台": .6}
HAND_ONLY = {"ショッピングモール", "アウトレット", "百貨店", "カート・サーキット", "スパ"}
MIN, TOP, ASK = 3, 24, 5000
def load(p, d):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
def ask(ids):
    q = "SELECT ?i ?n WHERE { VALUES ?i {%s} ?i wikibase:sitelinks ?n }" % " ".join("wd:" + x for x in ids)
    r = urllib.request.Request("https://query.wikidata.org/sparql", data=urllib.parse.urlencode({"query": q, "format": "json"}).encode(),
                               headers={"User-Agent": "poke-events-spots/1.0", "Accept": "application/json"})
    b = json.loads(urllib.request.urlopen(r, timeout=60).read())["results"]["bindings"]
    return {x["i"]["value"].rsplit("/", 1)[1]: int(x["n"]["value"]) for x in b}
def main():
    cp = os.path.join(HERE, "popular_links.json"); C = load(cp, {}); hand = load(os.path.join(HERE, "popular_hand.json"), {})
    P = {"%02d" % i: [s for s in json.load(open(os.path.join(ROOT, "spots", "%02d.json" % i), encoding="utf-8"))["spots"] if s["cat"] in CATS or s["cat"] in HAND_ONLY] for i in range(1, 48)}
    ids = sorted({s["wd"] for l in P.values() for s in l if s.get("wd")}, key=lambda x: (C.get(x, [0, ""])[1], x))
    day, ng = time.strftime("%Y-%m-%d"), 0
    todo = [x for x in ids if C.get(x, [0, ""])[1] < time.strftime("%Y-%m-%d", time.gmtime(time.time() - 25 * 86400))]
    if "--all" not in sys.argv: todo = todo[:ASK]
    for i in range(0, len(todo), 400):
        try:
            g = ask(todo[i:i + 400])
            for x in todo[i:i + 400]: C[x] = [g.get(x, 0), day]
        except Exception as ex:
            ng += 1; print("Wikidata に聞けなかった:", ex)
            if ng >= 3: break
            time.sleep(10)
        time.sleep(1)
    no, out, miss = set(hand.get("no", [])), {}, []
    for p, l in P.items():
        names = {}
        for s in l:
            if s.get("url") and (s["name"] not in names or s.get("wd")): names[s["name"]] = s
        y = hand.get("yes", {}).get(p, []); miss += [p + n for n in y if n not in names]
        best = {names[n]["id"]: 200 - 3 * i for i, n in enumerate(y) if n in names}; seen = {names[n].get("wd") for n in y if n in names}
        for s in l:
            n = C.get(s.get("wd"), [0])[0]
            if s["id"] in best or s["cat"] in HAND_ONLY or n < MIN or not s.get("url") or s["wd"] in seen or s["id"] in no or s["name"] in no: continue
            seen.add(s["wd"]); best[s["id"]] = round(n * CATS[s["cat"]], 1)
        out[p] = sorted(([k, v] for k, v in best.items()), key=lambda x: (-x[1], x[0]))[:max(TOP, len(y))]
    if miss: print("手書きの名前が spots/ に無い:", miss)
    json.dump({k: C[k] for k in sorted(C)}, open(cp, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(out, open(os.path.join(ROOT, "spots", "popular.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("人気のスポット", sum(map(len, out.values())), "件 / 8件に足りない県", [p for p in out if len(out[p]) < 8])
if __name__ == "__main__": main()
