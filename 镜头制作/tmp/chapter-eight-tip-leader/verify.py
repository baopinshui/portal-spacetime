from render import *
from collections import Counter
import gzip,xml.etree.ElementTree as ET
code=(here.parent/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
exec(code[code.index('def contents'):code.index('def alpha')])
prior=here/'引线改为跟随末端前.prproj'
before,after=contents(prior),contents(project)
rows=[(begin,join),(join,end)]
assert before-after==Counter(video_row(0,*r,n) for r,n in zip(rows,old))
assert after-before==Counter(video_row(0,*r,n) for r,n in zip(rows,names))
assert captions(prior)==captions(project)
links=[i.text for i in ET.fromstring(gzip.decompress(project.read_bytes())).iter('ActualMediaFilePath')]
assert all(str(media/n) in links and (media/n).is_file() for n in names)
print('other events, captions',sum((before&after).values()),len(captions(project)))
def frame(f,tag='after'):
    im=cv2.imdecode(np.fromfile(here/f'{tag}-{f}.png',np.uint8),1)
    assert im.shape==(1080,1920,3)
    return im
def avg(a,b):
    return float(cv2.absdiff(a,b).mean())
shots=sorted(int(f.stem.split('-')[1]) for f in here.glob('after-*.png'))
assert len(shots)==36
baseline=frame(126504)
errors=[]
heat=art.heat_image()
for f in shots:
    shot=frame(f)
    if f in (begin-1,end):
        assert avg(shot,frame(f,'before'))==0
        continue
    if f>=join+53 or f==begin:
        mae=avg(shot,frame(f,'before'))
        print('match original',f,round(mae,3))
        assert mae<2
    if begin+32<=f<join:
        for ya,yb,xa,xb in [(590,622,720,842),(629,659,720,778),(631,659,873,919)]:
            err=avg(shot[ya:yb,xa:xb],baseline[ya:yb,xa:xb])
            assert err<3,(f,err)
    if f<join+53:
        image=render(f-begin) if f<join else Image.blend(render(land),heat,art.ease(join,join+53,f))
        ideal=cv2.cvtColor(np.array(image),cv2.COLOR_RGB2BGR)
        err=avg(shot[130:932,588:1330],ideal[130:932,588:1330])
        errors.append(err)
        if 0<f-begin<dur:
            _,_,tip,_=state(f-begin)
            x,y=np.rint(tip).astype(int)
            assert shot[y-2:y+3,x-2:x+3].mean()<80,(f,tip,shot[y,x])
print('max mean channel error',max(errors))
assert max(errors)<4
def sheet(keys,out):
    thumbs=[cv2.resize(frame(f),(512,288),interpolation=cv2.INTER_AREA) for f in keys]
    page=np.vstack([np.hstack(thumbs[i:i+2]) for i in range(0,len(keys),2)])
    cv2.imencode('.jpg',page,[1,96])[1].tofile(here/out)
sheet([126169,126504,126526,126527,126692,126732,126834,126851],'PR实帧.jpg')
print('36 premiere frames OK, path, transition and neighbors')

