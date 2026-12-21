"""Turn a closed, fingerprinted v4 FP64 history into verified G4CARRY3 windows.

Only metric_NNNNNNNNNNNN.npy inputs of a verified, published window may be
retired. The shared raw endpoint stays available to the following window.
All restart files stay in place. Repeat the same command to resume.
"""
import argparse
from contextlib import ExitStack
import ctypes
from datetime import datetime
import json
import math
import os
from pathlib import Path
import shutil
import struct
import tempfile
import time
import zlib

import numpy as np

if __package__:
    from .adaptive_io import ArchiveReader, codec, io, time_at
else:
    from adaptive_io import ArchiveReader, codec, io, time_at


WINDOW=8
TOL=(1.e-8,1.e-6)
SIDE=io._TILE
FORMAT='verified-history-v1'


def _crc_combiner():
    # Raw frames are component-major. Combine the 20 incremental CRCs in
    # their original order without a second multi-terabyte read.
    if hasattr(zlib,'crc32_combine'):return zlib.crc32_combine
    if os.name=='nt':
        lib=ctypes.CDLL(str(Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/zlib.dll'))
    else:
        from ctypes.util import find_library
        lib=ctypes.CDLL(find_library('z'))
    fn=lib.crc32_combine
    fn.argtypes=(ctypes.c_ulong,ctypes.c_ulong,ctypes.c_long)
    fn.restype=ctypes.c_ulong
    return fn


_combine=_crc_combiner()


def _json_read(path):
    return json.loads(path.read_bytes())


def _atomic(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,suffix='.tmp') as f:
        f.write(data)
        io._sync(f)
    Path(f.name).replace(path)


def _identity(path):
    if path.is_symlink() or not path.is_file():raise ValueError(f'expected regular file {path}')
    s=path.stat()
    if s.st_nlink!=1:raise ValueError(f'linked file {path}')
    return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns]


def _checksum(path):
    crc=0
    with path.open('rb') as f:
        while block:=f.read(4*2**20):crc=zlib.crc32(block,crc)
    return crc


def _intervals(first,last,origin=0,every=0):
    while first<last:
        remaining=last-first
        if every:remaining=min(remaining,every-(first-origin)%every)
        n=min(WINDOW,1<<(remaining.bit_length()-1))
        yield first,n
        first+=n


def _frame_path(folder,j):
    return folder/f'metric_{j:012d}.npy'


def _input(f,shape):
    if np.lib.format.read_magic(f)!=(1,0):raise ValueError('expected NPY 1.0')
    dims,fortran,dtype=np.lib.format.read_array_header_1_0(f)
    if dims!=shape or fortran or dtype!=np.float64:
        raise ValueError(f'wrong metric layout {f.name}')
    offset=f.tell()
    if os.fstat(f.fileno()).st_size!=offset+math.prod(shape)*8:
        raise ValueError(f'wrong metric size {f.name}')
    return offset


def _read_band(f,offset,lo,frame,nx,crc):
    plane=8*math.prod(frame.shape[2:])
    for k,a in enumerate(frame):
        f.seek(offset+(k*nx+lo)*plane)
        target=memoryview(a).cast('B')
        if f.readinto(target)!=len(target):raise OSError(f'short read {f.name}')
        crc[k]=zlib.crc32(target,crc[k])


def _encode_band(local,frames,info,workers):
    with codec.StreamWriter(local,frames.shape,info,*TOL,side=SIDE,workers=workers,
                            spatial=True,wide=True,nominal=WINDOW) as w:
        for frame in frames:w.feed(frame)
        w.finish()
    return w.meta


def _append_band(out,local,header,table,first_tile,tiles):
    """Copy an intact band and remap only its tile offsets in the global index."""
    with codec.StreamShard(local) as band:
        origin=band.f.tell()
        out.seek(0,2)
        shift=out.tell()-origin
        n=len(band.index)
        for event in range(len(band.output)):
            for i in range(n):
                pos=(event*n+i)*codec.ENTRY.size
                off,size,raw,crc=codec.ENTRY.unpack_from(band.table,pos)
                dst=(event*tiles+first_tile+i)*codec.ENTRY.size
                codec.ENTRY.pack_into(table,dst,off+shift,size,raw,crc)
        shutil.copyfileobj(band.f,out,2**20)
    out.seek(12)
    out.write(struct.pack('<I',zlib.crc32(table,zlib.crc32(header))))
    out.seek(16+len(header))
    out.write(table)
    out.flush()
    return n


def _readback(path,lo,frames,shape,info):
    """Read the destination using the normal decoder at every site and knot."""
    hi=lo+frames.shape[2]
    error=np.zeros(2)
    checked=0
    with codec.StreamShard(path) as rd:
        if (rd.shape!=shape or rd.side!=SIDE or rd.meta['origin']!=info['origin'] or
            rd.meta['spacing']!=info['spacing'] or rd.meta['axes_xy']!=info['axes_xy'] or
            tuple(rd.meta['tol'])!=TOL):
            raise ValueError('wrong window geometry, tolerances or clock')
        for x,y,z in rd.index:
            if not lo<=x<hi:continue
            tile=rd.read((x,y,z))
            ref=frames[codec.cut((x-lo,y,z),SIDE)]
            if ref.shape!=tile.shape:raise ValueError('tile shape mismatch')
            diff=np.abs(tile-ref).reshape(len(frames),2,-1)
            error=np.maximum(error,diff.max(axis=(0,2)))
            checked+=tile.size
    if checked!=frames.size or not np.all(error<=TOL):
        raise ValueError(f'failed full numerical readback {checked}, errors {error}')
    return error


def _encode(path,inputs,rows,meta,start,n,workers,band_tiles,reserve):
    shape=tuple(meta['shape'])
    _,nx,ny,nz=shape
    whole=(n+1,*shape)
    info=meta['info']
    info=dict(info,origin=[time_at(info,start),*info['origin'][1:]])
    tiles=math.prod((s+b-1)//b for s,b in zip(shape[1:],SIDE))
    table=bytearray(tiles*codec.ENTRY.size*sum(bool(e[2]) for e in codec.schedule(n)))
    first_tile=0
    crc=[[0]*20 for _ in inputs]
    errors=np.zeros(2)
    # Keep the host working set small enough to coexist with CUDA evolution.
    cost=(n+1+max(1,2*(n.bit_length()-1)))*SIDE[0]*ny*nz*160
    width=SIDE[0]*min(band_tiles,max(1,1150*2**20//cost))
    with ExitStack() as stack:
        scratch=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='nr_band_')))
        sources=[stack.enter_context(f.open('rb',buffering=0)) for f in inputs]
        offsets=[_input(f,shape) for f in sources]
        out=stack.enter_context(path.open('xb'))
        for lo in range(0,nx,width):
            if shutil.disk_usage(path.parent).free<reserve+2**32:
                raise io.ArchiveFull('reserve reached during conversion')
            frames=np.empty((n+1,20,min(width,nx-lo),ny,nz),np.float64)
            for f,offset,frame,c in zip(sources,offsets,frames,crc):
                _read_band(f,offset,lo,frame,nx,c)
            del frame
            local=scratch/f'band-{lo}.g4c'
            band_meta=_encode_band(local,frames,info,workers)
            if not lo:
                header=io._json(dict(band_meta,shape=whole)).rstrip()
                out.write(codec.WIDE_MAGIC+struct.pack('<II',len(header),0)+header)
                out.write(table)
            first_tile+=_append_band(out,local,header,table,first_tile,tiles)
            errors=np.maximum(errors,_readback(path,lo,frames,whole,info))
            del frames
            local.unlink()
        if first_tile!=tiles:raise ValueError('missing spatial tiles')
        for j,parts in enumerate(crc,start):
            combined=parts[0]
            for value in parts[1:]:combined=_combine(combined,value,8*nx*ny*nz)
            if combined!=rows[j]['fp64_crc32']:raise ValueError(f'source CRC mismatch at step {j}')
        io._sync(out)
    return errors.tolist()


def _raw_log(folder):
    source=folder/'steps.fp64.jsonl'
    if not source.exists():source=folder/'steps.jsonl'
    rows=[json.loads(line) for line in source.read_bytes().splitlines()]
    if not rows:raise ValueError(f'no published rows in {folder}')
    result={}
    for row in rows:
        j=row['step']
        if (type(j)!=int or not 0<=j<10**12 or j in result or
                row['metric']!=_frame_path(folder,j).name or type(row['fp64_crc32'])!=int):
            raise ValueError(f'bad raw step {j} in {folder}')
        result[j]=row
    return result


def _plan(root):
    if root.is_symlink() or root.is_junction():raise ValueError('expected physical run directory')
    top=_json_read(root/'run.json')
    if top['format']!='portal-nr-moving-grid-v1' or not top['fingerprint']:
        raise ValueError('expected a fingerprinted adaptive history')
    marker=root/'packing.json'
    if marker.exists():
        plan=_json_read(marker)
        if (plan.get('format')!=FORMAT or plan['window']!=WINDOW or tuple(plan['tol'])!=TOL
                or plan['root']!=str(root.resolve())):
            raise ValueError('conversion settings or root changed')
        return plan
    if not top['raw'] or any(root.rglob('*.part')) or any(root.rglob('*.g4c')):
        raise ValueError('only closed, unconverted raw runs may be selected')
    cursor=top['first_step']
    ends={}
    for folder in sorted(root.glob('segment_*')):
        if folder.is_symlink() or folder.is_junction() or folder.name!=f'segment_{cursor:012d}':
            raise ValueError(f'bad segment {folder}')
        meta=_json_read(folder/'run.json')
        rows=_raw_log(folder)
        last=max(rows)
        if (not meta['raw'] or meta['first_step']!=cursor or last<=cursor or last>meta['last_step']
                or list(rows)!=list(range(cursor,last+1))):
            raise ValueError('invalid temporal domain')
        for j,row in rows.items():
            if row['tau']!=time_at(meta['info'],j) or _identity(_frame_path(folder,j))[2]!=row['metric_bytes']:
                raise ValueError(f'bad raw sizes or time in {folder} at {j}')
        cursor=ends[folder.name]=last
    with ArchiveReader(root) as reader:
        if reader.last!=cursor:raise ValueError('raw archive coverage')
    for j in (top['first_step'],cursor):
        if not (root/f'checkpoint_{j:012d}.npz').is_file():raise ValueError(f'missing restart at {j}')
    plan=dict(format=FORMAT,root=str(root.resolve()),ends=ends,window=WINDOW,tol=TOL,
              checkpoints={p.name:_identity(p) for p in root.glob('checkpoint_*.npz')})
    _atomic(marker,io._json(plan))
    return plan


def _verify_file(dest,receipt,rows,start,n):
    if (receipt['format']!=FORMAT or receipt['start']!=start or receipt['n']!=n
        or receipt['source_crcs']!=[rows[j]['fp64_crc32'] for j in range(start,start+n+1)]
        or len(receipt['identities'])!=n+1 or not np.all(np.array(receipt['errors'])<=TOL)
        or _identity(dest)[2]!=receipt['bytes'] or _checksum(dest)!=receipt['crc32']):
        raise ValueError(f'published archive failed verification: {dest}')
    with codec.StreamShard(dest) as rd:
        if rd.shape[0]!=n+1 or rd.meta['origin'][0]!=rows[start]['tau']:
            raise ValueError('inconsistent verified window')


def _publish(folder,meta,rows,start,n,workers,band_tiles,reserve):
    dest=folder/f'metric_{start:012d}_{n}.g4c'
    report=dest.with_suffix('.verified.json')
    inputs=[_frame_path(folder,j) for j in range(start,start+n+1)]
    if dest.exists():
        receipt=_json_read(report)
    else:
        identities=[_identity(f) for f in inputs]
        before=time.perf_counter()
        stage=folder/('.'+dest.name+'.packing')
        if stage.exists():
            # A crash before publication leaves all inputs intact.
            if stage.is_symlink() or stage.stat().st_nlink!=1:raise ValueError('unexpected temporary link')
            stage.rename(folder/f'.unfinished-{time.time_ns()}')
        errors=_encode(stage,inputs,rows,meta,start,n,workers,band_tiles,reserve)
        if identities!=[_identity(f) for f in inputs]:raise ValueError('inputs changed during read')
        receipt=dict(format=FORMAT,start=start,n=n,errors=errors,bytes=stage.stat().st_size,
                     crc32=_checksum(stage),identities=identities,checked_at=datetime.now().astimezone().isoformat(),
                     source_crcs=[rows[j]['fp64_crc32'] for j in range(start,start+n+1)],
                     seconds=time.perf_counter()-before)
        _atomic(report,io._json(receipt))
        stage.rename(dest)
    _verify_file(dest,receipt,rows,start,n)
    return receipt


def _retire(folder,receipt,last):
    start=receipt['start']
    stop=start+receipt['n']
    # Derive paths locally. Never remove the shared endpoint before the
    # next window has also been verified, or any restart / diagnostic.
    to_retire=[]
    for j in range(start,stop+int(stop==last)):
        path=_frame_path(folder,j)
        if not path.exists():continue
        if _identity(path)!=receipt['identities'][j-start]:
            raise ValueError(f'raw frame changed after verification: {path}')
        to_retire.append((path,receipt['identities'][j-start]))
    for path,identity in to_retire:
        if _identity(path)!=identity:raise ValueError(f'raw frame changed: {path}')
        path.unlink()


def _commit_meta(folder,meta,last):
    backup=folder/'run.fp64.json'
    if not backup.exists():_atomic(backup,(folder/'run.json').read_bytes())
    packed=dict(meta,raw=False,window=WINDOW,tol=TOL,last_step=last,converted=FORMAT)
    _atomic(folder/'run.json',io._json(packed))


def _commit_segment(folder,meta,rows,receipts):
    prior=folder/'steps.fp64.jsonl'
    if not prior.exists():_atomic(prior,(folder/'steps.jsonl').read_bytes())
    ends={r['start']+r['n']:r for r in receipts}
    output=[]
    for j,source in rows.items():
        row=dict(source)
        row.pop('metric')
        row.pop('metric_bytes')
        row['source_committed_before_log']=row.pop('committed_before_log')
        if j in ends:
            r=ends[j]
            row.update(metric=f"metric_{r['start']:012d}_{r['n']}.g4c",metric_bytes=r['bytes'])
        output.append(io._json(row))
    _atomic(folder/'steps.jsonl',b''.join(output))
    _commit_meta(folder,meta,max(rows))


def convert(root,*,workers=2,band_tiles=2,reserve=200*2**30,after_window=None):
    """Only call on a closed run with authorization to replace verified FP64 frames."""
    root=Path(root).absolute()
    if min(workers,band_tiles)<1 or reserve<0:raise ValueError('conversion parameters')
    if root.is_symlink() or root.is_junction():raise ValueError('expected physical directory')
    with (root/'packing.lock').open('a+b') as lock:
        if os.name=='nt':
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        plan=_plan(root)
        top=_json_read(root/'run.json')
        first=top['first_step']
        last=max(plan['ends'].values())
        if not top['raw']:
            if top.get('converted')!=FORMAT:raise ValueError('expected raw source')
            return _json_read(root/'packing_status.json')
        status=dict(source=str(root),first=first,last=last,windows=0,retired_bytes=0,
                    packed_bytes=0,max_errors=[0.,0.],complete=False,checkpoints=len(plan['checkpoints']))
        _atomic(root/'packing_status.json',io._json(status))
        for folder in sorted(root.glob('segment_*')):
            if folder.is_symlink() or folder.is_junction() or folder.name not in plan['ends']:
                raise ValueError('unexpected directory')
            end=plan['ends'][folder.name]
            rows=_raw_log(folder)
            meta=_json_read(folder/'run.json')
            receipts=[]
            if end!=max(rows) or meta['first_step']!=min(rows):raise ValueError('changed segment')
            for start,n in _intervals(min(rows),end,first,top['checkpoint_every']):
                receipt=_publish(folder,meta,rows,start,n,workers,band_tiles,reserve)
                receipts.append(receipt)
                # Confirm both the new prefix and unconverted tail can be
                # opened through the public reader before releasing space.
                with ArchiveReader(root) as reader:
                    if reader.last!=last or reader.first!=first:raise ValueError('incomplete history')
                    grid=reader._select(start)
                    grid._select(start)
                    if grid.raw or grid._base!=start:raise ValueError('new archive not selected')
                _retire(folder,receipt,end)
                status['windows']+=1
                status['packed_bytes']+=receipt['bytes']
                status['retired_bytes']+=sum(rows[j]['metric_bytes'] for j in range(start,start+n+int(start+n==end)))
                status['max_errors']=np.maximum(status['max_errors'],receipt['errors']).tolist()
                status.update(through=start+n,last_window_seconds=receipt['seconds'],
                              updated=datetime.now().astimezone().isoformat())
                _atomic(root/'packing_status.json',io._json(status))
                print(json.dumps(status),flush=True)
                if after_window:after_window(status)
            _commit_segment(folder,meta,rows,receipts)
        if plan['checkpoints']!={p.name:_identity(p) for p in root.glob('checkpoint_*.npz')}:
            raise ValueError('checkpoint identity changed')
        with ArchiveReader(root) as reader:
            if reader.last!=last or any(g.raw for g in reader._grids.values()):raise ValueError('incomplete conversion')
        _commit_meta(root,top,last)
        with ArchiveReader(root) as reader:
            if reader.last!=last or reader.raw:raise ValueError('final archive check failed')
        status.update(complete=True,updated=datetime.now().astimezone().isoformat())
        _atomic(root/'packing_status.json',io._json(status))
        print(json.dumps(status),flush=True)
        return status


def _background():
    """Keep low disk priority without paging the active band at 32 MiB."""
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    handle=ctypes.c_void_p(-1)
    low,high,flags=ctypes.c_size_t(),ctypes.c_size_t(),ctypes.c_ulong()
    if not kernel.GetProcessWorkingSetSizeEx(handle,ctypes.byref(low),ctypes.byref(high),ctypes.byref(flags)):
        raise ctypes.WinError(ctypes.get_last_error())
    if not kernel.SetPriorityClass(handle,0x00100000):
        raise ctypes.WinError(ctypes.get_last_error())
    if not kernel.SetProcessWorkingSetSizeEx(handle,low,high,flags):
        raise ctypes.WinError(ctypes.get_last_error())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs',nargs='+',type=Path)
    parser.add_argument('--replace-verified-frames',action='store_true',required=True)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--band-tiles',type=int,default=2)
    parser.add_argument('--background',action='store_true')
    args=parser.parse_args()
    if args.background and os.name=='nt':_background()
    for root in args.runs:
        print('closed history',root,flush=True)
        convert(root,workers=args.workers,band_tiles=args.band_tiles)


if __name__=='__main__':main()
