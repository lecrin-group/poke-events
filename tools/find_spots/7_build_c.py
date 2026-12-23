import json,re,hashlib,collections,sys
from buildc_pre import C
from dropc import dropc
from judge import dist,nk
D=json.load(open('poke-events/tools/spot_drop.json')); dn=set()
def w(o):
    if isinstance(o,str): dn.add(nk(o.split('|')[-1]))
    elif isinstance(o,dict): [ (dn.add(nk(k.split('|')[-1])),w(v)) for k,v in o.items()]
    elif isinstance(o,list): [w(x) for x in o]
w(D)
S0=[o for o in json.load(open('site_spots.json'))]
G={"カフェ・喫茶店":None,"スイーツ":None,"バー":None}
for g,cs in json.load(open('poke-events/spots/index.json'))['groups'].items():
    for c in cs:
        if c in G: G[c]=g
grid=collections.defaultdict(list); keys={o['key'] for o in S0}; new=[]
cell=lambda o:(round(o['lat'],2),round(o['lon'],2))
for o in S0: grid[cell(o)].append(o)
for o in C:
    if dropc(o) or len(nk(o['name']))>3 and nk(o['name']) in dn: continue
    a,b=cell(o)
    if any(dist(o['lat'],o['lon'],x['lat'],x['lon'])<300 and (o['url'].rstrip('/')==x['url'].rstrip('/') or nk(o['name'])==nk(x['name'])) for i in(-1,0,1) for j in(-1,0,1) for x in grid.get((round(a+i*.01,2),round(b+j*.01,2)),[])): continue
    k='ov'+hashlib.md5((o['cat']+o['url']+o['name']).encode()).hexdigest()[:9]
    if k in keys: continue
    keys.add(k); n=re.sub(r"[\U0001F000-\U0001FAFF\u200d\ufe0e\ufe0f]","",o['name']).strip()
    r=dict(grp=G[o['cat']],cat=o['cat'],name=n,addr=o['pref']+o['area'],url=o['url'],lat=o['lat'],lon=o['lon'],key=k); new.append(r); grid[cell(r)].append(r)
A=sorted(S0+new,key=lambda o:(o['cat'],o['addr'],o['name']))
json.dump(A,open('site_spots_new.json','w'),ensure_ascii=False,indent=0)
print('新しい',len(new),'合計',len(A),collections.Counter(o['cat'] for o in new)); print(collections.Counter(o['addr'][:3] for o in new).most_common(47))
