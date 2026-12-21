"""Nested physical grading, wall quadrature and conservative growth."""
from dataclasses import asdict,replace
import json
import numpy as np
import pytest

if __package__:
    from . import impact_mesh as grid,impact_expand as ex,impact_rezone as rz
    from . import impact_elastic_sequence as seq,impact_elastic_trial as trial,launch_joint as launch
else:
    import impact_mesh as grid,impact_expand as ex,impact_rezone as rz
    import impact_elastic_sequence as seq,impact_elastic_trial as trial,launch_joint as launch


def _start(central=True):
    pair=trial.Throat() if central else grid.Pair()
    base=(replace(seq.grid(.0003,first_fraction=.5),wave_halo=True) if central
          else launch.outer_mesh(.0003,.5,.024))
    k=1. if central else pair.gamma
    first=ex.plan(pair,replace(base,thermal_buffer=.0016),k*.00006)
    return pair,first,k


@pytest.mark.parametrize('m',[grid.Mesh(grading=.09),_start()[1],_start(False)[1]])
def test_piecewise_linear_extension_and_inverse(m):
    assert grid.grade_tail(m,0.) is m
    for growth,cap in ((.25,4.),(.1,2.35),(.08,1.03)):
        seed=grid.grade_tail(m,growth,cap)
        assert grid.grade_tail(seed,growth,cap) is seed
        big=replace(seed,layers=m.layers+40,wall=m.wall+40 if m.wall else 0)
        assert grid.Mesh(**json.loads(json.dumps(asdict(big))))==big
        np.testing.assert_array_equal(big.widths[:m.layers],m.widths)
        i=np.arange(m.layers+1)
        np.testing.assert_array_equal(big.reach(i),m.reach(i))
        for n,reach,index,width in ((big.layers,big.reach,big.index,big.widths),
                                   (big.wall,big.wall_reach,big.wall_index,big.wall_widths)):
            if not n:continue
            j=np.linspace(0.,n+5.,4*(n+5)+1)
            np.testing.assert_allclose(index(reach(j)),j,rtol=1.e-14,atol=1.e-14)
            np.testing.assert_allclose(np.diff(reach(np.arange(n+1))),width,rtol=4.e-14,atol=0.)
        assert big.widths[-1]==pytest.approx(m.widths[-1]*cap)
        for bad in (-.1,1.1,np.inf,True):
            with pytest.raises(ValueError):grid.grade_tail(m,bad)


def test_wall_area_and_affine_patch():
    pair,m,_=_start()
    m=grid.grade_tail(m,.25,4.)
    m=replace(m,wall=m.wall+5,layers=m.layers+3,radial_scale=1.3,radial_power=.85)
    x=np.arange(-m.wall,m.positive+1)*m.pitch
    p,d,J=grid.meridian(m,pair,x,0.)
    section=p-m.slope(pair)*d
    width=np.diff(section)
    np.testing.assert_allclose(J*m.pitch,np.r_[width[0],.5*(width[1:]+width[:-1]),width[-1]],
                               rtol=2.e-14,atol=0.)
    assert m.pitch*(J.sum()-.5*(J[0]+J[-1]))==pytest.approx(
        m.radius(m.positive)+m.slope(pair)*m.wall_reach(m.wall),rel=1.e-14)
    v=grid.Volume(pair,m)
    B=np.array([[.01,0.,-.02],[.02,.01,0.],[0.,.03,.01]])
    u=np.broadcast_to(v.x@B.T,v.p0.shape)
    F=np.broadcast_to(v.xface@B.T,m.surface+(3,))
    np.testing.assert_allclose(v.gradient(u,F),np.broadcast_to(B@v.q0,u.shape+(3,)),atol=2.e-12)
    assert v.vol.min()>0.


@pytest.mark.parametrize('central',[False,True])
def test_frozen_prefix_conservation_and_growth(central):
    pair,m,k=_start(central)
    z=grid.grade_tail(m,.25,4.)
    old=ex.solver.Collision(pair,z,compatible=True,bonds=True,mixed=True,commuting=True,
                           thermal=True,heat_length=.0004)
    original=grid.Volume(pair,m)
    for key in ('x','xface','q0','vol','nodes'):
        np.testing.assert_array_equal(getattr(old.material,key),getattr(original,key))
    del original
    rng=np.random.default_rng(375)
    for i in (3,7,8,9):
        old.state[i][:]=rng.random(old.state[i].shape)*1.e-10
    end=k*.001
    new=ex.grow(old,end)
    assert ex.enclosure.certificate(new,end)['valid']
    assert new.mesh.layers>old.mesh.layers
    assert new.mesh==ex.plan(pair,z,end)
    i=new.mesh.wall-z.wall
    j=new.mesh.negative-z.negative
    _,_,P,Q,N=z.shape
    box=(slice(None),slice(i,i+P),slice(j,j+Q),slice(N))
    for key in ('x','q0','g0','w','p0'):
        a=getattr(old.material,key)
        b=getattr(new.material,key)
        np.testing.assert_array_equal(a,b[(slice(None),)+box if key=='p0' else box])
    for idx in (3,7,8,9):
        def amount(c):
            w=c.material.vol if idx in (3,8) else c.material.vol[...,0]
            return c.state[idx]*(w[...,None] if idx in (3,7) else w)
        part=box if idx in (3,8) else box[:-1]
        np.testing.assert_allclose(amount(new)[(slice(None),)+part],amount(old),rtol=3.e-15,atol=0.)
        assert np.count_nonzero(new.state[idx])==np.count_nonzero(old.state[idx])
    more=ex.plan(pair,z,k*.002)
    assert more.shape[-1]<ex.plan(pair,m,k*.002).shape[-1]
    if central:
        assert more.wall<ex.plan(pair,m,k*.002).wall
        assert more.wall_reach(more.wall)>=k*.002*pair.gamma*(1.+pair.v)+z.thermal_buffer+7*z.wall_pitch


def test_rezoning_preserves_fitted_wall_and_growth_cap():
    pair,m,k=_start()
    base=ex.plan(pair,grid.grade_tail(m,.25,4.),k*.0005)
    for new in (rz.split(base),rz.target(base,base.layers*2),rz.target(base,base.layers*2,.05)):
        assert new.normal_prefix==new.layers
        assert new.tail_seed==base.tail_seed
        assert new.reach(new.layers)==pytest.approx(base.reach(base.layers),rel=2.e-14)
        np.testing.assert_array_equal(new.wall_widths,base.wall_widths)
        deep=replace(new,layers=new.layers+50)
        assert deep.widths[-1]==pytest.approx(base.tail_seed*base.tail_max_factor,rel=2.e-14)


def test_early_hot_impact_with_wider_tail():
    pair,m,_=_start()
    def step(mesh):
        v=grid.Volume(pair,mesh)
        v.gather=trial._incoming
        y=trial.law.seed(v,True)
        j=np.zeros(2)
        for t in (0.,1.e-6):
            y,row=trial.law.advance(v,t,y,np.zeros(3),None,t+1.e-6,.1,heat_length=.0004)
            assert row['dt']==pytest.approx(1.e-6)
            assert row['gap']>-1.e-15 and row['error']<1.e-12
            j+=row['J']
        heat=trial.law.stored(v,y)
        assert np.all(heat>0.)
        return j,heat
    front=step(m)
    extended=step(ex.plan(pair,grid.grade_tail(m,.25,4.),.00072))
    for a,b in zip(front,extended):
        np.testing.assert_allclose(a,b,rtol=1.e-11,atol=0.)


@pytest.mark.parametrize('central',[False,True])
def test_cold_tables_independent_of_tile_length(central,monkeypatch):
    pair=trial.Throat() if central else grid.Pair()
    base=trial.folded(.0003) if central else grid.Mesh(integrate_weight=True)
    m=replace(grid.grade_tail(base,.25,4.),layers=base.layers+4,
              wall=base.wall+3 if central else 0)
    monkeypatch.setattr(grid,'_LABEL_BLOCK',100000)
    full=grid.Volume(pair,m)
    monkeypatch.setattr(grid,'_LABEL_BLOCK',317)
    tiled=grid.Volume(pair,m)
    assert 'dg0' not in vars(tiled) and 'M0' not in vars(tiled)
    for name in ('x','hat','w','q0','g0','vround','force0','dg0','vol'):
        np.testing.assert_array_equal(getattr(full,name),getattr(tiled,name))
    for x,y in zip((*full.ref,*full.M0),(*tiled.ref,*tiled.M0)):
        np.testing.assert_array_equal(x,y)
    np.testing.assert_array_equal(tiled.force0,tiled.volume_force(tiled.ref,tiled.dg0)[0])
