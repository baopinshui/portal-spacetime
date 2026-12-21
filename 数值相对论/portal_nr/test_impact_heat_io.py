"""Restart and geometric extension of both thermal quadratures."""
import json
import numpy as np
import pytest

if __package__:
    from . import impact_atlas_restart as ar,impact_expand as ex,impact_io as io
    from . import impact_joint_expand as joint,impact_rezone as rezone
else:
    import impact_atlas_restart as ar,impact_expand as ex,impact_io as io
    import impact_joint_expand as joint,impact_rezone as rezone


def _collision(central=False,thermal=True,rate=.137):
    pair=ar.tr.Atlas().throat if central else io.Pair()
    if central:
        mesh=io.Mesh(.003,6,.0003,4,13,.006,0.,.010,True,'sbp',.025,4,
                     np.deg2rad(8.),radial_scale=1.3,radial_power=.85,
                     wall_spacing=.0003,surface_quadrature=True,normal_inertia=True)
    else:
        mesh=io.Mesh(pitch=.0045,positive=3,negative=2,layers=4,depth=.0015,dx=.004,
                     surface_quadrature=True,normal_inertia=True)
    options=dict(thermal=True,heat_rate=rate) if thermal else {}
    return ex.solver.Collision(pair,mesh,compatible=True,bonds=True,commuting=True,
                               mixed=True,analytic=True,**options)


def _identical(c,r):
    assert c.t==r.t and c.step==r.step and c.config==r.config
    if c.config.get('thermal'):
        assert getattr(c.material,'contact_memory',[[],[]])==getattr(r.material,'contact_memory',[[],[]])
    assert len(c.state)==len(r.state)
    for x,y in zip((*c.state,c.face),(*r.state,r.face)):
        assert x.shape==y.shape and x.tobytes()==y.tobytes()


def _advect_at_reference_speed(c):
    # Both quadrature streams carry their own mass at the unperturbed
    # velocity. Copying momentum without the extra inertia would fail.
    m=c.material
    dp,pi,heat,face_heat=c.state[3],c.state[7],*c.state[8:10]
    dp[:]=rezone.mat.evaluate(m.g0,m.q0,m.v0,m.w,m.c,m.sgn,heat=heat).p-m.p0
    A=rezone.mat.evaluate(m.g0[...,0,:,:],m.q0[...,0,:,:],m.v0[...,0,:],
                          m.w[...,0],m.c[...,0,:],m.sgn[...,0],heat=face_heat).p
    pi[:]=.25*((A-m.p0[...,0,:])-dp[...,0,:])
    dp[...,0,:]+=pi


def test_nonzero_thermal_contact_continues_bitwise(tmp_path):
    c=_collision(central=True)
    c.trace_monitor=True
    c.advance(1.e-6,cfl=.14)
    assert np.all(joint._heat_content(c).sum(axis=1)>0.)
    path=tmp_path/'hot.npz'
    c.save(path)
    r=ex.solver.Collision.load(path)
    _identical(c,r)
    r.trace_monitor=True
    for x in (c,r):x.advance(2.e-6,cfl=.14)
    _identical(c,r)


def test_old_checkpoint_stays_elastic(tmp_path):
    c=_collision(thermal=False)
    c.step=9
    c.state[7].flat[1]=1.e-10
    path=tmp_path/'cold.npz'
    c.save(path)
    r=ex.solver.Collision.load(path)
    assert len(r.state)==8 and not r.config.get('thermal')
    _identical(c,r)
    with pytest.raises(ValueError):
        io.save(path,dict(c.config,thermal=True,heat_rate=.25),c.t,c.step,c.state,c.face)
    _identical(c,ex.solver.Collision.load(path))


def test_corrupt_thermal_fields_and_manifest(tmp_path):
    c=_collision(rate=0.)
    path=tmp_path/'heat.npz'
    c.save(path)
    _identical(c,ex.solver.Collision.load(path))
    with np.load(path,allow_pickle=False) as data:original=dict(data)
    for name in ('heat','face_heat'):
        for value in (np.nan,-1.e-30,None):
            entries=original.copy()
            if value is None:del entries[name]
            else:entries[name]=np.full_like(entries[name],value)
            np.savez(path,**entries)
            with pytest.raises(ValueError):io.load(path)
    for key,value in (('heat_rate',-1.),('heat_rate',True),('heat_rate',None),
                      ('thermal',False),('thermal',1),('mixed',False),('bonds',False)):
        meta=json.loads(original['manifest'].tobytes())
        if value is None:del meta['config'][key]
        else:meta['config'][key]=value
        np.savez(path,**dict(original,manifest=np.frombuffer(json.dumps(meta).encode(),np.uint8)))
        with pytest.raises(ValueError):io.load(path)


@pytest.mark.parametrize('central',[False,True])
def test_growth_keeps_heat_of_every_old_label(tmp_path,central):
    c=_collision(central)
    rng=np.random.default_rng(278)
    for a in c.state[8:10]:a[:]=rng.random(a.shape)
    for a in (c.state[3],c.state[6],c.state[7]):a[:]=1.e-12*rng.normal(size=a.shape)
    c.face[:]=c.state[6]
    before=joint._heat_content(c)
    larger=ex.grow(c,.0004)
    assert larger.config['thermal'] and larger.config['heat_rate']==.137
    assert larger.mesh.positive>c.mesh.positive
    _,_,p,q,n=c.mesh.shape
    i=larger.mesh.wall-c.mesh.wall
    j=larger.mesh.negative-c.mesh.negative
    face=(slice(None),slice(None),slice(i,i+p),slice(j,j+q))
    cells=face+(slice(n),)
    np.testing.assert_array_equal(larger.state[6][face],c.state[6])
    np.testing.assert_array_equal(larger.face[face],c.face)
    old=c.material.vol
    new=larger.material.vol[cells[1:]]
    assert np.any(new>old)
    for k,box,src,dst in ((3,cells,old[...,None],new[...,None]),
                          (7,face,old[...,0,None],new[...,0,None]),
                          (8,cells,old,new),(9,face,old[...,0],new[...,0])):
        np.testing.assert_allclose(larger.state[k][box]*dst,c.state[k]*src,rtol=1.e-14,atol=0.)
        assert np.count_nonzero(larger.state[k])==np.count_nonzero(c.state[k])
    np.testing.assert_allclose(joint._heat_content(larger),before,rtol=1.e-14,atol=0.)
    path=tmp_path/'larger.npz'
    larger.save(path)
    _identical(larger,ex.solver.Collision.load(path))


@pytest.mark.parametrize('central',[False,True])
def test_loaded_refine_and_coarsen_comoving_heat(central):
    c=_collision(central)
    heat,face_heat=c.state[8:10]
    heat[...,0]=np.array([.01,.003])[:,None,None,None]
    face_heat[:]=1.3*heat[...,0]
    heat[...,-1]=np.array([.002,.001])[:,None,None,None]
    _advect_at_reference_speed(c)
    held,rejected=rezone.refine(c,first=0)
    assert held is c and not rejected['accepted'] and 'thermal' in rejected['reason']
    fine,a=rezone.refine(c,first=c.mesh.layers-1)
    assert a['accepted'],a
    coarse,b=rezone.rezone(fine,c.mesh)
    assert b['accepted'],b
    for x,report in ((fine,a),(coarse,b)):
        assert report['column_heat_error']<1.e-22
        assert report['max_relative_energy_error']<2.e-11
        assert report['face_velocity_change']<1.e-14
        assert report['local_velocity_change']<1.e-13
        np.testing.assert_array_equal(x.state[9],face_heat)
        np.testing.assert_array_equal(x.state[8][...,0],heat[...,0])
    np.testing.assert_allclose(coarse.state[8],heat,rtol=2.e-14,atol=0.)


def test_cold_refine_and_thermal_atlas_packets():
    c=_collision(central=True)
    fine,d=rezone.refine(c)
    assert d['accepted'] and d['cold'] and fine.mesh.layers==2*c.mesh.layers
    assert fine.config['thermal'] and not any(x.any() for x in fine.state)
    assert ar.tr._labels(c).shape==(c.state[8].size,5)
    _identical(c,ar.join(ar.split(c)))
    c.advance(1.e-6,cfl=.14)
    assert c.state[9].any() and not np.array_equal(c.state[9],c.state[8][...,0])
    a=ar.tr.Atlas.from_throat(c.pair,core=.08,shoulder=.092)
    banks=ar.split(c,a)
    r=ar.join(banks)
    for old,new in zip(c.state[8:],r.state[8:]):np.testing.assert_array_equal(old,new)
    assert r.material.contact_memory==c.material.contact_memory
    for old,new in zip(c.state[:8],r.state[:8]):
        np.testing.assert_allclose(old,new,rtol=3.e-13,atol=1.e-18)
    assert ar.tr.audit(c,a)['stream_error']['heat']==0.


def test_material_contact_memory_is_owned_by_each_grid(tmp_path):
    c=_collision()
    c.material.contact_memory=[[[0]*13+[1.,0.,0.]],[]]
    fine,report=rezone.refine(c)
    assert report['accepted']
    for other in (fine,ex.grow(c,.0004)):
        assert other.material.contact_memory==c.material.contact_memory
        other.save(tmp_path/'sliding.npz')
        _identical(other,ex.solver.Collision.load(tmp_path/'sliding.npz'))
        other.material.contact_memory[0].clear()
        assert c.material.contact_memory[0]


def test_joint_growth_inherits_parent_heat_and_counts_both_images():
    if __package__:from . import launch_joint
    else:import launch_joint
    pair=launch_joint.initial(layout=(10,48,14,9),until=6.e-5,thermal=True)
    g=pair.grid
    shape=g.state[2].shape[:-1]
    phase,i,j,k=np.indices(shape)
    donor=1.e-5*(1.+phase+.01*i+.1*j+.01*np.minimum(k,shape[-1]-k))
    g.ring.heat=donor.copy()
    clock=pair.exterior.graph(g.s).clock
    m=g.ring if clock is None else clock.reference(g.ring)
    g.state[3][:]=rezone.mat.evaluate(m.g0,m.Q0,np.zeros_like(m.p0),m.w,m.coeff,m.sign,
                                      heat=donor).p-m.p0
    for child in pair.children:
        child.state[8][:]=1.e-6
        child.state[9][:]=2.e-6
        _advect_at_reference_speed(child)
    larger,report=joint.extend(pair,.00032)
    np.testing.assert_array_equal(g.ring.heat,donor)
    assert pair.mirror and report['total_heat_error']<1.e-21
    assert report['cell_heat_error']<1.e-21
    assert report['cell_reference_momentum_change']>1.e-15
    assert report['cell_momentum_error']<1.e-21
    assert report['phase_momentum_error']<1.e-21
    for old,new,stats in zip(pair.children,larger.children,report['sectors']):
        assert stats['changed'] and min(stats['inherited_heat'])>0.
        assert stats['heat_content_error']<1.e-22
        v=rezone._measure(new)
        assert np.max(abs(v['dv']))<2.e-14
        assert np.max(abs(v['vf']-new.material.v0[...,0,:]))<2.e-14
        copies=1 if new.mesh.tangent else 2
        def direct(c):
            e,f=c.state[8:10]
            values=e.copy()
            values[...,0]=.75*values[...,0]+.25*f
            return copies*(c.material.vol*values).sum(axis=(1,2,3,4))
        np.testing.assert_allclose(direct(new)-direct(old),stats['inherited_heat'],
                                   rtol=1.e-13,atol=0.)
