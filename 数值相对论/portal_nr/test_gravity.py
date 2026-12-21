"""Compare GPU accelerations to a direct, unsimplified reduced Ricci tensor.

Run with offline-rim/.venv/Scripts/python.exe. Test every 3D interior
stencil, including the wrapped azimuth, material interfaces and collars.
Use random stress-density data to exercise the gravity kernel independently
of the elasticity solver. This is an algebra check on one stencil, not a
test of constraint propagation or of the finite outer boundary condition.
"""

import numpy as np
import pytest
import slicing
import geometry
import gravity


NX,NY,NZ = 23,19,7
D = 2*np.pi/.18
DX,DY,DZ = np.pi/16,np.pi/12,2*np.pi*D/NZ
XS,YS = (np.arange(NX)-NX//2)*DX,(np.arange(NY)-NY//2)*DY
POINTS = np.where(np.ones((NX-2,NY-2,NZ),bool))
PTS = (POINTS[0]+1,POINTS[1]+1,POINTS[2])
I,J = np.triu_indices(4)


def _mat(q):
    v = np.empty((q.shape[1],4,4))
    v[:,I,J] = v[:,J,I] = q.T
    return v


def _reference():
    # Derive the reference at interior points from geometry.metric directly,
    # independently of the coefficient names/packing in gravity.background.
    a,b,c = PTS
    gamma,grad = geometry.metric(XS[:,None],YS[None,:],D)
    g = gamma[:,:,a,b].transpose(2,0,1)
    p = np.zeros((a.size,4,4,4))
    q = np.zeros((a.size,4,4,4,4))
    p[:,1:3] = grad[:,:,:,a,b].transpose(3,0,1,2)
    for i,(h,u,v) in enumerate(((DX,1,0),(DY,0,1)),1):
        diff = grad[:,:,:,a+u,b+v] - grad[:,:,:,a-u,b-v]
        q[:,i,1:3] = diff.transpose(3,0,1,2)/(2*h)
    q = .5*(q+q.swapaxes(1,2))
    x,y = XS[a],YS[b]
    C,Z = np.cos(x),np.cos(y)
    Jx = C/(np.pi/2-C)
    t = C*Z/(D+(np.pi/2-C)*Z)
    T = np.zeros_like(g)
    T[:,0,0] = Jx*t-Jx-t
    T[:,1,1] = -Jx*t
    T[:,2,2] = g[:,2,2]*t
    T[:,3,3] = g[:,3,3]*Jx
    T[(abs(x)>np.pi/2)|(abs(y)>np.pi/2)] = 0.
    return g,p,q,T


def _perturb(frame):
    # Leave the unknown second time derivative at zero.
    a,b,c = PTS
    center = frame[:,a,b,c]
    p = np.zeros((a.size,4,4,4))
    q = np.zeros((a.size,4,4,4,4))
    p[:,0] = _mat(center[10:])
    for i,h in enumerate((DX,DY,DZ),1):
        plus,minus = (np.roll(frame,s,i)[:,a,b,c] for s in (-1,1))
        d = (plus-minus)/(2*h)
        p[:,i] = _mat(d[:10])
        q[:,0,i] = q[:,i,0] = _mat(d[10:])
        q[:,i,i] = _mat((plus[:10]-2*center[:10]+minus[:10])/(h*h))
        for j,l in enumerate((DX,DY,DZ),1):
            if j>=i:
                break
            cross = sum(s*t*np.roll(frame[:10],(s,t),(i,j))[:,a,b,c]
                        for s in (-1,1) for t in (-1,1))
            q[:,i,j] = q[:,j,i] = _mat(cross/(4*h*l))
    return _mat(center[:10]),p,q


def _connection(g,p,q):
    # Gamma^a_bc, derivative_d Gamma^a_bc and Ricci_ij via direct contraction.
    def lower(v):
        return .5*(v.swapaxes(-3,-2)+np.moveaxis(v,-3,-1)-v)

    inv = np.linalg.inv(g)
    dinv = -(inv[:,None]@p@inv[:,None])
    L = lower(p)
    A = np.einsum('nab,nbcd->nacd',inv,L)
    dA = (np.einsum('nsab,nbcd->nsacd',dinv,L)
          +np.einsum('nab,nsbcd->nsacd',inv,lower(q)))
    ric = (np.einsum('naaij->nij',dA)-np.einsum('njaia->nij',dA)
           +np.einsum('naak,nkij->nij',A,A)-np.einsum('najk,nkai->nij',A,A))
    return inv,dinv,A,dA,ric


def _trace_reverse(g,inv,T):
    return T-.5*g*np.einsum('nij,nij->n',inv,T)[:,None,None]


def _residual(g,p,q,T,bg,damping,driver=None):
    inv,dinv,A,dA,R = _connection(g,p,q)
    A0,dA0,counterterm = bg
    # Compute d_d C^a directly, lower after covariant differentiation.
    C = np.einsum('nij,naij->na',inv,A-A0)
    dC = (np.einsum('ndij,naij->nda',dinv,A-A0)
          +np.einsum('nij,ndaij->nda',inv,dA-dA0))
    if driver:
        # Differentiate the raised source independently by complex step.
        def source(g,t,x,y):
            inv=np.linalg.inv(g)
            alpha=1/np.sqrt(-inv[:,0,0])
            def window(x):
                u=(np.where(x.real>=0,x,-x)-1.8)/.7
                return np.where(u.real<=0.,1.,np.where(u.real>=1.,0.,
                    1.-10*u**3+15*u**4-6*u**5))
            mu=(driver[0]+t*driver[1])*window(x)*window(y)
            F=-.5*g[:,0,:]/alpha[:,None]
            F[:,0]+=.5*np.sinh(2*np.log(alpha))-.5*alpha
            return (inv@(mu[:,None]*F)[:,:,None])[:,:,0]
        x,y=XS[PTS[0]],YS[PTS[1]]
        C+=source(g,0.,x,y)
        h=1.e-20j
        for i in range(4):
            dC[:,i]+=source(g+h*p[:,i],h*(i==0),x+h*(i==1),y+h*(i==2)).imag/h.imag
    cov = np.einsum('nab,ndb->nda',g,dC+np.einsum('nadb,nb->nda',A,C))
    constraint = np.einsum('nij,nj->ni',g,C)
    normal = np.zeros_like(C)
    normal[:,0] = -1./np.sqrt(-inv[:,0,0])
    drag = np.einsum('ni,nj->nij',normal,constraint)
    drag = drag+drag.swapaxes(1,2)-g*np.einsum('ni,ni->n',normal,C)[:,None,None]
    residual = (R-.5*(cov+cov.swapaxes(1,2))+.5*damping*drag
                -_trace_reverse(g,inv,T)-counterterm)
    return residual,np.linalg.norm(constraint,axis=1)


@pytest.mark.parametrize('driver',[None,(3.7,11.2)])
def test_accelerations(driver):
    from solver import cp
    table = gravity.background(XS,YS,D)
    if driver:table.update(slicing.table(XS,YS))
    hdr = f"""
    #define NX {NX}
    #define NY {NY}
    #define Z {NZ}
    #define GN (NX*NY*Z)
    #define DX {DX}
    #define DY {DY}
    #define DZ {DZ}
    """
    stage = cp.RawKernel(hdr+gravity.source(list(table)),'gravity')
    bg = cp.asarray(np.stack(list(table.values())))
    g0,p0,q0,T0 = _reference()
    inv0,_,A0,dA0,R0 = _connection(g0,p0,q0)
    ref = (A0,dA0,R0-_trace_reverse(g0,inv0,T0))
    vol = np.sqrt(-np.linalg.det(g0))
    a,b,c = PTS
    rng = np.random.default_rng(6128)
    u = rng.normal(0.,.006,(20,NX,NY,NZ))
    rho = rng.normal(0.,.021,(10,NX,NY,NZ))
    rs = rng.normal(0.,.1,(10,NX,NY))
    dt = .0073
    for tag,amp,kappa,coeff,check in [
        ('static',0.,.7,0.,1),('weak',1.,0.,0.,1),
        ('damped',1.,.7,-5./9,1),('no-output',1.,.7,-5./9,0)]:
        frame = u*amp
        increment = rho*amp
        stress = cp.asarray(increment+rs[...,None])
        seed = rng.normal(0.,.01,frame.shape)
        acc = cp.asarray(seed)
        monitor = cp.zeros((NX,NY,NZ))
        fail = cp.zeros(1,dtype=cp.int32)
        args = (bg,cp.asarray(frame),acc,stress,cp.asarray(rs),
                np.float64(dt),np.float64(coeff),np.float64(kappa),
                monitor,fail,*map(np.float64,driver or ()),np.int32(check))
        stage(((NX*NY*NZ+63)//64,),(64,),args)
        assert fail.get()[0]==0
        rhs = ((acc.get()-coeff*seed)/dt)[:,a,b,c]
        np.testing.assert_allclose(rhs[:10],frame[10:,a,b,c],atol=1e-14,rtol=0.)
        dg,dp,dq = _perturb(frame)
        g,p,q = g0+dg,p0+dp,q0+dq
        T = (vol[:,None,None]*T0+_mat(increment[:,a,b,c]))/np.sqrt(-np.linalg.det(g))[:,None,None]
        base,C = _residual(g,p,q,T,ref,kappa,driver)
        if check:
            np.testing.assert_allclose(_mat(stress.get()[:,a,b,c]),T,atol=1e-13,rtol=0.)
            np.testing.assert_allclose(monitor.get()[a,b,c],C,atol=1e-13,rtol=0.)
        else:
            np.testing.assert_array_equal(stress.get(),increment+rs[...,None])
        # First predict a from the wave principal symbol. Then plug actual
        # GPU values into the unsimplified curvature to check independently.
        expected = 2*base/np.linalg.inv(g)[:,0,0,None,None]
        q[:,0,0] = _mat(rhs[10:])
        result,_ = _residual(g,p,q,T,ref,kappa,driver)
        err = abs(q[:,0,0]-expected).max()
        print(tag,'max accel, accel error, direct equation residual',
              abs(q[:,0,0]).max(),err,abs(result).max(),flush=True)
        assert err<2e-12 and abs(result).max()<1e-12
        if not amp:
            assert abs(q[:,0,0]).max()<1e-12


if __name__=='__main__':
    test_accelerations(None)
    test_accelerations((3.7,11.2))
