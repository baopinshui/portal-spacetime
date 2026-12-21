from pathlib import Path
import numpy as np,cv2 as cv
d=Path('tmp/desk-half')
def cap(p,n):
 c=cv.VideoCapture(str(p));assert c.isOpened() and [round(c.get(x)) for x in (3,4,5,7)]==[1920,1080,60,n],p
 return c
def get(c,n):
 c.set(1,n);ok,v=c.read();assert ok;return cv.resize(v,(960,540),interpolation=cv.INTER_AREA)
le=cap(d/'lead/master.mp4',834);main=cap(d/'master.mp4',1124);prev=cap('tmp/desk-flight/lead/master.mp4',834);before=cap(d/'downward.mp4',1124)
for k in [0,250,499]:assert np.array_equal(get(le,k),get(prev,k))
for k in [0,300,664]:assert np.array_equal(get(main,k),get(before,k))
a,b=get(le,833),get(main,0)
delta=np.abs(a.astype('f')-b).mean();assert delta<2.5;print('seam mean RGB delta',delta)
def sheet(p):
 v=cv.cvtColor(p,cv.COLOR_BGR2HSV);m=((v[:,:,1]<32)&(v[:,:,2]>177)).astype('uint8')
 n,l,stats,ctr=cv.connectedComponentsWithStats(m)
 center=l[270,480];assert center>0
 return stats[center,cv.CC_STAT_AREA],ctr[center]
oldArea,oldCtr=sheet(get(prev,833));area,ctr=sheet(a);ratio=area/oldArea
print('on-desk screen area ratio',ratio);assert .20<ratio<.30
for n in (760,794,840,1030,1123):
 p=get(main,n);bb,gg,rr=p.astype(float).transpose(2,0,1);red=(rr-gg>60)&(rr-bb>60)&(rr>115);assert red[95:465,200:765].sum()>35,n
