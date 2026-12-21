"""Read-only audit of a replayed prefix of one grid epoch (legacy -> pipeline).

Run after the benchmark has drained. Read every new metric payload in disk
order, comparing with the old tile CRCs, and compare exterior frames verbatim.
"""
import argparse
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import zlib

import numpy as np

if __package__:
    from . import adaptive_io, atlas_replay, exterior_io
else:
    import adaptive_io, atlas_replay, exterior_io


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load_rows(path):
    return [json.loads(v) for v in (path/'steps.jsonl').read_bytes().splitlines()]


def check_tiles(previous, current):
    stream=adaptive_io.codec
    with stream.StreamShard(previous) as old, stream.StreamShard(current) as new:
        for key in ('shape','spacing','origin','axes_xy','tol','quanta','side',
                    'codec','wide_codes','endpoint_delta3'):
            require(old.meta.get(key)==new.meta.get(key),f'{current} metadata {key}')
        require(len(old.table)==len(new.table),'tile count')
        count=0
        for i,(a,b) in enumerate(zip(stream.ENTRY.iter_unpack(old.table),
                                     stream.ENTRY.iter_unpack(new.table))):
            pos,n,_,crc=b
            require(a[1:]==b[1:] and new.f.tell()==pos,f'{current} tile {i} index')
            data=new.f.read(n)
            require(len(data)==n and zlib.crc32(data)==crc,f'{current} tile {i} contents')
            count+=bool(n)
        require(not new.f.read(1),'trailing codes')
        return len(new.table)//stream.ENTRY.size,count


def restart(path,verify):
    with ZipFile(path) as f:
        if verify:require(f.testzip() is None,f'invalid checkpoint {path}')
        return {v.filename:(v.CRC,v.file_size) for v in f.infolist()
                if v.filename!='__portal_checkpoint__.npy'}


def endpoint_errors(reader,path):
    j,info,s=adaptive_io.load_checkpoint(path)
    grid=reader._select(j)
    grid._select(j)
    # Consume a window sequentially rather than seeking for every tile.
    stream=grid._window
    with stream.f as f:
        f.seek(0)
        stream.f=BytesIO(f.read())
    g=grid.frame(j)
    x=exterior_io.read(grid.root,j)
    def maximum(a,b):
        np.subtract(a,b,out=a)
        np.abs(a,out=a)
        return [float(np.max(a[:10])),float(np.max(a[10:]))]
    inner,outer=maximum(g,s['metric']),maximum(x,s['exterior'])
    require(np.all(np.array([inner,outer])<=stream.meta['tol']),f'frame error at {j}')
    return dict(step=j,inner=inner,outer=outer)


def verify(previous,current):
    epochs=list(current.glob('segment_*'))
    require(len(epochs)==1,'expected one epoch in replay')
    b=epochs[0]
    a=previous/b.name
    new=load_rows(b)
    old=load_rows(a)[:len(new)]
    require(len(old)==len(new)>1,'incomplete source')
    require(not list(current.rglob('*.part')),'uncommitted output')
    metric=sorted(b.glob('metric_*.g4c'))
    tiles=payloads=0
    for file in metric:
        n,k=check_tiles(a/file.name,file)
        tiles+=n
        payloads+=k
    for x,y in zip(old,new):
        for key in ('step','tau','fp64_crc32'):
            require(x[key]==y[key],f"step {x['step']} {key}")
        p,q=x['diagnostics'],y['diagnostics']
        for key in ('step_dt','next_dt','subcycle_midpoint'):
            require(p[key]==q[key],f"step {x['step']} {key}")
        with (b/q['exterior']).open('rb') as f:
            f.seek(q['exterior_offset'])
            require(f.read(q['exterior_bytes'])==(a/p['exterior']).read_bytes(),
                    f"exterior {x['step']}")
    checkpoints=sorted(current.glob('checkpoint_*.npz'))
    require(len(checkpoints)>=2,'expected start and end checkpoints')
    for path in checkpoints:
        require(restart(path,True)==restart(previous/path.name,False),f'checkpoint {path}')
    with atlas_replay.Spacetime(current) as st:
        reader=st.reader
        require((reader.first,reader.last)==(new[0]['step'],new[-1]['step']),'coverage')
        np.testing.assert_array_equal(reader.knots,[v['tau'] for v in new])
        errors=[endpoint_errors(reader,p) for p in checkpoints]
        stop=reader.time_at(reader.last-1)
        for tau in reader.knots:
            require(np.isfinite(reader.at(tau,(0.,0.,0.))).all(),'collar read')
        rays=[]
        for sheet in (0,1):
            ray=st.backtrace(st.t_max,(st.D+7.,0.,0.),(1.,0.,0.),
                             sheet=sheet,until=stop,substeps=2)
            require(np.isfinite(ray.xyz).all() and np.isfinite(ray.null).all()
                    and np.isclose(ray.tau[-1],stop,rtol=0,atol=1.e-12),'null ray')
            rays.append(float(abs(ray.null).max()))
    return dict(first=new[0]['step'],last=new[-1]['step'],matched_states=len(new),
                windows=len(metric),tile_entries=tiles,nonempty=payloads,exterior_frames=len(new),
                exterior_files=len(list(b.glob('*.g4p'))),checkpoints=len(checkpoints),
                bytes=sum(p.stat().st_size for p in current.rglob('*') if p.is_file()),
                checkpoint_max_errors=errors,null_residuals=rays)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous',type=Path)
    parser.add_argument('current',type=Path)
    args=parser.parse_args()
    print(json.dumps(verify(args.previous,args.current),indent=2))
