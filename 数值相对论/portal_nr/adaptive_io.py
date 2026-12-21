"""Adaptive grid epochs over one spacetime chart, with a shared archive budget.

A segment owns a fixed x/y grid. Adjacent segments repeat one completed RK
state. Each uniform time segment uses its own step and endpoint quanta.
The physical clock, azimuthal period and tolerance are shared.
ArchiveReader takes the new mesh at a shared instant, including that instant
as the right Hermite endpoint of the preceding interval. On v8 continuous
epochs, at() admits new spatial detail over regrid_steps physical intervals
(default 8, zero for direct replay). frame() always returns the stored data.
No interpolant is evaluated in grid-index space across a regrid.

For one run pass its directory. For restarts pass directories in chronological
order. Every new first step must be a published checkpoint of its predecessor
with no gap in saved metric frames. The new branch replaces the old tail.

    with Spacetime([first_run, restart_a, restart_b]) as st:
        ray = st.backtrace(st.t_max, (0.,0.,0.), (1.,0.,0.), until=st.t_min)
        sample = st.at(ray.tau[-1], *ray.xyz[-1])
"""
from bisect import bisect_right
from contextlib import contextmanager
from itertools import product
from pathlib import Path
import json
import math
import struct
import zlib

import numpy as np

if __package__:
    from . import io_nr as io
    from . import adm, far_chart, geometry
    from .spacetime import Spacetime as _StationaryChart
else:
    import io_nr as io
    import adm, far_chart, geometry
    from spacetime import Spacetime as _StationaryChart

# io_nr has already imported the canonical codec from the project tests folder.
import portal_archive_stream as codec


ArchiveFull = io.ArchiveFull
load_checkpoint = io.load_checkpoint
time_at = io.time_at
_FORMAT = 'portal-nr-moving-grid-v1'


def packed_frame_bound(shape,window):
    """Single dense code plane pair including block and new-window overhead."""
    tiles=math.prod((n+b-1)//b for n,b in zip(shape[1:],io._TILE))
    # 8-byte word + one mask bit. Allow 1% for Zstd/zlib expansion,
    # small block overhead, a full event index and the mesh description.
    return (math.prod(shape)*825+99)//100+tiles*(128+codec.ENTRY.size*(1+window//2))+2**20


def _axes(info,shape):
    axes=tuple(np.asarray(a,dtype=np.float64) for a in info['axes_xy'])
    if (len(axes)!=2 or len(shape)!=4 or shape[0]!=20 or shape[-1]<4 or
            any(a.shape!=(n,) or n<4 or not np.all(np.isfinite(a)) or
                not np.all(np.diff(a)>0) for a,n in zip(axes,shape[1:3]))):
        raise ValueError('expected increasing physical axes matching the frame')
    return axes


def _shared(info,shape):
    # The position of the first node and the spacings in x/y may change.
    clock=info.get('clock')
    return (info['model'],info['D'],0. if clock else info['origin'][0],info['origin'][3],
            clock['nominal'] if clock else info['spacing'][0],info['spacing'][3],shape[3],info.get('h_m'))


class AdaptiveArchive:
    """Open a fresh run and push complete states inside consecutive segment() blocks.

    The first and last full states and every globally scheduled checkpoint go
    to the top directory. Changing grid alone does not force a checkpoint.
    """
    def __init__(self,output,first_step,total_steps,window=16,checkpoint_every=32,
                 budget=2_200_000_000_000,workers=4,tol=1.e-7,raw=False,
                 reserve=256*2**20,fingerprint=False,pipeline=False):
        self.root=Path(output)
        self.first=self.cursor=int(first_step)
        self.last=self.first+int(total_steps)
        self.window=int(window)
        self.every=int(checkpoint_every)
        self.reserve=int(reserve)
        self.budget=int(budget)
        self.workers=int(workers)
        self.raw=bool(raw or self.last==self.first)
        self.tol=float(tol)
        self.fingerprint=bool(fingerprint)
        self.pipeline=bool(pipeline)
        if self.pipeline and self.raw:raise ValueError('pipeline requires compressed windows')
        self.pipeline_stats={}
        if (self.first<0 or self.last<self.first or self.last>=10**12 or self.every<0 or
            self.window<1 or self.window&(self.window-1) or self.reserve<0 or
            self.budget<=0 or self.workers<1 or not 0<self.tol<math.inf):
            raise ValueError('invalid archival parameters')
        self.root.mkdir(parents=True,exist_ok=True)
        if any(self.root.iterdir()):
            raise FileExistsError(f'expected an empty adaptive run directory: {self.root}')
        self._bytes=0
        self._active=None
        self._shared=None
        self._restart_extra=0
        self._closed=False

    @property
    def bytes(self):
        return self._bytes+(self._active.bytes if self._active is not None else 0)

    @contextmanager
    def segment(self,info,start_step,steps):
        start_step,steps=int(start_step),int(steps)
        if self._closed or self._active is not None:
            raise RuntimeError('adaptive run is closed or already has an open segment')
        if (start_step!=self.cursor or start_step+steps>self.last or steps<0 or
            (steps==0 and (self.first!=self.last or self._shared is not None))):
            raise ValueError('segments must be contiguous with just one common endpoint')
        if self.budget<=self._bytes:
            raise ArchiveFull('run budget exhausted')
        if self.pipeline:
            if __package__:from .pipeline import PipelineSegment
            else:from pipeline import PipelineSegment
            seg=PipelineSegment(self,info,start_step,steps)
        else:
            seg=_Segment(self,info,start_step,steps)
        self._active=seg
        try:
            with seg:
                yield seg
            self.cursor=seg.last
        except BaseException:
            self._closed=True
            raise
        finally:
            self._bytes+=seg.bytes
            self._active=None

    def __enter__(self): return self

    def stop_before_grid(self,previous,state):
        """A new grid cannot fit. Retain the accepted state on its old mesh."""
        if previous.owner is not self or self._active or previous.last!=self.cursor:
            raise ValueError('expected last completed segment')
        self.last=self.cursor
        if not (self.root/f'checkpoint_{self.cursor:012d}.npz').exists():
            previous._checkpoint(self.cursor,lambda:state)
            self._bytes+=previous._restart_size

    def __exit__(self,exc_type,*_):
        self._closed=True
        if exc_type is None and (self.cursor!=self.last or self._shared is None):
            raise RuntimeError('incomplete adaptive run')


def _seal_window(out,w,source,offsets,lo,n,tau):
    """Publish an aligned dyadic subtree from a valid, incomplete stream.

    A binary prefix such as 13/16 consists of trees [0,8], [8,12], [12,13].
    Their endpoints are exactly the live FP64 carry slots. Their internal
    midpoint codes have already been committed to the temporary stream.
    Only the two endpoint records need encoding, with the original quanta.
    """
    meta=dict(w.meta,shape=[n+1,*w.shape[1:]],origin=[tau,*w.meta['origin'][1:]])
    header=io._json(meta).rstrip()
    events=codec.schedule(n)
    size=codec.ENTRY.size*len(w.positions)*sum(bool(e[2]) for e in events)
    index=bytearray()
    out.write(w.magic+struct.pack('<II',len(header),0)+header)
    out.seek(size,1)
    empty=np.empty(0,np.int64)
    for t,(_,_,ids) in enumerate(events):
        if not ids:continue
        endpoint=t in (0,n)
        mids=len(ids)-int(endpoint)
        slot,_,prior=w.events[lo+t]
        if mids and prior!=[lo+q for q in ids[:mids]]:
            raise ValueError('inconsistent midpoint schedule')
        reuse_origin=lo+t==0

        def read_record(i):
            payload,raw=b'',0
            if mids or reuse_origin:
                entry=offsets[lo+t]+i*codec.ENTRY.size
                off,count,raw,crc=codec.ENTRY.unpack_from(w.index,entry)
                if count:
                    source.seek(off)
                    payload=source.read(count)
                    if len(payload)!=count or zlib.crc32(payload)!=crc:
                        raise ValueError('invalid partial-window record')
            return i,payload,raw

        def encode(record):
            i,payload,raw=record
            if not endpoint or reuse_origin:return payload,raw
            state=w.state[i]
            code=np.empty((mids+1,2,state.shape[-1]),w.dtype)
            if mids:
                if payload:
                    code[:mids]=codec._expand(payload,raw,code[:mids].size,w.meta).reshape(code[:mids].shape)
                else:code[:mids]=0
            codec._carry(state,state[slot],code[-1:],empty,-1,w.k,w.dt,*w.meta['tol'],*w.meta['quanta'])
            if w.meta.get('endpoint_delta3'):
                codec._endpoint(code[-1],codec._tile_shape(w.shape,w.side,w.positions[i]),False)
            return codec._pack(code,w.meta)

        # Keep all seeks on the calling thread. The writer pool is idle
        # after feed(), so it can encode the new endpoints in bounded batches.
        parallel=w.pool and endpoint and not reuse_origin
        batch=8*w.workers if parallel else len(w.positions)
        for base in range(0,len(w.positions),batch):
            records=map(read_record,range(base,min(base+batch,len(w.positions))))
            jobs=w.pool.map(encode,records) if parallel else map(encode,records)
            for payload,raw in jobs:
                index.extend(codec.ENTRY.pack(out.tell(),len(payload),raw,zlib.crc32(payload)))
                out.write(payload)
    if len(index)!=size:raise ValueError('incomplete partial-window index')
    out.seek(16+len(header))
    out.write(index)
    out.seek(12)
    out.write(struct.pack('<I',zlib.crc32(index,zlib.crc32(header))))


class _Segment(io.RunArchive):
    def __init__(self,owner,info,first,steps):
        self.owner=owner
        super().__init__(owner.root/f'segment_{first:012d}',info,first,steps,
            window=owner.window,checkpoint_every=owner.every,
            budget=owner.budget-owner.bytes,workers=owner.workers,tol=owner.tol,
            raw=owner.raw,reserve=owner.reserve,fingerprint=owner.fingerprint)

    def _begin(self,frame):
        _axes(self.info,frame.shape)
        signature=_shared(self.info,frame.shape)
        o=self.owner
        if o._shared is None:
            data=dict(format=_FORMAT,info=self.info,shape=frame.shape,first_step=o.first,
                      last_step=o.last,window=o.window,checkpoint_every=o.every,
                      budget=o.budget,reserve=o.reserve,raw=o.raw,workers=o.workers,
                      tol=None if o.raw else [o.tol,o.tol*100],fingerprint=o.fingerprint)
            meta=o.root/'run.json'
            with io._atomic(meta,self._limit()) as f:
                f.write(io._json(data))
            self.bytes+=meta.stat().st_size
            o._shared=signature
        elif o._shared!=signature:
            raise ValueError('time coordinates, angular grid or physical model changed')
        super()._begin(frame)
        # Same solver state plus a possibly larger metric and mesh metadata.
        self._restart_size=frame.nbytes+len(io._json(self.info))+o._restart_extra+1024
        if self.info.get('smart_time'):
            atlas=self.info.get('atlas')
            cells=0 if not atlas else atlas['n']**3*(len(atlas['base'])+8*len(atlas['fine']))
            self._restart_size=max(self._restart_size,frame.nbytes+len(io._json(self.info))+
                96*math.prod(self.info['material_shape'])+160*cells+16384+32*(self.last-self.first))

    def _start_window(self,step):
        # RunArchive splits at (step-first)%every. Here the absolute cadence
        # has to remain aligned when a mesh epoch starts between checkpoints.
        if not self.every:
            return super()._start_window(step)
        saved=self.first
        try:
            self.first=self.owner.first
            super()._start_window(step)
        finally:
            self.first=saved

    def _checkpoint(self,step,callback):
        # RunArchive accounts bytes locally. The published path is global.
        saved=self.root
        try:
            self.root=self.owner.root
            name=super()._checkpoint(step,callback)
        finally:
            self.root=saved
        self.owner._restart_extra=self._restart_size-8*math.prod(self.shape)-len(io._json(self.info))
        return name

    def _last_metric(self,step):
        if self.raw:
            return np.load(self.root/f'metric_{step:012d}.npy',mmap_mode='r',allow_pickle=False)
        w=self.stream
        slot=w.events[w.t-1][0]
        a=np.empty(self.shape)
        for pos,state in zip(w.positions,w.state):
            tile=a[codec.cut(pos,w.side)[1:]]
            tile[:]=state[slot].reshape(tile.shape)
        return a

    def next_write_bound(self):
        """Extra bytes to accept one more frame and still be able to stop.

        During an arbitrary prefix cut the .part and the reassembled trees
        coexist. Interior records are copied. Only rightmost event records
        containing midpoints are recompressed with a new endpoint.
        """
        w=self.stream
        t=w.t
        # Dense 64-bit words + bit mask + codec expansion and tile headers.
        unit=packed_frame_bound(self.shape,self.window)
        need=self._restart_size+2**20
        emitted=len(w.events[t][2])
        if t==w.shape[0]-1:
            # The normal finish renames in place. A scheduled checkpoint
            # and the first record of the following window can both be due.
            if self.stop<self.last:
                need+=unit
                if self.every and (self.stop-self.owner.first)%self.every==0:
                    need+=self._restart_size
            return need+emitted*unit
        # Each prefix tree of length 2**r has r midpoints in its last
        # event and two endpoints. All other events fit in the old payload.
        seal=sum(r+2 for r in range(t.bit_length()) if t&(1<<r))
        return need+w.f.tell()+(emitted+seal)*unit

    def _seal(self,w):
        offsets={t:i*len(w.positions)*codec.ENTRY.size for i,t in enumerate(
                 t for t in range(w.t) if w.events[t][2])}
        base=self.stop-(w.shape[0]-1)
        lo=0
        files=[]
        w.f.flush()
        with w.temp.open('rb') as source:
            while lo<w.t-1:
                n=1<<((w.t-1-lo).bit_length()-1)
                path=self.root/f'metric_{base+lo:012d}_{n}.g4c'
                with io._atomic(path,self._limit()) as out:
                    _seal_window(out,w,source,offsets,lo,n,self._time(base+lo))
                self.bytes+=path.stat().st_size
                files.append(path.name)
                lo+=n
        w.__exit__(None,None,None)
        self.stream=None
        w.temp.unlink()
        return files

    def abort(self,checkpoint_callback,reason=''):
        """Stop after the last successful push, before attempting another push.

        For a physics failure, supply the other state arrays saved at that
        successful push. The exact metric comes from the open carry or raw
        file. Do not call after a failed write or an interrupted feed.
        """
        step=self.expected-1
        w=self.stream
        if (self._closed or step<self.first or step>=self.last or
            (not self.raw and (w is None or w.failed or
              step!=self.stop-w.shape[0]+w.t))):
            raise RuntimeError('no valid open window to stop')
        name=f'checkpoint_{step:012d}.npz'
        if not (self.owner.root/name).is_file():
            frame=self._last_metric(step)
            self._checkpoint(step,lambda:dict(checkpoint_callback(),metric=frame))
            del frame
        files=self._seal(w) if w is not None else []
        row=dict(step=step,tau=self._time(step),checkpoint=name,reason=reason if isinstance(reason,dict) else str(reason),
                 sealed=files,checkpoint_only=not self.raw and step==self.first)
        path=self.root/'abort.json'
        with io._atomic(path,self._limit()) as out:out.write(io._json(row))
        self.bytes+=path.stat().st_size
        io._sync(self.log)
        self.last=self.owner.last=step
        return row

    def push(self,step,frame,checkpoint_callback,diagnostics,*,finish=False,halve=False):
        if self._closed or step!=self.expected or step>self.last:
            raise ValueError(f'expected completed step {self.expected}')
        if frame.dtype!=np.float64 or not frame.flags.c_contiguous:
            raise ValueError('expected contiguous FP64')
        if step==self.first:self._begin(frame)
        if frame.shape!=self.shape:raise ValueError('mesh changed within a segment')
        o=self.owner
        row=dict(step=int(step),tau=self._time(step),diagnostics=diagnostics)
        if finish and (self.raw or (self.stream is not None and
                (step==self.stop or 'clock' in self.info or self.info.get('until_limit')))):
            self.last=o.last=step
            row['early_finish']=True
        if halve:
            if not self.first<step or 'clock' not in self.info:
                raise ValueError('time refinement requires a completed clocked interval')
            self.last=step
            self.info['halve_at']=step
            row['next_dt']=self.info['spacing'][0]*.5
        if self.fingerprint:row['fp64_crc32']=zlib.crc32(frame)
        # At a regrid, the checkpoint at the shared step was already saved
        # with the preceding mesh. Its restart must perform the next regrid.
        duplicate=step==self.first and step!=o.first
        scheduled=(halve or step in (o.first,o.last) or
                   (self.every and (step-o.first)%self.every==0))
        try:
            if step==o.first:row['checkpoint']=self._checkpoint(step,checkpoint_callback)
            self._metric(step,frame,row)
            if (scheduled and step!=o.first and
                    (not duplicate or not (o.root/f'checkpoint_{step:012d}.npz').is_file())):
                row['checkpoint']=self._checkpoint(step,checkpoint_callback)
            if step==self.last and self.stream is not None:
                row['sealed']=self._seal(self.stream)
            row['committed_before_log']=o.bytes
            line=io._json(row)
            if len(line)>self._limit():raise ArchiveFull('no room for diagnostics')
            self.log.write(line)
            self.bytes+=len(line)
            if 'clock' in self.info or 'checkpoint' in row or ('metric' in row and not self.raw):
                io._sync(self.log)
            if not self.raw and step<self.last and self.stream is None:
                self._start_window(step)
                self._feed(frame)
        except (ArchiveFull, OverflowError):
            path=o.root/f'checkpoint_{step:012d}.npz'
            if self._limit()>=self._restart_size and not path.exists() and not path.with_suffix('.npz.part').exists():
                self._checkpoint(step,checkpoint_callback)
            raise
        self.expected+=1
        return row


def _weights(axis,q,x):
    """Weights and physical derivatives on q-1:q+3, quadratic-exact slopes."""
    l,h,r=np.diff(axis[q-1:q+3])
    t=(x-axis[q])/h
    m0=np.array([-h/(l*(l+h)),(h-l)/(l*h),l/(h*(l+h)),0.])
    m1=np.array([0.,-r/(h*(h+r)),(r-h)/(h*r),h/(r*(h+r))])
    w1=t*t*(3-2*t)
    d1=6*t*(1-t)/h
    w=np.array([0.,1-w1,w1,0.])+h*t*(1-t)*((1-t)*m0-t*m1)
    d=np.array([0.,-d1,d1,0.])+(1-t)*(1-3*t)*m0+t*(3*t-2)*m1
    return w,d


def _insert(frame,axis,new,n,*,adm_geometry=None):
    """Copy old nodes, Hermite interpolate inserted nodes, vacuum-pad new edges."""
    if np.array_equal(axis,new):return frame
    a=np.moveaxis(frame,n,0)
    keep=np.searchsorted(new,axis)
    if keep[-1]>=len(new) or not np.array_equal(new[keep],axis):
        raise ValueError('lost old nodes')
    shape=list(frame.shape)
    shape[n]=len(new)
    out=np.zeros(shape,np.float64)
    b=np.moveaxis(out,n,0)
    b[keep]=a
    if adm_geometry is not None:
        cross,D=adm_geometry
        def reference(q):
            xy=(q,cross) if n==1 else (cross,q)
            return geometry.metric(*xy,D)[0][_TRI][...,None]
    for k in np.flatnonzero(np.diff(keep)>1):
        if k<1 or k+2>=len(axis):raise ValueError('refinement lacks Hermite stencil')
        for j in range(keep[k]+1,keep[k+1]):
            w,_=_weights(axis,k,new[j])
            if adm_geometry is None:
                for l in range(4):b[j]+=w[l]*a[k-1+l]
            else:
                # Include both the time slope and all spatial planes, also
                # in vacuum. Interpolating g00 and shift independently can
                # change signature between regular donor metrics.
                for i,weight in enumerate(w,k-1):
                    b[j]+=weight*adm.encode(a[i],reference(axis[i]))
                b[j]=adm.decode(b[j],reference(new[j]))
    return out


_TRI=np.triu_indices(4)


def _base_jet(x,y,D):
    g,p=geometry.metric(x,y,D)
    b=np.zeros((10,4))
    b[:,0]=g[_TRI]
    b[:,1:3]=p[:,_TRI[0],_TRI[1]].T
    return b


def _hermite_jets(left,right,t,dt):
    """Cubic interpolation of values and all spatial gradients in one basis."""
    a,v=left
    b,w=right
    h=t*t*(3.-2.*t)
    field=(1.-h)*a+h*b+dt*t*(1.-t)*((1.-t)*v-t*w)
    slope=(6.*t*(1.-t)/dt)*(b-a)+(1.-4.*t+3.*t*t)*v+(3.*t*t-2.*t)*w
    return np.stack((field,slope))


class _GridReader(io.ArchiveReader):
    """Read field and slope at one physical event from one grid epoch."""
    _restrictions=()

    def __init__(self,root,capacity,**storage):
        super().__init__(root,capacity,**storage)
        self.axes=_axes(self.info,self.shape)

    def _select(self,step):
        prev=self._base
        super()._select(step)
        if prev!=self._base and self._window is not None:
            if self._window.meta['axes_xy']!=self.info['axes_xy']:
                self.close()
                raise ValueError('mesh axes and archive header disagree')

    def _background(self,x,y,tau):
        until=self.info.get('certified_static_until')
        limit=self.info.get('chart_limit')
        if (until is None or limit is None or not math.isfinite(until)
            or tau>until or abs(x)>limit[0] or abs(y)>limit[1]
            or far_chart.distance(x,y,self.info['D'])<=tau):
            raise ValueError('outside recorded grid without a certified vacuum extension')
        return np.zeros((2,10,4))

    def _values(self,step,idx,anchor):
        self._select(anchor)
        if self.raw:
            i,j,k=idx
            return np.take(self._get(step)[:,i-1:i+3,j-1:j+3],np.arange(k-1,k+3),axis=-1,mode='wrap')
        groups=[io._segments(q,n,b) for q,n,b in zip(idx,self.shape[1:],self._window.side)]
        a=np.empty((20,4,4,4))
        for combo in product(*groups):
            key,dst,src=zip(*combo)
            a[(slice(None),*dst)]=self._get(key)[(step-self._base,slice(None),*src)]
        return a

    def jets(self,step,xyz,anchor,*,adm_output=False):
        if self._restrictions:
            tau=time_at(self.info,step)
            if any(tau<p.end for p in self._restrictions):
                if __package__:from . import regrid_replay
                else:import regrid_replay
                native=bool(self.info.get('adm_transfer'))
                jets=regrid_replay.reconstruct(self,step,tau,xyz,anchor,native)
                if native==adm_output:return jets
                transform=adm.decode_jets if native else adm.encode_jets
                return transform(jets,_base_jet(*xyz[:2],self.info['D']))
        return self._spatial_jets(step,xyz,anchor,adm_output=adm_output)

    def _spatial_jets(self,step,xyz,anchor,*,adm_output,restriction=None):
        """By default preserve the physical delta-g and slope API of older runs.

        On an ADM epoch convert each donor before interpolation. For a
        legacy knot adjacent to such an epoch, transform its existing
        interpolant at the query point, so both sides use the same knot.
        """
        x,y,z=xyz
        idx=[]
        basis=[]
        axes=self.axes if restriction is None else restriction.axes
        for coordinate,a in zip((x,y),axes):
            if coordinate<a[1] or coordinate>a[-2]:
                return self._background(x,y,time_at(self.info,step))
            q=min(len(a)-3,int(np.searchsorted(a,coordinate,'right'))-1)
            idx.append(q)
            basis.append(_weights(a,q,coordinate))
        t=(z-self.origin[3])/self.ds[3]
        k=math.floor(t)
        idx.append(k%self.shape[3])
        basis.append(io.weights(t-k,self.ds[3]))
        rows=[]
        for i in (0,1,2,3):
            rows.append(np.einsum('i,j,k->ijk',*(b[int(i==j)] for j,b in enumerate(basis,1))).ravel())
        if restriction is None:
            data=self._values(step,idx,anchor)
            native=bool(self.info.get('adm_transfer'))
        else:
            data=restriction.values(self,step,idx,anchor)
            native=restriction.native
        if native:
            i,j,_=idx
            grid,_=geometry.metric(axes[0][i-1:i+3,None],axes[1][None,j-1:j+3],
                                   self.info['D'])
            data=adm.encode(data,grid[_TRI][...,None])
        jets=(data.reshape(20,-1)@np.stack(rows).T).reshape(2,10,4)
        if native==adm_output:return jets
        transform=adm.decode_jets if native else adm.encode_jets
        return transform(jets,_base_jet(x,y,self.info['D']))


class _InitialReader(_GridReader):
    """A physical stop before the first interval has only its initial checkpoint."""
    def __init__(self,path,meta):
        self.root=path
        self.first=self.last=meta['first_step']
        self.raw=True
        self.info=meta['info']
        self.shape=tuple(meta['shape'])
        self.axes=_axes(self.info,self.shape)
        self.origin=np.asarray(self.info['origin'],float)
        self.ds=np.asarray(self.info['spacing'],float)
        self._window=self._base=None
        self._cache={}

    def _get(self,key):
        if key not in self._cache:
            step,info,data=load_checkpoint(self.root.parent/f'checkpoint_{key:012d}.npz')
            a=data['metric']
            if (step!=key or a.shape!=self.shape or a.dtype!=np.float64 or
                    self.info['axes_xy']!=info['axes_xy']):
                raise ValueError('invalid initial checkpoint')
            self._cache[key]=a
        return self._cache[key]


def _retargeted_velocity(old,new,a,b):
    """Velocity transfer accompanying v7 inserted planes.

    The material coordinates, labels and all other arrays still match
    exactly. Both velocity snapshots are bound to the checked transfer.
    """
    rim=new.get('rim',{})
    corr=rim.get('correction',{})
    transport=corr.get('momentum')
    if not (transport and new.get('adm_transfer') and any(rim.get('added',()))
            and corr.get('method') in ('adm-slice-normal-symbol','adm-coupled-jacobian')
            and old.get('ale_axes')==new.get('ale_axes') and a.shape==b.shape
            and a.shape==(6,2,*new['material_shape']) and a.dtype==np.float64
            and np.array_equal(a[:3],b[:3])):
        return False
    stats=transport.get('corrected',{})
    return (0.<=stats.get('max_scaled_defect',np.inf)<=1.e-10
            and stats.get('min_normal_margin',0.)>0.
            and transport.get('velocity_crc32')==[zlib.crc32(a[3:]),zlib.crc32(b[3:])])


def _component_migration(step,old,new,segment,a,b):
    """Validate the first component-to-ADM gather on an unchanged v8 mesh.

    As in the v7 plane transfer, the solver evaluates the momentum defect.
    The reader binds its report to both velocity arrays. The remaining
    checkpoint arrays, including every metric slope, are checked separately.
    """
    report=new.get('adm_migration')
    marker=new.get('continuous')
    rim=new.get('rim',{})
    if not (isinstance(report,dict) and report==segment.get('adm_migration')
            and isinstance(marker,dict) and marker.get('component_join_step')==step
            and marker==segment.get('continuous') and not old.get('adm_transfer')
            and new.get('adm_transfer') and segment.get('adm_transfer')
            and not any(rim.get('added',())) and not rim.get('correction')
            and old['axes_xy']==new['axes_xy']
            and old.get('ale_axes')==new.get('ale_axes')==segment.get('ale_axes')
            and old.get('material_shape')==new.get('material_shape')==segment.get('material_shape')
            and a is not None and b is not None and a.shape==b.shape
            and a.shape==(6,2,*new.get('material_shape',()))
            and a.dtype==b.dtype==np.float64 and np.array_equal(a[:3],b[:3])):
        return False
    return (0.<=report.get('max_scaled_defect',np.inf)<=1.e-10
            and 0.<report.get('min_normal_margin',0.)<np.inf
            and 0.<=report.get('max_abs_delta_v2',np.inf)<np.inf
            and report.get('velocity_crc32')==[zlib.crc32(a[3:]),zlib.crc32(b[3:])])


def _restart_join(previous,current):
    """Verify the complete state at a restart, before archive quantization."""
    step=current.first
    name=f'checkpoint_{step:012d}.npz'
    signature=_shared(current.info,current.shape)
    def state(root):
        k,info,data=load_checkpoint(root/name)
        metric=data.pop('metric',None)
        if (k!=step or metric is None or metric.dtype!=np.float64 or
                _shared(info,metric.shape)!=signature):
            raise ValueError(f'incompatible restart state at step {step}')
        return info,metric,data,_axes(info,metric.shape)
    old,a,other,axes=state(previous)
    new,b,next_other,new_axes=state(current.root.parent)
    if not time_at(old,step)==time_at(new,step)==time_at(current.info,step):
        raise ValueError(f'restart time mismatch at step {step}')
    migration='adm_migration' in new or 'adm_migration' in current.info
    if migration and not _component_migration(step,old,new,current.info,
                                              other.get('material'),next_other.get('material')):
        raise ValueError(f'restart ADM migration mismatch at step {step}')
    if (new['axes_xy']!=current.info['axes_xy'] or other.keys()!=next_other.keys()
            or any(other[k].dtype!=next_other[k].dtype or
                   not (np.array_equal(other[k],next_other[k]) or
                        k=='material' and (migration or _retargeted_velocity(old,new,other[k],next_other[k])))
                   for k in other)):
        raise ValueError(f'restart mesh or matter mismatch at step {step}')
    if any(y[0]<x[0] or y[-1]>x[-1] for x,y in zip(axes,new_axes)):
        tau=time_at(old,step)
        until=old.get('certified_static_until')
        limit=old.get('chart_limit')
        if (until is None or limit is None or tau>until or
                any(max(-x[0],x[-1])>v for x,v in zip(new_axes,limit))):
            raise ValueError(f'uncertified exterior at restart step {step}')
    # Bound interpolation scratch to one of the 20 components. The original
    # and resumed metric arrays may each occupy hundreds of MiB.
    correction=new.get('rim',{}).get('correction')
    if correction:
        # Inner midpoints have independently initialized curvature. All
        # inherited nodes and every outer prolongation still match exactly.
        ix,iy=correction['indices']
        allowed=np.zeros(b.shape[1:3],bool)
        for n,ids in enumerate((ix,iy)):
            x=new_axes[n]
            if any(i<1 or i>=len(x)-1 or x[i] in axes[n] or
                   abs(x[i]-.5*(x[i-1]+x[i+1]))>1.e-12 for i in ids):
                raise ValueError('invalid rim correction plane at restart')
            if correction.get('method') in ('adm-slice-normal-symbol','adm-coupled-jacobian'):
                inserted=new['rim']['inserted'][n]
                if not new['rim'].get('face_batch') or not np.array_equal(x[ids],inserted):
                    raise ValueError('invalid free-face correction at restart')
                np.moveaxis(allowed,n,0)[ids]=True
            else:
                j=max(1,new['rim']['limits'][1-n])
                np.moveaxis(allowed,n,0)[ids,j:-j]=True
    if new.get('adm_prolongation'):
        # A coupled ADM transform needs the ten components and their ten
        # derivatives together. Bound peak memory by tiling the azimuth.
        if correction:
            for i in range(20):
                if zlib.crc32(b[i,allowed])!=correction['crc32'][i]:
                    raise ValueError('unexpected rim correction at restart')
        for j in range(0,a.shape[3],4):
            z=slice(j,j+4)
            expected=_insert(a[...,z],axes[0],new_axes[0],1,adm_geometry=(axes[1],new['D']))
            expected=_insert(expected,axes[1],new_axes[1],2,adm_geometry=(new_axes[0],new['D']))
            if correction:expected[:,allowed]=b[...,z][:,allowed]
            if not np.array_equal(expected,b[...,z]):
                raise ValueError(f'restart metric mismatch at step {step}, azimuth {j}')
        return
    for i in range(20):
        expected=a[i:i+1]
        for n,(x,y) in enumerate(zip(axes,new_axes),1):
            expected=_insert(expected,x,y,n)
        if correction:
            layer=b[i,allowed]
            if zlib.crc32(layer)!=correction['crc32'][i]:
                raise ValueError('unexpected rim correction at restart')
            expected[0,allowed]=layer
        if not np.array_equal(expected,b[i:i+1]):
            raise ValueError(f'restart metric mismatch at step {step}, component {i}')


class ArchiveReader:
    """Read one directory or a chronological list, with later restarts taking over."""
    def __init__(self,output,capacity=8,*,regrid_steps=8):
        self.roots=tuple(map(Path,output)) if isinstance(output,(list,tuple)) else (Path(output),)
        if not self.roots:raise ValueError('no archive directories')
        self.root=self.roots[0]
        self.capacity=int(capacity)
        self._grids={}
        self._open=None
        previous=None
        for root in self.roots:
            meta,grids=self._directory(root)
            start,end=grids[0].first,grids[-1].last
            if previous is None:
                self.first=start
                self.info=meta['info']
                self.ds=np.asarray(self.info['spacing'],float)
                self.origin=np.asarray(self.info['origin'],float)
                signature=_shared(self.info,meta['shape'])
            else:
                if not prev_first<=start<=self.last:
                    raise ValueError('restart directories out of order or a gap in metric data')
                if _shared(meta['info'],meta['shape'])!=signature:
                    raise ValueError('incompatible restart time, angular grid or model')
                _restart_join(previous,grids[0])
                # An early restart discards the entire old tail. No jumping
                # back to an abandoned branch when the new one ends sooner.
                self._grids={k:g for k,g in self._grids.items() if k<start}
            self._grids.update((g.first,g) for g in grids)
            self.last=end
            previous,prev_first=root,start
        self.starts=tuple(self._grids)
        self.raw=all(g.raw for g in self._grids.values())
        self.knots=None
        if any('clock' in g.info for g in self._grids.values()):
            self.knots=np.array([time_at(self._grid(k).info,k) for k in range(self.first,self.last+1)])
            if not np.all(np.isfinite(self.knots)) or np.any(np.diff(self.knots)<=0.):
                raise ValueError('non-increasing physical time in adaptive archive')
        self.regrid_steps=regrid_steps

    @property
    def regrid_steps(self):
        """v8 detail handoff length. Set to zero for direct point reconstruction."""
        return self._regrid_steps

    @regrid_steps.setter
    def regrid_steps(self,value):
        if __package__:from . import regrid_replay
        else:import regrid_replay
        regrid_replay.configure(self,value)
        self._regrid_steps=int(value)

    def _directory(self,root):
        meta=json.loads((root/'run.json').read_bytes())
        if meta['format']!=_FORMAT or self.capacity<1:
            raise ValueError('adaptive archive format or cache capacity')
        cursor=meta['first_step']
        grids=[]
        paths=sorted(root.glob('segment_*'))
        pattern='metric_*.npy' if meta['raw'] else 'metric_*.g4c'
        converting=meta['raw'] and (root/'packing.json').is_file()
        if converting:
            ends=json.loads((root/'packing.json').read_bytes())['ends']
            if set(ends)!={p.name for p in paths}:raise ValueError('conversion segment list')
        for i,path in enumerate(paths):
            if not converting and i==len(paths)-1 and (not (path/'run.json').is_file() or not any(path.glob(pattern))):
                stop=path/'abort.json'
                if not grids and stop.is_file() and json.loads(stop.read_bytes())['checkpoint_only']:
                    grids.append(_InitialReader(path,meta))
                break
            if converting:
                # A verified prefix and its unconverted tail share one
                # physical knot. Ignore unpublished temporary files.
                epoch=[]
                if any(path.glob('metric_*.g4c')):
                    epoch.append(_GridReader(path,self.capacity,storage_raw=False))
                cut=epoch[0].last if epoch else cursor
                if cut<ends[path.name]:
                    epoch.append(_GridReader(path,self.capacity,storage_raw=True,from_step=cut))
                if not epoch or epoch[-1].last!=ends[path.name]:
                    raise ValueError('missing data during conversion')
            else:
                epoch=[_GridReader(path,self.capacity)]
            for grid in epoch:
                if (grid.first!=cursor or (not converting and grid.raw!=meta['raw']) or grid.last>meta['last_step'] or
                    _shared(grid.info,grid.shape)!=_shared(meta['info'],meta['shape'])):
                    raise ValueError('inconsistent adaptive mesh segment')
                if grids and time_at(grids[-1].info,cursor)!=time_at(grid.info,cursor):
                    raise ValueError('time mismatch at a grid change')
                grids.append(grid)
                cursor=grid.last
        if not grids:raise FileNotFoundError(f'no published adaptive metric data at {root}')
        return meta,grids

    def _grid(self,step):
        if not self.first<=step<=self.last:raise ValueError('outside recorded times')
        return self._grids[self.starts[bisect_right(self.starts,step)-1]]

    def _select(self,step):
        grid=self._grid(step)
        if grid is not self._open:
            self.close()
            self._open=grid
        return grid

    def info_at(self,step):
        return self._grid(step).info

    def time_at(self,step):
        return time_at(self.info_at(step),step)

    def frame(self,step):
        return self._select(step).frame(step)

    def at(self,tau,xyz):
        """Return delta g, partial_tau, partial_x, partial_y, partial_z as (5,4,4)."""
        xyz=np.asarray(xyz,float)
        if xyz.shape!=(3,) or not np.isfinite(xyz).all() or not math.isfinite(tau):
            raise ValueError('expected finite time and position')
        if self.knots is not None:
            if not self.knots[0]<=tau<=self.knots[-1]:raise ValueError('outside recorded times')
            n=int(np.searchsorted(self.knots,tau,side='right'))-1
            i=self.first+n
            t=0.
            if tau!=self.knots[n]:
                dt=self.knots[n+1]-self.knots[n]
                t=(tau-self.knots[n])/dt
        else:
            dt=self.ds[0]
            f=(tau-self.origin[0])/dt
            nearest=round(f)
            if abs(f-nearest)<=8*np.finfo(float).eps*max(1,abs(f)):f=nearest
            if not self.first<=f<=self.last:raise ValueError('outside recorded times')
            i=math.floor(f)
            t=f-i
        left=self._select(i)
        transfer=bool(left.info.get('adm_transfer') or
                      (t and self.info_at(i+1).get('adm_transfer')))
        jets=left.jets(i,xyz,i,adm_output=transfer)
        if t!=0.:
            right=self._select(i+1)
            # Within a fixed grid both endpoints are in the slab starting
            # at or before i, even when i+1 is the first frame of the next
            # slab. Keep that decoded slab until the ray actually leaves it.
            end=right.jets(i+1,xyz,i if right is left else i+1,adm_output=transfer)
            jets=_hermite_jets(jets,end,t,dt)
        if transfer:
            jets=adm.decode_jets(jets,_base_jet(*xyz[:2],self.info['D']))
        field,dtime=jets[0],jets[1,:,0]
        out=np.empty((5,4,4))
        pack=np.stack((field[:,0],dtime,*field[:,1:].T))
        for k,(i,j) in enumerate(io._PAIRS):
            out[:,i,j]=out[:,j,i]=pack[:,k]
        return out

    def close(self):
        if self._open is not None:self._open.close()
        self._open=None

    def __enter__(self):return self
    def __exit__(self,*args):self.close()


class Spacetime(_StationaryChart):
    """Spatial and temporal regrids use the same Hamiltonian as the fixed chart."""
    def __init__(self,output,capacity=8,*,regrid_steps=8):
        self.reader=ArchiveReader(output,capacity,regrid_steps=regrid_steps)
        self.info=self.reader.info
        self.D=float(self.info['D'])
        self.dt=self.reader.ds[0]
        self.epoch=self.reader.origin[0]
        self.t_min=self.reader.time_at(self.reader.first)
        self.t_max=self.reader.time_at(self.reader.last)

    def _times(self,start,end,substeps):
        if self.reader.knots is None:return super()._times(start,end,substeps)
        if not self.t_min<=end<=start<=self.t_max or substeps<1 or int(substeps)!=substeps:
            raise ValueError('invalid ray time interval or substep count')
        if start==end:return np.array([start],float)
        k=self.reader.knots
        i=max(0,int(k.searchsorted(end))-1)
        j=min(len(k)-1,int(k.searchsorted(start)))
        samples=np.linspace(k[i:j],k[i+1:j+1],int(substeps),endpoint=False,axis=1).ravel()
        return np.r_[start,samples[(samples<start)&(samples>end)][::-1],end]
