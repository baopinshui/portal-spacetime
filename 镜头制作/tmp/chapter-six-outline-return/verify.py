from pathlib import Path
import gzip,sys,json,xml.etree.ElementTree as E
from PIL import Image,ImageDraw
import cv2,numpy as np
w=Path(__file__).resolve().parent;shared=w.parent/'chapter-six-intuition';sys.path.insert(0,str(shared));from captions import captions
base=w/'before.prproj';project=w.parents[1]/'剪辑/传送门.prproj'
src=(shared/'verify.py').read_text('utf8');ns=dict(gzip=gzip,E=E);exec(src[src.index('def track_rows'):src.index('def rgb(')],ns);tr=ns['track_rows'](project)
start,end,T=107400,107826,4233600000
tr.remove(('传送门','VideoClipTrack','0','ClipItems',start*T,end*T))
assert tr==ns['track_rows'](base);assert captions(project)==captions(base)
assert [(a,b) for a,b,t in captions(project) if start<=a<end]==[(107400,107548),(107548,107826)]
audit=json.loads((w/'probe/scene.json').read_text());assert len(audit['mouths'])==2
for j,m in enumerate(audit['mouths']):
    assert m['velocity']==[0,0,0] and 'motion' not in m
    for checks in audit['checks']:
        assert not checks[j]['active'] and checks[j]['w']==[0,0,0]
        assert np.max(abs(np.array(checks[j]['frame'])-audit['checks'][0][j]['frame']))<1e-10
        assert np.max(abs(np.array(checks[j]['center'])-m['center']))<1e-10
def pr(k):
    im=Image.open(w/'program'/f'pr-{start+k}.png').convert('RGB');assert im.size==(1920,1080);return im
def arr(im):return np.asarray(im.crop((0,0,1920,935)).resize((480,234)),float)
video=cv2.VideoCapture(str(w.parents[1]/'剪辑/视频/第六节_从问号描边拉远回到构造原则.mp4'))
ks=[0,12,24,42,58,76,99,136,148,250,425]
errors=[]
for k in ks:
    video.set(1,k);ok,v=video.read();assert ok;errors.append(np.abs(arr(pr(k))-arr(Image.fromarray(v[:,:,::-1]))).mean())
video.release();assert max(errors)<6,errors
assert np.abs(arr(pr(0))-arr(pr(-1))).mean()<1
assert np.abs(arr(pr(425))-arr(pr(148))).mean()<2
# Compare the two bordered cards and the actual question/verdict area to the supplied reference.
ref=np.array(Image.open(Path.home()/'AppData/Local/Temp/codex-clipboard-440bd8a7-fe2a-4da5-b7ac-15f64fc85e2c.png').convert('RGB'),float)
actual=np.asarray(pr(250).resize((734,413),Image.Resampling.LANCZOS),float)[1:370]
diffs=[]
for x0,y0,x1,y1 in [(40,119,330,262),(401,119,690,262),(351,176,381,219),(156,262,218,304),(530,264,568,307)]:
    diffs.append(np.abs(actual[y0:y1,x0:x1]-ref[y0:y1,x0:x1]).mean())
assert max(diffs[:2])<10 and max(diffs[2:])<45,diffs
def tc(f):return f'00:{f//3600:02}:{f//60%60:02}:{f%60:02}'
sheet=Image.new('RGB',(3*480,2*296),'#171b20');d=ImageDraw.Draw(sheet)
for j,k in enumerate([0,24,58,76,99,148]):
    x=480*(j%3);y=296*(j//3);sheet.paste(pr(k).resize((480,270),Image.Resampling.LANCZOS),(x,y));d.text((x+6,y+275),tc(start+k))
sheet.save(w/'问号描边拉远_PR实帧.jpg',quality=94)
print('Verified',tc(start),tc(end),'program vs media',max(errors),'cards and glyphs',diffs)
