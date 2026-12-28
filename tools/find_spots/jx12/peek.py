import re,sys,html,unicodedata,urllib.parse
A0=sys.argv[1:]; sys.argv=sys.argv[:1]; import ver
from concurrent.futures import ThreadPoolExecutor
def f(u):
    h='/'.join(u.split('/')[:3])
    try:
        rb=ver.robots(h); ok=lambda x: all(rb.can_fetch(a,x) for a in(ver.UA,'ClaudeBot','Claude-User'))
        if not ok(u): return u,'断り'
        fu,t=ver.get(u,1500000); P=[t]; ti=re.search(r'(?is)<title[^>]*>(.*?)</title>',t); ti=ver.text(ti.group(1))[:90] if ti else ''
        A=re.findall(r'(?is)<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>',t)
        Q=[urllib.parse.urljoin(fu,html.unescape(a)) for a,x in A if re.search(r'access|アクセス|map|shop|店舗|会社|company|about|案内|概要|contact|特定商|law|news|お知らせ',a+ver.text(x),re.I)]
        for q in list(dict.fromkeys(x for x in Q if urllib.parse.urlsplit(x).netloc==urllib.parse.urlsplit(fu).netloc and not re.search(r'\.(jpg|png|pdf)$',x)))[:7]:
            if ok(q):
                try:P.append(ver.get(q,1000000)[1])
                except Exception:pass
        T=' '.join(ver.text(p) for p in P)
        ad=list(dict.fromkeys(re.findall(r'(?:北海道|東京都|大阪府|京都府|[一-龥]{2,3}県)\s?[^\s、。()|]{1,12}?[市区町村郡][^\s、。()|]{0,28}\d[\d\-ー−丁目番地号の]*',T)))[:6]
        if not ad: ad=list(dict.fromkeys(re.findall(r'〒?\s?\d{3}-\d{4}.{0,40}',T)))[:4]
        y=[k for k in('2027','2026','2025','2024','2023') if re.search(r'(?<!\d)'+k+r'(?!\d)',T)][:1]
        off=re.search(r'.{0,25}(閉店|閉業|運航終了|営業終了|休業中|休止|終了いたし|終了しまし|廃止|撤退).{0,30}',T)
        return u,f"{y} {ti}\n    {ad}"+(f"\n    休? {off.group(0)}" if off else '')+f"\n    {ver.text(t)[:160]}"
    except Exception as e: return u,repr(e)[:70]
with ThreadPoolExecutor(16) as x:
    for u,r in x.map(f,A0): print('■',u,r)
