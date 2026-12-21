"""CPU replay of published variable-dt FP64 frames. Never writes to the solver run."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
from time import perf_counter
import zlib

import numpy as np
from adaptive_io import AdaptiveArchive, ArchiveReader, Spacetime, codec, load_checkpoint, time_at


def stage(root, output, first, split, last, x0, width):
    """Stage only closed NPY files, crop by whole codec tiles in x, keep all y,z."""
    root=Path(root)
    dest=Path(output)
    if root.resolve() in dest.resolve().parents or root.resolve()==dest.resolve():
        raise ValueError('stage outside the source run')
    meta=json.loads((root/'run.json').read_bytes())
    if not meta['raw'] or not first<split<last:
        raise ValueError('need two raw epochs and an interior time cut')
    paths=sorted(root.glob('segment_*'))
    after=root/f'segment_{split:012d}'
    if after not in paths or not paths.index(after):
        raise ValueError('no preceding time epoch')
    before=paths[paths.index(after)-1]
    epochs=[]
    for folder,start,end in ((before,first,split),(after,split,last)):
        m=json.loads((folder/'run.json').read_bytes())
        info=m['info']
        if not 0<=x0<x0+width<=m['shape'][1] or width<4:
            raise ValueError('invalid x slice')
        if not (folder/f'metric_{end:012d}.npy').is_file():
            raise ValueError('interval not published')
        info['axes_xy'][0]=info['axes_xy'][0][x0:x0+width]
        info['origin'][1]=info['axes_xy'][0][0]
        info['offset'][0]-=x0
        info.pop('certified_static_until',None)
        info['shape'][1]=m['shape'][1]=width
        m.update(first_step=start,last_step=end)
        epochs.append(m)
    if epochs[1]['info']['spacing'][0]*2!=epochs[0]['info']['spacing'][0]:
        raise ValueError('expected dt halving')
    needed=sum((m['last_step']-m['first_step']+1)*8*int(np.prod(m['shape'])) for m in epochs)
    if shutil.disk_usage(dest.parent).free<needed+2**30:
        raise ValueError('insufficient staging storage')
    dest.mkdir()
    meta.update(info=epochs[0]['info'],shape=epochs[0]['shape'],first_step=first,last_step=last,
                replay_only=True,source=str(root),x_slice=[x0,x0+width])
    for src,m in zip((before,after),epochs):
        start=m['first_step']
        sub=dest/f'segment_{start:012d}'
        sub.mkdir()
        (sub/'run.json').write_text(json.dumps(m),encoding='utf8')
        for j in range(start,m['last_step']+1):
            name=f'metric_{j:012d}.npy'
            src_frame=np.load(src/name,mmap_mode='r',allow_pickle=False)
            frame=src_frame[:,x0:x0+width].copy()
            del src_frame
            if list(frame.shape)!=m['shape'] or frame.dtype!=np.float64:
                raise ValueError('unexpected source frame')
            np.save(sub/name,frame,allow_pickle=False)
            print('staged',src.name,j,flush=True)
    (dest/'run.json').write_text(json.dumps(meta),encoding='utf8')


def replay(source,dest,window,workers,tol):
    meta=json.loads((source/'run.json').read_bytes())
    if not meta.get('replay_only'):raise ValueError('stage a read-only slice first')
    segments=sorted(source.glob('segment_*'))
    first,last=meta['first_step'],meta['last_step']
    split=int(segments[1].name.split('_')[-1])
    # Actual checkpoint cadence is 32, first checkpoint after the cut at 1056.
    # The 8-step cadence on this 16-step extract has the same inner boundary.
    stamps=[]
    with AdaptiveArchive(dest,first,last-first,window=window,workers=workers,
            checkpoint_every=8,tol=tol,fingerprint=True) as ar:
        for n,src in enumerate(segments):
            m=json.loads((src/'run.json').read_bytes())
            info=dict(m['info'],model='replay-only')
            start=m['first_step']
            with ar.segment(info,start,last-start) as part:
                for j in range(start,m['last_step']+1):
                    frame=np.load(src/f'metric_{j:012d}.npy',allow_pickle=False)
                    t=perf_counter()
                    row=part.push(j,frame,lambda:dict(metric=frame),{},halve=n==0 and j==split)
                    elapsed=perf_counter()-t
                    stamps.append(dict(step=j,seconds=elapsed,checkpoint='checkpoint' in row,
                                       sealed=row.get('sealed',[])))
                    print(window,j,round(elapsed,3),flush=True)
    if list(dest.rglob('*.part')):raise ValueError('incomplete stream')
    raw=sum(f.stat().st_size for f in source.glob('segment_*/metric*.npy'))
    sizes={f.name:f.stat().st_size for f in sorted(dest.glob('segment_*/metric*.g4c'))}
    checkpoints=sum(f.stat().st_size for f in dest.glob('checkpoint*.npz'))
    warm=sum(s['seconds'] for s in stamps)
    with codec.StreamShard(next(dest.glob('segment_*/metric*.g4c'))) as f:
        backend=f.meta['codec']
    return dict(window=window,workers=workers,codec=backend,tol=[tol,tol*100],
                metric_bytes=sum(sizes.values()),raw_metric_bytes=raw,shards=sizes,
                fp64_metric_checkpoints_bytes=checkpoints,total_bytes=ar.bytes,
                metric_ratio=raw/sum(sizes.values()),
                ratio_with_identical_metric_checkpoints=(raw+checkpoints)/(sum(sizes.values())+checkpoints),
                push_seconds=warm,push_s_per_advance=warm/(last-first),stamps=stamps)


def validate(source,dest,tol):
    err=np.zeros(2)
    peak=np.zeros(2)
    checks=0
    seam=None
    # Check every stored knot, including both copies at time changes.
    for folder in sorted(dest.glob('segment_*')):
        original=source/folder.name
        for path in sorted(folder.glob('metric*.g4c')):
            start=int(path.name.split('_')[1])
            with codec.StreamShard(path) as w:
                frames=[np.load(original/f'metric_{j:012d}.npy',mmap_mode='r')
                        for j in range(start,start+w.shape[0])]
                for pos in w.index:
                    tile=w.read(pos)
                    sl=codec.cut(pos,w.side)[1:]
                    for i,f in enumerate(frames):
                        ref=f[sl].reshape(2,-1)
                        err=np.maximum(err,np.max(np.abs(tile[i].reshape(2,-1)-ref),axis=1))
                        peak=np.maximum(peak,np.max(np.abs(ref),axis=1))
                del frames
    if not np.all(err<=[tol,tol*100]):raise AssertionError(err)
    with Spacetime(source) as a,Spacetime(dest) as b:
        np.testing.assert_array_equal(a.reader.knots,b.reader.knots)
        split=a.reader.starts[1]
        seam=a.reader.time_at(split)
        for p in sorted(dest.glob('checkpoint*.npz')):
            j,info,data=load_checkpoint(p)
            np.testing.assert_array_equal(a.reader.frame(j),data['metric'])
            if j==split:assert info['halve_at']==split
            checks+=1
        sample=np.zeros(5)
        rng=np.random.default_rng(1055)
        for t,u in zip(a.reader.knots[:-1],a.reader.knots[1:]):
            for frac in (.25,.5,.75):
                xyz=rng.uniform([-.25,-2.,0.],[.2,2.,2*np.pi*a.D])
                k=t+frac*(u-t)
                sample=np.maximum(sample,np.max(abs(a.at(k,*xyz)-b.at(k,*xyz)),axis=(1,2)))
        rays=[]
        for x,y,phi in [(0,0,84),(.15,-1.5,84),(.07,.05,0),(.1,-3,34)]:
            for v in ((.73,.68,.2),(-.25,.4,.88)):
                xyz=(x,y,phi*a.reader.ds[3])
                def trace(st):
                    return st.backtrace(st.t_max,xyz,v,until=st.t_min,substeps=4)
                orig,packed=trace(a),trace(b)
                np.testing.assert_array_equal(orig.tau,packed.tau)
                assert seam in orig.tau
                v0,v1=orig.direction[-1],packed.direction[-1]
                rays.append([float(np.linalg.norm(orig.xyz[-1]-packed.xyz[-1])),
                             float(np.arctan2(np.linalg.norm(np.cross(v0,v1)),np.dot(v0,v1))),
                             float(abs(packed.frequency[-1]/orig.frequency[-1]-1.))])
        return dict(tau=[a.t_min,seam,a.t_max],knots_equal=True,exact_metric_checkpoints=checks,
                    max_nodal_errors=err.tolist(),max_abs_source=peak.tolist(),
                    off_grid_samples=3*(len(a.reader.knots)-1),max_off_grid_errors=sample.tolist(),
                    rays=len(rays),max_ray_endpoint_xyz_angle_frequency=np.max(rays,axis=0).tolist())


def whole_grid(run,root,start,windows,workers,tol):
    """Bound memory during a live run. Every tile stays intact, no subsampling."""
    top=json.loads((run/'run.json').read_bytes())
    folder=max(p for p in run.glob('segment_*') if int(p.name.split('_')[-1])<=start)
    m=json.loads((folder/'run.json').read_bytes())
    info=m['info']
    count=max(windows)
    if not top['raw'] or any(count%w or w&(w-1) for w in windows):
        raise ValueError('need raw source and nested windows')
    paths=[folder/f'metric_{i:012d}.npy' for i in range(start,start+count+1)]
    if not all(p.is_file() for p in paths):raise ValueError('use published frames of one epoch')
    steps=[p.stat() for p in paths]
    raw=sum(p.st_size for p in steps[1:])
    widths=48
    nx=m['shape'][1]
    result={w:dict(window=w,workers=workers,metric_bytes=0,extra_headers=0,elapsed=0.,
                   max_nodal_errors=[0.,0.],midpoints=0) for w in windows}
    read_seconds=0.
    for lo in range(0,nx,widths):
        hi=min(nx,lo+widths)
        t=perf_counter()
        frames=[np.load(p,mmap_mode='r',allow_pickle=False)[:,lo:hi].copy() for p in paths]
        read_seconds+=perf_counter()-t
        print('loaded x',lo,hi,'read seconds',read_seconds,flush=True)
        for w in windows:
            r=result[w]
            for j in range(0,count,w):
                meta=dict(info,origin=[time_at(info,start+j),*info['origin'][1:]])
                file=root/f'grid_{lo}_{j}_{w}.g4c'
                t=perf_counter()
                with codec.StreamWriter(file,(w+1,*frames[0].shape),meta,e=tol,ed=100*tol,
                            nominal=w,workers=workers,wide=True,spatial=True) as writer:
                    for k in range(j,j+w+1):
                        if not j or k!=j:zlib.crc32(frames[k])
                        writer.feed(frames[k])
                    stats=writer.finish()
                r['elapsed']+=perf_counter()-t
                r['metric_bytes']+=stats['bytes']
                # Each independent tile has identical input and byte planes
                # to the unsliced writer. Only header multiplicity differs.
                whole=dict(writer.meta,shape=[w+1,*m['shape']])
                actual_header=16+len(writer.header)
                whole_header=16+len(json.dumps(whole,ensure_ascii=False,separators=(',',':')).encode())
                r['extra_headers']+=actual_header-(whole_header if not lo else 0)
                r['midpoints']+=stats['midpoints']
                r['codec']=stats['codec']
                error=np.array(r['max_nodal_errors'])
                with codec.StreamShard(file) as rd:
                    for pos in rd.index:
                        tile=rd.read(pos)
                        sl=codec.cut(pos,rd.side)[1:]
                        for k in range(w+1):
                            diff=tile[k]-frames[j+k][sl]
                            error=np.maximum(error,np.max(np.abs(diff.reshape(2,-1)),axis=1))
                if not np.all(error<=[tol,tol*100]):raise AssertionError(error)
                r['max_nodal_errors']=error.tolist()
                file.unlink()
            print(w,'encoded seconds',r['elapsed'],'bytes',r['metric_bytes'],flush=True)
        del frames
    cadence=top['checkpoint_every']
    # A regrid checkpoint contains the previous mesh. Use the current
    # uncompressed metric and two FP64 six-component material states.
    ck=8*int(np.prod(m['shape']))+96*int(np.prod(info['material_shape']))
    for w,r in result.items():
        size=r['metric_bytes']-r['extra_headers']
        r.update(steady_bytes_per_step=size/count,steady_metric_ratio=raw/size,
                 steady_factor_with_scheduled_restart=(raw/count+ck/cadence)/(size/count+ck/cadence) if cadence else None,
                 carry_bytes=codec.state_bytes(w,m['shape']),write_s_per_advance=r['elapsed']/count)
    return dict(source=str(run),first=start,last=start+count,shape=m['shape'],dt=info['spacing'][0],
                tol=[tol,tol*100],bands_x=widths,scheduled_every=cadence,raw_bytes_per_step=raw/count,
                checkpoint_array_bytes=ck,source_read_s=read_seconds,
                raw_creation_to_last_write_s=[p.st_mtime-getattr(p,'st_birthtime',p.st_ctime) for p in steps[1:]],
                raw_interval_s=(steps[-1].st_mtime-steps[0].st_mtime)/count,
                conditions='All 20 FP64 fields, all sites. CPU, warmed JIT, tile-aligned x bands in local scratch. Includes CRC and fsync, excludes source reads, RK, checkpoints, diagnostics. Steady ratios count the shared raw endpoint once. Checkpoint amortization excludes unscheduled cuts.',
                runs=list(result.values()))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path)
    parser.add_argument('--stage',type=Path,help='reuse an existing staged slice')
    parser.add_argument('--whole',type=int,help='test all grid tiles from this step within one epoch')
    parser.add_argument('--report',type=Path,required=True)
    parser.add_argument('--windows',type=int,nargs='+',default=[8,4])
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--tol',type=float,default=1.e-8)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='portal_clock_') as temp:
        root=Path(temp)
        source=args.stage or root/'source'
        if args.whole is None and not args.stage:
            stage(args.run,source,1048,1055,1064,120,24)
        m=json.loads(((args.run if args.whole is not None else source)/'run.json').read_bytes())
        with codec.StreamWriter(root/'warm.g4c',(3,20,4,4,4),m['info'],wide=True,spatial=True) as w:
            for i in range(3):w.feed(np.full(w.shape[1:],i*.1))
            w.finish()
        if args.whole is not None:
            report=whole_grid(args.run,root,args.whole,args.windows,args.workers,args.tol)
            args.report.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
            print(json.dumps(report))
            return
        report={k:m[k] for k in ('source','first_step','last_step','shape','x_slice')}
        report.update(conditions='CPU, local scratch disk, warmed JIT. Push includes CRC, metric-only FP64 checkpoints and fsync. Excludes reading inputs, matter and RK evolution.',runs=[])
        for n,win in enumerate(args.windows):
            dest=root/f'output{n}'
            result=replay(source,dest,win,args.workers,args.tol)
            result.update(validate(source,dest,args.tol))
            report['runs'].append(result)
            args.report.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
            print(json.dumps({k:v for k,v in result.items() if k!='stamps'}),flush=True)


if __name__=='__main__':
    main()
