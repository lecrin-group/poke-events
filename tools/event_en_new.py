#!/usr/bin/env python3
"""まだ英語名の無いイベント名を出す・訳を検査して表に足す（毎晩の自動作業「イベント名を英語にする」が使う）

  python3 tools/event_en_new.py todo <一覧.txt>          日本語のままの名前を「記号|日本語名|会場」で書き出す（最大200件）
  python3 tools/event_en_new.py add <一覧.txt> <訳.txt>   「記号|English name」を検査し、全部よければ tools/event_en.json・business_en.json に足す
events.json・business.json は直さない（反映は sync-events が event_en.py で行う。直接直すと、動いている sync とぶつかる）
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from event_en import ROOT, key

F = {"e": ("events.json", "tools/event_en.json"), "b": ("business.json", "tools/business_en.json")}
load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
JA = re.compile("[ぁ-んァ-ヶ一-龠]")


def todo(out):
    rows = []
    for c, (data, table) in F.items():
        done = {key(k) for k in load(table)}
        more = sum(load("tools/business_local.json").values(), []) if c == "b" and (ROOT / "tools/business_local.json").exists() else []
        for e in load(data)["events"] + more:
            t = " ".join(e["title"].split()).replace("|", "｜")
            if not e.get("en") and JA.search(t) and key(e["title"]) not in done:
                done.add(key(e["title"])); rows.append((c, t, " ".join((e.get("venue") or "").split()).replace("|", "｜")))
    Path(out).write_text("".join(f"{c}{i}|{t}|{v}\n" for i, (c, t, v) in enumerate(rows[:200])), encoding="utf-8")
    print(f"英語名の無い名前 {len(rows)}件（書き出した {min(len(rows), 200)}件）")


def add(src, ans):
    S = {a: t for a, t, _ in (l.split("|") for l in Path(src).read_text(encoding="utf-8").splitlines())}
    A, bad = {}, []
    for l in Path(ans).read_text(encoding="utf-8").splitlines():
        if not l.strip(): continue
        a, _, v = l.partition("|"); v = v.strip()
        if a not in S or a in A: bad.append(f"記号がちがう・重なる：{l[:60]}"); continue
        if not v or len(v) > 160 or JA.search(v) or not re.search("[A-Za-z]", v): bad.append(f"空・長すぎ・日本語が残っている：{l[:80]}")
        A[a] = v
    bad += [f"訳が無い：{a}|{S[a][:60]}" for a in S if a not in A]
    if bad:
        print("\n".join(bad)); sys.exit("直してから、もう一度")
    for c, (_, table) in F.items():
        m = load(table); n = {S[a]: v for a, v in A.items() if a[0] == c}
        if n:
            m.update(n); (ROOT / table).write_text(json.dumps(dict(sorted(m.items())), ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
        print(table, "足した", len(n))


if __name__ == "__main__":
    {"todo": todo, "add": add}[sys.argv[1]](*sys.argv[2:])
