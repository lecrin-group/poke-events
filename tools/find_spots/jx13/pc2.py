import sys,re,json
P=sys.argv[1]; sys.argv=['x']
import ver,collections
from concurrent.futures import ThreadPoolExecutor
def links(u,rx):
    fu,t=ver.get(u,3000000); return list(dict.fromkeys(re.findall(rx,t)))
U={}
def walk(c,mk,rx,base):
    seen=[]
    for n in range(1,16):
        try: l=links(mk(c,n),rx)
        except Exception as e: break
        new=[base+x for x in l if base+x not in seen]; seen+=new
        if not new: break
    return c,seen
if P=='37': J=[(c,lambda c,n:f'https://www.my-kagawa.jp/point/list?category_x[]={c}&page={n}',r'"(?:https://www\.my-kagawa\.jp)?(/point/\d+)"','https://www.my-kagawa.jp') for c in(82,83,84,85,86)]
else: J=[(5,lambda c,n:f'https://www.visit-oita.jp/spots/lists/page:{n}?genre[]={c}',r'"(/spots/detail/\d+)"','https://www.visit-oita.jp')]
with ThreadPoolExecutor(5) as x:
    for c,s in x.map(lambda a:walk(*a),J):
        print(c,len(s))
        for u in s: U.setdefault(u,c)
def pg(u):
    try:
        t=ver.get(u,900000)[1]; T=ver.text(t)
        ti=re.search(r'(?is)<title[^>]*>(.*?)</title>',t); n=re.split(r'[|｜]',ver.text(ti.group(1)))[0].strip()
        a=re.search(r'(?:所在地|住所)\s*:?\s*(〒?\s?\d{3}-\d{4}\s*)?(.{4,60}?)(?=\s(?:料金|電話|TEL|営業|アクセス|定休|お問|Tel|駐車|URL|FAX|休|ホーム|開)|$)',T)
        off=[x for x in re.findall(r'href="(https?://[^"]+)"',t) if not re.search(r'my-kagawa|visit-oita|google|w3\.org|sharer|/share|line\.me|jalan|gstatic|pref\.|cookie|youtube|gmpg|yahoo|jquery|cloudflare|github',x)]
        return dict(u=u,c=U[u],name=n,addr=a.group(2).strip() if a else '',off=list(dict.fromkeys(off))[:12],y=re.findall(r'202[67]年\d+月\d+日[^。 ]{0,25}',T)[:3])
    except Exception as e: return dict(u=u,c=U[u],name='',e=repr(e)[:60])
with ThreadPoolExecutor(8) as x: Z=list(x.map(pg,U))
c=collections.Counter(o for z in Z for o in z.get('off',[])); com={o for o,n in c.items() if n>max(3,len(Z)*.3)}
for z in Z: z['off']=[o for o in z.get('off',[]) if o not in com][:3]
json.dump(Z,open(f'pc{P}.json','w'),ensure_ascii=False)
print(len(Z))
for z in Z: print(z['c'],z['name'][:28],'|',z.get('addr','')[:34],'|',[o[:58] for o in z['off']][:2],z.get('y','')[:1],z.get('e',''))
