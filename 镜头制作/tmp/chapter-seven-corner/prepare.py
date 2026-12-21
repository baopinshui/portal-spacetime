from pathlib import Path
from copy import deepcopy
import json,math,os
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicHermiteSpline
from scipy.spatial.transform import Rotation
w=Path(__file__).resolve().parent
root=w.parents[1]; eng=root/'elastic-view'; prev=w.parent/'chapter-seven-si-quad'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,obj):p.write_text(json.dumps(obj,separators=(',',':')),'utf8')
def ease(x):
 x=np.clip(x,0,1)
 return x**3*(10+x*(-15+6*x))
def norm(v):return v/np.linalg.norm(v)
def basis(forward):
 f=norm(np.array(forward));r=norm(np.cross(f,[0,1,0]));return np.stack((r,np.cross(r,f),f))
def boost(rest,U):
 g=U[0];v=U[1:]
 return np.column_stack((rest@v,rest+np.outer(rest@v,v)/(1+g)))
def rest_basis(E,U):
 return E[:,1:]-np.outer(E[:,0],U[1:])/(1+U[0])
def look(d,U):
 v=U[1:];return basis(norm(d)+v*(1+np.dot(v,norm(d))/(1+U[0])))
def relrot(target,origin,s):return Rotation.from_rotvec(Rotation.from_matrix(target@origin.T).as_rotvec()*s).as_matrix()
rig=read(eng/'newmetric-00_rel_center_overview/render.json')['incomingIsometry']
rot=np.array(rig['rotation']);off=np.array(rig['translation'])
track=read(w/'transport.json')
end=1125;opened=143;expand=136;fade0,fade1=25,98
timeline=PchipInterpolator([143,176,317,414,535,628,730,818,860,902,970,1124],[-3,-2.79,-.34,1.02,2.18,2.62,2.88,3.26,3.91,5.15,11.9,43.0])
initial_timing=timeline
pull=CubicHermiteSpline([535,630,860,902,970],[2.18,2.68,3.83,5.15,11.9],
 [initial_timing.derivative()(535),.005,.005,initial_timing.derivative()(902),initial_timing.derivative()(970)])
def timeline(k):
 return pull(k) if 535<k<970 else initial_timing(k)
old=read(prev/'soft-entry-quadrant/frames.json')[-1]
r0=rest_basis(np.array(old['camera']['E']),np.array(old['camera']['U']))
q0=np.array(old['camera']['state']['q'])
q1=np.array(track[0]['state']['q'])*rot+off
r1=np.array(track[0]['E'])[:,1:]*rot
def path(k):
 x=k/opened;s=ease(x);q=q0+(q1-q0)*s
 q[2]+=1.8*math.sin(math.pi*s)+.4*opened/60*x*(1-x)**3
 q[1]+=.42*math.sin(math.pi*s)
 # Follow the exposed side of the mouths and turn around the cube.
 yaw=lambda r:math.atan2(r[2,0],-r[2,2])
 a0,a1=yaw(r0),yaw(r1)
 a=float(PchipInterpolator([0,.26,.57,.75,1],[a0,-1.77,-.10,.18,a1])(s))
 e0,e1=map(lambda a:math.asin(a[2,1]),(r0,r1));e=e0+(e1-e0)*s+.29*math.sin(math.pi*s)
 rest=basis([math.sin(a)*math.cos(e),math.sin(e),-math.cos(a)*math.cos(e)])
 return q,rest

class Capture:
 def __init__(self,src,dest):
  self.src=src;self.dest=w/dest;self.dest.mkdir(exist_ok=True)
  self.cfg=read(src/'render.json');self.source=read(src/'frames.json');self.first,self.last=self.source[0],self.source[-1]
  self.rows=[];self.tables=[np.fromfile(src/next(t['file'] for t in r['textures'] if t['unit']==0),np.float32).astype(float) for r in (self.first,self.last)]
  self.epochs=[r['uniforms']['uEpochSeconds']['args'][0] for r in (self.first,self.last)]
 def add(self,c,epoch,rest,tan):
  r=deepcopy(self.first);u=r['uniforms'];U=np.array(c['U']);q=c['state']['q'];E=boost(rest,U)
  c['E']=E.tolist();r['camera']=c
  u['uCamChart']['args']=[c['state']['chart']]
  for key,val in zip(('uCamQ','uCamU','uCamRight','uCamUp','uCamForward'),(q,U,*E)):u[key]['args']=[np.asarray(val).tolist()]
  u['uCamRest']['args']=[False,rest.ravel().tolist()];u['uTanHalfFov']['args']=[float(tan)];u['uFogDistance']['args']=[0]
  t0,t1=self.epochs;s=(epoch-t0)/(t1-t0)
  for key in ('uCenters[0]','uClocks[0]','uProperRanges[0]'):
   a,b=[np.array(x['uniforms'][key]['args']) for x in (self.first,self.last)];u[key]['args']=(a+(b-a)*s).tolist()
  st,dt,_,g=u['uSolidTime']['args'][0];f=math.floor((epoch-st)/dt)
  u['uSolidFrame']['args']=[f];u['uEpochSeconds']['args']=[epoch];u['uSolidTime']['args']=[[st,dt,(epoch-st)-f*dt,g]]
  t=deepcopy(next(x for x in r['textures'] if x['unit']==0));t['file']=f"obj-{len(self.rows):04}.bin"
  a,b=self.tables;(a+s*(b-a)).astype('float32').tofile(self.dest/t['file']);r['textures']=[t];self.rows.append(r)
 def finish(self,res):
  cfg=self.cfg;cfg['resolution']=res;cfg['incomingIsometry']=rig;cfg['uniforms']=self.rows[0]['uniforms']
  for name in {t['file'] for t in cfg['textures']+cfg['cutTextures']}|{'solid.frag'}:
   if not (self.dest/name).exists():os.link(self.src/name,self.dest/name)
  self.rows[0]['textures']=[t for t in cfg['textures'] if t['unit']!=0]+self.rows[0]['textures']
  write(self.dest/'render.json',cfg);write(self.dest/'frames.json',self.rows)

def oldcam(k,base,active):
 c=deepcopy(base['camera']);U=np.array(c['U']);t=base['uniforms']['uEpochSeconds']['args'][0]+(k+1)/60
 if active:q,rest=path(k)
 else:
  q=np.array(c['state']['q'])+(k+1)/60*299792458*U[1:]/U[0]
  rest=rest_basis(np.array(c['E']),U)
 c['state']['q']=q.tolist();c['coordinateTime']=t*299792458
 return c,t,rest,base['uniforms']['uTanHalfFov']['args'][0]

def make_old():
 for name,active in [('soft-entry',True),('soft-exit',False),('hard-exit',False),('hard-entry',False)]:
  src=prev/(name+'-quadrant');cap=Capture(src,'tail-'+name);base=cap.last
  for k in range(fade1+1 if active else expand):cap.add(*oldcam(k,base,active))
  cap.finish([1920,1080] if active else [960,540])

diag=read(root/'rebuild-11/highres/production/rel_flip_edge_far/diagnostics.json');dtimes=np.array([v['t'] for v in diag]);center=np.array([v['center'] for v in diag])
verts=np.load(w/'upper-corner.npy');vtime=np.linspace(-6,48,len(verts))
def outgoing(t,corner=False):
 tt,arr=(vtime,verts) if corner else (dtimes,center)
 return np.array([np.interp(t,tt,arr[:,j]) for j in range(3)])*[1,1,-1]+[-10,0,0]
def apparent(epoch,eye,corner):
 # Analytic light-travel relation in the flat A exterior on the interpolated trajectory.
 tt=epoch
 for _ in range(12):tt=epoch-np.linalg.norm(outgoing(tt,corner)-eye)
 return outgoing(tt,corner)
vel=np.array(diag[-1]['center_velocity'])*[1,1,-1]
exact=read(w/'exact-events.json')
def transported(tau):
 if f'{tau:.9f}' in exact:
  c=deepcopy(exact[f'{tau:.9f}']);c['state']['q']=np.array(c['state']['q']);c['U']=np.array(c['U'])
  return c,rest_basis(np.array(c['E']),c['U'])
 j=np.clip((tau+3)*120,0,len(track)-1);i=int(j);s=j-i;a=track[i];b=track[min(i+1,len(track)-1)]
 if a['state']['chart']!=b['state']['chart']:a=b if s>.5 else a;b=a;s=0
 c=deepcopy(a)
 def mix(x,y):return np.asarray(x)*(1-s)+np.asarray(y)*s
 c['state']['q']=mix(a['state']['q'],b['state']['q']);c['U']=mix(a['U'],b['U'])
 c['coordinateTime']=a['coordinateTime']*(1-s)+b['coordinateTime']*s;c['properTime']=tau
 rest=rest_basis(mix(a['E'],b['E']),c['U'])
 return c,rest
def exterior(c,tau):
 # Above the outgoing object, ease from geodesic coasting to a matching translation.
 launch=track[624];u=np.array(launch['U']);b0=u[1:]/u[0];epoch=launch['coordinateTime']+(tau-launch['properTime'])*u[0]
 elapsed=epoch-launch['coordinateTime'];ramp=np.clip((elapsed-1.9)/3.0,0,1)
 v=b0+(vel-b0)*ease(ramp)
 integral=3*(2.5*ramp**4-3*ramp**5+ramp**6)+max(0,elapsed-4.9)
 q=np.array(launch['state']['q'])+b0*elapsed+(vel-b0)*integral
 g=1/np.sqrt(1-np.dot(v,v));c.update(coordinateTime=epoch,U=np.r_[g,g*v]);c['state']={'chart':0,'q':q}
 return c
def target(c,weight):
 q=c['state']['q'];t=c['coordinateTime']
 # Center the visible upper corner and leave the body in the same field.
 a=apparent(t,q,True);b=apparent(t,q,False)
 return look(weight*a+(1-weight)*b-q,c['U'])
c_at,rest_at=transported(track[624]['properTime'])
c_at=exterior(c_at,track[624]['properTime'])
turn=relrot(target(c_at,.58),rest_at,1)
def make_new(lo=fade0,hi=end,dest='edge'):
 cap=Capture(eng/'newmetric-08_rel_flip_edge_far_entry',dest)
 for k in range(lo,hi):
  tau=-3 if k<opened else float(timeline(k));c,rest=transported(tau)
  if k<=opened:
   q,rest=path(k);c['state']['q']=q
  elif c['state']['chart']!=0 or tau<1.25:
   if c['state']['chart']==0:
    c['state']['q']=c['state']['q']*rot+off
    rest=(Rotation.from_rotvec(Rotation.from_matrix(turn).as_rotvec()*ease((tau-.50)/1.69)).as_matrix()@rest)*rot
   else:rest=Rotation.from_rotvec(Rotation.from_matrix(turn).as_rotvec()*ease((tau-.50)/1.69)).as_matrix()@rest
  else:
   c=exterior(c,tau);rest=target(c,.58*(1-ease((k-807)/109)))
  tan=.96+.24*ease(k/135)-.37*ease((k-470)/205)+.41*ease((k-812)/120)+.53*ease((k-868)/148)
  U=c['U'];c['state']['q']=np.asarray(c['state']['q']).tolist();c['U']=np.asarray(U).tolist()
  cap.add(c,c['coordinateTime'],rest,tan)
  cap.rows[-1]['uniforms']['uSolidCut']['args'][0][2]=1.
 cap.finish([1920,1080])

if __name__=='__main__':
 make_old();make_new()
