import gzip,json,sys
import xml.etree.ElementTree as E
import cv2
import numpy as np
from PIL import Image
from revise import w,c,checks,start,project

shared=w.parent/'chapter-six-intuition'
sys.path.insert(0,str(shared))
from captions import captions
source=(shared/'verify.py').read_text('utf8')
exec(source[source.index('def track_rows'):source.index('before=w/')])
before=w/'before.prproj';after=project/'传送门.prproj'
assert track_rows(before)==track_rows(after) and captions(before)==captions(after)
p=json.loads((c/'route.json').read_text())['frames']
t=np.array([f['T'] for f in p]);err=np.max(abs(np.diff(t)-1/60))
assert err<1e-6
charts=np.array([f['state']['chart'] for f in p])
seams=np.where(np.diff(charts)!=0)[0]+1
assert len(seams)==2 and charts.max()==1 and charts[-1]==0
order=np.array([v['loc'][2] for v in p])
turn=int(seams[0]+np.argmax(order[seams[0]:seams[1]]))
assert 365<turn<425 and 500<seams[-1]<580
heading=np.unwrap([np.arctan2((1 if v['state']['chart'] else -1)*v['forward'][1],v['forward'][0]) for v in p])
assert np.max(np.abs(np.rad2deg(np.diff(heading))))<1
clockmarks=np.where(np.diff([abs(v['loc'][0])>2 for v in p]))[0]+1
assert any(582<=i<=604 for i in clockmarks)

def shape(im,posFile,rightX):
    x,y=np.rint(json.loads(posFile.read_text())['where']).astype(int)
    x+=rightX
    with Image.open(im) as img:
        area=np.array(img.convert('RGB').crop((x-88,y-88,x+88,y+88)))
    mask=area.max(2)<115
    assert mask.sum()>75
    return mask

def difference(a,b):
    one=cv2.distanceTransform((~a).astype('uint8'),cv2.DIST_L2,5)[b]
    two=cv2.distanceTransform((~b).astype('uint8'),cv2.DIST_L2,5)[a]
    return max(np.quantile(one,.98),np.quantile(two,.98))

scores=[]
for k in checks:
    f=f'f{k:04}.jpg'
    im=c/'program'/f'pr-{start+k}.png'
    diff=abs(rgb(im)-rgb(c/'composite'/f)).mean()
    assert diff<4,(k,diff)
    if 582<=k<=604:
        mask=shape(im,c/'desk'/(f+'.json'),960)
        if k>582:scores.append(difference(last,mask))
        last=mask
assert max(scores)<3.5,scores
last=None;all_tail=[]
for k in range(550,670):
    f=c/'desk'/f'f{k:04}.jpg'
    mask=shape(f,f.with_suffix('.jpg.json'),0)
    if last is not None:all_tail.append(difference(last,mask))
    last=mask
assert max(all_tail)<3.5,(np.argmax(all_tail)+551,max(all_tail))
print('Verified native samples',len(checks),'entry, turn, exit',seams[0],turn,seams[1],
      'maximum clock error (microseconds)',round(err*1e6,3),'maximum adjacent outline displacement (pixels)',round(max(all_tail),2))
