"""Nested deep rim coordinates. None of these tests reserves a production grid."""
from dataclasses import asdict,replace
import json
import numpy as np
import pytest

if __package__:
    from . import impact_mesh as grid,impact_expand as ex,impact_rezone as rz
    from . import impact_elastic_sequence as seq,impact_elastic_trial as trial
else:
    import impact_mesh as grid,impact_expand as ex,impact_rezone as rz
    import impact_elastic_sequence as seq,impact_elastic_trial as trial


def _seed():
    p=trial.Throat()
    m=replace(seq.grid(.0003,first_fraction=.5),wave_halo=True,thermal_buffer=.0016)
    return p,grid.grade_tail(ex.plan(p,m,.00006),.25,4.)


def test_frozen_origin_and_validation():
    p,m=_seed()
    for e in (0.,-1.,1.,np.inf,np.nan):
        with pytest.raises(ValueError):replace(m,meridian_floor=e)
    with pytest.raises(ValueError):grid.Mesh(meridian_floor=.25)
    with pytest.raises(ValueError):replace(m,meridian_floor=.25,meridian_start=np.nan)
    b=replace(m,meridian_floor=.25)
    assert b.meridian_start==m.reach(m.layers)
    deep=ex.plan(p,b,.001)
    for new in (deep,rz.split(deep),rz.target(deep,deep.layers*2,.05)):
        assert new.meridian_start==b.meridian_start
        assert grid.Mesh(**json.loads(json.dumps(asdict(new))))==new
        q=np.arange(-deep.wall,deep.positive+1)*m.pitch
        for a,c in zip(grid.meridian(deep,p,q,.007),grid.meridian(new,p,q,.007)):
            np.testing.assert_array_equal(a,c)


@pytest.mark.parametrize('power,inclination',[(1.,np.arctan(5./3.)),(.85,.77),(1.25,.58)])
def test_axis_bounds_hats_and_derivatives(power,inclination):
    p,m=_seed()
    m=replace(m,layers=m.layers+27,wall=m.wall+29,positive=31,radial_power=power,
              inclination=inclination)
    b=replace(m,meridian_floor=.25)
    q=np.arange(-m.wall,m.positive+1)[:,None]*m.pitch
    u=np.linspace(0.,m.reach(m.layers),151)[None,:]
    a=m.slope(p)
    P,D,J=grid.meridian(b,p,q,u)
    P0,D0,J0=grid.meridian(m,p,q,u)
    assert np.all(J>0.)
    np.testing.assert_allclose(np.minimum(P/a,D),np.broadcast_to(u,P.shape),atol=1.e-16)
    assert np.all((P<=P0)&(D<=D0))
    assert np.any(P<P0) and np.any(D<D0)
    def check(lo,hi):
        assert (lo>=(b.meridian_floor-1.e-12)*hi).all()
        assert (lo<=(1.+1.e-12)*hi).all()
    for y,z in ((P,P0),(D,D0)):check(np.diff(y,axis=1),np.diff(z,axis=1))
    width=np.diff(P-a*D,axis=0)
    check(width,np.diff(P0-a*D0,axis=0))
    np.testing.assert_allclose(J*m.pitch,np.vstack((width[0],.5*(width[1:]+width[:-1]),width[-1])),
                               atol=2.e-16,rtol=1.e-13)
    for f in (.113,.5,.811):
        x,y,z=grid.meridian(b,p,q[:-1]+f*m.pitch,u)
        np.testing.assert_allclose(x,P[:-1]+f*np.diff(P,axis=0),atol=1.e-16,rtol=1.e-13)
        np.testing.assert_allclose(y,D[:-1]+f*np.diff(D,axis=0),atol=1.e-16,rtol=1.e-13)
        np.testing.assert_allclose(z*m.pitch,width,atol=2.e-16,rtol=1.e-13)


def test_certified_box_contains_all_rim_vertices():
    p,m=_seed()
    b=replace(m,meridian_floor=.25)
    # Metadata only. No large field or volume is built here.
    budget=2**38
    with pytest.raises(ValueError,match='spacelike'):ex.plan(p,m,.017,max_bytes=budget)
    end=.020
    b=ex.plan(p,b,end,max_bytes=budget)
    lo,hi,_=ex._footprint(p,b,0.,end)
    q=np.arange(-b.wall,b.positive+1)[:,None]*b.pitch
    u=b.reach(np.arange(b.layers+1))[None,:]
    P,D,J=grid.meridian(b,p,q,u)
    assert np.min(J)>0.
    # The closest vertex to y=0 is displaced by half the alternating stagger.
    y=(np.array([0.,b.negative])+.5*b.stagger)*b.tangent
    positions=grid.positions(p,1.,P[...,None],y,D[...,None])[0]
    np.testing.assert_allclose(np.max(abs(positions),axis=(0,1,2)),hi,atol=2.e-16,rtol=1.e-14)
    np.testing.assert_array_equal(-lo,hi)


def test_thermal_growth_twice_and_affine_pullback():
    p,m=_seed()
    b=replace(m,meridian_floor=.25)
    c=ex.solver.Collision(p,b,compatible=True,bonds=True,mixed=True,commuting=True,
                           thermal=True,heat_length=.0004)
    straight=grid.Volume(p,m)
    for name in ('x','xface','q0','g0','hat','w','vol','p0','force0'):
        np.testing.assert_array_equal(getattr(straight,name),getattr(c.material,name))
    del straight
    rng=np.random.default_rng(952)
    for end in (.00032,.00072):
        for k in (3,7,8,9):c.state[k][:]=rng.random(c.state[k].shape)*1.e-10
        new=ex.grow(c,end)
        assert new.mesh==ex.plan(p,b,end) and new.mesh.layers>c.mesh.layers
        assert ex.enclosure.certificate(new,end)['valid']
        i,j=new.mesh.wall-c.mesh.wall,new.mesh.negative-c.mesh.negative
        _,_,M,N,K=c.mesh.shape
        box=(slice(None),slice(i,i+M),slice(j,j+N),slice(K))
        for name in ('x','w','p0','q0','g0'):
            sl=(slice(None),)+box if name=='p0' else box
            np.testing.assert_array_equal(getattr(c.material,name),getattr(new.material,name)[sl])
        for k in (3,7,8,9):
            def amount(state):
                vol=state.material.vol
                if k in (7,9):vol=vol[...,0]
                return state.state[k]*(vol[...,None] if k in (3,7) else vol)
            sl=(slice(None),)+(box if k in (3,8) else box[:-1])
            np.testing.assert_allclose(amount(new)[sl],amount(c),rtol=4.e-15,atol=0.)
            assert np.count_nonzero(new.state[k])==np.count_nonzero(c.state[k])
        c=new
    v=c.material
    assert np.min(v.vol)>0. and np.min(v.w)>0.
    B=np.array([[.01,0.,-.02],[.02,.01,0.],[0.,.03,.01]])
    U=np.broadcast_to(v.x@B.T,v.p0.shape)
    F=np.broadcast_to(v.xface@B.T,v.mesh.surface+(3,))
    np.testing.assert_allclose(v.gradient(U,F),np.broadcast_to(B@v.q0,U.shape+(3,)),atol=2.e-12)


def test_hot_trace_agrees_on_a_bent_and_a_straight_grid():
    p,m=_seed()
    def short(mesh):
        # The deep layers already bend. The two-step disturbance is still
        # inside the common fine prefix, on a fixed incident background.
        v=grid.Volume(p,ex.plan(p,mesh,.00072))
        v.gather=trial._incoming
        y=trial.law.seed(v,True)
        r=trial.law.stage(v,0.,y,np.zeros(3),None)[2]
        impulse=np.zeros(2)
        for t in (0.,1.e-6):
            y,row=trial.law.advance(v,t,y,np.zeros(3),None,t+1.e-6,.1,heat_length=.0004)
            assert row['gap']>-1.e-15 and row['error']<1.e-12
            impulse+=row['J']
        heat=trial.law.stored(v,y)
        assert (heat>0.).all()
        return np.r_[r,impulse,heat]
    np.testing.assert_allclose(short(m),short(replace(m,meridian_floor=.25)),rtol=1.e-12,atol=0.)
