from pathlib import Path
import cv2 as cv,numpy as np
d=Path('tmp/desk-grid')
def smooth(a,b,x):
 u=np.clip((x-a)/(b-a),0,1);return u*u*(3-2*u)
def rot(v,a):
 c,s=np.cos(a),np.sin(a);return np.array([c*v[0]-s*v[1],s*v[0]+c*v[1],v[2]])
t=np.linspace(-1.23,1.23,233);X,Z=np.meshgrid(t,t)
mask=(X**2+Z**2<1.27**2)&((np.abs(X/(1.55*1.12*.5)-np.rint(X/(1.55*1.12*.5)))<.017)|(np.abs(Z/(1.55*1.12*.5)-np.rint(Z/(1.55*1.12*.5)))<.017))
def sample(p,n,i):
 f=4339+n;az=np.deg2rad(-4+2.15*716/60+.64*n/60+1.51*1.8*(1-np.exp(-n/108)))
 v=np.array([np.cos(np.deg2rad(36))*np.sin(az),-np.cos(np.deg2rad(36))*np.cos(az),np.sin(np.deg2rad(36))])
 eye=np.array([0,1.1,1.27])+15.45*v;fw=-v;r=np.cross(fw,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,fw)
 mid=np.array([0,1.1,1.98]);h=np.array([2.73,1.72,2.18] if i else [-2.74,.44,2.18])
 ind=smooth(7020,7210,f) if i else smooth(6897,7080,f)
 spread=(1 if i else -1)*.72*(1-smooth(6930,7010,f))
 c=mid+rot(h-mid,.42)+np.array([.94,.342,0])*(.55+spread+(-.4 if i else -.48)*ind)+np.array([0,.9 if i else -.5,.42 if i else .23])*ind
 angle=np.deg2rad(-27 if i else 30)+.42+(-1.10 if i else .83)*ind
 pts=np.stack([X*np.cos(angle),X*np.sin(angle),Z],axis=-1)+c-eye;fac=(540/np.tan(np.deg2rad(18.5)))/(pts@fw)
 x=(960+fac*(pts@r)).astype('f');y=(540-fac*(pts@u)).astype('f')
 return cv.remap(p,x,y,cv.INTER_LINEAR)[mask].astype(float)
def measure(file,offset):
 c=cv.VideoCapture(str(file));c.set(cv.CAP_PROP_POS_FRAMES,2710-offset);rows=[]
 for n in range(2710,2810):
  ok,p=c.read();assert ok;p=cv.cvtColor(p,cv.COLOR_BGR2GRAY)
  rows.append([sample(p,n,i) for i in [0,1]])
 c.release();dy=np.diff(np.array(rows),axis=0)
 pulses=(np.minimum(abs(dy[1:]),abs(dy[:-1]))>28)&(dy[1:]*dy[:-1]<0)
 return np.sum(pulses,axis=(0,2))
old=measure('tmp/desk-depth/properties.mp4',0);new=measure(d/'master.mp4',0)
print('Tracked aperture grid flicker pulses, left/right, old/new:',old,new)
assert np.all(new<old*.25)
