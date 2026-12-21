from pathlib import Path
import gzip,xml.etree.ElementTree as E,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build import w,start,end,overlay,bg
from top import state,layer,height
from PIL import Image,ImageFont,ImageDraw
import numpy as np
sys.path.insert(0,str(w.parent/'chapter-six-intuition'));from captions import captions
src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8');exec(src[src.index('def track_rows'):src.index('def rgb(')])
before=w/'formula-only/before.prproj';after=w.parents[1]/'剪辑/传送门.prproj';T=4233600000
rows=track_rows(after)

assert rows==track_rows(before) and captions(before)==captions(after)
files=sorted((w/'formula-only').glob('PR-*.png'));assert len(files)>=5
comparisons=[]
for p in files:
 f=int(p.stem[3:]);k=f-start
 ref=Image.open(w/'native'/f'f{k:04d}.png' if k>=0 else w.parent/'chapter-seven-dust-lattice/native/f0476.png').convert('RGB')
 if k>=0:
  fg=np.asarray(layer(*state(k)),np.float32)/255;bg=np.asarray(ref.crop((0,0,1920,height)),np.float32)/255
  a=fg[:,:,3:4];mix=(fg[:,:,:3]**2.4*a+bg**2.4*(1-a))**(1/2.4)
  ref.paste(Image.fromarray(np.rint(mix*255).astype('uint8')),(0,0))
 actual=Image.open(p).convert('RGB')
 for rect in [(0,0,1920,270),(0,310,1920,930)]:
  reg=lambda im:np.asarray(im.crop(rect).resize(((rect[2]-rect[0])//4,(rect[3]-rect[1])//4)),float)
  error=np.abs(reg(actual)-reg(ref)).mean();assert error<5.3,(f,rect,error);comparisons.append(error)
view=[p for p in files if start+45<=int(p.stem[3:])<end-16]
out=Image.new('RGB',(1350,((len(view)+2)//3)*277),'#1b1c1d');d=ImageDraw.Draw(out);ft=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
for i,p in enumerate(view):
 k=int(p.stem[3:]);x=i%3*450;y=i//3*277;out.paste(Image.open(p).convert('RGB').resize((450,253),Image.Resampling.LANCZOS),(x,y));d.text((x+5,y+254),f'{k//3600:02}:{k//60%60:02}:{k%60:02}',font=ft,fill='white')
out.save(w/'出射速度推导_PR实帧.jpg',quality=95);print('PR verification',len(files),'frames',max(comparisons))
