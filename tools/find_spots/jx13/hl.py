import json,re,glob
import duckdb
h=json.load(open('hold.json')); A=json.load(open('acc.json'))
X=[178,182,172,198,204,206,208,211,212,48,5]   # 今回の検索で2025年末〜2026年の証拠が出た所
DR={87,102,117,210,213,216,217,44}
I=sorted((set(A)|set(X))-DR)
c=duckdb.connect('ov.db',read_only=True)
dom=lambda u:re.sub(r'^https?://(www\.)?','',u).split('/')[0].lower()
rows=c.execute("select name,cat,cast(websites as varchar),cast(phones as varchar),cast(addresses as varchar),lat,lng from p where websites is not null").fetchall()
from collections import defaultdict
W=defaultdict(list)
D={dom(h[i]['url']) for i in I}
for r in rows:
    for w in re.findall(r'https?://[^\s\'",\]]+',r[2] or ''):
        if dom(w) in D: W[dom(w)].append(r)
dh={}
for f in glob.glob('dh?.json'):
    for o in json.load(open(f)): dh[o['name']]=o
out=[]
for i in I:
    o=h[i]; L=W[dom(o['url'])]; b=[r for r in L if r[0]==o['name']] or [r for r in L if re.sub(r'\s+','',r[0])[:6]==re.sub(r'\s+','',o['name'])[:6]] or L
    d=dh.get(o['name'],{}); z=re.findall(r'(?:〒\s*\d{3}-?\d{4}\s*)?((?:北海道|東京都|京都府|大阪府|[一-龥]{2,3}県)[^\s、。]{3,34}\d)',d.get('top','') or '')
    out.append(dict(i=i,**o,lat=b[0][5] if b else None,lon=b[0][6] if b else None))
    print(i,o['cat'][:6],o['name'][:28],'|',o['addr'],'|',(b[0][4][:110] if b else '★位置なし'),'|',z[:1],'|',(d.get('title') or '')[:40],'|',re.findall(r'.{0,12}(?:閉店|閉館|休業|廃業|終了|募集停止|移転).{0,14}',d.get('top','') or '')[:2] or '')
json.dump(out,open('acc2.json','w'),ensure_ascii=False)
