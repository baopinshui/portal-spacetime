"""Stage-wise v8/v9 control. No replacement of a metric, velocity or material knot."""
import math
import numpy as np
if __package__:
    from . import constraint_force,gravity
    from .solver import cp
else:
    import constraint_force,gravity
    from solver import cp


def settings(old=None,gain=None,damping=None,ko=None,*,v9=False,restore=None,filter_strength=None):
    v9=v9 or (old or {}).get('version')==2
    cfg=(dict(version=2,gain=.30,damping=3.,ko=.20,shear=True,restore=.40,filter=0.)
         if v9 else dict(version=1,gain=.30,damping=36.,ko=.16))
    if v9 and old and old['version']!=2:
        raise ValueError('start v9 on a pre-feedback or v9 synchronized checkpoint')
    if old:cfg.update(old)
    if restore is not None or filter_strength is not None:
        if not v9:raise ValueError('Hamiltonian response and ADM filtering require v9')
        if restore is not None:cfg['restore']=float(restore)
        if filter_strength is not None:
            if old and old.get('filter',0.)!=filter_strength:
                raise ValueError('do not change the active material sampling rule at restart')
            cfg['filter']=float(filter_strength)
    for key,value in dict(gain=gain,damping=damping,ko=ko).items():
        if value is not None:cfg[key]=float(value)
    if (cfg['version'] not in (1,2) or not 0<=cfg['gain']<math.inf or
        not 0<=cfg.get('restore',0.)<=.5 or not 0<=cfg.get('filter',0.)<=1. or
        not 0<=cfg['ko']<=.5 or not 0<=cfg['damping']<math.inf):
        raise ValueError('invalid continuous control coefficients')
    return cfg


def device_bytes(q):
    (a,b,_),(c,d,_)=constraint_force._bounds(q)
    n=(b-a)*(d-c)*q.c.nz
    return constraint_force.device_bytes(q)+24*n+8*(6*(q.nx+q.ny)+(q.gn+127)//128)


def _weights(x,r,lo,hi,base):
    # Second derivative L is self-adjoint in the dual-cell measure.
    # Form L (W L v). Use the smaller h^3 coefficient on both sides
    # of a dyadic transition. Only the coefficient is tapered, never g.
    # Keep one output halo strictly inside the fine subcycle.
    d=np.diff(x)
    m=np.r_[d[0],d]
    p=np.r_[d,d[-1]]
    t=np.clip((r-abs(x))/(r-min(1.7,.77*r)),0.,1.)
    w=t**3*(10+t*(-15+6*t))
    w[:lo+2]=w[hi-2:]=0.
    effective=np.minimum(base,np.minimum(m,p))
    half=x[effective<.75*base]
    if half.size:
        a=np.minimum(1.,np.min(abs(x[:,None]-half),axis=1)/.30)
        effective=np.minimum(effective,.5*base*(1.+a**3*(10.+a*(-15.+6.*a))))
    return np.stack((2/(m*(m+p)),2/(p*(m+p)),w,w*effective**3*np.sqrt(m*p)),axis=1)


_KO=r'''
// No contribution on the d=-2 residual halo. Constant and linear v are null.
// In uniform rows the symbol is -eps * wave_rate * sin(k*h/2)^4 per axis.
__device__ __forceinline__ double second(const double *v,int d,double4 c){
    return c.x*(v[-d]-v[0])+c.y*(v[d]-v[0]);
}
__device__ __forceinline__ double form(const double *v,int d,const double4 *w,
                                      const double *rate){
    double4 c=w[0],m=w[-1],p=w[1];
    double l=m.w>0.?second(v-d,d,m)*m.w*rate[-d]:0.;
    double r=p.w>0.?second(v+d,d,p)*p.w*rate[d]:0.;
    double a=second(v,d,c)*c.w*rate[0];
    return c.x*(l-a)+c.y*(r-a);
}
extern "C" __global__ void diss(const double *u,double *acc,const double *rate,
                               const double4 *w,double strength){
    int p=blockDim.x*blockIdx.x+threadIdx.x;
    if(p>=NE)return;
    int i=LOX+p/(EY*Z), j=LOY+(p/Z)%EY, k=(i*NY+j)*Z+p%Z;
    const double4 *x=w+i,*y=w+NX+j;
    int b=((i-LOX+1)*(EY+2)+j-LOY+1)*Z+p%Z;
    for(int l=0;l<10;l++){
        int a=(l+10)*GN+k;
        const double *v=u+l*NN+b;
        double r=y->z*form(v,(EY+2)*Z,x,rate+b)+x->z*form(v,Z,y,rate+b+NN);
        const double *rz=rate+2*NN+b;
        int z=p%Z,d=z==0?Z-1:-1,e=z==Z-1?1-Z:1;
        int dd=z<2?Z-2:-2,ee=z>=Z-2?2-Z:2;
        r+=x->z*y->z*(rz[d]*(v[dd]-2.*v[d]+v[0])+rz[e]*(v[ee]-2.*v[e]+v[0])
                     -2.*rz[0]*(v[d]+v[e]-2.*v[0]));
        acc[a]-=(strength/16.)*r;
    }
}
'''


_NORMAL=r'''
// The transport variable is g_t - beta_ADM^i D_i(delta g). Use the
// quadratic stencil at modest shifts, and match the principal operator
// G at very high transport rates on graded rows. Coordinate velocity alone
// can anti-damp one wave branch in a supercritical shift.
__device__ __forceinline__ double left(double2 invh,double b,double c){
    double p=invh.x/(invh.x+invh.y);
    if(fabs(b)<=2.*c)return p;
    if(fabs(b)>=4.*c)return .5;
    double t=.5*fabs(b)/c-1.;
    return p+(.5-p)*t*t*(3.-2.*t);
}
__device__ __forceinline__ double slope(const double *v,int d,double2 invh,double p){
    return p*(v[0]-v[-d])*invh.x+(1.-p)*(v[d]-v[0])*invh.y;
}
extern "C" __global__ void normal(const double *u,const double *bg,const double2 *w,double *out,double *rates,double dt){
    int p=blockDim.x*blockIdx.x+threadIdx.x;
    if(p>=NN)return;
    int i=LOX-1+p/((EY+2)*Z),j=LOY-1+(p/Z)%(EY+2),z=p%Z;
    int k=(i*NY+j)*Z+z;
    METRIC
    const double al=1./sqrt(-b00);
    const double2 x=w[i], y=w[NX+j];
    const double px=left(x,beta1,al*sqrt(xx*inv));
    const double py=left(y,beta2,al*sqrt((g11*g33-g13*g13)*inv));
    rates[p]=dt*(fabs(beta1)+al*sqrt(xx*inv))*sqrt(x.x*x.y);
    rates[p+NN]=dt*(fabs(beta2)+al*sqrt((g11*g33-g13*g13)*inv))*sqrt(y.x*y.y);
    rates[p+2*NN]=dt*(fabs(beta3)+al*sqrt((g11*g22-g12*g12)*inv))/DZ;
    for(int l=0;l<10;l++){
        const double *v=u+l*GN+k;
        out[l*NN+p]=v[10*GN]+beta1*slope(v,NY*Z,x,px)+beta2*slope(v,Z,y,py)+
          (.5/DZ)*beta3*(v[z==Z-1?1-Z:1]-v[z==0?Z-1:-1]);
    }
}
'''


def _metric(names):
    lines=[]
    for n,(i,j) in enumerate(gravity.pairs):
        name=f'r{i}{j}'
        term=f'+bg[{names.index(name)}*NX*NY+k/Z]' if name in names else ''
        lines.append(f'const double g{i}{j}=u[{n}*GN+k]{term};')
    return '\n'.join(lines)+r'''
        const double xx=g22*g33-g23*g23,xy=g13*g23-g12*g33,xz=g12*g23-g13*g22;
        const double inv=1./(g11*xx+g12*xy+g13*xz);
        const double beta1=-inv*(g01*xx+g02*xy+g03*xz);
        const double beta2=-inv*(g01*xy+g02*(g11*g33-g13*g13)+g03*(g12*g13-g11*g23));
        const double beta3=-inv*(g01*xz+g02*(g12*g13-g11*g23)+g03*(g11*g22-g12*g12));
        const double b00=1./(g00+g01*beta1+g02*beta2+g03*beta3);
    '''


def _acceleration(q,names):
    # Reuse the exact same normal-frame transformation as the live rate
    # monitor. Gacc on the first stage is h*a, not a.
    body=gravity._frame_rate().split('if(measure_cfl){')[1].split('monitor[4*GN+k]')[0]
    body=body.replace('monitor[3*GN+k]',r'''b00*(V(10,0)+beta1*V(11,0)+
                    beta2*V(12,0)+beta3*V(13,0)+beta1*r1+beta2*r2+beta3*r3)''')
    src=r'''
    extern "C" __global__ void accel(const double *bg,const double *u,const double *acc,
                                      double *out){
        int k=blockIdx.x*blockDim.x+threadIdx.x;
        __shared__ double peak[128];
        double val=0.;
        if(k<GN){
            #define V(i,j) acc[(i)*GN+k+(j)]
    '''
    src+=_metric(names)+body+r'''
        val=isfinite(norm2)?norm2:1./0.;
        }
        int l=threadIdx.x;
        peak[l]=val;
        __syncthreads();
        for(int d=64;d;d/=2){
            if(l<d)peak[l]=fmax(peak[l],peak[l+d]);
            __syncthreads();
        }
        if(!l)out[blockIdx.x]=sqrt(peak[0]);
    }
    '''
    return cp.RawKernel(q.header+src,'accel')


class Control:
    def __init__(self,s,cfg):
        q=s.mesh
        self.force=constraint_force.ConstraintForce(s,cfg['gain'],
                    shear=cfg.get('shear',False),restore=cfg.get('restore',0.))
        self.ko=cfg['ko']
        (a,b,r),(c,d,t)=constraint_force._bounds(q)
        if self.ko:
            self.n=(b-a-2)*(d-c-2)*q.c.nz
            header=q.header+f'#define NE ({self.n})\n#define LOX ({a+1})\n#define LOY ({c+1})\n#define EY ({d-c-2})\n'
            self.nn=(b-a)*(d-c)*q.c.nz
            header+=f'#define NN ({self.nn})\n'
            self.rates=cp.empty((3,self.nn),cp.float64)
            self.normal=cp.RawKernel(header+_NORMAL.replace('METRIC',_metric(s.gravity_names)),'normal')
            def slopes(x):
                v=1./np.diff(x)
                return np.stack((np.r_[v[0],v],np.r_[v,v[-1]]),axis=1)
            self.slopes=cp.asarray(np.concatenate((slopes(q.x),slopes(q.y))))
            self.kernel=cp.RawKernel(header+_KO,'diss')
            self.weights=cp.asarray(np.concatenate((_weights(q.x,r,a,b,q.dx),_weights(q.y,t,c,d,q.dy))))
        self.peak=cp.empty((q.gn+127)//128,cp.float64)
        self.accel=_acceleration(q,s.gravity_names)

    def stage(self,s,report):
        if report:s._check('synchronized control')
        stats=self.force.measure(s,report=bool(report))
        self.force.apply(s,s.dt)
        if self.ko:
            self.dissipate(s)
        # During the inner pair the outer acceleration buffer holds its
        # endpoint, so only the inner force statistics are meaningful.
        if report and report!='midpoint':
            s.launch(self.accel,s.mesh.gn,(s.bg,s.U,s.Gacc,self.peak))
            stats['frame_accel']=float(self.peak.max().get())/s.dt
        if report:s.force_stats=stats

    def dissipate(self,s):
        # Both the residual and the control were already consumed on this
        # stream. Reuse their storage, then initialize the next force afresh.
        v=self.force.workspace
        s.launch(self.normal,self.nn,(s.U,s.bg,self.slopes,v,self.rates,np.float64(s.dt)))
        s.launch(self.kernel,self.n,(v,s.Gacc,self.rates,self.weights,np.float64(self.ko)))

