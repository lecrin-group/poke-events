# -*- coding: utf-8 -*-
"""自治体の営業許可の一覧と、あやしい店（カフェ・スイーツ・お土産・バー）を照らし合わせる。

  python3 tools/licenses.py get    一覧（tools/licenses.json のURL）を tools/.lic/ に取る。robots.txt で断られた所・403 は取らない
  python3 tools/licenses.py        照らして tools/licenses_miss.json（一覧に名前が無い店）を作り直す

名前がある＝営業中の証拠。無い＝閉店の証拠にはならない（営業中の店でも4〜5割は名前が合わない）。
無い店から先に検索すると、閉店に当たりやすい（2026-12-24 は約4割）。
"""
import sys,json,re,glob,os,unicodedata,collections,datetime,pickle,csv,io,zipfile,urllib.request,urllib.parse as up,urllib.robotparser as rp,xml.etree.ElementTree as ET
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import link_check as K
HERE=os.path.dirname(os.path.abspath(__file__));DIR=HERE+'/.lic';UA='spotcheck/1.0'
def fetch():
    os.makedirs(DIR,exist_ok=True);R={}
    def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60).read()
    for fn,(n,u) in json.load(open(HERE+'/licenses.json',encoding='utf-8')).items():
        p=DIR+'/'+fn;h='https://'+up.urlsplit(u).netloc
        if os.path.exists(p): continue
        if h not in R:
            r=rp.RobotFileParser()
            try: r.parse(get(h+'/robots.txt').decode('utf-8','ignore').splitlines())
            except Exception as e:
                if getattr(e,'code',0) in(404,410): r.allow_all=True
                else: r.disallow_all=True
            R[h]=r
        if not R[h].can_fetch(UA,u): print('断られている',fn);continue
        try: b=get(u)
        except Exception as e:
            print('!!',fn,e)
            if getattr(e,'code',0) in(403,429): R[h].disallow_all=True
            continue
        open(p,'wb').write(b)
    p=DIR+'/11埼玉県_0.csv'
    if not os.path.exists(p):
        O=[];k=['施設_名称','所在地建物名付','業種名','有効開始年月日','有効終了年月日']
        for nme in('食品営業施設_新法_公開','食品営業施設_旧法_公開'):
            o=0
            while 1:
                q='https://services9.arcgis.com/n65w8AXGaYPTqFYI/arcgis/rest/services/'+up.quote(nme)+'/FeatureServer/0/query?'+up.urlencode(dict(where='1=1',outFields=','.join(k),returnGeometry='false',orderByFields='OBJECTID',resultOffset=o,resultRecordCount=1000,f='json'))
                f=json.loads(get(q)).get('features',[]);O+=[[(x['attributes'][a] or '').strip() for a in k] for x in f];o+=1000
                if len(f)<1000: break
        w=csv.writer(open(p,'w',encoding='utf-8'));w.writerow(['施設名称','施設所在地','業種','許可開始日','許可満了日']);w.writerows(O)
    if os.path.exists(DIR+'.pkl'): os.remove(DIR+'.pkl')
if sys.argv[1:]==['get']: fetch();sys.exit()
N='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
def xlsx(p):
    z=zipfile.ZipFile(p);ss=[]
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')): ss.append(''.join(t.text or '' for t in si.iter(N+'t') if True))
    for s in sorted(n for n in z.namelist() if re.match(r'xl/worksheets/sheet\d+\.xml',n)):
        for r in ET.fromstring(z.read(s)).iter(N+'row'):
            row={}
            for c in r.iter(N+'c'):
                k=re.match('[A-Z]+',c.get('r')).group();i=0
                for ch in k:i=i*26+ord(ch)-64
                v=c.find(N+'v');t=c.get('t')
                row[i-1]=(ss[int(v.text)] if t=='s' else v.text or '') if v is not None else ''.join(x.text or '' for x in c.iter(N+'t'))
            if row: yield [row.get(i,'') for i in range(max(row)+1)]
def rows(p):
    b=open(p,'rb').read()
    if b[:2]==b'PK': return list(xlsx(p))
    if b[:2] in(b'\xff\xfe',b'\xfe\xff'): t=b.decode('utf-16','replace')
    else:
        for e in('utf-8-sig','cp932','euc-jp'):
            try: t=b.decode(e);break
            except UnicodeDecodeError: pass
        else: t=b.decode('cp932','replace')
    return list(csv.reader(io.StringIO(t),delimiter='\t' if t[:500].count('\t')>5 else ','))
nf=lambda t:unicodedata.normalize('NFKC',t or '')
nm=lambda t:re.sub(r"[\W_]+","",nf(t).lower())
GEN=re.compile(r"cafe|café|coffee|カフェ|喫茶店?|珈琲店?|コーヒー|株式会社|有限会社|合同会社|\(株\)|\(有\)|洋菓子店?|和菓子店?|菓子店|製菓|ケーキ|パティスリー|patisserie|sweets|スイーツ|shop|店$|本店|支店|the ")
core=lambda t:nm(GEN.sub(' ',nf(t).lower()))
def day(x):
    x=nf(x).strip()
    if re.fullmatch(r'\d{5}(\.0)?',x): return (datetime.date(1899,12,30)+datetime.timedelta(int(float(x)))).isoformat()
    m=re.match(r"(?:(令和|平成|R|H)\s*(\d+|元)\s*[年./]|(\d{4})[/年.-])\s*(\d+)[/月.-]\s*(\d+)",x)
    if not m:return ''
    y=int(m[3]) if m[3] else {'令和':2018,'R':2018,'平成':1988,'H':1988}[m[1]]+(1 if m[2]=='元' else int(m[2]))
    return f"{y}-{int(m[4]):02d}-{int(m[5]):02d}"
def load():
    if os.path.exists(DIR+'.pkl'): return pickle.load(open(DIR+'.pkl','rb'))
    D=collections.defaultdict(list)
    for p in sorted(glob.glob(DIR+'/*')):
        k=os.path.basename(p).split('_')[0]; r=rows(p)
        hi=next((i for i,x in enumerate(r[:15]) if sum(bool(re.search('名|所在|住所|許可|番号',c)) for c in x)>=3),None)
        if hi is None: print('見出しなし',p);continue
        h=[nf(c).replace('\n','') for c in r[hi]]
        def f(pat,neg='カナ|英字|フリガナ|申請|営業者|法人|団体|ビル|方書|マンション|都道府県'):
            return [i for i,c in enumerate(h) if re.search(pat,c) and not re.search(neg,c)]
        ni=f('屋号|施設.?名称|営業所名|施設_名称|施設の名称')[:1]; hb=f('方書|ビル名|マンション|建物名','営業者|申請')[:1]
        ai=f('(施設|営業所).{0,3}(所在地|住所)|所在地_連結|所在地1|^市区町村\(','ビル|地方公共|都道府県|番地|町字')[:1]; 
        ex=[i for i,c in enumerate(h) if re.search('満了|有効期限|終期|終了|有効期間終',c) and '開始' not in c][:1]; cl=f('廃業(年月)?日|廃業届出日','x')[:1]; st=f('許可開始|始期|開始日|許可年月日|許可日|届出年月日|許可決定日|受付','初回|x')[:1]
        g=lambda x,i:x[i[0]] if i and i[0]<len(x) else ''
        for x in r[hi+1:]:
            n=g(x,ni)
            if n.strip(): D[k].append((n.strip(),g(x,hb),nf(g(x,ai)),day(g(x,st)),day(g(x,ex)),day(g(x,cl))))
        if not(ni and ai): print('列?',p,h)
    pickle.dump(dict(D),open(DIR+'.pkl','wb'));return D
TAMA='八王子市 町田市'.split()
def srcs(s):
    p,a=s['pref'],s['area'];c=re.sub(r'市.+区$','市',a);o=[]
    if p+c in D and p+c!='13多摩': o.append(p+c)
    if p=='13' and not a.endswith('区') and a not in TAMA:o.append('13多摩')
    for q,x in(('11','11埼玉県'),('24','24三重県'),('42','42長崎県'),('44','44大分県'),('43','43熊本県'),('19','19山梨県')):
        if p==q:o.append(x)
    return o
D=load() if os.path.isdir(DIR) else {}
today=datetime.date.today().isoformat()
IDX={}
def idx(k,area):
    if (k,area) in IDX:return IDX[k,area]
    city=re.sub(r'市.+区$','市',area);wide=k[2:]!=city
    w=area[len(city):] if city!=area else ''
    ex=set();cs=[]
    for n,h,ad,s0,e,c in D[k]:
        if c or (e and e<today) : continue
        if wide and area.split('郡')[-1] not in ad: continue
        if w and w not in ad: continue
        for t in(n,h):
            if t and nm(t): ex.add(nm(t)); cs.append((core(t),t,ad))
    IDX[k,area]=(ex,cs);return IDX[k,area]
def look(s):
    """営業中の証拠: ('一致'|'部分', source, 一覧の名前, 住所) / None=無い / ''=調べられない"""
    ks=srcs(s)
    if not ks:return ''
    n=nm(s['name']);e=nm(s.get('en',''));co=core(s['name']);ce=core(s.get('en',''))
    cl=None
    for k in ks:
        ex,cs=idx(k,s['area'])
        for c,t,ad in cs:
            if nm(t) in (n,e) : return('一致',k,t,ad)
            if co and len(co)>=2 and c==co: return('一致',k,t,ad)
        for c,t,ad in cs:
            for q in(co,ce):
                if len(q)>=4 and (q in c or (len(c)>=4 and c in q)): return('部分',k,t,ad)
    return None
if __name__=='__main__':
    if not D: sys.exit('先に python3 tools/licenses.py get')
    d=json.load(open(HERE+'/suspect.json',encoding='utf-8'))['suspect'];o={};c=collections.Counter()
    for s in K.spots():
        v=d.get(s['id'])
        if not v or v['pt']<2 or s['cat'] not in('カフェ・喫茶店','スイーツ','お土産・物産館','バー'):continue
        r=look(s)
        if r=='':continue
        c['ある' if r else '無い']+=1
        if r is None:o[s['id']]=[s['cat'],s['name'],s['area']]
    o=dict(sorted(o.items(),key=lambda x:(x[1][0],x[1][2],x[1][1])))
    open(HERE+'/licenses_miss.json','w',encoding='utf-8').write('{\n'+',\n'.join(json.dumps(k)+': '+json.dumps(v,ensure_ascii=False) for k,v in o.items())+'\n}\n')
    print(dict(c),collections.Counter(v[0] for v in o.values()))
