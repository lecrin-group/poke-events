import json,glob,re,html,sys,collections,unicodedata
D0='.'; sys.path.insert(0,D0); sys.argv=['x']; import ver
src=open('six/pick.py').read()
for v in('CAFE','SW','NG','CH','GEN'): exec(re.search(r'^%s=.*$'%v,src,re.M).group(0))
NG+=r'|クラブ$|キャバ|道の駅|農園|産直|物産|市場$|酒場|ビール|ブルワリー|ワイナリー|バーガー|パン$|ベーカリー$|スーパー|ドライブイン|観光案内|ふるさと館|まるごと|美術館$|博物館$|商工会|協会|弁当|仕出|寿し|焼き肉|そば処|海の家|キャンプ|ドラッグ|薬局|生花|写真|美容|整体|歯科|クリニック|不動産|学習|保険'
CH+=r'|サザコーヒー|スターバック|ヴィドフランス|ミスター|丸亀|ローソン|セブン|ファミリーマート|コージーコーナー|椿屋|カフェ・ド・クリエ|ベックス|エクセルシオール|珈琲所|ミスターデ|千疋屋|ゴディバ|リンツ|BLUE SEAL|ブルーシール|コールドストーン|銀だこ|サブウェイ|いきなり'
P={'42':'長崎県','11':'埼玉県','43':'熊本県','45':'宮崎県','41':'佐賀県','35':'山口県','39':'高知県','44':'大分県'}
AD=r'((?:%s)?\s?(?:[^\s\d、。]{1,4}郡\s)?[^\s\d、。:：()（）「」]{1,5}(?:市|郡|町|村)\s?[^\s、。]{0,22}?\s?\d[\d\-－−‐ー―番地丁目の号]*)'
clean=lambda x:re.sub(r'\s+',' ',unicodedata.normalize('NFKC',html.unescape(x))).strip(' 　・|｜-–:：>»«【】')
C={};st=collections.Counter();log=collections.defaultdict(list);per=collections.Counter()
CLOSE=r'閉店(し|いた|の|致|と)|閉業|休業中|営業(を)?終了(し|いた|と)|廃業|【閉店】|当面の間|長期休業|閉店\s*$'
def add(p,url,n,a,t,cat,link=''):
    pf=P[p]; n=clean(re.sub(r'もっと見る|詳細を見る|詳しくはこちら|NEW!?','',n))
    if not n or len(n)>42 or re.fullmatch(r'[\d\W]+',n) or re.match(GEN,n,re.I): st['名前なし']+=1; return
    if re.search(NG,n) or re.search(CH,n,re.I): st['ほかの店・チェーン']+=1; log['NG'].append(n); return
    if re.search(CLOSE,n+' '+t): st['閉店・休業']+=1; log['閉店'].append(n); return
    a=re.sub(r'\s','',a)
    if re.match('(北海道|東京都|京都府|大阪府|.{2,3}県)',a) and pf not in a: st['ほかの県']+=1; return
    a=a[a.find(pf):] if pf in a else pf+a
    tel=re.search(r'0\d{1,4}[-(－]\d{1,4}[-)－]\d{3,4}',unicodedata.normalize('NFKC',t))
    k=(p,re.sub(r'\W','',n).lower())
    if k not in C: C[k]=dict(pref=p,cat=cat,name=n,addr=a,url=url,sure=bool(re.search(CAFE+'|'+SW,n,re.I)),tel=tel.group(0) if tel else '',link=link[:120]); per[url.split('/')[2]]+=1
def cat_of(n,tag,lab=''):
    if re.search(CAFE,n,re.I): return 'カフェ・喫茶店'
    if re.search(SW,n,re.I): return 'スイーツ'
    if re.search(CAFE,lab,re.I): return 'カフェ・喫茶店'
    if re.search(SW,lab,re.I): return 'スイーツ'
    return ('スイーツ' if tag==2 else 'カフェ・喫茶店') if tag else None
H={}
for f in glob.glob('t13/d2/*.json')+glob.glob('t13/d3/*.json'):
    for r in json.load(open(f)): H[r['url']]=r
by=collections.defaultdict(list)
for r in H.values(): by[r['url'].split('/')[2]].append(r)
for host,R in by.items():
    hs=lambda r:[clean(ver.text(x)) for x in re.findall(r'(?is)<h[1-4][^>]*>(.*?)</h[1-4]>',r['h'])]
    f=collections.Counter(x for r in R for x in set(hs(r))); lim=max(2,len(R)*.2)
    for r in R:
        p=r['pref']; ad=AD%P[p]; tag=r['tag']
        if r.get('multi'):
            B=re.split(r'(?is)(<(?:h[2-6]|dt|strong|b|th|p class="(?:name|ttl|title|shop)[^"]*")[^>]*>.*?</(?:h[2-6]|dt|strong|b|th|p)>)',r['h']); cur=''
            for x in B:
                if re.match(r'(?is)<(h[2-6]|dt|strong|b|th|p)',x):
                    y=clean(ver.text(x))
                    if y and not re.match(r'(住所|所在地|電話|TEL|営業|定休|アクセス|駐車|URL|HP|料金|備考|時間|席|MAP|ホームページ|詳細)',y,re.I): cur=y
                    continue
                t=ver.text(x); m=re.search(r'(?:住所|所在地|〒\s?\d{3}-?\d{4}|^|\s)[:：\s]*(?:〒?\s?\d{3}-?\d{4})?\s*'+ad,t[:500])
                if m and cur:
                    c=cat_of(cur,tag)
                    if c: add(p,r['url'],cur,m.group(1),t[:500],c)
                    cur=''
            continue
        t=ver.text(r['h']); m=re.search(r'(?:住\s*所|所在地|場\s*所|アクセス|〒\s?\d{3}-?\d{4})\s*[:：]?\s*(?:〒?\s?\d{3}-?\d{4})?\s*'+ad,t)
        if not m and 'visit-hofu' in host: m=re.search(r'基本情報.{0,120}?(山口県防府市[^\s、。]{0,22}?\d[\d\-－−‐ー―番地丁目の号]*)',t)   # 住所の見出しが無いサイト
        ti=re.search(r'(?is)<title[^>]*>(.*?)</title>',r['h']); ti=clean(ti.group(1)) if ti else ''
        parts=[clean(x) for x in re.split(r'\s*[|｜»«<]\s*|\s+[-–—:]\s+|\s*【',ti)]
        cand=[x for x in hs(r) if x and f[x]<=lim]; both=[x for x in parts if any(x==y for y in cand)]
        n=next((x for x in both+parts[:1]+cand if x and len(x)<=42 and not re.match(GEN,x,re.I)),'')
        if not m: st['住所なし']+=1; log['住所なし'].append(host); continue
        L=re.search(r'(?:ジャンル|カテゴリー?|種別|業種|タイプ)\s*[:：]?\s*(.{0,30})',t[max(0,m.start()-700):m.end()+500])
        c=cat_of(n,tag,L.group(1) if L else '')
        if not c: st['カフェでない']+=1; continue
        add(p,r['url'],n,m.group(1),t[max(0,m.start()-300):m.end()+260],c,r['link'])
json.dump(list(C.values()),open('t13/cand.json','w'),ensure_ascii=False,indent=0)
print(len(H),dict(st),len(C),collections.Counter(P[k[0]] for k in C)); print(per.most_common(70)); print('住所なし',collections.Counter(log['住所なし']).most_common(25)); print('NG',log['NG'][:60]); print('閉店',log['閉店'][:30])
