"""Nonlinear 3+1D feasibility test on the FULL azimuth of the interior portal rim.
No rotational, reflection or mouth-exchange symmetry in the evolution.
The boundary is kept static only for a short domain-of-dependence experiment.
"""
import argparse
from time import perf_counter
import numpy as np
from portal_nr_local import L, D, lam, fields, reference, ij3, source, cp

S = range(1,4)
I = range(4)
slot = {pair:k for k,pair in enumerate(ij3)}
def at(a,i,j):
    return a[slot[min(i,j), max(i,j)]]


def data(x, y, phi, amplitude, mode=5, shear=False):
    """Constraint data for a conformal metric and trace plus optional shear in K_ij.
    x,y have two dimensions, phi one. Analytic differentiation of the compact bumps.
    """
    h, hat = reference(x,y)
    X,Y,P = x[...,None], y[...,None], phi[None,None,:]
    b = L-np.cos(X)
    r = 1+b*np.cos(Y)/D
    b0 = L-1

    def bump(cx,cy,width,power,a,az,azz):
        dx,dy=X-cx,b0*Y-cy
        f=np.maximum(1-(dx**2+dy**2)/width**2,0)
        v=amplitude*f**power
        l=-2*power*amplitude*f**(power-1)/width**2
        q=4*power*(power-1)*amplitude*f**(power-2)/width**4
        dv=[None,l*dx*a,l*dy*b0*a,v*az/D]
        lap=(l+q*dx**2)*a+((l+q*dy**2)*b0**2*a)/b**2+v*azz/(D*r)**2
        lap+=np.sin(X)*(1/b+np.cos(Y)/(D*r))*dv[1]-np.sin(Y)/(D*b*r)*dv[2]
        return v*a,dv,lap

    u,du,lap=bump(.06,-.045,.52,7,
            1+.41*np.sin(P)+.27*np.cos(3*P+.23)+.12*np.cos(mode*P),
            .41*np.cos(P)-.81*np.sin(3*P+.23)-.12*mode*np.sin(mode*P),
            -.41*np.sin(P)-2.43*np.cos(3*P+.23)-.12*mode**2*np.cos(mode*P))
    kap,dk,_=bump(-.09,.03,.42,8,
            .63*np.cos(2*P-.27)+.37*np.sin(4*P),
            -1.26*np.sin(2*P-.27)+1.48*np.cos(4*P),
            -2.52*np.cos(2*P-.27)-5.92*np.sin(4*P))

    base=[None,1.,b*b,r*r]
    # In a gamma-orthonormal frame A_ij = kappa*mix_ij is trace-free.
    # D_j A^j_i = (sqrt(gamma))^-1 d_j(sqrt(gamma) A^j_i) for off-diagonal A.
    mix={(1,2):.43,(1,3):-.52,(2,3):.31} if shear else {}
    M={i:-2*dk[i] for i in S}
    if mix:
        log_scale={(2,1):np.sin(X)/b,(3,1):np.sin(X)*np.cos(Y)/(D*r),
                   (3,2):-b*np.sin(Y)/(D*r)}
        for i in S:
            for j in S:
                if i==j: continue
                ratio=np.sqrt(base[i]/base[j])
                coeff=mix[min(i,j),max(i,j)]
                dlog=(3*du[j]+sum(log_scale.get((a,j),0) for a in S)
                      +log_scale.get((i,j),0)-log_scale.get((j,j),0))
                M[i]=M[i]+coeff*ratio*(dk[j]+kap*dlog)
    B={i:M[i]/h[i][...,None] for i in S}
    grad2=sum(du[i]**2/base[i] for i in S)
    Ninv=(np.exp(-2*u)*(3*lam-4*lap-2*grad2)+(6-2*sum(a*a for a in mix.values()))*kap**2-2*lam
          -sum(h[i][...,None]*B[i]**2 for i in S))/lam
    assert Ninv.min()>0.
    N=1/np.sqrt(Ninv)
    beta={i:N*B[i] for i in S}
    gam={i:np.exp(2*u)*base[i] for i in S}
    U=np.zeros((20,*u.shape))
    U[0]=1-N*N+sum(gam[i]*beta[i]**2 for i in S)
    for i in S:
        at(U,i,i)[:]=base[i]*np.expm1(2*u)
        at(U,0,i)[:]=gam[i]*beta[i]

    # Spatial derivatives of shift are taken on the full XY cross section and with
    # periodic or halo Z. Set time derivatives of lapse/shift by C_mu=0.
    def grad(v,i):
        if i==3:
            ds=D*(phi[1]-phi[0])
            return (np.roll(v,-1,axis=2)-np.roll(v,1,axis=2))/(2*ds)
        return np.gradient(v,(x[1,0]-x[0,0]) if i==1 else (y[0,1]-y[0,0]),axis=i-1,edge_order=2)
    diag={0:-1,1:1.,2:b*b,3:r*r}
    def g(i,j):
        return at(U,i,j)+(diag[i] if i==j else 0)
    def inv(i,j):
        if i==j==0: return -Ninv
        if min(i,j)==0: return Ninv*beta[max(i,j)]
        return (1/gam[i] if i==j else 0)-B[i]*B[j]
    def dg(a,i,j):
        if a==0: return at(U[10:],i,j)
        if i!=j and min(i,j)>0: return 0.
        if i==j and i>0:
            db = 0.
            if i==2 and a==1: db=2*b*np.sin(X)
            if i==3 and a==1: db=2*r*np.sin(X)*np.cos(Y)/D
            if i==3 and a==2: db=-2*r*b*np.sin(Y)/D
            return 2*du[a]*gam[i]+np.exp(2*u)*db
        return grad(at(U,i,j),a)
    for i in S:
        for j in range(i,4):
            gt=gam[j]*grad(beta[j],i)+gam[i]*grad(beta[i],j)
            if i==j:
                gt+=sum(beta[a]*dg(a,i,i) for a in S)-2*N*kap*gam[i]
            elif mix:
                gt-=2*N*kap*mix[i,j]*np.sqrt(gam[i]*gam[j])
            at(U[10:],i,j)[:]=gt
    # C_i is linear in dot g_0i, C_0 in dot g_00. The other mixed terms cancel.
    f={j:sum((1 if a==c else 2)*inv(a,c)*v[...,None]
             for (l,a,c),v in hat.items() if j==l) for j in S}
    for i in I:
        constraint=sum(inv(a,c)*(dg(a,i,c)-.5*dg(i,a,c)) for a in I for c in I)
        constraint-=sum(g(i,j)*f[j] for j in S)
        at(U[10:],0,i)[:]=constraint*(2 if i==0 else 1)/Ninv
    return U


def initial_blocks(x,y,Z,amp,mode,shear,chunk=32):
    """One azimuthal halo point on either side, independent of chunk size."""
    for start in range(0,Z,chunk):
        end=min(start+chunk,Z)
        phi=np.arange(start-1,end+1)*(2*np.pi/Z)
        yield start,end,data(x,y,phi,amp,mode,shear)[:,:,:,1:-1]


def simulate(ns,nt,Z,steps,amp=5.e-5,duration=.15,readback=True,mode=5,shear=False):
    x=np.linspace(-L,L,ns+1)[:,None]
    y=np.linspace(-L,L,nt+1)[None,:]
    n=(ns+1)*(nt+1)*Z
    ref=fields(x,y)
    code=source(list(ref),full=True)
    k=cp.RawKernel(code,"stage")
    k.compile()
    update=cp.RawKernel(r'''
extern "C" __global__ void update(int n, double a, double* __restrict__ u, const double* __restrict__ v) {
    int k=blockIdx.x*blockDim.x+threadIdx.x;
    if(k<n) u[k]+=a*v[k];
}''','update')
    update.compile()
    watch=cp.RawKernel(r'''
extern "C" __global__ void cones(int n,int Z,const double* u,const double* bg,double* peak) {
    int k=blockIdx.x*blockDim.x+threadIdx.x;
    if(k>=n) return;
    double b=1./bg[k/Z], r=1./bg[n/Z+k/Z];
    double norm=0.;
    double w[4]={1.,1.,b,r};
    int slot=0;
    #pragma unroll
    for(int i=0;i<4;i++) {
        #pragma unroll
        for(int j=i;j<4;j++) {
            double d=u[(slot++)*n+k];
            norm+=d*d*(i==j?1.:2.)*w[i]*w[j];
        }
    }
    peak[k]=isfinite(norm) ? fmax(norm,peak[k]) : 1.e50;
}''','cones')
    watch.compile()
    # Two large data buffers, shared background and one scalar diagnostic per point.
    pool=cp.get_default_memory_pool()
    pool.free_all_blocks()
    mem=8*(41*n+len(ref)*n//Z)
    assert cp.cuda.runtime.memGetInfo()[0] > mem+900*2**20, "VRAM reserve below 900 MiB"
    bg=cp.asarray(np.ascontiguousarray(np.stack(np.broadcast_arrays(*ref.values()))))
    host=np.empty((20,ns+1,nt+1,Z))
    for a,c,u in initial_blocks(x,y,Z,amp,mode,shear):
        host[:,:,:,a:c]=u
    U=cp.asarray(host)
    del host
    acc=cp.empty_like(U)
    acc.data.memset(0,acc.nbytes)
    peak=cp.asarray(np.zeros(n))
    def record():
        watch(((n+255)//256,),(256,),(np.int32(n),np.int32(Z),U,bg,peak))
    record()
    grid=((Z+31)//32,(nt+2)//4,ns-1)
    args=(np.int32(ns+1),np.int32(nt+1),np.int32(Z),np.float64(ns/np.pi),
          np.float64(nt/np.pi),np.float64(Z/(2*np.pi*D)),np.float64(duration/steps))
    cp.cuda.Stream.null.synchronize()
    t=perf_counter()
    for _ in range(steps):
        # Williamson's three-stage, third-order low-storage Runge-Kutta.
        for a,c in ((0.,1/3),(-5/9,15/16),(-153/128,8/15)):
            k(grid,(32,4),(*args,np.float64(a),bg,U,acc))
            update(((20*n+255)//256,),(256,),(np.int32(20*n),np.float64(c),U,acc))
        record()
    cp.cuda.Stream.null.synchronize()
    wall=perf_counter()-t
    bound=np.sqrt(np.max(peak.get()))
    assert bound<1
    speed=np.sqrt((1+bound)/(1-bound))
    # Support of the first pulse in b_min*y starts at most .565 from the equator.
    margin=(L-1)*L-.565-duration*speed
    assert margin>0.
    print(f'{ns+1}x{nt+1}x{Z}, {steps} steps, buffers {mem/2**30:.4f} GiB, '
          f'{wall:.4f}s, {1e-6*(ns-1)*(nt-1)*Z*steps/wall:.4f} Mpoints/s, '
          f'cone norm {bound:.6g}, margin {margin:.5g} h',flush=True)
    if not readback:
        return
    end=U.get()
    assert np.isfinite(end).all()
    return end


def measure_constraints(state, angles=4):
    from portal_nr_local import constraints
    Z=state.shape[-1]
    vals=[]
    for i in range(angles):
        centre=Z*i//angles
        subset=np.take(state, np.arange(centre-2,centre+3),axis=-1,mode='wrap')
        vals.append(constraints(None,subset,azimuth_count=Z))
    rms=np.sqrt(np.mean(np.square(vals),axis=0))
    print(f'  CPU constraints on {angles} meridians: C,H,M RMS residual (subtract static) {rms[0]}, raw {rms[1]}',flush=True)
    return rms[0]


def test(shear=False):
    print('GPU:',cp.cuda.runtime.getDeviceProperties(0)['name'])
    static=simulate(48,32,32,14,0.)
    print('Static drift',abs(static).max())
    assert abs(static).max()<1.e-11
    prev,err,res=None,None,None
    for m in (1,2,4):
        u=simulate(48*m,32*m,32*m,14*m,shear=shear)
        vals=measure_constraints(u)
        changes=np.max(np.abs(u[:10]),axis=(1,2,3))
        print('  max deviations per metric component:',changes)
        assert np.min(changes)>1e-9
        if res is not None:
            print('  constraint orders:',np.log2(res/vals))
            assert np.all(vals<.36*res)
        res=vals
        if prev is not None:
            diff=prev[:10]-u[:10,::2,::2,::2]
            e=np.sqrt(np.sum(diff**2)/m**3)
            if err is not None:
                order=np.log2(err/e)
                print('  3D metric self-convergence order:',order)
                assert 1.7<order<2.3
            err=e
        prev=u


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--shear',action='store_true',help='Add off-diagonal extrinsic curvature to the initial data')
    ap.add_argument('--mode',type=int,default=5,help='Additional harmonic in the initial conformal factor')
    ap.add_argument('--check',action='store_true',help='Check the final state on four meridians')
    ap.add_argument('--size',nargs=4,type=int,metavar=('NS','NTH','NPHI','STEPS'),
                    help='Single run, intervals in s and theta, periodic phi samples, RK steps.')
    args=ap.parse_args()
    if args.size is None:
        test(args.shear)
    else:
        ns,nt,z,nstep=args.size
        assert min(ns,nt,z)>=12 and nstep>=1 and 1<=args.mode<z/2
        dt=.2*min(np.pi/ns,(L-1)*np.pi/nt,2*np.pi*D/z)
        duration=min(.15,nstep*dt)
        print(f't/h={duration}, harmonic m={args.mode}, samples/wavelength={z/args.mode:g}')
        end=simulate(ns,nt,z,nstep,duration=duration,readback=args.check,mode=args.mode,shear=args.shear)
        if args.check:
            measure_constraints(end)
            ring=end[0,ns//2,nt//2]
            print('  equatorial centre delta g00, m amplitude:',2*abs(np.fft.rfft(ring)[args.mode])/z)

