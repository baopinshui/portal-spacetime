"""Per-step exterior metric storage for an adaptive_io segment.

The exterior geometry and order of interior cells belong to the segment.
Each frame holds [g_0 .. g_9, dt_g_0 .. dt_g_9] packed in that order over
the cells, without halos. A .g4p window consists of packet_header() and
consecutive unmodified .g4e frames. The 64-bit offsets include the header.
Compression never feeds the evolution.
"""
from bisect import bisect_right
from functools import lru_cache
from io import BytesIO
import math
import operator
import os
from pathlib import Path
import struct
import zlib

import numpy as np

if __package__:
    from . import io_nr as io
else:
    import io_nr as io

# io_nr already located the project's codec and system Zstd runtime.
import portal_archive as codec


_MAGIC=b'G4EXT001'
_HEADER=struct.Struct('<8sQQddB')   # magic, step, cells, metric and slope quanta, compressor
_CRC=struct.Struct('<I')
_CHUNK=struct.Struct('<BII')       # encoding, payload length, crc over index+type+payload
_CELLS=8192
_RAW,_QUANT,_LOSSLESS,_ZERO=range(4)
_BACKEND=('raw','zstd','zlib')
_PACKET=struct.Struct('<8sQQ')     # magic, first absolute step, number of frames
_PACKET_MAGIC=b'G4EXPK01'
_MIN_FRAME=_HEADER.size+_CRC.size


def bound(ncells):
    """Worst case byte count including header, chunk records and CRCs."""
    n=operator.index(ncells)
    if not 0<=n<2**31:raise ValueError('exterior cell count')
    return _HEADER.size+_CRC.size+((n+_CELLS-1)//_CELLS)*_CHUNK.size+160*n


def _index(step):
    step=operator.index(step)
    if not 0<=step<10**12:raise ValueError('exterior step index')
    return step


def _name(step):
    return f'exterior_{_index(step):012d}.g4e'


def packet_overhead(count):
    """Bytes reserved for a segment-local window of count consecutive frames."""
    count=operator.index(count)
    if not 1<=count<=2**20:raise ValueError('exterior packet frame count')
    return _PACKET.size + 8*(count+1) + _CRC.size


def packet_name(first,count):
    """Canonical output basename. A segment may have a short last window."""
    first,count=_index(first),operator.index(count)
    packet_overhead(count)
    _index(first+count-1)
    return f'exterior_{first:012d}_{count}.g4p'


def packet_header(first,lengths):
    """Write this small index followed by the encode_frame byte strings in order.

    The caller owns file publication and quota accounting. No frame copies are
    required to construct the index, only the individual frame lengths.
    """
    lengths=tuple(map(operator.index,lengths))
    count=len(lengths)
    packet_name(first,count)
    offsets=[packet_overhead(count)]
    for n in lengths:
        if n<_MIN_FRAME or offsets[-1]+n>=2**63:raise ValueError('exterior packet frame length')
        offsets.append(offsets[-1]+n)
    header=_PACKET.pack(_PACKET_MAGIC,first,count)+struct.pack(f'<{count+1}Q',*offsets)
    return header+_CRC.pack(zlib.crc32(header))


def _crc(start,mode,data,seed):
    return zlib.crc32(data,zlib.crc32(struct.pack('<QB',start,mode),seed))


def _encode(values,q,backend):
    if backend==0:return _RAW,values.astype('<f8',copy=False).tobytes()
    if not values.any():return _ZERO,b''
    # A failed integer range or actual post-multiply error test switches
    # only this chunk to exact FP64. No saturation or tolerance inflation.
    with np.errstate(over='ignore',under='ignore',invalid='ignore'):
        integers=np.rint(values/q)
        if (np.abs(integers).max()<2**31 and np.all(np.abs(integers*q-values)<=q)):
            codes=integers.astype('<i4')
            zig=((codes<<1)^(codes>>31)).view('<u4')
            raw=zig.view(np.uint8).reshape(-1,4).T.tobytes()
            mode=_QUANT
        else:
            raw=values.astype('<f8',copy=False).tobytes()
            mode=_LOSSLESS
    payload=codec.compress(raw,_BACKEND[backend],1)
    if len(payload)>=values.nbytes:
        return _RAW,raw if mode==_LOSSLESS else values.astype('<f8',copy=False).tobytes()
    return mode,payload


def _emit(f,step,values,raw,tol):
    name=_name(step)
    if (not isinstance(values,np.ndarray) or values.ndim!=2 or values.shape[0]!=20 or
            values.dtype!=np.float64 or not values.flags.c_contiguous):
        raise ValueError('expected C-order FP64 [20,ncells]')
    n=values.shape[1]
    bound(n)
    backend=0 if raw else 1 if codec.HAVE_ZSTD else 2
    gtol=0. if raw else float(tol)
    dtol=gtol*100.
    if backend and not 0.<gtol<=dtol<math.inf:raise ValueError('invalid exterior tolerance')
    q=np.repeat([gtol,dtol],10)[:,None]
    header=_HEADER.pack(_MAGIC,step,n,gtol,dtol,backend)
    seed=zlib.crc32(header)
    fallback=0
    f.write(header)
    f.write(_CRC.pack(seed))
    for start in range(0,n,_CELLS):
        a=values[:,start:start+_CELLS]
        if not np.isfinite(a).all():raise ValueError('nonfinite exterior field')
        mode,data=_encode(a,q,backend)
        if backend and mode in (_RAW,_LOSSLESS):fallback+=1
        f.write(_CHUNK.pack(mode,len(data),_crc(start,mode,data,seed)))
        f.write(data)
    return dict(exterior=name,exterior_bytes=f.tell(),exterior_encoding=_BACKEND[backend],
                exterior_lossless_fallbacks=fallback)


def encode_frame(step,values,*,raw,tol):
    """Encode exactly one legacy-compatible frame in memory, without any I/O."""
    with BytesIO() as f:
        row=_emit(f,step,values,raw,tol)
        return f.getvalue(),row


def write(part,step,values):
    """Atomically commit a frame, update part.bytes and return log fields."""
    path=Path(part.root)/_name(step)
    if path.exists():raise FileExistsError(path)
    opened=False
    try:
        with io._atomic(path,part._limit()) as f:
            opened=True
            row=_emit(f,step,values,part.raw,part.tol)
    except BaseException:
        if opened:path.with_suffix('.g4e.part').unlink(missing_ok=True)
        raise
    part.bytes+=row['exterior_bytes']
    return row


def _take(f,n):
    data=f.read(n)
    if len(data)!=n:raise ValueError('truncated exterior frame')
    return data


def _read_frame(f,step,length):
    """Decode the indexed interval without crossing into the following frame."""
    if length<_MIN_FRAME:raise ValueError('truncated exterior header')
    stop=f.tell()+length
    header=_take(f,_HEADER.size)
    seed=_CRC.unpack(_take(f,_CRC.size))[0]
    if zlib.crc32(header)!=seed:raise ValueError('exterior header CRC')
    magic,index,n,gtol,dtol,backend=_HEADER.unpack(header)
    if (magic!=_MAGIC or index!=step or backend>=len(_BACKEND) or
            (backend==0 and (gtol!=0 or dtol!=0)) or
            (backend and not (0.<gtol<math.inf and dtol==gtol*100.<math.inf))):
        raise ValueError('invalid exterior header')
    if length>bound(n):raise ValueError('oversized exterior frame')
    if length<_MIN_FRAME+((n+_CELLS-1)//_CELLS)*_CHUNK.size:raise ValueError('truncated exterior frame')
    q=np.repeat([gtol,dtol],10)[:,None]
    out=np.empty((20,n),np.float64)
    for start in range(0,n,_CELLS):
        dst=out[:,start:start+_CELLS]
        if stop-f.tell()<_CHUNK.size:raise ValueError('truncated exterior chunk')
        mode,size,crc=_CHUNK.unpack(_take(f,_CHUNK.size))
        if (mode>_ZERO or size>dst.nbytes or (backend==0 and mode!=_RAW)
                or (mode==_RAW and size!=dst.nbytes) or (mode==_ZERO)!=(size==0)):
            raise ValueError('invalid exterior chunk')
        if size>stop-f.tell():raise ValueError('truncated exterior payload')
        payload=_take(f,size)
        if _crc(start,mode,payload,seed)!=crc:raise ValueError('exterior payload CRC')
        if mode==_ZERO:
            dst.fill(0.)
        elif mode==_QUANT:
            raw=codec.decompress(payload,4*dst.size,_BACKEND[backend])
            planes=np.frombuffer(raw,'u1').reshape(4,-1)
            zig=np.ascontiguousarray(planes.T).view('<u4').reshape(dst.shape)
            codes=(zig>>1).astype(np.int64)^(-(zig&1).astype(np.int64))
            dst[:]=codes*q
        else:
            if mode==_LOSSLESS:
                payload=codec.decompress(payload,dst.nbytes,_BACKEND[backend])
            dst[:]=np.frombuffer(payload,'<f8').reshape(dst.shape)
        if not np.isfinite(dst).all():raise ValueError('nonfinite decoded exterior')
    if f.tell()!=stop:raise ValueError('trailing exterior data')
    return out


def _offset_table(f,size):
    head=_take(f,_PACKET.size)
    magic,first,count=_PACKET.unpack(head)
    if magic!=_PACKET_MAGIC:raise ValueError('invalid exterior packet magic')
    n=packet_overhead(count)
    if size<n+_MIN_FRAME*count:raise ValueError('truncated exterior packet')
    table=_take(f,8*(count+1))
    if zlib.crc32(table,zlib.crc32(head))!=_CRC.unpack(_take(f,_CRC.size))[0]:
        raise ValueError('exterior packet index CRC')
    _index(first+count-1)
    offsets=np.frombuffer(table,'<u8')
    if (int(offsets[0])!=n or int(offsets[-1])!=size or
            np.any(offsets[1:]<=offsets[:-1]) or np.any(np.diff(offsets)<_MIN_FRAME)):
        raise ValueError('invalid exterior packet offsets')
    return first,offsets


def _read_at(f,step,first,offsets):
    k=_index(step)-first
    if not 0<=k<len(offsets)-1:raise ValueError('step outside exterior packet')
    start,end=int(offsets[k]),int(offsets[k+1])
    f.seek(start)
    return _read_frame(f,step,end-start)


def read_packet(path,step):
    """Read one step from an explicit packet path. No directory scan."""
    with Path(path).open('rb') as f:
        first,offsets=_offset_table(f,os.fstat(f.fileno()).st_size)
        return _read_at(f,step,first,offsets)


def read_at(path,step,offset,length):
    """Use a known log span, checking the embedded step, length and frame CRCs.

    This does not consult the packet index. Use read_packet for its CRC check.
    """
    offset,length=operator.index(offset),operator.index(length)
    with Path(path).open('rb') as f:
        if offset<0 or length<_MIN_FRAME or offset+length>os.fstat(f.fileno()).st_size:
            raise ValueError('invalid exterior frame span')
        f.seek(offset)
        return _read_frame(f,_index(step),length)


class SegmentIndex:
    """One scan of a published segment, with direct access to a selected frame.

    All file handles are short-lived. Reuse the checked table of the most
    recent packet to avoid a second disk seek for every frame in that window.
    """
    def __init__(self,root):
        self.root=Path(root)
        packets=[]
        for path in self.root.glob('exterior_*.g4p'):
            _,first,count=path.stem.split('_')
            first,count=int(first),int(count)
            if path.name!=packet_name(first,count):raise ValueError('invalid exterior packet name')
            packets.append((first,count,path))
        self.packets=sorted(packets)
        self.starts=[item[0] for item in self.packets]
        for k in range(1,len(self.packets)):
            if self.starts[k]<self.starts[k-1]+self.packets[k-1][1]:
                raise ValueError('overlapping exterior packets')
        self._last=None,None

    def read(self,step):
        step=_index(step)
        i=bisect_right(self.starts,step)-1
        if i>=0:
            first,count,path=self.packets[i]
            if step<first+count:
                with path.open('rb') as f:
                    s=os.fstat(f.fileno())
                    key=(path,s.st_size,s.st_mtime_ns)
                    previous,offsets=self._last
                    if key!=previous:
                        actual,offsets=_offset_table(f,s.st_size)
                        if actual!=first or len(offsets)!=count+1:
                            raise ValueError('exterior packet header and name disagree')
                        self._last=key,offsets
                    return _read_at(f,step,first,offsets)
        with (self.root/_name(step)).open('rb') as f:
            return _read_frame(f,step,os.fstat(f.fileno()).st_size)


@lru_cache(maxsize=16)
def _directory(root,mtime):
    return SegmentIndex(root)


def read(root,step):
    """Return FP64 [20,ncells]. Re-index after publication in a live directory."""
    root=Path(root).absolute()
    return _directory(root,root.stat().st_mtime_ns).read(step)
