import numpy as np,cv2 as c,os,sys
from pathlib import Path
c.setNumThreads(3)
def im(t):return c.imread(str(next(Path(os.environ['TEMP']).glob('codex-clipboard-'+t+'*.png'))))
def small(a):return c.resize(a,(319,180),interpolation=c.INTER_AREA)[19:153,45:274]
a,b=im('5539fa4e'),im('ed23429a')
print(a.shape,b.shape)
source=sys.argv[1] if len(sys.argv)>1 else 'excerpt'
x=small(a[12:730,16:1292]);y=small(b[-718:,:1276])
cap=c.VideoCapture(source+'.mkv')
cmp=[];sheet=[];last=None;dates=[]
while True:
 ok,r=cap.read()
 if not ok:break
 k=len(cmp)
 if k%60==0:sheet.append(c.resize(r,(272,153),interpolation=c.INTER_AREA))
 z=small(r)
 cmp.append([c.absdiff(z,x).mean(),c.absdiff(z,y).mean(), c.absdiff(z,last).mean() if k else 0])
 if k<220:dates.append(r[675:702,123:168])
 last=z
print('frames',len(cmp));t=np.array(cmp);print(t.argmin(axis=0),t.min(axis=0));print('pairs',np.argmin(t[:-480,0]+t[480:,1]))
c.imwrite(source+'-thumb.jpg',np.vstack([np.hstack(sheet[j:j+4]) for j in range(0,len(sheet)-3,4)]))
c.imwrite(source+'-time.png',np.vstack([np.hstack(dates[j:j+60:5]) for j in range(0,len(dates)-59,60)]))
np.savetxt(source+'-dif.txt',t,fmt='%.4f')
print('still frames',[(a,len(g)) for g in np.split(np.flatnonzero(t[:,2]<.015),np.flatnonzero(np.diff(np.flatnonzero(t[:,2]<.015))!=1)+1) if len(g)>6 for a in [g[0]]][:18])
