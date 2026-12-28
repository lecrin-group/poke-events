import sys,re,json,time
P=sys.argv[1]; sys.argv=['x']
import ver,urllib.parse,html
from concurrent.futures import ThreadPoolExecutor
U=[]
def links(u,rx):
    fu,t=ver.get(u,3000000); return list(dict.fromkeys(re.findall(rx,t)))
if P=='36':
    side=set(links('https://www.awanavi.jp/spot/page/99?spot-purpose[]=experience&area=',r'/archives/spot/\d+')) if 0 else set()
    for k in('experience','tour','country_experience'):
        for n in range(1,13):
            try:
                l=links(f'https://www.awanavi.jp/spot/page/{n}?spot-purpose[]={k}&area=',r'https://www\.awanavi\.jp/archives/spot/\d+')
            except Exception as e: break
            new=[x for x in l if x not in U]; U+=new
            if not new: break
elif P=='38':
    for c in(15,16,25):
        for n in range(1,12):
            try: l=links(f'https://www.iyokannet.jp/spot/list?category_x[]={c}&page={n}',r'/spot/\d+')
            except Exception as e: print(repr(e)); break
            new=['https://www.iyokannet.jp'+x for x in l if 'https://www.iyokannet.jp'+x not in U]; U+=new
            if not new: break
elif P=='37':
    t=ver.get('https://www.my-kagawa.jp/point/list',3000000)[1]
    print([ (a,b) for a,b in re.findall(r'<(?:input|option)[^>]*value="(\d+)"[^>]*>(?:\s*<[^>]+>|\s|&nbsp;)*([^<]{2,20})',t)][:70]); print(re.findall(r'name="([^"]+)"',t)[:20])
print(len(U))
def pg(u):
    try:
        t=ver.get(u,900000)[1]; T=ver.text(t)
        ti=re.search(r'(?is)<title[^>]*>(.*?)</title>',t); n=re.split(r'[|｜]',ver.text(ti.group(1)))[0].strip()
        a=re.search(r'(?:所在地|住所)\s*:?\s*(〒?\s?\d{3}-\d{4}\s*)?(.{4,60}?)(?=\s(?:料金|電話|TEL|営業|アクセス|定休|お問|Tel|駐車|URL|FAX|休)|$)',T)
        off=[x for x in re.findall(r'href="(https?://[^"]+)"',t) if not re.search(r'awanavi|iyokannet|my-kagawa|google|discovertokushima|asoview|w3\.org|facebook\.com/sharer|twitter\.com/(share|intent)|line\.me|jalan|fontawesome|gstatic|pref\.(ehime|tokushima|kagawa)|cookie|youtube|visitehime|gmpg|yahoo',x)]
        return dict(u=u,name=n,addr=a.group(2).strip() if a else '',off=list(dict.fromkeys(off))[:6],y=re.findall(r'202[67]年\d+月\d+日[^。 ]{0,25}',T)[:3],d=T[T.find(n,300):][:220])
    except Exception as e: return dict(u=u,name='',e=repr(e)[:60])
with ThreadPoolExecutor(8) as x: Z=list(x.map(pg,U))
json.dump(Z,open(f'pc{P}.json','w'),ensure_ascii=False)
import collections
c=collections.Counter(o for z in Z for o in z.get('off',[])); com={o for o,n in c.items() if n>len(Z)*.3}
for z in Z: print(z['name'][:30],'|',z.get('addr','')[:30],'|',[o[:60] for o in z.get('off',[]) if o not in com][:2],z.get('y','')[:1],z.get('e',''))
