from pathlib import Path
import gzip,json,sys
import xml.etree.ElementTree as E
import numpy as np
import cv2
from PIL import Image,ImageDraw,ImageFont

w=Path(__file__).resolve().parent
root=w.parents[1]
sys.path.insert(0,str(root/'tmp/chapter-six-intuition'))
from captions import captions

rows_src=(root/'tmp/chapter-six-intuition/verify.py').read_text('utf8')
defs=dict(gzip=gzip,E=E)
exec(rows_src[rows_src.index('def track_rows'):rows_src.index('def rgb(')],defs)
project=root/'剪辑/传送门.prproj'
assert defs['track_rows'](w/'before.prproj')==defs['track_rows'](project)
assert captions(w/'before.prproj')==captions(project)
edits=json.loads((w/'edits.json').read_text('utf8'))
for start,end,_,name in edits:
    read=cv2.VideoCapture(str(root/'剪辑/视频'/name))
    assert [read.get(k) for k in [3,4,5,7]]==[1920,1080,60,end-start]
    read.release()

def image(path):
    return Image.open(path).convert('RGB')

def compare(a,b):
    def crop(im):
        return np.asarray(im.crop((10,300,1910,930)).resize((360,126),Image.Resampling.BOX),float)
    return np.abs(crop(a)-crop(b)).mean()

errors=[]
for src in sorted(w.glob('PR-*.png')):
    frame=int(src.stem[3:])
    if frame==108926:continue
    if frame<109404:group='lattice';k=frame-108927
    else:
        k=frame-109404
        group='speed' if k<630 else 'rise' if k<1291 else 'flight-final'
    delta=compare(image(src),image(w/group/f'f{k:04d}.png'))
    assert delta<4.8,(frame,delta)
    errors.append(delta)
assert len(errors)==14,len(errors)
for a,b in [(108926,108927),(109403,109404),(110694,110695)]:
    delta=compare(image(w/f'PR-{a}.png'),image(w/f'PR-{b}.png'))
    assert delta<7,(a,b,delta)

audit=json.loads((w/'flight-final/scene.json').read_text())
initial,final=audit['worldline'][0],audit['worldline'][-1]
assert initial['state']['chart']==0 and final['state']['chart']==0
assert abs(final['U'][3]/final['U'][0]-.4)<1e-3
assert abs(audit['range']-.17202625)<1e-7

frames=[(109035,'相机向右绕'),(109335,'点阵成形'),(110784,'门从右上接近'),(110844,'扫到方块右上角'),(110884,'门沿扫过方块'),(111123,'从 B 门共速出射')]
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
sheet=Image.new('RGB',(1200,504),'#191b1d')
draw=ImageDraw.Draw(sheet)
for i,(n,label) in enumerate(frames):
    x=(i%3)*400;y=(i//3)*252
    sheet.paste(image(w/f'PR-{n}.png').resize((400,225),Image.Resampling.LANCZOS),(x,y))
    mm,ss=divmod(n//60,60)
    draw.text((x+9,y+226),f'{mm:02d}:{ss:02d}:{n%60:02d}   {label}',font=font,fill='#fafafa')
sheet.save(w/'右绕与右上扫入_PR实帧.jpg',quality=94)
print('Actual Premiere frames',len(errors)+1,'max mean color error',round(max(errors),3),'three joins verified.')
