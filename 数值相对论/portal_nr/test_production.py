"""Checks specific to the coupled adaptive driver and its regrid schedule."""
import numpy as np
import pytest
from production import Policy,Config,Solver,build,evolve,load_checkpoint,remap,footprint
from adaptive_io import ArchiveReader


def test_nested_and_mid_epoch():
    c=Config(sx=20,sy=22,nz=12,dt=.015)
    p=Policy(epoch=60,detail=1.e-10)
    q=build(c,p,through=180)
    x,y=q.x[:,None,None],q.y[None,:,None]
    f=np.broadcast_to(x*x+y*y+2*x*y,(20,*q.shape)).copy()
    state=dict(metric=f,material=np.empty(1))
    same=build(c,p,132,q.info,f)
    assert remap(state,q.info,same)['metric'] is f
    new=build(c,p,180,q.info,f)
    assert min(new.info['splits'])>0
    assert new.info['clearance']>240*q.dt
    limits=footprint(build(c,p,through=240),8,True,True)
    assert all(a<=b for a,b in zip(new.shape,limits['shape']))
    a=remap(state,q.info,new)['metric']
    i,j=np.searchsorted(new.x,q.x),np.searchsorted(new.y,q.y)
    assert np.array_equal(a[:,i][:,:,j],f)
    xx,yy=new.x[:,None],new.y[None,:]
    expected=np.where((abs(xx)<=q.x[-1])&(abs(yy)<=q.y[-1]),(xx+yy)**2,0.)
    np.testing.assert_allclose(a[3,:,:,0],expected,atol=2.e-13)
    with pytest.raises(ValueError,match='larger chart'):build(c,p,through=2000)


def test_interrupted_adaptive(tmp_path):
    c=Config(sx=12,sy=12,nz=12,dt=.02)
    p=Policy(epoch=8)
    a,b=tmp_path/'one',tmp_path/'two'
    kw=dict(stride=2,check_every=8,checkpoint_every=8)
    out=evolve(c,p,a,20,window=4,request=lambda:True,**kw)
    assert out['last']==4
    out=evolve(c,p,b,9,restart=load_checkpoint(a),raw=True,**kw)
    assert out['last']==13
    with ArchiveReader([a,b]) as r:
        assert r.last==13 and r.first==0
        assert np.array_equal(r.frame(13),load_checkpoint(b)[2]['metric'])
    assert not list(tmp_path.rglob('*.part'))


def test_causal_faces_and_rejected_step(tmp_path,monkeypatch):
    """Off-shell compressed patch on an x face. Exercise GPU → host → archive."""
    c=Config(sx=12,sy=10,nz=12,amp=.0,dt=.01)
    p=Policy(epoch=10)
    root=tmp_path/'diagnostic'
    saved=Solver.stage
    def stage(s,a=0.,check=False,**kwargs):
        saved(s,a,check,**kwargs)
        if s.step!=3:return
        # Inject a known negative-impedance state *only* in the diagnostic
        # output. This also checks the face slot and material sign decoding.
        data=s.faces.get()
        data[0,s.mesh.my+4,2,3]=[8/17,0,0,4,0,4]
        s.faces.set(data)
        flag=s.fail.get()
        flag[42]=1
        s.fail.set(flag)
    monkeypatch.setattr(Solver,'stage',stage)
    out=evolve(c,p,root,8,window=8,stride=2)
    assert out['last']==2 and out['event']['code']==15
    v=out['event']
    assert (v['axis'],v['side'],v['tangent'],v['z'],v['slot'])==(0,1,4,2,3)
    assert v['impedance']==pytest.approx(-172/119)
    step,info,state=load_checkpoint(root)
    with ArchiveReader(root) as reader:
        assert reader.last==step==2
        assert np.max(abs(reader.frame(step)-state['metric']))<1.e-8
    assert not list(root.rglob('*.part'))
    for wrong in (dict(info,model='two-elastic-gh-cut-v3'),dict(info,config={})):
        with pytest.raises(ValueError,match='v4 resume'):
            evolve(c,p,tmp_path/'reject',1,restart=(step,wrong,state))
    assert not (tmp_path/'reject').exists()
    continued=tmp_path/'continued'
    out=evolve(c,p,continued,6,warn_surface=True,adaptive_time=True,raw=True,stride=2)
    assert out['last']==6 and out['event'] is None
    assert out['first_surface_warning']['attempted_step']==3
    assert out['first_surface_warning']['impedance']==pytest.approx(-172/119)


@pytest.mark.parametrize('raw',[True,False])
def test_time_refinement_checkpoint_and_ray(tmp_path,monkeypatch,raw):
    import production
    from adaptive_io import Spacetime
    c=Config(sx=12,sy=12,nz=12,dt=.02,amp=.0)
    p=Policy(epoch=8)
    a,b,r=tmp_path/'uniform',tmp_path/'half',tmp_path/'restart'
    evolve(c,p,a,2,raw=True,checkpoint_every=2)
    refine=production._refine_time
    def force(s,d):
        assert not refine(s,d)
        assert 0.<d['gravity_courant']<.5 and 0.<d['material_courant']<.5
        return s.step in (4,7)
    monkeypatch.setattr(production,'_refine_time',force)
    opts=dict(raw=raw,checkpoint_every=6,stride=2,tol=1.e-8)
    out=evolve(c,p,b,8,restart=load_checkpoint(a),adaptive_time=True,**opts)
    assert out['last']==10 and out['tau']==pytest.approx(.125)
    end=load_checkpoint(b)
    split=load_checkpoint(b/'checkpoint_000000000004.npz')
    assert split[1]['halve_at']==4
    evolve(c,p,r,6,restart=split,**opts)
    for k,t in load_checkpoint(r)[2].items():
        np.testing.assert_array_equal(t.view('u8'),end[2][k].view('u8'))
    with Spacetime([a,b,r]) as st:
        knots=[0.,.02,.04,.06,.08,.09,.10,.11,.115,.120,.125]
        np.testing.assert_allclose(st.reader.knots,knots)
        assert st.t_max==pytest.approx(.125)
        ray=st.backtrace(st.t_max,(1.77,.13,.01),(1.,0.,.01),substeps=3)
        np.testing.assert_allclose(ray.tau[::3],knots[::-1])
        assert max(abs(ray.null))<1.e-6


def test_raw_reserve_and_hard_stop(tmp_path,monkeypatch):
    import production
    from adaptive_io import ArchiveReader
    c=Config(sx=12,sy=12,nz=12,dt=.02)
    p=Policy(epoch=8)
    opts=dict(raw=True,adaptive_time=True,warn_surface=True,check_every=4,checkpoint_every=8)
    root=tmp_path/'ref'
    evolve(c,p,root,3,**opts)
    size=footprint(build(c,p),8,True)
    target=tmp_path/'limit'
    # The next raw step must fit together with a synchronized restart.
    budget=4*size['frame']+2*size['checkpoint']+2**20+65536
    out=evolve(c,p,target,20,budget=budget,**opts)
    assert out['last']==3 and out['stop']=='disk reserve'
    actual=load_checkpoint(target)
    for name,t in load_checkpoint(root)[2].items():
        np.testing.assert_array_equal(t,actual[2][name])
    original=production.Solver.stage
    def fail(s,a=0.,check=False,**kwargs):
        original(s,a,check,**kwargs)
        if s.step==4:
            flag=s.fail.get()
            flag[0]=6
            s.fail.set(flag)
    monkeypatch.setattr(production.Solver,'stage',fail)
    hard=tmp_path/'hard'
    out=evolve(c,p,hard,None,wall=180,**opts)
    assert out['event']['code']==6 and out['event']['attempted_step']==4
    with ArchiveReader(hard) as rd:
        assert rd.last==load_checkpoint(hard)[0]==3
    assert not list(tmp_path.rglob('*.part'))
