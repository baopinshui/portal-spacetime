from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,sys,json
w=Path(__file__).resolve().parent
def load(n):return Image.open(w/f'PR-{114931+n}.png').convert('RGB')
p,c=load(-1),load(0);assert p.size==c.size==(1920,1080)
# Top edge excludes the subtitle change at the joining cut.
diff=np.mean(np.abs(np.asarray(p,dtype=float)[:840]-np.asarray(c,dtype=float)[:840]))
print('四分屏接缝前后 RGB 平均差',round(diff,3),flush=True)
assert diff<9
frames=[(0,'四分屏起点'),(68,'右上格展开并叠化'),(143,'方块初态后方'),(317,'翻转门扫过方块'),(634,'外侧角滞留'),(713,'上角脱门'),(858,'方块完全出门'),(990,'出门后提速'),(1124,'跟拍方块旋转')]
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17);sheet=Image.new('RGB',(1440,3*310),(27,27,29));d=ImageDraw.Draw(sheet)
for j,(k,caption) in enumerate(frames):
 im=load(k);assert im.size==(1920,1080) and np.asarray(im).std()>20
 x,y=j%3*480,j//3*310;n=114931+k;tc=f'{n//3600:02d}:{n%3600//60:02d}:{n%60:02d}'
 sheet.paste(im.resize((480,270),Image.Resampling.LANCZOS),(x,y));d.text((x+8,y+277),tc+'   '+caption,font=font,fill='white')
sheet.save(w/'偏心翻转门慢放与旋转_PR实帧.jpg',quality=94)
