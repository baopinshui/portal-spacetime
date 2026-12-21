"""Small CPU checks of both production archive modes. Run with offline-rim's Python."""
import json
import tempfile
from pathlib import Path
import unittest
import zipfile

import numpy as np

from io_nr import ArchiveFull, ArchiveReader, RunArchive, load_checkpoint
from portal_archive_rays import sample

DT = 0.00625
INFO = dict(origin=[0.,-1.,-1.,0.],spacing=[DT,0.125,0.125,0.25], D=34.9,
            model='archive_test', config=dict(energy_sign=[1,-1], mode=4))
START = 7
LAST = START+13
XYZ = (15,16,18)


def fields(i):
    x,y,z = np.ogrid[:XYZ[0],:XYZ[1],:XYZ[2]]
    x,y,t = x/8.-1., y/8.-1., i*DT
    a = 0.0001*np.arange(1,11)[:,None,None,None]
    wave = np.sin(z*2*np.pi/XYZ[2])
    g = a*(x*x+2*x*y-3*y*y+wave+(0.4*x+wave)*t+.1*t**2+.2*t**3)
    v = np.broadcast_to(a*(.4*x+wave+.2*t+.6*t*t), g.shape)
    return np.concatenate((g,v),axis=0)


def restart(i, frame):
    return dict(metric=frame, plus=frame[:6,:,::2], minus=-frame[6:12], count=np.int64(i))


def archive(root, raw, start, last):
    with RunArchive(root,INFO,start,last-start,window=8,checkpoint_every=10,
                    workers=2,raw=raw,fingerprint=True) as run:
        for i in range(start,last+1):
            frame = fields(i)
            run.push(i,frame,lambda: restart(i,frame),dict(peak=abs(frame).max()))
            # Deliberately reuse/scramble a caller-owned frame.
            frame.fill(np.nan)
        return run.bytes


class IOTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='portal-test-')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_cycle(self):
        for raw in (True,False):
            root = self.root / str(raw)
            size = archive(root,raw,START,LAST)
            self.assertEqual(size,sum(f.stat().st_size for f in root.iterdir()))
            self.assertFalse(list(root.glob('*.part')))
            lines = [json.loads(line) for line in (root/'steps.jsonl').read_bytes().splitlines()]
            self.assertEqual([r['step'] for r in lines],list(range(START,LAST+1)))
            self.assertEqual([r['step'] for r in lines if 'checkpoint' in r],
                             [START,START+10,LAST])
            if not raw:
                self.assertEqual([r['step'] for r in lines if 'metric' in r],
                                 [START+8,START+10,START+12,LAST])
            for source,i in [(root,LAST),(root/lines[10]['checkpoint'],START+10)]:
                step,meta,state = load_checkpoint(source)
                self.assertEqual(step,i)
                self.assertEqual(meta['config'],INFO['config'])
                for k,a in restart(i,fields(i)).items():
                    self.assertEqual(a.tobytes(),state[k].tobytes())
            with ArchiveReader(root,capacity=2) as r:
                for i in range(START,LAST+1):
                    e = abs(r.frame(i)-fields(i)).reshape(2,-1).max(axis=1)
                    self.assertTrue(np.all(e <= ([0.,0.] if raw else [1.e-7,1.e-5])))
                self.assertEqual((r.first,r.last),(START,LAST))
                self.assertRaises(ValueError,r.at,DT*START-.0001,[0.,0.,0.])
                self.assertRaises(ValueError,r.at,DT*LAST+.0001,[0.,0.,0.])
                self.assertRaises(ValueError,r.at,DT*START,[-1.,0.,0.])
                # Independent implementation in sample() adds the flat metric.
                ds = np.array(INFO['spacing'])
                for s in (LAST,START,START+8,START+12,START+10.25,LAST-.025,START+7.99):
                    i = min(int(s),LAST-1)
                    slab = np.stack([r.frame(i),r.frame(i+1)])
                    org = np.array([DT*i,*INFO['origin'][1:]])
                    for p in ([.43,.47,4.21],[.2,.1,-.1],[.4,.45,0.],[0.,0.,4.5]):
                        ref = sample(slab,ds,org,s*DT,np.array(p),0.)
                        ref[0] -= np.diag([-1.,1.,1.,1.])
                        got = r.at(s*DT,p)
                        np.testing.assert_allclose(got,ref,rtol=0.,atol=2.e-14)
                        self.assertLessEqual(len(r._cache),2)
            self.assertRaises(FileExistsError,archive,root,raw,START,LAST)

    def test_early_finish(self):
        with RunArchive(self.root,INFO,0,20,window=4) as r:
            for i in range(5):
                frame=fields(i)
                row=r.push(i,frame,lambda:restart(i,frame),{},finish=(i>=2))
            self.assertTrue(row['early_finish'])
        self.assertEqual(load_checkpoint(self.root)[0],4)
        with ArchiveReader(self.root) as reader:
            self.assertEqual(reader.last,4)

    def test_zero(self):
        archive(self.root,False,START,START)
        with ArchiveReader(self.root) as r:
            self.assertTrue(np.array_equal(r.frame(START),fields(START)))
            val = r.at(DT*START,[0.,0.,0.])
            self.assertAlmostEqual(val[1,0,0],fields(START)[10,8,8,0],places=14)

    def test_quota(self):
        frame = fields(0)
        for raw in (False,True):
            root = self.root/str(raw)
            budget = frame.nbytes + 8192
            with self.assertRaises(ArchiveFull):
                with RunArchive(root,INFO,0,4,raw=raw,budget=budget,window=4) as run:
                    for i in range(5):
                        run.push(i,frame,lambda: dict(metric=frame),{})
            self.assertLessEqual(sum(p.stat().st_size for p in root.iterdir()),budget)
            self.assertEqual(load_checkpoint(root)[0],0)
            if not raw:
                self.assertRaises(FileNotFoundError,ArchiveReader,root)

    def test_interruption(self):
        # Do not expose any partial shard as a valid interval.
        with self.assertRaisesRegex(ValueError,'nonfinite'):
            with RunArchive(self.root,INFO,0,6,window=2,checkpoint_every=2) as run:
                for i in range(4):
                    frame = fields(i)
                    if i == 3:
                        frame[-1,-1,-1,-1] = np.inf
                    run.push(i,frame,lambda: restart(i,frame),{})
        self.assertEqual(load_checkpoint(self.root)[0],2)
        with ArchiveReader(self.root) as r:
            self.assertEqual(r.last,2)
            self.assertRaises(ValueError,r.frame,3)

    def test_corrupt_checkpoint(self):
        archive(self.root,True,0,0)
        ck = next(self.root.glob('checkpoint_*.npz'))
        with ck.open('r+b') as f:
            f.seek(1024)
            val = f.read(1)
            f.seek(1024)
            f.write(bytes([val[0]^1]))
        self.assertRaises(zipfile.BadZipFile,load_checkpoint,ck)


if __name__ == '__main__':
    unittest.main(verbosity=2)
