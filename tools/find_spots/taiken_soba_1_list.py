import ver,re,json,time,html
H='https://sobauchi-japan.com'; L=set()
for p in 'agri community etc green leisure lodging michinoeki school sobaya'.split():
    for k in range(1,12):
        try: h=ver.get(f'{H}/style/{p}'+(f'/page/{k}' if k>1 else ''))[1]
        except Exception: break
        n={x for x in re.findall(r'href="(https://sobauchi-japan\.com/introduce/[^"/#?]+)"',h)}; new=n-L; L|=n; time.sleep(.7)
        if not n or (k>1 and not new): break
print(len(L),flush=True); out=[]
for u in sorted(L):
    try: h=ver.get(u)[1]
    except Exception as e: continue
    t=ver.text(h); ti=re.search(r'(?is)<title[^>]*>(.*?)</title>',h)
    ex=[x for x in dict.fromkeys(re.findall(r'href="(https?://[^"]+)"',h)) if not re.search(r'sobauchi-japan|google|gstatic|twitter|facebook\.com/sharer|line\.me|hatena|instagram|w\.org|schema',x)]
    i=t.find('お問い合わせ',900); out.append(dict(u=u,ti=html.unescape(ti.group(1)).strip() if ti else '',ex=ex[:4],t=t[700:3000])); time.sleep(.7)
json.dump(out,open('soba.json','w'),ensure_ascii=False); print(len(out))
