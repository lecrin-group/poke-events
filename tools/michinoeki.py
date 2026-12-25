# -*- coding: utf-8 -*-
# michinoeki.py — 全国の道の駅を、全国「道の駅」連絡会の公式サイト（michi-no-eki.jp）の県別一覧でそろえる
# 2026-12-21 ナギサ「全国の道の駅とかも多分まだ入ってないよね」。地図には「入口」「第二駐車場」などの目印や同じ駅の重なりが混ざっていた
#   python3 tools/michinoeki.py fetch  … 公式の一覧と各駅のページを読んで tools/michinoeki.json を作る（約1,230ページ・1秒に1ページ。ときどき手で）
#   python3 tools/michinoeki.py        … spots/<県>.json の道の駅を公式の一覧に合わせる（毎日 sync で動く）
#     ・公式の駅と名前が合い近いもの（2km 以内）は1つだけ残し、公式ページのリンクを付ける
#     ・公式に無いもの（入口・駐車場・バス停・閉じた駅など）は道の駅から外す
#     ・地図に無い公式の駅は足す
import json, math, os, re, sys, time, unicodedata, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spot_fix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "michinoeki.json")
PREFS = "北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県 鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県 福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県".split()
norm = lambda t: re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", t)).replace("道の駅", "").replace("ヶ", "が").replace("ケ", "が").lower()
dist = lambda a, b: math.hypot((a["lat"] - b["lat"]) * 111000, (a["lon"] - b["lon"]) * 91000)

def fetch():
    import pref_events as P
    base = "https://www.michi-no-eki.jp"
    _, h = P.get(base + "/search")
    codes = sorted(set(re.findall(r'/stations/search/(\d+)/all/all', h)))
    ids = []
    for c in codes:
        time.sleep(1)
        _, h = P.get(f"{base}/stations/search/{c}/all/all")
        ids += list(dict.fromkeys(re.findall(r'/stations/views/(\d+)', h)))
    print("一覧", len(codes), "県", len(ids), "駅", flush=True)
    old = {r["id"]: r for r in json.load(open(OUT, encoding="utf-8"))} if os.path.exists(OUT) else {}
    # 読んだページは tools/.pref_cache/michinoeki.json にためる（止まってもやり直すと続きから）
    cp = os.path.join(HERE, ".pref_cache", "michinoeki.json"); os.makedirs(os.path.dirname(cp), exist_ok=True)
    done = json.load(open(cp, encoding="utf-8")) if os.path.exists(cp) else {}
    out, bad = [], 0
    for i in ids:
        if i in done:
            out.append(done[i]); continue
        time.sleep(1)
        try:
            _, h = P.get(f"{base}/stations/views/{i}")
        except Exception as ex:
            bad += 1; print(i, ex, flush=True)
            if i in old:
                out.append(old[i])
            continue
        t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))
        n = re.search(r"道の駅名 (.+?) 所在地", t); ad = re.search(r"所在地 (?:\d{3}-\d{4} )?(.+?) TEL", t)
        g = re.search(r"(3\d\.\d{4,}|4[0-5]\.\d{4,}|2\d\.\d{4,})[,\s]+(1[234]\d\.\d{4,})", h)
        hp = re.search(r"ホームページ (https?://\S+)", t)
        if not (n and ad and g):
            bad += 1; continue
        a = ad.group(1).strip(); p = next((k for k, x in enumerate(PREFS) if a.startswith(x)), None)
        if p is None:
            bad += 1; continue
        out.append(dict(id=i, name=n.group(1).strip(), pref=f"{p + 1:02d}", addr=a, lat=float(g.group(1)), lon=float(g.group(2)),
                        url=f"{base}/stations/views/{i}", hp=hp.group(1) if hp else ""))
        done[i] = out[-1]
        if len(out) % 50 == 0:
            print(len(out), flush=True); json.dump(done, open(cp, "w", encoding="utf-8"), ensure_ascii=False)
    if len(out) < 1000:
        print("少なすぎるので書きかえない", len(out)); return
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("michinoeki.json", len(out), "読めなかった", bad)

def apply():
    NOURL = json.load(open(os.path.join(HERE, "spot_drop.json"), encoding="utf-8")).get("nourl") or {}   # 駅のホームページが切れている所は、連絡会の公式の駅ページを付ける
    ip = os.path.join(ROOT, "spots", "index.json"); idx = json.load(open(ip, encoding="utf-8"))
    G = next(g for g, cs in idx["groups"].items() if "道の駅" in cs)
    by = {}
    for r in json.load(open(OUT, encoding="utf-8")):
        by.setdefault(r["pref"], []).append(r)
    tot = {"残した": 0, "外した": 0, "足した": 0}
    for pref in sorted(by):
        p = os.path.join(ROOT, "spots", pref + ".json"); d = json.load(open(p, encoding="utf-8"))
        offi = by[pref]; used = set(); keep = []
        others = [s for s in d["spots"] if s["cat"] != "道の駅" and not s["id"].startswith("me-")]
        mine = [s for s in d["spots"] if s["cat"] == "道の駅" and not s["id"].startswith("me-")]
        for s in sorted(mine, key=lambda s: len(s["name"])):
            k = norm(s["name"])
            o = next((o for o in offi if o["id"] not in used and dist(o, s) < 2000 and k and (norm(o["name"]) in k or k in norm(o["name"]))), None)
            if not o or re.search(r"入口|入り口|駐車場|前$|バス停|トイレ|跡", s["name"]):
                tot["外した"] += 1; continue
            used.add(o["id"]); s["url"] = s.get("url") or (o["url"] if s["id"] in NOURL else o["hp"]) or o["url"]; keep.append(s); tot["残した"] += 1
        areas = sorted({s["area"] for s in d["spots"] if s.get("area")}, key=len, reverse=True)
        for o in offi:
            if o["id"] in used:
                continue
            a = next((x for x in areas if x in o["addr"]), "") or min(others, key=lambda s: dist(o, s)).get("area", "")
            keep.append({"id": f"me-{pref}-{o['id']}", "name": "道の駅 " + o["name"], "grp": G, "cat": "道の駅", "pref": pref, "area": a, "lat": o["lat"], "lon": o["lon"], "url": (o["url"] if f"me-{pref}-{o['id']}" in NOURL else o["hp"]) or o["url"]})
            spot_fix.tag(keep[-1])
            tot["足した"] += 1
        lst = sorted(others + keep, key=lambda s: (s.get("area", ""), s["cat"], s["name"]))
        with open(p, "w", encoding="utf-8") as fo:
            fo.write('{"schema":1,"updated":"%s","source":"%s","spots":[\n' % (d.get("updated", ""), d.get("source", "")))
            fo.write(",\n".join(json.dumps(s, ensure_ascii=False, separators=(",", ":")) for s in lst) + "\n]}\n")
        cats = {}
        for s in lst:
            cats[s["cat"]] = cats.get(s["cat"], 0) + 1
        idx["prefs"][pref] = {"n": len(lst), "url": sum(1 for s in lst if "url" in s), "cats": cats}
    json.dump(idx, open(ip, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("道の駅", tot)

if __name__ == "__main__":
    fetch() if sys.argv[1:] == ["fetch"] else apply()
