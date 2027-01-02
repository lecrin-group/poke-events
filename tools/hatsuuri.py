# hatsuuri.py — 大型店の初売り・福袋（tools/hatsuuri_hand.json）を events.json に入れる（2027-01-02 ナギサ「初売り・福袋」「大型店だけでいい」）
# - お店の公式ページで日付を確かめた所だけを手書きの一覧に足す。id は hu-。end を過ぎたら入れない＝自動で消える
# - 英語名は tools/event_en.json（event_en.py が当てはめる）
import json, os, hashlib
import pref_events as P

HERE = os.path.dirname(os.path.abspath(__file__))

def main():
    L = json.load(open(os.path.join(HERE, "hatsuuri_hand.json"), encoding="utf-8"))["events"]
    cur = json.load(open(P.EVENTS, encoding="utf-8"))
    rest = [e for e in cur["events"] if not e["id"].startswith("hu-")]
    add = [dict(e, id="hu-" + hashlib.md5((e["pref"] + e["venue"]).encode()).hexdigest()[:8], cat="商業施設") for e in L if e["end"] >= P.TODAY.isoformat()]
    cur["events"] = sorted(rest + add, key=lambda e: (e["start"], e["id"]))
    print("初売り・福袋", len(add), "件")
    if not os.environ.get("DRY"):
        with open(P.EVENTS, "w", encoding="utf-8") as f:
            json.dump(cur, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
