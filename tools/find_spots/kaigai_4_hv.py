# 海外の紹介でよく出る所の公式サイトを開き、住所・体験の文・新しさを抜き出す
import re,json,sys,ver
from concurrent.futures import ThreadPoolExecutor
U=[l.strip() for l in open(sys.argv[1]) if l.strip()]
AD=re.compile(r"(?:〒?\s?\d{3}-\d{4}\s*)?(?:北海道|東京都|京都府|大阪府|[一-龥]{2,3}県|(?:京都|大阪|名古屋|札幌|福岡|広島|金沢|横浜|神戸|鎌倉|奈良)市)[^\s。、<>()|]{2,14}[ 　]?[^\s。<>()|]{0,14}\d[\d\-－ー丁目番地号]*")
AE=re.compile(r"[^.。|]{0,45}(?:-ku|-shi|-cho|Ward|ku)[^.。|]{0,40}(?:Tokyo|Kyoto|Osaka|Hiroshima|Japan)[^.。|]{0,12}\d{0,3}-?\d{0,4}")
def f(u):
    h='/'.join(u.split('/')[:3]); r=ver.one((h,[dict(url=u,ph=[],need='@@@')]))[0]
    t=' '.join(p[1] for p in r['pages']); return u,r,t
with ThreadPoolExecutor(20) as x:
    for u,r,t in x.map(f,U):
        ja=list(dict.fromkeys(m.group(0).strip()[:60] for m in AD.finditer(t)))[:5]; en=list(dict.fromkeys(m.group(0).strip()[-90:] for m in AE.finditer(t)))[:2] if not ja else []
        y=[k for k in('2027','2026','2025','2024') if re.search(r'(?<!\d)'+k+r'(?!\d)',t)]
        w=re.search(r'.{0,25}(体験|experience|workshop|class).{0,45}',t,re.I); off=re.search(r'.{0,15}(休業|閉店|終了しました|休止|closed permanently).{0,25}',t)
        print('##',u,r.get('err',''),r.get('title','')[:60],y); print('    ',ja or en,'|',w.group(0) if w else '-','|休?',off.group(0) if off else '')
