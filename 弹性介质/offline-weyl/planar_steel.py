"""Independent x-s plane-strain GPU solve in the finite-depth Weyl face."""
import math
import numpy as np
from solver import HERE,RIM,MAT,cp,packed_material,csr,SIDE,A,R0,C,V,GAP,FRONT,FPS,reason

RESOLUTION=256
CFL=.22
END=128
FRAME=256
TARGET=A+SIDE
BATCH=12
STEEL=MAT['steel']

def mesh(n):
    w=n+1
    ref=np.indices((w,w)).reshape(2,-1).T*(SIDE/n)-SIDE/2
    i,j=np.indices((n,n),dtype='i4').reshape(2,-1)
    flip=(i+j)&1
    a=(i+flip)*w+j
    b=(i+1-flip)*w+j
    t=np.stack([np.column_stack((a,b,a+1,flip)),
                np.column_stack((b+1,a+1,b,3-flip))],axis=1).reshape(-1,4).astype('i4')
    ptr,inc=csr(t[:,:3].ravel(),np.arange(6*n*n,dtype='i4'),len(ref))
    mass=np.diff(ptr)*STEEL['rho']*(SIDE/n)**2/6
    if not (np.all(mass>0) and math.isclose(mass.sum(),STEEL['rho']*SIDE*SIDE)):
        raise ValueError('Invalid nodal mass')
    return ref,t,ptr,inc,mass

def kernels(n,analytic=True):
    defs=f"""#define HD __device__ __forceinline__
#define LAW 2
#define WEDGE 0
constexpr int N={n},width=N+1,nodes=width*width,ne=2*N*N;
constexpr double SIDE={SIDE},A={A},R0={R0},FRONT={FRONT},C2={C}*{C};
constexpr double dx=SIDE/N,ell=dx*.7071067811865475244;
"""
    core=(RIM/'core.h').read_text(encoding='utf8')
    algebra=core[core.index('struct M {'):core.index('HD double oriented_volume6')]
    algebra+=core[core.index('HD M dev('):core.index('struct Response')]
    if analytic:
        # All off-block entries involving y vanish identically, so one Jacobi
        # rotation diagonalizes the entire elastic right Cauchy-Green tensor.
        eigen=r"""
HD void eigen(M a,M& u,double* l){
    u=eye();l[0]=a(0,0);l[1]=a(1,1);l[2]=a(2,2);
    double x=a(0,2);
    if(x==0.)return;
    double tau=(l[2]-l[0])/(2*x);
    double t=copysign(1.,tau)/(fabs(tau)+hypot(1.,tau));
    double c=1./sqrt(1.+t*t),s=t*c;
    l[0]-=t*x;l[2]+=t*x;
    u(0,0)=u(2,2)=c;u(2,0)=-s;u(0,2)=s;
}
"""
        algebra=algebra[:algebra.index('HD void eigen')]+eigen+algebra[algebra.index('struct Material'):]
    steel=(RIM.parent/'offline-steel/steel_law.h').read_text(encoding='utf8')
    face=(HERE/'face.cu').read_text(encoding='utf8')
    # Share the actual ramp, clock quadrature, Weyl drift, p/gamma and
    # hash kernel with the 3-D calculation. The sole geometry restriction
    # is y=0. Reserve an extra 0.1 dx for predicted contacts.
    face=face[face.index('HD double invGamma'):face.index('// Expand all contact')]
    face=face.replace('extern "C" __global__ void clockStep','HD void gateClock')
    face=face.replace('constexpr double cellsize=1.6*dx;', 'constexpr double cellsize=1.71*dx;')
    if 'HD void gateClock' not in face or 'cellsize=1.71*dx' not in face:raise ValueError('Weyl kernel interface changed')
    source='\n'.join([defs,algebra,steel,face,(HERE/'planar.cu').read_text(encoding='utf8')])
    mod=cp.RawModule(code=source,options=('--std=c++17',))
    return {k:mod.get_function(k) for k in ('planarClock','driftStep','planarElements','planarFinish','planarAccept')}

class Plane:
    def __init__(self,n=RESOLUTION,analytic=True):
        self.n=n;self.dx=SIDE/n
        self.ref,self.tri,ptr,inc,self.mass=mesh(n)
        self.nn,self.ne=len(self.mass),len(self.tri)
        self.mat=packed_material(STEEL)
        speed=math.sqrt((STEEL['bulk']+4*STEEL['mu']/3)/STEEL['rho'])
        self.per=math.ceil(speed/(self.dx*CFL*FPS))
        self.dt=np.float64(1./(FPS*self.per))
        self.config=dict(schema='weyl-xs-steel-1',n=n,dx=self.dx,side=SIDE,front_clearance=GAP,
              initial_speed=V,c=C,half_depth=A,initial_radius=R0,final_radius_A=R0/2,radius_B=R0,
              front_time_A=FRONT,material='steel',parameters=STEEL,clock='B',fps=FPS,nodes=self.nn,
              triangles=self.ne,reference_thickness=1.,model='x-s plane strain, F_yy=1 in natural units',
              symmetry='none',integration='FP64 GPU velocity Verlet with Weyl midpoint drift',
              nominal_dt=float(self.dt),wave_speed=speed,contact_phase_limit=.45,
              end_condition='minimum s of original rear nodes >= B face + initial side',
              target_s=TARGET)
        self.k=kernels(n,analytic)
        self.ids,self.ptr,self.inc,self.im=[cp.asarray(x) for x in (self.tri,ptr,inc,1/self.mass)]
        self.ff=cp.empty((3*self.ne,2),'d')
        self.head=cp.empty(1<<((2*self.nn-1).bit_length()),'i4')
        self.next=cp.empty(self.nn,'i4')
        self.mask=np.int32(self.head.size-1)
        self.control=cp.zeros(2,'i4')
        self.stop=self.control[1:]
        self.rates=cp.zeros(4,'d')
        self.arr=[dict(q=cp.zeros((self.nn,4)),p=cp.zeros((self.nn,4)),acc=cp.zeros((self.nn,4)),
                       g=cp.zeros(12),state=cp.zeros((self.ne,15)),diag=cp.zeros((self.ne,5))) for _ in range(2)]
        self.at=0;self.steps=0;self.graphs={}
        self.ballistic(FRONT)
        self.stream=cp.cuda.Stream(non_blocking=True)
        cp.cuda.get_current_stream().synchronize()
        self.set_frame(round(FRONT*FPS)+1)

    @property
    def a(self):return self.arr[self.at]

    def ballistic(self,t):
        assert 0<=t<=FRONT+1.e-12
        a=self.a
        a['q'][:,0]=cp.asarray(self.ref[:,0])
        a['q'][:,2]=cp.asarray(self.ref[:,1]+V*t-(SIDE*.5+A+GAP))
        a['q'][:,3]=1.
        a['p'][:,2]=V/math.sqrt(1-(V/C)**2)
        a['state'][:,[0,4,8]]=1.
        a['state'][:,11]=-1.
        a['diag'][:,0]=1.
        a['g'][:]=cp.asarray([1.,t,0.,-1.,0.,t,0.,FRONT,V*t-SIDE-A-GAP,0.,0.,-1.])

    def set_frame(self,index):
        with self.stream:
            self.rates[3]=index/FPS
            self.stop.fill(0)
        self.stream.synchronize()

    def restore(self,h,frame):
        for k,v in self.a.items():v.set(h[k][:])
        g=self.a['g'].get()
        self.steps=int(g[4]);self.control[0]=self.steps
        self.rates[0]=g[9];self.rates[2]=g[10]
        cp.cuda.get_current_stream().synchronize()
        self.set_frame(frame+1)

    def step(self,slot):
        a,b=self.arr[slot],self.arr[1-slot]
        nb=((self.nn+127)//128,);tb=((self.ne+127)//128,)
        self.k['planarClock']((1,),(256,),(a['q'],a['p'],a['acc'],a['g'],b['g'],self.dt,self.rates,self.control))
        self.head.fill(-1)
        self.k['driftStep'](nb,(128,),(a['q'],a['p'],a['acc'],b['g'],b['q'],b['p'],self.head,self.next,self.mask,self.stop))
        self.k['planarElements'](tb,(128,),(b['q'],self.ids,a['state'],b['state'],self.ff,b['diag'],self.mat,self.stop))
        self.k['planarFinish'](nb,(128,),(b['q'],b['p'],b['acc'],self.ptr,self.inc,self.ff,self.im,self.mat,
                                      b['g'],self.head,self.next,self.mask,self.rates,self.stop))
        self.k['planarAccept']((1,),(256,),(b['q'],b['g'],self.rates,self.control))

    def advance(self,batches=1):
        # Short CUDA graphs. A latched event makes later kernels in this
        # submission no-ops. The last accepted buffer is selected by parity.
        with self.stream:
            if self.at not in self.graphs:
                self.stream.begin_capture()
                for j in range(BATCH):self.step(self.at^(j&1))
                self.graphs[self.at]=self.stream.end_capture()
            graph=self.graphs[self.at]
            for _ in range(batches):graph.launch(self.stream)
            count,flag=map(int,self.control.get())
        self.at^=(count-self.steps)&1;self.steps=count
        if flag not in (0,FRAME,END):
            raise ArithmeticError('接触频率超出积分分辨率' if flag&64 else reason(flag))
        return flag

    def summary(self):
        a=self.a
        g=a['g'].get();d=a['diag'];p=a['p']
        p2=cp.sum(p[:,:3]**2,axis=1)
        vol=.5*self.dx**2
        return dict(t=float(g[5]),t_A=float(g[1]),steps=self.steps,dt=float(g[6]),lambda_A=float(g[0]),
              tail_entry=float(g[3]),tail_exit=float(g[11]),rear_s=float(g[8]),rear_clearance=float(g[8]-A),
              peak_phase=float(g[10]),broken=int(cp.count_nonzero(d[:,2]>=1.)),
              max_stress_MPa=float(cp.max(d[:,1]))/1.e6,max_speed=float(cp.sqrt(cp.max(p2))),
              kinetic_J=float(cp.sum(p2/(self.im*(cp.sqrt(1.+p2/(C*C))+1.)))),
              contact_J=float(cp.sum(a['acc'][:,3])),stored_J=vol*float(cp.sum(d[:,3])),
              dissipated_J=vol*float(cp.sum(a['state'][:,13:15])))
