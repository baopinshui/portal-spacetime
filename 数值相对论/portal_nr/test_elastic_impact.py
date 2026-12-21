"""CPU tests of the isolated nodal impact map in elastic_impact."""
import numpy as np
import pytest
from elastic_impact import Node,impact,portal_edge,portal_face,portal_corner


@pytest.mark.parametrize('sign',(-1,1))
def test_reference_quarter_cell(sign):
    from solver import materials
    from ale import _charges
    L=np.pi/2
    h=.3/L
    dx=dy=np.pi/64
    dz=2.*np.pi*2./128
    x=np.linspace(-L,L,65)
    ref=materials(x,x,2./h,dx,dy)[:,0,0]
    a=portal_corner(sign)
    np.testing.assert_allclose(np.r_[a.coeff,a.w],ref[2:6],rtol=5.e-14)
    np.testing.assert_allclose(a.volume,ref[6]*dx*dy*dz*h*h,rtol=1.e-14)
    # Independent ALE Legendre map in a common lab tetrad. At this corner
    # the three principal material directions are Z, -X and -Y.
    cache=np.zeros((1,20))
    c=cache[0]
    c[[0,3,5,15]]=1.
    invs=1./np.sqrt(.75)
    c[16]=6.*ref[5]
    c[17]=3.*ref[5]*invs
    k=(3.*ref[5]+sign*ref[2:5])/invs
    c[[6,9,11]]=k[1],k[2],k[0]*invs**2
    c[18]=c[6]+c[9]+c[11]
    c[19]=a.volume
    v=np.array([.013,-.041,.5])
    target=sign*_charges.py_func(v[:,None],cache,np.zeros(4))[0]
    np.testing.assert_allclose(np.r_[a.momentum(v),a.energy(v)],target,rtol=5.e-14)


@pytest.mark.parametrize('sign',(-1,1))
def test_unequal_triples_from_action(sign):
    Q=np.array([[[.85,.1,.07],[.1,1.08,.04],[.12,.15,1.08]],
                [[1.1,.04,0.],[-.1,1.04,.1],[.2,-.12,.94]]])
    weights=np.array([.7,.3])
    coeff=np.array([-.3,.4,.1])
    a=Node(sign,.8,coeff,.32,Q,weights)
    def lagrangian(v):
        ans=0.
        for X,f in zip(Q,weights):
            C=np.linalg.inv(X)
            B=C@(np.eye(3)-np.outer(v,v))@C.T
            J=np.sqrt(np.linalg.det(B))
            rho=2.4+sign*coeff
            ans-=sign*.32*np.linalg.det(X)*f*(.5*rho@np.diag(B)+.8*(6.*J+1.5*J**2))
        return ans
    v=np.array([.12,.24,-.52])
    p=a.momentum(v)
    steps=np.eye(3)*1.e-4
    derivative=[(lagrangian(v-2.*d)-8.*lagrangian(v-d)+8.*lagrangian(v+d)-lagrangian(v+2.*d))/1.2e-3 for d in steps]
    np.testing.assert_allclose(p,derivative,atol=2.e-11,rtol=0.)
    assert a.energy(v)==pytest.approx(p@v-lagrangian(v),abs=1.e-14)
    np.testing.assert_allclose(a.velocity(p),v,atol=2.e-15)


@pytest.mark.parametrize('sign',(-1,1))
def test_exact_normal_reflection_and_separating(sign):
    a=portal_corner(sign,phi=np.pi/3)
    b=portal_corner(sign,phi=2.*np.pi/3,side=1)
    result=impact(a,b,[0.,0.,.5],[0.,0.,-.5])
    assert result['iterations']==0
    np.testing.assert_array_equal(result['va'],[0.,0.,-.5])
    np.testing.assert_array_equal(result['vb'],[0.,0.,.5])
    assert result['impulse_a'][2]*sign<0.
    assert result['energy_error']==result['momentum_error']==result['tangent_error']==0.
    leaving=impact(a,b,result['va'],result['vb'])
    np.testing.assert_array_equal(leaving['impulse_a'],0.)
    np.testing.assert_array_equal(leaving['va'],result['va'])


@pytest.mark.parametrize('sign',(-1,1))
def test_inclination_tangential_and_inverse(sign):
    a=portal_edge(sign,.03,.3,az=np.pi/3)
    b=portal_edge(sign,.045,.25,az=2.*np.pi/3,side=1,volume=.8)
    v,u=np.array([.03,.04,.5]),np.array([-.01,.02,-.5])
    r=impact(a,b,v,u)
    assert r['closing_after']<0.
    np.testing.assert_allclose(a.momentum(r['va'])[:2],a.momentum(v)[:2],atol=3.e-14)
    assert np.linalg.norm(r['va'][:2]-v[:2])>1.e-6
    for key in ('energy_error','momentum_error','tangent_error','impulse_error'):
        assert r[key]<5.e-14
    reverse=impact(a,b,-r['va'],-r['vb'])
    np.testing.assert_allclose(reverse['va'],-v,atol=2.e-14)
    np.testing.assert_allclose(reverse['vb'],-u,atol=2.e-14)


def test_no_mass_floor():
    vi=(.012,-.01,.5)
    vj=(.01,.01,-.5)
    def result(scale):
        a=Node(-1,scale,np.array([.1,.2,.3])*scale)
        b=Node(-1,scale,np.array([.1,.2,.3])*scale,volume=.7)
        return impact(a,b,vi,vj)
    p=result(1.)
    for s in (1.e-10,1.e-80,1.e-225):
        q=result(s)
        np.testing.assert_allclose(q['va'],p['va'],atol=2.e-14)
        np.testing.assert_allclose(q['impulse_a']/s,p['impulse_a'],atol=1.e-13)
    with pytest.raises(ValueError,match='finite cell'):portal_edge(1,0.,0.)
    with pytest.raises(ValueError,match='opposite'):impact(portal_face(1),portal_face(-1),vi,vj)
    with pytest.raises(ValueError,match='subluminal'):impact(portal_face(1),portal_face(1),[0.,0.,1.],vj)


def test_oblique_approach():
    rng=np.random.default_rng(7301)
    for i in range(128):
        sign=(-1)**i
        n=rng.normal(size=3)
        n/=np.linalg.norm(n)
        a,b=[portal_edge(sign,.15*rng.random(),rng.random(),volume=10**rng.uniform(-2.,2.),
                         az=rng.normal(),side=s) for s in (-1,1)]
        v,u=[rng.normal(size=3) for _ in range(2)]
        v*=rng.uniform(.01,.93)/np.linalg.norm(v)
        u*=rng.uniform(.01,.93)/np.linalg.norm(u)
        if (v-u)@n<0.:n=-n
        result=impact(a,b,v,u,n)
        scale=max(a.mass,b.mass)
        assert result['closing_after']<0.
        assert np.dot(result['impulse_a'],n)*sign<0.
        assert max(result[k] for k in ('energy_error','momentum_error','tangent_error','impulse_error'))<3.e-13*scale
