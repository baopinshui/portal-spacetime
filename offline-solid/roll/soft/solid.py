"""Python control / portable HDF5 output for the float64 C++ solver."""
import os, ctypes as C, pathlib, time, json
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent
_omp=os.add_dll_directory(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Redist\MSVC\14.42.34433\debug_nonredist\x64\Microsoft.VC143.OpenMP.LLVM')
lib=C.CDLL(str(HERE/'solid_si2.dll'))
P=C.POINTER(C.c_double); V=C.c_void_p
def bind(name,args,result):
    f=getattr(lib,name);f.argtypes=args;f.restype=result;return f
create=bind('solid_create',[C.c_int,C.c_int],V)
destroy=bind('solid_destroy',[V],None)
init=bind('solid_init',[V,C.c_double,C.c_int],None)
orbit=bind('solid_orbit',[V,C.c_double,C.c_double],None)
geometry=bind('solid_geometry',[V,C.c_double,C.c_double,C.c_double],None)
material=bind('solid_material',[V]+[C.c_double]*4,None)
setlaw=bind('solid_law',[V,C.c_int],None)
state=bind('solid_state',[V],P)
size=bind('solid_size',[V],C.c_size_t)
gettime=bind('solid_time',[V],C.c_double)
settime=bind('solid_settime',[V,C.c_double],None)
steps=bind('solid_steps',[V,C.c_double,C.c_int],C.c_int)
error=bind('solid_error',[V],C.c_char_p)
diagnose=bind('solid_diagnose',[V],C.c_int)
diagnostics=bind('solid_diagnostics',[V],P)
momenta=bind('solid_momenta',[V],P)
energies=bind('solid_energies',[V],P)
rhs=bind('solid_rhs',[V],P)
setlight=bind('solid_light_speed',[V,C.c_double],None)
eval_native=bind('solid_eval_si',[P,P,C.c_double],None)
C_SI=299792458.0
ELL=np.pi*.12/2
DEFAULT=dict(mu=.18,lam=0.,muv=.10,relax=.4)
def native_eval(x,c=C_SI):
    x=np.array(x,dtype='d');out=np.empty(38);eval_native(x.ctypes.data_as(P),out.ctypes.data_as(P),1/c**2 if c else 0.);return out
class Solid:
    def __init__(self,n=12,threads=8,params=None,mode=0,t=-3,speed=.5,offset=0,radius=6,spin=.2,body_speed=.5,law='causal',c=C_SI):
        if law!='causal':raise ValueError('This SI solver implements the causal constitutive model only.')
        self.c=c;self.eps=1/c**2 if c else 0.;self.n=n;self.nv=(n+1)**3;self.nc=n**3;self.h=create(n,threads)
        self.speed=speed;self.offset=offset;self.radius=radius;self.spin=spin;self.body_speed=body_speed
        self.law=law;self.params=DEFAULT| (params or {});material(self.h,*self.params.values());setlaw(self.h,int(law=='causal'));orbit(self.h,speed,offset);geometry(self.h,radius,spin,body_speed);setlight(self.h,c);init(self.h,t,mode)
        self.y=np.ctypeslib.as_array(state(self.h),shape=(size(self.h),))
        self.q=self.y[:3*self.nv].reshape(-1,3);self.v=self.y[3*self.nv:6*self.nv].reshape(-1,3)
        self.Z=self.y[6*self.nv:6*self.nv+72*self.nc].reshape(self.nc,8,3,3)
        self.heat=self.y[6*self.nv+72*self.nc:].reshape(self.nc,8)
        self.mode=mode
        k,j,i=np.meshgrid(np.arange(n+1),np.arange(n+1),np.arange(n+1),indexing='ij')
        self.reference=np.stack([i,j,k],-1).reshape(-1,3)*(.88/n)-.44
        w=np.ones((n+1,n+1,n+1));w[[0,-1],:,:]*=.5;w[:,[0,-1],:]*=.5;w[:,:,[0,-1]]*=.5
        self.weights=w.ravel()*(.88/n)**3
        self.surface=np.flatnonzero(np.any(np.isclose(np.abs(self.reference),.44),axis=1))
    @property
    def t(self):return gettime(self.h)
    def advance(self,target,dt):
        count=max(1,int(np.ceil((target-self.t)/dt-1e-10)));step=(target-self.t)/count
        if step<1e-13:return
        got=steps(self.h,step,count)
        if got!=count:raise RuntimeError(f't={self.t}: '+error(self.h).decode())
    def derivative(self):return np.ctypeslib.as_array(rhs(self.h),shape=self.y.shape).copy()
    def diag(self):
        if not diagnose(self.h):raise RuntimeError(error(self.h).decode())
        d=np.ctypeslib.as_array(diagnostics(self.h),shape=(self.nc*8*20,)).reshape(self.nc,8,20)
        p=np.ctypeslib.as_array(momenta(self.h),shape=(self.nv*3,)).reshape(-1,3)
        e=np.ctypeslib.as_array(energies(self.h),shape=(self.nv,))
        return d,p,e
    def close(self):
        if self.h:destroy(self.h);self.h=None
    def __enter__(self):return self
    def __exit__(self,*args):self.close()

def rotation_stats(q,v,weights,E,P,center,L,eps=1/C_SI**2):
    P=np.asarray(P);center=np.asarray(center);L=np.asarray(L);Vc=P/E;v2=Vc@Vc;g=1/np.sqrt(1-eps*v2);b=eps*g*g/(g+1)
    # Boost the angular-momentum tensor about the LAB energy centroid. Its
    # boost part does not vanish in the rest frame when there is spin.
    Lc=L-np.cross(center,P);Lrest=g*Lc-b*(Vc@Lc)*Vc
    rest_center_shift=-eps*np.cross(Vc,Lrest)/(E/g)
    rotation_center=center+rest_center_shift;r=q-rotation_center
    rr=r+b*np.outer(r@Vc,Vc)
    vv=(v+b*np.outer(v@Vc,Vc)-g*Vc)/(g*(1-eps*(v@Vc)))[:,None]
    I=np.eye(3)*np.einsum('i,ij,ij->',weights,rr,rr)-np.einsum('i,ij,ik->jk',weights,rr,rr)
    omega=np.linalg.solve(I,np.einsum('i,ij->j',weights,np.cross(rr,vv)))
    residual=vv-np.cross(omega,rr)
    return dict(center_velocity=Vc.tolist(),omega_rest_chart=omega.tolist(),rest_spin_angular_momentum_chart=Lrest.tolist(),rotation_center_chart=rotation_center.tolist(),rest_center_shift_chart=rest_center_shift.tolist(),rotation_center_definition='Lorentz-transformed center of energy in total-momentum rest frame',nonrigid_v_rms=float(np.sqrt(np.sum(weights*np.sum(residual**2,axis=1))/weights.sum())),nonrigid_v_max=float(np.linalg.norm(residual,axis=1).max()))

def motion_stats(s,d,p,e,point_stats=None):
    excessE=float(e.sum());totalE=float(s.weights.sum()+s.eps*excessE);totalP=p.sum(0);center=np.einsum('i,ij->j',s.weights+s.eps*e,s.q)/totalE
    out=dict(t=s.t,energy=excessE,energy_mass_equivalent=totalE,momentum=totalP.tolist(),center=center.tolist(),angular_momentum=np.cross(s.q,p).sum(0).tolist(),min_s=float(s.q[:,2].min()),max_s=float(s.q[:,2].max()),max_radius=float(np.linalg.norm(s.q[:,:2],axis=1).max()))
    if point_stats is None:
        out.update(heat=float(s.heat.mean()),min_J=float(d[...,9].min()),max_J=float(d[...,9].max()),max_speed=float(np.sqrt(d[...,10].max())))
        stretches=np.sqrt(np.linalg.eigvalsh(d[...,:9].reshape(-1,3,3)))
        out.update(min_stretch=float(stretches.min()),max_stretch=float(stretches.max()))
    else:out.update(point_stats)
    if s.q[:,2].max() < -ELL or s.mode:
        out.update(rotation_stats(s.q,s.v,s.weights,totalE,totalP,center,out['angular_momentum'],s.eps))
    return out

def sound_bound(s,d):
    # Conservative ALL-direction frozen-internal-variable acoustic speed bound.
    # In the instantaneous material rest frame: M=(e-kappa)I-G,
    # Q(n)=(n.G.n)I+(lambda-kappa) nn^T. Q <= scalar I.
    Cc=d[...,:9].reshape(-1,3,3);Z=s.Z.reshape(-1,3,3)
    if s.law=='causal':
        Jz=np.sqrt(np.linalg.det(Z));J=d[...,9].ravel()
        F=np.linalg.cholesky(Cc).swapaxes(1,2);Ft=F.swapaxes(1,2)
        G=s.params['mu']*(F@Ft)+s.params['muv']*Jz[:,None,None]*(F@np.linalg.solve(Z,Ft))
        eigen=np.linalg.eigvalsh(G);kmax=(eigen[:,1]+eigen[:,2])/J;kmin=(eigen[:,0]+eigen[:,1])/J
        dust=1+s.eps*(s.heat.ravel()-2*(s.params['mu']+s.params['muv']))
        return dict(sound_speed_upper_bound=float(np.sqrt((kmax/(dust+s.eps*kmax)).max())),min_rest_inertia=float((dust+s.eps*kmin).min()))
    ev,U=np.linalg.eigh(Cc);root=(U*np.sqrt(ev)[:,None,:])@U.swapaxes(1,2)
    G=s.params['mu']*Cc+s.params['muv']*(root@np.linalg.inv(Z)@root)
    gmax=np.linalg.eigvalsh(G)[:,-1];kap=s.params['lam']*np.log(d[...,9].ravel())-s.params['mu']-s.params['muv']
    mmin=d[...,11].ravel()-kap-gmax
    bound=(gmax+np.maximum(s.params['lam']-kap,0))/mmin
    return dict(sound_speed_upper_bound=float(np.sqrt(bound.max())),min_rest_inertia=float(mmin.min()))
