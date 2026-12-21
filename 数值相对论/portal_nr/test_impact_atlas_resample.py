"""Physical-worldline checks with a held-out post-impact time level."""
from pathlib import Path
import numpy as np
import pytest
from numpy.testing import assert_allclose
if __package__:
    from . import impact_atlas_resample as rs,impact_solver as solver
else:
    import impact_atlas_resample as rs,impact_solver as solver


tr=rs.transfer


def _affine(a,side):
    # Two representative constant-velocity centroids have a time-varying
    # gradient in their neighborhood. The third crosses the disk. The last
    # turns and crosses twice in the reconstructed segment.
    s=.002*side
    xyz=np.array([[.02,.15,-.01],[-.02,.15,.01],[0.,.15,.0001],[0.,.14,.0002]])
    v=np.array([[.1,.1,.1],[.1,.1,-.1],[0.,0.,-.2],[0.,0.,-.6]])
    xyz+=s*v
    if side:
        xyz[-1,2]=.0002
        v[-1,2]=.6
    n=len(v)
    gradient=np.array([[2.,1.,.1],[-1.,.5,.3],[.9,.2,-.4]])
    Q=np.broadcast_to(np.eye(3)+s*gradient,(n,3,3)).copy()
    index=np.arange(n)
    event=np.column_stack((np.full(n,a.throat.contact+s),xyz))
    labels=np.broadcast_to([1.,1.,.14,-.12,.23],(n,5)).copy()
    labels[:,-1]+=.2*index
    g=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(n,4,4)).copy()
    z=np.zeros_like(g)
    dg=np.zeros((n,4,4,4))
    field=tr.Field(index,event,g,dg,z,z,dg,z)
    m=tr.Material(index,labels,event,g,np.zeros_like(v),v,np.ones(n),
                  np.zeros_like(v),np.ones(n),np.zeros((n,2)))
    state=rs.mat.evaluate(g,Q,v,m.w,m.coeff,m.labels[:,0])
    stress=tr._stress(g,Q,v,m,index,a.pair.h)
    flow=tr.Streams(index,index,np.zeros(n,int),np.ones(n),Q,v,state.p,stress)
    packet=tr.Packet(0,side,s,field,m,flow,np.eye(3)[:2])
    return tr.send(packet,a),gradient


def test_exact_constant_T_gradient_and_crossing_guards():
    a=rs.Atlas()
    L,A=_affine(a,0)
    R,_=_affine(a,1)
    slab=rs.Slab(L,R,a)
    assert len(slab.crossings)==1 and len(slab.turning)==1
    tau=.0009
    T=a.pair.gamma*(a.throat.contact+tau+.5*(.01-.1*tau))
    result=slab.sample(T)
    assert result.coverage['covered']==2
    assert result.coverage['uncovered']==2
    assert np.all(result.matter.event[:,0]==T)
    for j,m in enumerate((1,-1)):
        v=np.array([.1,.1,.1*m])
        p=a.pair.boost(m)
        U=p@np.r_[1.,v]
        expected=(p[1:,1:]-np.outer(U[1:]/U[0],p[0,1:]))@(np.eye(3)+tau*A)
        assert_allclose(result.streams.Q[j],expected,atol=4.e-15,rtol=1.e-14)
        assert_allclose(result.velocity[j],U[1:]/U[0],atol=3.e-15)
    assert slab.sample(T+.01).coverage['covered']==0
    assert slab.sample(T-.01).coverage['covered']==0
    with pytest.raises(ValueError,match='increase'):
        rs.Slab(R,L,a)


def _split_packet(a,side,scale):
    data,_=_affine(a,side)
    packet=tr.readback(data,a)
    packet.jump_factor=scale
    m,b=packet.matter,packet.streams
    n=len(m.index)
    jump=np.array([.07,-.04,.01])*(1.+side)
    m.slip[:,0]=side*2.e-5
    m.slip[:,1]=side*7.e-5
    ids=np.r_[m.index,m.index]
    Q=b.Q[ids]
    v=np.vstack((b.v+.75*jump,b.v-.25*jump))
    p=rs.mat.evaluate(m.g[ids],Q,v,m.w[ids],m.coeff[ids],m.labels[ids,0]).p
    tensor=tr._stress(m.g[ids],Q,v,m,ids,a.pair.h)
    packet.streams=tr.Streams(np.arange(2*n),ids,np.repeat([1,2],n),
                              np.repeat([.25,.75],n),Q,v,p,tensor)
    return tr.send(packet,a)


@pytest.mark.parametrize('scale',[1.,.75])
def test_mixed_slip_interpolates_the_canonical_rate(scale):
    a=rs.Atlas()
    left,right=(_split_packet(a,j,scale) for j in (0,1))
    slab=rs.Slab(left,right,a)
    z=.23
    # The two primary centroids have constant boost rates. A fraction z
    # of their own lab interval is also z of their central interval.
    t=(1.-z)*slab.l.lab.event[:,0]+z*slab.r.lab.event[:,0]
    sample=slab.sample_events(t)
    assert len(sample.source)==2
    desired=z*z*(3.-2.*z)*np.array([2.e-5,7.e-5])
    desired+=.002*scale*(z*(1.-z)**2-2.*z*z*(1.-z))*np.array([.07,-.04])
    assert_allclose(sample.matter.slip,np.broadcast_to(desired,(2,2)),atol=2.e-16)
    bad=dict(right)
    bad[-1]=_split_packet(a,1,1.75-scale)[-1]
    with pytest.raises(ValueError,match='surface quadratures'):
        tr.readback(bad,a)
    changed=rs.Slab(left,_split_packet(a,1,1.75-scale),a)
    assert changed.counts['changed_quadrature']>0 and len(changed.i)==0


def _packet(c,a):
    return tr.send(tr.capture(c,a),a)


def _errors(slab,truth):
    m=tr._join(truth[-1].matter,truth[1].matter)
    b=tr._join(truth[-1].streams,truth[1].streams)
    x=slab.sample_events(m.event[:,0])
    assert np.array_equal(x.source,m.index)
    assert np.array_equal(x.matter.labels,m.labels)
    assert np.array_equal(x.streams.label,b.label)
    err={k:float(np.max(abs(getattr(x.streams,k)-getattr(b,k)))) for k in ('Q','v','P','T')}
    err['D']=float(np.max(abs(x.matter.D-m.D)))
    err['metric']=float(np.max(abs(x.matter.g-m.g)))
    return err


def test_both_real_ends_and_partial_coverage():
    logs=Path(__file__).resolve().parent/'logs'/'common'/'trace_d6'
    files=[logs/f'checkpoint_{j:08d}.npz' for j in (0,10)]
    if not all(p.exists() for p in files):
        pytest.skip('retained impact checkpoints unavailable')
    a=rs.Atlas()
    left,right=[_packet(solver.Collision.load(p),a) for p in files]
    s=rs.Slab(left,right,a)
    for donor in (left,right):
        errors=_errors(s,donor)
        print('endpoint',errors)
        assert errors['Q']<2.e-14 and errors['P']<1.e-13 and errors['T']<1.e-11
    for offset in (.000125,.000235):
        T=a.pair.gamma*(a.throat.contact+offset)
        out=s.sample(T)
        report=out.coverage
        print('shared T',T,report,'D',np.max(abs(out.matter.D)))
        assert np.all(out.matter.event[:,0]==T)
        assert report['minus']==report['plus']>0
        assert report['covered']+report['uncovered']==report['left']
        assert report['uncovered']>0 and np.max(abs(out.matter.D))>0.
        b,m=out.streams,out.matter
        j=b.label
        v=rs.mat.velocity(m.g[j],b.Q,b.P,m.w[j],m.coeff[j],m.labels[j,0])
        assert_allclose(v,b.v,atol=1.e-14)
    assert s.sample(T-.01).coverage['too_early']==len(s.i)
    assert s.sample(T+.01).coverage['too_late']==len(s.i)


def test_held_out_loaded_step():
    a=rs.Atlas()
    mesh=solver.Mesh(pitch=.003,tangent=.014,negative=16,positive=5,layers=6,
                     depth=.0003,dx=.006,integrate_weight=True,wall=3)
    c=solver.Collision(a.throat,mesh,mixed=True)
    frames=[]
    for t in np.arange(10,15)*1.e-6:
        c.advance(float(t))
        assert c.t==t
        frames.append(_packet(c,a))
    assert np.max(abs(c.state[-1]))>0. and np.max(abs(c.state[2]))>0.
    coarse=_errors(rs.Slab(frames[0],frames[4],a),frames[2])
    fine=_errors(rs.Slab(frames[1],frames[3],a),frames[2])
    print('held-out middle step',coarse,fine)
    for key in ('D','v','Q','P','T'):
        assert fine[key]<.7*coarse[key]
