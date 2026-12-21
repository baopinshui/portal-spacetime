"""Read a rim chart g and its four partials from a bounded cache of spatiotemporal tiles.
One reader per thread. No extrapolation through chart boundaries.
"""
from collections import OrderedDict
import math, itertools, tempfile, json
from pathlib import Path
import numpy as np
from portal_archive import Shard,ROOT,write
from portal_archive_stream import StreamShard
from portal_archive_rays import params,sample,sample_cell

class RimReader:
    def __init__(self,path,capacity=12):
        if capacity<1: raise ValueError('capacity')
        with open(path,'rb') as f: magic=f.read(8)
        self.reader=(StreamShard if magic.startswith(b'G4CARRY') else Shard)(path)
        self.cache=OrderedDict()
        self.capacity=capacity
        self.misses=self.hits=0
        try:
            info=self.reader.meta
            self.ds,self.o,self.D=params(info)
            self.shape=self.reader.shape
            self.side=self.reader.side
            if self.shape[1]!=20 or self.D<=0 or info['periodic']!=['z'] or (
                info['pairs']!=[[i,j] for i in range(4) for j in range(i,4)]):
                raise ValueError('expected portal rim coordinates and metric component order')
        except BaseException:
            self.reader.f.close()
            raise

    def __enter__(self): return self
    def __exit__(self,*args):
        self.cache.clear()
        self.reader.f.close()

    def _tile(self,key):
        if key not in self.cache:
            self.misses+=1
            if len(self.cache)==self.capacity: self.cache.popitem(last=False)
            self.cache[key]=self.reader.read(key)
        else:
            self.hits+=1
            self.cache.move_to_end(key)
        return self.cache[key]

    def _slices(self,base,axis):
        start=base-1
        n=self.shape[axis+2]
        b=self.side[axis]
        if axis!=2 and (start<0 or start+4>n):
            raise ValueError('atlas halo required')
        i=0
        while i<4:
            p=(start+i)%n
            key=p//b*b
            length=min(4-i,n-p,key+b-p)
            yield key,slice(i,i+length),slice(p-key,p-key+length)
            i+=length

    def at(self,tau,xyz):
        """Return array (5,4,4) with g, partial_tau, partial_x, partial_y, partial_z."""
        pos=np.asarray(xyz,dtype=np.float64)
        f=(tau-self.o[0])/self.ds[0]
        n=self.shape[0]-1
        if f< -1.e-10 or f>n+1.e-10: raise ValueError('outside time slab')
        i=0 if f<0 else (n-1 if f>=n else int(f))
        grid=(pos-self.o[1:])/self.ds[1:]
        q=[math.floor(c) for c in grid]
        fx,fy,fz=grid-q
        A=np.empty((2,20,4,4,4))
        groups=(self._slices(j,d) for d,j in enumerate(q))
        for choices in itertools.product(*groups):
            key,dst,src=zip(*choices)
            data=self._tile(key)
            A[(slice(None),slice(None),*dst)]=data[(slice(i,i+2),slice(None),*src)]
        return sample_cell(A,self.ds,pos,self.D,0,1,1,1,f-i,fx,fy,fz)

def check():
    f=ROOT/'archive_7.g4h'
    with Shard(f) as s: A=s.load()
    res={}
    rng=np.random.default_rng(41)
    points=rng.uniform([0.,-.4,-.6,-10.],[.15,.4,.6,10.],(80,4))
    checks=[[t,x,y,z] for t in [0.,.15] for x in (0.,.001) for y in (0.,-.001)
             for z in (0.,-.01,2*math.pi*float(s.meta['D']),20.)]
    for path in [f,ROOT/'rim_delta.g4c']:
        with RimReader(path,capacity=8) as r:
            peak=0.
            for point in np.vstack((points,checks)):
                t=point[0]
                p=point[1:]
                ref=sample(A,r.ds,r.o,t,p,r.D)
                peak=max(peak,float(abs(r.at(t,p)-ref).max()))
                assert len(r.cache)<=r.capacity
            assert peak==0.
            for t,p in [(-1.,[0.,0.,0.]),(.1,[math.pi/2,0.,0.])]:
                try: r.at(t,p)
                except ValueError: pass
                else: raise AssertionError('out-of-domain read')
            res[path.name]=dict(max_abs=peak,queries=len(points)+len(checks),capacity=r.capacity,
                hits=r.hits,misses=r.misses,cache_bytes=sum(v.nbytes for v in r.cache.values()))
    del A
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for pos in [-1,12]:
            bad=bytearray(f.read_bytes())
            bad[pos]^=17
            p=tmp/str(pos)
            p.write_bytes(bad)
            try:
                with Shard(p) as s:
                    for key in s.index: s.read(key)
            except ValueError as exc:
                assert 'CRC' in str(exc)
            else: raise AssertionError('CRC failure undetected')
        data=rng.normal(size=(9,20,3,3,3))*1e-4
        data[1,0,0,0,0]=1e6
        for w in [0,4]:
            write(tmp/f't{w}',data[w:w+5],dict(spacing=[.0046875,1.,1.,1.]),nominal=4)
        with Shard(tmp/'t0') as a, Shard(tmp/'t4') as b:
            assert next(iter(a.index.values()))[3]==2
            assert next(iter(b.index.values()))[3]==1
            assert np.array_equal(a.load()[-1],b.load()[0])
        res.update(corruption_detected=['payload','header check word'],mixed_tile_seam=0.)
    (ROOT/'query.json').write_text(json.dumps(res,indent=2)+'\n')
    print(res)

if __name__=='__main__': check()
