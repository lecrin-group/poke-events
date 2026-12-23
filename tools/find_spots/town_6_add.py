import json,re,hashlib,collections
B='poke-events/tools/site_spots.json'; D=json.load(open(B)); L=D if isinstance(D,list) else D['spots']
F=[o for o in json.load(open('six/final.json')) if not re.search('楽楽|CARVAAN|SOSOPARK',o['name'])]
keys={o['key'] for o in L}; n=0; bad=[]
for o in F:
    o['addr']=o['addr'].replace('埼玉県伊奈町','埼玉県北足立郡伊奈町').replace('埼玉県長瀞町','埼玉県秩父郡長瀞町')
    a=re.match(r'(..?.?県)((?:[^\d]{1,4}?郡)[^\d]{1,5}?[町村]|さいたま市.{1,2}区|熊本市.{1,2}区|[^\d]{1,6}?市)',o['addr'])
    if not a: bad.append((o['name'],o['addr'])); continue
    k='ov'+hashlib.md5((o['cat']+o['url']+o['name']).encode()).hexdigest()[:9]
    if k in keys: continue
    keys.add(k); L.append(dict(grp='カフェ・食べる',cat=o['cat'],name=o['name'],addr=a.group(0),url=o['url'],lat=o['lat'],lon=o['lon'],key=k)); n+=1
json.dump(L,open(B,'w'),ensure_ascii=False,indent=0)
print('足した',n,'合計',len(L),'住所が読めない',bad,collections.Counter(o['addr'] for o in L[-n:]).most_common(80))
