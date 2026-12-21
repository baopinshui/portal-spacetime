"""Trajectory-level archive checks, including analytical stationary observers."""
import tempfile
from pathlib import Path
import unittest

import numpy as np

if __package__:
    from .io_nr import RunArchive
    from .spacetime import Spacetime
else:
    from io_nr import RunArchive
    from spacetime import Spacetime


D = 2*np.pi/.18
DT = .025
N = 19
NX,NY,NZ = 29,25,18
DS = [DT,.225,.18,2*np.pi*D/NZ]
INFO = dict(origin=[0.,-12*DS[1],-12*DS[2],0.],spacing=DS,D=D,model='ray-test')
P0 = 1.+(.5*np.pi-1.)/D
RATE = .2
SHIFT = .125


def write_run(folder, dynamic=False, raw=False, shift=SHIFT):
    with RunArchive(folder,INFO,0,N,window=8,workers=2,tol=1.e-8,raw=raw) as out:
        frame = np.zeros((20,NX,NY,NZ))
        for i in range(N+1):
            if dynamic:
                # At x=y=0, ds^2=-dt^2+a(t)^2(dz+shift dt)^2 along the ray.
                # Both transverse first derivatives vanish there by symmetry.
                a = P0 + RATE*i*DT
                frame[0] = (shift*a)**2
                frame[3] = shift*a*a
                frame[9] = a*a-P0*P0
                # Exercise a genuinely z-dependent periodic interpolation.
                # The transverse xx mode does not couple to this axial photon.
                frame[14] = 0.01*np.sin(2*np.pi*np.arange(NZ)/NZ)
                frame[4] = i*DT*frame[14]
                frame[10] = 2*shift**2*RATE*a
                frame[13] = 2*shift*RATE*a
                frame[19] = 2*RATE*a
            out.push(i,frame,lambda: dict(metric=frame),{})


def euclidean(p):
    """Physical Cartesian position and tetrad rows for x>pi/2, |y|<pi/2."""
    x,y,z = p
    s,c = np.sin(z/D), np.cos(z/D)
    u,v = np.sin(y), np.cos(y)
    r = D+x*v
    return np.array([r*c,r*s,x*u]),np.array([[v*c,v*s,u],[-u*c,-u*s,v],[-s,c,0.]])


class Constant(Spacetime):
    def __init__(self,metric):
        self.fields = np.zeros((5,4,4))
        self.fields[0] = metric
        self.t_min,self.t_max,self.epoch,self.dt = 0.,1.,0.,.25

    def at(self,*args):
        return self.fields


class SpacetimeTest(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory(prefix='portal-ray-')
        self.addCleanup(td.cleanup)
        self.folder = Path(td.name)

    def test_static(self):
        write_run(self.folder)
        with Spacetime(self.folder) as st:
            # Derivatives include the off-diagonal metric in the outer y patch.
            pos = np.array([.26,1.08,1.79,-.03])
            sample = st.at(*pos)
            self.assertGreater(abs(sample[0,1,2]),1.e-6)
            for i,h in enumerate(2.e-6*np.eye(4)):
                diff = (st.at(*(pos+h))[0]-st.at(*(pos-h))[0])/4.e-6
                np.testing.assert_allclose(diff,sample[i+1],atol=2.e-9,rtol=1.e-8)
            start = np.array([2.86,.39,.08])
            n = np.array([.62,.22,.75])
            n /= np.linalg.norm(n)
            point,basis = euclidean(start)
            v = n@basis
            t0,t1 = st.t_max-.002, st.t_min+.003
            ray = st.backtrace(t0,start,n,t1,frequency=1.37)
            self.assertEqual((ray.tau[0],ray.tau[-1]),(t0,t1))
            self.assertTrue(np.all(np.diff(ray.tau)<0.))
            self.assertLess(ray.xyz[-1,0],INFO['origin'][1]+24*DS[1])
            self.assertLess(ray.xyz[-1,2],0.)
            self.assertGreater(ray.xyz[-1,0],np.pi/2)
            xyz,axes = map(np.array,zip(*(euclidean(p) for p in ray.xyz)))
            loc = np.linalg.norm(xyz-point-(ray.tau-t0)[:,None]*v,axis=1)
            ang = np.linalg.norm(ray.direction-axes@v,axis=1)
            null = abs(ray.null).max()
            freq = abs(ray.frequency/1.37-1.).max()
            print('static position, direction, frequency, null',loc.max(),ang.max(),freq,null)
            self.assertLess(max(loc.max(),ang.max(),freq,null),2.e-11)
            self.assertRaises(ValueError,st.backtrace,t0,start,n,until=t0+.001)

    def test_dynamic(self):
        # Analytic control with a shift, changing coordinate propagation speed,
        # and a nontrivial redshift for stationary observers. Not an Einstein run.
        for raw in (True,False):
            dest = self.folder / str(raw)
            write_run(dest,dynamic=True,raw=raw)
            with Spacetime(dest) as st:
                ray = st.backtrace(st.t_max,[0.,0.,.05],[0.,0.,1.])
                self.assertLess(ray.xyz[-1,2],0.)
                self.assertGreater(np.ptp(ray.p[:,0]),.01)
                a = P0 + RATE*ray.tau
                z = .05 + np.log(a/a[0])/RATE - SHIFT*(ray.tau-ray.tau[0])
                nu = (1./a-SHIFT)/np.sqrt(1.-(SHIFT*a)**2)
                nu /= nu[0]
                loc = abs(ray.xyz[:,2]-z).max()
                ang = abs(ray.direction-[0.,0.,1.]).max()
                freq = abs(ray.frequency/nu-1).max()
                null = abs(ray.null).max()
                print('dynamic raw' if raw else 'dynamic compressed',loc,ang,freq,null)
                self.assertLess(max(loc,ang,freq,null),3.e-11 if raw else 5.e-8)
                for t in [0.,.1123,8*DT,st.t_max]:
                    a0 = st.at(t,0.,0.,-.03)
                    a1 = st.at(t,0.,0.,2*np.pi*D-.03)
                    np.testing.assert_allclose(a0,a1,atol=1.e-13,rtol=1.e-13)
                    if t:
                        self.assertGreater(abs(a0[4,1,1]),1.e-5)

    def test_normal_redshift_through_null_time_line(self):
        shift = 1./(P0+RATE*.25)
        write_run(self.folder,dynamic=True,shift=shift)
        with Spacetime(self.folder) as st:
            xyz,n = [0.,0.,.05],[0.,0.,1.]
            self.assertLess(st.at(st.t_min,*xyz)[0,0,0],0.)
            self.assertGreater(st.at(st.t_max,*xyz)[0,0,0],0.)
            with self.assertRaisesRegex(ValueError,"coordinate-stationary"):
                st.backtrace(st.t_max,xyz,n)
            with self.assertRaisesRegex(ValueError,"observer must"):
                st.backtrace(st.t_max,xyz,n,observer='invalid')
            ray = st.backtrace(st.t_max,xyz,n,observer='normal',frequency=1.75)
            a = P0+RATE*ray.tau
            z = xyz[2]+np.log(a/a[0])/RATE-shift*(ray.tau-ray.tau[0])
            np.testing.assert_allclose(ray.xyz[:,2],z,atol=5.e-8,rtol=0.)
            np.testing.assert_allclose(ray.frequency,1.75*a[0]/a,atol=5.e-8,rtol=0.)
            np.testing.assert_allclose(ray.null,0.,atol=5.e-8)
            self.assertLess(abs(ray.direction-n).max(),5.e-8)
            self.assertGreater(ray.p[0,0],0.)
            self.assertLess(ray.p[-1,0],0.)

    def test_tilted_normal_frame(self):
        # Linear map from the sample coordinates to inertial coordinates.
        A = np.array([[.7,0.,0.,0.],[1.,2.,.3,-.4],[-.2,0.,.5,.1],[.8,0.,0.,1.2]])
        g = A.T@np.diag([-1.,1.,1.,1.])@A
        self.assertGreater(g[0,0],0.)
        direction = np.array([2.,-1.,2.])/3.
        ray = Constant(g).backtrace(1.,np.zeros(3),direction,observer='normal',frequency=1.25)
        inertial = np.column_stack((ray.tau-1.,ray.xyz))@A.T
        np.testing.assert_allclose(inertial[:,1:],inertial[:,:1]*direction,atol=2.e-15)
        np.testing.assert_allclose(ray.p[0],1.25*np.r_[-1.,direction]@A,atol=2.e-15)
        self.assertLess(abs(ray.direction-direction).max(),2.e-15)
        self.assertLess(abs(ray.frequency-1.25).max(),2.e-15)

    def test_rhs_rejects_invalid_time_slicing(self):
        for diag in ([1.,1.,1.,1.],[0.,1.,1.,1.],[1.,-1.,1.,1.]):
            with self.assertRaisesRegex(ValueError,'Lorentz|spacelike'):
                Constant(np.diag(diag))._rhs(0.,np.ones(7))


if __name__ == '__main__':
    unittest.main(verbosity=2)
