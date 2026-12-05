from pathlib import Path
import numpy as np, cv2,json
d=Path('tmp/seam-audit')
for n,before,after in [(5516,'grid/base1177.png','grid/cpu1177.png'),(10018,'paper/base1944.png','paper/fix1944.png')]:
 read=lambda p:cv2.imdecode(np.fromfile(d/p,dtype=np.uint8),cv2.IMREAD_COLOR)
 a=read(before);b=read(after)
 def lum(x):return cv2.cvtColor(x,cv2.COLOR_BGR2GRAY).astype(float)
 residual=lum(b)-lum(a)
 # Use the line itself, excluding intended texture, red ink and genuine model contours.
 if n==5516:
  region=np.zeros(residual.shape,bool);region[515:775,1510:1524]=True;region[861:871,1245:1470]=True
 else:
  region=np.zeros(residual.shape,bool);region[361:725,949:975]=True;region&=a[:,:,2].astype(float)-a[:,:,1]<50
 yy,xx=np.where(region&(residual>(5 if n==5516 else 20)));axis=np.where((xx<1500)&(n==5516),0,1)
 def deficit(im):
  l=lum(im);left=l[yy-3*(1-axis),xx-3*axis];right=l[yy+3*(1-axis),xx+3*axis];return np.median((left+right)/2-l[yy,xx])
 print(n,len(xx),'before',deficit(a),'new',deficit(b))
 np.savez(d/f'line{n}.npz',y=yy,x=xx,axis=axis)
