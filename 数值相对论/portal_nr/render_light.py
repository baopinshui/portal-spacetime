"""Synchronize a batch of past null rays at each physical archive time.

A common temporal cubic at each Kutta stage makes the field independent
of the starting time of the different observers. At tau=0 continue with
the stationary incident sky, not with a frozen last frame.
"""
import time,argparse
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import render_v5 as rv
from render_film import cp,W,H,ROOT,T,PLAN,KNOTS,weights,axes,extend,filmcam,blendmod,blend,fname,store
from render_cone import slim,pair,NZ,LO

def slab(k):
    start=time.time()
    while not any(p.exists() for p in pair(k)):
        if time.time()-start>900:raise TimeoutError(k)
        time.sleep(2.)
    return slim(k)

def camera(w,h,mat):
    c=mat.copy()
    c[15:18]=[400*w/905,h*.5+27.5*w/905,c[17]*w/W]
    return cp.asarray(c)

class Light:
    def __init__(self,w=W,h=H,eye=2):
        self.w,self.h,self.eye=w,h,eye
        self.light=rv.source(True,3)
        self.static=rv.source(False,3)
        self.kernel=self.light.get_function('stepnull')
        self.trace=self.static.get_function('trace')
        self.mix=blendmod()
        self.back=cp.asarray(rv.pinhole(self.eye,w,h))
        print('null',self.kernel.attributes,flush=True)
    def batch(self,times):
        # Most recent first. The active prefix grows as the wavefront reaches
        # each earlier camera exposure. No rays are restarted at time knots.
        w,h=self.w,self.h
        n=len(times)
        if np.any(np.diff(times)>0.) or times[0]>KNOTS[-1] or times[-1]<0.:
            raise ValueError('use observation times in descending order')
        states=cp.zeros((n,h,w,8),cp.float32)
        rgb=cp.zeros((n,h,w,4),cp.uint8)
        shift=cp.zeros((n,h,w),cp.float32)
        local=np.maximum(1,np.searchsorted(KNOTS,times))
        active=0
        start=time.time()
        with ThreadPoolExecutor(max_workers=2) as threads:
            last=local[0]
            high=slab(last)
            pending=threads.submit(slab,last-1)
            for k in range(last,0,-1):
                low=pending.result()
                if k>1:pending=threads.submit(slab,k-2)
                a=extend(low,k)
                xy=axes(k)
                x,y=[cp.asarray(v,np.float32) for v in xy]
                shape=(NZ,x.size,y.size,12)
                gpuA,gpuB=cp.asarray(a),cp.asarray(high)
                planes=[cp.empty(shape,cp.float32) for _ in range(3)]
                end=KNOTS[k-1]
                blend(self.mix,gpuA,gpuB,weights(end,k),planes[2],True)
                def step(offset,count,t,initial,cam):
                    if not count:return
                    blend(self.mix,gpuA,gpuB,weights(t,k),planes[0],True)
                    blend(self.mix,gpuA,gpuB,weights(.5*(t+end),k),planes[1],True)
                    for first in range(offset,offset+count,10):
                        count2=min(10,offset+count-first)
                        self.kernel(((w+15)//16,(h+7)//8,count2),(16,8),
                              (*planes,x,y,np.int32(x.size),np.int32(y.size),np.int32(NZ),np.int32(LO),
                               np.float32(t-end),states[first:],rgb[first:],shift[first:],cam,np.int32(w),np.int32(h),
                               np.int32(initial),np.int32(k==1)))
                step(0,active,KNOTS[k],False,self.back)
                while active<n and local[active]==k:
                    t=times[active]
                    c=filmcam(a,high,xy,self.eye,weights(t,k),LO,True)
                    step(active,1,t,True,camera(w,h,c))
                    active+=1
                cp.cuda.Stream.null.synchronize()
                if k%24==0 or k==1:print('back',last,k,active,round(time.time()-start,2),flush=True)
                del gpuA,gpuB,planes,x,y
                high=low
                if k%16==0:cp.get_default_memory_pool().free_all_blocks()
        if active!=n:raise RuntimeError('missed observation')
        return states,rgb,shift

    def shade(self,states,out,shift,j):
        return rv.run(None,self.trace,self.w,self.h,self.eye,.037,states=states[j],out=out[j],
                      diags=False,quiet=True,shift=shift[j])

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--test',nargs='+',type=int)
    p.add_argument('--batch',type=int,default=66)
    p.add_argument('--width',type=int,default=W)
    p.add_argument('--eye',type=int,default=2)
    a=p.parse_args()
    w=a.width
    h=round(w*876/905)
    if not a.test and (w,h)!=(W,H):raise ValueError('use full resolution')
    driver=Light(w,h,a.eye)
    indices=a.test if a.test else [i for i in range(len(T)) if not fname('shift',i).exists()]
    indices.sort()
    tic=time.time()
    with ThreadPoolExecutor(max_workers=2) as writer:
        job=None
        for j in range(0,len(indices),a.batch):
            ids=indices[j:j+a.batch][::-1]
            cp.get_default_memory_pool().free_all_blocks()
            print('group',ids[0],ids[-1],flush=True)
            states,raw,shift=driver.batch(T[ids])
            for m,i in enumerate(ids):
                D=shift[m].get()
                if not np.isfinite(D).all() or D.min()<=0:raise ArithmeticError('invalid emission or foreground hit')
                stats=np.percentile(D,[0,1,50,99,100]).tolist()
                rgb=driver.shade(states,raw,shift,m)
                status=np.bincount(rgb[:,:,3].ravel(),minlength=4)
                print('light',i,round(T[i]*rv.h,7),status.tolist(),[round(x,6) for x in stats],round(time.time()-tic,1),flush=True)
                if a.test:
                    rv.image(rv.WORK/f'null_{i}_{a.eye}.png',rgb)
                    np.save(rv.WORK/f'null_{i}_{a.eye}.npy',states[m].get())
                    np.save(rv.WORK/f'null_{i}_{a.eye}_D.npy',D)
                else:
                    if job:job.result()
                    job=writer.submit(store,'shift',i,rgb,step=.037,D_percentiles=stats)
            del states,raw,shift
        if job:job.result()
if __name__=='__main__':main()
