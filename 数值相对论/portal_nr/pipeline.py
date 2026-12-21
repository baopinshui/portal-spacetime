"""Single-producer, bounded compression and sequential I/O for v5/v6.

Only the solver owns CUDA. A single compressor owns the dyadic carry and
orders inputs. One disk job can overlap that compression and the following
RK step. Windows retain the existing G4CARRY3 format and checkpoint keys.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from itertools import chain
from time import perf_counter
import shutil
import tempfile
import zlib
import numpy as np

if __package__:
    from . import adaptive_io as adaptive, io_nr as io, exterior_io as ext, sequential_io
else:
    import adaptive_io as adaptive, io_nr as io, exterior_io as ext, sequential_io

_PAGE=8<<20


def fit_stage(need,window,available):
    """Use spare host memory for both staging arenas after choosing a window.

    The baseline footprint still admits the same grids on a busy machine.
    Late full_15 windows used about 20% of the FP64 metric+exterior bytes
    per knot. Aim at 25%, retaining the original conservative footprint
    for solver state and temporaries and the 2 GiB cap for each batch.
    """
    old=need['stage_bytes']
    room=max(0,available-need['host'])//(2*_PAGE)
    target=((window+1)*(need['frame']+need['external'])+4*_PAGE-1)//(4*_PAGE)
    pages=min(room,max(0,(min(target*_PAGE,2048<<20)-old)//_PAGE))
    need['stage_bytes']+=pages*_PAGE
    need['host']+=2*pages*_PAGE


class _Arena:
    """One budget for all metric and exterior buffers in one batch."""
    def __init__(self,root,cap):
        self.root=root
        self.free=cap
        self.spilled=0


class _Pages:
    """Seekable append buffer for a G4C index and its block payloads.

    Do not duplicate GB-scale data to patch a few header bytes. If an
    atypically dense window exceeds its allowance only the excess spills.
    """
    def __init__(self,arena):
        self.arena=arena
        self.pages=[]
        self.pos=self.size=0
        self.tail=None

    def tell(self):return self.pos

    def seek(self,n,whence=0):
        self.pos=(0,self.pos,self.size)[whence]+n
        if self.pos<0:raise ValueError('negative staged offset')
        return self.pos

    def write(self,data):
        b=memoryview(data).cast('B')
        total=len(b)
        while b:
            i,j=divmod(self.pos,_PAGE)
            if self.tail is None and i>=len(self.pages):
                while i>=len(self.pages) and self.arena.free>=_PAGE:
                    self.pages.append(bytearray(_PAGE))
                    self.arena.free-=_PAGE
                if i>=len(self.pages):
                    self.tail=tempfile.TemporaryFile(dir=self.arena.root,buffering=_PAGE)
            if i<len(self.pages):
                n=min(len(b),_PAGE-j)
                self.pages[i][j:j+n]=b[:n]
            else:
                p=self.pos-len(self.pages)*_PAGE
                if self.tail.tell()!=p:self.tail.seek(p)
                n=self.tail.write(b)
                self.arena.spilled+=max(0,self.pos+n-max(self.size,len(self.pages)*_PAGE))
            self.pos+=n
            self.size=max(self.size,self.pos)
            b=b[n:]
        return total

    def pieces(self,n=None):
        end=self.size if n is None else min(self.size,self.pos+n)
        while self.pos<end:
            i,j=divmod(self.pos,_PAGE)
            count=min(end-self.pos,_PAGE-j)
            if i<len(self.pages):
                part=memoryview(self.pages[i])[j:j+count]
            else:
                p=self.pos-len(self.pages)*_PAGE
                if self.tail.tell()!=p:self.tail.seek(p)
                part=self.tail.read(count)
                if len(part)!=count:raise OSError('truncated staged payload')
            self.pos+=count
            yield part

    def read(self,n):
        return b''.join(self.pieces(n))

    def chunks(self):
        self.seek(0)
        return self.pieces()

    def close(self):
        self.pages.clear()
        if self.tail is not None:self.tail.close()


def _publish(root,log,exterior,records,metrics,checkpoint,abort,reserve,limit,
             step,previous,spilled):
    """One sequential writer. A visible metric always has its clock and exterior."""
    start=perf_counter()
    actual=0
    def room(bound):
        if bound>limit-actual or bound>shutil.disk_usage(root).free-reserve:
            raise io.ArchiveFull('insufficient space at window publication')
    try:
        # The indexed bundle and the durable clock must precede visibility
        # of every shard, including the subtrees of an incomplete window.
        if exterior:
            name,head,data=exterior
            size=len(head)+data.size
            room(size)
            actual+=sequential_io.publish(root/name,size,chain((head,),data.chunks()))
            data.close()
        if records:
            room(len(records))
            log.write(records)
            io._sync(log)
            actual+=len(records)
        for path,data in metrics:
            room(data.size)
            actual+=sequential_io.publish(path,data.size,data.chunks())
            data.close()
        if checkpoint:
            path,bound,state=checkpoint
            room(bound)
            actual+=sequential_io.publish_checkpoint(path,bound,state)
        if abort:
            room(len(abort))
            actual+=sequential_io.publish(root/'abort.json',len(abort),(abort,))
        elapsed=perf_counter()-start
        print(f'published {step} bytes={actual} seconds={elapsed:.3f} spilled={spilled} total={previous+actual}',flush=True)
        return actual,elapsed
    finally:
        if exterior:exterior[-1].close()
        for _,data in metrics:data.close()


class PipelineSegment(adaptive._Segment):
    """The solver synchronizes at regrids, not at every completed frame."""
    def __init__(self,*args):
        super().__init__(*args)
        self.root=self.root.resolve()
        self._compressor=ThreadPoolExecutor(1,thread_name_prefix='nr-pack')
        self._writer=ThreadPoolExecutor(1,thread_name_prefix='nr-disk')
        self._encoding=self._writing=None
        self._inflight=0
        self._stats=self.owner.pipeline_stats
        for key in ('pack_s','write_s','write_wait_s','submit_wait_s','snapshot_s',
                    'drain_s','spilled_bytes','batches','submitted'):
            self._stats.setdefault(key,0)
        self._cap=int(self.info['stage_bytes'])
        self._new_batch()
        self._near_limit=False

    def _new_batch(self):
        self._arena=_Arena(self.root,self._cap)
        self._buffer=None
        self._metrics=[]
        self._ext=None
        self._lengths=[]
        self._rows=[]

    def _window_sink(self):
        if self._buffer is not None:raise RuntimeError('unsealed compression buffer')
        self._buffer=_Pages(self._arena)
        return self._buffer

    def _limit(self):
        # Budget accounting includes enqueued files; free space does not.
        # Subtract a complete in-flight batch until the writer acknowledges it.
        pending=sum(data.size for _,data in self._metrics)
        active=(self._buffer.size if self._buffer else 0)+(self._ext.size if self._ext else 0)
        free=shutil.disk_usage(self.root).free-self.reserve-self._inflight-pending
        return min(self.budget-self.bytes,free)-active

    def _wait_disk(self):
        if self._writing is not None:
            t=perf_counter()
            actual,elapsed=self._writing.result()
            self._stats['write_wait_s']+=perf_counter()-t
            self._stats['write_s']+=elapsed
            self.bytes+=actual-self._inflight
            self._writing=None
            self._inflight=0

    def _wait_pack(self):
        if self._encoding is None:return None
        t=perf_counter()
        result=self._encoding.result()
        self._encoding=None
        self._stats['submit_wait_s']+=perf_counter()-t
        return result

    def _check_writer(self):
        pending=self._writing
        if pending is not None and pending.done():pending.result()

    def room(self,need):
        """Common fast path uses a conservative two-batch bound. Near the
        reserve drain once, then account for the actual partial-window size."""
        if self._encoding and self._encoding.done():self._encoding.result()
        self._check_writer()
        left=min(self.owner.budget-self.owner.bytes,
                 shutil.disk_usage(self.root).free-self.reserve)
        width=min(self.window,self.window_cap)
        unit=adaptive.packed_frame_bound((20,*need['shape']),self.window)
        if left>4*(width+2)*(unit+need['external'])+4*need['checkpoint']+(8<<20):
            return True
        self._wait_pack()
        self._wait_disk()
        self._near_limit=True
        if self.expected==self.first:return True
        # The temporary tail and final preallocated output can coexist.
        # Reserve the possible additional spill, including a dyadic seal.
        bound=self.next_write_bound()+need['external']
        spill=max(0,bound-self._restart_size-self._arena.free)
        return self._limit()>=bound+spill

    def submit(self,step,frame,material,outer,diagnostics,info,finish=False):
        # The submitting thread has just completed RK and staged its arrays.
        # An older encoder may still hold one snapshot. Reuse only on return.
        slot=self._wait_pack()
        self._check_writer()
        t=perf_counter()
        if slot is None:
            slot=dict(metric=np.empty_like(frame),material=np.empty_like(material))
            if outer is not None:slot['exterior']=np.empty_like(outer)
        np.copyto(slot['metric'],frame)
        np.copyto(slot['material'],material)
        if outer is not None:np.copyto(slot['exterior'],outer)
        clock=dict(times=list(info['times']),next_dt=info['next_dt'],
                   restart_phase='dense midpoint' if diagnostics['subcycle_midpoint'] else 'synchronized')
        if 'quality_count' in info:clock['quality_count']=info['quality_count']
        if finish:self.owner.last=step
        self._encoding=self._compressor.submit(self._pack,step,slot,deepcopy(diagnostics),clock,finish)
        self._stats['submitted']+=1
        self._stats['snapshot_s']+=perf_counter()-t

    def _dispatch(self,checkpoint=None,abort=None):
        self._wait_disk()
        packet=None
        if self._ext:
            first=self._rows[0]['step']
            count=len(self._lengths)
            if count!=len(self._rows):raise ValueError('incomplete exterior batch')
            head=ext.packet_header(first,self._lengths)
            name=ext.packet_name(first,count)
            packet=(name,head,self._ext)
            offset=len(head)
            for row,n in zip(self._rows,self._lengths):
                row['diagnostics'].update(exterior=name,exterior_offset=offset)
                offset+=n
            self.bytes+=offset
        if checkpoint:self.bytes+=checkpoint[1]
        records=[]
        for row in self._rows:
            row['committed_before_log']=self.owner._bytes+self.bytes
            line=io._json(row)
            self.bytes+=len(line)
            records.append(line)
        if abort:self.bytes+=len(abort)
        records=b''.join(records)
        planned=sum(data.size for _,data in self._metrics)+len(records)
        if packet:planned+=offset
        if checkpoint:planned+=checkpoint[1]
        if abort:planned+=len(abort)
        if not planned:return
        if self.bytes>self.budget or planned>shutil.disk_usage(self.root).free-self.reserve:
            raise io.ArchiveFull('insufficient space for staged window')
        self._inflight=planned
        self._stats['spilled_bytes']+=self._arena.spilled
        self._stats['batches']+=1
        step=self._rows[-1]['step'] if self._rows else self.expected-int(bool(abort))
        self._writing=self._writer.submit(_publish,self.root,self.log,packet,records,
                 self._metrics,checkpoint,abort,self.reserve,planned,step,
                 self.owner._bytes+self.bytes-planned,self._arena.spilled)
        self._new_batch()

    def _restart(self,j,state):
        data=self._checkpoint_arrays(j,lambda:state)
        size=sum(v.nbytes for v in data.values())+4096
        self._restart_size=max(self._restart_size,size)
        return self.root.parent/f'checkpoint_{j:012d}.npz',size,data

    def _seal_tail(self):
        w=self.stream
        if w is None:return []
        offsets={t:i*len(w.positions)*adaptive.codec.ENTRY.size for i,t in enumerate(
                 t for t in range(w.t) if w.events[t][2])}
        base=self.stop-(w.shape[0]-1)
        lo=0
        files=[]
        while lo<w.t-1:
            n=1<<((w.t-1-lo).bit_length()-1)
            path=self.root/f'metric_{base+lo:012d}_{n}.g4c'
            out=_Pages(self._arena)
            self._metrics.append((path,out))
            adaptive._seal_window(out,w,self._buffer,offsets,lo,n,self._time(base+lo))
            self.bytes+=out.size
            files.append(path.name)
            lo+=n
        w.__exit__(None,None,None)
        self._buffer=self.stream=None
        return files

    def _pack(self,j,state,d,clock,finish):
        t=perf_counter()
        wait=self._stats['write_wait_s']
        if j!=self.expected or j>self.last:raise ValueError('nonconsecutive pipeline step')
        self.info.update(clock)
        frame=state['metric']
        if j==self.first:self._begin(frame)
        if frame.shape!=self.shape or frame.dtype!=np.float64 or not frame.flags.c_contiguous:
            raise ValueError('invalid pipeline frame')
        o=self.owner
        if finish:self.last=j
        row=dict(step=j,tau=self._time(j),diagnostics=d)
        if finish:row['early_finish']=True
        if self.fingerprint:row['fp64_crc32']=zlib.crc32(frame)
        # The initial FP64 restart is durable even before the first full window.
        if j==o.first:
            restart=self._restart(j,state)
            row['checkpoint']=restart[0].name
            # Decide before dispatch: preallocation may change free space
            # between the limit test and the first frame's encoding.
            if self._limit()<4*self._restart_size+adaptive.packed_frame_bound(self.shape,self.window)+(8<<20):
                self._near_limit=True
            self._dispatch(restart)
        if 'exterior' in state:
            if self._ext is None:self._ext=_Pages(self._arena)
            encoded,stats=ext.encode_frame(j,state['exterior'],raw=False,tol=self.tol)
            self._ext.write(encoded)
            self._lengths.append(len(encoded))
            d.update(stats)
            del encoded
        self._rows.append(row)
        if self.stream is not None:
            path=self.stream.path
            self._metric(j,frame,row)
            if self.stream is None:
                self._metrics.append((path,self._buffer))
                self._buffer=None
        if j==self.last and self.stream is not None:row['sealed']=self._seal_tail()
        restart=None
        if j!=self.first and (finish or j==o.last or (self.every and (j-o.first)%self.every==0)):
            restart=self._restart(j,state)
            row['checkpoint']=restart[0].name
        if self.stream is None and (j!=self.first or j==self.last):
            self._dispatch(restart)
        elif restart:
            raise RuntimeError('checkpoint not on a window boundary')
        if j<self.last and self.stream is None:
            if self._near_limit:self._wait_disk()
            self._start_window(j)
            self._feed(frame)
        self.expected+=1
        self._stats['pack_s']+=perf_counter()-t-(self._stats['write_wait_s']-wait)
        # Checkpoint pages stay immutable until their writer finishes.
        return None if restart or j==o.first else state

    def abort(self,checkpoint_callback,reason=''):
        self._wait_pack()
        self._wait_disk()
        j=self.expected-1
        if not self.first<=j<self.last:raise RuntimeError('invalid pipeline stop')
        name=f'checkpoint_{j:012d}.npz'
        restart=None
        if not (self.root.parent/name).is_file():
            state=dict(checkpoint_callback(),metric=self._last_metric(j))
            restart=self._restart(j,state)
        files=self._seal_tail()
        record=dict(step=j,tau=self._time(j),checkpoint=name,reason=reason,sealed=files,
                    checkpoint_only=j==self.first)
        self._dispatch(restart,io._json(record))
        self.last=self.owner.last=j
        return record

    def close(self,verify=True):
        if self._closed:return
        t=perf_counter()
        try:
            self._wait_pack()
            self._wait_disk()
        finally:
            self._compressor.shutdown(wait=True)
            self._writer.shutdown(wait=True)
            if self._ext:self._ext.close()
            if self._buffer:self._buffer.close()
            for _,buf in self._metrics:buf.close()
            super().close(verify=False)
        self._stats['drain_s']+=perf_counter()-t
        if verify and self.expected!=self.last+1:raise RuntimeError('incomplete pipelined segment')
