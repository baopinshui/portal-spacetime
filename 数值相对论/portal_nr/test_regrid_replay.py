"""CPU-only checks for continuous collar reconstruction over nested regrids."""
import numpy as np
import pytest

if __package__:
    from . import adaptive_io as io
else:
    import adaptive_io as io


D=12.
N=17
A=np.arange(-11,6,dtype=float)*.2
B=np.sort(np.r_[A,-2.7,-2.45,-.1,.1,.3,1.3,1.6])
C=np.sort(np.r_[B,-.05,.05,.15])
Q=np.array([.052,-.084,-.02])
DT=.01
T=np.arange(21)*DT
V=np.r_[0.,np.cumsum(DT*(1.+.16*np.sin(np.arange(20))))]


def _write(root,segments,*,raw=True,times=T,dynamic=False,component=None):
    first,last=segments[0][0],segments[-1][1]
    with io.AdaptiveArchive(root,first,last-first,window=2,workers=1,raw=raw,tol=1.e-9) as archive:
        for i,j,axis,mode in segments:
            mesh=dict(model='regrid-test',D=D,axes_xy=[axis.tolist(),axis.tolist()],
                      material_shape=[3,3,N],origin=[0.,axis[0],axis[0],0.],
                      spacing=[DT,.2,.2,2*np.pi*D/N],smart_time=True,times=times[i:j+1].tolist(),
                      clock=dict(step=i,tau=times[i],nominal=DT))
            if mode:
                mesh['adm_transfer']=True
                mesh['continuous']={} if component is None else {'component_join_step':component}
            x,y,z=np.ix_(axis,axis,np.arange(N)*2*np.pi/N)
            d=np.sin(16*x+2*y)*np.cos(z)+.1*np.sin(24*y)
            with archive.segment(mesh,i,j-i) as part:
                for k in range(i,j+1):
                    a=np.zeros((20,len(axis),len(axis),N))
                    t=times[k] if dynamic else 0.
                    a[1]=.04*(1.+2.*t)*d
                    a[4]=.04*np.sin(9.*x-7.*y+z)
                    a[7]=.02*np.cos(7.*y)
                    if dynamic:a[11]=.08*d
                    part.push(k,a,lambda:dict(metric=a),{})


def _check_jet(r,t):
    ref=r.at(t,Q)
    for j,h in enumerate(np.eye(4)*1.e-6):
        a,b=np.r_[t,Q]-h,np.r_[t,Q]+h
        fd=(r.at(b[0],b[1:])[0]-r.at(a[0],a[1:])[0])/(2.e-6)
        np.testing.assert_allclose(ref[j+1],fd,atol=4.e-8,rtol=1.e-6)


@pytest.mark.parametrize('raw',[True,False])
def test_static_grid_pulse(tmp_path,raw):
    _write(tmp_path,[(0,3,A,True),(3,13,B,True)],raw=raw)
    with io.ArchiveReader(tmp_path,capacity=2) as r,io.ArchiveReader(tmp_path,regrid_steps=0) as direct:
        np.testing.assert_array_equal(r.frame(3),direct.frame(3))
        np.testing.assert_array_equal(r.frame(6),direct.frame(6))
        old=direct.at(T[2],Q)
        new=direct.at(T[3],Q)
        mismatch=new[0,0,1]-old[0,0,1]
        assert abs(mismatch)>.01
        pulse=direct.at(2.5*DT,Q)[1,0,1]
        assert pulse==pytest.approx(1.5*mismatch/DT,abs=1.e-6)
        np.testing.assert_allclose(r.at(2.5*DT,Q),old,atol=1.e-7)
        np.testing.assert_allclose(r.at(T[3],Q),old,atol=1.e-7)
        np.testing.assert_array_equal(r.at(T[11],Q),direct.at(T[11],Q))
        rates=np.array([r.at(t,Q)[1,0,1] for t in np.linspace(T[2],T[12],41)])
        assert np.max(abs(rates))==pytest.approx(1.875*abs(mismatch)/(8.*DT),abs=1.e-6)
        assert np.min(rates*np.sign(pulse))>=-1.e-6
        r.regrid_steps=0
        np.testing.assert_array_equal(r.at(2.5*DT,Q),direct.at(2.5*DT,Q))


def test_overlapping_handoffs(tmp_path):
    _write(tmp_path,[(0,2,A,True),(2,5,B,True),(5,16,C,True)],times=V)
    with io.ArchiveReader(tmp_path) as r,io.ArchiveReader(tmp_path,regrid_steps=0) as direct:
        a,b,c=[direct.at(V[k],Q)[0,0,1] for k in (0,2,5)]
        for k,t in enumerate(V[:17]):
            val,slope=a,0.
            for start,delta in [(2,b-a),(5,c-b)]:
                interval=V[start+8]-V[start]
                u=np.clip((t-V[start])/interval,0.,1.)
                val+=delta*u**3*(10.-15.*u+6.*u*u)
                slope+=delta*30.*u**2*(1.-u)**2/interval
            np.testing.assert_allclose(r.at(t,Q)[:2,0,1],[val,slope],atol=2.e-14)
        for k in (2,4,5,7,10,13):
            knot=r.at(V[k],Q)
            for side in (-1.,1.):
                np.testing.assert_allclose(r.at(V[k]+side*1.e-11,Q),knot,atol=1.e-8)
            _check_jet(r,.5*(V[k]+V[k+1]))


def test_component_restart_single_and_chained(tmp_path):
    first,second=tmp_path/'old',tmp_path/'new'
    _write(first,[(0,3,A,False)],dynamic=True,times=V)
    _write(second,[(3,6,A,True),(6,18,B,True)],component=3,dynamic=True,times=V)
    with io.ArchiveReader([first,second]) as chain,io.ArchiveReader(second) as solo,io.ArchiveReader(first) as old:
        np.testing.assert_allclose(chain.at(V[3],Q),old.at(V[3],Q),atol=1.e-14)
        for t in (V[3],V[4],V[6],V[9],.5*(V[6]+V[7]),V[17]):
            np.testing.assert_array_equal(chain.at(t,Q),solo.at(t,Q))
        for k in (3,6,8,12):
            _check_jet(chain,.5*(V[k]+V[k+1]))
            # No change in the samples or time derivatives at inherited nodes.
            q=(A[10],A[11],0.)
            direct=chain._grid(k)._spatial_jets(k,q,k,adm_output=False)
            a=chain.at(V[k],q)[:2]
            np.testing.assert_allclose(a[:,*np.triu_indices(4)],direct[:,:,0],atol=1.e-14)


def test_incomplete_transition(tmp_path):
    _write(tmp_path,[(0,2,A,True),(2,3,B,True)])
    with io.ArchiveReader(tmp_path) as r,io.ArchiveReader(tmp_path,regrid_steps=0) as direct:
        a,b=[direct.at(T[k],Q)[0,0,1] for k in (1,2)]
        u=1./8
        assert r.at(T[3],Q)[0,0,1]==pytest.approx(a+(b-a)*u**3*(10.-15.*u+6.*u*u))
        with pytest.raises(ValueError,match='outside recorded times'):
            r.at(T[4],Q)


def test_missing_nodes_not_silently_lost(tmp_path):
    _write(tmp_path,[(0,2,B,True),(2,4,A,True)])
    with pytest.raises(ValueError,match='nested'):
        io.ArchiveReader(tmp_path)
    with io.ArchiveReader(tmp_path,regrid_steps=0) as r:
        assert np.isfinite(r.at(T[2],Q)).all()


def _atlas(root,component):
    from itertools import product
    if __package__:
        from . import exterior_io
        from .test_atlas_replay import _nodes
    else:
        import exterior_io
        from test_atlas_replay import _nodes
    keys=list(product((0,1),range(-1,5),(-1,0),(-1,0)))
    a=np.linspace(-8.,8.,17)
    with io.AdaptiveArchive(root,0,17,window=2,raw=True) as archive:
        for i,j in [(0,2),(2,9),(9,12),(12,17)]:
            spec=dict(n=6,h=1.,cut=4.5,front=16.,base=keys,
                      fine=[k for k in keys if k[1]==3] if (component or 2<=i<12) else [])
            info=dict(model='atlas-test',D=D,axes_xy=[a.tolist(),a.tolist()],clearance=5.6,
                      spacing=[DT,1.,1.,2*np.pi*D/8],origin=[0.,-8.,-8.,0.],atlas=spec)
            if i or not component:
                info.update(continuous={},adm_transfer=True)
            blocks=[]
            for name,n in [('base',6),('fine',12)]:
                _,x,y,z=[v.ravel() for v in _nodes(spec[name],n)]
                b=np.zeros((20,x.size))
                if component:
                    b[4]=.4*np.sin(1.8*x+1.3*y)
                    b[3]=.1*np.sin(1.7*x+z)
                elif name=='fine':b[1]=.03
                blocks.append(b)
            state=np.concatenate(blocks,axis=1)
            f=np.zeros((20,len(a),len(a),8))
            with archive.segment(info,i,j-i) as part:
                for k in range(i,j+1):
                    exterior_io.write(part,k,state)
                    part.push(k,f,lambda:dict(metric=f),{})


def test_cartesian_component_and_overlap(tmp_path):
    if __package__:from . import atlas_replay
    else:import atlas_replay
    _atlas(tmp_path,True)
    with atlas_replay.Spacetime(tmp_path) as st,atlas_replay.Spacetime(tmp_path,regrid_steps=0) as old:
        for q in ((D+7.22,1.51,1.4),(D+4.86,.11,.12)):
            before=old.cartesian_at(T[1],0,*q)
            assert abs(before[0]-old.cartesian_at(T[2],0,*q)[0]).max()>1.e-4
            for t in [T[1],1.5*DT,T[2]]:
                np.testing.assert_allclose(st.cartesian_at(t,0,*q),before,atol=2.e-13)
            t=5.3*DT
            ref=st.cartesian_at(t,0,*q)
            for j,h in enumerate(np.eye(4)*1.e-6):
                a,b=np.r_[t,q]-h,np.r_[t,q]+h
                fd=(st.cartesian_at(b[0],0,*b[1:])[0]-st.cartesian_at(a[0],0,*a[1:])[0])/(2.e-6)
                np.testing.assert_allclose(ref[j+1],fd,atol=1.e-7)
            np.testing.assert_allclose(st.cartesian_at(T[10],0,*q),old.cartesian_at(T[10],0,*q),atol=1.e-14)


def test_cartesian_child_appearance_and_retirement(tmp_path):
    if __package__:from . import atlas_replay
    else:import atlas_replay
    _atlas(tmp_path,False)
    q=(D+8.5,1.7,1.55)
    with atlas_replay.Spacetime(tmp_path,regrid_steps=4) as st:
        def sample(t):return st.cartesian_at(t,0,*q)[:2,0,1]
        for t in (1.5*DT,T[2],T[12],12.5*DT):
            np.testing.assert_allclose(sample(t),0.,atol=1.e-14)
        np.testing.assert_allclose(sample(T[7]),[.03,0.],atol=1.e-13)
        for k,sign in [(4,1),(10,-1)]:
            np.testing.assert_allclose(sample(T[k]),[.015,sign*.03*1.875/(4*DT)],atol=1.e-13)
        st.reader.regrid_steps=0
        np.testing.assert_allclose(sample(T[2]),[.03,0.],atol=1.e-13)


def _migration_archive(root,change=''):
    """Minimal old and new checkpoint pair, without a solver or GPU."""
    import zlib
    paths=[root/'v6',root/'v8']
    m=np.zeros((6,2,4,4,8))
    m[0]=.002
    m[3:]=.01
    n=m.copy()
    n[4]+=.00002
    report=dict(velocity_crc32=[zlib.crc32(m[3:]),zlib.crc32(n[3:])],
                max_scaled_defect=3.e-16,min_normal_margin=.9,max_abs_delta_v2=.00002)
    if change=='position':n[2,0,0,0,0]+=.001
    if change=='velocity':n[4,1,1,1,1]+=.000001
    if change=='donor':m[4,1,1,1,1]+=.000001
    if change=='defect':report['max_scaled_defect']=1.2e-10
    if change=='clock':report['min_normal_margin']=0.
    for k,(path,data) in enumerate(zip(paths,[m,n])):
        a=np.linspace(-1.,1.,6).tolist()
        labels=np.linspace(-1.,1.,4).tolist()
        mesh=dict(model='migration-test',D=D,axes_xy=[a,a],ale_axes=[labels,labels],
                  material_shape=[4,4,8],origin=[0.,-1.,-1.,0.],spacing=[DT,.4,.4,2*np.pi*D/8])
        frame=np.zeros((20,6,6,8))
        exterior=np.zeros((20,5))
        if k:
            mesh.update(adm_transfer=True,continuous={'component_join_step':758},
                        rim={'added':[0,0]},adm_migration=report)
            if change=='marked':mesh['continuous']['component_join_step']=759
            if change=='labels':labels[1]+=.0001
            if change=='grid':a[2]+=.0001
            if change=='rim':mesh['rim']['added']=[2,0]
            if change=='field':frame[3,3,3,2]+=.001
            if change=='slope':frame[15,2,2,2]+=.001
            if change=='exterior':exterior[0,0]=.0001
            if change=='missing':mesh.pop('adm_migration')
        elif change=='not_first':mesh['adm_transfer']=True
        with io.AdaptiveArchive(path,757+k,1,raw=True,window=1) as archive:
            with archive.segment(mesh,757+k,1) as seg:
                for step in (757+k,758+k):
                    seg.push(step,frame,lambda:dict(metric=frame,material=data,exterior=exterior),{})
    return paths


def test_migration_checkpoint(tmp_path):
    old,new=_migration_archive(tmp_path)
    with io.ArchiveReader([old,new]) as reader:
        assert reader.info_at(758)['adm_migration']['max_scaled_defect']<1.e-10
        np.testing.assert_array_equal(reader.frame(757),reader.frame(758))
        np.testing.assert_array_equal(reader.at(758*DT,Q),0.)


@pytest.mark.parametrize('change',['position','velocity','donor','defect','clock','labels','grid',
                                   'rim','field','slope','exterior','marked','missing','not_first'])
def test_bad_migration_checkpoint(tmp_path,change):
    old,new=_migration_archive(tmp_path,change)
    with pytest.raises(ValueError,match='restart .*mismatch'):
        io.ArchiveReader([old,new])
