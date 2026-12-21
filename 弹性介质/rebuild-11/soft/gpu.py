"""CUDA kernels generated from exactly the same point physics as solver.cpp.
GPU is an acceleration of the float64 FEM, not a reduced physics model.
"""
import os,re,pathlib,time
import numpy as np
from solid import *
import site
_dlls=[]
for root in site.getsitepackages():
    for p in pathlib.Path(root,'nvidia').glob('*/bin'):_dlls.append(os.add_dll_directory(str(p)))
import cupy as cp

def source(solid=None):
    s=(HERE/'solver.cpp').read_text();s=s[s.index('constexpr double PI='):s.index('struct Solid {')]
    s=s.replace('double& operator','__device__ double& operator').replace('double operator','__device__ double operator')
    s=re.sub(r'^(V|M|double|Metric|Eval) ([a-zA-Z_][^\n]*?\{)',r'__device__ __forceinline__ \1 \2',s,flags=re.M)
    s=s.replace('std::abs','fabs').replace('std::memcpy(a.x,p,24);','for(int i=0;i<3;i++)a[i]=p[i];').replace('std::memcpy(a.x,p,72);','for(int i=0;i<9;i++)a.x[i]=p[i];')
    s=s.replace('constexpr double EPS=1.0/(299792458.0*299792458.0);','constexpr double EPS='+format(solid.eps if solid is not None else 1/C_SI**2,'.17e')+';')
    code=s+r'''
extern "C" __global__ void quadrature(const double* state,double* out,double* force,double* mass,double* stress,int* bad,int n,double mu,double lam,double muv,double relax,int law,int flat,double speed,double radius,double spin){
 int qi=blockIdx.x*blockDim.x+threadIdx.x,nc=n*n*n,nv=(n+1)*(n+1)*(n+1);if(qi>=nc*8)return;
 int e=qi/8,b=qi%8,ix=e%n,iy=(e/n)%n,iz=e/(n*n),ids[8];double dx=.88/n;
 for(int c=0;c<8;c++)ids[c]=ix+(c&1)+(n+1)*(iy+((c>>1)&1)+(n+1)*(iz+(c>>2)));
 const double *q=state,*v=state+3*nv,*Z=state+6*nv,*heat=Z+72*nc;M F,Fd;
 for(int j=0;j<3;j++){int ip=ids[b|(1<<j)],im=ids[b&~(1<<j)];for(int i=0;i<3;i++){F(i,j)=(q[3*ip+i]-q[3*im+i])/dx;Fd(i,j)=(v[3*ip+i]-v[3*im+i])/dx;}}
 Eval r=evaluate(F,Fd,vec(q+3*ids[b]),vec(v+3*ids[b]),mat(Z+9*qi),heat[qi],Material{mu,lam,muv,relax,law},flat,speed,radius,spin);
 if(!(det(F)*(flat?1:-1)>1e-5&&EPS*r.speed2<.995&&isfinite(r.energy)&&det(mat(Z+9*qi))>1e-8)){atomicAdd(bad,1);return;}
 for(int i=0;i<9;i++){out[6*nv+9*qi+i]=r.Zdot.x[i];if(EPS!=0)mass[9*qi+i]=r.mass.x[i];stress[9*qi+i]=r.P.x[i];}
 out[6*nv+72*nc+qi]=r.heatdot;for(int i=0;i<3;i++)force[3*qi+i]=r.metricForce[i]-r.drift[i];
}
extern "C" __global__ void gather(const double* state,double* out,const double* force,const double* mass,const double* stress,int* bad,int n){
 int i=blockIdx.x*blockDim.x+threadIdx.x,nv=(n+1)*(n+1)*(n+1);if(i>=nv)return;
 int ix=i%(n+1),iy=(i/(n+1))%(n+1),iz=i/((n+1)*(n+1));M Msum;V f;double dx=.88/n;
 for(int b=0;b<8;b++){int x=ix-(b&1),y=iy-((b>>1)&1),z=iz-(b>>2);if(x<0||x>=n||y<0||y>=n||z<0||z>=n)continue;
  int e=x+n*(y+n*z),qi=8*e+b;Msum=Msum+(EPS==0?ident():mat(mass+9*qi));f=f+vec(force+3*qi);
  for(int j=0;j<3;j++){int other=8*e+(b^(1<<j));double sign=(b&(1<<j))?1:-1;for(int a=0;a<3;a++)f[a]+=sign*(stress[9*qi+3*a+j]+stress[9*other+3*a+j])/dx;}
 }
 if(!(Msum(0,0)>0&&Msum(0,0)*Msum(1,1)-Msum(0,1)*Msum(1,0)>0&&det(Msum)>0)){atomicAdd(bad,1);return;}
 V a=inv(Msum)*f;for(int j=0;j<3;j++){out[3*nv+3*i+j]=a[j];out[3*i+j]=state[3*nv+3*i+j];}
}
extern "C" __global__ void stage(const double* original,const double* from,const double* k,double* out,int sz,double a,double b,double dt){
 int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<sz)out[i]=a*original[i]+b*(from[i]+dt*k[i]);
}
__device__ V eigenvalues(M a){
 double q=trace(a)/3,p2=0;for(int i=0;i<3;i++)for(int j=0;j<3;j++){double x=a(i,j)-(i==j?q:0);p2+=x*x;}double p=sqrt(p2/6);
 if(p<1e-30)return V{{q,q,q}};
 M b=(a-ident()*q)*(1/p);double r=fmax(-1.,fmin(1.,det(b)*.5)),angle=acos(r)/3;
 double lo=q+2*p*cos(angle+2*PI/3),hi=q+2*p*cos(angle);return V{{lo,3*q-lo-hi,hi}};
}
extern "C" __global__ void diagnostic_points(const double* state,double* scalars,double* pe,int n,double speed,double radius,double spin){
 int qi=blockIdx.x*blockDim.x+threadIdx.x,nc=n*n*n,nv=(n+1)*(n+1)*(n+1);if(qi>=8*nc)return;
 int e=qi/8,b=qi%8,ix=e%n,iy=(e/n)%n,iz=e/(n*n),ids[8];double dx=.88/n;
 for(int c=0;c<8;c++)ids[c]=ix+(c&1)+(n+1)*(iy+((c>>1)&1)+(n+1)*(iz+(c>>2)));
 M F;for(int j=0;j<3;j++){int ip=ids[b|(1<<j)],im=ids[b&~(1<<j)];for(int i=0;i<3;i++)F(i,j)=(state[3*ip+i]-state[3*im+i])/dx;}
 V q=vec(state+3*ids[b]),v=vec(state+3*nv+3*ids[b]);M Z=mat(state+6*nv+9*qi);double heat=state[6*nv+72*nc+qi];
 // Production uses the causal law only. Filled in with the run's constants.
 Material matpar=DIAGNOSTIC_MATERIAL;
 Eval r=evaluate(F,M{},q,v,Z,heat,matpar,false,speed,radius,spin);
 for(int i=0;i<3;i++)pe[4*qi+i]=r.momentum[i];pe[4*qi+3]=dot(r.momentum,v)-r.lagrangian;
 Metric g=metric(q,false,speed,radius,spin,matpar.eps);V z=v+g.beta;double l=r.properRate;
 M G0=(F*tr(F))*matpar.mu+(F*inv(Z)*tr(F))*(matpar.muv*sqrt(det(Z)));
 M Hr=ident()+outer(z,z)*(matpar.eps/(l*(g.N+l))),Gr=Hr*G0*Hr;V ge=eigenvalues(Gr),stretches=eigenvalues(r.C);
 double kmax=(ge[1]+ge[2])/r.J,kmin=(ge[0]+ge[1])/r.J,dust=1+matpar.eps*(heat-2*(matpar.mu+matpar.muv));
 scalars[6*qi]=r.J;scalars[6*qi+1]=r.speed2;scalars[6*qi+2]=sqrt(fmax(0.,stretches[0]));scalars[6*qi+3]=sqrt(fmax(0.,stretches[2]));scalars[6*qi+4]=kmax/(dust+matpar.eps*kmax);scalars[6*qi+5]=dust+matpar.eps*kmin;

}
extern "C" __global__ void diagnostic_gather(const double* pe,double* out,int n){
 int i=blockIdx.x*blockDim.x+threadIdx.x,nv=(n+1)*(n+1)*(n+1);if(i>=nv)return;
 int ix=i%(n+1),iy=(i/(n+1))%(n+1),iz=i/((n+1)*(n+1));double dx=.88/n,total[4]={0,0,0,0};
 for(int b=0;b<8;b++){int x=ix-(b&1),y=iy-((b>>1)&1),z=iz-(b>>2);if(x<0||x>=n||y<0||y>=n||z<0||z>=n)continue;
 int qi=8*(x+n*(y+n*z))+b;for(int j=0;j<4;j++)total[j]+=pe[4*qi+j];}
 for(int j=0;j<4;j++)out[4*i+j]=total[j]*dx*dx*dx/8;
}
'''
    code=code.replace('DIAGNOSTIC_MATERIAL','Material{.18,0,.1,.4,1}' if solid is None else 'Material{'+','.join(format(float(solid.params[k]),'.17e') for k in DEFAULT)+',1}')
    if solid is not None:
        vals=[solid.params[k] for k in DEFAULT]
        literal=lambda x:format(float(x),'.17e')
        code=code.replace('Material{mu,lam,muv,relax,law}','Material{'+','.join(map(literal,vals))+','+str(int(solid.law=='causal'))+'}')
        code=code.replace(',flat,speed,radius,spin);',','+','.join([str(int(solid.mode!=0)),literal(solid.speed),literal(solid.radius),literal(solid.spin)])+');')
        code=re.sub(r'(extern "C" __global__ void (?:quadrature|gather|diagnostic_points|diagnostic_gather)\([^\n]*\)\{)',lambda m:m[0].replace('int n,','int unused_n,').replace('int n)','int unused_n)')+'\n constexpr int n='+str(solid.n)+';',code)
    return code

class GPUSolid(Solid):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.mod=cp.RawModule(code=source(self),options=('--std=c++17','--fmad=false'))
        self.quad=self.mod.get_function('quadrature');self.gather=self.mod.get_function('gather');self.stage=self.mod.get_function('stage')
        self.gy=cp.asarray(self.y);self.g1=cp.empty_like(self.gy);self.g2=cp.empty_like(self.gy);self.gk=cp.empty_like(self.gy)
        self.force=cp.empty((self.nc*8,3),dtype='d');self.mass=cp.empty((self.nc*8,9),dtype='d');self.stress=cp.empty_like(self.mass);self.bad=cp.zeros(1,dtype='i')
        self.gt=self.t;self.sizes=[((self.nc*8+127)//128,),((self.nv+127)//128,),((self.y.size+255)//256,)]
        self.dgpoints=self.mod.get_function('diagnostic_points');self.dggather=self.mod.get_function('diagnostic_gather')
        self.dgscalars=cp.empty((8*self.nc,6),dtype='d');self.dgpe=cp.empty((8*self.nc,4),dtype='d');self.dgnodes=cp.empty((self.nv,4),dtype='d')
    @property
    def t(self):return getattr(self,'gt',super().t)
    def grhs(self,y):
        pars=tuple(np.float64(self.params[k]) for k in DEFAULT)
        self.quad(self.sizes[0],(128,),(y,self.gk,self.force,self.mass,self.stress,self.bad,np.int32(self.n),*pars,np.int32(self.law=='causal'),np.int32(self.mode!=0),np.float64(self.speed),np.float64(self.radius),np.float64(self.spin)))
        self.gather(self.sizes[1],(128,),(y,self.gk,self.force,self.mass,self.stress,self.bad,np.int32(self.n)))
    def advance(self,target,dt):
        count=max(1,int(np.ceil((target-self.t)/dt-1e-10)));h=np.float64((target-self.t)/count);sz=np.int32(self.y.size)
        if h<1e-13:return
        self.bad.fill(0)
        for _ in range(count):
            self.grhs(self.gy);self.stage(self.sizes[2],(256,),(self.gy,self.gy,self.gk,self.g1,sz,np.float64(0),np.float64(1),h))
            self.grhs(self.g1);self.stage(self.sizes[2],(256,),(self.gy,self.g1,self.gk,self.g2,sz,np.float64(.75),np.float64(.25),h))
            self.grhs(self.g2);self.stage(self.sizes[2],(256,),(self.gy,self.g2,self.gk,self.gy,sz,np.float64(1/3),np.float64(2/3),h))
        if self.bad.get()[0]:raise RuntimeError('GPU admissibility failure; state not accepted')
        self.gt=target;settime(self.h,target);self.gy[:6*self.nv].get(out=self.y[:6*self.nv])
    def sync(self):self.gy.get(out=self.y)
    def upload(self):self.gy.set(self.y);self.gt=gettime(self.h)
    def diag(self):self.sync();return super().diag()
    def fast_stats(self):
        if self.law!='causal' or self.mode:
            d,p,e=self.diag();return motion_stats(self,d,p,e)|sound_bound(self,d)
        self.dgpoints(self.sizes[0],(128,),(self.gy,self.dgscalars,self.dgpe,np.int32(self.n),np.float64(self.speed),np.float64(self.radius),np.float64(self.spin)))
        self.dggather(self.sizes[1],(128,),(self.dgpe,self.dgnodes,np.int32(self.n)))
        lo=cp.min(self.dgscalars,axis=0).get();hi=cp.max(self.dgscalars,axis=0).get();pe=self.dgnodes.get()
        stats=dict(min_J=float(lo[0]),max_J=float(hi[0]),max_speed=float(np.sqrt(hi[1])),min_stretch=float(lo[2]),max_stretch=float(hi[3]),sound_speed_upper_bound=float(np.sqrt(hi[4])),min_rest_inertia=float(lo[5]),heat=float(cp.mean(self.gy[6*self.nv+72*self.nc:]).get()))
        if not all(np.isfinite(list(stats.values()))):raise RuntimeError('Nonfinite GPU diagnostic')
        return motion_stats(self,None,pe[:,:3],pe[:,3],stats)

if __name__=='__main__':
    print('GPU',cp.cuda.runtime.getDeviceProperties(0)['name'],flush=True)
    with GPUSolid(n=8) as gpu,Solid(n=8) as cpu:
        gpu.grhs(gpu.gy);a=gpu.gk.get();b=cpu.derivative();print('rhs max difference',np.max(np.abs(a-b)),flush=True);assert abs(a-b).max()<1e-11
        gpu.advance(1,.01);cpu.advance(1,.01);gpu.sync();err=abs(gpu.y-cpu.y).max();print('trajectory max difference',err,flush=True);assert err<1e-10
    with GPUSolid(n=32) as gpu:
        start=time.perf_counter();gpu.advance(-2.9,.004);print('n32 .1 time units',time.perf_counter()-start,flush=True)
