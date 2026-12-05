from pathlib import Path
import numpy as np,cv2 as cv
d=Path('tmp/desk-flight')
def open_clip(p,n):
 c=cv.VideoCapture(str(p));assert c.isOpened()
 assert [round(c.get(i)) for i in (3,4,5,7)]==[1920,1080,60,n],p
 return c
def get(c,n):
 c.set(cv.CAP_PROP_POS_FRAMES,n);ok,p=c.read();assert ok,n
 return cv.resize(p,(960,540),interpolation=cv.INTER_AREA)
lead=open_clip(d/'lead/master.mp4',834);old=open_clip('tmp/desk-hypercube/sequence.mp4',834)
for n in [0,299,499]:assert np.array_equal(get(old,n),get(lead,n))
video=open_clip(d/'downward.mp4',1124);a=get(lead,833);b=get(video,0)
diff=np.abs(a.astype(float)-b).mean();print('cut delta',diff);assert diff<2.5
print('RGB at center; lead, first shot, old lead:',a[270,480,::-1],b[270,480,::-1],get(old,833)[270,480,::-1])
ref=cv.VideoCapture('剪辑/视频/paper-portal.mp4');rgb=get(ref,0)[270,480,::-1].astype(float)
paper=b[270,480,::-1].astype(float);print('reference RGB',rgb,'current RGB',paper);assert abs((paper[0]-paper[2])-(rgb[0]-rgb[2]))<8
for n in [746,777,798,814,851,880,1023,1123]:
 v=get(video,n);B,G,R=v.astype('f').transpose(2,0,1);mask=(R>120)&(R-G>70)&(R-B>65)
 count=mask[20:510,80:880].sum();print(n,count);assert count>45
# Check that changing the hinge convention while fully folded leaves geometry coincident.
f=[get(video,k).astype('f') for k in range(952,958)]
diffs=np.array([abs(i-j).mean() for i,j in zip(f,f[1:])]);print('hinge change consecutive deltas',diffs);assert diffs[2] < 2+max(diffs[1],diffs[3])
