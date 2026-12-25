import json,sys,re,ver,urllib.parse,time
from concurrent.futures import ThreadPoolExecutor
C=json.load(open('candB.json')); n=int(sys.argv[1]); C=[o for o in C if ver.zlib.crc32(urllib.parse.urlsplit(o['url']).netloc.encode())%6==n]
def f(o):
    try:
        p=urllib.parse.urlsplit(o['url']); rb=ver.robots(p.scheme+'://'+p.netloc)
        if not all(rb.can_fetch(a,o['url']) for a in(ver.UA,'ClaudeBot','Claude-User')): return o,'robots'
        fu,h=ver.get(o['url'],300000); t=ver.text(h)
        return o,('体験' if re.search(r'体験|教室|わんこそば|experience|workshop|cooking class|making class',t,re.I) else 'なし')
    except Exception as e: return o,'開けない'
with open(f'top{n}.jsonl','w') as w, ThreadPoolExecutor(48) as ex:
    for o,r in ex.map(f,C): w.write(json.dumps([r,o],ensure_ascii=False)+'\n')
