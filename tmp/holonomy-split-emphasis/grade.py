from pathlib import Path
import math,subprocess
import numpy as np
d=Path(__file__).parent
v=Path('剪辑/视频'); start=49970;end=51525;origin=49946
def ease(x):
 x=min(1,max(0,x));return x*x*x*(10+x*(-15+6*x))
def grade(side,w):
 # Interpolate between a near-white lift and a black dimmer through transparent.
 value=(.047 if side==0 else -.56)*max(w,0)+(-.56 if side==0 else .047)*max(-w,0)
 c=255 if value>=0 else 0
 return (c,c,c,round(abs(value)*255))
ff='D:/Flowframes/FlowframesData/pkgs/av/ffmpeg.exe'
with subprocess.Popen([ff,'-v','error','-n','-f','rawvideo','-pix_fmt','rgba','-s','1920x1','-r','60','-i','-','-an','-vf','scale=1920:1080:flags=neighbor,setsar=1','-c:v','qtrle','-pix_fmt','argb','-movflags','+faststart',str(v/'第四节_分屏双侧性质明暗.mov')],stdin=subprocess.PIPE) as p:
 for f in range(start,end):
  edge=1920-math.floor(960*ease((f-origin-24)/105)+.5)
  # Positive favours the portal experiment. Negative favours the paper embedding.
  w=ease((f-start)/70)-2*ease((f-50116)/24)+2*ease((f-50917)/22)-2*ease((f-51342)/22)
  line=np.zeros((1920,4),dtype=np.uint8)
  line[:max(0,edge-3)]=grade(0,w);line[min(1920,edge+3):]=grade(1,w)
  p.stdin.write(line.tobytes())
 p.stdin.close()
 if p.wait():raise RuntimeError('明暗层编码失败')
