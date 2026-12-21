# -*- coding: utf-8 -*-
# find_event_sites.py — 観光協会などのトップページから「イベント一覧」と「催しのページ」の形を自動で見つけ、試し読みして件数を出す
# 2026-12-21 ナギサ「全国の観光地を順番に攻めてこう」。ここで取れた所を pref_events.py の SITES に手で足す（毎日はこの道具を動かさない）
# 使い方: python3 tools/find_event_sites.py 入力.tsv > 結果.tsv   入力は「県コード<TAB>名前<TAB>トップのURL」の行
# robots.txt で一般の読み取り・ClaudeBot・Claude-User のどれかを断っている所は読まない
import sys, os, re, json, collections, urllib.parse, urllib.request, urllib.robotparser, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pref_events as P
KEY = re.compile(r"イベント|催し|行事|祭り|まつり|カレンダー|EVENT", re.I)
BAD = re.compile(r"page|tag|category|feed|wp-|\.(?:jpg|png|pdf|css|js)$|#|share|sns|twitter|facebook|instagram|line\.me|login|search", re.I)

def allowed(u):
    b = "/".join(u.split("/")[:3]); r = urllib.robotparser.RobotFileParser()
    try:
        r.parse(urllib.request.urlopen(urllib.request.Request(b + "/robots.txt", headers={"User-Agent": P.UA}), timeout=15).read().decode("utf-8", "ignore").splitlines())
    except urllib.error.HTTPError as e:
        r.parse(["User-agent: *", "Disallow: /"] if e.code in (401, 403) else [])
    except Exception:
        r.parse([])
    return all(r.can_fetch(a, u) for a in (P.UA, "ClaudeBot", "Claude-User"))

def links(base, h):
    host = urllib.parse.urlparse(base).netloc.replace("www.", "")
    out = []
    for a, t in re.findall(r'<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', h, re.S):
        u = urllib.parse.urljoin(base, P.html.unescape(a).strip()).split("#")[0]
        if u.startswith("http") and urllib.parse.urlparse(u).netloc.replace("www.", "") == host:
            out.append((u, re.sub(r"<[^>]+>|\s+", " ", t).strip()))
    return out

def shapes(lst_url, h):
    """一覧のページに3つ以上ある、番号か名前ちがいのリンクの形 → 正規表現"""
    c = collections.Counter()
    for u, t in links(lst_url, h):
        q = urllib.parse.urlparse(u)
        if BAD.search(q.path + "?" + q.query) or u.rstrip("/") == lst_url.rstrip("/"):
            continue
        s = re.escape(q.netloc + q.path + ("?" + q.query if q.query else ""))
        s1 = re.sub(r"\d{2,}", r"\\d+", s)
        if s1 != s:
            c[s1] += 1
        else:
            seg = q.path.rstrip("/").split("/")
            if len(seg) >= 3 and not q.query:
                c[re.escape(q.netloc + "/".join(seg[:-1])) + r"/[^/?#]+" + ("/" if q.path.endswith("/") else "") + "$#slug"] += 1
    return [(k.replace("$#slug", ""), n) for k, n in c.most_common(4) if n >= 3]

def one(row):
    code, name, top = row
    try:
        if not allowed(top):
            return code, name, top, "", "", 0, "robots で断っている"
        base, h = P.get(top)
    except Exception as ex:
        return code, name, top, "", "", 0, "トップが読めない " + repr(ex)[:40]
    cand = [base] + list(dict.fromkeys(u for u, t in links(base, h) if KEY.search(t) and len(t) < 20 or re.search(r"/events?/?$|/event/index|/events?\.(php|html)", u)))[:5]
    best = (0, "", "", "")
    for lu in cand:
        try:
            if not allowed(lu):
                continue
            b2, h2 = P.get(lu)
        except Exception:
            continue
        for rx, n in shapes(b2, h2)[:2]:
            rx = rx + ("" if rx.endswith(("/", "+")) else "") + ("" if rx.endswith("$") else "$")
            tmp = f"{code}z"
            P.SITES[tmp] = (name, [lu], rx, 1)
            old = P.listing
            try:
                P.listing = lambda c, _o=old: _o(c)[:40]
                evs, st, nl = P.site(tmp, {})
            except Exception as ex:
                continue
            finally:
                P.listing = old
            if len(evs) > best[0]:
                best = (len(evs), lu, rx, json.dumps(st, ensure_ascii=False) + " 例:" + " / ".join(e["start"] + " " + e["title"][:20] for e in evs[:3]))
    return code, name, top, best[1], best[2], best[0], best[3]

if __name__ == "__main__":
    rows = [l.rstrip("\n").split("\t") for l in open(sys.argv[1], encoding="utf-8") if l.count("\t") == 2]
    with cf.ThreadPoolExecutor(8) as ex:      # 終わった順に書く（遅いサイトで全部が止まらないように）
        for f in cf.as_completed([ex.submit(one, r) for r in rows]):
            print("\t".join(str(x) for x in f.result()), flush=True)
