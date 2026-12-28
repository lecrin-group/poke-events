# 1か所ずつ、もう少し深く見る：2025年より後の更新・体験の文・番地
import json,re,html,urllib.parse,unicodedata,sys
a0=sys.argv[1:]; sys.argv=sys.argv[:1]
import ver
from concurrent.futures import ThreadPoolExecutor
import judge as J
from judge2 import themes,OFF,load
P=json.load(open('pick.json'))
DF={0,2,8,23,30,39,43,59,89,90,110,114,119,129,130,137,138,139,142,144,148,161,166,172,177,185,189,194,201,202,203,204,205,209,213,225,237,238,256,259,279,281,282,287,292,297,302,306,311,315,319,322,325,328,335,337,338,349,351,356,362,369,375,395,396,400,403,405,406,407,408,409,425,428,434,468,471,474,477,486,498,507,
 54,124,143,158,183,193,218,222,228,234,241,254,255,277,300,316,332,343,344,352,365,370,371,376,380,387,391,398,401,410,445,501,504}
X=[]
for i,o in enumerate(P):
    if i not in DF: X.append(dict(o,i=i))
NB=re.compile("アロマ|キャンドルナイト|mic21|CODE|Studio Lopez|Kids' Leather|余湖|新妻|ベルウッド|あさがね|ベーグル|四季彩菜|アイスミルク|堀井|風神窯|多田焼|桜谷窯|stemkin|輪島塗|実行委員|ホテル|旅館|民宿|ペンション|学校|大学|整|美容|協会|市役所|道の駅")
R={ (r['name'],r['url']):r for r in load('ver?.jsonl') if r['pages']}
from themes import T
import pick0 as pk
for x in json.load(open('noaddr.json')):
    if not(x[2] and x[3]) or NB.search(x[4]): continue
    r=R[(x[4],x[5])]; L=J.near(r['lat'],r['lon'],2)
    if not L: continue
    s=min(L,key=lambda s:J.dist(r['lat'],r['lon'],s['lat'],s['lon']))
    cat=T[x[0]][0]
    X.append(dict(i='n',grp=pk.CATG[cat],cat=cat,name=pk.clean(r['name']),addr=J.PR[int(s['pref'])-1]+s['area'],url=r['url'],lat=round(r['lat'],5),lon=round(r['lon'],5),main=x[0],fresh=False,title=r.get('title',''),ad=r['ad'],tel=[re.sub(r'\D','',re.sub(r'^\+81','0',p)) for p in r['ph']]))
print(len(X))
Y=re.compile(r"(?<![\d-])202[5-7](?!\d)|令和\s?[789八九七]\s?年|R[789]\.\d")
def f(o):
    u=o['url']; h='/'.join(u.split('/')[:3]); out=dict(o)
    try:
        rb=ver.robots(h); ok=lambda x: all(rb.can_fetch(a,x) for a in(ver.UA,'ClaudeBot','Claude-User'))
        if not ok(u): return dict(out,st='断り')
        fu,t=ver.get(u,1500000); Pg=[t]; ho=urllib.parse.urlsplit(fu).netloc
        A=re.findall(r'(?is)<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>',t); Q=[]
        for a,x in A:
            v=urllib.parse.urljoin(fu,html.unescape(a)); x=ver.text(x)
            if urllib.parse.urlsplit(v).netloc!=ho or re.search(r'\.(jpg|png|pdf|gif)$',v,re.I): continue
            s=4 if re.search('体験|taiken|experience|plan|menu|料金|tour|ツアー|school|スクール',x+v,re.I) else 3 if re.search('news|お知らせ|blog|ブログ|新着|info',x+v,re.I) else 2 if re.search('access|アクセス|会社|概要|about|contact',x+v,re.I) else 0
            if s: Q.append((s,v))
        pick=[]
        for k in(3,4,2): pick+=list(dict.fromkeys(v for s,v in Q if s==k and v!=fu))[:3]
        for v in dict.fromkeys(pick):
            if ok(v):
                try: Pg.append(ver.get(v,900000)[1])
                except Exception: pass
        T_=' '.join(ver.text(p) for p in Pg); raw=' '.join(Pg)
        th=themes(T_).get(o['main'])
        y=Y.findall(T_); lm=[]
        if not y:
            lm=re.findall(r'(?:modified_time|published_time|datePublished|dateModified|datetime)[^>]{0,30}?(202[5-7]-\d\d)',raw)
            if not lm:
                try: lm=re.findall(r'<lastmod>(202[5-7]-\d\d)',ver.get(h+'/sitemap.xml',300000)[1])
                except Exception: pass
        n=re.findall(r'\d+',unicodedata.normalize('NFKC',o.get('ad') or ''))
        num=bool(n) and bool(re.search(r'(?<!\d)'+r'\D{1,4}'.join(n[-3:] if len(n)>1 else n)+r'(?!\d)',T_)); num=num or bool(len(n)>1 and re.search(r'(?<!\d)'+n[0]+r'\D{1,4}'+n[1]+r'(?!\d)',T_))
        of=OFF.search(T_)
        return dict(out,st='ok',y=max(y) if y else (max(lm)+'*' if lm else ''),k=th[0] if th else 0,s2=(th[1][0] if th else ''),tk=bool(re.search(r'体験|初心者|手ぶら|ツアー|レンタル|ビギナー|初めて|はじめて',T_)),num=num,off=of.group(0)[:50] if of else '',cl=bool(J.CLOSED.search(T_[:30000])))
    except Exception as e: return dict(out,st=repr(e)[:50])
if __name__=='__main__':
    sh,N=int(a0[0]),int(a0[1])
    with ThreadPoolExecutor(16) as x: Z=list(x.map(f,X[sh::N]))
    json.dump(Z,open(f'deep{sh}.json','w'),ensure_ascii=False)
