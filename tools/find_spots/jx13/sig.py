# 更新の手がかり：WordPressの書き直し日・写真の年・Last-Modified・外のブログ
import json,re,html,urllib.parse,urllib.request,sys,email.utils,time
a0=sys.argv[1:]; sys.argv=sys.argv[:1]
import ver
from concurrent.futures import ThreadPoolExecutor
H=json.load(open(a0[0])); sh,N=int(a0[1]),int(a0[2])
def lm(u):
    try:
        with ver.op.open(urllib.request.Request(u,headers={'User-Agent':ver.UA}),timeout=8) as r:
            d=r.headers.get('last-modified'); return time.strftime('%Y-%m-%d',email.utils.parsedate(d)) if d else ''
    except Exception: return ''
def f(o):
    u=o['url']; h='/'.join(u.split('/')[:3]); out=dict(i=o['i'],name=o['name'],url=u); 
    try:
        rb=ver.robots(h); ok=lambda x: all(rb.can_fetch(a,x) for a in(ver.UA,'ClaudeBot','Claude-User'))
        if not ok(u): return dict(out,st='断り')
        fu,t=ver.get(u,1500000); b='/'.join(fu.split('/')[:3]); ho=urllib.parse.urlsplit(fu).netloc
        A=[urllib.parse.urljoin(fu,html.unescape(a)) for a in re.findall(r'(?is)<(?:a|frame)\s[^>]*(?:href|src)=["\']([^"\'#]+)["\']',t)]
        inn=[v for v in dict.fromkeys(A) if urllib.parse.urlsplit(v).netloc==ho and not re.search(r'\.(jpe?g|png|pdf|gif)$',v,re.I)][:6]
        P=[t]
        for v in inn:
            if ok(v):
                try:P.append(ver.get(v,900000)[1])
                except Exception:pass
        W=' '.join(P)
        up=max(re.findall(r'/uploads/(?:sites/\d+/)?(20\d\d/\d\d)/',W) or [''])
        jd=[int(x) for x in re.findall(r'/version/(1[67]\d{8})/',W)]; jd=time.strftime('%Y-%m',time.gmtime(max(jd))) if jd else ''
        wp=''
        if 'wp-content' in W and ok(b+'/wp-json/wp/v2/pages'):
            for k in('posts','pages'):
                try:
                    d=re.findall(r'"modified":"(20\d\d-\d\d)',ver.curl(b+f'/wp-json/wp/v2/{k}?per_page=1&orderby=modified&_fields=modified',100000)[1])
                    wp=max([wp]+d)
                except Exception: pass
        L=[lm(v) for v in [fu]+inn[:4]]
        bl=[v for v in dict.fromkeys(re.findall(r'https?://(?:ameblo\.jp/[\w-]+|[\w-]+\.(?:blog\.jp|hatenablog\.com|seesaa\.net|livedoor\.blog|exblog\.jp|ti-da\.net|goope\.jp)|blog\.goo\.ne\.jp/[\w-]+|blog\.livedoor\.jp/[\w-]+)',W))][:2]
        bd=[]
        for v in bl:
            hb='/'.join(v.split('/')[:3]); r2=ver.robots(hb)
            if all(r2.can_fetch(a,v) for a in(ver.UA,'ClaudeBot','Claude-User')):
                try: bd.append((v,max(re.findall(r'(202[0-7][-/.年]\s?\d{1,2})',ver.get(v,900000)[1]) or [''])))
                except Exception: pass
        return dict(out,st='ok',up=up,jd=jd,wp=wp,lm=L,blog=bd)
    except Exception as e: return dict(out,st=repr(e)[:60])
with ThreadPoolExecutor(14) as x: Z=list(x.map(f,H[sh::N]))
json.dump(Z,open(f'sig{sh}.json','w'),ensure_ascii=False)
