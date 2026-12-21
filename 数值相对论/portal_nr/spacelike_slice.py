"""Native spatial resolution, one induced metric per camera time."""
from pathlib import Path
import os,sys,re,time,json
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from spacelike_cache import H,D,io,cache,ext,render72,plan
from spacelike_render import HERE,Image,geometry,cp

def module():
    def read(p):return (HERE/p).read_text(encoding='utf-8-sig')
    base=geometry.cuda.replace('double','float')
    base=re.sub(r'\b(sqrt|sin|cos|sincos|copysign|fabs)\(',r'\1f(',base)
    geo=read('render72_geo.cu').split('struct State3')[0].replace('/*V72_ADM_SOURCE*/',read('render72_adm.cuh'))
    scene=read('render72_scene.cuh').split('__device__ __noinline__ int label')[0]+read('spacelike_scene.cuh')
    src='\n'.join(['#define LIGHT 0','#define V72_ADM 1',base,scene,geo,read('spacelike_entry.cuh'),read('spacelike_slice.cu')])
    return cp.RawModule(code=src,options=('--std=c++17','--extra-device-vectorization'))

def readnode(rec,pool):
    step,tau,d,base=rec
    with io._GridReader(Path(d),2) as g:
        assert g.info['h_m']==H and g.shape[-1]==128
        assert abs(io.time_at(g.info,step)-tau)<1.e-10
        u=cache._window(g,base,[step],pool)[step]
        meta=dict(axes_xy=g.info['axes_xy'],step=step,D=D,source=d,shape=list(u.shape),original_adm=bool(g.info.get('adm_transfer')))
    xy,u=ext.augment(meta,u)
    render72._pack(u,ext.reference(xy,D))
    data=np.empty(u.shape[:3]+(12,),np.float32)
    data[...,:6]=u[...,4:10];data[...,6:]=u[...,14:]
    if not np.isfinite(data).all():raise ArithmeticError(step)
    return xy,data

def extend(prev,target):
    axes,u=prev
    for k,(a,b) in enumerate(zip(axes,target)):
        if not np.array_equal(a,b):
            u=io._insert(u,a,b,k).astype('f')
    return np.ascontiguousarray(u)

class Slice:
    def __init__(self):
        self.mod=module()
        self.fn=self.mod.get_function('frame')
        self.build=self.mod.get_function('build')
        print('CUDA',self.fn.attributes,flush=True)
    def pair(self,prev,nxt):
        xy,data=nxt
        self.x,self.y=[cp.asarray(q,dtype='f') for q in xy]
        self.left=cp.asarray(extend(prev,xy))
        self.right=cp.asarray(data)
        self.n=data.size//12
        self.grid=cp.empty((self.n,8),'f')
    def render(self,s,h,W,H,ds=.072,view=0):
        tick=time.monotonic()
        w=np.array([s*s*(3-2*s),s*(1-s)**2*h,-s*s*(1-s)*h],np.float32)
        self.build(((self.n+127)//128,),(128,),(self.left,self.right,self.grid,np.int32(self.n),*w))
        out=cp.empty((W*H,4),cp.uint8)
        diag=cp.empty(W*H,'f')
        total=W*H
        counts=[]
        tail=np.uint64(0)
        first=0
        # Only unfinished rays move into the next launch. Their full
        # covectors, positions and accumulated length are retained.
        end=20000 if ds<.03 else 5500
        passes=[(260,262144),(680,65536),(1650,32768),(5500,16384)]
        if end>5500:passes.extend([(11500,2048),(end,2048)])
        for last,batch in passes:
            written=cp.zeros(1,np.int32)
            nxt=cp.empty((total,9),'f') if last<end else np.uint64(0)
            for base in range(0,total,batch):
                count=min(batch,total-base)
                self.fn(((count+127)//128,),(128,),(self.grid,self.x,self.y,
                    *map(np.int32,(len(self.x),len(self.y),W,H,base,count)),
                    np.float32(ds),np.float32(8.34),np.int32(view),out,diag,
                    np.int32(first),np.int32(last),tail,nxt,written))
            total=int(written.get()[0]);counts.append(total)
            tail=nxt
            first=last
            if not total:break
        px=out.get()
        q=np.percentile(diag.get(),[50.,95.,99.,100.])
        n=np.bincount(px[:,3],minlength=4)
        info=dict(tail=counts,status=n.tolist(),norm=q.tolist(),seconds=round(time.monotonic()-tick,3),over_1pct=int((diag.get()>.01).sum()),over_10pct=int((diag.get()>.1).sum()))
        return px.reshape(H,W,4),info
    def release(self):
        self.left=self.right=self.grid=None
        cp.get_default_memory_pool().free_all_blocks()
        cp.get_default_pinned_memory_pool().free_all_blocks()

def shots(root,steps):
    schedule=plan(root.parent)
    instance=Slice()
    with ThreadPoolExecutor(5) as pool:
        for k in steps:
            rec=next(x for x in schedule if x[0]==k)
            node=readnode(rec,pool)
            instance.pair(node,node)
            print('loaded',k,instance.n,flush=True)
            for height,ds in [(360,.085),(360,.0425),(720,.075),(1080,.07)]:
                pic,info=instance.render(0.,1.,height*16//9,height,ds)
                print(k,height,ds,info,flush=True)
                Image.fromarray(pic[:,:,:3]).save(root/f'native_{k}_{height}_{ds}.png')
            instance.release()
            del node

if __name__=='__main__':shots(Path(os.environ['W']),[int(k) for k in sys.argv[1:]])
