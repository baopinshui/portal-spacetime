"""Independent checks of hot matter, sliding support and gravity transfer."""
from types import SimpleNamespace
import numpy as np
import pytest
from numpy.testing import assert_allclose,assert_array_equal

if __package__:
    from . import impact_material as mat,impact_dynamic as dyn,impact_projection as proj
    from . import impact_elastic_trace as e,impact_bridge_coupled as cs
else:
    import impact_material as mat,impact_dynamic as dyn,impact_projection as proj
    import impact_elastic_trace as e,impact_bridge_coupled as cs


@pytest.mark.parametrize('sign',[1.,-1.])
def test_variation(sign):
    g=np.array([[-1.1,.13,0.,.04],[.13,1.,.11,0.],[0.,.11,.9,.02],[.04,0.,.02,1.2]])
    q=np.array([[1.,.13,0.],[-.1,.8,.2],[.3,0.,.9]])
    v=np.array([.13,-.22,.43])
    args=(.72,np.array([.15,-.1,.05]),sign)
    V=np.r_[1.,v]
    h=np.sqrt(-V@g@V)
    cold=mat.evaluate(g,q,v,*args)
    z=mat.evaluate(g,q,v,*args,heat=0.)
    for a,b in zip(cold,z):assert_array_equal(a,b)
    b=mat.evaluate(g,q,v,*args,heat=.7)
    assert_allclose(b.L-cold.L,-sign*.7*h,atol=2.e-15)
    assert_array_equal(cold.dQ,b.dQ)
    assert_allclose(b.p-cold.p,sign*.7*(g@V)[1:]/h,atol=2.e-15)
    assert_allclose(2*(b.dg-cold.dg),sign*.7*np.outer(V,V)/h,atol=4.e-15)
    assert_allclose(mat.velocity(g,q,b.p,*args,heat=.7),v,atol=2.e-15)
    d=np.arange(16).reshape(4,4)*.01
    d=d+d.T
    def L(t):return mat.evaluate(g+t*d,q,v+t*v,*args,heat=.7).L
    assert_allclose((L(1.e-5)-L(-1.e-5))/2.e-5,b.p@v+(b.dg*d).sum(),rtol=1.e-8)
    for bad in (np.nan,-1.,np.inf):
        with pytest.raises(ValueError):mat.mass_terms(g,q,*args,heat=bad)


def test_pressure_orientation_at_fold_and_release():
    # The two edges rest against one another after folding through the
    # incident normal. Resetting to +z here would admit penetration.
    x=np.array([[-1.,0.,0.],[1.,0.,0.],[0.,-1.,0.],[0.,1.,0.]])
    v=np.array([[0.,0.,-.1]]*2+[[0.,0.,.1]]*2)
    pair=np.array([[0,1,2,3,2]])
    mesh=SimpleNamespace(surface=(2,2,1,2),wall=0,negative=1)
    keys,hist=e._memory(mesh,pair,[])
    hist[0,2]=-1.
    active=e._carry(keys,hist,pair,x)
    assert active and not e._carry(keys,hist,pair,x-.1*v)
    expanded=SimpleNamespace(surface=(2,2,2,4),wall=1,negative=2)
    _,saved=e._memory(expanded,np.array([[5,6,13,14,2]]),active)
    assert_array_equal(saved,hist)
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(4,4,4)).copy()
    mass=mat.mass_terms(g,g[:,1:,1:],np.ones(4),np.zeros((4,3)),np.ones(4))
    P=mat.momentum(g,v,*mass)
    stats=np.zeros(4,np.int64)
    gain=np.zeros(4)
    dx,J,events,_,_=e._flight(x.copy(),v.copy(),1.,pair,np.array([0.,0.,1.]),
                          P,g,*mass,np.ones(4),gain,saved,stats)
    assert_array_equal(stats,[1,1,0,0])
    assert len(events)==1 and np.all(gain>0.)
    assert_allclose(dx,0.,atol=2.e-14)
    assert_allclose(J.sum(0),0.,atol=2.e-14)


def test_wave_bond_moment_and_parent_clock():
    field=np.zeros((13,13,13,4,4))
    c=SimpleNamespace(mesh=SimpleNamespace(dx=1.,normal_inertia=True,tangent=True),
                      pair=SimpleNamespace(h=.5),xyz=field[...,0,:3],state=(field,),
                      origin=np.zeros(3),scatter=proj.scatter,config={'commuting':True})
    x=np.array([[4.1,5.2,6.3]])
    y=np.array([[7.4,5.2,6.3]])
    J=np.array([[.003,0.,0.]])
    stress=dyn.wave_stress(c,.5,[(x,y,J)])
    assert_allclose(.5*stress.sum(axis=(0,1,2)),-J.T@(y-x)/.25,atol=1.e-15)
    assert_array_equal(stress,stress.swapaxes(-2,-1))
    c.last_impacts=([dict(events=np.empty((0,25)),event_forces=np.empty((0,4,3)))],[])
    c.last_wave=stress
    disk=SimpleNamespace(G=np.broadcast_to(np.diag([-1.,1.,1.,1.]),field.shape),
                         state=(field.copy(),field.copy()),deposit=lambda c,S:S)
    cs._impacts(SimpleNamespace(s=.25),c,0.,.5,True,disk)
    u,v=disk.state
    assert v.any()
    assert_allclose(u+.25*v,0.,atol=1.e-17)


def test_same_instant_support_only_deposited_once():
    x=np.zeros((2,25))
    x[:,4:8]=[-.5,-.5,.5,.5]
    x[:,13:]=6.
    centers=np.full((2,4,3),6.)
    centers[:,:2,0]=4.7
    centers[:,2:,0]=7.1
    f=np.zeros_like(centers)
    f[...,0]=x[:,4:8]
    f[1,:,1]=.1*x[1,4:8]
    a=dict(events=x,event_centers=centers,event_forces=f)
    b=dict(a,contact_counts=[1,0,1,0])
    assert len(e.grouped_forces(b)[0])==1
    c=SimpleNamespace(mesh=SimpleNamespace(dx=1.),xyz=np.empty((12,12,12,3)),
                      origin=np.zeros(3),scatter=proj.scatter,config={'commuting':True},
                      pair=SimpleNamespace(h=1.))
    raw=e.impulse_flux(c,0.,None,1.,[a])
    assert_allclose(e.impulse_flux(c,0.,None,1.,[b]),raw,atol=2.e-15)
    x[1,12]=1.e-15
    assert len(e.grouped_forces(b)[0])==2


def test_both_approaches_at_endpoint_are_resolved():
    x=np.array([[-1.,-1.,.25],[2.,-1.,.25],[-1.,2.,.25],[0.,0.,-.25]])
    v=np.array([[0.,0.,-.25]]*3+[[0.,0.,.25]])
    x=np.vstack((x,x+[4.,0.,0.]))
    v=np.vstack((v,v))
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(8,4,4)).copy()
    mass=mat.mass_terms(g,g[:,1:,1:],np.ones(8),np.zeros((8,3)),np.ones(8))
    P=mat.momentum(g,v,*mass)
    earned=np.zeros(8)
    items=np.array([[0,1,2,3,0],[4,5,6,7,0]])
    _,_,records,_,_=e._flight(x,v,1.,items,np.array([0.,0.,1.]),
                                   P,g,*mass,np.ones(8),earned)
    assert len(records)==2 and (records[:,12]==1.).all()
    assert_array_equal(earned[:4],earned[4:])
    assert (earned>0.).all()


def test_almost_parallel_crossing_distance():
    tri=np.array([[0,1,2]])
    edges=np.array([[3,4]])
    x=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],
                [-.1,.33,1.e-8],[.1,.33,-1.e-8+2.e-15]])
    # An extension point far outside the triangle lies 1e-8 from
    # its plane. Separating the two actual edges requires only 1e-15.
    assert e._cross_depth(x,tri,edges,0,0)==pytest.approx(1.e-15,abs=1.e-22)
