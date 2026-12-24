import json,re,hashlib,collections
B='poke-events/tools/site_spots.json'; L=json.load(open(B)); keys={o['key'] for o in L}; n0=len(L); bad=[]
for o in json.load(open('t13/final.json')):
    n=o['name']
    o['addr']=re.sub(r'^(北海道|.{2,3}県)/',r'\1',o['addr'])
    o['addr']=o['addr'].replace('北海道余市町','北海道余市郡余市町').replace('北海道余市郡余市郡','北海道余市郡')
    for a0,b0 in (('熊本県高森町','熊本県阿蘇郡高森町'),('埼玉県小鹿野町','埼玉県秩父郡小鹿野町'),('長崎県小値賀町','長崎県北松浦郡小値賀町'),('埼玉県上里町','埼玉県児玉郡上里町'),('佐賀県有田町','佐賀県西松浦郡有田町'),('熊本県南阿蘇村','熊本県阿蘇郡南阿蘇村'),('熊本県小国町','熊本県阿蘇郡小国町'),('熊本県南小国町','熊本県阿蘇郡南小国町'),('神奈川県寒川町','神奈川県高座郡寒川町'),('神奈川県箱根町','神奈川県足柄下郡箱根町'),('島根県隠岐の島町','島根県隠岐郡隠岐の島町'),('北海道ニセコ町','北海道虻田郡ニセコ町'),('岩手県紫波町','岩手県紫波郡紫波町'),('北海道幕別町','北海道中川郡幕別町'),('北海道音更町','北海道河東郡音更町'),('岩手県大槌町','岩手県上閉伊郡大槌町'),('群馬県中之条町','群馬県吾妻郡中之条町')): o['addr']=o['addr'].replace(a0,b0)
    a=re.match(r'(北海道|..?.?県)(余市郡余市町|(?:さいたま|熊本)市.{1,3}?区|(?:横浜|川崎|相模原|新潟|札幌|千葉)市.{1,4}?区|千葉市.{1,3}?区|福岡市.{1,3}?区|北九州市.{1,5}?区|広島市.{1,4}?区|[^\d]{1,4}?郡[^\d]{1,6}?[町村]|廿日市市|四日市市|[^\d]{1,6}?市)',o['addr'])
    if not a: bad.append((n,o['addr'])); continue
    k='ov'+hashlib.md5((o['cat']+o['url']+n).encode()).hexdigest()[:9]
    if k in keys: continue
    keys.add(k); L.append(dict(grp='カフェ・食べる',cat=o['cat'],name=n,addr=a.group(0),url=o['url'],lat=o['lat'],lon=o['lon'],key=k))
json.dump(L,open(B,'w'),ensure_ascii=False,indent=0)
A=L[n0:]; print('足した',len(A),'合計',len(L),collections.Counter(o['cat'] for o in A),'住所',bad); print(collections.Counter(o['addr'] for o in A)); print(len({o['url'].split('/')[2].replace('www.','') for o in A}),'サイト')
