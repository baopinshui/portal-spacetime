"""Reverse null rays. Matched coordinate times, covariant momenta.
No resetting p0 and no projection onto the light cone during evolution.
"""
import math, json, tempfile
from time import perf_counter
from pathlib import Path
import numpy as np
from numba import njit
from concurrent.futures import ThreadPoolExecutor
from portal_archive import ROOT, Shard, write

@njit(cache=True)
def weights(t,dt):
    a=t*t
    b=a*t
    W=np.array([(-t+2*a-b)*.5,1-2.5*a+1.5*b,(t+4*a-3*b)*.5,(b-a)*.5])
    D=np.array([(-1+4*t-3*a)*.5,-5*t+4.5*a,(1+8*t-9*a)*.5,(3*a-2*t)*.5])
    return W,D/dt


@njit(cache=True)
def sample(A,space,origin,t,pos,background):
    nt,_,nx,ny,nz=A.shape
    dt,dx,dy,dz=space
    f=(t-origin[0])/dt
    if f< -1.e-10 or f>nt-1+1.e-10: raise ValueError('outside time slab')
    i=0 if f<0 else (nt-2 if f>=nt-1 else int(f))
    u=f-i
    tx=(pos[0]-origin[1])/dx
    ty=(pos[1]-origin[2])/dy
    tz=(pos[2]-origin[3])/dz
    x=math.floor(tx)
    y=math.floor(ty)
    z=math.floor(tz)
    if x<1 or y<1 or x+2>=nx or y+2>=ny: raise ValueError('atlas halo required')
    return sample_cell(A,space,pos,background,i,x,y,z,u,tx-x,ty-y,tz-z)


@njit(cache=True)
def sample_cell(A,space,pos,background,i,x,y,z,u,fx,fy,fz):
    nz=A.shape[-1]
    dt,dx,dy,dz=space
    X,Xp=weights(fx,dx)
    Y,Yp=weights(fy,dy)
    Z,Zp=weights(fz,dz)
    a=u*u
    b=a*u
    g0=1-3*a+2*b
    g1=1-g0
    v0=dt*(u-2*a+b)
    v1=dt*(b-a)
    h=(6*u-6*a)/dt
    m=1-4*u+3*a
    n=3*a-2*u
    J=np.zeros((5,10))
    for ix in range(4):
        for iy in range(4):
            p=X[ix]*Y[iy]
            for iz in range(4):
                i0=x+ix-1
                i1=y+iy-1
                i2=(z+iz-1)%nz
                t0=p*Z[iz]
                t1=Xp[ix]*Y[iy]*Z[iz]
                t2=X[ix]*Yp[iy]*Z[iz]
                t3=p*Zp[iz]
                for j in range(10):
                    q0=A[i,j,i0,i1,i2]
                    q1=A[i+1,j,i0,i1,i2]
                    r0=A[i,j+10,i0,i1,i2]
                    r1=A[i+1,j+10,i0,i1,i2]
                    q=g0*q0+g1*q1+v0*r0+v1*r1
                    J[0,j]+=t0*q
                    J[1,j]+=t0*(h*(q1-q0)+m*r0+n*r1)
                    J[2,j]+=t1*q
                    J[3,j]+=t2*q
                    J[4,j]+=t3*q
    J[0,0]-=1.
    J[0,4]+=1.
    if background>0.:
        b=math.pi/2-math.cos(pos[0])
        bx=math.sin(pos[0])
        c=math.cos(pos[1])/background
        p=1+b*c
        J[0,7]+=b*b
        J[2,7]+=2*b*bx
        J[0,9]+=p*p
        J[2,9]+=2*p*bx*c
        J[3,9]-=2*p*b*math.sin(pos[1])/background
    else:
        J[0,7]+=1.
        J[0,9]+=1.
    out=np.empty((5,4,4))
    j=0
    for a0 in range(4):
        for a1 in range(a0,4):
            for k in range(5):
                out[k,a0,a1]=out[k,a1,a0]=J[k,j]
            j+=1
    return out


@njit(cache=True)
def rhs(A,ds,o,D,t,Y):
    G=sample(A,ds,o,t,Y[:3],D)
    k=np.linalg.solve(G[0],Y[3:])
    if k[0]<=0.: raise ValueError('time not monotone')
    r=np.zeros(7)
    for i in range(3):
        r[i]=k[i+1]/k[0]
    for d in range(4):
        s=0.
        for a in range(4):
            for b in range(4):
                s+=G[d+1,a,b]*k[a]*k[b]
        r[3+d]=.5*s/k[0]
    return r,abs(k@Y[3:])


@njit(cache=True)
def tetrad(g):
    if g[0,0]>=0: raise ValueError('fixed coordinate observer is not timelike')
    return np.linalg.cholesky(g[1:,1:]-np.outer(g[0,1:],g[0,1:])/g[0,0])


@njit(cache=True,nogil=True)
def trace_batch(A,ds,o,D,starts,dirs,sub):
    T=o[0]+(A.shape[0]-1)*ds[0]
    step=-ds[0]/sub
    rows=np.empty((len(starts),9))
    for r in range(len(starts)):
        Y=np.empty(7)
        Y[:3]=starts[r]
        g=sample(A,ds,o,T,Y[:3],D)[0]
        k=np.empty(4)
        k[1:]=np.linalg.solve(tetrad(g).T,dirs[r])
        k[0]=1./math.sqrt(-g[0,0])-np.dot(g[0,1:],k[1:])/g[0,0]
        Y[3:]=g@k
        cross=-1.
        peak=0.
        for l in range((A.shape[0]-1)*sub):
            t=T+l*step
            a,n=rhs(A,ds,o,D,t,Y)
            peak=max(peak,n)
            b,_=rhs(A,ds,o,D,t+.5*step,Y+(.5*step)*a)
            c,_=rhs(A,ds,o,D,t+.5*step,Y+(.5*step)*b)
            d,_=rhs(A,ds,o,D,t+step,Y+step*c)
            new=Y+(step/6)*(a+2*b+2*c+d)
            if Y[0]>0. and new[0]<=0. and cross<0.:
                frac=-Y[0]/(new[0]-Y[0])
                # One cubic correction to the chord intersection from RK stage velocities.
                slope=(new[0]-Y[0])/step
                offset=frac*(1-frac)*((1-frac)*(a[0]-slope)-frac*(d[0]-slope))
                cross=t+step*(frac-offset/slope)
            Y=new
        g=sample(A,ds,o,o[0],Y[:3],D)[0]
        k=np.linalg.solve(g,Y[3:])
        freq=-Y[3]/math.sqrt(-g[0,0])
        v=tetrad(g).T@k[1:]
        rows[r,:3]=Y[:3]
        rows[r,3:6]=v/np.linalg.norm(v)
        rows[r,6]=freq
        rows[r,7]=max(peak,abs(k@Y[3:]))
        rows[r,8]=cross
    return rows


def trace(A,ds,o,D,starts,dirs,sub):
    if len(starts)<16: return trace_batch(A,ds,o,D,starts,dirs,sub)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs=[pool.submit(trace_batch,A,ds,o,D,x,v,sub)
              for x,v in zip(np.array_split(starts,4),np.array_split(dirs,4))]
        rows=np.vstack([job.result() for job in jobs])
    assert np.isfinite(rows).all()
    assert np.all(rows[(starts[:,0]>0)&(rows[:,0]<0),8]>=0)
    return rows


def params(meta):
    return (np.array(meta['spacing'],float),np.array(meta['origin'],float),float(meta.get('D',0)))


def rays(count,D):
    rng=np.random.default_rng(1716)
    x,y,t=rng.uniform(-1.,1.,(3,count))
    pts=np.column_stack((x*.29,y*.30,t*math.pi*D))
    direction=rng.normal(size=(count,3))
    n=count//3
    pts[:n,0]=.055+.03*x[:n]
    direction[:n,0]=1.
    direction[:n,1:]*=.25
    pts[0,2]=-.001
    direction[0]=[1.,.01,-.6]
    return pts,direction/np.linalg.norm(direction,axis=1)[:,None]


def metrics(ref,row,info):
    dx=row[:,:3]-ref[:,:3]
    b=math.pi/2-np.cos(ref[:,0])
    dx[:,1]*=b
    dx[:,2]*=1+b*np.cos(ref[:,1])/info['D']
    both=(row[:,8]>=0)&(ref[:,8]>=0)
    def stats(arr):
        return np.quantile(arr,[.5,.95,1]).tolist()
    return dict(distance_m=stats(info['h_m']*np.linalg.norm(dx,axis=1)),
                angle_rad=stats(2*np.arcsin(.5*np.linalg.norm(row[:,3:6]-ref[:,3:6],axis=1))),
                freq_relative=stats(abs(row[:,6]/ref[:,6]-1)),
                null_max=float(row[:,7].max()),crossings=int(both.sum()),
                cross_mismatch=int(np.sum((row[:,8]>=0)!=(ref[:,8]>=0))),
                cross_seconds=stats(abs(ref[both,8]-row[both,8])*info['h_m']/299792458))


@njit(cache=True)
def query_errors(A,B,ds,o,D,count):
    np.random.seed(13)
    err=np.zeros((count,5))
    for i in range(count):
        t=np.random.rand()*(A.shape[0]-1)*ds[0]+o[0]
        p=np.array([np.random.uniform(-.52,.52),np.random.uniform(-.75,.75),
                    np.random.uniform(-math.pi*D,math.pi*D)])
        a=sample(A,ds,o,t,p,D)
        b=sample(B,ds,o,t,p,D)
        for k in range(5):
            err[i,k]=np.abs(a[k]-b[k]).max()
    return err

def alias_test():
    # Spatially flat FLRW. dx/dt = n/a(t), 1/a = 1 + amp*sin^2(pi*t/(8dt)).
    # All samples AND first derivatives coincide at every eighth step.
    dt=.0046875
    info=dict(spacing=[dt,.5,.5,.5],origin=[0,-2.,-2.,0.])
    amp=.01
    N=128
    t=np.arange(N+1)*dt
    u=np.pi*t/(8*dt)
    inv=1+amp*np.sin(u)**2
    q=inv**-2-1
    r=-2*amp*np.pi/(8*dt)*np.sin(2*u)*inv**-3
    q[::8]=0.
    r[::8]=0.
    A=np.zeros((N+1,20,9,9,6))
    for i in (4,7,9):
        A[:,i]=q[:,None,None,None]
        A[:,i+10]=r[:,None,None,None]
    out=np.empty_like(A)
    seam=0.
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(0,N,32):
            f=Path(tmp)/str(i)
            write(f,A[i:i+33],dict(info,origin=[dt*i,-2.,-2.,0.]))
            with Shard(f) as a: B=a.load()
            if i: seam=max(seam,abs(out[i]-B[0]).max())
            out[i:i+33]=B
    assert seam==0.
    dirs=np.array([[1.,0.,0.]])
    starts=np.zeros((1,3))
    def length(B,cadence):
        sp,o,D=params(info)
        sp[0]*=cadence
        return float(-trace(B,sp,o,D,starts,dirs,4*cadence)[0,0])
    exact=N*dt*(1+amp/2)
    dense=length(A,1)
    test=length(out,1)
    coarse=length(A[::8],8)
    assert abs(dense-exact)<5.e-7 and abs(test-dense)<1.e-7
    assert abs(coarse-exact)>.003-1.e-10
    return dict(exact=exact,dense=dense,reconstructed=test,stride8=coarse,seam_max=float(seam))


def run(count=192):
    info=json.loads((ROOT/'source.json').read_text())
    A=np.load(ROOT/'source.npy',mmap_mode='r')
    ds,o,D=params(info)
    starts,dirs=rays(count,D)
    def rays_of(a,step=8,skip=1):
        delta=ds.copy()
        delta[0]*=skip
        return trace(a,delta,o,D,starts,dirs,step*skip)
    ref=rays_of(A)
    values=dict(ray_count=count,statistics=['median','p95','max'],
                substeps=8,integration_refinement=metrics(ref,rays_of(A,16),info))
    print('refinement',values['integration_refinement'],flush=True)
    for i in (6,7,8):
        path=ROOT/f'archive_{i}.g4h'
        if not path.exists():
            write(path,A,info,10.**-i,10.**(2-i))
        with Shard(path) as b:
            test=b.load()
            result=metrics(ref,rays_of(test),info)
            err=query_errors(A,test,ds,o,D,12000)
            result['max_continuous']=err.max(axis=0).tolist()
            result['bytes']=path.stat().st_size
            assert np.isfinite(err).all() and result['cross_mismatch']==0
            values['tier'+str(i)]=result
            print(i,result,flush=True)
            del test
    for skip in (8,16,32):
        result=metrics(ref,rays_of(A[::skip],skip=skip),info)
        values['stride'+str(skip)]=result
        print('stride',skip,result['angle_rad'],result['freq_relative'],flush=True)
    values['alias']=alias_test()
    print('analytic',values['alias'])
    (ROOT/'rays.json').write_text(json.dumps(values,indent=2)+'\n')


if __name__=='__main__':
    run()
