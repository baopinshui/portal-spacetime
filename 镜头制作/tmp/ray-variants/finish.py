from pathlib import Path
import os,sys,subprocess,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
import imageio_ffmpeg
d=Path('tmp/ray-variants');src=Path('tmp/ray-diameter-printed');out=Path('剪辑/视频/水平直径剖面备选');out.mkdir(exist_ok=True)
names=['A层半透明','整张纸半透明','抬纸仰视B层'];ff=imageio_ffmpeg.get_ffmpeg_exe()
for idx,name in enumerate(names,1):
 fold=d/('v'+str(idx));print(name,flush=True)
 for i in range(145):
  p=fold/f'f{i:04}.jpg'
  if not p.exists():os.link(src/p.name,p)
 subprocess.run(['node',str(d/'render.cjs'),str(idx),'--check'],check=True)
 subprocess.run(['node',str(d/'render.cjs'),str(idx)],check=True)
 assert len(list(fold.glob('f????.jpg')))==503
 dest=out/(name+'.mp4')
 subprocess.run([ff,'-y','-loglevel','error','-framerate','60','-i',str(fold/'f%04d.jpg'),'-frames:v','503','-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','6','-preset','veryfast','-crf','15','-movflags','+faststart',str(dest)],check=True)
 cap=cv2.VideoCapture(str(dest));assert [cap.get(i) for i in (3,4,5,7)]==[1920,1080,60,503]
 for i in (0,225,375,502):
  cap.set(cv2.CAP_PROP_POS_FRAMES,i);ok,frame=cap.read();assert ok
  ref=cv2.imread(str(fold/f'f{i:04}.jpg'));small=lambda a:cv2.resize(a,(480,270),interpolation=cv2.INTER_AREA).astype(float);assert abs(small(frame)-small(ref)).mean()<9
 cap.release()
tiles=Image.new('RGB',(1440,590),'#192128');draw=ImageDraw.Draw(tiles);font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',27)
for i,name in enumerate(names):
 with Image.open(d/f'v{i+1}'/'f0502.jpg') as im:tiles.paste(im.crop((960,0,1920,1080)).resize((480,540),Image.Resampling.LANCZOS),(i*480,50))
 draw.text((i*480+240,25),name,font=font,anchor='mm',fill='#f3f5f5')
tiles.save(out/'右侧构图对照.jpg',quality=93)
