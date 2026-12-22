# -*- coding: utf-8 -*-
# school_fes.py — 全国の高校・大学の公式サイトを見に行き、「一般の人も入れる文化祭・学園祭」を自動で拾う
# （2026-12-23 ナギサ「全国の高校とか大学の文化祭も。一般入場OKなところだけね」）
# 週1回 .github/workflows/school-fes.yml が動かして tools/school_fes.json を作る。毎日の school_events.py がそれを events.json に入れる
# 決まり
# - 学校の一覧は tools/schools.json（ウィキデータ。名前・公式サイト・県コード・市区町村・緯度経度）。日付や公開かどうかは必ず学校の公式ページから読む
# - 入れるのは「年まで書いた開催日」と「一般公開」の言葉が同じページにあるものだけ。「保護者のみ」「招待制」「一般公開なし」は入れない
# - 記事の日付（きょうまでの日付）を開催日と間違えないよう、あしたより先の日付だけを使う
# - robots.txt で断られている所は読まない。文章や写真は写さず、名前・日付・リンクだけ
# 使い方: python3 tools/school_fes.py            全部（約5,300校）
#         SINCE=2026-09-01 OUT=/tmp/x.json python3 tools/school_fes.py 200   先頭200校だけ・過去の分も出す（読み取りの確認用）
import json, os, re, sys, time, datetime, urllib.request, urllib.parse, multiprocessing as mp, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pref_events as P, find_event_sites as F
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT") or os.path.join(HERE, "school_fes.json")
SINCE = datetime.date.fromisoformat(os.environ["SINCE"]) if os.environ.get("SINCE") else P.TODAY + datetime.timedelta(days=1)
FES = re.compile(r"文化祭|学園祭|大学祭|学校祭|学院祭|学祭|高校祭|[一-龠]{1,5}祭(?![日典壇事神り])|[ァ-ヶー]{2,7}祭")
LINK = FES
NOTFES = re.compile(r"体育祭|感謝祭|球技|開祭|閉祭|前夜祭|後夜祭|慰霊|例大祭|合唱祭|スポーツ|芸術祭|音楽祭|映画祭|葬祭|冠婚|国民|収穫祭|[春夏秋冬]祭$|火祭|えびす")
OPEN = re.compile(r"一般公開(?!\s*(?:は|を)?\s*(?:いたしま|しま|行いま|行わ|ありま|なし|不可|中止|せず))|一般の(?:方|皆|お客)[^。¶]{0,30}(?:入場|来場|来校|参加|公開|ご覧|歓迎|お越し)|どなたでも|一般(?:入場|来場|来校|見学)(?:可|OK|も可|でき|自由|歓迎|者)|地域の(?:方|皆)[^。¶]{0,30}(?:入場|来場|来校|参加|お越し)|入場自由|ご自由にお(?:越し|入り)")
CLOSED = re.compile(r"一般公開(?:は|を)?\s*(?:いたしません|しません|行いません|行わない|ありません|なし|せず|は?中止)|非公開|(?:保護者|関係者|在校生|本校生徒|招待者)[^。¶]{0,12}(?:のみ|限定|に限)|招待制|校内(?:発表|公開)のみ|一般の方[^。¶]{0,20}(?:できません|ご遠慮|お断り)")

def get(u, t=12):
    r = urllib.request.Request(u, headers={"User-Agent": P.UA, "Accept-Language": "ja"})
    with urllib.request.urlopen(r, timeout=t) as x:
        b = x.read(500000)
        m = re.search(rb"charset=[\"']?([\w-]+)", b[:3000])
        enc = (m.group(1).decode() if m else "utf-8").lower()
        try:
            return x.geturl(), b.decode(enc, "replace")
        except LookupError:
            return x.geturl(), b.decode("utf-8", "replace")

def body(h):
    return P.nf(P.text(re.sub(r"(?s)<(script|style|noscript|select)\b.*?</\1>", " ", h)))[:60000]

def find(t, name):
    """ページの文 → [(祭の名前, 始まり, 終わり)]。祭の言葉のすぐ近くの、年まで書いてある日付だけ"""
    out = []
    for m in FES.finditer(t):
        fn = re.sub(r"^(?:第|\d|回|年度|年|度|本学|本校|今年)+", "", m.group(0))
        if NOTFES.search(m.group(0)) or fn == "祭":
            continue
        seg = t[m.end():m.end() + 160]
        d = re.search(r"(?:令和\s*\d+|20\d\d)\s*[年./]\s*\d{1,2}\s*[月./]\s*\d{1,2}", seg)
        if d and d.start() < 40 and not re.search(r"\d\s*月\s*\d|式|考査|試験|入試|説明会|更新|カレンダー|販売|期限|募集|締切", seg[:d.start()]):
            ds = P.dates(seg[d.start():])
            y = None
        else:      # 「第50回 ○○祭（2026年度）9月12日(土)・13日(日)」のように、年が前にあるもの
            y = re.search(r"(20\d\d)年(?!度)", t[max(0, m.start() - 40):m.start()])
            d = re.search(r"\d{1,2}\s*月\s*\d{1,2}\s*日", seg[:60])
            ds = P.dates(seg[d.start():], int(y.group(1))) if d and y else []
        if ds and (ds[-1][1] - ds[0][0]).days <= 6 and ds[0][0] >= SINCE and ds[0][0] <= P.TODAY + datetime.timedelta(days=200):
            out.append((fn, ds[0][0], ds[-1][1], m.start()))
    return out

def one(s):
    name, top = s[0], s[1]
    t0 = time.time()
    try:
        if not F.allowed(top):
            return "robots", None
        base, h = get(top)
    except Exception:
        return "err", None
    pages, seen = [(base, h)], {base}
    ls = list(dict.fromkeys(u for u, t in F.links(base, h) if LINK.search(P.nf(t)) and len(t) < 60 and not re.search(r"\.(pdf|jpe?g|png)$", u, re.I)))
    for u in ls[:4]:
        if time.time() - t0 > 45:
            break
        if u in seen:
            continue
        seen.add(u)
        try:
            pages.append(get(u))
        except Exception:
            pass
    for u, h in reversed(pages):
        t = body(h)
        if not FES.search(t):
            continue
        for fes, a, z, i in find(t, name):
            near = t[max(0, i - 300):i + 1500]
            if CLOSED.search(near) or not OPEN.search(near):
                continue
            return "ok", {"name": name, "fes": fes, "start": a.isoformat(), "end": z.isoformat(), "url": u, "pref": s[2], "area": s[3], "open": OPEN.search(near).group(0)[:40]}
    return "none", None

def work(q, r):
    import threading
    def loop():
        while True:
            s = q.get()
            if s is None:
                q.put(None); return
            try:
                r.put((s[0],) + one(s))
            except Exception:
                r.put((s[0], "err", None))
    th = [threading.Thread(target=loop, daemon=True) for _ in range(25)]
    [x.start() for x in th]; [x.join() for x in th]

def main():
    S = json.load(open(os.path.join(HERE, "schools.json"), encoding="utf-8"))["schools"]
    if len(sys.argv) > 1:
        S = S[:int(sys.argv[1])]
    q, r = mp.Queue(), mp.Queue()
    [q.put(s) for s in S]; q.put(None)
    ps = [mp.Process(target=work, args=(q, r), daemon=True) for _ in range(int(os.environ.get("PROCS", 4)))]
    [p.start() for p in ps]
    st, got, last, n = {}, [], time.time(), 0
    while n < len(S) and time.time() - last < 180:      # 3分なにも返ってこなければ終わる（固まったサイトは飛ばす）
        try:
            _, k, o = r.get(timeout=5)
        except Exception:
            continue
        n += 1; last = time.time(); st[k] = st.get(k, 0) + 1
        if o:
            got.append(o)
    [p.terminate() for p in ps]
    print(f"{n}/{len(S)} 校", st, "見つかった", len(got))
    if n < len(S) * 0.6 or st.get("err", 0) > n * 0.6:
        print("読めた学校が少なすぎるので、前の結果のまま"); return
    got.sort(key=lambda x: (x["start"], x["name"]))
    json.dump({"updated": P.TODAY.isoformat(), "fes": got}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
