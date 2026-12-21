from pathlib import Path
import numpy as np,cv2,json
from scipy.optimize import least_squares,minimize_scalar
from scipy.ndimage import map_coordinates
from scipy.interpolate import PchipInterpolator,UnivariateSpline
w=Path(__file__).resolve().parent
# Calibrate from the three orthogonal families of edges plus the equal square faces.
X=np.array([[530,639],[756,590],[782,730],[593,791]],float)
B0=np.array([[968,351],[1100,342],[1085,489],[967,518]],float)
B1=np.array([[972,369],[1218,387],[1170,622],[970,570]],float)
H=2.8
def camera(f,p):
 return np.array([[1,0,0],[0,-np.sin(p),-np.cos(p)],[0,np.cos(p),-np.sin(p)]])
def proj(x,f,p):
 q=(np.asarray(x)-[0,0,H])@camera(f,p).T
 return q[...,:2]*f/q[...,2,None]+[960,540]
def ground(x,z,f,p):
 x=np.atleast_2d(x);q=np.column_stack(((x-[960,540])/f,np.ones(len(x))))@camera(f,p)
 return np.array([0,0,H])+q*((z-H)/q[:,2,None])
def face(pt,angle,inner,side,zc):
 v=np.array([np.cos(angle),np.sin(angle),0]);a=np.r_[pt,zc]+v*inner;b=a+v*side;h=np.array([0,0,side/2])
 return np.array([a+h,b+h,b-h,a-h])
def loss(vec):
 f,p,ax,ay,za,bx,by,zb,side,arm,phiA,phi0,phi1=vec
 aa=face([ax,ay],phiA,0,side,za);bb=face([bx,by],phi0,arm,side,zb);bc=face([bx,by],phi1,arm,side,zb)
 return np.r_[ (proj(aa,f,p)-X).ravel(), (proj(bb,f,p)-B0).ravel(),(proj(bc,f,p)-B1).ravel(),
   (proj([bx,by,0],f,p)-[884,725]), (proj([bx,by,zb],f,p)-[862,455]), (za-side/2)*60,
   (f/np.tan(p)+540-1708)*.055,(540-f*np.tan(p)-278)*.1]
fit=least_squares(loss,[548,.45,-2.2,2.3,.55,-.53,2.84,1.95,1.13,.70,.44,.54,-.36])
f,p,ax,ay,za,bx,by,zb,side,arm,phiA,phi0,phi1=fit.x
print('fit',fit.x,'resid',np.round(loss(fit.x),1),flush=True)
cap=cv2.VideoCapture(str(next((w.parents[1]/'剪辑/视频').glob('*23.44.48*'))))
angles=[];disks=[];phases=[];upper=[]
for n in range(396):
 ok,img=cap.read()
 if n<240:continue
 roi=img[240:1020,300:1440];hsv=cv2.cvtColor(roi,cv2.COLOR_BGR2HSV)
 orange=cv2.inRange(hsv,(10,110,100),(26,255,255))
 # Use the ink contour around the orange enamel, which remains visible from behind.
 ink=cv2.inRange(hsv,(0,0,0),(179,255,70));dist=cv2.distanceTransform(255-ink,cv2.DIST_L2,3)
 def cost(phi):
  c=proj(face([bx,by],phi,arm,side,zb),f,p)-[300,240]
  u=np.linspace(.03,.97,15)
  q=np.concatenate([a+u[:,None]*(b-a) for a,b in zip(c,np.roll(c,-1,axis=0))])
  return np.mean(np.minimum(18,map_coordinates(dist,[q[:,1],q[:,0]],order=1,mode='constant',cval=40))**1.2)
 prev=angles[-1] if angles else phi0
 vals=np.linspace(prev-.075,prev+.04,32);i=np.argmin([cost(v) for v in vals]);phi=minimize_scalar(cost,bounds=(vals[i]-.004,vals[i]+.004),method='bounded').x
 angles.append(phi)
 # Isolate the disk's continuous near-black circular outline against the colored scene.
 gray=cv2.cvtColor(roi,cv2.COLOR_BGR2GRAY);dark=np.uint8((gray<67)&(hsv[:,:,1]<100))*255
 best=[]
 for c in cv2.findContours(dark,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]:
  if len(c)<65:continue
  (cx,cy),(a,b),ang=cv2.fitEllipse(c)
  if a<13 or a>150 or b>163 or b<66 or cv2.contourArea(c)<600:continue
  xx,yy=cx+300,cy+240
  if 580<xx<1380 and yy>600:best.append((xx,yy,a,b,ang))
 if not best:disks.append(None);phases.append(None);continue
 v=max(best,key=lambda x:x[2]*x[3]);u=ground(v[:2],za,f,p)[0];disks.append(u[:2].tolist())
 # Sample the angular sawtooth on a horizontal circle. Its discontinuity marks the disk's orientation.
 aa=np.arange(360)*np.pi/180
 xy=proj(u+np.array([.18*np.cos(aa),.18*np.sin(aa),np.zeros(360)]).T,f,p)
 level=map_coordinates(gray,[xy[:,1]-240,xy[:,0]-300],order=1).astype(float)
 grad=np.roll(level,-3)-np.roll(level,3)
 phases.append(float(aa[np.argmax(abs(grad))]))
print('samples',[(j,round(angles[j],2),disks[j],phases[j]) for j in range(0,len(angles),10)])
print('missing',[i for i,d in enumerate(disks) if d is None])
out=dict(f=f,p=p,height=H,A=[ax,ay,za],axis=[bx,by,zb],side=side,arm=arm,phiA=phiA,angles=angles,disks=disks,phases=phases)
(w/'track-raw.json').write_text(json.dumps(out),'utf8')
