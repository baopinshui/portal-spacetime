"""Adaptive storage checks. Synthetic exact polynomial, moving edges and null rays."""
from pathlib import Path
import tempfile
import unittest

import numpy as np

if __package__:
    from .adaptive_io import AdaptiveArchive, ArchiveReader, Spacetime, load_checkpoint, ArchiveFull, _insert
else:
    from adaptive_io import AdaptiveArchive, ArchiveReader, Spacetime, load_checkpoint, ArchiveFull, _insert


DT=.0125
D=34.9
NZ=12
X=np.array([-2.75,-2.4,-2.1,-1.95,-1.7,-1.4,-1.,-.67,-.31,-.12,0.,.33,.78,.975,1.2,1.59,1.81,2.04,2.38,2.7])


def info(g,cert=False):
    xx=X if not g else np.sort(np.r_[X,-4.,-3.5,-3.,-.84,.43,.6,3.,3.4,4.])
    yy=-xx[::-1]
    d=dict(axes_xy=[xx.tolist(),yy.tolist()],D=D,origin=[0.,xx[0],yy[0],0.],
           spacing=[DT,.25,.25,2*np.pi*D/NZ],config=dict(level=g),model='test-adaptive')
    if cert:d.update(certified_static_until=.10,chart_limit=[8.,8.])
    return d


def field(x,y,t):
    p=.002*(x*x-2.4*y*y-.8*x*y+.5*x-.7*y+1.)
    q=1+2.*t-5.*t*t+t**3
    return p*q, p*(2.-10.*t+3.*t*t), .002*q*(2*x-.8*y+.5), .002*q*(-4.8*y-.8*x-.7)


def sample(s,mesh,static=False):
    x,y=np.ix_(*mesh['axes_xy'])
    a=np.zeros((20,len(x),y.size,NZ))
    if not static:
        g,v,*_=field(x,y,s*DT)
        a[1]=g[...,None]
        a[11]=v[...,None]
    return a


def generate(root,raw,static=False):
    with AdaptiveArchive(root,2,10,window=4,checkpoint_every=6,
                         workers=2,raw=raw,fingerprint=True) as ar:
        for g,first,n in ((0,2,4),(1,6,6)):
            mesh=info(g,static)
            with ar.segment(mesh,first,n) as part:
                for s in range(first,first+n+1):
                    data=sample(s,mesh,static)
                    part.push(s,data,lambda:dict(metric=data,other=np.arange(8)),{})
        return ar.bytes


def branch(root,first,last,level,raw,change=None):
    source=info(0,True)
    mesh=info(level,True)
    with AdaptiveArchive(root,first,last-first,window=2,checkpoint_every=2,raw=raw) as ar:
        with ar.segment(mesh,first,last-first) as part:
            for i in range(first,last+1):
                a=sample(i,source,True)
                a[1,11,10]=i*.001
                a[11,11,10]=.001/DT
                for n,(x,y) in enumerate(zip(source['axes_xy'],mesh['axes_xy']),1):
                    a=_insert(a,np.asarray(x),np.asarray(y),n)
                material=np.arange(8.)
                if i==first:
                    if change=='matter':material[0]+=1.
                    if change=='metric':a[11,11,10]+=.001
                if change=='abandoned' and i>2:a[1,11,10]+=1.
                part.push(i,a,lambda:dict(metric=a,material=material),{})


class AdaptiveCheck(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory(prefix='moving-cluster-')
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)

    def test_polynomial(self):
        for raw in (True,False):
            path=self.root/str(raw)
            size=generate(path,raw)
            self.assertEqual(size,sum(p.stat().st_size for p in path.rglob('*') if p.is_file()))
            cp=sorted(path.glob('checkpoint_*.npz'))
            self.assertEqual([load_checkpoint(c)[0] for c in cp],[2,8,12])
            k,meta,state=load_checkpoint(path)
            self.assertEqual(k,12)
            self.assertEqual(meta['config'],info(1)['config'])
            self.assertTrue(np.array_equal(state['metric'],sample(k,info(1))))
            with ArchiveReader(path,capacity=4) as a:
                self.assertEqual((a.first,a.last),(2,12))
                self.assertEqual(a.starts,(2,6))
                for k in range(2,13):
                    g=int(k>=6)
                    self.assertEqual(a.info_at(k)['axes_xy'],info(g)['axes_xy'])
                    err=abs(a.frame(k)-sample(k,info(g))).reshape(2,-1).max(axis=1)
                    self.assertTrue(np.all(err<=([0.,0.] if raw else [1.e-7,1.e-5])))
                xyz=np.array([[.39,-.2,-.001],[.5,-1.7,0],[1.81,.12,2*np.pi*D-.03]])
                for t in DT*np.array([2,3.6,5.31,5.99,6,6.0001,7.,9.3,12]):
                    for x,y,z in xyz:
                        expected=field(x,y,t)
                        got=a.at(t,(x,y,z))[:,0,1]
                        np.testing.assert_allclose(got,[*expected,0.],rtol=0,atol=1e-13 if raw else 1e-5)
                self.assertRaises(ValueError,a.at,.1,(3.7,0,0))
                self.assertRaises(ValueError,a.at,0.,(0.,0,0))
                # C1 transition at an off-node location, in the compressed case
                # as well. The right endpoint on mesh 0 uses the mesh-1 stencil.
                r=a.at(6*DT,xyz[0])
                for sign in (-1,1):
                    q=a.at(6*DT+sign*1.e-10,xyz[0])
                    np.testing.assert_allclose(q,r,rtol=0,atol=1e-10)
            self.assertRaises(FileExistsError,generate,path,raw)

    def test_temporal_refinement_cubic(self):
        # The clock changes at a common knot. Time derivatives remain d/dtau.
        path=self.root/'variable'
        with AdaptiveArchive(path,0,6,raw=True,checkpoint_every=0) as archive:
            for first,last,tau,scale in [(0,3,0.,1.),(3,6,3*DT,.5)]:
                mesh=info(0)
                mesh['clock']=dict(step=first,tau=tau,nominal=DT)
                mesh['spacing'][0]=DT*scale
                mesh['origin'][0]=tau-first*DT*scale
                with archive.segment(mesh,first,last-first) as seg:
                    for j in range(first,last+1):
                        data=sample(tau/DT+(j-first)*scale,mesh)
                        seg.push(j,data,lambda:dict(metric=data),{},halve=(j==3 and first==0))
        with Spacetime(path) as st:
            self.assertAlmostEqual(st.t_max,4.5*DT)
            for t in (2.8*DT,3.*DT,3.125*DT,3.5*DT,4.499*DT):
                x,y=.23,-.15
                expected=field(x,y,t)
                np.testing.assert_allclose(st.reader.at(t,(x,y,0.))[:4,0,1],expected,atol=1.e-13,rtol=0.)
            ts=st._times(4.2*DT,.9*DT,2)
            np.testing.assert_allclose(ts/DT,[4.2,4,3.75,3.5,3.25,3,2.5,2,1.5,1,.9])

    def test_regrid_endpoints_and_period(self):
        # The interpolants through these fixed samples differ between meshes.
        # The right knot must use the same new mesh on both sides of the join.
        with AdaptiveArchive(self.root,0,4,window=2,checkpoint_every=2) as ar:
            for g in (0,1):
                mesh=info(g)
                a=sample(0,mesh,True)
                x=np.asarray(mesh['axes_xy'][0])[:,None,None]
                a[1]=.01*np.sin(3*x)*np.cos(2*np.pi*np.arange(NZ)/NZ)
                with ar.segment(mesh,2*g,2) as b:
                    for i in range(2*g,2*g+3):
                        b.push(i,a,lambda:dict(metric=a),{})
        # Restarting at the shared knot starts from the old mesh.
        _,meta,_=load_checkpoint(self.root/'checkpoint_000000000002.npz')
        self.assertEqual(meta['axes_xy'],info(0)['axes_xy'])
        with ArchiveReader(self.root) as rd:
            p=np.array([.48,.13,-3.4])
            old=rd.at(DT,p)[:,0,1]
            new=rd.at(2*DT,p)[:,0,1]
            self.assertGreater(abs(old[0]-new[0]),1e-6)
            mid=.5*(old+new)
            mid[1]=1.5*(new[0]-old[0])/DT
            for shift in (-2*np.pi*D,0.,2*np.pi*D):
                got=rd.at(1.5*DT,p+[0.,0.,shift])[:,0,1]
                np.testing.assert_allclose(got,mid,atol=1e-13,rtol=0.)

    def test_static_extension_and_ray(self):
        generate(self.root,False,True)
        with Spacetime(self.root) as st:
            self.assertEqual(st.t_max,12*DT)
            self.assertEqual(st.t_min,2*DT)
            np.testing.assert_allclose(st.reader.at(4*DT,(3.2,.21,-.04)),0.)
            self.assertRaises(ValueError,st.at,4*DT,8.01,0.,0.)
            self.assertRaises(ValueError,st.at,10*DT,6.,0.,0.)
            # In the extended chart, y=0, radial null x(t)=x0+(t-t0).
            ray=st.backtrace(st.t_max,(3.12,0.,.02),(1.,0.,0.))
            self.assertAlmostEqual(ray.xyz[-1,0],3.12-10*DT,places=12)
            self.assertLess(np.max(abs(ray.null)),1e-12)
            self.assertLess(np.max(abs(ray.frequency-1)),1e-12)

    def test_restarted_ray(self):
        dirs=[self.root/s for s in ('a','b','c')]
        branch(dirs[0],0,6,0,True,'abandoned')
        branch(dirs[1],2,4,1,False)
        branch(dirs[2],4,8,1,True)
        with ArchiveReader(dirs[:2]) as rd:
            self.assertEqual(rd.last,4)
            self.assertEqual(rd.info_at(2)['axes_xy'],info(1)['axes_xy'])
            self.assertLess(abs(rd.frame(3)[1]).max(),.004)
        with Spacetime(dirs) as st:
            self.assertEqual(st.reader.starts,(0,2,4))
            self.assertEqual(st.t_min,0.)
            self.assertEqual(st.t_max,8*DT)
            for i in (2,4):
                center=st.at(i*DT,.39,-.2,0.)
                for h in (-1.e-10,1.e-10):
                    np.testing.assert_allclose(st.at(i*DT+h,.39,-.2,0.),center,rtol=0.,atol=1.e-8)
            ray=st.backtrace(st.t_max,(3.1,0.,0.),(1.,0.,0.))
            self.assertAlmostEqual(ray.xyz[-1,0],3.1-8*DT,places=12)
            self.assertLess(np.max(abs(ray.null)),1.e-12)

    def test_restart_rejection(self):
        start=self.root/'a'
        branch(start,0,2,0,False)
        for change in ('matter','metric'):
            next_run=self.root/change
            branch(next_run,2,4,1,False,change)
            with self.assertRaisesRegex(ValueError,change+' mismatch'):
                ArchiveReader([start,next_run])
        branch(self.root/'gap',3,4,1,False)
        with self.assertRaisesRegex(ValueError,'gap'):
            ArchiveReader([start,self.root/'gap'])

    def test_stop_and_quota(self):
        mesh=info(0)
        with AdaptiveArchive(self.root/'finish',0,20,window=4,checkpoint_every=0) as a:
            with a.segment(mesh,0,16) as b:
                for i in range(5):
                    q=sample(i,mesh)
                    b.push(i,q,lambda:dict(metric=q),{},finish=i>=1)
                self.assertEqual((b.last,a.last),(4,4))
        self.assertEqual(load_checkpoint(self.root/'finish')[0],4)
        low=self.root/'quota'
        budget=q.nbytes+32768
        with self.assertRaises(ArchiveFull):
            with AdaptiveArchive(low,0,10,window=2,budget=budget) as a:
                with a.segment(mesh,0,10) as b:
                    b.push(0,q,lambda:dict(metric=q),{})
        self.assertLessEqual(sum(p.stat().st_size for p in low.rglob('*') if p.is_file()),budget)
        self.assertEqual(load_checkpoint(low)[0],0)

    def test_physics_stop(self):
        mesh=info(0)
        mesh['axes_xy']=[a[:13] for a in mesh['axes_xy']]
        def data(i):
            a=sample(i,mesh)
            a[2,:12,:11]=.01*np.random.default_rng(i).normal(size=(12,11,NZ))
            a[12,:,1:-1]=.002*(-1.)**i
            a[:,12,12]=0.  # Include a wholly empty tile.
            return a
        # All partial tree depths, mixed carries, a full prior window, and raw.
        for raw,n in [(False,n) for n in (0,1,2,5,8,13,15,16,19)]+[(True,3)]:
            root=self.root/f'case_{raw}_{n}'
            with AdaptiveArchive(root,7,32,raw=raw,window=16,checkpoint_every=0) as ar:
                with ar.segment(mesh,7,32) as part:
                    for i in range(7,8+n):
                        a=data(i)
                        m=np.array([i,2*i])
                        part.push(i,a,lambda:dict(metric=a,material=m),{})
                    a.fill(np.nan)  # Failed trial has overwritten the host buffer.
                    part.abort(lambda:dict(material=m),reason='test stop')
            self.assertFalse(list(root.rglob('*.part')))
            self.assertEqual(ar.bytes,sum(p.stat().st_size for p in root.rglob('*') if p.is_file()))
            self.assertEqual(ar.last,7+n)
            step,meta,state=load_checkpoint(root)
            self.assertEqual(step,7+n)
            self.assertEqual(meta['axes_xy'],mesh['axes_xy'])
            np.testing.assert_array_equal(state['metric'],data(step))
            np.testing.assert_array_equal(state['material'],m)
            with ArchiveReader(root) as rd:
                self.assertEqual(rd.last,7+n)
                self.assertRaises(ValueError,rd.frame,8+n)
                for step in range(7,8+n):
                    err=abs(rd.frame(step)-data(step)).reshape(2,-1).max(axis=1)
                    self.assertTrue(np.all(err<=([0.,0.] if raw else [1.e-7,1.e-5])))
        # A 13-step prefix splits as 8+4+1. Published integer codes should
        # decode identically to an ordinary run of exactly that length.
        ref=self.root/'planned'
        with AdaptiveArchive(ref,7,13,window=16,checkpoint_every=0) as ar:
            with ar.segment(mesh,7,13) as part:
                for i in range(7,21):
                    a=data(i)
                    part.push(i,a,lambda:dict(metric=a,material=np.array([i,2*i])),{})
        with ArchiveReader(ref) as full, ArchiveReader(self.root/'case_False_13') as stopped:
            for step in range(7,21):
                np.testing.assert_array_equal(full.frame(step),stopped.frame(step))

    def test_raw_stop_at_new_mesh(self):
        with AdaptiveArchive(self.root,0,8,raw=True,checkpoint_every=0) as ar:
            for g in (0,1):
                mesh=info(g,True)
                with ar.segment(mesh,4*g,4) as part:
                    for i in range(4*g,5):
                        a=sample(i,mesh,True)
                        part.push(i,a,lambda:dict(metric=a),{},finish=bool(g))
        self.assertEqual(load_checkpoint(self.root)[0],4)
        with ArchiveReader(self.root) as rd:
            self.assertEqual(rd.last,4)
            self.assertEqual(rd.info_at(4)['axes_xy'],info(1)['axes_xy'])

    def test_quota_across_segments(self):
        budget=4*sample(0,info(0)).nbytes+2*sample(0,info(1)).nbytes+65536
        with self.assertRaises(ArchiveFull):
            with AdaptiveArchive(self.root,0,4,raw=True,budget=budget) as ar:
                for g in (0,1):
                    mesh=info(g)
                    with ar.segment(mesh,2*g,2) as b:
                        for i in range(2*g,2*g+3):
                            a=sample(i,mesh)
                            b.push(i,a,lambda:dict(metric=a),{})
        self.assertLessEqual(ar.bytes,budget)
        self.assertEqual(sum(p.stat().st_size for p in self.root.rglob('*') if p.is_file()),ar.bytes)
        self.assertEqual(load_checkpoint(self.root)[0],3)
        with ArchiveReader(self.root) as rd:
            self.assertEqual(rd.last,2)

    def test_interruption(self):
        with self.assertRaises(ValueError):
            with AdaptiveArchive(self.root,0,12,window=4,checkpoint_every=4) as ar:
                for g in (0,1):
                    d=info(g)
                    with ar.segment(d,g*4,4) as b:
                        for i in range(g*4,g*4+5):
                            a=sample(i,d)
                            if i==5:a[0,0,0,0]=np.nan
                            b.push(i,a,lambda:dict(metric=a),{})
        with ArchiveReader(self.root) as rd:
            self.assertEqual(rd.last,4)
        self.assertEqual(load_checkpoint(self.root)[0],4)


if __name__=='__main__':
    unittest.main(verbosity=2)
