# -*- coding: utf-8 -*-
# coverage.py — COVERAGE.md（どのジャンルを、どの県まで調べたか・何件あるか）を作る。数字はデータから自動、調べた記録は tools/coverage_notes.json から
# 2026-12-21 ナギサ「このジャンルはもう一通りどこまで調べたとか、記録しておかないと新しいセッションが毎回手探りになる」
# 毎日の sync.yml のいちばん最後に動く。調べたら coverage_notes.json を直す（COVERAGE.md は手で直さない）
import collections, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
J = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))
P = "北海道 青森 岩手 宮城 秋田 山形 福島 茨城 栃木 群馬 埼玉 千葉 東京 神奈川 新潟 富山 石川 福井 山梨 長野 岐阜 静岡 愛知 三重 滋賀 京都 大阪 兵庫 奈良 和歌山 鳥取 島根 岡山 広島 山口 徳島 香川 愛媛 高知 福岡 佐賀 長崎 熊本 大分 宮崎 鹿児島 沖縄".split()
POP = [504,116,114,225,90,101,174,281,189,189,733,625,1418,922,211,99,110,74,79,199,191,351,748,171,140,252,876,534,128,88,53,64,184,272,128,69,92,128,65,510,79,125,170,108,103,153,147]   # 万人（おおよそ）
K = [f"{i:02d}" for i in range(1, 48)]

def main():
    ix, ev, bz, nt = J("spots", "index.json"), J("events.json")["events"], J("business.json")["events"], J("tools", "coverage_notes.json")
    cats = {k: ix["prefs"].get(k, {}).get("cats", {}) for k in K}
    evp, bzp = collections.Counter(e["pref"] for e in ev), collections.Counter(e["pref"] for e in bz)
    tot = [ix["prefs"].get(k, {}).get("n", 0) for k in K]
    o = ["# どこまで調べたか（自動で作る表。手で直さない）", "",
         "- 数字は毎日の sync で作り直す。「調べた日・見た所・残り」は `tools/coverage_notes.json` を直す",
         "- 新しく始める人は、まずここで「0件の県」「残り」を見て、次にやる所を決める。やったら notes を直して push する",
         "- 量は件数ではなく、人口に比例した密度で見る（ナギサ決定 2026-12-20）。東京と同じ密度が目安", "",
         f"全国：常設スポット {sum(tot):,} ／ イベント {len(ev):,} ／ ビジネスイベント {len(bz):,}（データの日付 {ix.get('updated', '')[:10]}）", "",
         "## 県ごと", "", "| 県 | 常設 | 常設/1万人 | イベント | イベント/100万人 | ビジネス | イベントを調べた所・残り |", "|---|---|---|---|---|---|---|"]
    for i, k in enumerate(K):
        o.append(f"| {P[i]} | {tot[i]:,} | {tot[i] / POP[i]:.1f} | {evp[k]} | {evp[k] / POP[i] * 100:.0f} | {bzp[k]} | {nt['prefs'].get(P[i], '')} |")
    o += ["", "## ジャンルごと", "", "| 大分類 | ジャンル | 全国 | 0件の県 | 調べた日 | 見た所 | 残り |", "|---|---|---|---|---|---|---|"]
    order = [(g, c) for g, cs in ix["groups"].items() for c in cs]
    for g, c in order:
        n = [cats[k].get(c, 0) for k in K]; z = [P[i] for i in range(47) if not n[i]]
        x = nt["genres"].get(c, {})
        o.append(f"| {g} | {c} | {sum(n):,} | {len(z)}{'：' + '・'.join(z) if 0 < len(z) <= 24 else ''} | {x.get('date', nt['base']['date'])} | {x.get('src', nt['base']['src'])} | {x.get('left', '')} |")
    o += ["", "## ジャンル×県の件数", "", "| ジャンル | " + " | ".join(P) + " |", "|---|" + "---|" * 47]
    for g, c in order:
        o.append(f"| {c} | " + " | ".join(str(cats[k].get(c, 0)) for k in K) + " |")
    o += ["", "## 読まない所・使えない所（もう一度調べなくてよい）", ""] + ["- " + x for x in nt["no"]]
    open(os.path.join(ROOT, "COVERAGE.md"), "w", encoding="utf-8").write("\n".join(o) + "\n")
    print("COVERAGE.md", len(order), "ジャンル")

if __name__ == "__main__":
    main()
