import sys,re
A=sys.argv[1:]; sys.argv=['x']; import ver
from concurrent.futures import ThreadPoolExecutor
def f(a):
    u,p=a.split('@@'); h='/'.join(u.split('/')[:3])
    try:
        if not ver.robots(h).can_fetch(ver.UA,u): return u,'断り'
        t=ver.text(ver.get(u,2000000)[1]); return u,[t[max(0,m.start()-40):m.end()+70] for m in re.finditer(p,t)][:4]
    except Exception as e: return u,repr(e)[:60]
with ThreadPoolExecutor(12) as x:
    for u,r in x.map(f,A): print('■',u,r)
