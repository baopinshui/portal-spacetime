"""Short steel handoff, force equivalence and implicit restart checks in a temporary copy."""
import sys,tempfile,shutil
from pathlib import Path
import numpy as np
import h5py
from steel_continue import restore,prepare,checkpoint,cp,DT,PER,FPS
from implicit_steel_weyl import CONTACT_LIMIT

def check_energy_guard(s):
    limit=s.config['energy_gain_limit_J']
    assert 23.<limit<24.
    floor=s.min_drift
    try:
        s.min_drift=-100.
        s.audit(s.initial_energy-100.+limit*.9)
        for drift in (-100.+limit*1.1,541.28):
            with np.testing.assert_raises(ArithmeticError):s.audit(s.initial_energy+drift)
    finally:s.min_drift=floor

def check_pair(s):
    # Isolate the two-body incident state in memory. Keep the original node
    # masses and b, and move the other, disconnected particles out of range.
    i,j=1845,1937
    u=np.array([-.1044320375491592,-3.2924322455785804,-.7331549576197802])
    r=np.array([.0035393001301414206,.046749034914849885,.01342392279350646])+213*DT*u
    a=s.a
    for key in ('p','diag','state','acc'):a[key].fill(0.)
    s.alg.fill(0.)
    a['state'][:,10]=1.
    a['diag'][:,2]=1.
    a['q'][:,:3]=cp.asarray(s.ref*4+np.array([0,0,20.]))
    a['q'][:,3]=1.
    units=(1.1915843983862542,1.402376761977722)
    for k,sgn,b in zip((i,j),(1.,-1.),units):
        a['q'][k,:3]=cp.asarray(np.array([1.,.6,3.])+.5*sgn*r)
        a['q'][k,3]=b
        a['p'][k,:3]=cp.asarray(.5*sgn*u)
    s.initial_energy,s.relative_kinetic=s.energy(a)
    s.config['energy_gain_limit_J']=.05*s.relative_kinetic
    s.relist(a['q'])
    s.subcycles=1;s.peak_phase=0.;s.min_drift=0.;s.hierarchy.last=-1.
    expected=np.sqrt(s.k_contact*(1/s.mass[i]+1/s.mass[j]))/np.mean(units)
    s.interval(s.time+DT)
    np.testing.assert_allclose(s.predicted_rate,expected,rtol=1.e-12)
    assert s.subcycles==32 and 0.<s.peak_phase<=CONTACT_LIMIT
    s.interval(s.time+DT)
    p=s.a['p'].get()
    np.testing.assert_allclose(p[i,:3]+p[j,:3],0.,atol=1.e-8)
    v=p[i,:3]-p[j,:3]
    ratio=(v@v)/(u@u)
    assert abs(ratio-1.)<.001 and v@u<0.
    print('two-body test: h, peak omega*h, Kout/Kin',DT/s.subcycles,s.peak_phase,ratio)

def check_force(s):
    a=s.a;b=s.arr[1-s.at]
    h=DT/4
    s.w.fill(0)
    s.evaluate(h)
    # Compare the cached pair law with the original full-image spatial hash
    # at the exact same trial positions, also on both D4 symmetry planes.
    s.head.fill(-1)
    s.call('mirrorHash',s.next.size,b['q'],s.transform_gpu,s.images,s.head,s.next,s.mask,s.bad)
    acc=cp.empty_like(a['acc'])
    s.call('finishStep',s.nn,b['q'],cp.zeros_like(a['p']),acc,s.ptr,s.conn,s.ff,s.im,s.mat,cp.zeros_like(a['g']),
           s.head,s.next,s.mask,s.bad,s.images,s.reps_gpu)
    assert int(s.bad[0])==0
    # Free and contact forces can nearly cancel. Scale roundoff by the
    # peak acceleration, and check contact energy independently in joules.
    x=acc.get();y=b['acc'].get()
    np.testing.assert_allclose(x[:,:3],y[:,:3],rtol=0,atol=2.e-13*np.abs(x[:,:3]).max())
    np.testing.assert_allclose(x[:,3],y[:,3],rtol=1.e-10,atol=1.e-14)
    print('contact acceleration max difference',float(cp.max(cp.abs(acc-b['acc']))))

def verify(folder):
    with tempfile.TemporaryDirectory(prefix='weyl-restart-') as root,cp.cuda.Stream(non_blocking=True):
        temp=Path(root)
        for k in ['checkpoint.h5','simulation.h5']:
            shutil.copyfile(folder/'explicit-original'/k,temp/k)
        shutil.copyfile(folder/'steel-handoff.h5',temp/'steel-handoff.h5')
        (temp/'explicit-original').mkdir()
        shutil.copyfile(folder/'explicit-original'/'progress.json',temp/'explicit-original'/'progress.json')
        s,within,wall=restore(temp)
        check_energy_guard(s)
        old=s.a['q'][:,3].get()
        with h5py.File(temp/'simulation.h5','r+') as f:prepare(f,s,temp)
        check_force(s)
        def target(j):return (s.frame*PER+j)/(FPS*PER)
        s.interval(target(1))
        checkpoint(temp,s,1,wall)
        b,within,_=restore(temp)
        assert within==1
        assert b.min_drift==s.min_drift and b.peak_phase==s.peak_phase
        for k,v in s.a.items():np.testing.assert_array_equal(v.get(),b.a[k].get())
        np.testing.assert_array_equal(s.alg.get(),b.alg.get())
        s.interval(target(2))
        b.interval(target(2))
        np.testing.assert_allclose(s.a['q'].get(),b.a['q'].get(),rtol=0,atol=2.e-9)
        np.testing.assert_allclose(s.a['p'].get(),b.a['p'].get(),rtol=0,atol=2.e-4)
        np.testing.assert_array_equal(old,b.a['q'][:,3].get())
        print('restart position max difference',float(cp.max(cp.abs(s.a['q']-b.a['q']))))
        print('restart momentum max difference',float(cp.max(cp.abs(s.a['p']-b.a['p']))))
        print('restart OK',b.status())
        check_pair(b)

if __name__=='__main__':verify(Path(sys.argv[1]))
