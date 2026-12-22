# hatsumode.py — 初詣（tools/hatsumode_hand.json）を events.json に入れる（2026-12-23 ナギサ「初詣が34件しかないのやばくない？全国で」）
# - 小さい神社・お寺は入れない（ナギサ「初詣をやっているところだけ」）。公式ページで日付を確かめた所だけを手書きの一覧に足す
# - 県の観光サイトなどからもう入っている所（同じ県で、題名か会場に同じ名前がある初詣）は重ねない
# - end を過ぎたら入れない＝自動で消える
import json, os, re, hashlib
import pref_events as P

HERE = os.path.dirname(os.path.abspath(__file__))

def core(s):
    s = re.sub(r"[（(].*?[)）]", "", s)
    s = re.sub(r"初詣|令和\d+年|20\d\d年?|[\s　・【】「」『』]", "", s)
    return s.replace("神社", "").replace("神宮", "宮").replace("國", "国").replace("縣", "県").replace("髙", "高")

def main():
    L = json.load(open(os.path.join(HERE, "hatsumode_hand.json"), encoding="utf-8"))["events"]
    cur = json.load(open(P.EVENTS, encoding="utf-8")); old = cur["events"]
    en = {e["id"]: e["en"] for e in old if e["id"].startswith("hm-") and e.get("en")}
    rest = [e for e in old if not e["id"].startswith("hm-")]
    has = [(e["pref"], core(e["title"]) + "/" + core(e.get("venue") or "")) for e in rest if "初詣" in e["title"]]
    today, n, skip = P.TODAY.isoformat(), 0, []
    for e in L:
        if e["end"] < today:
            continue
        k = core(e["venue"])
        if len(k) >= 2 and any(p == e["pref"] and k in t for p, t in has):
            skip.append(e["venue"]); continue
        r = dict(e, id="hm-" + hashlib.md5((e["pref"] + e["venue"]).encode()).hexdigest()[:8], cat="フェス・祭り")
        if r["id"] in en:
            r["en"] = en[r["id"]]
        rest.append(r); n += 1
    cur["events"] = sorted(rest, key=lambda e: (e["start"], e["id"]))
    print("初詣", n, "件。もう入っている所：", skip)
    if not os.environ.get("DRY"):
        with open(P.EVENTS, "w", encoding="utf-8") as f:
            json.dump(cur, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
