from pathlib import Path
import sys, json, subprocess as sp, os, gzip, xml.etree.ElementTree as ET
from collections import Counter
d=Path(__file__).resolve().parent; root=d.parents[1]; media=root/'剪辑/视频'
old=d.parent/'chapter-eight-mc-level-three'
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
pr=root/'剪辑/传送门.prproj'
a='第八节_口袋维度引片淡出.mov'
b='第八节_MC缩放门_Level3_推荐栏模糊.mov'
bg='第八节_口袋维度_延续答案桌面.mp4'
sys.path.insert(0,str(d.parent/'chapter-six-intuition'))
from captions import captions
s=(d.parent/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
exec(s[s.index('def contents'):s.index('def alpha')])
if __name__=='__main__':
 print(captions(pr)[434:441])
 for row in sorted(contents(pr),key=lambda x:x[4]):
    name,tr,v,k,l,r,file=row
    if (l/4233600000<124616 and r/4233600000>122300) and tr!='CaptionDataClipTrack':print(tr,v+1,k,l//4233600000,r//4233600000,file)
 for name,start,n in [('第八节_止步于此_原片退场.mov',152,35),(a,0,42),(a,790,36),(b,0,42),('第七节_无限下落_答案小窗淡出.mov',0,22),('第七节_无限下落_引力演示小窗.mov',0,30)]:
    dat=sp.check_output([ff,'-v','error','-ss',str(start/60),'-i',media/name,'-vf','alphaextract,crop=1:1:960:504','-frames:v',str(n),'-f','rawvideo','-pix_fmt','gray','-'])
    print(name,start,list(dat))