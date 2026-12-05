import base64,gzip,sys
import xml.etree.ElementTree as E
from lxml import etree as X
import numpy as np
from PIL import Image
from film import w,c,project,cuts,checks,proof,out
from captions_red import allblocks,styles

prev=w.parent/'chapter-six-intuition';sys.path.insert(0,str(prev))
from captions import captions
s=(prev/'verify.py').read_text('utf8')
exec(s[s.index('def track_rows'):s.index('before=w/')])
before=w/'before-传送门.prproj';after=project/'传送门.prproj'
rows=track_rows(after)
for a,b,n in cuts:rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))
assert rows==track_rows(before) and captions(before)==captions(after)
def blocks(p):
    root=X.fromstring(gzip.decompress(p.read_bytes()))
    return {int(item.findtext('.//Start') or 0):base64.b64decode(data.text) for item,data in allblocks(root)}
old,new=blocks(before),blocks(after);assert old.keys()==new.keys()
hits=0
for key,raw in old.items():
    if '貌似'.encode() not in raw:
        assert new[key]==raw
        continue
    source=styles(raw);segments=styles(new[key])
    assert ''.join(t for t,_ in segments)==''.join(t for t,_ in source)
    for text,attrs in segments:
        target=dict(source[0][1])
        if text=='貌似':
            target.update(fill_color_present=True,fill_color={'r':255,'g':0,'b':0});hits+=1
        assert attrs==target
assert hits==6
for f in (c/'after').glob('*.png'):
    a=np.asarray(Image.open(f).convert('RGB'),dtype='int16')
    b=np.asarray(Image.open(c/'before'/f.name).convert('RGB'),dtype='int16')
    changed=np.abs(a-b).max(2)>20
    y,x=np.nonzero(changed)
    red=(a[:,:,0]>150)&(a[:,:,1]<90)&(a[:,:,2]<90)&changed
    assert red.sum()>1500 and np.ptp(x)<90 and np.ptp(y)<45 and y.min()>950
err=[]
for k in checks:
    diff=abs(rgb(proof/f'pr-{82707+k}.png')-rgb(out/f'f{k:04}.jpg')).mean()
    assert diff<4,(k,diff);err.append(diff)
sheet=Image.new('RGB',(1200,450))
for i,k in enumerate([24,129,216,252,395,659]):
    with Image.open(proof/f'pr-{82707+k}.png') as im:
        sheet.paste(im.resize((400,225),Image.Resampling.LANCZOS),(400*(i%3),225*(i//3)))
sheet.save(w/'PR纸面演示.jpg',quality=95)
print('Verified',len(old),'captions,',hits,'red words,',len(err),'program frames, peak error',round(max(err),3))
