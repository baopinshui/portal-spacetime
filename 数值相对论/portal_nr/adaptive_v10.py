"""Production v10 split feedback inside the existing graded ADM collar.

The control changes only the ten accelerations. The source of the physical
RHS is always newly deposited. For the directional probe alone, differentiate
a cubic through four accepted covariant stresses on the same mesh. No state
or interpolated midpoint in the outer chart is fed back into this derivative.
"""
import math
import numpy as np
if __package__:
    from . import constraint_force as cf, tangent
    from .solver import cp
else:
    import constraint_force as cf, tangent
    from solver import cp


def settings():
    return dict(onset=.010, full=.035, rate=.5, reg=.75, damp=.5, eps=1.e-4)


def activation(ratio, cfg):
    if ratio is None:return 0.
    if not 0.<=ratio<math.inf:raise FloatingPointError('invalid normal constraint ratio')
    if ratio<=cfg['onset']:return 0.
    if ratio>=cfg['full']:return 1.
    x=(ratio-cfg['onset'])/(cfg['full']-cfg['onset'])
    return x*x*x*(10.+x*(-15.+6.*x))


def weights(knots,h,offset):
    """Three Lagrange derivative weights times h, relative to the newest value."""
    x=(np.asarray(knots)-knots[-1])/h
    t=offset/h
    w=[]
    for i in range(3):
        a,b,c=[x[j] for j in range(4) if j!=i]
        w.append(((t-b)*(t-c)+(t-a)*(t-c)+(t-a)*(t-b))/
                 ((x[i]-a)*(x[i]-b)*(x[i]-c)))
    return w


def layout(q):
    (a,b,_),(c,d,_)=cf._bounds(q)
    return a,b,c,d,(b-a)*(d-c)*q.c.nz,(b-a+2)*(d-c+2)*q.c.nz


def device_bytes(q):
    *_,n,p=layout(q)
    return (40*n+20*p)*8


_PACK=r"""
__device__ __forceinline__ int site(int n){
    return ((n/(FY*Z)+FI0)*NY+n/Z%FY+FJ0)*Z+n%Z;
}
extern "C" __global__ void sample_T(const double *T,double *out){
    int j=blockIdx.x*blockDim.x+threadIdx.x;
    if(j<10*FN)out[j]=T[(j/FN)*GN+site(j%FN)];
}
extern "C" __global__ void predict_T(const double *T,double *out,const double *a,
        const double *b,const double *c,const double *last,double x,double y,double z){
    int j=blockIdx.x*blockDim.x+threadIdx.x;
    if(j>=10*FN)return;
    double u=last[j];
    out[j]=T[(j/FN)*GN+site(j%FN)]+
          (x*(a[j]-u)+y*(b[j]-u)+z*(c[j]-u));
}
extern "C" __global__ void probe_U(const double *U,const double *acc,double *out,
                                   double eps,double a){
    int j=blockIdx.x*blockDim.x+threadIdx.x;
    if(j>=20*PAD_N)return;
    int n=j%PAD_N;
    int p=(j/PAD_N)*GN+((n/((FY+2)*Z)+FI0-1)*NY+n/Z%(FY+2)+FJ0-1)*Z+n%Z;
    if(eps==0.)out[j]=acc[p];
    else out[j]=U[p]+eps*(a==0.?acc[p]:acc[p]-a*out[j]);
}
"""


class Adaptive(tangent.Tangent):
    """One preconditioned CG iteration of the validated split operator."""
    def __init__(self,s,cfg):
        if not (s.adm and s.feedback and not s.adm_filter and
                s.mesh.info['continuous'].get('shear')):
            raise ValueError('adaptive v10 needs unfiltered shear ADM control')
        if not (0.<=cfg['onset']<cfg['full'] and cfg['reg']>0. and
                cfg['eps']>0. and cfg['rate']>=0. and cfg['damp']>=0.):
            raise ValueError('invalid v10 coefficients')
        self.s=s
        self.cfg=dict(cfg)
        self.rate,self.reg,self.damp,self.eps=(cfg[k] for k in ('rate','reg','damp','eps'))
        q=s.mesh
        a,b,c,d,n,p=layout(q)
        if min(a,c,q.nx-b,q.ny-d)<1:
            raise ValueError('insufficient probe halo')
        if 'atlas' in q.info and min(a,c,q.nx-b,q.ny-d)<2:
            raise ValueError('probe reaches the Cartesian boundary')
        self.n=n
        self.knots=[]
        self.strength=0.
        self.samples=[cp.empty(10*n,dtype=cp.float64) for _ in range(4)]
        self.probe=cp.empty(20*p,dtype=cp.float64)
        header=self._operators(s)+f'#define PAD_N ({p})\n'
        self._probe=cp.RawKernel(header+'#define PACKED_PROBE\n'+cf._CUDA,
                                'force_residual',options=('--std=c++17',))
        self._probe.compile()
        self.hgrad.compile()
        mod=cp.RawModule(code=header+_PACK)
        self.sample,self.predict_T,self.pack=[mod.get_function(k) for k in
                                            ('sample_T','predict_T','probe_U')]
        # These views become available after the probe residual has been read.
        self.r=self.probe[:4*n].reshape(4,n)
        self.hess=self.probe[4*n:8*n].reshape(4,n)
        self.rest=self.probe[8*n:14*n].reshape(6,n)
        self.ap=self.f.res
        self.w=self.f.force

    def prepare(self,pending):
        s=self.s
        tau=s.mesh.info['times'][-1]
        if self.knots and tau<=self.knots[-1]:raise ValueError('unordered v10 stress history')
        self.knots=self.knots[-3:]+[tau]
        self.samples.append(self.samples.pop(0))
        s.launch(self.sample,10*self.n,(s.T,self.samples[-1]),256)
        # Keep the original pair intact, including a previously committed
        # second half. Use synchronous RK throughout each active interval.
        ratio=s.force_stats['force_ratio']
        self.strength=activation(ratio,self.cfg) if len(self.knots)==4 and not pending else 0.
        s.force_stats.update(v10_weight=self.strength,v10_knots=len(self.knots))
        if self.strength:
            self.correct()
            f=s.feedback
            s.launch(f.accel,s.mesh.gn,(s.bg,s.U,s.Gacc,f.peak))
            s.force_stats['frame_accel']=float(f.peak.max().get())/s.dt

    def _pack(self,eps,a):
        s=self.s
        s.launch(self.pack,self.probe.size,
                 (s.U,s.Gacc,self.probe,np.float64(eps),np.float64(a)),256)

    def remember(self):
        # Before the next nonzero Williamson stage, retain only the old
        # residual on the support of the directional metric probe.
        self._pack(0.,0.)

    def correct(self,a=0.,offset=0.):
        s,f=self.s,self.f
        f.prepared=False  # The v9 stage consumed this workspace and its force.
        self._pack(self.eps,a)
        coefs=weights(self.knots,s.dt,offset)
        s.launch(self.predict_T,10*self.n,(s.T,f.workspace,*self.samples,
                 *(np.float64(self.eps*w) for w in coefs)),256)
        # Stress enters pointwise, so each thread reads its own ten values
        # before replacing four of them with the perturbed residual.
        c1,c0=f.res,f.force[:4]
        self._probe(self.grid,self.block,(self.probe,self.table,f.workspace,c1,
                    self.shared,s.fail,np.int32(0)))
        self.residual(s,c0)
        self.hess[1:].fill(0.)
        self.target(self.grid,self.block,(s.U,self.table,c0,c1,self.r,np.float64(self.eps),
                     np.float64(self.rate*s.dt),np.float64(self.damp),self.hess,np.float64(0.)))
        # Both gradients leave the boundary ring untouched. Clear it even
        # when reusing memory previously occupied by KO or probe data.
        self.rest.fill(0.)
        self.hgrad(self.grid,self.block,(s.U,self.table,self.hess,self.rest,self.shared,
                   s.fail,np.int32(0),np.float64(0.)))
        self.action(self.grid,self.block,(s.U,self.table,self.rest,self.r,self.ap,np.float64(0.)))
        self.ap[0].fill(0.)
        tangent.axpy(self.r,self.ap,self.r,1.,-1.)
        rho=self.inner(self.r,self.r)
        if not 0.<=rho<math.inf:raise FloatingPointError('invalid v10 momentum target')
        if rho:
            self.w.fill(0.)
            self.matvec(self.r,self.reg)
            pap=self.inner(self.r,self.ap)
            if not 0.<pap<math.inf:raise FloatingPointError('nonpositive v10 Schur form')
            tangent.axpy(self.rest,self.w,self.rest,1.,rho/pap)
        self.lift(self.grid,self.block,(s.U,self.table,self.rest,s.Gacc,np.float64(self.strength)))
        s._check('adaptive v10 acceleration')

