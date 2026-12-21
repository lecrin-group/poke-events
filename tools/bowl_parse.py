# bowl_parse.py — 日本ボウリング場協会「全国加盟ボウリング場」の地域別PDF（https://bowling.or.jp/bowling-alley/index.html）から名前と住所を読む
# 2026-12-22 ナギサ「読んでいいよ」。手順：PDF を bpaj/<地域>.pdf に置き、swiftc tools/pdfchars.swift -o pdfchars で作った道具で
#   ./pdfchars bpaj/<地域>.pdf > bpaj/<地域>.tsv（1文字ずつ ページ・文字・x・y）→ python3 tools/bowl_parse.py → bpaj/bowl.json → tools/hand_spots.json に足す
import collections, re, json, unicodedata, glob, sys
N=lambda s: unicodedata.normalize("NFKC", s)
out=[]
for f in ["hokkaido","touhoku","kanto","toukai","hokuriku","kansai","chugoku","shikoku","kyushu","okinawa"]:
    R=[l.rstrip('\n').split('\t') for l in open(f'bpaj/{f}.tsv')]
    pages=collections.defaultdict(list)
    for p,c,x,y,h in R: pages[int(p)].append((N(c),float(x),float(y)))
    for p,ch in pages.items():
        rows=collections.defaultdict(list)
        for c,x,y in ch: rows[round(y/3)].append((x,c,y))
        lines=[(k*3,''.join(c for x,c,y in sorted(v)),v) for k,v in sorted(rows.items(),reverse=True)]
        head=next((t for y,t,v in lines if '<' in t and '>' in t),None)
        if not head: print('見出しなし',f,p,file=sys.stderr); continue
        pref=re.search(r'<(.+?)>',head).group(1)
        hx={}
        for c,x,y in ch:
            pass
        # 見出しの文字の位置
        def cx(word):
            best=None
            for y,t,v in lines:
                s=''.join(c for x,c,yy in sorted(v)); i=s.find(word)
                if i>=0:
                    xs=[x for x,c,yy in sorted(v)][i:i+len(word)]; m=sum(xs)/len(xs)
                    if best is None or m<best: best=m
            return best
        cNo,cNm,cLn,cZp,cAd,cTel=cx('No.'),cx('ボウリング場名'),cx('レーン'),cx('郵便'),cx('所在地'),cx('TEL')
        if None in (cNo,cLn,cZp,cAd,cTel): print('列なし',f,p,cNo,cLn,cZp,cAd,cTel,file=sys.stderr); continue
        b=[cNo+7, cLn-11, (cLn+cZp)/2, cZp+13, cTel-31]
        hy=max(y for c,x,y in ch if N(c)=='所')  # 見出しより下だけ
        body=[(c,x,y) for c,x,y in ch if y<hy-8]
        # 番号（No 列の数字）
        nums=collections.defaultdict(list)
        for c,x,y in body:
            if x<b[0] and c.isdigit(): nums[round(y/3)].append((x,c,y))
        recs=sorted([(sum(y for _,_,y in v)/len(v), int(''.join(c for x,c,y in sorted(v)))) for v in nums.values()],reverse=True)
        for i,(y,no) in enumerate(recs):
            up=(recs[i-1][0]+y)/2 if i else y+15; dn=(recs[i+1][0]+y)/2 if i+1<len(recs) else y-15
            cell=lambda lo,hi: [l for l in sorted(set(round(yy/3) for c,x,yy in body if lo<=x<hi and dn<yy<=up),reverse=True)]
            def text(lo,hi,keep=lambda c,x: True):
                ls=[]
                for k in sorted(set(round(yy/3) for c,x,yy in body if lo<=x<hi and dn<yy<=up and keep(c,x)),reverse=True):
                    ls.append(''.join(c for c,x,yy in sorted([t for t in body if lo<=t[1]<hi and dn<t[2]<=up and round(t[2]/3)==k and keep(t[0],t[1])],key=lambda t:t[1])))
                return ls
            nm=' '.join(text(b[0],b[3],lambda c,x: x<b[1] or not (c.isdigit() or c in '-－'))); ad=text(b[3],b[4]); zp=''.join(text(b[2],b[3])); ln=''.join(text(b[1],b[2],lambda c,x: c.isdigit()))
            a=ad[0] if ad else ''
            j=1
            while j<len(ad) and (not re.search(r'\d',a) or re.search(r'[区郡町村-]$',a)): a+=ad[j]; j+=1
            a=a.rstrip('-')
            P=pref if pref.endswith(('都','道','府','県')) else pref+'県'
            if not a.startswith(P): a=P+a
            out.append({"pref":P,"no":no,"name":nm,"addr":a,"zip":zp,"lanes":ln,"all":' / '.join(ad)})
json.dump(out,open('bpaj/bowl.json','w'),ensure_ascii=False,indent=0)
print(len(out)); import collections as C; print(C.Counter(o['pref'] for o in out))
