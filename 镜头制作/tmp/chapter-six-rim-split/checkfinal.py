from pathlib import Path
import json,gzip,sys,xml.etree.ElementTree as E
import numpy as np
from PIL import Image,ImageDraw
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions
root=w.parents[1]
src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8');ns=dict(gzip=gzip,E=E)
exec(src[src.index('def track_rows'):src.index('def rgb(')],ns)
dst=root/'剪辑/传送门.prproj';before=w/'before.prproj';rows=ns['track_rows'](dst)
for track,b in [(0,104443),(1,103810)]:rows.remove(('传送门','VideoClipTrack',str(track),'ClipItems',103786*4233600000,b*4233600000))
assert rows==ns['track_rows'](before)
assert [list(x) for x in captions(dst)]==json.loads((w/'expected.json').read_text('utf8'))
keys=[103785,103786,103866,103953,104100,104309,104442]
def read(k):
    img=Image.open(w/'program'/f'pr-{k}.png').convert('RGB')
    assert img.size==(1920,1080)
    return img
def small(im):return np.asarray(im.crop((0,0,1920,925)).resize((480,232)),float)
seam=np.mean(np.abs(small(read(keys[0]))-small(read(keys[1]))))
assert seam<7,seam
for k in keys[2:]:
    delta=np.mean(np.abs(small(read(k))-small(Image.open(w/'full'/f'f{k-103786:04d}.jpg'))))
    assert delta<5.5,(k,delta)
sheet=Image.new('RGB',(1200,3*361),'#171b20');d=ImageDraw.Draw(sheet)
for j,k in enumerate(keys[1:]):
    x=j%2*600;y=j//2*361
    sheet.paste(read(k).resize((600,337),Image.Resampling.LANCZOS),(x,y));d.text((x+8,y+340),f'00:{k//3600:02}:{k//60%60:02}:{k%60:02}')
sheet.save(w/'双门分屏PR实帧.jpg',quality=94)
print('Verified caption text and timing, both inserted clips, and 7 Premiere exports. Seam MAE',seam)
