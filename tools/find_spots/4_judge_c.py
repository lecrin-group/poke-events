import json,re,glob,math,collections,unicodedata,urllib.parse
nk=lambda t:re.sub(r"[\W_]+","",unicodedata.normalize("NFKC",t or "").lower())
def dist(a,b,c,d): return math.hypot((a-c)*111000,(b-d)*111000*math.cos(math.radians(a)))
PR="北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県 鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県 福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県".split()
S=[]
for f in glob.glob('poke-events/spots/[0-9][0-9].json'): S+=json.load(open(f))['spots']
for x in json.load(open('site_spots.json')): S.append(dict(x,pref='%02d'%(next(i for i,p in enumerate(PR) if x['addr'].startswith(p))+1),area=x['addr'][len(next(p for p in PR if x['addr'].startswith(p))):]))
G=collections.defaultdict(list)
for s in S: G[(round(s['lat'],2),round(s['lon'],2))].append(s)
def near(la,ln,k=1): return [s for i in range(-k,k+1) for j in range(-k,k+1) for s in G.get((round(round(la,2)+i*.01,2),round(round(ln,2)+j*.01,2)),[])]
CLOSED=re.compile(r"閉店(いた|致)?し(まし|ます)|閉店のお知らせ|閉業(いた|し)|営業(を|は)?終了(いた|致)?し(まし|て)|閉園(いた|致)?し(まし|て)|閉館(いた|致)?し(まし|て)|廃業|ドメイン.{0,12}(売|取得|期限)|domain (is )?for sale|This domain|お名前\.com|準備中です。?$|オンラインカジノ|online casino|ソープランド|デリバリーヘルス|風俗")
def judge(r):
    P=r['pages']
    if not P: return None,'開けない'
    t=' '.join(p[1] for p in P); ti=r.get('title','')
    if len(t)<80: return None,'文字が無い'
    if CLOSED.search(t[:20000]): return None,'閉店・乗っ取りの疑い'
    if not re.search(r['need'],t+ti,re.I): return None,'ジャンルの言葉が無い'
    L=near(r['lat'],r['lon'],2)
    if not L: return None,'場所不明'
    s=min(L,key=lambda s:dist(r['lat'],r['lon'],s['lat'],s['lon'])); pref=PR[int(s['pref'])-1]
    areas={x['area'] for x in sorted(L,key=lambda s:dist(r['lat'],r['lon'],s['lat'],s['lon']))[:12]}
    # 公式ページの住所：地図の点と同じ市区町村で始まる住所
    t2=re.sub(r"[‐‑‒–—―−－ー](?=\d)","-",t); best=None
    for ar in areas:
        core=re.sub(r"^.+?[郡市](?=.+[区町村]$)","",ar) or ar
        m=re.search("(?:"+pref+r")?\s*(?:[^\s\d、。]{0,8}?)"+re.escape(core)+r"\s?[^\s、。,，()|]{1,24}?\d[\d\-番地号丁目の]*",t2)
        if m: best=(ar,m.group(0)); break
    if not best: return None,'同じ市の住所が無い'
    od=re.findall(r"\d+",unicodedata.normalize("NFKC",r['ad'] or '')); pd=re.findall(r"\d+",best[1])
    same=bool(od) and od[0] in re.findall(r"\d+",' '.join(re.findall(re.escape(re.sub(r"^.+?[郡市](?=.+[区町村]$)","",best[0]))+r".{0,45}",t2)))
    nm=nk(r['name']); core=[nk(x) for x in re.split(r"[\s・/|()（）\-~「」『』]+",r['name']) if len(nk(x))>=2]
    nt=nk(t+ti); named=nm in nt or any(x in nt for x in core if not re.search(r['need'],x,re.I))
    if not r.get('tel') and not (same and named): return None,'電話も番地も合わない'
    if not named: return None,'名前が無い'
    a=re.sub(r"^.*?(?="+re.escape(best[0])+")","",best[1]); 
    if best[0] not in a: a=best[0]+a.split(re.sub(r"^.+?[郡市](?=.+[区町村]$)","",best[0]),1)[-1]
    return dict(r,pref=pref,area=best[0],addr=pref+re.sub(r"\s","",a)),'OK'
if __name__=='__main__':
    R=[json.loads(l) for f in glob.glob('vc?.jsonl')+glob.glob('vr0.jsonl') for l in open(f) if l.endswith('\n')]
    ok=[];st=collections.Counter();gs=collections.defaultdict(collections.Counter)
    for r in R:
        o,w=judge(r); st[w]+=1; gs[r['g']][w]+=1
        if o: ok.append(o)
    json.dump(ok,open('okc.json','w'),ensure_ascii=False)
    print(len(R),st)
    for g,c in sorted(gs.items()): print(g,sum(c.values()),dict(c.most_common(4)))
