import sys; ARG=sys.argv[1:]; sys.argv=sys.argv[:1]
# 海外向けの紹介記事から、外の公式サイトへのリンクだけを集める（記事の文は残さない）
import re,json,urllib.parse,html,ver,collections
from concurrent.futures import ThreadPoolExecutor
A=open(ARG[0]).read().split()
NG=re.compile(r"facebook|instagram|twitter|x\.com|youtu|google|goo\.gl|pinterest|line\.me|tiktok|apple\.com|amazon|rakuten|viator|getyourguide|klook|byfood|cookly|airbnb|veltra|booking\.com|agoda|expedia|trip\.com|tripadvisor|kkday|activityjapan|asoview|jalan|hotels|linkedin|whatsapp|t\.me|substack|gravatar|wordpress|wp\.com|cloudflare|typekit|doubleclick|jnto|japan\.travel|gotokyo|timeout|tokyocheapo|cheapo|nippon\.com|tsunagu|matcha-jp|jw-web|livejapan|japan-guide|metro\.tokyo|headout|magical-trip|jrpass|japan-rail|wikipedia|flickr|unsplash|skyscanner|awin|shareasale|tp\.st|stay22|sharethis|threads|reddit|cdn|fonts|schema\.org|metropolis|weekender|justonecookbook|reuters|bbc|mlit|amzn|bit\.ly|jdoqocy|anrdoezrs|dpbolvw|tkqlhce|kqzyfj",re.I)
def f(u):
    h='/'.join(u.split('/')[:3])
    try:
        rb=ver.robots(h)
        if not all(rb.can_fetch(a,u) for a in(ver.UA,'ClaudeBot','Claude-User')): return u,'断り',[]
        fu,t=ver.get(u,3000000)
    except Exception as e: return u,repr(e)[:50],[]
    own=urllib.parse.urlsplit(fu).netloc.replace('www.','')
    L=[html.unescape(x) for x in re.findall(r'href=["\'](https?://[^"\'#]+)',t)]
    return u,'ok',[x for x in dict.fromkeys(L) if own not in x and not NG.search(urllib.parse.urlsplit(x).netloc) ]
S=collections.OrderedDict()
with ThreadPoolExecutor(12) as x:
    for u,s,L in x.map(f,A):
        print(s,len(L),u)
        for l in L: S.setdefault(urllib.parse.urlsplit(l).netloc.replace('www.',''),l.split('?')[0])
old={l.split('/')[2].replace('www.','') for l in [x for f in ('u1.txt','u2.txt','u3.txt','u4.txt') for x in open(f)] if l.strip()}
N=[v for k,v in S.items() if k not in old]; open(ARG[1],'w').write('\n'.join(N)); print(len(N)); 
