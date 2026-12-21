"""Full time interval statistics and fixed-metric discrete response."""
import numpy as np
from types import SimpleNamespace
import pytest
import projection_cadence as pc
import projection_residual as residual


def _knot(n):
    return dict.fromkeys(('norm','hamiltonian','momentum','gauge','peak'),float(n))


def test_split_projection_and_clock():
    rows=[dict(t=t,step=j,constraints=_knot(n),guard=0.,midpoint=False)
          for j,(t,n) in enumerate([(0.,3.),(1.,4.),(4.,2.),(6.,6.)])]
    event=dict(step=2,before=_knot(8.),after=_knot(2.),status='applied',elapsed_s=2.)
    data=dict(every=2,passes=1,checkpoint='x',run=dict(rows=rows,corrections=[event],elapsed_s=7.))
    report=pc.summarize(data)
    assert report['norm']['mean']==pytest.approx((3.5+3*6+2*4)/6)
    assert report['norm']['rms']**2==pytest.approx((12.5+3*40+2*20)/6)
    assert report['norm']['stored_rms']**2==pytest.approx((12.5+3*10+2*20)/6)
    assert report['norm']['pre_peak']==8 and report['norm']['stored_peak']==6
    assert pc.summarize(data,2,3)['events']==0
    windows=pc.windows([data],2)
    assert len(windows)==2 and windows[1]['first']==1
    assert windows[1]['rms']==pytest.approx([((3*40+2*20)/5)**.5])
    changed=dict(data,run=dict(data['run'],rows=[rows[0],dict(rows[1],midpoint=True),*rows[2:]]))
    with pytest.raises(ValueError,match='synchronization'):pc.compare([data,changed])
    with pytest.raises(ValueError,match='relaxation'):pc.experiment('x',8,4,1,amount=0.)
    with pytest.raises(ValueError,match='full relaxation'):pc.experiment('x',8,4,1,4,amount=.5)


def test_momentum_exact_derivative_and_transpose():
    import momentum_refine as mr
    rng=np.random.default_rng(531)
    x=np.linspace(-3.2,3.2,35)
    y=np.linspace(-3.3,3.3,39)
    x=x+.04*np.sin(3*x)
    y=y+.03*np.cos(4*y)
    q=SimpleNamespace(x=x,y=y,dz=.31,D=10.,nx=len(x),ny=len(y),c=SimpleNamespace(nz=10))
    q.shape=(len(x),len(y),q.c.nz)
    info=dict(axes_xy=(x,y),D=q.D,spacing=[.01,.1,.1,q.dz])
    u=rng.normal(0.,.012,(20,*q.shape))
    u[1]+=.91
    u[0,:,:,::3]=1.18
    t=rng.normal(0.,.12,(10,*q.shape))
    r,c=residual.collar(u,t,info)
    op=mr.Momentum(q,u)
    w=rng.normal(0.,.1,(*op.shape,6))
    w[[0,-1]]=0.
    w[:,[0,-1]]=0.
    w=w.reshape(-1,6)
    out=np.empty((len(w),3))
    mr._apply(w,out,*op.ops)
    y=rng.normal(size=out.shape)
    at=np.empty_like(w)
    mr._transpose(y,at,*op.ops)
    np.testing.assert_allclose(np.sum(at*w),np.sum(out*y),rtol=1.e-11,atol=1.e-11)
    trial=u.copy()
    op.update(trial,w)
    rr,cc=residual.collar(trial,t,info)
    np.testing.assert_allclose(op.residual(rr-r),out,atol=3.e-13,rtol=1.e-12)
    np.testing.assert_allclose(cc,c,atol=2.e-14)
    diff=(rr-r)[1:]
    diff[op.index]=0.
    assert not diff.any()
    w,history=op.solve(r,12)
    assert np.all(np.diff(history)<0.)
    op.update(u,w)
    actual=op.residual(residual.collar(u,t,info)[0])
    measured=mr._weighted(actual,op.sym.vol,op.sym.G,np.empty_like(actual),False)**.5
    assert measured==pytest.approx(history[-1],rel=1.e-12)


def test_cadence_from_checkpoint(tmp_path):
    # One common checkpoint, clocks and RK synchronization, even though
    # the strongest projection changes the matter source several times.
    c=pc.pr.Config(sx=16,sy=16,nz=12,dt=.003,amp=.004,radius_m=2.,a_m=.3)
    p=pc.pr.Policy(epoch=32)
    pc.pr.evolve(c,p,tmp_path,4,rim_planes=0,raw=False,window=2,checkpoint_every=4)
    runs=[pc.experiment(tmp_path,8,k,n,m) for k,n,m in [(0,0,0),(4,1,0),(8,2,0),(8,2,8)]]
    runs.append(pc.experiment(tmp_path,8,4,1,amount=.5))
    stats=pc.compare(runs)
    assert [s['attempts'] for s in stats]==[0,2,2,2,2]
    assert [s['events'] for s in stats]==[0,2,1,1,2]
    assert [s['amount'] for s in stats]==[0.,1.,1.,1.,.5]
    assert runs[4]['run']['corrections'][0]['max_abs_f']==pytest.approx(
        .5*runs[1]['run']['corrections'][0]['max_abs_f'])
    for run in runs[1:]:
        for event in run['run']['corrections']:
            assert event['status']=='applied'
            assert event['after']['norm']<event['before']['norm']
            assert event['max_delta_g']>0
    last=runs[3]['run']['corrections'][0]
    assert last['momentum_refinement']['iterations']==8
    assert last['after']['momentum']<last['rounds'][-1]['after']['momentum']
    assert last['max_delta_g']==pytest.approx(runs[2]['run']['corrections'][0]['max_delta_g'])
