from pathlib import Path
import json
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

w=Path(__file__).resolve().parent
plan=json.loads((w/'timing.json').read_text())
samples=[114152,114153,114196,114267,114316,114337,114631,114810,114930]
frames=[Image.open(w/f'PR-{k}.png').convert('RGB') for k in samples]
assert all(im.size==(1920,1080) for im in frames)
before,after=map(lambda im:np.asarray(im).astype(float),frames[:2])
error=float(np.abs(before-after).mean())
assert error<5, ('前镜与叠化起点不连贯',error)
quad0=114153+plan['turn']+plan['push']
clear=quad0+math.ceil((max(plan['clear'].values())+3)*60)
end=quad0+plan['frames']
assert end-clear==300
for im in frames[-3:]:
    for y in (0,540):
        for x in (0,960):
            tile=np.array(im.crop((x+24,y+20,x+934,y+515)))
            assert tile.std()>15, '分屏无内容'
tiles=Image.new('RGB',(1320,819),'#202020')
d=ImageDraw.Draw(tiles)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
for j in range(9):
    x=(j%3)*440;y=(j//3)*273;k=samples[j]
    tiles.paste(frames[j].resize((440,248),Image.Resampling.LANCZOS),(x,y))
    d.text((x+5,y+249),f'{k//3600:02d}:{k//60%60:02d}:{k%60:02d}',font=font,fill='white')
tiles.save(w/'非相对论四分屏_PR实帧.jpg',quality=94)
print('join MAE:',error,'clear:',clear,'end:',end,'frames after exit:',end-clear)
