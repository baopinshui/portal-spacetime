"""Constitutive-law study only. Read v3 data, do not evolve or change that solver.

Units c=1. h is the phase energy divided by the sign and by w. F maps
physical to reference coordinates, B=F F^T in the local material rest frame.
C = 3 I + sigma W/(2w). J = sqrt(det B). All matrix axes are last.
"""
from pathlib import Path
from types import FunctionType
from itertools import product
from fractions import Fraction
import json
import numpy as np

HERE=Path(__file__).resolve().parent
I=np.eye(3)


def speeds(B,C):
    """Exact extrema of v^2 over polarization AND all rest-frame directions."""
    J=np.sqrt(np.linalg.det(B))
    # Spectrum of F^T C F, independent of the spatial rotation of F.
    L=np.linalg.cholesky(B)
    lam=np.linalg.eigvalsh(L.swapaxes(-1,-2)@C@L)
    lo,hi=lam[...,0],lam[...,2]
    d=3*J*J
    return lo/(lo+d+6*J),(hi+d)/(hi+d+6*J)


def old_point(event):
    B=np.array(event['B'])
    M=np.array(event['M_over_w'])
    C=M-3*(B-I)+3*I
    v0,v1=speeds(B,C)
    return dict(tau_checked=event['where'],density=np.sqrt(np.linalg.det(B)),
                old_witness=np.sqrt(event['longitudinal_ratio_sq']),
                min_speed=np.sqrt(v0),max_speed=np.sqrt(v1))


def surface_check(B,C,axis):
    """Keep the induced tangential Gram matrix, solve the new traction condition.

    This gives a compatible homogeneous test half-space, NOT a new solution.
    Also report the old state's unprojected new traction / w.
    """
    ind=[i for i in range(3) if i!=axis]
    G=np.linalg.inv(B)[:,ind][:,:,ind]
    R=C[:,ind][:,:,ind]
    D=np.linalg.inv(np.linalg.cholesky(G))
    s,t=np.linalg.eigvalsh(D@R@D.swapaxes(1,2)).T
    p=(s+t)/(1+3*s*t/np.linalg.det(C))
    m=3*s*t*p/np.linalg.det(C)
    r=np.minimum(s,p)/m
    # Unprojected outward unit normal n = F^T e_axis / sqrt(B_aa).
    P=.5*(np.trace(B@C,axis1=1,axis2=2)-3*np.linalg.det(B))
    v=(C@B)[:,:,axis]-P[:,None]*I[axis]
    traction=np.sqrt(np.einsum('ni,nij,nj->n',v,B,v)/B[:,axis,axis])
    return r,traction


def split(momentum,W,w):
    """Exactly the original energy-sharing convention applied to the new action."""
    signs=np.array([1.,-1.])[:,None,None]
    R=signs*.5*W/w
    q=momentum/w
    if np.max(np.linalg.norm(q,axis=0))>=.24:raise ValueError('outside tested pulse')
    ss=np.zeros((2,1,w.size))
    for _ in range(5):
        J=np.sqrt(1-ss)
        root=np.sqrt(3+6/(J*(1+J))+.5*R)
        P=6+6/J+R
        a=q/(P/root).sum(axis=0)
        u=signs*a/root
        ss=(u*u).sum(axis=1,keepdims=True)
    return u


def initial_check():
    import initial
    # Reuse the exact pulse and pre-stress generator in an isolated namespace.
    # Neither its source nor its original function globals are modified.
    results=dict(inside=0,max_q=0.,peak_speed=0.,energy_error=0.,momentum_error=0.,old_speed_change=0.)
    def check(momentum,W,w,*,causal=False):
        u=split(momentum,W,w)
        np.testing.assert_allclose(initial._split(momentum,W,w,causal=True),u,atol=2e-17,rtol=2.e-13)
        old=initial._split(momentum,W,w)
        results['inside']+=w.size
        def peak(key,arr):results[key]=max(results[key],float(np.max(abs(arr))))
        peak('max_q',np.linalg.norm(momentum/w,axis=0))
        peak('peak_speed',np.linalg.norm(u,axis=1))
        peak('old_speed_change',u-old)
        energy=np.zeros_like(w)
        flux=-momentum.T.copy()
        for sign,v in zip((1.,-1.),u.transpose(0,2,1)):
            C=(3+sign*.5*W.T/w[:,None])[:,:,None]*I
            B=I-v[:,:,None]*v[:,None,:]
            J=np.sqrt(np.linalg.det(B))
            # Direct covariant stress from U and 2 dU/dB.
            delta=.5*np.einsum('nij,nij->n',C,B-I)+1.5*(J*J-1)+6*(J-1)
            K=C+((3*J+6)*J)[:,None,None]*np.linalg.inv(B)
            kv=np.einsum('nij,nj->ni',K,v)
            energy+=sign*w*(delta+(v*kv).sum(axis=1))
            flux+=sign*w[:,None]*kv
        peak('energy_error',energy)
        peak('momentum_error',flux)
        return u
    f=initial.data
    pulse=FunctionType(f.__code__,dict(f.__globals__,_split=check),f.__name__,f.__defaults__)
    x=np.linspace(-np.pi/2,np.pi/2,65)
    D=2*np.pi/.18
    pulse(x[:,None,None],x[None,:,None],2*np.pi*D*np.arange(128)[None,None,:]/128,
          D,.008,3,.18,-.09,1.17,causal=True)
    assert results['energy_error']<5e-14 and results['momentum_error']<1.e-15
    return results


def sample_metric(mesh,field,u):
    """Independent NumPy reconstruction of the CUDA CUT_DUAL quadrature."""
    import geometry
    dx=np.array([mesh.dx,mesh.dy,mesh.dz])
    shift=u/dx
    offset=np.floor(shift+[.5,.5,0.]).astype(int)
    f=shift-offset
    ix,iy,iz=np.indices(mesh.body)
    x=mesh.rx[ix]+u[...,0]
    y=mesh.ry[iy]+u[...,1]
    g=geometry.metric(x,y,mesh.D)[0].transpose(2,3,4,0,1).copy()
    def primitive(v):
        return np.where(v<=-1,0.,np.where(v<0,.5*(1+v)**2,np.where(v<1,1-.5*(1-v)**2,1.)))
    def weights(ind,N,a):
        left=np.where(ind==0,0.,-.5)
        right=np.where(ind==N-1,0.,.5)
        return [(primitive(f[...,a]+right-i)-primitive(f[...,a]+left-i))/(right-left)
                for i in (-1,0,1)]
    wx,wy=weights(ix,mesh.mx,0),weights(iy,mesh.my,1)
    wz=[]
    for i in (-1,0,1,2):
        r=np.abs(f[...,2]-i)
        wz.append(np.where(r<1,1+r*r*(1.5*r-2.5),-.5*(r-1)*(2-r)**2))
    xx=ix+mesh.ox+offset[...,0]-1
    yy=iy+mesh.oy+offset[...,1]-1
    zz=iz+offset[...,2]-1
    delta=np.zeros((*mesh.body,10))
    for i,j,k in product(range(3),range(3),range(4)):
        a=field[:10,xx+i,yy+j,(zz+k)%mesh.c.nz]
        delta+=np.moveaxis(a,0,-1)*(wx[i]*wy[j]*wz[k])[...,None]
    a,b=np.triu_indices(4)
    g[...,a,b]+=delta
    g[...,b,a]=g[...,a,b]
    return g


def checkpoint(path):
    from io_nr import load_checkpoint
    from solver import Mesh,Config,materials
    step,info,state=load_checkpoint(path)
    q=Mesh(Config(**info['config'])).adapt(*info['axes_xy'])
    tab=materials(q.rx,q.ry,q.D,q.dx,q.dy)
    scale=np.stack([np.ones_like(tab[0]),tab[0],tab[1]],axis=-1)[:,:,None,:]
    dx=np.array([q.dx,q.dy,q.dz])
    grid=np.indices(q.body)
    minimum,maximum,rmin,peak=1.,0.,np.inf,0.
    count=faces=0
    maxdev=0.
    for phase,sign in enumerate((1.,-1.)):
        mat=state['material'][:,phase].transpose(1,2,3,0)
        u,v=mat[...,:3],mat[...,3:]
        g=sample_metric(q,state['metric'],u)
        # B=Q^-1 [-v,I] g^-1 [-v,I]^T Q^-T
        D=np.concatenate((-v[...,None],np.broadcast_to(I,(*q.body,3,3))),axis=-1)
        H=D@np.linalg.inv(g)@D.swapaxes(-1,-2)
        R=(tab[2:5]/tab[5]).transpose(1,2,0)
        C=(3+sign*R)[...,None]*I
        for signs in product((-1,1),repeat=3):
            ok=np.ones(q.body,bool)
            for a in (0,1):ok&=grid[a]!=(0 if signs[a]<0 else q.body[a]-1)
            Q=I+np.stack([(np.roll(u,-s,axis=a)-u)*s/dx[a] for a,s in enumerate(signs)],axis=-1)
            Q=(Q/scale[...,None,:])[ok]
            assert np.all(np.linalg.det(Q)>0.)
            inv=np.linalg.inv(Q)
            B=inv@H[ok]@inv.swapaxes(-1,-2)
            assert (np.linalg.eigvalsh(B)[:,0]>0).all()
            x,y=grid[0][ok],grid[1][ok]
            A=C[x,y]
            low,high=speeds(B,A)
            minimum=min(minimum,low.min())
            maximum=max(maximum,high.max())
            maxdev=max(maxdev,np.linalg.norm(B-I,axis=(1,2)).max())
            count+=len(low)
            fx=(x==0)|(x==q.mx-1)
            fy=(y==0)|(y==q.my-1)
            for axis,mask in enumerate((fx & ~fy,fy & ~fx)):
                r,tr=surface_check(B[mask],A[mask],axis)
                rmin=min(rmin,r.min())
                peak=max(peak,tr.max())
                faces+=len(r)
    assert 0<minimum<=maximum<1
    return dict(step=step,tau=step*q.dt,local_gradients=count,noncorner_face_gradients=faces,
                peak_strain=maxdev,min_speed=np.sqrt(minimum),max_speed=np.sqrt(maximum),
                min_projected_face_ratio=rmin,max_unprojected_traction_over_w=peak)


def surface_counterexample():
    # x=0 in local depth coordinates, normalized tangential wavenumber one.
    # U,W are the i*horizontal and vertical amplitudes, respectively.
    f=Fraction
    s,p,m=f(12),f(24,17),f(384,17)
    modes=[(f(1),f(19,15),-f(19,15)),(f(7,17),-f(68,105),f(34,15))]
    energy=-2*s*sum(a[1] for a in modes)*sum(a[2] for a in modes)
    for (r,u,w),(t,v,b) in product(modes,repeat=2):
        energy+=((1+r*t)*(s*u*v+p*w*b)+m*(r*w+u)*(t*b+v))/(r+t)
    assert energy==-f(43,357)*s
    def impedance(s,t,p,m,x):
        # x is the squared first component of the unit tangential wave vector.
        a=1+m*(x/s+(1-x)/t)
        return p-(x*s+(1-x)*t)+4*m/(a+np.sqrt(a*(1+m/p)))
    assert abs(impedance(12,12,24/17,384/17,.5)-float(energy))<1.e-13
    # Equal tangential length ratios, zero normal traction on a W=0 face.
    def threshold(length):
        q=(1+length**4)/2
        return impedance(q,q,2*q-1,1,.5)
    bracket=[.5443047372,.5443047374]
    assert threshold(bracket[0])<0<threshold(bracket[1])
    # J=1, so every trace-plus-volume law with the same reference jet agrees.
    a=100.
    b=(2/a)/(a-1+np.sqrt((a-1)**2+4/a))
    c=a+b-1
    assert abs(a*b*c-1)<1.e-14
    Z=impedance(3*a,3*b,3*c,3.,.995)
    assert Z<0
    return dict(exact_energy=str(energy),equibiaxial_threshold=bracket,
                volume_preserving_B=[a,b,c],volume_preserving_impedance=Z)


def independent_hessian():
    # Re-differentiate h_old + correction written as the original 12J
    # dust plus the new AM-GM potential. Compare against the acoustic symbol.
    rng=np.random.default_rng(546)
    peak=0.
    for _ in range(64):
        F=np.eye(3)+.15*rng.normal(size=(3,3))
        assert np.linalg.det(F)>0
        C=3*I+np.diag(rng.uniform(-.90,.90,3))
        x=rng.normal(size=3)
        d=rng.normal(size=3)
        d/=np.linalg.norm(d)
        omega=rng.uniform(-1.4,1.4)
        J=np.linalg.det(F)
        v=np.linalg.solve(F.T,d)
        A=C+3*J**2*np.outer(v,v)
        K=C+(6*J+3*J**2)*np.linalg.inv(F@F.T)
        expected=x@(A-omega**2*K)@x
        def derivative(t):
            t+=1.e-22j
            z=F+t*np.outer(x,d)
            b=z@z.T-t*t*omega**2*np.outer(x,x)
            j=np.sqrt(np.linalg.det(b))
            return (.5*np.trace((C-3*I)@b)+12*j+1.5*(np.trace(b)+j*j-4*j)).imag/1e-22
        h=1.e-4
        actual=(8*(derivative(h)-derivative(-h))-derivative(2*h)+derivative(-2*h))/(12*h)
        peak=max(peak,abs(actual-expected)/(1+abs(expected)))
    assert peak<1.e-8
    return peak


def main():
    def read(path):return json.loads((HERE/path).read_text(encoding='utf8'))
    sample=HERE/'sample_adaptive'
    rows=read('sound_limit.json')
    events=[dict(sx=16*r['r'],nz=r['nz'],**old_point(r['event'])) for r in rows]
    events.append(dict(sx=24,nz=24,**old_point(read('sample_adaptive/segment_000000000224/abort.json')['reason'])))
    out=dict(description='Post-evaluation at frozen OLD states only. No evolution under the new law.',
             old_events=events,initial=initial_check(),hessian_scaled_error=independent_hessian(),
             surface_examples=surface_counterexample(),old_checkpoints=[])
    print(out)
    for path in sorted(sample.glob('checkpoint_*.npz')):
        row=checkpoint(path)
        out['old_checkpoints'].append(row)
        print(row,flush=True)
    (HERE/'causal_math.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':main()
