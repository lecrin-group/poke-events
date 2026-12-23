import sys; sys.path.insert(0,'.'); sys.argv=['x']
import ver,re,json,time,urllib.parse as u,html,threading
from concurrent.futures import ThreadPoolExecutor
# 県, 始めのページ, 一覧として続けて読むURL, 店のページのURL, 店のリンクの文字に要る言葉(大きい一覧だけ)
W=r'カフェ|cafe|café|珈琲|コーヒー|coffee|喫茶|茶房|茶屋|スイーツ|菓子|ケーキ|パティ|ジェラ|アイス|チョコ|ドーナツ|かき氷|だんご|団子|饅頭|まんじゅう|餅'
T=[
('11','https://koedo.or.jp/category/food/',r'koedo\.or\.jp/category/(food|shopping)/([^/?]+/)?(page/\d+/)?$',r'koedo\.or\.jp/(?!category|feature|faq|map|notice|contact|memberlist|school|products|transportation|feel|kawagoe/|privacy|about|event|tag|wp-|link|sitemap|en/|news)[^/?]+/$',None),
('11','https://kawagoe-ichibangai.com/store-cat/eat/',r'/store-cat/eat/page/\d+/$',r'/store/[^/]+/$',None),
('11','https://www.creamall.net/shops_eat_drink',r'/shops_(eat_drink|foods)(\?\S+)?$',r'/shops?/[^/?]+/?$|/shops?_?detail\S+$',None),
('43','https://www.kamitori.com/shop-information/',r'/shop-information/(page/\d+/|\?\S+)$',r'/shop-information/\d+/$',None),
('43','https://shimotoori.com/shop/',r'/shop/?\?(category=[\d,]+|page=\d+)\S*$|/shop/page/\d+/?\S*$',r'/shop/[^/?]+/?$',None),
('35','https://visit-hofu.jp/spot-cat/shop/',r'/spot-cat/shop/page/\d+/$',r'/spot/[^/]+/$',None),
('35','https://www.stca-kanko.or.jp/sightseeing/eat/',r'$^',r'/eat/(?!$)[^/]+/$',None),
('41','https://www.ogi-kankou.com/gourmet',r'/gourmet\?\S*page=?\S*$|/gourmet/page/\d+$',r'/gourmet/[^/?]+/?$',None),
('41','https://saga-kashima-kankou.com/gourmet',r'/gourmet(/page/\d+|\?\S+)$',r'/(gourmet|spot)/\d+$',None),
('42','https://himawari-kankou.jp/gourmet/',r'/gourmet/page/\d+/$',r'/gourmet/(?!page)[^/]+/$',None),
('42','https://www.hamanmachi.com/merchant/',r'/merchant/page/\d+/$',r'/merchant/\d+/$',None),
('45','https://ebino-kankou.com/shop',r'/shop(/page/\d+|\?\S+)/?$',r'/(shop|spot|spots)/(?!page)[^/?]+/?$',None),
('41','https://spa-u.net/facility/eat/',r'/facility/eat/(index_\d+\.php|[a-z]+/)$',r'/facility/\d+/\d+/(?!post-\d)[^/]+\.php$',None),
]
def run(t):
    p,seed,LR,DR,w=t; host='/'.join(seed.split('/')[:3]); rb=ver.robots(host); ok=lambda x:all(rb.can_fetch(a,x) for a in(ver.UA,'ClaudeBot','Claude-User'))
    q=[seed];qs={seed};D={};out=[];err=0
    while q and len(qs)<120 and err<6:
        x=q.pop(0)
        if not ok(x): continue
        try: fu,h=ver.get(x)
        except Exception as e: err+=1; continue
        finally: time.sleep(1)
        for a,b in re.findall(r'(?is)<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>',h):
            v=u.urljoin(fu,html.unescape(a).strip())
            if u.urlsplit(v).netloc.replace('www.','')!=u.urlsplit(host).netloc.replace('www.',''): continue
            tx=ver.text(b)+' '.join(re.findall(r'alt="([^"]*)"',b))
            if re.search(DR,v): D[v]=D.get(v,'')+' '+tx
            elif re.search(LR,v) and v not in qs: qs.add(v);q.append(v)
    L=[v for v,x in D.items() if not w or re.search(w,x,re.I)]
    for v in L[:420]:
        if err>12: break
        if not ok(v): continue
        try: fu,h=ver.get(v); out.append(dict(pref=p,url=v,seed=seed,link=D[v][:200],h=h))
        except Exception: err+=1
        time.sleep(1)
    json.dump(out,open('six/p2_%s_%s.json'%(p,u.urlsplit(seed).netloc),'w'),ensure_ascii=False)
    print(p,u.urlsplit(seed).netloc,'一覧',len(qs),'店のリンク',len(D),'選んだ',len(L),'読めた',len(out),'失敗',err,flush=True)
with ThreadPoolExecutor(29) as ex: list(ex.map(run,T))
