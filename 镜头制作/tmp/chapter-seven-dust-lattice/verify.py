from pathlib import Path
import json,sys,gzip,xml.etree.ElementTree as E
import numpy as np
from PIL import Image,ImageDraw,ImageFont
w=Path(__file__).resolve().parent;root=w.parents[1];sys.path.insert(0,str(w.parent/'chapter-six-intuition'));from captions import captions
src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8');exec(src[src.index('def track_rows'):src.index('def rgb(')])
before=w/'before.prproj';after=root/'剪辑/传送门.prproj';rows=track_rows(after);t=4233600000
rows.remove(('传送门','VideoClipTrack','0','ClipItems',108927*t,109404*t));assert rows==track_rows(before)
caps=captions(after);assert caps==captions(before) and (109218,109404,'我们称其为一个立方体尘埃。') in caps
files=sorted(w.glob('PR-*.png'));assert len(files)==9
out=Image.new('RGB',(1200,726),'#1c2023');font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14);draw=ImageDraw.Draw(out)
def region(im):return np.asarray(im.crop((0,0,1920,900)).resize((480,225)),float)
for i,p in enumerate(files):
 k=int(p.stem[3:]);n=k-108927;reference=w/'native'/f'f{n:04d}.png' if n>=0 else w.parent/'chapter-seven-half-orbit/native/f0355.png'
 im=Image.open(p).convert('RGB');ref=Image.open(reference).convert('RGB');err=np.abs(region(ref)-region(im)).mean();assert err<5,(k,err)
 x=i%3*400;y=i//3*242;out.paste(im.resize((400,225),Image.Resampling.LANCZOS),(x,y));draw.text((x+5,y+224),f'{k//3600:02}:{k//60%60:02}:{k%60:02}',font=font,fill='white')
out.save(w/'蓝色尘埃点阵_PR实帧.jpg',quality=95)
print('Timeline matched captions and 9 PR frames')
