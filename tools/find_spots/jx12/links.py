import sys,re,html,urllib.parse
A=sys.argv[1:]; sys.argv=sys.argv[:1]; import ver
u,pat=A[0],A[1]; h='/'.join(u.split('/')[:3]); rb=ver.robots(h)
if not all(rb.can_fetch(a,u) for a in(ver.UA,'ClaudeBot','Claude-User')): print(u,'断り'); sys.exit()
fu,t=ver.get(u,3000000); s=set()
for a,x in re.findall(r'(?is)<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>',t):
    v=urllib.parse.urljoin(fu,html.unescape(a)); x=ver.text(x)[:70]
    if re.search(pat,v+x) and v not in s: s.add(v); print(v,'|',x)
T=ver.text(t); print(len(s),'本文',T[:int(A[2]) if len(A)>2 else 300])
