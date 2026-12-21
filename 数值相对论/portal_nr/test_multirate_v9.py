"""V9 dual-rate safety certificates and independent small/large RK checks."""
import numpy as np
import blocks, control, normal_donor


def test_pair_prediction_uses_full_outer_interval():
    assert control.outer_budget(.005,0.,0.)==.60
    assert control.outer_budget(.005,30.,100.)<.5
    for rate,accel in ((2.,4.),(4.,20.),(6.,200.),(9.,300.),(14.,500.)):
        h=.005
        e=2*h*(rate+h*accel)
        cap=control.outer_budget(h,rate,accel)
        assert cap*(1+2*e)/(1-e)<=.65+1.e-14


def test_force_is_local_and_frame_budget_is_global():
    small=control.forecast_force(.30,.44,.01)
    large=control.forecast_force(.30,.44,.10)
    assert .92<small<1.<large
    assert control.paired_budget(.005, .02, .02, small, 72.)
    assert not control.paired_budget(.005, .02, .02, large, 72.)
    assert not control.paired_budget(.005, .02, .02, small, 110.)
    assert not control.paired_budget(.005, .009, .02, small, 72.)
    assert not control.paired_budget(.005, .02, .009, small, 72.)


def test_rk_read_certificate():
    from types import SimpleNamespace
    D=2*np.pi/.6
    q=SimpleNamespace(x=np.linspace(-6.9,6.9,71),y=np.linspace(-7.2,7.2,79),
        nx=71,ny=79,c=SimpleNamespace(nz=12),D=D,info=dict(exterior_until=6.81,adm_transfer=True))
    spec=blocks.layout(q,h=1.,cut=4.)
    levels=[blocks.Level(spec,D,f) for f in (False,True)]
    empty=[np.empty(0,np.int32)]*2
    assert normal_donor.pair_support(levels,empty) is not None
    l=levels[1]
    _,_,dist,evolve,donor=l.regions()
    # A live two-cell normal and a mixed derivative must both be protected.
    site=l.interior[evolve]
    for delta in (2,1+l.w):
        source=np.intersect1d(site+delta,l.interior[donor])
        assert source.size
        assert normal_donor.pair_support(levels,[empty[0],source[:1]]) is None
    assert normal_donor.pair_support(levels,[empty[0],l.interior[dist<2.1]]) is not None


def test_gpu_v9_wide_rim_pair():
    """Plus simultaneous real collar and vacuum perturbations at the seam."""
    import adaptive, continuum, exterior, slicing, subcycle
    from solver import Solver,Config
    c=Config(sx=64,sy=64,nz=12,dt=.0056,amp=.001,radius_m=2.,a_m=.3)
    p=adaptive.Policy(epoch=128)
    h=.002
    def model(dt):
        q=adaptive.build(c,p,768,v8=True)
        q.info['continuous']=continuum.settings(v9=True)
        q.info['atlas']=blocks.layout(q,h=1.,cut=4.)
        q.info['clock']['nominal']=dt
        q.info['clock']['gravity_cfl']=.4
        q.info['clock']['step']=0
        q.dt=dt
        slicing.configure(q,None,(2.,1.6))
        s=Solver(c,mesh=q,causal=True,cut=True,warn_surface=True)
        x,y,z=np.ix_(q.x,q.y,q.z/q.D)
        u=s.U.get()
        packet=np.exp(-1.2*((x-2.8)**2+(y-.3)**2))*np.cos(4*x-3*y+z)
        u[4]+=2.e-5*packet
        u[14]+=3.e-5*packet
        s.U.set(u)
        ext=exterior.Exterior(s)
        assert ext.pair_safe and sum(q.info['pair_geometry']['unsynced'])>0
        return subcycle.Subcycle(s,ext,adaptive_cfl=True)

    def advance(local,pair):
        s=local.s
        local.stage(check=True)
        diag={}
        control.prepare(local,diag)
        if local.pending:
            assert 'force_bound' in diag and 'frame_accel' not in diag
        else:
            assert diag['pair_budget_safe']
        s.mesh.info['times'].append(s.mesh.info['times'][-1]+s.dt)
        local.evolve(prepared=True,pair=pair)
        outer,_=local.external.snapshot(s,local.pending)
        return s.U.get(),s.M.get(),outer

    local=model(h)
    bands=subcycle.distance(local.s.mesh)
    first=advance(local,True)
    assert local.pending and local.span==2*h
    second=advance(local,True)
    assert not local.pending
    del local
    fine=model(h)
    for paired,cut in ((first,3),(second,0)):
        single=advance(fine,False)
        np.testing.assert_allclose(paired[1],single[1],rtol=1.e-12,atol=2.e-14)
        np.testing.assert_allclose(paired[0][:,bands<=cut],single[0][:,bands<=cut],
                                   rtol=1.e-12,atol=2.e-14)
    del fine
    coarse=model(2*h)
    big=advance(coarse,False)
    assert coarse.s.dt==2*h
    np.testing.assert_allclose(second[0][:,bands>0],big[0][:,bands>0],rtol=1.e-12,atol=2.e-14)
    # Only active Cartesian values evolve. Inactive ghosts are refreshed
    # from the fine solution after the interval.
    active=np.concatenate([p.l.regions()[3] for p in coarse.external.layers])
    np.testing.assert_allclose(second[2][:,active],big[2][:,active],rtol=1.e-11,atol=2.e-14)
