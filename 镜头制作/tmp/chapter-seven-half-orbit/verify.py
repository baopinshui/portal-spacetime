from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import gzip,xml.etree.ElementTree as E,numpy as np,sys,json
w=Path(__file__).resolve().parent;root=w.parents[1];sys.path.insert(0,str(w.parent/'chapter-six-intuition'));from captions import captions
helper=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8');exec(helper[helper.index('def track_rows'):helper.index('def rgb(')])
pr=root/'剪辑/传送门.prproj';before=w/'before.prproj';assert track_rows(before)==track_rows(pr) and captions(before)==captions(pr)
out=Image.new('RGB',(1200,482),'#1c2023');d=ImageDraw.Draw(out);ft=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
for i,k in enumerate([108571,108631,108656,108716,108803,108926]):
 p=Image.open(w/f'PR-{k}.png').convert('RGB');ref=Image.open(w/'native'/f'f{k-108571:04}.png').convert('RGB');reg=lambda im:np.asarray(im.crop((0,0,1920,900)).resize((480,225)),float);err=np.abs(reg(p)-reg(ref)).mean();print(k,round(err,2));assert err<5
 x=400*(i%3);y=241*(i//3);out.paste(p.resize((400,225),Image.Resampling.LANCZOS),(x,y));d.text((x+4,y+225),f'{k//3600:02}:{k//60%60:02}:{k%60:02}',font=ft,fill='white')
out.save(w/'半圈环绕与衔接_PR实帧.jpg',quality=94)

for k in (108569,108570,108572,108573):
 actual=Image.open(w/f'PR-{k}.png').convert('RGB')
 native=w.parent/'chapter-seven-pyramid-debris/native'/f'f{k-107420:04d}.png' if k<108571 else w/'native'/f'f{k-108571:04d}.png'
 ref=Image.open(native).convert('RGB');err=np.abs(reg(actual)-reg(ref)).mean();print('cut frame',k,round(err,2));assert err<4
