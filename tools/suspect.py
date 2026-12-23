# -*- coding: utf-8 -*-
# suspect.py — 閉店していそうな店を「あやしい」一覧にためて、ふるいにかける（2026-12-23 ナギサ「怪しい分類にどんどん入れて、またふるいにかけて後で総チェック」）
#   python3 tools/suspect.py osm    … 地図（OpenStreetMap）に店の番号をまとめて聞いて、最後に直された日・消されたか・今の印を tools/.pref_cache/osmv.jsonl にためる（約120回・10〜20分）
#   python3 tools/suspect.py        … 手がかりを合わせて tools/suspect.json を作り直す
# suspect.json：suspect＝id → {n:名前, p:県, c:ジャンル, pt:あやしさ, why:[わけ]}／ok＝id → 営業許可の一覧に同じ名前があった（営業中と見てよい。もう調べない）
# ここに入っただけでは外さない。点の高い順に、公式・検索で確かめて、閉店なら tools/spot_drop.json の drop に入れ、確かめた所は tools/checked.json の searched に「日付 分かったこと」を書く（書いた所は一覧から外れる）
# 点：地図から消された 3、閉店の印 3、営業許可の一覧に無い 1（営業中らしい店でも2割強は名前が違って見つからない。これだけで閉店と言わない）、10年以上だれも直していない 2、7年以上 1
import csv, datetime, io, json, os, re, sys, time, unicodedata, urllib.parse as up, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import link_check as K
HERE = K.HERE; OSMV = os.path.join(HERE, ".pref_cache", "osmv.jsonl"); OUT = os.path.join(HERE, "suspect.json")
# 閉店のありそうなジャンル（山・公園・史跡・神社などは調べない）
CATS = set("カフェ・喫茶店/スイーツ/バー/お土産・物産館/スーパー銭湯・日帰り温泉/アニメ・ホビーショップ/サウナ/カラオケ/酒蔵・ワイナリー・ブルワリー/ゲームセンター/クラブ/映画館/複合アミューズメント/百貨店/雑貨・インテリア（大型）/ボルダリング・クライミング/ドッグラン/体験工房/ボウリング/バッティングセンター/動物カフェ/ダーツ/ビリヤード/卓球/ビアガーデン/ショッピングモール/ショッピングセンター（中規模）/ミニゴルフ/果物狩り・観光農園/キャンプ・グランピング/足湯/家電量販店（大型）/市場・朝市/横丁・飲み屋街/乗馬/ダイビング/釣り・釣り堀/キッズパーク・屋内遊び場/ライブハウス/ライブバー・ジャズバー/シーシャ/コンセプトカフェ・メイドカフェ/バーベキュー場/スケートリンク/美術館・ギャラリー/博物館・記念館/テーマパーク・遊園地".split("/"))
FOOD = {"カフェ・喫茶店", "スイーツ", "バー"}
# 営業許可の一覧（全施設がのっている区市だけ。同意した店だけの港区、2021年からの分だけの江東区、期限切れの古い許可が多い中野区は使えない）。次はここに区市を足していく
SAKAI = "https://www.city.sakai.lg.jp/kenko/shokuhineisei/anzenjoho/kyokashisetsuichiran/"   # 毎月の許可と「廃業施設」の一覧もある
LICENSE = {("13", "新宿区"): "https://www.city.shinjuku.lg.jp/content/000399975.csv", ("13", "中央区"): "https://www.city.chuo.lg.jp/documents/984/syokuhineigyoukyoka.csv",
           ("27", "堺市"): SAKAI + "R8kyokaichiran.html"}
nm = lambda t: re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", t).lower())

def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "spotcheck/1.0"}), timeout=60).read()

def osm():
    ids = {"node": set(), "way": set()}
    for s in K.spots():
        if s["id"][1:].isdigit() and s["id"][0] in "nw" and s["cat"] in CATS:
            ids["node" if s["id"][0] == "n" else "way"].add(int(s["id"][1:]))
    os.makedirs(os.path.dirname(OSMV), exist_ok=True)
    with open(OSMV, "w", encoding="utf-8") as f:
        for t, v in ids.items():
            v = sorted(v)
            for k in range(0, len(v), 500):
                for a in range(4):
                    try:
                        r = json.loads(get(f"https://api.openstreetmap.org/api/0.6/{t}s.json?{t}s=" + ",".join(map(str, v[k:k + 500])))); break
                    except Exception as ex:
                        print(t, k, ex, flush=True); r = {"elements": []}; time.sleep(10)
                for e in r["elements"]:
                    f.write(json.dumps([t[0] + str(e["id"]), e.get("timestamp", "")[:10], e.get("visible", True), e.get("version"), e.get("tags", {})], ensure_ascii=False) + "\n")
                time.sleep(1.5)

def day(x):
    """2027/2/28・令和9年2月28日 → 2027-02-28"""
    m = re.match(r"(?:(令和|平成)\s*(\d+|元)年|(\d{4})[/年-])\s*(\d+)[/月-]\s*(\d+)", unicodedata.normalize("NFKC", x or "").strip())
    if not m:
        return ""
    y = int(m.group(3)) if m.group(3) else {"令和": 2018, "平成": 1988}[m.group(1)] + (1 if m.group(2) == "元" else int(m.group(2)))
    return f"{y}-{int(m.group(4)):02d}-{int(m.group(5)):02d}"

def rows(u):
    b = open(u, "rb").read() if os.path.exists(u) else get(u); t = b.decode("utf-16", "replace") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else None
    for e in ("utf-8-sig", "cp932"):
        try:
            t = t or b.decode(e)
        except UnicodeDecodeError:
            pass
    return list(csv.DictReader(io.StringIO(t or b.decode("cp932", "replace"))))

def licenses():
    out = {}; today = datetime.date.today().isoformat()
    for k, u in LICENSE.items():
        try:
            us = [up.urljoin(u, x) for x, n in re.findall(r'href="([^"]+\.csv)"[^>]*>([^<]*)', get(u).decode("utf-8", "ignore")) if "廃業" not in n] if u.endswith(".html") else [u]
            rs = [r for x in us for r in rows(x)]
        except Exception as ex:
            c = os.path.join(HERE, ".pref_cache", "lic_" + k[1] + ".csv")   # サイトが混んでいるときは、前に読んで置いておいた写しを使う
            if not os.path.exists(c):
                print("営業許可の一覧が読めない", k, ex); continue
            rs = rows(c)
        col = lambda r, *c: next((r[x] for x in c if r.get(x)), "")
        names = {nm(c) for r in rs for c in (col(r, "施設名称", "営業所名称", "営業所の名称"), col(r, "施設方書", "営業所方書")) if c and not r.get("廃業年月日") and not ("" < day(r.get("許可満了日")) < today)}
        if len(names) < 1000:
            print("営業許可の一覧が少なすぎる", k, len(names)); continue
        out[k] = (names, "\n".join(names)); print(k, len(rs), "行", len(names), "店")
    return out

def main():
    S = K.spots(); log = K.load(); lic = licenses(); today = datetime.date.today()
    T = {x[0]: x for x in map(json.loads, open(OSMV, encoding="utf-8"))}
    p = os.path.join(HERE, "close_watch.json"); gone = json.load(open(p, encoding="utf-8"))["gone"] if os.path.exists(p) else {}   # 毎週の close_watch.py が見つけた「サイトが消えた店」
    sus, ok = {}, {}
    for s in S:
        if s["cat"] not in CATS or s["id"] in log["searched"] or not s["id"][1:].isdigit():
            continue
        live = log["links"].get(s["id"], "").endswith(" 200")   # 公式ページが開いた所は、地図が古いだけでは入れない
        pt, why = 0, []; x = T.get(s["id"])
        if x and not x[2]:
            pt += 3; why.append("地図から消されている")
        elif x:
            g = x[4]
            # 「was:name（前の店の名前）」「○時閉店」「臨時閉店」は閉店の印ではない
            m = [f"{k}={v}"[:90] for k, v in g.items() if re.match(r"(disused|abandoned):(amenity|shop|tourism|leisure)$", k) or (k in ("closed", "disused", "abandoned") and v == "yes") or (k == "opening_hours" and re.match(r"(closed|off)$|閉店|閉業", v)) or (k in ("note", "description") and re.match(r"(閉店|閉業|廃業|閉館)", v))]
            if m:
                pt += 3; why.append("地図に閉店の印（" + "、".join(m) + "）")
            try:
                last = max(datetime.date.fromisoformat(x[1]), datetime.date.fromisoformat(g.get("check_date", x[1])))
            except ValueError:
                last = datetime.date.fromisoformat(x[1])
            y = (today - last).days / 365.25
            if y >= 7 and not live:
                pt += 2 if y >= 10 else 1; why.append(f"{x[1][:4]}年からだれも直していない")
        ar = "堺市" if s["area"].startswith("堺") else s["area"]; L = lic.get((s["pref"], ar))
        if L and s["cat"] in FOOD:
            n = nm(s["name"]); parts = [n] + [nm(p) for p in re.split(r"[\s　（）()/・]+", s["name"])] + [nm(s.get("en", ""))]
            if n in L[0] or any(len(p) >= 4 and p in L[1] for p in parts):
                ok[s["id"]] = f"{today} {s['area']}の営業許可の一覧に名前がある"
                if pt < 3:
                    continue
            elif not live and not any(len(p) >= 3 and p in L[1] for p in parts):
                pt += 1; why.append(s["area"] + "の営業許可の一覧に無い")
        if s["id"] in gone:
            pt += 1; why.append("店のサイトが消えている")
        if pt:
            sus[s["id"]] = {"n": s["name"], "p": s["pref"], "c": s["cat"], "pt": pt, "why": why}
    with open(OUT, "w", encoding="utf-8") as f:
        f.write('{\n"updated": "%s",\n"suspect": {\n' % today + ",\n".join(json.dumps(k) + ": " + json.dumps(v, ensure_ascii=False) for k, v in sorted(sus.items(), key=lambda x: (-x[1]["pt"], x[1]["p"], x[0]))) + '\n},\n"ok": {\n' + ",\n".join(json.dumps(k) + ": " + json.dumps(v, ensure_ascii=False) for k, v in sorted(ok.items())) + "\n}\n}\n")
    import collections
    print("あやしい", len(sus), "点ごと", sorted(collections.Counter(v["pt"] for v in sus.values()).items(), reverse=True), "／営業許可で確認", len(ok))
    print(collections.Counter(v["c"] for v in sus.values() if v["pt"] >= 2).most_common(12))

if __name__ == "__main__":
    osm() if sys.argv[1:] == ["osm"] else main()
