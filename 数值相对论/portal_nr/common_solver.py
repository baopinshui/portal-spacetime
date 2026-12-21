"""Experimental moving pair. One shared exterior vacuum field on a cut grid.

The vacuum background is Minkowski in inertial components. The
evolved unknowns are its departures and their *grid* time derivatives. No
boundary values are specified at either mouth. Only the far guard remains
at its reference data, so nonzero solutions need a causal coverage check.
"""
import numpy as np
if __package__:
    from . import (common_space as space,common_map,gravity,solver,exterior,blocks,cartesian,
        adaptive,slicing,continuum,static_balance,subcycle,tangent)
else:
    import common_space as space,common_map,gravity,solver,exterior,blocks,cartesian
    import adaptive,slicing,continuum,static_balance,subcycle,tangent
cp=solver.cp
I,F=np.int32,np.float64

_nonzero=cp.RawKernel(r"""
extern "C" __global__ void nonzero(const double *a,int n,int *out){
 int i=blockIdx.x*blockDim.x+threadIdx.x;
 if(i<n && a[i]!=0.)atomicExch(out,1);
}
""",'nonzero')
def require_zero(*arrays):
    flag=cp.zeros(1,dtype=cp.int32)
    for u in arrays:
        _nonzero(((u.size+255)//256,),(256,),(u,I(u.size),flag))
    if flag.get()[0]:raise ArithmeticError('nonzero state needs resolved geometry; exact vacuum shortcut unavailable')

_convert=cp.RawKernel(r"""
extern "C" __global__ void pull(double *u,int N,const int *to,const int *from,const double *J,int count){
 int p=blockIdx.x*blockDim.x+threadIdx.x;
 if(p>=count)return;
 const double *A=J+16*p;
 for(int a=0;a<20;a+=10){
   int l=a;
   double f[4][4],b[4][4];
   #pragma unroll
   for(int i=0;i<4;i++)for(int j=i;j<4;j++)f[i][j]=f[j][i]=u[l++*N+from[p]];
   #pragma unroll
   for(int i=0;i<4;i++)for(int j=0;j<4;j++){
     double d=0.;
     #pragma unroll
     for(int k=0;k<4;k++)d+=f[i][k]*A[4*k+j];
     b[i][j]=d;
   }
   l=a;
   #pragma unroll
   for(int i=0;i<4;i++)for(int j=i;j<4;j++){
     double d=0.;
     #pragma unroll
     for(int k=0;k<4;k++)d+=A[4*k+i]*b[k][j];
     u[l++*N+to[p]]=d;
   }
 }
}
""",'pull')
def tensor(u,to,J,source=None):
    where=exterior.indices(to)
    args=u,I(u[0].size),where,where if source is None else exterior.indices(source),cp.asarray(J,order='C'),I(len(to))
    return lambda:exterior.launch(_convert,len(to),*args)

def spatial(J):
    out=np.zeros((len(J),4,4))
    out[:,0,0]=1.
    out[:,1:,1:]=J
    return out

class Vacuum:
    def __init__(self,pair,q,pitch=.50,pad=8.):
        L=self.layout=space.Layout(pair,pitch,pad)
        self.pair=pair
        self.u=cp.zeros((20,L.N))
        self.site=exterior.indices(L.active)
        self.count=len(L.active)
        self.acc=cp.zeros((20,self.count))
        self.monitor=cp.zeros(self.count)
        self.map=cp.empty((len(L.w),10))
        self.gravity=cp.RawKernel(gravity.source((),cartesian=True,moving=True),'gravity')
        self.cone=cp.RawKernel(gravity.source((),cartesian=True,moving=True,cone_only=True),'gravity')
        to,src,J,through=L.halo
        if not np.all(L.physical[src%len(L.w)]):raise ValueError('halo reads ghost')
        self.halos=tensor(self.u,to,J,src)
        self.boundary=None
        self.width=pair.W-4.
        if q is not None:self.join(q)

    def join(self,s):
        q=s.mesh
        L=self.layout
        pair=self.pair
        sh,xyz=L.anchor()
        keep,start,w,J=blocks.from_collar(q,sh,xyz)
        if not keep.all():raise ValueError('missing donor on the rim')
        take=exterior.Transfer(self.u,L.donors,s.U,(start,w),(q.ny*q.c.nz,q.c.nz,q.c.nz))
        # inertial -> rest -> collar. The affine rest boosts are constant
        # in tau, hence the same transform applies to the velocity channels.
        A=spatial(J)@pair.boost(2*sh-1)
        pull=tensor(self.u,L.donors,A)
        i,j=blocks.edge(q)
        ii,jj,kk=[a.ravel() for a in np.broadcast_arrays(i[:,None],j[:,None],np.arange(q.c.nz))]
        sheet,X,Y,Z,J=cartesian.forward(q.x[ii],q.y[jj],q.z[kk],q.D)
        if np.min(np.hypot(np.hypot(X,Y)-q.D,Z))<L.cut+2*max(L.hx,L.hw):
            raise ValueError('insufficient overlap for exterior interpolation')
        self.width=pair.W-max(abs(Z))-2*L.hw
        if self.width<=0:raise ValueError('initial interval requires the contact chart')
        to=(ii*q.ny+jj)*q.c.nz+kk
        start,w=L.stencil(sheet,np.column_stack((X,Y,Z)))
        strides=(L.shape[1]*L.shape[2],L.shape[2],0)
        # Every donor is active or a synchronized halo. Reject missing stencils.
        valid=np.zeros(L.N,bool)
        valid[L.active]=valid[L.donors]=True
        dest,src,_,_=L.halo
        valid[dest]=valid[src]
        for i,j,k in np.ndindex(4,4,4):
            if not valid[start+i*strides[0]+j*strides[1]+k].all():raise ValueError('stencil crosses uncovered point')
        give=exterior.Transfer(s.U,to,self.u,(start,w),strides)
        lift=tensor(s.U,to,pair.boost(1-2*sheet)@spatial(J))
        self.boundary=(take,pull,give,lift)
        self.edge=to
    def sync(self):
        if self.boundary:
            take,pull,give,lift=self.boundary
            take()
            pull()
        self.halos()
        if self.boundary:
            give()
            lift()
    def coords(self,tau):
        return common_map.jets(self.layout.w,tau,self.pair.W,self.width,self.pair.v)
    def background_courant(self,tau,dt):
        """Inertial null cone on the reference grid. Preflight only."""
        L=self.layout
        if tau*self.pair.v>=self.width:return float('inf')
        _,J,_=self.coords(tau)
        # Induced spatial metric diag(1,1,s), lapse=det(J)/sqrt(s).
        s=J[:,1,1]**2-J[:,0,1]**2
        cross=J[:,1,0]*J[:,1,1]-J[:,0,0]*J[:,0,1]
        if not (s>0.).all():raise ValueError('non-spacelike slice')
        speed=abs(cross)/(s*L.hw)+np.linalg.det(J)*np.sqrt((2./L.hx**2+1./(s*L.hw**2))/s)
        return float(dt*speed.max())
    def evaluate(self,tau,dt,a,fail,damping=.5,measure=False):
        L=self.layout
        _,J,H=self.coords(tau)
        self.map.set(space.transform_table(J,H))
        exterior.launch(self.cone if measure else self.gravity,self.count,self.site,self.u,self.acc,
          F(dt),F(a),F(damping),self.monitor,fail,I(L.N),I(self.count),
          I(L.shape[1]),F(1/L.hx),I(L.shape[2]),F(1/L.hw),self.map)
    def advance(self,b,fail):
        exterior.launch(exterior.kernels.get_function('update'),20*self.count,self.u,
            I(self.layout.N),self.site,I(self.count),self.acc,self.acc,F(0),F(b),I(1),fail)

class Common:
    def __init__(self,pair=space.Pair(),*,sx=16,nz=24,pitch=.5,pad=8.,dt=.024):
        self.pair=pair
        c=solver.Config(sx=sx,sy=sx,nz=nz,cfl=.4,amp=0.,radius_m=pair.R,a_m=pair.a,dt=dt)
        q=adaptive.build(c,adaptive.Policy(epoch=8),smart=True,rim_planes=6,face_batch=4)
        def axis(limit):
            n=round(limit/q.dx)
            return np.arange(-n,n+1)*q.dx
        q.adapt(axis(4.35),axis(6.10))
        slicing.configure(q,None,(2.,1.6))
        q.info['slicing']['start']=-2.
        q.info['continuous']=continuum.settings(v9=True)
        self.s=s=solver.Solver(c,mesh=q,causal=True,cut=True,warn_surface=True)
        self.balance=static_balance.Balance(s)
        self.history=[cp.zeros_like(u) for u in (s.Gacc,s.Macc)]
        self.ext=Vacuum(pair,s,pitch,pad)
        self.tau=0.
        self.max_courant=0.
        self.max_gauge=0.
        self.zero_stages=0
    def step(self,*,exact_vacuum=False):
        s=self.s
        e=self.ext
        h=s.dt
        if self.tau+h>self.pair.contact_tau+1.e-12:
            raise ValueError('postcontact needs a separate material contact domain')
        if not exact_vacuum and self.pair.v*(self.tau+h)>=e.width:
            raise ValueError('end of resolved bridge chart, use analytic continuation only for the exact equilibrium')
        if exact_vacuum:
            # A zero field and zero derivative satisfy the homogeneous vacuum
            # equations on any regular chart. The exterior can be represented
            # by this exact element right up to the contact limit. Never erase
            # a small signal or extrapolate nonzero data onto a collapsed grid.
            require_zero(e.u,e.acc,s.U,s.M,*self.history)
        for a,b,c in subcycle.RK:
            tau=self.tau+c*h
            if not exact_vacuum:e.sync()
            s.stage(check=True,offset=c*h,measure_cfl=c==0.)
            self.balance.apply(s)
            s._check('coupled matter and collar')
            if exact_vacuum:
                require_zero(s.Gacc,s.Macc)
                self.zero_stages+=1
            elif not c:
                e.evaluate(tau,h,a,s.fail,measure=True)
                s._check('vacuum cone')
                courant=max(float(field.max().get()) for field in (s.buf[48],s.buf[49],s.monitor[1],e.monitor))
                if not 0<courant<.44:raise FloatingPointError(f'common CFL {courant}')
                self.max_courant=max(courant,self.max_courant)
            if not exact_vacuum:
                e.evaluate(tau,h,a,s.fail,s.c.damping)
                s._check('shared vacuum')
                self.max_gauge=max(self.max_gauge,float(e.monitor.max().get()))
            for state,rhs,r in zip((s.U,s.M),(s.Gacc,s.Macc),self.history):
                tangent.axpy(rhs,r,r,1.,a)
                tangent.axpy(state,r,state,1.,b)
            if not exact_vacuum:e.advance(b,s.fail)
            s._check('coupled RK')
        s.step+=1
        self.tau=s.step*h
        s.mesh.info['times'].append(self.tau)
        if not exact_vacuum:e.sync()
        else:require_zero(s.U,s.M,*self.history)
    def report(self):
        s,e=self.s,self.ext
        u=e.u.get()
        s.stage(check=True,measure_cfl=True)
        s._check('coupled report')
        p=self.pair
        T=p.gamma*(self.tau*p.h+p.v*p.a)
        return dict(tau=self.tau,t_center=self.tau*p.h*p.gamma,step=s.step,T_face=T,
            gap_m=p.gap(T),zero_vacuum_stages=self.zero_stages,
            dt=s.dt,gravity=list(s.mesh.shape),outer=list(e.layout.shape),active=e.count,
            bridge=e.width,seed=self.balance.seed,courant=self.max_courant,
            Qn=s.force_stats['force_ratio'],gauge_outer=self.max_gauge,
            interior_peak=float(abs(s.U.get()).max()),matter_peak=float(abs(s.M.get()).max()),
            exterior_peak=float(abs(u).max()),guard_peak=float(abs(u[:,e.layout.guard]).max()))
