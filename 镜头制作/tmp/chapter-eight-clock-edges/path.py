from pathlib import Path
import math as m, numpy as np, json,sys
from math import sin,cos,radians,degrees,atan2,hypot,tan
from scipy.optimize import brentq
prior=json.load(open('../chapter-eight-soft-turn/v33-724.json',encoding='utf8'))
stock=json.load(open('stock.json',encoding='utf8'))['stock']
N=2088
C=299792458
a=.09
A,B=prior['mouths']
oa,ob=[np.array(x['center']) for x in (A,B)]
ex,ey,ez=ma=np.array(A['basis'])
bx,by,bz=mb=np.array(B['basis'])
pos0=np.array(prior['camera']['state']['q'])
p0=ma@(pos0-oa)
def ramp(t,a,b):return max(0,min(1,(t-a)/(b-a)))
def ss(x):return x**3*(10+x*(-15+6*x))
def ease(t,a,b):return ss(ramp(t,a,b))
def mix(x,y,u):return x+u*(y-x)
def bez(t,p):
 pts=np.array(p,dtype=float)
 while len(pts)>1:pts=mix(pts[:-1],pts[1:],t)
 return pts[0]
def direction(v):
 x,y,z=v
 return np.array([degrees(atan2(x,-z)),degrees(atan2(y,hypot(x,z)))])
def focal(f):return m.log(tan(radians(f)/2))
def lens(log):return degrees(2*m.atan(m.exp(log)))
# The stock set is across the rear of the opening shot. Only the current A/B pair exists.
base=prior['objects'].copy()
anchor=ob+mb.T@[3.60,2.1318523086,13.1]
ang=radians(-123)
Q=np.array([[cos(ang),0,sin(ang)],[0,1,0],[-sin(ang),0,cos(ang)]])
out=anchor
for obj in stock:
 if obj['id'] in ['loopClock','ground']:continue
 q=anchor+Q@(np.array(obj['position'])-[0,2.0818523086232723,-4.962])
 obj['position']=q.tolist()
 obj['angles'][0]+=-123
 if obj['type']=='arrow':obj['angles'][0]%=360
 obj['proper']=12*C
 base.append(obj)
clock=next(x for x in stock if x['id']=='clock1')
h=.83
speed=2.45;z0=1.93; zf=2.38
K0=470
T0=K0/60
slope=ez
cube={**clock,'id':'testClock','name':'clock through A','position':(oa+ez*z0).tolist(),'angles':[degrees(atan2(-ez[0],-ez[2])),0,0],'size':[h]*3,'velocity':(-slope*speed/C).tolist()}
small=ob+bz*zf
assert hypot(h,h)<2
def move(t,dist):
 # Integrate a smooth launch / arrival envelope, preserving a constant speed near both seams.
 d=dist/speed
 r=min(.58,.8*d)
 start=d-r/2
 if t<start:return speed*t
 if t>start+r:return dist
 x=(t-start)/r
 return speed*(start+r*(x-x**4*(2.5-3*x+x*x)))
def distance(t):
 return move(-t,z0) if t<0 else -move(t,2*zf)
def worldline(t):
 # Interpolate the two emission epochs on the same unfolded worldline, with exact inertial crossing.
 z1,z2=distance(t),distance(2*t)
 rate=(z1-z2)/t if abs(t)>1.e-8 else speed
 if rate<.0004:return dict(rest='A' if t<0 else 'B',location=(cube['position'] if t<0 else small.tolist()))
 return dict(rest='',t0=t+(z1-z0)/rate,velocity=(-slope*rate/C).tolist())
enter=879; finish=1120
lift=2.15
def crane(k):return lift*ease(k,240,410)
def travel(k):
 t=ease(k,enter,finish)
 return bez(t,[p0+ey*crane(k),[-1.,.60+lift,5.7],[-.4,1.56,3.86],[-.72,.66,1.63],[-.72,.60,.12],[-.72,.60,-.91]])
ka=brentq(lambda k:travel(k)[2]-a,enter,finish)
kb=brentq(lambda k:travel(k)[2]+a,enter,finish)
def unit(k):
 z=travel(k)[2]
 return 2**(-ss(ramp(-z,-a,a)))
def pose(k):
 u1,v1,z=travel(k)
 d=(k-K0)/60.
 if z>a:
  q=oa+ma.T@[u1,v1,z]
  cam=dict(chart=0,q=q.tolist(),ruler=1)
  ct=d
 elif z>=-a:
  cam=dict(chart=1,q=[u1,v1,-z],ruler=1)
  ct=d
 else:
  q=ob+mb.T@[-u1*.5,v1*.5,-z*.5]
  cam=dict(chart=0,q=q.tolist(),ruler=.5)
  ct=d*.5
 return cam,ct
ori=direction(prior['camera']['forward'])
focus=direction(small-pos0-lift*ey)
stop=ob+mb.T@[.36,.30,.455]
def after(tar):
 dx,dy,dz=mb@(tar-stop)
 return direction([-dx,dy,-dz])+[-31,0]
wide=after(out)
detail=after(small)+[0,-2.2]
def aim(k):
 z1=ease(k,583,683)
 back=ease(k,830,931)
 f=mix(mix(focal(84.4),focal(91),ease(k,240,410)),focal(25),z1);f=mix(f,focal(91),back)
 view=mix(ori+[0,-degrees(atan2(crane(k),5.93))],focus,z1)
 view=mix(view,np.array([-4,-degrees(atan2(crane(k),5.93))-.2]),ease(k,832,944))
 view=mix(view,np.array([-31.,-2.5]),ease(k,891,1046))
 view=mix(view,np.array([-32.,-1.5]),ease(k,958,1106))
 view=mix(view,wide,ease(k,1165,1284))
 f=mix(f,focal(94),ease(k,943,1070))
 z2=ease(k,1196,1288);back2=ease(k,1460,1568)
 f=mix(f,focal(24),z2);f=mix(f,focal(94),back2)
 view=mix(view,np.array([-32.,-1.5]),ease(k,1475,1580))
 view=mix(view,detail,ease(k,1744,1861))
 f=mix(f,focal(62),ease(k,1772,1868))
 return view,lens(f)
def frame(k):
 state,ct=pose(k);(yaw,pit),fov=aim(k)
 ang=radians(yaw+31);pit=radians(pit)
 local=np.array([[cos(ang),0,sin(ang)],[-sin(ang)*sin(pit),cos(pit),cos(ang)*sin(pit)],[sin(ang)*cos(pit),sin(pit),-cos(ang)*cos(pit)]])
 if k<ka:rot=local@ma
 elif k<kb:rot=local*[1,1,-1]
 else:rot=(local*[-1,1,-1])@mb
 camera=dict(state=state,mode='static',E=[[0,*x] for x in rot.tolist()],U=[1,0,0,0],forward=rot[2].tolist(),up=rot[1].tolist(),coordinateTime=ct*C,properTime=(k/60+prior['camera']['properTime'])*C)
 return dict(k=k,camera=camera,fade=ease(k,36,80),background=ease(k,0,240),fov=fov,**worldline(ct),info=k in [0,470,850,round(ka+1),1250,2087])
def make():
 print('knots',ka,kb,'zoom 1',focus,'rear',wide,'zoom 3',detail,'stop',stop,'small',small)
 frames=[]
 for k in range(N):
  shot=frame(k)
  if 'blur' in sys.argv and (402<=k<=536 or 591<=k<680 or 840<=k<=1100 or 1178<=k<=1285 or 1470<=k<=1572 or 1756<=k<1860):
   shot['samples']=[frame(k+dk) for dk in (-.145,0,.145)]
  frames.append(shot)
 take=dict(base=base,cube=cube,arrivalAngles=[degrees(atan2(bz[0],bz[2])),0,0],frames=frames)
 Path('take.tmp').write_text(json.dumps(take,separators=(',',':')),'utf8')
 Path('take.tmp').replace('take.json')
if __name__=='__main__':make()

