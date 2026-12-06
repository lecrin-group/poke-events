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
