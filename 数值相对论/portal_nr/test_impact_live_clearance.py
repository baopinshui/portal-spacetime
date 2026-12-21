"""Guard against either displaced quadrature stream outrunning its centroid."""
import json
import numpy as np
import pytest

if __package__:
    from . import impact_expand as ex,impact_enclosure as en,launch_joint as launch
else:
    import impact_expand as ex,impact_enclosure as en,launch_joint as launch


def _collision():
    p=ex.solver.Pair()
    m=ex.plan(p,launch.outer_mesh(.0003,.5,.024),.00006)
    z=ex.estimate(p,m,.00006)
    return ex.solver.Collision(p,m,compatible=True,bonds=True,mixed=True,commuting=True,
                                thermal=True,origin=z['origin'],shape=z['shape'])


def _move(c,phase,C,A):
    """Specify the two signed distances to the high z boundary in cells."""
    m=c.material
    k=(phase,1,2,3)
    top=c.xyz[-1,-1,-1,2]
    c.state[2][k+(0,2)]=top-C*c.mesh.dx-m.x[k[1:]+(0,2)]
    c.face[k+(2,)]=top-A*c.mesh.dx-m.xface[k[1:]+(2,)]
    c.state[6][k+(2,)]=c.face[k+(2,)]-c.state[2][k+(0,2)]
    return k


@pytest.mark.parametrize('stream,phase,C,A',[('A',0,3.2,2.9),('B',1,3.1,3.7)])
def test_live_certificate_and_expansion(stream,phase,C,A):
    c=_collision()
    assert en.certificate(c,c.t)['valid']
    _move(c,phase,C,A)
    report=en.live_clearance(c)
    json.dumps(report,allow_nan=False)
    assert report['warning'] and report['linear_guard_dt']==0. and not report['velocities']
    assert report['min_cells']==pytest.approx(2.9)
    assert report['streams'][stream]['min_cells']==pytest.approx(2.9)
    assert report['streams']['centroid']['min_cells']>3.
    cert=en.certificate(c,c.t)
    assert not cert['valid'] and cert['min_donor_margin_cells']==pytest.approx(2.9)
    new=ex.grow(c,c.t)
    assert new is not c and new.xyz.shape[2]>c.xyz.shape[2]
    assert not en.live_clearance(new)['warning']
    assert en.certificate(new,c.t)['valid']
    assert new.t==c.t and new.step==c.step


def test_pointwise_forward_warning_without_a_second_rhs():
    c=_collision()
    k=_move(c,1,3.2,3.74)   # B has 3.02 cells left.
    assert en.certificate(c,c.t)['valid']
    rates=[None]*8
    rates[2]=-np.broadcast_to(c.material.v0,c.state[2].shape)
    rates[6]=np.zeros_like(c.state[6])
    rates[6][k+(2,)]=-.3   # A is retreating, B has v_z=+.1.
    c.flow=(rates,None,None)
    eta=.02*c.mesh.dx/.1
    r=en.live_clearance(c,.99*eta)
    assert r['velocities'] and not r['warning']
    assert r['linear_guard_dt']==pytest.approx(eta)
    assert r['streams']['B']['linear_guard_dt']==pytest.approx(eta)
    assert r['streams']['A']['linear_guard_dt']>eta
    assert r['streams']['centroid']['linear_guard_dt'] is None
    assert en.live_clearance(c,1.01*eta)['warning']
    json.dumps(r,allow_nan=False)
    with pytest.raises(ValueError):en.live_clearance(c,-.001)
    # The receding A and centroid cannot stand in for B. The predictor
    # enlarges the actual upper bound without touching any material data.
    lo,hi=en.live_bounds(c)
    _,future=en.live_bounds(c,1.01*eta)
    assert future[2]-hi[2]==pytest.approx(.1*1.01*eta)
    assert en.live_bounds(c)[1][2]==hi[2]
    m,z=ex._layout(c.pair,c.mesh,c.t,c.t,c,None,None,lookahead=1.01*eta)
    assert z['shape'][2]>c.xyz.shape[2]
    assert z['origin'][2]+(z['shape'][2]-1)*m.dx-future[2]>3.*m.dx


def test_reservation_uses_native_cfl_and_one_common_time(monkeypatch):
    from types import SimpleNamespace
    if __package__:from . import impact_run_check as check
    else:import impact_run_check as check
    c=SimpleNamespace(mesh=SimpleNamespace(tail_growth=.25,tangent=False,normal_inertia=True,dx=.006),
                      pair=SimpleNamespace(gamma=1.25),
                      evaluate=lambda:(None,None,dict(matter_rate=40000.,speed_max=1.)))
    b=SimpleNamespace(children=[c],grid=SimpleNamespace(dx=.04,s=.01),subcycles=8)
    times=[]
    def monitor(c,dt):
        times.append(dt)
        return {'warning':dt>1.e-5}
    monkeypatch.setattr(en,'live_clearance',monitor)
    monkeypatch.setattr(check,'prepare',lambda bundle,end,**kw:(bundle,{'extension':(end,kw['lookahead'])}))
    assert launch.reserve_motion(b,1.e-6,.1)==(b,None)
    _,(end,span)=launch.reserve_motion(b,.1,.1)
    assert times==pytest.approx([1.25e-6,2.e-5])
    assert span==pytest.approx(.000016)
    assert end==pytest.approx(b.grid.s+span)
