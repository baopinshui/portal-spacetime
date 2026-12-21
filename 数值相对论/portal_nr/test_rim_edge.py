"""Stress transfer up to the transition from regular to graded vacuum."""
import numpy as np
import pytest
import adaptive, ale
from solver import Config, Solver


def test_last_regular_dual_area():
    c=Config(sx=12,sy=14,nz=12,amp=0.,dt=.002)
    q=adaptive.build(c,adaptive.Policy(epoch=8),rim_planes=8)

    def axis(ref,h,gap):
        # Four regular guard intervals followed by two graded intervals.
        tail=ref[-1]+h*np.array([1.,2.,3.,4.,4.+gap,4.+2*gap])
        mid=.5*(ref[0]+ref[1])
        return np.sort(np.r_[-tail[::-1],ref,tail,mid,-mid])

    q.adapt(axis(q.rx,q.dx,1.5),axis(q.ry,q.dy,1.25))
    s=Solver(c,mesh=q,cut=True,causal=True,warn_surface=True)
    m=s.M.get()
    # Opposite translations reach both ends on each axis. The outer face
    # remains in the last admissible bin, 0.625 original intervals inwards.
    for i,h in enumerate((q.dx,q.dy)):
        m[i,0]=3.375*h
        m[i,1]=-3.375*h
    s.M.set(m)
    s._matter(0.)
    s._check('stress at grading transition')
    t=s.T.get()
    for i,j in enumerate(q.info['rim']['limits']):
        assert j==2
        for k in (j,-1-j):
            assert np.max(abs(np.take(t,k,axis=i+1)))>1.e-5
    area=np.gradient(q.x)[:,None,None]*np.gradient(q.y)[None,:,None]/(q.dx*q.dy)
    values=s.buf[30:40].get()
    err=(t*area).sum((1,2,3))-values.sum((1,2,3,4))
    assert abs(err).max()<2.e-13*abs(values).sum((1,2,3,4)).max()


def test_ale_moving_dual_support():
    a=np.r_[-6.25,-5.,-4.,np.arange(-3.,3.5,.5),4.,5.,6.25]
    w=np.empty(len(a))
    for lo,hi in ((-2.75,2.125),(2.125,-2.75),(.25,.25),(0.,0.),(-5.,-5.),(5.,5.)):
        j,n=ale._rim_axis(a,1,1.,2,5,0.,lo,hi,w)
        if lo!=hi:assert n>5
        assert w[:n].min()>=0.
        np.testing.assert_allclose(w[:n].sum(),1.,atol=1.e-15,rtol=0.)
        np.testing.assert_allclose(w[:n]@a[j:j+n],.5*(lo+hi),atol=1.e-15,rtol=0.)
    for lo,hi in ((-5.01,.5),(.5,5.01),(6.,6.)):
        with pytest.raises(ValueError,match='refined metric patch'):
            ale._rim_axis(a,1,1.,2,5,0.,lo,hi,w)


@pytest.mark.parametrize('stretch',[.7,.75,.8,.9,1.2,1.3])
def test_uniform_strain_has_no_grid_ripple(stretch):
    # Unit mass at each label. A uniform stretch must give constant density
    # 1/stretch everywhere in the bulk, even across a resolution change.
    a=np.r_[np.arange(-13.,-3.),np.arange(-3.,3.5,.5),np.arange(4.,14.)]
    w=np.empty(len(a))
    total=np.zeros_like(a)
    for i in range(17):
        j,n=ale._rim_axis(a,0,1.,i,17,(i-8)*(stretch-1.),-.5*stretch,.5*stretch,w)
        total[j:j+n]+=w[:n]
    interior=abs(a)<=4.
    np.testing.assert_allclose((total/np.gradient(a))[interior],1./stretch,
                               rtol=0.,atol=2.e-15)


def test_moving_ends_euler_lagrange():
    """Compare the GPU acceleration with variations of the independent ALE action.

    Varying all displacements probes the neighbor force. Following the
    accelerated trajectories independently probes both endpoint velocities.
    """
    c=Config(sx=12,sy=14,nz=12,amp=0.,dt=.002)
    q=adaptive.build(c,adaptive.Policy(epoch=8),rim_planes=32)
    def split(axis,r):
        return np.sort(np.r_[axis,.5*(r[1:]+r[:-1])])
    q.adapt(split(q.x,q.rx),split(q.y,q.ry))
    q.info['ale_axes']=[(r+.012*np.cos(r)).tolist() for r in (q.rx,q.ry)]
    axes=ale.labels(q)
    coef=ale.coefficients(q)
    s=Solver(c,mesh=q,cut=True,causal=True,warn_surface=True)
    rng=np.random.default_rng(8032)
    u=rng.uniform(-.004,.004,s.U.shape)
    m=s.M.get()
    m[0]=q.dx*(.19+rng.uniform(-.02,.02,m[0].shape))
    m[0,:,6:]+=.90*q.dx  # stretch one edge past the usual three bins
    m[1]=q.dy*(-.24+rng.uniform(-.02,.02,m[1].shape))
    m[2]=q.dz*.015
    m[3:]=rng.uniform(-.045,.045,m[3:].shape)
    s.M.set(m)
    s.U.set(u)
    s._matter(0.)
    s._check('moving dual variation')
    acc=s.Macc[3:].get()/s.dt
    rest=s.restF.get()[...,None]
    direction=rng.uniform(-1.,1.,acc.shape)
    ij=np.triu_indices(3)

    def terms(state,field,phase):
        # Legendre variables from CPU quadrature, without the GPU force
        # or its hat derivatives. Each row corresponds to one material point.
        cache,_=ale._phase(q,field,state,axes,coef,phase,(np.zeros(q.mx-1),np.zeros(q.my-1)))
        def matrix_times(start,v):
            a=np.empty((q.mn,3,3))
            a[:,ij[0],ij[1]]=a[:,ij[1],ij[0]]=cache[:,start:start+6]
            return np.einsum('ijk,ik->ij',a,v)
        v=state[3:,phase].reshape(3,-1).T+cache[:,12:15]
        gv=matrix_times(0,v)
        kv=matrix_times(6,v)
        clock=cache[:,15]-(gv*v).sum(1)
        lag=-cache[:,19]*(cache[:,16]*np.sqrt(clock)
                          +.5*(cache[:,17]*clock+cache[:,18]-(kv*v).sum(1)))
        momentum=cache[:,19,None]*(gv*(cache[:,16]/np.sqrt(clock)+cache[:,17])[:,None]+kv)
        return lag,momentum.T.reshape((3,*q.body))

    def residual(e,phase):
        varied=m.copy()
        varied[:3]+=e*direction
        lag=terms(varied,u,phase)[0]
        actual=m.copy()
        actual[:3]+=e*m[3:]
        actual[3:]+=e*acc
        moving=u.copy()
        moving[:10]+=e*u[10:]
        momentum=terms(actual,moving,phase)[1]
        return lag-(momentum*direction[:,phase]).sum(0).ravel()

    h=1.e-5
    for phase in (0,1):
        def diff(e):
            return (residual(e,phase)-residual(-e,phase))/(2*e)
        # The stored force compensates the static quadrature defect.
        d=(4.*diff(h)-diff(2*h))/3.
        defect=d.sum()-(rest[:,phase]*direction[:,phase]).sum()
        assert abs(defect)<2.e-10*abs(d).sum()
