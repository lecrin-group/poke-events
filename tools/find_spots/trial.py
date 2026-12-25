# 写しの中で取り込みだけを動かす（よその公式サイトは読みに行かない）
import sys,os
R=sys.argv[1]; sys.path.insert(0,R+'/tools'); os.chdir(R)
import official_spots as o
o.SOURCES=[s for s in o.SOURCES if s[0]=='hand']; o.main()
import pref_spots; pref_spots.main()
import michinoeki; michinoeki.apply()
