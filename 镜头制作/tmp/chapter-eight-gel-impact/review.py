from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET
import gzip,sys,os,json
from PIL import Image
import numpy as np
w=Path(__file__).resolve().parent
os.chdir(w.parents[1])
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions
s=(w.parent/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
exec(s[s.index('def contents'):s.index('def alpha')])
before=w/'before.prproj'
after=Path('剪辑/传送门.prproj')
rows=json.loads((w/'edits.json').read_text('utf8'))
a,b=map(contents,[before,after])
print('removed',a-b,'added',b-a)
assert not a-b and b-a==Counter(video_row(v,l,r,name) for l,r,name,_,v in rows)
cap=captions(after)
from subtitle import old,new,srt
assert cap==captions(before)
original=captions(w/'before-subtitle.prproj')
assert original[483]==(135994,136311,old)
original[483]=(135994,136311,new)
assert cap==original and srt.read_bytes()==(w/'before-subtitle.srt').read_bytes().replace(old.encode(),new.encode())
print(len(cap),cap[482:485])
files=sorted(w.glob("pr-*.png"))
sheet=Image.new('RGB',(1440,270*((len(files)+2)//3)))
for j,file in enumerate(files):
    pic=Image.open(file).convert('RGB')
    assert pic.size==(1920,1080)
    sheet.paste(pic.resize((480,270)),(480*(j%3),270*(j//3)))
    if j<2:
        arr=np.asarray(pic)[:950].astype(float)
        if j==1:print('cut mean difference',abs(arr-previous).mean())
        previous=arr
sheet.save(w/'proof.jpg',quality=96,subsampling=0)
print([f.stem for f in files])
