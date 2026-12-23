import duckdb,re,json,glob,urllib.parse,math,collections
exec(open('cand.py').read().split("nk=lambda")[0].split('BADH=')[1].join(['BADH=','']) if 0 else "BADH="+open('cand.py').read().split("BADH=")[1].split("BADN=")[0])
src=open('poke-events/tools/pref_events.py').read().replace('\\','')
c=duckdb.connect('ov.db',read_only=True)
rows=c.execute("select name,websites,lat,lng,cat from p where len(websites)>0 and conf>=0.5").fetchall()
G=collections.defaultdict(list)
for f in glob.glob('poke-events/spots/[0-9][0-9].json'):
    for s in json.load(open(f))['spots']: G[(round(s['lat'],1),round(s['lon'],1))].append((s['lat'],s['lon'],s['pref'],s.get('area','')))
def near(a,b):
    L=[x for i in(-1,0,1) for j in(-1,0,1) for x in G.get((round(round(a,1)+i*.1,1),round(round(b,1)+j*.1,1)),[])]
    return min(L,key=lambda x:(x[0]-a)**2+(x[1]-b)**2)[2:] if L else ('','')
seen=set();out=[]
for n,w,la,ln,cat in rows:
    if not re.search(r"文化会館|市民会館|文化ホール|文化センター|芸術劇場|市民ホール|県民会館|県民ホール|町民会館|コンサートホール|音楽ホール|美術館$|博物館$|科学館$|動物園$|水族館$|文学館$|植物園$|アリーナ$|コンベンションセンター$|観光協会$",n) or re.search("葬|斎場|駐車|カルチャー|前$",n): continue
    u=next((x for x in w if x.startswith('http') and not BADH.search(x.lower())),None)
    if not u: continue
    h=urllib.parse.urlsplit(u).netloc.lower().replace('www.','')
    if h in seen or h in src or re.search(r"\.lg\.jp$|^city\.|^town\.|^vill\.|^pref\.",h): continue
    p,ar=near(la,ln)
    if not p: continue
    seen.add(h); out.append((p,ar+' '+n,u))
print(len(out),collections.Counter(o[0] for o in out).most_common(50))
hall=lambda o:0 if re.search("ホール|会館|劇場|文化センター",o[1]) else 1
out.sort(key=hall)
for i in range(5): open(f'hin{i}.tsv','w').write(''.join('\t'.join(o)+'\n' for o in out[i::5]))
