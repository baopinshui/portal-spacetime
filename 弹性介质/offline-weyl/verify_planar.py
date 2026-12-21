"""Local tests in memory and in a temporary directory, never in a job folder."""
import math,tempfile
from pathlib import Path
import numpy as np
import h5py
from planar_steel import Plane,cp,V,SIDE,A,FRONT,FPS,TARGET,FRAME,END
from planar_worker import append,commit,restore,create,preview

def run():
    s=Plane(16);a=s.a
    # A full CUDA graph must stop immediately at a frame boundary.
    s.rates[3]=FRONT+5.5*s.dt
    cp.cuda.get_current_stream().synchronize()
    assert s.advance()==FRAME and s.steps==6
    g=a['g'].get();assert abs(g[5]-FRONT-5.5*s.dt)<1.e-14
    assert g[0]<=1. and abs(g[8]-s.a['q'][::s.n+1,2].get().min())<1.e-12
    print('clock and batch boundary OK')
    # Test affine maps, sign of each reflected local triangle, exact radial
    # return and fracture against the 3-D Jacobi version of the same law.
    z=Plane(16,analytic=False)
    for stretch in (1.,1.003,1.08,1.7):
        for obj in (s,z):
            obj.control.fill(0)
            b=obj.arr[1-obj.at];a=obj.a
            F=np.array([[stretch,.5*(stretch-1.)],[0.,1/stretch]])
            xy=obj.ref@F.T*1.42
            a['q'][:,0]=cp.asarray(xy[:,0]);a['q'][:,2]=cp.asarray(xy[:,1]);a['q'][:,3]=1.42
            obj.k['planarElements'](((obj.ne+127)//128,),(128,),(a['q'],obj.ids,a['state'],b['state'],obj.ff,b['diag'],obj.mat,obj.stop))
            assert int(obj.stop[0])==0
            diag=b['diag'].get()
            assert abs(diag[:,0]-1.).max()<2.e-13
            assert np.ptp(diag[:,1])<.05
            assert np.linalg.norm(obj.ff.get().reshape(-1,3,2).sum(axis=1),axis=1).max()<1.e-6
            if stretch==1.:assert diag[:,1].max()<.01
            if stretch==1.7:assert np.min(diag[:,2])==1.
        np.testing.assert_allclose(s.arr[1-s.at]['diag'].get(),z.arr[1-z.at]['diag'].get(),rtol=1.e-8,atol=.005)
    print('affine plane strain, plastic return, fracture OK')
    # Two detached masses collide in a cleared region. No elastic forces.
    s=Plane(32);a=s.a
    a['state'][:,10]=1.;a['p'].fill(0)
    a['q'][:,2]+=10.
    i,j=35,37
    assert s.mass[i]==s.mass[j]
    d=.8*s.dx
    for k,sign in ((i,1),(j,-1)):
        a['q'][k,0]=.4+sign*(.5*d+.3*s.dt);a['q'][k,2]=3.
        a['p'][k,0]=-sign
    # The rear lies on the B side but below the target.
    a['q'][::s.n+1,2]=.3
    a['g'][0]=.5;a['g'][3]=.5;a['g'][11]=.6
    cp.cuda.get_current_stream().synchronize()
    assert s.advance(4)==0
    r=s.a['p'].get()
    assert abs(r[i,0]+r[j,0])<1.e-10 and r[i,0]>0 and abs(r[i,0]**2-1.)<.02
    assert 0.<s.summary()['peak_phase']<=.45
    print('contact ratio',r[i,0]**2,'peak phase',s.summary()['peak_phase'])
    # A rigid block starts just before the requested rear-edge event.
    with tempfile.TemporaryDirectory() as name:
        folder=Path(name);s=Plane(16)
        s.ballistic(0.);create(folder,s);append(folder,s,0,'running')
        s.ballistic(FRONT)
        a=s.a;a['g'][0]=.5;a['g'][3]=.5;a['g'][5]=.7;a['g'][11]=.6
        a['q'][:,2]=cp.asarray(s.ref[:,1]+.5*SIDE+TARGET-17.5*s.dt*V)
        a['g'][8]=TARGET-17.5*s.dt*V
        with h5py.File(folder/'simulation.h5','r+') as f:
            for v in f['trajectory'].values():v.resize(43,axis=0)
            f.attrs['frame']=42
        s.set_frame(43)
        cp.cuda.get_current_stream().synchronize()
        assert s.advance()==0
        commit(folder,s,42,0.)
        b=Plane(16);idx,_=restore(folder,b)
        assert idx==42
        for obj in (s,b):
            assert obj.advance(4)==END and obj.steps==18
            assert obj.advance()==END and obj.steps==18
            assert TARGET<=obj.summary()['rear_s']<TARGET+obj.dt*V
        np.testing.assert_array_equal(s.a['q'].get(),b.a['q'].get())
        append(folder,b,43,'complete');preview(folder,b)
        with h5py.File(folder/'simulation.h5') as f:
            assert f['trajectory/q'][-1,f['original_rear'][:],1].min()>=TARGET
        print('restart and first crossing latch OK, rear_s',b.summary()['rear_s'])

if __name__=='__main__':run()
