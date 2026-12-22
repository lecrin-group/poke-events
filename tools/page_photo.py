# -*- coding: utf-8 -*-
# page_photo.py — リンク用の画像（og:image）が無い・ロゴだけ・使い回しのページから、中の写真を1枚選ぶ（2026-12-23 ナギサ「画像拾ってきてなくない？」）
# 画像そのものは保存しない。大きさだけ見て URL を返す。ロゴ・ボタン・アイコン・細長いバナーは使わない
# add_images.py が学校のイベント（sc-）に毎日使う。お店の分は、目で見て選んだものを tools/image_hand.json に入れる
import re, struct, urllib.parse, urllib.request, html as H
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
BAD = re.compile(r"logo|favicon|icon|sprite|btn|button|bnr|banner|noimage|no_image|no-image|dummy|spacer|blank|loading|arrow|map|sns|twitter|facebook|line_|insta|qr|footer|header_|nav|menu_|avatar|pixel|gtm|\.svg|\.gif|ogp|ogimg|og-image|access|recruit|pagetop", re.I)

def size(b):
    """画像の先頭のバイト列 → (幅, 高さ)。分からなければ None"""
    try:
        if b[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", b[16:24])
        if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
            if b[12:16] == b"VP8X":
                return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
            if b[12:16] == b"VP8 ":
                return struct.unpack("<H", b[26:28])[0] & 0x3fff, struct.unpack("<H", b[28:30])[0] & 0x3fff
            if b[12:16] == b"VP8L":
                n = int.from_bytes(b[21:25], "little"); return (n & 0x3fff) + 1, ((n >> 14) & 0x3fff) + 1
        if b[:2] == b"\xff\xd8":
            i = 2
            while i < len(b) - 9:
                if b[i] != 0xff:
                    i += 1; continue
                m = b[i + 1]
                if 0xc0 <= m <= 0xcf and m not in (0xc4, 0xc8, 0xcc):
                    h, w = struct.unpack(">HH", b[i + 5:i + 9]); return w, h
                i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0] if m not in (0xd8, 0x01, 0xff) else 1 if m == 0xff else 2
    except Exception:
        pass
    return None

def fetch(u, n, rng=False):
    q = urllib.parse.quote(u, safe=":/?#[]@!$&'()*+,;=%~")
    r = urllib.request.Request(q, headers={"User-Agent": UA, "Accept-Language": "ja", **({"Range": "bytes=0-%d" % (n - 1)} if rng else {})})
    with urllib.request.urlopen(r, timeout=15) as x:
        return x.geturl(), x.read(n), (x.headers.get("Content-Type") or "").lower()

def candidates(base, h):
    h = re.sub(r"(?s)<(script|style|header|footer|nav)\b.*?</\1>|<!--.*?-->", " ", h)
    out = []
    for m in re.finditer(r"<(?:img|source)\b[^>]*>|background(?:-image)?\s*:\s*url\([^)]+\)", h, re.I):
        t = m.group(0)
        a = re.findall(r'(?:data-src|data-lazy-src|data-original|src)\s*=\s*["\']([^"\']+)', t) or [x.split()[0] for x in re.findall(r'srcset\s*=\s*["\']([^"\']+)', t) if x.split()] or re.findall(r"url\(\s*[\"']?([^\"')]+)", t)
        for u in a:
            u = urllib.parse.urljoin(base, H.unescape(u.strip()))
            if u.startswith("http://"):
                u = "https://" + u[7:]
            if u.startswith("https://") and not BAD.search(urllib.parse.urlparse(u).path) and u not in out:
                out.append(u)
    return out[:25]

def photos(page, want=1, minw=380):
    """ページ → 使えそうな写真の URL（want 件まで）"""
    base, b, ct = fetch(page, 900000)
    got = []
    m = re.search(rb"charset=[\"']?([\w-]+)", b[:3000])
    try:
        h = b.decode(m.group(1).decode() if m else "utf-8", "replace")
    except LookupError:
        h = b.decode("utf-8", "replace")
    for u in candidates(base, h):
        try:
            u2, d, ct = fetch(u, 65536, True)
        except Exception:
            continue
        s = size(d) if ct.startswith("image/") else None
        if s and s[0] >= minw and s[1] >= 220 and 0.6 <= s[0] / s[1] <= 2.4:
            got.append(urllib.parse.quote(u, safe=":/?#[]@!$&'()*+,;=%~"))      # 日本語のファイル名でもブラウザと確認の両方で開けるように
            if len(got) >= want:
                break
    return got
