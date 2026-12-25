import json,re,ver,html
from concurrent.futures import ThreadPoolExecutor
D=json.load(open('soba.json')); O=[]
for o in D:
    m=re.search(r'住所[::]?\s*((?:北海道|東京都|京都府|大阪府|[一-龥]{2,3}県)\S+)',o['t']) or re.search(r'((?:北海道|東京都|京都府|大阪府|[一-龥]{2,3}県)[^\s]{2,8}[市町村区郡]\S*\d)',o['t'])
    O.append(dict(name=re.split(r'\s*[|｜]\s*',o['ti'])[0].strip(),addr=m.group(1) if m else '',url=(o['ex'] or [''])[0],ex=o['ex'],src=o['u']))
S=re.compile(r"(そば|蕎麦|ソバ)(打ち|うち|作り|づくり)")
def f(o):
    if not o['url']: return dict(o,r='サイト無し')
    try:
        p=ver.urllib.parse.urlsplit(o['url']); h0=p.scheme+'://'+p.netloc; rb=ver.robots(h0)
        if not all(rb.can_fetch(a,o['url']) for a in(ver.UA,'ClaudeBot')): return dict(o,r='robots')
        fu,h=ver.get(o['url']); t=ver.text(h); q=[]
        if not S.search(t):
            for a,x in re.findall(r'(?is)<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>',h):
                v=ver.urllib.parse.urljoin(fu,html.unescape(a)); x=ver.text(x)
                if ver.urllib.parse.urlsplit(v).netloc==ver.urllib.parse.urlsplit(fu).netloc and re.search('体験|そば|蕎麦|taiken|soba|施設',x+v) and v not in q: q.append(v)
            for v in q[:5]:
                try: t+=' '+ver.text(ver.get(v)[1])
                except Exception: pass
        m=S.search(t); cl=re.search(r'.{0,30}(閉店|閉館|廃業|営業を?終了|体験.{0,12}(休止|終了|中止)|(休止|終了|中止).{0,12}体験).{0,30}',t)
        return dict(o,r='あり' if m else '文字なし',s=t[max(0,m.start()-30):m.end()+50] if m else '',cl=cl.group(0) if cl else '',fresh=bool(re.search(r"(?<!\d)202[56](?!\d)|令和[78七八]年|(?<!\d)2027(?!\d)",t+h)),n=len(S.findall(t)))
    except Exception as e: return dict(o,r='開けない')
R=list(ThreadPoolExecutor(40).map(f,O)); json.dump(R,open('soba2.json','w'),ensure_ascii=False)
import collections; print(len(R),collections.Counter(o['r'] for o in R),'住所なし',sum(not o['addr'] for o in R)); [print(o) for o in R[:3]]
