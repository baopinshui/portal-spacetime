"""Experimental Schur solve on a synchronous collar. Only the acceleration changes.

In encoded normal components c=(H,-V G S/(2 alpha)), prescribe
    J delta = -(dt * Dc[F] + dt * kappa c),
J = dc/d(gamma_dot), delta = dt * delta(gamma_ddot).
Use the same velocity adjoint and trace-free, gauge-completed lift as v9.
A regularized, finite CG solve estimates the attainable part. A directional
probe deposits stress from perturbed positions, velocities AND metric.
The saved RK states are never replaced by the probe. This is a research
operator, not a production integrator. The unsplit version is unstable
on the late v8 data. The measured split candidate uses Tangent.split(s).

For damp >= 0, solve only the three momentum rows, and add a trace-free
Hessian of dH/dtau to damp the second-order Hamiltonian response. With
stress_order=3, the derivative of T after startup comes from four accepted
knots. Every stage still uses freshly deposited stress in the physical RHS.
"""
from copy import copy
import numpy as np
if __package__:
    from . import constraint_force as cf
    from .solver import cp
else:
    import constraint_force as cf
    from solver import cp

# Generate both actions from the same local jet/triad expressions. No
# differencing of the projected velocity or boundary resets.
def source():
    c=cf._CUDA
    grad=c.index('void force_gradient')
    setup=c[c.index('   const int r=n/Z,p=full(n);',grad):c.index('   double J[6]',grad)]
    s='const double scale=gain*TAB(71,r)*g.a*sqrt(d)/fmax(d,trace);'
    if c.count(s)!=1:raise RuntimeError('unexpected velocity preconditioner')
    c=c.replace(s,'const double scale=gain*TAB(71,r)/fmax(d,trace);')
    return c+_OPS.replace('/*JET*/',setup)

_OPS=r"""
extern "C" __global__ void tangent_action(const double* field,const double* table,
                           const double* w,const double* dir,double* Ap,double reg){
 int n=blockIdx.x*blockDim.x+threadIdx.x;
 if(n>=FN)return;
 /*JET*/
 double h=0.,v[3]={},win[6],t[6];
 UNR for(int s=0;s<6;s++)win[s]=w[s*FN+n];
 lower(E,win,t);
 UNR for(int l=0;l<3;l++)UNR for(int m=l;m<3;m++){
    int s=SP(l,m);
    double mul=(l==m?1.:2.);
    h+=t[s]*((l==m?tr:0.)-kw[s])*mul/(2.*g.a);
    UNR for(int i=0;i<3;i++){
        v[i]+=t[s]*(.5*mul*C[i][s]+(l==m?A[i]:0.)-P[i][m]*B[l]-(l==m?0.:P[i][l]*B[m]));
    }
 }
 UNR for(int a=0;a<3;a++){
    for(int side=-1;side<=1;side+=2){
        if(a==0 && (n/(FY*Z)+side<0||n/(FY*Z)+side>=FX))continue;
        if(a==1 && ((n/Z)%FY+side<0||(n/Z)%FY+side>=FY))continue;
        int q=n+offset(n,a,side,FY);
        double f=dweight(table,r,a,side);
        UNR for(int i=0;i<3;i++)UNR for(int k=0;k<3;k++){
            double w0=f*w[SP(i,k)*FN+q];
            v[i]+=g.I[k][a]*w0;
            v[a]-=g.I[k][i]*w0;
        }
    }
 }
 Ap[n]=reg*dir[n]-h;
 UNR for(int i=0;i<3;i++)Ap[(i+1)*FN+n]=reg*dir[(i+1)*FN+n]-g.vol/(4.*g.a*g.a)*DOT(g.I[i],v);
}
extern "C" __global__ void inner(const double* field,const double* table,
                          const double* a,const double* b,double* out){
 int n=blockIdx.x*blockDim.x+threadIdx.x;
 double v=0.;
 if(n<FN){
    int r=n/Z,p=full(n);
    ADM g;g.load(field,table,p,r);
    double s=0.;
    UNR for(int i=0;i<3;i++)UNR for(int j=0;j<3;j++)
       s+=(U(4+SP(i,j),p)+TAB(4+SP(i,j),r))*a[(i+1)*FN+n]*b[(j+1)*FN+n];
    v=g.vol*a[n]*b[n]+4.*g.a*g.a*s/g.vol;
 }
 reduce(out,v,0.,0.);
}
extern "C" __global__ void target(const double* field,const double* table,
                     const double* base,const double* probe,double* out,double eps,double rate,
                     double damp,double *hess,double shift_dt){
 int n=blockIdx.x*blockDim.x+threadIdx.x;
 if(n>=FN)return;
 int r=n/Z,p=full(n);
 ADM g;g.load(field,table,p,r);
 double d=g.I[0][0]*TAB(72,r)+g.I[1][1]*TAB(73,r)+g.I[2][2]/(DZ*DZ);
 double k=rate*g.a*sqrt(d);
 UNR for(int i=0;i<4;i++){
    int j=i*FN+n;
    out[j]=(probe[j]-base[j])/eps+k*base[j];
    if(damp>=0. && i==0){
       double dh=(probe[j]-base[j])/eps;
       if(shift_dt!=0. && interior(n)){
           UNR for(int a=0;a<3;a++)UNR for(int side=-1;side<=1;side+=2){
              dh-=shift_dt*g.b[a]*dweight(table,r,a,side)*(base[n+offset(n,a,side,FY)]-base[n]);
           }
       }
       hess[j]=damp*dh/(g.a*sqrt(d));
       out[j]=0.;
    }
 }
}
extern "C" __global__ void combine(const double* a,const double* b,const double* c,
                                   double* out,int len,double x,double y,double z){
 int i=blockIdx.x*blockDim.x+threadIdx.x;
 if(i<len)out[i]=x*a[i]+y*b[i]+z*c[i];
}
"""
_mix=cp.RawKernel(_OPS[_OPS.index('extern "C" __global__ void combine'):],'combine')

def mix(a,b,c,out,x,y,z):
    if any(u.size!=out.size or u.dtype!=np.float64 or not u.flags.c_contiguous for u in (a,b,c,out)):
        raise ValueError('invalid stage array')
    _mix(((out.size+255)//256,),(256,),(a,b,c,out,np.int32(out.size),*map(np.float64,(x,y,z))))

def axpy(a,b,c,x,y):mix(a,b,a,c,x,y,0.)

class Tangent:
    @classmethod
    def split(cls,s,*,local=False,conserved=None,startup_only=False):
        """Late-time trial parameters. A fresh instance is needed on a new mesh."""
        history=conserved is None or not conserved.direction_only or startup_only
        return cls(s,iters=1,rate=.5,reg=1. if local else .75,damp=.5,stress_order=3 if history else 0,
                   local=local,conserved=conserved)

    def __init__(self,s,*,iters=4,reg=.025,rate=.12,eps=.0001,strength=1.,damp=-1.,
                 history=False,stress_order=0,normal=False,local=False,conserved=None):
        if not (s.adm and s.feedback and not s.adm_filter and 'atlas' not in s.mesh.info):
            raise ValueError('only isolated ADM collar')
        if not (0<=rate and 0<reg and 0<eps and 1<=iters<=24 and 0<=strength<=1):raise ValueError()
        self.s=s
        self.conserved=conserved
        self.damp=damp
        self.history=history
        self.normal=normal
        self.local=local
        if stress_order not in (0,1,3) or history and stress_order:raise ValueError()
        self.order=stress_order
        self.knots=[]
        self.samples=[]
        self.last_tau=None
        self.iters,self.reg,self.rate,self.eps,self.strength=iters,reg,rate,eps,strength
        self._operators(s)
        f=self.f
        if damp>=0.:
            self.hess=cp.zeros_like(f.res)
            self.rest=cp.zeros_like(f.force)
        else:self.hess=f.res
        self.r,self.dir,self.ap,self.c0,self.c1=[cp.empty_like(f.res) for _ in range(5)]
        self.w,self.total=[cp.zeros_like(f.force) for _ in range(2)]
        z=self.z=copy(s)
        probes=('U','T','fail')
        if conserved is None or not conserved.direction_only:
            probes+=('M','buf','faces','heads','next','monitor')
        for k in probes:
            setattr(z,k,cp.empty_like(getattr(s,k)))
        self.last={}

    def _operators(self,s):
        f=s.feedback.force
        q=s.mesh
        (a,b,_),(c,d,_)=cf._bounds(q)
        n=(b-a)*(d-c)*q.c.nz
        header=q.header+''.join(f'#define {k} ({v})\n' for k,v in
            dict(FI0=a,FJ0=c,FX=b-a,FY=d-c,FROWS=(b-a)*(d-c),FN=n).items())
        module=cp.RawModule(code=header+'#define SHEAR_CONTROL\n'+source(),options=('--std=c++17',))
        self.action,self.dot,self.target,self.grad,self.lift=[module.get_function(k) for k in
            ('tangent_action','inner','target','force_gradient','force_apply')]
        if self.damp>=0.:
            self.hgrad=cp.RawKernel(header+'#define SHEAR_CONTROL\n#define H_RESTORE 1.0\n'+cf._CUDA,
                    'force_gradient',options=('--std=c++17',))
        self.grid,self.block=f.grid,(128,)
        self.table=f.table
        self.f=f
        self.shared=f.stats
        return header

    def residual(self,s,out):
        self.f._residual(self.grid,self.block,(s.U,self.table,s.T,out,self.shared,s.fail,np.int32(0)))

    def predict(self,offset=0.):
        z,s=self.z,self.s
        z.dt=s.dt
        axpy(s.U,s.Gacc,z.U,1.,self.eps)
        z.fail.fill(0)
        if self.order:
            now=s.mesh.info['times'][-1]
            if offset==0.:
                if self.knots and self.knots[-1]>=now:raise ValueError('repeated stress knot')
                a=self.samples.pop(0) if len(self.samples)>self.order else cp.empty_like(s.T)
                self.knots=self.knots[-self.order:]+[now]
                self.samples.append(a)
                a[:]=s.T
            if len(self.knots)==self.order+1:
                # Differentiate an interpolant through *completed* stress
                # values. RK intermediate stresses are not endpoint data.
                x=(np.asarray(self.knots)-now-offset)/s.dt
                d=np.zeros(len(x))
                d[1]=1.
                w=np.linalg.solve(np.vander(x,increasing=True).T,d)
                axpy(s.T,self.samples[0],z.T,1.,self.eps*w[0])
                for j in range(1,len(w)):axpy(z.T,self.samples[j],z.T,1.,self.eps*w[j])
                self.residual(z,self.c1)
                z._check('constraint derivative with time-interpolated stress')
                return
        if self.conserved is not None and self.conserved.direction_only:
            self.conserved.project(z,self.eps*s.dt)
            self.residual(z,self.c1)
            z._check('constraint derivative by covariant conservation')
            return
        axpy(s.M,s.Macc,z.M,1.,self.eps)
        q=z.mesh
        cp.cuda.runtime.memsetAsync(z.heads.data.ptr,255,z.heads.nbytes,cp.cuda.get_current_stream().ptr)
        z.launch(z.solid,2*q.mn,(z._gather_input(),z.M,z.buf,z.heads,z.next,z.coef,z.fail,
            np.float64(q.D),z.faces,np.float64(q.dt),np.int32(2),z.adm_ref))
        if z.radius_kernel:z.launch(z.radius_kernel,2*q.mn,(z.buf,z.next,z.heads,z.fail),256)
        z.launch(z.deposit,q.gn,(z.buf,z.heads,z.next,z.T,z.restT,np.int32(0),z.U,z.adm_ref))
        if self.conserved is not None:
            self.conserved.predict(z,self.eps*s.dt)
        # Deposit produces a tensor density. Convert it to covariant T using
        # the very same background subtraction and metric as the live RHS.
        z.launch(z.grav,q.gn,(z.bg,z.U,z.Gacc,z.T,z.restT,np.float64(z.dt),
            np.float64(0.),np.float64(z.gh_rate()),z.monitor,z.fail,
            *z.gravity_args(5,0.,sample_normal=False)))
        self.residual(z,self.c1)
        z._check('tangent derivative probe')

    def inner(self,x,y):
        self.dot(self.grid,self.block,(self.s.U,self.table,x,y,self.shared))
        return float(self.shared[0].get()[:,0].sum())

    def matvec(self,x,reg):
        s=self.s
        self.grad(self.grid,self.block,(s.U,self.table,x,self.w,self.shared,s.fail,np.int32(0),np.float64(1.)))
        self.action(self.grid,self.block,(s.U,self.table,self.w,x,self.ap,np.float64(reg)))
        if self.damp>=0.:self.ap[0].fill(0.)

    def correct(self,report=False,offset=0.):
        """Apply once, in chronological stage order, to a pure h*F with covariant T.

        offset is measured in tau since the last accepted knot. The caller
        must recompute the frame acceleration budget before choosing h.
        """
        # The input is a pure h*F at this stage, never an accumulated RK vector.
        s=self.s
        self.residual(s,self.c0)
        tau=s.mesh.info['times'][-1]+offset
        if self.history and self.last_tau is not None:
            eps=(self.last_tau-tau)/s.dt
            if eps>=0.:raise ValueError('stage time order')
        else:
            self.predict(offset)
            eps=self.eps
        args=(s.U,self.table,self.c0,self.c1,self.r,np.float64(eps),np.float64(self.rate*s.dt),
              np.float64(self.damp),self.hess,np.float64(s.dt if self.normal else 0.))
        self.target(self.grid,self.block,args)
        if self.damp>0.:
            self.hgrad(self.grid,self.block,(s.U,self.table,self.hess,self.rest,self.shared,s.fail,
                    np.int32(0),np.float64(0.)))
            self.action(self.grid,self.block,(s.U,self.table,self.rest,self.r,self.ap,np.float64(0.)))
            self.ap[0].fill(0.)
            axpy(self.r,self.ap,self.r,1.,-1.)
        if self.history:
            self.last_tau=tau
            self.c1[:]=self.c0
        if report:
            if not hasattr(self,'saved'):self.saved=cp.empty_like(self.r)
            self.saved[:]=self.r
        self.dir[:]=self.r
        self.total.fill(0.)
        rho=start=self.inner(self.r,self.r) if report or not self.local else 0.
        if self.local:
            # Diagonal inverse of the regularizer as a local first iterate.
            self.grad(self.grid,self.block,(s.U,self.table,self.r,self.total,self.shared,s.fail,
                    np.int32(0),np.float64(1./self.reg)))
        for _ in range(0 if self.local else self.iters):
            if rho==0.:break
            self.matvec(self.dir,self.reg)
            pAp=self.inner(self.dir,self.ap)
            if not 0.<pAp<np.inf:raise FloatingPointError('nonpositive tangent Schur form')
            alpha=rho/pAp
            axpy(self.total,self.w,self.total,1.,alpha)
            axpy(self.r,self.ap,self.r,1.,-alpha)
            new=self.inner(self.r,self.r)
            axpy(self.r,self.dir,self.dir,1.,new/rho)
            rho=new
        if report:
            self.action(self.grid,self.block,(s.U,self.table,self.total,self.dir,self.ap,np.float64(0.)))
            if self.damp>=0.:self.ap[0].fill(0.)
            self.r[:]=self.saved
            axpy(self.r,self.ap,self.r,1.,-self.strength)
            self.last=dict(relative=np.sqrt(self.inner(self.r,self.r)/start) if start else 0.,
                           initial=np.sqrt(start),regularized=None if self.local else (np.sqrt(rho/start) if start else 0.))
        if self.damp>0.:axpy(self.total,self.rest,self.total,1.,1.)
        self.lift(self.grid,self.block,(s.U,self.table,self.total,s.Gacc,np.float64(self.strength)))
        s._check('tangent action')
