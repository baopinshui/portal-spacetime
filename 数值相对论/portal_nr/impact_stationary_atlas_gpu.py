"""Device-resident fixed atlas for the whole-rim generalized harmonic stages.

Only the live increments and nonzero source rows cross into the device.
The caller still owns the synchronized CPU states, including restart data.
The first dissipation pass crosses the SAME graph as the live perturbation.
"""
import numpy as np
from numba import njit
if __package__:
    from . import impact_stationary_grid as sg
else:
    import impact_stationary_grid as sg

gh=sg.bg.gh
cp=gh.cp

# Preserve the ordering of the CPU stencil (no implicit contraction).
# Only BLAS-style matrix products use explicit FMA accumulation.
_CODE=r"""
// Periodic charts use an extra layer on each side only during GH.
// Read/write contiguous rows without a second padded reference.
extern "C" __global__ void pack(const double *x,const double *ref,double *y,
                                int count,int nz,int pad){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=count)return;
    int row=i/16, k=row/nz,z=row%nz;
    int j=pad==1?k*(nz-2)+(z+nz-3)%(nz-2):(pad==-1?k*(nz+2)+z+1:row);
    double v=x[16*j+i%16];
    y[i]=ref?ref[i]+v:v;
}
extern "C" __global__ void scatter(const double *x,const int *idx,double *y,int count){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<count)y[16*idx[i/16]+i%16]=x[i];
}
extern "C" __global__ void strain(const double *x, const double *basis,
                                  double *y, int count, int add) {
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=count)return;
    const double *a=x+16*i, *b=basis+9*i;
    double *c=y+16*i;
    double t[16];
    #pragma unroll
    for(int m=0;m<4;m++)for(int n=0;n<4;n++){
        double u=0.;
        if(m) {
            #pragma unroll
            for(int k=0;k<3;k++)u=fma(b[3*(m-1)+k],a[4*(k+1)+n],u);
        }else u=a[n];
        t[4*m+n]=u;
    }
    #pragma unroll
    for(int m=0;m<4;m++)for(int n=0;n<4;n++){
        double u=0.;
        if(n){
            #pragma unroll
            for(int k=0;k<3;k++)u=fma(t[4*m+k+1],b[3*(n-1)+k],u);
        }else u=t[4*m];
        if(add)c[4*m+n]+=u;else c[4*m+n]=u;
    }
}
__device__ double face(double a,double b,int fastest){
    return fastest?fmax(a,b):(b?.5*(a+b):a);
}
extern "C" __global__ void lap(const double *v,double *a,const int *active,
    int count,int ny,int nz,double scale,const double *nu,int fastest){
    int j=blockIdx.x*blockDim.x+threadIdx.x;
    if(j>=16*count)return;
    int i=active[j/16],z=i%nz, m=j%16/4,n=j%4;
    int f=z?i-1:i+nz-1,g=z==nz-1?i-nz+1:i+1;
    int l=i-ny*nz,r=i+ny*nz,b=i-nz,t=i+nz;
    int k=m<=n?4*m+n:4*n+m;
    const double *p=v+k;
    double u=p[16*i],w;
    if(nu){
        double c=nu[i];
        w=face(c,nu[l],fastest)*(p[16*l]-u)+face(c,nu[r],fastest)*(p[16*r]-u)
         +face(c,nu[b],fastest)*(p[16*b]-u)+face(c,nu[t],fastest)*(p[16*t]-u)
         +face(c,nu[f],fastest)*(p[16*f]-u)+face(c,nu[g],fastest)*(p[16*g]-u);
    }else{
        double d=2.*u;
        w=(p[16*l]+p[16*r]-d)+(p[16*b]+p[16*t]-d)+(p[16*f]+p[16*g]-d);
    }
    // The Cartesian stencil mirrors the updated upper triangle. GH
    // acceleration is symmetric on entry, as is a zero first-pass buffer.
    a[16*i+4*m+n]+=scale*w;
}
extern "C" __global__ void transfer(const double *x, double *y,
    const int *dst, const int *src, const double *weights, const double *basis,
    int width,int count){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=count)return;
    double u[16]={},t[16]={};
    const double *b=basis+16*i;
    if(weights){
        for(int j=0;j<width;j++){
            double w=weights[width*i+j];
            if(w==0.)continue;
            const double *p=x+16*src[width*i+j];
            #pragma unroll
            for(int k=0;k<16;k++)u[k]+=w*p[k];
        }
    }else{
        #pragma unroll
        for(int k=0;k<16;k++)u[k]=x[16*src[i]+k];
    }
    #pragma unroll
    for(int m=0;m<4;m++)for(int n=0;n<4;n++)for(int k=0;k<4;k++)
        t[4*m+n]=fma(b[4*k+m],u[4*k+n],t[4*m+n]);
    double *out=y+16*dst[i];
    #pragma unroll
    for(int m=0;m<4;m++)for(int n=0;n<4;n++){
        double v=0.;
        #pragma unroll
        for(int k=0;k<4;k++)v=fma(t[4*m+k],b[4*k+n],v);
        out[4*m+n]=v;
    }
}
"""
_kernels=cp.RawModule(code=_CODE,options=('--fmad=false',))
_null=np.uint64(0)


def _call(name,count,*args):
    if count:_kernels.get_function(name)(((count+127)//128,),(128,),args)


def _indices(a):
    return cp.asarray(a,dtype=cp.int32,order='C')


def _op(dst,src,w,J):
    size=len(dst)
    weights=_null if w is None else cp.asarray(w,order='C')
    return (_indices(dst),_indices(src),weights,cp.asarray(J,order='C'),
            np.int32(1 if w is None else w.shape[1]),np.int32(size))


class Edges:
    def __init__(self,graph):
        self.ops=[]
        for i,(mask,ops) in enumerate(zip(graph.targets,graph.edges)):
            flat=np.flatnonzero(mask)
            for op in ops:
                if not len(op.dst):continue
                dst=flat[op.dst]
                if hasattr(op,'src'):
                    self.ops.append((i,op.src,_op(dst,op.idx,op.w,op.J),None))
                else:
                    readers=[(k,_op(j,idx,None,B)) for k,j,idx,B in op.readers if len(j)]
                    self.ops.append((i,None,_op(dst,op.lookup,op.w,op.J),(op.size,readers)))

    def fill(self,arrays,receiver=None):
        for i,src,op,corner in self.ops:
            if corner is None:
                x=arrays[src]
            else:
                size,readers=corner
                x=cp.zeros((size,4,4),dtype=cp.float64)
                for k,row in readers:_call('transfer',int(row[-1]),arrays[k],x,*row)
            _call('transfer',int(op[-1]),x,arrays[i] if receiver is None else receiver,*op)


def _pack(x,pad,ref=_null):
    nx,ny,nz=x.shape[:3]
    nz+=2*pad
    y=cp.empty((nx,ny,nz,4,4),dtype=cp.float64)
    _call('pack',y.size,x,ref,y,np.int32(y.size),np.int32(nz),np.int32(pad))
    return y


class Chart:
    def __init__(self,f):
        self.ref=tuple(cp.asarray(a,order='C') for a in f.ref)
        self.v0=cp.asarray(f.V,order='C') if f.periodic else self.ref[1]
        self.G=cp.asarray(f.G,order='C') if f.periodic else self.ref[0]
        self.indices=_indices(np.flatnonzero(f.active))
        sl=slice(None) if f.periodic else slice(1,-1)
        interior=f.active[1:-1,1:-1,sl]
        self.owned=_indices(np.flatnonzero(interior))
        mask=np.zeros_like(f.active)
        mask[1:-1,1:-1,sl]=interior
        self.cells=_indices(np.flatnonzero(mask))
        self.active=cp.asarray(f.active,order='C')
        self.frame=None
        frame=getattr(f.lap,'frame',f.lap)
        if isinstance(frame,sg.StrainLaplacian):
            self.frame=cp.asarray(frame.inv,order='C'),cp.asarray(frame.L,order='C')
        self.sites=f.active.size
        self.dims=tuple(map(np.int32,f.active.shape[1:]))

    def prepare(self,f,u):
        self.weights=_null
        if hasattr(f.lap,'prepare'):
            # Keep the characteristic CFL reduction identical to the CPU path.
            f.lap.prepare(f.G,u.get() if isinstance(u,cp.ndarray) else u,f.active)
            self.weights=cp.asarray(f.lap.weights)

    def diffuse(self,f,x,out,scale):
        n=self.sites
        if self.frame is not None:
            normal=cp.empty_like(x)
            _call('strain',n,x,self.frame[0],normal,np.int32(n),np.int32(0))
            x=normal
            tmp=cp.zeros_like(x)
        else:tmp=out
        if hasattr(f.lap,'prepare'):scale/=f.lap.nu
        count=len(self.cells)
        _call('lap',16*count,x,tmp,self.cells,np.int32(count),*self.dims,np.float64(scale),
              self.weights,np.int32(getattr(f.lap,'face_max',False)))
        if self.frame is not None:
            _call('strain',n,tmp,self.frame[1],out,np.int32(n),np.int32(1))

    def acceleration(self,f,u,w,U,W,dense,first,resident=False):
        if resident:
            if __package__:from . import impact_stationary_resident as rk
            else:import impact_stationary_resident as rk
        # Form covariant stresses only on the occupied nodes, in the same
        # order and with the same determinant and matrix products as before.
        T=self.ref[2]
        if resident and isinstance(dense,cp.ndarray):
            T=rk.covariant(self,f,U,dense)
        elif dense is not None:
            rho=dense.copy()
            rho[f.matter]+=f.cold
            j=np.nonzero(_occupied(rho)&f.active)
            T=cp.zeros_like(U)
            if len(j[0]):
                idx=_indices(np.ravel_multi_index(j,f.active.shape))
                du=rk._take(U,idx) if resident else u[j]
                stress=sg._covariant(f.G[j]+du,rho[j])
                _call('scatter',stress.size,cp.asarray(stress,order='C'),idx,T,np.int32(stress.size))
            if f.periodic:T=_pack(T,1)
        g=_pack(U,int(f.periodic),self.ref[0])
        rate=_pack(W,0,self.v0)
        v=_pack(rate,1) if f.periodic else rate
        acc,stats=gh.rhs(g,v,T,f.h,self.ref,stationary=True,interior=self.owned,
                         device=True,balance=f.balance,gauge_rate=f.gauge_rate,damping=f.damping)
        if f.periodic:acc=_pack(acc,-1)
        L=f.viscosity/f.h
        self.diffuse(f,rate,acc,2.*L)
        if f.fourth:self.diffuse(f,first,acc,-L*f.fourth)
        if resident:
            if f.chart==3:
                if not hasattr(self,'outer'):self.outer=rk.Outer(f)
                self.outer.update(g,rate,acc,f)
            rk._call('mask_rate',rate.size,acc,rate,self.active,np.int32(rate.size))
            return (rate,acc),stats
        a=acc.get()
        # Only the outer boundary needs the values on the exchanged halo
        # on the host. Elsewhere the CPU owns every active sample directly.
        if f.chart==3:
            V=rate.get()
            sg.radiation.response(f.site,g.get(),V,a)
        else:V=f.V+w
        V[~f.active]=0.
        a[~f.active]=0.
        return (V,a),stats


@njit(cache=not __package__)
def _occupied(rho):
    out=np.zeros(rho.shape[:3],np.bool_)
    for i,j,k in np.ndindex(out.shape):
        for m in range(4):
            for n in range(4):
                if rho[i,j,k,m,n]!=0.:
                    out[i,j,k]=True
                    break
            if out[i,j,k]:break
    return out


class Atlas:
    """One cache per initialized Full. No state is shared between restarts."""
    def __init__(self,fields,graph):
        self.charts=[Chart(f) for f in fields]
        self.edges=Edges(graph)

    def rates(self,fields,pairs,sources,*,resident=False):
        U=[cp.asarray(u,order='C') for u,w in pairs]
        W=[cp.asarray(w,order='C') for u,w in pairs]
        self.edges.fill(U)
        self.edges.fill(W)
        first=[]
        for c,f,(u,w),a in zip(self.charts,fields,pairs,U):
            b=cp.zeros_like(a)
            c.prepare(f,u)
            c.diffuse(f,a,b,f.viscosity/f.h)
            first.append(b)
        self.edges.fill(first)
        rates,checks=[],[]
        for i,(c,f,(u,w)) in enumerate(zip(self.charts,fields,pairs)):
            k,info=c.acceleration(f,u,w,U[i],W[i],sources.get(i),first[i],resident)
            rates.append(k)
            checks.append(info)
        return rates,checks
