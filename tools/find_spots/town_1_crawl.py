import sys; sys.path.insert(0,'.'); sys.argv=['x']
import ver,re,json,time,urllib.parse as u,html,threading
from concurrent.futures import ThreadPoolExecutor
# 県, 始めのページ, 一覧として続けて読むURL, 店のページのURL, 店のリンクの文字に要る言葉(大きい一覧だけ)
W=r'カフェ|cafe|café|珈琲|コーヒー|coffee|喫茶|茶房|茶屋|スイーツ|菓子|ケーキ|パティ|ジェラ|アイス|チョコ|ドーナツ|かき氷|だんご|団子|饅頭|まんじゅう|餅'
T=[
('45','https://www.kankou-nichinan.jp/tourism/gourmet/',r'/tourism/gourmet/page/\d+/$',r'/tourisms/\d+/$',None),
('45','https://nobekan.jp/grumet/',r'/grumet/\?m=16&n=\d+$|/grumet/\?m=\d+&n=\d+$',r'/grumet/index\.php\?p=\d+$',None),
('45','https://hyuga.or.jp/app/foods',r'$^',r'/app/foods/view/\d+$',None),
('45','https://takachiho-kanko.info/gourmet/',r'$^',r'/gourmet/\d+/$',None),
('45','https://www.saito-kanko.jp/tourism_cat/gourmet/',r'/tourism_cat/gourmet/\?paged=\d+$',r'/members/[^/]+/$',None),
('45','https://www.miyazaki-city.tourism.or.jp/spot',r'/spot\?st=acs&vw=tile&page=\d+$',r'/spot/\d+$',W),
('42','https://www.at-nagasaki.jp/spot',r'/spot\?[^#]*page=\d+$',r'/spot/\d+$',W),
('42','https://www.sasebo99.com/spot',r'/spot\?st=acs&vw=tile&page=\d+$',r'/spot/\d+$',W),
('42','https://goto.nagasaki-tabinet.com/spot',r'/spot\?[^#]*page=\d+$',r'/spot/\d+$',W),
('42','https://www.ikikankou.com/spot',r'/spot\?st=acs&vw=tile&page=\d+$',r'/spot/\d+$',W),
('42','https://shimabaraonsen.com/guide-category/gourmet',r'/guide-category/gourmet/page/\d+$',r'/guide/[^/?]+/?$',None),
('42','https://www.isahaya-kankou.com/search?o=6',r'/search\?o=6&[^#]*p=\d+$',r'/spot/?\?mid=\d+$',None),
('42','https://www.hirado-net.com/purpose/gourmet.php',r'/purpose/list\.php\?c=\d+$',r'/(user/kaiin/[^/]+/|purpose/detail\.php\?\S+)$',None),
('42','https://www.hamanmachi.com/merchant_cate/gourmet/',r'/merchant_cate/gourmet/page/\d+/$',r'/merchant/\d+/$',None),
('11','https://chocotabi-saitama.jp/gourmet/',r'/gourmet/page/\d+/$',r'/gourmet/\d+/$',None),
('11','https://koedo.or.jp/category/food/',r'/category/(food|shopping)/[^?]+$',r'/spot/[^/?]+/?$|/shop/[^/?]+/?$',None),
('11','https://www.koshigaya-sightseeing.jp/information/food/',r'$^',r'/information/food/[^/]+/$',None),
('11','https://www.honjo-kanko.jp/gourmet/',r'/gourmet/page/\d+/$|/gourmet/category/[^/]+/$',r'/gourmet/(?!category|page)[^/]+/[^/]+/$',None),
('11','https://www.pref.saitama.lg.jp/saitama-wassyoi/buy/support/genre06.html',r'$^',r'/support/\d+\.html$',None),
('35','https://yamaguchi-tourism.jp/spot',r'/spot/index_\d+_2_____0___________\.html$',r'/spot/detail_\d+\.html$',W),
('35','https://www.hagishi.com/gourmet/',r'/search/list\.php\?c0=2&c1=\d+(&\S*)?$',r'/search/detail\.php\?d=\d+$',None),
('35','https://ube-kankou.or.jp/eat/',r'/eat/[a-z]+/$',r'/eat/[a-z]+/[^/]+\.html$',None),
('35','https://nanavi.jp/gourmet/genre/cafe/',r'/gourmet/genre/cafe/page/\d+/$',r'/gourmet/(?!genre)[^/]+/$',None),
('41','https://www.karatsu-kankou.jp/gourmet/index/is_search:1/s_genre:5',r'/gourmet/index/(is_search:1/)?s_genre:[59](/[^?]*)?$',r'/gourmet/detail/\d+/\w+$',None),
('41','https://www.takeo-kk.net/gourmet/',r'/gourmet/index\w*\.php$',r'/gourmet/\d+\.php$',None),
('41','https://spa-u.net/facility/eat/',r'/facility/eat/(index_\d+\.php|[a-z]+/)$',r'/facility/\d+/\d+/post-\d+\.php$',None),
('41','https://www.arita.jp/gourmet/',r'$^',r'/gourmet/\w+\.html$',None),
('43','https://www.asocity-kanko.jp/gourmet/',r'$^',r'/gourmet/[^/]+/$',None),
('43','https://www.t-island.jp/spot/category/eat',r'/spot/category/eat/page/\d+$',r'/spot/\d+$',None),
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
    json.dump(out,open('six/p_%s_%s.json'%(p,u.urlsplit(seed).netloc),'w'),ensure_ascii=False)
    print(p,u.urlsplit(seed).netloc,'一覧',len(qs),'店のリンク',len(D),'選んだ',len(L),'読めた',len(out),'失敗',err,flush=True)
with ThreadPoolExecutor(29) as ex: list(ex.map(run,T))
