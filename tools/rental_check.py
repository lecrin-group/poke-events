#!/usr/bin/env python3
"""レンタルバイク・スポーツカーの店の見直し（2026-12-28）。使い方：python3 tools/rental_check.py
レンタル819 と おもしろレンタカー の公式の店一覧を読んで、tools/hand_spots.json とくらべ、
「公式から消えた店」と「新しい店」を並べるだけ（自動では消さない・足さない。人が見てから直す）。
ヤマハ バイクレンタルは、自動の読み取りを断っている（403）ので読まない。ブラウザで一覧を開いて目で見る。"""
import html, json, os, re, sys, urllib.request, urllib.robotparser
HERE = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (compatible; poke-events-official-spots)"
SITES = {"レンタル819": ("https://rental819.com/store/", r"https://rental819\.com/store/\d+"),
         "おもしろレンタカー": ("https://www.omoren.com/", r"https://www\.omoren\.com/shop/detail/\d+")}

def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=30).read().decode("utf-8", "replace")

def allowed(u):
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.parse(get("/".join(u.split("/")[:3]) + "/robots.txt").splitlines())
    except urllib.error.HTTPError as e:
        return e.code == 404
    return rp.can_fetch(UA, u)

def main():
    hand = json.load(open(os.path.join(HERE, "hand_spots.json"), encoding="utf-8")); bad = 0
    for name, (top, rx) in SITES.items():
        mine = {r["url"].rstrip("/"): r["name"] for r in hand if re.match(rx, r.get("url", ""))}
        try:
            if not allowed(top):
                print(f"{name}：読むのを断られている"); bad = 1; continue
            t = get(top)
        except Exception as e:
            print(f"{name}：読めなかった {e}"); bad = 1; continue
        now = {}
        for u, x in re.findall(r'(?is)<a\s[^>]*href="([^"#?]+)"[^>]*>(.*?)</a>', t):
            u = re.sub(r"^/(?!/)", "/".join(top.split("/")[:3]) + "/", html.unescape(u)).rstrip("/")
            if re.fullmatch(rx, u):
                now[u] = now.get(u) or re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()[:60]
        if len(now) < len(mine) * 0.5:   # ページの作りが変わって読めていないだけかもしれない
            print(f"{name}：公式で {len(now)} 店しか読めない（載せているのは {len(mine)} 店）。ページの作りが変わったかも"); bad = 1; continue
        print(f"{name}：載せている {len(mine)} 店、公式 {len(now)} 店")
        for u in sorted(set(mine) - set(now)):
            print("  消えた？", mine[u], u)
        for u in sorted(set(now) - set(mine)):
            print("  新しい？", now[u], u)
    sys.exit(bad)

if __name__ == "__main__":
    main()
