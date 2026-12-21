# collect_addr.py — 公式ページから住所を読む（2026-12-22、薄いジャンルを hand_spots.json に足すとき）
# 使い方: python3 tools/collect_addr.py 入力.tsv > 出力.tsv   入力: ジャンル\tURL[\t名前]
# 公式ページ（とその access/ など）から住所を探し、名前は題名から。人が見て hand_spots.json に入れる
import sys, re, os, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import official_spots as O
from concurrent.futures import ThreadPoolExecutor
CITY = {"京都市": "京都府", "大阪市": "大阪府", "堺市": "大阪府", "名古屋市": "愛知県", "横浜市": "神奈川県", "川崎市": "神奈川県", "相模原市": "神奈川県", "札幌市": "北海道", "仙台市": "宮城県", "さいたま市": "埼玉県", "千葉市": "千葉県", "神戸市": "兵庫県", "福岡市": "福岡県", "北九州市": "福岡県", "広島市": "広島県", "岡山市": "岡山県", "静岡市": "静岡県", "浜松市": "静岡県", "新潟市": "新潟県", "熊本市": "熊本県"}
def one(line):
    p = line.rstrip("\n").split("\t"); cat, u = p[0], p[1]; nm = p[2] if len(p) > 2 else ""
    for v in [u] + [urllib.parse.urljoin(u, x) for x in ("access/", "access", "access.html", "info/", "about/", "shop/", "company/")]:
        h, t, ti = O.page(v)
        if not h: continue
        t2 = re.sub(r"[‐‑‒–—―−－ｰー](?=\d)", "-", t)
        m = re.search(r"〒\s*\d{3}-?\d{4}\s*([^\s,，]{5,60})", t2)
        a = m.group(1) if m and re.search(r"\d", m.group(1)) else O.find_addr(t)
        a = re.sub(r"[,，]$", "", a)
        for ci, pf in CITY.items():
            if a.startswith(ci): a = pf + a
        if a and re.match(O.PREF_RE, a):
            return "\t".join([cat, nm or O.name_of(ti), O.NFK(a), u, v])
    return "\t".join([cat, nm, "", u, "住所なし"])
L = [l for l in open(sys.argv[1], encoding="utf-8") if l.strip() and not l.startswith("#")]
with ThreadPoolExecutor(6) as ex:
    for r in ex.map(one, L): print(r, flush=True)
