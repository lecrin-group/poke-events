# -*- coding: utf-8 -*-
# stations.py — 全国の駅の名前と位置を、地図データ（Geofabrik の日本全体の .osm.pbf）から spots/stations.json に作る
# 2026-12-21 ナギサ「上野駅のまわりなんてめちゃくちゃいっぱいあるじゃん。御徒町も含めて」→ サイトで「上野」「御徒町」と検索したら、その駅のまわりのスポットを近い順に出すため
# 使い方: python3 tools/stations.py japan-latest.osm.pbf（.github/workflows/stations.yml が月1回と手で動かす）
# 形: {"schema":1,"stations":[[名前, 県コード, 市区町村, 緯度, 経度], ...]}  同じ名前で1km以内の駅（JR と地下鉄の同じ駅など）は1つにまとめる
import json, math, os, re, sys, unicodedata
import osmium
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

def main(path):
    geo = json.load(open(os.path.join(HERE, "jp_geo.json"), encoding="utf-8"))
    cities = [(p, c.split(",")[0], float(c.split(",")[1]), float(c.split(",")[2])) for p, v in geo.items() for c in v.split(";") if c.count(",") == 2]
    got = []
    for o in osmium.FileProcessor(path, osmium.osm.NODE).with_filter(osmium.filter.KeyFilter("name")):
        t = dict(o.tags)
        if not (t.get("railway") in ("station", "halt") or (t.get("public_transport") == "station" and t.get("railway") != "tram_stop")) or not o.location.valid():
            continue
        n = unicodedata.normalize("NFKC", t.get("name", "")).strip()
        n = re.sub(r"駅$", "", n)
        if not n or (re.search(r"[A-Za-z]{4,}", n) and not re.search(r"[ぁ-んァ-ン一-龥]", n)):
            continue
        got.append((n, o.location.lat, o.location.lon))
    out = []
    for n, la, lo in sorted(got):
        if any(x[0] == n and math.hypot((x[3] - la) * 111000, (x[4] - lo) * 91000) < 1000 for x in out[-20:]):
            continue
        p, c, _, _ = min(cities, key=lambda k: (k[2] - la) ** 2 + ((k[3] - lo) * 0.82) ** 2)
        out.append([n, p, c, round(la, 5), round(lo, 5)])
    with open(os.path.join(ROOT, "spots", "stations.json"), "w", encoding="utf-8") as f:
        f.write('{"schema":1,"source":"OpenStreetMap（ODbL）","stations":[\n' + ",\n".join(json.dumps(x, ensure_ascii=False) for x in out) + "\n]}\n")
    print("駅", len(out))

if __name__ == "__main__":
    main(sys.argv[1])
