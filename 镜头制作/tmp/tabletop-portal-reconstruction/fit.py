from pathlib import Path
import numpy as np,json,cv2,math
from scipy.optimize import least_squares
w=Path(__file__).resolve().parent;data=json.loads((w/'track-raw.json').read_text())
# World axes are horizontal right, away from the camera and up.
H=2.8;cx=960;cy=540
unit=lambda a:np.stack([np.cos(a),np.sin(a)],axis=-1)
def rot(v,a):
 x,y=v[...,0],v[...,1];return np.stack([x*np.cos(a)-y*np.sin(a), x*np.sin(a)+y*np.cos(a)],axis=-1)
def proj(x,f,p):
 v=x-np.array([0,0,H]);d=np.cos(p)*v[...,1]-np.sin(p)*v[...,2]
 return np.stack([cx+f*v[...,0]/d,cy-f*(np.sin(p)*v[...,1]+np.cos(p)*v[...,2])/d],axis=-1)
def elev(q,z):return np.concatenate([q,np.full(q.shape[:-1]+(1,),z)],axis=-1)
def geom(c,phi,dist,r,z,height):
 t=unit(phi);lo=c+dist*t;hi=lo+r*t
 return np.stack([elev(lo,z+height/2),elev(hi,z+height/2),elev(hi,z-height/2),elev(lo,z-height/2)],axis=-2)
obsA=[[530,639],[756,590],[782,730],[593,791]]
obsB=np.array([[[968,351],[1100,342],[1085,489],[967,518]],[[972,369],[1218,387],[1170,622],[970,570]]])
# Smooth the measured rotation while retaining the few changes in recording cadence.
from scipy.interpolate import UnivariateSpline
i=np.arange(156);a=np.array(data['angles']);valid=np.arange(4,104)
linear=np.polyfit(valid,a[valid],1)
# Use actual orange panel corners in front AND rear views to recover the full turn.
cap=cv2.VideoCapture(str(next((w.parents[1]/'剪辑/视频').glob('*23.44.48*'))));polys={};det={}
for n in range(396):
 ok,im=cap.read()
 if n<240:continue
 k=n-240
 if k%2 and k not in [3,155]:continue
 roi=im[230:800,350:1450];hsv=cv2.cvtColor(roi,cv2.COLOR_BGR2HSV)
 # Hinge and portal are both ochre. The outer panel has a black keyline.
 g=cv2.cvtColor(roi,cv2.COLOR_BGR2GRAY)
 border=cv2.inRange(g,0,79);cont=cv2.findContours(border,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)[0]
 p0=np.polyval(linear,k)
 model=proj(geom(np.array(data['axis'][:2]),p0,data['arm'],data['side'],data['axis'][2],data['side']),data['f'],data['p'])
 lines=cv2.HoughLinesP(cv2.Canny(roi,35,96),1,np.pi/720,threshold=32,minLineLength=34,maxLineGap=6)
 edges=[]
 for a,b in zip(model,np.roll(model,-1,axis=0)):
  v=(b-a)/np.linalg.norm(b-a);n=np.array([-v[1],v[0]]);mid=(a+b)/2;best=1000;winner=None
  for rr in lines[:,0]:
   l=rr.reshape(2,2)+[350,230];lv=l[1]-l[0];length=np.linalg.norm(lv);c=l.mean(0)
   if abs((c-mid)@v)>np.linalg.norm(b-a)*.48 or abs((lv/length)@n)>.12:continue
   err=abs((c-mid)@n)+50*abs((lv/length)@n)+3*abs(length/np.linalg.norm(b-a)-.9)
   if err<best:best=err;winner=np.cross([*l[0],1],[*l[1],1])
  if best<17:edges.append(winner)
 if len(edges)==4 and np.linalg.norm(model[0]-model[1])>52:
  points=np.array([np.cross(edges[j-1],edges[j]) for j in range(4)]);points=points[:,:2]/points[:,2,None]
  if np.max(abs(points-model))<30:polys[k]=points.tolist()
 # Dark outline + neutral interior of the free lower disk.
 if 34<=k<=125 and data['disks'][k]:
  det[k]=proj(elev(np.array(data['disks'][k]),data['A'][2]),data['f'],data['p'])
print('quad fits',len(polys),list(polys.items())[::15])
kv=np.array(list(polys));targets=np.array(list(polys.values()));dk=np.array(list(det));dc=np.array(list(det.values()))
u=np.arange(64)*2*np.pi/64
def mids(xy,r,z,f,p):
 q=xy[...,None,:]+unit(u)*r;px=proj(elev(q,z),f,p);return (px.max(-2)+px.min(-2))/2
def unpack(v):
 f,p,ax,ay,za,bx,by,zb,side,h,arm,pa,start,rate,dx,dy,dz,rad=v
 return f,p,np.array([ax,ay]),za,np.array([bx,by]),zb,side,h,arm,pa,start,rate,np.array([dx,dy]),dz,rad
def resid(v):
 f,p,A,za,P,zb,s,h,arm,pa,start,rate,D,dz,r=unpack(v)
 ph=start+rate*kv;bb=proj(geom(P,ph,arm,s,zb,h),f,p)
 ph=start+rate*dk;cb=P+unit(ph)*(arm+s/2);dA=A+unit(pa)*s/2+rot(D-cb,pa-ph+np.pi)
 return np.r_[(bb-targets).ravel()/np.sqrt(len(kv)/3), (proj(geom(A,pa,0,s,za,h),f,p)-obsA).ravel(),(mids(dA,r,za+dz,f,p)-dc).ravel()/np.sqrt(len(dk)/3),proj([*P,0],f,p)-[884,725],proj([*P,zb],f,p)-[862,455],
 (proj(geom(P,start+rate*np.array([2.,60]),arm,s,zb,h),f,p)-obsB).ravel()*.6, (mids(D,r,zb+dz,f,p)-[1043.5,433.5])*1.1,
 (np.ptp(proj(elev(D+unit(u)*r,zb+dz),f,p)[:,0])-74)*.8,(f/np.tan(p)+540-1708)*.04,(540-f*np.tan(p)-278)*.09]
v=[data['f'],data['p'],*data['A'],*data['axis'],data['side'],data['side'],data['arm'],data['phiA'],linear[1],linear[0],.55,3.55,0,.23]
opt=least_squares(resid,v,loss='soft_l1',f_scale=2,max_nfev=180)
f,p,A,za,P,zb,s,h,arm,pa,start,rate,D,dz,r=unpack(opt.x)
print('fit',np.round(opt.x,4),'error',np.sqrt(np.mean(resid(opt.x)**2)))
print('angle',np.rad2deg([start,start+rate*155]),'floor lower edge',za-h/2)
cb=P+unit(start+rate*dk) *(arm+s/2)
# The white-to-black discontinuity has the same fixed direction in the orange frame.
ph=np.array(data['phases']);phaseSamples=np.array([ph[k]+(start+rate*k)-pa-np.pi for k in range(52,125) if ph[k] is not None],float)
phase=float(np.angle(np.mean(np.exp(1j*phaseSamples))))
# Verify which side of the edge is white in the source image.
cap=cv2.VideoCapture(str(next((w.parents[1]/'剪辑/视频').glob('*23.44.48*'))))
for j in range(302):ok,img=cap.read()
phi=start+rate*61;cb=P+unit(phi)*(arm+s/2);dA=A+unit(pa)*s/2+rot(D-cb,pa-phi+np.pi);ang=phase+pa-phi+np.pi
levels=[]
for v in [-.3,.3,2.,4.]:
 x,y=np.rint(proj([*(dA+unit(ang+v)*r*.65),za+dz],f,p)).astype(int);levels.append(int(img[y,x,0]))
print('phase',phase,'gray',levels)
out=dict(f=f,p=p,eyeH=H,gateA=[*(A+unit(pa)*s/2),za],axis=[*P,zb],side=s,height=h,arm=arm,angleA=pa,start=start,rate=rate,upper=[*D,zb+dz],radius=r,phase=phase,whiteAfter=levels[1]>levels[0])
(w/'fit.json').write_text(json.dumps(out,indent=2),'utf8')
