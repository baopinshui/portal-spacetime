"""3-D SI tetrahedra in the finite-depth moving Weyl face, double precision CUDA."""
import json, math, itertools, sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
RIM=HERE.parent/'offline-rim'
sys.path.insert(0,str(RIM))
from backend import cp,packed_material
from model import csr
CFG=json.loads((RIM/'config.json').read_text(encoding='utf8'))
SIDE=.88
V=3.
GAP=.20
A=.09
R0=1.5*math.sqrt(2)*SIDE
C=299792458.
FRONT=GAP/V
FPS=60
DURATION=5
N=48
LAW={'soft':0,'gel':1,'steel':2}
MAT=dict(CFG['materials'])
MAT['soft']=dict(label='SI unbreakable finite-strain Maxwell',rho=1000.,mu=180.,muv=100.,
                 bulk=120.,relax=.4,onset=0.,Gf=0.,kind=0,hardening=0.,**{'yield':0.})
ERRORS={1:'节点状态非有限',2:'触及门框，超出正面坐标片',4:'承载四面体发生翻转或退化',
        8:'本构状态不再有效',16:'自接触点重合',32:'速度超出低速材料模型范围或非有限'}
def reason(bits):
    return '、'.join(v for k,v in ERRORS.items() if bits&k)

def mesh(n,rho,wedge):
    # Alternating Freudenthal diagonals match across all faces and reflect about x=y=0.
    ref=np.indices((n+1,)*3).reshape(3,-1).T.astype('f8')
    ref=SIDE*(ref/n-.5)
    origin=np.indices((n,n,n)).reshape(3,-1).T.astype('i4')
    cells=[]
    for perm in itertools.permutations(range(3)):
        t=np.zeros((4,3),'i4')
        for i,axis in enumerate(perm):t[i+1:,axis]=1
        ix=origin[:,None,:]+(t^(origin[:,None,:]&1))
        ix=(ix[:,:,0]*(n+1)+ix[:,:,1])*(n+1)+ix[:,:,2]
        cells.append(ix)
    cells=np.ascontiguousarray(np.vstack(cells),dtype='i4')
    reps=np.arange(len(ref),dtype='i4')
    transform=np.empty((0,4),'i4')
    if wedge:
        assert n%2==0
        # Mirrored grid diagonals give the same tetrahedra under D4.
        i,j,k=np.indices((n+1,)*3,dtype='i4').reshape(3,-1)
        x=i-n//2;y=j-n//2
        keep=(x>=y)&(y>=0)
        reps=reps[keep]
        ix=np.full(len(ref),-1,'i4')
        ix[reps]=np.arange(len(reps))
        u=np.maximum(abs(x),abs(y))+n//2
        v=np.minimum(abs(x),abs(y))+n//2
        source=ix[(u*(n+1)+v)*(n+1)+k]
        transform=np.column_stack((source,abs(x)<abs(y),np.where(x>=0,1,-1),np.where(y>=0,1,-1))).astype('i4')
        cells=ix[cells[np.all(keep[cells],axis=1)]]
        ref=ref[reps]
        assert len(cells)*8==6*n**3 and source.min()>=0
    x=ref[cells]
    d=np.transpose(x[:,1:]-x[:,:1],(0,2,1))
    flip=np.linalg.det(d)<0
    cells[flip,1],cells[flip,2]=cells[flip,2].copy(),cells[flip,1].copy()
    d[flip,:,0],d[flip,:,1]=d[flip,:,1].copy(),d[flip,:,0].copy()
    inv=np.ascontiguousarray(np.linalg.inv(d))
    ptr,conn=csr(cells.ravel(),np.arange(cells.size,dtype='i4'),len(ref))
    mass=(SIDE/n)**3*rho*np.diff(ptr)/24.
    assert np.all(mass>0) and abs(mass.sum()/rho*(8 if wedge else 1)-SIDE**3)<1e-12
    return ref,cells,inv,ptr,conn,mass,reps,transform

def settings(name,n=N):
    mat=MAT[name]
    speed=math.sqrt((mat['bulk']+4*(mat['mu']+mat['muv'])/3)/mat['rho']) if name!='soft' else math.sqrt(2*(mat['mu']+mat['muv'])/mat['rho'])
    dx=SIDE/n
    # Acoustic CFL and front resolution. Fixed dt on each 60 Hz output interval.
    dt=min(.28*dx/speed,.14*dx/V,.01*mat['relax'])
    per=math.ceil(1/(FPS*dt))
    return dict(schema='weyl-face-fem-1',material=name,parameters=mat,n=n,side=SIDE,initial_speed=V,
            front_clearance=GAP,c=C,half_depth=A,initial_radius=R0,front_time_A=FRONT,final_radius_A=R0*.5,
            radius_B=R0,dt=1/(FPS*per),substeps=per,fps=FPS,end_time=DURATION,time='B clock = tau',
            clock_drive='septic smoothstep of maximum advance of last original rear node in A, end z=-a/2',
            formulation='3D Lagrangian P1 tetrahedra / transported natural units / SI low-speed material / Weyl drift',
            contact=name!='soft',fracture=name!='soft',nodes=(n+1)**3,tets=6*n**3,wave_speed=speed)

def build(name,n,wedge,*,implicit=False):
    defs=f"""#define HD __device__ __forceinline__
#define LAW {LAW[name]}
#define WEDGE {int(wedge)}
constexpr int N={n};
constexpr double SIDE={SIDE}, A={A}, R0={R0}, FRONT={FRONT};
"""
    # Keep the tested matrix operations and both local material laws in one translation unit.
    algebra=(RIM/'core.h').read_text(encoding='utf8')
    algebra=algebra[algebra.index('struct M {'):algebra.index('HD M edge_gram')]
    algebra=algebra[:algebra.index('HD double oriented_volume6')]+algebra[algebra.index('HD M dev('):]
    source='\n'.join([defs,algebra,(RIM.parent/'offline-steel/steel_law.h').read_text(encoding='utf8'),
                      (HERE/'face.cu').read_text(encoding='utf8')])
    keys=['clockStep','driftStep','elementStep','finishStep','mirrorHash']
    if implicit:
        if name!='steel' or not wedge:raise ValueError('Implicit continuation requires D4 steel')
        source+='\n'+(HERE/'endpoint.cu').read_text(encoding='utf8')
        keys+=['partners','contactRates','trialPosition','equilibrium','acceptStep','elasticRows','coarsen','invertBlocks',
               'relax','restrictRows','prolongRows','contactCorrection','secantGram','secantUpdate']
    mod=cp.RawModule(code=source,options=('--std=c++17',))
    return {k:mod.get_function(k) for k in keys}

class Solver:
    def __init__(self,name,n=N,wedge=None,*,implicit=False):
        self.name=name
        self.config=c=settings(name,n)
        self.mat=packed_material(MAT[name])
        self.dt=np.float64(c['dt'])
        self.wedge=wedge=name=='steel' if wedge is None else wedge
        self.k=build(name,n,wedge,implicit=implicit)
        self.ref,self.cells,inv,ptr,conn,self.mass,self.reps,self.transform=mesh(n,MAT[name]['rho'],wedge)
        self.nn,self.nt=len(self.ref),len(self.cells)
        self.mult=8 if wedge else 1
        self.config.update(symmetry='D4 xy' if wedge else 'none',stored_nodes=self.nn,stored_tets=self.nt)
        self.reps_gpu=cp.asarray(self.reps)
        self.transform_gpu=cp.asarray(self.transform)
        self.images=cp.empty(((n+1)**3,4)) if wedge else None
        self.n=n
        self.ids,self.inv,self.ptr,self.conn,self.im=[cp.asarray(a) for a in (self.cells,inv,ptr,conn,1/self.mass)]
        self.ff=cp.empty((self.nt,12),dtype=cp.float64)
        self.bad=cp.zeros(1,dtype=cp.int32)
        self.head=cp.empty(1<<((2*(n+1)**3-1).bit_length()),dtype=cp.int32)
        self.next=cp.empty((n+1)**3,dtype=cp.int32)
        self.mask=np.int32(self.head.size-1)
        self.arr=[]
        for _ in range(2):
            self.arr.append(dict(q=cp.zeros((self.nn,4)),p=cp.zeros((self.nn,4)),acc=cp.zeros((self.nn,4)),
                                 g=cp.zeros(8),state=cp.zeros((self.nt,15)),diag=cp.zeros((self.nt,5))))
        self.at=0
        a=self.a
        a['state'][:,11]=-1.
        if name!='gel':a['state'][:,[0,4,8]]=1.
        a['diag'][:,0]=1.
        self.ballistic(0.)

    @property
    def a(self):
        return self.arr[self.at]

    def ballistic(self,t):
        # Exact rigid translation, all particles outside A up to the first surface event.
        assert 0<=t<=FRONT+1.e-12
        a=self.a
        a['q'][:,:3]=cp.asarray(self.ref)
        a['q'][:,2]+=V*t-(SIDE*.5+A+GAP)
        a['q'][:,3]=1.
        a['p'][:,2]=V/math.sqrt(1-(V/C)**2)
        a['g'][:]=cp.asarray([1.,t,0.,-1.,0.,t,0.,FRONT])

    def step(self):
        b=self.arr[1-self.at];a=self.a
        k=self.k; dt=self.dt
        nb=((self.nn+127)//128,)
        tb=((self.nt+127)//128,)
        k['clockStep']((1,),(256,),(a['q'],a['p'],a['acc'],a['g'],b['g'],dt,self.bad))
        if self.name!='soft':self.head.fill(-1)
        k['driftStep'](nb,(128,),(a['q'],a['p'],a['acc'],b['g'],b['q'],b['p'],self.head,self.next,self.mask,self.bad))
        if self.wedge:
            k['mirrorHash'](((self.next.size+127)//128,),(128,),(b['q'],self.transform_gpu,self.images,self.head,self.next,self.mask,self.bad))
        k['elementStep'](tb,(128,),(b['q'],self.ids,self.inv,a['state'],b['state'],self.ff,b['diag'],self.mat,b['g'],self.bad))
        k['finishStep'](nb,(128,),(b['q'],b['p'],b['acc'],self.ptr,self.conn,self.ff,self.im,self.mat,b['g'],self.head,self.next,self.mask,self.bad,self.images if self.wedge else b['q'],self.reps_gpu))
        self.at=1-self.at

    def advance(self,count):
        # On a failed step all further kernels short circuit. Restore the other buffer,
        # which still holds the complete last accepted state, including every history.
        for _ in range(count):self.step()
        bits=int(self.bad.get()[0])
        if bits:
            self.at=int(self.arr[1]['g'].get()[4]<self.arr[0]['g'].get()[4])
            raise ArithmeticError(reason(bits))

    def summary(self):
        a=self.a;g=a['g'].get()
        q,p=a['q'],a['p']
        d=a['diag']
        return dict(t=float(g[5]),t_A=float(g[1]),lambda_A=float(g[0]),diameter_A=2*R0*float(g[0]),
               tail_entry_B_clock=float(g[3]),steps=int(g[4]),
               tail_min_s=float(q[::self.n+1,2].min()),max_momentum_per_mass=float(cp.sqrt(cp.max(cp.sum(p[:,:3]**2,axis=1)))),
               max_vm_Pa=float(d[:,1].max()),max_damage=float(d[:,2].max()),broken=self.mult*int(cp.count_nonzero(d[:,2]>=1.)),
               stored_J=self.mult*float(d[:,3].sum())*(SIDE/self.n)**3/6.)
