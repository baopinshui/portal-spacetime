import cv2 as cv, numpy as np
from pathlib import Path
d=Path('tmp/desk-depth')
step=.022
X,Y=np.meshgrid(np.arange(6.6,9.2,step),np.arange(4.12,5.87,step))
def rect(x,y,wh,angle,inset):
 dx=X-x;dy=Y-y;a=np.cos(angle);b=np.sin(angle)
 return (np.abs(a*dx+b*dy)<wh[0]/2-inset)&(np.abs(-b*dx+a*dy)<wh[1]/2-inset)
mask=rect(8.7,6.7,(3.65,4.65),.1,.03)&~rect(8.8,6.4,(3.4,4.38),-.22,-.05)&~rect(10.5,7.05,(3.33,4),-.48,-.06)&(Y<5.75)&(X<9.04)
def uv(k,z):
 a=np.deg2rad(-4+2.15*k/60);h=np.deg2rad(36);v=np.array([np.cos(h)*np.sin(a),-np.cos(h)*np.cos(a),np.sin(h)]);eye=np.array([0,1.1,1.27])+15.45*v
 f=-v;r=np.cross(f,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,f)
 pts=np.stack([X-eye[0],Y-eye[1],0*X+z-eye[2]],axis=-1);fac=(540/np.tan(np.deg2rad(18.5)))/(pts@f)
 return (960+fac*(pts@r)).astype('f'),(540-fac*(pts@u)).astype('f')
def run(clip,z):
 c=cv.VideoCapture(str(clip));assert c.isOpened()
 images=[];valid=mask.copy();c.set(cv.CAP_PROP_POS_FRAMES,250)
 for k in range(250,430):
  ok,p=c.read();assert ok
  x,y=uv(k,z);valid&=(x>=1)&(x<=1918)&(y>=1)&(y<=1078)
  im=cv.remap(p,x,y,cv.INTER_LINEAR);b,g,r=cv.split(im.astype('f'));images.append((g-r>18)&(b-r>10))
  if k==311:
   xx,yy=uv(k,z);x0,y0=int(xx[mask].mean()),int(yy[mask].mean());crop=p[max(0,y0-90):y0+80,max(0,x0-135):x0+155]
 c.release();arr=np.stack(images)[:,valid];assert arr.shape[1]>50
 return crop,arr.mean(),(arr[1:]!=arr[:-1]).sum(),arr.shape
old=run(Path('tmp/desk-color/intro.mp4'),.026)
new=run(d/'intro.mp4',.064)
print('old/new: paper interior classified as teal; temporal switches; (frames, points)',old[1:],new[1:])
assert new[1]<.005 and new[2]<old[2],(old[1:],new[1:])
cv.imencode('.png',np.hstack([old[0],new[0]]))[1].tofile(str(d/'paper-proof.png'))
