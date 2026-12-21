from pathlib import Path
import subprocess,json,gzip,xml.etree.ElementTree as ET
from PIL import Image,ImageDraw,ImageFont
import numpy as np
d=Path('tmp/time-machine-original-framing')
fs=[d/'cue0.png',d/'before2.png',d/'cue2.png',d/'cue3.png']
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
sheet=Image.new('RGB',(1024,652),'#151719');dr=ImageDraw.Draw(sheet)
for i,(f,title) in enumerate(zip(fs,['第一次穿门前','上一版归位','修正后第一次归位','修正后第二次归位'])):
 x=i%2*512;y=i//2*326;dr.text((x+10,y+4),title,font=font,fill='white');sheet.paste(Image.open(f).resize((512,288),Image.Resampling.LANCZOS),(x,y+35))
sheet.save(d/'机位对照.jpg',quality=94)
for i,k in enumerate([1600,2171,2333,2644]):
 ref=Path('tmp/time-machine-pass/delivery/f1600.jpg') if i==0 else d/'delivery'/f'f{k:04}.jpg'
 a,b=[np.array(Image.open(f).convert('RGB').resize((480,270)),float)[20:200,85:450] for f in [d/f'cue{i}.png',ref]]
 cc=np.corrcoef(a.ravel(),b.ravel())[0,1];print(k,cc);assert cc>.98
root=ET.fromstring(gzip.open('剪辑/传送门.prproj','rb').read())
for name in ['过顶回到首次侧后机位','侧后远景再次穿门']:
 p=Path('剪辑/视频')/('第四节_时间机器_'+name+'.mp4');assert str(p.resolve()) in {n.text for n in root.iter('ActualMediaFilePath')}
