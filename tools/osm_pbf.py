# osm_pbf.py — Geofabrik の地図データ（.osm.pbf）から、spot_genres.py の QUERIES と同じものを抜き出す
# 2026-12-03 Overpass（共有サーバー）が混んでいて全国分が取れなくなったので、日本全体のファイルを自分で読む方式に変えた
# 使い方: build_spots.py --pbf japan-latest.osm.pbf（ファイルは https://download.geofabrik.de/asia/japan-latest.osm.pbf）
# 返すものは Overpass の「out tags bb」と同じ形（node は lat/lon、way・relation は bounds）なので、build_spots.py の残りはそのまま
#
# しくみ（pyosmium だけ。ファイルを3回読む）
#   1回目：名前のあるものだけ見て、QUERIES の条件に当たるものを拾う（node はここで座標が決まる）
#   2回目：拾った relation の中の way の、点の番号を集める
#   3回目：必要な点だけ読んで座標を出し、way・relation の外枠（bounds）を作る
# QUERIES の書き方（Overpass）をそのまま読んで条件にするので、ジャンルを足すときは今までどおり spot_genres.py だけ直せばよい
import re, sys, time
import osmium
import osmium.filter

STMT = re.compile(r"nwr((?:\[(?:[^\]\"]|\"(?:[^\"\\]|\\.)*\")*\])+)\(area\.jp\);")
COND = re.compile(r"\[((?:[^\]\"]|\"(?:[^\"\\]|\\.)*\")*)\]")

def _unq(s):
    s = s.strip()
    return s[1:-1].replace('\\"', '"') if s.startswith('"') and s.endswith('"') else s

def parse_cond(c):
    # [k] [!k] [k=v] [k!=v] [k~"re"] [k!~"re"] [~"keyre"~"valre"] を (t) -> bool にする
    c = c.strip()
    m = re.fullmatch(r'~("(?:[^"\\]|\\.)*")~("(?:[^"\\]|\\.)*")', c)
    if m:
        kr, vr = re.compile(_unq(m.group(1))), re.compile(_unq(m.group(2)))
        return lambda t: any(kr.search(k) and vr.search(v) for k, v in t.items())
    m = re.fullmatch(r'("(?:[^"\\]|\\.)*"|[\w:]+)\s*(!=|!~|=|~)\s*(.+)', c)
    if m:
        k, op, v = _unq(m.group(1)), m.group(2), _unq(m.group(3))
        if op == "=":
            return lambda t: t.get(k) == v
        if op == "!=":
            return lambda t: t.get(k) != v
        r = re.compile(v)
        if op == "~":
            return lambda t: k in t and r.search(t[k]) is not None
        return lambda t: not (k in t and r.search(t[k]))
    if c.startswith("!"):
        k = _unq(c[1:])
        return lambda t: k not in t
    k = _unq(c)
    return lambda t: k in t

def compile_queries(queries):
    stmts = []
    for q in queries:
        found = STMT.findall(q)
        body = q.split("->.jp;(", 1)[-1].rsplit(");out", 1)[0]
        if sum(len(s) + len("nwr(area.jp);") for s in found) != len(body):
            raise ValueError("QUERIES の中に読めない書き方がある: " + body[:200])
        for s in found:
            stmts.append([parse_cond(c) for c in COND.findall(s)])
    return stmts

def match(stmts, t):
    return any(all(f(t) for f in st) for st in stmts)

def fetch_pbf(path, queries):
    stmts = compile_queries(queries)
    print(f"地図ファイル {path} を読む（条件 {len(stmts)} 個）", flush=True)
    t0 = time.time()
    nodes, ways, rels = {}, {}, {}
    # 1回目
    for o in osmium.FileProcessor(path).with_filter(osmium.filter.KeyFilter("name")):
        t = dict(o.tags)
        if not match(stmts, t):
            continue
        if o.is_node():
            if o.location.valid():
                nodes[o.id] = {"type": "node", "id": o.id, "lat": o.location.lat, "lon": o.location.lon, "tags": t}
        elif o.is_way():
            ways[o.id] = ({"type": "way", "id": o.id, "tags": t}, [n.ref for n in o.nodes])
        elif o.is_relation():
            rels[o.id] = ({"type": "relation", "id": o.id, "tags": t},
                          [(m.type, m.ref) for m in o.members if m.type in ("n", "w")])
    print(f"1回目：node {len(nodes)}・way {len(ways)}・relation {len(rels)}（{time.time() - t0:.0f}秒）", flush=True)
    # 2回目：relation の中の way の点
    need_w = {r for _, ms in rels.values() for ty, r in ms if ty == "w"}
    wrefs = {wid: refs for wid, (_, refs) in ways.items() if wid in need_w}
    rest = need_w - set(wrefs)
    if rest:
        for o in osmium.FileProcessor(path, osmium.osm.WAY).with_filter(osmium.filter.IdFilter(rest).enable_for(osmium.osm.WAY)):
            if o.id in rest:
                wrefs[o.id] = [n.ref for n in o.nodes]
    print(f"2回目：relation の way {len(wrefs)}/{len(need_w)}（{time.time() - t0:.0f}秒）", flush=True)
    # 3回目：点の座標
    need_n = {n for _, refs in ways.values() for n in refs}
    need_n |= {n for refs in wrefs.values() for n in refs}
    need_n |= {r for _, ms in rels.values() for ty, r in ms if ty == "n"}
    loc = {}
    if need_n:
        for o in osmium.FileProcessor(path, osmium.osm.NODE).with_filter(osmium.filter.IdFilter(need_n).enable_for(osmium.osm.NODE)):
            if o.id in need_n and o.location.valid():
                loc[o.id] = (o.location.lat, o.location.lon)
    print(f"3回目：点 {len(loc)}/{len(need_n)}（{time.time() - t0:.0f}秒）", flush=True)

    def bounds(refs):
        p = [loc[n] for n in refs if n in loc]
        if not p:
            return None
        la, lo = [x[0] for x in p], [x[1] for x in p]
        return {"minlat": min(la), "minlon": min(lo), "maxlat": max(la), "maxlon": max(lo)}

    els = list(nodes.values())
    for e, refs in ways.values():
        b = bounds(refs)
        if b:
            e["bounds"] = b
            els.append(e)
    for e, ms in rels.values():
        refs = [r for ty, r in ms if ty == "n"]
        for ty, r in ms:
            if ty == "w":
                refs += wrefs.get(r, [])
        b = bounds(refs)
        if b:
            e["bounds"] = b
            els.append(e)
    return els

if __name__ == "__main__":
    # 確かめ用：python3 tools/osm_pbf.py ファイル.osm.pbf → 件数だけ出す
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    from spot_genres import QUERIES
    print(len(fetch_pbf(sys.argv[1], QUERIES)))
