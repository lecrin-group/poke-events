#!/usr/bin/env python3
# 2027-01-01 ナギサ「今週末のイベントが初詣で埋めつくされてる。コミケみたいな超ビッグイベントを出すのが普通」
# トップに出すイベントの順番を、毎日自動で決めて home_events.json に作る。{"up": 日付, "s": {イベントid: 点数}}（サイトは無い id を 0 点とみなす）
# 点数：毎年の大型台帳（big-events.json）＋会場の大きさ＋全国大会＋人気キャラ・作品＋短い期間だけ − 小さな催し（スタンプラリー・写真展など）
# 初詣は特集ページ（#/season/hatsumode）があるので、サイトの方で「今週末」から外す。
import json, os, re, datetime as D, unicodedata
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
N = lambda s: re.sub(r"\s", "", unicodedata.normalize("NFKC", s or "").lower())
# 台帳には小さめの催しも入っているので、だれでも知っている大型だけ高い点にする
HUGE = re.compile(r"コミックマーケット|東京ゲームショウ|モビリティショー|animejapan|ワンダーフェスティバル|超会議|コミコン|ジャンプフェスタ|オートサロン|デザインフェスタ|super ?comic ?city|comic ?city ?東京|comitia|コミティア|"
  r"サマーソニック|summer ?sonic|fuji ?rock|rock ?in ?japan|countdown ?japan|ultra ?japan|kcon|hololive|にじさんじ|東京ガールズコレクション|"
  r"箱根間往復|箱根駅伝|ライスボウル|全国高校(サッカー|ラグビー)|選抜高等学校野球|全国高等学校野球|大学ラグビー.*(決勝|準決勝)|日本選手権.*決勝|大相撲.*場所|東京マラソン|大阪マラソン|名古屋ウィメンズマラソン|有馬記念|日本ダービー|"
  r"さっぽろ雪まつり|長崎ランタンフェスティバル|神田祭|三社祭|青森ねぶた|仙台七夕|ひらつか七夕|徳島.*阿波おどり|秩父夜祭|だんじり祭|博多どんたく|祇園山笠|なまはげ柴灯|横手の?かまくら|十日町雪まつり|隅田川花火|長岡.*花火|大曲.*花火|鉄道模型ショウ|コスプレサミット|ガーデンネックレス", re.I)
SMALL_BIG = re.compile(r"COSME|フランチャイズ|宝飾|DIGICONX|駒澤|フェチ|古着|ねぶくろ|オンライン|初詣|Diet|SUZUMUSHI|六義園|熊野神社|ニューオータニ|東京プリンス|イースト21|シェラトン|ヒルトン|麻布台|歌舞伎町")
VENUE = [(40, r"東京ドーム(?!シティ|ホテル)|京セラドーム|バンテリンドーム|ナゴヤドーム|paypayドーム|みずほpayp|札幌ドーム|プレミストドーム|ベルーナドーム|国立競技場|mufgスタジアム|日産スタジアム|甲子園"),
         (30, r"東京ビッグサイト|幕張メッセ|日本武道館|さいたまスーパーアリーナ|横浜アリーナ|有明アリーナ|kアリーナ|ぴあアリーナ|大阪城ホール|国技館|aichiskyexpo|インテックス大阪|パシフィコ横浜|代々木第一|マリンメッセ|ポートメッセ|iganアリーナ|igアリーナ|ららアリーナ"),
         (12, r"上野の森美術館|国立新美術館|国立西洋美術館|東京国立博物館|国立科学博物館|森アーツ|森美術館|京都国立博物館|大阪中之島美術館|スカイツリー|東京ドームシティ|横浜赤レンガ|六本木ヒルズ|東京ミッドタウン|代々木公園|日比谷公園")]
IP = re.compile(r"ポケモン|ピカチュウ|ちいかわ|サンリオ|ディズニー|ジブリ|鬼滅|呪術|ワンピース|one ?piece|名探偵コナン|ドラえもん|ガンダム|エヴァ|セーラームーン|仮面ライダー|ウルトラ(マン|ヒーロ)|プリキュア|スーパー戦隊|ハイキュー|銀魂|ウマ娘|ブルーアーカイブ|すみっコ|クレヨンしんちゃん|進撃|スヌーピー|ムーミン|ミッフィー|初音ミク|マリオ|星のカービィ|推しの子|フリーレン|スパイファミリー|spy ?× ?family", re.I)
LOCAL = re.compile(r"^(27天神祭|26祇園祭|39よさこい祭り|40博多)")
ART = re.compile(r"大英博物館|ルーヴル|オルセー|テート美術館|モネ|ゴッホ|ルノワール|フェルメール|ピカソ|ミュシャ|ダリ展|バンクシー|葛飾北斎|伊藤若冲|円山応挙|国宝|大恐竜|恐竜展|チームラボ|ユニバーサル・|USJ|ディズニーランド|ディズニーシー")
BIGWORD = re.compile(r"イルミネーション|イルミナージュ|光の饗宴|イルミネーション|ライトアップ|メガイルミ|花火大会|クリスマスマーケット|桜まつり|フリーマーケット|アイス(リンク|スケート)|ラーメンフェス|肉フェス|オクトーバーフェスト|蚤の市|雪まつり|ランタン|お正月|ニューイヤー|初売り|カウントダウン")
SMALL = re.compile(r"スタンプラリー|謎解き|写真展|パネル展|ワークショップ|講座|教室|講演|小企画|ミニ企画|特別展示|常設|特集展示|コレクション展|moto?コレクション|ギャラリー】|キャンペーン|フェア」|の催し|募集|説明会|体験会|所蔵品|つくろう|同日.回|のための工夫|るための工夫|トーク|セミナー|サイエンスショー|クラフト|ポップアップ|POP ?UP|観察|休館", re.I)
# 初詣特集の並び順（有名な所ほど上）。「今週末」には出ない
HATSU = "明治神宮 成田山 川崎大師 浅草寺 伏見稲荷 住吉大社 伊勢神宮 熱田神宮 鶴岡八幡宮 太宰府天満宮 氷川神社 出雲大社 神田明神 厳島神社 北海道神宮 生田神社 八坂神社 春日大社 豊川稲荷 諏訪大社 笠間稲荷 香取神宮 鹿島神宮 日枝神社 増上寺 靖國神社 靖国神社 東京大神宮 湯島天満宮 箱根神社 寒川神社 江島神社 西新井大師 高幡不動 川越氷川 千葉神社 三嶋大社 久能山東照宮 大神神社 橿原神宮 平安神宮 北野天満宮 清水寺 東大寺 四天王寺 大阪天満宮 湊川神社 吉備津神社 防府天満宮 金刀比羅宮 宮地嶽神社 筥崎宮 櫛田神社 祐徳稲荷 宇佐神宮 霧島神宮 波上宮 鹽竈神社 大崎八幡宮 瑞巌寺 中尊寺 日光東照宮 弥彦 彌彦 気多大社 氣比神宮 永平寺 善光寺 武田神社 大宮八幡宮".split()
def main():
    big = [b for b in J("big-events.json")["items"] if b["p"] != "00" and not SMALL_BIG.search(b["n"])]
    today = (D.datetime.utcnow() + D.timedelta(hours=9)).date(); out = {}
    for e in J("events.json")["events"]:
        t, v = unicodedata.normalize("NFKC", e["title"]), N(e.get("venue")); s = 0
        if HUGE.search(t) and not SMALL.search(t): s += 70
        elif any(b["p"] == e["pref"] and N(b["k"]) in N(t) for b in big): s += 30
        s += next((p for p, rx in VENUE if re.search(rx, v)), 0)
        if LOCAL.search(e["pref"] + t): s += 70   # 同じ名前の小さなお祭りが各地にあるもの
        if IP.search(t): s += 22
        if ART.search(t): s += 18
        if BIGWORD.search(t): s += 16
        try: days = (D.date.fromisoformat(e["end"]) - D.date.fromisoformat(e["start"])).days + 1
        except Exception: continue
        s += 10 if days <= 5 else 0 if days <= 40 else -6
        if SMALL.search(t): s -= 30
        if "初詣" in t:
            s = next((60 - i // 2 for i, n in enumerate(HATSU) if n in t and not (n == "氷川神社" and "川越" in t) and not (n == "八坂神社" and e["pref"] != "26") and not (n == "清水寺" and e["pref"] != "26")), 0)
        if s > 0 or s <= -20: out[e["id"]] = s   # 小さな催し（マイナス）も残す。0点のものと区別するため
    json.dump({"up": str(today), "s": out}, open(os.path.join(ROOT, "home_events.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("点数を付けたイベント", len(out))
    return out
if __name__ == "__main__": main()
