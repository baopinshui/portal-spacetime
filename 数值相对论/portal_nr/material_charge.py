"""Per-phase Noether charge of periodic *material-label* translations.

The phase action has no explicit dependence on A^z. For Y=A+u its
continuum current is (p.F_z, Pi^a.F_z - delta^a_z L). Free traction
and periodicity eliminate the boundary flux. The finite angular stencil
is not continuously translation invariant. Measure drift against the
original initial data, never feed it back as a nodal velocity shift.
"""
from functools import lru_cache
import numpy as np
if __package__:
    from . import initial
    from .solver import cp,materials
else:
    import initial
    from solver import cp,materials


@lru_cache(maxsize=8)
def initial_anchor(c):
    """Exact initial Legendre map, before any ALE, remeshing or slicing."""
    D=c.radius_m/(2*c.a_m/np.pi)
    dx,dy,dz=np.pi/c.sx,np.pi/c.sy,2*np.pi*D/c.nz
    x=(np.arange(c.sx+1)-.5*c.sx)*dx
    y=(np.arange(c.sy+1)-.5*c.sy)*dy
    z=np.arange(c.nz)*dz
    b,p,_,_,wz,w,vol=materials(x,y,D,dx,dy)[:,:,:,None]
    _,plus,minus=initial.data(x[:,None,None],y[None,:,None],z[None,None,:],
                    D,c.amp,c.mode,c.cx,c.cy,c.radius,causal=True)
    values=[]
    for sign,v in ((1,plus),(-1,minus)):
        gamma=1./np.sqrt(1.-v[0]**2-(b*v[1])**2-(p*v[2])**2)
        pz=sign*vol*(6*w*(gamma+1.)+sign*wz)*p**2*v[2]
        values.append((float(pz.sum()*dx*dy*dz),float(abs(pz).sum()*dx*dy*dz)))
    return tuple(values)


# buf[31:34] is the signed, weighted action derivative w.r.t. b_i=gamma_ij beta^j.
# The action depends on beta and velocity via V+beta, so lower with gamma to get p.
# buf[60:66] holds the particle gamma, *not* the grid gamma. One read-only
# pass and fixed reductions, no per-label host download or extra matter stage.
_reduce=cp.RawKernel(r"""
extern "C" __global__ void charge(const double *m,const double *buf,double *out,
                                  int count,int nz,double inv2dz){
    int t=threadIdx.x, h=blockIdx.y, j=128*blockIdx.x+t;
    double q4=0.,q2=0.,pz=0.;
    if(j<count){
        int n=h*count+j, N=2*count, z=j%nz;
        double a=buf[31*N+n], b=buf[32*N+n], c=buf[33*N+n];
        double p[3]={a*buf[60*N+n]+b*buf[61*N+n]+c*buf[62*N+n],
                     a*buf[61*N+n]+b*buf[63*N+n]+c*buf[64*N+n],
                     a*buf[62*N+n]+b*buf[64*N+n]+c*buf[65*N+n]};
        q2=q4=pz=p[2];
        #pragma unroll
        for(int i=0;i<3;i++){
            const double *u=m+i*N+n-z;
            double a1=u[z+1<nz?z+1:0]-u[z?z-1:nz-1];
            double a2=u[z+2<nz?z+2:z+2-nz]-u[z>=2?z-2:z+nz-2];
            q2+=p[i]*a1*inv2dz;
            q4+=p[i]*(8.*a1-a2)*(inv2dz/6.);
        }
    }
    __shared__ double v[4][128];
    v[0][t]=q4;v[1][t]=q2;v[2][t]=fabs(q4);v[3][t]=pz;
    __syncthreads();
    for(int span=64;span;span>>=1){
        if(t<span){
            #pragma unroll
            for(int i=0;i<4;i++)v[i][t]+=v[i][t+span];
        }
        __syncthreads();
    }
    if(t<4)out[(4*h+t)*gridDim.x+blockIdx.x]=v[t][0];
}
""",'charge')


def observe(s):
    if not (s.adm and s.causal):raise ValueError('ADM causal stage required')
    q=s.mesh
    blocks=(q.mn+127)//128
    out=cp.empty((2,4,blocks),dtype=np.float64)
    _reduce((blocks,2),(128,),(s.M,s.buf,out,np.int32(q.mn),np.int32(s.c.nz),np.float64(.5/q.dz)))
    sums=out.get().sum(axis=2)*(q.dx*q.dy*q.dz)
    if not np.isfinite(sums).all():raise FloatingPointError('nonfinite material-label charge')
    result={}
    for key,current,ref in zip(('plus','minus'),sums,initial_anchor(s.c)):
        value,second,absolute,pz=map(float,current)
        start,scale=ref
        result[key]=dict(initial=start,initial_l1=scale,value=value,second=second,
            l1=absolute,spatial_pz=pz,drift=value-start,
            drift_over_initial_l1=(value-start)/scale if scale else None,
            stencil_gap=abs(value-second))
    return result
