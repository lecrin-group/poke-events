# 外国人向けのサイトで人気なのに、うちで0件に近かった体験（2026-12-26）
J="和太鼓・坐禅・日本文化体験"
X=r"[^。]{0,8}(体験|教室|ワークショップ|レッスン|experience|workshop|class|lesson)"
T={
"和太鼓":(J,"","太鼓|taiko",r"(和太鼓|太鼓|taiko)"+X,"和太鼓体験 太鼓体験 taiko"),
"三味線・三線・箏":(J,"","三味線|三線|箏|お琴|尺八|津軽|shamisen|sanshin|koto\\b",r"(三味線|三線|箏|お琴|尺八|shamisen|sanshin)"+X,"三味線体験 三線体験 shamisen"),
"坐禅・写経":(J,"buddhist_temple temple","坐禅|座禅|禅寺|禅堂|写経|宿坊|zazen|\\bzen\\b",r"(坐禅|座禅|写経|写仏|阿字観|zazen|meditation)[^。]{0,8}(体験|会|できます|受付|experience|session|class)","坐禅体験 座禅 写経 zazen"),
"生け花・折り紙・盆栽":(J,"","盆栽|bonsai|折り紙|折紙|origami|生け花|いけばな|華道|ikebana",r"(盆栽|bonsai|折り紙|折紙|origami|生け花|いけばな|華道|ikebana)"+X,"盆栽体験 折り紙体験 生け花体験"),
"日本文化":(J,"","文化体験|日本文化|和文化|伝統文化|japanese culture|culture experience|tea ceremony|maikoya",r"(日本文化|和文化|伝統文化|tea ceremony|calligraphy|culture)[^。]{0,10}(体験|experience|workshop)","日本文化体験 japanese culture"),
"食品サンプル":("体験工房","","サンプル|さんぷる|食品模型|food ?(sample|replica)|fake ?food",r"(食品サンプル|食品模型|さんぷる|food (sample|replica)|fake food)[^。]{0,14}(体験|教室|製作|制作|作り|づくり|workshop|making|class)|体験[^。]{0,8}食品サンプル","食品サンプル作り体験 food sample"),
"金継ぎ":("体験工房","","金継|金繕|kintsugi|漆",r"(金継ぎ?|金繕い|kintsugi)"+X,"金継ぎ体験 kintsugi"),
"伝統工芸":("体験工房","","組紐|組みひも|七宝|扇子|うちわ|提灯|和傘|和ろうそく|シーサー|水引|つまみ細工|かんざし|寄木|螺鈿|截金|風呂敷|能面|お面|張り子|赤べこ|江戸小紋|手ぬぐい|てぬぐい|印鑑|はんこ|篆刻|木版|浮世絵|根付|からくり",r"(組紐|組みひも|七宝|扇子|うちわ|提灯|和傘|和ろうそく|シーサー|水引|つまみ細工|かんざし|寄木|螺鈿|お面|面|張り子|赤べこ|小紋|手ぬぐい|てぬぐい|はんこ|篆刻|木版画?|浮世絵)[^。]{0,8}(体験|教室|ワークショップ|作り体験|づくり体験)","伝統工芸体験 手作り体験"),
"料理教室":("寿司・料理体験","cooking_school","cooking|クッキング|料理体験|料理教室|ramen|ラーメン|餃子|gyoza|お好み焼|たこ焼|okonomiyaki|takoyaki|wagashi|和菓子|sushi",r"(ラーメン|らーめん|餃子|お好み焼き?|たこ焼き?|和食|天ぷら|巻き寿司|だし巻き|ramen|gyoza|okonomiyaki|takoyaki|bento|wagashi|japanese (home )?cooking|cooking)[^。]{0,8}(作り体験|づくり体験|手作り体験|体験|class|lesson|making|workshop)","料理体験 cooking class"),
"漫画・アニメ体験":("体験工房","","漫画|マンガ|manga|まんが|アニメ|anime|アフレコ|声優",r"(漫画|マンガ|manga|まんが|アフレコ|声優|アニメ(制作|作り))[^。]{0,8}(体験|workshop|lesson|class|drawing)","漫画体験 アフレコ体験 manga"),
"殺陣・居合・弓道":("忍者・侍体験","","殺陣|居合|剣舞|弓道|弓術|アーチェリー|流鏑馬|剣術|samurai|侍|サムライ|剣道|kendo|kembu|合気道|空手",r"(殺陣|居合|剣舞|弓道|弓術|弓矢|剣術|剣道|samurai|サムライ|kendo|kembu|空手)[^。]{0,8}(体験|experience|lesson|class|workshop)","侍体験 殺陣体験 居合体験 samurai"),
"刀作り":("体験工房","blacksmith","鍛刀|刀匠|鍛冶|刀剣|日本刀|katana|sword|knife",r"(小刀|短刀|刀|小柄|刀鍛冶|鍛刀|katana|sword|knife)[^。]{0,6}(作り|づくり|製作|制作|鍛冶|making|forging)?[^。]{0,4}(体験|experience|workshop)","刀作り 刀鍛冶体験 小刀作り"),
"舞妓・着物体験":("着物・浴衣レンタル","","舞妓|芸妓|芸者|geisha|maiko|花魁|十二単",r"(舞妓|芸妓|芸者|geisha|maiko|花魁|十二単)[^。]{0,8}(体験|変身|experience|makeover)","舞妓体験 花魁体験 geisha"),
}
