# -*- coding: utf-8 -*-
import re,json,unicodedata,ver,html,urllib.parse
from concurrent.futures import ThreadPoolExecutor
from taiken10_items import *
cyc=json.load(open('cyc_ok.json'))
DROP={'那須オルゴール美術館','ガラス工房シリカ','きららガラス未来館','燕市産業史料館 体験工房館','わぷらす奈良'}
Z=str.maketrans('〇一二三四五六七八九','0123456789')
norm=lambda t:re.sub(r'(?<=\d)\s*(丁目|番地の?|番|号|の|−|－|ー|‐|–|—|ｰ|‑)\s*(?=\d)','-',unicodedata.normalize('NFKC',t))
L=[(e[1],e[2],e[3]) for e in N if e[1] not in DROP]+[(v[0],v[1],cyc[i]['url']) for i,v in CY.items() if i!=22]
def f(e):
    n,ad,u=e; h='/'.join(u.split('/')[:3]); tail=re.split(r'[市区町村]',ad)[-1]; m=re.search(r'\d[\d-]*$',norm(ad)); num=m.group(0) if m else ''
    try:
        rb=ver.robots(h); ok=lambda x: all(rb.can_fetch(a,x) for a in(ver.UA,'ClaudeBot','Claude-User'))
        if not ok(u): return e,num,'断り',[],''
        fu,t=ver.get(u,2000000); P=[t]
        A=re.findall(r'(?is)<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>',t)
        Q=[urllib.parse.urljoin(fu,html.unescape(a)) for a,x in A if re.search(r'access|アクセス|map|shop|店舗|会社|company|about|案内|概要|体験|taiken|contact|問|info|news|お知らせ|rental',a+x,re.I)]
        for q in list(dict.fromkeys(x for x in Q if urllib.parse.urlsplit(x).netloc==urllib.parse.urlsplit(fu).netloc and not re.search(r'\.(jpg|png|pdf)$',x)))[:7]:
            if ok(q):
                try: P.append(ver.get(q,1000000)[1])
                except Exception: pass
        T=norm(' '.join(ver.text(p) for p in P)); hit=bool(num) and bool(re.search(r'(?<![\d-])'+re.escape(num)+r'(?!\d)',T)); y=[k for k in('2027','2026','2025') if re.search(r'(?<!\d)'+k+r'(?!\d)|令和[78]年',T)]
        w=len(re.findall('体験|レンタル|rental|ツアー|撮影|カート',T)); s=re.search(r'.{0,16}\d{3}-\d{4}.{0,34}',T); off=re.search(r'.{0,14}(閉店し|閉館し|休業中|体験.{0,8}(休止|中止)).{0,20}',T)
        return e,num,('◎' if hit else '×番地'),y[:1],(f'{w} '+(s.group(0) if s and not hit else ''))+(' 休? '+off.group(0) if off else '')
    except Exception as x: return e,num,repr(x)[:50],[],''
with ThreadPoolExecutor(24) as x: R=list(x.map(f,L))
json.dump([[r[0][0],r[2],r[3]] for r in R],open('dig.json','w'),ensure_ascii=False)
for e,num,s,y,o in sorted(R,key=lambda r:r[2]): print(s,y,e[0],'|',num,'|',o)
