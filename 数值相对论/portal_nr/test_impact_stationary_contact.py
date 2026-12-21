"""Absolute drift, reference contact, inertial frame changes and wave heat."""
from types import SimpleNamespace as Namespace
import numpy as np
from numpy.testing import assert_allclose,assert_array_equal
import pytest
if __package__:
    from . import impact_stationary_contact as sc,impact_elastic_trial as trial
    from . import test_impact_heat_wave as samples,test_impact_ring_heat as ring
else:
    import impact_stationary_contact as sc,impact_elastic_trial as trial
    import test_impact_heat_wave as samples,test_impact_ring_heat as ring

mat,trace=sc.mat,sc.trace

def encounter(*,shift=(0.,0.,0.),separate=False):
    shape=(2,2,2,2,2)
    mesh=Namespace(shape=shape,surface=shape[:-1],wall=0,negative=0,normal_inertia=True,depth=.1)
    m=Namespace(mesh=mesh,sgn=np.array([1.,-1.])[:,None,None,None,None],
                w=np.ones(shape[1:]),c=np.zeros(shape[1:]+(3,)),vol=np.ones(shape[1:]),
                top=trace.ct.topology(2,2),pair=Namespace(h=.8))
    g=np.broadcast_to(np.diag([-1.18,1.14,1.,.98]),shape+(4,4)).copy()
    g[...,0,2]=g[...,2,0]=-.12
    g[...,1,3]=g[...,3,1]=.07
    g[...,0,0]-=.05*np.linspace(0.,1.,np.prod(shape[1:])).reshape(shape[1:])
    q=np.broadcast_to(np.eye(3),shape+(3,3)).copy()
    q[...,2,1]=.13
    A=np.empty(shape[:-1]+(3,))
    i,j=np.indices((2,2))
    A[:,0]=np.stack((i,j,0.*i),axis=-1)
    A[:,1]=np.stack((.24+i,.51+j,.03+.5*i+.5*j),axis=-1)
    if separate:A[1,1,...,2]+=1.
    A+=np.array(shift)
    X=np.repeat(A[...,None,:],shape[-1],axis=-2)
    X[...,2]+=np.array([-1.,1.])[None,:,None,None,None]*np.array([.1,.25])
    v=np.full_like(X,[.07,-.04,.25])
    v[:,1,...,0]=.14
    v[:,1,...,2]=-.25
    heat=np.full(shape,.11)
    surface=np.full(shape[:-1],.11)
    P=mat.evaluate(g,q,v,m.w,m.c,m.sgn,heat=heat).p
    state=(X,P,A,np.zeros_like(A),heat,surface)
    return m,state,g,q,v

def _front(m,state,G,Q):
    X,P,A,pi,heat,face_heat=state
    p=P[...,0,:]+3.*pi
    args=(m.w[...,0],m.c[...,0,:],m.sgn[...,0])
    v,a=mat.canonical(G[...,0,:,:],Q[...,0,:,:],p,*args,heat=face_heat)
    return v,.25*m.vol[...,0]*(mat._dot(p,v)-a.L)


def test_absolute_thermal_contact():
    m,state,g,q,v=encounter()
    state=state[:-1]+(np.asfortranarray(state[-1]),)
    original=tuple(x.copy() for x in state)
    dt=.1
    out,checks,memory=sc.drift(m,dt,state,g,q,v)
    for x,y in zip(state,original):assert_array_equal(x,y)
    X,P,A,pi,heat,face_heat=state
    Y,R,B,dpi,hot,stored=out
    assert_array_equal(heat,hot)
    assert (stored>=face_heat).all() and (stored>face_heat).any()
    assert_allclose(R[...,0,:]-dpi,P[...,0,:]-pi,atol=1.e-15)
    assert_allclose(4.*Y[...,0,:]-B,4.*X[...,0,:]-A+3.*dt*v[...,0,:],atol=2.e-15)
    before=_front(m,state,g,q)[1]
    after=_front(m,out,g,q)[1]
    assert_allclose((after-before).sum(axis=(1,2,3)),0.,atol=2.e-14)
    for i,report in enumerate(checks):
        ev=report['events']
        assert ev[0,12]==pytest.approx(.06)
        assert (ev[:,11]>0.).all() and report['gap']>-1.e-14
        assert report['error']<1.e-13 and memory[i]
        assert_allclose(np.einsum('ni,nij,nj->n',ev[:,4:8],report['event_out'],ev[:,8:11]),0.,atol=1.e-13)
        J=report['event_momentum']
        assert_allclose(np.cross(J,ev[:,None,8:11]),0.,atol=1.e-15)
        assert_allclose(J.sum(axis=1),0.,atol=1.e-15)
        assert_allclose(np.cross(ev[:,13:].reshape(-1,4,3),J).sum(axis=1),0.,atol=1.e-15)
        w=np.zeros(after[i].size)
        np.add.at(w,ev[:,:4].astype(int),report['event_work']*m.pair.h**2)
        assert_allclose((after-before)[i].ravel(),w,atol=3.e-15)


def test_free_phase_with_no_incident_chart():
    m,state,g,q,v=encounter(shift=(1000.,-700.,54.),separate=True)
    out,checks,memory=sc.drift(m,.1,state,g,q,v)
    assert len(checks[0]['events']) and not len(checks[1]['events'])
    assert checks[0]['gap']>-1.e-13
    assert_array_equal(out[0][1],state[0][1]+.1*v[1])
    for i in (1,3,4,5):assert_array_equal(out[i][1],state[i][1])
    # A checkpoint only needs the returned label/normal records.
    from json import dumps,loads
    va=_front(m,out,g,q)[0]
    v[...,0,:]+=.25*(va-v[...,0,:])
    a=sc.drift(m,1.e-4,out,g,q,v,memory=memory)[0]
    b=sc.drift(m,1.e-4,out,g,q,v,memory=loads(dumps(memory)))[0]
    for x,y in zip(a,b):assert_array_equal(x,y)


def test_clock_and_shift_covariance():
    m,state,g,q,v=encounter()
    dt=.1
    a,C,_=sc.drift(m,dt,state,g,q,v)
    k=.65
    shift=np.array([-.4,.5,-.2])
    J=np.eye(4)
    J[0,0]=k
    J[1:,0]=shift
    b,D,_=sc.drift(m,dt/k,state,J.T@g@J,q,k*v-shift)
    for i,(x,y) in enumerate(zip(a,b)):
        assert_allclose(x-y,dt/k*shift+np.zeros_like(y) if i in (0,2) else 0.,atol=2.e-15)
    for x,y in zip(C,D):
        assert_allclose(x['events'][:,12],k*y['events'][:,12],atol=1.e-14)
        work=k*x['event_work']-x['event_momentum']@shift/m.pair.h**2
        assert_allclose(y['event_work'],work,atol=2.e-14)


def test_real_tilted_mesh_matches_incident_law():
    m=trial.mesh.Volume(trial.Throat(),trial.tilted())
    shape=m.mesh.shape
    # Both algorithms must invert the same absolute momenta.
    m.vround.fill(0.)
    X=np.broadcast_to(m.x,shape+(3,)).copy()
    A=np.broadcast_to(m.xface,shape[:-1]+(3,)).copy()
    state=(X,m.p0.copy(),A,np.zeros_like(A),np.zeros(shape),np.zeros(shape[:-1]))
    dt=1.e-5
    g=np.broadcast_to(m.g0,shape+(4,4))
    Q=np.broadcast_to(m.q0,shape+(3,3))
    v=mat.velocity(g,Q,m.p0,m.w,m.c,m.sgn,heat=state[4])
    out,C,M=sc.drift(m,dt,state,g,Q,v)
    Z,dP,checks=trace.drift(m,0.,dt,np.zeros_like(A),g,Q,m.p0,state[3],sc.ob.rotation(m)[2],
                           centers=X[...,0,:],velocity=v[...,0,:],face_heat=state[5])
    assert M==m.contact_memory
    assert_allclose(out[2],A+dt*Z,atol=1.e-19)
    assert_array_equal(out[3],dP)
    for old,new in zip(checks,C):
        assert len(old['events'])>0
        for key,value in old.items():assert_allclose(new[key],value,rtol=2.e-14,atol=1.e-20)


@pytest.mark.parametrize('length',[None,1.7])
def test_wave_matches_reference_and_flux(length):
    rng=np.random.default_rng(182)
    m,state=samples._sample(lambda x:rng.uniform(-.25,.25,x.shape),skew=True)
    D,P,slip,pi,heat,surface=state
    absolute=(m.x+D,P,m.xface+(D[...,0,:]+slip),pi,heat,surface)
    records=[]
    def options(storage):
        def record(*data):storage.append(data)
        return dict(length=length,transfer=record,flux=record,work=record)
    old,report=sc.waves.wave(m,0.,state,None,None,.2,.25,**options(records))
    current=[]
    actual,now=sc.wave(m,.2,absolute,m.metric(),m.q0,**options(current))
    assert now==report and now['peak_increment']>0. and now['active_edges']>0
    for i in (1,3,4,5):assert_array_equal(old[i],actual[i])
    assert len(records)==len(current)>0
    for a,b in zip(records,current):
        for x,y in zip(a,b):assert_array_equal(x,y)


@pytest.mark.parametrize('length',[None,1.7])
def test_reference_motion_does_not_heat_and_absolute_work_is_balanced(length):
    rng=np.random.default_rng(184)
    m,state=samples._sample(lambda x:rng.uniform(-.26,.26,x.shape),skew=True)
    D,P,slip,pi,heat,surface=state
    X,A=m.x+D,m.xface+(D[...,0,:]+slip)
    g,q=m.metric(),m.q0
    reference=rng.uniform(.06,.25,X.shape)
    rigid=mat.evaluate(g,q,reference,m.w,m.c,m.sgn,heat=heat).p
    frozen=(X,rigid,A,np.zeros_like(pi),heat,heat[...,0])
    still,report=sc.wave(m,.2,frozen,g,q,bias=reference,length=length)
    assert report['peak_increment']==0.
    for a,b in zip(still,frozen):assert_array_equal(a,b)
    absolute=(X,P,A,pi,heat,surface)
    updates=[]
    result,report=sc.wave(m,.2,absolute,g,q,bias=reference,length=length,
                          work=lambda x,dH:updates.append(dH))
    assert report['energy_error']<5.e-13 and min(report['heat_added'])>0.
    assert abs(np.concatenate(updates).sum())<5.e-13
    assert (result[4]>=heat).all() and (result[5]>=surface).all()
    before=samples._measure(m,state)
    after=samples._measure(m,(D,result[1],slip,*result[3:]))
    assert_allclose(after,before,atol=1.e-11,rtol=1.e-13)


@pytest.mark.parametrize('length',[None,.16])
def test_periodic_collar_reference_and_work(length):
    grid=ring._grid(7)
    m=grid.ring
    rng=np.random.default_rng(89)
    D,P=grid.state[2:]
    P[:]=rng.normal(size=P.shape)*.2
    sampled=ring.ring._sample(grid,None,None)
    _,_,Q,_,G=sampled
    velocity=mat.velocity(G,Q,P+m.p0,m.w,m.coeff,m.sign,heat=m.heat)
    old=P.copy()
    quiet=ring.ring.wave(grid,m.vol,.001,.25,sampled=sampled,bias=velocity,length=length)
    assert_array_equal(P,old)
    assert quiet['peak_heat']==0.
    before=ring._energy(m,G,Q,P)
    bias=rng.uniform(-.05,.05,D.shape)
    report=ring.ring.wave(grid,m.vol,.001,.25,sampled=sampled,bias=bias,length=length)
    after=ring._energy(m,G,Q,P)
    delta=((after-before)*m.vol).reshape(2,-1).sum(1)
    assert_allclose(delta,0.,atol=2.e-15)
    assert min(report['heat_added'])>0. and report['energy_error']<1.e-18
