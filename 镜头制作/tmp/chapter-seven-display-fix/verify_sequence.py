from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
w=Path('tmp/chapter-seven-display-fix');font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
def pic(tag,k):return Image.open(w/tag/f'f{k}.png').convert('RGB')
def mean(k,box=None):
 A=pic('BEFORE',k);B=pic('AFTER',k)
 if box:A=A.crop(box); B=B.crop(box)
 return np.mean(np.abs(np.asarray(A).astype(np.int16)-np.asarray(B)))
for k in (109283,111780,113147,113306,116076,116114,117250,117855,119590,120487,120540):
 print(k,round(mean(k),3))
for k in (109283,116114,120540):assert mean(k)<2.2,k
assert mean(111780,(20,200,140,800))<1.5
assert mean(111780,(450,300,1400,730))>10
assert mean(116076,(1350,180,1800,940))<2 and mean(116076,(80,180,550,940))>10
assert mean(120487,(1350,180,1800,940))<2 and mean(120487,(80,180,550,940))>10
after=pic('AFTER',113306);print('sky/raster purple',after.getpixel((900,30)),after.getpixel((1720,800)))
im=Image.new('RGB',(1200,736),'#171b20');d=ImageDraw.Draw(im)
for i,(k,label) in enumerate([(111780,'尘埃回放小窗'),(113306,'介质正中翻转'),(117855,'曲率与推导'),(119590,'弹道凝胶与钢')]):
 x=i%2*600;y=i//2*368
 im.paste(pic('AFTER',k).resize((600,338),Image.Resampling.LANCZOS),(x,y+30))
 d.text((x+10,y+1),f'{k//3600:02}:{k//60%60:02}:{k%60:02}　{label}',font=font,fill='white')
im.save(w/'第七节修正后时间线实帧.jpg',quality=94)
