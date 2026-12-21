from pathlib import Path
import gzip,sys,json,xml.etree.ElementTree as E
from PIL import Image,ImageDraw
import cv2,numpy as np
w=Path(__file__).resolve().parent;shared=w.parent/'chapter-six-intuition';sys.path.insert(0,str(shared));from captions import captions
base=w/'before-orbit.prproj';project=w.parents[1]/'剪辑/传送门.prproj'
src=(shared/'verify.py').read_text('utf8');ns=dict(gzip=gzip,E=E);exec(src[src.index('def track_rows'):src.index('def rgb(')],ns);tr=ns['track_rows'](project)
start,end,T=107400,107826,4233600000
assert tr==ns['track_rows'](base);assert captions(project)==captions(base)
assert [(a,b) for a,b,t in captions(project) if start<=a<end]==[(107400,107548),(107548,107826)]
audit=json.loads((w/'orbit/scene.json').read_text());assert len(audit['mouths'])==2
for j,m in enumerate(audit['mouths']):
    assert m['velocity']==[0,0,0] and 'motion' not in m
    for checks in audit['checks']:
        assert not checks[j]['active'] and checks[j]['w']==[0,0,0]
        assert np.max(abs(np.array(checks[j]['frame'])-audit['checks'][0][j]['frame']))<1e-10
        assert np.max(abs(np.array(checks[j]['center'])-m['center']))<1e-10
def pr(k):
    im=Image.open(w/'orbit-program'/f'pr-{start+k}.png').convert('RGB');assert im.size==(1920,1080);return im
def arr(im):return np.asarray(im.crop((0,0,1920,935)).resize((480,234)),float)
video=cv2.VideoCapture(str(w.parents[1]/'剪辑/视频/第六节_从问号描边拉远回到构造原则_双门静止镜头环绕.mp4'))
ks=[0,24,58,100,136,148,220,287,355,425]
errors=[]
for k in ks:
    video.set(1,k);ok,v=video.read();assert ok;errors.append(np.abs(arr(pr(k))-arr(Image.fromarray(v[:,:,::-1]))).mean())
video.release();assert max(errors)<6,errors
assert np.abs(arr(pr(0))-arr(pr(-1))).mean()<1
poses=audit['poses'];q=np.array([z['q'] for z in poses]);piv=np.array(audit['pivot']);aim=np.array([z['aim'] for z in poses])
assert np.linalg.norm(q[0]-audit['reference']['q'])<1e-9 and np.linalg.norm(aim[0]-audit['reference']['aim'])<1e-9
offset=(q-piv)[:,[0,2]];ang=np.unwrap(np.arctan2(offset[:,0],offset[:,1]))
assert len(ang)==426 and np.max(abs(np.diff(ang)+np.pi/2700))<1e-10 and np.ptp(np.linalg.norm(offset,axis=1))<1e-9
assert np.ptp(q[:,1])==0 and np.ptp(np.linalg.norm(aim-q,axis=1))<1e-10
def strips(im):
    return np.asarray(im.crop((0,770,1920,925)).resize((480,40)),float)
def foreground(im):
    return np.array(im.crop((103,313,867,721)),float)
frames=[pr(k) for k in [148,220,287,355,425]]
motion=[abs(strips(a)-strips(b)).mean() for a,b in zip(frames,frames[1:])]
steady=abs(foreground(frames[0])-foreground(frames[-1])).mean()
assert min(motion)>4 and steady<2,(motion,steady)
def tc(f):return f'00:{f//3600:02}:{f//60%60:02}:{f%60:02}'
sheet=Image.new('RGB',(3*480,2*296),'#171b20');d=ImageDraw.Draw(sheet)
for j,k in enumerate([24,58,136,220,355,425]):
    x=480*(j%3);y=296*(j//3);sheet.paste(pr(k).resize((480,270),Image.Resampling.LANCZOS),(x,y));d.text((x+6,y+275),tc(start+k))
sheet.save(w/'双门静止_背景环绕_PR实帧.jpg',quality=94)
print('Verified',tc(start),tc(end),'program vs media',max(errors),'background movement',motion,'card delta',steady,'orbit degrees',np.degrees(ang[-1]-ang[0]))
