import gzip
import sys
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from film import c,w,project,out,start,cuts,checks,json

shared=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(shared))
from captions import captions
s=(shared/'verify.py').read_text('utf8')
exec(s[s.index('def track_rows'):s.index('before=w/')])
before=w/'before.prproj'
after=project/'传送门.prproj'
rows=track_rows(after)
for a,b,_ in cuts:
    rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))
assert rows==track_rows(before)
caps=captions(after)
assert caps==captions(before)
assert [(a,b) for a,b,_ in caps if start<=a<cuts[-1][1]]==[(a,b) for a,b,_ in cuts]

route=json.loads((c/'route.json').read_text())
p=route['frames']
chart=np.array([f['state']['chart'] for f in p])
seams=np.where(np.diff(chart)!=0)[0]+1
assert np.all(abs(seams-[193,581])<=1) and chart.max()==1
deepest=max(range(seams[0],seams[1]),key=lambda i:p[i]['loc'][2])
assert abs(deepest-422)<2
assert abs(p[581]['loc'][0]-p[193]['loc'][0])<.3
u=np.array(p[0]['U'])
assert .06<np.linalg.norm(u[1:]/u[0])<.07
errs=[]
for k in [-1]+checks:
    frame=c/'program'/f'pr-{start+k}.png'
    reference=(out/f'f{k:04d}.jpg') if k>=0 else c.parent/'portal-ch6-question-glyph/desk/f0555.jpg'
    d=abs(rgb(frame)-rgb(reference)).mean()
    assert d<4,(k,d)
    errs.append(d)
    if k>=75:
        with Image.open(frame) as image:
            strip=np.asarray(image.convert('RGB'))[80:800,959:961]
            assert strip.min()>215
sheet=Image.new('RGB',(1200,258),'#252729')
draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
for i,(k,title) in enumerate([(193,'被 A 门扫入'),(422,'在门内折返'),(669,'从 A 门弹出')]):
    with Image.open(c/'program'/f'pr-{start+k}.png') as im:
        sheet.paste(im.resize((400,225),Image.Resampling.LANCZOS),(i*400,0))
    draw.text((200+i*400,241),title,fill='white',font=font,anchor='mm')
sheet.save(w/'分屏折返.jpg',quality=96)
print('Native samples',len(errs),'peak MAE',round(max(errs),3),'entry/turn/exit',seams[0],deepest,seams[1])
