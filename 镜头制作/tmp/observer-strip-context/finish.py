from pathlib import Path
import cv2,subprocess as sp,os,numpy as np,json
from concurrent.futures import ThreadPoolExecutor
from threading import Event
root=Path.cwd().parents[1]
prev=Path('../desk-keep-context')
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
cv2.setNumThreads(2)
def encode(section):
 d=Path(section)
 if section=='band':
  clean=cv2.imread(str(prev/'band/f80.jpg'))
  diag=cv2.imread(str(prev/'curv/formula.png'))
  for k in range(80):
   u=min(1,max(0,(k-7)/73))
   t=u*u*(3-2*u)
   yield cv2.addWeighted(diag,1-t,clean,t,0)
  for k in range(80,602):
   src=prev/'band' if k<182 else Path('../mat-sign/seam-audit/band') if k<294 else d
   yield cv2.imread(str(src/f'f{k}.jpg'))
 else:
  for k in range(543):
   src=d if k<109 else Path('../mat-sign/induced-metric')
   yield cv2.imread(str(src/f'f{k}.jpg'))
def movie(section):
 cmd=[ff,'-loglevel','error','-y','-f','rawvideo','-pixel_format','bgr24','-video_size','1920x1080','-framerate','60','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','6','-crf','12','-g','60','-preset','fast','-movflags','+faststart',str(Path(section)/'fixed.mp4')]
 with sp.Popen(cmd,stdin=sp.PIPE) as proc:
  for frame in encode(section):
   assert frame is not None
   proc.stdin.write(frame.data)
  proc.stdin.close()
  assert proc.wait()==0
 print('done',section,flush=True)
with ThreadPoolExecutor(max_workers=2) as pool:
 list(pool.map(movie,['band','metric']))
