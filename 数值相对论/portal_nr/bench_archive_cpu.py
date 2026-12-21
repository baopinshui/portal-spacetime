"""CPU-only benchmark. Feed the same nonuniform physical knots to both encoders.

No GPU, solver output, or disk I/O is used. Time the complete construction of
G4CARRY3 windows, including indexing and CRCs, after first-call compilation.
"""
from pathlib import Path
from statistics import median
from time import perf_counter
from unittest.mock import patch

import numpy as np

if __package__:
    from .test_pipeline_cpu import pipe,reference_pack
else:
    from test_pipeline_cpu import pipe,reference_pack


def trace():
    n=(60,60,64)
    rng=np.random.default_rng(82)
    x,y,z=np.ogrid[-1:1:60j,-1:1:60j,-1:1:64j]
    phase=(x*x+y*y+z*z)[None]*np.arange(1.,11.)[:,None,None,None]
    mask=np.exp(-4*(x*x+y*y+z*z))
    omega=np.linspace(2.,40.,10)[:,None,None,None]
    q=rng.standard_normal((10,*n))*1.e-6
    for tau in (0.,1.9e-4,3.74e-4,5.51e-4,7.23e-4):
        yield np.concatenate((mask*np.sin(phase+omega*tau)+q,
                              omega*mask*np.cos(phase+omega*tau)))


def encode(data,packer):
    codec=pipe.adaptive.codec
    shape=(len(data),*data[0].shape)
    info=dict(spacing=[1.9e-4,.1,.1,1.])
    sink=pipe._Pages(pipe._Arena(None,128<<20))
    with patch.object(codec,'_pack',packer):
        start=perf_counter()
        with codec.StreamWriter(Path('synthetic.g4c'),shape,info,e=1.e-8,ed=1.e-6,
                nominal=8,workers=4,spatial=True,wide=True,sink=sink) as writer:
            for frame in data:writer.feed(frame)
            stats=writer.finish()
            duration=perf_counter()-start
            assert not sink.arena.spilled
            payload=b''.join(sink.chunks())
            assert len(payload)==stats['bytes']
    return duration,payload


def benchmark():
    data=list(trace())
    codecs=(reference_pack,pipe.adaptive.codec._pack)
    for width in (1,2,4):
        frames=data[:width+1]
        _,expected=encode(frames,codecs[0])
        times=[[],[]]
        for i in range(6):
            for j in (i%2,1-i%2):
                elapsed,payload=encode(frames,codecs[j])
                assert payload==expected
                if i:times[j].append(elapsed)
        before,after=map(median,times)
        print(f'{width} intervals, {len(expected)/1e6:.2f} MB, byte-identical, '
              f'{before:.3f} -> {after:.3f} s, {before/after:.2f}x',flush=True)


if __name__=='__main__':
    benchmark()
