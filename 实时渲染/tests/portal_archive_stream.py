"""One-frame-at-a-time dyadic Hermite metric archive.

feed() consumes [2*ncomp,nx,ny,nz] FP64, never a full time window.
Records are sparse zstd (or zlib) blocks. G4CARRY1 uses its own on-disk order
but the same integer codes and Hermite decoder as portal_archive.G4HERM01.
Every full time window is independent. To chain windows, repeat the shared
endpoint and keep the nominal span, time step and quanta fixed.
G4CARRY3 supports smaller time steps with 64-bit integer arithmetic and
1/2/4/8 byte nonzero words selected independently in each record.

For offline random access, repack(source, target) stores each spatial tile
in a single G4HERM01 record without decoding or re-quantizing any floats.

python tests/portal_archive_stream.py
The regression uses the source.npy from portal_archive_source.py. It writes
a small stream.json in tests/archive_trial and removes its temporary shard.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
import struct
import tempfile
import time
import zlib
from pathlib import Path

import numpy as np
from numba import njit

import portal_archive as archive
from portal_archive import mid, pred, zz, restore, tiles, cut, ROOT

MAGIC = b'G4CARRY1'
WIDE_MAGIC = b'G4CARRY3'
ENTRY = struct.Struct('<QIII')  # offset, compressed nbytes, raw nbytes, crc32


def _rank(n):
    return (n & -n).bit_length() - 1


def schedule(n):
    """Per frame: save slot, left endpoints for merges, output time indices."""
    if n <= 0 or n & (n - 1):
        raise ValueError('need a power-of-two number of intervals')
    k = n.bit_length() - 1
    events = []
    for t in range(n+1):
        save = k if not t else _rank(t) if t<n else -1
        left = []
        out = []
        for r in range(_rank(t) if t else 0):
            # [a, t] merges via the midpoint m=t-2**r, resident in slot r.
            a = t - (2 << r)
            left.append(k if a == 0 else _rank(a))
            out.append(t - (1 << r))
        if t in (0,n):
            out.append(t)
        events.append((save, np.array(left,np.int64), out))
    return events


def state_bytes(n, shape):
    """Exact FP64 carry storage in bytes, excluding current frame and scratch."""
    if n <= 0 or n & (n-1):
        raise ValueError('need power-of-two n')
    return 8*math.prod(shape)*max(1,2*(n.bit_length()-1))


@njit(nogil=True,cache=True)
def _carry(state, frame, code, left, save, k, dt, e, ed, qg, qv):
    """Incoming right endpoint, then bottom-up carries along its left spine.

    Endpoint slots 0..k-1 are indexed by the trailing-zero count of their
    time index. Slot k is the window origin. Error slots k+1..2*k-1 hold
    bounds for completed, pending left children. Leaf bounds are exactly 0.
    """
    count = 0
    # Stay below the FP64 integer precision limit, with headroom for the
    # space differences and Hermite predictor. Never clamp physical data.
    bound = 2**49 if code.itemsize==8 else 2**30
    for j in range(frame.shape[1]):
        g1,v1 = frame[0,j],frame[1,j]
        if not math.isfinite(g1) or not math.isfinite(v1):
            raise ValueError('nonfinite field')
        if abs(g1)/qg >= bound or abs(v1)/qv >= bound:
            raise OverflowError('stream range exceeded: restart from checkpoint')
        g = 0.
        v = 0.
        for r in range(len(left)):
            if r:
                g = max(state[k+r,0,j],g)
                v = max(state[k+r,1,j],v)
            g0,v0 = state[left[r],0,j],state[left[r],1,j]
            gm,vm = state[r,0,j],state[r,1,j]
            h = 2*dt*(1<<r)
            if g <= .5*e and v <= .30*ed:
                pg,pv = mid(g0,v0,g1,v1,h)
                dg = abs(pg-gm)
                dv = abs(pv-vm)
                g += dg+(2./27)*h*dv
                v += 3*dg/h+dv
            if g > .5*e or v > .30*ed:
                ip,jp = pred(round(g0/qg),round(v0/qv),round(g1/qg),round(v1/qv),h,qg,qv)
                ig = zz(round(gm/qg)-ip)+1
                iv = zz(round(vm/qv)-jp)
                if ig<1 or iv<0 or (code.itemsize==4 and (ig>4294967295 or iv>4294967295)):
                    raise OverflowError('stream prediction overflow: restart from checkpoint')
                code[r,0,j] = ig
                code[r,1,j] = iv
                count += 1
            else:
                code[r,0,j] = 0
                code[r,1,j] = 0
        if save >= 0:
            state[save,0,j],state[save,1,j] = g1,v1
            if 0 < save < k:
                state[k+save,0,j],state[k+save,1,j] = g,v
        if save == k or save < 0:
            code[len(left),0,j] = zz(round(g1/qg))
            code[len(left),1,j] = zz(round(v1/qv))
    return count


@njit(nogil=True,cache=True)
def _sparse_bytes(flat,wide):
    """G4C bit mask followed by little-endian nonzero word byte planes.

    Emit contiguous bytes directly in each worker. NumPy advanced indexing
    and strided tobytes() otherwise copy and serialize large tiles under
    the GIL. All codes have already been zigzagged to nonnegative integers.
    """
    high=0
    n=0
    for v in flat:
        high=max(high,v)
        n+=int(v!=0)
    if not n:return np.empty(0,np.uint8)
    width=4
    if wide:
        width=1 if high<256 else 2 if high<65536 else 4 if high<4294967296 else 8
    pos=(len(flat)+7)//8
    raw=np.empty(pos+width*n,np.uint8)
    raw[:pos]=0
    for i,v in enumerate(flat):
        if not v:continue
        raw[i//8]|=128>>(i%8)
        raw[pos]=v
        if width>=2:raw[pos+n]=v>>8
        if width>=4:
            raw[pos+2*n]=v>>16
            raw[pos+3*n]=v>>24
        if width==8:
            raw[pos+4*n]=v>>32
            raw[pos+5*n]=v>>40
            raw[pos+6*n]=v>>48
            raw[pos+7*n]=v>>56
        pos+=1
    return raw


def _pack(code,meta):
    raw=_sparse_bytes(code.ravel(),bool(meta.get('wide_codes')))
    if not len(raw):return b'',0
    return archive.compress(raw.tobytes(),meta['codec'],meta['level']),len(raw)


def _expand(data,raw_size,n,meta):
    raw=archive.decompress(data,raw_size,meta['codec'])
    return archive.unpack_codes(raw,n,meta.get('wide_codes',False))


def _tile_shape(shape,side,pos):
    return tuple(min(b,s-i) for i,b,s in zip(pos,side,shape[2:]))


@njit(nogil=True,cache=True)
def _delta3(codes,nx,ny,nz,inverse):
    """Mixed first difference. Legacy 32-bit codes wrap modulo 2**32."""
    e=codes.reshape(-1)
    for j in range(len(e)):
        e[j]=archive.unzz(e[j])
    for axis in range(3):
        k=2-axis if inverse else axis
        stride=ny*nz if k==0 else nz if k==1 else 1
        length=(nx if k==0 else ny if k==1 else nz)*stride
        for i in range(0,len(e),length):
            if inverse:
                for j in range(i+stride,i+length):
                    e[j]=e[j]+e[j-stride]
            else:
                for j in range(i+length-1,i+stride-1,-1):
                    e[j]=e[j]-e[j-stride]
    for j in range(len(e)):
        e[j]=zz(np.int64(e[j]) if e.itemsize==8 else np.int32(e[j]))


def _endpoint(code,xyz,inverse):
    nx,ny,nz=xyz
    _delta3(code,nx,ny,nz,inverse)


class StreamWriter:
    """Independent indexed window. A failed feed invalidates the entire .part file."""
    def __init__(self,path,shape,info,e=1.e-7,ed=1.e-5,side=(12,12,16),level=2,nominal=None,workers=1,spatial=False,wide=False,sink=None):
        self.path=Path(path)
        if self.path.exists():
            raise FileExistsError(self.path)
        self.temp=self.path.with_suffix(self.path.suffix+'.part')
        self.shape=tuple(int(s) for s in shape)
        self.side=tuple(int(s) for s in side)
        nt,nc,nx,ny,nz=self.shape
        if len(side)!=3 or min(self.side+self.shape)<=0 or nc%2 or workers<=0:
            raise ValueError('invalid window or tile shape')
        n=nt-1
        self.dt=float(info['spacing'][0])
        if (nominal is not None and nominal<n) or not all(math.isfinite(v) and v>0 for v in (e,ed,self.dt)):
            raise ValueError('invalid scales')
        self.k=n.bit_length()-1
        self.events=schedule(n)
        self.meta=dict(info,shape=self.shape,ncomp=nc//2,tol=(e,ed),side=self.side,
                       level=level,codec='zstd' if archive.HAVE_ZSTD else 'zlib',
                       quanta=archive.quanta(e,ed,self.dt,nominal or n))
        self.meta.pop('endpoint_delta3',None)
        self.meta.pop('wide_codes',None)
        self.dtype=np.int64 if wide else np.uint32
        self.magic=b'G4CARRY2' if spatial else MAGIC
        if spatial:
            self.meta['endpoint_delta3']=True
        if wide:
            self.magic=WIDE_MAGIC
            self.meta['wide_codes']=True
        self.positions=list(tiles((nx,ny,nz),self.side))
        self.state=[]
        for pos in self.positions:
            rows=math.prod(_tile_shape(self.shape,self.side,pos))*(nc//2)
            self.state.append(np.empty((max(1,2*self.k),2,rows)))
        self.bytes=sum(q.nbytes for q in self.state)
        assert self.bytes==state_bytes(n,self.shape[1:])
        self.t=0
        self.count=0
        self.failed=False
        self.index=bytearray()
        self.index_size=ENTRY.size*len(self.positions)*sum(bool(v[2]) for v in self.events)
        self.header=json.dumps(self.meta,ensure_ascii=False,separators=(',',':')).encode()
        self.workers=workers
        self.pool=None
        self.staged=sink is not None
        self.f=sink if self.staged else self.temp.open('xb')
        try:
            self.f.write(self.magic+struct.pack('<II',len(self.header),0)+self.header)
            self.f.seek(self.index_size,1)
            if workers>1:
                self.pool=ThreadPoolExecutor(max_workers=workers)
        except BaseException:
            self.f.close()
            raise

    def feed(self,frame):
        if self.failed or self.t>=len(self.events):
            raise RuntimeError('invalid state for feed')
        if frame.shape!=self.shape[1:] or frame.dtype!=np.float64:
            raise ValueError('expected FP64 frame [2*ncomp,x,y,z]')
        save,left,out=self.events[self.t]
        e,ed=self.meta['tol']
        qg,qv=self.meta['quanta']
        def group(bounds):
            records=[]
            count=0
            for i in range(*bounds):
                pos,state=self.positions[i],self.state[i]
                a=np.ascontiguousarray(frame[cut(pos,self.side)[1:]]).reshape(2,-1)
                code=np.empty((len(out),2,a.shape[1]),self.dtype)
                n=_carry(state,a,code,left,save,self.k,self.dt,e,ed,qg,qv)
                if save in (-1,self.k) and self.meta.get('endpoint_delta3'):
                    _endpoint(code[-1],_tile_shape(self.shape,self.side,pos),False)
                count+=n
                if out:
                    # If no midpoint was retained and this isn't an endpoint,
                    # the mask is necessarily all zeros.
                    records.append(_pack(code,self.meta) if n or save in (-1,self.k) else (b'',0))
            return count,records
        try:
            # Bound the amount of compressed data waiting for the sequential
            # writer even on full 3D domains. No concurrent writes to a tile.
            width=4 if self.pool else 1
            batch=width*self.workers*2 if self.pool else len(self.state)
            for base in range(0,len(self.state),batch):
                stop=min(len(self.state),base+batch)
                bounds=((i,min(stop,i+width)) for i in range(base,stop,width))
                jobs=self.pool.map(group,bounds) if self.pool else map(group,bounds)
                for count,records in jobs:
                    self.count+=count
                    for payload,raw_size in records:
                        self.index.extend(ENTRY.pack(self.f.tell(),len(payload),raw_size,zlib.crc32(payload)))
                        self.f.write(payload)
            self.t+=1
        except BaseException:
            self.failed=True
            if self.pool:
                self.pool.shutdown(wait=True,cancel_futures=True)
            raise

    def finish(self):
        if self.failed or self.t!=self.shape[0] or len(self.index)!=self.index_size:
            raise RuntimeError('window incomplete')
        size=self.f.tell()
        self.f.seek(16+len(self.header))
        self.f.write(self.index)
        self.f.seek(12)
        self.f.write(struct.pack('<I',zlib.crc32(self.index,zlib.crc32(self.header))))
        if not self.staged:
            self.f.flush()
            os.fsync(self.f.fileno())
            self.f.close()
        if self.pool:
            self.pool.shutdown()
        self.state.clear()
        if not self.staged:self.temp.rename(self.path)
        return dict(bytes=size,carry_bytes=self.bytes,
                    index_bytes=self.index_size,midpoints=self.count,
                    codec=self.meta['codec'],tiles=len(self.positions))

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.f.close()
        if self.pool:
            self.pool.shutdown()
        self.state.clear()


class StreamShard:
    """Recover one tile at a time from the event-major file, using the shared decoder."""
    def __init__(self,path):
        self.f=open(path,'rb')
        try:
            magic=self.f.read(8)
            if magic not in (MAGIC,b'G4CARRY2',WIDE_MAGIC):
                raise ValueError('invalid stream magic')
            n,checksum=struct.unpack('<II',self.f.read(8))
            if n>2**22:
                raise ValueError('invalid header length')
            hdr=self.f.read(n)
            self.meta=json.loads(hdr.decode())
            if (magic==WIDE_MAGIC)!=bool(self.meta.get('wide_codes')):
                raise ValueError('invalid code width metadata')
            if magic!=WIDE_MAGIC and (magic==b'G4CARRY2') != bool(self.meta.get('endpoint_delta3')):
                raise ValueError('invalid predictor metadata')
            self.dtype=np.int64 if magic==WIDE_MAGIC else np.uint32
            self.shape=tuple(self.meta['shape'])
            self.side=tuple(self.meta['side'])
            self.output=[event[2] for event in schedule(self.shape[0]-1) if event[2]]
            self.index={pos:i for i,pos in enumerate(tiles(self.shape[2:],self.side))}
            size=len(self.output)*len(self.index)*ENTRY.size
            self.table=self.f.read(size)
            if len(self.table)!=size or checksum!=zlib.crc32(self.table,zlib.crc32(hdr)):
                raise ValueError('invalid header or index CRC')
        except BaseException:
            self.f.close()
            raise

    def codes(self,pos):
        rows=math.prod(_tile_shape(self.shape,self.side,pos))*(self.shape[1]//2)
        code=np.zeros((self.shape[0],2,rows),self.dtype)
        i=self.index[tuple(pos)]
        for k,out in enumerate(self.output):
            off,n,size,crc=ENTRY.unpack_from(self.table,(i+k*len(self.index))*ENTRY.size)
            if n==size==crc==0:
                continue
            self.f.seek(off)
            payload=self.f.read(n)
            if len(payload)!=n or zlib.crc32(payload)!=crc:
                raise ValueError('invalid tile CRC')
            code[out]=_expand(payload,size,len(out)*2*rows,self.meta).reshape(len(out),2,rows)
        if self.meta.get('endpoint_delta3'):
            for t in (0,-1):
                _endpoint(code[t],_tile_shape(self.shape,self.side,pos),True)
        return code

    def read(self,pos):
        code=self.codes(pos)
        shape=self.shape[:2]+_tile_shape(self.shape,self.side,pos)
        data=restore(code,self.meta['spacing'][0],*self.meta['quanta'])
        return archive.to_frames(data,shape)

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.f.close()


def repack(source,target):
    """Convert the append layout into a spatial archive.Shard, tile by tile.

    Continuous numeric data and output codes are unchanged. The source is
    retained. The destination requires its own free disk space.
    """
    target=Path(target)
    if target.exists():
        raise FileExistsError(target)
    temp=target.with_suffix(target.suffix+'.part')
    with StreamShard(source) as f, temp.open('xb') as out:
        meta=dict(f.meta)
        meta.pop('endpoint_delta3',None)
        header=json.dumps(meta,ensure_ascii=False,separators=(',',':')).encode()
        magic=archive.WIDE_MAGIC if meta.get('wide_codes') else archive.MAGIC
        out.write(magic+struct.pack('<II',len(header),0)+header)
        start=out.tell()
        out.seek(len(f.index)*archive.ENTRY.size,1)
        table=bytearray()
        for pos in f.index:
            payload,raw_size=_pack(f.codes(pos),f.meta)
            tag=int(raw_size!=0)
            table.extend(archive.ENTRY.pack(out.tell(),len(payload),raw_size,tag,zlib.crc32(payload)))
            out.write(payload)
        out.seek(start)
        out.write(table)
        out.seek(12)
        out.write(struct.pack('<I',zlib.crc32(table,zlib.crc32(header))))
        out.flush()
        os.fsync(out.fileno())
    temp.rename(target)
    return target.stat().st_size


def compare(path,a):
    """Compare every integer prediction, not just reconstructed floating values."""
    with StreamShard(path) as f:
        nmid=0
        errors=np.zeros(2)
        for pos in f.index:
            v=a[cut(pos,f.side)]
            t=archive.to_traces(v)
            expected,count=archive.tree(t,f.meta['spacing'][0],*f.meta['tol'],*f.meta['quanta'])
            nmid+=count
            actual=f.codes(pos)
            assert np.array_equal(actual,expected),pos
            out=f.read(pos)
            errors=np.maximum(errors,np.abs(archive.to_traces(out)-t).max(axis=(0,1)))
        assert np.all(errors<=np.array(f.meta['tol']))
    return nmid,errors.tolist()


def check(folder):
    info=dict(spacing=[.0046875,1.,1.,1.])
    rng=np.random.default_rng(1812)
    for n in (1,2,4,8,16,32,64):
        p=folder/('trial%d.g4c'%n)
        block=1.e-4*rng.normal(size=(n+1,4,5,3,5))
        block[:,:,:3]=0
        block[:,0,0]=np.linspace(0.,1.e-6,n+1)[:,None,None]
        block[:,2,0]=1.e-6/(n*info['spacing'][0])
        with StreamWriter(p,block.shape,info,side=(2,2,3)) as f:
            for frame in block:
                f.feed(frame)
            result=f.finish()
        assert compare(p,block)[0]==result['midpoints']
        if n in (1,32):
            batch=folder/('batch%d.g4h'%n)
            compact=folder/('compact%d.g4h'%n)
            archive.write(batch,block,info,side=(2,2,3))
            repack(p,compact)
            assert compact.read_bytes()==batch.read_bytes()
    with p.open('r+b') as stream:
        stream.seek(-1,2)
        b=stream.read(1)
        stream.seek(-1,2)
        stream.write(bytes([b[0]^1]))
    try:
        with StreamShard(p) as f:
            for pos in f.index:
                f.read(pos)
    except ValueError as ex:
        assert 'CRC' in str(ex)
    else:
        raise AssertionError('damaged record not detected')
    try:
        with StreamWriter(folder/'overflow.g4c',(3,4,2,2,2),info) as f:
            f.feed(np.full((4,2,2,2),1.e15))
    except OverflowError:
        assert not (folder/'overflow.g4c').exists()
    else:
        raise AssertionError('overflow not detected')


def benchmark(folder,a,info,eps,ed,workers=1):
    p=folder/('real%d.g4c'%workers)
    stamps=[]
    t0=time.perf_counter()
    with StreamWriter(p,a.shape,info,e=eps,ed=ed,workers=workers) as f:
        for frame in a:
            t=time.perf_counter()
            f.feed(frame)
            stamps.append(time.perf_counter()-t)
        result=f.finish()
    seconds=time.perf_counter()-t0
    count,err=compare(p,a)
    assert count==result['midpoints']
    t0=time.perf_counter()
    with StreamShard(p) as f:
        for pos in f.index:
            f.read(pos)
    dec=time.perf_counter()-t0
    sites=math.prod(a.shape[2:])*(len(a)-1)
    result.update(shape=a.shape,side=(12,12,16),tol=[eps,ed],raw_bytes=a.nbytes,workers=workers,
                  frame_bytes=a[0].nbytes,bytes_per_site_step=result['bytes']/sites,
                  all_codes_equal=True,max_sample_errors=err,
                  wall_seconds=seconds,producer_raw_MB_s=a.nbytes/1.e6/seconds,
                  producer_M_site_steps_s=sites/1.e6/seconds,
                  decoder_raw_MB_s=a.nbytes/1.e6/dec,
                  feed_seconds=stamps,
                  conditions='Pre-warmed Numba, memory-mapped FP64 input, CPU only. Includes file write and fsync. Read speed warm cache in tile order. Stack bytes exclude one current input frame, index, tile scratch and library overhead.')
    return result


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,default=ROOT/'source.npy')
    ap.add_argument('--report',type=Path,default=ROOT/'stream.json')
    ap.add_argument('--eps',type=float,default=1.e-7)
    ap.add_argument('--ed',type=float,default=1.e-5)
    ap.add_argument('--parallel',type=int,default=4,help='Also measure this many workers. 1 disables the comparison.')
    ap.add_argument('--repack',nargs=2,type=Path,metavar=('SOURCE','TARGET'),help='Only transpose a stream into a standard G4HERM01 shard.')
    ap.add_argument('--check-only',action='store_true')
    args=ap.parse_args()
    if args.repack:
        print('Bytes written:',repack(*args.repack))
        return
    with tempfile.TemporaryDirectory() as folder:
        check(Path(folder))
        print('Carry tests passed: 1 to 64 intervals, odd tile edges, overflow and damaged payload.',flush=True)
        if args.check_only:
            return
    a=np.load(args.source,mmap_mode='r')
    info=json.loads(args.source.with_suffix('.json').read_text(encoding='utf8'))
    with tempfile.TemporaryDirectory(dir=args.report.parent) as folder:
        result=benchmark(Path(folder),a,info,args.eps,args.ed)
        if args.parallel>1:
            other=benchmark(Path(folder),a,info,args.eps,args.ed,args.parallel)
            assert result['bytes']==other['bytes'] and result['midpoints']==other['midpoints']
            result['parallel']=other
    text=json.dumps(result,indent=2)
    args.report.write_text(text+'\n',encoding='utf8')
    print(text)


if __name__=='__main__':
    main()
