"""Read-only v5 archive extraction for the GPU geodesic renderer.

Only the selected knots are decoded.  Each endpoint is stored in the first
record group of its own shard.  The midpoint and final endpoint are in the
last group, so no data from the interior groups is needed.  The double
precision predictor uses the codec's nominal dt.  In contrast, GPU Hermite
interpolation uses the actual physical times in the manifest.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time
import zlib

import numpy as np
from numba import njit

if __package__:
    from . import adaptive_io as archive
else:
    import adaptive_io as archive
import portal_archive_stream as stream
from portal_archive import decompress


@njit(nogil=True)
def _read_words(raw, total, active):
    """Decode a subset of the sparse byte planes, retaining the last words."""
    masks = (total+7)//8
    count = 0
    for k in range(masks):
        x = int(raw[k])
        x -= (x>>1)&0x55
        x = (x&0x33) + ((x>>2)&0x33)
        count += (x+(x>>4))&15
    if count == 0 or (len(raw)-masks)%count:
        raise ValueError('invalid sparse word count')
    width = (len(raw)-masks)//count
    if width not in (1,2,4,8):
        raise ValueError('invalid word width')
    code = np.zeros(active, np.int64)
    # Traverse in reverse. Detail records before the requested temporal
    # level need not be reconstructed; they cannot affect this prediction.
    j = count-1
    for k in range(total-1, total-active-1, -1):
        if raw[k//8] & (128>>(k&7)):
            x = np.int64(0)
            for b in range(width-1,-1,-1):
                x = (x<<8) | raw[masks+j+b*count]
            code[k-total+active] = x
            j -= 1
    return code


@njit(nogil=True)
def _undelta(c, nx, ny, nz):
    for k in range(len(c)):
        x = c[k]
        c[k] = (x>>1) ^ -(x&1)
    for stride, size in ((1,nz),(nz,ny),(ny*nz,nx)):
        span = stride*size
        for start in range(0,len(c),span):
            for k in range(start+stride,start+span):
                c[k] += c[k-stride]


@njit(nogil=True)
def _fill(dst,a,b,detail,qg,qv,h,half):
    nx,ny,nz,_ = dst.shape
    npart = nx*ny*nz
    nv = npart*10
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                iz = (i*ny+j)*nz+k
                for l in range(10):
                    idx = l*npart+iz
                    g,v = a[idx]*qg, a[nv+idx]*qv
                    if half:
                        g1,v1 = b[idx]*qg, b[nv+idx]*qv
                        u,w = .5*(g+g1)+.125*h*(v-v1), 1.5*(g1-g)/h-.25*(v+v1)
                        if detail[idx]:
                            m = detail[idx]-1
                            n = detail[nv+idx]
                            u = (round(u/qg)+((m>>1)^-(m&1)))*qg
                            w = (round(w/qv)+((n>>1)^-(n&1)))*qv
                        g,v = u,w
                    dst[i,j,k,l],dst[i,j,k,l+10] = g,v


def _records(shard,k):
    n = len(shard.index)
    table = list(stream.ENTRY.iter_unpack(
        shard.table[k*n*stream.ENTRY.size:(k+1)*n*stream.ENTRY.size]))
    lo = min((offset for offset,size,_,_ in table if size),default=0)
    hi = max((offset+size for offset,size,_,_ in table if size),default=0)
    shard.f.seek(lo)
    data = shard.f.read(hi-lo)
    if len(data) != hi-lo:
        raise ValueError('incomplete event data')
    return table,lo,data


def _decode(records,index,meta,nout,total,keep):
    table,lo,data = records
    start,size,raw_size,crc = table[index]
    if size==0:
        if raw_size or crc:
            raise ValueError('invalid empty tile')
        return np.zeros(total*keep,np.int64)
    payload = data[start-lo:start-lo+size]
    if len(payload)!=size or zlib.crc32(payload)!=crc:
        raise ValueError('metric tile CRC mismatch')
    raw = np.frombuffer(decompress(payload,raw_size,meta['codec']),dtype=np.uint8)
    return _read_words(raw,total*nout,total*keep)


def _window(g,base,wanted,pool):
    g._select(base)
    shard = g._window
    meta = shard.meta
    if (g.raw or not meta.get('wide_codes') or not meta.get('endpoint_delta3')
            or shard.shape[1]!=20 or shard.output[0]!=[0]):
        raise ValueError('expected the wide-code, delta-predicted v5 format')
    n = shard.shape[0]-1
    first = base in wanted
    half = n>=2 and base+n//2 in wanted
    last = base+n in wanted
    if half and shard.output[-1][-2:]!=[n//2,n]:
        raise ValueError('unexpected midpoint code ordering')
    if last and shard.output[-1][-1]!=n:
        raise ValueError('unexpected endpoint code ordering')
    r0 = _records(shard,0) if first or half else None
    r1 = _records(shard,len(shard.output)-1) if half or last else None
    shape = (*g.shape[1:],20)
    out = {j:np.zeros(shape,np.float32) for j in wanted}
    qg,qv = meta['quanta']
    h = n*meta['spacing'][0]
    keys = list(shard.index)

    def tile(index):
        key = keys[index]
        if not ((r0 and r0[0][index][1]) or (r1 and r1[0][index][1])):
            return
        extent = stream._tile_shape(shard.shape,shard.side,key)
        region = tuple(slice(k,k+m) for k,m in zip(key,extent))
        count = 20*extent[0]*extent[1]*extent[2]
        if first or half:
            a = _decode(r0,index,meta,1,count,1)
            _undelta(a,*extent)
            if first:
                _fill(out[base][region],a,a,a,qg,qv,h,False)
        if half or last:
            buf = _decode(r1,index,meta,len(shard.output[-1]),count,2 if half else 1)
            b = buf[-count:]
            _undelta(b,*extent)
            if last:
                _fill(out[base+n][region],b,b,b,qg,qv,h,False)
            if half:
                _fill(out[base+n//2][region],a,b,buf[:count],qg,qv,h,True)

    def batch(i):
        for index in range(i,min(i+24,len(keys))):
            tile(index)
    for _ in pool.map(batch,range(0,len(keys),24)):
        pass
    # Cross-check the specialized decoder with the original FP64 reader.
    # Choose the center and a point in the sharp surface band.
    for x,y,z in ((0.,0.,0),(0.,-np.pi/2,84)):
        loc = [int(abs(ax-val).argmin()) for ax,val in zip(g.axes,(x,y))]+[z]
        key = tuple(j//m*m for j,m in zip(loc,shard.side))
        check = shard.read(key)
        region = tuple(slice(k,k+m) for k,m in zip(key,shard.side))
        for step,v in out.items():
            expected = np.moveaxis(check[step-base],0,-1).astype(np.float32)
            if not np.array_equal(v[region],expected):
                raise ValueError(f'decoder discrepancy at {step}, {key}')
    return out


def _publish(path,s):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(s,encoding='utf-8')
    _commit(tmp,path)


def _commit(tmp,path):
    # NTFS won't replace the existing manifest while another process has
    # it open without FILE_SHARE_DELETE. Keep the prior publication intact.
    deadline=time.monotonic()+30.
    while True:
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if time.monotonic()>=deadline:raise
            time.sleep(.05)



import struct
import shutil
import tempfile
from portal_archive_codec_bench import zstd_compress,zstd_decompress


_FAST=Path(tempfile.gettempdir())/'portal_v5_render_cache'
_HEAD=struct.Struct('<8s4I2dII')
_RECORD=struct.Struct('<III')
_TAG=1<<40


@njit(nogil=True)
def _encode(v,bits,qg,qv):
    # Use the original quantization lattice as a reversible integer transform.
    # Points off the lattice (Hermite midpoints, signed zero) retain exact bits.
    n=len(v)
    a=np.empty(n,np.int64)
    for i in range(n):
        q=qg if i%20<10 else qv
        j=round(v[i]/q)
        a[i]=j if abs(j)<_TAG and np.float32(j*q)==v[i] and bits[i]!=2147483648 else _TAG+np.int64(bits[i])
    return a


@njit(nogil=True)
def _pack(v,bits,ny,nz,qg,qv):
    a=_encode(v,bits,qg,qv)
    n=len(a)
    for i in range(n-1,ny*nz*20-1,-1):
        a[i]-=a[i-ny*nz*20]
    for start in range(0,n,ny*nz*20):
        for i in range(start+ny*nz*20-1,start+nz*20-1,-1):
            a[i]-=a[i-nz*20]
    peak=0
    for start in range(0,n,nz*20):
        for i in range(start+nz*20-1,start-1,-1):
            x=a[i]
            if i>=start+20:
                x-=a[i-20]
            y=(x<<1)^(x>>63)
            a[i]=y
            peak=max(peak,y)
    width=1
    while peak>255:
        peak >>= 8
        width+=1
    # Spatially local component byte planes for Zstd's short lookback.
    buf=np.empty((width,20,n//20),np.uint8)
    for b in range(width):
        for k in range(20):
            for i in range(n//20):
                buf[b,k,i]=a[20*i+k]>>(8*b)
    return buf


@njit(nogil=True)
def _unpack(raw,v,bits,ny,nz,qg,qv):
    n=len(v)
    a=np.zeros(n,np.int64)
    for i in range(n//20):
        for k in range(20):
            y=np.int64(0)
            for b in range(len(raw)-1,-1,-1):
                y=(y<<8)|raw[b,k,i]
            a[20*i+k]=(y>>1)^-(y&1)
    for start in range(0,n,nz*20):
        for i in range(start+20,start+nz*20):
            a[i]+=a[i-20]
    for start in range(0,n,ny*nz*20):
        for i in range(start+nz*20,start+ny*nz*20):
            a[i]+=a[i-nz*20]
    for i in range(n):
        if i>=ny*nz*20:a[i]+=a[i-ny*nz*20]
        if a[i]>=_TAG:bits[i]=a[i]-_TAG
        else:v[i]=a[i]*(qg if i%20<10 else qv)


def _save_zstd(v,quanta,pool):
    tile=2
    nx,ny,nz,nc=v.shape
    qg,qv=quanta
    def piece(i):
        x=v[i:i+tile].ravel()
        raw=_pack(x,x.view(np.uint32),ny,nz,qg,qv)
        packed=zstd_compress(raw.tobytes(),1)
        return _RECORD.pack(len(packed),raw.nbytes,zlib.crc32(x))+packed
    header=_HEAD.pack(b'NRV5F32Z',nx,ny,nz,nc,qg,qv,tile,zlib.crc32(v))
    return header+b''.join(pool.map(piece,range(0,nx,tile)))


def _path(file):
    p=Path(file)
    if p.is_file():
        return p
    if p.suffix=='.npy':
        p=p.with_suffix('.npy.zst')
    for q in (p,_FAST/p.name):
        if q.is_file():return q
    raise FileNotFoundError(file)


def load_frame(file,workers=4):
    """C-contiguous [nx,ny,nz,20] float32; accept a .npy or .npy.zst path."""
    p=_path(file)
    if p.suffix=='.npy':
        return np.load(p,allow_pickle=False)
    with p.open('rb') as f:
        magic,nx,ny,nz,nc,qg,qv,tile,crc=_HEAD.unpack(f.read(_HEAD.size))
        if magic!=b'NRV5F32Z' or nc!=20 or nz!=128 or max(nx,ny)>512 or not 1<=tile<=16:
            raise ValueError('invalid render cache header')
        v=np.empty((nx,ny,nz,nc),np.float32)
        def read():
            for i in range(0,nx,tile):
                length,size,key=_RECORD.unpack(f.read(_RECORD.size))
                data=f.read(length)
                if len(data)!=length:raise ValueError('short compressed record')
                yield i,data,size,key
        def piece(z):
            i,data,size,key=z
            x=v[i:i+tile].ravel()
            if size%len(x) or not 1<=size//len(x)<=8:raise ValueError('invalid byte planes')
            buf=zstd_decompress(data,size)
            raw=np.frombuffer(buf,np.uint8).reshape(-1,20,len(x)//20)
            _unpack(raw,x,x.view(np.uint32),ny,nz,qg,qv)
            if zlib.crc32(x)!=key:raise ValueError('frame record CRC mismatch')
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for _ in pool.map(piece,read()):pass
        if f.read(1) or zlib.crc32(v)!=crc:raise ValueError('frame CRC mismatch')
        return v


def extract(root,cache,workers=4):
    cache.mkdir(parents=True,exist_ok=True)
    _FAST.mkdir(exist_ok=True)
    used=sum(p.stat().st_size for p in _FAST.glob('*.zst'))
    start=time.perf_counter()
    with archive.ArchiveReader(root) as reader, ThreadPoolExecutor(max_workers=workers) as pool:
        wanted = [j for j in range(reader.first,reader.last+1)
                  if j%(4 if j>=1152 else 8)==0 or j in (reader.first,reader.last)]
        rows = {}
        jobs = {}
        for j in wanted:
            g = reader._grid(j)
            base = max(k for k in g._paths if k<=j)
            path = cache/f'{j:06d}.npy'
            if not path.exists():path=path.with_suffix('.npy.zst')
            info = g.info
            row = dict(step=j,tau=reader.time_at(j),axes_xy=info['axes_xy'],
                       file=path.name,shape=[*g.shape[1:],20],D=info['D'],
                       h_m=info['h_m'],dz=info['spacing'][3])
            rows[j] = row
            jobs.setdefault(base,[]).append(j)
        plan=cache/'plan.json'
        _publish(plan,json.dumps(list(rows.values()),separators=(',',':')))
        manifest=cache/'manifest.jsonl'
        ready = {}
        if manifest.exists():
            for line in manifest.read_text(encoding='utf-8').splitlines():
                row=json.loads(line)
                j=row['step']
                if not all(row[k]==v for k,v in rows[j].items() if k!='file'):
                    raise ValueError('manifest mismatch')
                if row['file'].endswith('.zst'):
                    if not (cache/row['file']).exists():raise FileNotFoundError(row['file'])
                    ready[j]=row
                    continue
                v=np.load(cache/row['file'],mmap_mode='r')
                if list(v.shape)!=row['shape'] or v.dtype!=np.float32:
                    raise ValueError('wrong cache shape')
                ready[j]=row
                del v
        order=list(jobs)
        order=list(dict.fromkeys([order[0],order[-1],*order]))
        for base in order:
            selected=[j for j in jobs[base] if j not in ready]
            if not selected:continue
            print('decode',base,selected,round(time.perf_counter()-start,2),flush=True)
            data=_window(reader._select(base),base,selected,pool)
            if set(data)!=set(selected):raise ValueError('missing selected knots')
            for j,v in data.items():
                row=dict(rows[j])
                path=cache/row['file']
                if path.exists():raise FileExistsError(path)

                if not np.isfinite(v).all():raise ValueError('nonfinite frame')
                row['crc32']=zlib.crc32(v)
                packed=_save_zstd(v,reader._grid(j)._window.meta['quanta'],pool)
                if used+len(packed)<=7_200_000_000 and shutil.disk_usage(_FAST).free>6_000_000_000+len(packed):
                    path=_FAST/path.name
                    used+=len(packed)
                    row['file']=str(path)
                if path.exists():raise FileExistsError(path)
                tmp=path.with_suffix('.zst.part')
                with tmp.open('wb') as f:f.write(packed)
                tmp.rename(path)
                if j in (296,1156,1256) and not np.array_equal(v.view('u4'),load_frame(path).view('u4')):
                    raise ValueError('compressed cache roundtrip')
                print('packed',len(packed),path,flush=True)
                del packed
                ready[j]=row
                _publish(manifest,''.join(json.dumps(ready[k],separators=(',',':'))+'\n' for k in sorted(ready)))
                print('ready',j,len(ready),len(rows),v.nbytes,round(time.perf_counter()-start,2),flush=True)
            del v,data


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('cache',type=Path)
    p.add_argument('--workers',type=int,default=4)
    a=p.parse_args()
    extract(a.root,a.cache,a.workers)
