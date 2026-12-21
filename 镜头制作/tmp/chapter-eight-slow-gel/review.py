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
print("Replaced",len(a-b),len(b-a))
assert a-b==Counter(video_row(v,l,r,old) for l,r,old,name,v in rows if old) and b-a==Counter(video_row(v,l,r,name) for l,r,old,name,v in rows)
cap=captions(after)
assert cap==captions(before)
print(len(cap),cap[490:493])
files=sorted(w.glob("pr-*.png"))
assert len(files)==15
sheet=Image.new('RGB',(1440,270*((len(files)+2)//3)))
for j,file in enumerate(files):
    pic=Image.open(file).convert('RGB')
    assert pic.size==(1920,1080)
    sheet.paste(pic.resize((480,270)),(480*(j%3),270*(j//3)))
    if file.stem in ("pr-137928","pr-137929"):
        arr=np.asarray(pic)[:950].astype(float)
        if file.stem=="pr-137929":print('cut mean difference',abs(arr-previous).mean())
        previous=arr
sheet.save(w/'proof.jpg',quality=96,subsampling=0)
print([f.stem for f in files])
