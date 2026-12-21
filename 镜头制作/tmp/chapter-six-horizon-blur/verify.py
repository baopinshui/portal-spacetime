from pathlib import Path
import gzip,sys,json,xml.etree.ElementTree as E
import numpy as np,cv2
from PIL import Image,ImageDraw
w=Path(__file__).resolve().parent;src=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(src));from captions import captions
s=(src/'verify.py').read_text('utf8');ns=dict(gzip=gzip,E=E);exec(s[s.index('def track_rows'):s.index('def rgb(')],ns)
p=w.parents[1]/'剪辑/传送门.prproj';before=w/'before.prproj';rows=ns['track_rows'](p)
rows.remove(('传送门','VideoClipTrack','0','ClipItems',105145*4233600000,106028*4233600000));rows.remove(('传送门','VideoClipTrack','1','ClipItems',105316*4233600000,105685*4233600000));assert rows==ns['track_rows'](before)
caps=captions(p);assert caps==captions(before)
assert [(a,b) for a,b,t in caps if t.startswith(('众所周知的，永恒KN','那此处，门上'))]==[(105316,105685),(105685,106028)]
ks=[-1,0,170,171,192,214,305,391,496,519,539,540,611,882]
def pr(k):
    im=Image.open(w/'program'/('pr-'+str(105145+k)+'.png')).convert('RGB');assert im.size==(1920,1080);return im
def raw(k):return Image.open(w/'full'/f'f{k:04d}.jpg')
def small(im):return np.asarray(im.crop((0,0,1920,925)).resize((640,308)),float)
def sharp(im):
    a=np.concatenate([np.array(im.convert("L").crop(b),np.float32) for b in [(5,5,296,940),(1624,5,1915,940)]],axis=0)
    return sum(np.abs(cv2.Sobel(a,cv2.CV_32F,*direction)).mean() for direction in [(1,0),(0,1)])
cams=json.loads((w/'route.json').read_text('utf8'))['rows'];assert all(r['q']==cams[541]['q'] and r['U']==[1.,0.,0.,0.] for r in cams[541:])
errors=[np.abs(small(pr(k))-small(raw(k))).mean() for k in [0,170,171,540,611,882]]
assert max(errors)<5,errors
ratios=[sharp(pr(k))/sharp(raw(k)) for k in [212,305,391,496]]
assert max(ratios)<.46,ratios
assert np.abs(small(pr(-1))-small(pr(0))).mean()<7

paper=w.parents[1]/'剪辑/视频/第六节_Bi与Cao原文_翻阅至视界阴影图14.mp4'
cap=cv2.VideoCapture(str(paper))
for k in [212,345,470,496]:
    cap.set(cv2.CAP_PROP_POS_FRAMES,k-171)
    ok,bgr=cap.read();assert ok
    expected=np.asarray(Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)).resize((649,433)),float)
    got=np.asarray(pr(k).crop((311,107,1609,973)).resize((649,433)),float)
    diff=abs(got-expected).mean();assert diff<6,(k,diff)
cap.release()
sheet=Image.new('RGB',(2*660,3*395),'#171a1f');d=ImageDraw.Draw(sheet)
for j,k in enumerate([170,212,235,345,496,540]):
    x=j%2*660;y=j//2*395;f=105145+k
    sheet.paste(pr(k).resize((660,371),Image.Resampling.LANCZOS),(x,y));d.text((x+8,y+375),f'00:{f//3600:02}:{f//60%60:02}:{f%60:02}')
sheet.save(w/'论文翻阅与B门转场PR实帧.jpg',quality=94)
print('Verified footage, paper framing, caption seams, clear-frame error',max(errors),'and blurred side ratios',ratios)
