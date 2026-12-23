# 新しさの印が画面の文字に無い所：ページの中身・画像の日付・更新日を見る
import json,re,datetime,email.utils,sys
from concurrent.futures import ThreadPoolExecutor
import ver
H=json.load(open('holdc.json'))
def f(o):
    try:
        with ver.op.open(ver.urllib.request.Request(o['url'],headers={"User-Agent":ver.UA}),timeout=8) as r:
            lm=r.headers.get('last-modified'); h=r.read(800000).decode('utf-8','replace')
    except Exception:
        try: h=ver.curl(o['url'],800000)[1]; lm=None
        except Exception: return o,''
    if lm:
        d=email.utils.parsedate_to_datetime(lm)
        if d.year==2025 or d.year==2026 and d.date()<datetime.date(2026,12,22): return o,'更新日'
    if re.search(r"uploads/202[56]/|(?<!\d)202[56][-/.年](0?[1-9]|1[0-2])(?!\d)|(?:©|&copy;|copyright)[^<]{0,30}202[56]",h,re.I): return o,'中身'
    return o,''
if __name__=="__main__":
    with ThreadPoolExecutor(32) as ex: R=list(ex.map(f,H))
    import collections;print(collections.Counter(w for _,w in R))
    json.dump([o for o,w in R if w],open('holdc_ok.json','w'),ensure_ascii=False); json.dump([o for o,w in R if not w],open('holdc_ng.json','w'),ensure_ascii=False)
