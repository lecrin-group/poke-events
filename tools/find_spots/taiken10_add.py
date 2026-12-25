# -*- coding: utf-8 -*-
import json,hashlib,re
from taiken10_items import *
R='/Users/nagisa/Documents/GitHub/poke-events/tools/'
cyc=json.load(open('cyc_ok.json')); look=json.load(open('look.json'))
DROP={'那須オルゴール美術館','ガラス工房シリカ','きららガラス未来館','燕市産業史料館 体験工房館','わぷらす奈良','幸愛硝子','富良野チーズ工房','弥治郎こけし村','栗山商店（西川登竹細工）','肥前吉田焼窯元会館'}
FIX={'南部裂織保存会':'青森県十和田市伝法寺字平窪37-21','別府市竹細工伝統産業会館':'大分県別府市東荘園8-2-13','fujisanbike 河口湖':'山梨県南都留郡富士河口湖町船津6713-8','八ヶ岳サイクリング':'長野県茅野市湖東641-2'}
E=[(e+([],))[:6] for e in N if e[1] not in DROP]
for i,v in CY.items():
    if i==22: continue
    E.append((Y,v[0],v[1],cyc[i]['url'],ct if len(v)>2 else cy,[]))
hs=json.load(open(R+'hand_spots.json')); KEYS={r['key'] for r in hs}; urls={r['url'] for r in hs}; new=[]
for c,n,ad,u,aka,also in E:
    r=dict(cat=c,name=n,addr=FIX.get(n,ad),url=u,aka=aka,key='tk'+hashlib.md5((n+u).encode()).hexdigest()[:8])
    if also: r['also']=also
    assert r['key'] not in KEYS,n; KEYS.add(r['key']); new.append(r)
open(R+'hand_spots.json','w').write('[\n'+',\n'.join(json.dumps(r,ensure_ascii=False) for r in hs+new)+'\n]\n')
T_=[T]; J_=[J]
A={'01|川村カ子トアイヌ記念館':(J_,'アイヌ文化体験 ムックリ作り アイヌ刺繍 ainu'),'01|アイヌ文化博物館':(J_,'アイヌ文化体験 木彫体験 アイヌ刺繍 ムックリ 二風谷 ainu'),'01|ウポポイ':(J_,'アイヌ文化体験 民族共生象徴空間 ainu upopoy'),'01|阿寒湖 アイヌコタン':(J_,'アイヌ文化体験 工芸体験 ムックリ作り ainu'),
'01|白い恋人パーク':([F],'お菓子作り体験 クッキー作り cookie'),'01|小樽オルゴール堂 本館':(T_,'オルゴール作り体験 music box'),
'02|津軽藩ねぷた村':([T,J],'金魚ねぷた 絵付け体験 津軽三味線体験 民工芸体験 neputa shamisen'),'02|津軽三味線ライブ あいや':(J_,'津軽三味線体験 三味線体験 shamisen'),'02|ねぶたの家 ワ・ラッセ':(J_,'ねぶた囃子体験 太鼓体験 nebuta'),'02|立佞武多の館':(T_,'金魚ねぷた 製作体験 たちねぷた neputa'),'02|八戸ポータルミュージアム はっち':(T_,'裂織体験 機織り体験'),
'03|盛岡手づくり村':(T_,'南部鉄器 南部せんべい 製作体験 手作り体験'),'03|毛越寺':(J_,'坐禅体験 座禅 写経体験 zazen'),'03|中尊寺':(J_,'坐禅体験 座禅 写経体験 zazen'),'03|久慈琥珀博物館':(T_,'琥珀採掘体験 琥珀アクセサリー作り amber'),'03|伝承園':(T_,'藍染体験 遠野 昔の手仕事体験'),
'04|しまぬき':(T_,kk),'04|岩下こけし資料館':(T_,kk),'04|伝統秋保こけし 佐藤こけし屋':(T_,kk),'04|円通院':(T_,'数珠作り体験 念珠作り'),'04|みちのく伊達政宗歴史館':(['忍者・侍体験'],'甲冑着付け体験 甲冑体験 侍体験 samurai armor'),'04|輪王寺':(J_,'坐禅体験 座禅 坐禅会 zazen'),
'05|川連漆器伝統工芸館':(T_,'沈金体験 蒔絵体験 漆器 絵付け'),'05|角館樺細工伝承館':(T_,'樺細工体験 イタヤ細工 製作体験'),'07|郷工房 古今':(T_,'赤べこ 絵付け体験 起き上がり小法師 akabeko'),'07|會津藩校日新館':(['忍者・侍体験',J],'弓道体験 坐禅体験 赤べこ 絵付け体験 侍体験 samurai archery'),
'09|那須オルゴール美術館':(T_,'オルゴール作り体験 music box'),'26|東映太秦映画村':([H],'時代劇扮装 侍 忍者 変身体験 costume'),
'40|はかた伝統工芸館':(T_,'博多人形 絵付け体験 博多張子 博多織'),'40|博多町家ふるさと館':(T_,'博多人形 絵付け体験 博多張子 博多織 手織り体験'),'40|博多の食と文化の博物館 ハクハク':([F],'明太子作り体験 味の明太子工場 ふくや mentaiko'),
'42|長崎歴史文化博物館':(T_,'伝統工芸体験 べっ甲 ステンドグラス 製作体験'),'42|雲仙ビードロ美術館':(T_,'ガラス体験 とんぼ玉 サンドブラスト フュージング glass'),'43|くまもと工芸会館':(T_,'日替り工芸体験 手作り体験'),'43|伝統工芸館':(T_,'熊本県伝統工芸館 工芸体験'),'45|雲海酒造 綾自然蔵見学館':(T_,'製作体験 工場見学'),
'46|仙巌園':([T,'着物・浴衣レンタル'],'薩摩切子 カット体験 甲冑 着付け体験 四半的 弓矢体験 kiriko'),'46|奄美大島紬村':(T_,'泥染め体験 機織り体験 大島紬 mud dyeing'),'46|出水麓歴史館':(['茶道・書道・和菓子体験'],'書道体験 墨流し体験 calligraphy'),'14|酒匂川左岸サイクリング場':([Y],cy)}
raw=open(R+'aliases.json').read(); al=json.loads(raw)
for k,(c,a) in A.items():
    base=al.get(k) or al.get(k[3:]) or ''; al[k]=(base+' '+a).strip()
    if base: print('元の別名に足した',k,base)
open(R+'aliases.json','w').write(json.dumps(al,ensure_ascii=False,indent=1)+('\n' if raw.endswith('\n') else ''))
p=R+'spot_fix.py'; t=open(p).read(); h='ALSO = {   # ほかのジャンルにも出す\n'; assert t.count(h)==1
have=[k for k in A if f'("{k[:2]}", "{k[3:]}")' in t]; print('ALSO にもうある',have)
t=t.replace(h,h+'    # 2026-12-26 北海道・東北・九州。公式で体験を確かめた所\n'+''.join(f'    ("{k[:2]}", "{k[3:]}"): {json.dumps(c,ensure_ascii=False)},\n' for k,(c,a) in A.items() if k not in have)); open(p,'w').write(t)
p=R+'official_spots.py'; t=open(p).read(); l='         "茶道・書道・和菓子体験": "体験・インバウンド",'; assert t.count(l)==1
t=t.replace(l,f'         "{H}": "体験・インバウンド", "{Y}": "体験・インバウンド", "公道カート": "体験・インバウンド",   # 2026-12-26 ナギサ「コスプレ体験とか」「サイクリングとか」\n'+l); open(p,'w').write(t)
p=R+'build_search.py'; t=open(p).read()
t+='''
# spots/taiken.json：サイトの5つ目の入口「体験」（#/exp）が読む、全国まとめ（2026-12-26 ナギサ「5個目のジャンルとして専用ジャンル」）
# EXP_ONLY は常設スポットからは消す（サイト側の EXP_CATS と同じ）。EXP_BOTH は元の入口と両方に出す（動物カフェ・乗馬など）
EXP_ONLY = ["寿司・料理体験", "体験工房", "和太鼓・坐禅・日本文化体験", "忍者・侍体験", "着物・浴衣レンタル", "変身・コスプレ体験", "茶道・書道・和菓子体験", "公道カート",
            "サイクリング・レンタサイクル", "人力車", "相撲を見ながら食べる", "果物狩り・観光農園", "物を壊す・斧投げ"]
EXP_BOTH = ["コスプレスタジオ", "動物カフェ", "ふれあい動物園", "観光牧場", "乗馬", "カート・サーキット", "川遊び・カヌー", "ダイビング", "サーフィン", "パラグライダー"]
EXP = EXP_ONLY + EXP_BOTH
es = set(EXP)
ex = [x for x in allsp if es & {x["cat"], *x.get("also", [])}]
for name, obj in (("taiken.json", {"cats": EXP, "spots": ex}),
                  ("taiken_n.json", {"n": len(ex), "cats": {c: sum(c == x["cat"] or c in x.get("also", []) for x in ex) for c in EXP}})):   # トップの件数だけ用（小さい）
    ej = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    ep = os.path.join(ROOT, "spots", name)
    if ej != (open(ep, encoding="utf-8").read() if os.path.exists(ep) else ""):
        open(ep, "w", encoding="utf-8").write(ej)
    print(name, len(ej.encode()) // 1024, "KB")
print("体験", len(ex), "件")
'''
open(p,'w').write(t); print('足す',len(new),'印',len(A))
