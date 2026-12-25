#!/usr/bin/env python3
"""イベントの英語名を入れる：tools/event_en.json（日本語名 → 英語名）を events.json に当てはめる。

- 英語名がまだ無いイベントだけに入れる（公式・ほかの道具が入れた英語名はそのまま）
- この表から入れた英語名なのに、日本語名が変わって合わなくなったもの（回数・年が変わったなど）は外す
- 入れたものには "enT": 1（こちらで訳した印）を付ける。サイトの特集・季節のページは、印のある英語名では振り分けない
  （付けないと「ニューイヤー」のコンサートやマラソンが約190件、年越し・初詣特集に混ざる）。印があるので、event_en.json を直すと次の日から新しい英語名に変わる
- 毎日の作業（.github/workflows/sync.yml）で、イベントを全部入れ終えたあとに動かす
- ビジネスは `python3 tools/event_en.py business`（表は tools/business_en.json）。business_events.py のあとに動かす
英語名は日本語以外の全言語のページに出る（その下に元の日本語名も出る）。直すときは event_en.json を直す。
"""
import json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# 文末のあとに付く「 3 11」のような数字は、元のサイトの表示の数で毎日変わるので見ない
key = lambda t: re.sub(r"\s+", "", re.sub(r"(?<=[す。])\s+\d+\s+\d+$", "", unicodedata.normalize("NFKC", t))).replace("〜", "~")


def apply(events, table):
    m = {key(k): v for k, v in table.items()}
    ours = set(m.values())
    add = drop = flag = 0
    for e in events:
        v = m.get(key(e["title"]))
        cur = e.get("en")
        if cur and (cur in ours or e.get("enT") == 1) and cur != v:      # 表から入れたものが、題名や表の直しで合わなくなった
            del e["en"]; cur = None; drop += 1
        if v and not cur:
            e["en"] = v; cur = v; add += 1
        if v and cur == v and cur in ours:
            flag += e.get("enT") != 1; e["enT"] = 1
        elif "enT" in e:
            del e["enT"]; flag += 1
    return add, drop, flag


def business():
    """ビジネス：tools/business_en.json を business.json に。書き方は business_events.py と同じ（1行1件）"""
    p = ROOT / "business.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    add, drop, flag = apply(d["events"], json.loads((ROOT / "tools/business_en.json").read_text(encoding="utf-8")))
    if add or drop or flag:
        J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
        p.write_text('{"schema":%s,"updated":"%s","cats":%s,"events":[\n' % (d["schema"], d["updated"], json.dumps(d["cats"], ensure_ascii=False)) + ",\n".join(map(J, d["events"])) + "\n]}\n", encoding="utf-8")
    n = sum(1 for e in d["events"] if e.get("en"))
    print(f"ビジネスの英語名：入れた {add}・外した {drop}／英語名あり {n}・まだ {len(d['events']) - n}")


def main():
    p = ROOT / "events.json"
    raw = p.read_text(encoding="utf-8")
    d = json.loads(raw)
    add, drop, flag = apply(d["events"], json.loads((ROOT / "tools/event_en.json").read_text(encoding="utf-8")))
    if add or drop or flag:
        p.write_text(json.dumps(d, ensure_ascii=False, **FMT(raw)) + ("\n" if raw.endswith("\n") else ""), encoding="utf-8")
    n = sum(1 for e in d["events"] if e.get("en"))
    print(f"英語名：入れた {add}・外した {drop}／英語名あり {n}・まだ {len(d['events']) - n}")


def FMT(raw):   # events.json の今の書き方（字下げ・区切り）に合わせる
    if raw.startswith("{\n"):
        return {"indent": len(re.match(r"\{\n( *)", raw).group(1))}
    return {"separators": (",", ":")} if not re.match(r'\{"[^"]+": ', raw) else {}


if __name__ == "__main__":
    business() if "business" in sys.argv[1:] else main()
