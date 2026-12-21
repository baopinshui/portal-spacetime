"""Regression tests on actual CUDA kernels including the coarse/fine join."""
import numpy as np
import adaptive, adaptive_io, ale, geometry, production, subcycle, rim_prolong
from solver import Config, Solver, cp


def grid(amp=0.):
    c=Config(sx=12,sy=14,nz=12,dt=.006,amp=amp)
    q=adaptive.build(c,adaptive.Policy(epoch=16),rim_planes=24)
    def refine(axis,r):
        m=.5*(r[1:]+r[:-1])
        return np.sort(np.r_[axis,m[(abs(m)>.9)|(abs(m)<.2)]])
    q.adapt(refine(q.x,q.rx),refine(q.y,q.ry))
    return q


def test_equilibrium_and_initial_data():
    for amp in (0.,.001):
        q=grid(amp)
        s=Solver(q.c,mesh=q,cut=True,causal=True)
        if amp:
            k=s.U[10].get()
            assert np.any(k) and np.all(k[q.ox:-q.ox,q.oy:-q.oy][abs(q.x[q.ox:-q.ox])>.999999]==0)
            assert np.array_equal(k,-s.U[14].get())
        else:
            for _ in range(4):
                s.evolve()
                q.info['times'].append(q.info['times'][-1]+q.dt)
            assert abs(s.U.get()).max()<1.e-13
            assert abs(s.M.get()).max()<1.e-13
            d=s.diagnostics(stride=1)
            assert d['constraint_rms']<1.e-12
            assert 0.<d['material_acoustic_courant']<=d['material_courant']
        del s


def test_signed_transpose_and_covariant_conversion():
    q=grid()
    # Give both phases different subcell translations, seam offsets, and
    # nonzero ALE offsets. Exercise the actual C++ stress accumulation.
    q.info['ale_axes']=[(r+.03*np.cos(r)).tolist() for r in (q.rx,q.ry)]
    for a,ref in zip(q.info['ale_axes'],(q.rx,q.ry)):a[0],a[-1]=ref[0],ref[-1]
    s=Solver(q.c,mesh=q,cut=True,causal=True,warn_surface=True)
    rng=np.random.default_rng(9841)
    m=s.M.get()
    for i,h in enumerate((q.dx,q.dy,q.dz)):
        m[i]=h*np.array([.213,-.618])[:,None,None,None]
    # Stretch across a coarse bin in both directions. The transpose must
    # include every receiving node, also beyond the usual +/- one bin.
    m[0,:,6:]+=1.23*q.dx
    m[1,:,:7]-=.94*q.dy
    s.M.set(m)
    U=rng.normal(0,1.e-4,s.U.shape)
    s.U.set(U)
    s._matter(0.)
    s._check('signed deposit')
    values=s.buf[30:40].get()
    projected=s.T.get()
    def widths(a,h):return np.gradient(a)/h
    area=widths(q.x,q.dx)[:,None,None]*widths(q.y,q.dy)[None,:,None]
    norm=abs(values).sum((1,2,3,4))
    x,y=ale.labels(q)
    def center(r,d):
        a=np.moveaxis(m[d],d+1,0)+r[:,None,None,None]
        ends=np.concatenate((a[:1],.5*(a[1:]+a[:-1]),a[-1:]))
        return np.moveaxis(.5*(ends[1:]+ends[:-1]),0,d+1)
    for p,b in ((1.,1.),(q.x[:,None,None],center(x,0)),(q.y[None,:,None],center(y,1))):
        err=(projected*p*area).sum((1,2,3))-(values*b).sum((1,2,3,4))
        assert abs(err/norm).max()<1.e-13
    # Virtual work against an independent CPU integral on the same grid.
    u=rng.standard_normal(U.shape)
    coef=ale.coefficients(q)
    pair=np.triu_indices(4)
    mult=np.where(pair[0]==pair[1],1.,2.)
    lhs=(projected*u[:10]*area).sum((1,2,3))*mult
    rhs=np.zeros(10)
    for ph in (0,1):
        dis=np.ascontiguousarray(m[:,ph].reshape(6,-1))
        for i,j,k in np.ndindex(q.body):
            g=np.zeros((4,4))
            ale._rim_sample((q.dx,q.dy,q.dz),q.body,dis,(i*q.my+j)*q.c.nz+k,i,j,
                            coef,u,g,q.x,q.y,tuple(q.info['rim']['limits']))
            rhs+=g[pair]*mult*values[:,ph,i,j,k]
    assert abs((rhs-lhs)/norm).max()<1.e-13
    # Check the receiver's lowered tensor against a direct matrix product,
    # including the restored physical reference and both phase signs.
    s.stage(check=True)
    s._check('stress conversion')
    ref=geometry.metric(q.x[:,None],q.y[None,:],q.D)[0].transpose(2,3,0,1)
    vol=np.sqrt(-np.linalg.det(ref))
    actual=s.T.get()
    g=np.repeat(ref[:,:,None],q.c.nz,axis=2)
    g[...,pair[0],pair[1]]+=np.moveaxis(U[:10],0,-1)
    g[...,pair[1],pair[0]]=g[...,pair[0],pair[1]]
    upper=np.zeros_like(g)
    for k,(a,b) in enumerate(zip(*pair)):
        name=f'upbar{a}{b}'
        base=s.bg[s.gravity_names.index(name)].get() if name in s.gravity_names else 0.
        upper[...,a,b]=upper[...,b,a]=projected[k]-s.restT[k].get()[...,None]+(vol*base)[...,None]
    refstress=(g@upper@g)/np.sqrt(-np.linalg.det(g))[...,None,None]
    np.testing.assert_allclose(actual,np.moveaxis(refstress[...,pair[0],pair[1]],-1,0),rtol=1.e-12,atol=1.e-13)


def test_adaptive_migration_archive_restart(tmp_path):
    c=Config(sx=12,sy=12,nz=12,dt=.006,amp=.002)
    p=adaptive.Policy(epoch=16)
    base=adaptive.build(c,p,smart=True)
    s=Solver(c,mesh=base,cut=True,causal=True)
    info=base.info
    state=s.snapshot()
    del s
    # Manufactured compressed cross-section, both phases, exact v5 checkpoint shape.
    state['material'][0]=-.30*base.rx[None,:,None,None]
    state['material'][1]=-.32*base.ry[None,None,:,None]
    a,b,origin=tmp_path/'upgrade',tmp_path/'restart',tmp_path/'prior'
    opts=dict(checkpoint_every=2,check_every=2,stride=2,raw=False,window=2,tol=1.e-8,
              warn_surface=True,reserve=0)
    production.evolve(c,p,origin,2,restart=(0,info,state),v5=True,**opts)
    old=adaptive_io.load_checkpoint(origin)
    out=production.evolve(c,p,a,4,restart=old,rim_planes=16,**opts)
    assert out['last']==6
    step,mid,data=adaptive_io.load_checkpoint(a/'checkpoint_000000000004.npz')
    assert 0<sum(mid['rim']['total'])<=16
    production.evolve(c,p,b,2,restart=(step,mid,data),**opts)
    _,old,prev=adaptive_io.load_checkpoint(a)
    _,new,tail=adaptive_io.load_checkpoint(b)
    assert old['axes_xy']==new['axes_xy'] and old['times'][2:]==new['times']
    for k in tail:np.testing.assert_allclose(tail[k],prev[k],atol=3.e-14,rtol=1.e-12)
    with adaptive_io.ArchiveReader([origin,a,b]) as reader:
        assert reader.last==6 and np.all(np.diff(reader.knots)>0)
        assert np.isfinite(reader.at(reader.knots[-1],(0.,.17,0.))).all()
        assert np.max(abs(reader.frame(6)[:10]-tail['metric'][:10]))<1.01e-8


def test_frozen_symbol_and_harmonic_completion():
    # Test the two symbols independently, including at g_00=0 and g^nn=0.
    from constraints import _project, _SLOT
    rng=np.random.default_rng(827)
    for axis in (0,1):
        n=axis+1
        h=.04
        shifts=np.array([(0.,0.),(0.,1.),(1.,0.),(1.,.5),(1.-1.e-9,.2),
                         (1.+1.e-9,.2),(-1.5,.1),(2.,.5)])
        count=len(shifts)+20
        L=np.eye(3)[:,:,None]+.1*rng.normal(size=(3,3,count))
        L[:,:,:len(shifts)]=np.eye(3)[:,:,None]
        spatial=np.einsum('ikn,jkn->ijn',L,L)
        alpha=1.+.1*rng.random(count)
        alpha[:len(shifts)]=1.
        beta=rng.normal(size=(3,count))
        beta[:,:len(shifts)]=0.
        beta[[axis,1-axis],:len(shifts)]=shifts.T
        g=np.empty((4,4,count))
        g[1:,1:]=spatial
        g[0,1:]=g[1:,0]=np.einsum('ijn,jn->in',spatial,beta)
        g[0,0]=(g[0,1:]*beta).sum(0)-alpha**2
        inv=np.linalg.inv(g.transpose(2,0,1)).transpose(1,2,0)
        assert g[0,0,1]==0. and inv[n,n,1]>0.
        assert g[0,0,2]==0. and inv[n,n,2]==0.
        assert g[0,0,3]>0. and inv[n,n,3]==0.
        assert inv[n,n,4]>0. and inv[n,n,5]<0.
        c=rng.normal(size=count)
        p=rng.normal(size=(3,count))
        du,fraction=rim_prolong._metric_response(g,inv,axis,h,c)
        dv=rim_prolong._velocity_response(g,inv,axis,h,p)
        # With zero shift the old exact coordinate-observer fit is retained.
        np.testing.assert_allclose(du[:,0][_SLOT],np.eye(4)*h*h*c[0]/8.,atol=1.e-18)
        assert np.all(du[:,2:4]==0.) and np.all(fraction[2:4]==0.)
        assert np.all((fraction>=0.)&(fraction<=1.+1.e-15))
        A=np.linalg.inv(spatial.transpose(2,0,1))[:,axis,axis]
        r=beta[axis]**2/(alpha**2*A)
        expected_fraction=(1.-r)**2/((1.-r)**2+r**2)
        np.testing.assert_allclose(fraction,expected_fraction,atol=1.e-15)
        for term,k in ((du,n),(dv,0)):
            u=term[_SLOT]
            gauge=np.einsum('an,abn->bn',inv[k],u)
            gauge[k]-=.5*np.einsum('abn,abn->n',inv,u)
            np.testing.assert_allclose(gauge,0.,atol=2.e-15)
        jets=np.zeros((4,4,10,count))
        zeros=np.zeros((4,4,4,count))
        jets[n,n]=-8*du/h**2
        energy=_project(g,zeros,jets)[0]
        np.testing.assert_allclose(energy,g[0]*(c*expected_fraction/alpha**2),atol=5.e-14)
        jets[n,n]=0.
        jets[n,0]=jets[0,n]=dv/h
        momentum=_project(g,zeros,jets)[0]
        np.testing.assert_allclose(momentum,np.vstack(((beta*p).sum(0),p)),atol=5.e-14)


def test_prolongation_crossing_and_endpoint_momentum():
    # A single bisected interval has lap=3/4, lift=1/3 on each end,
    # and grad=(3/8,-3/8). Different endpoint shifts make the momentum
    # lift observable even when the midpoint can correct only part of H.
    from constraints import _points, _project, _SLOT
    h=.2
    x=h*np.array([-2.5,-1.5,-.5,0.,.5,1.5,2.5])
    y=h*np.arange(-3,4)
    beta=np.array([0.,.8,1.,1.2,-1.5,1.+1.e-8])
    D=12.
    dz=2.*np.pi*D/len(beta)
    info=dict(axes_xy=(x,y),spacing=(.001,h,h,dz),D=D,rim=dict(limits=[1,1],added=[1,0]))
    old=(np.delete(x,3),y)
    U=np.zeros((20,len(x),len(y),len(beta)))
    U[1]=beta+.4*x[:,None,None]
    U[0]=U[1]**2
    before=U.copy()
    T=np.zeros_like(U[:10])
    T[0,3]=.25
    T[1,2]=-.3
    base,grad=geometry.metric(x[:,None],y[None,:],D)
    a=np.repeat([3,2,4],len(beta))
    b=np.full_like(a,3)
    k=np.tile(np.arange(len(beta)),3)
    raw=_points(U,T,h,h,dz,x,y,D,base,grad,a,b,k,True)[4:].reshape(4,3,-1)
    H=raw[0]-U[1,[3,2,4],3]*raw[1]
    c=.75*(H[0]-.5*(H[1]+H[2]))
    attained=c*(1.-beta**2)**2/((1.-beta**2)**2+beta**4)
    expected_p=-.375*(raw[1:,1]-raw[1:,2])
    expected_p[0]+=.375*(U[1,2,3]-U[1,4,3])*attained/3.
    with np.errstate(divide='raise',invalid='raise',over='raise'):
        result=rim_prolong.correct(U,T,info,old)
    assert result['min_energy_fraction']==0. and np.isfinite(U).all()
    np.testing.assert_array_equal(np.delete(U,3,axis=1),np.delete(before,3,axis=1))
    detail=U[:,3,3]-before[:,3,3]
    g=base[:,:,3,3,None]+before[:10,3,3][_SLOT]
    jets=np.zeros((4,4,10,len(beta)))
    jets[1,1]=-8*detail[:10]/h**2
    jets[1,0]=jets[0,1]=detail[10:]/h
    actual=_project(g,np.zeros((4,4,4,len(beta))),jets)[0]
    np.testing.assert_allclose(actual[0]-beta*actual[1],-attained,atol=4.e-13)
    np.testing.assert_allclose(actual[1:],expected_p+g[0,1:]*attained,atol=4.e-13)
    # Indefinite slices or vanishing lapse remain hard failures.
    for component in (0,4):
        bad=before.copy()
        bad[component,3,3,0]=1. if component==0 else -2.
        with np.testing.assert_raises(FloatingPointError):
            rim_prolong.correct(bad,T,info,old)


def test_rim_subcycle_and_support():
    c=Config(sx=12,sy=12,nz=12,dt=.004,amp=.001)
    q=adaptive.build(c,adaptive.Policy(epoch=16),rim_planes=16)
    axes=[]
    for d,(r,h) in enumerate(((q.rx,q.dx),(q.ry,q.dy))):
        outer=adaptive._grow(r,h,q.D,d,11.5,adaptive.Policy())
        mids=.5*(r[:-1]+r[1:])
        axes.append(np.sort(np.r_[outer,mids[:3],mids[-3:]]))
    q.adapt(*axes)
    distance=subcycle.distance(q)
    assert distance is not None
    s=Solver(c,mesh=q,cut=True,causal=True)
    s._matter(0.)
    assert np.max(abs(s.T.get()[:,distance>-3]))==0.
    two=subcycle.Subcycle(s)
    sync=Solver(c,s.snapshot(),mesh=q,cut=True,causal=True)
    for step in range(2):
        q.info['times'].append((step+1)*q.dt)
        two.evolve()
        if not step:assert two.pending
        sync.evolve()
    assert not two.pending
    np.testing.assert_allclose(sync.M.get(),s.M.get(),atol=3.e-15)
    np.testing.assert_allclose(sync.U.get()[:,distance<=0],s.U.get()[:,distance<=0],atol=3.e-15)


def test_refined_collar_both_exteriors_and_ray(tmp_path):
    # The Cartesian boundary exchanges with a refined meridional chart.
    # At late time use exact static data with a nonuniform gravity lattice.
    import blocks,atlas_replay
    c=Config(sx=12,sy=12,nz=12,amp=0.,radius_m=1.2,dt=.004)
    p=adaptive.Policy(epoch=2)
    start=6000
    q=adaptive.build(c,p,start,rim_planes=12)
    def insert(axis,ref):
        m=.5*(ref[1:]+ref[:-1])
        return np.sort(np.r_[axis,m[:2],m[-2:]])
    q.adapt(insert(q.x,q.rx),insert(q.y,q.ry))
    q.info['rim']['total']=[4,4]
    spec=blocks.layout(q)
    q.info.update(model=production.CAUSAL_MODEL,atlas=spec)
    state=dict(metric=np.zeros((20,*q.shape)),material=np.zeros((6,2,*q.body)),
               exterior=np.zeros((20,blocks.size(spec))))
    out=production.evolve(c,p,tmp_path,4,restart=(start,q.info,state),raw=False,
                          window=2,checkpoint_every=4,tol=1.e-8,reserve=0)
    assert out['last']==start+4
    _,info,data=adaptive_io.load_checkpoint(tmp_path)
    assert info['rim']['total']==[4,4] and info['atlas']['front']>spec['front']
    assert max(abs(v).max() for v in data.values())<1.e-12
    with atlas_replay.Spacetime(tmp_path) as st:
        assert np.isfinite(st.cartesian_at(24.01,0,2.,0.,.5)).all()
        ray=st.backtrace(st.t_max,(1.45,.08,.01),(1.,0.,.01),substeps=2)
        assert abs(ray.null).max()<1.e-8
