import json,glob,collections,math
def L(r): return {s['id']:s for f in glob.glob(r+'/spots/[0-9]*.json') for s in json.load(open(f))['spots']}
a,b=L('t0'),L('t1'); print(len(a),'→',len(b))
print('消えた',len(set(a)-set(b)))
for i in set(a)-set(b): s=a[i]; print('  ',s['pref'],s['cat'],s['name'],i)
new=[b[i] for i in set(b)-set(a)]; print('増えた',len(new),collections.Counter(s['cat'] for s in new).most_common())
c0,c1=(collections.Counter(c for s in x.values() for c in [s['cat']]+(s.get('also') or [])) for x in (a,b))
for c in c1:
    if c1[c]!=c0[c]: print(c,c0[c],'→',c1[c])
print('also/aka が付いた',sum((a[i].get('also'),a[i].get('aka'))!=(b[i].get('also'),b[i].get('aka')) for i in set(a)&set(b)))
H=[json.load(open(f't1/tools/{f}_spots.json')) for f in('hand','site')]; K={r['key'] for r in H[0]+H[1]}; print('入らなかった',[r['name'] for r in H[0]+H[1] if 'of-hand-'+r['key'] not in b and r['key'].startswith(('tk',)) ])
new.sort(key=lambda s:s['id']); d=lambda s,t:math.hypot((s['lat']-t['lat'])*111000,(s['lon']-t['lon'])*91000)
g=collections.defaultdict(list)
for s in b.values(): g[(int(s['lat']*100),int(s['lon']*100))].append(s)
host=lambda u:(u or '').split('//')[-1].replace('www.','').split('/')[0]
print('近い重なりの疑い')
for s in new:
    for i in(-1,0,1):
        for j in(-1,0,1):
            for t in g[(int(s['lat']*100)+i,int(s['lon']*100)+j)]:
                if t['id']!=s['id'] and d(s,t)<400 and (host(s['url'])==host(t.get('url')) and 'travelingjapan' not in s['url'] or len(t['name'])>3 and (t['name'] in s['name'] or s['name'] in t['name'])): print('  ',s['name'],s['cat'],'×',t['name'],t['cat'],t['id'],int(d(s,t)))
print([ (s['name'],s['pref'],s['area']) for s in new if s['id'].startswith('of-hand-tk')])
