"""Allocation-free checks of synchronized-window planning. No evolution or output."""
from contextlib import nullcontext
from dataclasses import asdict
import json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest

if __package__:
    from . import impact_run_check as check
else:
    import impact_run_check as check


@pytest.fixture
def saved(monkeypatch):
    """Supply just the headers and manifest consumed by the read-only planner."""
    class Archive(dict):
        @property
        def files(self):return list(self)
    clock,parts=check.joint.patches(.00012,0.,.0003,False,True,.5,.5)
    meta=dict(version=3,thermal=True,heat_rate=.25,heat_length=.0002,
              s=.00012,steps=10,subcycles=8,children=[],feedback=True,mirror=True,
              disk=True,exterior=True)
    files={k:dict(s=meta['s'],steps=meta['steps']) for k in ('collar','disk','exterior')}
    files['collar'].update(n=10,nz=48,guard=14,heat=True,slicing=[clock.inner,clock.outer],
        pair=list(asdict(clock.atlas.pair).values()),atlas=[clock.atlas.core,clock.atlas.shoulder])
    files['disk'].update(layers=9)
    for i,(pair,m,k,box) in enumerate(parts):
        cfg=dict(pair=asdict(pair),mesh=asdict(m),shape=box['shape'],origin=box['origin'],
            thermal=True,heat_rate=.25,heat_length=.0002,heat_stencil="partial_edge",conservative=True,compatible=True,
            mixed=True,commuting=True,bonds=True,fingerprint='unrelated older source')
        if i:cfg['chart']='throat'
        record=dict(t=k*meta['s'],step=22+i,work=False)
        meta['children'].append(record)
        manifest=np.frombuffer(json.dumps(dict(record,config=cfg)).encode(),dtype=np.uint8)
        data=dict.fromkeys(check.joint.cs.impact_solver.impact_io._names(cfg))
        files[f'child_{i}']=Archive(data,manifest=manifest)
    monkeypatch.setattr(check,'ZipFile',lambda f:nullcontext(SimpleNamespace(infolist=lambda:[])))
    monkeypatch.setattr(check.np,'load',lambda f,**kw:nullcontext(files[f.stem]))
    monkeypatch.setattr(Path,'read_text',lambda *args,**kw:json.dumps(meta))
    monkeypatch.setattr(check,'_free',lambda p:100*check.GiB)
    return meta,files


def test_saved_clock_is_immutable_and_heat_length_matches(saved):
    old=check.forecast(.00032,resume='synthetic')
    assert old['heat_length']==.0002 and old['heat_rate']==.25
    assert old['subcycles']==8 and check.forecast(.00032,resume='synthetic',subcycles=1)['subcycles']==1
    assert old['clock']['axial_end']==pytest.approx(.1095)
    assert old['clock']['inward_end']==pytest.approx(.1)
    assert not old['blockers'] and old['geometry_only'] and not old['live_verified']
    too_far=check.forecast(.001,resume='synthetic')
    assert too_far['children'][1]['transverse_margin']<0.
    assert any('transverse' in r for r in too_far['blockers'])
    with pytest.raises(ValueError,match='fixed'):check.forecast(.001,resume='synthetic',reserve=.002)
    with pytest.raises(ValueError,match='thermal'):check.forecast(.001,resume='synthetic',heat_rate=.25)
    saved[0]['heat_length']=.0001
    with pytest.raises(ValueError,match='metadata'):check.forecast(.001,resume='synthetic')


def test_clock_reservation_and_capacity_do_not_allocate(monkeypatch):
    def forbidden(*a,**kw):pytest.fail('forecast constructed a 3-D solution')
    monkeypatch.setattr(check.joint,'initial',forbidden)
    monkeypatch.setattr(check,'_free',lambda p:100*check.GiB)
    report=check.forecast(.001,heat_rate=0.,heat_length=.00015)
    assert report['clock']['inner']>.36 and report['heat_length']==.00015
    assert report['clock']['external_s_to_nominal_coplanarity']==pytest.approx(.45)
    assert report['minimum_cycles']==34 and report['minimum_snapshot_count']==6
    assert not report['blockers'] and not report['live_verified']
    assert all(c['transverse_margin']>0. for c in report['children'])
    assert report['checkpoint_raw_bytes']>report['parent_raw_bytes']>0
    json.dumps(report,allow_nan=False)
    distant=check.forecast(.45)
    assert distant['clock_for_opening_only']
    assert 'inward contact chart ends' in distant['blockers']
    monkeypatch.setattr(check,'_free',lambda p:1)
    assert any('disk' in r for r in check.forecast(.00024)['blockers'])
    assert any('host' in r for r in check.forecast(.00024,host_bytes=1)['blockers'])


def test_preflight_rejects_inconsistent_time_and_parameters(saved):
    saved[1]['disk']['steps']+=1
    with pytest.raises(ValueError,match='unsynchronized'):check.forecast(.001,resume='synthetic')
    for options in (dict(heat_length=0.),dict(heat_rate=-1.),dict(cfl=.35),dict(ds=np.nan)):
        with pytest.raises(ValueError):check.forecast(.0002,**options)


def test_cfl_scale_in_both_contact_charts():
    def evaluate():return None,None,dict(matter_rate=40000.,speed_max=1.)
    c=SimpleNamespace(evaluate=evaluate,mesh=SimpleNamespace(tangent=.01,normal_inertia=True,dx=.006),
                      pair=SimpleNamespace(gamma=1.25))
    assert check.joint.cs.planned_ds(c,.1,8)==pytest.approx(.00002)
    c.mesh.tangent=0.
    assert check.joint.cs.planned_ds(c,.1,8)==pytest.approx(.000016)


def test_fixed_heat_halo_is_nested_not_cumulative():
    args=(.00012,0.,.0003,False,True,.5,.5)
    _,bare=check.joint.patches(*args)
    _,hot=check.joint.patches(*args,heat_length=.0004)
    for (p,m,k,_),(_,old,_,_) in zip(hot,bare):
        assert m.thermal_buffer==.0016
        if m.tangent:
            assert m.wall==old.wall+4
        else:
            assert m.layers>old.layers
        assert m.widths[:old.layers].tolist()==old.widths.tolist()
        assert check.expand.wave_buffer(p,m,k*.00012)==m
        more=check.expand.wave_buffer(p,m,k*.001)
        assert more.layers>=m.layers and more.wall>=m.wall
        assert more==check.expand.wave_buffer(p,more,k*.001)


def test_live_window_checks_actual_boundary_and_never_advances(monkeypatch):
    clock,parts=check.joint.patches(.00012,0.,.0003,False,True,.5,.5)
    children=[SimpleNamespace(mesh=m,pair=p,limit=z['solver_limit'],
                  xyz=np.zeros((5,5,5,3)),evaluate=lambda:(None,None,dict(matter_rate=4.e4,speed_max=1.)))
              for p,m,k,z in parts]
    b=SimpleNamespace(grid=SimpleNamespace(rim=SimpleNamespace(slicing=clock),s=0.),
                      children=children,disk=None,exterior=None,subcycles=8)
    def grow_without_motion(bundle,end,*,lookahead):
        assert lookahead==0.
        return bundle,{}
    monkeypatch.setattr(check.grow,'extend',grow_without_motion)
    monkeypatch.setattr(check.joint,'inspect',lambda bundle,end:dict(sectors=[{},{}]))
    monkeypatch.setattr(check.expand.enclosure,'certificate',lambda *a:dict(valid=True,
                      min_donor_margin_cells=4.,min_front_margin_cells=6.,min_material_margin_cells=2.))
    monkeypatch.setattr(check.grow.feedback,'sample',lambda g,c,x,**k:(None,None,dict(observed=len(x))))
    result,row=check.prepare(b,.0001)
    assert result is b and b.grid.s==0. and row['live_verified_at']==0.
    assert [r['boundary_owners']['observed'] for r in row['sectors']]==[98,98]
    monkeypatch.setattr(check.grow.feedback,'sample',lambda *a,**k:(None,None,dict(observed=97)))
    with pytest.raises(ArithmeticError,match='coverage'):check.prepare(b,.0001)
