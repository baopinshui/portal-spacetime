"""Compare projection on/off on the v7 collar in a separate CPU process.

All material labels, both phases, all azimuths, production RK abscissae and
recorded accepted times. Use the same discrete CUDA expressions as CPU loops.
The remote vacuum is cropped only in this diagnostic. Check the discrepancy
against the recorded solution; never write a restart or change a solver file.
"""
from pathlib import Path
import sys,ctypes as C,os,json,math,argparse,re,struct,zipfile,time,copy
import numpy as np
here=Path(__file__).resolve().parent
run=here/'logs'/'full_10'
src=run/'source'
sys.path.insert(0,str(src))
import solver,geometry,gravity,ale,rim_transfer,projection,projection_elliptic
root=Path('E:/portal_nr/full_10')
work=here/'logs'/'v7_projection_check'
work.mkdir(exist_ok=True)
def make_mesh(info,crop):
    c=solver.Config(**info['config'])
    q=solver.Mesh(c)
    q.info=copy.deepcopy(info)
    q.info.pop('atlas',None)
    q.dt=q.info['next_dt']
    q.adapt(*[np.asarray(x)[crop:-crop] for x in info['axes_xy']])
    return q

def source(q,table):
    kernel=r"""
#include <cmath>
#include <intrin.h>
#include <omp.h>
using namespace std;
#define __device__
#define __forceinline__ inline
#define __constant__ const
#define __restrict__ __restrict
inline int atomicCAS(int *p, int a, int b){return _InterlockedCompareExchange((volatile long*)p,b,a);}
inline int atomicAdd(int *p,int a){return _InterlockedExchangeAdd((volatile long*)p,a);}
inline int atomicExch(int *p,int a){return _InterlockedExchange((volatile long*)p,a);}
inline void atomicMax(int *p,int a){
 int v=atomicAdd(p,0);while(v<a){int r=atomicCAS(p,v,a);if(r==v)break;v=r;}
}
inline void __threadfence(){_ReadWriteBarrier();}
inline void sincos(double x,double*a,double*b){*a=sin(x);*b=cos(x);}
#define TRACK_CFL
#define ALE_LABELS
#define CUT_DUAL
#define ADM_TRANSFER
#define ADM_CLOCK
#define CAUSAL_LAW
#define CAUSAL_MONITOR
#define CHARACTERISTIC_CFL
"""
    kernel+=q.header+rim_transfer.header(q)+geometry.cuda+'\n'+(src/'elastic.cu').read_text('utf8')+'\n'+gravity.source(table)
    kernel=kernel.replace('_Pragma("unroll")','')
    kernel=kernel.replace('extern "C" __global__ void ','static void ')
    for name in ['solids','forces','deposit','gravity']:
        kernel=kernel.replace('static void '+name+'(', 'static void '+name+'(int thread,')
    kernel=kernel.split('static void advance(')[0]+'static void gravity('+kernel.split('static void gravity(')[1]
    kernel=re.sub(r'block(?:Dim|Idx)\.x\*block(?:Dim|Idx)\.x\+threadIdx\.x','thread',kernel)
    kernel+=r"""
#define EXPORT extern "C" __declspec(dllexport)
EXPORT void setup(int n){omp_set_num_threads(n);}
EXPORT void step(double *U,double *M,double *G,double *A,double *T,double *buf,int *heads,int *next,
                 double *coef,int *fail,double *faces,double *ref,double *restF,double *restT,double *bg,double *mon,
                 double D,double damping,double dt,double a,int init){
  #pragma omp parallel for
  for(int i=0;i<GN+4;i++)heads[i]=-1;
  #pragma omp parallel for schedule(static)
  for(int i=0;i<PN;i++)solids(i,U,M,buf,heads,next,coef,fail,D,faces,dt,0,ref);
  if(*fail)return;
  #pragma omp parallel for schedule(static)
  for(int i=0;i<PN;i++)forces(i,M,buf,A,restF,dt,a,init);
  #pragma omp parallel for schedule(static)
  for(int i=0;i<GN;i++)deposit(i,buf,heads,next,T,restT,init,U,ref);
  if(init)return;
  #pragma omp parallel for schedule(static)
  for(int i=0;i<GN;i++)gravity(i,bg,U,G,T,restT,dt,a,damping,mon,fail,1);
}
EXPORT void advance_cpu(double *u,double *acc,int n,double b){
  #pragma omp parallel for
  for(int i=0;i<n;i++)u[i]+=b*acc[i];
}
"""
    return kernel
def checkpoint(j):
    return root/('checkpoint_%012d.npz'%j)
def readinfo(j):
    with np.load(checkpoint(j)) as z:
        return json.loads(z['__portal_checkpoint__'].tobytes())['info']
def arrays(j,crop):
    with np.load(checkpoint(j)) as z:
        m=z['material']
    with zipfile.ZipFile(checkpoint(j)) as z:
        e=z.getinfo('metric.npy')
        assert e.compress_type==0
    with checkpoint(j).open('rb') as f:
        f.seek(e.header_offset+26)
        x,y=struct.unpack('<HH',f.read(4))
        f.seek(x+y,1)
        vs=np.lib.format.read_magic(f)
        dims,fort,dtype=(np.lib.format.read_array_header_1_0 if vs[0]==1 else np.lib.format.read_array_header_2_0)(f)
        assert not fort and dtype==np.float64
        u=np.memmap(checkpoint(j),mode='r',offset=f.tell(),dtype=dtype,shape=dims)
        return np.ascontiguousarray(u[:,crop:-crop,crop:-crop]),np.ascontiguousarray(m)
def build(j,crop,band=False):
    q=make_mesh(readinfo(j),crop)
    table=gravity.background(q.x,q.y,q.D,True,contravariant=True)
    code=source(q,table)
    print('shape',q.shape, 'chars',len(code))
    if band:
        # Independent witness replay. Freeze the ends of a local sector.
        for fn,r in [('solids',11),('forces',10),('deposit',10),('gravity',9)]:
            code=code.replace('i++)'+fn+'(i,',f'i++)if(abs(i%Z-84)<={r})'+fn+'(i,')
    (work/f'mirror{crop}{"z" if band else ""}.cpp').write_text(code,'utf8')

def recorded():
    rows={}
    for f in sorted(root.glob('segment_*/steps.jsonl')):
        for line in f.read_bytes().splitlines():
            if not line.endswith(b'}'):continue
            a=json.loads(line)
            rows[a['step']]=dict(a['diagnostics'],tau=a['tau'])
    return rows

class CPU:
    def __init__(self,j,crop,threads,band=False):
        self.t0=time.perf_counter()
        self.rec=recorded()
        self.info=readinfo(j)
        self.q=q=make_mesh(self.info,crop)
        self.j=j
        self.crop=crop
        self.band=band
        self.lib=lib=C.CDLL(str(work/f'mirror{crop}{"z" if band else ""}.dll'))
        lib.step.argtypes=[C.c_void_p]*16+[C.c_double]*4+[C.c_int]
        lib.step.restype=None
        lib.setup(threads)
        lib.advance_cpu.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_double]
        lib.advance_cpu.restype=None
        self.U=np.zeros((20,*q.shape))
        self.M=np.zeros((6,2,*q.body))
        self.G=np.zeros_like(self.U)
        self.A=np.zeros_like(self.M)
        self.T=np.zeros_like(self.U[:10])
        self.buf=np.zeros((66,2,*q.body))
        self.heads=np.empty(q.gn+4,np.int32)
        self.link=np.empty(2*q.mn,np.int32)
        self.coef=ale.coefficients(q)
        self.flag=np.zeros(43,np.int32)
        self.face=np.empty((2,2*(q.mx+q.my),q.c.nz,4,6))
        ref=geometry.metric(q.x[:,None],q.y[None,:],q.D)[0]
        self.ref=ref[[1,1,2,3],[1,2,2,3]]
        self.restF=np.zeros((3,2,q.mx,q.my))
        self.restT=np.zeros((10,q.nx,q.ny))
        self.bg=np.stack(list(gravity.background(q.x,q.y,q.D,True,contravariant=True).values()))
        self.mon=np.zeros((2,*q.shape))
        self.args=[self.U,self.M,self.G,self.A,self.T,self.buf,self.heads,self.link,self.coef,
                   self.flag,self.face,self.ref,self.restF,self.restT,self.bg,self.mon]
        assert all(v.flags.c_contiguous for v in self.args)
        self.h=self.rec[j]['next_dt']
        self.stage(0,1)
        self.stage(0)
        print('static acc',np.max(abs(self.A)),np.max(abs(self.G)),flush=True)
        self.reset(j)
    def reset(self,j):
        print('loading',j,flush=True)
        self.j=j
        self.h=self.rec[j]['next_dt']
        self.U[:],self.M[:]=arrays(j,self.crop)
        self.stage(0)
        self.trace('start')
    def stage(self,a,init=0):
        self.flag.fill(0)
        self.lib.step(*(v.ctypes.data for v in self.args),self.q.D,self.q.c.damping,self.h,a,init)
        if self.flag[0]:raise ValueError(f'kernel stop {self.j} {a} {self.flag[0]}')
    def advance(self):
        k=self.j+1
        h=self.rec[k]['step_dt']
        assert abs(h-self.rec[self.j]['next_dt'])<1e-13
        if h!=self.h:
            self.G*=h/self.h
            self.A*=h/self.h
        self.h=h
        for a,b in ((0.,1/3),(-5/9,15/16),(-153/128,8/15)):
            if a:self.stage(a)
            for u,v in ((self.U,self.G),(self.M,self.A)):
                self.lib.advance_cpu(u.ctypes.data,v.ctypes.data,u.size,b)
        self.j=k
        self.stage(0)
    def trace(self,kind):
        b=self.buf
        s=b[42]
        a=b[56]
        if self.band:
            s=s.copy()
            a=a.copy()
            s[...,:80]=s[...,89:]=1.e6
            a[...,:80]=a[...,89:]=1.
        x,y,z=self.A[3:]
        acc=x*b[57]+y*b[58]+z*b[59]
        p=(self.h*abs(b[55])+2*abs(acc))/s
        d=(b[60]*x*x+b[63]*y*y+b[65]*z*z+2*(b[61]*x*y+b[62]*x*z+b[64]*y*z))/s
        rate=p+np.sqrt(p*p+2*d)
        speed2=1.-s/a
        def key(arr):return tuple(map(int,np.unravel_index(np.argmax(arr),s.shape)))
        ic,ir,iv=key(-s),key(rate),key(speed2)
        rec=self.rec[self.j]
        def data(k):
            return dict(index=k,s=float(s[k]),a2=float(a[k]),v=float(np.sqrt(speed2[k])),
                        gamma=float(np.sqrt(a[k]/s[k])),clock_cap=float(self.q.h*self.h/rate[k]),
                        ds_metric=float(b[55][k]),ds_acc=float(-2*acc[k]/self.h),
                        ds=float(b[55][k]-2*acc[k]/self.h),position_increment=self.M[(slice(0,3),*k)].tolist(),
                        velocity=self.M[(slice(3,6),*k)].tolist())
        report=dict(j=self.j,t=self.q.h*rec['tau'],kind=kind,min_s=data(ic),rate=data(ir),speed=data(iv),
                    ref_min=rec['clock_min'],ref_cap=self.q.h*rec['step_dt']/rec['clock_rate_step'],
                    witness=[data((1,i,0,84)) for i in range(30,36)])
        print('%7.2fs'%(time.perf_counter()-self.t0),self.j,kind,'min %.9f / %.9f'%(
              s[ic],rec['clock_min']),ic,'vmax %.8f'%np.sqrt(speed2[iv]),iv,'cap %.6g / %.6g'%(
              report['rate']['clock_cap'],report['ref_cap']),ir,flush=True)
        return report

def experiment(j,end,kind,crop=56,threads=6):
    with (work/f'{kind}_{j}_{end}.jsonl').open('w',encoding='utf8') as f:
        c=CPU(j,crop,threads,band=kind=='archive')
        def save(name):
            f.write(json.dumps(c.trace(name))+'\n')
            f.flush()
        save('start')
        while c.j<end:
            c.advance()
            if kind!='off' and (c.rec[c.j].get('projection') or {}).get('amount',0)>0:
                save('before')
                project(c,kind)
            save(kind)

def project(c,kind):
    """Insert recorded post-correction metric and slope near the witness.
    For this experiment do not estimate an elliptic inverse in a small box.
    The published grid gives the actual synchronized global projection.
    """
    assert kind=='archive' and c.band
    sys.path.insert(0,str(here.parent/'tests'))
    import adaptive_io
    with adaptive_io.ArchiveReader(root,capacity=2) as ar:
        grid=ar._select(c.j)
        grid._select(c.j)
        assert tuple(grid._window.side)==(12,12,16)
        assert np.array_equal(np.asarray(grid.info['axes_xy'][0])[c.crop:-c.crop],c.q.x)
        assert np.array_equal(np.asarray(grid.info['axes_xy'][1])[c.crop:-c.crop],c.q.y)
        for i in range(96,144,12):
            for j in range(72,120,12):
                for k in (64,80):
                    a,b=i-c.crop,j-c.crop
                    block=grid._get((i,j,k))[c.j-grid._base]
                    c.U[:,a:a+12,b:b+12,k:k+16]=block
    c.stage(0)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('task',choices=('build','archive','off'))
    p.add_argument('--start',type=int,default=1577)
    p.add_argument('--end',type=int,default=1592)
    p.add_argument('--threads',type=int,default=6)
    opt=p.parse_args()
    if opt.task=='build':
        for band in (False,True):build(opt.start,56,band)
    else:
        experiment(opt.start,opt.end,opt.task,threads=opt.threads)


