# -*- coding: utf-8 -*-
# pref_spots.py — 県の公式観光サイトのスポット（tools/pref_spots.json）を spots/<県>.json に足す（2026-12-21。人口のわりに少ない県：埼玉・千葉・神奈川・愛知・福岡）
# 毎日、official_spots.py のあとに動く。すでにある所（名前が同じで近い）は足さず、公式ページのリンクが無ければ付ける。
# pref_spots.json はときどき手で作り直す（相手に負担をかけないため毎日は読まない）。ジャンル分けは pref_spots_classify.py
import json, math, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spot_fix
from flea import PREFS
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
norm = lambda t: re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", t).lower()).replace("ヶ", "が").replace("ケ", "が")
core = lambda t: norm(re.sub(r"[（(].*?[)）]", "", t)) or norm(t)
dist = lambda a, b: math.hypot((a["lat"] - b["lat"]) * 111000, (a["lon"] - b["lon"]) * 91000)

def same(o, s):
    d = dist(o, s)
    if d > 1500:
        return False
    a, b = core(o["name"]), core(s["name"])
    if a == b:
        return True
    if min(len(a), len(b)) >= 3 and (a in b or b in a):
        return d < 500
    return d < 60 and o["cat"] == s["cat"]

try:
    _sd = json.load(open(os.path.join(HERE, "spot_drop.json"), encoding="utf-8"))
except Exception:
    _sd = {}
DROP, NOURL = _sd.get("drop") or {}, _sd.get("nourl") or {}
MOVEC = _sd.get("movecat") or {}   # 県のサイトの所もジャンルを直せるように（2026-12-28。あかいくつ → バスツアー・観光バス）
NO_PREF = re.compile("^(?:%s)" % "|".join(PREFS))   # 市区町村のはずの所に付いた県名

def main():
    ip = os.path.join(ROOT, "spots", "index.json"); idx = json.load(open(ip, encoding="utf-8"))
    G = {c: g for g, cs in idx["groups"].items() for c in cs}
    by = {}
    # pref_extra.json＝手で選んだ市町村の観光サイトの所（2026-12-24 箱根ナビ。宿・食堂を外してある）。番号が県のサイトと重なるので id を持つ
    for r in json.load(open(os.path.join(HERE, "pref_spots.json"), encoding="utf-8")) + json.load(open(os.path.join(HERE, "pref_extra.json"), encoding="utf-8")):
        by.setdefault(r["pref"], []).append(r)
    for pref, rows in sorted(by.items()):
        p = os.path.join(ROOT, "spots", pref + ".json"); d = json.load(open(p, encoding="utf-8"))
        lst = [s for s in d["spots"] if not s["id"].startswith("pk-") and not spot_fix.dead(s)]   # DROP＝tools/spot_drop.json（公式の店も県のサイトの所も、ここで外す）
        for s in lst:
            if s.get("url") and s["id"] in NOURL:
                s.pop("url")
            if s.get("area"):
                s["area"] = NO_PREF.sub("", s["area"])
        areas, grid = sorted({s["area"] for s in lst if s.get("area")}, key=len, reverse=True), {}
        put = lambda s: grid.setdefault((int(s["lat"] * 50), int(s["lon"] * 50)), []).append(s)
        near = lambda r: [s for i in (-1, 0, 1) for j in (-1, 0, 1) for s in grid.get((int(r["lat"] * 50) + i, int(r["lon"] * 50) + j), [])]
        for s in lst:
            put(s)
        add = link = 0
        for r in rows:
            if (pref + "|" + r["name"]) in DROP:
                continue
            mv = MOVEC.get(pref + "|" + r["cat"] + "|" + r["name"])
            if mv:
                r = dict(r, cat=mv[1])
            r = spot_fix.spa(dict(r))   # 2026-12-30 スパ・岩盤浴・サウナを分ける。地図側の同じ所と見くらべる前に（江の島アイランドスパが2つになるため）
            cand = near(r)
            hit = next((s for s in cand if same(r, s)), None)
            if hit:
                if not hit.get("url") and hit["id"] not in NOURL:
                    hit["url"] = r["url"]; link += 1
                continue
            if not cand:   # まわりに何も無い＝位置がおかしいかもしれない（県の外など）
                continue
            a = next((x for x in areas if x in r["addr"]), None) or min(cand, key=lambda s: dist(r, s)).get("area", "")
            s = {"id": r.get("id") or f"pk-{pref}-{re.findall(r'[0-9]+', r['url'])[-1]}", "name": r["name"], "grp": (G.get(r["cat"]) or mv[0]), "cat": r["cat"], "pref": pref, "area": a, "lat": r["lat"], "lon": r["lon"], "url": r["url"]}
            if r.get("also"):
                s["also"] = r["also"]
            spot_fix.tag(s)
            lst.append(s); put(s); add += 1
        lst.sort(key=lambda s: (s.get("area", ""), s["cat"], s["name"]))
        with open(p, "w", encoding="utf-8") as fo:   # build_spots.py と同じ書き方
            fo.write('{"schema":1,"updated":"%s","source":"%s","spots":[\n' % (d.get("updated", ""), d.get("source", "")))
            fo.write(",\n".join(json.dumps(s, ensure_ascii=False, separators=(",", ":")) for s in lst) + "\n]}\n")
        cats = {}
        for s in lst:
            cats[s["cat"]] = cats.get(s["cat"], 0) + 1
        idx["prefs"][pref] = {"n": len(lst), "url": sum(1 for s in lst if "url" in s), "cats": cats}
        print(pref, "公式", len(rows), "足した", add, "リンクだけ付けた", link, "→", len(lst))
    with open(ip, "w", encoding="utf-8") as fo:
        json.dump(idx, fo, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
