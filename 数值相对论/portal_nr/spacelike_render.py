"""Offline observer-orthogonal spacelike geodesics in the evolving single gate."""
import os,sys,time,json,re
from pathlib import Path
import numpy as np
try:
    from PIL import Image
except ImportError:
    sys.path.append(str(Path(sys.base_prefix)/'Lib/site-packages'))
    from PIL import Image
from solver import cp
import geometry
from spacelike_cache import axes,H
HERE=Path(__file__).parent
def code():
    def read(p):return (HERE/p).read_text(encoding='utf-8-sig')
    base=geometry.cuda.replace('double','float')
    base=re.sub(r'\b(sqrt|sin|cos|sincos|copysign|fabs)\(',r'\1f(',base)
    geo=read('render72_geo.cu')
    def cut(a,b):return geo[geo.index(a):geo.index(b,geo.index(a))]
    scene=read('render72_scene.cuh').split('__device__ __noinline__ int label')[0]+read('spacelike_scene.cuh')
    jets=read('render72_adm.cuh')
    jets=jets.replace('const Frame &fr,V q,G &g,G &gx,G &gy,G &gz','const Volume &fr,V q,double time,G &g,G &gx,G &gy,G &gz,G &gt')
    jets=jets.replace('sample3(fr,q,u,ux,uy,uz);','G ut={}; sample4(fr,q,time,u,ux,uy,uz,ut);')
    jets=jets.replace('adm72jet(o,inc,e,g,uz,gz);','adm72jet(o,inc,e,g,uz,gz);adm72jet(o,inc,e,g,ut,gt);')
    return '\n'.join(['#define V72_ADM 1','#define LIGHT 1',base,scene,
        geo.split('struct Frame {')[0],cut('DEV float pathrate','__device__ __noinline__ bool straight3'),
        cut('DEV bool near3','struct State3'),cut('DEV V dL72','#if LIGHT'),
        read('spacelike_entry.cuh'),read('spacelike_trace.cu').replace('// ADM_JETS',jets)])

def module():
    return cp.RawModule(code=code(),options=('--std=c++17','--extra-device-vectorization'))

class Renderer:
    def __init__(self,root,full=True):
        self.root=root
        self.mod=module()
        self.fn=self.mod.get_function('draw')
        print('kernel',self.fn.attributes,flush=True)
        x,y=axes()
        self.x,self.y=cp.asarray(x,dtype='f'),cp.asarray(y,dtype='f')
        plan=json.loads((root/'plan.json').read_text())
        if not full:plan=[p for p in plan if (root/'adm'/f'{p[0]:04d}.npy').exists()]
        self.plan=plan
        self.t=cp.asarray([a[1] for a in plan],dtype='d')
        self.step={a[0]:a[1] for a in plan}
        n=len(plan)
        print('load',n,'last',plan[-1][:2],cp.cuda.runtime.memGetInfo(),flush=True)
        self.data=cp.empty((n,128,len(x),len(y),16),dtype='f')
        dt=time.monotonic()
        temp=np.zeros(self.data.shape[1:],np.float32)
        half=temp.view('e')
        for i,(k,t,*_) in enumerate(plan):
            a=np.load(root/'adm'/f'{k:04d}.npy').transpose(2,0,1,3)
            temp[...,:10]=a[...,:10]
            peak=np.max(abs(a[...,10:]))
            if not np.isfinite(peak):raise ArithmeticError(k)
            temp[...,15]=1.
            if peak>65504:
                temp[...,15]=np.maximum(1.,np.max(abs(a[...,10:]),axis=-1)/64000.)
                half[...,20:30]=a[...,10:]/temp[...,15,None]
            else:half[...,20:30]=a[...,10:]
            self.data[i].set(temp)
        cp.cuda.Stream.null.synchronize()
        print('load seconds',time.monotonic()-dt,flush=True)

    def render(self,t,w=480,h=270,ds=.115,order=3,radius=8.34):
        tc=time.monotonic()
        out=cp.empty((h*w,4),cp.uint8)
        diag=cp.empty((h*w,4),cp.float32)
        batch=32768
        for base in range(0,w*h,batch):
            count=min(batch,w*h-base)
            self.fn(((count+127)//128,),(128,),(self.data,self.t,self.x,self.y,
                *map(np.int32,(len(self.x),len(self.y),len(self.plan),w,h,base,count)),
                np.float64(t),np.float32(ds),np.float32(radius),np.int32(order),out[base:],diag[base:]))
        px=out.get()
        gone=np.bincount(px[:,3],minlength=5)
        quant=np.percentile(diag.get(),[50.,95.,99.,100.],axis=0)
        stats=dict(t=t*H,tau=t,shape=[h,w],step=ds,order=order,radius=radius,count=gone.tolist(),quant=quant.tolist(),seconds=time.monotonic()-tc)
        return px.reshape(h,w,4),stats
if __name__=='__main__':
    w=Path(os.environ['W'])
    eng=Renderer(w,False)
    for arg in sys.argv[1:]:
        fields=arg.split(',')
        k=int(fields[0]);h=int(fields[1]);s=float(fields[2]);order=int(fields[3])
        if k<0:k=max(eng.step)
        pic,info=eng.render(eng.step[k],h*16//9,h,s,order)
        print(k,info,flush=True)
        Image.fromarray(pic[:,:,:3]).save(w/f'eye_{k}_{h}_{s}_{order}.png')
