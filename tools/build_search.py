# build_search.py — スポットの全国検索用の小さい索引 spots/search.json を作る（2026-12-07 ナギサ「大慶園もハリーポッターも出ない」）
# サイトは検索語があるとき、まずこの索引で「どの県に当たりがあるか」を調べ、その県のファイルだけ読む（全国 13MB を毎回読まないため）
# 中身：{"updated":…, "prefs":{"13":"名前|英語名|市区町村|別名\n…", …}}（県ファイル spots/<県>.json の並びと同じ順）
# sync.yml が毎日作り直す（spots.yml の作り直しのあとにも追いつく）
import json, os, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = {"prefs": {}}
for f in sorted(glob.glob(os.path.join(ROOT, "spots", "[0-9][0-9].json"))):
    d = json.load(open(f, encoding="utf-8"))
    out["updated"] = max(out.get("updated", ""), d.get("updated", ""))
    rows = ["|".join(x.replace("|", " ").replace("\n", " ") for x in (s["name"], s.get("en", ""), s.get("area", ""), s.get("aka", ""))) for s in d["spots"]]
    out["prefs"][os.path.basename(f)[:2]] = "\n".join(rows)
s = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
p = os.path.join(ROOT, "spots", "search.json")
old = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
if s != old:
    open(p, "w", encoding="utf-8").write(s)
print("search.json", len(s.encode()) // 1024, "KB", sum(v.count("\n") + 1 for v in out["prefs"].values()), "件")

# spots/rare.json：全国で RARE 件までの少ないジャンルのスポットを全部まとめたもの（2026-12-20）
# 「全国」で少ないジャンル（ライブハウス・工場見学など）を選んだとき、サイトはこれを読む（前は大きい3府県の分しか出なかった）
RARE = 300
import collections
cnt, allsp = collections.Counter(), []
for f in sorted(glob.glob(os.path.join(ROOT, "spots", "[0-9][0-9].json"))):
    for x in json.load(open(f, encoding="utf-8"))["spots"]:
        x.setdefault("pref", os.path.basename(f)[:2]); allsp.append(x)
        cnt.update({x["cat"], *x.get("also", [])})
cats = sorted(c for c, n in cnt.items() if n <= RARE)
cs = set(cats)
rs = json.dumps({"cats": cats, "spots": [x for x in allsp if cs & {x["cat"], *x.get("also", [])}]}, ensure_ascii=False, separators=(",", ":"))
rp = os.path.join(ROOT, "spots", "rare.json")
if rs != (open(rp, encoding="utf-8").read() if os.path.exists(rp) else ""):
    open(rp, "w", encoding="utf-8").write(rs)
print("rare.json", len(rs.encode()) // 1024, "KB", len(cats), "ジャンル")

# spots/cat/<ジャンル名>.json：RARE より多く CATMAX 件までのジャンルを、1ジャンル1ファイルで全国ぶん（2026-12-23）
# サイトで「全国」のままジャンルを選んだときに読む（前は東京・大阪・京都の分しか出ず、スキー場が0件になっていた）
CATMAX = 8000
cd = os.path.join(ROOT, "spots", "cat")
os.makedirs(cd, exist_ok=True)
mid = {c for c, n in cnt.items() if RARE < n <= CATMAX and "/" not in c}
for c in sorted(mid):
    cj = json.dumps({"cat": c, "spots": [x for x in allsp if c == x["cat"] or c in x.get("also", [])]}, ensure_ascii=False, separators=(",", ":"))
    cp = os.path.join(cd, c + ".json")
    if cj != (open(cp, encoding="utf-8").read() if os.path.exists(cp) else ""):
        open(cp, "w", encoding="utf-8").write(cj)
for f in glob.glob(os.path.join(cd, "*.json")):
    if os.path.basename(f)[:-5] not in mid: os.remove(f)
print("cat/", len(mid), "ジャンル")

# spots/fun.json：サイトの4つ目の入口「エンタメカフェ・学校」（#/fun）が読む、全国まとめ（2026-12-23 ナギサ「4つ目作ってカテゴリー」「両方まとめて一つ」）
# 学校のイベントは events.json の id が sc- で始まるもの（サイト側でまぜる）
FUN = ["エンタメレストラン", "テーマカフェ・キャラクターカフェ", "コンセプトカフェ・メイドカフェ", "イケメン・執事カフェ", "動物カフェ", "学食（一般OK）"]
fs = set(FUN)
fj = json.dumps({"cats": FUN, "spots": [x for x in allsp if fs & {x["cat"], *x.get("also", [])}]}, ensure_ascii=False, separators=(",", ":"))
fp = os.path.join(ROOT, "spots", "fun.json")
if fj != (open(fp, encoding="utf-8").read() if os.path.exists(fp) else ""):
    open(fp, "w", encoding="utf-8").write(fj)
print("fun.json", len(fj.encode()) // 1024, "KB", fj.count('"id"'), "件")
