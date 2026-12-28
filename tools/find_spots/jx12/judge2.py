# 公式サイトの文章から「何の体験か」を決める
import json,glob,re,collections,unicodedata,sys
from themes import T
import judge as J
from judge import nk,dist
RX={g:re.compile(v[3],re.I) for g,v in T.items()}; NR={g:re.compile(v[2],re.I) for g,v in T.items()}
STOP=re.compile(r"体験(談|者|版|入学|入会|授業|入社|価値|レッスン)|(終了|中止|休止|受付停止|行って(い|お)りません|お休み)")
OFF=re.compile(r"(体験|教室|わんこそば)[^。]{0,30}(終了(しま|いた)|中止|休止|休業|行って(い|お)りません|受け付けて(い|お)りません|お休みして|見合わせ)")
def themes(t):
    out={}
    for g,r in RX.items():
        m=[x for x in r.finditer(t)]
        if m:
            s=[t[max(0,x.start()-35):x.end()+45] for x in m[:4]]
            out[g]=(len(m),s)
    return out
def load(pat): return [json.loads(l) for f in sorted(glob.glob(pat)) for l in open(f) if l.endswith('\n')]
if __name__=='__main__':
    R=load('ver?.jsonl')+load('verc?.jsonl')+load('verr?.jsonl'); st=collections.Counter(); NEW=[];OLD=[]
    J.CLOSED=re.compile(r"閉店(いた|致)?し(まし|ます)|閉店のお知らせ|閉業(いた|し)|閉園(いた|致)?し(まし|て)|閉館(いた|致)?し(まし|て)|廃業|ドメイン.{0,12}(売|取得|期限)|domain (is )?for sale|This domain|お名前\.com|オンラインカジノ|online casino|casino|slot|togel|ソープランド|デリバリーヘルス|風俗",re.I)
    for r in R:
        if not r['pages']: st['開けない']+=1; continue
        t=' '.join(p[1] for p in r['pages'])+' '+r.get('title','')
        th=themes(t)
        if not th: st['体験の言葉なし']+=1; continue
        off=OFF.findall(t) and OFF.search(t).group(0)
        if r['g']=='載':
            if J.CLOSED.search(t[:20000]): st['載:閉店の文']+=1; continue
            OLD.append(dict(r,pages=None,th=th,off=off)); st['載:体験あり']+=1; continue
        o,w=J.judge(r); st['新:'+w]+=1
        if o: NEW.append(dict(o,pages=None,th=th,off=off,t0=t[:1500],fresh=bool(re.search(r"(?<!\d)202[56](?!\d)|令和[78七八]年|R[78]\.\d|(?<!\d)2027(?!\d)",t))))
    json.dump(NEW,open('new.json','w'),ensure_ascii=False); json.dump(OLD,open('oldhit.json','w'),ensure_ascii=False)
    print(len(R),st); 
    for n,X in (('新',NEW),('載',OLD)): print(n,len(X),collections.Counter(g for o in X for g in o['th']).most_common())
