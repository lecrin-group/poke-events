import json,re,hashlib,collections
B='poke-events/tools/site_spots.json'; L=json.load(open(B)); keys={o['key'] for o in L}; n0=len(L); bad=[]
for o in json.load(open('t11/final.json')):
    n=o['name']
    if '素朴だけれど' in n: continue
    if 'たねの隣り' in n: n='Caféたねの隣り（ぶどうのたね）'
    if 'Sumika' in n: n='サンデー・カフェ（Sumika Living）'
    n=re.sub(r'^&Myuu','&Myuu',n)
    o['addr']=o['addr'].replace('県/','県')
    for a0,b0 in (('高知県佐川町','高知県高岡郡佐川町'),('茨城県大洗町','茨城県東茨城郡大洗町'),('鹿児島県南大隅町','鹿児島県肝属郡南大隅町'),('高知県三原村','高知県幡多郡三原村'),('千葉県九十九里町','千葉県山武郡九十九里町')): o['addr']=o['addr'].replace(a0,b0)
    a=re.match(r'(..?.?県)(千葉市.{1,3}?区|福岡市.{1,3}?区|北九州市.{1,5}?区|広島市.{1,4}?区|[^\d]{1,4}?郡[^\d]{1,6}?[町村]|廿日市市|四日市市|[^\d]{1,6}?市)',o['addr'])
    if not a: bad.append((n,o['addr'])); continue
    k='ov'+hashlib.md5((o['cat']+o['url']+n).encode()).hexdigest()[:9]
    if k in keys: continue
    keys.add(k); L.append(dict(grp='カフェ・食べる',cat=o['cat'],name=n,addr=a.group(0),url=o['url'],lat=o['lat'],lon=o['lon'],key=k))
json.dump(L,open(B,'w'),ensure_ascii=False,indent=0)
A=L[n0:]; print('足した',len(A),'合計',len(L),collections.Counter(o['cat'] for o in A),'住所',bad); print(collections.Counter(o['addr'] for o in A)); print(len({o['url'].split('/')[2].replace('www.','') for o in A}),'サイト')
