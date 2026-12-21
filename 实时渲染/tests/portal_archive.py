"""Dyadic Hermite tile archive for metric perturbations and their first time derivatives.
A reference implementation for a uniform atlas patch. Time is in units h/c.
One shard holds one power-of-two step window and both shared endpoints.
"""
from pathlib import Path
import itertools, struct, json, zlib, os
import numpy as np
from numba import njit
from portal_archive_codec_bench import HAVE_ZSTD, zstd_compress, zstd_decompress

MAGIC=b'G4HERM01'
WIDE_MAGIC=b'G4HERM02'
ENTRY=struct.Struct('<QIIII')
ROOT=Path(__file__).resolve().parent/'archive_trial'


def quanta(e,ed,dt,span):
    # Use a common nominal window everywhere, including short last windows.
    return min(.50*e,.30*dt*ed),min(.50*ed,2*e/(span*dt))


@njit(cache=True)
def mid(g0,v0,g1,v1,h):
    return .5*(g0+g1)+.125*h*(v0-v1),1.5*(g1-g0)/h-.25*(v0+v1)


@njit(cache=True)
def zz(i):
    return 2*i if i>=0 else -2*i-1


@njit(cache=True)
def unzz(i):
    j=np.int64(i)
    return j//2 if j%2==0 else -(j//2)-1


@njit(cache=True)
def pred(a,b,c,d,h,qg,qv):
    u,v=mid(a*qg,b*qv,c*qg,d*qv,h)
    return round(u/qg),round(v/qv)


@njit(cache=True)
def tree(src,dt,e,ed,qg,qv):
    # Input [trace,time,g or dg]. Bottom-up errors for merging two Hermite arcs.
    rows,nt,_=src.shape
    N=nt-1
    code=np.zeros((nt,2,rows),np.uint32)
    bg=np.empty(nt)
    bv=np.empty(nt)
    count=0
    for j in range(rows):
        for t in (0,N):
            code[t,0,j]=zz(round(src[j,t,0]/qg))
            code[t,1,j]=zz(round(src[j,t,1]/qv))
        step=1
        while step<N:
            h=2*dt*step
            for i in range(step,N,2*step):
                a=i-step
                b=i+step
                # Once a child needs refinement, the midpoint is mandatory.
                g=0.
                v=0.
                if step>1:
                    g=max(bg[i-step//2],bg[i+step//2])
                    v=max(bv[i-step//2],bv[i+step//2])
                if g<=.5*e and v<=.30*ed:
                    rg,rv=mid(src[j,a,0],src[j,a,1],src[j,b,0],src[j,b,1],h)
                    dg=abs(rg-src[j,i,0])
                    dv=abs(rv-src[j,i,1])
                    g+=dg+(2./27)*h*dv
                    v+=3*dg/h+dv
                bg[i],bv[i]=g,v
                if g>.5*e or v>.30*ed:
                    pg,pv=pred(round(src[j,a,0]/qg),round(src[j,a,1]/qv),
                               round(src[j,b,0]/qg),round(src[j,b,1]/qv),h,qg,qv)
                    ig=zz(round(src[j,i,0]/qg)-pg)+1
                    iv=zz(round(src[j,i,1]/qv)-pv)
                    if ig>4294967295 or iv>4294967295:
                        raise OverflowError('integer residual')
                    code[i,0,j]=ig
                    code[i,1,j]=iv
                    count+=1
            step*=2
    return code,count


@njit(cache=True)
def restore(code,dt,qg,qv):
    nt,_,rows=code.shape
    N=nt-1
    data=np.empty((rows,nt,2))
    for j in range(rows):
        for t in (0,N):
            data[j,t,0]=unzz(code[t,0,j])*qg
            data[j,t,1]=unzz(code[t,1,j])*qv
        step=N//2
        while step:
            h=2*dt*step
            for i in range(step,N,2*step):
                a,b=i-step,i+step
                g,v=mid(data[j,a,0],data[j,a,1],data[j,b,0],data[j,b,1],h)
                if code[i,0,j]:
                    g=(round(g/qg)+unzz(code[i,0,j]-1))*qg
                    v=(round(v/qv)+unzz(code[i,1,j]))*qv
                data[j,i,0],data[j,i,1]=g,v
            step//=2
    return data


def compress(raw,backend,level):
    return zstd_compress(raw,level) if backend=='zstd' else zlib.compress(raw,level)


def decompress(raw,n,backend):
    if backend=='zstd':
        return zstd_decompress(raw,n)
    out=zlib.decompress(raw)
    if len(out)!=n: raise ValueError('payload length')
    return out


def to_traces(A):
    return np.ascontiguousarray(A.reshape(len(A),2,-1).transpose(2,0,1))


def to_frames(A,shape):
    return np.ascontiguousarray(A.transpose(1,2,0)).reshape(shape)


def encode(block,meta):
    if not np.isfinite(block).all(): raise ValueError('nonfinite evolution state')
    qg,qv=meta['quanta']
    raw=None
    n=meta['ncomp']
    if not block.any(): return b'',0,0,0
    if (np.max(np.abs(block[:,:n]))/qg<2**30 and
        np.max(np.abs(block[:,n:]))/qv<2**30):
        try:
            buf,count=tree(to_traces(block),meta['spacing'][0],*meta['tol'],qg,qv)
            if not buf.any(): return b'',0,0,0
            # Bit mask plus nonzero byte planes. Entire zero planes cost almost nothing.
            flat=buf.reshape(-1)
            mask=(flat!=0)
            words=flat[mask].astype('<u4',copy=False)
            raw=np.packbits(mask).tobytes()+words.view('u1').reshape(-1,4).T.tobytes()
        except OverflowError:
            pass
    if raw is None:
        raw=block.astype('<f8',copy=False).tobytes()
        return compress(raw,meta['codec'],meta['level']),len(raw),2,-1
    return compress(raw,meta['codec'],meta['level']),len(raw),1,count


def unpack_codes(raw,total,wide=False):
    """A nonempty sparse record has one byte plane per active word byte."""
    nmask=(total+7)//8
    z=np.frombuffer(raw,'u1')
    mask=np.unpackbits(z[:nmask],count=total).view(np.bool_)
    count=int(np.count_nonzero(mask))
    width=(len(z)-nmask)//count if count else 0
    if width not in ((1,2,4,8) if wide else (4,)) or len(z)!=nmask+count*width:
        raise ValueError('invalid sparse record')
    codes=np.zeros(total,np.int64 if wide else np.uint32)
    words=np.ascontiguousarray(z[nmask:].reshape(width,-1).T).view('<u'+str(width)).ravel()
    codes[mask]=words
    return codes


def decode(payload,nbytes,tag,shape,meta):
    if tag==0: return np.zeros(shape)
    raw=decompress(payload,nbytes,meta['codec'])
    if tag==2:
        # A raw tile may border a quantized temporal window. For the continuous
        # reader both endpoints follow the same rule, regardless of tile mode.
        data=np.frombuffer(raw,'<f8').reshape(shape).copy()
        for i,q in enumerate(meta['quanta']):
            for t in (0,-1):
                v=data[t,i*meta['ncomp']:(i+1)*meta['ncomp']]
                ok=abs(v)<2**30*q
                v[ok]=np.rint(v[ok]/q)*q
        return data
    if tag!=1: raise ValueError('unknown block mode')
    nt=shape[0]
    total=int(np.prod(shape))
    codes=unpack_codes(raw,total,meta.get('wide_codes',False))
    data=restore(codes.reshape(nt,2,-1),meta['spacing'][0],*meta['quanta'])
    return to_frames(data,shape)


def tiles(shape,side):
    return itertools.product(*(range(0,n,b) for n,b in zip(shape,side)))


def cut(loc,side):
    return (slice(None),slice(None))+tuple(slice(i,i+b) for i,b in zip(loc,side))


def write(path,A,info,e=1e-7,ed=1e-5,side=(12,12,16),level=2,nominal=None):
    nt,nc,*xyz=A.shape
    N=nt-1
    if N<=0 or N&(N-1) or nc%2 or A.dtype!=np.float64: raise ValueError('time or component layout')
    scales=np.array((e,ed,info['spacing'][0]),float)
    if not (np.all(np.isfinite(scales)) and np.all(scales>0)):
        raise ValueError('tolerance or spacing')
    if nominal is not None and nominal<N: raise ValueError('nominal window too short')
    meta=dict(info,shape=A.shape,ncomp=nc//2,tol=(e,ed),side=side,level=level,
              codec='zstd' if HAVE_ZSTD else 'zlib',
              quanta=quanta(e,ed,info['spacing'][0],nominal or N))
    header=json.dumps(meta,ensure_ascii=False,separators=(',',':')).encode()
    positions=list(tiles(xyz,side))
    table=bytearray()
    modes=[0,0,0]
    midpoints=0
    path=Path(path)
    temp=path.with_suffix(path.suffix+'.part')
    if path.exists(): raise FileExistsError(path)
    with temp.open('xb') as f:
        f.write(MAGIC+struct.pack('<II',len(header),0)+header)
        off=f.tell()
        f.seek(len(positions)*ENTRY.size,1)
        for p in positions:
            data,size,tag,count=encode(A[cut(p,side)],meta)
            modes[tag]+=1
            midpoints+=max(0,count)
            table.extend(ENTRY.pack(f.tell(),len(data),size,tag,zlib.crc32(data)))
            f.write(data)
        f.seek(off)
        f.write(table)
        f.seek(12)
        f.write(struct.pack('<I',zlib.crc32(table,zlib.crc32(header))))
        f.flush()
        os.fsync(f.fileno())
    temp.rename(path)
    return dict(modes=modes,bpp=float(path.stat().st_size/(N*np.prod(xyz))),
                bytes=path.stat().st_size,midpoints=midpoints,codec=meta['codec'])


class Shard:
    def __init__(self,path):
        self.f=open(path,'rb')
        try:
            magic=self.f.read(8)
            if magic not in (MAGIC,WIDE_MAGIC): raise ValueError('archive magic')
            n,check=struct.unpack('<II',self.f.read(8))
            if n>2**22: raise ValueError('invalid metadata length')
            header=self.f.read(n)
            self.meta=json.loads(header.decode())
            if (magic==WIDE_MAGIC)!=bool(self.meta.get('wide_codes')):
                raise ValueError('archive code width')
            self.shape=tuple(self.meta['shape'])
            self.side=self.meta['side']
            pos=list(tiles(self.shape[2:],self.side))
            table=self.f.read(len(pos)*ENTRY.size)
            if zlib.crc32(table,zlib.crc32(header))!=check: raise ValueError('index CRC')
            self.index=dict(zip(pos,ENTRY.iter_unpack(table)))
        except Exception:
            self.f.close()
            raise

    def __enter__(self): return self
    def __exit__(self,*args): self.f.close()

    def read(self,pos):
        off,n,size,tag,crc=self.index[tuple(pos)]
        self.f.seek(off)
        payload=self.f.read(n)
        if len(payload)!=n or zlib.crc32(payload)!=crc: raise ValueError('tile CRC')
        shape=self.shape[:2]+tuple(min(b,s-i) for i,b,s in zip(pos,self.side,self.shape[2:]))
        return decode(payload,size,tag,shape,self.meta)

    def load(self):
        A=np.empty(self.shape)
        for p in self.index: A[cut(p,self.side)]=self.read(p)
        return A
