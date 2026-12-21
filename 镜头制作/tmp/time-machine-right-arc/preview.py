from pathlib import Path
import os,subprocess
d=Path('tmp/time-machine-right-arc');p=d/'preview-frames';p.mkdir(exist_ok=True)
for i in range(800):
 f=Path('tmp/time-machine-pass/delivery')/('f%04d.jpg'%(1957+i-112)) if i<112 else d/'delivery'/('f%04d.jpg'%(i-112))
 dst=p/('f%04d.jpg'%i)
 if not dst.exists():os.link(f,dst)
subprocess.run(['D:/Flowframes/FlowframesData/pkgs/av/ffmpeg.exe','-y','-v','error','-framerate','60','-i',str(p/'f%04d.jpg'),'-vf','scale=960:540:in_color_matrix=bt601:out_color_matrix=bt709:in_range=pc:out_range=tv','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(d/'从右上方绕到右后方.mp4')],check=True)
