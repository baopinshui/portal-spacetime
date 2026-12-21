from video import *
from 分割线 import divider
bar,xy=divider(960,1080,60)
bar.save(work/'bar.png')
output=work/'运镜对照_左A右B.mp4'
filt='[0:v]crop=960:1080:0:0[l];[1:v]crop=960:1080:0:0[r];[l][r]hstack=inputs=2[ab];[ab][2:v]overlay='+str(xy[0])+':0:format=yuv420'
sp.run([ff,'-v','error','-xerror','-n','-ss','8.1','-i',work/cases['A'],'-ss','8.1','-i',work/cases['B'],'-i',work/'bar.png','-filter_complex',filt,'-an','-c:v','libx264','-crf','14','-preset','veryfast','-threads','8','-g','60','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv','-movflags','+faststart',output],check=True)
proof(output,count-486,(1920,1080))
