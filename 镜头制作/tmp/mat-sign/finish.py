from audit import *
from concurrent.futures import ThreadPoolExecutor,as_completed
import traceback
ff=get_ffmpeg_exe()
def call(s):exec(compile(s,'<final-composite>','exec'),{'__name__':'__main__'})
def finish(n):
 p=media(n);d=p.parent;d.mkdir(parents=True,exist_ok=True)
 if n in [6,7,8]:
  group=d.relative_to(B);s=read(O/group/'finish.py').replace('tmp/seam-audit/','tmp/mat-sign/seam-audit/')
  call(s)
 elif n in [9,10,11]:
  L=[543,647,667][n-9]
  subprocess.run([ff,'-loglevel','error','-y','-framerate','60','-i',str(d/'f%d.jpg'),'-frames:v',str(L),'-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-crf','15','-preset','veryfast','-threads','6','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',str(p)],check=True)
 elif n==14:
  s=read(O/'stress21/finish.py').replace("Path('tmp/stress21')","Path('tmp/mat-sign/stress21')").replace("next(r.rglob('PortalStress.mov'))","next(Path('tmp/stress21/manim').rglob('PortalStress.mov'))")
  call(s[:s.index('cap=cv2')].replace('assert not out.exists()',''))
 elif n in [15,16]:
  s=read(O/'paper-collapse/compose.py').split('import sys')[0].replace("Path('tmp/paper-collapse')","Path('tmp/mat-sign/paper-collapse')").replace("str(r/'cross.png')","str(Path('tmp/paper-collapse/cross.png'))")
  call(s+ ('\ncompose((459,737,"palette"))' if n==15 else '\ncompose((737,1292,"collapse"))'))
 elif n==17:
  s=read(O/'chapter-two/lead.py').replace("Path('tmp/chapter-two')","Path('tmp/mat-sign/chapter-two')").replace("next(r.glob('第一节*.mp4'))","r/'lead.mp4'").replace("next(Path('剪辑/视频').glob('*网格持续内流_红叉左移.mp4'))","Path('tmp/mat-sign/paper-collapse/collapse.mp4')")
  call(s)
 elif n==18:
  s=read(O/'chapter-two/normalize.py').split('with ThreadPoolExecutor')[0].replace("Path('tmp/chapter-two')","Path('tmp/mat-sign/chapter-two')").replace("p=r/name","p=r/'title.mp4'").replace("assert not (out/name).exists();p.rename(out/name)","")
  call(s+"\nrender((343,640,'title'))")
if __name__=='__main__':
 for u in sys.argv[1:]:finish(int(u))
