import sys,json,re,glob,urllib.request,urllib.parse,time,unicodedata,math
sys.path.insert(0,'t13'); exec(open('t13/brand_1_list.py').read())
nk=lambda t:re.sub(r"[\W_]+","",unicodedata.normalize("NFKC",t or "").lower())
dist=lambda a,b,c,d: math.hypot((a-c)*111000,(b-d)*111000*math.cos(math.radians(a)))
C={}
def geo(ad):
    if ad in C: return C[ad]
    q=urllib.parse.quote(ad); r=json.load(urllib.request.urlopen('https://msearch.gsi.go.jp/address-search/AddressSearch?q='+q,timeout=20)); time.sleep(.15)
    d=re.findall(r'\d+',unicodedata.normalize('NFKC',ad.split('区')[-1].split('市')[-1]))
    r=[x for x in r if x['properties']['title'][:3]==ad[:3]]
    C[ad]=(r[0]['geometry']['coordinates'][::-1],r[0]['properties']['title']) if r else (None,'')
    return C[ad]
FIX={RP:(35.6604,139.7292),AZ:(35.6608,139.7405)}
FIX.update({'東京都中央区銀座7-8-17':(35.669111,139.762561),'東京都千代田区内幸町1-1-1':(35.672128,139.758912)})
SBA={2003:'東京都渋谷区',1838:'東京都新宿区',1789:'長野県長野市',1889:'三重県伊勢市',1543:'沖縄県国頭郡本部町',2137:'福岡県北九州市門司区',624:'神奈川県鎌倉市',897:'富山県富山市',940:'兵庫県神戸市中央区',949:'兵庫県淡路市',962:'福岡県福岡市中央区',1058:'福岡県太宰府市',1138:'東京都世田谷区',1208:'島根県出雲市',1287:'鳥取県鳥取市',1302:'青森県弘前市',1354:'広島県廿日市市',1432:'兵庫県神戸市中央区',1441:'鹿児島県鹿児島市',1443:'京都府宇治市',1476:'京都府京都市東山区',1477:'山口県山口市',1514:'奈良県奈良市',1549:'北海道釧路市',1554:'埼玉県川越市',1565:'静岡県浜松市中央区',1569:'福井県越前市',1577:'愛媛県松山市',1592:'大阪府大阪市中央区'}
O=[]
for n,ad,u,c in L:
    u=re.sub(r'^AZ',' https://www.azabudai-hills.com/shop_list/',u).strip()+('.html' if u.startswith('AZ') else '')
    p,t=geo(ad); 
    if ad in FIX: p=FIX[ad]; t='公式/館の位置'
    O.append(dict(name=n,addr=ad,url=u,c=c,lat=p and p[0],lon=p and p[1],t=t))
for r in json.load(open('t13/sb.json')): O.append(dict(name=re.sub(r'\s+',' ',r['title'].split('｜')[0]),addr=SBA[r['id']],url=f"https://store.starbucks.co.jp/detail-{r['id']}/",c='c',lat=r['lat'],lon=r['lon'],t='公式'))
seen=set()
for o in O:
    if o['addr'] not in seen and not o['t'].startswith('公式'): seen.add(o['addr']); print(o['addr'],'→',o['t'],o['lat'],o['lon'])
E=[s for f in glob.glob('poke-events/spots/[0-9][0-9].json') for s in json.load(open(f))['spots']]
print('=== 似た名前が近くにある')
for o in O:
    if not o['lat']: print('位置なし',o['name']); continue
    a=nk(o['name']); o['near']=[]
    for s in E:
        if abs(s['lat']-o['lat'])<.006 and abs(s['lon']-o['lon'])<.007:
            b=nk(s['name']); e=nk(s.get('en',''))
            if len(b)>1 and (b in a or a in b or (len(e)>3 and (e in a or a in e))): o['near'].append((s['name'],s['cat'],s['id'][:12],round(dist(o['lat'],o['lon'],s['lat'],s['lon']))))
    if o['near']: print(o['name'],'⇔',o['near'])
json.dump(O,open('t13/new2.json','w'),ensure_ascii=False,indent=0); print(len(O))
