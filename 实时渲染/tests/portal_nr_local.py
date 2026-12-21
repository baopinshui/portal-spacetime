"""Short-time nonlinear Einstein + four-scalar check on the interior of the portal rim.
Use offline-rim/.venv/Scripts/python.exe. No output grids are saved.
Coordinates: (ct/h, s/h, theta, R phi/h). Axisymmetry and phi reflection.
"""
from pathlib import Path
import sys
from time import perf_counter
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'offline-rim'))
from backend import cp

L, D, lam = np.pi/2, 2/(.18/np.pi), 2.
ij = [(0,0), (0,1), (0,2), (1,1), (1,2), (2,2), (3,3)]
sp = [(1,1), (1,2), (2,2), (3,3)]


def reference(x, y):
    """H = Ric[g0] - lambda*g0 and its Christoffels, including angular derivatives."""
    c, z = np.cos(x), np.cos(y)/D
    b = L-c
    r = 1+b*z
    p, q = c/b, c*z/r
    w = c*p*z/r
    H = {1:-p-q-lam, 2:b*b*(-p+w-lam), 3:r*r*(-q+w-lam)}
    dH = {}
    for i, dc, dz in [(1, -np.sin(x), 0), (2, 0, -np.sin(y)/D)]:
        db = -dc
        dr = db*z+b*dz
        dp = (dc-p*db)/b
        dq = (dc*z+c*dz-q*dr)/r
        dw = dp*q+p*dq
        dH[i,1] = -dp-dq
        dH[i,2] = b*b*(-dp+dw)+2*db*H[2]/b
        dH[i,3] = r*r*(-dq+dw)+2*dr*H[3]/r
    conn = {}
    for i in [1,2,3]:
        for a,j in (sp if i != 3 else [(1,3), (2,3)]):
            conn[i,a,j] = (dH.get((a,j),0)*(i==j) + dH.get((j,a),0)*(i==a)
                           - dH.get((i,a),0)*(a==j))/(2*H[i])
    return H, conn


def fields(x, y):
    """Analytic derivatives of g0. Use complex-step derivatives of the target connection."""
    c, z = np.cos(x), np.cos(y)/D
    b, bx, zy = L-c, np.sin(x), -np.sin(y)/D
    r, rx, ry = 1+b*z, bx*z, b*zy
    data = dict(b2=b*b, r2=r*r, bx2=2*b*bx, rx2=2*r*rx, ry2=2*r*ry,
                bxx2=2*(bx*bx+b*c), rxx2=2*(rx*rx+r*c*z),
                rxy2=2*(rx*ry+r*bx*zy), ryy2=2*(ry*ry-r*b*z))
    H, conn = reference(x,y)
    for i in H:
        data[f'h{i}'] = H[i]
    for k in [0,1,2]:
        gam = conn if k==0 else reference(x+1j*1e-24*(k==1), y+1j*1e-24*(k==2))[1]
        for (i,a,j), val in gam.items():
            data[f'c{k}{i}{a}{j}'] = val if k==0 else val.imag/1.e-24
    return data


def initial(x,y,amp):
    """K=0, conformally perturbed spatial metric. Determine lapse from the Hamiltonian."""
    b0, b = L-1, L-np.cos(x)
    r = 1+b*np.cos(y)/D
    rad = .35
    f = np.maximum(0., 1-(x*x+(b0*y)**2)/rad**2)
    u = amp*f**8
    ux, uy = -16*amp*f**7*x/rad**2, -16*amp*f**7*b0**2*y/rad**2
    uxx = -16*amp*f**7/rad**2+224*amp*f**6*x**2/rad**4
    uyy = -16*amp*f**7*b0**2/rad**2+224*amp*f**6*b0**4*y**2/rad**4
    lap = uxx+np.sin(x)*(1/b+np.cos(y)/(D*r))*ux+(uyy-b*np.sin(y)/(D*r)*uy)/b**2
    N2inv = np.exp(-2*u)*(3-(4*lap+2*(ux**2+(uy/b)**2))/lam)-2
    assert N2inv.min()>0
    N2 = 1/N2inv
    U = np.zeros((14,*f.shape))
    U[0] = 1-N2
    U[3] = np.expm1(2*u)
    U[5], U[6] = U[3]*b*b, U[3]*r*r
    nx,ny = np.gradient(N2,x[:,0],y[0,:])
    U[8],U[9] = -.5*nx-N2*ux, -.5*ny-N2*uy
    return U


ij3 = [(i,j) for i in range(4) for j in range(i,4)]


def source(names, full=False):
    """Shared reduced Einstein RHS. Full 3D uses a periodic last axis and 2N storage."""
    pairs=ij3 if full else ij
    count=len(pairs)
    if full:
        header=r'''
extern "C" __global__ void stage(int N, int M, int Z, double sx, double sy, double sz,
  double dt, double coef, const double* __restrict__ bg, const double* __restrict__ u, double* __restrict__ acc) {
    int x=blockIdx.z+1, y=blockIdx.y*blockDim.y+threadIdx.y+1, z=blockIdx.x*blockDim.x+threadIdx.x;
    if(y>=M-1 || z>=Z) return;
    int nxy=N*M, ix=x*M+y, n=nxy*Z, k=ix*Z+z, X=M*Z, Y=Z;
    int zm=(z==0 ? Z-1 : -1), zp=(z==Z-1 ? 1-Z : 1);
#define V(i,j) u[(i)*n+k+(j)]
'''
    else:
        header=r'''
extern "C" __global__ void stage(int N, int M, double sx, double sy, double dt, int rk,
  const double* bg, const double* u0, const double* u, double* tmp, double* acc) {
    int x=blockIdx.y*blockDim.y+threadIdx.y+1, y=blockIdx.x*blockDim.x+threadIdx.x+1;
    if(x>=N-1 || y>=M-1) return;
    int n=N*M, k=x*M+y, nxy=n, ix=k, X=M, Y=1;
#define V(i,j) u[(i)*n+k+(j)]
'''
    lines = [header]
    def var(name, expr):
        lines.append(f"const double {name} = {expr};")
        return name
    var('h0',repr(lam))
    for i,name in enumerate(names):
        var(name,f"bg[{i}*nxy+ix]")

    I = range(4)
    def key(i,j):
        return (min(i,j),max(i,j))

    def lookup(table,*args):
        return table.get((*args[:-2],*key(*args[-2:])), '0.0')

    def summ(*terms):
        return '('+' + '.join(terms)+')' if terms else '0.0'

    def prod(*terms):
        return '0.0' if '0.0' in terms else '*'.join(terms)

    def total(terms):
        return summ(*(e for e in terms if e!='0.0'))

    G,B,P,T = {},{},{},{}
    offsets=[(1,'X','-X','sx'),(2,'Y','-Y','sy')]
    if full:
        offsets.append((3,'zp','zm','sz'))
    for l,(i,j) in enumerate(pairs):
        bname = {0:'-1.0',1:'1.0',2:'b2',3:'r2'}.get(i) if i==j else '0.0'
        G[i,j] = var(f'g{i}{j}',f'V({l},0)+({bname})')
        P[0,i,j] = var(f'p0{i}{j}',f'V({count+l},0)')
        for a,plus,minus,inv in offsets:
            db = {(1,2,2):'bx2',(1,3,3):'rx2',(2,3,3):'ry2'}.get((a,i,j),'0.0')
            P[a,i,j] = var(f'p{a}{i}{j}',f'0.5*{inv}*(V({l},{plus})-V({l},{minus}))+{db}')

    # Invert the full 4-metric by symmetric cofactors (zero entries folded for 2D).
    def minor(rows,cols):
        if len(rows)==1:
            return lookup(G,rows[0],cols[0])
        return total(prod('(-1.)' if j%2 else '1.',lookup(G,rows[0],col),
                          minor(rows[1:],cols[:j]+cols[j+1:])) for j,col in enumerate(cols))
    minors={}
    for i,j in pairs:
        term=minor([q for q in I if q!=i],[q for q in I if q!=j])
        minors[i,j]=var(f'min{i}{j}',('-' if (i+j)%2 else '')+term)
    det=total(prod(lookup(G,0,j),lookup(minors,0,j)) for j in I)
    var('detinv',f'1./{det}')
    for i,j in pairs:
        B[i,j]=var(f'b{i}{j}i',f'detinv*min{i}{j}')

    # L[k,i,j] = Christoffel of the first kind, A^k_ij = usual Christoffel.
    L1,A,W,DB,hat = {},{},{},{},{}
    for k in I:
        for i in I:
            for j in I:
                expr = total(prod(lookup(B,i,a),lookup(P,k,a,j)) for a in I)
                if expr!='0.0':
                    W[k,i,j]=var(f'w{k}{i}{j}',expr)
        for i in I:
            for j in range(i,4):
                a,b,c = lookup(P,i,k,j),lookup(P,j,k,i),lookup(P,k,i,j)
                if (a,b,c)!=('0.0',)*3:
                    L1[k,i,j]=var(f'l{k}{i}{j}',f'0.5*({a}+{b}-{c})')
                expr=total(prod(W.get((k,i,d),'0.0'),lookup(B,d,j)) for d in I)
                if expr!='0.0':
                    DB[k,i,j]=var(f'd{k}{i}{j}','-'+expr)
                for d in range(3):
                    name=f'c{d}{k}{i}{j}'
                    if name in names:
                        hat[d,k,i,j]=name
    for k in I:
        for i in I:
            for j in range(i,4):
                v=total(prod(lookup(B,k,a),lookup(L1,a,i,j)) for a in I)
                if v!='0.0':
                    A[k,i,j]=var(f'a{k}{i}{j}',v)
    H = {}
    for k in I:
        H[k]=var(f'f{k}',total(prod(lookup(B,a,b),lookup(hat,0,k,a,b)) for a in I for b in I))
    for k in range(4 if full else 3):
        for i in range(4 if full else 3):
            terms=[prod(lookup(P,k,i,l),H[l]) for l in I]
            for a in I:
                for b in I:
                    if k>0:
                        terms.extend(prod(lookup(G,i,l),lookup(B,a,b),lookup(hat,k,l,a,b)) for l in I)
                    terms.extend(prod(lookup(G,i,l),lookup(DB,k,a,b),lookup(hat,0,l,a,b)) for l in I)
                    terms.append(prod('(-1.)',lookup(DB,k,a,b),lookup(L1,i,a,b)))
            T[k,i]=var(f't{k}{i}',total(terms))
    for l,(i,j) in enumerate(pairs):
        # R_ij - nabla_(i C_j) = -g^ab g_ij,ab/2 + lower, C^k=g^ab(Gamma^k_ab-hatGamma^k_ab).
        lower=[prod('(-1.)',lookup(L1,k,i,j),H[k]) for k in I]
        for a in I:
            for b in I:
                lower.append(prod('(-1.)',lookup(A,a,j,b),lookup(A,b,i,a)))
                lower.append(prod('0.5',W.get((i,a,b),'0.0'),W.get((j,b,a),'0.0')))
        if full or i!=3:
            lower.append(f'0.5*({T[i,j]}+{T[j,i]})')
        var(f'low{l}',total(lower))
        bg2={(2,2):{(1,1):'bxx2'},(3,3):{(1,1):'rxx2',(1,2):'rxy2',(2,2):'ryy2'}}.get((i,j),{})
        dd=[]
        for a,p,m,dx in offsets:
            dd.append(f'b0{a}i*{dx}*(V({count+l},{p})-V({count+l},{m}))')
            dd.append(f'b{a}{a}i*({dx}*{dx}*(V({l},{p})-2.*V({l},0)+V({l},{m}))+{bg2.get((a,a),"0.")})')
            for b,q,n,dy in offsets:
                if b<=a: continue
                dd.append(f'2.*b{a}{b}i*(0.25*{dx}*{dy}*(V({l},{p}+({q}))-V({l},{p}+({n}))'
                          f'-V({l},{m}+({q}))+V({l},{m}+({n})))+{bg2.get((a,b),"0.")})')
        var(f'dd{l}',total(dd))
        src = f'h{i}' if i==j else '0.'
        var(f'accel{l}',f'(2.*(low{l}-{src}-{lam}*g{i}{j})-dd{l})/b00i')
    for l in range(2*count):
        rhs=f'V({count+l},0)' if l<count else f'accel{l-count}'
        if full:
            lines.append(f'acc[{l}*n+k]=coef*acc[{l}*n+k]+dt*({rhs});')
            continue
        lines.append(f'''{{ int m=k+{l}*n; double z=dt*({rhs});
            if(rk==0) acc[m]=u0[m]+z/6.;
            else acc[m]+=z*(rk==3?1./6.:1./3.);
            if(rk!=3) tmp[m]=u0[m]+z*(rk==2?1.:0.5);
        }}''')
    return '\n'.join(lines+['}'])

def run(m, amp, duration=.375, monitor=False):
    ns,nt,steps=96*m,64*m,64*m
    x=np.linspace(-L,L,ns+1)[:,None]
    y=np.linspace(-L,L,nt+1)[None,:]
    inp=fields(x,y)
    u0=initial(x,y,amp)
    bg=cp.asarray(np.ascontiguousarray(np.stack(np.broadcast_arrays(*inp.values()))))
    U=cp.asarray(u0)
    k=cp.RawKernel(source(list(inp)), 'stage')
    k.compile()
    tmp,buf,acc=[cp.asarray(np.zeros_like(u0)) for _ in range(3)]
    dt=duration/steps
    args=(np.int32(ns+1), np.int32(nt+1), np.float64(ns/np.pi),np.float64(nt/np.pi),np.float64(dt))
    grid=((nt+30)//32,(ns+6)//8)
    if monitor:
        # Frobenius bound on the metric difference in a background orthonormal frame.
        # Accumulate it at every accepted time level, including the initial slice.
        watch=cp.RawKernel(r'''
        extern "C" __global__ void cones(const double* u, const double* b, double* peak, int n) {
            int k=blockIdx.x*blockDim.x+threadIdx.x;
            if(k>=n) return;
            double v=1./b[k], w=1./b[n+k];
            double a=u[k], d=u[k+n], e=u[k+2*n], f=u[k+3*n];
            double p=u[k+4*n], q=u[k+5*n]*v, r=u[k+6*n]*w;
            double norm2=a*a+2*d*d+2*v*(e*e+p*p)+f*f+q*q+r*r;
            peak[k]=(norm2>peak[k]) ? norm2 : peak[k];
        }
        ''','cones')
        size=(ns+1)*(nt+1)
        peak=cp.asarray(np.zeros((ns+1,nt+1)))
        def record(z):
            watch(((size+255)//256,),(256,),(z,bg,peak,np.int32(size)))
        record(U)
    cp.cuda.Stream.null.synchronize()
    t0=perf_counter()
    for _ in range(steps):
        for rk,(cur,nxt) in enumerate(((U,tmp),(tmp,buf),(buf,tmp),(tmp,buf))):
            k(grid,(32,8),(*args,np.int32(rk),bg,U,cur,nxt,acc))
        U,acc=acc,U
        if monitor:
            record(U)
    cp.cuda.Stream.null.synchronize()
    elapsed=perf_counter()-t0
    out=U.get()
    assert np.isfinite(out).all()
    if monitor:
        bound=np.sqrt(peak.get().max())
        assert bound<1
        speed=np.sqrt((1+bound)/(1-bound))
        margin=(L-1)*L-.35-duration*speed
        print(f'  sampled metric norm <= {bound:.9g}, speed bound {speed:.9g}, seam margin {margin:.9g} h')
        assert margin>0.
    print(f'{ns+1}x{nt+1} {steps} steps: {elapsed:.4f}s, {(ns-1)*(nt-1)*steps/elapsed/1e6:.3f} M point-steps/s, '
          f'max |dg|: {abs(out[:7]).max():.4g}, central dg33 {out[6,ns//2,nt//2]:.9g}',flush=True)
    return out



def constraints(m,u,*,azimuth_count=None):
    """Independent CPU check. No CUDA formulas for Ricci or the reduced field equations."""
    ns,nt = u.shape[1]-1,u.shape[2]-1
    full=azimuth_count is not None
    if not full:
        assert (ns,nt)==(96*m,64*m)
    x,y=np.linspace(-L,L,ns+1)[:,None],np.linspace(-L,L,nt+1)[None,:]
    if full:
        x,y=x[...,None],y[...,None]
    b=L-np.cos(x)
    r=1+b*np.cos(y)/D
    h,conn=reference(x,y)
    pairs=ij3 if full else ij
    spatial=[(i,j) for i,j in pairs if i>0]
    S=range(1,4)
    def d(v,i):
        if np.ndim(v)==0: return 0.
        if i==3:
            return np.gradient(v,2*np.pi*D/azimuth_count,axis=2,edge_order=2) if full else 0.
        return np.gradient(v,np.pi/(ns if i==1 else nt),axis=i-1,edge_order=2)

    def geometry(state):
        g=np.zeros((*state.shape[1:],4,4))
        gt=np.zeros_like(g)
        for l,(i,j) in enumerate(pairs):
            g[...,i,j]=g[...,j,i]=state[l]
            gt[...,i,j]=gt[...,j,i]=state[l+len(pairs)]
        g[...,0,0]-=1.
        g[...,1,1]+=1.
        g[...,2,2]+=b*b
        g[...,3,3]+=r*r
        inv=np.linalg.inv(g)
        ii=np.linalg.inv(g[...,1:,1:])
        N=1/np.sqrt(-inv[...,0,0])
        beta={i:N*N*inv[...,0,i] for i in S}
        dg=[gt,d(g,1),d(g,2),d(g,3) if full else np.zeros_like(g)]
        def lower(i,j,k):
            return (dg[j][...,i,k]+dg[k][...,i,j]-dg[i][...,j,k])*.5
        # Lowered wave-coordinate constraint
        I=range(4)
        wave=[sum(inv[...,a,c]*(lower(i,a,c)-sum(g[...,i,j]*conn.get((j,min(a,c),max(a,c)),0.)
                  for j in S)) for a in I for c in I) for i in I]
        gamma={(i,j,k):sum(ii[...,i-1,l-1]*lower(l,j,k) for l in S)
               for i in S for j in S for k in S}
        tr={i:sum(gamma[j,j,i] for j in S) for i in S}
        K={(i,j):(lower(0,i,j)-sum(gamma[l,i,j]*g[...,0,l] for l in S))/N
           for i in S for j in S}
        Kmix={(i,j):sum(ii[...,i-1,l-1]*K[l,j] for l in S) for i in S for j in S}
        Ktr=sum(Kmix[i,i] for i in S)
        R3=0.
        for i,j in spatial:
            ric=sum(d(gamma[l,i,j],l)+tr[l]*gamma[l,i,j]
                    -sum(gamma[l,j,k]*gamma[k,l,i] for k in S) for l in S)-d(tr[i],j)
            R3=R3+(1 if i==j else 2)*ii[...,i-1,j-1]*ric
        normK=sum(Kmix[i,j]*Kmix[j,i] for i in S for j in S)
        matter=(lam+sum(h[i]*beta[i]**2 for i in S))/N**2+sum(ii[...,i-1,i-1]*h[i] for i in S)+2*lam
        H=R3+Ktr*Ktr-normK-matter
        mom=[sum(d(Kmix[j,i],j)+tr[j]*Kmix[j,i]-sum(gamma[k,j,i]*Kmix[j,k] for k in S)
                for j in S)-d(Ktr,i)-h[i]*beta[i]/N for i in S]
        return np.stack(wave), H[None], np.stack(mom)
    stat=geometry(np.zeros_like(u))
    end=geometry(u)
    # Subtract the same discrete operator on the known static solution. Omit two boundary cells.
    def rms(a):
        core=a[:,2:-2,2:-2]
        if full: core=core[...,2:-2]
        return np.sqrt(np.mean(np.sum(core**2,axis=0)))
    res=np.array([rms(v-v0) for v,v0 in zip(end,stat)])
    if full:
        return res, np.array([rms(v) for v in end])
    print('  RMS C,H,M (static truncation subtracted):',res, 'raw:',[float(f'{rms(v):.4g}') for v in end])
    return res


def orbit_change(u):
    # Circumference divided by 2 pi, in micrometres. Fixed point of the two reflections.
    bg=1+(L-1)/D
    delta=u[6,u.shape[1]//2,u.shape[2]//2]
    return 2.e6*delta/(np.sqrt(bg*bg+delta)+bg)


if __name__=='__main__':
    print('GPU:',cp.cuda.runtime.getDeviceProperties(0)['name'])
    print('static')
    assert abs(run(1,0.)).max()<1e-11
    print('perturbed')
    print('initial central radius change (um)', 2.e6*(1+(L-1)/D)*np.expm1(1.e-5))
    prev=None
    err=None
    check=None
    for m in ((1,2,4,8) if '--fine' in sys.argv else (1,2,4)):
        u=run(m,1e-5,monitor='--cones' in sys.argv)
        print('  final central radius change (um)', orbit_change(u))
        vals=constraints(m,u)
        if check is not None:
            print('  constraint orders',np.log2(check/vals))
            assert np.all(vals<.36*check)
        check=vals
        if prev is not None:
            e=np.linalg.norm(u[:7,::2,::2]-prev[:7])/m
            if err is not None:
                order=np.log2(err/e)
                print('self-convergence', order)
                assert 1.7 < order < 2.3
            err=e
        prev=u
