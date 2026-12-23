# -*- coding: utf-8 -*-
# close_watch.py — 店の公式サイトをまとめて開いて、「閉店しました」と書いてある店を自動で外す（2026-12-24 ナギサ「一気にやる自動化作って」）
#   python3 tools/close_watch.py urls [web.parquet]  … リンクの無い店に、Overture Maps の店データ（CDLA-Permissive-2.0）から名前と場所が合うサイトURLを付ける → tools/extra_urls.json（確かめるためだけに使い、サイトには出さない）。duckdb が要る（DUCKDB=場所）
#   python3 tools/close_watch.py 6000                … まだの所 → 古い順に 6000 URL 開いて判定。閉店は spot_drop.json へ、迷うものは close_watch.json の maybe へ
#   python3 tools/close_watch.py 6000 try            … 判定だけして、何も書かない（.pref_cache/watch.jsonl に残す）
#   python3 tools/close_watch.py 99999 again         … 前に開いた結果で、判定だけやり直して書きこむ（try も付けられる）
# 自動で外すのは、その店だけのサイトに「閉店しました」とはっきり書いてあるときだけ。移転・改装・ほかの支店の閉店・サイトが消えただけの店は外さず maybe に入れる
# .github/workflows/close-watch.yml が毎週動かす
import collections, datetime, json, os, re, subprocess, sys, threading, unicodedata, urllib.parse as up
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import link_check as K, suspect as Q
H = K.HERE; EXTRA = os.path.join(H, "extra_urls.json"); OUT = os.path.join(H, "close_watch.json"); DROP = os.path.join(H, "spot_drop.json"); CACHE = os.path.join(H, ".pref_cache")
OVERTURE = os.environ.get("OVERTURE", "2026-12-16.0")
# 店のサイトではない所（まとめサイト・SNS・銀行や駐車場の店さがし）は使わない
PORTAL = re.compile(r"(^|\.)(tabelog\.com|gnavi\.co\.jp|hotpepper\.jp|retty\.me|ekiten\.jp|navitime\.co\.jp|instagram\.com|facebook\.com|twitter\.com|x\.com|line\.me|lin\.ee|youtube\.com|tiktok\.com|rakuten\.co\.jp|amazon\.co\.jp|takarakuji-official\.jp|sevenbank\.co\.jp|repark\.jp|beauty-park\.jp|japanpost\.jp|epark\.jp|sweetsguide\.jp|jalan\.net|tripadvisor\.\w+|google\.\w+|goo\.gl|bit\.ly|yahoo\.co\.jp|mapion\.co\.jp|itp\.ne\.jp|seesaa\.net)$")
SHUT = re.compile(r"(?:閉店|閉業|廃業|閉館|閉園)(?!時間|時刻|後|前|間際)(?:(?:いた|致)?しました|(?:する|した)(?:こと|運び)|(?:いた|致)?します|の?(?:お知らせ|ご案内|ご挨拶|お報せ)|させて(?:いただき|頂き)(?:ました|ます)|$)|(?:を|に)(?:もち|持ち)まして[^。]{0,25}(?:閉店|閉業|廃業|閉館|営業を?終了)|をもって[^。]{0,15}(?:閉店|閉業|廃業|閉館)")
# 毎日の閉店時刻・売り切れじまい・一時の休み・移転や改装の話
NOT = re.compile(r"移転|リニューアル|改装|改築|建て?替|仮店舗|一時|臨時|時短|短縮|早め|早目|早じまい|早仕舞|本日|次第|場合|(?:\d\s*時|\d\s*分|:\d\d)[^。]{0,6}閉店|再開|再オープン|閉店セール|休業|年末年始|台風|大雪|売り?切|完売|無くな|なくな|ラストオーダー|シーズン|今季|冬季|コロナ|閉店しません|分館|別館|店舗を閉店し|(?:さん|様)[」』]?(?:が|は)")
MALL = re.compile(r"ショッピング|百貨店|複合|横丁|市場|家電|道の駅")   # 中にテナントがある所は「当店」がテナントのことかもしれない
SELF = re.compile(r"当店|当館|当園|当施設|弊店|当カフェ|当ギャラリー|当美術館|当博物館")
nf = lambda t: unicodedata.normalize("NFKC", t or "").lower(); nm = lambda t: re.sub(r"[\W_]+", "", nf(t))
GEN = re.compile(r"cafe|café|coffee|カフェ|喫茶店?|珈琲店?|コーヒー|株式会社|有限会社|洋菓子店?|和菓子店?|菓子店|製菓|ケーキ|パティスリー|patisserie|sweets|スイーツ|shop|店$|本店|支店|the ")
core = lambda t: nm(GEN.sub(" ", nf(t)))
host = lambda u: up.urlsplit(u).netloc.lower().removeprefix("www.")

def dump(p, d):
    with open(p, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(json.dumps(k) + ": " + json.dumps(v, ensure_ascii=False) for k, v in sorted(d.items())) + "\n}\n")

def alike(s, names):
    """名前の近さ。1＝同じ、.95＝「カフェ」などを取ると同じ、.85＝片方がもう片方を含む"""
    q = 0
    for a in filter(None, (s["name"], s.get("en"))):
        for b in filter(None, names):
            x, y = nm(a), nm(b)
            if x and x == y:
                return 1
            x, y = core(a), core(b)
            if len(x) >= 2 and x == y:
                q = max(q, .95)
            elif min(len(x), len(y)) >= 4 and (x in y or y in x):
                q = max(q, .85)
    return q

def urls(web=None):
    W = {s["id"]: s for s in K.spots() if not s.get("url") and s["cat"] in Q.CATS}; os.makedirs(CACHE, exist_ok=True)
    a, near = os.path.join(CACHE, "w.json"), os.path.join(CACHE, "near.json")
    json.dump([{"i": s["id"], "x": s["lon"], "y": s["lat"]} for s in W.values()], open(a, "w"))
    src = f"(SELECT * FROM '{web}')" if web else f"""(SELECT names.primary AS n, map_values(names.common) AS alt, (bbox.xmin+bbox.xmax)/2 AS lon, (bbox.ymin+bbox.ymax)/2 AS lat, websites AS w
      FROM read_parquet('s3://overturemaps-us-west-2/release/{OVERTURE}/theme=places/type=place/*.parquet') WHERE bbox.xmin BETWEEN 122.9 AND 146 AND bbox.ymin BETWEEN 24 AND 45.6 AND len(websites)>0)"""
    sql = ("" if web else "INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2';") + f"""COPY (WITH a AS (SELECT i,x,y FROM read_json_auto('{a}')), g AS (SELECT i,x,y,floor(x*200)::INT+dx gx,floor(y*200)::INT+dy gy FROM a,(VALUES(-1),(0),(1)) p(dx),(VALUES(-1),(0),(1)) q(dy)),
      o AS (SELECT *, floor(lon*200)::INT ox, floor(lat*200)::INT oy FROM {src})
      SELECT i,n,alt,w,round(sqrt(((lon-x)*cos(radians(y))*111000)**2+((lat-y)*111000)**2)) d FROM g JOIN o ON ox=gx AND oy=gy WHERE d<150) TO '{near}' (FORMAT json);"""
    subprocess.run([os.environ.get("DUCKDB", "duckdb"), "-c", sql], check=True, stdout=subprocess.DEVNULL)
    best = {}
    for l in open(near, encoding="utf-8"):
        p = json.loads(l); u = next((x for x in p["w"] if x.startswith("http") and not PORTAL.search(host(x))), None)
        if not u:
            continue
        q = alike(W[p["i"]], [p["n"]] + (p["alt"] or []))
        if q and (q > .9 or p["d"] < 60) and (q, -p["d"]) > best.get(p["i"], ((0, 0),))[0]:
            best[p["i"]] = ((q, -p["d"]), u)
    dump(EXTRA, {i: v[1] for i, v in best.items()}); print("リンクの無い店", len(W), "→ サイトが分かった", len(best))

def when(t):
    """閉店の文の中の、いちばん後の日付（年が無ければ分からないので空）"""
    v = []
    for y, mo, da in re.findall(r"(20\d\d|令和\s*\d+)[年)）\s./-]*(\d{1,2})[月./-]\s*(\d{1,2}|末)", unicodedata.normalize("NFKC", t)):
        y = int(y) if y[0] == "2" else 2018 + int(re.search(r"\d+", y).group())
        try:
            v.append(datetime.date(y, int(mo), 28 if da == "末" else int(da)).isoformat())
        except ValueError:
            pass
    if m := re.search(r"(20\d\d|令和\s*\d+)年?[)）]?\s*(?:年?末|十二月三十一日)", unicodedata.normalize("NFKC", t)):
        v.append(f"{int(m.group(1)) if m.group(1)[0] == '2' else 2018 + int(re.search(chr(92) + 'd+', m.group(1)).group())}-12-31")
    return max(v, default="")

def judge(s, d, shared):
    """→ ('closed'|'maybe', わけ)・('soon', 閉まる日, わけ) か None。閉店の文のすぐ前に「当店」か自分の店の名前があるときだけ closed"""
    parts = [x for x in (nm(q) for q in re.split(r"[\s　;；/・（）()]+", s["name"])) if len(x) >= 3 and not re.fullmatch(r"(cafe|coffee|bar|shop|the|and|カフェ|コーヒー|ケーキ|スイーツ|珈琲店|喫茶店|菓子舗|美術館|博物館|資料館|記念館|ギャラリー|パティスリー)", x)] + [nm(s["name"])]
    branch = [p for p in parts if p.endswith(("店", "館", "園"))]   # 支店の多い会社のページでは、支店名まで合うこと
    best = None
    for c in d.get("c", []) + ([d["t"]] if re.search(r"閉店|閉業|廃業|閉館", d.get("t", "")) else []):
        for m in SHUT.finditer(c):
            pre = c[max(0, m.start() - 70):m.start()]; why = (pre[-60:] + c[m.start():m.end() + 20]).strip()
            if NOT.search(c[max(0, m.start() - 40):m.end() + 40]):
                continue
            near = nm(re.split(r"。|\d{4}[./-]\d{1,2}[./-]\d{1,2}(?!\d)", pre)[-1])
            hit = SELF.search(near) and not MALL.search(s.get("cat", "")) and not re.search(r"公園|古墳", s["name"])
            mall = MALL.search(s.get("cat", ""))
            for q in [nm(s["name"])] if mall else branch or ([nm(s["name"])] if shared else parts):
                k = near.rfind(q)   # 自分の店の名前のあとに「○○店」と続いたら、ほかの支店や中のテナントの話
                if k >= 0 and len(q) >= 3 and len(near) - k - len(q) <= 45 and not re.search(r"公園|古墳", s["name"]) and not re.search(r"open|オープン|tsutaya", near[k + len(q):]) and re.match(r"(?:さん|様)?(?:[はがをも]|の?閉|の?廃業|$|\d{4}年|\d+月)", near[k + len(q):]) and not re.search(r"店[はがも]|館内|階", near[k + len(q):]):
                    hit = True
            if hit:
                day = when(c[max(0, m.start() - 45):m.end() + 60])
                return ("soon", day, why) if day > datetime.date.today().isoformat() else ("closed", why)
            if not shared and not mall:   # その店だけのサイトなのに、どの店の閉店か分からない
                best = best or ("maybe", why)
    return best

def run(n, dry=False, again=False):
    ex = json.load(open(EXTRA, encoding="utf-8")) if os.path.exists(EXTRA) else {}
    log = K.load(); out = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {"maybe": {}, "gone": {}, "soon": {}}
    today = datetime.date.today().isoformat(); L = threading.Lock(); S = {}
    for s in K.spots():
        u = s.get("url") or ex.get(s["id"])
        if u and s["cat"] in Q.CATS and "→ 外した" not in log["searched"].get(s["id"], ""):
            S[s["id"]] = (s, u)
    share = collections.Counter(u.split("#")[0].rstrip("/") for _, u in S.values()); hosts = collections.Counter(host(u) for _, u in S.values())
    ids = collections.OrderedDict(); by = collections.OrderedDict()
    for i, (s, u) in sorted(S.items(), key=lambda x: log["links"].get(x[0], "")[:10]):
        if u not in ids and len(ids) >= n:
            continue
        if u not in ids:
            by.setdefault(up.urlsplit(u).netloc, []).append(u)
        ids.setdefault(u, []).append(i)
    print("開くURL", len(ids), "サイト", len(by), "／全部で", len(share), flush=True)
    res = []
    os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, "watch.jsonl")
    if again:   # 前に開いた結果で、判定だけやり直す
        old = [d for d in map(json.loads, open(p, encoding="utf-8")) if d["u"] in ids]
    f = open(os.devnull if again else p, "w", encoding="utf-8")
    def put(d):
        with L:
            res.append(d); f.write(json.dumps(d, ensure_ascii=False) + "\n")
            if len(res) % 1000 == 0:
                f.flush(); print(len(res), dict(collections.Counter(x["s"] for x in res)), flush=True)
    if again:
        res = old
    else:
        K.crawl(by, put, 400)
    f.close()
    if len(res) > 200 and sum(d["s"] == 0 for d in res) > len(res) * .5:
        sys.exit("半分以上つながらない。通信の調子が悪いので何も書かずに止めた")
    near_dir = lambda u: host(u) + up.urlsplit(u).path.rstrip("/").rpartition("/")[0] if up.urlsplit(u).path.count("/") > 1 else ""
    live = collections.Counter(near_dir(d["u"]) for d in res if d["s"] == 200); live[""] = 0; closed = {i: f"{v[3]} に閉店の予定とあった" for i, v in out["soon"].items() if v[3] < today and i in S}; cnt = collections.Counter(d["s"] for d in res)
    for d in res:
        for i in ids[d["u"]]:
            s, u = S[i]; log["links"][i] = f"{today} {d['s']}"
            if d["s"] == 200:
                out["gone"].pop(i, None); j = None
                if not (v := log["searched"].get(i)) or v[:10] < (datetime.date.today() - datetime.timedelta(180)).isoformat():   # 人が確かめたばかりの所は機械で上書きしない
                    j = judge(s, d, share[u.split("#")[0].rstrip("/")] > 1 or hosts[host(u)] > 1)
                if j and j[0] == "soon":   # これから閉まる店は、その日が過ぎてから外す
                    out["soon"][i] = [s["name"], s["pref"], u, j[1]]; out["maybe"].pop(i, None)
                elif j and j[0] == "closed":
                    closed[i] = j[1]; out["maybe"].pop(i, None)
                elif j:
                    out["maybe"][i] = [s["name"], s["pref"], u, j[1]]
                else:
                    out["maybe"].pop(i, None)
            elif d["s"] in (404, 410) and live[near_dir(u)] >= 3:
                out["maybe"][i] = [s["name"], s["pref"], u, "同じ並びのほかの店のページは開くのに、この店だけ無い"]
            elif d["s"] in (404, 410) or "Name or service" in d.get("e", "") or "nodename" in d.get("e", ""):
                out["gone"].setdefault(i, [s["name"], s["pref"], u, today])   # サイトが消えた。初めて気づいた日を残す
    print("結果", dict(cnt)); print("閉店", len(closed), "迷う", len(out["maybe"]), "サイトが消えた", len(out["gone"]), "これから閉まる", [v[0] + " " + v[3] for v in out["soon"].values()])
    if len(closed) > max(30, len(res) * .02):
        dry = True; print("閉店が多すぎる。見分け方がおかしいかもしれないので、記録には書かない（.pref_cache/closed.json を見る）")
    json.dump({i: [S[i][0]["name"], S[i][1], w] for i, w in closed.items()}, open(os.path.join(CACHE, "closed.json"), "w"), ensure_ascii=False, indent=0)
    if dry:
        json.dump(out, open(os.path.join(CACHE, "try.json"), "w"), ensure_ascii=False); return
    record(closed, log, out)

def record(closed, log, out):
    today = datetime.date.today().isoformat(); t = open(DROP, encoding="utf-8").read(); d = json.loads(t); new = {i: w for i, w in closed.items() if i not in d["drop"]}
    if new:
        k, v = list(d["drop"].items())[-1]; a = json.dumps(k, ensure_ascii=False) + ": " + json.dumps(v, ensure_ascii=False); assert t.count(a) == 1
        t = t.replace(a, a + "".join(",\n" + json.dumps(i) + ": " + json.dumps("公式サイトに閉店とある：" + w[:80], ensure_ascii=False) for i, w in new.items()))
        assert len(json.loads(t)["drop"]) == len(d["drop"]) + len(new); open(DROP, "w", encoding="utf-8").write(t)
    for i in closed:
        out["soon"].pop(i, None); log["searched"][i] = today + " 公式サイトに閉店とある（自動） → 外した"
    K.save(log)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(json.dumps(k) + ": {\n" + ",\n".join(json.dumps(i) + ": " + json.dumps(v, ensure_ascii=False) for i, v in sorted(out[k].items())) + "\n}" for k in ("soon", "maybe", "gone")) + "\n}\n")
    p = os.path.join(H, "suspect.json"); t = open(p, encoding="utf-8").read(); s = json.loads(t)
    if any(i in s["suspect"] for i in closed):   # 外した所を「あやしい」一覧からも消す
        q = lambda x: "{\n" + ",\n".join(json.dumps(k) + ": " + json.dumps(v, ensure_ascii=False) for k, v in x.items()) + "\n}"
        open(p, "w", encoding="utf-8").write('{\n"updated": "%s",\n"suspect": ' % s["updated"] + q({k: v for k, v in s["suspect"].items() if k not in closed}) + ',\n"ok": ' + q(s["ok"]) + "\n}\n")

if __name__ == "__main__":
    a = sys.argv[1:]
    urls(*a[1:2]) if a[:1] == ["urls"] else run(int(a[0]) if a else 6000, "try" in a, "again" in a)
