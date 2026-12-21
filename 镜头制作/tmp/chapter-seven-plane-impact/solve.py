from pathlib import Path
import json
import numpy as np
from numba import njit
from analytic_dust import DustImpact

OUT=Path('E:/传送门计算结果/第七节_二维尘埃与弹性方块碰撞')
OUT.mkdir(exist_ok=True)
N=50
L=1.0
RHO=1000.0
THICKNESS=1.0
YOUNG=48000.0
NU=.29
BALL_MASS=520.
BALL_R=.185
BALL_START=(.07,-.56)
BALL_V=(0.,1.85)
FRAMES=491
END=1.35
SUBSTEPS=16
CONTACT_RATE=500.
DAMPING_RATIO=1.4
def dust_model():
 return DustImpact(L,RHO*THICKNESS,BALL_MASS,BALL_R,BALL_START,BALL_V[1],DAMPING_RATIO,END)
def mesh():
 y,x=np.mgrid[0:N,0:N].astype('float64')/(N-1)
 nodes=np.column_stack(((x.ravel()-.5)*L,y.ravel()*L))
 tris=[]
 for j in range(N-1):
  for i in range(N-1):
   a=j*N+i;b=a+1;c=a+N;d=c+1
   tris.extend(((a,b,d),(a,d,c)) if (i+j)%2==0 else ((a,b,c),(b,d,c)))
 tri=np.asarray(tris,np.int32)
 e=nodes[tri[:,1:]]-nodes[tri[:,:1]]
 area=np.linalg.det(e)/2
 grad=np.empty((len(tri),3,2))
 grad[:,1:]=np.linalg.inv(e).transpose(0,2,1)
 grad[:,0]=-grad[:,1:].sum(axis=1)
 mass=np.zeros(len(nodes))
 for i in range(3):np.add.at(mass,tri[:,i],RHO*THICKNESS*area/3)
 return nodes,tri,area,grad,mass
@njit(cache=True)
def forces(q,ball,tri,grad,area,mass,stress):
 force=np.zeros_like(q);reaction=np.zeros(2)
 energy=0.;mindet=1.;penetration=0.
 mu=YOUNG/(2*(1+NU));lam=YOUNG*NU/(1-NU**2)
 for e in range(len(tri)):
  i,j,k=tri[e]
  dx1=q[j,0]-q[i,0];dx2=q[k,0]-q[i,0]
  dy1=q[j,1]-q[i,1];dy2=q[k,1]-q[i,1]
  f00=dx1*grad[e,1,0]+dx2*grad[e,2,0];f01=dx1*grad[e,1,1]+dx2*grad[e,2,1]
  f10=dy1*grad[e,1,0]+dy2*grad[e,2,0];f11=dy1*grad[e,1,1]+dy2*grad[e,2,1]
  det=f00*f11-f01*f10;mindet=min(mindet,det)
  a=f00+f11;b=f10-f01;l=np.sqrt(a*a+b*b);c=a/l;s=b/l
  u=c*f00+s*f10; v=-s*f01+c*f11; w=c*f01+s*f11
  pressure=lam*(u+v-2)
  sx=2*mu*(u-1)+pressure;sy=2*mu*(v-1)+pressure;sxy=2*mu*w
  p00=c*sx-s*sxy;p01=c*sxy-s*sy;p10=s*sx+c*sxy;p11=s*sxy+c*sy
  for h in range(3):
   gx=grad[e,h,0]*area[e]*THICKNESS;gy=grad[e,h,1]*area[e]*THICKNESS
   force[tri[e,h],0]-=p00*gx+p01*gy;force[tri[e,h],1]-=p10*gx+p11*gy
  xx=(sx*u+sxy*w)/det;yy=(sy*v+sxy*w)/det;xy=(sx*w+sxy*v)/det
  stress[e]=np.sqrt(xx*xx-xx*yy+yy*yy+3*xy*xy)
  energy+=area[e]*THICKNESS*(mu*((u-1)**2+(v-1)**2+2*w*w)+.5*lam*(u+v-2)**2)
 for i in range(len(q)):
  dx=q[i,0]-ball[0];dy=q[i,1]-ball[1];dist2=dx*dx+dy*dy
  if dist2<BALL_R**2:
   dist=np.sqrt(dist2);overlap=BALL_R-dist;stiffness=mass[i]*CONTACT_RATE**2
   mag=stiffness*overlap/dist
   force[i,0]+=mag*dx;force[i,1]+=mag*dy
   reaction[0]-=mag*dx;reaction[1]-=mag*dy
   energy+=.5*stiffness*overlap**2;penetration=max(penetration,overlap)
 return force,reaction,energy,mindet,penetration
@njit(cache=True)
def dissipate(q,vel,b,bv,mass,dt,backwards):
 loss=0.
 for k in range(len(q)):
  i=len(q)-1-k if backwards else k
  x=q[i,0]-b[0];y=q[i,1]-b[1];r2=x*x+y*y
  if r2>=BALL_R**2:continue
  dist=np.sqrt(r2);nx=x/dist;ny=y/dist
  vn=(vel[i,0]-bv[0])*nx+(vel[i,1]-bv[1])*ny
  if vn>=0.:continue
  reduced=mass[i]*BALL_MASS/(mass[i]+BALL_MASS)
  frac=-np.expm1(-2*DAMPING_RATIO*mass[i]*CONTACT_RATE*dt/reduced)
  impulse=-reduced*vn*frac
  vel[i,0]+=impulse*nx/mass[i];vel[i,1]+=impulse*ny/mass[i]
  bv[0]-=impulse*nx/BALL_MASS;bv[1]-=impulse*ny/BALL_MASS
  loss+=reduced*vn*vn*frac*(1-.5*frac)
 return loss
@njit(cache=True)
def damp_internal_motion(q,vel,mass,total_mass,attenuation):
 # Subtract the mass-weighted rigid velocity field so internal damping exerts
 # no net force or torque. An isolated spinning body retains its angular momentum.
 x=y=vx=vy=0.
 for i in range(len(q)):
  m=mass[i];x+=m*q[i,0];y+=m*q[i,1];vx+=m*vel[i,0];vy+=m*vel[i,1]
 x/=total_mass;y/=total_mass;vx/=total_mass;vy/=total_mass
 inertia=angular_momentum=0.
 for i in range(len(q)):
  dx=q[i,0]-x;dy=q[i,1]-y
  inertia+=mass[i]*(dx*dx+dy*dy)
  angular_momentum+=mass[i]*(dx*(vel[i,1]-vy)-dy*(vel[i,0]-vx))
 omega=angular_momentum/inertia
 kinetic=0.
 for i in range(len(q)):
  ux=vel[i,0]-vx+omega*(q[i,1]-y)
  uy=vel[i,1]-vy-omega*(q[i,0]-x)
  kinetic+=mass[i]*(ux*ux+uy*uy)
  vel[i,0]-=attenuation*ux;vel[i,1]-=attenuation*uy
 return .5*attenuation*(2-attenuation)*kinetic

@njit(cache=True)
def simulate(nodes,tri,area,grad,mass,frames=FRAMES,damp_from=-1,damp_ramp_frames=1,damp_rate=0.):
 q=nodes.copy();vel=np.zeros_like(q);b=np.array(BALL_START);bv=np.array(BALL_V)
 positions=np.empty((frames,len(q),2),np.float32);balls=np.empty((frames,2))
 stresses=np.zeros((frames,len(tri)),np.float32);stats=np.empty((frames,6));stress=np.zeros(len(tri))
 dt=END/((FRAMES-1)*SUBSTEPS);loss=0.;f,fb,pot,mindet,overlap=forces(q,b,tri,grad,area,mass,stress)
 total_mass=mass.sum()
 for k in range(frames):
  if k:
   for h in range(SUBSTEPS):
    loss+=dissipate(q,vel,b,bv,mass,.5*dt,False)
    for j in range(len(q)):
     for dim in range(2):
      vel[j,dim]+=.5*dt*f[j,dim]/mass[j];q[j,dim]+=dt*vel[j,dim]
    bv+=.5*dt*fb/BALL_MASS;b+=dt*bv
    f,fb,pot,det,depth=forces(q,b,tri,grad,area,mass,stress)
    mindet=min(mindet,det);overlap=max(overlap,depth)
    for j in range(len(q)):
     for dim in range(2):vel[j,dim]+=.5*dt*f[j,dim]/mass[j]
    bv+=.5*dt*fb/BALL_MASS
    loss+=dissipate(q,vel,b,bv,mass,.5*dt,True)
    if damp_from>=0 and k>damp_from:
     ramp=min(1.,(k-1+(h+.5)/SUBSTEPS-damp_from)/damp_ramp_frames)
     attenuation=-np.expm1(-dt*damp_rate*ramp*ramp*(3.-2.*ramp))
     loss+=damp_internal_motion(q,vel,mass,total_mass,attenuation)
  positions[k]=q;balls[k]=b;stresses[k]=stress
  pm=(vel*mass.reshape((-1,1))).sum(axis=0)+BALL_MASS*bv
  stats[k]=np.array([pot+.5*((vel*vel).sum(axis=1)*mass).sum()+.5*BALL_MASS*(bv@bv),pm[0],pm[1],mindet,overlap,loss])
 return positions,balls,stresses,stats
if __name__=='__main__':
 nodes,tri,area,grad,mass=mesh()
 assert abs(mass.sum()-1000)<1e-8 and np.all(area>0)
 dust_solver=dust_model()
 dust,ball_d,sd=dust_solver.tracks(nodes,np.linspace(0,END,FRAMES))
 solid,ball_s,stress,ss=simulate(nodes,tri,area,grad,mass)
 for name,pos,ball,stats in [('dust',dust,ball_d,sd),('solid',solid,ball_s,ss)]:
  energy_err=abs((stats[:,0]+stats[:,5])/stats[0,0]-1).max();momentum_err=abs(stats[:,1:3]-stats[0,1:3]).max()
  print(name,'energy',energy_err,'momentum',momentum_err,'min det',stats[-1,3],'penetration',stats[-1,4],'ball final',ball[-1],'pos bounds',pos.min(axis=(0,1)),pos.max(axis=(0,1)),flush=True)
  assert energy_err<.005 and momentum_err<1e-7 and stats[-1,3]>.4
 print('stress (kPa)',stress.max()/1000,'percentiles',np.percentile(stress,[90,98,99.9])/1000,flush=True)
 np.savez_compressed(OUT/'碰撞历程.writing.npz',time_s=np.linspace(0,END,FRAMES),nodes=nodes,triangles=tri,mass_kg=mass,dust_xy_m=dust,solid_xy_m=solid,ball_dust_xy_m=ball_d,ball_solid_xy_m=ball_s,solid_von_mises_Pa=stress,dust_diagnostics=sd,solid_diagnostics=ss)
 (OUT/'碰撞历程.writing.npz').replace(OUT/'碰撞历程.npz')
 config=dict(grid=[N,N],side_m=L,density_kg_m3=RHO,thickness_m=THICKNESS,young_Pa=YOUNG,poisson=NU,ball_mass_kg=BALL_MASS,ball_radius_m=BALL_R,ball_initial_xy_m=BALL_START,ball_initial_velocity_m_s=BALL_V,simulation_duration_s=END,substeps_per_frame=SUBSTEPS,contact_rate_s_inv=CONTACT_RATE,contact_damping_ratio=DAMPING_RATIO,dust_restitution=dust_solver.e,
             model='左：连续无压尘埃，刚性圆盘无摩擦瞬时碰撞，解析出射区域；50×50 轨迹仅用于取样。右：二维共旋三角形有限元，平面应力，单向阻尼接触。',
             diagnostic_columns=['total_energy_J','px_kg_m_s','py_kg_m_s','min_J_to_date','max_penetration_m_to_date','dissipated_contact_work_J'])
 (OUT/'参数.json').write_text(json.dumps(config,ensure_ascii=False,indent=2),'utf8')


