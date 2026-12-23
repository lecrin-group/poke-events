# 弱いジャンルのスポットをまとめて足す道具（2026-12-24）

無料の店データ（Overture Maps Places、日本 約440万件）で候補を探し、**1か所ずつ公式サイトを開いて確かめた所だけ**を `tools/site_spots.json` に入れる。毎日は動かさない。`official_spots.py` の src_hand が site_spots.json を読む。

作業用のフォルダに poke-events を clone し、この中のファイルを（番号を取った名前 cand.py・ver.py・judge.py・fin.py・fresh.py・build.py にして）置いて、順に動かす。DuckDB は `python3 -m venv v && v/bin/pip install duckdb`。

1. `1_overture.py`：店データを日本の範囲だけ ov.db に取る（約4分。リリースの日付を最新に直す）
2. `2_cand.py`：ジャンルごとの候補。もう載っている所・閉店で外した所（spot_drop.json）・まとめサイトやSNSだけの所をのぞく。ジャンルを足すときは R に1行。`2_cand_b.py` はカフェなど（県をしぼる。P4）
3. `3_ver.py 番号 5`：公式サイトを読む（5つに分けて同時に。約4分で1.5万か所）。robots.txt で断っている所は読まない
4. `4_judge.py`：ジャンルの言葉・同じ市の住所・名前があり、電話か番地が店データと合う所だけ残す。閉店の案内・乗っ取られたサイトは外す
5. `5_fin.py` → `6_fresh.py`：重なりを外し、2025年以降の更新の印がある所だけ残す
6. `7_build.py`：`drops.py`（目で見て決めた外す名前）を当てて site_spots.json を作る。**名前の一覧を必ず目で見る**

`halls.py`：文化ホール・科学館などの公式アドレスを拾う → `tools/find_event_sites.py` で試し読み → 題名と日付を見て `tools/hall_sites.json` に1行足す。

## 2回目（2026-12-24 朝）：全国のカフェ・スイーツ・バー

名前の最後に `_c` の付いたファイル（元の名前は cand3.py・judgec.py・finc.py・freshc.py・buildc_pre.py・buildc.py。import のために元の名前にもどして使う）。3_ver.py は 8つに分けて約3分半で2万2,500か所。
- Wix・Ameba Ownd などは同じ会社のサーバーに集まるので 429（混みすぎ）が約1,100件出た。同時4つ・1秒あけにした 3_ver.py でその分だけ読み直すと約5分で読めた
- バーは「バー」「bar」「pub」が名前か題名にある所だけ。居酒屋・スナック・ガールズバー・コンカフェ・チェーン（HUB・プロントなど）は外した

## 3回目（2026-12-24 朝）：市の観光協会・商店街の公式一覧から（公式サイトの無い店）

`town_1_crawl.py`（表 T に 県・始めのページ・一覧と店ページの形。1サイト1秒おき。`town_1b_crawl.py` は足した分の表）→ `town_2_ext.py`（題名・本文）→ `town_3_pick.py`（名前・住所・ジャンル）→ `town_4_geo.py`（場所は国土地理院の住所検索。店データで裏付け、重なりを外す）→ `town_5_final.py`（目で見て外す名前と、店データに無い店の確認）→ `town_6_add.py`（site_spots.json に足す）。作業用フォルダの `six/` に元の名前（crawl.py など）で置いて動かす。
- 住所に郡の名前が無い一覧がある（伊奈町・長瀞町）。town_6_add.py の「住所が読めない」に出たら郡を足す
