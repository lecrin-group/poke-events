import json,glob,re,html,sys,collections
sys.path.insert(0,'.'); sys.argv=['x']
import ver
P={'45':'宮崎県','42':'長崎県','11':'埼玉県','35':'山口県','41':'佐賀県','43':'熊本県'}
R=[]
for f in glob.glob('six/p_*.json')+glob.glob('six/p2_*.json'):
    L=json.load(open(f)); 
    for r in L:
        h=r['h']; t=ver.text(h); ti=re.search(r'(?is)<title[^>]*>(.*?)</title>',h); ti=re.sub(r'\s+',' ',html.unescape(ti.group(1))).strip() if ti else ''
        h1=[ver.text(x).strip() for x in re.findall(r'(?is)<h[12][^>]*>(.*?)</h[12]>',h)]
        R.append(dict(pref=r['pref'],url=r['url'],title=ti,h=[x for x in h1 if x][:4],t=t,link=r['link']))
json.dump(R,open('six/ext.json','w'),ensure_ascii=False)
c=collections.defaultdict(list)
for r in R:c[r['url'].split('/')[2]].append(r)
for k,v in c.items():
    r=v[len(v)//2]; m=re.search(r'(〒\s?\d{3}-?\d{4}|住所|所在地).{0,60}',r['t'])
    print('##',k,len(v),r['url'][-50:],'|',r['title'][:70],'|',r['h'],'|',m and m.group(0),'|',r['link'][:80])
