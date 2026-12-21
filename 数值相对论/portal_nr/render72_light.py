"""Past-directed light cones for full_15. Observer energy normalized to unity.
Use page-locked host slots for a group of exposures so rendering can coexist
with a second numerical evolution on an 8 GiB device.
"""
import argparse
from render72 import *
from render_cache import _HEAD,_RECORD,_unpack,zstd_decompress

def read_slab(k):
    p=cfile(k)
    tic=time.time()
    while not p.exists():
        if time.time()-tic>1200:raise FileNotFoundError(p)
        time.sleep(2.)
        p=cfile(k)
    with p.open('rb') as f:
        magic,nx,ny,nz,nc,qg,qv,tile,crc=_HEAD.unpack(f.read(_HEAD.size))
        if magic!=b'NRV5F32Z' or nc!=20 or nz!=cone(k)[1]:raise ValueError('slab header')
        u=np.empty((nx,ny,nz,nc),np.float32)
        def parts():
            for i in range(0,nx,tile):
                n,m,key=_RECORD.unpack(f.read(_RECORD.size))
                yield i,f.read(n),m,key
        def read(z):
            i,data,m,key=z
            v=u[i:i+tile].ravel()
            raw=np.frombuffer(zstd_decompress(data,m),np.uint8).reshape(-1,20,len(v)//20)
            _unpack(raw,v,v.view(np.uint32),ny,nz,qg,qv)
            if zlib.crc32(v)!=key:raise ValueError('slab record CRC')
        with ThreadPoolExecutor(3) as pool:
            for _ in pool.map(read,parts()):pass
        if f.read(1) or zlib.crc32(u)!=crc:raise ValueError('slab CRC')
    return pack(k,u)

def pinned(n,h,w):
    return np.frombuffer(cp.cuda.PinnedMemoryPointer(cp.cuda.PinnedMemory(n*h*w*40),0),np.float32,count=n*h*w*10).reshape(n,10,h,w)

def device_views(buf):
    n,_,h,w=buf.shape
    raw=buf.reshape(-1)
    m=n*h*w
    return raw[:m*8].reshape(n,h,w,8),raw[m*8:m*9].view(cp.uint8).reshape(n,h,w,4),raw[m*9:].reshape(n,h,w)

class HalfStepCheck:
    """A matched 1-in-9 pixel lattice at the final observation, half the RK step."""
    def __init__(self):
        self.w,self.h=W//9,H//9
        self.buf=cp.zeros((1,10,self.h,self.w),cp.float32)

    def advance(self,fn,planes,plane,t,end,k,a,b,xy,lo,nz,x,y):
        w,h=self.w,self.h
        if k==len(PLAN)-1:
            c,_=filmcam(a,b,xy,2,weights(t,k),lo,True,w,h)
            self.cam=cp.asarray(c)
        for j in range(2):
            mid=plane(t+(end-t)*(.25+.5*j))
            fn(((w+15)//16,(h+7)//8,1),(16,8),
               (planes[j],mid,planes[j+1],x,y,np.int32(x.size),np.int32(y.size),
                np.int32(nz),np.int32(lo),np.float32((t-end)/2),
                *device_views(self.buf),self.cam,np.int32(w),np.int32(h),
                np.int32(k==len(PLAN)-1 and j==0),np.int32(k==1 and j==1),
                np.int32(PLAN[k]['step']>=638)))
            cp.cuda.Stream.null.synchronize()
            del mid

    def compare(self,states,D):
        s,_,d=device_views(self.buf)
        d=d[0].get()
        if not np.all(np.isfinite(d)&(d>0.)):raise ArithmeticError('half step failed')
        r=s[0].get()
        a=states[4::9,4::9]
        status=a[:,:,7].view('i4')
        fine=r[:,:,7].view('i4')
        match=(status==fine)
        dq=a[:,:,:3].astype(float)-r[:,:,:3]
        dz=2*np.pi*rv.D
        dq[:,:,2]-=dz*np.rint(dq[:,:,2]/dz)
        def stats(e):return np.percentile(e,[50,90,99,99.9,100]).tolist()
        record=dict(step=2113,matched=int(match.sum()),size=d.size,
                    percentile=[50,90,99,99.9,100],
                    D_error=stats(abs(D[4::9,4::9]-d)),
                    end_coordinate_error=stats(np.max(abs(dq[match]),axis=1)))
        print('convergence',record,flush=True)
        (LOG/'null_steps.json').write_text(json.dumps(record,indent=2))

class Replay:
    def __init__(self,w,h):
        self.w,self.h=w,h
        self.light=source(True)
        self.static=source(static=True)
        self.step=self.light.get_function('stepnull')
        self.trace=self.static.get_function('trace')
        self.cam=cp.asarray(rv.pinhole(2,w,h))
        self.stream=cp.cuda.Stream(non_blocking=True)
        self.stream2=cp.cuda.Stream(non_blocking=True)

    def batch(self,ids,split=1,test=False):
        tic=time.time()
        h,w=self.h,self.w
        ids=np.array(ids)
        times=T[ids]
        if np.any(np.diff(times)>0):raise ValueError('order of times')
        n=len(ids)
        check=HalfStepCheck() if ids[0]==359 and not test and split==1 else None
        local=np.maximum(1,np.searchsorted(KNOTS,times))
        last=local[0]
        camg=np.empty(n)
        active=0
        print('batch',ids[0],ids[-1],last,n,flush=True)
        # Each host slot holds eight state scalars, four display bytes
        # and the frequency ratio, in three contiguous sections.
        host=pinned(n,h,w)
        buffers=[cp.empty((1,10,h,w),np.float32) for i in range(2)]
        stride=host[0].nbytes
        streams=[self.stream,self.stream2]
        with ThreadPoolExecutor(1) as prefetch:
            high=read_slab(last)
            pending=prefetch.submit(read_slab,last-1)
            for k in range(last,0,-1):
                # Hand back device arrays during the other run's mesh change.
                if last_v8()%128>=123:
                    del buffers
                    release()
                    print('waiting for mesh',last_v8(),flush=True)
                    until=time.time()+420
                    while last_v8()%128 in (123,124,125,126,127,0) and last_v8() and time.time()<until:
                        time.sleep(4)
                    buffers=[cp.empty((1,10,h,w),np.float32) for i in range(2)]
                low=pending.result()
                if k>1:pending=prefetch.submit(read_slab,k-2)
                lo,nz=cone(k)
                off=lo-cone(k-1)[0]
                a=extend(low[:,:,off:off+nz],k)
                xy=axes(k)
                x,y=[cp.asarray(ax,np.float32) for ax in xy]
                def plane(t):
                    return cp.asarray(blendcpu(a,high,weights(t,k),12))
                def propagate(start,end,t,initial=False):
                    planes=[plane(t),plane(.5*(t+end)),plane(end)]
                    camera=self.cam
                    if initial:
                        camera,cg=filmcam(a,high,xy,2,weights(t,k),lo,True,w,h)
                        camg[start]=cg
                        camera=cp.asarray(camera)
                    if check is not None and start==0:
                        check.advance(self.step,planes,plane,t,end,k,a,high,xy,lo,nz,x,y)
                    cp.cuda.Stream.null.synchronize()
                    for j in range(start,(start+1) if initial else active):
                        stream=streams[j%2]
                        buf=buffers[j%2]
                        here=host.ctypes.data+j*stride
                        if initial:
                            cp.cuda.runtime.memsetAsync(buf.data.ptr,0,stride,stream.ptr)
                        else:
                            cp.cuda.runtime.memcpyAsync(buf.data.ptr,here,stride,1,stream.ptr)
                        states,rgb,shift=device_views(buf)
                        self.step(((w+15)//16,(h+7)//8,1),(16,8),
                               (*planes,x,y,np.int32(x.size),np.int32(y.size),np.int32(nz),np.int32(lo),
                                np.float32(t-end),states,rgb,shift,camera,np.int32(w),np.int32(h),
                                np.int32(initial),np.int32(k==1 and end==0),np.int32(PLAN[k]['step']>=638)),stream=stream)
                        cp.cuda.runtime.memcpyAsync(here,buf.data.ptr,stride,2,stream.ptr)
                    for s in streams:s.synchronize()
                cuts=np.linspace(KNOTS[k],KNOTS[k-1],split+1)
                for t0,t1 in zip(cuts,cuts[1:]):
                    if active:propagate(0,t1,t0)
                    while active<n and local[active]==k and times[active]>=t1:
                        propagate(active,t1,times[active],True)
                        active+=1
                del a,high,x,y
                high=low
                if k%6==0 or k==1:
                    print('past',k,active,round(time.time()-tic,2),last_v8(),flush=True)
                release()
        if active!=n:raise ArithmeticError('missing exposure')
        for j,i in enumerate(ids):
            buf=buffers[0]
            buf.set(host[j:j+1])
            states,rgb,shift=device_views(buf)
            D=shift[0].get()
            if not np.isfinite(D).all() or D.min()<=0 or np.any(rgb[0].get()[:,:,3]>1):
                st=states[0].get()
                ok=st[:,:,7].view('i4')
                print('failures',i,np.unique(ok,return_counts=True),np.nanmin(D),np.nanmax(D),flush=True)
                raise ArithmeticError('ray left the sampled cone, invalid chart or emitter')
            if j==0 and check is not None:check.compare(states[0].get(),D)
            stats=np.percentile(D,[0,1,50,99,100]).tolist()
            raw=rv.run(None,self.trace,w,h,2,.028,states=states[0],out=rgb[0],diags=False,quiet=True,shift=shift[0])
            status=np.bincount(raw[:,:,3].ravel(),minlength=4)
            print('null',i,status.tolist(),np.round(stats,6),round(time.time()-tic,2),flush=True)
            if test:
                rv.image(LOG/f'light{i}_x{split}.png',raw)
                np.savez(LOG/f'light{i}_x{split}.npz',st=states[0].get(),D=D,rgb=raw)
            else:store('shift',i,raw,step=.028,camera_g00=camg[j],D_percentiles=stats)
        del buffers,buf,states,rgb,shift,host
        release()

def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('--batch',type=int,default=44)
    arg.add_argument('--test',type=int,nargs='+')
    arg.add_argument('--stop',type=int,default=360)
    arg.add_argument('--width',type=int,default=372)
    arg.add_argument('--split',type=int,default=1)
    args=arg.parse_args()
    w=args.width if args.test else W
    h=round(w*H/W)
    todo=sorted(set(args.test)) if args.test else [i for i in range(args.stop) if not fname('shift',i).exists()]
    r=Replay(w,h)
    while todo:
        if last_v8()%128>=122:return 42
        count=min(args.batch,len(todo))
        r.batch(todo[:count][::-1],args.split,bool(args.test))
        todo=todo[count:]
    return 0
if __name__=='__main__':sys.exit(main())

