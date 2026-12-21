"""CPU tests for compressed step changes, exact restarts and the run driver."""
import json
from types import SimpleNamespace

import numpy as np
import pytest

from adaptive_io import AdaptiveArchive,ArchiveReader,Spacetime,codec,load_checkpoint,time_at
import production as driver


def metadata(step,tau,dt):
    axes=[np.linspace(-1.,1.,n).tolist() for n in (7,8)]
    return dict(model='clock-test',D=32.,axes_xy=axes,origin=[tau-step*dt,-1.,-1.,0.],
                spacing=[dt,1./3,2./7,2*np.pi*32/9],clock=dict(step=step,tau=tau,nominal=.0056))


@pytest.mark.parametrize('prefix',range(1,9))
def test_courant_cut_at_every_offset(tmp_path,prefix):
    first=1055
    cut=first+prefix
    last=cut+8
    a=metadata(first,5.908,.0028)
    b=metadata(cut,time_at(a,cut),.0014)
    rng=np.random.default_rng(2026)
    original=rng.uniform(-10.,10.,size=(last-first+1,20,7,8,9))
    original[:,:3]=0.
    original[:,10:13]=0.
    with AdaptiveArchive(tmp_path,first,last-first,window=8,checkpoint_every=0,workers=2,tol=1.e-8) as ar:
        for info,start,end in ((a,first,cut),(b,cut,last)):
            with ar.segment(info,start,last-start) as part:
                for j in range(start,end+1):
                    f=original[j-first]
                    row=part.push(j,f,lambda:dict(metric=f,material=np.array([j])),{},halve=j==cut and start==first)
                    if j==cut and start==first:
                        assert row['next_dt']==.0014
                        if prefix<8:assert len(row['sealed'])==prefix.bit_count()
    assert not list(tmp_path.rglob('*.part'))
    assert sum(p.stat().st_size for p in tmp_path.rglob('*') if p.is_file())==ar.bytes
    k,meta,data=load_checkpoint(tmp_path/f'checkpoint_{cut:012d}.npz')
    assert k==cut==meta['halve_at']==data['material'][0]
    np.testing.assert_array_equal(data['metric'],original[prefix])
    with ArchiveReader(tmp_path) as rd:
        assert rd.last==last
        for j in range(first,last+1):
            err=abs(rd.frame(j)-original[j-first])
            assert err[:10].max()<1.e-8 and err[10:].max()<1.e-6
            assert rd.time_at(j)==time_at(a if j<cut else b,j)
    # The wide representation must survive both CRC checks and repacking.
    src=next((tmp_path/f'segment_{cut:012d}').glob('metric*.g4c'))
    target=tmp_path/'compact.g4h'
    codec.repack(src,target)
    with codec.StreamShard(src) as stream, codec.archive.Shard(target) as compact:
        for pos in stream.index:
            np.testing.assert_array_equal(stream.read(pos),compact.read(pos))


class HostArray:
    def __init__(self,a):
        self.values=a
        self.shape=a.shape

    def get(self,out):
        out[:]=self.values


@pytest.fixture
def host_driver(monkeypatch):
    """Exercise production.evolve without requesting any CUDA context."""
    options=SimpleNamespace(cuts=set(),fail=None,seconds=0.)
    runtime=SimpleNamespace(getDeviceProperties=lambda i:dict(name=b'CPU fixture'),
                            driverGetVersion=lambda:0,runtimeGetVersion=lambda:0,
                            memGetInfo=lambda:(2**40,2**40))
    cp=SimpleNamespace(__version__='test',cuda=SimpleNamespace(runtime=runtime),
                       get_default_memory_pool=lambda:SimpleNamespace(free_all_blocks=lambda:None))

    class Solver:
        event=None
        bytes_device=0

        def __init__(self,c,state,cursor,mesh,**kw):
            self.step=cursor
            self.mesh=mesh
            mesh.info['model']=driver.CAUSAL_MODEL
            self.U=HostArray(state['metric'] if state else np.zeros((20,*mesh.shape)))
            self.M=HostArray(state['material'] if state else np.zeros((6,2,*mesh.body)))

        def evolve(self,prepared):
            self.step+=1
            self.U.values[4,self.mesh.nx//2,self.mesh.ny//2,:]+=self.mesh.dt**2
            self.M.values+=self.mesh.dt
            options.seconds+=1.

        def stage(self,check):
            if self.step==options.fail:raise FloatingPointError('test stop')

        def _check(self,where):
            pass

    def diagnostics(s,frame,step,check,stride):
        return dict(guard_peak=0.,max_delta_g=0.,constraint_rms=0.,gauge_rms=0.,strain_frob=0.,
                    max_g00=float(frame[0].max()-1.),non_timelike_coordinate_sites=int((frame[0]>=1.).sum()),
                    max_sound=.8,face_impedance_min=1.,material_courant=.25)

    monkeypatch.setattr(driver,'cp',cp)
    monkeypatch.setattr(driver,'Solver',Solver)
    monkeypatch.setattr(driver,'diagnostics',diagnostics)
    monkeypatch.setattr(driver,'_refine_time',lambda s,d:s.step in options.cuts)
    monkeypatch.setattr(driver,'perf_counter',lambda:options.seconds)
    return options


def test_driver_clock_restart_and_rays(tmp_path,host_driver):
    c=driver.Config(sx=12,sy=12,nz=12,dt=.02,amp=0.)
    p=driver.Policy(epoch=8)
    a,b,r=(tmp_path/k for k in ('raw','packed','restart'))
    driver.evolve(c,p,a,2,raw=True)
    host_driver.cuts={4,7}
    kw=dict(raw=False,window=8,checkpoint_every=6,tol=1.e-8)
    out=driver.evolve(c,p,b,8,restart=load_checkpoint(a),adaptive_time=True,**kw)
    assert out['last']==10 and out['tau']==pytest.approx(.125)
    prev=load_checkpoint(b/'checkpoint_000000000004.npz')
    driver.evolve(c,p,r,6,restart=prev,**kw)
    for name,t in load_checkpoint(r)[2].items():
        np.testing.assert_array_equal(t.view('u8'),load_checkpoint(b)[2][name].view('u8'))
    with Spacetime([a,b,r]) as st:
        knots=[0.,.02,.04,.06,.08,.09,.10,.11,.115,.120,.125]
        np.testing.assert_allclose(st.reader.knots,knots)
        ray=st.backtrace(st.t_max,(1.77,.13,.01),(1.,0.,.01),substeps=3)
        np.testing.assert_allclose(ray.tau[::3],knots[::-1])
        assert max(abs(ray.null))<1.e-6
    assert not list(tmp_path.rglob('*.part'))


@pytest.mark.parametrize('reason,stop',[('test stop',5),('wall limit',3),('interrupt',7),('interrupt',0),('disk reserve',3)])
def test_driver_stops(tmp_path,host_driver,reason,stop):
    c=driver.Config(sx=12,sy=12,nz=12,dt=.02)
    p=driver.Policy(epoch=16)
    host_driver.fail=stop+1 if reason=='test stop' else None
    budget=10**10
    steps=None
    if reason=='disk reserve':
        # Five dense record bounds suffice for the prefix [2+1]. The
        # next merge and an immediate seal would require six.
        steps=16
        q=driver.build(c,p,adaptive_time=True)
        unit=driver.packed_frame_bound((20,*q.shape),8)
        budget=2*driver.footprint(q,8,False)['checkpoint']+2**20+11*unit//2
    def interrupt():
        return reason=='interrupt' and host_driver.seconds>=stop
    out=driver.evolve(c,p,tmp_path,steps,budget=budget,wall=stop-.5 if reason=='wall limit' else 120.,
                      request=interrupt,adaptive_time=True,raw=False,checkpoint_every=0,tol=1.e-8)
    assert out['archive_bytes']<=budget
    assert out['last']==stop and out['stop']==reason
    k,_,state=load_checkpoint(tmp_path)
    assert k==stop
    np.testing.assert_allclose(state['material'],stop*.02)
    with ArchiveReader(tmp_path) as r:
        assert r.last==k
        assert abs(r.frame(k)-state['metric']).max()<1.e-8
    assert json.loads(next(tmp_path.glob('segment_*/abort.json')).read_bytes())['step']==stop
    assert not list(tmp_path.rglob('*.part'))


def test_no_deadline_keeps_disk_reserve(tmp_path,host_driver,monkeypatch):
    import sys
    reserve=200*2**30
    def space(path):
        free=reserve+10**10 if host_driver.seconds<4 else reserve+500_000_000
        return SimpleNamespace(total=2**40,free=free)
    # Simulate long-running steps with room to seal a short window but
    # insufficient headroom to reserve the next dense window.
    monkeypatch.setattr(driver,'perf_counter',lambda:host_driver.seconds*100000.)
    monkeypatch.setattr(driver.shutil,'disk_usage',space)
    from adaptive_io import _Segment
    bound=_Segment.next_write_bound
    monkeypatch.setattr(_Segment,'next_write_bound',
                        lambda self:10**9 if host_driver.seconds>=4 else bound(self))
    monkeypatch.setattr(sys,'argv',['production.py','--output',str(tmp_path),'--until-limit',
                          '--no-wall-limit','--reserve-gb','214.7483648','--adaptive-time',
                          '--no-raw','--project-every','0','--sx','12','--sy','12','--nz','12'])
    monkeypatch.setattr(driver.signal,'signal',lambda *args:None)
    driver.main()
    k,info,_=load_checkpoint(tmp_path)
    assert k==4 and info['wall_seconds'] is None and info['until_limit']
    assert 'target_t' not in info and not info.get('projection',{}).get('every')
    assert json.loads((tmp_path/'run.json').read_bytes())['reserve']==reserve
    assert json.loads(next(tmp_path.glob('segment_*/abort.json')).read_bytes())['reason']=='disk reserve'
    with ArchiveReader(tmp_path) as reader:assert reader.last==k


def test_stop_before_expanding_grid(tmp_path,host_driver,monkeypatch):
    c=driver.Config(sx=12,sy=12,nz=12,dt=.02)
    p=driver.Policy(epoch=8)
    original=driver.packed_frame_bound
    def bound(shape,window):
        return 2**60 if host_driver.seconds>=8 else original(shape,window)
    monkeypatch.setattr(driver,'packed_frame_bound',bound)
    out=driver.evolve(c,p,tmp_path,16,adaptive_time=True,raw=False,checkpoint_every=0)
    assert out['last']==8 and out['stop']=='disk reserve'
    assert out['archive_bytes']==sum(f.stat().st_size for f in tmp_path.rglob('*') if f.is_file())
    k,_,state=load_checkpoint(tmp_path)
    assert k==8
    np.testing.assert_allclose(state['material'],8*.02)
    with ArchiveReader(tmp_path) as r:assert r.last==8


def test_archive_window_fits_memory_without_changing_clock(tmp_path,host_driver,monkeypatch):
    c=driver.Config(sx=12,sy=12,nz=12,dt=.02)
    p=driver.Policy(epoch=8)
    q=driver.build(c,p,adaptive_time=True)
    budget=driver.footprint(q,4,False)['host']
    monkeypatch.setattr(driver,'available_ram',lambda:budget)
    out=driver.evolve(c,p,tmp_path,8,adaptive_time=True,raw=False,window=8,tol=1.e-8)
    assert out['last']==8 and out['tau']==pytest.approx(.16)
    with ArchiveReader(tmp_path) as r:
        grid=r._grid(0)
        assert grid.info['archive_window_cap']==4
        assert list(grid._paths)==[0,4]
        for k in (0,4):
            grid._select(k)
            assert grid._window.meta['quanta']==list(codec.archive.quanta(1.e-8,1.e-6,.02,8))
        np.testing.assert_allclose(r.knots,np.arange(9)*.02)
